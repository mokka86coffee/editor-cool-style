// Watching the whole work tree of the opened repository, so that a change made by any other program is told without a timer. Every folder
// is a place (watch.go), and every file too where the system does not tell of writes inside a folder (watchFiles).
// Not watched: the folders of skipDirs, other work trees of the same repository inside this one, what may not be read. A project with
// more than watchMost places, or with submodules, is not watched at all: the page then asks for the branch every few seconds itself.
package main

import (
	"errors"
	"io/fs"
	"os"
	"path/filepath"
	"strings"
	"syscall"
	"time"
)

const (
	watchDull      = 4 * time.Second // between two checks of the repository while files change and its state does not: a log git ignores
	watchDullAfter = 3               // so many checks in a row found nothing new
)

// watchMost is how many places the work tree may take, watchAgain how long a tree that could not be watched is left alone. Tests set other ones.
var (
	watchMost  = 4096
	watchAgain = time.Minute
	readDir    = os.ReadDir
)

var errTooMany = errors.New("too many files to watch")

// watchTree is what is watched of the work tree; over it, watcher.run.
type watchTree struct {
	top  string              // "" when there is nothing to watch
	off  time.Time           // when it turned out that it cannot be watched, zero while it can. A check later than watchAgain after that tries once more; no timer waits for it
	has  map[string]bool     // the watched paths; true: a folder
	kids map[string][]string // folder -> the watched paths right in it

	owed bool      // something changed, the repository is not touched for it yet
	at   time.Time // the last such touch
	last time.Time // the last change
	dull int       // how many of them in a row changed nothing
	rev  uint64    // the state of the repository at the last one
}

// treeTop is the folder to watch for root with this gitRepoMark, "" for none.
func treeTop(root, mark string) string {
	if mark == "" {
		return ""
	}
	top := workTop(root)
	if _, err := os.Lstat(filepath.Join(top, ".gitmodules")); err == nil { // a commit inside a submodule moves nothing that is watched here
		return ""
	}
	return top
}

// treeSync looks again at the folders of stale, or at everything when all is set or the top is another one.
func (w *watcher) treeSync(top string, stale map[string]bool, all bool) {
	t := &w.tree
	if top != t.top {
		*t = watchTree{top: top}
	}
	if top == "" || !t.off.IsZero() && time.Since(t.off) < watchAgain {
		return
	}
	t.off = time.Time{}
	var err error
	if all || !t.has[top] {
		t.has, t.kids = map[string]bool{}, map[string][]string{}
		if err = w.armOne(watchPlace{top, false}); err == nil {
			t.has[top] = true
			err = w.treeLook(top)
		} else if errors.Is(err, fs.ErrNotExist) { // the folder is away: the next check tries again
			err = nil
		}
	} else {
		if len(stale) > 1 { // something may have moved from one of them to another: it leaves the old place before it is counted in the new one
			for dir := range stale {
				if t.has[dir] && err == nil {
					_, err = t.list(dir)
				}
			}
		}
		for dir := range stale {
			if t.has[dir] && err == nil {
				err = w.treeLook(dir)
			}
		}
	}
	if err != nil {
		t.off, t.has, t.kids = time.Now(), nil, nil
	}
}

// list reads what is to be watched in a folder and forgets what is there no more. A folder that is gone or closed to us has nothing (the one
// above it tells of the first, its own event of the second); any other failure says nothing about what is there.
func (t *watchTree) list(dir string) ([]fs.DirEntry, error) {
	all, err := readDir(dir)
	if errors.Is(err, fs.ErrNotExist) || errors.Is(err, syscall.ENOTDIR) || errors.Is(err, fs.ErrPermission) {
		all, err = nil, nil
	}
	if err != nil {
		return nil, err
	}
	var list []fs.DirEntry
	there := map[string]bool{} // path -> a folder
	for _, e := range all {
		name, isDir := e.Name(), e.IsDir()
		p := filepath.Join(dir, name)
		if name == ".git" || name == ".DS_Store" || isDir && (skipDirs[name] || linkedTree(p)) || !isDir && !(watchFiles && e.Type().IsRegular()) {
			continue
		}
		list, there[p] = append(list, e), isDir
	}
	var kept []string
	for _, p := range t.kids[dir] {
		if isDir, in := there[p]; in && isDir == t.has[p] {
			kept = append(kept, p)
		} else {
			t.forget(p)
		}
	}
	t.kids[dir] = kept
	return list, nil
}

// treeLook brings what is watched in a folder in line with what is there. The folder is watched already: what appears later is an event.
func (w *watcher) treeLook(dir string) error {
	t := &w.tree
	list, err := t.list(dir)
	if err != nil {
		return err
	}
	now := []string{}
	for _, e := range list {
		p, isDir := filepath.Join(dir, e.Name()), e.IsDir()
		old := w.armed[p].st
		if err := w.armOne(watchPlace{p, false}); errors.Is(err, fs.ErrNotExist) || errors.Is(err, syscall.ENOTDIR) || errors.Is(err, fs.ErrPermission) || errors.Is(err, errRestless) {
			t.forget(p) // replaced or removed meanwhile: that is one more event of this folder
			continue
		} else if err != nil {
			return err
		}
		_, known := t.has[p]
		t.has[p] = isDir
		now = append(now, p)
		if len(t.has) > watchMost {
			return errTooMany
		}
		if isDir && (!known || w.armed[p].st != old) { // new, or another one in its place
			if err := w.treeLook(p); err != nil {
				return err
			}
		}
	}
	t.kids[dir] = now
	return nil
}

// moved: is the thing at a watched path another one than when it was last looked at. The system also tells of a mere reading (onlyRead).
func (w *watcher) moved(p string) bool {
	m := w.armed[p]
	now, err := os.Stat(p)
	if err != nil {
		return true
	}
	if onlyRead(m.st, now) {
		return false
	}
	if os.SameFile(m.st, now) {
		m.st = now
		w.armed[p] = m
	}
	return true
}

func (t *watchTree) forget(p string) {
	for _, k := range t.kids[p] {
		t.forget(k)
	}
	delete(t.kids, p)
	delete(t.has, p)
}

// treeDue: may the repository be touched for the files changed since the last touch; otherwise it is asked again when the time comes.
// changed: some of them only now.
func (s *server) treeDue(changed bool) bool {
	t := &s.watch.tree
	s.repo.mu.Lock()
	rev, seen := s.repo.info.rev, s.repo.seen
	s.repo.mu.Unlock()
	since := time.Since(t.at)
	if rev != t.rev || !seen || time.Since(t.last) > watchDull { // the last one: all was quiet for a while
		t.dull = 0
	}
	if changed {
		t.last = time.Now()
	}
	if t.dull >= watchDullAfter && since < watchDull {
		s.watchKick(watchDull - since)
		return false
	}
	t.owed, t.at, t.rev = false, time.Now(), rev
	t.dull++
	return true
}

// watchWhole: everything the state of the repository of dir depends on is watched, nobody has to ask by a timer.
func (s *server) watchWhole(dir string) bool {
	s.watch.mu.Lock()
	defer s.watch.mu.Unlock()
	return s.watch.whole != "" && s.watch.whole == dir
}

// linkedTree: dir is a work tree made by "git worktree add"; to the repository around it, it is no content.
func linkedTree(dir string) bool {
	b, err := os.ReadFile(filepath.Join(dir, ".git"))
	if err != nil {
		return false
	}
	own := strings.TrimSpace(strings.TrimPrefix(strings.TrimSpace(string(b)), "gitdir:"))
	return filepath.Base(filepath.Dir(filepath.FromSlash(own))) == "worktrees"
}
