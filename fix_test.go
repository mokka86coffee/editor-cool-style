package main

import (
	"encoding/json"
	"fmt"
	"os"
	"os/exec"
	"path/filepath"
	"strings"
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

// stepMs gives how long step took, as fix says it.
func stepMs(res map[string]any, step string) int64 {
	steps, _ := res["steps"].([]map[string]any)
	for _, s := range steps {
		if s["step"] == step {
			ms, _ := s["ms"].(int64)
			return ms
		}
	}
	return -1
}

// askOf gives the ask of an answer of fix as the page gets it.
func askOf(res map[string]any) string {
	if res["ask"] == nil {
		return ""
	}
	b, _ := json.Marshal(res["ask"])
	return string(b)
}

// TestFixMissing: on a save the real TypeScript adds the import of a name
// typed by hand when there is one place to take it from, and only then (a
// name with several comes back in ask); the unused imports still go, before it.
// importApply then adds the import from the place that was picked.
func TestFixMissing(t *testing.T) {
	s, c, root := tsProject(t)
	put(t, filepath.Join(root, "b.ts"), "export const bee = 1, buzz = 2, unused = 3;\nexport interface Shape { a: number }\n")
	put(t, filepath.Join(root, "one.ts"), "export const twice = 1;\n")
	put(t, filepath.Join(root, "two.ts"), "export const twice = 2;\n")
	writeTo(t, filepath.Join(root, "sub", "deep.ts"), "export const deep = 1;\n")
	put(t, filepath.Join(root, "a.ts"), "export const x = 1;\n") // on the disk: a file the project does not have sees no other files
	fixUntil(t, s, c, root, "a.ts", "export const x = 1;\n", "imports")
	twice := func(line, col string) string {
		return `[{"name":"twice","line":` + line + `,"col":` + col + `,"sources":[{"source":"./one","label":"one"},{"source":"./two","label":"two"}]}]`
	}
	for _, q := range []struct{ name, src, want, missing, imports, ask string }{
		{"one source, the style of its neighbours", "import { bee } from './b'\nexport const x = [bee, useForceUpdate()]\n",
			"import { bee } from './b'\nimport { useForceUpdate } from './hooks'\nexport const x = [bee, useForceUpdate()]\n", "changed", "same", ""},
		{"no imports yet", "export const x = deep;\n", "import { deep } from \"./sub/deep\";\n\nexport const x = deep;\n", "changed", "same", ""},
		{"into the import there is", "import { bee } from './b';\nexport const x = bee + buzz;\n",
			"import { bee, buzz } from './b';\nexport const x = bee + buzz;\n", "changed", "same", ""},
		{"two sources", "export const x = twice;\n", "", "same", "same", twice("1", "18")},
		{"no source", "export const x = nowhere;\n", "", "same", "same", ""},
		{"two names, one clear", "import { bee } from './b';\nexport const x = [bee, twice, useForceUpdate(), useForceUpdate()];\n",
			"import { bee } from './b';\nimport { useForceUpdate } from './hooks';\nexport const x = [bee, twice, useForceUpdate(), useForceUpdate()];\n", "changed", "same", twice("3", "24")},
		{"two names of one new module, a wide character before", "import { deep } from './sub/deep';\nexport const x = ['😀', deep, bee, buzz];\n",
			"import { bee, buzz } from './b';\nimport { deep } from './sub/deep';\nexport const x = ['😀', deep, bee, buzz];\n", "changed", "same", ""},
		{"a type", "export const x: Shape = { a: 1 };\n", "import { Shape } from \"./b\";\n\nexport const x: Shape = { a: 1 };\n", "changed", "same", ""},
		{"shorthand property", "import { bee } from './b';\nexport const x = { bee, buzz };\n",
			"import { bee, buzz } from './b';\nexport const x = { bee, buzz };\n", "changed", "same", ""},
		{"the unused out, the missing in", "import { bee, unused } from './b';\nexport const x = [bee, useForceUpdate()];\n",
			"import { bee } from './b';\nimport { useForceUpdate } from './hooks';\nexport const x = [bee, useForceUpdate()];\n", "changed", "changed", ""},
		{"the module is there as a namespace", "import * as ns from './b';\nexport const x = [ns, bee];\n",
			"import * as ns from './b';\nimport { bee } from './b';\nexport const x = [ns, bee];\n", "changed", "same", ""},
		{"syntax error", "export const x = [useForceUpdate(];\n", "", "syntax", "syntax", ""},
	} {
		res := s.fix(c, &request{Path: "a.ts", Text: q.src}, root)
		got, _ := res["text"].(string)
		if st := fixStates(res); res["ok"] != true || got != q.want || st["missing"] != q.missing || st["imports"] != q.imports || askOf(res) != q.ask {
			t.Errorf("%s: %q, steps %v, ask %s", q.name, got, st, askOf(res))
		}
		t.Logf("%s: missing %d ms, imports %d ms", q.name, stepMs(res, "missing"), stepMs(res, "imports"))
		if steps, _ := res["steps"].([]map[string]any); len(steps) != 4 || steps[0]["step"] != "imports" || steps[1]["step"] != "missing" {
			t.Errorf("%s: order of the steps: %v", q.name, steps)
		}
	}
	if res := s.fix(c, &request{Path: "m.txt", Text: "useForceUpdate()\n"}, root); res["same"] != true || len(fixStates(res)) != 1 {
		t.Errorf("other file: %#v", res)
	}

	src := "import { bee } from './b';\nexport const x = [bee, twice];\n"
	for source, want := range map[string]string{"./two": "import { bee } from './b';\nimport { twice } from './two';\nexport const x = [bee, twice];\n", "./gone": src} {
		res := s.importApply(&request{Path: "a.ts", Text: src, Name: "twice", Source: source}, root)
		edits, _ := res["edits"].([]tsEdit)
		if got, ok := tsApply(src, edits); !ok || res["ok"] != true || res["state"] != "ready" || got != want {
			t.Errorf("importApply from %s: %q, %#v", source, got, res)
		}
	}
}

// TestFixMissingSlow: the unused imports keep the whole time they had, with
// the missing names getting what is left of it and nothing asked past it; a
// silent service costs a save no more than before. A fix that names no module
// (x → ns.x) is neither applied nor asked about.
func TestFixMissingSlow(t *testing.T) {
	if _, err := exec.LookPath("node"); err != nil {
		t.Skip("no node")
	}
	const src = "export const x = useForceUpdate();\n"
	for _, q := range []struct {
		silent           string
		organize         int // ms organizeImports takes
		imports, missing string
		asked            bool // whether the missing names were asked for
		min, max         time.Duration
	}{
		{"none", 0, "same", "same", true, 0, time.Second},
		{"semanticDiagnosticsSync", 0, "same", "busy", true, fixMissingWait, fixMissingWait + 500*time.Millisecond},
		{"getCodeFixes", 0, "same", "busy", true, fixMissingWait, fixMissingWait + 500*time.Millisecond},
		{"semanticDiagnosticsSync", 1500, "same", "busy", true, fixImportsWait, fixImportsWait + 400*time.Millisecond},
		{"organizeImports", 0, "busy", "busy", false, fixImportsWait, fixImportsWait + 500*time.Millisecond},
	} {
		s, c, root := saveEnv(t)
		lib := filepath.Join(root, "node_modules", "typescript", "lib")
		writeTo(t, filepath.Join(root, "node_modules", "typescript", "package.json"), `{"version":"5.9.0"}`)
		writeTo(t, filepath.Join(lib, "asked"), "")
		writeTo(t, filepath.Join(lib, "tsserver.js"), fmt.Sprintf(`const silent = '%s', organize = %d;
const body = { semanticDiagnosticsSync: [{ start: { line: 1, offset: 18 }, end: { line: 1, offset: 32 }, code: 2304 }],
  getCodeFixes: [{ fixName: 'import', description: "Change 'useForceUpdate' to 'ns.useForceUpdate'", changes: [{ fileName: %q,
    textChanges: [{ start: { line: 1, offset: 18 }, end: { line: 1, offset: 18 }, newText: 'ns.' }] }] }] };
require('readline').createInterface({ input: process.stdin }).on('line', l => {
  const m = JSON.parse(l); require('fs').appendFileSync(__dirname + '/asked', m.command + '\n'); if (m.command === silent) return;
  const b = JSON.stringify({ seq: 0, type: 'response', request_seq: m.seq, success: true, body: body[m.command] || [] });
  setTimeout(() => process.stdout.write('Content-Length: ' + (b.length + 1) + '\r\n\r\n' + b + '\n'), m.command === 'organizeImports' ? organize : 0);
});
`, q.silent, q.organize, filepath.Join(root, "a.ts")))
		t.Cleanup(tsStopAll)
		s.fix(c, &request{Path: "a.ts", Text: src}, root) // starts the service
		for end := time.Now().Add(20 * time.Second); !tsIsReady(root) && time.Now().Before(end); {
			time.Sleep(50 * time.Millisecond)
		}
		t0 := time.Now()
		res := s.fix(c, &request{Path: "a.ts", Text: src}, root)
		took := time.Since(t0)
		if st := fixStates(res); res["same"] != true || askOf(res) != "" || st["missing"] != q.missing || st["imports"] != q.imports || took < q.min || took > q.max {
			t.Errorf("silent %s, organize %d ms: %v, %#v", q.silent, q.organize, took, res)
		}
		if q.silent == "getCodeFixes" { // no word of the service: what the files say is asked about, not added
			put(t, filepath.Join(root, "hooks.ts"), "export const useForceUpdate = () => 1;\n")
			if res := s.fix(c, &request{Path: "a.ts", Text: src}, root); res["same"] != true || !strings.Contains(askOf(res), `[{"source":"./hooks","label":"hooks"}]`) {
				t.Errorf("silent %s, found in the files: %#v", q.silent, res)
			}
			if d := s.diag(&request{Path: "a.ts", Text: src, Src: "imports"}, root); d["askCut"] != true {
				t.Errorf("silent %s, diag: %#v", q.silent, d)
			}
		}
		time.Sleep(100 * time.Millisecond)
		if got := strings.Contains(read(t, filepath.Join(lib, "asked")), "semanticDiagnosticsSync"); got != q.asked {
			t.Errorf("silent %s: missing names asked for: %v", q.silent, got)
		}
		tsStopAll()
	}
}

// TestFixMissingReal: a project as real ones are (tsconfig with comments, an
// include that misses a file, a copy of the project in .claude/worktrees), and
// the names the service alone does not give: a name exported twice by its
// module, a file out of the program, a file the service holds with an old text.
func TestFixMissingReal(t *testing.T) {
	s, c, root := tsProject(t)
	cfg := "{\n  /* Projects */\n  \"compilerOptions\": { \"baseUrl\": \"./\", // \"paths\": {},\n    \"strict\": true, \"module\": \"esnext\", \"moduleResolution\": \"node\", \"target\": \"es2020\", \"jsx\": \"preserve\", \"noEmit\": true, },\n" +
		"  \"include\": [\"**/app\"],\n  \"exclude\": [\"./node_modules\"],\n}\n"
	put(t, filepath.Join(root, "tsconfig.json"), cfg)
	const dir = "app/components/Grid/"
	for _, d := range []string{"", ".claude/worktrees/agent-1/"} {
		for rel, x := range map[string]string{
			"tsconfig.json":                  cfg,
			"package.json":                   `{"name":"x"}`,
			dir + "Grid.tsx":                 "export const Grid = 1;\n",
			dir + "hooks/useOne.ts":          "export const useOne = (p: object) => p;\n",
			dir + "hooks/useBoth/useBoth.ts": "export const useBoth = (p: object) => p;\nexport default useBoth;\n",
			dir + "hooks/useStale.ts":        "export const useOld = 1;\n",
			"outside/useFar.ts":              "export default function useFar(p: object) { return p; }\n",
			"outside/usePlain.ts":            "export async function usePlain(p: object) { return p; }\n",
			"outside/fakes.ts": "/*\nexport const inComment = 1;\n*/\n// \\\n//export const inLine = 1;\nexport const text = `\nexport const inTemplate = 1;\n`;\n" +
				"export type onlyType = 1;\nconst inBraces = 1;\nexport {\n  inBraces, // inComment, inLine,\n};\n",
			"outside/a/twin.ts":  "const twin = 1;\nexport { twin };\n",
			"outside/b/index.ts": "export enum twin { A }\n",
		} {
			writeTo(t, filepath.Join(root, d, rel), x)
		}
	}
	rel, stale := dir+"Grid.tsx", dir+"hooks/useStale.ts"
	fixUntil(t, s, c, root, rel, "export const Grid = 1;\n", "imports")
	s.diag(&request{Path: stale, Text: read(t, filepath.Join(root, stale)), Src: "ts"}, root) // the page has it open
	writeTo(t, filepath.Join(root, stale), "export const useStale = (p: object) => p;\n")     // git or another editor
	const head, tail = "import { useOne } from './hooks/useOne';\n", "\nexport const Grid = useOne({});\n"
	for _, q := range []struct{ name, line, ask string }{
		{"useOne", "", ""},
		{"useBoth", "import { useBoth } from './hooks/useBoth/useBoth';\n", ""},
		{"useStale", "import { useStale } from './hooks/useStale';\n", ""},
		{"useFar", "", `[{"source":"../../../outside/useFar","label":"useFar"}]`},
		{"usePlain", "import { usePlain } from '../../../outside/usePlain';\n", ""},
		{"onlyType", "", `[{"source":"../../../outside/fakes","label":"fakes"}]`},
		{"inBraces", "", `[{"source":"../../../outside/fakes","label":"fakes"}]`},
		{"inComment", "", ""},
		{"inLine", "", ""},
		{"inTemplate", "", ""},
		{"twin", "", `[{"source":"../../../outside/a/twin","label":"twin"},{"source":"../../../outside/b","label":"b"}]`},
		{"nowhere", "", ""},
	} {
		text := head + tail + "export const x = " + q.name + "({});\n"
		res := s.fix(c, &request{Path: rel, Text: text}, root)
		got, _ := res["text"].(string)
		want := ""
		if q.line != "" {
			want = head + q.line + tail + "export const x = " + q.name + "({});\n"
			if q.name == "useBoth" { // the service keeps the order of the names
				want = q.line + head + tail + "export const x = " + q.name + "({});\n"
			}
		}
		if got != want || q.ask == "" && askOf(res) != "" || !strings.Contains(askOf(res), q.ask) {
			t.Errorf("%s: %q, ask %s, %v", q.name, got, askOf(res), res["steps"])
		}
		t.Logf("%s: %d ms", q.name, stepMs(res, "missing"))
		if q.line == "" && q.ask == "" {
			continue
		}
		// the messages of the same text name the places too, and the picked one gives the same import
		d := s.diag(&request{Path: rel, Text: text, Src: "imports"}, root)
		asks, _ := d["ask"].([]fixAsk)
		if len(asks) != 1 || asks[0].Name != q.name || asks[0].Line != 4 || asks[0].Col != 18 {
			t.Errorf("%s: diag %#v", q.name, d)
			continue
		}
		a := s.importApply(&request{Path: rel, Text: text, Name: q.name, Source: asks[0].Sources[0].Source}, root)
		edits, _ := a["edits"].([]tsEdit)
		if out, ok := tsApply(text, edits); !ok || len(edits) == 0 || q.line != "" && out != want {
			t.Errorf("%s: importApply %q %#v", q.name, out, a)
		}
	}
}

// TestImportOf: where the line goes and how it is spelt.
func TestImportOf(t *testing.T) {
	at := func(f string) exportPlace { return exportPlace{file: filepath.FromSlash("/p/app/" + f)} }
	for _, q := range []struct {
		text, want string
		x          exportPlace
	}{
		{"x();\n", "import { x } from \"./b\";\nx();\n", at("b.ts")},
		{"'use client';\nx();\n", "'use client';\nimport { x } from \"./b\";\nx();\n", at("b.tsx")},
		{"import {\n  a,\n} from 'a'\nx()\n", "import {\n  a,\n} from 'a'\nimport { x } from './h'\nx()\n", at("h/index.ts")},
		{"import a from './a.js';\nx();\n", "import a from './a.js';\nimport { x } from './b.js';\nx();\n", at("b.ts")},
		{"import a from 'a';", "import a from 'a';\nimport { x } from '../b';\n", exportPlace{file: filepath.FromSlash("/p/b.ts")}},
		{"import a from 'a';\r\nx();\r\n", "import a from 'a';\r\nimport x from './b';\r\nx();\r\n", exportPlace{file: filepath.FromSlash("/p/app/b.ts"), def: true}},
		{"import a from 'a';\nconst t = `\nimport z from 'z';\n`;\n", "import a from 'a';\nimport { x } from './b';\nconst t = `\nimport z from 'z';\n`;\n", at("b.ts")},
		{"import a from 'a'; /* one\nimport z from 'z';\n*/\nx();\n", "import a from 'a'; /* one\nimport z from 'z';\n*/\nimport { x } from './b';\nx();\n", at("b.ts")},
		{"import a from 'a';\nimport('./z')\n  .then(x);\n", "import a from 'a';\nimport { x } from './b';\nimport('./z')\n  .then(x);\n", at("b.ts")},
		{"/* licence */\n'use client';\nx();\n", "/* licence */\n'use client';\nimport { x } from \"./b\";\nx();\n", at("b.ts")},
		{"import { a } from './b';\nx();\n", "import { a, x } from './b';\nx();\n", at("b.ts")},
		{"import q, {\n  a,\n  c, // }\n} from './h/index';\nx();\n", "import q, {\n  a,\n  c,\n  x, // }\n} from './h/index';\nx();\n", at("h/index.ts")},
		{"import type { a } from './b';\nx();\n", "import type { a } from './b';\nimport { x } from './b';\nx();\n", at("b.ts")},
		{"import a from 'a';\nconst r = /[`'/]/, q = 4 / 2, s = `${`}` + '`'}`;\nimport c from 'c';\n", "import a from 'a';\nconst r = /[`'/]/, q = 4 / 2, s = `${`}` + '`'}`;\nimport c from 'c';\nimport { x } from './b';\n", at("b.ts")},
	} {
		f, ok := importOf(filepath.FromSlash("/p/app/f.ts"), q.text, "x", q.x)
		if out, ok2 := tsApply(q.text, f.edits); !ok || !ok2 || out != q.want {
			t.Errorf("%q: %q, want %q", q.text, out, q.want)
		}
	}
}

// TestFixMissingRefused: the service fails to look for a name: what the files
// say is only asked about. A newer save, or the time, stops the search.
func TestFixMissingRefused(t *testing.T) {
	if _, err := exec.LookPath("node"); err != nil {
		t.Skip("no node")
	}
	s, c, root := saveEnv(t)
	lib := filepath.Join(root, "node_modules", "typescript", "lib")
	writeTo(t, filepath.Join(root, "node_modules", "typescript", "package.json"), `{"version":"5.9.0"}`)
	writeTo(t, filepath.Join(lib, "tsserver.js"), `const body = { semanticDiagnosticsSync: [{ start: { line: 1, offset: 18 }, end: { line: 1, offset: 32 }, code: 2304 }] };
require('readline').createInterface({ input: process.stdin }).on('line', l => {
  const m = JSON.parse(l), b = JSON.stringify({ seq: 0, type: 'response', request_seq: m.seq, success: m.command !== 'getCodeFixes', body: body[m.command] || [] });
  process.stdout.write('Content-Length: ' + (b.length + 1) + '\r\n\r\n' + b + '\n');
});
`)
	t.Cleanup(tsStopAll)
	put(t, filepath.Join(root, "hooks.ts"), "export const useForceUpdate = () => 1;\n")
	res := fixUntil(t, s, c, root, "a.ts", "export const x = useForceUpdate();\n", "imports")
	if res["same"] != true || fixStates(res)["missing"] != "error" || !strings.Contains(askOf(res), `[{"source":"./hooks","label":"hooks"}]`) {
		t.Errorf("refused: %#v", res)
	}
	p, no := filepath.Join(root, "a.ts"), func() bool { return false }
	find := func(end time.Duration, stop func() bool) (int, bool) {
		got, whole := exportSearch(root, p, []string{"useForceUpdate"}, time.Now().Add(end), stop)
		return len(got["useForceUpdate"]), whole
	}
	sv := tsFor(root, p)
	stop := sv.saveStop(p)
	if n, whole := find(time.Minute, stop); n != 1 || !whole {
		t.Errorf("search: %d %v", n, whole)
	}
	sv.newSave(p)
	if n, whole := find(time.Minute, stop); n != 0 || whole {
		t.Errorf("search after a newer save: %d %v", n, whole)
	}
	if n, whole := find(0, no); n != 0 || whole {
		t.Errorf("search without time: %d %v", n, whole)
	}
	put(t, filepath.Join(root, "hooks.ts"), "export const useForceUpdate = () => 1;\n"+strings.Repeat("// long\n", searchMaxSize/8))
	if n, _ := find(time.Minute, no); n != 0 {
		t.Error("a large file was read")
	}
}

// TestExportSearchMemory: a search out of time leaves what it has read, so the
// save after it sees every file within the same time; only the files that have
// changed since are read again (D349).
func TestExportSearchMemory(t *testing.T) {
	root := t.TempDir()
	writeTo(t, filepath.Join(root, "package.json"), "{}")
	for i := 0; i < 300; i++ {
		writeTo(t, filepath.Join(root, fmt.Sprintf("d%d", i%10), fmt.Sprintf("f%03d.ts", i)), fmt.Sprintf("export const name%03d = 1;\n", i))
	}
	last, p := filepath.Join(root, "d9", "f299.ts"), filepath.Join(root, "a.ts")
	reads := 0
	defer func(f func(string) ([]byte, error)) { searchRead = f }(searchRead)
	searchRead = func(f string) ([]byte, error) { // a slow disk
		reads++
		time.Sleep(3 * time.Millisecond)
		return os.ReadFile(f)
	}
	find := func(name string, d time.Duration) ([]exportPlace, bool, int) {
		reads = 0
		t0 := time.Now()
		got, whole := exportSearch(root, p, []string{name}, t0.Add(d), func() bool { return false })
		t.Logf("%s: %v, %d read, whole %v", name, time.Since(t0).Round(time.Millisecond), reads, whole)
		return got[name], whole, reads
	}
	const save = 250 * time.Millisecond
	if got, whole, _ := find("name299", save); whole || len(got) != 0 {
		t.Fatalf("cold: %v %v, want it cut", got, whole)
	}
	if got, whole, n := find("name299", time.Minute); !whole || len(got) != 1 || n >= 300 { // the list after the save goes on from there
		t.Errorf("list: %v %v, %d read", got, whole, n)
	}
	if got, whole, n := find("name299", save); !whole || len(got) != 1 || !got[0].plain || got[0].file != last || n != 0 {
		t.Errorf("warm: %v %v, %d read", got, whole, n)
	}
	writeTo(t, last, "export { x as other,\n  renamed };\n")
	if got, whole, n := find("renamed", save); !whole || len(got) != 1 || got[0].plain || n != 1 {
		t.Errorf("changed: %v %v, %d read", got, whole, n)
	}
	if got, whole, _ := find("name299", save); !whole || len(got) != 0 {
		t.Errorf("the old text is still there: %v %v", got, whole)
	}
	if err := os.Remove(last); err != nil {
		t.Fatal(err)
	}
	if got, whole, n := find("renamed", save); !whole || len(got) != 0 || n != 0 {
		t.Errorf("removed: %v %v, %d read", got, whole, n)
	}
}

// TestExportLines: what is kept of a file answers as its whole code does.
func TestExportLines(t *testing.T) {
	for _, q := range []struct{ text, want string }{
		{"const a = 1;\nexport const x = { b: 1 };\nx();\n", "export const x ="},
		{"export {\n  a,\n  x\n} from './b';\n", "export {\n  a,\n  x\n}"},
		{"export type { x };", "export type { x }"},
		{"export default x\nexport { y }\n", "export default x\nexport {\nexport { y }"},
		{"export default x(a,\n b) {\n}\n", "export default x(a,\n b) {"},
		{"export async function* x<T>() {}\n", "export async function* x<"},
		{"export abstract class x", "export abstract class x"},
		{"// export const x = 1;\nconst s = `\nexport const x = 1;\n`;\n", ""},
		{"  export const x = 1;\n", ""},
	} {
		code, _ := jsCode(q.text)
		if got := exportLines(code); got != q.want {
			t.Errorf("%q: %q, want %q", q.text, got, q.want)
		}
	}
}

// TestDiagAsksOnce: the errors of a text and its missing names come from one
// check of the service (D350).
func TestDiagAsksOnce(t *testing.T) {
	if _, err := exec.LookPath("node"); err != nil {
		t.Skip("no node")
	}
	s, _, root := saveEnv(t)
	lib := filepath.Join(root, "node_modules", "typescript", "lib")
	writeTo(t, filepath.Join(root, "node_modules", "typescript", "package.json"), `{"version":"5.9.0"}`)
	writeTo(t, filepath.Join(lib, "tsserver.js"), `const body = { semanticDiagnosticsSync: [{ start: { line: 1, offset: 18 }, end: { line: 1, offset: 32 }, code: 2304, category: 'error', text: 'no name' }] };
require('readline').createInterface({ input: process.stdin }).on('line', l => {
  const m = JSON.parse(l), b = JSON.stringify({ seq: 0, type: 'response', request_seq: m.seq, success: true, body: body[m.command] || [] });
  require('fs').appendFileSync(__dirname + '/asked', m.command + '\n');
  process.stdout.write('Content-Length: ' + (b.length + 1) + '\r\n\r\n' + b + '\n');
});
`)
	t.Cleanup(tsStopAll)
	put(t, filepath.Join(root, "hooks.ts"), "export const useForceUpdate = () => 1;\n")
	src := "export const x = useForceUpdate();\n"
	ask := func() map[string]any { return s.diag(&request{Path: "a.ts", Text: src, Src: "ts"}, root) }
	d := ask()
	for end := time.Now().Add(20 * time.Second); d["state"] != "ready" && time.Now().Before(end); d = ask() {
		time.Sleep(50 * time.Millisecond)
	}
	writeTo(t, filepath.Join(lib, "asked"), "")
	d = ask()
	if items := d["items"].([]diagItem); len(items) != 1 || d["more"] != true || d["ask"] != nil {
		t.Errorf("diag: %#v", d)
	}
	d = s.diag(&request{Path: "a.ts", Text: src, Src: "imports"}, root)
	if d["state"] != "ready" || d["askCut"] != nil || !strings.Contains(askOf(d), `[{"source":"./hooks","label":"hooks"}]`) {
		t.Errorf("diag: %#v", d)
	}
	if n := strings.Count(read(t, filepath.Join(lib, "asked")), "semanticDiagnosticsSync"); n != 1 {
		t.Errorf("semanticDiagnosticsSync asked %d times, want 1", n)
	}
}

// TestDiagBeforeImports (D369): the errors of a save do not wait for the search
// of the places to import its missing names from; those come with src
// "imports". A text without missing names has nothing more to ask.
func TestDiagBeforeImports(t *testing.T) {
	if _, err := exec.LookPath("node"); err != nil {
		t.Skip("no node")
	}
	s, _, root := saveEnv(t)
	lib := filepath.Join(root, "node_modules", "typescript", "lib")
	writeTo(t, filepath.Join(root, "node_modules", "typescript", "package.json"), `{"version":"5.9.0"}`)
	writeTo(t, filepath.Join(lib, "tsserver.js"), `let code = 2304;
require('readline').createInterface({ input: process.stdin }).on('line', l => {
  const m = JSON.parse(l), a = m.arguments || {}; if (/b\.ts$/.test(a.file || '')) code = 2322; else if (a.file) code = 2304;
  const body = { semanticDiagnosticsSync: [{ start: { line: 1, offset: 18 }, end: { line: 1, offset: 32 }, code, category: 'error', text: 'no name' }] };
  const b = JSON.stringify({ seq: 0, type: 'response', request_seq: m.seq, success: true, body: body[m.command] || [] });
  setTimeout(() => process.stdout.write('Content-Length: ' + (b.length + 1) + '\r\n\r\n' + b + '\n'), m.command === 'getCodeFixes' ? 700 : 0);
});
`)
	t.Cleanup(tsStopAll)
	put(t, filepath.Join(root, "hooks.ts"), "export const useForceUpdate = () => 1;\n")
	src := "export const x = useForceUpdate();\n"
	ask := func(path, src2 string) (map[string]any, time.Duration) {
		t0 := time.Now()
		return s.diag(&request{Path: path, Text: src, Src: src2}, root), time.Since(t0)
	}
	d, took := ask("a.ts", "ts")
	for end := time.Now().Add(20 * time.Second); d["state"] != "ready" && time.Now().Before(end); d, took = ask("a.ts", "ts") {
		time.Sleep(50 * time.Millisecond)
	}
	d, took = ask("a.ts", "ts")
	if items, _ := d["items"].([]diagItem); len(items) != 1 || d["more"] != true || d["ask"] != nil || took > 400*time.Millisecond {
		t.Errorf("the errors: %v, %#v", took, d)
	}
	d, took = ask("a.ts", "imports")
	if d["items"] != nil || !strings.Contains(askOf(d), `[{"source":"./hooks","label":"hooks"}]`) || took < 600*time.Millisecond {
		t.Errorf("the places: %v, %#v", took, d)
	}
	if d, _ = ask("b.ts", "ts"); len(d["items"].([]diagItem)) != 1 || d["more"] != nil {
		t.Errorf("no missing names: %#v", d)
	}
}
