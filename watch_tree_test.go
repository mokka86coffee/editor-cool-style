package main

import (
	"bufio"
	"fmt"
	"net"
	"os"
	"os/exec"
	"path/filepath"
	"runtime"
	"strings"
	"syscall"
	"testing"
	"time"
)

// countingGit makes a git that writes the arguments of each run to log, one line a run; it is found by whoever has bin first in PATH.
// It has run once already: macOS examines a new script at its first start, one at a time for the whole machine, and on a loaded one that
// takes seconds, up to the limit of 6 s in git (git.go).
func countingGit(t *testing.T) (bin, log string) {
	t.Helper()
	real, _ := exec.LookPath("git")
	bin = t.TempDir()
	log = filepath.Join(bin, "log")
	git := filepath.Join(bin, "git")
	if err := os.WriteFile(git, []byte("#!/bin/sh\necho \"$*\" >> '"+log+"'\nexec '"+real+"' \"$@\"\n"), 0o755); err != nil {
		t.Fatal(err)
	}
	if out, err := exec.Command(git, "--version").CombinedOutput(); err != nil {
		t.Fatalf("the counting git: %v %s", err, out)
	}
	_ = os.Remove(log)
	return bin, log
}

// statusRuns puts a counting git first in PATH; the returned function says how many "git status" ran since the last call.
func statusRuns(t *testing.T) func() int {
	t.Helper()
	bin, log := countingGit(t)
	t.Setenv("PATH", bin+string(os.PathListSeparator)+os.Getenv("PATH"))
	return func() int {
		b, _ := os.ReadFile(log)
		_ = os.Remove(log)
		return strings.Count(string(b), "--porcelain=v2")
	}
}

// Files nobody has open: whatever another program does to them, the page hears the new state soon and once, and nothing asks by a timer.
func TestWatchWorkTree(t *testing.T) {
	s, _, dir, sh, _, next := watchEnv(t)
	watchCalm(t, s)
	if !s.watchWhole(dir) {
		t.Fatal("the work tree is not watched")
	}
	runs := statusRuns(t)
	for _, x := range []struct {
		line  string
		files float64 // changed files after it
	}{
		{"echo 2 >> b.txt", 1},
		{"echo 3 >> b.txt", 1}, // changed already
		{"echo 1 > new.txt", 2},
		{"mkdir -p n/m/k && echo 1 > n/m/k/f.txt", 3}, // a file in a new folder nobody has ignored
		{"echo 2 >> n/m/k/f.txt", 3},
		{"echo 9 > n/m/t && mv n/m/t n/m/k/f.txt", 3},
		{"echo 10 >> n/m/k/f.txt", 3}, // the new file is watched, not the one it replaced
		{"mv n n2 && echo 11 >> n2/m/k/f.txt", 3},
		{"echo 12 >> n2/m/k/f.txt", 3},
		{"rm -r n2 new.txt", 1},
		{"rm d/e/f.txt", 2},
		{"git checkout -q d/e/f.txt", 1},
		{"echo 13 >> d/e/f.txt", 2},
		{"git add -A && git commit -qm three", 0},
	} {
		watchCalm(t, s)
		runs()
		sh(x.line)
		ev, took := next("repo")
		for ev["files"] != x.files && took < watchSoon {
			var more time.Duration
			ev, more = next("repo")
			took += more
		}
		if ev["files"] != x.files || ev["watch"] != true || took > watchSoon {
			t.Errorf("%s: %v after %v", x.line, ev, took)
		}
		watchCalm(t, s)
		if n := runs(); n > 2 {
			t.Errorf("%s: %d git status, want 2 at most", x.line, n)
		}
	}
	time.Sleep(3 * time.Second)
	if n := runs(); n != 0 {
		t.Errorf("at rest: %d git status, want 0", n)
	}
}

// What git does not count as content costs nothing; a log it ignores costs no more than the old question every few seconds.
func TestWatchWorkTreeNoise(t *testing.T) {
	s, _, dir, sh, _, next := watchEnv(t)
	sh("echo '*.log' > .gitignore && mkdir -p node_modules/x && git add .gitignore && git commit -qm log && git worktree add -q wt -b wt && echo 1 > x.log")
	watchCalm(t, s)
	runs := statusRuns(t)
	sh("echo 1 > node_modules/x/a; echo 1 > wt/a.txt")
	time.Sleep(time.Second)
	watchCalm(t, s)
	if n := runs(); n != 0 {
		t.Errorf("node_modules and another work tree: %d git status, want 0", n)
	}
	for end := time.Now().Add(14 * time.Second); time.Now().Before(end); time.Sleep(50 * time.Millisecond) {
		f, err := os.OpenFile(filepath.Join(dir, "x.log"), os.O_APPEND|os.O_WRONLY, 0)
		if err != nil {
			t.Fatal(err)
		}
		fmt.Fprintln(f, "line")
		f.Close()
	}
	if n := runs(); n < 1 || n > watchDullAfter+4 {
		t.Errorf("a log growing for 14 s: %d git status", n)
	}
	sh("echo 5 >> b.txt")
	if ev, took := next("repo"); took > watchDull+watchSoon {
		t.Errorf("an edit beside the log: %v after %v", ev, took)
	}
}

// Too many files, or submodules: the page is told to ask by itself, and nothing is held for the work tree.
func TestWatchWorkTreeNot(t *testing.T) {
	most, again := watchMost, watchAgain
	t.Cleanup(func() { watchMost, watchAgain = most, again })
	s, _, dir, sh, _, next := watchEnv(t)
	watchCalm(t, s)
	s.watch.run.Lock()
	watchMost = len(s.watch.tree.has)
	s.watch.run.Unlock()
	places := func() int {
		watchCalm(t, s)
		s.watch.run.Lock()
		defer s.watch.run.Unlock()
		if runtime.GOOS == "darwin" && len(s.watch.byID) != len(s.watch.armed) {
			t.Errorf("%d places, %d descriptors", len(s.watch.armed), len(s.watch.byID))
		}
		return len(s.watch.armed) - len(s.watch.git)
	}
	sh("mkdir more")
	for {
		if ev, _ := next("repo"); ev["watch"] == false {
			break
		}
	}
	if n := places(); n > 3 || s.watchWhole(dir) { // the root, what is above it
		t.Errorf("over the limit: %d places", n)
	}
	sh("rmdir more") // it would fit again, but it was tried a moment ago
	watchCalm(t, s)
	if s.watchWhole(dir) {
		t.Error("tried again at once")
	}
	s.watch.run.Lock()
	watchAgain = 0
	s.watch.run.Unlock()
	s.watchKick(0) // as the next hello, save or commit does
	if ev, _ := next("repo"); ev["watch"] != true {
		t.Errorf("under the limit again: %v", ev)
	}
	watchCalm(t, s)
	sh("echo > .gitmodules")
	for {
		if ev, _ := next("repo"); ev["watch"] == false {
			break
		}
	}
}

// A folder renamed or moved is counted once: what left its old place makes room for the new one, whichever of the two folders is looked at first.
func TestWatchWorkTreeRename(t *testing.T) {
	most := watchMost
	t.Cleanup(func() { watchMost = most })
	s, _, dir, sh, _, _ := watchEnv(t)
	sh("for i in 1 2 3 4 5 6 7 8 9; do mkdir -p big/$i && echo 1 > big/$i/f.txt; done; mkdir o && echo 1 > o/f.txt; git add . && git commit -qm big")
	watchCalm(t, s)
	s.watch.run.Lock()
	had := len(s.watch.tree.has)
	watchMost = had + 2
	s.watch.run.Unlock()
	for _, line := range []string{"mv big big2", "mv big2 d/big", "mv d/big o/big", "mv o/big d/big", "mv d/big o/big", "mv o/big d/e/big", "mv d/e/big big",
		"mkdir x && mv big x/big && mv x/big big && rmdir x"} {
		sh(line)
		watchCalm(t, s)
		s.watch.run.Lock()
		n := len(s.watch.tree.has)
		s.watch.run.Unlock()
		if !s.watchWhole(dir) || n != had {
			t.Fatalf("%s: watched %v, %d places, want %d", line, s.watchWhole(dir), n, had)
		}
	}
}

// A folder that cannot be listed although it is there (no free descriptors) is not an empty one: the page is told to ask by itself.
// One that is gone or closed to us is no such failure.
func TestWatchWorkTreeUnlisted(t *testing.T) {
	again, list := watchAgain, readDir
	t.Cleanup(func() { watchAgain, readDir = again, list })
	s, _, dir, sh, _, next := watchEnv(t)
	watchCalm(t, s)
	set := func(err error) {
		s.watch.run.Lock()
		defer s.watch.run.Unlock()
		readDir = list
		if err != nil {
			readDir = func(p string) ([]os.DirEntry, error) {
				if p == filepath.Join(dir, "d", "e") {
					return nil, &os.PathError{Op: "open", Path: p, Err: err}
				}
				return list(p)
			}
		}
	}
	for i, err := range []error{syscall.ENOENT, syscall.EACCES} {
		set(err)
		sh(fmt.Sprintf("echo 1 > d/e/new%d", i))
		watchCalm(t, s)
		if !s.watchWhole(dir) {
			t.Fatalf("%v: the work tree is not watched any more", err)
		}
	}
	set(syscall.EMFILE)
	sh("echo 1 > d/e/new3")
	watchCalm(t, s)
	if s.watchWhole(dir) {
		t.Fatal("no descriptors: the page still believes that everything is watched")
	}
	set(nil)
	s.watch.run.Lock()
	watchAgain = 0
	s.watch.run.Unlock()
	s.watchKick(0)
	watchCalm(t, s)
	if !s.watchWhole(dir) {
		t.Fatal("not watched again")
	}
	sh("echo 1 > d/e/new4")
	for {
		if ev, _ := next("repo"); ev["files"] == 4.0 && ev["watch"] == true {
			break
		}
	}
}

// A page that has stopped reading does not keep the event "repo" from the others, and hears the last state when it reads again.
func TestRepoStuckPage(t *testing.T) {
	s, _, page, dir, sh := repoEnv(t)
	srvEnd, pageEnd := net.Pipe()
	t.Cleanup(func() { srvEnd.Close(); pageEnd.Close() })
	stuck := &conn{srv: s, nc: srvEnd, rw: bufio.NewReadWriter(bufio.NewReader(srvEnd), bufio.NewWriter(srvEnd)), watch: map[string]watched{}}
	s.sesConns[stuck] = true
	s.repoSeen(true)
	events := make(chan map[string]any, 16)
	go func() {
		for {
			ev, err := page.next()
			if err != nil {
				return
			}
			events <- ev
		}
	}()
	for i := 1; i <= 4; i++ {
		sh("echo 2 >> b.txt")
		done := make(chan bool)
		go func() { s.repoCheck(dir, true); close(done) }()
		select {
		case <-done:
		case <-time.After(5 * time.Second):
			t.Fatalf("check %d waits for the page that does not read", i)
		}
		select {
		case ev := <-events:
			if ev["rev"] != float64(i) {
				t.Errorf("check %d: %v", i, ev)
			}
		case <-time.After(5 * time.Second):
			t.Fatalf("check %d: the other page heard nothing", i)
		}
	}
	late := &rawWS{nc: pageEnd, br: bufio.NewReader(pageEnd)}
	if a, b := late.recv(t), late.recv(t); a["rev"] == b["rev"] || b["rev"] != 4.0 {
		t.Errorf("reads again: %v, then %v", a["rev"], b["rev"])
	}
}

// A save is one check, made after it: the temporary file is never told, however long the disk takes.
func TestWatchHoldsDuringSave(t *testing.T) {
	s, _, _, sh, _, next := watchEnv(t)
	watchCalm(t, s)
	runs := statusRuns(t)
	release := s.watchHold()
	sh("echo 1 > .beacon-1")
	time.Sleep(3 * watchSettle)
	if n := runs(); n != 0 {
		t.Errorf("in the middle of a save: %d git status, want 0", n)
	}
	sh("mv .beacon-1 b.txt && echo 2 >> b.txt")
	release()
	if ev, took := next("repo"); ev["files"] != 1.0 || took > watchSoon {
		t.Errorf("after the save: %v after %v", ev, took)
	}
	watchCalm(t, s)
	time.Sleep(watchGap)
	if n := runs(); n != 1 {
		t.Errorf("a save: %d git status, want 1", n)
	}
}

// git reads a file whose time is not older than its index again at every status; the system tells of the reading of a large one as of a
// change of its attributes. That is no change: our own check must not wake the next one.
func TestWatchOwnCheckWakesNothing(t *testing.T) {
	s, _, dir, sh, _, next := watchEnv(t)
	if err := os.WriteFile(filepath.Join(dir, "big.txt"), []byte(strings.Repeat("line\n", 40000)), 0o644); err != nil {
		t.Fatal(err)
	}
	sh("touch -t 203001010000 big.txt && git add big.txt && git commit -qm big")
	watchCalm(t, s)
	runs := statusRuns(t)
	s.repoTouch()
	time.Sleep(6 * time.Second)
	if n := runs(); n != 1 {
		t.Errorf("one touch: %d git status in 6 s, want 1", n)
	}
	sh("chmod +x big.txt") // a change of the attributes that git does show
	for {
		if ev, _ := next("repo"); ev["files"] == 1.0 { // the events of the commit may come first
			break
		}
	}
}
