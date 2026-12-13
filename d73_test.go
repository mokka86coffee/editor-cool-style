package main

import (
	"os"
	"path/filepath"
	"testing"
)

// D73: an unsaved buffer emptied on the page is the text to search, not "no text sent":
// the declaration saved on disk is not offered from it.
func TestDefEmptyBuffer(t *testing.T) {
	root, err := filepath.EvalSymlinks(t.TempDir())
	if err != nil {
		t.Fatal(err)
	}
	if err := os.WriteFile(filepath.Join(root, "a.js"), []byte("function plain() { return 1; }\nplain();\n"), 0o644); err != nil {
		t.Fatal(err)
	}
	r := (&server{}).def(&request{Path: "a.js", Text: "plain", Line: 2, Src: "", Buf: true}, root)
	if r["ok"] != true {
		t.Fatalf("not ok: %v", r["err"])
	}
	defs, _ := r["defs"].([]map[string]any)
	for _, b := range defs {
		if b["path"] == "a.js" {
			t.Errorf("a block from the saved file, not the empty buffer: %v", b)
		}
	}
}
