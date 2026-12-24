package main

import (
	"bufio"
	"encoding/json"
	"io"
	"net"
	"os"
	"os/exec"
	"path/filepath"
	"strings"
	"testing"
	"time"
)

// repoEnv is a server with one repository, two committed files, one of them changed, and a page that has said hello.
func repoEnv(t *testing.T) (s *server, c *conn, page *rawWS, dir string, sh func(line string)) {
	t.Helper()
	unixOnly(t) // the steps are sh lines
	if _, err := exec.LookPath("git"); err != nil {
		t.Skip("no git")
	}
	for k, v := range map[string]string{"GIT_CONFIG_GLOBAL": "/dev/null", "GIT_CONFIG_NOSYSTEM": "1", "GIT_EDITOR": "true",
		"GIT_AUTHOR_NAME": "t", "GIT_AUTHOR_EMAIL": "t@t", "GIT_COMMITTER_NAME": "t", "GIT_COMMITTER_EMAIL": "t@t"} {
		t.Setenv(k, v)
	}
	dir, _ = filepath.EvalSymlinks(t.TempDir())
	sh = func(line string) {
		t.Helper()
		c := exec.Command("sh", "-c", line)
		c.Dir = dir
		if out, err := c.CombinedOutput(); err != nil {
			t.Fatalf("%s: %v %s", line, err, out)
		}
	}
	sh("git init -q -b main && echo 1 > a.txt && echo 1 > b.txt && git add . && git commit -qm one && echo 2 >> a.txt")
	srvEnd, pageEnd := net.Pipe()
	t.Cleanup(func() { srvEnd.Close(); pageEnd.Close() })
	c = &conn{nc: srvEnd, rw: bufio.NewReadWriter(bufio.NewReader(srvEnd), bufio.NewWriter(srvEnd)), watch: map[string]watched{}}
	s = &server{root: dir, roots: map[string]bool{dir: true}, sesID: "x", sesConns: map[*conn]bool{c: true}}
	c.srv = s
	page = &rawWS{nc: pageEnd, br: bufio.NewReader(pageEnd)}
	return
}

// The state grows by every change the page shows, and by nothing else.
func TestRepoRevGrowsOnlyOnChange(t *testing.T) {
	s, _, page, dir, sh := repoEnv(t)
	events := make(chan map[string]any, 64)
	go func() {
		for { // page.recv would fail the test when the pipe closes at its end
			var h [4]byte
			if _, err := io.ReadFull(page.br, h[:2]); err != nil {
				return
			}
			n := int(h[1])
			if n == 126 {
				if _, err := io.ReadFull(page.br, h[2:]); err != nil {
					return
				}
				n = int(h[2])<<8 | int(h[3])
			}
			b, ev := make([]byte, n), map[string]any{}
			if _, err := io.ReadFull(page.br, b); err != nil || json.Unmarshal(b, &ev) != nil {
				return
			}
			events <- ev
		}
	}()
	s.repoSeen(true)
	rev := s.repoCheck(dir, true).rev
	if rev != 1 {
		t.Fatalf("first rev %d", rev)
	}
	if ev := <-events; ev["ev"] != "repo" || ev["rev"] != 1.0 || ev["branch"].(map[string]any)["branch"] != "main" || ev["files"] != 1.0 {
		t.Fatalf("event %v", ev)
	}
	for _, x := range []struct {
		line        string
		rev, files_ bool // another state; other changed files
	}{
		{"ls", false, false}, {"git status", false, false},
		{"touch new", true, true}, {"ls", false, false},
		{"echo x >> a.txt", true, true},
		{"mkdir -p 'd d' && echo 1 > 'd d/new file'", true, true},
		{"echo 22 >> 'd d/new file'", true, true},
		{"git add a.txt", true, true},
		{"git commit -qam x", true, true}, {"ls", false, false},
		{"echo y >> a.txt", true, true}, {"git stash -q", true, true}, {"git stash pop -q", true, true}, {"git checkout -q a.txt", true, true},
		{"git checkout -qb t", true, false},
		{"echo t > t.txt && git add t.txt && git commit -qm t", true, false},
		{"git checkout -q main", true, false}, {"git merge -q --no-ff t", true, false},
		{"git branch other", false, false},
		{"git mv b.txt c.txt", true, true}, {"echo z >> c.txt", true, true},
		{"git reset -q --hard HEAD~1", true, true},
		{"git init -q --bare .git/far.git && git remote add far .git/far.git", false, false},
		{"git push -q -u far main", true, false}, {"ls", false, false}, // an upstream with nothing ahead or behind
		{"git branch -q --unset-upstream", true, false},
	} {
		was := s.repo.info
		sh(x.line)
		now := s.repoCheck(dir, true)
		if (now.rev == was.rev+1) != x.rev || (now.rev == was.rev) == x.rev {
			t.Errorf("%s: rev %d -> %d, want another: %v", x.line, was.rev, now.rev, x.rev)
		}
		if (now.frev != was.frev) != x.files_ {
			t.Errorf("%s: frev %d -> %d, want another: %v", x.line, was.frev, now.frev, x.files_)
		}
		if x.rev && now.rev != was.rev {
			if ev := <-events; ev["rev"] != float64(now.rev) || ev["oid"] != now.oid {
				t.Errorf("%s: event %v", x.line, ev)
			}
		}
	}
	select {
	case ev := <-events:
		t.Errorf("an event with no change: %v", ev)
	case <-time.After(50 * time.Millisecond):
	}
}

// A burst of touches is one git process; nothing runs for a hidden page, and one check answers for all of it when the page is back.
func TestRepoTouchGathers(t *testing.T) {
	s, c, page, dir, sh := repoEnv(t)
	real, _ := exec.LookPath("git")
	bin := t.TempDir()
	log := filepath.Join(bin, "log")
	if err := os.WriteFile(filepath.Join(bin, "git"), []byte("#!/bin/sh\necho \"$*\" >> '"+log+"'\nexec '"+real+"' \"$@\"\n"), 0o755); err != nil {
		t.Fatal(err)
	}
	s.repoSeen(true)
	go s.repoCheck(dir, true)
	page.recv(t)
	path := os.Getenv("PATH")
	runs := func(act func()) int {
		t.Helper()
		_ = os.Remove(log)
		t.Setenv("PATH", bin+string(os.PathListSeparator)+path)
		act()
		time.Sleep(4 * repoPause)
		t.Setenv("PATH", path)
		b, _ := os.ReadFile(log)
		return strings.Count(string(b), "\n")
	}
	if n := runs(func() {
		for i := 0; i < 20; i++ {
			s.repoTouch()
		}
	}); n != 1 {
		t.Errorf("20 touches: %d git, want 1", n)
	}
	if n := runs(func() { s.repoTouch(); s.repoCheck(dir, true) }); n != 1 {
		t.Errorf("a touch and the command branch right after it: %d git, want 1", n)
	}
	if res := s.handle(c, &request{Op: "seen"}); res["ok"] != true {
		t.Fatal(res)
	}
	sh("echo 3 >> a.txt")
	if n := runs(func() { s.repoTouch(); s.repoTouch() }); n != 0 {
		t.Errorf("hidden page: %d git, want 0", n)
	}
	got := make(chan map[string]any, 1)
	go func() { got <- page.recv(t) }()
	if n := runs(func() { s.handle(c, &request{Op: "seen", On: true}) }); n != 1 {
		t.Errorf("the page is back: %d git, want 1", n)
	}
	select {
	case ev := <-got:
		if ev["ev"] != "repo" || ev["rev"] != 2.0 {
			t.Errorf("the page is back: %v", ev)
		}
	default:
		t.Error("the page is back: no event")
	}
}

// hello carries the remembered state; another folder forgets it, and the next check tells the new one even when it looks the same.
func TestRepoHelloAndForget(t *testing.T) {
	s, _, page, dir, _ := repoEnv(t)
	m := map[string]any{}
	if s.repoTell(dir, m); len(m) != 0 {
		t.Errorf("before the first check: %v", m)
	}
	s.repoSeen(true)
	go s.repoCheck(dir, true)
	page.recv(t)
	if s.repoTell(dir, m); m["rev"] != uint64(1) || m["branch"].(map[string]any)["branch"] != "main" {
		t.Errorf("hello: %v", m)
	}
	s.repoForget()
	m = map[string]any{}
	if s.repoTell(dir, m); len(m) != 0 {
		t.Errorf("after another folder: %v", m)
	}
	s.repoTouch()
	if ev := page.recv(t); ev["rev"] != 2.0 || ev["frev"] != 2.0 {
		t.Errorf("after another folder: %v", ev)
	}
}

// The list of changed files names a state it has seen: the check that is due is made before the list is read, and once.
func TestGitChangesSettlesFirst(t *testing.T) {
	s, c, page, dir, sh := repoEnv(t)
	go func() { _, _ = io.Copy(io.Discard, page.nc) }()
	s.repoSeen(true)
	s.repoCheck(dir, true)
	ask := func(def bool) uint64 {
		t.Helper()
		m := s.handle(c, &request{Op: "gitchanges", Def: def, Root: s.display(dir)})
		if m["ok"] != true {
			t.Fatalf("gitchanges: %v", m)
		}
		return m["rev"].(uint64)
	}
	if rev := ask(false); rev != 1 {
		t.Errorf("nothing changed: rev %d, want 1", rev)
	}
	if rev := ask(true); rev != 2 { // it stages, then checks: the event of its own git add has nothing new for the page
		t.Errorf("with git add: rev %d, want 2", rev)
	}
	if rev := ask(false); rev != 2 {
		t.Errorf("after git add: rev %d, want 2", rev)
	}
	time.Sleep(2 * repoPause) // the timer of the same touch finds nothing to do
	if rev := s.repoRev(dir); rev != 2 {
		t.Errorf("after the pause: rev %d, want 2", rev)
	}
	sh("echo 3 >> b.txt")
	release := s.repoHold()
	s.repoTouch()
	if rev := ask(false); rev != 2 {
		t.Errorf("held off: rev %d, want 2", rev)
	}
	release()
	if rev := ask(false); rev != 3 {
		t.Errorf("let go: rev %d, want 3", rev)
	}
}
