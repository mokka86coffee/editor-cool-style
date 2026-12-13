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
	decl bool   // the answer is "this is a declaration: show the usages"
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
		{name: "./M is not m.ts", files: map[string]string{"m.ts": "export function foo() {}\n", "main.ts": "import { foo as bar } from './M'\nbar()\n"}, at: "main.ts", word: "bar", line: 2, none: true},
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
		{name: "other language", files: map[string]string{"a.js": "function foo() {}\n", "main.py": "x = \"foo\"\n"}, at: "main.py", word: "foo", line: 1, decl: true},
	})
}

func TestDefD66Members(t *testing.T) {
	runDef(t, []defCase{
		{name: "obj.field", files: map[string]string{"a.js": "const obj = { field: 1 }\nobj.field\n"}, at: "a.js", word: "field", qual: "obj", line: 2, decl: true},
		{name: "this.x", files: map[string]string{"a.js": "class A {\n  m() { return this.x }\n}\n", "b.js": "function x() {}\n"}, at: "a.js", word: "x", qual: "this", line: 2, decl: true},
		{name: "parameter", files: map[string]string{"a.js": "function f(field) {\n  return field\n}\n", "b.js": "export function field() {}\n"}, at: "a.js", word: "field", line: 2, decl: true},
	})
}

func TestDefD73Unsaved(t *testing.T) {
	runDef(t, []defCase{
		{name: "disk line is not cut from the buffer", files: map[string]string{"a.js": "\n\nfunction foo() {}\n"}, at: "a.js", word: "foo", line: 1, src: "foo()\nconst a = 1\nconst b = 2\n", decl: true},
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
		{name: "A param of the outer function past a callback", files: map[string]string{"a.js": "function f(total) {\n  return run(total, (v) => {\n    return v\n  })\n}\n", "b.js": "function total() {}\n"}, at: "a.js", word: "total", line: 2, decl: true},
		{name: "B top-level function before a nested let", files: map[string]string{"lang.js": "function memberMark(line, i, e) {\n  let k = e, call = false;\n}\n", "net.js": "function call(op, args) {\n}\n", "main.js": "call('x')\n"}, at: "main.js", word: "call", line: 1, path: "net.js", ln: 1},
		{name: "1 monorepo package", files: map[string]string{"packages/ui/index.ts": "export function Button() {}\n", "app/main.ts": "import { Button } from '@org/ui'\nButton()\n"}, at: "app/main.ts", word: "Button", line: 2, path: "packages/ui/index.ts", ln: 1},
		{name: "1 alias of a bundler", files: map[string]string{"src/x.ts": "export function make() {}\n", "src/main.ts": "import { make } from '@/x'\nmake()\n"}, at: "src/main.ts", word: "make", line: 2, path: "src/x.ts", ln: 1},
		{name: "1 real package", files: map[string]string{"main.ts": "import { useState } from 'react'\nuseState()\n"}, at: "main.ts", word: "useState", line: 2, pkg: "react"},
		{name: "1 python src root", files: map[string]string{"src/pkg/mod.py": "def helper():\n    pass\n", "src/app/main.py": "from pkg.mod import helper\nhelper()\n", "a.py": "def helper():\n    pass\n"}, at: "src/app/main.py", word: "helper", line: 2, path: "src/pkg/mod.py", ln: 1},
		{name: "2 local in a sibling function", files: map[string]string{"x.ts": "export const X = () => 1\n", "m.ts": "import { X } from './x'\nfunction a() {\n  const X = 1\n}\nfunction b() {\n  X()\n}\n"}, at: "m.ts", word: "X", line: 6, path: "x.ts", ln: 1},
		{name: "2 local in the same function", files: map[string]string{"x.ts": "export const X = () => 1\n", "m.ts": "import { X } from './x'\nfunction b() {\n  const X = 1\n  X()\n}\n"}, at: "m.ts", word: "X", line: 4, path: "m.ts", ln: 3},
		{name: "3 unicode word end", files: map[string]string{"a.js": "const имяДлинное = 1\n", "b.js": "имя\n"}, at: "b.js", word: "имя", line: 1, decl: true},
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
