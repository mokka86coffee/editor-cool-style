// The state of the opened repository, kept in one place: who may have changed it says repoTouch, one "git status" finds out whether it did,
// and the page hears the event "repo" only when it is another one.
package main

import (
	"crypto/sha256"
	"encoding/hex"
	"encoding/json"
	"fmt"
	"os"
	"path/filepath"
	"strings"
	"sync"
	"time"
)

// repoPause gathers a burst of touches into one check.
const repoPause = 150 * time.Millisecond

// repoState is what the page has been told about the repository of the opened folder.
type repoState struct {
	run sync.Mutex // held over a whole check: one at a time, so an older answer never replaces a newer one

	mu    sync.Mutex  // over the fields below, for assignments only
	seen  bool        // the page is in the session and on the screen; while it is not, nothing is checked
	dirty bool        // touched since the last check began
	armed bool        // the timer of the next check is set
	timer *time.Timer // that timer
	hold  int         // commands going on that change it step by step: repoHold
	began time.Time   // when the check began whose answer is remembered; zero when git gave none
	info  repoInfo    // info.rev is 0 until the first check
}

type repoInfo struct {
	rev    uint64 // grows when sig changes, and only then
	frev   uint64 // the rev at which the changed files (fsig) last became other ones
	sig    string // everything the page shows: the folder, the branch line, the operation, the stash, fsig
	fsig   string // the entries of git status with the size and the time of each file
	root   string
	oid    string // the commit of HEAD, "(initial)" before the first one, "" without a repository
	files  int
	watch  bool           // the system tells of every change (watchWhole); without it the page asks for the branch every few seconds
	branch map[string]any // the answer of the command "branch"; never changed once made
}

// repoOps are the commands after which the repository may be another one. What runs in the terminal and in the commit window (gitprep,
// gitpush) touches it at its own end: term.go and termlink.go.
var repoOps = map[string]bool{"save": true, "gitstage": true, "gitfetch": true, "gitbranchdel": true, "gitpushdel": true}

// repoTouch says that the repository may have changed: a check follows shortly, or when the page is seen again. It takes no lock of a
// socket and never waits for git.
func (s *server) repoTouch() { s.repoTouchAt(time.Now()) }

// repoTouchAt is repoTouch for a change that had happened by then: a check that began later has seen it already.
func (s *server) repoTouchAt(at time.Time) {
	s.repo.mu.Lock()
	defer s.repo.mu.Unlock()
	if at.Before(s.repo.began) {
		return
	}
	s.repo.dirty = true
	s.repoArm()
}

// repoArm sets the timer when there is something to check and someone to tell. Called under repo.mu.
func (s *server) repoArm() {
	r := &s.repo
	if !r.dirty || !r.seen || r.armed || r.hold > 0 {
		return
	}
	r.armed = true
	r.timer = time.AfterFunc(repoPause, func() {
		r.mu.Lock()
		r.armed = false
		r.mu.Unlock()
		if len(s.sessionConns()) == 0 { // the next hello touches again
			return
		}
		s.repoCheck(s.rootDir(), false)
	})
}

// repoHold puts the checks off until the returned function is called, and the pause after it: one check sees all that a command does.
func (s *server) repoHold() (release func()) {
	s.repo.mu.Lock()
	defer s.repo.mu.Unlock()
	s.repo.hold++
	if s.repo.armed && s.repo.timer.Stop() {
		s.repo.armed = false
	}
	return func() {
		s.repo.mu.Lock()
		defer s.repo.mu.Unlock()
		s.repo.hold--
		s.repoArm()
	}
}

// repoSeen: the page is on the screen (hello, "seen"), or no longer is.
func (s *server) repoSeen(on bool) {
	s.repo.mu.Lock()
	defer s.repo.mu.Unlock()
	s.repo.seen = on
	s.repoArm()
}

// repoForget: another folder is opened. The next check tells its state whatever it is.
func (s *server) repoForget() {
	s.repo.mu.Lock()
	defer s.repo.mu.Unlock()
	s.repo.began = time.Time{}
	s.repo.info = repoInfo{rev: s.repo.info.rev, frev: s.repo.info.frev}
}

// repoCheck asks git once and, when the state is another one, sends the event "repo" to the sockets of the session. Without force it does
// nothing if a check that began after the last touch has already answered it. The answer is the state of dir; it is remembered only while
// dir is the opened folder and the page is seen. Never call it under c.mu: it waits for git.
func (s *server) repoCheck(dir string, force bool) repoInfo {
	r := &s.repo
	r.run.Lock()
	defer r.run.Unlock()
	r.mu.Lock()
	if !force && (!r.dirty || !r.seen) {
		defer r.mu.Unlock()
		return r.info
	}
	was := r.dirty
	r.dirty = false // before git runs: a touch from now on asks for one more check
	r.mu.Unlock()

	began := time.Now()
	now := repoRead(dir)
	if now.watch = s.watchWhole(dir); now.watch {
		now.sig += " watch"
	}

	r.mu.Lock()
	if !r.seen || dir != s.rootDir() {
		r.dirty = r.dirty || was
		s.repoArm()
		r.mu.Unlock()
		return now
	}
	if r.began = began; now.oid == "" { // git did not answer
		r.began = time.Time{}
	}
	old := r.info
	if now.sig == old.sig {
		r.mu.Unlock()
		return old
	}
	now.rev, now.frev = old.rev+1, old.frev
	if now.fsig != old.fsig || now.root != old.root {
		now.frev = now.rev
	}
	r.info = now
	r.mu.Unlock()
	for _, c := range s.sessionConns() {
		s.repoPush(c)
	}
	return now
}

// repoRev is the rev of the remembered state of dir, 0 when there is none.
func (s *server) repoRev(dir string) uint64 {
	s.repo.mu.Lock()
	defer s.repo.mu.Unlock()
	if s.repo.info.root != dir {
		return 0
	}
	return s.repo.info.rev
}

// repoSettle makes the check that is due now instead of after its pause and
// names the state: what is read next is no older than this rev, so the event
// of it has nothing new for the reader. While a command holds the checks off
// (repoHold) none is made, and the rev is the last one known.
func (s *server) repoSettle(dir string) uint64 {
	s.repo.mu.Lock()
	held := s.repo.hold > 0
	s.repo.mu.Unlock()
	if !held {
		s.repoCheck(dir, false)
	}
	return s.repoRev(dir)
}

// withRev puts the rev into the answer of gitchanges.
func withRev(m map[string]any, rev uint64) map[string]any {
	m["rev"] = rev
	return m
}

// repoPush sends the event "repo" to one socket beside the check, so a page that has stopped reading holds up only itself: when it reads
// again it hears the last state, not every one it missed.
func (s *server) repoPush(c *conn) {
	c.mu.Lock()
	defer c.mu.Unlock()
	if c.repoMiss = c.repoBusy; c.repoBusy {
		return
	}
	c.repoBusy = true
	go func() {
		for {
			s.repo.mu.Lock()
			now := s.repo.info
			s.repo.mu.Unlock()
			var err error
			if now.root != "" { // forgotten meanwhile: the check of the new folder sends its own
				ev := map[string]any{"ev": "repo", "dir": s.display(now.root)}
				now.tell(ev)
				err = c.push(ev)
			}
			c.mu.Lock()
			if err != nil || !c.repoMiss {
				c.repoBusy, c.repoMiss = false, false
				c.mu.Unlock()
				return
			}
			c.repoMiss = false
			c.mu.Unlock()
		}
	}()
}

// repoTell adds the remembered state of dir to the answer of hello; nothing when there is none yet.
func (s *server) repoTell(dir string, m map[string]any) {
	s.repo.mu.Lock()
	now := s.repo.info
	s.repo.mu.Unlock()
	if now.rev > 0 && now.root == dir {
		now.tell(m)
	}
}

func (i repoInfo) tell(m map[string]any) {
	m["rev"], m["frev"], m["branch"], m["oid"], m["files"], m["watch"] = i.rev, i.frev, i.branch, i.oid, i.files, i.watch
}

// repoRead looks at the repository of dir: one git process and a few stats.
func repoRead(dir string) repoInfo {
	i := repoInfo{root: dir}
	st := gitStatusOf(dir)
	if st == nil { // not a repository, no git binary, or it failed: at least the branch name
		name, detached := gitBranch(dir)
		i.branch = map[string]any{"branch": name, "detached": detached}
	} else {
		i.branch, i.oid, i.files = st.branch, st.oid, len(st.paths)
		i.branch["gitop"] = gitOp(dir)
		h := sha256.New()
		top := workTop(dir)
		for _, e := range st.entries {
			fmt.Fprintf(h, "%s\x00", e)
		}
		for _, p := range st.paths { // an edit of a file that was changed already: only its size and time tell
			if f, err := os.Lstat(filepath.Join(top, filepath.FromSlash(p))); err == nil {
				fmt.Fprintf(h, "%d %d\x00", f.Size(), f.ModTime().UnixNano())
			} else {
				_, _ = h.Write([]byte("-\x00"))
			}
		}
		i.fsig = hex.EncodeToString(h.Sum(nil))
	}
	b, _ := json.Marshal([]any{dir, i.branch, i.oid, i.fsig})
	i.sig = string(b)
	return i
}

// workTop is the folder of the work tree dir is in, without a git process; git status names files from it.
func workTop(dir string) string {
	mark := gitRepoMark(dir)
	for mark != "" {
		up := filepath.Dir(dir)
		if up == dir || gitRepoMark(up) != mark {
			break
		}
		dir = up
	}
	return dir
}

// gitState is one answer of git status.
type gitState struct {
	branch  map[string]any // branch, detached, flags, ahead, behind, upstream
	oid     string
	entries []string // the lines of the changed files as git wrote them, the old name of a renamed one after it
	paths   []string // the changed files, from the top of the work tree
}

// nestedRepo tells whether an untracked entry of "git status
// --untracked-files=all" or "git ls-files -o" is a repository or a work tree
// inside this one ("git worktree add .claude/worktrees/x"): git does not look
// into it and names the folder, with a slash at the end; any other new folder
// comes as its files. It is not a changed file of the project.
func nestedRepo(entry string) bool { return strings.HasSuffix(entry, "/") }

// parseStatus reads "git status --porcelain=v2 --branch -z" into the marks of gitStatus (git.go).
func parseStatus(out string, stash func() bool) *gitState {
	st := &gitState{}
	var branch string
	var ahead, behind int
	var upstream bool // git writes branch.ab only when the upstream is set and its ref is there
	var conflict, deleted, renamed, modified, staged, untracked bool
	name := func(ln string, fields int) { // the path stands after so many fields and may have spaces
		if f := strings.SplitN(ln, " ", fields+1); len(f) == fields+1 {
			st.paths = append(st.paths, f[fields])
		}
	}
	toks := strings.Split(out, "\x00")
	for i := 0; i < len(toks); i++ {
		ln := toks[i]
		if strings.HasPrefix(ln, "? ") && nestedRepo(ln) {
			continue
		}
		if ln != "" && ln[0] != '#' {
			st.entries = append(st.entries, ln)
		}
		switch {
		case strings.HasPrefix(ln, "# branch.head "):
			branch = ln[len("# branch.head "):]
		case strings.HasPrefix(ln, "# branch.oid "):
			st.oid = ln[len("# branch.oid "):]
		case strings.HasPrefix(ln, "# branch.ab "):
			upstream = true
			_, _ = fmt.Sscanf(ln[len("# branch.ab "):], "+%d -%d", &ahead, &behind)
		case strings.HasPrefix(ln, "u "):
			conflict = true
			name(ln, 10)
		case strings.HasPrefix(ln, "? "):
			untracked = true
			name(ln, 1)
		case (strings.HasPrefix(ln, "1 ") || strings.HasPrefix(ln, "2 ")) && len(ln) > 3:
			x, y := ln[2], ln[3]
			if ln[0] == '2' {
				renamed = true
				name(ln, 9)
				if i++; i < len(toks) { // the old name is a token of its own
					st.entries = append(st.entries, toks[i])
				}
			} else {
				name(ln, 8)
			}
			if x != '.' {
				staged = true
			}
			if y == 'M' || y == 'T' {
				modified = true
			}
			if x == 'D' || y == 'D' {
				deleted = true
			}
		}
	}
	detached := branch == "(detached)"
	if detached {
		branch = st.oid
		if len(branch) > 7 {
			branch = branch[:7]
		}
	}
	flags := ""
	for _, f := range []struct {
		on bool
		c  string
	}{{conflict, "="}, {stash(), "$"}, {deleted, "✘"}, {renamed, "»"}, {modified, "!"}, {staged, "+"}, {untracked, "?"}} {
		if f.on {
			flags += f.c
		}
	}
	st.branch = map[string]any{"branch": branch, "detached": detached, "flags": flags, "ahead": ahead, "behind": behind, "upstream": upstream}
	return st
}
