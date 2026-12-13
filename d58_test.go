package main

import (
	"os"
	"path/filepath"
	"runtime"
	"strings"
	"testing"
)

// D58: rare repository states on the git screen.

func d58Repo(t *testing.T, initArgs ...string) string {
	t.Helper()
	dir := t.TempDir()
	run(t, dir, "git", append([]string{"init", "-q"}, initArgs...)...)
	run(t, dir, "git", "config", "user.email", "a@b.c")
	run(t, dir, "git", "config", "user.name", "a")
	return dir
}

func d58Commit(t *testing.T, dir, name, text string) {
	t.Helper()
	if err := os.WriteFile(filepath.Join(dir, name), []byte(text), 0o644); err != nil {
		t.Fatal(err)
	}
	run(t, dir, "git", "add", name)
	run(t, dir, "git", "commit", "-q", "-m", "add "+name)
}

func TestD58Sha256(t *testing.T) {
	dir := t.TempDir()
	if _, err := git(dir, "init", "-q", "--object-format=sha256"); err != nil {
		t.Skip("git without sha256")
	}
	run(t, dir, "git", "config", "user.email", "a@b.c")
	run(t, dir, "git", "config", "user.name", "a")
	d58Commit(t, dir, "a.txt", "one\n")
	out, _ := git(dir, "rev-parse", "HEAD")
	h := strings.TrimSpace(string(out))
	if len(h) != 64 {
		t.Fatalf("hash %q", h)
	}
	if r := gitShow(dir, h); r["ok"] != true {
		t.Fatalf("gitshow: %v", r)
	}
	if r := gitDiff(dir, h, "a.txt", ""); r["ok"] != true || !strings.Contains(r["patch"].(string), "+one") {
		t.Fatalf("gitdiff: %v", r)
	}
}

func TestD58AllOnUnbornBranch(t *testing.T) {
	dir := d58Repo(t)
	d58Commit(t, dir, "a.txt", "one\n")
	run(t, dir, "git", "checkout", "-q", "--orphan", "empty")
	if r := gitLog(dir, "*"); len(r["commits"].([]map[string]any)) == 0 {
		t.Fatalf("all-branches graph is empty on a branch without commits: %v", r)
	}
}

func TestD58StagedThenRemoved(t *testing.T) {
	dir := d58Repo(t)
	d58Commit(t, dir, "a.txt", "one\n")
	os.WriteFile(filepath.Join(dir, "b.txt"), []byte("two\n"), 0o644)
	run(t, dir, "git", "add", "b.txt")
	os.Remove(filepath.Join(dir, "b.txt"))
	if r := gitLog(dir, ""); r["dirty"] != false {
		t.Fatalf("nothing differs from the last commit, yet dirty: %v", r["flags"])
	}
	os.WriteFile(filepath.Join(dir, "a.txt"), []byte("changed\n"), 0o644)
	if r := gitLog(dir, ""); r["dirty"] != true {
		t.Fatal("a changed file is not dirty")
	}
}

func TestD58UnstagedButKept(t *testing.T) {
	dir := d58Repo(t)
	d58Commit(t, dir, "a.txt", "one\n")
	run(t, dir, "git", "rm", "-q", "--cached", "a.txt")
	files := gitShowWorkTree(dir)["files"].([]map[string]any)
	if len(files) != 1 || files[0]["path"] != "a.txt" {
		t.Fatalf("files: %v", files)
	}
}

func TestD58LinkTargetWithNewline(t *testing.T) {
	if runtime.GOOS == "windows" {
		t.Skip("symlinks")
	}
	dir := d58Repo(t)
	d58Commit(t, dir, "a.txt", "one\n")
	if err := os.Symlink("x\ny", filepath.Join(dir, "l")); err != nil {
		t.Skip(err)
	}
	p := gitDiffWorkTree(dir, "l", "")["patch"].(string)
	lines := strings.Split(strings.TrimSuffix(p, "\n"), "\n")
	if lines[0] != "@@ -0,0 +1,2 @@" || len(lines) != 3 {
		t.Fatalf("patch %q", p)
	}
	for _, l := range lines[1:] {
		if !strings.HasPrefix(l, "+") {
			t.Fatalf("patch %q", p)
		}
	}
}
