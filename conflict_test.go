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
