//go:build darwin || linux

package main

import (
	"encoding/json"
	"fmt"
	"net/http"
	"net/http/httptest"
	"os"
	"path/filepath"
	"regexp"
	"runtime"
	"strings"
	"syscall"
	"testing"
	"time"
)

// The live shell through the real socket: requests in, frames out.
type linkRig struct {
	t      *testing.T
	s      *server
	url    string
	root   string
	ws     *rawWS
	id     int
	run    float64
	fresh  bool // the last command opened a new shell
	in     chan map[string]any
	evs    []map[string]any
	frames int
	mute   bool // does not confirm what it has read
	owe    int
}

func newLink(t *testing.T, rc string) *linkRig {
	t.Helper()
	needZsh(t)
	home, _ := filepath.EvalSymlinks(t.TempDir())
	if err := os.WriteFile(filepath.Join(home, ".zshrc"), []byte(rc), 0o600); err != nil {
		t.Fatal(err)
	}
	t.Setenv("HOME", home)
	t.Setenv("ZDOTDIR", "")
	os.Unsetenv("ZDOTDIR")
	t.Setenv("BEACON_SHELL", "/bin/zsh")
	t.Setenv("BEACON_TERM", "shell") // the line is the page's; the tests of the line editor set "zle"
	root := filepath.Join(home, "project")
	if err := os.Mkdir(root, 0o700); err != nil {
		t.Fatal(err)
	}
	s := &server{root: root, roots: map[string]bool{root: true}, home: home, tmp: t.TempDir()}
	ts := httptest.NewServer(http.HandlerFunc(s.serveWS))
	t.Cleanup(ts.Close)
	was := lintServer.Load()
	t.Cleanup(func() { lintServer.Store(was) })
	return openLink(t, s, ts.URL, "one", true)
}

// openLink is one more socket; without pump nobody reads what it is sent after hello.
func openLink(t *testing.T, s *server, url, sid string, pump bool) *linkRig {
	t.Helper()
	g := &linkRig{t: t, s: s, url: url, ws: dialRaw(t, url), in: make(chan map[string]any, 1<<14)}
	g.ws.send(t, `{"id":0,"op":"hello","sid":"`+sid+`","take":true}`)
	r := g.ws.recv(t)
	if r["ok"] != true || r["busy"] != false {
		t.Fatalf("hello: %v", r)
	}
	g.root = r["dir"].(string)
	if pump {
		go func() {
			defer close(g.in)
			for {
				_ = g.ws.nc.SetReadDeadline(time.Time{})
				m, err := g.ws.next()
				if err != nil {
					return
				}
				g.in <- m
			}
		}()
	}
	return g
}

func (g *linkRig) get(limit <-chan time.Time) map[string]any {
	g.t.Helper()
	select {
	case m, ok := <-g.in:
		if !ok {
			g.t.Fatal("the socket is closed")
		}
		g.frames++
		return m
	case <-limit:
		g.t.Fatalf("no answer; waiting: %.300v", g.evs)
	}
	return nil
}

func (g *linkRig) post(m map[string]any) {
	g.t.Helper()
	g.id++
	m["id"], m["root"] = g.id, g.root
	b, _ := json.Marshal(m)
	g.ws.send(g.t, string(b))
}

func (g *linkRig) call(op string, m map[string]any) map[string]any {
	g.t.Helper()
	if m == nil {
		m = map[string]any{}
	}
	m["op"] = op
	g.post(m)
	for limit := time.After(5 * time.Second); ; {
		r := g.get(limit)
		if r["id"] == float64(g.id) {
			return r
		}
		g.evs = append(g.evs, r)
	}
}

// until takes the events up to the one want accepts; out is what the run printed.
func (g *linkRig) until(want func(out string, e map[string]any) bool) (string, map[string]any) {
	g.t.Helper()
	out := ""
	for limit := time.After(15 * time.Second); ; {
		var e map[string]any
		if len(g.evs) > 0 {
			e, g.evs = g.evs[0], g.evs[1:]
		} else {
			e = g.get(limit)
		}
		if e["k"] == "out" && e["run"] == g.run {
			out = strings.ReplaceAll(out+e["s"].(string), "\r\n", "\n")
		}
		if s, ok := e["s"].(string); ok && e["ev"] == "term" {
			if g.owe += shellUnits(s); !g.mute && g.owe >= 64<<10 {
				g.post(map[string]any{"op": "termack", "n": g.owe})
				g.owe = 0
			}
		}
		if e["ev"] == "term" && want(out, e) {
			return out, e
		}
	}
}

func (g *linkRig) start(line string) {
	g.t.Helper()
	r := g.call("term", map[string]any{"text": line, "cols": 90})
	if r["ok"] != true {
		g.t.Fatalf("%s: %v", line, r)
	}
	g.run = r["run"].(float64)
	g.fresh = r["fresh"] == true
}

// shell is the live one of the socket in the session, not of another rig.
func (g *linkRig) shell() *shell {
	g.s.ses.Lock()
	defer g.s.ses.Unlock()
	for c := range g.s.sesConns {
		if sh := c.liveShell(); sh != nil {
			return sh
		}
	}
	return nil
}

func (g *linkRig) see(text string) string {
	g.t.Helper()
	out, _ := g.until(func(out string, _ map[string]any) bool { return strings.Contains(out, text) })
	return out
}

func (g *linkRig) kind(k string) map[string]any {
	g.t.Helper()
	_, e := g.until(func(_ string, e map[string]any) bool { return e["k"] == k })
	return e
}

func (g *linkRig) end() (string, map[string]any) {
	g.t.Helper()
	return g.until(func(_ string, e map[string]any) bool { return e["k"] == "end" && e["run"] == g.run })
}

func (g *linkRig) do(line, want string, code float64) map[string]any {
	g.t.Helper()
	g.start(line)
	out, e := g.end()
	if out != want || e["code"] != code {
		g.t.Errorf("%.80s: got %.300q %v, want %.300q code %v", line, out, e, want, code)
	}
	return e
}

func (g *linkRig) say(text string) {
	g.t.Helper()
	if r := g.call("terminput", map[string]any{"run": g.run, "text": text}); r["ok"] != true {
		g.t.Fatalf("terminput: %v", r)
	}
}

func TestShellLink(t *testing.T) {
	g := newLink(t, "alias hi='echo hello'\n")
	r := g.call("term", map[string]any{"text": "hi; stty size", "cols": 90})
	if r["ok"] != true || r["fresh"] != true {
		t.Fatalf("first: %v", r)
	}
	g.run = r["run"].(float64)
	if out, _ := g.end(); out != "hello\n24 90\n" {
		t.Errorf("first: %q", out)
	}
	if r := g.call("term", map[string]any{"text": "export A=1; mkdir sub; cd sub"}); r["fresh"] != nil {
		t.Errorf("a new shell for the second line: %v", r)
	} else {
		g.run = r["run"].(float64)
	}
	if _, e := g.end(); !strings.HasSuffix(e["cwd"].(string), "/sub") || e["killed"] != false || e["gone"] != nil {
		t.Errorf("cd: %v", e)
	}
	g.do("echo $A ${PWD:t}; false", "1 sub\n", 1)

	g.start(`printf 'Go? '; read x; echo "got $x"`)
	if r := g.call("term", map[string]any{"text": "echo no"}); r["err"] != "busy" {
		t.Errorf("second command: %v", r)
	}
	g.see("Go? ")
	if r := g.call("terminput", map[string]any{"run": g.run - 1, "text": "old"}); r["err"] != "no run" {
		t.Errorf("another run: %v", r)
	}
	if r := g.call("terminput", map[string]any{"run": g.run, "text": "a\nb"}); r["err"] != "bad input" {
		t.Errorf("two lines: %v", r)
	}
	g.say("yes")
	if out, _ := g.end(); out != "yes\ngot yes\n" {
		t.Errorf("read: %q", out)
	}
	if r := g.call("terminput", map[string]any{"run": g.run, "text": "late"}); r["err"] != "no run" {
		t.Errorf("late: %v", r)
	}

	g.start(`read -s p; echo "len ${#p}"`)
	if e := g.kind("hide"); e["on"] != true || e["run"] != g.run {
		t.Errorf("hide: %v", e)
	}
	g.say("secret")
	if out, _ := g.end(); out != "len 6\n" {
		t.Errorf("read -s: %q", out)
	}

	g.start("echo go; cat")
	g.see("go")
	if r := g.call("terminput", map[string]any{"run": g.run, "eof": true}); r["ok"] != true {
		t.Errorf("eof: %v", r)
	}
	g.end()

	for _, line := range []string{"echo go; sleep 321", "echo go; while :; do :; done", "(trap '' INT; echo go; sleep 322)"} {
		g.start(line)
		g.see("go")
		t0 := time.Now()
		g.call("termkill", nil)
		if _, e := g.end(); e["killed"] != true || e["gone"] != nil || time.Since(t0) > 3*time.Second {
			t.Errorf("%s: %v after %v", line, e, time.Since(t0))
		}
	}
	g.do("echo $A", "1\n", 0)

	// the shell ends: the next command opens another, in the same folder
	g.start("exit 3")
	if _, e := g.end(); e["code"] != 3.0 || e["gone"] != true {
		t.Errorf("exit 3: %v", e)
	}
	r = g.call("term", map[string]any{"text": `echo "[$A]" ${PWD:t}`})
	if r["fresh"] != true {
		t.Errorf("after exit: %v", r)
	}
	g.run = r["run"].(float64)
	if out, _ := g.end(); out != "[] sub\n" {
		t.Errorf("after exit: %q", out)
	}
	g.start("(sleep 0.3; echo late) & kill_me() { sleep 0.6; kill -9 $$ }; kill_me &!")
	g.end()
	if e := g.kind("bg"); e["run"] != nil {
		t.Errorf("bg: %v", e)
	}
	g.kind("gone")
	g.do("echo back", "back\n", 0)

	// another folder is opened: the same shell goes there
	other := filepath.Join(g.s.home, "other")
	_ = os.Mkdir(other, 0o700)
	g.do("B=2", "", 0)
	if r := g.call("chroot", map[string]any{"path": other}); r["ok"] != true {
		t.Fatalf("chroot: %v", r)
	} else {
		g.root = r["dir"].(string)
	}
	g.do("echo $B ${PWD:t}", "2 other\n", 0)
}

// Closing the socket takes the shell, the command in front and the
// background; every socket has a shell of its own.
func TestShellLinkClose(t *testing.T) {
	a := newLink(t, "")
	b := openLink(t, a.s, a.url, "one", true)
	a.do("V=a", "", 0)
	b.do("echo \"[$V]\"; V=b", "[]\n", 0)
	a.do("echo $V", "a\n", 0)

	a.start("echo pid=$$; sleep 323 & echo pid=$!")
	out, _ := a.end()
	shell := readPid(t, out)
	bg := readPid(t, strings.SplitN(out, "\n", 2)[1])
	defer func() { _ = syscall.Kill(bg, syscall.SIGKILL) }()
	a.start("sh -c 'echo pid=$$; exec sleep 324'")
	front := readPid(t, a.see("\n"))
	a.ws.nc.Close()
	if !pidGone(shell) || !pidGone(front) {
		t.Error("the closed socket left the shell or the command")
	}
	if !pidGone(bg) {
		t.Error("the closed socket left the background")
	}
	b.do("echo $V", "b\n", 0)

	// another tab takes the session over
	b.start("echo pid=$$; sleep 325")
	shell = readPid(t, b.see("\n"))
	c := openLink(t, a.s, a.url, "two", true)
	if !pidGone(shell) {
		t.Error("the shell of the tab that lost the session is there")
	}

	// the server stops
	c.start("echo pid=$$; sh -c 'echo pid=$$; exec sleep 326'")
	out, _ = c.until(func(out string, _ map[string]any) bool { return strings.Count(out, "\n") == 2 })
	shell, front = readPid(t, out), readPid(t, strings.SplitN(out, "\n", 2)[1])
	shellCloseAll()
	if syscall.Kill(shell, 0) == nil || !pidGone(front) {
		t.Error("shellCloseAll left the shell or the command")
	}
}

func TestShellFlood(t *testing.T) {
	g := newLink(t, "")
	g.frames = 0
	g.start("seq 1 100000; echo last")
	out, _ := g.end()
	if l := strings.Split(out, "\n"); len(l) != 100002 || l[0] != "1" || l[99999] != "100000" || l[100000] != "last" {
		t.Errorf("%d lines", len(l))
	}
	if g.frames > 2000 {
		t.Errorf("%d frames", g.frames)
	}
	t.Logf("%d frames", g.frames)
	g.start("yes")
	g.see("y\ny\n")
	t0 := time.Now()
	g.call("termkill", nil)
	if _, e := g.end(); e["killed"] != true || e["gone"] != nil || time.Since(t0) > 3*time.Second {
		t.Errorf("yes: %v after %v", e, time.Since(t0))
	}
	g.do("echo next", "next\n", 0)
}

// A program that does not read its input fills the terminal and the queue; the
// socket answers all the same, and the next command is itself.
func TestShellInputFull(t *testing.T) {
	g := newLink(t, "")
	g.start("echo go; sleep 327")
	g.see("go")
	full := false
	line := strings.Repeat("z", 900)
	for i := 0; i < 200 && !full; i++ {
		r := g.call("terminput", map[string]any{"run": g.run, "text": line})
		full = r["err"] == "input full"
	}
	if !full {
		t.Error("the queue took everything")
	}
	t0 := time.Now()
	if r := g.call("termkill", nil); r["ok"] != true || time.Since(t0) > time.Second {
		t.Errorf("termkill: %v %v", r, time.Since(t0))
	}
	if _, e := g.end(); e["killed"] != true || e["gone"] != nil || time.Since(t0) > 3*time.Second {
		t.Errorf("end: %v after %v", e, time.Since(t0))
	}
	g.do("echo next", "next\n", 0)
	g.start("echo go; sleep 0.5") // the same, but the command ends by itself
	g.see("go")
	for i := 0; i < 80; i++ {
		g.call("terminput", map[string]any{"run": g.run, "text": line})
	}
	g.end()
	g.do("echo next", "next\n", 0)
}

// A page that stopped reading holds only its own shell, which ends with the socket.
func TestShellDeafPage(t *testing.T) {
	was := termSendLimit
	termSendLimit = 500 * time.Millisecond
	defer func() { termSendLimit = was }()
	a := newLink(t, "")
	b := openLink(t, a.s, a.url, "one", false)
	b.post(map[string]any{"op": "term", "text": "echo $$ >pid; yes"})
	pid := 0
	for i := 0; i < 100 && pid == 0; i++ {
		time.Sleep(50 * time.Millisecond)
		if s, err := os.ReadFile(filepath.Join(a.s.root, "pid")); err == nil && len(s) > 1 {
			pid = readPid(t, "pid="+string(s))
		}
	}
	if pid == 0 {
		t.Fatal("not started")
	}
	time.Sleep(time.Second)
	a.do("echo meanwhile", "meanwhile\n", 0)
	b.ws.nc.Close()
	if !pidGone(pid) {
		_ = syscall.Kill(pid, syscall.SIGKILL)
		t.Error("the shell of a page that does not read is still there")
	}
	a.do("echo fine", "fine\n", 0)
}

func TestShellSweep(t *testing.T) {
	tmp := t.TempDir()
	mk := func(name string) string {
		d := filepath.Join(tmp, name)
		_ = os.Mkdir(d, 0o700)
		_ = os.WriteFile(filepath.Join(d, ".zshenv"), nil, 0o600)
		return d
	}
	dead, odd := mk("beacon-term-99999999-1"), mk("beacon-term-x-1")
	mine, err := shellRc(tmp, "k", shellHooks)
	if err != nil {
		t.Fatal(err)
	}
	shellSweep(tmp)
	if _, err := os.Stat(dead); err == nil {
		t.Error("the folder of a dead server is there")
	}
	for _, d := range []string{odd, mine} {
		if _, err := os.Stat(d); err != nil {
			t.Error(err)
		}
	}
}

// With BEACON_TERM=line, and with a shell that is not zsh, each line has a shell of its own.
func TestShellLinkOff(t *testing.T) {
	g := newLink(t, "")
	for _, set := range [][2]string{{"line", "/bin/zsh"}, {"", "/bin/sh"}, {"shell", "/bin/sh"}, {"zle", "/bin/sh"}} {
		t.Setenv("BEACON_TERM", set[0])
		t.Setenv("BEACON_SHELL", set[1])
		g.do("Q=1", "", 0)
		g.do(`echo "[$Q]"`, "[]\n", 0)
		g.do("echo $NO_COLOR", "1\n", 0) // no colours on this path
		if r := g.call("term", map[string]any{"text": ""}); r["live"] == true {
			t.Errorf("%v: live: %v", set, r)
		}
		if r := g.call("terminput", map[string]any{"run": g.run, "text": "x"}); r["err"] != "no run" {
			t.Errorf("%v: terminput: %v", set, r)
		}
	}
	if n := func() (n int) { shellLive.Range(func(_, _ any) bool { n++; return true }); return }(); n != 0 {
		t.Errorf("%d live shells", n)
	}
}

// The same background when the shell is closed while it waits for a command.
func TestShellLinkCloseIdle(t *testing.T) {
	g := newLink(t, "")
	g.start("sleep 328 & echo pid=$!")
	out, _ := g.end()
	bg := readPid(t, out)
	defer func() { _ = syscall.Kill(bg, syscall.SIGKILL) }()
	g.do("echo pause", "pause\n", 0)
	shellCloseAll()
	if !pidGone(bg) {
		t.Error("the background is there")
	}
}

// Ctrl+C while the rc files are still being read takes back the waiting command only.
func TestShellStopInRc(t *testing.T) {
	g := newLink(t, "sleep 3\nalias hi='echo hello'\n")
	g.start("echo never")
	time.Sleep(time.Second)
	t0 := time.Now()
	g.call("termkill", nil)
	out, e := g.end()
	if out != "" || e["killed"] != true || e["gone"] != nil || time.Since(t0) > time.Second {
		t.Fatalf("%v: %q %v", time.Since(t0), out, e)
	}
	g.do("hi", "hello\n", 0) // the same shell, its rc files read to the end
	if g.fresh {
		t.Error("another shell was opened")
	}
	g.do("echo $?", "0\n", 0)
}

// The line around a command is read with the options the user has set in the session.
func TestShellOptions(t *testing.T) {
	g := newLink(t, "")
	for _, set := range []string{"setopt ignore_braces", "setopt ignore_close_braces", "setopt sh_glob", "setopt ksh_arrays sh_word_split", "set -u", "alias eval=false", "emulate sh", "emulate ksh", "emulate -R sh", "emulate zsh"} {
		g.do(set+"; V='a  b'", "", 0)
		g.do(`echo "$V"`, "a  b\n", 0)
		g.do("(exit 3)", "", 3)
		g.do("echo $?", "3\n", 0)
	}
}

// A page that does not confirm what it got: the server stops sending, keeps
// little, and Ctrl+C works all the same.
func TestShellAck(t *testing.T) {
	g := newLink(t, "")
	g.mute = true
	g.start("sh -c 'echo pid=$$; exec yes'")
	pid := readPid(t, g.see("\n"))
	quiet := func() {
		for {
			select {
			case e := <-g.in:
				if s, ok := e["s"].(string); ok {
					g.owe += shellUnits(s)
				} else if e["k"] == "end" {
					g.evs = append(g.evs, e)
				}
				continue
			case <-time.After(500 * time.Millisecond):
			}
			return
		}
	}
	quiet()
	if g.owe < shellUnread || g.owe > shellUnread+2*shellPiece {
		t.Errorf("sent without an answer: %d", g.owe)
	}
	sh := g.shell()
	kept := func() int { sh.mu.Lock(); defer sh.mu.Unlock(); return sh.qBytes }
	if n := kept(); n > shellBuffer+2*shellPiece {
		t.Errorf("kept: %d", n)
	}
	t0 := time.Now()
	g.call("termkill", nil)
	if !pidGone(pid) || time.Since(t0) > time.Second {
		t.Errorf("Ctrl+C: %v", time.Since(t0))
	}
	time.Sleep(5 * time.Second) // longer than stopHard waits: the shell itself must stay
	if n := kept(); n > shellBuffer+2*shellPiece {
		t.Errorf("kept after Ctrl+C: %d", n)
	}
	g.mute = false
	g.post(map[string]any{"op": "termack", "n": g.owe})
	g.owe = 0
	if _, e := g.end(); e["killed"] != true || e["gone"] != nil {
		t.Errorf("end: %v", e)
	}
	g.do("echo next", "next\n", 0)
}

// The grid of the page is the size of the terminal, also when it changes while
// a program runs; what the page's terminal answers reaches the program.
func TestShellSizeKeys(t *testing.T) {
	g := newLink(t, "")
	r := g.call("term", map[string]any{"text": "stty size; read x; stty size", "cols": 90, "rows": 31})
	g.run = r["run"].(float64)
	if out := g.see("\n"); out != "31 90\n" {
		t.Errorf("at the start: %q", out)
	}
	if r := g.call("termsize", map[string]any{"cols": 70, "rows": 20}); r["ok"] != true {
		t.Errorf("termsize: %v", r)
	}
	g.say("")
	if out, _ := g.end(); out != "\n20 70\n" {
		t.Errorf("after: %q", out)
	}
	for i := 0; i < 30; i++ { // between commands it must not disturb the shell
		g.call("termsize", map[string]any{"cols": 60 + i, "rows": 20})
	}
	g.start(`printf 'ask\033[6n'; IFS= read -rs -d R x; echo "got ${x#*\[}"`)
	g.see("ask")
	if r := g.call("termkeys", map[string]any{"run": g.run - 1, "s": "\x1b[1;1R"}); r["err"] != "no run" {
		t.Errorf("an answer to another run: %v", r)
	}
	if r := g.call("termkeys", map[string]any{"run": g.run, "s": "\x1b[3;7R"}); r["ok"] != true {
		t.Errorf("termkeys: %v", r)
	}
	if out, _ := g.end(); !strings.Contains(out, "got 3;7\n") || g.fresh {
		t.Errorf("the answer: %q", out)
	}
}

// A page that confirms nothing while the shell dies, in a command or with the
// background printing: the end is told all the same, the next command gets a new
// shell and nothing of the old one stays waiting.
func TestShellAckDead(t *testing.T) {
	for _, busy := range []bool{true, false} {
		g := newLink(t, "")
		g.mute = true
		line := "sh -c 'echo pid=$$; exec yes'"
		if !busy {
			line = "{ sleep .5; exec yes } & echo pid=$!"
		}
		g.start(line)
		// zsh may tell of the background job ("[1] 2031") before echo prints
		printed := regexp.MustCompile(`pid=\d+\n`)
		out, _ := g.until(func(out string, _ map[string]any) bool { return printed.MatchString(out) })
		pid := readPid(t, out)
		defer func() { _ = syscall.Kill(pid, syscall.SIGKILL) }()
		if !busy {
			g.end()
		}
		sh := g.shell()
		full := func() bool { sh.mu.Lock(); defer sh.mu.Unlock(); return sh.unread >= shellUnread && sh.qBytes > 0 }
		t0 := time.Now()
		for time.Since(t0) < 20*time.Second && !full() { // a loaded machine under -race is slow to print this much
			time.Sleep(50 * time.Millisecond)
		}
		if !full() {
			t.Fatalf("busy %v: the page is not behind", busy)
		}
		_ = sh.cmd.Process.Kill()
		<-sh.done
		if busy {
			if _, e := g.end(); e["gone"] != true {
				t.Errorf("the end: %v", e)
			}
		}
		g.mute = false
		g.do("echo next", "next\n", 0)
		if !g.fresh {
			t.Errorf("busy %v: not a new shell", busy)
		}
		loop := func() bool {
			buf := make([]byte, 1<<20)
			return strings.Contains(string(buf[:runtime.Stack(buf, true)]), fmt.Sprintf("sendLoop(%p", sh))
		}
		for i := 0; i < 40 && loop(); i++ {
			time.Sleep(50 * time.Millisecond)
		}
		if loop() {
			t.Errorf("busy %v: sendLoop of the dead shell waits for ever", busy)
		}
	}
}

// What a page has taken in is confirmed whatever folder it has open; the rest
// needs the folder, and a tab that lost the session has no say at all.
func TestShellAckFolder(t *testing.T) {
	g := newLink(t, "")
	g.mute = true
	g.start("yes | head -c 900000; echo; echo done")
	root := g.root
	g.root = "/another"
	if r := g.call("termsize", map[string]any{"cols": 70, "rows": 20}); r["err"] != errFolder {
		t.Errorf("termsize: %v", r)
	}
	if r := g.call("termack", map[string]any{"n": 1}); r["ok"] != true {
		t.Errorf("termack: %v", r)
	}
	g.mute = false
	if out, _ := g.end(); !strings.HasSuffix(out, "done\n") {
		t.Errorf("the output: %.80q", out)
	}
	g.root = root
	c := &conn{srv: g.s}
	if r := g.s.handle(c, &request{Op: "termack", N: 1}); r["err"] != errNoSession {
		t.Errorf("another tab: %v", r)
	}
}

// A folder whose disk does not answer (a network one) holds up the event of the
// terminal alone: the page goes on being answered, for conn.mu is free.
func TestShellLinkSlowDisk(t *testing.T) {
	g := newLink(t, "")
	g.do("echo one", "one\n", 0)
	asked, answer := make(chan bool, 16), make(chan bool)
	was := termIsDir
	first := true // the folder of the command is asked for before it starts
	termIsDir = func(dir string) bool {
		if first {
			first = false
			return was(dir)
		}
		asked <- true
		<-answer
		return was(dir)
	}
	defer func() { termIsDir = was }()
	g.start("echo two")
	select {
	case <-asked:
	case <-time.After(5 * time.Second):
		t.Fatal("the folder is not asked for")
	}
	late := time.AfterFunc(2*time.Second, func() { close(answer) })
	t0 := time.Now()
	if r := g.call("termsize", map[string]any{"cols": 90, "rows": 20}); r["ok"] != true {
		t.Error(r)
	}
	if d := time.Since(t0); d > time.Second {
		t.Errorf("the page waited %v for the disk", d)
	}
	if late.Stop() {
		close(answer)
	}
	if _, e := g.end(); e["code"] != float64(0) || !strings.HasSuffix(e["cwd"].(string), "project") {
		t.Errorf("the end: %v", e)
	}
	shellCloseAll()
}

// The shell of a socket stays what it was opened as, whatever BEACON_TERM says
// later: the keys go to its line editor, its events are those of one.
func TestShellLinkMode(t *testing.T) {
	g := newLink(t, "PROMPT='<%~> '\n")
	defer shellCloseAll()
	t.Setenv("BEACON_TERM", "zle")
	if r := g.call("termopen", map[string]any{"cols": 80, "rows": 20}); r["live"] != true {
		t.Fatal(r)
	}
	g.kind("prompt")
	t.Setenv("BEACON_TERM", "shell")
	if r := g.call("termkeys", map[string]any{"s": "echo o''ne\r"}); r["ok"] != true {
		t.Fatalf("termkeys: %v", r)
	}
	if e := g.kind("end"); e["code"] != float64(0) || e["run"] != nil {
		t.Errorf("end: %v", e)
	}
}

// What bash says when it has no terminal does not reach the page, from the live
// shell either, whichever line it has.
func TestShellLinkNoise(t *testing.T) {
	g := newLink(t, "PROMPT='<%~> '\n")
	defer shellCloseAll()
	const line = `printf 'one\nba''sh: no job control in this shell\nba''sh: cannot set terminal process group (12): x\ntwo\n'`
	g.do(line, "one\ntwo\n", 0)
	shellCloseAll()
	z := openLink(t, g.s, g.url, "two", true)
	t.Setenv("BEACON_TERM", "zle")
	if r := z.call("termopen", map[string]any{"cols": 200, "rows": 20}); r["live"] != true {
		t.Fatal(r)
	}
	z.kind("prompt")
	z.call("termkeys", map[string]any{"s": line + "\r"})
	out := "" // its events have no run
	z.until(func(_ string, e map[string]any) bool {
		if e["k"] == "out" {
			out += e["s"].(string)
		}
		return e["k"] == "end"
	})
	if strings.Contains(out, "bash: ") || !strings.Contains(out, "one\r\ntwo\r\n") {
		t.Errorf("zle: %q", out)
	}
}
