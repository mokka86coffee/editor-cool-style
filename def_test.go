package main

import (
	"fmt"
	"os"
	"path/filepath"
	"strings"
	"testing"
	"time"
)

// defCase is one click on a name: the files of a folder, where the click is,
// and what the answer has to say about it.
type defCase struct {
	name  string
	files map[string]string
	at    string // the file clicked in
	word  string
	line  int
	qual  string
	src   string // unsaved text of the clicked file

	path string // the first block: its file and the line with the name
	ln   int
	from int
	n    int    // how many blocks, when it matters
	last string // the last line of the first block, trimmed
	all  int
	cut  bool
	decl bool   // the answer is "this line declares the name: show the usages"
	none bool   // no block at all
	pkg  string // the answer names the package the name comes from
}

func runDef(t *testing.T, cases []defCase) {
	t.Helper()
	for _, c := range cases {
		t.Run(c.name, func(t *testing.T) {
			root, err := filepath.EvalSymlinks(t.TempDir())
			if err != nil {
				t.Fatal(err)
			}
			for p, s := range c.files {
				full := filepath.Join(root, filepath.FromSlash(p))
				if err := os.MkdirAll(filepath.Dir(full), 0o755); err != nil {
					t.Fatal(err)
				}
				if err := os.WriteFile(full, []byte(s), 0o644); err != nil {
					t.Fatal(err)
				}
			}
			r := (&server{}).def(&request{Path: c.at, Text: c.word, Line: c.line, Qual: c.qual, Src: c.src}, root)
			if r["ok"] != true {
				t.Fatalf("not ok: %v", r["err"])
			}
			defs, _ := r["defs"].([]map[string]any)
			if c.pkg != "" && r["pkg"] != c.pkg {
				t.Errorf("pkg = %v, want %q", r["pkg"], c.pkg)
			}
			if c.decl && r["decl"] != true {
				t.Errorf("want decl, got %d blocks %v", len(defs), first(defs))
			}
			if c.none && (r["decl"] == true || r["pkg"] != nil) {
				t.Errorf("want \"not found\", got decl=%v pkg=%v", r["decl"], r["pkg"])
			}
			if c.none || c.decl || c.pkg != "" {
				if len(defs) != 0 {
					t.Errorf("want no blocks, got %v", first(defs))
				}
				return
			}
			if len(defs) == 0 {
				t.Fatalf("no blocks (decl=%v)", r["decl"])
			}
			d := defs[0]
			lines, _ := d["lines"].([]string)
			if d["path"] != c.path || d["line"] != c.ln {
				t.Errorf("got %v:%v, want %s:%d", d["path"], d["line"], c.path, c.ln)
			}
			if c.from > 0 && d["from"] != c.from {
				t.Errorf("from = %v, want %d", d["from"], c.from)
			}
			if c.n > 0 && len(defs) != c.n {
				t.Errorf("%d blocks, want %d", len(defs), c.n)
			}
			if c.all > 0 && d["all"] != c.all {
				t.Errorf("all = %v, want %d", d["all"], c.all)
			}
			if c.cut && d["cut"] != true {
				t.Errorf("not marked as cut")
			}
			if c.last != "" && (len(lines) == 0 || strings.TrimSpace(lines[len(lines)-1]) != c.last) {
				t.Errorf("last line %q, want %q", lines[len(lines)-1:], c.last)
			}
		})
	}
}

func first(defs []map[string]any) any {
	if len(defs) == 0 {
		return nil
	}
	return fmt.Sprintf("%v:%v", defs[0]["path"], defs[0]["line"])
}

var libTS = map[string]string{"lib.ts": "export function foo() {\n  return 1\n}\n"}

func with(m map[string]string, kv ...string) map[string]string {
	out := map[string]string{}
	for k, v := range m {
		out[k] = v
	}
	for i := 0; i+1 < len(kv); i += 2 {
		out[kv[i]] = kv[i+1]
	}
	return out
}

// Ordinary declarations that have to keep being found.
func TestDefOrdinary(t *testing.T) {
	runDef(t, []defCase{
		{name: "js function", files: map[string]string{"a.js": "function foo(a) {\n  return a\n}\nfoo(1)\n"}, at: "a.js", word: "foo", line: 4, path: "a.js", ln: 1, last: "}"},
		{name: "js class", files: map[string]string{"a.js": "class Foo {\n  m() {}\n}\nnew Foo()\n"}, at: "a.js", word: "Foo", line: 4, path: "a.js", ln: 1, last: "}"},
		{name: "ts const arrow", files: map[string]string{"a.ts": "export const add = (a: number, b: number) => a + b\nadd(1, 2)\n"}, at: "a.ts", word: "add", line: 2, path: "a.ts", ln: 1, all: 1},
		{name: "ts type", files: map[string]string{"a.ts": "type Id = string\nlet x: Id\n"}, at: "a.ts", word: "Id", line: 2, path: "a.ts", ln: 1, all: 1},
		{name: "ts interface", files: map[string]string{"a.ts": "interface P {\n  a: string\n}\nconst p: P = { a: '' }\n"}, at: "a.ts", word: "P", line: 4, path: "a.ts", ln: 1, last: "}"},
		{name: "ts enum", files: map[string]string{"a.ts": "enum Color {\n  Red,\n}\nColor.Red\n"}, at: "a.ts", word: "Color", line: 4, path: "a.ts", ln: 1, last: "}"},
		{name: "jsdoc goes with it", files: map[string]string{"a.js": "/** doc */\nfunction foo() {}\nfoo()\n"}, at: "a.js", word: "foo", line: 3, path: "a.js", ln: 2, from: 1},
		{name: "named import", files: with(libTS, "main.ts", "import { foo } from './lib'\nfoo()\n"), at: "main.ts", word: "foo", line: 2, path: "lib.ts", ln: 1, last: "}"},
		{name: "renamed import", files: with(libTS, "main.ts", "import { foo as bar } from './lib'\nbar()\n"), at: "main.ts", word: "bar", line: 2, path: "lib.ts", ln: 1},
		{name: "namespace member", files: with(libTS, "main.ts", "import * as L from './lib'\nL.foo()\n"), at: "main.ts", word: "foo", qual: "L", line: 2, path: "lib.ts", ln: 1},
		{name: "default function", files: map[string]string{"comp.ts": "export default function Foo() {}\n", "main.ts": "import X from './comp'\nX()\n"}, at: "main.ts", word: "X", line: 2, path: "comp.ts", ln: 1},
		{name: "default by name", files: map[string]string{"comp.ts": "function Bar() {}\nexport default Bar\n", "main.ts": "import X from './comp'\nX()\n"}, at: "main.ts", word: "X", line: 2, path: "comp.ts", ln: 1},
		{name: "re-export", files: with(libTS, "index.ts", "export { foo } from './lib'\n", "main.ts", "import { foo } from './index'\nfoo()\n"), at: "main.ts", word: "foo", line: 2, path: "lib.ts", ln: 1},
		{name: "export star", files: with(libTS, "index.ts", "export * from './lib'\n", "main.ts", "import { foo } from './index'\nfoo()\n"), at: "main.ts", word: "foo", line: 2, path: "lib.ts", ln: 1},
		{name: "require", files: map[string]string{"lib.js": "function foo() {}\nmodule.exports = { foo }\n", "main.js": "const { foo } = require('./lib')\nfoo()\n"}, at: "main.js", word: "foo", line: 2, path: "lib.js", ln: 1},
		{name: "go func", files: map[string]string{"a.go": "package m\n\nfunc Foo() int {\n\treturn 1\n}\n\nvar x = Foo()\n"}, at: "a.go", word: "Foo", line: 7, path: "a.go", ln: 3, last: "}"},
		{name: "go method", files: map[string]string{"a.go": "package m\n\ntype T struct{}\n\nfunc (t *T) Run() {\n}\n", "b.go": "package m\n\nfunc x(t *T) { t.Run() }\n"}, at: "b.go", word: "Run", qual: "t", line: 3, path: "a.go", ln: 5, last: "}"},
		{name: "go struct", files: map[string]string{"a.go": "package m\n\ntype User struct {\n\tName string\n}\n", "b.go": "package m\n\nvar u User\n"}, at: "b.go", word: "User", line: 3, path: "a.go", ln: 3, last: "}"},
		{name: "go const group", files: map[string]string{"a.go": "package m\n\nconst (\n\tA = 1\n\tBeta = 2\n)\n", "b.go": "package m\n\nvar y = Beta\n"}, at: "b.go", word: "Beta", line: 3, path: "a.go", ln: 5, from: 3},
		{name: "go interface", files: map[string]string{"a.go": "package m\n\ntype R interface {\n\tRead() error\n}\n\nvar r R\n"}, at: "a.go", word: "R", line: 7, path: "a.go", ln: 3, last: "}"},
		{name: "py def", files: map[string]string{"a.py": "def foo(x):\n    return x\n\nfoo(1)\n"}, at: "a.py", word: "foo", line: 4, path: "a.py", ln: 1, last: "return x"},
		{name: "py class", files: map[string]string{"a.py": "class Foo:\n    def bar(self):\n        pass\n", "b.py": "Foo()\n"}, at: "b.py", word: "Foo", line: 1, path: "a.py", ln: 1, last: "pass"},
		{name: "py method", files: map[string]string{"a.py": "class Foo:\n    def bar(self):\n        pass\n", "b.py": "o.bar()\n"}, at: "b.py", word: "bar", qual: "o", line: 1, path: "a.py", ln: 2},
		{name: "py decorator", files: map[string]string{"a.py": "@dec\ndef foo():\n    pass\n\nfoo()\n"}, at: "a.py", word: "foo", line: 5, path: "a.py", ln: 2, from: 1},
		{name: "js method elsewhere", files: map[string]string{"a.js": "class A {\n  render() {\n    return 1\n  }\n}\n", "b.js": "a.render()\n"}, at: "b.js", word: "render", qual: "a", line: 1, path: "a.js", ln: 2, last: "}"},
		{name: "click on the declaration", files: map[string]string{"a.js": "function foo() {}\n"}, at: "a.js", word: "foo", line: 1, decl: true},
	})
}

func TestDefD69Comments(t *testing.T) {
	runDef(t, []defCase{
		{name: "js commented old code", files: map[string]string{"a.js": "// function foo() {\n//   old\n// }\nfunction foo() {\n  return 1\n}\nfoo()\n"}, at: "a.js", word: "foo", line: 7, path: "a.js", ln: 4, from: 4},
		{name: "py commented old code", files: map[string]string{"a.py": "# def foo():\ndef foo():\n    pass\nfoo()\n"}, at: "a.py", word: "foo", line: 4, path: "a.py", ln: 2, from: 2},
		{name: "other files", files: map[string]string{"a.js": "// function bar() {}\n", "b.js": "function bar() {}\n", "c.js": "bar()\n"}, at: "c.js", word: "bar", line: 1, path: "b.js", ln: 1, n: 1},
	})
}

func TestDefD72Small(t *testing.T) {
	runDef(t, []defCase{
		{name: "go type group", files: map[string]string{"a.go": "package m\n\ntype (\n\tAlias = string\n\tID int\n)\n", "b.go": "package m\n\nvar x Alias\n"}, at: "b.go", word: "Alias", line: 3, path: "a.go", ln: 4, from: 3},
		{name: "py paren in a string", files: map[string]string{"a.py": "def one(a=\"(\"):\n    return a\n\ndef two():\n    pass\none()\n"}, at: "a.py", word: "one", line: 6, path: "a.py", ln: 1, last: "return a"},
		{name: "regex after if (...)", files: map[string]string{"a.js": "function f(s) {\n  if (s) /}/.test(s)\n  return 1\n}\nfunction g() {}\nf()\n"}, at: "a.js", word: "f", line: 6, path: "a.js", ln: 1, all: 4},
		{name: "export =", files: map[string]string{"m.ts": "class Foo {}\nexport = Foo\n", "main.ts": "import x = require('./m')\nx()\n"}, at: "main.ts", word: "x", line: 2, path: "m.ts", ln: 1},
		{name: "export const {f}", files: map[string]string{"a.ts": "export const { f, g } = obj\n", "b.ts": "import { f } from './a'\nf()\n"}, at: "b.ts", word: "f", line: 2, path: "a.ts", ln: 1},
		{name: "let e, f", files: map[string]string{"a.js": "let e = 1, f = 2\nf + 1\n"}, at: "a.js", word: "f", line: 2, path: "a.js", ln: 1},
		{name: "local shadows import", files: map[string]string{"lib.ts": "export const x = 1\n", "main.ts": "import { x } from './lib'\nfunction g() {\n  const x = 2\n  return x\n}\n"}, at: "main.ts", word: "x", line: 4, path: "main.ts", ln: 3},
		{name: "./M is not m.ts", files: map[string]string{"m.ts": "export function foo() {}\n", "main.ts": "import { foo as bar } from './M'\nbar()\n"}, at: "main.ts", word: "bar", line: 2, none: true}, // D511: это использование, не объявление
	})
}

func TestDefD74BlockEnd(t *testing.T) {
	runDef(t, []defCase{
		{name: "regex after =>", files: map[string]string{"a.js": "const f = (s) => /{/.test(s)\nfunction g() {}\nf()\n"}, at: "a.js", word: "f", line: 3, path: "a.js", ln: 1, all: 1},
		{name: "line ends with >", files: map[string]string{"a.js": "const big = a >\n  b\nconst c = 1\nbig\n"}, at: "a.js", word: "big", line: 4, path: "a.js", ln: 1, all: 2},
		{name: "function then (", files: map[string]string{"a.js": "function f() {\n  return 1\n}\n(function () {})()\nf()\n"}, at: "a.js", word: "f", line: 5, path: "a.js", ln: 1, all: 3},
		{name: "function then [", files: map[string]string{"a.js": "function f() {\n  return 1\n}\n[1, 2].forEach(f)\n"}, at: "a.js", word: "f", line: 4, path: "a.js", ln: 1, all: 3},
		{name: "backslash continuation", files: map[string]string{"a.js": "const s = 'a\\\n{b'\nconst t = 1\ns\n"}, at: "a.js", word: "s", line: 4, path: "a.js", ln: 1, all: 2},
		{name: "ends with is", files: map[string]string{"a.js": "export const check = is\nfunction g() {}\ncheck\n"}, at: "a.js", word: "check", line: 3, path: "a.js", ln: 1, all: 1},
	})
}

func TestDefD75Long(t *testing.T) {
	big := "function big() {\n" + strings.Repeat("  x++\n", 25000) + "}\nbig()\n"
	runDef(t, []defCase{
		{name: "huge function is marked cut", files: map[string]string{"a.js": big}, at: "a.js", word: "big", line: 25003, path: "a.js", ln: 1, cut: true},
		{name: "declaration on a long line", files: map[string]string{"a.js": "const pad = \"" + strings.Repeat("x", 3000) + "\"; function far() {}\nfar()\n"}, at: "a.js", word: "far", line: 2, path: "a.js", ln: 1},
	})
}

func TestDefD76Tsconfig(t *testing.T) {
	lib := map[string]string{"src/lib.ts": "export function foo() {}\n", "main.ts": "import { foo as zed } from '@/lib'\nzed()\n"}
	runDef(t, []defCase{
		{name: "bom", files: with(lib, "tsconfig.json", "\ufeff{\"compilerOptions\":{\"baseUrl\":\".\",\"paths\":{\"@/*\":[\"src/*\"]}}}"), at: "main.ts", word: "zed", line: 2, path: "src/lib.ts", ln: 1},
		{name: "comma then comment", files: with(lib, "tsconfig.json", "{\"compilerOptions\":{\"baseUrl\":\".\", // c\n\"paths\":{\"@/*\":[\"src/*\"], // c\n}, /* d */\n}}"), at: "main.ts", word: "zed", line: 2, path: "src/lib.ts", ln: 1},
		{name: "extends array", files: with(lib, "base.json", "{\"compilerOptions\":{\"baseUrl\":\".\",\"paths\":{\"@/*\":[\"src/*\"]}}}", "tsconfig.json", "{\"extends\":[\"./base.json\"]}"), at: "main.ts", word: "zed", line: 2, path: "src/lib.ts", ln: 1},
		{name: "own baseUrl, parent paths", files: map[string]string{"base.json": "{\"compilerOptions\":{\"paths\":{\"@/*\":[\"src/*\"]}}}", "sub/tsconfig.json": "{\"extends\":\"../base.json\",\"compilerOptions\":{\"baseUrl\":\".\"}}", "sub/src/lib.ts": "export function foo() {}\n", "sub/main.ts": "import { foo as zed } from '@/lib'\nzed()\n"}, at: "sub/main.ts", word: "zed", line: 2, path: "sub/src/lib.ts", ln: 1},
	})
}

func chain(n int, last string) map[string]string {
	m := map[string]string{"main.ts": "import { foo as q } from './r0'\nq()\n"}
	for i := 0; i < n; i++ {
		m[fmt.Sprintf("r%d.ts", i)] = fmt.Sprintf("export { foo } from './r%d'\n", i+1)
	}
	m[fmt.Sprintf("r%d.ts", n)] = last
	return m
}

func TestDefD77Reexports(t *testing.T) {
	deep := chain(40, "export function foo() {}\n")
	deep["decoy.ts"] = "export function q() {}\n"
	runDef(t, []defCase{
		{name: "eight levels", files: chain(8, "export function foo() {}\n"), at: "main.ts", word: "q", line: 2, path: "r8.ts", ln: 1},
		{name: "too deep: no guess", files: deep, at: "main.ts", word: "q", line: 2, none: true},
	})
}

func TestDefD78Forms(t *testing.T) {
	runDef(t, []defCase{
		{name: "function *gen", files: map[string]string{"a.js": "function *gen() {\n  yield 1\n}\ngen()\n"}, at: "a.js", word: "gen", line: 4, path: "a.js", ln: 1, last: "}"},
		{name: "export = function", files: map[string]string{"m.ts": "function make() {\n  return 1\n}\nexport = make\n", "main.ts": "import mk = require('./m')\nmk()\n"}, at: "main.ts", word: "mk", line: 2, path: "m.ts", ln: 1},
		{name: "export default memo(X)", files: map[string]string{"card.tsx": "function Card() {\n  return 1\n}\nexport default memo(Card)\n", "main.tsx": "import C from './card'\nC()\n"}, at: "main.tsx", word: "C", line: 2, path: "card.tsx", ln: 1},
		{name: "exports.x = helper", files: map[string]string{"lib.js": "function helper() {\n  return 1\n}\nexports.x = helper\n", "main.js": "const { x } = require('./lib')\nx()\n"}, at: "main.js", word: "x", line: 2, path: "lib.js", ln: 1},
	})
}

func TestDefD79TypeAndValue(t *testing.T) {
	runDef(t, []defCase{
		{name: "const and type", files: map[string]string{"a.ts": "export const Both = 1\nexport type Both = number\n", "b.ts": "import { Both } from './a'\nBoth\n"}, at: "b.ts", word: "Both", line: 2, path: "a.ts", ln: 1, n: 2},
		{name: "interface and class", files: map[string]string{"a.ts": "interface Q {}\nclass Q {}\nlet q: Q\n"}, at: "a.ts", word: "Q", line: 3, path: "a.ts", ln: 2, n: 2},
	})
}

func TestDefD80Unicode(t *testing.T) {
	runDef(t, []defCase{
		{name: "größe", files: map[string]string{"a.js": "function größe() {}\ngröße()\n"}, at: "a.js", word: "größe", line: 2, path: "a.js", ln: 1},
		{name: "имя in another file", files: map[string]string{"a.js": "const имя = 1\n", "b.js": "имя\n"}, at: "b.js", word: "имя", line: 1, path: "a.js", ln: 1},
	})
}

func TestDefD81D84Bounds(t *testing.T) {
	pad := "function big2() {}\n" + strings.Repeat("// "+strings.Repeat("p", 60)+"\n", 2<<20/64)
	many := strings.Repeat("GridX()\n", 500) + "Grid\n"
	runDef(t, []defCase{
		{name: "file of 2 MB", files: map[string]string{"a.js": pad, "b.js": "big2()\n"}, at: "b.js", word: "big2", line: 1, path: "a.js", ln: 1},
		{name: "past 400 substring hits", files: map[string]string{"a.js": many, "z.js": "function Grid() {}\n"}, at: "a.js", word: "Grid", line: 501, path: "z.js", ln: 1},
	})
}

func TestDefD82Python(t *testing.T) {
	runDef(t, []defCase{
		{name: "module constant", files: map[string]string{"a.py": "CONSTANT = 42\nprint(CONSTANT)\n"}, at: "a.py", word: "CONSTANT", line: 2, path: "a.py", ln: 1},
		{name: "comment in column 0", files: map[string]string{"a.py": "def f():\n    x = 1\n# note\n    return x\n\nf()\n"}, at: "a.py", word: "f", line: 6, path: "a.py", ln: 1, last: "return x"},
		{name: "from x import Y as K", files: map[string]string{"lib.py": "def Y():\n    pass\n", "main.py": "from lib import Y as K\nK()\n"}, at: "main.py", word: "K", line: 2, path: "lib.py", ln: 1},
		{name: "import is followed", files: map[string]string{"lib.py": "def helper():\n    pass\n", "a_other.py": "def helper():\n    return 2\n", "main.py": "from lib import helper\nhelper()\n"}, at: "main.py", word: "helper", line: 2, path: "lib.py", ln: 1, n: 1},
	})
}

func TestDefD86Package(t *testing.T) {
	runDef(t, []defCase{
		{name: "lodash", files: map[string]string{"util.ts": "export function debounce() {}\n", "main.ts": "import { debounce } from 'lodash'\ndebounce()\n"}, at: "main.ts", word: "debounce", line: 2, pkg: "lodash"},
		{name: "default from a package", files: map[string]string{"r.ts": "export function React() {}\n", "main.ts": "import React from 'react'\nReact\n"}, at: "main.ts", word: "React", line: 2, pkg: "react"},
		{name: "other language", files: map[string]string{"a.js": "function foo() {}\n", "main.py": "x = \"foo\"\n"}, at: "main.py", word: "foo", line: 1, none: true}, // D511: это использование, не объявление
	})
}

func TestDefD66Members(t *testing.T) {
	runDef(t, []defCase{
		{name: "obj.field", files: map[string]string{"a.js": "const obj = { field: 1 }\nobj.field\n"}, at: "a.js", word: "field", qual: "obj", line: 2, none: true}, // D511: это использование, не объявление
		{name: "this.x", files: map[string]string{"a.js": "class A {\n  m() { return this.x }\n}\n", "b.js": "function x() {}\n"}, at: "a.js", word: "x", qual: "this", line: 2, none: true},
		{name: "parameter", files: map[string]string{"a.js": "function f(field) {\n  return field\n}\n", "b.js": "export function field() {}\n"}, at: "a.js", word: "field", line: 2, path: "a.js", ln: 1}, // D511: это использование, не объявление
	})
}

func TestDefD73Unsaved(t *testing.T) {
	runDef(t, []defCase{
		{name: "disk line is not cut from the buffer", files: map[string]string{"a.js": "\n\nfunction foo() {}\n"}, at: "a.js", word: "foo", line: 1, src: "foo()\nconst a = 1\nconst b = 2\n", none: true}, // D511: это использование, не объявление
	})
}

func TestDefD71Time(t *testing.T) {
	root, _ := filepath.EvalSymlinks(t.TempDir())
	os.WriteFile(filepath.Join(root, "a.js"), []byte("x\n"), 0o644)
	src := strings.Repeat("function foo(\n", 250000)
	t0 := time.Now()
	(&server{}).def(&request{Path: "a.js", Text: "foo", Line: 0, Src: src}, root)
	if d := time.Since(t0); d > 4*time.Second {
		t.Errorf("took %v", d)
	}
}

func TestDefReviewRegressions(t *testing.T) {
	chain := map[string]string{"main.ts": "import { Foo } from './c0'\nFoo()\n", "other.ts": "export function Foo() {}\n"}
	for i := 0; i < 30; i++ {
		chain[fmt.Sprintf("c%d.ts", i)] = fmt.Sprintf("export * from './c%d'\n", i+1)
	}
	runDef(t, []defCase{
		{name: "A call after ) in an arrow header line", files: map[string]string{"c.js": "$('tabs').addEventListener('mousedown', e => { if (e.altKey || e.button === 1) closeDoc(d); else show(d); });\n", "a.js": "function closeDoc(d) {\n}\n"}, at: "c.js", word: "closeDoc", line: 1, path: "a.js", ln: 1},
		{name: "A call in a one-line function", files: map[string]string{"h.js": "function marksNow(d) { if (d === cur) queueDraw(); }\n", "q.js": "const queueDraw = () => {\n}\n"}, at: "h.js", word: "queueDraw", line: 1, path: "q.js", ln: 1},
		{name: "A param of the outer function past a callback", files: map[string]string{"a.js": "function f(total) {\n  return run(total, (v) => {\n    return v\n  })\n}\n", "b.js": "function total() {}\n"}, at: "a.js", word: "total", line: 2, path: "a.js", ln: 1}, // D511: это использование, не объявление
		{name: "B top-level function before a nested let", files: map[string]string{"lang.js": "function memberMark(line, i, e) {\n  let k = e, call = false;\n}\n", "net.js": "function call(op, args) {\n}\n", "main.js": "call('x')\n"}, at: "main.js", word: "call", line: 1, path: "net.js", ln: 1},
		{name: "1 monorepo package", files: map[string]string{"packages/ui/index.ts": "export function Button() {}\n", "app/main.ts": "import { Button } from '@org/ui'\nButton()\n"}, at: "app/main.ts", word: "Button", line: 2, path: "packages/ui/index.ts", ln: 1},
		{name: "1 alias of a bundler", files: map[string]string{"src/x.ts": "export function make() {}\n", "src/main.ts": "import { make } from '@/x'\nmake()\n"}, at: "src/main.ts", word: "make", line: 2, path: "src/x.ts", ln: 1},
		{name: "1 real package", files: map[string]string{"main.ts": "import { useState } from 'react'\nuseState()\n"}, at: "main.ts", word: "useState", line: 2, pkg: "react"},
		{name: "1 python src root", files: map[string]string{"src/pkg/mod.py": "def helper():\n    pass\n", "src/app/main.py": "from pkg.mod import helper\nhelper()\n", "a.py": "def helper():\n    pass\n"}, at: "src/app/main.py", word: "helper", line: 2, path: "src/pkg/mod.py", ln: 1},
		{name: "2 local in a sibling function", files: map[string]string{"x.ts": "export const X = () => 1\n", "m.ts": "import { X } from './x'\nfunction a() {\n  const X = 1\n}\nfunction b() {\n  X()\n}\n"}, at: "m.ts", word: "X", line: 6, path: "x.ts", ln: 1},
		{name: "2 local in the same function", files: map[string]string{"x.ts": "export const X = () => 1\n", "m.ts": "import { X } from './x'\nfunction b() {\n  const X = 1\n  X()\n}\n"}, at: "m.ts", word: "X", line: 4, path: "m.ts", ln: 3},
		{name: "3 unicode word end", files: map[string]string{"a.js": "const имяДлинное = 1\n", "b.js": "имя\n"}, at: "b.js", word: "имя", line: 1, none: true}, // D511: это использование, не объявление
		{name: "5 prose about a type", files: map[string]string{"a.ts": "// type of the event\nexport type Ev = string\nlet e: Ev\n"}, at: "a.ts", word: "Ev", line: 3, path: "a.ts", ln: 2, from: 1},
		{name: "5 prose about a function", files: map[string]string{"a.py": "# function to parse\ndef parse():\n    pass\nparse()\n"}, at: "a.py", word: "parse", line: 4, path: "a.py", ln: 2, from: 1},
		{name: "6 deep export * elsewhere", files: chain, at: "main.ts", word: "Foo", line: 2, path: "other.ts", ln: 1},
		{name: "py import in brackets", files: map[string]string{"m.py": "def A():\n    pass\ndef B():\n    pass\n", "a.py": "def B():\n    pass\n", "main.py": "from m import (\n    A,  # first\n    B,\n)\nB()\n"}, at: "main.py", word: "B", line: 5, path: "m.py", ln: 3},
	})
}

func TestDefLongLine(t *testing.T) {
	line := "var e=1;" + strings.Repeat("xe(e)+", 4<<20/6) + "\n"
	start := time.Now()
	runDef(t, []defCase{{name: "4 MB minified", files: map[string]string{"min.js": line, "b.js": "function e() {}\ne()\n"}, at: "b.js", word: "e", line: 2, path: "b.js", ln: 1}})
	if d := time.Since(start); d > 2*time.Second {
		t.Errorf("took %v", d)
	}
}

// this.x in a class: the member of that class, whatever its form. The class A
// before it and other.ts have an x of their own.
func TestDefD506Forms(t *testing.T) {
	var cases []defCase
	for _, f := range []struct {
		name, body string
		ln, all    int // of the declaration inside body, from 1
	}{
		{"method", "x() {\n  return 1\n}", 1, 3},
		{"async", "async x() {\n  return 1\n}", 1, 3},
		{"getter", "get x() {\n  return 1\n}", 1, 3},
		{"generic", "x<T>(a: T) {\n  return a\n}", 1, 3},
		{"modifiers", "private static override async x() {\n  return 1\n}", 1, 3},
		{"one line", "x() { return 1 }", 1, 1},
		{"getter in one line", "get x() { return 1 }", 1, 1},
		{"header over lines", "x(\n  a: string,\n): void {\n  a\n}", 1, 5},
		{"callback parameter", "x(cb: () => void) {\n  cb()\n}", 1, 3},
		{"generator", "*x() {\n  yield 1\n}", 1, 3},
		{"arrow", "x = () => {\n  return 1\n}", 1, 3},
		{"async arrow", "x = async (a: T) => {\n  return 1\n}", 1, 3},
		{"arrow over lines", "private x = async (\n  a: T,\n  b: T,\n): Promise<void> => {\n  a\n};", 1, 6},
		{"generic arrow", "x = async <K>(a: K) => {\n  a\n}", 1, 3},
		{"call in a default", "x = (a, b = f(1)) => {\n  a\n}", 1, 3},
		{"typed arrow", "x: F = () => {\n  1\n}", 1, 3},
		{"wrapped arrow", "x = debounce(() => {\n  1\n}, 100)", 1, 3},
		{"value on the next line", "x =\n  5", 1, 2},
		{"field", "x: T;", 1, 1},
		{"optional field", "protected readonly x?: T;", 1, 1},
		{"definite field", "x!: T", 1, 1},
		{"field with a value", "x = 5", 1, 1},
		{"bare field", "x", 1, 1},
		{"decorator", "@Input() x: T;", 1, 1},
		{"decorator with brackets", "@Prop({ d: () => f(1) }) readonly x: T;", 1, 1},
		{"decorator on its line", "@Input()\nx: T;", 2, 2},
		{"constructor parameter", "constructor(private x: T) {\n  f()\n}", 1, 3},
		{"constructor parameter over lines", "constructor(\n  a: T,\n  private readonly x: T,\n) {}", 3, 1},
		{"not in the type of a parameter", "constructor(a: { readonly x: T }, public b: T) {}\nx = 1", 2, 1},
		{"not in the body of the constructor", "constructor() {\n  const a = { x: 1 }\n  x()\n}\nx = 1", 5, 1},
		{"overloads", "x(a: string): { a: number };\nx(a: number): void;\nx(a: any) {\n  return a\n}", 3, 3},
		{"abstract", "abstract x(): void;", 1, 1},
		{"object with the same key", "api = { x: () => 1 }\ny = {\n  x() {\n    return 1\n  },\n}\nx() {\n  return 1\n}", 7, 3},
		{"const in a method above", "a() {\n  const x = 1\n  return x\n}\nx() {\n  return 1\n}", 5, 3},
		{"in a comment", "/*\nx() {\n}\n*/\n// x = 1\nx() {\n  return 1\n}", 6, 0},
		{"after a comment in the line", "/* c */ x = 1", 1, 1},
		{"generator after a method", "a() {\n  return 1\n}\n*x() {\n  yield 1\n}\nb() {}", 4, 3},
		{"method before a generator", "x() {\n  return 1\n}\n*b() {\n}\n[k]() {\n}", 1, 3},
		{"after a computed name", "a: T\n[k]() {\n}\nx() {\n  return 1\n}", 4, 3},
		{"brackets in literals", "a = '{('\nb = /[{(]/\nc = `}{ ${f({ a: `}` })} {\nx() {\n`\nd() { return \"}\" }\nx = 1", 7, 1},
		{"a misread bracket", "a() {\n  return <p>:( {'}'}</p>\n}\nx() {\n  return 1\n}\nb() {\n  return 1\n}", 4, 3},
		{"get and static as names", "get = 1\nstatic() {}\nx = 1", 3, 1},
		{"private of the same name", "#x = 1\nx = 2", 2, 1},
	} {
		body := "  " + strings.ReplaceAll(f.body, "\n", "\n  ")
		pre := "class A {\n  x() {\n    return 0\n  }\n}\nexport class B<T> {\n  use() {\n    this.x\n  }\n"
		src := pre + body + "\n}\nclass C {\n  x() {\n    return 2\n  }\n}\n"
		for _, at := range []string{"a.ts", "a.tsx"} {
			cases = append(cases, defCase{name: f.name + " " + at, files: map[string]string{at: src, "other.ts": "export function x() {}\n"},
				at: at, word: "x", qual: "this", line: 8, path: at, ln: 9 + f.ln, all: f.all, n: 1})
		}
	}
	runDef(t, cases)
}

func TestDefD506Class(t *testing.T) {
	use := "  use() {\n    this.x\n  }\n"
	other := map[string]string{"other.ts": "export function x() {}\nclass Z {\n  x() {\n  }\n}\n"}
	one := func(name, src string, line, ln int) defCase {
		c := defCase{name: name, files: with(other, "a.tsx", src), at: "a.tsx", word: "x", qual: "this", line: line, path: "a.tsx", ln: ln, n: 1}
		c.none = ln == 0
		return c
	}
	runDef(t, []defCase{
		one("nowhere", "class A {\n"+use+"}\n", 3, 0),
		one("only in another class", "class A {\n"+use+"}\nclass B {\n  x() {\n  }\n}\n", 3, 0),
		one("a brace of a type in the header", "class A extends React.Component<{\n  a: string\n}, State> {\n"+use+"  x = 1\n}\n", 5, 7),
		one("an arrow in the header", "class A extends B<() => void, { a: 1 }> {\n"+use+"  x = 1\n}\n", 3, 5),
		one("header over lines", "class A\n  extends B<T>\n  implements C\n{\n"+use+"  x = 1\n}\n", 6, 8),
		one("prose is not a header", "class A {\n  r() {\n    return <p>\n      of the class name\n      {this.x}\n    </p>\n  }\n  x = 1\n}\n", 5, 8),
		one("a class in a string", "const s = `\nclass Q {\n`\nclass A {\n"+use+"  x = 1\n}\n", 6, 8),
		one("class expression", "const A = class {\n"+use+"  x = 1\n}\n", 3, 5),
		one("nested: the inner one", "class A {\n  m() {\n    return class {\n      u() { this.x }\n      x = 2\n    }\n  }\n  x = 1\n}\n", 4, 5),
		one("nested: the outer one", "class A {\n  m() {\n    return class {\n      x = 2\n    }\n  }\n  u() { this.x }\n  x = 1\n}\n", 7, 8),
		one("an object inside the class", "class A {\n  api = { x: () => this.x() }\n  x() {\n    return 1\n  }\n}\n", 2, 3),
		one("assigned in the constructor", "class A {\n  a() {\n    this.x = 2\n  }\n  constructor() {\n    if (this.x == 1 || this.x === 1) f()\n    this.x = 1\n  }\n"+use+"}\n", 10, 7),
		one("assigned in a method", "class A {\n  a() {\n    this.x = 2\n  }\n"+use+"}\n", 6, 3),
		one("assigned in a nested class only", "class A {\n  a() {\n    return class {\n      b() { this.x = 2 }\n    }\n  }\n"+use+"}\n", 9, 0),
		one("a field goes before an assignment", "class A {\n  constructor() {\n    this.x = 1\n  }\n  x: number\n"+use+"}\n", 7, 5),
		one("a parent's field goes before an assignment", "class P {\n  x = 0\n}\nclass A extends P {\n  constructor() {\n    this.x = 1\n  }\n"+use+"}\n", 9, 2),
		{name: "on the assignment itself", files: map[string]string{"a.js": "class A {\n  constructor() {\n    this.x = 1\n  }\n}\n"}, at: "a.js", word: "x", qual: "this", line: 3, decl: true},
		{name: "on the declaration", files: map[string]string{"a.ts": "class A {\n  x() {\n  }\n}\n"}, at: "a.ts", word: "x", line: 2, decl: true},
		one("parent in the file", "class P {\n  x() {\n  }\n}\nclass Q {\n  x() {\n  }\n}\nclass A extends P {\n"+use+"}\n", 11, 2),
		one("grandparent in one line", "class P {\n  x = 1\n}\nclass M extends P {}\nclass A extends M {\n"+use+"}\n", 7, 2),
		one("mixin", "class P {\n  x = 1\n}\nclass A extends mix(P) {\n"+use+"}\n", 6, 0),
		one("extends itself in a circle", "class P extends A {\n}\nclass A extends P {\n"+use+"}\n", 5, 0),
		one("object without a class", "class Z {\n  x() {\n  }\n}\nconst o = {\n  x() {\n  },\n  z() { this.x() },\n}\n", 8, 6),
		one("no class: not a const", "const x = 1\nfunction F() {\n  this.x\n}\n", 3, 0),
		one("no class: not a member of one", "function F() {\n  this.x\n}\nclass Z {\n  x() {\n  }\n}\n", 2, 0),
		{name: "unsaved text", files: map[string]string{"a.ts": "class A {\n}\n"}, src: "class A {\n" + use + "  x = 1\n}\n", at: "a.ts", word: "x", qual: "this", line: 3, path: "a.ts", ln: 5},
		{name: "private", files: map[string]string{"a.ts": "class A {\n  x = 1\n  #x = 2\n  u() { return this.#x }\n}\n"}, at: "a.ts", word: "x", line: 4, path: "a.ts", ln: 3},
		{name: "private method, called twice", files: map[string]string{"a.ts": "class A {\n  u() { return this.#x() + this.#x() }\n  #x() {\n  }\n}\n"}, at: "a.ts", word: "x", line: 2, path: "a.ts", ln: 3},
		{name: "private nowhere", files: with(other, "a.ts", "class A {\n  x = 1\n  u() { return this.#x }\n}\n"), at: "a.ts", word: "x", line: 3, none: true},
		{name: "a parameter beside a private name", files: map[string]string{"a.ts": "class A {\n  #x = 2\n  u(x) {\n    this.#x = x\n  }\n}\n"}, at: "a.ts", word: "x", line: 4, path: "a.ts", ln: 3}, // D511: это использование, не объявление
		{name: "super.x as before", files: map[string]string{"a.ts": "class A extends B {\n  x() { super.x() }\n}\n", "b.ts": "class B {\n  x() {\n  }\n}\n"}, at: "a.ts", word: "x", qual: "super", line: 2, path: "b.ts", ln: 2},
		{name: "another language as before", files: map[string]string{"A.java": "class A {\n  void m() { this.x(); }\n}\n"}, at: "A.java", word: "x", qual: "this", line: 2, none: true}, // D511: это использование, не объявление
	})
}

// What a class loses to a literal that never opened: text of JSX tags, and literals that nobody closed.
func TestDefD506Stray(t *testing.T) {
	var cases []defCase
	add := func(name, body string, ln int) { // ln: from 1 inside the body; 0: not found
		src := "class Z {\n  x() {\n  }\n}\nclass A {\n  use() {\n    this.x\n  }\n" + body + "\n}\nclass C {\n  x() {\n  }\n}\n"
		for _, at := range []string{"a.tsx", "a.jsx"} {
			c := defCase{name: name + " " + at, files: map[string]string{at: src, "o.ts": "export function x() {}\n"}, at: at, word: "x", qual: "this", line: 7, path: at, ln: 8 + ln, n: 1}
			c.none = ln == 0
			cases = append(cases, c)
		}
	}
	x := "\n  x() {\n    return 1\n  }"
	tag := func(s string) string {
		return "  r() {\n    return (\n      <div>\n        <p>" + s + "</p>\n      </div>\n    )\n  }"
	}
	row := func(s string) string {
		return "  r() {\n    return (\n      <p>\n        " + s + "\n      </p>\n    )\n  }"
	}
	doc := "\n  /** a doc */\n  b() {}"
	tpl := "\n  b = `\n  c {\n  `"
	for name, s := range map[string]string{"a comment": "src/*.ts", "a comment after a space": "all /* files", "a comment first": "/*.ts", "a template": "press ` key", "a template first": "` key", "a template after a comma": "yes, ` key",
		"an apostrophe": "don't", "an apostrophe at the end": "the dogs' bowl", "a comment in braces": "{/* it's { a } real */}"} {
		add(name, tag(s)+x, 8)
		add(name+", on its line", row(s)+x, 8)
		add(name+", a comment below", tag(s)+x+doc, 8)
		add(name+", a comment between", tag(s)+doc+x, 10)
		add(name+", a template below", tag(s)+x+tpl, 8)
		add(name+", twice", tag(s)+x+"\n"+tag(s), 8)
		add(name+", nowhere", tag(s), 0)
	}
	add("a method in one line", "  r() { return <p>src/*.ts</p> }"+x, 2)
	add("a comment over lines in braces", row("{/* a {\n        x() {\n        */}")+x, 10)
	add("a real template over lines", "  r() {\n    return `\n  x() {\n    ${f({ a: 1 })} ${ {a:1} } }}\n  `\n  }"+x, 7)
	add("a real template with a tag", "  r = css<P>`\n  x() {\n  `"+x, 4)
	add("a comment not closed", "  x() {\n    return 1\n  }\n  /* later", 1)
	add("a template not closed", "  a = `\n  b() {\n  }"+x, 4)
	runDef(t, cases)
}

func TestDefD506OneLine(t *testing.T) {
	c := func(name, src string, line, ln int) defCase {
		return defCase{name: name, files: map[string]string{"a.ts": src}, at: "a.ts", word: "x", qual: "this", line: line, path: "a.ts", ln: ln, n: 1, none: ln == 0}
	}
	use := "  u() { this.x }\n}\n"
	runDef(t, []defCase{
		c("beside the brace", "class A { x = 1; b = 2;\n"+use, 2, 1),
		c("second beside the brace", "class A { a = 1; private x = 2;\n"+use, 2, 1),
		c("second in a row", "class A {\n  a = 1; x = 2;\n"+use, 3, 2),
		c("after a method", "class A {\n  a() { return 1 } x() { return 2 }\n"+use, 3, 2),
		c("all in one line", "const x = 0\nclass A { a = { x: 1 }; x = 2; u() { this.x } }\n", 2, 2),
		c("constructor beside the brace", "class A { constructor(private x: T) {}\n"+use, 2, 1),
		c("a method that begins beside the brace", "class A { a() {\n    x = 1\n  }\n  x = 2\n"+use, 5, 4),
		c("nested values are not members", "class A { a = { x: 1 }; b = f(1, x);\n  c() { x = 1; x() }\n"+use, 3, 0),
		c("own before the parent's", "class P {\n  x = 0\n}\nclass A extends P { a = 1; x = 2;\n"+use, 5, 4),
	})
}

func TestDefD506NoClass(t *testing.T) {
	c := func(name, src string, line, ln int) defCase {
		return defCase{name: name, files: map[string]string{"a.js": src, "o.js": "export function x() {}\n"}, at: "a.js", word: "x", qual: "this", line: line, path: "a.js", ln: ln, n: 1, none: ln == 0}
	}
	usage := c("the only assignment", "function F() {\n  this.x = 1\n}\n", 2, 0)
	usage.none, usage.decl = false, true
	last := c("a value over lines", "const o = {\n  x: function () {\n    return 1\n  },\n  u() { this.x() }\n}\n", 5, 2)
	last.all, last.last = 3, "},"
	vue := func(use string) string {
		return "const z = { x: 0 }\nexport default {\n  name: 'a',\n  data() {\n    const q = { x: 5 }\n    return {\n      a: 1,\n" + use
	}
	runDef(t, []defCase{
		c("in one line", "const z = { x: 1 }\nconst o = { x: 0, inc() { this.x++ } }\n", 2, 2),
		last,
		c("method", "const o = {\n  x() {\n  },\n  u() { this.x() }\n}\n", 4, 2),
		c("arrow", "const o = {\n  a: 1, x: () => {},\n  u: () => this.x()\n}\n", 3, 0),
		c("shorthand", "const x = 1\nconst o = {\n  a, x,\n  u() { this.x }\n}\n", 4, 3),
		c("below the caret", "f({\n  async u() {\n    if (a) {\n      this.x\n    }\n  },\n  get x() { return 1 },\n})\n", 4, 7),
		c("a value inside the method", "const o = {\n  x: 1,\n  u() {\n    return { x: this.x }\n  },\n}\n", 4, 2),
		c("a nested key is not one", "const o = {\n  a: { x: 1 },\n  u() { this.x }\n}\n", 3, 0),
		c("another object", "const z = {\n  x() {\n  },\n}\nconst o = {\n  u() { this.x }\n}\n", 6, 0),
		c("an object around the function", "const o = {\n  x: 1,\n  u() {\n    return { v() { this.x } }\n  },\n}\n", 4, 0),
		c("vue data", vue("      x: 1,\n    }\n  },\n  methods: {\n    u() { this.x }\n  },\n}\n"), 12, 8),
		c("vue methods", vue("    }\n  },\n  methods: {\n    x() {\n    },\n  },\n  mounted() { this.x() },\n}\n"), 14, 11),
		c("vue computed", vue("    }\n  },\n  computed: {\n    x() { return 1 },\n  },\n  watch: {\n    a() { this.x }\n  },\n}\n"), 14, 11),
		c("vue data in an arrow", "export default {\n  data: () => ({\n    x: 1,\n  }),\n  methods: {\n    u() { this.x }\n  },\n}\n", 6, 3),
		c("prototype", "function F() {\n}\nF.prototype.u = function () {\n  this.x()\n}\nF.prototype.x = function () {\n}\n", 4, 6),
		c("prototype of its own function", "G.prototype.x = 1\nF.prototype.x = 2\nF.prototype.u = function () {\n  this.x\n}\n", 4, 2),
		c("prototype before an assignment", "function F() {\n  this.x = 1\n}\nF.prototype.x = 2\nF.prototype.u = function () { this.x }\n", 5, 4),
		c("assigned: the nearest above", "function F() {\n  this.x = 1\n}\nfunction G() {\n  this.x = 2\n  this.x\n}\nfunction H() {\n  this.x = 3\n}\n", 6, 5),
		c("assigned: below", "function F() {\n  if (this.x == 1) f()\n  this.x = 3\n}\n", 2, 3),
		c("assigned in a class", "class A {\n  a() {\n    this.x = 1\n  }\n}\nfunction F() {\n  this.x\n}\n", 7, 0),
		usage,
	})
}

func TestDefD506Import(t *testing.T) {
	base := "export class Q {\n  x() {\n  }\n}\nexport class Base<T> {\n  x() {\n  }\n}\n"
	use := " {\n  u() { this.x() }\n}\n"
	c := func(name, imp, ext string, path string, ln int, kv ...string) defCase {
		return defCase{name: name, files: with(map[string]string{"base.ts": base, "other.ts": "export function x() {}\n"}, append(kv, "a.ts", imp+"\nexport class A extends "+ext+use)...),
			at: "a.ts", word: "x", qual: "this", line: 3, path: path, ln: ln, n: 1}
	}
	pkg := func(c defCase, name string) defCase { c.pkg = name; c.none = name == ""; return c }
	runDef(t, []defCase{
		c("named", "import { Base } from './base'", "Base<T>", "base.ts", 6),
		c("renamed", "import { Base as P } from './base'", "P", "base.ts", 6),
		c("namespace", "import * as b from './base'", "b.Base", "base.ts", 6),
		c("export star", "import { Base } from './index'", "Base<T>", "base.ts", 6, "index.ts", "export * from './base'\n"),
		c("default", "import P from './p'", "P", "p.ts", 5, "p.ts", "class Q {\n  x = 0\n}\nexport default class extends Q {\n  x = 1\n}\n"),
		c("default by name", "import P from './p'", "P", "p.ts", 2, "p.ts", "class Base {\n  x = 1\n}\nexport default Base\n"),
		c("class in a const", "import { P } from './p'", "P", "p.ts", 2, "p.ts", "export const P = class {\n  x = 1\n}\n"),
		c("require", "const { P } = require('./p')", "P", "p.js", 2, "p.js", "class P {\n  x() {\n  }\n}\nmodule.exports = { P }\n"),
		c("grandparent in a third file", "import { M } from './m'", "M", "base.ts", 6, "m.ts", "import { Base } from './base'\nexport class M extends Base<string> {}\n"),
		c("grandparent through the same index", "import { M } from './index'", "M", "base.ts", 6, "index.ts", "export * from './m'\nexport * from './base'\n", "m.ts", "import { Base } from './index'\nexport class M extends Base<string> {}\n"),
		c("interface of the same name above", "import { P } from './p'", "P", "p.ts", 5, "p.ts", "export interface P {\n  a: string\n}\nexport class P {\n  x = 1\n}\n"),
		c("alias", "import { Base } from '@/base'", "Base", "src/base.ts", 6, "src/base.ts", base, "tsconfig.json", `{"compilerOptions":{"baseUrl":".","paths":{"@/*":["src/*"]}}}`),
		c("assigned in the parent", "import { P } from './p'", "P", "p.js", 3, "p.js", "export class P {\n  constructor() {\n    this.x = 1\n  }\n}\n"),
		pkg(c("the alias has the file, not the member", "import { P } from '@/p'", "P", "", 0, "src/p.ts", "export class P {\n}\n", "tsconfig.json", `{"compilerOptions":{"baseUrl":".","paths":{"@/*":["src/*"]}}}`), ""),
		pkg(c("not in the parent", "import { P } from './p'", "P", "", 0, "p.ts", "export class P {\n}\n"), ""),
		pkg(c("package", "import React from 'react'", "React.Component<{ a: string }>", "", 0), "react"),
		pkg(c("package behind a parent", "import { M } from './m'", "M", "", 0, "m.ts", "import { E } from 'events'\nexport class M extends E {\n}\n"), "events"),
		{name: "assigned beside a package", files: map[string]string{"a.js": "import E from 'events'\nclass A extends E {\n  constructor() {\n    this.x = 1\n  }\n  u() { this.x }\n}\n"}, at: "a.js", word: "x", qual: "this", line: 6, path: "a.js", ln: 4},
	})
}

func TestDefD506Time(t *testing.T) {
	root, _ := filepath.EvalSymlinks(t.TempDir())
	os.WriteFile(filepath.Join(root, "a.ts"), []byte("x\n"), 0o644)
	ask := func(src string, line int) (map[string]any, time.Duration) {
		t0 := time.Now()
		r := (&server{}).def(&request{Path: "a.ts", Text: "x", Qual: "this", Line: line, Src: src}, root)
		return r, time.Since(t0)
	}
	for name, src := range map[string]string{
		"headers":         strings.Repeat("class A {\n", 250000),
		"headers, deeper": strings.Repeat("class A {\n class B {\n  class C {\n", 80000),
		"objects":         strings.Repeat("a = { u() { this.x\n", 250000),
		"openers":         "class A {\n" + strings.Repeat("  a = `\n  /* b\n", 120000) + "`",
		"open brackets":   "class A {\n" + strings.Repeat("  foo(\n", 250000),
	} {
		if _, d := ask(src, 2); d > 4*time.Second {
			t.Errorf("%s: took %v", name, d)
		}
	}
	for _, n := range []int{3000, 15000} {
		src := "class A {\n  use() { this.x() }\n" + strings.Repeat("  m = async (a: string) => {\n    const s = `v ${a}`\n    if (a) { return f({ s }) }\n    return 'x'\n  }\n", n/5) + "  x() {\n  }\n}\n"
		r, d := ask(src, 2)
		if defs, _ := r["defs"].([]map[string]any); len(defs) != 1 {
			t.Errorf("%d lines: not found", n)
		}
		t.Logf("this.x in a class of %d lines: %v", n, d)
	}
}

// What this.x means outside of a class when something else of the same name is nearer: never the wrong one.
func TestDefD506Foreign(t *testing.T) {
	c := func(name, src string, line, ln int) defCase {
		return defCase{name: name, files: map[string]string{"a.js": src}, at: "a.js", word: "x", qual: "this", line: line, path: "a.js", ln: ln, n: 1, none: ln == 0}
	}
	vue := func(data, use string) string {
		return "export default {\n  " + data + ",\n  " + use + ",\n}\n"
	}
	runDef(t, []defCase{
		// 1: an arrow has the this of what is around it
		c("arrow as a value", "function C() {\n  this.x = 5\n  foo({ x: 10, cb: () => this.x })\n}\n", 3, 2),
		c("arrow with a body as a value", "function C() {\n  this.x = 5\n  foo({\n    x: 10,\n    cb: () => {\n      this.x\n    },\n  })\n}\n", 6, 2),
		c("arrow over lines", "function C() {\n  this.x = 5\n  foo({\n    x: 10,\n    cb: (a) =>\n      a + this.x,\n  })\n}\n", 6, 2),
		c("typed arrow", "function C() {\n  this.x = 5\n  foo({ x: 10, cb: (a): T => { this.x } })\n}\n", 3, 2),
		c("arrow in a method", "const o = {\n  x: 1,\n  u() {\n    foo({ x: 10, cb: () => { this.x } })\n  },\n}\n", 4, 2),
		c("arrow without a function around", "const o = {\n  x: 1,\n  u: () => { this.x },\n}\n", 3, 0),
		c("a value in a function", "function C() {\n  this.x = 5\n  foo({ x: 10, y: this.x })\n}\n", 3, 2),
		c("a function as a value", "function C() {\n  this.x = 5\n  foo({ x: 10, cb: function () { this.x } })\n}\n", 3, 3),
		// 2: data is a function that returns an object
		c("data is a plain object", "const o = {\n  data: { x: 1 },\n  run() { return this.x },\n}\n", 3, 0),
		c("data returns, used in a method", vue("data() {\n    return { x: 1 }\n  }", "run() { this.x }"), 5, 3),
		c("data: function", vue("data: function () {\n    return { x: 1 }\n  }", "computed: { a() { return this.x } }"), 5, 3),
		c("data: arrow", vue("data: () => ({\n    x: 1,\n  })", "watch: { a() { this.x } }"), 5, 3),
		c("data: arrow with a body", vue("data: () => {\n    return { x: 1 }\n  }", "methods: { a() { this.x } }"), 5, 3),
		c("an object inside data()", vue("data() {\n    const f = () => ({ x: 1 })\n    return { a: f() }\n  }", "methods: { a() { this.x } }"), 6, 0),
		c("plain data beside methods", vue("data: { x: 1 }", "methods: { a() { this.x } }"), 3, 0),
		c("methods of any object", "const o = {\n  methods: { x() {} },\n  run() { this.x() },\n}\n", 3, 0),
		c("methods in a hook", "export default {\n  methods: { x() {} },\n  mounted() { this.x() },\n}\n", 3, 2),
		c("a watcher of the same name", vue("data() {\n    return { x: 1 }\n  }", "watch: { x() { this.x } }"), 5, 3),
		c("an option of the same name", vue("x: 'a',\n  data() {\n    return { x: 1 }\n  }", "methods: { a() { this.x } }"), 6, 4),
		c("a debounced method", vue("data() {\n    return { x: 1 }\n  }", "methods: { a: _.debounce(function () { this.x }, 9) }"), 5, 3),
		// 3: the owner is around the caret, not above it
		c("a helper inside the function", "A.prototype.x = 1\nB.prototype.x = 2\nB.prototype.f = function () {\n  function helper() {}\n  this.x\n}\n", 5, 2),
		c("a function above", "A.prototype.x = 1\nfunction A() {}\nB.prototype.f = function () {\n  this.x\n}\n", 4, 0),
		c("prototype of another name", "A.prototype.x = 1\nfunction B() {\n  this.x\n}\n", 3, 0),
		c("prototype as an object", "function F() {\n  this.x = 1\n}\nF.prototype = {\n  u() { this.x },\n}\n", 5, 2),
		c("a method of the prototype object", "function F() {\n  this.x()\n}\nF.prototype = {\n  x() {\n  },\n}\n", 2, 5),
		// 4: an assignment of the same owner only
		c("assigned in another function", "function A() { this.x = 1 }\nconst b = {\n  f() { return this.x },\n}\n", 3, 0),
		c("assigned in another function, one line", "function A() { this.x = 1 }; const b = { f() { return this.x } }\n", 1, 0),
		c("assigned in another function below", "function B() {\n  this.x\n}\nfunction A() {\n  this.x = 1\n}\n", 2, 0),
		c("assigned in the constructor", "function A() {\n  this.x = 1\n}\nfunction B() {\n  this.x = 2\n}\nA.prototype.f = function () {\n  this.x\n}\n", 8, 2),
		c("assigned in a constructor in a const", "const A = function () {\n  this.x = 1\n}\nA.prototype.f = function () {\n  this.x\n}\n", 5, 2),
		c("assigned in a method of the object", "const o = {\n  a() {\n    this.x = 1\n  },\n  b() { this.x },\n}\n", 5, 3),
		c("assigned in a hook", vue("created() {\n    this.x = 1\n  }", "methods: { a() { this.x } }"), 5, 3),
		c("assigned in a nested function", "function A() {\n  function h() {\n    this.x = 1\n  }\n  this.x\n}\n", 5, 0),
		c("used in a nested function", "function A() {\n  this.x = 1\n  on(function () { this.x })\n}\n", 3, 0),
		c("used in a bound function", "function A() {\n  this.x = 1\n  on(function () {\n    this.x\n  }.bind(this))\n}\n", 4, 2),
		c("used in a method made in the constructor", "function A() {\n  this.x = 1\n  this.f = function () {\n    this.x\n  }\n}\n", 4, 2),
		c("used in a default parameter", "function A() {\n  this.x = 1\n  return {\n    f(a = this.x) {\n    },\n  }\n}\n", 4, 0),
		c("blocks are not functions", "function A() {\n  this.x = 1\n  for (const a of b) {\n    if (a) {\n      try { f() } catch (e) { this.x }\n    }\n  }\n}\n", 5, 2),
		c("no function at all", "function A() { this.x = 1 }\nthis.x\n", 2, 0),
	})
	// 5: a comment after code on its line
	var cases []defCase
	for _, at := range []string{"a.js", "a.tsx", "a.ts"} {
		m := func(name, body string, ln int) {
			d := c(name+" "+at, "class A {\n  u() { this.x }\n"+body+"}\n", 2, ln)
			d.files, d.at, d.path = map[string]string{at: d.files["a.js"]}, at, at
			cases = append(cases, d)
		}
		m("a comment after a value", "  limit = 10 /*was:\n  x = 5;\n  */\n", 0)
		m("a comment after a value, the name below", "  limit = 10 /*was:\n  x = 5;\n  */\n  x = 6\n", 6)
		m("a comment after a name", "  limit = max/*was:\n  x = 5;\n  */\n  x = 6\n", 6)
		m("a comment without a colon", "  limit = 10 /*was\n  x = 5;\n  */\n  x = 6\n", 6)
		m("a comment without a colon, nowhere", "  limit = 10; /*was\n  x = 5;\n  */\n", 0)
		m("a comment after a value, not closed", "  limit = 10 /*was\n  x = 5;\n", 4)
	}
	runDef(t, cases)
}

// What a review of D506c found: a wrong place, or none where there is one.
func TestDefD506Review(t *testing.T) {
	in := func(at, name, src string, line, ln int) defCase {
		return defCase{name: name, files: map[string]string{at: src}, at: at, word: "x", qual: "this", line: line, path: at, ln: ln, n: 1, none: ln == 0}
	}
	var cases []defCase
	// 1: the braces of the type of a result are not the body
	for _, ty := range []string{"{a:number}", "Promise<{a:number}>", "Array<{a: () => void}>", "{a:number}[]", "A | {a:1; b:2}", "[{a:1}, B]", "(a: {b:1}) => void", "(a: {b:1}) => {c:1}",
		"asserts v is {a:1}", "typeof import('a')", "A extends {a:1} ? {b:1} : {c:1}", "{\n    a: number\n  }", "'a' | 'b'", "A['b']", "this", "`a`"} {
		n := strings.Count(ty, "\n")
		cases = append(cases, in("a.ts", "result "+ty, "function A() {\n  this.x = 1\n  const o = {\n    x: 2,\n    f(): "+ty+" { return this.x },\n  }\n}\n", 5+n, 4))
		cases = append(cases, in("a.ts", "result of a function "+ty, "function A() {\n  this.x = 1\n  on(function (): "+ty+" {\n    this.x\n  })\n}\n", 4+n, 0))
	}
	one := func(name, src string, ln int) { // the caret is on the line with "use"
		line := 1 + strings.Count(src[:strings.Index(src, "use")], "\n")
		cases = append(cases, in("a.ts", name, src, line, ln))
	}
	one("a call in a ternary is not a function", "function A() {\n  this.x = 1\n  const o = a ? f(b) : { c: 1 }\n  if (a) {\n    use(this.x)\n  }\n}\n", 2)
	one("a call in a ternary before a function", "function A() {\n  this.x = 1\n  const o = a ? f(b) : c < d\n  on(function () { use(this.x) })\n}\n", 0)
	one("a call in a case", "function A() {\n  this.x = 1\n  switch (a) {\n    case f(b): {\n      use(this.x)\n    }\n  }\n}\n", 2)
	// 2: the key of the object is before what its data() returns
	one("a key beside data()", "const api = {\n  x: 1,\n  data() { return { x: 2 } },\n  run() { use(this.x) },\n}\n", 2)
	one("a method below data()", "const api = {\n  data() { return { x: 2 } },\n  run() { use(this.x) },\n  x() {},\n}\n", 4)
	one("no key beside data()", "const api = {\n  data() { return { x: 2 } },\n  run() { use(this.x) },\n}\n", 2)
	one("an option in a hook", "export default {\n  x: 'a',\n  data() { return { x: 2 } },\n  mounted() { use(this.x) },\n}\n", 3)
	// 3: owners of one name are one when they are declared in one place
	one("one name in two functions", "function a() {\n  const h = function () { this.x = 1 }\n}\nfunction b() {\n  const h = function () { use(this.x) }\n}\n", 0)
	one("one constructor name in two functions", "function a() {\n  function H() { this.x = 1 }\n}\nfunction b() {\n  function H() {}\n  H.prototype.f = function () { use(this.x) }\n}\n", 0)
	one("one name in two blocks", "if (a) {\n  const h = function () { this.x = 1 }\n} else {\n  const h = function () { use(this.x) }\n}\n", 0)
	one("one prototype name in two functions", "function a() {\n  function H() {}\n  H.prototype.x = 1\n}\nfunction b() {\n  function H() { use(this.x) }\n}\n", 0)
	one("one prototype object name in two functions", "function a() {\n  function H() {}\n  H.prototype = { x: 1 }\n}\nfunction b() {\n  function H() { use(this.x) }\n}\n", 0)
	one("a constructor inside a wrapper", "(function () {\n  function H() { this.x = 1 }\n  H.prototype.f = function () { use(this.x) }\n})()\n", 2)
	one("a constructor from the top of the file", "function H() { this.x = 1 }\nfunction b() {\n  H.prototype.f = function () { use(this.x) }\n}\n", 1)
	one("a parameter of the same name", "function H() { this.x = 1 }\nfunction b(H) {\n  H.prototype.f = function () { use(this.x) }\n}\n", 0)
	one("two named expressions", "on(function h() { this.x = 1 })\non(function h() { use(this.x) })\n", 0)
	one("a wrapped prototype object", "(function () {\n  function H() { use(this.x) }\n  H.prototype = {\n    x: 1,\n  }\n})()\n", 4)
	// the block of if, for, try … is not a function: var, function and Name.prototype are seen through it
	one("a prototype name in if", "function P() { this.v = 1 }\nif (P) {\n  P.prototype.x = function () {}\n}\nP.prototype.go = function () { use(this.x) }\n", 3)
	one("the caret in if typeof", "function P() { this.x = 1 }\nif (typeof P !== 'undefined') {\n  P.prototype.go = function () { use(this.x) }\n}\n", 1)
	one("the caret in else, try after a call", "function P() { this.x = 1 }\nif (P) {\n} else {\n  f(P)\n  try {\n    P.prototype.go = function () { use(this.x) }\n  } catch (e) {}\n}\n", 1)
	one("an imported name in if", "import P from 'p'\nif (P) {\n  P.prototype.x = 1\n}\nP.prototype.go = function () { use(this.x) }\n", 3)
	for _, w := range []string{"if (z)", "for (;;)", "while (z)", "try", "switch (z)"} {
		one("var in "+w, w+" {\n  var Q = function () { this.x = 1 }\n}\nQ.prototype.go = function () { use(this.x) }\n", 2)
	}
	one("the second of var in if", "if (z) {\n  var a = 1, Q = function () { this.x = 1 }\n}\nQ.prototype.go = function () { use(this.x) }\n", 2)
	one("function in if", "function a() {\n  if (z) {\n    function Q() { this.x = 1 }\n  }\n  Q.prototype.go = function () { use(this.x) }\n}\n", 3)
	for _, w := range []string{"let", "const"} {
		one(w+" in if", "if (z) {\n  "+w+" Q = function () { this.x = 1 }\n}\nQ.prototype.go = function () { use(this.x) }\n", 0)
	}
	one("var in if of two functions", "function a() {\n  if (z) {\n    var h = function () { this.x = 1 }\n  }\n}\nfunction b() {\n  if (z) {\n    var h = function () { use(this.x) }\n  }\n}\n", 0)
	one("var in if of two arrows", "const a = () => {\n  if (z) { var h = function () { this.x = 1 } }\n}\nconst b = e => {\n  if (z) { var h = function () { use(this.x) } }\n}\n", 0)
	one("one name in two namespaces", "namespace A {\n  function H() { this.x = 1 }\n}\nnamespace B {\n  function H() {}\n  H.prototype.f = function () { use(this.x) }\n}\n", 0)
	one("the name of catch", "function P() { this.x = 1 }\ntry {\n} catch (P) {\n  P.prototype.f = function () { use(this.x) }\n}\n", 0)
	one("const of a loop", "function P() { this.x = 1 }\nfor (const P of all) {\n  P.prototype.f = function () { use(this.x) }\n}\n", 0)
	one("a loop over the name", "function P() { this.x = 1 }\nfor (const k of P.list) {\n  P.prototype.f = function () { use(this.x) }\n}\n", 1)
	// 4: a path in the text of a tag, a real comment below
	for _, at := range []string{"a.jsx", "a.tsx"} {
		for _, row := range []string{"Files in src/*.ts", "a/*b", "src/*.ts"} {
			cases = append(cases, in(at, "a row of text "+row+" "+at, "function P() {\n  return (\n    <p>\n      "+row+"\n    </p>\n  )\n}\nconst o = {\n  x: 2,\n  /** d */\n  u() { this.x },\n}\n", 11, 9))
		}
		cases = append(cases, in(at, "a comment after a name "+at, "const o = {\n  a: b/*was\n  x: 1,\n  */,\n  c, d/* was\n  x: 3,\n  */,\n  u() { this.x },\n}\n", 8, 0))
	}
	runDef(t, cases)
}

func TestDefD506LongLineTime(t *testing.T) {
	root, _ := filepath.EvalSymlinks(t.TempDir())
	os.WriteFile(filepath.Join(root, "a.js"), []byte("x\n"), 0o644)
	for name, src := range map[string]string{
		"side by side":  strings.Repeat("function f(){this.x=1}", 8000),
		"nested":        strings.Repeat("function f(){this.x;", 8000) + strings.Repeat("}", 8000),
		"nested blocks": "function f(){" + strings.Repeat("if(a){this.x;", 8000) + strings.Repeat("}", 8001),
	} {
		t0 := time.Now()
		(&server{}).def(&request{Path: "a.js", Text: "x", Qual: "this", Line: 1, Src: src + "\n"}, root)
		d := time.Since(t0)
		t.Logf("8000 on a line, %s: %v", name, d)
		if d > time.Second {
			t.Errorf("%s: took %v", name, d)
		}
	}
}

const d511Types = "interface ISome {\n  a: string\n  foo(x: string): void\n}\ninterface IProps {}\n"

// defClicks asks for names of one file: "line word -> answer", the answer is
// list (the place declares the name), none (not found) or file:line.
func defClicks(t *testing.T, file, src string, clicks ...string) {
	t.Helper()
	for _, c := range clicks { // "line word -> answer", the answer: list, none or file:line
		ask, want, _ := strings.Cut(c, " -> ")
		var d defCase
		d.name, d.at = file+" "+c+" in "+strings.SplitN(src, "\n", 2)[0], file
		d.files = map[string]string{"g.d.ts": d511Types, "k.ts": "export const DEFAULT = 1\nexport const flag = 2\n", "b.go": "package a\n\ntype Opt struct {\n\tN int\n}\n", "p.py": "class IPy:\n    pass\n", file: src}
		fmt.Sscanf(ask, "%d %s", &d.line, &d.word)
		d.word, d.qual = strings.TrimPrefix(d.word, "this."), map[bool]string{true: "this"}[strings.HasPrefix(d.word, "this.")]
		switch want {
		case "list":
			d.decl = true
		case "none":
			d.none = true
		default:
			f, n, _ := strings.Cut(want, ":")
			d.path = f
			fmt.Sscanf(n, "%d", &d.ln)
		}
		runDef(t, []defCase{d})
	}
}

// D511: the list of usages is only for a click on the declaration; a use of a
// name leads to its declaration, or says there is none.
func TestDefD511Use(t *testing.T) {
	run := func(file, src string, clicks ...string) { t.Helper(); defClicks(t, file, src, clicks...) }
	// the case of the owner: a type of a .d.ts in the annotation of a parameter
	run("a.ts", "const mergeProps = ({ state }: { state: ISome }, { dispatch }: IProps) => ({\n  a: state.a,\n  dispatch,\n})\n",
		"1 ISome -> g.d.ts:1", "1 IProps -> g.d.ts:5", "1 state -> list", "1 mergeProps -> list", "2 state -> a.ts:1", "3 dispatch -> a.ts:1")
	run("g.d.ts", d511Types, "1 ISome -> list", "2 a -> list", "3 foo -> list", "3 x -> list")
	// 1: the type of the result of an arrow function
	run("a.ts", "const m = (q: number): ISome => {\n  return q\n}\n", "1 ISome -> g.d.ts:1", "1 q -> list", "2 q -> a.ts:1")
	run("a.ts", "const m = async (q: number): Promise<ISome> => {\n  return q\n}\n", "1 ISome -> g.d.ts:1", "2 q -> a.ts:1")
	run("a.ts", "class A {\n  m(q: number): ISome {\n    return q\n  }\n}\n", "2 ISome -> g.d.ts:1", "2 q -> list", "3 q -> a.ts:2")
	run("a.ts", "const m = zz => {\n  return zz\n}\n", "1 zz -> list", "2 zz -> a.ts:1")
	run("a.ts", "function m(cb: (e: ISome) => void, w) {\n  cb(w)\n}\n", "1 ISome -> g.d.ts:1", "2 cb -> a.ts:1", "2 w -> a.ts:1")
	// 2: default values and renamed keys
	run("a.ts", "const m = (q = DEFAULT) => {\n  return q\n}\n", "1 DEFAULT -> k.ts:1", "2 q -> a.ts:1")
	run("a.ts", "const m = ({ q = DEFAULT, r }: IProps) => {\n  return q\n}\n", "1 DEFAULT -> k.ts:1", "1 q -> list", "1 r -> list", "1 IProps -> g.d.ts:5")
	run("a.ts", "const m = ({ zz, y: yy, k: { a = flag } }, w) => {\n  return zz + yy\n}\n", "1 zz -> list", "1 yy -> list", "1 y -> none", "1 w -> list", "1 a -> list", "1 flag -> k.ts:2", "2 yy -> a.ts:1")
	run("a.ts", "function m<T extends ISome>(q: T) {\n  return q\n}\n", "1 ISome -> g.d.ts:1", "1 T -> none", "1 q -> list", "2 q -> a.ts:1")
	run("a.ts", "const m = (q: INope) => {\n  return q\n}\n", "1 INope -> none")
	// 3: a condition is not a header, a catch is
	run("a.ts", "function m() {\n  if (flag) {\n    run(flag)\n  }\n  while (flag) {\n    run(flag)\n  }\n  switch (flag) {\n    case flag: run()\n  }\n  for (;flag;) {\n  }\n}\n",
		"2 flag -> k.ts:2", "3 flag -> k.ts:2", "5 flag -> k.ts:2", "6 flag -> k.ts:2", "8 flag -> k.ts:2", "9 flag -> k.ts:2", "11 flag -> k.ts:2")
	run("a.ts", "try {\n  a()\n} catch (err) {\n  log(err)\n}\n", "3 err -> list", "4 err -> a.ts:3")
	// 4: const { … } with a type
	run("a.ts", "const { a }: ISome = get()\n", "1 ISome -> g.d.ts:1", "1 a -> list")
	run("a.ts", "const { a }: { a: ISome } = get()\n", "1 ISome -> g.d.ts:1", "1 a -> list")
	run("a.ts", "interface IHere {}\nconst { a = DEFAULT, b }: IHere = get()\nuse(b)\n", "2 IHere -> a.ts:1", "2 DEFAULT -> k.ts:1", "2 b -> list", "3 b -> a.ts:2")
	// 5: a declaration no pattern knows
	run("a.ts", "class A {\n  cnt = 0\n  readonly tag: string\n  go(\n    n: number,\n  ): void {\n    use(n)\n  }\n}\n", "2 cnt -> list", "3 tag -> list", "4 go -> list", "5 n -> list", "7 n -> a.ts:5")
	run("a.ts", "enum E {\n  Red = 1,\n  Blue,\n  Last\n}\nenum F { One, Two }\nlet v, u\nlost(1)\n", "2 Red -> list", "3 Blue -> list", "4 Last -> list", "6 Two -> list", "7 u -> list", "8 lost -> none")
	// 7: a header over several lines
	run("a.ts", "const m = ({\n  zz,\n  b: {\n    c,\n  },\n}: IProps) => {\n  return zz + c\n}\n", "2 zz -> list", "4 c -> list", "6 IProps -> g.d.ts:5", "7 zz -> a.ts:2", "7 c -> a.ts:4")
	run("a.ts", "const m = ({\n  zz,\n}: {\n  zz: ISome\n}, {\n  yy,\n}: IProps): ISome => {\n  return zz + yy\n}\n", "2 zz -> list", "4 zz -> list", "4 ISome -> g.d.ts:1", "6 yy -> list", "7 ISome -> g.d.ts:1", "8 zz -> a.ts:2", "8 yy -> a.ts:6")
	run("a.ts", "const {\n  zz,\n  q = DEFAULT,\n} = get()\nuse(zz)\nfunction f() {\n  return zz\n}\n", "2 zz -> list", "3 DEFAULT -> k.ts:1", "5 zz -> a.ts:2", "7 zz -> a.ts:2")
	run("a.ts", "function f(dispatch) {\n  return {\n    dispatch,\n  }\n}\nrun({\n  dispatch,\n}, (x) => {\n  x()\n})\n", "3 dispatch -> a.ts:1", "7 dispatch -> none", "9 x -> a.ts:8")
	// 8: the parameter and a const of the same name in another function
	run("a.ts", "function p() {\n  const data = 1\n}\nfunction m(data) {\n  return data\n}\nfunction n(data) {\n  if (a) {\n    const data = 2\n    use(data)\n  }\n  return data\n}\n",
		"2 data -> list", "4 data -> list", "5 data -> a.ts:4", "10 data -> a.ts:9", "12 data -> a.ts:7")
	run("a.ts", "function m(data) {\n  return data\n}\nfunction p() {\n  const data = 1\n}\n", "1 data -> list", "2 data -> a.ts:1")
	run("a.ts", "class A {\n  constructor() {\n    this.x = 1\n  }\n}\n", "3 this.x -> list")
	// a use on the line of its declaration: the server is not told the column
	run("a.ts", "const r = list.map(it => it.id)\n", "1 it -> list")
	// Python and Go
	run("a.py", "def m(q=flag, r: IPy = 1):\n    loc = q\n    for i, j in r:\n        use(loc)\n    return lost(q)\ndef n(\n    a,\n    b: IPy,\n):\n    return a\n",
		"1 IPy -> p.py:1", "1 flag -> none", "1 r -> list", "2 loc -> list", "2 q -> a.py:1", "3 j -> list", "5 lost -> none", "7 a -> list", "8 IPy -> p.py:1", "10 a -> a.py:7")
	run("a.go", "package a\n\nfunc (s *Srv) m(q *Opt, a, b int) (n int, err error) {\n\tv, ok := use(q)\n\tlost(b)\n\tdo(func(w *Opt) {\n\t\tw.x()\n\t})\n}\n",
		"3 Opt -> b.go:3", "3 q -> list", "3 s -> list", "3 b -> list", "3 err -> list", "4 ok -> list", "4 q -> a.go:3", "5 b -> a.go:3", "5 lost -> none", "6 w -> list", "6 Opt -> b.go:3", "7 w -> a.go:6")
	run("b.go", "package a\n\ntype Opt struct {\n\tN int\n}\n\ntype R interface {\n\tRead(p int) error\n}\n", "4 N -> list", "8 Read -> list")
	run("A.java", "class A {\n  private String nm;\n  void go(int k) {\n    return lost;\n  }\n}\n", "2 nm -> list", "3 go -> list", "3 k -> list", "4 lost -> none")
}

// The card of a parameter shows its whole function, with the line of the name marked.
func TestDefD511Card(t *testing.T) {
	head := "const m = ({\n  zz,\n}: IProps) => {\n  return zz\n}\nnext()\n"
	runDef(t, []defCase{
		{name: "one line", files: map[string]string{"a.js": "function f(a) {\n  return a\n}\nnext()\n"}, at: "a.js", word: "a", line: 2, path: "a.js", ln: 1, from: 1, all: 3, last: "}"},
		{name: "over lines", files: map[string]string{"a.ts": head}, at: "a.ts", word: "zz", line: 4, path: "a.ts", ln: 2, from: 1, all: 5, last: "}"},
		{name: "catch", files: map[string]string{"a.js": "try {\n  a()\n} catch (err) {\n  log(err)\n}\nnext()\n"}, at: "a.js", word: "err", line: 4, path: "a.js", ln: 3, from: 3, all: 3, last: "}"},
	})
}

// A local variable of Go: a use leads to the nearest declaration above in the
// same function, a click on the declaration itself is the list.
func TestDefD511LocalGo(t *testing.T) {
	run := func(body string, clicks ...string) {
		t.Helper()
		defClicks(t, "a.go", "package a\n\nfunc f(par int) (res int, err error) {\n"+body+"}\n\nfunc g() {\n\tother := 1\n\tuse(other)\n}\n", clicks...)
	}
	run("\tx := 1\n\tuse(x)\n\tx = 2\n\tif x == 2 {\n\t\tuse(x)\n\t}\n", "4 x -> list", "5 x -> a.go:4", "6 x -> a.go:4", "7 x -> a.go:4", "8 x -> a.go:4")
	run("\ta, b := two(\n\t\t1,\n\t)\n\tuse(a, b)\n", "4 b -> list", "7 a -> a.go:4", "7 b -> a.go:4")
	run("\tvar v int\n\tconst c = 1\n\tvar m, n string\n\tuse(v, c, m, n)\n", "4 v -> list", "7 v -> a.go:4", "7 c -> a.go:5", "7 n -> a.go:6")
	run("\tvar (\n\t\tv int\n\t\tw, z = 1, v\n\t)\n\tuse(v, z)\n", "5 v -> list", "6 v -> a.go:5", "6 z -> list", "8 v -> a.go:5", "8 z -> a.go:6")
	run("\tfor i, v := range list {\n\t\tuse(i, v)\n\t}\n\tfor j := 0; j < 9; j++ {\n\t\tuse(j)\n\t}\n\tuse(j)\n", "4 v -> list", "5 i -> a.go:4", "5 v -> a.go:4", "8 j -> a.go:7", "10 j -> none")
	run("\tif v, ok := m[1]; ok {\n\t\tuse(v)\n\t} else if w := 1; ok {\n\t\tuse(w)\n\t} else {\n\t\tuse(v, w)\n\t}\n\tuse(v)\n", "5 v -> a.go:4", "6 ok -> a.go:4", "7 w -> a.go:6", "9 v -> a.go:4", "9 w -> a.go:6", "11 v -> none")
	run("\tswitch v := x.(type) {\n\tcase int:\n\t\tq := 1\n\t\tuse(v, q)\n\tcase string:\n\t\tuse(v, q)\n\t}\n", "7 v -> a.go:4", "7 q -> a.go:6", "9 v -> a.go:4", "9 q -> none")
	run("\tselect {\n\tcase v := <-a:\n\t\tuse(v)\n\tcase <-b:\n\t\tuse(v)\n\t}\n", "6 v -> a.go:5", "8 v -> none")
	// the nearest wins; a closed block does not count
	run("\tx := 1\n\tif par > 0 {\n\t\tx := 2\n\t\tuse(x)\n\t}\n\tuse(x)\n", "7 x -> a.go:6", "9 x -> a.go:4")
	run("\tx := 1\n\tdo(func(x int) {\n\t\tuse(x)\n\t})\n\tdo(func() {\n\t\tuse(x)\n\t})\n", "6 x -> a.go:5", "9 x -> a.go:4")
	run("\tuse(par)\n\tif par := 1; par > 0 {\n\t\tuse(par)\n\t}\n\tuse(par, res)\n\terr = nil\n", "4 par -> a.go:3", "6 par -> a.go:5", "8 par -> a.go:3", "8 res -> a.go:3", "9 err -> a.go:3")
	// not a declaration: an assignment, a comment, a string, another function
	run("\ty = 1\n\t// y := 1\n\tuse(\"y := 1\")\n\tuse(y, other)\n", "4 y -> none", "7 y -> none", "7 other -> none")
	// a raw text at the left edge does not end the block
	run("\tx := 1\n\tt := `\nraw\n`\n\tuse(x, t)\n", "8 x -> a.go:4", "8 t -> a.go:5")
	defClicks(t, "a.go", "package a\n\nvar x = 1\n\nfunc f() {\n\tuse(x)\n\tx := 2\n\tuse(x)\n}\n\nfunc g() {\n\tuse(x)\n}\n", "6 x -> a.go:3", "8 x -> a.go:7", "12 x -> a.go:3")
}

// The same for Python, where a name belongs to the whole function: its first assignment declares it.
func TestDefD511LocalPy(t *testing.T) {
	run := func(src string, clicks ...string) { t.Helper(); defClicks(t, "a.py", src, clicks...) }
	run("def f(par):\n    x = 1\n    if x == 1:\n        x = 2\n        use(x)\n    x += 1\n    use(x)\n", "2 x -> list", "3 x -> a.py:2", "4 x -> a.py:2", "5 x -> a.py:2", "6 x -> a.py:2", "7 x -> a.py:2")
	run("def f():\n    a, (b, c) = get()\n    d: Dict[str, int] = {}\n    if q:\n        e = 1\n    use(a, c, d, e)\n", "2 c -> list", "6 a -> a.py:2", "6 c -> a.py:2", "6 d -> a.py:3", "6 e -> a.py:5")
	run("async def f():\n    for i, v in xs:\n        use(v)\n    async with a() as p, b() as q:\n        use(p, q)\n    try:\n        import mod.sub as m\n    except (A, B) as err:\n        log(err, m)\n", "2 v -> list", "3 v -> a.py:2", "5 p -> a.py:4", "5 q -> a.py:4", "9 err -> a.py:8", "9 m -> a.py:7")
	run("def f():\n    if (m := get()):\n        use(m)\n", "2 m -> list", "3 m -> a.py:2")
	// a parameter stays the declaration when it is assigned
	run("def f(par):\n    par = par or 1\n    use(par)\n    g = lambda z: z\n", "1 par -> list", "2 par -> a.py:1", "3 par -> a.py:1", "4 z -> list")
	// not a declaration: an argument of a call, an attribute, a comment, a long string, another function
	run("def f():\n    call(x=1)\n    call(\n        x=1,\n    )\n    self.x = 1\n    # x = 1\n    \"\"\"\n    x = 1\n    \"\"\"\n    use(x)\ndef g():\n    x = 1\n", "2 x -> none", "4 x -> none", "11 x -> none")
	// the function around, not the one beside
	run("def f():\n    x = 1\n    def g():\n        y = 2\n        use(x)\n    use(y)\n    def h():\n        x = 3\n        use(x)\n    use(x)\n", "5 x -> a.py:2", "6 y -> none", "9 x -> a.py:8", "10 x -> a.py:2")
	run("x = 1\nclass A:\n    x = 2\n    def m(self):\n        use(x)\n    def n(self):\n        global x\n        x = 3\n        use(x)\n    def k(self):\n        x = 4\n        use(x)\n", "5 x -> a.py:1", "9 x -> a.py:1", "12 x -> a.py:11")
	run("def f():\n    ys = [y for y in xs]\n    use(y)\n", "2 y -> list", "3 y -> none")
}

// The card of a local variable is its statement, with the line of the name marked.
func TestDefD511LocalCard(t *testing.T) {
	runDef(t, []defCase{
		{name: "go", files: map[string]string{"a.go": "package a\n\nfunc f() {\n\tx := get(\n\t\t1,\n\t)\n\tuse(x)\n}\n"}, at: "a.go", word: "x", line: 7, path: "a.go", ln: 4, from: 4, all: 3, last: ")"},
		{name: "py", files: map[string]string{"a.py": "def f():\n    x = get(\n        1,\n    )\n    use(x)\n"}, at: "a.py", word: "x", line: 5, path: "a.py", ln: 2, from: 2, all: 3, last: ")"},
	})
}

// A line that only looks like "name:" or "name =" is not a declaration.
func TestDefD511OwnLine(t *testing.T) {
	run := func(file, src string, clicks ...string) { t.Helper(); defClicks(t, file, src, clicks...) }
	// 1: an attribute of a tag
	run("a.tsx", "const V = () => (\n  <input\n    disabled={!ok}\n    title=\"x\"\n  />\n)\n", "3 disabled -> none", "4 title -> none")
	run("a.tsx", "class V {\n  cnt = 0\n  static own = 1\n  render() {\n    return <input\n      disabled={!ok}\n    />\n  }\n}\n", "2 cnt -> list", "3 own -> list", "6 disabled -> none")
	// 2: an assignment to a name nobody declares
	run("a.js", "let q\nfunction z() {\n  undeclared = 1\n}\nlet a = 1,\n    b = 2\n", "3 undeclared -> none", "6 b -> list")
	run("a.c", "int main() {\n  count = 0;\n  int a = 1,\n      b = 2;\n}\nenum E {\n  RED = 1,\n};\nenum F\n{\n  BLUE = 1,\n};\n", "2 count -> none", "3 a -> list", "4 b -> list", "7 RED -> list", "11 BLUE -> list")
	// 3: an argument of a call
	run("a.py", "requests.get(u,\n    timeout=5,\n)\nd = {\n    key: 1,\n}\nif u:\n    deep = 1\n", "2 timeout -> none", "5 key -> none", "8 deep -> list")
	// 4: a branch of ?:
	run("a.ts", "const v = c ?\n  yes :\n  no\nconst w = c ?\n  call(1) :\n  no\n", "2 yes -> none", "5 call -> none")
	run("a.c", "int v = c ?\n  yes :\n  no;\n", "2 yes -> none")
	// 5: the text of a template or of a comment
	run("a.ts", "const t = `\n  name: ${x}\n  size = 1\n`\n/*\n  note: 1\n  mark = 2\n*/\n", "2 name -> none", "3 size -> none", "6 note -> none", "7 mark -> none")
	run("A.java", "/*\n  note: 1\n  int mark = 2;\n*/\nclass A {\n}\n", "2 note -> none", "3 mark -> none")
	run("a.go", "package a\n\n/*\n\tmark := 2\n*/\n", "4 mark -> none")
	run("a.py", "s = \"\"\"\n  note = 1\n\"\"\"\n", "2 note -> none")
	// still declarations
	run("a.ts", "enum E {\n  Red = 1,\n}\ninterface I {\n  go(x: number): void\n  fld?: string\n}\ntype T = {\n  tfl: string\n}\nconst o = {\n  key: 1,\n}\ncall({\n  onClick: handler,\n})\nclass A {\n  one = 1\n  two: number\n  three = () => {\n    four = 1\n  }\n}\n",
		"2 Red -> list", "5 go -> list", "6 fld -> list", "9 tfl -> list", "12 key -> list", "15 onClick -> list", "18 one -> list", "19 two -> list", "20 three -> list", "21 four -> none")
}

// D511c: three defects of the review of local variables.
func TestDefD511cReview(t *testing.T) {
	py := func(src string, clicks ...string) { t.Helper(); defClicks(t, "a.py", src, clicks...) }
	gof := func(body string, clicks ...string) {
		t.Helper()
		defClicks(t, "a.go", "package a\n\nfunc f() {\n"+body+"}\n", clicks...)
	}
	// 1: the name of an argument is a parameter of the function called, not the local variable
	py("def a():\n    x = 1\n    f(x=2)\n", "2 x -> list", "3 x -> none")
	py("def a():\n    x = 1\n    f(\n        x=3,\n    )\n    f(1, # (\n        x = 3)\n", "4 x -> none", "7 x -> none")
	py("def a():\n    x = 1\n    f(x=self.x)\n    f(\")\", x=2)\n", "3 x -> none", "4 x -> none")
	// still a use: the value, a comparison, an assignment
	py("def a():\n    x = 1\n    f(x=x)\n    f(y=x)\n    f(x == 2)\n    x = f(x=2)\n    x = 3\n    f(x)\n", "3 x -> a.py:2", "4 x -> a.py:2", "5 x -> a.py:2", "6 x -> a.py:2", "7 x -> a.py:2", "8 x -> a.py:2")
	// 2: the key of a literal is a field of its type
	gof("\tN := 1\n\t_ = Opt{N: 2}\n\t_ = &Opt{\n\t\tN: 2,\n\t}\n\tuse(N)\n", "4 N -> list", "5 N -> b.go:4", "7 N -> b.go:4", "9 N -> a.go:4")
	gof("\tN := 1\n\t_ = []Opt{{N: 2}}\n\t_ = map[string]*Opt{\n\t\t\"}\": {N: 2}, // {\n\t\t\"b\": {\n\t\t\tN: 2,\n\t\t},\n\t}\n", "5 N -> b.go:4", "7 N -> b.go:4", "9 N -> b.go:4")
	// still a use: the value, the key of a map or of a slice, a case
	gof("\tN := 1\n\t_ = Opt{N: N}\n\t_ = map[int]int{N: 2}\n\t_ = []map[int]int{\n\t\t{N: 2},\n\t}\n\t_ = [...]int{\n\t\tN: 2,\n\t}\n\tswitch y {\n\tcase 1, N:\n\t}\n\t_ = xs[N:]\n",
		"5 N -> a.go:4", "6 N -> a.go:4", "8 N -> a.go:4", "11 N -> a.go:4", "14 N -> a.go:4", "16 N -> a.go:4")
	defClicks(t, "a.go", "package a\n\ntype M map[int]int\n\nfunc f() {\n\tN := 1\n\t_ = M{N: 2}\n}\n", "7 N -> a.go:6")
	defClicks(t, "a.go", "package a\n\ntype T[K any] struct {\n\t// N int\n\tin struct {\n\t\tN int\n\t}\n\tM, N K // n\n}\n\ntype O struct{ N int }\n\nfunc f() {\n\tN := 1\n\t_ = T[int]{N: 2}\n\t_ = []O{{N: 2}, {N: 3}}\n\t_ = http.Opt{N: 2}\n\t_ = []struct {\n\t\tN int\n\t}{\n\t\t{N: 2},\n\t}\n\tif N == 1 {\n\t\tuse(N)\n\t}\n}\n",
		"15 N -> a.go:8", "16 N -> a.go:11", "17 N -> none", "21 N -> none", "23 N -> a.go:14", "24 N -> a.go:14")
	defClicks(t, "a.go", "package a\n\nfunc f(N int) {\n\tif N > 0 {\n\t\tN := 1\n\t\t_ = http.Opt{N: 2}\n\t}\n}\n", "6 N -> none")
	// 3: := again in the same block only assigns
	gof("\terr := g()\n\tx, err := f()\n\t_ = err\n\tif x {\n\t\ty, err := f()\n\t\tuse(err)\n\t\tz, err := f()\n\t\tuse(err)\n\t}\n\tw, err := f()\n\tuse(err)\n",
		"4 err -> list", "5 err -> a.go:4", "5 x -> list", "6 err -> a.go:4", "8 err -> list", "9 err -> a.go:8", "10 err -> a.go:8", "10 z -> list", "11 err -> a.go:8", "13 err -> a.go:4", "14 err -> a.go:4")
	gof("\tvar err error\n\tx, err := f()\n\tif err := h(); err != nil {\n\t\tuse(err)\n\t}\n\tif y, err := h(); y {\n\t\tz, err := f()\n\t\tuse(err)\n\t}\n\tuse(err)\n",
		"5 err -> a.go:4", "6 err -> list", "7 err -> a.go:6", "9 err -> list", "10 err -> list", "11 err -> a.go:10", "13 err -> a.go:4")
	gof("\tswitch y {\n\tcase 1:\n\t\ta, err := f()\n\t\tuse(err)\n\tcase 2:\n\t\tb, err := f()\n\t\tuse(err)\n\t}\n\tif y {\n\t\terr := f()\n\t} else {\n\t\terr := f()\n\t\tuse(err)\n\t}\n",
		"6 err -> list", "7 err -> a.go:6", "9 err -> list", "10 err -> a.go:9", "15 err -> list", "16 err -> a.go:15")
}
