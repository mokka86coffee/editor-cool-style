package main

import (
	"os"
	"os/exec"
	"path/filepath"
	"reflect"
	"strings"
	"testing"
)

// d144Repo is a repository with one commit of base.txt.
func d144Repo(t *testing.T) string {
	dir, err := filepath.EvalSymlinks(t.TempDir())
	if err != nil {
		t.Fatal(err)
	}
	run(t, dir, "git", "init", "-q", "-b", "main")
	run(t, dir, "git", "config", "user.email", "a@b.c")
	run(t, dir, "git", "config", "user.name", "a")
	d144Write(t, dir, "base.txt", "one\n")
	run(t, dir, "git", "add", ".")
	run(t, dir, "git", "commit", "-q", "-m", "c1")
	return dir
}

func d144Write(t *testing.T, dir, name, text string) {
	if err := os.WriteFile(filepath.Join(dir, name), []byte(text), 0o644); err != nil {
		t.Fatal(err)
	}
}

// D144: opening the commit window takes everything, a file left in conflict
// (UU) after a merge included, so git can make the merge commit.
func TestD144OpenAddsAllAfterConflict(t *testing.T) {
	dir := d144Merge(t)
	d144Write(t, dir, "base.txt", "both\n")
	d144Write(t, dir, "new.txt", "new\n")
	r := (&server{}).gitChangesAdd(dir)
	if r["ok"] != true {
		t.Fatalf("refused: %v", r)
	}
	got := map[string]string{}
	for _, f := range r["files"].([]map[string]any) {
		if f["staged"] != true || f["y"] != " " {
			t.Errorf("not staged whole: %v", f)
		}
		got[f["path"].(string)] = f["x"].(string)
	}
	if got["base.txt"] != "M" || got["new.txt"] != "A" {
		t.Fatalf("files after opening: %v", got)
	}
	if out, err := exec.Command("git", "-C", dir, "commit", "--no-edit").CombinedOutput(); err != nil {
		t.Fatalf("merge commit refused: %v %s", err, out)
	}
}

// D144: a conflict block in the lines a commit adds stops it; a lone
// "=======" (markdown) or a block already in the last commit does not.
func TestD144ConflictMarkers(t *testing.T) {
	dir := d144Repo(t)
	d144Write(t, dir, "old.txt", "<<<<<<< HEAD\na\n=======\nb\n>>>>>>> x\n")
	run(t, dir, "git", "add", ".")
	run(t, dir, "git", "commit", "-q", "-m", "old block")
	if m, err := stagedMarkers(dir); err != nil || len(m) != 0 {
		t.Fatalf("nothing staged, markers: %v", m)
	}
	d144Write(t, dir, "old.txt", "<<<<<<< HEAD\na\n=======\nb\n>>>>>>> x\nmore\n")
	d144Write(t, dir, "doc.md", "Title\n=======\ntext\n")
	d144Write(t, dir, "half.txt", "<<<<<<< HEAD\nonly the start\n")
	d144Write(t, dir, "with space.txt", "x\n<<<<<<< HEAD\na\n=======\nb\n>>>>>>> side\n")
	d144Write(t, dir, "crlf.txt", "<<<<<<< HEAD\r\na\r\n=======\r\nb\r\n>>>>>>> side\r\n")
	d144Write(t, dir, "unstaged.txt", "<<<<<<< HEAD\na\n=======\nb\n>>>>>>> side\n")
	run(t, dir, "git", "add", "old.txt", "doc.md", "half.txt", "with space.txt", "crlf.txt")
	want := []string{"crlf.txt", "with space.txt"}
	if m, err := stagedMarkers(dir); err != nil || !reflect.DeepEqual(m, want) {
		t.Fatalf("markers %v %v, want %v", m, err, want)
	}
}

// D144: an added line "++ x" shows in the diff as "+++ x": inside a hunk it
// is a line, not the name of the next file.
func TestD144MarkersPlusLine(t *testing.T) {
	dir := d144Repo(t)
	d144Write(t, dir, "a.txt", "++ x\n<<<<<<< HEAD\na\n=======\nb\n>>>>>>> side\n")
	d144Write(t, dir, "b.txt", "keep\n++ y\n")
	run(t, dir, "git", "add", ".")
	if m, err := stagedMarkers(dir); err != nil || !reflect.DeepEqual(m, []string{"a.txt"}) {
		t.Fatalf("markers %v %v, want [a.txt]", m, err)
	}
}

// D144: when git cannot say what is staged, the check fails instead of
// letting the commit start.
func TestD144MarkersError(t *testing.T) {
	if m, err := stagedMarkers(t.TempDir()); err == nil {
		t.Fatalf("no error outside a repository, markers %v", m)
	}
}

// d144Merge stops a merge with a conflict in base.txt, the markers left in.
func d144Merge(t *testing.T) string {
	dir := d144Repo(t)
	run(t, dir, "git", "checkout", "-q", "-b", "side")
	d144Write(t, dir, "base.txt", "side\n")
	run(t, dir, "git", "commit", "-qam", "side")
	run(t, dir, "git", "checkout", "-q", "main")
	d144Write(t, dir, "base.txt", "main\n")
	run(t, dir, "git", "commit", "-qam", "main")
	_, _ = git(dir, "merge", "side")
	return dir
}

// d144Unmerged are the paths git still holds in conflict.
func d144Unmerged(t *testing.T, dir string) []string {
	out, err := git(dir, "diff", "--name-only", "--diff-filter=U")
	if err != nil {
		t.Fatal(err)
	}
	return strings.Fields(string(out))
}

// D144: opening the commit window leaves a file that still holds a conflict
// block out of the index: a merge conflict stays unresolved (UU), a new or
// changed file with a block stays unstaged; the rest is taken. Fixed on disk,
// the next opening takes it.
func TestD144OpenKeepsMarkedFilesOut(t *testing.T) {
	dir := d144Merge(t)
	d144Write(t, dir, "new.txt", "new\n")
	d144Write(t, dir, "мой файл.txt", "x\n<<<<<<< HEAD\na\n=======\nb\n>>>>>>> side\n")
	d144Write(t, dir, "doc.md", "Title\n=======\ntext\n")
	r := (&server{}).gitChangesAdd(dir)
	if r["ok"] != true {
		t.Fatalf("refused: %v", r)
	}
	if u := d144Unmerged(t, dir); !reflect.DeepEqual(u, []string{"base.txt"}) {
		t.Fatalf("unmerged after opening: %v", u)
	}
	got := map[string]string{}
	for _, f := range r["files"].([]map[string]any) {
		got[f["path"].(string)] = f["x"].(string) + f["y"].(string)
	}
	if got["new.txt"] != "A " || got["doc.md"] != "A " || got["мой файл.txt"] != "??" || got["base.txt"] != "UU" {
		t.Fatalf("files after opening: %v", got)
	}
	d144Write(t, dir, "base.txt", "both\n")
	d144Write(t, dir, "мой файл.txt", "x\n")
	(&server{}).gitChangesAdd(dir)
	if u := d144Unmerged(t, dir); len(u) != 0 {
		t.Fatalf("still unmerged after the fix: %v", u)
	}
	if out, err := git(dir, "status", "--porcelain"); err != nil || strings.Contains(string(out), "?") || strings.Contains(string(out), " M") {
		t.Fatalf("not all taken after the fix: %q", out)
	}
}

// D144: a conflict still open stops the commit with the file named, even
// when the files are ticked by hand and the block is not staged.
func TestD144ConflictsStopCommit(t *testing.T) {
	dir := d144Merge(t)
	if c, err := commitConflicts(dir); err != nil || !reflect.DeepEqual(c, []string{"base.txt"}) {
		t.Fatalf("conflicts %v %v, want [base.txt]", c, err)
	}
	d144Write(t, dir, "base.txt", "both\n")
	run(t, dir, "git", "add", "base.txt")
	if c, err := commitConflicts(dir); err != nil || len(c) != 0 {
		t.Fatalf("conflicts after the fix %v %v", c, err)
	}
}

// Opening the commit window stages once: gitchanges with def names every file
// that stops the commit, the same ones gitprep with def names.
func TestD144OpenNamesConflicts(t *testing.T) {
	dir := d144Merge(t)
	block := "<<<<<<< HEAD\na\n=======\nb\n>>>>>>> side\n"
	d144Write(t, dir, "staged.txt", block)
	run(t, dir, "git", "add", "staged.txt") // in the index already: git add leaves nothing out for it
	d144Write(t, dir, "new.txt", block)
	s := &server{tmp: t.TempDir()}
	want := []string{"base.txt", "new.txt", "staged.txt"}
	if r := s.gitChangesAdd(dir); !reflect.DeepEqual(r["markers"], want) || r["files"] == nil {
		t.Fatalf("opening: markers %v, want %v", r["markers"], want)
	}
	if r := s.gitPrep(&conn{srv: s}, &request{Def: true}, dir); !reflect.DeepEqual(r["markers"], want) {
		t.Fatalf("gitprep: %v, want the same markers %v", r, want)
	}
	for _, f := range want {
		d144Write(t, dir, f, "fixed\n")
	}
	if r := s.gitChangesAdd(dir); r["markers"] != nil || r["markErr"] != nil {
		t.Fatalf("after the fix: %v", r)
	}
}
