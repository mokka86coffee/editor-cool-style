package main

import (
	"os"
	"os/exec"
	"path/filepath"
	"testing"
)

// A file left in conflict by a merge is marked "conflict" in the list of the
// working tree and comes first; once resolved and added it is a plain change.
// A path with a space is found by its full name, once for its three stages.
func TestWorkTreeConflict(t *testing.T) {
	dir := t.TempDir()
	run := func(args ...string) {
		t.Helper()
		c := exec.Command("git", args...)
		c.Dir = dir
		c.Env = append(os.Environ(), "GIT_AUTHOR_NAME=t", "GIT_AUTHOR_EMAIL=t@t", "GIT_COMMITTER_NAME=t", "GIT_COMMITTER_EMAIL=t@t")
		c.Run()
	}
	put := func(name, text string) {
		if err := os.WriteFile(filepath.Join(dir, name), []byte(text), 0o644); err != nil {
			t.Fatal(err)
		}
	}
	run("init", "-q", "-b", "main")
	put("a.txt", "x\n")
	put("f.txt", "1\n2\n")
	run("add", ".")
	run("commit", "-qm", "1")
	run("checkout", "-qb", "o")
	put("f.txt", "1\nO\n")
	run("commit", "-qam", "2")
	run("checkout", "-q", "main")
	put("f.txt", "1\nM\n")
	run("commit", "-qam", "3")
	put("a.txt", "y\n")
	run("merge", "o")
	files := gitShowWorkTree(dir)["files"].([]map[string]any)
	if len(files) != 2 || files[0]["path"] != "f.txt" || files[0]["conflict"] != true || files[1]["conflict"] != nil {
		t.Fatalf("conflict not first or not marked: %v", files)
	}
	put("f.txt", "1\nM\n")
	run("add", "f.txt")
	for _, f := range gitShowWorkTree(dir)["files"].([]map[string]any) {
		if f["conflict"] != nil {
			t.Fatalf("resolved file still in conflict: %v", f)
		}
	}
	// a path with a space, in conflict in a second merge: listed once, by its full name
	put("a b.txt", "1\n")
	run("add", ".")
	run("commit", "-qm", "4")
	run("checkout", "-qb", "p")
	put("a b.txt", "P\n")
	run("commit", "-qam", "5")
	run("checkout", "-q", "main")
	put("a b.txt", "M\n")
	run("commit", "-qam", "6")
	run("merge", "p")
	if u := unmerged(dir); len(u) != 1 || !u["a b.txt"] {
		t.Fatalf("unmerged with a space: %v", u)
	}
	if got := markConflicts([]map[string]any{{"path": "b"}}, map[string]bool{"z": true}); len(got) != 2 || got[0]["path"] != "z" {
		t.Fatalf("unlisted conflict not added first: %v", got)
	}
}

// gitOp names the half-done operation by git's own files: a merge, a
// cherry-pick and a rebase that stopped on a conflict, nothing after an
// abort, and in a linked worktree the worktree's own state only.
func TestGitOp(t *testing.T) {
	dir := t.TempDir()
	run := func(d string, args ...string) {
		t.Helper()
		c := exec.Command("git", args...)
		c.Dir = d
		c.Env = append(os.Environ(), "GIT_AUTHOR_NAME=t", "GIT_AUTHOR_EMAIL=t@t", "GIT_COMMITTER_NAME=t", "GIT_COMMITTER_EMAIL=t@t", "GIT_EDITOR=true")
		c.Run()
	}
	put := func(d, text string) {
		if err := os.WriteFile(filepath.Join(d, "f.txt"), []byte(text), 0o644); err != nil {
			t.Fatal(err)
		}
	}
	run(dir, "init", "-q", "-b", "main")
	put(dir, "1\n")
	run(dir, "add", ".")
	run(dir, "commit", "-qm", "one")
	run(dir, "checkout", "-qb", "other")
	put(dir, "other\n")
	run(dir, "commit", "-qam", "other")
	run(dir, "checkout", "-q", "main")
	put(dir, "main\n")
	run(dir, "commit", "-qam", "main")
	if got := gitOp(dir); got != "" {
		t.Fatalf("clean: %q", got)
	}
	for _, c := range []struct {
		op, abort string
		args      []string
	}{
		{"merge", "merge", []string{"merge", "other"}},
		{"cherry", "cherry-pick", []string{"cherry-pick", "other"}},
		{"rebase", "rebase", []string{"rebase", "other"}},
	} {
		run(dir, c.args...)
		if got := gitOp(dir); got != c.op {
			t.Fatalf("%s: %q", c.op, got)
		}
		run(dir, c.abort, "--abort")
		if got := gitOp(dir); got != "" {
			t.Fatalf("after %s --abort: %q", c.op, got)
		}
	}
	wt := filepath.Join(t.TempDir(), "wt")
	run(dir, "worktree", "add", "-q", "-b", "side", wt, "main")
	run(wt, "merge", "other")
	if got, main := gitOp(wt), gitOp(dir); got != "merge" || main != "" {
		t.Fatalf("worktree: %q, main checkout: %q", got, main)
	}
}
