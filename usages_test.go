package main

import (
	"os"
	"path/filepath"
	"sort"
	"strconv"
	"strings"
	"testing"
	"time"
)

// usagesIn runs the search over a folder made of files and returns "path:line" of every hit, plus the hits.
func usagesIn(t *testing.T, files map[string]string, q string, def bool) ([]string, []map[string]any) {
	t.Helper()
	root := t.TempDir()
	for name, body := range files {
		if err := os.WriteFile(filepath.Join(root, name), []byte(body), 0o644); err != nil {
			t.Fatal(err)
		}
	}
	r := (&server{}).search(root, q, def, how{})
	hits := r["hits"].([]map[string]any)
	var got []string
	for _, h := range hits {
		got = append(got, h["path"].(string)+":"+strconv.Itoa(h["line"].(int)))
	}
	sort.Strings(got)
	return got, hits
}

func TestUsagesWholeName(t *testing.T) {
	files := map[string]string{"a.js": "get(1)\ngetUser()\ntarget\nget_\n$get\nx.get()\nconst get = 1\n"}
	got, _ := usagesIn(t, files, "get", true)
	want := []string{"a.js:1", "a.js:6", "a.js:7"}
	if len(got) != len(want) || got[0] != want[0] || got[1] != want[1] || got[2] != want[2] {
		t.Fatalf("usages of get: got %v, want %v", got, want)
	}
}

func TestUsagesWholeNameAnyScript(t *testing.T) {
	files := map[string]string{"u.js": "имяДлинное()\nимя2\nимя + 1\nfoo(имя)\n"}
	got, _ := usagesIn(t, files, "имя", true)
	if len(got) != 2 || got[0] != "u.js:3" || got[1] != "u.js:4" {
		t.Fatalf("usages of имя: got %v, want [u.js:3 u.js:4]", got)
	}
}

func TestUsagesSecondOccurrenceOnLine(t *testing.T) {
	_, hits := usagesIn(t, map[string]string{"a.js": "getUser(get)\n"}, "get", true)
	if len(hits) != 1 || hits[0]["col"].(int) != 8 {
		t.Fatalf("hit should point at the whole name (col 8): %v", hits)
	}
	_, hits = usagesIn(t, map[string]string{"u.js": "имяДлинное(имя)\n"}, "имя", true)
	if len(hits) != 1 || hits[0]["col"].(int) != 11 {
		t.Fatalf("hit should point at the whole name (col 11): %v", hits)
	}
}

func TestUsagesCaseRulesUnchanged(t *testing.T) {
	files := map[string]string{"a.js": "Get()\nget()\n"}
	if got, _ := usagesIn(t, files, "get", true); len(got) != 1 || got[0] != "a.js:2" {
		t.Fatalf("a name is matched with its case: got %v", got)
	}
	if got, _ := usagesIn(t, files, "get", false); len(got) != 2 {
		t.Fatalf("plain lowercase search ignores case: got %v", got)
	}
	if got, _ := usagesIn(t, files, "GET", false); len(got) != 2 {
		t.Fatalf("plain search with capitals ignores case: got %v", got)
	}
}

func TestPlainSearchStaysSubstring(t *testing.T) {
	files := map[string]string{"a.js": "get(1)\ngetUser()\ntarget\n"}
	if got, _ := usagesIn(t, files, "get", false); len(got) != 3 {
		t.Fatalf("typed text is a substring search: got %v", got)
	}
}

func TestUsagesLongLineIsFast(t *testing.T) {
	line := strings.Repeat("яя", 1<<18) + " я\n" // 1 MB of я inside one word, then the whole name
	start := time.Now()
	_, hits := usagesIn(t, map[string]string{"m.js": line}, "я", true)
	if d := time.Since(start); d > time.Second {
		t.Fatalf("took %v", d)
	}
	if len(hits) != 1 || hits[0]["col"].(int) != 1<<19+1 {
		t.Fatalf("the whole я at the end: %v", len(hits))
	}
}

func TestUsagesDeclarationAnyScript(t *testing.T) {
	files := map[string]string{"u.js": "foo(имя)\nconst имя = 1\nfunction имяХ() {}\n"}
	_, hits := usagesIn(t, files, "имя", true)
	if len(hits) != 2 || hits[0]["line"].(int) != 2 || hits[0]["def"] != true || hits[1]["def"] != nil {
		t.Fatalf("const имя first and marked, имяХ not a declaration of имя: %v", hits)
	}
	files = map[string]string{"u.js": "function имяХ() {}\n"}
	if _, hits := usagesIn(t, files, "имя", true); len(hits) != 0 {
		t.Fatalf("имяХ is not имя: %v", hits)
	}
}

func TestUsagesFilesCountsOnlyHits(t *testing.T) {
	root := t.TempDir()
	os.WriteFile(filepath.Join(root, "a.js"), []byte("getUser()\n"), 0o644)
	os.WriteFile(filepath.Join(root, "b.js"), []byte("get()\n"), 0o644)
	if r := (&server{}).search(root, "get", true, how{}); r["files"].(int) != 1 {
		t.Fatalf("files = %v, want 1", r["files"])
	}
}

// one long name of я, then the whole name: found in one pass, lowered once
func TestFindInFoldIsLinear(t *testing.T) {
	line := []byte(strings.Repeat("Яя", 1<<18) + " Я")
	start := time.Now()
	if at := findIn(line, "я", true, true); at != len(line)-2 {
		t.Fatalf("at = %d, want %d", at, len(line)-2)
	}
	if d := time.Since(start); d > time.Second {
		t.Fatalf("took %v", d)
	}
}
