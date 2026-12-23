package main

import (
	"encoding/json"
	"fmt"
	"os"
	"os/exec"
	"path/filepath"
	"strings"
	"testing"
)

// The page asks "branch" every 4 seconds: once the paths of a repository are
// known it must cost one git process (two where refs are kept as a reftable),
// and the answer must stay byte for byte what git itself would say.
func TestBranchRunsGitOnce(t *testing.T) {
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

	g := func(t *testing.T, dir string, args ...string) string {
		t.Helper()
		c := exec.Command(real, args...)
		c.Dir = dir
		out, err := c.CombinedOutput()
		if err != nil {
			t.Fatalf("git %v: %v %s", args, err, out)
		}
		return strings.TrimSpace(string(out))
	}
	put := func(t *testing.T, dir, text string) {
		t.Helper()
		if err := os.WriteFile(filepath.Join(dir, "f.txt"), []byte(text), 0o644); err != nil {
			t.Fatal(err)
		}
	}
	repo := func(t *testing.T, initArgs ...string) string {
		dir := t.TempDir()
		g(t, dir, append([]string{"init", "-q", "-b", "main"}, initArgs...)...)
		put(t, dir, "1\n")
		g(t, dir, "add", ".")
		g(t, dir, "commit", "-qm", "one")
		return dir
	}
	stash := func(t *testing.T, dir string) {
		t.Helper()
		put(t, dir, "stashed\n")
		g(t, dir, "stash")
	}
	// ask sends "branch" and returns the answer as it goes to the page and the number of git processes
	ask := func(dir string) (string, int) {
		_ = os.Remove(log)
		c := &conn{}
		s := &server{root: dir, sesID: "x", sesConns: map[*conn]bool{c: true}}
		b, err := json.Marshal(s.handle(c, &request{Op: "branch", Root: s.display(dir)}))
		if err != nil {
			t.Fatal(err)
		}
		l, _ := os.ReadFile(log)
		return string(b), strings.Count(string(l), "\n")
	}
	want := func(branch, flags, op string) string {
		return fmt.Sprintf(`{"ahead":0,"behind":0,"branch":%q,"detached":false,"flags":%q,"gitop":%q,"ok":true,"upstream":false}`, branch, flags, op)
	}
	// check asks twice: the first question may also look up the paths, the second is the steady poll
	check := func(t *testing.T, dir, answer string, runs int) {
		t.Helper()
		first, n1 := ask(dir)
		again, n2 := ask(dir)
		t.Logf("git runs: first %d, then %d", n1, n2)
		if first != answer || again != answer {
			t.Errorf("answer\n first %s\n again %s\n want  %s", first, again, answer)
		}
		if n2 != runs || n1 > runs+1 {
			t.Errorf("git runs: first %d, then %d; want at most %d, then %d", n1, n2, runs+1, runs)
		}
	}

	t.Run("plain, no stash", func(t *testing.T) {
		dir := repo(t)
		check(t, dir, want("main", "", ""), 1)
		put(t, dir, "2\n") // the mark of a changed file is never late
		check(t, dir, want("main", "!", ""), 1)
	})
	t.Run("stash", func(t *testing.T) {
		dir := repo(t)
		check(t, dir, want("main", "", ""), 1)
		stash(t, dir)
		check(t, dir, want("main", "$", ""), 1)
		g(t, dir, "stash", "drop", "-q")
		check(t, dir, want("main", "", ""), 1)
	})
	t.Run("packed refs", func(t *testing.T) {
		dir := repo(t)
		g(t, dir, "branch", "refs-stash") // a name that only looks like it
		g(t, dir, "pack-refs", "--all")
		check(t, dir, want("main", "", ""), 1)
		stash(t, dir)
		g(t, dir, "pack-refs", "--all")
		if _, err := os.Stat(filepath.Join(dir, ".git", "refs", "stash")); err == nil {
			t.Fatal("the stash was not packed")
		}
		check(t, dir, want("main", "$", ""), 1)
		g(t, dir, "stash", "drop", "-q")
		check(t, dir, want("main", "", ""), 1)
	})
	t.Run("detached", func(t *testing.T) {
		dir := repo(t)
		g(t, dir, "checkout", "-q", "--detach")
		check(t, dir, strings.Replace(want(g(t, dir, "rev-parse", "HEAD")[:7], "", ""), `"detached":false`, `"detached":true`, 1), 1)
	})
	t.Run("no commits", func(t *testing.T) {
		dir := t.TempDir()
		g(t, dir, "init", "-q", "-b", "main")
		check(t, dir, want("main", "", ""), 1)
	})
	t.Run("not a repository", func(t *testing.T) {
		dir := t.TempDir()
		check(t, dir, `{"branch":"","detached":false,"ok":true}`, 1)
		g(t, dir, "init", "-q", "-b", "main") // and then it becomes one
		check(t, dir, want("main", "", ""), 1)
	})
	t.Run("merge in progress", func(t *testing.T) {
		dir := repo(t)
		g(t, dir, "checkout", "-qb", "other")
		put(t, dir, "other\n")
		g(t, dir, "commit", "-qam", "other")
		g(t, dir, "checkout", "-q", "main")
		put(t, dir, "main\n")
		g(t, dir, "commit", "-qam", "main")
		check(t, dir, want("main", "", ""), 1)
		c := exec.Command(real, "merge", "other")
		c.Dir = dir
		_ = c.Run() // stops on the conflict
		check(t, dir, want("main", "=", "merge"), 1)
		g(t, dir, "merge", "--abort")
		check(t, dir, want("main", "", ""), 1)
	})
	t.Run("links of the folder cannot be resolved", func(t *testing.T) { // happens on network and mounted volumes
		dir := repo(t)
		g(t, dir, "checkout", "-qb", "other")
		put(t, dir, "other\n")
		g(t, dir, "commit", "-qam", "other")
		g(t, dir, "checkout", "-q", "main")
		put(t, dir, "main\n")
		g(t, dir, "commit", "-qam", "main")
		stash(t, dir)
		c := exec.Command(real, "merge", "other")
		c.Dir = dir
		_ = c.Run() // stops on the conflict
		old := evalSymlinks
		evalSymlinks = func(string) (string, error) { return "", os.ErrPermission }
		defer func() { evalSymlinks = old }()
		for i := 0; i < 2; i++ {
			if got, _ := ask(dir); got != want("main", "=$", "merge") {
				t.Errorf("answer %d: %s", i+1, got)
			}
		}
		if p := gitPathsOf.m[dir]; p != nil {
			t.Errorf("the paths were remembered: %+v", p)
		}
	})
	t.Run("linked worktree", func(t *testing.T) {
		dir := repo(t)
		wt := filepath.Join(t.TempDir(), "wt")
		g(t, dir, "worktree", "add", "-q", "-b", "side", wt)
		check(t, wt, want("side", "", ""), 1)
		stash(t, dir) // one stash for all the worktrees
		check(t, wt, want("side", "$", ""), 1)
		g(t, dir, "pack-refs", "--all")
		check(t, wt, want("side", "$", ""), 1)
		g(t, wt, "checkout", "-q", "-b", "side2")
		check(t, wt, want("side2", "$", ""), 1)
	})
	t.Run("subfolder through a link", func(t *testing.T) {
		dir := repo(t)
		stash(t, dir)
		sub := filepath.Join(dir, "a", "b")
		if err := os.MkdirAll(sub, 0o755); err != nil {
			t.Fatal(err)
		}
		link := filepath.Join(t.TempDir(), "link")
		if err := os.Symlink(sub, link); err != nil {
			t.Fatal(err)
		}
		check(t, sub, want("main", "$", ""), 1)
		check(t, link, want("main", "$", ""), 1)
	})
	t.Run("another repository in the same folder", func(t *testing.T) {
		dir := repo(t)
		stash(t, dir)
		sub := filepath.Join(dir, "sub")
		if err := os.Mkdir(sub, 0o755); err != nil {
			t.Fatal(err)
		}
		check(t, sub, want("main", "$", ""), 1)
		g(t, sub, "init", "-q", "-b", "inner") // now the nearest repository is this one
		check(t, sub, want("inner", "", ""), 1)
		if err := os.RemoveAll(filepath.Join(sub, ".git")); err != nil {
			t.Fatal(err)
		}
		check(t, sub, want("main", "$", ""), 1)
	})
	t.Run("reftable", func(t *testing.T) {
		probe := exec.Command(real, "init", "-q", "--ref-format=reftable", t.TempDir())
		if probe.Run() != nil {
			t.Skip("this git has no reftable")
		}
		dir := repo(t, "--ref-format=reftable")
		check(t, dir, want("main", "", ""), 2)
		stash(t, dir)
		check(t, dir, want("main", "$", ""), 2)
	})
	t.Run("refs moved to reftable", func(t *testing.T) {
		dir := repo(t)
		stash(t, dir)
		check(t, dir, want("main", "$", ""), 1)
		c := exec.Command(real, "refs", "migrate", "--ref-format=reftable")
		c.Dir = dir
		if out, err := c.CombinedOutput(); err != nil {
			t.Skipf("this git cannot migrate refs: %s", out)
		}
		check(t, dir, want("main", "$", ""), 2)
	})
}
