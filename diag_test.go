package main

import (
	"os"
	"os/exec"
	"path/filepath"
	"testing"
	"time"
)

// diagReady asks until the service answers other than "starting".
func diagReady(t *testing.T, s *server, root, rel, text, src string) map[string]any {
	t.Helper()
	end := time.Now().Add(60 * time.Second)
	for {
		res := s.diag(&request{Op: "diag", Path: rel, Text: text, Src: src}, root)
		if res["state"] != "starting" || time.Now().After(end) {
			return res
		}
		time.Sleep(100 * time.Millisecond)
	}
}

func diagItems(res map[string]any) []diagItem {
	items, _ := res["items"].([]diagItem)
	return items
}

// TestDiagTs: a type error of a saved file comes with its line and number;
// the fixed text gives none.
func TestDiagTs(t *testing.T) {
	s, _, root := tsProject(t)
	bad := "const ok = 1;\nconst n: number = 'text';\nexport { ok, n };\n"
	put(t, filepath.Join(root, "bad.ts"), bad)
	t0 := time.Now()
	res := diagReady(t, s, root, "bad.ts", bad, "ts")
	t.Logf("first answer after %v", time.Since(t0))
	items := diagItems(res)
	if res["state"] != "ready" || len(items) != 1 || items[0].Line != 2 || items[0].Col != 7 || items[0].Code != "TS2322" || items[0].Sev != "error" {
		t.Fatalf("bad: %#v", res)
	}
	t0 = time.Now()
	fixed := "const ok = 1;\nconst n: number = 2;\nexport { ok, n };\n"
	res = diagReady(t, s, root, "bad.ts", fixed, "ts")
	t.Logf("ready service: %v", time.Since(t0))
	if res["state"] != "ready" || len(diagItems(res)) != 0 {
		t.Fatalf("fixed: %#v", res)
	}
	if res := diagReady(t, s, root, "broken.ts", "const = ;\n", "ts"); len(diagItems(res)) == 0 {
		t.Errorf("syntax: %#v", res)
	}
}

const eslintStub = `console.log('a plugin that prints');   // the host must keep this off its answers
class ESLint {
  constructor(o) { this.cwd = o.cwd; this.fix = !!o.fix; }
  async isPathIgnored(f) { return f.endsWith('ignored.js'); }
  async lintText(text, o) {
    const messages = [];
    text.split('\n').forEach((l, i) => { const c = l.indexOf('console.log'); if (c >= 0) messages.push({ line: i + 1, column: c + 1, endLine: i + 1, endColumn: c + 12, severity: 1, message: 'Unexpected console statement.', ruleId: 'no-console' }); });
    if (text.includes('BOOM')) throw new Error('boom');
    if (this.fix) return [{ filePath: o.filePath, messages, output: text.includes("var ") ? text.replace(/var /g, "let ") : undefined }];
    return [{ filePath: o.filePath, messages }];
  }
}
module.exports = { ESLint };
`

func lintProject(t *testing.T) (*server, string) {
	t.Helper()
	if _, err := exec.LookPath("node"); err != nil {
		t.Skip("no node")
	}
	s, _, root := saveEnv(t)
	put(t, filepath.Join(root, "package.json"), `{"name":"x"}`)
	if err := os.MkdirAll(filepath.Join(root, "node_modules", "eslint"), 0o755); err != nil {
		t.Fatal(err)
	}
	put(t, filepath.Join(root, "node_modules", "eslint", "package.json"), `{"name":"eslint","main":"index.js"}`)
	put(t, filepath.Join(root, "node_modules", "eslint", "index.js"), eslintStub)
	t.Cleanup(lintStopAll)
	return s, root
}

func lintWaitReady(t *testing.T, root string) int {
	t.Helper()
	end := time.Now().Add(20 * time.Second)
	for time.Now().Before(end) {
		if pid, ok := lintPid(root); ok {
			return pid
		}
		time.Sleep(20 * time.Millisecond)
	}
	t.Fatal("the host is not ready")
	return 0
}

// TestDiagLint: the host starts with the project and makes its ESLint before
// any request; answers in its protocol; comes back after a kill; is gone
// after a change of root and after a stop.
func TestDiagLint(t *testing.T) {
	s, root := lintProject(t)
	t0 := time.Now()
	servicesOpen(root)
	pid := lintWaitReady(t, root)
	t.Logf("warm in %v", time.Since(t0))
	text := "let x = 1;\n  console.log(x);\n"
	t0 = time.Now()
	res := s.diag(&request{Op: "diag", Path: "a.js", Text: text, Src: "lint"}, root)
	t.Logf("answer in %v", time.Since(t0))
	items := diagItems(res)
	if res["state"] != "ready" || len(items) != 1 || items[0] != (diagItem{2, 3, 2, 14, "warn", "Unexpected console statement.", "no-console"}) {
		t.Fatalf("lint: %#v", res)
	}
	if res := s.diag(&request{Op: "diag", Path: "ignored.js", Text: text, Src: "lint"}, root); res["state"] != "ready" || len(diagItems(res)) != 0 {
		t.Errorf("ignored: %#v", res)
	}
	if res := s.diag(&request{Op: "diag", Path: "b.js", Text: "BOOM", Src: "lint"}, root); res["state"] != "ready" || res["err"] != "boom" {
		t.Errorf("a failing lint: %#v", res)
	}
	servicesOpen(root) // again: the same process
	time.Sleep(200 * time.Millisecond)
	if p, _ := lintPid(root); p != pid {
		t.Errorf("again: pid %d, was %d", p, pid)
	}
	// killed: the next request starts it again
	gap := lintRestartGap
	lintRestartGap = 0
	defer func() { lintRestartGap = gap }()
	p, _ := os.FindProcess(pid)
	_ = p.Kill()
	end := time.Now().Add(5 * time.Second)
	for alive(pid) && time.Now().Before(end) {
		time.Sleep(20 * time.Millisecond)
	}
	time.Sleep(100 * time.Millisecond)
	if res := diagReady(t, s, root, "a.js", text, "lint"); len(diagItems(res)) != 1 {
		t.Fatalf("after a kill: %#v", res)
	}
	pid2, _ := lintPid(root)
	if pid2 == 0 || pid2 == pid {
		t.Fatalf("after a kill: pid %d, was %d", pid2, pid)
	}
	// another root: the host goes
	other, _ := filepath.EvalSymlinks(t.TempDir())
	servicesOpen(other)
	end = time.Now().Add(5 * time.Second)
	for alive(pid2) && time.Now().Before(end) {
		time.Sleep(20 * time.Millisecond)
	}
	if alive(pid2) {
		t.Errorf("change of root: host %d still there", pid2)
	}
	// back, then the server stops: so does the host
	servicesOpen(root)
	pid3 := lintWaitReady(t, root)
	termKillAll()
	end = time.Now().Add(5 * time.Second)
	for alive(pid3) && time.Now().Before(end) {
		time.Sleep(20 * time.Millisecond)
	}
	if alive(pid3) {
		t.Errorf("stop: host %d still there", pid3)
	}
}

// TestDiagLintNone: no ESLint in the project: "none", nothing started.
func TestDiagLintNone(t *testing.T) {
	s, _, root := saveEnv(t)
	put(t, filepath.Join(root, "a.js"), "console.log(1)\n")
	servicesOpen(root)
	time.Sleep(200 * time.Millisecond)
	if res := s.diag(&request{Op: "diag", Path: "a.js", Text: "console.log(1)\n", Src: "lint"}, root); res["state"] != "none" || len(diagItems(res)) != 0 {
		t.Errorf("%#v", res)
	}
	if res := s.diag(&request{Op: "diag", Path: "a.ts", Text: "const a: number = 'x'\n", Src: "ts"}, root); res["state"] != "none" {
		t.Errorf("ts: %#v", res)
	}
	lintMu.Lock()
	n := len(lintAll)
	lintMu.Unlock()
	if n != 0 {
		t.Errorf("%d hosts", n)
	}
}

// TestDiagLintReal: the real ESLint of BEACON_TEST_ESLINT (a node_modules/eslint folder).
func TestDiagLintReal(t *testing.T) {
	real := os.Getenv("BEACON_TEST_ESLINT")
	if real == "" {
		t.Skip("BEACON_TEST_ESLINT not set")
	}
	s, root := lintProject(t)
	nm := filepath.Join(root, "node_modules")
	if err := os.RemoveAll(filepath.Join(nm, "eslint")); err != nil {
		t.Fatal(err)
	}
	if err := os.Symlink(filepath.Dir(real), filepath.Join(root, "nm")); err != nil {
		t.Fatal(err)
	}
	if err := os.Remove(nm); err != nil {
		t.Fatal(err)
	}
	if err := os.Rename(filepath.Join(root, "nm"), nm); err != nil { // the whole node_modules: ESLint's own dependencies come with it
		t.Fatal(err)
	}
	put(t, filepath.Join(root, "eslint.config.js"), "module.exports = [{ rules: { 'no-console': 'warn' } }];\n")
	put(t, filepath.Join(root, ".eslintrc.json"), `{"root":true,"parserOptions":{"ecmaVersion":2022},"rules":{"no-console":"warn"}}`)
	res := diagReady(t, s, root, "a.js", "let x = 1;\nconsole.log(x);\n", "lint")
	items := diagItems(res)
	if len(items) != 1 || items[0].Line != 2 || items[0].Code != "no-console" || items[0].Sev != "warn" {
		t.Fatalf("%#v", res)
	}
}

// TestDiagSaved: asked by the mtime of the save, without the text, diag looks
// at the file on the disk (its CRLF read as LF, an empty one as empty) and
// says which file that was; a file changed since is "stale" and not looked at.
func TestDiagSaved(t *testing.T) {
	s, root := lintProject(t)
	servicesOpen(root)
	lintWaitReady(t, root)
	p := filepath.Join(root, "a.js")
	ask := func(mtime int64) map[string]any {
		return s.diag(&request{Op: "diag", Path: "a.js", Src: "lint", Mtime: mtime}, root)
	}
	write := func(text string) int64 {
		put(t, p, text)
		st, err := os.Stat(p)
		if err != nil {
			t.Fatal(err)
		}
		return mtimeMs(st)
	}
	m := write("let x = 1;\r\n  console.log(x);\r\n")
	res := ask(m)
	if items := diagItems(res); res["state"] != "ready" || res["mtime"] != m || len(items) != 1 || items[0].Line != 2 || items[0].Col != 3 {
		t.Fatalf("saved: %#v", res)
	}
	if res := ask(m - 1); res["state"] != "stale" || res["mtime"] != nil || len(diagItems(res)) != 0 {
		t.Errorf("changed since: %#v", res)
	}
	if text, ok := savedText(p, m); !ok || text != "let x = 1;\n  console.log(x);\n" {
		t.Errorf("the text: %q %v", text, ok)
	}
	if res := ask(write("")); res["state"] != "ready" || len(diagItems(res)) != 0 {
		t.Errorf("an empty file: %#v", res)
	}
	if err := os.Remove(p); err != nil {
		t.Fatal(err)
	}
	if res := ask(m); res["state"] != "stale" {
		t.Errorf("a removed file: %#v", res)
	}
	// the text of the page still wins when it is sent
	if res := s.diag(&request{Op: "diag", Path: "a.js", Text: "console.log(1)\n", Src: "lint"}, root); len(diagItems(res)) != 1 || res["mtime"] != nil {
		t.Errorf("by the text: %#v", res)
	}
}
