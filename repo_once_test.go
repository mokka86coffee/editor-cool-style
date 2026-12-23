package main

import (
	"os"
	"os/exec"
	"path/filepath"
	"strings"
	"testing"
	"time"
)

// What the page itself did is checked once: the system telling of the same writes later, after the pause between its checks, asks for nothing
// more. Somebody else's change made after that check began is still told.
func TestRepoOwnActionOnce(t *testing.T) {
	s, c, dir, sh, _, next := watchEnv(t)
	real, _ := exec.LookPath("git")
	bin := t.TempDir()
	log := filepath.Join(bin, "log")
	if err := os.WriteFile(filepath.Join(bin, "git"), []byte("#!/bin/sh\necho \"$*\" >> '"+log+"'\nexec '"+real+"' \"$@\"\n"), 0o755); err != nil {
		t.Fatal(err)
	}
	t.Setenv("PATH", bin+string(os.PathListSeparator)+os.Getenv("PATH"))
	checks := func() int {
		b, _ := os.ReadFile(log)
		return strings.Count(string(b), "--porcelain=v2")
	}
	stage := func(on bool) {
		t.Helper()
		if r := s.handle(c, &request{Op: "gitstage", Path: "a.txt", Push: on, Root: s.display(dir)}); r["ok"] != true {
			t.Fatal(r)
		}
	}
	watchCalm(t, s)
	sh("PATH='" + bin + "':$PATH; git --version && echo 3 >> a.txt") // the first run of a new script is slow on a Mac
	next("repo")
	watchCalm(t, s)
	stage(true)
	next("repo")
	time.Sleep(3 * watchSettle) // the check of the system for the first one is over: for the second one it comes watchGap later
	n := checks()
	stage(false)
	next("repo")
	time.Sleep(watchGap + 4*repoPause)
	if n = checks() - n; n != 1 {
		t.Errorf("one action of the page: %d checks, want 1", n)
	}

	watchCalm(t, s)
	stage(true)
	next("repo")
	time.Sleep(3 * watchSettle)
	stage(false)
	next("repo") // this check has begun, the system has not been heard yet
	sh("'" + real + "' add a.txt")
	next("repo")
}

// The top of the work tree and the place of the folder under it are those git names, without asking git.
func TestGitPlaceIsGits(t *testing.T) {
	_, _, _, dir, sh := repoEnv(t)
	sh("mkdir -p web/js .git/hooks wt && git worktree add -q wt/tree -b wt && mkdir -p wt/tree/in/side && git init -q nested && mkdir nested/x && ln -s web/js link")
	sh("git -c protocol.file.allow=always submodule --quiet add ./.git sub 2>/dev/null || git -c protocol.file.allow=always submodule --quiet add \"$PWD\" sub; mkdir -p sub/deep")
	for _, at := range []string{".", "web", "web/js", "link", "wt/tree", "wt/tree/in/side", "nested", "nested/x", "sub", "sub/deep", ".git", ".git/hooks", ".."} {
		p := filepath.Join(dir, at)
		cmd := exec.Command("git", "-C", p, "rev-parse", "--show-toplevel", "--show-prefix")
		out, err := cmd.Output()
		wantTop, rest, _ := strings.Cut(string(out), "\n")
		wantPre := strings.TrimSpace(rest)
		if err != nil {
			wantTop, wantPre = "", ""
		}
		top, pre, ok := gitPlace(p)
		if ok != (err == nil) || filepath.ToSlash(top) != wantTop || pre != wantPre {
			t.Errorf("%s: %q %q %v, git says %q %q %v", at, top, pre, ok, wantTop, wantPre, err)
		}
	}
	t.Setenv("PATH", t.TempDir())
	if top, pre, ok := gitPlace(filepath.Join(dir, "web")); top != dir || pre != "web/" || !ok {
		t.Errorf("without a git process: %q %q %v", top, pre, ok)
	}
}
