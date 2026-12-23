// Watching the files the pages have open, the .git folder and the work tree (watch_tree.go): the system says that something moved (watch_darwin.go, watch_linux.go),
// one check then finds out what. Where the system cannot say (watch_other.go, a network volume), the open files are looked at once a second.
// Known limits: a folder above the root renamed is not noticed until something else happens; a "git init" caught before HEAD is written
// waits for the next event; an open file inside .git may be watched as an open file only, so its change need not touch the repository.
package main

import (
	"errors"
	"io/fs"
	"os"
	"path/filepath"
	"strings"
	"sync"
	"syscall"
	"time"
)

const (
	watchSettle = 100 * time.Millisecond // from the first event to the check: a file being written is not read half way
	watchGap    = 700 * time.Millisecond // between two checks asked by the system: a log that grows all the time is not told ten times a second
	watchTick   = time.Second            // between two looks where the system tells nothing
	watchRefs   = 256                    // folders of refs watched at most
)

// goneMtime marks a watched file that is missing on disk: any file found there later differs from it.
const goneMtime = int64(-1 << 63)

// errNoEvents: the system does not tell what happens to this path.
var errNoEvents = errors.New("no events here")

// errRestless: the thing at the path was replaced again and again while it was being armed.
var errRestless = errors.New("replaced all the time")

// watchOps are the commands after which other files are open, or another folder, and how soon to check: what a save itself moved is gathered
// into one check.
var watchOps = map[string]time.Duration{"hello": 0, "chroot": 0, "open": 0, "save": watchSettle, "close": 0}

// watcher is one per server. A place is a path the system watches: every folder from the root down to an open file, the file itself, the
// folders of git. The system holds on to what stood at the path when it was armed, so every check compares the two and arms anew.
type watcher struct {
	mu      sync.Mutex // over the fields below, for assignments only
	timer   *time.Timer
	at      time.Time         // when timer fires
	outside bool              // the next check was asked by the system
	last    time.Time         // when the last such check began
	heard   map[int]time.Time // when the system named it last
	fired   map[int]bool      // what the system named since the last check; true: the thing itself was removed or renamed
	lost    bool              // the system stopped telling
	hold    int               // saves going on: watchHold
	whole   string            // the root all of whose repository is watched, "" when it is not: watchWhole

	run    sync.Mutex // held over a whole check; over the fields below
	sys    *sysWatch  // nil until the first check, and for good when noSys
	noSys  bool
	armed  map[string]watchMark
	byID   map[int][]string  // two paths may lead to one thing, and the system may give it one id
	real   map[string]string // open file (relative) -> where it last really stood: a dangling link does not say
	realOf string            // the folder real belongs to
	repo   string            // gitRepoMark of the folder
	git    []string          // the places of that repository
	deaf   bool              // the system does not tell about some of them
	anew   bool              // this check armed something: what happened there before that is not known
	tree   watchTree
}

type watchPlace struct {
	path string
	git  bool
}

type watchMark struct {
	id  int
	st  fs.FileInfo
	git bool
}

// watchKick asks for a check no later than after d. It never waits.
func (s *server) watchKick(d time.Duration) {
	s.watch.mu.Lock()
	defer s.watch.mu.Unlock()
	s.watch.kick(s, d)
}

// watchHold keeps the events of a save until the returned function is called: the file is written beside the old one and flushed to the disk
// first, and a check in the middle would tell the page of the temporary file.
func (s *server) watchHold() (release func()) {
	w := &s.watch
	w.mu.Lock()
	defer w.mu.Unlock()
	w.hold++
	return func() {
		w.mu.Lock()
		defer w.mu.Unlock()
		if w.hold--; w.hold == 0 && w.outside {
			w.kick(s, watchSettle)
		}
	}
}

func (w *watcher) kick(s *server, d time.Duration) { // under w.mu
	at := time.Now().Add(d)
	if w.timer != nil {
		if !w.at.After(at) {
			return
		}
		w.timer.Stop()
	}
	w.at, w.timer = at, time.AfterFunc(d, s.watchCheck)
}

// watchListen sleeps in the system until something happens to a place.
func (s *server) watchListen(sys *sysWatch) {
	w := &s.watch
	for {
		hits, err := sys.wait()
		w.mu.Lock()
		if err != nil {
			w.lost = true
			w.kick(s, 0)
			w.mu.Unlock()
			return
		}
		if w.fired == nil {
			w.fired, w.heard = map[int]bool{}, map[int]time.Time{}
		}
		for id, gone := range hits {
			w.fired[id], w.heard[id] = w.fired[id] || gone, time.Now()
		}
		w.outside = true
		if w.hold == 0 {
			w.kick(s, max(watchSettle, watchGap-time.Since(w.last)))
		}
		w.mu.Unlock()
	}
}

// watchCheck brings the watched places in line with what is open, tells the pages which of their files changed, disappeared or came back,
// and touches the repository when its folder or an open file moved.
func (s *server) watchCheck() {
	w := &s.watch
	w.run.Lock()
	defer w.run.Unlock()
	w.mu.Lock()
	w.timer = nil
	if w.outside {
		w.outside, w.last = false, time.Now()
	}
	fired, lost, heard := w.fired, w.lost, w.heard
	w.fired, w.heard, w.lost = nil, nil, false
	w.mu.Unlock()
	if lost && w.sys != nil {
		for p := range w.armed {
			w.drop(p)
		}
		w.sys.close()
		w.sys, w.noSys, w.armed, w.byID = nil, true, nil, nil
	}

	w.anew = false
	var told time.Time // when git's folders last moved; reading a file of the work tree is heard too and does not count
	touched, hit, all, stale := false, false, false, map[string]bool{}
	for id, gone := range fired {
		if id < 0 { // the system dropped some events: anything may have happened
			touched, all = true, true
		}
		for _, p := range append([]string(nil), w.byID[id]...) {
			if w.armed[p].git {
				if touched = true; told.Before(heard[id]) {
					told = heard[id]
				}
			}
			if dir, in := w.tree.has[p]; in && (gone || w.moved(p)) {
				w.tree.owed, hit = true, true
				if gone {
					stale[filepath.Dir(p)], all = true, all || p == w.tree.top
				} else if dir {
					stale[p] = true
				}
			}
			if gone {
				w.drop(p)
			}
		}
	}

	root, conns := s.rootDir(), s.sessionConns()
	files := map[string]bool{}
	for _, c := range conns {
		c.mu.Lock()
		for rel, f := range c.watch {
			if f.root == root { // opened in a folder the server has left: not this project's file, nothing to report until the folder is back
				files[rel] = true
			}
		}
		c.mu.Unlock()
	}
	if len(conns) == 0 || root == "" { // nobody to tell; the next hello asks again
		w.treeSync("", nil, false)
		w.prune(nil)
		w.repo, w.git = "", nil
		w.setWhole("")
		return
	}
	tick, whole := true, ""
	if !w.noSys {
		if mark := gitRepoMark(root); mark != w.repo {
			w.repo, w.git, touched = mark, gitPlaces(mark), true
		} else if touched {
			w.git = gitPlaces(mark)
		}
		list := w.places(root, files)
		tick = w.arm(s, list) // before the files are looked at: what happens later is an event
		if !w.noSys {
			w.treeSync(treeTop(root, w.repo), stale, all)
			w.prune(list)
			if _, ok := w.armed[root]; ok && !w.deaf && len(w.git) <= watchRefs && (w.repo == "" || w.tree.has[root]) {
				whole = root
			}
		}
	}
	if w.noSys {
		w.treeSync("", nil, false)
	}
	turned := w.setWhole(whole)                                                               // the page has to know who asks from now on
	known := touched && !told.IsZero() && !all && !lost && !turned && !w.anew && !w.tree.owed // git's folders alone, watched all along: it had happened when it was heard
	for _, c := range conns {
		if s.watchTell(c, root) {
			touched, known = true, false
		}
	}
	if touched || !w.tree.owed {
		w.tree.owed = false
	} else {
		touched = s.treeDue(hit)
	}
	if known && !w.noSys {
		s.repoTouchAt(told) // a command of the page has been checked at its own end already
	} else if touched && !w.noSys || turned {
		s.repoTouch()
	}
	if tick && len(files) > 0 {
		s.watchKick(watchTick)
	}
}

// setWhole: true when it was another one.
func (w *watcher) setWhole(root string) bool {
	w.mu.Lock()
	defer w.mu.Unlock()
	was := w.whole
	w.whole = root
	return was != root
}

// watchTell tells one page about its open files; true when there was something to tell. The events go out beside the check, so a page
// that has stopped reading holds up only itself: until they are out it is passed over, and then looked at once more.
func (s *server) watchTell(c *conn, root string) bool {
	c.mu.Lock()
	if c.watchBusy {
		c.watchMiss = true
		c.mu.Unlock()
		return false
	}
	var paths []string
	for rel, f := range c.watch {
		if f.root == root {
			paths = append(paths, rel)
		}
	}
	c.mu.Unlock()
	var evs []map[string]any
	for _, rel := range paths {
		p, err := resolveIn(root, rel)
		if err != nil {
			continue
		}
		st, err := os.Stat(p)
		c.mu.Lock()
		known, still := c.watch[rel]
		var ev map[string]any
		switch {
		case !still || known.root != root:
		case err != nil:
			if known.mtime != goneMtime { // said once; the file stays watched and is reported again when it is back
				c.watch[rel] = watched{root, goneMtime}
				ev = map[string]any{"ev": "gone", "path": rel}
			}
		case mtimeMs(st) != known.mtime:
			c.watch[rel] = watched{root, mtimeMs(st)}
			ev = map[string]any{"ev": "changed", "path": rel, "mtime": mtimeMs(st)}
		}
		c.mu.Unlock()
		if ev != nil {
			evs = append(evs, ev)
		}
	}
	if len(evs) == 0 {
		return false
	}
	c.mu.Lock()
	c.watchBusy = true // only a check sets it, and checks go one at a time
	c.mu.Unlock()
	go func() {
		for _, ev := range evs {
			if c.push(ev) != nil {
				break
			}
		}
		c.mu.Lock()
		miss := c.watchMiss
		c.watchBusy, c.watchMiss = false, false
		c.mu.Unlock()
		if miss {
			s.watchKick(0)
		}
	}()
	return true
}

// places lists what to watch for these open files of root, a folder always before what is in it.
func (w *watcher) places(root string, files map[string]bool) []watchPlace {
	list, seen := []watchPlace{}, map[string]bool{}
	add := func(p string, git bool) {
		if !seen[p] {
			seen[p] = true
			list = append(list, watchPlace{p, git})
		}
	}
	down := func(rel string) { // the folders from the root to rel
		for i, r := range rel {
			if r == filepath.Separator {
				add(filepath.Join(root, rel[:i]), false)
			}
		}
	}
	top := root
	for _, err := os.Stat(top); err != nil && filepath.Dir(top) != top; _, err = os.Stat(top) { // the folder is away: wait for it where it stood
		top = filepath.Dir(top)
	}
	add(top, false)
	add(root, false)
	if w.realOf != root {
		w.real, w.realOf = nil, root
	}
	real := map[string]string{}
	for rel := range files {
		p, err := resolveIn(root, rel)
		if err == nil {
			_, err = os.Stat(p)
		}
		if err != nil {
			p = w.real[rel]
		}
		real[rel] = p
		name := filepath.Clean(filepath.FromSlash(rel))
		down(name)
		if r, err := filepath.Rel(root, p); p != "" && err == nil && r != name { // a link on the way: the folders it leads to as well
			down(r)
		}
		add(filepath.Join(root, name), false)
	}
	w.real = real
	for _, p := range w.git {
		add(p, true)
	}
	return list
}

// arm makes the system watch these places. A missing one is left out: its folder will tell when it appears. True when the
// system cannot watch some open file.
func (w *watcher) arm(s *server, want []watchPlace) (tick bool) {
	if w.sys == nil {
		sys, err := sysWatchOpen()
		if err != nil {
			w.noSys = true
			return true
		}
		w.sys, w.armed, w.byID = sys, map[string]watchMark{}, map[int][]string{}
		go s.watchListen(sys)
	}
	w.deaf = false
	for _, p := range want {
		if err := w.armOne(p); err != nil && !errors.Is(err, fs.ErrNotExist) && !errors.Is(err, syscall.ENOTDIR) {
			if p.git {
				w.deaf = true
			} else {
				tick = true
			}
		}
	}
	return tick
}

// prune lets go of everything but these places and the work tree.
func (w *watcher) prune(want []watchPlace) {
	keep := map[string]bool{}
	for _, p := range want {
		keep[p.path] = true
	}
	for p := range w.armed {
		if _, in := w.tree.has[p]; !in && !keep[p] {
			w.drop(p)
		}
	}
}

func (w *watcher) armOne(p watchPlace) error {
	st, err := os.Stat(p.path)
	if m, ok := w.armed[p.path]; ok {
		if err == nil && os.SameFile(m.st, st) {
			return nil
		}
		w.drop(p.path)
	}
	for i := 0; i < 3 && err == nil; i++ {
		var id int
		if id, err = w.sys.add(p.path, st.IsDir(), p.git); err != nil {
			return err
		}
		w.armed[p.path] = watchMark{id, st, p.git}
		w.anew = true
		w.byID[id] = append(w.byID[id], p.path)
		var now fs.FileInfo
		if now, err = os.Stat(p.path); err == nil && os.SameFile(st, now) {
			return nil
		}
		w.drop(p.path) // replaced in between: which of the two is watched is not known
		st = now
	}
	if err == nil {
		err = errRestless
	}
	return err
}

func (w *watcher) drop(p string) {
	m, ok := w.armed[p]
	if !ok {
		return
	}
	delete(w.armed, p)
	var rest []string
	for _, x := range w.byID[m.id] {
		if x != p {
			rest = append(rest, x)
		}
	}
	if len(rest) > 0 {
		w.byID[m.id] = rest
		return
	}
	delete(w.byID, m.id)
	w.sys.drop(m.id)
}

// gitPlaces lists what moves when the repository changes: git makes a lock file in its folder for nearly everything (HEAD, the index, the
// stash), a push or a branch made from elsewhere shows only in the folders of refs, and a repeated fetch only rewrites FETCH_HEAD.
func gitPlaces(mark string) []string {
	if mark == "" {
		return nil
	}
	own := mark
	if file, text, linked := strings.Cut(mark, "\n"); linked { // a worktree or a submodule
		own = strings.TrimSpace(strings.TrimPrefix(strings.TrimSpace(text), "gitdir:"))
		if !filepath.IsAbs(own) {
			own = filepath.Join(filepath.Dir(file), own)
		}
	}
	common := own
	if b, err := os.ReadFile(filepath.Join(own, "commondir")); err == nil {
		if common = strings.TrimSpace(string(b)); !filepath.IsAbs(common) {
			common = filepath.Join(own, common)
		}
	}
	list := []string{own, filepath.Join(own, "FETCH_HEAD"), common, filepath.Join(common, "reftable"), filepath.Join(common, "refs")}
	n := 0
	for _, sub := range []string{"heads", "remotes"} {
		_ = filepath.WalkDir(filepath.Join(common, "refs", sub), func(p string, d fs.DirEntry, err error) error {
			if err != nil || !d.IsDir() {
				return nil
			}
			if n++; n > watchRefs {
				return filepath.SkipAll
			}
			list = append(list, p)
			return nil
		})
	}
	return list
}
