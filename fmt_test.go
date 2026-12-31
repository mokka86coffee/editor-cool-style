package main

import (
	"fmt"
	"os"
	"os/exec"
	"path/filepath"
	"strings"
	"sync"
	"testing"
	"time"
)

// fakePrettier puts node_modules/.bin/prettier into dir: a shell script that
// writes its arguments to args.txt next to it and then runs body.
func fakePrettier(t *testing.T, dir, body string) {
	t.Helper()
	bin := filepath.Join(dir, "node_modules", ".bin")
	if err := os.MkdirAll(bin, 0o755); err != nil {
		t.Fatal(err)
	}
	sh := "#!/bin/sh\nprintf '%s\\n' \"$@\" > \"$(dirname \"$0\")/args.txt\"\n" + body + "\n"
	if err := os.WriteFile(filepath.Join(bin, "prettier"), []byte(sh), 0o755); err != nil {
		t.Fatal(err)
	}
}

// collapse: the fake prettier's formatting, double spaces made single.
const collapse = `sed 's/  */ /g'`

func TestFmtGo(t *testing.T) {
	if _, err := exec.LookPath("gofmt"); err != nil {
		t.Skip("no gofmt")
	}
	s, c, root := saveEnv(t)
	res := s.fmtText(c, &request{Path: "m.go", Text: "package main\nfunc  main( ) {\nx:=1\n_=x}\n"}, root)
	if res["ok"] != true || res["text"] != "package main\n\nfunc main() {\n\tx := 1\n\t_ = x\n}\n" {
		t.Errorf("formatted: %#v", res)
	}
	if res := s.fmtText(c, &request{Path: "m.go", Text: "package main\n"}, root); res["same"] != true {
		t.Errorf("already formatted: %#v", res)
	}
	res = s.fmtText(c, &request{Path: "m.go", Text: "package main\nfunc main( {\n"}, root)
	if res["ok"] != false || !strings.Contains(res["err"].(string), "expected") {
		t.Errorf("syntax error: %#v", res)
	}
	// a name that looks like an option is still a file: gofmt reads the text on stdin
	if res := s.fmtText(c, &request{Path: "-x.go", Text: "package  main\n"}, root); res["text"] != "package main\n" {
		t.Errorf("-x.go: %#v", res)
	}
	if res := s.fmtText(c, &request{Path: "a.txt", Text: "a  b\n"}, root); res["same"] != true {
		t.Errorf("no formatter: %#v", res)
	}
	if res := s.fmtText(c, &request{Path: "../out.go", Text: "package main\n"}, root); res["ok"] != false {
		t.Errorf("outside the root: %#v", res)
	}
	s.label = "far" // a server on another machine (beacon ssh) formats nothing
	if res := s.fmtText(c, &request{Path: "m.go", Text: "package  main\n"}, root); res["same"] != true {
		t.Errorf("ssh: %#v", res)
	}
}

func TestFmtPrettierFound(t *testing.T) {
	unixOnly(t)
	s, c, root := saveEnv(t)
	writeTo(t, filepath.Join(root, ".prettierrc"), "{}\n")
	fakePrettier(t, root, collapse)
	if err := os.MkdirAll(filepath.Join(root, "src", "deep"), 0o755); err != nil {
		t.Fatal(err)
	}
	for _, rel := range []string{"a.js", "src/deep/b.ts", "--version.js"} {
		res := s.fmtText(c, &request{Path: rel, Text: "let  a =  1\n"}, root)
		if res["text"] != "let a = 1\n" {
			t.Errorf("%s: %#v", rel, res)
		}
		args := read(t, filepath.Join(root, "node_modules", ".bin", "args.txt"))
		if args != "--stdin-filepath="+filepath.Join(root, filepath.FromSlash(rel))+"\n" {
			t.Errorf("%s: arguments %q", rel, args)
		}
	}
	// a nested project with its own prettier: the nearest one
	sub := filepath.Join(root, "pkg")
	fakePrettier(t, sub, `sed 's/a/A/g'`)
	if res := s.fmtText(c, &request{Path: "pkg/x.js", Text: "a\n"}, root); res["text"] != "A\n" {
		t.Errorf("nested: %#v", res)
	}
	// prettier above the opened folder is not the project's
	outer := t.TempDir()
	outer, _ = filepath.EvalSymlinks(outer)
	fakePrettier(t, outer, collapse)
	inner := filepath.Join(outer, "proj")
	writeTo(t, filepath.Join(inner, ".prettierrc"), "{}\n")
	if res := s.fmtText(c, &request{Path: "a.js", Text: "a  b\n"}, inner); res["same"] != true {
		t.Errorf("prettier outside the root used: %#v", res)
	}
}

func TestFmtPrettierErrors(t *testing.T) {
	unixOnly(t)
	s, c, root := saveEnv(t)
	writeTo(t, filepath.Join(root, ".prettierrc"), "{}\n")
	fakePrettier(t, root, "echo \"[error] a.js: SyntaxError: Unexpected token (1:5)\" >&2\nexit 2")
	res := s.fmtText(c, &request{Path: "a.js", Text: "let (\n"}, root)
	if res["ok"] != false || !strings.Contains(res["err"].(string), "SyntaxError") {
		t.Errorf("error: %#v", res)
	}
	fakePrettier(t, root, "echo \"[error] No parser could be inferred for file \\\"x\\\".\" >&2\nexit 2")
	if res := s.fmtText(c, &request{Path: "a.md", Text: "x\n"}, root); res["same"] != true {
		t.Errorf("no parser: %#v", res)
	}
	// the word "ignored" in a syntax error is still an error
	fakePrettier(t, root, "echo \"SyntaxError: x is ignored here (1:1)\" >&2\nexit 2")
	if res := s.fmtText(c, &request{Path: "a.js", Text: "x\n"}, root); res["ok"] != false || !strings.Contains(fmt.Sprint(res["err"]), "ignored here") {
		t.Errorf("ignored in an error: %#v", res)
	}
	// output past the cap: refused, the formatter stopped
	fakePrettier(t, root, "yes xxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxx")
	if res := s.fmtText(c, &request{Path: "a.js", Text: "a\n"}, root); res["err"] != "formatter output too large" {
		t.Errorf("cap: %#v", res)
	}
}

// an empty answer with exit 0 is an error, never the file's new text; a text of
// blanks only may be made empty.
func TestFmtEmptyAnswer(t *testing.T) {
	unixOnly(t)
	s, c, root := saveEnv(t)
	writeTo(t, filepath.Join(root, ".prettierrc"), "{}\n")
	for _, body := range []string{"exit 0", "printf '\\n  \\n'"} {
		fakePrettier(t, root, body)
		if res := s.fmtText(c, &request{Path: "a.js", Text: "let a\n"}, root); res["ok"] != false || res["err"] != "formatter returned nothing" {
			t.Errorf("%s: %#v", body, res)
		}
	}
	fakePrettier(t, root, "exit 0")
	if res := s.fmtText(c, &request{Path: "a.js", Text: "  \n\n"}, root); res["ok"] != true || res["text"] != "" {
		t.Errorf("blanks only: %#v", res)
	}
}

// prettier with endOfLine: crlf answers \r\n for the page's \n: no change.
func TestFmtCRLF(t *testing.T) {
	unixOnly(t)
	s, c, root := saveEnv(t)
	writeTo(t, filepath.Join(root, ".prettierrc"), "{}\n")
	fakePrettier(t, root, `sed 's/$/\r/'`)
	if res := s.fmtText(c, &request{Path: "a.js", Text: "a\nb\n"}, root); res["same"] != true {
		t.Errorf("crlf: %#v", res)
	}
	fakePrettier(t, root, `sed 's/  */ /g; s/$/\r/'`)
	if res := s.fmtText(c, &request{Path: "a.js", Text: "a  b\n"}, root); res["text"] != "a b\n" {
		t.Errorf("crlf changed: %#v", res)
	}
}

func TestFmtBatchUnsafe(t *testing.T) {
	for p, want := range map[string]bool{
		`C:\p\a.js`: false, `C:\my project\a-b_c.(1).js`: false, "/home/u/a.js": false,
		`C:\a&b\x.js`: true, `C:\a|b.js`: true, `C:\a<b.js`: true, `C:\a>b.js`: true,
		`C:\a^b.js`: true, `C:\%PATH%\a.js`: true, `C:\a"b.js`: true, `C:\hi!\a.js`: true,
	} {
		if got := batchUnsafe(p); got != want {
			t.Errorf("batchUnsafe(%q) = %v, want %v", p, got, want)
		}
	}
}

func TestFmtTimeoutAndCancel(t *testing.T) {
	unixOnly(t)
	s, c, root := saveEnv(t)
	writeTo(t, filepath.Join(root, ".prettierrc"), "{}\n")
	fakePrettier(t, root, "cat >/dev/null\nsleep 3071 &\nwait")
	old := fmtWait
	fmtWait = time.Second
	t.Cleanup(func() { fmtWait = old })
	t0 := time.Now()
	res := s.fmtText(c, &request{Path: "a.js", Text: "a\n"}, root)
	if res["err"] != "formatter timed out" || time.Since(t0) > 4*time.Second {
		t.Errorf("timeout: %#v after %v", res, time.Since(t0))
	}
	if !gone("sleep 3071") {
		t.Error("the formatter's child outlived the time limit")
	}

	// a newer fmt stops the older one
	fmtWait = 20 * time.Second
	var wg sync.WaitGroup
	var first map[string]any
	wg.Add(1)
	go func() { defer wg.Done(); first = s.fmtText(c, &request{Path: "a.js", Text: "a\n"}, root) }()
	time.Sleep(300 * time.Millisecond)
	fakePrettier(t, root, collapse)
	second := s.fmtText(c, &request{Path: "a.js", Text: "a  b\n"}, root)
	wg.Wait()
	if first["err"] != "cancelled" || second["text"] != "a b\n" {
		t.Errorf("older %#v, newer %#v", first, second)
	}
	if !gone("sleep 3071") {
		t.Error("the stopped formatter's child is still there")
	}
}

// fakePrettierMarked is fakePrettier that also leaves ran.txt next to itself, so
// a test can tell whether it was started at all.
func fakePrettierMarked(t *testing.T, dir string) string {
	t.Helper()
	fakePrettier(t, dir, "touch \"$(dirname \"$0\")/ran.txt\"\n"+collapse)
	return filepath.Join(dir, "node_modules", ".bin", "ran.txt")
}

func writeTo(t *testing.T, p, s string) {
	t.Helper()
	if err := os.MkdirAll(filepath.Dir(p), 0o755); err != nil {
		t.Fatal(err)
	}
	if err := os.WriteFile(p, []byte(s), 0o644); err != nil {
		t.Fatal(err)
	}
}

// prettier in node_modules without a prettier configuration is somebody's
// dependency, not the project's formatter: the text stays as typed and
// prettier is not started.
func TestFmtPrettierNeedsConfig(t *testing.T) {
	unixOnly(t)
	s, c, root := saveEnv(t)
	ran := fakePrettierMarked(t, root)
	try := func(name, rel string, want bool) {
		t.Helper()
		os.Remove(ran)
		res := s.fmtText(c, &request{Path: rel, Text: "a  b\n"}, root)
		_, err := os.Stat(ran)
		if got := res["text"] == "a b\n"; got != want || (err == nil) != want {
			t.Errorf("%s: formatted %v, started %v, want %v: %#v", name, got, err == nil, want, res)
		}
	}
	try("no configuration", "a.js", false)
	writeTo(t, filepath.Join(root, ".editorconfig"), "root = true\n")
	try(".editorconfig only", "a.js", false)
	writeTo(t, filepath.Join(root, "package.json"), `{"name": "x", "devDependencies": {"prettier": "3"}}`)
	try("package.json without the prettier key", "a.js", false)
	writeTo(t, filepath.Join(root, "package.json"), `{"name": "x", "prettier": `)
	try("invalid package.json", "a.js", false)
	writeTo(t, filepath.Join(root, "package.json"), `{"name": "x", "prettier": null}`)
	try("package.json with prettier: null", "a.js", false)
	writeTo(t, filepath.Join(root, "package.json"), `{"name": "x", "prettier": false}`)
	try("package.json with prettier: false", "a.js", false)
	writeTo(t, filepath.Join(root, "package.json"), `{"name": "x", "prettier": "@company/prettier-config"}`)
	try("package.json with a shared config name", "a.js", true)
	writeTo(t, filepath.Join(root, "package.json"), `{"name": "x", "prettier": {"semi": false}}`)
	try("package.json with the prettier key", "a.js", true)
	os.Remove(filepath.Join(root, "package.json"))

	writeTo(t, filepath.Join(root, "src", "deep", ".prettierrc"), "{}\n")
	try("configuration in the file's folder", "src/deep/b.ts", true)
	try("configuration only below the file", "src/c.ts", false)
	for _, name := range []string{".prettierrc", ".prettierrc.json", ".prettierrc.json5", ".prettierrc.yaml", ".prettierrc.yml",
		".prettierrc.toml", ".prettierrc.js", ".prettierrc.cjs", ".prettierrc.mjs", ".prettierrc.ts",
		"prettier.config.js", "prettier.config.cjs", "prettier.config.mjs", "prettier.config.ts"} {
		writeTo(t, filepath.Join(root, name), "\n")
		try(name+" in the root, the file nested", "src/c.ts", true)
		os.Remove(filepath.Join(root, name))
	}

	// a configuration above the opened folder is not the project's
	outer := t.TempDir()
	outer, _ = filepath.EvalSymlinks(outer)
	writeTo(t, filepath.Join(outer, ".prettierrc"), "{}\n")
	inner := filepath.Join(outer, "proj")
	ranIn := fakePrettierMarked(t, inner)
	if res := s.fmtText(c, &request{Path: "a.js", Text: "a  b\n"}, inner); res["same"] != true {
		t.Errorf("configuration above the root used: %#v", res)
	}
	if _, err := os.Stat(ranIn); err == nil {
		t.Errorf("configuration above the root: prettier started")
	}
}
