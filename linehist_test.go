package main

import (
	"fmt"
	"os"
	"os/exec"
	"path/filepath"
	"reflect"
	"runtime"
	"strings"
	"testing"
)

// lhRepo is a repository of its own for the line history: no settings of the
// machine, a fixed author, and a commit of the given files at each call of commit.
type lhRepo struct {
	t   *testing.T
	dir string
}

func newLhRepo(t *testing.T) *lhRepo {
	t.Helper()
	t.Setenv("HOME", t.TempDir())
	t.Setenv("XDG_CONFIG_HOME", "")
	t.Setenv("GIT_CONFIG_NOSYSTEM", "1")
	for _, k := range []string{"GIT_AUTHOR_NAME", "GIT_COMMITTER_NAME"} {
		t.Setenv(k, "Автор")
	}
	for _, k := range []string{"GIT_AUTHOR_EMAIL", "GIT_COMMITTER_EMAIL"} {
		t.Setenv(k, "t@t")
	}
	dir, err := filepath.EvalSymlinks(t.TempDir())
	if err != nil {
		t.Fatal(err)
	}
	r := &lhRepo{t, dir}
	r.git("init", "-q", "-b", "main")
	return r
}

func (r *lhRepo) git(args ...string) string {
	r.t.Helper()
	c := exec.Command("git", args...)
	c.Dir = r.dir
	out, err := c.CombinedOutput()
	if err != nil {
		r.t.Fatalf("git %v: %v\n%s", args, err, out)
	}
	return strings.TrimSpace(string(out))
}

func (r *lhRepo) write(name, text string) {
	r.t.Helper()
	p := filepath.Join(r.dir, filepath.FromSlash(name))
	if err := os.MkdirAll(filepath.Dir(p), 0o755); err != nil {
		r.t.Fatal(err)
	}
	if err := os.WriteFile(p, []byte(text), 0o644); err != nil {
		r.t.Fatal(err)
	}
}

// commit writes one file, commits everything and returns the hash.
func (r *lhRepo) commit(msg, name, text string) string {
	r.t.Helper()
	r.write(name, text)
	r.git("add", "-A")
	r.git("commit", "-qm", msg)
	return r.git("rev-parse", "HEAD")
}

// hist asks linehist and gives its items; root is the opened folder.
func (r *lhRepo) hist(root, path string, line, n int) ([]map[string]any, bool) {
	r.t.Helper()
	res := (&server{}).lineHist(root, path, line, n)
	if res["ok"] != true {
		r.t.Fatalf("linehist %s %d+%d: %v", path, line, n, res)
	}
	return res["items"].([]map[string]any), res["more"].(bool)
}

func lhMsgs(items []map[string]any) string {
	var s []string
	for _, it := range items {
		s = append(s, it["msg"].(string))
	}
	return strings.Join(s, ",")
}

func lhWant(t *testing.T, it map[string]any, path, from string, o, n [2]int) {
	t.Helper()
	if it["path"] != path || it["from"] != from || !reflect.DeepEqual(it["o"], o) || !reflect.DeepEqual(it["n"], n) {
		t.Errorf("want path=%q from=%q o=%v n=%v, got %v", path, from, o, n, it)
	}
}

// lhLines is "line 1" … "line n", with some lines replaced.
func lhLines(n int, set map[int]string) string {
	var b strings.Builder
	for i := 1; i <= n; i++ {
		if s, ok := set[i]; ok {
			b.WriteString(s + "\n")
		} else {
			fmt.Fprintf(&b, "line %d\n", i)
		}
	}
	return b.String()
}

// Three commits change one line; a line put in above moves it; the newest
// commit goes first, a commit that did not touch the line is not there.
func TestLineHistMoved(t *testing.T) {
	r := newLhRepo(t)
	first := r.commit("one", "a.txt", lhLines(10, nil))
	second := r.commit("two\n\nwhy\nit was\n\nCo-Authored-By: X <x@x>", "a.txt", lhLines(10, map[int]string{5: "five"}))
	r.commit("above", "a.txt", "top\n"+lhLines(10, map[int]string{5: "five"}))
	third := r.commit("three", "a.txt", "top\n"+lhLines(10, map[int]string{5: "FIVE"}))
	items, more := r.hist(r.dir, "a.txt", 6, 1)
	if lhMsgs(items) != "three,two,one" || more {
		t.Fatalf("got %v more=%v", items, more)
	}
	lhWant(t, items[0], "a.txt", "a.txt", [2]int{6, 1}, [2]int{6, 1})
	lhWant(t, items[1], "a.txt", "a.txt", [2]int{5, 1}, [2]int{5, 1})
	lhWant(t, items[2], "a.txt", "", [2]int{0, 0}, [2]int{5, 1})
	if items[0]["hash"] != third || items[1]["hash"] != second || items[2]["hash"] != first {
		t.Errorf("hashes: %v", items)
	}
	if items[1]["body"] != "why\nit was" || items[0]["body"] != "" || items[0]["a"] != "Автор" || items[0]["t"].(int64) < 1e9 {
		t.Errorf("caption: %v", items[:2])
	}

	at := lineHistAt(r.dir, second, "a.txt", "a.txt")
	if at["ok"] != true || at["old"] != lhLines(10, nil) || at["new"] != lhLines(10, map[int]string{5: "five"}) {
		t.Errorf("linehistat: %v", at)
	}
	at = lineHistAt(r.dir, first, "a.txt", "")
	if _, has := at["old"]; at["ok"] != true || has || at["new"] != lhLines(10, nil) {
		t.Errorf("the first commit: %v", at)
	}
}

// Two changes far apart in one selection: the place is the whole selection.
func TestLineHistWide(t *testing.T) {
	r := newLhRepo(t)
	r.commit("one", "a.txt", lhLines(60, nil))
	r.commit("two", "a.txt", lhLines(60, map[int]string{12: "x", 45: "y\ny2"}))
	items, _ := r.hist(r.dir, "a.txt", 10, 41)
	lhWant(t, items[0], "a.txt", "a.txt", [2]int{10, 40}, [2]int{10, 41})
}

// Lines put into a file that was there before: no lines "before", but the text of the file is.
func TestLineHistBorn(t *testing.T) {
	r := newLhRepo(t)
	r.commit("one", "a.txt", "a\nb\n")
	h := r.commit("two", "a.txt", "a\n-- x\n@@ -1 +1 @@\nb\n")
	r.commit("three", "a.txt", "a\n+++ b/evil\n@@ -1 +1 @@\nb\n")
	items, _ := r.hist(r.dir, "a.txt", 2, 2)
	if lhMsgs(items) != "three,two" {
		t.Fatalf("got %v", items)
	}
	lhWant(t, items[0], "a.txt", "a.txt", [2]int{2, 2}, [2]int{2, 2})
	lhWant(t, items[1], "a.txt", "a.txt", [2]int{2, 0}, [2]int{2, 2})
	r.commit("end", "a.txt", "a\n+++ b/evil\n@@ -1 +1 @@\nb\nlast\n")
	items, _ = r.hist(r.dir, "a.txt", 5, 1)
	lhWant(t, items[0], "a.txt", "a.txt", [2]int{5, 0}, [2]int{5, 1})
	if at := lineHistAt(r.dir, h, "a.txt", "a.txt"); at["old"] != "a\nb\n" {
		t.Errorf("old: %v", at)
	}
}

// A renamed file, names with a space, Cyrillic and a quote, a subfolder opened
// as the project, and settings that change how git prints a patch.
func TestLineHistNames(t *testing.T) {
	r := newLhRepo(t)
	was, now := "web/старое имя.txt", "web/новое имя.txt"
	if runtime.GOOS != "windows" { // no quotes in a name there
		now = `web/новое "имя".txt`
	}
	r.commit("one", was, lhLines(20, nil))
	r.git("mv", was, now)
	ren := r.commit("two", now, lhLines(20, map[int]string{7: "seven"}))
	check := func() {
		t.Helper()
		items, _ := r.hist(r.dir, now, 7, 1)
		if lhMsgs(items) != "two,one" {
			t.Fatalf("got %v", items)
		}
		lhWant(t, items[0], now, was, [2]int{7, 1}, [2]int{7, 1})
		lhWant(t, items[1], was, "", [2]int{0, 0}, [2]int{7, 1})
		at := lineHistAt(r.dir, ren, now, was)
		if at["old"] != lhLines(20, nil) || at["new"] != lhLines(20, map[int]string{7: "seven"}) {
			t.Errorf("linehistat: %v", at)
		}
	}
	check()
	for _, kv := range [][2]string{{"diff.noprefix", "true"}, {"diff.mnemonicPrefix", "true"}, {"diff.relative", "true"}, {"diff.renames", "false"},
		{"color.ui", "always"}, {"log.showSignature", "true"}, {"log.showRoot", "false"}, {"diff.external", "false"}} {
		r.git("config", kv[0], kv[1])
	}
	check()
}

// Both sides of a merge are there; the merge itself, which git gives without a change, is not.
func TestLineHistMerge(t *testing.T) {
	r := newLhRepo(t)
	r.commit("one", "a.txt", lhLines(20, nil))
	r.git("checkout", "-qb", "side")
	r.commit("side", "a.txt", lhLines(20, map[int]string{4: "side"}))
	r.git("checkout", "-q", "main")
	r.commit("main", "a.txt", lhLines(20, map[int]string{16: "main"}))
	r.git("merge", "-q", "--no-edit", "side")
	items, more := r.hist(r.dir, "a.txt", 1, 20)
	got := lhMsgs(items)
	if (got != "side,main,one" && got != "main,side,one") || more {
		t.Fatalf("got %q more=%v", got, more)
	}
	if items, _ = r.hist(r.dir, "a.txt", 4, 1); lhMsgs(items) != "side,one" {
		t.Errorf("one side: %v", lhMsgs(items))
	}
}

// 60 commits at most, "more" says there are others.
func TestLineHistMore(t *testing.T) {
	r := newLhRepo(t)
	for i := 1; i <= lineHistMax; i++ {
		r.commit(fmt.Sprint(i), "a.txt", fmt.Sprintf("v%d\n", i))
	}
	if items, more := r.hist(r.dir, "a.txt", 1, 1); len(items) != lineHistMax || more {
		t.Fatalf("exactly the limit: %d more=%v", len(items), more)
	}
	r.commit("last", "a.txt", "last\n")
	items, more := r.hist(r.dir, "a.txt", 1, 1)
	if len(items) != lineHistMax || !more || items[0]["msg"] != "last" || items[lineHistMax-1]["msg"] != "2" {
		t.Fatalf("over the limit: %d more=%v", len(items), more)
	}
}

// An answer cut in the middle keeps the whole commits only.
func TestLineHistCut(t *testing.T) {
	one := "\x01" + strings.Repeat("a", 40) + "\x00100\x00N\x00one\n\x00\n\ndiff --git a/f b/f\n--- a/f\n+++ b/f\n@@ -1,1 +1,1 @@\n-a\n+b\n"
	two := strings.ReplaceAll(one, "one", "two")
	if items := parseLineHist([]byte(one+two), false); lhMsgs(items) != "one,two" {
		t.Errorf("whole: %v", items)
	}
	for _, n := range []int{len(two) - 1, 60, 20, 1} {
		if items := parseLineHist([]byte(one+two[:n]), true); lhMsgs(items) != "one" {
			t.Errorf("cut at %d: %v", n, items)
		}
	}
}

func TestLineHistRefuses(t *testing.T) {
	r := newLhRepo(t)
	h := r.commit("one", "a.txt", "a\nb\nc\n")
	r.commit("bin", "bin.dat", "a\x00b\n")
	r.write("new.txt", "a\n")
	out := t.TempDir()
	put(t, filepath.Join(out, "a.txt"), "a\n")
	s := &server{}
	for _, x := range []struct {
		root, path string
		line, n    int
	}{
		{r.dir, "a.txt", 0, 1}, {r.dir, "a.txt", 1, 0}, {r.dir, "a.txt", 1, 5001}, {r.dir, "a.txt", 4, 1}, {r.dir, "a.txt", 3, 2},
		{r.dir, "", 1, 1}, {r.dir, "../a.txt", 1, 1}, {r.dir, "new.txt", 1, 1}, {r.dir, "bin.dat", 1, 1}, {r.dir, ".", 1, 1}, {out, "a.txt", 1, 1},
	} {
		if res := s.lineHist(x.root, x.path, x.line, x.n); res["ok"] != false || res["err"] == "" {
			t.Errorf("%v: %v", x, res)
		}
	}
	if items, _ := r.hist(r.dir, "a.txt", 1, 3); len(items) != 1 {
		t.Errorf("the whole file: %v", items)
	}
	for _, x := range [][3]string{{"nothex", "a.txt", ""}, {"--output=x", "a.txt", ""}, {h, "", ""}, {h, "a\x00", ""}, {h, "a.txt", "b\x00"}, {h, "none.txt", ""}, {h, ".", ""}} {
		if res := lineHistAt(r.dir, x[0], x[1], x[2]); res["ok"] != false {
			t.Errorf("%q: %v", x, res)
		}
	}
	bin := r.git("rev-parse", "HEAD")
	if res := lineHistAt(r.dir, bin, "bin.dat", ""); res["ok"] != true || res["none"] != true {
		t.Errorf("not text: %v", res)
	}
}

// The answer is in UTF-8 whatever the repository asks git log to print in.
func TestLineHistEncoding(t *testing.T) {
	r := newLhRepo(t)
	r.commit("Сообщение", "a.txt", "a\n")
	r.git("config", "i18n.logOutputEncoding", "cp1251")
	items, _ := r.hist(r.dir, "a.txt", 1, 1)
	if len(items) != 1 || items[0]["a"] != "Автор" || items[0]["msg"] != "Сообщение" {
		t.Errorf("want Cyrillic whole, got %v", items)
	}
}

// Every git started by the two operations is told not to fetch missing objects.
func TestLineHistNoLazyFetch(t *testing.T) {
	if runtime.GOOS == "windows" {
		t.Skip("the git that records its environment is a shell script")
	}
	r := newLhRepo(t)
	h := r.commit("one", "a.txt", "a\n")
	real, err := exec.LookPath("git")
	if err != nil {
		t.Fatal(err)
	}
	bin := t.TempDir()
	log := filepath.Join(bin, "log")
	script := "#!/bin/sh\necho \"${GIT_NO_LAZY_FETCH:-unset} $*\" >> '" + log + "'\nexec '" + real + "' \"$@\"\n"
	if err := os.WriteFile(filepath.Join(bin, "git"), []byte(script), 0o755); err != nil {
		t.Fatal(err)
	}
	t.Setenv("GIT_NO_LAZY_FETCH", "")
	t.Setenv("PATH", bin+string(os.PathListSeparator)+os.Getenv("PATH"))
	r.hist(r.dir, "a.txt", 1, 1)
	if res := lineHistAt(r.dir, h, "a.txt", ""); res["ok"] != true {
		t.Fatal(res)
	}
	out, err := os.ReadFile(log)
	if err != nil {
		t.Fatal(err)
	}
	calls := strings.Split(strings.TrimSpace(string(out)), "\n")
	if len(calls) != 6 { // the root twice, the committed text, the log, the two sides
		t.Errorf("calls: %q", calls)
	}
	for _, c := range calls {
		if !strings.HasPrefix(c, "1 ") {
			t.Errorf("may fetch: %s", c)
		}
	}
}

// A file that is committed but cannot be shown is not said to have no history.
func TestLineHistNotText(t *testing.T) {
	r := newLhRepo(t)
	r.commit("bin", "bin.dat", "a\x00b\n")
	r.commit("big", "big.txt", strings.Repeat("a\n", 1<<20+1))
	r.write("new.txt", "a\n")
	for path, want := range map[string]string{"bin.dat": "the file is too large or not text",
		"big.txt": "the file is too large or not text", "new.txt": "the file has no history"} {
		if res := (&server{}).lineHist(r.dir, path, 1, 1); res["err"] != want {
			t.Errorf("%s: %v", path, res)
		}
	}
}

// Only a folder that is itself the root of a repository has a line history.
func TestLineHistRootOnly(t *testing.T) {
	r := newLhRepo(t)
	h := r.commit("one", "web/a.txt", "a\n")
	plain := t.TempDir()
	put(t, filepath.Join(plain, "a.txt"), "a\n")
	for _, root := range []string{filepath.Join(r.dir, "web"), plain, filepath.Join(r.dir, ".git")} {
		path := "a.txt"
		if strings.HasSuffix(root, ".git") {
			path = "HEAD"
		}
		if res := (&server{}).lineHist(root, path, 1, 1); res["ok"] != false || res["err"] != "no git in this folder" {
			t.Errorf("linehist in %s: %v", root, res)
		}
		if res := lineHistAt(root, h, "web/a.txt", ""); res["ok"] != false || res["err"] != "no git in this folder" {
			t.Errorf("linehistat in %s: %v", root, res)
		}
	}
}

// No more than 3000 lines may be asked about; a longer choice starts no git.
func TestLineHistTooMany(t *testing.T) {
	r := newLhRepo(t)
	r.commit("one", "a.txt", lhLines(3001, nil))
	if items, _ := r.hist(r.dir, "a.txt", 1, 3000); len(items) != 1 {
		t.Errorf("3000 lines: %v", items)
	}
	for _, root := range []string{r.dir, t.TempDir()} { // the text is the same where git would not be asked at all
		if res := (&server{}).lineHist(root, "a.txt", 1, 3001); res["ok"] != false || res["err"] != "too many lines" {
			t.Errorf("3001 lines: %v", res)
		}
	}
}

// The hunks of the whole file, as linehistat gives them for one commit.
func TestLineHistHunks(t *testing.T) {
	r := newLhRepo(t)
	check := func(hash, path, from string, want [][4]int) {
		t.Helper()
		res := lineHistAt(r.dir, hash, path, from)
		if got, _ := res["h"].([][4]int); res["ok"] != true || got == nil || !reflect.DeepEqual(got, want) || res["hmore"] != nil {
			t.Errorf("h of %s: %v hmore=%v, want %v", path, res["h"], res["hmore"], want)
		}
	}
	spaced := func(hash string, want [][4]int) {
		t.Helper()
		if got := lineHistAt(r.dir, hash, "s.txt", "")["hs"]; !reflect.DeepEqual(got, want) {
			t.Errorf("hs: %v, want %v", got, want)
		}
	}
	born := r.commit("born", "a.txt", lhLines(50, nil))
	if res := lineHistAt(r.dir, born, "a.txt", ""); res["ok"] != true || res["h"] != nil || res["hs"] != nil {
		t.Errorf("the first commit: %v %v", res["h"], res["hs"])
	}
	edit := map[int]string{2: "two", 40: "forty"}
	h := r.commit("edit", "a.txt", lhLines(50, edit)+"end\n")
	check(h, "a.txt", "", [][4]int{{2, 1, 2, 1}, {40, 1, 40, 1}, {50, 0, 51, 1}})

	r.commit("base", "b.txt", "a\nb\nc\nd\ne\n")
	h = r.commit("put", "b.txt", "a\nb\nnew\nc\nd\ne\n")
	check(h, "b.txt", "", [][4]int{{2, 0, 3, 1}})
	h = r.commit("drop", "b.txt", "a\nb\nnew\nc\ne\n")
	check(h, "b.txt", "", [][4]int{{5, 1, 4, 0}})

	r.git("mv", "a.txt", "c.txt")
	h = r.commit("moved", "c.txt", lhLines(50, map[int]string{2: "two", 7: "seven", 40: "forty"})+"end\n")
	check(h, "c.txt", "a.txt", [][4]int{{7, 1, 7, 1}})

	r.commit("base", "s.txt", "one\n\ttwo\nthree\nfour\nfive\n")
	h = r.commit("mixed", "s.txt", "one\n        two\nthree\nFOUR\nfive\n")
	check(h, "s.txt", "", [][4]int{{4, 1, 4, 1}})
	spaced(h, [][4]int{{2, 1, 2, 1}, {4, 1, 4, 1}})
	h = r.commit("spaces", "s.txt", "  one\ntwo\nthr ee\n\tFOUR\nfive  \n")
	check(h, "s.txt", "", [][4]int{})
	spaced(h, [][4]int{{1, 5, 1, 5}})

	h = r.commit("again", "c.txt", lhLines(50, map[int]string{10: "ten", 13: "thirteen"})+"end\n")
	want := [][4]int{{2, 1, 2, 1}, {7, 1, 7, 1}, {10, 1, 10, 1}, {13, 1, 13, 1}, {40, 1, 40, 1}}
	check(h, "c.txt", "", want)
	for _, kv := range [][2]string{{"diff.noprefix", "true"}, {"diff.interHunkContext", "20"}, {"diff.algorithm", "histogram"},
		{"color.ui", "always"}, {"diff.external", "false"}} {
		r.git("config", kv[0], kv[1])
	}
	r.write(".git/info/attributes", "*.txt -diff\n")
	check(h, "c.txt", "", want)
}

// More hunks than are given: the first of them, and hmore.
func TestLineHistHunksMany(t *testing.T) {
	r := newLhRepo(t)
	n := 2*lineHistHunks + 10
	set := map[int]string{}
	for i := 1; i <= n; i += 2 {
		set[i] = "x"
	}
	r.commit("one", "a.txt", lhLines(n, nil))
	h := r.commit("two", "a.txt", lhLines(n, set))
	res := lineHistAt(r.dir, h, "a.txt", "")
	got, _ := res["h"].([][4]int)
	if len(got) != lineHistHunks || res["hmore"] != true || got[0] != [4]int{1, 1, 1, 1} {
		t.Errorf("%d hunks, hmore=%v", len(got), res["hmore"])
	}
}
