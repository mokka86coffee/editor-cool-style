package main

import (
	"os"
	"path/filepath"
	"strings"
	"testing"
)

// D59: the git screen takes only what it asks for.
func TestD59NotCommits(t *testing.T) {
	dir, err := filepath.EvalSymlinks(t.TempDir()) // resolveIn compares real paths
	if err != nil {
		t.Fatal(err)
	}
	run(t, dir, "git", "init", "-q")
	run(t, dir, "git", "config", "user.email", "a@b.c")
	run(t, dir, "git", "config", "user.name", "a")
	if err := os.MkdirAll(filepath.Join(dir, "sub"), 0o755); err != nil {
		t.Fatal(err)
	}
	if err := os.WriteFile(filepath.Join(dir, "sub", "a.txt"), []byte("one\n"), 0o644); err != nil {
		t.Fatal(err)
	}
	run(t, dir, "git", "add", ".")
	run(t, dir, "git", "commit", "-q", "-m", "c1")
	run(t, dir, "git", "tag", "-a", "v1", "-m", "tag")
	rev := func(s string) string {
		out, err := git(dir, "rev-parse", s)
		if err != nil {
			t.Fatal(s, err)
		}
		return strings.TrimSpace(string(out))
	}
	if r := gitShow(dir, rev("HEAD")); r["ok"] != true {
		t.Fatalf("commit refused: %v", r)
	}
	if r := gitDiff(dir, rev("HEAD"), "sub/a.txt", ""); r["ok"] != true {
		t.Fatalf("commit diff refused: %v", r)
	}
	// a tag object is shown as the commit it points at
	if r := gitShow(dir, rev("v1")); r["ok"] != true || r["msg"] != "c1" {
		t.Errorf("gitshow on a tag: %v", r)
	}
	if r := gitDiff(dir, rev("v1"), "sub/a.txt", ""); r["ok"] != true || !strings.Contains(r["patch"].(string), "+one") {
		t.Errorf("gitdiff on a tag: %v", r)
	}
	for _, name := range []string{"HEAD^{tree}", "HEAD:sub", "HEAD:sub/a.txt"} {
		h := rev(name)
		if r := gitShow(dir, h); r["ok"] == true {
			t.Errorf("gitshow took %s: %v", name, r)
		}
		if r := gitShow(dir, h[:10]); r["ok"] == true {
			t.Errorf("gitshow took short %s", name)
		}
		if r := gitDiff(dir, h, "sub/a.txt", ""); r["ok"] == true {
			t.Errorf("gitdiff took %s: %v", name, r)
		}
	}

	s := &server{}
	if r := s.gitHead(dir, "sub"); r["text"] != nil || r["none"] != true {
		t.Errorf("githead on a folder: %v", r)
	}
	if r := s.gitHead(dir, "sub/a.txt"); r["text"] != "one\n" {
		t.Errorf("githead on a file: %v", r)
	}

	if b := s.gitChanges(dir)["branch"]; b == "" || b == "HEAD" {
		t.Errorf("branch on a branch: %q", b)
	}
	run(t, dir, "git", "checkout", "-q", "--detach")
	if b := s.gitChanges(dir)["branch"]; b != "" {
		t.Errorf("branch when detached: %q", b)
	}

	fresh := t.TempDir()
	run(t, fresh, "git", "init", "-q")
	run(t, fresh, "git", "symbolic-ref", "HEAD", "refs/heads/fresh")
	if b := s.gitChanges(fresh)["branch"]; b != "fresh" {
		t.Errorf("branch with no commits yet: %q", b)
	}
}
