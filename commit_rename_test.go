package main

import (
	"os"
	"path/filepath"
	"testing"
)

// D452: the tick of a renamed file is the whole rename. Taken off, neither the
// new name nor the removal of the old one is in the commit; put back, both are.
func TestD452TickOfRenamedFile(t *testing.T) {
	unixOnly(t)
	t.Setenv("HOME", t.TempDir())
	t.Setenv("GIT_CONFIG_GLOBAL", os.DevNull)
	t.Setenv("GIT_CONFIG_NOSYSTEM", "1")
	const text = "one\ntwo\nthree\nfour\n"
	s := &server{}

	// open is the commit window just opened: a.txt renamed to b.txt, base.txt changed, all ticked.
	open := func(t *testing.T) string {
		t.Helper()
		dir := d144Repo(t)
		d144Write(t, dir, "a.txt", text)
		run(t, dir, "git", "add", ".")
		run(t, dir, "git", "commit", "-q", "-m", "c2")
		if err := os.Rename(filepath.Join(dir, "a.txt"), filepath.Join(dir, "b.txt")); err != nil {
			t.Fatal(err)
		}
		d144Write(t, dir, "base.txt", "two\n")
		if r := s.gitChangesAdd(dir); r["ok"] != true {
			t.Fatal(r)
		}
		d452Is(t, dir, "R  a.txt -> b.txt\nM  base.txt\n", "status", "--porcelain")
		return dir
	}
	tick := func(t *testing.T, dir, path string, on bool) {
		t.Helper()
		if r := s.gitStage(&request{Path: path, Push: on}, dir); r["ok"] != true {
			t.Fatalf("%s %v: %v", path, on, r)
		}
	}
	commit := func(t *testing.T, dir, want string) {
		t.Helper()
		run(t, dir, "git", "commit", "-q", "-m", "c3")
		d452Is(t, dir, want, "show", "--format=", "--name-status", "-M", "HEAD")
		if b, err := os.ReadFile(filepath.Join(dir, "b.txt")); err != nil || string(b) != text {
			t.Errorf("b.txt on disk: %q %v", b, err)
		}
	}
	const whole = "R100\ta.txt\tb.txt\nM\tbase.txt\n"

	t.Run("off", func(t *testing.T) {
		dir := open(t)
		tick(t, dir, "b.txt", false)
		commit(t, dir, "M\tbase.txt\n")
		d452Is(t, dir, " D a.txt\n?? b.txt\n", "status", "--porcelain")
	})
	t.Run("on", func(t *testing.T) {
		dir := open(t)
		commit(t, dir, whole)
		d452Is(t, dir, "", "status", "--porcelain")
	})
	t.Run("off and on again", func(t *testing.T) {
		dir := open(t)
		tick(t, dir, "b.txt", false)
		tick(t, dir, "b.txt", true)
		commit(t, dir, whole)
	})
	t.Run("off, then both names by hand", func(t *testing.T) { // the list has two rows by then
		dir := open(t)
		tick(t, dir, "b.txt", false)
		tick(t, dir, "a.txt", true)
		tick(t, dir, "b.txt", true)
		commit(t, dir, whole)
	})
	t.Run("the old name is a file again", func(t *testing.T) { // its new text was not ticked: it stays out
		dir := open(t)
		tick(t, dir, "b.txt", false)
		d144Write(t, dir, "a.txt", "other\n")
		tick(t, dir, "b.txt", true)
		commit(t, dir, "A\tb.txt\nM\tbase.txt\n")
		d452Is(t, dir, " M a.txt\n", "status", "--porcelain")
	})
	t.Run("the window opened in another repository between", func(t *testing.T) {
		dir := open(t)
		tick(t, dir, "b.txt", false)
		open(t)
		tick(t, dir, "b.txt", true)
		commit(t, dir, whole)
	})
	t.Run("another file off", func(t *testing.T) {
		dir := open(t)
		tick(t, dir, "base.txt", false)
		commit(t, dir, "R100\ta.txt\tb.txt\n")
	})
}

func d452Is(t *testing.T, dir, want string, args ...string) {
	t.Helper()
	if out, err := git(dir, args...); err != nil || string(out) != want {
		t.Errorf("git %v: %q %v, want %q", args, out, err, want)
	}
}
