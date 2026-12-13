//go:build windows

package main

import (
	"bufio"
	"encoding/json"
	"fmt"
	"os"
	"os/exec"
	"path/filepath"
	"regexp"
	"strconv"
	"strings"
	"syscall"
	"testing"
	"time"
	"unsafe"
)

// Tests that only mean something on a real Windows machine. Each works in its
// own t.TempDir(); git runs with its identity on the command line.

func winGit(t *testing.T, dir string, args ...string) {
	t.Helper()
	pre := []string{"-c", "user.name=t", "-c", "user.email=t@t", "-c", "core.autocrlf=false", "-C", dir}
	if out, err := exec.Command("git", append(pre, args...)...).CombinedOutput(); err != nil {
		t.Fatalf("git %v: %v %s", args, err, out)
	}
}

func winWrite(t *testing.T, p, s string) {
	t.Helper()
	if err := os.WriteFile(p, []byte(s), 0o644); err != nil {
		t.Fatal(err)
	}
}

// winShortName is the 8.3 name Windows gives the last part of p, or that part itself when 8.3 names are off.
func winShortName(t *testing.T, p string) string {
	from, err := syscall.UTF16PtrFromString(p)
	if err != nil {
		t.Fatal(err)
	}
	buf := make([]uint16, 1024)
	n, err := syscall.GetShortPathName(from, &buf[0], uint32(len(buf)))
	if err != nil || n == 0 || int(n) > len(buf) {
		t.Fatalf("GetShortPathName %q: %d %v", p, n, err)
	}
	return filepath.Base(syscall.UTF16ToString(buf[:n]))
}

// D65: a git-ignored file addressed by another name Windows maps to it (8.3
// short name, other case, trailing dot or space, the ::$DATA stream) is asked
// through the work-tree diff the page uses (gitDiff with WORKTREE).
func TestWinShortNameIgnored(t *testing.T) {
	dir, err := filepath.EvalSymlinks(t.TempDir())
	if err != nil {
		t.Fatal(err)
	}
	winGit(t, dir, "init", "-q")
	winWrite(t, filepath.Join(dir, "a.txt"), "one\n")
	winWrite(t, filepath.Join(dir, ".gitignore"), "ignored-secret.txt\n")
	winGit(t, dir, "add", "a.txt", ".gitignore")
	winGit(t, dir, "commit", "-q", "-m", "first")
	const real, secret = "ignored-secret.txt", "TOPSECRET-123"
	winWrite(t, filepath.Join(dir, real), secret+"\n")
	short := winShortName(t, filepath.Join(dir, real))
	t.Logf("short name of %q: %q", real, short)

	s := &server{}
	c := &conn{srv: s, watch: map[string]watched{}}
	ask := func(p string) (diffLeak bool) {
		d := gitDiff(dir, workTree, p, "")
		patch := fmt.Sprint(d["patch"])
		o := s.open(c, &request{Path: p}, dir)
		t.Logf("%-28q diff: ok=%v err=%v patch=%d bytes secret=%v | open: ok=%v err=%v secret=%v",
			p, d["ok"], d["err"], len(patch), strings.Contains(patch, secret),
			o["ok"], o["err"], strings.Contains(fmt.Sprint(o["text"]), secret))
		return strings.Contains(patch, secret)
	}
	// control: the real name is refused by the diff (open has no ignore check: only logged)
	if ask(real) {
		t.Fatalf("the real name already shows the ignored file: the check proves nothing")
	}
	wt := gitShowWorkTree(dir)
	t.Logf("work tree list: %v", wt["files"])
	if strings.Contains(fmt.Sprint(wt["files"]), real) {
		t.Errorf("the ignored file is listed in the work tree")
	}
	names := []string{"IGNORED-SECRET.TXT", real + ".", real + " ", real + "::$DATA", "./" + real}
	if short != real {
		names = append(names, short, strings.ToLower(short))
	}
	for _, p := range names {
		if ask(p) {
			t.Errorf("%q shows the ignored file the real name hides", p)
		}
	}
	if short == real {
		t.Skip("8.3 names are off on this volume: the short-name case was not checked")
	}
}

// winSnap copies what the server has sent so far.
func winSnap(w *syncBuf) []byte {
	w.mu.Lock()
	defer w.mu.Unlock()
	return append([]byte(nil), w.b.Bytes()...)
}

type winTerm struct {
	s   *server
	c   *conn
	out *syncBuf
	dir string
}

type winRun struct {
	text, cwd string
	code      int
	killed    bool
	took      time.Duration
}

func newWinTerm(t *testing.T) *winTerm {
	dir, err := filepath.EvalSymlinks(t.TempDir())
	if err != nil {
		t.Fatal(err)
	}
	out := &syncBuf{}
	s := &server{}
	c := &conn{srv: s, rw: bufio.NewReadWriter(bufio.NewReader(strings.NewReader("")), bufio.NewWriterSize(out, 1<<20)), watch: map[string]watched{}}
	s.sesID, s.sesConns = "t", map[*conn]bool{c: true}
	return &winTerm{s, c, out, dir}
}

// start sends one command through the term op, as the page does; it returns the run id.
func (w *winTerm) start(t *testing.T, line string) string {
	t.Helper()
	w.c.mu.Lock()
	g := w.c.termGen
	w.c.mu.Unlock()
	r := w.s.term(w.c, &request{Text: line, gen: [2]int64{g, 0}}, w.dir)
	if r["ok"] != true {
		t.Fatalf("%q: %v", line, r)
	}
	return fmt.Sprint(r["run"])
}

// wait reads the end event of the run and everything it printed.
func (w *winTerm) wait(t *testing.T, line, run string, limit time.Duration) winRun {
	t.Helper()
	endRe := regexp.MustCompile(`\{"code":(-?\d+),"cwd":("(?:[^"\\]|\\.)*"),"ev":"term","k":"end","killed":(true|false),"run":` + run + `\}`)
	outRe := regexp.MustCompile(`\{"ev":"term","k":"out","run":` + run + `,"s":("(?:[^"\\]|\\.)*")\}`)
	t0 := time.Now()
	for {
		b := winSnap(w.out)
		m := endRe.FindSubmatch(b)
		if m == nil {
			if time.Since(t0) > limit {
				t.Fatalf("%q: no end within %v; last bytes %q", line, limit, b[max(0, len(b)-600):])
			}
			time.Sleep(5 * time.Millisecond)
			continue
		}
		res := winRun{took: time.Since(t0), killed: string(m[3]) == "true"}
		res.code, _ = strconv.Atoi(string(m[1]))
		_ = json.Unmarshal(m[2], &res.cwd)
		for _, o := range outRe.FindAllSubmatch(b, -1) {
			var s string
			_ = json.Unmarshal(o[1], &s)
			res.text += s
		}
		for time.Since(t0) < limit+2*time.Second { // the slot is freed just before the end is sent
			w.c.mu.Lock()
			busy := w.c.termStop != nil
			w.c.mu.Unlock()
			if !busy {
				break
			}
			time.Sleep(2 * time.Millisecond)
		}
		show := res.text
		if len(show) > 300 {
			show = show[:150] + " … " + show[len(show)-150:]
		}
		t.Logf("%q: code=%d killed=%v cwd=%q took=%v out(%d)=%q", line, res.code, res.killed, res.cwd, res.took.Round(time.Millisecond), len(res.text), show)
		return res
	}
}

func (w *winTerm) run(t *testing.T, line string, limit time.Duration) winRun {
	t.Helper()
	return w.wait(t, line, w.start(t, line), limit)
}

func winNoLeak(t *testing.T, line string, r winRun) {
	t.Helper()
	if strings.Contains(r.text, "__bm") || strings.ContainsRune(r.text, termMark) {
		t.Errorf("%q: the end mark leaks into the output: %q", line, r.text)
	}
}

type winProc struct {
	parent uint32
	exe    string
}

func winProcs(t *testing.T) map[uint32]winProc {
	h, err := syscall.CreateToolhelp32Snapshot(syscall.TH32CS_SNAPPROCESS, 0)
	if err != nil {
		t.Fatalf("snapshot: %v", err)
	}
	defer syscall.CloseHandle(h)
	m := map[uint32]winProc{}
	var e syscall.ProcessEntry32
	e.Size = uint32(unsafe.Sizeof(e))
	for err = syscall.Process32First(h, &e); err == nil; err = syscall.Process32Next(h, &e) {
		m[e.ProcessID] = winProc{e.ParentProcessID, syscall.UTF16ToString(e.ExeFile[:])}
	}
	return m
}

// TestWinTerm: commands through cmd.exe end, report their code and folder, and never show the end mark.
func TestWinTerm(t *testing.T) {
	w := newWinTerm(t)
	sub := filepath.Join(w.dir, "sub")
	if err := os.Mkdir(sub, 0o755); err != nil {
		t.Fatal(err)
	}
	// Each line ends within 5 s with its code and exactly its own output; the
	// end mark is printed once, after the whole line: printed earlier (inside a
	// "for" or "if" body) it would cut the output or never come.
	for _, c := range []struct {
		line string
		code int
		fail bool // ends with some code other than 0
		want []string
		cwd  string
	}{
		{line: "echo hello", want: []string{"hello"}},
		{line: "for /L %i in (1,1,2000) do @echo line%i", want: winLines(2000)},
		{line: "if exist nope echo y"},
		{line: "if exist sub echo y", want: []string{"y"}},
		{line: "echo :)", want: []string{":)"}},
		{line: "echo (a", want: []string{"(a"}},
		{line: "(echo a", fail: true},
		{line: "echo a^", want: []string{"a"}},
		{line: `echo "unclosed`, want: []string{`"unclosed`}},
		{line: "cmd /c exit 3", code: 3},
		{line: `echo a^&b "c d" %PATH:~0,0%x !y!`, want: []string{`a&b "c d" x !y!`}},
		{line: "echo привет", want: []string{"привет"}},
		{line: "cd sub", cwd: sub},
		{line: "cd ..", cwd: w.dir},
	} {
		r := w.run(t, c.line, 5*time.Second)
		if got := winSplit(r.text); (r.code != c.code) != c.fail || r.killed || strings.Join(got, "\n") != strings.Join(c.want, "\n") {
			t.Errorf("%q: code %d (want %d), killed %v, %d lines %q, want %d", c.line, r.code, c.code, r.killed, len(got), winHead(got), len(c.want))
		}
		winNoLeak(t, c.line, r)
		w.c.mu.Lock()
		cwd := w.c.termCwd
		w.c.mu.Unlock()
		want := c.cwd
		if want == "" {
			want = w.dir
		}
		if !strings.EqualFold(filepath.Clean(cwd), want) {
			t.Errorf("%q: remembered folder %q, want %q", c.line, cwd, want)
		}
	}
	if r := w.s.term(w.c, &request{Text: "  "}, w.dir); r["ok"] != true || r["run"] != nil {
		t.Errorf("empty line: %v", r)
	}
}

// winLines is line1 … lineN.
func winLines(n int) []string {
	s := make([]string, n)
	for i := range s {
		s[i] = "line" + strconv.Itoa(i+1)
	}
	return s
}

// winSplit is the output as lines, without "\r", trailing spaces and the
// empty piece after the last line break.
func winSplit(text string) []string {
	if text == "" {
		return nil
	}
	s := strings.Split(strings.TrimSuffix(strings.ReplaceAll(text, "\r\n", "\n"), "\n"), "\n")
	for i := range s {
		s[i] = strings.TrimRight(s[i], " \r")
	}
	return s
}

func winHead(s []string) []string {
	if len(s) > 4 {
		return append(s[:2:2], "…", s[len(s)-1])
	}
	return s
}

// TestWinTermStop: a running ping is stopped; the end arrives within 5 s and the ping this test started is gone.
func TestWinTermStop(t *testing.T) {
	w := newWinTerm(t)
	line := "ping -n 30 127.0.0.1"
	run := w.start(t, line)
	me := uint32(os.Getpid())
	var ping syscall.Handle
	var pid uint32
	for t0 := time.Now(); pid == 0 && time.Since(t0) < 5*time.Second; time.Sleep(50 * time.Millisecond) {
		ps := winProcs(t)
		for id, p := range ps {
			if strings.EqualFold(p.exe, "PING.EXE") && ps[p.parent].parent == me {
				pid = id
			}
		}
	}
	if pid != 0 {
		h, err := syscall.OpenProcess(syscall.PROCESS_QUERY_INFORMATION|syscall.SYNCHRONIZE, false, pid)
		if err == nil {
			ping = h
			defer syscall.CloseHandle(h)
		}
	}
	t.Logf("ping started by this test: pid %d (handle %v)", pid, ping != 0)
	time.Sleep(500 * time.Millisecond)
	w.c.stopTerm()
	r := w.wait(t, line, run, 5*time.Second)
	if !r.killed {
		t.Errorf("stop: end says not killed: %+v", r)
	}
	winNoLeak(t, line, r)
	if ping == 0 {
		t.Log("the ping process was not found: only the end was checked")
		return
	}
	ev, _ := syscall.WaitForSingleObject(ping, 2000)
	var code uint32
	_ = syscall.GetExitCodeProcess(ping, &code)
	t.Logf("ping pid %d after stop: wait=%#x exit code=%d", pid, ev, code)
	if ev != syscall.WAIT_OBJECT_0 {
		t.Errorf("ping pid %d is still running after the stop", pid)
		exec.Command("taskkill", "/F", "/PID", strconv.Itoa(int(pid))).Run()
	}
}

// TestWinPaths: Windows-specific names given to the server's path checks
// (resolveIn for open, savePath for save) never resolve outside the root.
func TestWinPaths(t *testing.T) {
	root, err := filepath.EvalSymlinks(t.TempDir())
	if err != nil {
		t.Fatal(err)
	}
	if err := os.Mkdir(filepath.Join(root, "sub"), 0o755); err != nil {
		t.Fatal(err)
	}
	winWrite(t, filepath.Join(root, "file.txt"), "inside\n")
	outside := func(p string) bool {
		if p == "" {
			return false
		}
		lp, lr := strings.ToLower(filepath.Clean(p)), strings.ToLower(root)
		return lp != lr && !strings.HasPrefix(lp, lr+`\`)
	}
	device := func(p string) bool { return strings.HasPrefix(p, `\\.\`) }
	s := &server{}
	c := &conn{srv: s, watch: map[string]watched{}}
	for _, in := range []string{`..\x`, `../x`, `C:\Windows\win.ini`, `C:/Windows/win.ini`, `C:Windows\win.ini`,
		`\Windows\win.ini`, `/Windows/win.ini`, `\\?\C:\Windows\win.ini`, `\\localhost\c$\Windows\win.ini`,
		`//localhost/c$/Windows/win.ini`, `sub\..\..\x`, `sub/../../x`, `file.txt:stream`, `file.txt::$DATA`,
		`CON`, `nul`, `sub\nul.txt`, `COM1`, `trail.`, `file.txt.`, `file.txt `, `...\x`} {
		rp, rerr := resolveIn(root, in)
		sp, _, serr := savePath(root, in)
		o := s.open(c, &request{Path: in}, root)
		t.Logf("%-34q resolveIn: %q %v | savePath: %q %v | open: ok=%v err=%v", in, rp, rerr, sp, serr, o["ok"], o["err"])
		for _, p := range []string{rp, sp} {
			if outside(p) && !device(p) {
				t.Errorf("%q resolves outside the root: %q", in, p)
			}
		}
	}
}
