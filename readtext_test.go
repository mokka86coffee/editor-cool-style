package main

import (
	"os"
	"path/filepath"
	"strings"
	"testing"
	"time"
)

// Р17: what each reader of a file answers when it cannot give the text.
func TestReadersRefuse(t *testing.T) {
	s, c, root := saveEnv(t)
	put(t, filepath.Join(filepath.Dir(root), "out.txt"), "x\n")
	put(t, filepath.Join(root, "ok.txt"), "one\r\ntwo\n")
	put(t, filepath.Join(root, "max.txt"), strings.Repeat("x", maxFile))
	put(t, filepath.Join(root, "big.txt"), strings.Repeat("x", maxFile+1))
	put(t, filepath.Join(root, "nul.txt"), "a\x00b\n")
	put(t, filepath.Join(root, "latenul.txt"), strings.Repeat("x", 5000)+"\x00\n")
	put(t, filepath.Join(root, "latin.txt"), "caf\xe9\n")
	put(t, filepath.Join(root, "locked.txt"), "x\n")
	if err := os.Mkdir(filepath.Join(root, "dir"), 0o755); err != nil {
		t.Fatal(err)
	}
	say := func(r map[string]any) string {
		if r["ok"] == true {
			return "ok"
		}
		e, _ := r["err"].(string)
		return e
	}
	cases := []struct{ path, open, peek, def string }{
		{"ok.txt", "ok", "ok", "ok"},
		{"max.txt", "ok", "ok", "ok"},
		{"big.txt", "file is too large", "not a file", "not a file"},
		{"nul.txt", "not a text file", "not a text file", "not a text file"},
		{"latenul.txt", "not a text file", "not a text file", "ok"},
		{"latin.txt", "not a text file", "ok", "ok"},
		{"dir", "not a file", "not a file", "not a file"},
		{"none.txt", "not a file", "not a file", "not a file"},
		{"nodir/none.txt", "folder not found", "folder not found", "folder not found"},
		{"../out.txt", "outside the opened folder", "outside the opened folder", "outside the opened folder"},
		{"/out.txt", "bad path", "bad path", "bad path"},
		{"", "bad path", "bad path", "bad path"},
	}
	p := filepath.Join(root, "locked.txt")
	if _ = os.Chmod(p, 0); os.Geteuid() != 0 {
		if _, err := os.ReadFile(p); err != nil { // Windows reads it all the same
			cases = append(cases, struct{ path, open, peek, def string }{"locked.txt", "cannot read", "not a text file", "not a text file"})
		}
	}
	t.Cleanup(func() { _ = os.Chmod(p, 0o644) })
	for _, k := range cases {
		if got := say(s.open(c, &request{Path: k.path}, root)); got != k.open {
			t.Errorf("open %q: %q, want %q", k.path, got, k.open)
		}
		if got := say(s.peek(root, k.path, 1)); got != k.peek {
			t.Errorf("peek %q: %q, want %q", k.path, got, k.peek)
		}
		if got := say(s.def(&request{Path: k.path, Text: "name", Line: 1}, root)); got != k.def {
			t.Errorf("def %q: %q, want %q", k.path, got, k.def)
		}
	}
	if r := s.open(c, &request{Path: "ok.txt"}, root); r["text"] != "one\ntwo\n" || r["crlf"] != true {
		t.Errorf("open ok.txt: %v", r)
	}
	if r := s.peek(root, "ok.txt", 1); strings.Join(r["lines"].([]string), "|") != "one|two|" {
		t.Errorf("peek ok.txt: %v", r)
	}
}

// Р17: the tree, the search and the search for a declaration walk the same
// files: not the skipped folders, not links; each has its own size limit.
func TestWalkersSameFiles(t *testing.T) {
	noSymlinks(t)
	s, _, root := saveEnv(t)
	const decl = "export function thing() {\n  return 1\n}\n"
	put(t, filepath.Join(root, "a.ts"), decl)
	put(t, filepath.Join(root, ".DS_Store"), decl)
	put(t, filepath.Join(root, "bin.ts"), decl+"\x00")
	put(t, filepath.Join(root, "large.ts"), decl+strings.Repeat("// filler\n", maxSearchLen/10))
	put(t, filepath.Join(root, "empty.ts"), "")
	for _, d := range []string{"sub", "node_modules", "sub/dist"} {
		if err := os.MkdirAll(filepath.Join(root, d), 0o755); err != nil {
			t.Fatal(err)
		}
		put(t, filepath.Join(root, d, "b.ts"), decl)
	}
	if err := os.Symlink(filepath.Join(root, "a.ts"), filepath.Join(root, "link.ts")); err != nil {
		t.Fatal(err)
	}
	files, cut := s.tree(root)
	if got := strings.Join(files, " "); got != "a.ts bin.ts empty.ts large.ts sub/b.ts" || cut {
		t.Errorf("tree: %s, cut %v", got, cut)
	}
	found := []string{}
	for _, h := range s.search(root, "function thing", false, how{})["hits"].([]map[string]any) {
		found = append(found, h["path"].(string))
	}
	if got := strings.Join(found, " "); got != ".DS_Store a.ts sub/b.ts" {
		t.Errorf("search: %s", got)
	}
	d := &defLook{root: root, seen: map[string]bool{}, text: map[string]*string{}, cfg: map[string]*tsconfig{}, stop: time.Now().Add(defTime)}
	blocks, more := d.folder("thing", "")
	if len(blocks) != 4 || more { // .DS_Store, a.ts, large.ts, sub/b.ts
		t.Errorf("def: %d blocks, more %v", len(blocks), more)
	}
}
