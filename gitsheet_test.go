package main

import (
	"fmt"
	"os"
	"os/exec"
	"path/filepath"
	"strings"
	"testing"
)

// gitsheet gives the changes of every file of a commit in one answer, keyed
// by the path gitshow lists: a renamed and edited file, a binary one, a
// deleted one, a path with a space and Cyrillic, a long patch cut to 100
// lines with the rest counted; the very first commit; the working tree with
// a new file and a file in conflict.
func TestGitSheet(t *testing.T) {
	dir := t.TempDir()
	run := func(args ...string) string {
		t.Helper()
		c := exec.Command("git", args...)
		c.Dir = dir
		c.Env = append(os.Environ(), "GIT_AUTHOR_NAME=t", "GIT_AUTHOR_EMAIL=t@t", "GIT_COMMITTER_NAME=t", "GIT_COMMITTER_EMAIL=t@t")
		out, _ := c.Output()
		return strings.TrimSpace(string(out))
	}
	put := func(name, text string) {
		t.Helper()
		if err := os.WriteFile(filepath.Join(dir, name), []byte(text), 0o644); err != nil {
			t.Fatal(err)
		}
	}
	parts := func(hash string) map[string]map[string]any {
		t.Helper()
		r := gitSheet(dir, hash)
		if r["ok"] != true {
			t.Fatalf("gitsheet %s: %v", hash, r)
		}
		return r["parts"].(map[string]map[string]any)
	}
	var body strings.Builder
	for i := 0; i < 20; i++ {
		fmt.Fprintf(&body, "line %d of the file\n", i)
	}
	run("init", "-q", "-b", "main")
	put("old.txt", body.String())
	put("gone.txt", "bye\n")
	put("bin.dat", "a\x00b")
	run("add", ".")
	run("commit", "-qm", "1")
	first := run("rev-parse", "HEAD")
	if p := parts(first); p["old.txt"] == nil || !strings.HasPrefix(p["old.txt"]["p"].(string), "@@ -0,0 +1,20 @@\n+line 0") {
		t.Fatalf("first commit: %v", p)
	}

	run("mv", "old.txt", "new.txt")
	put("new.txt", strings.Replace(body.String(), "line 5 of", "LINE 5 of", 1))
	run("rm", "-q", "gone.txt")
	put("bin.dat", "a\x00c")
	put("с пробелом.txt", "привет\n")
	var long strings.Builder
	for i := 0; i < 150; i++ {
		fmt.Fprintf(&long, "%d\n", i)
	}
	put("long.txt", long.String())
	put("big.txt", strings.Repeat("a long line of a big file, more than 300 KB in all\n", 8000))
	run("add", "-A")
	run("commit", "-qm", "2")
	p := parts(run("rev-parse", "HEAD"))
	if len(p) != 6 {
		t.Fatalf("want 6 files, got %v", p)
	}
	if p["big.txt"]["big"] != true || p["big.txt"]["p"] != "" {
		t.Fatalf("big: %v", p["big.txt"])
	}
	if s, _ := p["new.txt"]["p"].(string); !strings.HasPrefix(s, "@@ ") || !strings.Contains(s, "+LINE 5 of") || strings.Contains(s, "rename") {
		t.Fatalf("renamed: %q", s)
	}
	if s, _ := p["bin.dat"]["p"].(string); !strings.HasPrefix(s, "Binary files ") {
		t.Fatalf("binary: %q", s)
	}
	if s, _ := p["gone.txt"]["p"].(string); s != "@@ -1 +0,0 @@\n-bye\n" {
		t.Fatalf("deleted: %q", s)
	}
	if s, _ := p["с пробелом.txt"]["p"].(string); s != "@@ -0,0 +1 @@\n+привет\n" {
		t.Fatalf("space and Cyrillic: %q", s)
	}
	l := p["long.txt"]
	if s, _ := l["p"].(string); strings.Count(s, "\n+") != 100 || l["more"] != 50 || !strings.HasSuffix(s, "+99\n") {
		t.Fatalf("long: more=%v lines=%d", l["more"], strings.Count(s, "\n+"))
	}

	// the working tree: a merge stopped in conflict, an edit and a new file
	run("checkout", "-qb", "o")
	put("new.txt", "O\n")
	run("commit", "-qam", "3")
	run("checkout", "-q", "main")
	put("new.txt", "M\n")
	run("commit", "-qam", "4")
	run("merge", "o")
	put("long.txt", "x\n")
	put("fresh file.txt", "n1\nn2\n")
	p = parts(workTree)
	if s, _ := p["new.txt"]["p"].(string); !strings.Contains(s, "<<<<<<<") {
		t.Fatalf("conflict: %v", p)
	}
	if s, _ := p["fresh file.txt"]["p"].(string); s != "@@ -0,0 +1,2 @@\n+n1\n+n2\n" {
		t.Fatalf("untracked: %q", s)
	}
	if s, _ := p["long.txt"]["p"].(string); !strings.HasSuffix(s, "-99\n") || p["long.txt"]["more"] != 51 {
		t.Fatalf("worktree edit: more=%v %q", p["long.txt"]["more"], s)
	}
	if r := gitSheet(dir, "nothex"); r["ok"] == true {
		t.Fatalf("bad hash accepted: %v", r)
	}
}
