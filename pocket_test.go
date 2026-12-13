package main

import (
	"encoding/json"
	"os"
	"path/filepath"
	"strings"
	"testing"
)

func pocketCards(t *testing.T, s *server, root string) []pocketCard {
	t.Helper()
	r := s.pocketGet(root)
	if r["ok"] != true {
		t.Fatalf("pocket: %v", r)
	}
	return r["cards"].([]pocketCard)
}

func pocketJSON(cards ...pocketCard) string { b, _ := json.Marshal(cards); return string(b) }

// The pocket: pinned cards are shared by all projects, the others belong to one; the input is checked; files are written whole.
func TestPocket(t *testing.T) {
	home := t.TempDir()
	t.Setenv("HOME", home)
	t.Setenv("USERPROFILE", home)
	s, a, b := &server{}, t.TempDir(), t.TempDir()
	if got := pocketCards(t, s, a); len(got) != 0 {
		t.Fatalf("empty pocket: %v", got)
	}
	pin := pocketCard{Code: "log()", Path: "x.ts", First: "log()", Pin: true, Root: "~/a"}
	own := pocketCard{Code: "if (a) {\n  b()\n}", Path: "src/y.ts", First: "if (a) {", Pos: []int{3, 1}}
	if r := s.pocketSave(&request{Text: pocketJSON(own, pin)}, a); r["ok"] != true {
		t.Fatalf("save: %v", r)
	}
	got := pocketCards(t, s, a)
	if len(got) != 2 || got[0].Code != pin.Code || got[1].Pin || got[1].Code != own.Code || len(got[1].Pos) != 2 {
		t.Fatalf("project a: pinned first, then its own, pos kept: %+v", got)
	}
	if got := pocketCards(t, s, b); len(got) != 1 || got[0].Code != pin.Code || got[0].Root != pin.Root {
		t.Fatalf("project b sees only the pinned card, with its root: %+v", got)
	}
	if r := s.pocketSave(&request{Text: "[]"}, b); r["ok"] != true { // b drops the pinned card: gone for a too, a keeps its own
		t.Fatalf("save b: %v", r)
	}
	if got := pocketCards(t, s, a); len(got) != 1 || got[0].Code != own.Code {
		t.Fatalf("after b unpinned: %+v", got)
	}
	ten := make([]pocketCard, 10)
	for i := range ten {
		ten[i] = pocketCard{Code: strings.Repeat("x", i+1), Path: "p", First: "x"}
	}
	for name, text := range map[string]string{
		"ten cards":     pocketJSON(ten...),
		"long code":     pocketJSON(pocketCard{Code: strings.Repeat("a", pocketCode+1)}),
		"long path":     pocketJSON(pocketCard{Code: "a", Path: strings.Repeat("p", pocketLine+1)}),
		"long root":     pocketJSON(pocketCard{Code: "a", Root: strings.Repeat("r", pocketLine+1)}),
		"three numbers": pocketJSON(pocketCard{Code: "a", Pos: []int{1, 2, 3}}),
		"pos outside":   pocketJSON(pocketCard{Code: "a", Pos: []int{1, 10001}}),
		"empty code":    pocketJSON(pocketCard{Path: "p"}),
		"not json":      "{",
		"too much text": "[" + strings.Repeat(" ", pocketTextMax) + "]",
	} {
		if r := s.pocketSave(&request{Text: text}, a); r["ok"] != false {
			t.Fatalf("%s: accepted: %v", name, r)
		}
	}
	if got := pocketCards(t, s, a); len(got) != 1 || got[0].Code != own.Code {
		t.Fatalf("a refused save changed nothing: %+v", got)
	}
	ents, _ := os.ReadDir(filepath.Join(home, ".beacon", "pocket"))
	for _, e := range ents {
		if !strings.HasSuffix(e.Name(), ".json") {
			t.Fatalf("a temporary file stayed: %s", e.Name())
		}
	}
	if len(ents) != 3 {
		t.Fatalf("pinned.json and one file for each of the two projects: %d files", len(ents))
	}
	put(t, filepath.Join(home, ".beacon", "pocket", "pinned.json"), "not json")
	if got := pocketCards(t, s, a); len(got) != 1 {
		t.Fatalf("a broken file is no cards: %+v", got)
	}
}
