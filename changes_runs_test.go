package main

import (
	"os"
	"os/exec"
	"path/filepath"
	"strings"
	"testing"
)

// The page asks "gitchanges" on every save, on every focus of the window and
// every 2 seconds while the commit window is open: it must cost three git
// processes, and the branch, the upstream and the prefix read from the header
// of git status must be what the separate git commands say.
func TestChangesRuns(t *testing.T) {
	unixOnly(t) // the counting git is a sh script
	real, err := exec.LookPath("git")
	if err != nil {
		t.Skip("no git")
	}
	for k, v := range map[string]string{"GIT_CONFIG_GLOBAL": "/dev/null", "GIT_CONFIG_NOSYSTEM": "1",
		"GIT_AUTHOR_NAME": "t", "GIT_AUTHOR_EMAIL": "t@t", "GIT_COMMITTER_NAME": "t", "GIT_COMMITTER_EMAIL": "t@t"} {
		t.Setenv(k, v)
	}
	bin := t.TempDir()
	log := filepath.Join(bin, "log")
	if err := os.WriteFile(filepath.Join(bin, "git"), []byte("#!/bin/sh\necho \"$*\" >> '"+log+"'\nexec '"+real+"' \"$@\"\n"), 0o755); err != nil {
		t.Fatal(err)
	}
	t.Setenv("PATH", bin+string(os.PathListSeparator)+os.Getenv("PATH"))

	// say runs the real git: its output without the last newline, "" when it fails
	say := func(dir string, args ...string) (string, bool) {
		c := exec.Command(real, args...)
		c.Dir = dir
		out, err := c.Output()
		return strings.TrimSpace(string(out)), err == nil
	}
	g := func(t *testing.T, dir string, args ...string) {
		t.Helper()
		if out, ok := say(dir, args...); !ok {
			t.Fatalf("git %v: %s", args, out)
		}
	}
	commit := func(t *testing.T, dir, text string) {
		t.Helper()
		radarWrite(t, dir, "sub/f.txt", text)
		g(t, dir, "add", "sub/f.txt")
		g(t, dir, "commit", "-qm", "c")
	}
	// clone: a repository on main with the upstream origin/main
	clone := func(t *testing.T) string {
		t.Helper()
		from, dir := t.TempDir(), filepath.Join(t.TempDir(), "c")
		g(t, from, "init", "-q", "-b", "main")
		commit(t, from, "1\n")
		g(t, from, "clone", "-q", from, dir)
		return dir
	}
	// check leaves one file to list and compares the answer with git itself
	check := func(t *testing.T, dir, branch string, upstream bool, runs int) {
		t.Helper()
		radarWrite(t, dir, "sub/new file.txt", "a\nb\n")
		for _, at := range []string{dir, filepath.Join(dir, "sub")} {
			oldBranch, _ := say(at, "symbolic-ref", "--quiet", "--short", "HEAD")
			_, oldUp := say(at, "rev-parse", "--abbrev-ref", "--symbolic-full-name", "@{u}")
			oldPrefix, _ := say(at, "rev-parse", "--show-prefix")
			if oldBranch != branch || oldUp != upstream {
				t.Fatalf("the case is not what it should be: git says %q, upstream %v", oldBranch, oldUp)
			}
			_ = os.Remove(log)
			r := (&server{}).gitChanges(at)
			l, _ := os.ReadFile(log)
			n := strings.Count(string(l), "\n")
			t.Logf("git runs: %d", n)
			if n != runs {
				t.Errorf("git runs: %d, want %d\n%s", n, runs, l)
			}
			if r["branch"] != branch || r["upstream"] != upstream || r["prefix"] != oldPrefix {
				t.Errorf("branch %q upstream %v prefix %q, want %q %v %q", r["branch"], r["upstream"], r["prefix"], branch, upstream, oldPrefix)
			}
			radarCounts(t, radarFiles(t, r), "sub/new file.txt", 2, 0)
		}
	}

	t.Run("upstream", func(t *testing.T) {
		dir := clone(t)
		check(t, dir, "main", true, 3)
		commit(t, dir, "2\n") // ahead of it
		check(t, dir, "main", true, 3)
	})
	t.Run("no upstream", func(t *testing.T) {
		dir := clone(t)
		g(t, dir, "checkout", "-q", "--no-track", "-b", "feat/a.b-ветка")
		check(t, dir, "feat/a.b-ветка", false, 3)
	})
	t.Run("upstream is a local branch", func(t *testing.T) {
		dir := clone(t)
		g(t, dir, "checkout", "-q", "--track", "-b", "side", "main")
		check(t, dir, "side", true, 3)
	})
	t.Run("upstream is gone", func(t *testing.T) {
		dir := clone(t)
		g(t, dir, "branch", "-d", "-r", "origin/main")
		check(t, dir, "main", false, 3)
	})
	t.Run("detached", func(t *testing.T) {
		dir := clone(t)
		g(t, dir, "checkout", "-q", "--detach")
		check(t, dir, "", false, 3)
	})
	t.Run("rebase stopped on a conflict", func(t *testing.T) {
		dir := clone(t)
		g(t, dir, "checkout", "-q", "-b", "side")
		commit(t, dir, "side\n")
		g(t, dir, "checkout", "-q", "main")
		commit(t, dir, "main\n")
		if _, ok := say(dir, "rebase", "side"); ok {
			t.Fatal("no conflict")
		}
		check(t, dir, "", false, 3)
	})
	// with no commits the base of the diff is the empty tree, one process more
	t.Run("no commits", func(t *testing.T) {
		dir := t.TempDir()
		g(t, dir, "init", "-q", "-b", "fresh")
		check(t, dir, "fresh", false, 4)
	})
	t.Run("no commits, upstream is gone", func(t *testing.T) { // a clone of an empty repository
		dir := clone(t)
		g(t, dir, "checkout", "-q", "--orphan", "fresh")
		g(t, dir, "config", "branch.fresh.remote", "origin")
		g(t, dir, "config", "branch.fresh.merge", "refs/heads/fresh")
		check(t, dir, "fresh", false, 5)
	})
	t.Run("no commits, upstream is there", func(t *testing.T) { // git status calls it gone too
		dir := clone(t)
		g(t, dir, "checkout", "-q", "--orphan", "fresh")
		g(t, dir, "config", "branch.fresh.remote", "origin")
		g(t, dir, "config", "branch.fresh.merge", "refs/heads/main")
		check(t, dir, "fresh", true, 5)
	})
	t.Run("not a repository", func(t *testing.T) {
		if r := (&server{}).gitChanges(t.TempDir()); r["ok"] != true || r["none"] != true {
			t.Errorf("answer: %v", r)
		}
	})
}
