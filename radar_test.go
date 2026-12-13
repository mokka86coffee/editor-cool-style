package main

import (
	"fmt"
	"os"
	"path/filepath"
	"strings"
	"testing"
)

// The project radar reads gitchanges: per file the line counts against the
// last commit and, for the whole answer, where the opened folder sits in the
// repository ("prefix"), so the page keeps only the files under that folder.

func radarWrite(t *testing.T, dir, name, text string) {
	t.Helper()
	p := filepath.Join(dir, filepath.FromSlash(name))
	if err := os.MkdirAll(filepath.Dir(p), 0o755); err != nil {
		t.Fatal(err)
	}
	if err := os.WriteFile(p, []byte(text), 0o644); err != nil {
		t.Fatal(err)
	}
}

func radarFiles(t *testing.T, r map[string]any) map[string]map[string]any {
	t.Helper()
	if r["ok"] != true {
		t.Fatalf("gitchanges failed: %v", r)
	}
	by := map[string]map[string]any{}
	for _, f := range r["files"].([]map[string]any) {
		by[f["path"].(string)] = f
	}
	return by
}

func radarCounts(t *testing.T, by map[string]map[string]any, path string, add, del int) {
	t.Helper()
	f, ok := by[path]
	if !ok {
		t.Errorf("%s is not listed: %v", path, by)
		return
	}
	if f["add"] != add || f["del"] != del {
		t.Errorf("%s: add %v del %v, want %d %d", path, f["add"], f["del"], add, del)
	}
}

func TestRadarCounts(t *testing.T) {
	repo := testRepo(t)
	radarWrite(t, repo, "src/mod.go", "a\nb\nc\n")
	radarWrite(t, repo, "src/gone.go", "1\n2\n3\n4\n")
	radarWrite(t, repo, "src/old.go", "x\ny\nz\nw\nv\n")
	radarWrite(t, repo, "pic.bin", "a\x00b")
	radarWrite(t, repo, "-x", "dash\n")
	run(t, repo, "git", "add", "-A")
	run(t, repo, "git", "commit", "-q", "-m", "second")

	radarWrite(t, repo, "src/mod.go", "a\nB\nc\nd\n")                   // one changed, one added
	os.Remove(filepath.Join(repo, "src", "gone.go"))                    // deleted, not staged
	run(t, repo, "git", "mv", "src/old.go", "src/new.go")               // renamed, staged
	radarWrite(t, repo, "src/fresh.go", "1\n2\n3")                      // untracked, no newline at the end
	radarWrite(t, repo, "pic.bin", "a\x00c\x00")                        // binary
	radarWrite(t, repo, "-x", "dash\nmore\n")                           // a name that looks like an option
	radarWrite(t, repo, "blob.dat", "q\x00q")                           // untracked binary
	radarWrite(t, repo, "big.txt", strings.Repeat("x\n", maxFile/2+10)) // untracked, too big to count

	s := &server{}
	r := s.gitChanges(repo)
	if r["prefix"] != "" {
		t.Errorf("prefix at the top: %q", r["prefix"])
	}
	by := radarFiles(t, r)
	radarCounts(t, by, "src/mod.go", 2, 1)
	radarCounts(t, by, "src/gone.go", 0, 4)
	radarCounts(t, by, "src/new.go", 0, 0)
	if by["src/new.go"]["from"] != "src/old.go" {
		t.Errorf("rename: %v", by["src/new.go"])
	}
	radarCounts(t, by, "src/fresh.go", 3, 0)
	radarCounts(t, by, "pic.bin", -1, -1)
	radarCounts(t, by, "-x", 1, 0)
	radarCounts(t, by, "blob.dat", -1, -1)
	radarCounts(t, by, "big.txt", -1, -1)
}

// An untracked symlink is never followed: it has no counts, even when it
// points to a regular file outside the repository.
func TestRadarSymlink(t *testing.T) {
	repo := testRepo(t)
	out := filepath.Join(t.TempDir(), "secret.txt")
	if err := os.WriteFile(out, []byte("1\n2\n3\n"), 0o644); err != nil {
		t.Fatal(err)
	}
	if err := os.Symlink(out, filepath.Join(repo, "link.txt")); err != nil {
		t.Skip("no symlinks here:", err)
	}
	radarWrite(t, repo, "plain.txt", "a\n")
	by := radarFiles(t, (&server{}).gitChanges(repo))
	radarCounts(t, by, "link.txt", -1, -1)
	radarCounts(t, by, "plain.txt", 1, 0)
}

// One gitchanges call counts the lines of at most 200 untracked files (in
// git's order); the rest have -1, which the page shows as no number.
func TestRadarBudget(t *testing.T) {
	repo := testRepo(t)
	for i := 0; i < 300; i++ {
		radarWrite(t, repo, fmt.Sprintf("n/f%03d.txt", i), "a\n")
	}
	by := radarFiles(t, (&server{}).gitChanges(repo))
	for i := 0; i < 300; i++ {
		if i < 200 {
			radarCounts(t, by, fmt.Sprintf("n/f%03d.txt", i), 1, 0)
		} else {
			radarCounts(t, by, fmt.Sprintf("n/f%03d.txt", i), -1, -1)
		}
	}
}

func TestRadarPrefix(t *testing.T) {
	repo := testRepo(t)
	radarWrite(t, repo, "web/js/app.js", "1\n")
	run(t, repo, "git", "add", "-A")
	run(t, repo, "git", "commit", "-q", "-m", "second")
	radarWrite(t, repo, "web/js/app.js", "1\n2\n")
	radarWrite(t, repo, "a.txt", "changed\n") // above the opened folder

	s := &server{}
	r := s.gitChanges(filepath.Join(repo, "web"))
	if r["prefix"] != "web/" {
		t.Fatalf("prefix in a subfolder: %q", r["prefix"])
	}
	by := radarFiles(t, r)
	radarCounts(t, by, "web/js/app.js", 1, 0)
	// the page keeps what starts with the prefix and cuts it off: "js/app.js"; "a.txt" is outside
	kept := []string{}
	for p := range by {
		if strings.HasPrefix(p, r["prefix"].(string)) {
			kept = append(kept, strings.TrimPrefix(p, r["prefix"].(string)))
		}
	}
	if len(kept) != 1 || kept[0] != "js/app.js" {
		t.Errorf("relative paths under the opened folder: %v", kept)
	}
}

func TestRadarNotGit(t *testing.T) {
	dir := t.TempDir()
	radarWrite(t, dir, "a.txt", "1\n")
	s := &server{}
	if r := s.gitChanges(dir); r["ok"] != true || r["none"] != true {
		t.Errorf("not a git folder: %v", r)
	}
}

func TestNumCounts(t *testing.T) {
	c := numCounts([]byte("1\t2\ta.go\x00-\t-\tb.png\x003\t0\t\x00old.go\x00new.go\x00"))
	if c["a.go"] != [2]int{1, 2} || c["b.png"] != [2]int{-1, -1} || c["new.go"] != [2]int{3, 0} || len(c) != 3 {
		t.Errorf("numstat: %v", c)
	}
}
