package main

import (
	"os"
	"path/filepath"
	"testing"
)

// Search without case finds the right line and column when lowering the text
// changes its length in bytes: broken UTF-8 and letters such as "Ⱥ" (two bytes,
// three in lower case) or "İ" (two bytes, one in lower case).
func TestSearchFoldKeepsPlaces(t *testing.T) {
	cases := []struct {
		name, file    string
		line, col, at int
	}{
		{"broken utf-8", "\xff\xff\xff\xff\nfirst\nneedle here\n", 3, 0, 0},
		{"growing letter", "ȺȺȺȺȺȺ\nab Needle\n", 2, 3, 3},
		{"shrinking letter", "İİİİİİİİİİ\nxx\nNEEDLE\n", 3, 0, 0},
		{"same line", "ȺȺ needle", 1, 3, 3},
		{"same line shrinking", "İİİ x needle", 1, 6, 6},
		// the shown text has one "?" for a run of broken bytes, "at" counts in it
		{"same line broken", "\xff\xfe needle", 1, 3, 2},
		{"broken run", "a\xff\xfe\xfd\xfc b needle", 1, 8, 5},
		{"ascii", "x Needle", 1, 2, 2},
	}
	for _, c := range cases {
		root := t.TempDir()
		if err := os.WriteFile(filepath.Join(root, "a.txt"), []byte(c.file), 0o644); err != nil {
			t.Fatal(err)
		}
		hits := (&server{}).search(root, "needle", false, how{})["hits"].([]map[string]any)
		if len(hits) != 1 {
			t.Errorf("%s: %d hits, want 1: %v", c.name, len(hits), hits)
			continue
		}
		h := hits[0]
		if h["line"] != c.line || h["col"] != c.col || h["at"] != c.at || h["n"] != 6 {
			t.Errorf("%s: line %v col %v at %v n %v, want %d %d %d 6 (%v)", c.name, h["line"], h["col"], h["at"], h["n"], c.line, c.col, c.at, h)
		}
	}
}
