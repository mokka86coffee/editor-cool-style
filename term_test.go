package main

import (
	"bufio"
	"bytes"
	"fmt"
	"os"
	"os/exec"
	"path/filepath"
	"strings"
	"sync"
	"testing"
	"time"
)

func gitOut(t *testing.T, dir string, args ...string) string {
	t.Helper()
	out, err := exec.Command("git", append([]string{"-C", dir}, args...)...).CombinedOutput()
	if err != nil {
		t.Fatalf("git %v: %v %s", args, err, out)
	}
	return string(out)
}

func testRepo(t *testing.T) string {
	repo := t.TempDir()
	run(t, repo, "git", "init", "-q")
	run(t, repo, "git", "config", "user.name", "t")
	run(t, repo, "git", "config", "user.email", "t@t")
	if err := os.WriteFile(filepath.Join(repo, "a.txt"), []byte("one\n"), 0o644); err != nil {
		t.Fatal(err)
	}
	run(t, repo, "git", "add", "a.txt")
	run(t, repo, "git", "commit", "-q", "-m", "first")
	return repo
}

// D28: a file whose name starts with "-" is staged, unstaged and committed.
func TestStageDashName(t *testing.T) {
	repo := testRepo(t)
	if err := os.WriteFile(filepath.Join(repo, "-x.txt"), []byte("x\n"), 0o644); err != nil {
		t.Fatal(err)
	}
	s := &server{}
	if r := s.gitStage(&request{Path: "-x.txt", Push: true}, repo); r["ok"] != true {
		t.Fatalf("stage: %v", r)
	}
	if got := gitOut(t, repo, "diff", "--cached", "--name-only"); got != "-x.txt\n" {
		t.Fatalf("index after stage: %q", got)
	}
	if r := s.gitStage(&request{Path: "-x.txt", Push: false}, repo); r["ok"] != true {
		t.Fatalf("unstage: %v", r)
	}
	if got := gitOut(t, repo, "diff", "--cached", "--name-only"); got != "" {
		t.Fatalf("index after unstage: %q", got)
	}
	s.gitStage(&request{Path: "-x.txt", Push: true}, repo)
	run(t, repo, "git", "commit", "-q", "-m", "dash")
	if got := gitOut(t, repo, "ls-files", "--", "-x.txt"); got != "-x.txt\n" {
		t.Fatalf("not committed: %q", got)
	}
	for _, bad := range []string{"", "/etc/passwd", "..", "../a", "a/../../b"} {
		if !badRepoPath(bad) {
			t.Errorf("%q passes", bad)
		}
	}
}

// D29: with commit.verbose=true the editor gets no diff, and the commit
// message is only what the editor wrote.
func TestCommitNoVerbose(t *testing.T) {
	unixOnly(t)
	repo := testRepo(t)
	run(t, repo, "git", "config", "commit.verbose", "true")
	if err := os.WriteFile(filepath.Join(repo, "a.txt"), []byte("one\ntwo\n"), 0o644); err != nil {
		t.Fatal(err)
	}
	run(t, repo, "git", "add", "a.txt")
	d := t.TempDir()
	ed := filepath.Join(d, "ed.sh")
	if err := os.WriteFile(ed, []byte("#!/bin/sh\ncp \"$1\" \"$SEEN\"\n[ -n \"$ABORT\" ] && exit 1\necho msg > \"$1\"\n"), 0o755); err != nil {
		t.Fatal(err)
	}
	seen := filepath.Join(d, "seen")
	env := append(os.Environ(), "GIT_EDITOR="+ed, "SEEN="+seen)
	// without --no-verbose the diff does reach the editor (git aborts: the editor fails)
	_ = gitCmd(repo, append(env, "ABORT=1"), "commit", "--cleanup=whitespace").Run()
	if b, _ := os.ReadFile(seen); !strings.Contains(string(b), "diff --git") {
		t.Fatalf("no diff without --no-verbose: the check proves nothing: %q", b)
	}
	if out, err := gitCmd(repo, env, commitArgs...).CombinedOutput(); err != nil {
		t.Fatalf("commit: %v %s", err, out)
	}
	if b, _ := os.ReadFile(seen); strings.Contains(string(b), "diff --git") || strings.Contains(string(b), "+two") {
		t.Fatalf("the editor got the diff: %q", b)
	}
	if got := gitOut(t, repo, "log", "-1", "--format=%B"); strings.TrimSpace(got) != "msg" {
		t.Fatalf("message: %q", got)
	}
}

// D33: 0x1e and other control bytes in the output come through as printed,
// a fake end mark and the shell's own command line (ps) do not end the
// output early, and the exit code and folder are those of the shell.
func TestTermMark(t *testing.T) {
	unixOnly(t)
	t.Setenv("BEACON_SHELL", "/bin/sh")
	dir, _ := filepath.EvalSymlinks(t.TempDir())
	mark, err := termEndMark()
	other, _ := termEndMark()
	if err != nil || len(mark) != 17 || mark[0] != termMark || other == mark {
		t.Fatalf("mark %q", mark)
	}
	cmd := termCommand(`printf 'a\036b\0367\036/\036c\001\033[0m ё|'; ps -ww -o args= -p $$; echo; printf end; (exit 3)`, dir, mark)
	out, _ := cmd.Output()
	if !strings.HasSuffix(string(out), mark+"3"+mark+dir+mark) {
		t.Fatalf("no end mark in %q", out)
	}
	for _, step := range []int{1, 2, 5, 1 << 20} { // the mark and "ё" cut in any place
		sc := &termScanner{mark: []byte(mark)}
		var shown []byte
		for i := 0; i < len(out); i += step {
			shown = append(shown, sc.feed(out[i:min(i+step, len(out))])...)
		}
		shown = append(shown, sc.rest()...)
		s := string(shown)
		if !strings.HasPrefix(s, "a\x1eb\x1e7\x1e/\x1ec\x01\x1b[0m ё|") || !strings.HasSuffix(s, "\nend") || strings.Contains(s, mark) {
			t.Fatalf("step %d: shown %q", step, s)
		}
		code, cwd, ok := sc.end()
		if !ok || code != 3 || cwd != dir {
			t.Fatalf("step %d: end %v %d %q", step, ok, code, cwd)
		}
	}
	// without a mark (a commit run) everything is shown, 0x1e too
	sc := &termScanner{}
	got := string(sc.feed([]byte("x\x1e1\x1e/\x1e"))) + string(sc.rest())
	if got != "x\x1e1\x1e/\x1e" {
		t.Fatalf("no mark: %q", got)
	}
	if _, _, ok := sc.end(); ok {
		t.Fatal("end found without a mark")
	}
}

// syncBuf collects what the server sends over the socket.
type syncBuf struct {
	mu sync.Mutex
	b  bytes.Buffer
}

func (w *syncBuf) Write(p []byte) (int, error) {
	w.mu.Lock()
	defer w.mu.Unlock()
	return w.b.Write(p)
}

func (w *syncBuf) has(s string) bool {
	w.mu.Lock()
	defer w.mu.Unlock()
	return bytes.Contains(w.b.Bytes(), []byte(s))
}

// D33: many quick commands through the term op one after another: each ends
// with the exit code and the folder read from its end mark.
func TestTermManyQuick(t *testing.T) {
	unixOnly(t)
	if os.Getenv("BEACON_SHELL") == "" {
		t.Setenv("BEACON_SHELL", "/bin/sh")
	}
	dir, _ := filepath.EvalSymlinks(t.TempDir())
	sub := filepath.Join(dir, "sub")
	if err := os.Mkdir(sub, 0o755); err != nil {
		t.Fatal(err)
	}
	out := &syncBuf{}
	s := &server{}
	c := &conn{srv: s, rw: bufio.NewReadWriter(bufio.NewReader(strings.NewReader("")), bufio.NewWriterSize(out, 1<<20)), watch: map[string]watched{}}
	s.sesID, s.sesConns = "t", map[*conn]bool{c: true}
	type want struct {
		cmd, cwd string
		code     int
	}
	cases := []want{{"true", dir, 0}, {"echo x", dir, 0}, {"(exit 3)", dir, 3}, {"cd " + sub, sub, 0}, {"true", sub, 0}, {"cd " + dir, dir, 0}}
	for i := 0; i < 300; i++ {
		w := cases[i%len(cases)]
		r := s.term(c, &request{Text: w.cmd}, dir)
		if r["ok"] != true {
			t.Fatalf("%d %q: %v", i, w.cmd, r)
		}
		end := fmt.Sprintf(`{"code":%d,"cwd":%q,"ev":"term","k":"end","killed":false,"run":%d}`, w.code, w.cwd, r["run"])
		t0 := time.Now()
		for !out.has(end) {
			if time.Since(t0) > 5*time.Second {
				t.Fatalf("%d %q: no %s in %q", i, w.cmd, end, out.b.Bytes()[max(0, out.b.Len()-400):])
			}
			time.Sleep(2 * time.Millisecond)
		}
		for { // the slot is given back just before the end is sent
			c.mu.Lock()
			busy := c.termStop != nil
			c.mu.Unlock()
			if !busy {
				break
			}
			time.Sleep(time.Millisecond)
		}
	}
}
