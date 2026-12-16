package main

import (
	"os"
	"os/exec"
	"path/filepath"
	"testing"
	"time"
)

// fixStates gives the state of each step by its name.
func fixStates(res map[string]any) map[string]string {
	m := map[string]string{}
	steps, _ := res["steps"].([]map[string]any)
	for _, s := range steps {
		name, _ := s["step"].(string)
		m[name], _ = s["state"].(string)
	}
	return m
}

// fixUntil asks fix until step is past "starting" (the service loads the project).
func fixUntil(t *testing.T, s *server, c *conn, root, rel, text, step string) map[string]any {
	t.Helper()
	end := time.Now().Add(60 * time.Second)
	for {
		res := s.fix(c, &request{Op: "fix", Path: rel, Text: text}, root)
		if st := fixStates(res)[step]; st != "starting" && st != "busy" || time.Now().After(end) {
			return res
		}
		time.Sleep(100 * time.Millisecond)
	}
}

// TestFixImports: the real TypeScript takes out an unused import and an unused
// name of an import; the other imports stay, in their order; nothing to take
// out: same; a text with a syntax error comes back as it was.
func TestFixImports(t *testing.T) {
	s, c, root := tsProject(t)
	put(t, filepath.Join(root, "b.ts"), "export const b = 1, unused = 2;\n")
	put(t, filepath.Join(root, "c.ts"), "export const c = 3;\n")
	src := "import { c } from './c';\nimport { useForceUpdate } from './hooks';\nimport { b, unused } from './b';\nexport const x = b + c;\n"
	res := fixUntil(t, s, c, root, "a.ts", src, "imports")
	want := "import { c } from './c';\nimport { b } from './b';\nexport const x = b + c;\n"
	if res["ok"] != true || res["text"] != want || fixStates(res)["imports"] != "changed" {
		t.Fatalf("unused imports: %#v", res)
	}
	if st := fixStates(res); st["eslint"] != "none" || st["format"] != "same" {
		t.Errorf("steps: %#v", st)
	}
	if res := s.fix(c, &request{Path: "a.ts", Text: want}, root); res["same"] != true || res["text"] != nil {
		t.Errorf("nothing to change: %#v", res)
	}
	broken := "import { useForceUpdate } from './hooks';\nconst = ;\n"
	if res := s.fix(c, &request{Path: "a.ts", Text: broken}, root); res["same"] != true || fixStates(res)["imports"] != "syntax" {
		t.Errorf("syntax error: %#v", res)
	}
	// another kind of file: the format step only
	if res := s.fix(c, &request{Path: "m.txt", Text: "a\n"}, root); res["same"] != true || len(fixStates(res)) != 1 {
		t.Errorf("other file: %#v", res)
	}
}

// TestTsApply: UTF-16 offsets, several edits, an edit out of the text.
func TestTsApply(t *testing.T) {
	if out, ok := tsApply("a😀b\ncd\n", []tsEdit{{1, 4, 1, 5, "X"}, {2, 1, 3, 1, ""}}); !ok || out != "a😀X\n" {
		t.Errorf("apply: %q %v", out, ok)
	}
	if _, ok := tsApply("ab\n", []tsEdit{{5, 1, 5, 2, ""}}); ok {
		t.Error("out of the text applied")
	}
}

// TestFixLint: ESLint's fixes, then prettier; a failing ESLint leaves the
// text to prettier; prettier failing (a syntax error) gives its error and no
// text; no ESLint, no TypeScript: as the op fmt.
func TestFixLint(t *testing.T) {
	unixOnly(t)
	if _, err := exec.LookPath("node"); err != nil {
		t.Skip("no node")
	}
	s, c, root := saveEnv(t)
	put(t, filepath.Join(root, "package.json"), `{"name":"x"}`)
	if err := os.MkdirAll(filepath.Join(root, "node_modules", "eslint"), 0o755); err != nil {
		t.Fatal(err)
	}
	put(t, filepath.Join(root, "node_modules", "eslint", "package.json"), `{"name":"eslint","main":"index.js"}`)
	put(t, filepath.Join(root, "node_modules", "eslint", "index.js"), eslintStub)
	t.Cleanup(lintStopAll)
	writeTo(t, filepath.Join(root, ".prettierrc"), "{}\n")
	fakePrettier(t, root, `t=$(cat); case "$t" in *SYNTAX*) echo "SyntaxError: Unexpected token" >&2; exit 2;; esac; printf '%s\n' "$t" | `+collapse)

	res := fixUntil(t, s, c, root, "a.js", "var  a = 1;\n", "eslint")
	if res["ok"] != true || res["text"] != "let a = 1;\n" {
		t.Fatalf("eslint + prettier: %#v", res)
	}
	if st := fixStates(res); st["imports"] != "none" || st["eslint"] != "changed" || st["format"] != "changed" {
		t.Errorf("steps: %#v", st)
	}
	if res := s.fix(c, &request{Path: "a.js", Text: "var  a = 1; // BOOM\n"}, root); res["text"] != "var a = 1; // BOOM\n" || fixStates(res)["eslint"] != "error" {
		t.Errorf("eslint failed: %#v", res)
	}
	if res := s.fix(c, &request{Path: "a.js", Text: "let a = 1;\n"}, root); res["same"] != true {
		t.Errorf("nothing to change: %#v", res)
	}
	if res := s.fix(c, &request{Path: "a.js", Text: "var a = SYNTAX(;\n"}, root); res["ok"] != false || res["text"] != nil {
		t.Errorf("syntax error: %#v", res)
	}
	lintStopAll()
	os.RemoveAll(filepath.Join(root, "node_modules", "eslint"))
	for _, rel := range []string{"a.js", "b.css"} {
		f, x := s.fix(c, &request{Path: rel, Text: "var  a = 1;\n"}, root), s.fmtText(c, &request{Path: rel, Text: "var  a = 1;\n"}, root)
		if f["text"] != x["text"] || f["same"] != x["same"] || f["ok"] != x["ok"] {
			t.Errorf("%s without ESLint and TypeScript: %#v, fmt %#v", rel, f, x)
		}
	}
}
