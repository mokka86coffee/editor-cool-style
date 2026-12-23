package main

import (
	"bufio"
	"net"
	"os"
	"path/filepath"
	"runtime"
	"sync"
	"testing"
	"time"
)

// watchEnv is repoEnv with everything committed and the page's hello said; next waits for an event of that kind and returns how long it took.
func watchEnv(t *testing.T) (s *server, c *conn, dir string, sh func(string), do func(op, path string), next func(kind string) (map[string]any, time.Duration)) {
	t.Helper()
	s, c, page, dir, sh := repoEnv(t)
	t.Cleanup(func() { watchEnd(t, s, c) })
	sh("mkdir -p d/e && echo 1 > d/e/f.txt && ln -s d/e/f.txt link.txt && git add . && git commit -qm two")
	events := make(chan map[string]any, 256)
	go func() {
		for {
			ev, err := page.next()
			if err != nil {
				return
			}
			events <- ev
		}
	}()
	do = func(op, path string) {
		t.Helper()
		if r := s.handle(c, &request{Op: op, Path: path, Root: s.display(s.rootDir()), Sid: "x"}); r["ok"] != true {
			t.Fatalf("%s %s: %v", op, path, r)
		}
	}
	next = func(kind string) (map[string]any, time.Duration) {
		t.Helper()
		at, late := time.Now(), time.After(10*time.Second)
		for {
			select {
			case ev := <-events:
				if ev["ev"] == kind {
					return ev, time.Since(at)
				}
			case <-late:
				t.Fatalf("no event %q", kind)
			}
		}
	}
	s.repoSeen(true) // not hello: it would start the services of the folder
	s.repoTouch()
	s.watchKick(0)
	next("repo")
	return
}

// watchSoon is "at once" on a loaded machine; the real figures are those of .claude/tests/meter/watch.py.
const watchSoon = 3 * time.Second

// watchCalm waits until nothing is on its way; the next event is the first one again. A check that never ends fails the test.
func watchCalm(t *testing.T, s *server) {
	t.Helper()
	free := func(mu *sync.Mutex) bool {
		ok := mu.TryLock()
		if ok {
			mu.Unlock()
		}
		return ok
	}
	for end := time.Now().Add(15 * time.Second); time.Now().Before(end); {
		time.Sleep(2 * watchSettle)
		s.watch.mu.Lock()
		busy := s.watch.timer != nil
		s.watch.last = time.Time{}
		s.watch.mu.Unlock()
		s.repo.mu.Lock() // a git process of a check holds descriptors too
		busy = busy || s.repo.armed || s.repo.dirty && s.repo.seen && len(s.sessionConns()) > 0
		s.repo.mu.Unlock()
		if !busy && free(&s.watch.run) && free(&s.repo.run) {
			return
		}
	}
	t.Fatal("the watcher does not come to rest")
}

// Whatever way a file is written, removed or put back, and whichever folder on its path moves, the page hears it once and soon.
func TestWatchEveryWayAFileChanges(t *testing.T) {
	s, _, _, sh, do, next := watchEnv(t)
	do("open", "d/e/f.txt")
	for _, x := range []struct{ line, ev string }{
		{"echo 2 >> d/e/f.txt", "changed"},
		{"echo 3 > t && mv t d/e/f.txt", "changed"},
		{"echo 4 >> d/e/f.txt", "changed"}, // the new file is watched, not the one it replaced
		{"rm d/e/f.txt", "gone"},
		{"echo 5 > d/e/f.txt", "changed"},
		{"echo 6 >> d/e/f.txt", "changed"},
		{"mv d d2 && mkdir -p d/e && echo 7 > d/e/f.txt", "changed"}, // another folder in its place
		{"echo 8 >> d/e/f.txt", "changed"},
		{"git stash -q", "changed"},
	} {
		watchCalm(t, s)
		sh(x.line)
		if ev, took := next(x.ev); ev["path"] != "d/e/f.txt" || took > watchSoon {
			t.Errorf("%s: %v after %v", x.line, ev, took)
		}
	}
	do("close", "d/e/f.txt")
	do("open", "link.txt")
	for _, x := range []struct{ line, ev string }{{"echo 2 >> d/e/f.txt", "changed"}, {"rm d/e/f.txt", "gone"}, {"echo 3 > d/e/f.txt", "changed"}, {"echo 44 > t && ln -sf t link.txt", "changed"}} {
		watchCalm(t, s)
		sh(x.line)
		if ev, took := next(x.ev); ev["path"] != "link.txt" || took > watchSoon {
			t.Errorf("link, %s: %v after %v", x.line, ev, took)
		}
	}
}

// What git does outside the page arrives as the event "repo", in a plain repository and in a linked worktree.
func TestWatchGitFolder(t *testing.T) {
	if runtime.GOOS == "windows" {
		t.Skip("the system is not asked there")
	}
	s, _, dir, sh, _, next := watchEnv(t)
	sh("git init -q --bare .git/far.git && git remote add far .git/far.git && git push -q -u far main && git worktree add -q ../wt -b wt")
	t.Cleanup(func() { os.RemoveAll(filepath.Join(dir, "..", "wt")) })
	steps := func(at string, lines ...string) {
		for _, line := range lines {
			watchCalm(t, s)
			rev := s.repoCheck(s.rootDir(), true).rev // what came before does not count
			sh("cd " + at + " && " + line)
			for {
				ev, took := next("repo")
				if ev["rev"].(float64) <= float64(rev) {
					continue
				}
				if took > watchSoon {
					t.Errorf("%s: %s: after %v", at, line, took)
				}
				break
			}
		}
	}
	steps(".", "git commit -q --allow-empty -m e", "git push -q far main", "git checkout -q -b t", "echo 9 >> a.txt && git add a.txt", "git reset -q --hard")
	wt, _ := filepath.EvalSymlinks(filepath.Join(dir, "..", "wt"))
	s.mu.Lock()
	s.root = wt
	s.mu.Unlock()
	s.repoForget()
	s.watchKick(0)
	next("repo")
	steps("../wt", "echo 9 >> a.txt && git add a.txt", "git commit -qm w", "git checkout -q -b w2")
}

// watchEnd lets the watched places go before the folder of the test is removed: the next test counts descriptors.
func watchEnd(t *testing.T, s *server, c *conn) {
	t.Helper()
	s.leave(c)
	watchCalm(t, s)
}

func openFds(t *testing.T) int {
	t.Helper()
	l, err := os.ReadDir("/dev/fd")
	if err != nil {
		t.Skip(err)
	}
	return len(l)
}

// Closing a file, opening another folder and losing the socket each give back what was held for them.
func TestWatchGivesDescriptorsBack(t *testing.T) {
	s, c, dir, sh, do, _ := watchEnv(t)
	other, _ := filepath.EvalSymlinks(t.TempDir())
	s.roots[other] = true
	settle := func() int {
		watchCalm(t, s)
		s.watch.run.Lock()
		defer s.watch.run.Unlock()
		if runtime.GOOS == "darwin" && len(s.watch.byID) != len(s.watch.armed) {
			t.Errorf("%d places, %d descriptors", len(s.watch.armed), len(s.watch.byID))
		}
		return len(s.watch.armed)
	}
	places, fds := settle(), openFds(t)
	if places == 0 {
		t.Fatal("nothing is watched")
	}
	same := func(what string, wantPlaces, wantFds int) {
		t.Helper()
		p, f := settle(), openFds(t)
		for end := time.Now().Add(5 * time.Second); (p != wantPlaces || f != wantFds) && time.Now().Before(end); { // others in the process may still be closing theirs
			p, f = settle(), openFds(t)
		}
		if p != wantPlaces || f > wantFds {
			t.Errorf("%s: %d places, %d descriptors, want %d and %d", what, p, f, wantPlaces, wantFds)
		}
	}
	for i := 0; i < 3; i++ {
		do("open", "a.txt")
		do("open", "d/e/f.txt")
		want := places // the work tree is watched whole
		if !watchFiles {
			want += 2
		}
		if p := settle(); p != want {
			t.Errorf("two files open: %d places, want %d", p, want)
		}
		sh("echo 1 > t && mv t a.txt; rm d/e/f.txt; echo 1 > d/e/f.txt")
		do("close", "a.txt")
		do("close", "d/e/f.txt")
		same("files closed", places, fds)
	}
	do("open", "a.txt")
	settle()
	s.mu.Lock() // chroot without its services
	s.root = other
	s.mu.Unlock()
	s.watchKick(0)
	if runtime.GOOS == "darwin" {
		same("another folder", 1, fds-places+1)
	}
	s.mu.Lock()
	s.root = dir
	s.mu.Unlock()
	s.leave(c)
	if runtime.GOOS == "darwin" {
		same("no socket", 0, fds-places)
	}
}

// Where the system tells nothing, the open files are looked at once a second, and only while there are any.
func TestWatchTicksWithoutTheSystem(t *testing.T) {
	s, _, _, sh, do, next := watchEnv(t)
	watchCalm(t, s)
	s.watch.run.Lock()
	for p := range s.watch.armed {
		s.watch.drop(p)
	}
	s.watch.noSys = true
	s.watch.run.Unlock()
	do("open", "a.txt")
	for _, x := range []struct{ line, ev string }{{"echo 2 >> a.txt", "changed"}, {"rm a.txt", "gone"}, {"echo 3 > a.txt", "changed"}} {
		sh(x.line)
		if ev, took := next(x.ev); ev["path"] != "a.txt" || took > watchTick+watchSoon {
			t.Errorf("%s: %v after %v", x.line, ev, took)
		}
	}
	do("close", "a.txt")
	time.Sleep(watchTick + watchSettle)
	s.watch.mu.Lock()
	defer s.watch.mu.Unlock()
	if s.watch.timer != nil {
		t.Error("still ticking with no file open")
	}
}

// A page that has stopped reading holds up nobody else, and hears the last state when it reads again.
func TestWatchStuckPage(t *testing.T) {
	s, _, dir, sh, do, next := watchEnv(t)
	srvEnd, pageEnd := net.Pipe()
	t.Cleanup(func() { srvEnd.Close(); pageEnd.Close() })
	stuck := &conn{srv: s, nc: srvEnd, rw: bufio.NewReadWriter(bufio.NewReader(srvEnd), bufio.NewWriter(srvEnd)), watch: map[string]watched{}}
	do("open", "a.txt")
	s.open(stuck, &request{Path: "a.txt"}, dir)
	watchCalm(t, s)
	s.repoSeen(false) // the event "repo" is not what is tested
	s.ses.Lock()
	s.sesConns[stuck] = true
	s.ses.Unlock()
	t.Cleanup(func() { s.leave(stuck); srvEnd.Close() })
	for i := 0; i < 3; i++ {
		sh("echo 2 >> a.txt")
		if _, took := next("changed"); took > watchSoon {
			t.Errorf("edit %d: after %v", i, took)
		}
	}
	st, _ := os.Stat(filepath.Join(dir, "a.txt"))
	page := &rawWS{nc: pageEnd, br: bufio.NewReader(pageEnd)}
	for {
		if ev := page.recv(t); ev["mtime"] == float64(mtimeMs(st)) {
			break
		}
	}
}

// A pipe in the place of an open file is not waited for.
func TestWatchPipeInPlaceOfFile(t *testing.T) {
	_, _, _, sh, do, next := watchEnv(t)
	do("open", "a.txt")
	do("open", "b.txt")
	sh("rm a.txt && mkfifo a.txt")
	next("changed")
	sh("echo 2 >> b.txt")
	for {
		if ev, _ := next("changed"); ev["path"] == "b.txt" {
			break
		}
	}
	sh("rm a.txt && echo 3 > a.txt")
	next("changed")
}
