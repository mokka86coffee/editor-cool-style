package main

import (
	"net/http"
	"net/http/httptest"
	"os"
	"os/exec"
	"path/filepath"
	"runtime"
	"strconv"
	"strings"
	"sync"
	"testing"
	"time"
)

// TestMain: the guard is this same binary started with "guard"; in a test
// binary that must be the guard too, not a second run of all the tests. The
// same for the editor git calls during a commit ("git-editor <file>").
func TestMain(m *testing.M) {
	if os.Getenv("BEACON_GUARD") == "1" {
		os.Exit(guardMain())
	}
	if len(os.Args) > 2 && os.Args[1] == "git-editor" {
		os.Exit(beaconEditor(os.Args[2]))
	}
	os.Exit(m.Run())
}

func unixOnly(t *testing.T) {
	if runtime.GOOS == "windows" {
		t.Skip("uses sh and pgrep")
	}
}

func run(t *testing.T, dir string, name string, args ...string) {
	t.Helper()
	cmd := exec.Command(name, args...)
	cmd.Dir = dir
	if out, err := cmd.CombinedOutput(); err != nil {
		t.Fatalf("%s %v: %v %s", name, args, err, out)
	}
}

// gone waits up to a second for no process to match pattern (pgrep -f).
func gone(pattern string) bool {
	for i := 0; i < 10; i++ {
		if exec.Command("pgrep", "-f", "^"+pattern).Run() != nil {
			return true
		}
		time.Sleep(100 * time.Millisecond)
	}
	return false
}

// hungRemote is a repository whose remote "origin" is reached over ssh, and
// ssh is a script that sleeps: a server that never answers.
func hungRemote(t *testing.T, mark string) string {
	d := t.TempDir()
	repo := filepath.Join(d, "repo")
	run(t, d, "git", "init", "-q", repo)
	run(t, d, "git", "-C", repo, "-c", "user.name=t", "-c", "user.email=t@t", "commit", "-q", "--allow-empty", "-m", "first")
	run(t, d, "git", "-C", repo, "remote", "add", "origin", "ssh://nowhere/repo.git")
	ssh := filepath.Join(d, "ssh.sh")
	if err := os.WriteFile(ssh, []byte("#!/bin/sh\nsleep "+mark+"\nexit 1\n"), 0o755); err != nil {
		t.Fatal(err)
	}
	t.Setenv("GIT_SSH_COMMAND", ssh)
	old := netWait
	netWait = time.Second
	t.Cleanup(func() { netWait = old })
	return repo
}

// D11: fetch on a hung remote answers right after the limit, and git, its ssh
// and what that started are all gone.
func TestFetchTimeoutStopsGroup(t *testing.T) {
	unixOnly(t)
	repo := hungRemote(t, "611")
	t0 := time.Now()
	res := gitFetch(repo)
	took := time.Since(t0)
	if res["err"] != "fetch timed out" {
		t.Errorf("answer %v", res)
	}
	if took > 2500*time.Millisecond {
		t.Errorf("answered after %v with a limit of 1s", took)
	}
	if !gone("sleep 611") {
		t.Errorf("sleep of the hung ssh left behind")
	}
}

// D11: the same for the delete of a branch on the remote; deleting a local
// branch still works.
func TestRemoteDeleteTimeoutStopsGroup(t *testing.T) {
	unixOnly(t)
	repo := hungRemote(t, "612")
	run(t, repo, "git", "-C", repo, "branch", "feat")
	run(t, repo, "git", "-C", repo, "update-ref", "refs/remotes/origin/feat", "HEAD")
	t0 := time.Now()
	res := gitRemoteDelete(repo, "feat")
	if res["err"] != "push timed out" || time.Since(t0) > 2500*time.Millisecond {
		t.Errorf("answer %v after %v", res, time.Since(t0))
	}
	if !gone("sleep 612") {
		t.Errorf("sleep of the hung ssh left behind")
	}
	if res := gitBranchDelete(repo, "feat", true); res["ok"] != true {
		t.Errorf("local delete: %v", res)
	}
}

// D12: an rc file that hangs holds the first commit up for the limit only,
// and the shell is not asked again.
func TestShellPathHardLimit(t *testing.T) {
	unixOnly(t)
	zsh, err := exec.LookPath("zsh")
	if err != nil {
		t.Skip("no zsh")
	}
	z := t.TempDir()
	if err := os.WriteFile(filepath.Join(z, ".zshrc"), []byte("sleep 613\n"), 0o644); err != nil {
		t.Fatal(err)
	}
	t.Setenv("BEACON_SHELL", zsh)
	t.Setenv("ZDOTDIR", z)
	oldWait := shellPathWait
	shellPathOnce, shellPathVal, shellPathWait = sync.Once{}, "", time.Second // asked afresh, whatever ran before
	t.Cleanup(func() { shellPathOnce, shellPathVal, shellPathWait = sync.Once{}, "", oldWait })
	t0 := time.Now()
	p := shellPath()
	if took := time.Since(t0); took > 2*time.Second || p != "" {
		t.Errorf("first: %q after %v with a limit of 1s", p, took)
	}
	t0 = time.Now()
	shellPath()
	if took := time.Since(t0); took > 50*time.Millisecond {
		t.Errorf("second: %v, asked again", took)
	}
	if !gone("sleep 613") {
		t.Errorf("sleep of the rc file left behind")
	}
}

// D18: a panic in the handler of a request, also in the goroutine of a slow
// one, is answered with "internal error" and does not end the process.
func TestPanicAnswered(t *testing.T) {
	got := make(chan map[string]any)
	go func() {
		got <- safeAnswer("boom", func() map[string]any { var m map[string]int; m["x"] = 1; return nil })
	}()
	if res := <-got; res["ok"] != false || res["err"] != "internal error" {
		t.Errorf("answer %v", res)
	}
	if res := safeAnswer("fine", func() map[string]any { return map[string]any{"ok": true} }); res["ok"] != true {
		t.Errorf("a normal answer changed: %v", res)
	}
}

// saveEnv is a folder for open/save tests: a real path, as the server keeps its root.
func saveEnv(t *testing.T) (*server, *conn, string) {
	root, err := filepath.EvalSymlinks(t.TempDir())
	if err != nil {
		t.Fatal(err)
	}
	return &server{}, &conn{watch: map[string]watched{}}, root
}

func put(t *testing.T, p, text string) {
	t.Helper()
	if err := os.WriteFile(p, []byte(text), 0o644); err != nil {
		t.Fatal(err)
	}
}

func read(t *testing.T, p string) string {
	t.Helper()
	b, err := os.ReadFile(p)
	if err != nil {
		t.Fatal(err)
	}
	return string(b)
}

// edit opens rel, changes its text with f and saves it the way the page does; it returns the save answer.
func edit(t *testing.T, s *server, c *conn, root, rel string, f func(string) string) map[string]any {
	t.Helper()
	o := s.open(c, &request{Path: rel}, root)
	if o["ok"] != true {
		t.Fatalf("open %s: %v", rel, o)
	}
	return s.save(c, &request{Path: rel, Text: f(o["text"].(string)), Mtime: o["mtime"].(int64), CRLF: o["crlf"].(bool)}, root)
}

func noSymlinks(t *testing.T) {
	if runtime.GOOS == "windows" {
		t.Skip("symlinks and hard links need rights on Windows")
	}
}

func TestSaveLineEndings(t *testing.T) {
	s, c, root := saveEnv(t)
	p := filepath.Join(root, "m.txt")
	mixed := "a\r\nb\nc\r\nd\n"
	same := func(x string) string { return x }
	cases := []struct {
		name, start string
		f           func(string) string
		want        string
	}{
		{"mixed unchanged", mixed, same, mixed},
		{"mixed one LF line edited", mixed, func(x string) string { return strings.Replace(x, "b", "B", 1) }, "a\r\nB\nc\r\nd\n"},
		{"mixed line inserted", mixed, func(x string) string { return strings.Replace(x, "c\n", "c\nnew\n", 1) }, "a\r\nb\nc\r\nnew\nd\n"}, // the new line takes the ending of the old line at its place (d),
		{"all CRLF", "x\r\ny\r\n", func(x string) string { return x + "z\n" }, "x\r\ny\r\nz\r\n"},
		{"all LF", "x\ny", same, "x\ny"},
	}
	for _, k := range cases {
		put(t, p, k.start)
		if res := edit(t, s, c, root, "m.txt", k.f); res["ok"] != true {
			t.Errorf("%s: %v", k.name, res)
		} else if got := read(t, p); got != k.want {
			t.Errorf("%s: %q, want %q", k.name, got, k.want)
		}
	}
	if res := s.save(c, &request{Path: "n.txt", Text: "a\nb\n"}, root); res["ok"] != true || read(t, filepath.Join(root, "n.txt")) != "a\nb\n" {
		t.Errorf("new file: %v", res)
	}
}

func TestSaveRefuses(t *testing.T) {
	s, c, root := saveEnv(t)
	p := filepath.Join(root, "f.txt")
	put(t, p, "keep\n")
	cases := []struct{ name, text, err string }{
		{"over 4 MB", strings.Repeat("x", maxFile+1), "file is too large"},
		{"NUL byte", "a\x00b", "not a text file"},
	}
	for _, k := range cases {
		if res := edit(t, s, c, root, "f.txt", func(string) string { return k.text }); res["err"] != k.err || read(t, p) != "keep\n" {
			t.Errorf("%s: %v", k.name, res)
		}
	}
	for _, rel := range []string{"../x.txt", "/x.txt", root + "/x.txt", "a/../../x.txt"} {
		if res := s.save(c, &request{Path: rel, Text: "x"}, root); res["ok"] != false {
			t.Errorf("%s saved: %v", rel, res)
		}
	}
	if _, err := os.Stat(filepath.Join(filepath.Dir(root), "x.txt")); err == nil {
		t.Error("a file appeared outside the folder")
	}
	if os.Geteuid() != 0 {
		_ = os.Chmod(p, 0o444)
		if res := edit(t, s, c, root, "f.txt", func(string) string { return "new" }); res["err"] != "read only" || read(t, p) != "keep\n" {
			t.Errorf("read-only file: %v", res)
		}
		_ = os.Chmod(p, 0o644)
	}
}

func TestSaveNewFoldersAndConflict(t *testing.T) {
	s, c, root := saveEnv(t)
	if res := s.save(c, &request{Path: "a/b/c/new.txt", Text: "hi\n"}, root); res["ok"] != true || read(t, filepath.Join(root, "a", "b", "c", "new.txt")) != "hi\n" {
		t.Fatalf("new file in new folders: %v", res)
	}
	p := filepath.Join(root, "a", "b", "c", "new.txt")
	o := s.open(c, &request{Path: "a/b/c/new.txt"}, root)
	old := time.Now().Add(-time.Hour)
	_ = os.Chtimes(p, old, old) // changed on disk after open
	if res := s.save(c, &request{Path: "a/b/c/new.txt", Text: "x", Mtime: o["mtime"].(int64)}, root); res["err"] != "conflict" {
		t.Errorf("conflict not reported: %v", res)
	}
	o = s.open(c, &request{Path: "a/b/c/new.txt"}, root)
	m := o["mtime"].(int64)
	for i := 0; i < 2; i++ {
		res := s.save(c, &request{Path: "a/b/c/new.txt", Text: "v" + string(rune('0'+i)), Mtime: m}, root)
		if res["ok"] != true {
			t.Fatalf("save %d after a save: %v", i, res)
		}
		m = res["mtime"].(int64)
	}
}

func TestSaveLinks(t *testing.T) {
	noSymlinks(t)
	for _, remote := range []bool{false, true} { // remote: the temporary file is outside the folder, with the in-place fallback
		s, c, root := saveEnv(t)
		if remote {
			s.tmp = t.TempDir()
		}
		out := t.TempDir()
		outFile := filepath.Join(out, "secret.txt")
		put(t, outFile, "outside\n")
		put(t, filepath.Join(root, "in.txt"), "in\n")
		_ = os.Symlink(filepath.Join(out, "none.txt"), filepath.Join(root, "dangling"))
		_ = os.Symlink(outFile, filepath.Join(root, "out"))
		_ = os.Symlink("in.txt", filepath.Join(root, "inner"))
		_ = os.Symlink(out, filepath.Join(root, "dir"))
		_ = os.Mkdir(filepath.Join(root, "pkg"), 0o755)
		_ = os.Symlink("pkg", filepath.Join(root, "idir"))
		put(t, filepath.Join(root, "f"), "")
		for _, rel := range []string{"dangling", "out", "dir/secret.txt", "dir/new.txt", "dir/a/new.txt", "f/x.txt"} {
			if res := s.save(c, &request{Path: rel, Text: "x", Force: true}, root); res["ok"] != false {
				t.Errorf("remote=%v %s saved: %v", remote, rel, res)
			}
		}
		// links inside the folder: what open reads, save writes (to the target; the link stays a link)
		put(t, filepath.Join(root, "pkg", "x.txt"), "x\n")
		for _, rel := range []string{"inner", "idir/x.txt"} {
			if res := edit(t, s, c, root, rel, func(string) string { return "via\n" }); res["ok"] != true {
				t.Errorf("remote=%v %s: %v", remote, rel, res)
			}
		}
		if res := s.save(c, &request{Path: "idir/n/y.txt", Text: "via\n"}, root); res["ok"] != true {
			t.Errorf("remote=%v new file through an inner folder link: %v", remote, res)
		}
		if fi, err := os.Lstat(filepath.Join(root, "inner")); err != nil || fi.Mode()&os.ModeSymlink == 0 || read(t, filepath.Join(root, "in.txt")) != "via\n" || read(t, filepath.Join(root, "pkg", "n", "y.txt")) != "via\n" {
			t.Errorf("remote=%v: saving through an inner link went wrong", remote)
		}
		put(t, filepath.Join(root, "in.txt"), "in\n")
		if fi, err := os.Lstat(filepath.Join(root, "dangling")); err != nil || fi.Mode()&os.ModeSymlink == 0 {
			t.Errorf("remote=%v: the dangling symlink was replaced", remote)
		}
		if _, err := os.Stat(filepath.Join(out, "none.txt")); err == nil || read(t, outFile) != "outside\n" || read(t, filepath.Join(root, "in.txt")) != "in\n" {
			t.Errorf("remote=%v: something was written through a symlink", remote)
		}
		if _, err := os.Stat(filepath.Join(out, "new.txt")); err == nil {
			t.Errorf("remote=%v: a file was created through a symlinked folder", remote)
		}
		// hard link: both names see the new text and stay one file
		a, b := filepath.Join(root, "h1.txt"), filepath.Join(root, "h2.txt")
		put(t, a, "one\n")
		if err := os.Link(a, b); err != nil {
			t.Fatal(err)
		}
		if res := edit(t, s, c, root, "h1.txt", func(string) string { return "two\n" }); res["ok"] != true {
			t.Errorf("remote=%v hard link: %v", remote, res)
		}
		st, _ := os.Stat(a)
		if read(t, b) != "two\n" || linkCount(st) != 2 {
			t.Errorf("remote=%v: hard link broken (%q, %d links)", remote, read(t, b), linkCount(st))
		}
	}
}

func TestSaveEndingsFollowDisk(t *testing.T) {
	s, c, root := saveEnv(t)
	p := filepath.Join(root, "m.txt")
	put(t, p, "a\r\nb\nc\n")
	o := s.open(c, &request{Path: "m.txt"}, root)
	m, crlf := o["mtime"].(int64), o["crlf"].(bool)
	for i := 0; i < 2; i++ { // the only CRLF line deleted, then saved twice the way the page does
		res := s.save(c, &request{Path: "m.txt", Text: "b\nc\n", Mtime: m, CRLF: crlf}, root)
		if res["ok"] != true || read(t, p) != "b\nc\n" {
			t.Fatalf("save %d: %v %q", i, res, read(t, p))
		}
		m, crlf = res["mtime"].(int64), res["crlf"].(bool)
	}
	put(t, p, "x\ny\n") // became LF outside; the page still asks for CRLF
	if res := s.save(c, &request{Path: "m.txt", Text: "x\ny\nz\n", CRLF: true, Force: true}, root); res["ok"] != true || read(t, p) != "x\ny\nz\n" {
		t.Errorf("LF on disk: %v %q", res, read(t, p))
	}
	if os.Geteuid() != 0 && runtime.GOOS != "windows" { // a writable file in a folder without write permission
		d := filepath.Join(root, "ro")
		_ = os.Mkdir(d, 0o755)
		put(t, filepath.Join(d, "w.txt"), "old\n")
		_ = os.Chmod(d, 0o555)
		defer os.Chmod(d, 0o755)
		if res := edit(t, s, c, root, "ro/w.txt", func(string) string { return "new\n" }); res["ok"] != true || read(t, filepath.Join(d, "w.txt")) != "new\n" {
			t.Errorf("file in a read-only folder: %v", res)
		}
	}
}

// fakeTree writes files (slash paths) under d.
func fakeTree(t *testing.T, d string, files map[string]string) {
	t.Helper()
	for name, text := range files {
		p := filepath.Join(d, filepath.FromSlash(name))
		if err := os.MkdirAll(filepath.Dir(p), 0o700); err != nil {
			t.Fatal(err)
		}
		if err := os.WriteFile(p, []byte(text), 0o600); err != nil {
			t.Fatal(err)
		}
	}
}

var beaconMarks = map[string]string{
	"go.mod": "module beacon\n\ngo 1.21\n", "main.go": "package main\n",
	"web/index.html": "<html>__BEACON_PAGE__</html>", "web/git.html": "beacon-close-git",
	"live/driver.js": "//", "live/runtime.js": "//",
}

// A project with web/index.html and live/driver.js in the working folder is
// never taken for Beacon's sources; a repo around the executable is.
func TestSourceDir(t *testing.T) {
	root, _ := filepath.EvalSymlinks(t.TempDir())
	proj := filepath.Join(root, "proj")
	fakeTree(t, proj, map[string]string{"web/index.html": "__BEACON_PAGE__ hostile", "live/driver.js": "evil()"})
	wd, _ := os.Getwd()
	if err := os.Chdir(proj); err != nil {
		t.Fatal(err)
	}
	defer os.Chdir(wd)
	if d := sourceDir(filepath.Join(root, "bin", "beacon"), ""); d != "" {
		t.Fatalf("cwd project accepted: %q", d)
	}
	if d := sourceDir(filepath.Join(proj, "beacon"), ""); d != "" {
		t.Fatalf("project without go.mod accepted next to the executable: %q", d)
	}
	repo := filepath.Join(root, "repo")
	fakeTree(t, repo, beaconMarks)
	if d := sourceDir(filepath.Join(repo, "beacon"), ""); d != repo {
		t.Fatalf("repo next to executable: %q", d)
	}
	if d := sourceDir(filepath.Join(repo, "bin", "x", "beacon"), ""); d != repo {
		t.Fatalf("repo two levels up: %q", d)
	}
}

// BEACON_DEV counts only when it names a folder with all the marks.
func TestSourceDirDev(t *testing.T) {
	root, _ := filepath.EvalSymlinks(t.TempDir())
	repo := filepath.Join(root, "repo")
	fakeTree(t, repo, beaconMarks)
	if d := sourceDir("", repo); d != repo {
		t.Fatalf("BEACON_DEV repo: %q", d)
	}
	for _, drop := range []string{"go.mod", "live/runtime.js", "web/index.html"} {
		other := filepath.Join(root, "no-"+filepath.Base(drop))
		m := map[string]string{}
		for k, v := range beaconMarks {
			if k != drop {
				m[k] = v
			}
		}
		fakeTree(t, other, m)
		if d := sourceDir(filepath.Join(repo, "beacon"), other); d != "" {
			t.Fatalf("BEACON_DEV without %s accepted: %q", drop, d)
		}
	}
	fakeTree(t, filepath.Join(root, "othermod"), beaconMarks)
	fakeTree(t, filepath.Join(root, "othermod"), map[string]string{"go.mod": "module beacon2\n"})
	if d := sourceDir("", filepath.Join(root, "othermod")); d != "" {
		t.Fatalf("other module accepted: %q", d)
	}
}

// Stale live-* folders and commit folders of dead servers go; the current
// ones, live servers' ones and anything foreign stay.
func TestRemoteClean(t *testing.T) {
	own := t.TempDir()
	tmp := filepath.Join(own, "tmp")
	for _, d := range []string{"live-aaaa", "live-cur", "keep", "tmp/beacon-commit-111-1", "tmp/beacon-commit-222-2", "tmp/beacon-commit-333", "tmp/other-commit-111-1"} {
		if err := os.MkdirAll(filepath.Join(own, filepath.FromSlash(d)), 0o700); err != nil {
			t.Fatal(err)
		}
	}
	fakeTree(t, own, map[string]string{"tmp/beacon-commit-111-1/ready": "", "live-file": "x", "tmp/beacon-commit-9-file": "x"})
	remoteClean(own, tmp, "live-cur", func(pid int) bool { return pid == 222 })
	for d, want := range map[string]bool{"live-aaaa": false, "tmp/beacon-commit-111-1": false, "tmp/beacon-commit-333": false,
		"live-cur": true, "keep": true, "live-file": true, "tmp/beacon-commit-222-2": true, "tmp/other-commit-111-1": true, "tmp/beacon-commit-9-file": true} {
		if _, err := os.Stat(filepath.Join(own, filepath.FromSlash(d))); (err == nil) != want {
			t.Errorf("%s: exists=%v, want %v", d, err == nil, want)
		}
	}
}

// The cleanups run once, the last added first.
func TestRunCleanupsOnce(t *testing.T) {
	exitMu.Lock()
	saved, savedDone := exitFns, exitDone
	exitFns, exitDone = nil, false
	exitMu.Unlock()
	defer func() { exitMu.Lock(); exitFns, exitDone = saved, savedDone; exitMu.Unlock() }()
	var got []int
	atExit(func() { got = append(got, 1) })
	atExit(func() { got = append(got, 2) })
	runCleanups()
	runCleanups()
	if len(got) != 2 || got[0] != 2 || got[1] != 1 {
		t.Fatalf("cleanups ran %v", got)
	}
}

// gitRepo makes a repository with one commit of a.txt (fifty numbered lines).
func gitRepo(t *testing.T) string {
	d := t.TempDir()
	var sb strings.Builder
	for i := 1; i <= 50; i++ {
		sb.WriteString(strconv.Itoa(i) + "\n")
	}
	put(t, filepath.Join(d, "a.txt"), sb.String())
	run(t, d, "git", "init", "-q", "-b", "main")
	run(t, d, "git", "add", ".")
	run(t, d, "git", "-c", "user.name=t", "-c", "user.email=t@t", "commit", "-qm", "one")
	return d
}

func headHash(t *testing.T, d string) string {
	out, err := git(d, "rev-parse", "HEAD")
	if err != nil {
		t.Fatal(err)
	}
	return strings.TrimSpace(string(out))
}

// D26: branch names are judged by git, not by a pattern.
func TestGoodRef(t *testing.T) {
	for _, n := range []string{"main", "фича/вход", "fix#12", "tmp/x&y", "origin/a+b"} {
		if !goodRef(n) {
			t.Errorf("%q refused", n)
		}
	}
	for _, n := range []string{"", "-d", "-x", "HEAD", "@", "@{-1}", "a..b", "x@{u}", "a:b", "a^", "x^", "a~1", "a b", "a\x00b"} {
		if goodRef(n) {
			t.Errorf("%q accepted", n)
		}
	}
	d := gitRepo(t)
	for _, n := range []string{"tmp/x&y", "ветка"} {
		run(t, d, "git", "branch", n)
	}
	if r := gitLog(d, "tmp/x&y"); r["scope"] != "tmp/x&y" {
		t.Errorf("graph of tmp/x&y: scope %v", r["scope"])
	}
	if r := gitBranchDelete(d, "ветка", false); r["ok"] != true {
		t.Errorf("delete ветка: %v", r)
	}
}

// D24: a renamed file is diffed against its old name.
func TestRenameDiff(t *testing.T) {
	d := gitRepo(t)
	run(t, d, "git", "mv", "a.txt", "b.txt")
	put(t, filepath.Join(d, "b.txt"), strings.Replace(read(t, filepath.Join(d, "b.txt")), "7\n", "seven\n", 1))
	run(t, d, "git", "add", ".")
	check := func(hash string) {
		fs := gitShow(d, hash)["files"].([]map[string]any)
		if len(fs) != 1 || fs[0]["k"] != "R" || fs[0]["from"] != "a.txt" || fs[0]["add"] != 1 || fs[0]["del"] != 1 {
			t.Fatalf("%s files: %v", hash, fs)
		}
		p, _ := gitDiff(d, hash, "b.txt", "a.txt")["patch"].(string)
		if !strings.Contains(p, "rename from a.txt") || strings.Contains(p, "new file") || strings.Count(p, "\n+") != 2 {
			t.Fatalf("%s patch:\n%s", hash, p)
		}
	}
	check(workTree)
	run(t, d, "git", "-c", "user.name=t", "-c", "user.email=t@t", "commit", "-qm", "two")
	check(headHash(t, d))
}

// D25: past maxFiles the list is cut and says how many there are.
func TestFilesTotal(t *testing.T) {
	d := gitRepo(t)
	if err := os.Mkdir(filepath.Join(d, "n"), 0o755); err != nil {
		t.Fatal(err)
	}
	for i := 0; i < maxFiles+3; i++ {
		put(t, filepath.Join(d, "n", strconv.Itoa(i)+".txt"), "x\n")
	}
	put(t, filepath.Join(d, "a.txt"), "changed\n")
	r := gitShow(d, workTree)
	if n := len(r["files"].([]map[string]any)); n != maxFiles || r["total"] != maxFiles+4 {
		t.Fatalf("worktree: %d files, total %v", n, r["total"])
	}
	run(t, d, "git", "add", ".")
	run(t, d, "git", "-c", "user.name=t", "-c", "user.email=t@t", "commit", "-qm", "many")
	r = gitShow(d, headHash(t, d))
	if n := len(r["files"].([]map[string]any)); n != maxFiles || r["total"] != maxFiles+4 {
		t.Fatalf("commit: %d files, total %v", n, r["total"])
	}
}

// The server side of a branch is deleted by its full name, and only when the upstream is a branch.
func TestRemoteDeleteFullName(t *testing.T) {
	d, bare := gitRepo(t), t.TempDir()
	run(t, bare, "git", "init", "-q", "--bare")
	run(t, d, "git", "remote", "add", "origin", bare)
	run(t, d, "git", "branch", "feat")
	run(t, d, "git", "push", "-q", "-u", "origin", "feat", "refs/heads/feat:refs/tags/feat")
	if r := gitRemoteDelete(d, "feat"); r["ok"] != true {
		t.Fatalf("delete feat: %v", r)
	}
	if out, _ := git(bare, "for-each-ref", "--format=%(refname)"); strings.TrimSpace(string(out)) != "refs/tags/feat" {
		t.Fatalf("on the server: %q (the tag must stay, the branch go)", out)
	}
	for _, up := range []string{"refs/tags/v1", "HEAD", "v1"} { // an upstream that is not a branch is never pushed
		run(t, d, "git", "config", "branch.feat.merge", up)
		if r := gitRemoteDelete(d, "feat"); r["err"] != "no remote branch" {
			t.Errorf("upstream %s: %v", up, r)
		}
	}
}

// ---------- D16: the link's key lets in one browser once ----------

func keyServer() *server {
	return &server{token: "cookie-secret", key: "k1", jar: "beacon1", hosts: map[string]bool{"127.0.0.1:1": true}}
}

func hit(s *server, method, target string, hdr map[string]string) *httptest.ResponseRecorder {
	r := httptest.NewRequest(method, "http://127.0.0.1:1"+target, nil)
	for k, v := range hdr {
		r.Header.Set(k, v)
	}
	w := httptest.NewRecorder()
	s.ServeHTTP(w, r)
	return w
}

func cookieOf(w *httptest.ResponseRecorder) string {
	for _, c := range w.Result().Cookies() {
		if c.Name == "beacon1" {
			return c.Value
		}
	}
	return ""
}

func TestKeyOnce(t *testing.T) {
	s := keyServer()
	w := hit(s, "GET", "/?t=k1", nil)
	if w.Code != http.StatusSeeOther || w.Header().Get("Location") != "/" || cookieOf(w) != "cookie-secret" || w.Result().Cookies()[0].MaxAge != 30*24*3600 {
		t.Fatalf("first visit: %d %q cookie %q", w.Code, w.Header().Get("Location"), cookieOf(w))
	}
	if w := hit(s, "GET", "/?t=k1", nil); w.Code != http.StatusForbidden || cookieOf(w) != "" {
		t.Fatalf("spent key again: %d cookie %q", w.Code, cookieOf(w))
	}
	ck := map[string]string{"Cookie": "beacon1=cookie-secret"}
	if w := hit(s, "GET", "/", ck); w.Code != http.StatusOK {
		t.Fatalf("with cookie: %d", w.Code)
	}
	if w := hit(s, "GET", "/?t=k1", ck); w.Code != http.StatusSeeOther || cookieOf(w) != "" {
		t.Fatalf("link again in the same browser: %d", w.Code)
	}
	for _, p := range []string{"/", "/git"} {
		if w := hit(s, "GET", p, ck); w.Code != http.StatusOK || w.Header().Get("Content-Security-Policy") != "frame-ancestors 'self'" {
			t.Fatalf("%s with cookie: %d CSP %q", p, w.Code, w.Header().Get("Content-Security-Policy"))
		}
	}
	if w := hit(s, "GET", "/?t=k1", nil); w.Body.String() != keyRefused+"\n" || w.Header().Get("Content-Type") != "text/plain; charset=utf-8" {
		t.Fatalf("refusal: %q %q", w.Body.String(), w.Header().Get("Content-Type"))
	}
}

func TestKeyNotSpent(t *testing.T) {
	s := keyServer()
	cases := []struct {
		method, target string
		hdr            map[string]string
	}{
		{"GET", "/?t=wrong", nil},
		{"GET", "/?t=", nil},
		{"HEAD", "/?t=k1", nil},
		{"GET", "/?t=k1", map[string]string{"Sec-Purpose": "prefetch"}},
		{"GET", "/?t=k1", map[string]string{"Purpose": "prefetch"}},
		{"GET", "/?t=k1", map[string]string{"X-Purpose": "preview"}},
		{"GET", "/?t=k1", map[string]string{"Sec-Fetch-Dest": "iframe"}},
	}
	for _, c := range cases {
		if w := hit(s, c.method, c.target, c.hdr); w.Code != http.StatusForbidden || cookieOf(w) != "" {
			t.Fatalf("%s %s %v: %d cookie %q", c.method, c.target, c.hdr, w.Code, cookieOf(w))
		}
	}
	r := httptest.NewRequest("GET", "http://evil.example:1/?t=k1", nil)
	w := httptest.NewRecorder()
	s.ServeHTTP(w, r)
	if w.Code != http.StatusForbidden || cookieOf(w) != "" {
		t.Fatalf("wrong Host: %d", w.Code)
	}
	if w := hit(s, "GET", "/?t=k1", map[string]string{"Sec-Fetch-Dest": "document"}); cookieOf(w) != "cookie-secret" {
		t.Fatalf("the key was spent by a refused request: %d", w.Code)
	}
}

func TestKeyRace(t *testing.T) {
	s := keyServer()
	var wg sync.WaitGroup
	var mu sync.Mutex
	won := 0
	for i := 0; i < 50; i++ {
		wg.Add(1)
		go func() {
			defer wg.Done()
			if cookieOf(hit(s, "GET", "/?t=k1", nil)) != "" {
				mu.Lock()
				won++
				mu.Unlock()
			}
		}()
	}
	wg.Wait()
	if won != 1 {
		t.Fatalf("%d requests got the cookie", won)
	}
}

func TestNoCookieRefused(t *testing.T) {
	s := keyServer()
	for _, p := range []string{"/", "/git", "/ws"} {
		if w := hit(s, "GET", p, map[string]string{"Origin": "http://127.0.0.1:1"}); w.Code != http.StatusForbidden {
			t.Fatalf("%s without cookie: %d", p, w.Code)
		}
	}
	if w := hit(s, "GET", "/other", nil); w.Code != http.StatusNotFound {
		t.Fatalf("/other: %d", w.Code)
	}
}

// The ssh server build takes the working folder only when it is Beacon's own
// source folder, and only when no source folder was found otherwise.
func TestBuildDir(t *testing.T) {
	root, _ := filepath.EvalSymlinks(t.TempDir())
	repo := filepath.Join(root, "repo")
	fakeTree(t, repo, beaconMarks)
	if d := buildDir("", repo); d != repo {
		t.Fatalf("beacon cwd: %q", d)
	}
	foreign := filepath.Join(root, "foreign")
	fakeTree(t, foreign, beaconMarks)
	fakeTree(t, foreign, map[string]string{"go.mod": "module example.com/proj\n"})
	if d := buildDir("", foreign); d != "" {
		t.Fatalf("foreign module accepted: %q", d)
	}
	suffix := filepath.Join(root, "suffix")
	fakeTree(t, suffix, beaconMarks)
	fakeTree(t, suffix, map[string]string{"go.mod": "module beacon-fork\n"})
	if d := buildDir("", suffix); d != "" {
		t.Fatalf("module with suffix accepted: %q", d)
	}
	nomod := filepath.Join(root, "nomod")
	fakeTree(t, nomod, map[string]string{"main.go": "package main\n", "web/index.html": "__BEACON_PAGE__", "web/git.html": "x", "live/driver.js": "//", "live/runtime.js": "//"})
	if d := buildDir("", nomod); d != "" {
		t.Fatalf("folder without go.mod accepted: %q", d)
	}
	if d := buildDir("/elsewhere/src", repo); d != "/elsewhere/src" {
		t.Fatalf("src must win over cwd: %q", d)
	}
}
