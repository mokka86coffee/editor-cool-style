package main

import (
	"os"
	"path/filepath"
	"reflect"
	"testing"
)

// The switches of the search window: the case counts, whole words, a pattern.
func TestSearchFlags(t *testing.T) {
	root := t.TempDir()
	body := "const name = 1;\r\nconst nameFrom = 2;\nconst Name = 3;\nringName\nnameFrom + name\nимяДлинное имя\nfoo(bar)\nx $name\n\xff\xfe naïve ok\n"
	if err := os.WriteFile(filepath.Join(root, "a.ts"), []byte(body), 0o644); err != nil {
		t.Fatal(err)
	}
	c, w, re := how{Case: true}, how{Word: true}, how{Re: true}
	type place struct{ line, col, n int }
	for _, x := range []struct {
		q    string
		hw   how
		want []place
	}{
		{"name", how{}, []place{{1, 6, 4}, {2, 6, 4}, {3, 6, 4}, {4, 4, 4}, {5, 0, 4}, {8, 3, 4}}},
		{"Name", how{}, []place{{1, 6, 4}, {2, 6, 4}, {3, 6, 4}, {4, 4, 4}, {5, 0, 4}, {8, 3, 4}}}, // Aa off: the case never counts
		{"NAME", w, []place{{1, 6, 4}, {3, 6, 4}, {5, 11, 4}, {8, 3, 4}}},
		{"N.ME", re, []place{{1, 6, 4}, {2, 6, 4}, {3, 6, 4}, {4, 4, 4}, {5, 0, 4}, {8, 3, 4}}},
		{"ИМЯ", w, []place{{6, 11, 3}}},
		{"Name", c, []place{{3, 6, 4}, {4, 4, 4}}},
		{"name", c, []place{{1, 6, 4}, {2, 6, 4}, {5, 0, 4}, {8, 3, 4}}},
		{"name", w, []place{{1, 6, 4}, {3, 6, 4}, {5, 11, 4}, {8, 3, 4}}},
		{"name", how{Case: true, Word: true}, []place{{1, 6, 4}, {5, 11, 4}, {8, 3, 4}}},
		{"имя", w, []place{{6, 11, 3}}},
		{"foo(", w, []place{{7, 0, 4}}},
		{"n.me", how{}, nil},
		{"n.me", re, []place{{1, 6, 4}, {2, 6, 4}, {3, 6, 4}, {4, 4, 4}, {5, 0, 4}, {8, 3, 4}}},
		{"n.me", how{Re: true, Case: true, Word: true}, []place{{1, 6, 4}, {5, 11, 4}, {8, 3, 4}}},
		{"name|nameFrom", how{Re: true, Case: true, Word: true}, []place{{1, 6, 4}, {2, 6, 8}, {5, 0, 8}, {8, 3, 4}}},
		{`\d;$`, re, []place{{1, 13, 2}, {2, 17, 2}, {3, 13, 2}}}, // also before \r\n
		{`\Same\b`, re, []place{{1, 6, 4}, {3, 6, 4}, {4, 4, 4}, {5, 11, 4}, {8, 3, 4}}},
		{"na.ve", re, []place{{9, 3, 5}}},
		{"q*", re, nil}, // an empty match is none
	} {
		r := (&server{}).search(root, x.q, false, x.hw)
		if r["ok"] != true {
			t.Errorf("%q %+v: %v", x.q, x.hw, r)
			continue
		}
		var got []place
		for _, h := range r["hits"].([]map[string]any) {
			got = append(got, place{h["line"].(int), h["col"].(int), h["n"].(int)})
		}
		if !reflect.DeepEqual(got, x.want) {
			t.Errorf("%q %+v: got %v, want %v", x.q, x.hw, got, x.want)
		}
	}
	for _, hw := range []how{re, {Re: true, Word: true}} {
		for _, q := range []string{"na(me", "a)(b", "(?=x)"} {
			if r := (&server{}).search(root, q, false, hw); r["ok"] != false || r["err"] != "bad pattern" {
				t.Errorf("%q %+v: %v, want bad pattern", q, hw, r)
			}
		}
	}
	// a name's usages do not read the switches
	a := (&server{}).search(root, "name", true, how{})
	if b := (&server{}).search(root, "name", true, how{Case: true, Word: true, Re: true}); !reflect.DeepEqual(a, b) {
		t.Errorf("usages with switches: %v, want %v", b, a)
	}
}
