package main

import (
	"bufio"
	"encoding/json"
	"os"
	"os/exec"
	"path/filepath"
	"strconv"
	"strings"
	"syscall"
	"testing"
	"testing/iotest"
	"time"
	"unicode/utf16"
)

func TestTsFrames(t *testing.T) {
	two := "Content-Length: 8\r\n\r\n{\"a\":1}\n\r\nContent-Length: 12\r\n\r\n{\"b\":\"жж\"}\n"
	for name, br := range map[string]*bufio.Reader{
		"glued": bufio.NewReader(strings.NewReader(two)),
		"split": bufio.NewReader(iotest.OneByteReader(strings.NewReader(two))),
	} {
		var got []string
		for {
			b, err := tsReadFrame(br)
			if err != nil {
				break
			}
			got = append(got, strings.TrimSpace(string(b)))
		}
		if len(got) != 2 || got[0] != `{"a":1}` || got[1] != `{"b":"жж"}` {
			t.Errorf("%s: %q", name, got)
		}
	}
}

func TestTsEnd(t *testing.T) {
	for text, want := range map[string][2]int{"": {1, 1}, "ab": {1, 3}, "a\n": {2, 1}, "a\r\nbc": {2, 3}, "x\ry😀": {2, 4}} {
		if l, o := tsEnd(text); l != want[0] || o != want[1] {
			t.Errorf("%q: %d:%d, want %v", text, l, o, want)
		}
	}
}

// tsProject makes a project with the real typescript linked in; it skips the
// test when typescript or node is missing.
func tsProject(t *testing.T) (*server, *conn, string) {
	t.Helper()
	ts := os.Getenv("BEACON_TEST_TS")
	if ts == "" {
		ts = "/Users/evgenijminko/sandbox/saga-playground/node_modules/typescript"
	}
	if _, err := os.Stat(filepath.Join(ts, "lib", "tsserver.js")); err != nil {
		t.Skip("no typescript at " + ts)
	}
	if _, err := exec.LookPath("node"); err != nil {
		t.Skip("no node")
	}
	s, c, root := saveEnv(t)
	if err := os.MkdirAll(filepath.Join(root, "node_modules"), 0o755); err != nil {
		t.Fatal(err)
	}
	if err := os.Symlink(ts, filepath.Join(root, "node_modules", "typescript")); err != nil {
		t.Fatal(err)
	}
	put(t, filepath.Join(root, "tsconfig.json"), `{"compilerOptions":{"strict":true,"module":"esnext","moduleResolution":"bundler","target":"es2020","jsx":"preserve","noEmit":true}}`)
	put(t, filepath.Join(root, "hooks.ts"), "export function useForceUpdate() { const updater = 1; const forceUpdate = () => {}; return { updater, forceUpdate }; }\n")
	put(t, filepath.Join(root, "view.tsx"), "import {useForceUpdate} from './hooks'; const {updater, } = useForceUpdate();\n")
	t.Cleanup(tsStopAll)
	return s, c, root
}

// caret takes "|" out of text and gives its line and column (1-based, UTF-16).
func caret(text string) (string, int, int) {
	i := strings.Index(text, "|")
	before := text[:i]
	line := strings.Count(before, "\n") + 1
	last := before[strings.LastIndex(before, "\n")+1:]
	return text[:i] + text[i+1:], line, len(utf16.Encode([]rune(last))) + 1
}

func tsAsk(t *testing.T, s *server, root, rel, text, prefix string) map[string]any {
	t.Helper()
	text, line, col := caret(text)
	return s.complete(&request{Op: "complete", Path: rel, Text: text, Line: line, Col: col, Prefix: prefix}, root)
}

// tsReady asks until the service has loaded the project.
func tsReady(t *testing.T, s *server, root, rel, text, prefix string) map[string]any {
	t.Helper()
	end := time.Now().Add(60 * time.Second)
	for {
		res := tsAsk(t, s, root, rel, text, prefix)
		if res["state"] == "ready" || time.Now().After(end) {
			return res
		}
		time.Sleep(100 * time.Millisecond)
	}
}

func tsNames(res map[string]any) []string {
	var out []string
	items, _ := res["items"].([]tsItem)
	for _, it := range items {
		out = append(out, it.Name)
	}
	return out
}

func has(list []string, name string) bool {
	for _, n := range list {
		if n == name {
			return true
		}
	}
	return false
}

// TestNameRank: the same table goes through cmpRank in cmp_page.py.
func TestNameRank(t *testing.T) {
	for _, c := range []struct {
		name, pre string
		want      int
	}{{"SomeType", "t", 1}, {"getter", "t", 2}, {"getTargetType", "t", 1}, {"HTMLElement", "el", 1}, {"MAX_SIZE", "si", 1},
		{"#secret", "se", 1}, {"type2", "ty", 0}, {"subTotal", "tot", 1}, {"abc", "z", -1}, {"abc", "", 0}} {
		if got := nameRank(c.name, c.pre); got != c.want {
			t.Errorf("nameRank(%q, %q) = %d, want %d", c.name, c.pre, got, c.want)
		}
	}
}

func TestTsComplete(t *testing.T) {
	s, _, root := tsProject(t)
	if err := os.MkdirAll(filepath.Join(root, "sub"), 0o755); err != nil {
		t.Fatal(err)
	}
	put(t, filepath.Join(root, "sub", "deep-one.ts"), "export const deep = 1;\n")
	view := "import {useForceUpdate} from './hooks'; const {updater, |} = useForceUpdate();\n"
	t0 := time.Now()
	if res := tsAsk(t, s, root, "view.tsx", view, ""); res["state"] != "starting" {
		t.Fatalf("first answer: %#v", res)
	}
	t.Logf("first answer in %v", time.Since(t0))
	res := tsReady(t, s, root, "view.tsx", view, "")
	t.Logf("ready after %v", time.Since(t0))
	// (а) destructuring, empty prefix
	if names := tsNames(res); res["state"] != "ready" || !has(names, "forceUpdate") || has(names, "Array") {
		t.Fatalf("(а) %#v", res)
	}
	t1 := time.Now()
	tsAsk(t, s, root, "view.tsx", view, "")
	t.Logf("repeat answer in %v", time.Since(t1))

	// (б) after a dot, with a wide character before it on the line; CRLF text
	obj := "const obj = { alpha: 1, beta: 'x' };\r\nconst s = '😀'; obj.|\r\n"
	res = tsAsk(t, s, root, "view.tsx", obj, "")
	if names := tsNames(res); !has(names, "alpha") || !has(names, "beta") || has(names, "useForceUpdate") {
		t.Errorf("(б) %#v", res)
	}
	res = tsAsk(t, s, root, "view.tsx", strings.Replace(obj, "obj.|", "obj.al|", 1), "al")
	if names := tsNames(res); len(names) != 1 || names[0] != "alpha" {
		t.Errorf("(б) prefix: %#v", res)
	}
	// (и) by the middle too: names that start so, then a word inside, then any place
	res = tsAsk(t, s, root, "view.tsx", "const obj = { maxSize: 1, resize: 2, size: 3, other: 4 }; obj.si|\n", "si")
	if names := tsNames(res); strings.Join(names, " ") != "size maxSize resize" {
		t.Errorf("(и) %v", names)
	}
	// (к) more than 50 names: the cut takes the middles, not a name that starts so
	var many strings.Builder
	for i := 0; i < 60; i++ {
		many.WriteString("aQu" + strconv.Itoa(i) + ": 1, ")
	}
	res = tsAsk(t, s, root, "view.tsx", "const obj = { "+many.String()+"zed: 1, quz: 2 }; obj.qu|\n", "qu")
	if names := tsNames(res); len(names) != 50 || names[0] != "quz" {
		t.Errorf("(к) %d %v", len(names), names)
	}
	// the text replaced again after that one: the end of a CRLF text was right
	res = tsAsk(t, s, root, "view.tsx", view, "")
	if !has(tsNames(res), "forceUpdate") {
		t.Errorf("(б) back: %#v", res)
	}
	res = tsAsk(t, s, root, "view.tsx", "const v = 1;\r\nob|", "ob") // nothing of the old texts is left
	if has(tsNames(res), "obj") {
		t.Errorf("(б) old text left: %#v", res)
	}

	// (г) the text of the request, not the disk
	put(t, filepath.Join(root, "other.ts"), "export const x = 1;\n")
	res = tsReady(t, s, root, "other.ts", "export const x = 1;\nconst o = { gamma: 2 }; o.|\n", "")
	if !has(tsNames(res), "gamma") {
		t.Errorf("(г) %#v", res)
	}

	// (з) the path of an import: files and folders, also with nothing typed after the slash
	for _, c := range []struct{ text, pre, want, not string }{
		{"import { x } from './|';\n", "", "sub other", "view"},
		{"import { x } from './sub/|';\n", "", "deep-one", "other"},
		{"import { x } from './su|';\n", "su", "sub", "other"},
		{"const a = './|';\n", "", "", "sub"},
		{"import { x } from './ub|';\n", "ub", "", "sub"},
	} {
		names := tsNames(tsAsk(t, s, root, "view.tsx", c.text, c.pre))
		for _, w := range strings.Fields(c.want) {
			if !has(names, w) {
				t.Errorf("(з) %q: no %s in %v", c.text, w, names)
			}
		}
		if has(names, c.not) {
			t.Errorf("(з) %q: %s in %v", c.text, c.not, names)
		}
	}

	// (в) a name from another file, with its import
	text, line, col := caret("export const x = 1;\nuseF|\n")
	res = s.complete(&request{Path: "other.ts", Text: text, Line: line, Col: col, Prefix: "useF"}, root)
	items, _ := res["items"].([]tsItem)
	var it *tsItem
	for i := range items {
		if items[i].Name == "useForceUpdate" {
			it = &items[i]
		}
	}
	if it == nil || !it.HasAction {
		t.Fatalf("(в) %#v", res)
	}
	ap := s.completeApply(&request{Path: "other.ts", Line: line, Col: col, Name: it.Name, Source: it.Source, Data: it.Data}, root)
	edits, _ := ap["edits"].([]tsEdit)
	if len(edits) != 1 || !strings.Contains(edits[0].Text, "import { useForceUpdate } from \"./hooks\"") || edits[0].Line != 1 {
		t.Errorf("(в) apply: %#v", ap)
	}
}

// TestTsCompleteFailed: a request the service failed is "busy", asked again by
// the page; its "No content available." is a ready answer with no names.
func TestTsCompleteFailed(t *testing.T) {
	if _, err := exec.LookPath("node"); err != nil {
		t.Skip("no node")
	}
	s, _, root := saveEnv(t)
	lib := filepath.Join(root, "node_modules", "typescript", "lib")
	writeTo(t, filepath.Join(root, "node_modules", "typescript", "package.json"), `{"version":"5.9.0"}`)
	writeTo(t, filepath.Join(lib, "tsserver.js"), `const fail = { 2: 'Error processing request. Debug Failure.', 3: 'No content available.' };
require('readline').createInterface({ input: process.stdin }).on('line', l => {
  const m = JSON.parse(l), no = m.command === 'completionInfo' && fail[m.arguments.line];
  const b = JSON.stringify({ seq: 0, type: 'response', request_seq: m.seq, success: !no, message: no || undefined, body: no ? undefined : { isMemberCompletion: true, entries: [{ name: 'field', kind: 'property', sortText: '11' }] } });
  process.stdout.write('Content-Length: ' + (b.length + 1) + '\r\n\r\n' + b + '\n');
});
`)
	put(t, filepath.Join(root, "a.ts"), "a.\n")
	t.Cleanup(tsStopAll)
	tsReady(t, s, root, "a.ts", "a.|\n", "")
	for _, q := range []struct {
		text, state string
		n           int
	}{{"a.|\n", "ready", 1}, {"\na.|\n", "busy", 0}, {"\n\na.|\n", "ready", 0}, {"a.|\n", "ready", 1}} {
		if res := tsAsk(t, s, root, "a.ts", q.text, ""); res["state"] != q.state || len(tsNames(res)) != q.n || res["items"] == nil {
			t.Errorf("%q: %#v, want %s and %d names", q.text, res, q.state, q.n)
		}
	}
}

func TestTsNone(t *testing.T) {
	s, _, root := saveEnv(t)
	put(t, filepath.Join(root, "a.ts"), "")
	if res := tsAsk(t, s, root, "a.ts", "const a = 1; a.|", ""); res["state"] != "none" {
		t.Errorf("(д) %#v", res)
	}
}

func alive(pid int) bool {
	p, err := os.FindProcess(pid)
	return err == nil && p.Signal(syscall.Signal(0)) == nil
}

func TestTsLife(t *testing.T) {
	s, _, root := tsProject(t)
	view := "import {useForceUpdate} from './hooks'; const {updater, |} = useForceUpdate();\n"
	tsReady(t, s, root, "view.tsx", view, "")
	pid := tsPid(root)
	if pid == 0 || !alive(pid) {
		t.Fatal("no service process")
	}
	// (е) killed: the next request starts it again
	gap := tsRestartGap
	tsRestartGap = 0
	defer func() { tsRestartGap = gap }()
	p, _ := os.FindProcess(pid)
	_ = p.Kill()
	end := time.Now().Add(5 * time.Second)
	for tsPid(root) == pid && time.Now().Before(end) {
		time.Sleep(50 * time.Millisecond)
	}
	if res := tsReady(t, s, root, "view.tsx", view, ""); !has(tsNames(res), "forceUpdate") {
		t.Fatalf("(е) %#v", res)
	}
	pid2 := tsPid(root)
	if pid2 == 0 || pid2 == pid {
		t.Fatalf("(е) pid %d after %d", pid2, pid)
	}
	// (ж) the server stops: so does the service (shutdown kills every group)
	termKillAll()
	end = time.Now().Add(5 * time.Second)
	for alive(pid2) && time.Now().Before(end) {
		time.Sleep(50 * time.Millisecond)
	}
	if alive(pid2) {
		t.Errorf("(ж) service %d still there", pid2)
	}
}

func tsIsReady(root string) bool {
	tsMu.Lock()
	defer tsMu.Unlock()
	for _, sv := range tsAll {
		sv.mu.Lock()
		ok := sv.root == root && sv.ready && sv.cmd != nil
		sv.mu.Unlock()
		if ok {
			return true
		}
	}
	return false
}

// TestTsWarm: opening the project starts its service without any request;
// a project without typescript starts nothing; a change of root stops it.
func TestTsWarm(t *testing.T) {
	s, _, root := tsProject(t)
	servicesOpen(root)
	end := time.Now().Add(60 * time.Second)
	for !tsIsReady(root) && time.Now().Before(end) {
		time.Sleep(50 * time.Millisecond)
	}
	pid := tsPid(root)
	if pid == 0 || !tsIsReady(root) {
		t.Fatalf("warm: pid %d ready %v", pid, tsIsReady(root))
	}
	res := tsAsk(t, s, root, "view.tsx", "import {useForceUpdate} from './hooks'; const {updater, |} = useForceUpdate();\n", "")
	if res["state"] != "ready" || !has(tsNames(res), "forceUpdate") {
		t.Fatalf("first complete: %v %v", res["state"], tsNames(res))
	}
	servicesOpen(root) // again (a reload of the page): the same process
	time.Sleep(200 * time.Millisecond)
	if tsPid(root) != pid {
		t.Errorf("again: pid %d, was %d", tsPid(root), pid)
	}
	goRoot, err := filepath.EvalSymlinks(t.TempDir())
	if err != nil {
		t.Fatal(err)
	}
	put(t, filepath.Join(goRoot, "go.mod"), "module x\n")
	put(t, filepath.Join(goRoot, "main.go"), "package main\n")
	servicesOpen(goRoot)
	end = time.Now().Add(5 * time.Second)
	for alive(pid) && time.Now().Before(end) {
		time.Sleep(50 * time.Millisecond)
	}
	if alive(pid) {
		t.Errorf("change of root: service %d still there", pid)
	}
	time.Sleep(300 * time.Millisecond)
	tsMu.Lock()
	n := len(tsAll)
	tsMu.Unlock()
	if n != 0 || tsPid(goRoot) != 0 {
		t.Errorf("a Go project: %d services, pid %d", n, tsPid(goRoot))
	}
}

// TestTsEditsOf: the changes of the file asked about, in their order, those of
// other files left out; none: an empty list, not null, for the page.
func TestTsEditsOf(t *testing.T) {
	p := filepath.Join(t.TempDir(), "a.ts")
	name := func(s string) string { b, _ := json.Marshal(s); return string(b) }
	text := func(s string) string {
		return `"textChanges":[{"start":{"line":1,"offset":2},"end":{"line":3,"offset":4},"newText":"` + s + `"}]`
	}
	var ch []tsFileChange
	if err := json.Unmarshal([]byte(`[{"fileName":`+name(p)+`,`+text("x")+`},{"fileName":`+name(p+"x")+`,`+text("other")+`},{"fileName":`+name(p)+`,`+text("y")+`}]`), &ch); err != nil {
		t.Fatal(err)
	}
	got := tsEditsOf(p, ch)
	if len(got) != 2 || got[0] != (tsEdit{1, 2, 3, 4, "x"}) || got[1] != (tsEdit{1, 2, 3, 4, "y"}) {
		t.Errorf("edits: %#v", got)
	}
	if b, _ := json.Marshal(tsEditsOf(p, ch[1:2])); string(b) != "[]" {
		t.Errorf("no edits: %s", b)
	}
}
