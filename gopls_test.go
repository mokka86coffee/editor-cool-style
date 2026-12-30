package main

import (
	"log"
	"os"
	"os/exec"
	"path/filepath"
	"runtime"
	"slices"
	"strings"
	"sync"
	"testing"
	"time"
)

func TestLspURI(t *testing.T) {
	for _, c := range []struct {
		p, uri string
		win    bool
	}{
		{"/a b/ж.go", "file:///a%20b/%D0%B6.go", false},
		{"/a/x#1%.go", "file:///a/x%231%25.go", false},
		{`C:\a b\c.go`, "file:///C:/a%20b/c.go", true},
	} {
		if got := lspURI(c.p, c.win); got != c.uri {
			t.Errorf("%s: %s", c.p, got)
		}
		if got := lspPath(c.uri, c.win); got != c.p {
			t.Errorf("%s: %s", c.uri, got)
		}
	}
	if got := lspPath("file:///c%3A/a/c.go", true); got != `c:\a\c.go` {
		t.Errorf("coded colon: %s", got)
	}
	if lspPath("https://x/y", false) != "" || lspPath("file://host/y", false) != "" {
		t.Error("not a file of this machine")
	}
}

// TestGoEnv: whatever the user has set, the last word of the environment is ours.
func TestGoEnv(t *testing.T) {
	for k, v := range map[string]string{"GOPRIVATE": "example.test", "GONOPROXY": "example.test", "GOPROXY": "direct", "GOSUMDB": "sum.golang.org"} {
		t.Setenv(k, v)
	}
	env, last := goEnv("/x"), map[string]string{}
	for _, e := range env {
		k, v, _ := strings.Cut(e, "=")
		last[k] = v
	}
	for k, v := range map[string]string{"GOPROXY": "off", "GONOPROXY": "none", "GOSUMDB": "off", "GO_TELEMETRY_CHILD": "2", "PATH": "/x"} {
		if last[k] != v {
			t.Errorf("%s = %q", k, last[k])
		}
	}
}

// goProject: a module of two files, gopls with a cache of its own.
func goProject(t *testing.T) (*server, *conn, string) {
	t.Helper()
	home, _ := os.UserHomeDir()
	prog := filepath.Join(home, "go", "bin", "gopls")
	if p, err := exec.LookPath("gopls"); err == nil {
		prog = p
	}
	if !isFile(prog) {
		t.Skip("no gopls")
	}
	s, c, root := saveEnv(t)
	t.Setenv("BEACON_GOPLS", prog)
	t.Setenv("GOPLSCACHE", t.TempDir())
	put(t, filepath.Join(root, "go.mod"), "module example.test/a\n\ngo 1.21\n")
	put(t, filepath.Join(root, "b.go"), "package main\n\nfunc help() int { return 1 }\n")
	goStopOther(root)
	t.Cleanup(func() {
		goMu.Lock()
		sv := goSv
		goSv, goRoot = nil, ""
		goMu.Unlock()
		if sv != nil {
			sv.stop()
		}
	})
	return s, c, root
}

func TestGoDiag(t *testing.T) {
	s, _, root := goProject(t)
	a := filepath.Join(root, "a.go")
	bad := "package main\n\nfunc main() {\n\t_ = \"я😀\" + nope\n\tvar n int = help()\n\t_ = n\n}\n"
	put(t, a, bad)
	res := diagReady(t, s, root, "a.go", bad, "ts")
	want := diagItem{4, 14, 4, 18, "error", "undefined: nope", "UndeclaredName"} // columns in UTF-16 units: the emoji is two
	if items := diagItems(res); res["state"] != "ready" || !slices.Equal(items, []diagItem{want}) {
		t.Fatalf("bad: %#v", res)
	}
	good := strings.Replace(bad, " + nope", "", 1)
	put(t, a, good)
	t0 := time.Now()
	if res := diagReady(t, s, root, "a.go", good, "ts"); res["state"] != "ready" || len(diagItems(res)) != 0 {
		t.Fatalf("fixed: %#v", res)
	}
	t.Logf("fixed → empty: %v", time.Since(t0))
	pid := goPid()

	// the neighbour changes, comes and goes on the disk: the next answer knows it
	put(t, filepath.Join(root, "b.go"), "package main\n\nfunc help() string { return \"\" }\n")
	if items := diagItems(diagReady(t, s, root, "a.go", good, "ts")); len(items) != 1 || items[0].Line != 5 {
		t.Errorf("b.go changed: %#v", items)
	}
	_ = os.Remove(filepath.Join(root, "b.go"))
	if items := diagItems(diagReady(t, s, root, "a.go", good, "ts")); len(items) != 1 || items[0].Msg != "undefined: help" {
		t.Errorf("b.go deleted: %#v", items)
	}
	put(t, filepath.Join(root, "c.go"), "package main\n\nfunc help() int { return 1 }\n")
	if items := diagItems(diagReady(t, s, root, "a.go", good, "ts")); len(items) != 0 {
		t.Errorf("c.go created: %#v", items)
	}
	for _, src := range []string{"lint", "imports"} {
		if res := s.diag(&request{Op: "diag", Path: "a.go", Text: good, Src: src}, root); res["state"] != "none" {
			t.Errorf("%s: %#v", src, res)
		}
	}
	if goPid() != pid {
		t.Error("another process")
	}

	// killed: a later request starts it again
	gap := tsRestartGap
	tsRestartGap = 10 * time.Millisecond
	defer func() { tsRestartGap = gap }()
	goMu.Lock()
	sv := goSv
	goMu.Unlock()
	sv.mu.Lock()
	cmd, done := sv.cmd, sv.done
	sv.mu.Unlock()
	termKill(cmd, true)
	<-done
	if res := diagReady(t, s, root, "a.go", bad, "ts"); len(diagItems(res)) != 1 || goPid() == pid || goPid() == 0 {
		t.Errorf("after a crash: %#v", res)
	}

	// another folder: it stops, and a late request of the old one starts nothing
	sv.mu.Lock()
	done = sv.done
	sv.mu.Unlock()
	goStopOther(t.TempDir())
	select {
	case <-done:
	case <-time.After(3 * time.Second):
		t.Error("still running after a change of folder")
	}
	if res := s.diag(&request{Op: "diag", Path: "a.go", Text: good, Src: "ts"}, root); res["state"] != "none" || goPid() != 0 {
		t.Errorf("the folder left: %#v", res)
	}
}

func TestGoOff(t *testing.T) {
	s, _, root := goProject(t)
	put(t, filepath.Join(root, "a.go"), "package main\n")
	t.Setenv("BEACON_GOPLS", "off")
	if res := s.diag(&request{Op: "diag", Path: "a.go", Text: "package main\n", Src: "ts"}, root); res["state"] != "none" || goPid() != 0 {
		t.Errorf("off: %#v", res)
	}
}

// goAsk asks until gopls is ready; "|" in text is the caret.
func goAsk(t *testing.T, s *server, root, text, pre string) map[string]any {
	t.Helper()
	var res map[string]any
	for end := time.Now().Add(20 * time.Second); time.Now().Before(end); time.Sleep(50 * time.Millisecond) {
		if res = tsAsk(t, s, root, "a.go", text, pre); res["state"] == "ready" || res["state"] == "none" {
			break
		}
	}
	return res
}

func TestGoComplete(t *testing.T) {
	s, _, root := goProject(t)
	put(t, filepath.Join(root, "a.go"), "package main\n")
	const head = "package main\n\ntype T struct{ Size, side int }\n\nfunc (T) Reset() {}\n\n"
	find := func(res map[string]any, name string) tsItem {
		for _, x := range res["items"].([]tsItem) {
			if x.Name == name {
				return x
			}
		}
		return tsItem{}
	}
	// a value: its fields and methods, with columns in UTF-16 units; nothing else
	res := goAsk(t, s, root, head+"func main() { x := T{}; _ = \"я😀\"; x.| }\n", "")
	if names := tsNames(res); len(names) != 3 || find(res, "Size").Kind != "property" || find(res, "Reset").Kind != "method" || find(res, "side").Name == "" {
		t.Errorf("x.: %#v", res)
	}
	if names := tsNames(goAsk(t, s, root, head+"func main() { x := T{}; x.si| }\n", "si")); len(names) != 2 || !has(names, "Size") || !has(names, "side") {
		t.Errorf("x.si: %v", names)
	}
	// a word: the name of the neighbour file; an empty word in a literal: the fields alone
	if res := goAsk(t, s, root, head+"func main() { he| }\n", "he"); find(res, "help").Kind != "function" || find(res, "help").HasAction {
		t.Errorf("he: %#v", res)
	}
	if names := tsNames(goAsk(t, s, root, head+"var _ = T{|}\n", "")); len(names) != 2 {
		t.Errorf("T{}: %v", names)
	}
	// a package: with its import nothing goes along, functions and types are there with no letter typed
	res = goAsk(t, s, root, "package main\n\nimport \"fmt\"\n\nfunc main() { fmt.| }\n", "")
	if p := find(res, "Println"); p.Kind != "function" || p.HasAction || find(res, "Stringer").Name == "" {
		t.Errorf("fmt.: %#v", res)
	}
	// without it: the edits of the import come back from completeApply
	res = goAsk(t, s, root, "package main\n\nfunc main() { fmt.Printl| }\n", "Printl")
	p := find(res, "Println")
	if !p.HasAction || p.Source != "fmt" {
		t.Fatalf("fmt.Printl: %#v", res)
	}
	edits, _ := s.completeApply(&request{Path: "a.go", Name: p.Name, Source: p.Source, Data: p.Data}, root)["edits"].([]tsEdit)
	if len(edits) == 0 || !strings.Contains(edits[0].Text, `"fmt"`) || edits[0].Line < 1 || edits[0].Line > 3 {
		t.Errorf("the import: %#v", edits)
	}
	for _, c := range []string{"fmt.P", "fmt.", "strings.", "ht", "str", "os."} { // is the answer whole? (П10)
		res := goAsk(t, s, root, "package main\n\nfunc main() { "+c+"| }\n", c[strings.Index(c, ".")+1:])
		t.Logf("%s, no import: %d: %.300s", c, len(tsNames(res)), strings.Join(tsNames(res), " "))
		for _, n := range tsNames(res) {
			if strings.ContainsAny(n, ". ({") {
				t.Errorf("not a name: %s", n)
			}
		}
	}
}

// goLives gives the service of now.
func goLives() *goService {
	goMu.Lock()
	defer goMu.Unlock()
	return goSv
}

// TestGoUnsaved: the text typed in one tab lives through a change of its file
// on the disk when another file is saved; a saved text gives way to the disk.
func TestGoUnsaved(t *testing.T) {
	s, _, root := goProject(t)
	a, b := "package main\n\nfunc main() { _ = help() + typed }\n", filepath.Join(root, "b.go")
	put(t, filepath.Join(root, "a.go"), a)
	if items := diagItems(diagReady(t, s, root, "a.go", a, "ts")); len(items) != 1 {
		t.Fatalf("a.go: %#v", items)
	}
	typed := "package main\n\nvar typed = 1\n\nfunc help() int { return ty| }\n"
	if res := tsAsk(t, s, root, "b.go", typed, "ty"); !has(tsNames(res), "typed") {
		t.Fatalf("b.go: %#v", res)
	}
	typed = strings.Replace(typed, "ty|", "typed", 1)
	tsAsk(t, s, root, "b.go", strings.Replace(typed, "return typed", "return typed|", 1), "typed")
	put(t, b, "package main\n\nfunc help() int { return 100 }\n")
	if items := diagItems(diagReady(t, s, root, "a.go", a, "ts")); len(items) != 0 {
		t.Errorf("the typed text of b.go is lost: %#v", items)
	}
	put(t, b, typed)
	diagReady(t, s, root, "b.go", typed, "ts") // saved
	put(t, b, "package main\n\nfunc help() int { return 100000 }\n")
	if items := diagItems(diagReady(t, s, root, "a.go", a, "ts")); len(items) != 1 {
		t.Errorf("the saved b.go changed on the disk: %#v", items)
	}
}

// TestGoFirstClosed: the file gopls was started with is closed before the first
// messages; the one opened meanwhile must get its answer all the same.
func TestGoFirstClosed(t *testing.T) {
	s, _, root := goProject(t)
	a, bad := "package main\n\nfunc main() {}\n", "package main\n\nfunc help() int { return nope }\n"
	put(t, filepath.Join(root, "a.go"), a)
	put(t, filepath.Join(root, "b.go"), bad)
	s.goWarm(root, "a.go", a)
	s.goWarm(root, "b.go", bad) // not started yet: nobody hears it
	sv := goLives()
	for end := time.Now().Add(20 * time.Second); ; time.Sleep(20 * time.Microsecond) {
		sv.mu.Lock()
		if sv.inited {
			if sv.ready {
				t.Log("it was ready too soon: nothing is checked here")
			}
			sv.drop(filepath.Join(root, "a.go"))
			sv.mu.Unlock()
			break
		}
		sv.mu.Unlock()
		if time.Now().After(end) {
			t.Fatal("not started")
		}
	}
	if items := diagItems(diagReady(t, s, root, "b.go", bad, "ts")); len(items) != 1 {
		t.Errorf("b.go: %#v", items)
	}
}

// TestGoBroken: a gopls that hangs at the start is given up; one that ends at
// once is told about in the log, one time.
func TestGoBroken(t *testing.T) {
	if runtime.GOOS == "windows" {
		t.Skip("a shell script")
	}
	for name, body := range map[string]string{"hangs": "sleep 60", "ends": "exit 1"} {
		t.Run(name, func(t *testing.T) {
			s, _, root := goProject(t)
			prog := filepath.Join(t.TempDir(), "gopls")
			if err := os.WriteFile(prog, []byte("#!/bin/sh\n[ \"$1\" = api-json ] && exit 1\n"+body+"\n"), 0o755); err != nil {
				t.Fatal(err)
			}
			t.Setenv("BEACON_GOPLS", prog)
			var out strings.Builder
			var mu sync.Mutex
			log.SetOutput(writerFunc(func(b []byte) (int, error) { mu.Lock(); defer mu.Unlock(); return out.Write(b) }))
			wait, gap := goInitWait, tsRestartGap
			goInitWait, tsRestartGap = 500*time.Millisecond, 50*time.Millisecond
			goLogged.Store(false)
			defer func() {
				log.SetOutput(os.Stderr)
				goInitWait, tsRestartGap = wait, gap
				goMu.Lock()
				goNone = false
				goMu.Unlock()
				goLogged.Store(false)
			}()
			state, text := any(""), "package main\n"
			put(t, filepath.Join(root, "a.go"), text)
			for end := time.Now().Add(3 * time.Second); time.Now().Before(end) && state != "none"; time.Sleep(30 * time.Millisecond) {
				state = s.diag(&request{Op: "diag", Path: "a.go", Text: text, Src: "ts"}, root)["state"]
			}
			if name == "hangs" && (state != "none" || goPid() != 0) {
				t.Errorf("state %v, pid %d", state, goPid())
			}
			mu.Lock()
			defer mu.Unlock()
			if n := strings.Count(out.String(), "gopls"); n != 1 {
				t.Errorf("%d lines in the log: %s", n, out.String())
			}
		})
	}
}

type writerFunc func([]byte) (int, error)

func (f writerFunc) Write(b []byte) (int, error) { return f(b) }

// TestGoMoved: an open file moved on the disk is no more in gopls under its
// old name, where it would declare its names twice.
func TestGoMoved(t *testing.T) {
	s, _, root := goProject(t)
	a, b := "package main\n\nfunc main() { _ = help() }\n", "package main\n\nfunc help() int { return 1 }\n"
	put(t, filepath.Join(root, "a.go"), a)
	diagReady(t, s, root, "a.go", a, "ts")
	diagReady(t, s, root, "b.go", b, "ts")
	if err := os.Rename(filepath.Join(root, "b.go"), filepath.Join(root, "c.go")); err != nil {
		t.Fatal(err)
	}
	for _, f := range []struct{ rel, text string }{{"a.go", a}, {"c.go", b}} {
		if items := diagItems(diagReady(t, s, root, f.rel, f.text, "ts")); len(items) != 0 {
			t.Errorf("%s: %#v", f.rel, items)
		}
	}
}

// TestGoLeft: a text typed and not saved goes with its page: closed with no
// word, as by a reload, it is not what the other files are checked against.
func TestGoLeft(t *testing.T) {
	s, c, root := goProject(t)
	a, b := "package main\n\nfunc main() { _ = help() }\n", "package main\n\nfunc help() int { return 1 }\n"
	put(t, filepath.Join(root, "a.go"), a)
	if s.open(c, &request{Path: "b.go"}, root)["ok"] != true {
		t.Fatal("b.go is not opened")
	}
	diagReady(t, s, root, "a.go", a, "ts")
	tsAsk(t, s, root, "b.go", strings.Replace(b, "help", "other|", 1), "other")
	if items := diagItems(diagReady(t, s, root, "a.go", a, "ts")); len(items) != 1 {
		t.Fatalf("the typed text does not count: %#v", items)
	}
	s.leave(c)
	if items := diagItems(diagReady(t, s, root, "a.go", a, "ts")); len(items) != 0 {
		t.Errorf("the typed text is still there: %#v", items)
	}
}

// TestGoClosedEarly: the file gopls is started with is closed before it can
// hear of it: it is not opened there.
func TestGoClosedEarly(t *testing.T) {
	s, _, root := goProject(t)
	b := filepath.Join(root, "b.go")
	sv := goFor(root)
	sv.mu.Lock()
	sv.up(b, "package main\n\nvar typed = 1\n", true)
	sv.mu.Unlock()
	goClose(b)
	for end := time.Now().Add(20 * time.Second); ; time.Sleep(5 * time.Millisecond) {
		sv.mu.Lock()
		inited, n := sv.inited, len(sv.files)
		sv.mu.Unlock()
		if inited {
			if n != 0 {
				t.Error("the closed file is open in gopls")
			}
			break
		}
		if time.Now().After(end) {
			t.Fatal("not started")
		}
	}
	a := "package main\n\nfunc main() { _ = help() }\n"
	put(t, filepath.Join(root, "a.go"), a)
	if items := diagItems(diagReady(t, s, root, "a.go", a, "ts")); len(items) != 0 {
		t.Errorf("a.go: %#v", items)
	}
}

// TestGoImports: the op fix for a .go file, its steps and its text.
func TestGoImports(t *testing.T) {
	s, c, root := goProject(t)
	fix := func(text string) map[string]any { return s.fix(c, &request{Op: "fix", Path: "a.go", Text: text}, root) }
	good := "package main\n\nimport \"fmt\"\n\nfunc main() { fmt.Println(\"я😀\") }\n"
	put(t, filepath.Join(root, "a.go"), good)
	diagReady(t, s, root, "a.go", good, "ts")
	if res := fix(good); res["same"] != true {
		t.Errorf("good: %#v", res)
	}
	for _, text := range []string{strings.Replace(good, "\"fmt\"", "\"os\"", 1), strings.Replace(good, "import \"fmt\"\n\n", "", 1), strings.Replace(good, "import", "import \"os\"\nimport", 1)} {
		if res := fix(text); res["text"] != good {
			t.Errorf("%q: %#v", text, res)
		}
	}
	if res := fix("package main\n\nimport \"os\"\n\nfunc main() { x := ( }\n"); res["ok"] == true || res["text"] != nil {
		t.Errorf("syntax: %#v", res)
	}
	t.Setenv("BEACON_GOPLS", "off")
	if res := fix(strings.Replace(good, "fmt", "os", 1)); res["same"] != true {
		t.Errorf("off: %#v", res)
	}
}
