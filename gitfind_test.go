package main

import (
	"os"
	"path/filepath"
	"reflect"
	"strings"
	"testing"
)

// G3: gitfind names the files of many commits at once, for the history search.
func TestGitFind(t *testing.T) {
	dir, err := filepath.EvalSymlinks(t.TempDir())
	if err != nil {
		t.Fatal(err)
	}
	run(t, dir, "git", "init", "-q")
	run(t, dir, "git", "config", "user.email", "a@b.c")
	run(t, dir, "git", "config", "user.name", "a")
	run(t, dir, "git", "config", "commit.gpgsign", "false")
	head := func() string {
		out, err := git(dir, "rev-parse", "HEAD")
		if err != nil {
			t.Fatal(err)
		}
		return strings.TrimSpace(string(out))
	}
	run(t, dir, "git", "commit", "-q", "--allow-empty", "-m", "empty")
	empty := head()
	for name, body := range map[string]string{"x y.txt": "a\n", "папка/файл.go": "b\n"} {
		p := filepath.Join(dir, name)
		if err := os.MkdirAll(filepath.Dir(p), 0o755); err != nil {
			t.Fatal(err)
		}
		if err := os.WriteFile(p, []byte(body), 0o644); err != nil {
			t.Fatal(err)
		}
	}
	run(t, dir, "git", "add", ".")
	run(t, dir, "git", "commit", "-q", "-m", "two")
	two := head()
	if err := os.WriteFile(filepath.Join(dir, "c"), []byte("c\n"), 0o644); err != nil {
		t.Fatal(err)
	}
	run(t, dir, "git", "add", "c")
	run(t, dir, "git", "commit", "-q", "-m", "c")
	c := head()

	r := gitFind(dir, []string{c, empty, two[:10]})
	if r["ok"] != true {
		t.Fatalf("refused: %v", r)
	}
	want := map[string][]string{c: {"c"}, empty: {}, two[:10]: {"x y.txt", "папка/файл.go"}}
	if got := r["files"]; !reflect.DeepEqual(got, want) {
		t.Fatalf("files = %#v, want %#v", got, want)
	}

	// a commit gone after a rebase or gc is left out, the rest still answered
	gone := strings.Repeat("0123456789", 4)
	r = gitFind(dir, []string{c, gone, empty})
	if r["ok"] != true {
		t.Fatalf("a missing hash failed the whole answer: %v", r)
	}
	if got, want := r["files"], map[string][]string{c: {"c"}, empty: {}}; !reflect.DeepEqual(got, want) {
		t.Fatalf("with a missing hash files = %#v, want %#v", got, want)
	}

	many := make([]string, 201)
	for i := range many {
		many[i] = c
	}
	if r := gitFind(dir, many); r["ok"] == true {
		t.Fatal("201 hashes taken")
	}
	for _, bad := range []string{"--output=x", "HEAD", ""} {
		if r := gitFind(dir, []string{c, bad}); r["ok"] == true {
			t.Fatalf("%q taken as a hash", bad)
		}
	}
	if _, err := os.Stat(filepath.Join(dir, "x")); err == nil {
		t.Fatal("--output=x wrote a file")
	}
	tree, _ := git(dir, "rev-parse", "HEAD^{tree}")
	// a tree is not a commit: left out like a missing one, never listed
	if r := gitFind(dir, []string{strings.TrimSpace(string(tree))}); r["ok"] == true && len(r["files"].(map[string][]string)) != 0 {
		t.Fatalf("a tree taken as a commit: %v", r)
	}
	if commands["gitfind"].turn != beside {
		t.Fatal("gitfind holds up the socket")
	}
}
