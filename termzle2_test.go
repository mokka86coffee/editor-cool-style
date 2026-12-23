//go:build darwin || linux

package main

import (
	"bufio"
	"net"
	"os"
	"path/filepath"
	"strconv"
	"strings"
	"syscall"
	"testing"
	"time"
)

// none: nothing of these kinds is told for a while; what has been printed is given back.
func (g *zleRig) none(what string, d time.Duration, kinds ...string) string {
	g.t.Helper()
	out := ""
	for limit := time.After(d); ; {
		select {
		case e := <-g.ev:
			g.sh.ack(shellUnits(e.s))
			out += e.s
			for _, k := range kinds {
				if e.kind == k {
					g.t.Errorf("%s: %+v", what, e)
				}
			}
		case <-limit:
			return zleCodes.ReplaceAllString(out, "")
		}
	}
}

// The first half of a pair of keys is typed: the hidden widgets wait for the other one.
func TestZleHalfTyped(t *testing.T) {
	g := newZle(t, "add() { LBUFFER+=ok }; zle -N add; bindkey '^X^E' add; bindkey -M viins '^X^E' add\n")
	g.see("<~> ")
	g.keys("echo be")
	g.see("e")
	g.keys("\x18")
	g.sh.cd("/usr")
	g.none("Ctrl+X is typed", 500*time.Millisecond, "cwd")
	g.keys("\x05")
	if _, e := g.kind("cwd"); e.cwd != "/usr" || !e.on {
		t.Errorf("after Ctrl+X Ctrl+E: %+v", e)
	}
	g.see("</usr> echo beok")
	g.keys("\x16")
	g.sh.cd("/usr/bin")
	g.none("Ctrl+V is typed", 500*time.Millisecond, "cwd")
	g.keys("z")
	if _, e := g.kind("cwd"); e.cwd != "/usr/bin" || !e.on {
		t.Errorf("after Ctrl+V z: %+v", e)
	}
	g.see("</usr/bin> echo beokz")
	g.keys("\r")
	g.see("beokz\n")
	g.kind("end")
	g.see("> ")

	// a command that reads with the editor: after a key it is asked again whether it still does
	g.keys("x=ab; vared x; echo got-$x-\r")
	g.kind("begin")
	g.none("vared", 600*time.Millisecond, "end")
	g.keys("\x18")
	g.none("vared, Ctrl+X", 600*time.Millisecond, "end")
	g.keys("\x05")
	g.none("vared, Ctrl+E", 600*time.Millisecond, "end")
	g.keys("\x16")
	g.none("vared, Ctrl+V", 600*time.Millisecond, "end")
	g.keys("c")
	g.none("vared, c", 600*time.Millisecond, "end")
	g.keys("\r")
	if out, _ := g.kind("end"); !strings.Contains(out, "got-abokc-\n") {
		t.Errorf("vared: %q", out)
	}
	g.see("> ")

	// Ctrl+Q quotes in the keys of vi
	g.do("bindkey -v")
	g.keys("echo \x11")
	g.sh.cd("/usr")
	g.none("Ctrl+Q is typed", 500*time.Millisecond, "cwd")
	g.keys("z\r")
	g.kind("begin")
	if out, _ := g.kind("end"); !strings.HasPrefix(out, "z\n") {
		t.Errorf("Ctrl+Q z: %q", out)
	}
	if _, e := g.kind("cwd"); e.cwd != "/usr" || !e.on {
		t.Errorf("after Ctrl+Q z: %+v", e)
	}
	g.see("> ")

	// and a program that takes keys as they are has had its Ctrl+X itself (nano)
	g.keys("sh -c 'stty raw -echo; echo on; dd bs=1 count=1 >/dev/null 2>&1; stty sane'\r")
	g.see("on\n")
	g.keys("\x18")
	g.kind("end")
	g.sh.cd("/usr/bin")
	if _, e := g.kind("cwd"); e.cwd != "/usr/bin" || !e.on {
		t.Errorf("after a program: %+v", e)
	}
}

// Another folder is asked for while zsh is too busy to go to the first one.
func TestZleCdTwice(t *testing.T) {
	g := newZle(t, "zmodload zsh/zselect; slow() { zselect -t 200 }; zle -N slow; bindkey '^G' slow\n")
	g.see("<~> ")
	g.keys("\x07")
	g.sh.cd("/usr")
	time.Sleep(1300 * time.Millisecond)
	g.sh.cd("/usr/bin")
	for {
		_, e := g.kind("cwd")
		if !e.on {
			t.Fatalf("a false refusal: %+v", e)
		}
		if e.cwd == "/usr/bin" {
			break
		}
	}
	g.none("one answer is enough", 600*time.Millisecond, "cwd")
	g.sh.cd("/no/such") // and a real refusal is told
	if _, e := g.kind("cwd"); e.on || e.cwd != "/usr/bin" {
		t.Errorf("no folder: %+v", e)
	}
}

// The page does not read while a new shell is opened: the socket is not locked for that long.
func TestZleDeafOpen(t *testing.T) {
	a := newLink(t, "PROMPT='<%~> ' HISTFILE=$HOME/.zsh_history\n")
	t.Setenv("BEACON_TERM", "zle")
	here, there := net.Pipe() // nothing is taken before it is read
	defer there.Close()
	c := &conn{srv: a.s, nc: here, rw: bufio.NewReadWriter(bufio.NewReader(here), bufio.NewWriter(here)), watch: map[string]watched{}}
	a.s.ses.Lock()
	a.s.sesConns[c] = true
	a.s.ses.Unlock()
	defer func() {
		_ = here.Close()
		sh := c.liveShell()
		c.closeShell()
		if sh != nil {
			<-sh.done
		}
	}()
	if r := a.s.termOpen(c, &request{}, a.s.root); r["fresh"] != true {
		t.Fatalf("termopen: %v", r)
	}
	old := c.liveShell()
	w := &rawWS{nc: there, br: bufio.NewReader(there)}
	for w.recv(t)["k"] != "prompt" {
	}
	_ = old.cmd.Process.Kill()
	for i := 0; i < 200 && !old.over(); i++ {
		time.Sleep(10 * time.Millisecond)
	}
	ans := make(chan map[string]any, 1)
	go func() { ans <- a.s.termOpen(c, &request{}, a.s.root) }()
	time.Sleep(time.Second)
	if !c.mu.TryLock() {
		t.Error("the socket is locked while the page does not read")
	} else {
		c.mu.Unlock()
	}
	var kinds []string
	for len(kinds) == 0 || kinds[len(kinds)-1] != "prompt" {
		m := w.recv(t)
		if k, _ := m["k"].(string); k != "out" && m["ev"] != "repo" { // the end of the old shell also has the repository checked (repo.go)
			kinds = append(kinds, k)
		}
	}
	if s := strings.Join(kinds, " "); s != "gone prompt" {
		t.Errorf("the order: %s", s)
	}
	go func() { // the rest is of no interest
		for {
			if _, err := w.next(); err != nil {
				return
			}
		}
	}()
	select {
	case r := <-ans:
		if r["fresh"] != true {
			t.Errorf("termopen again: %v", r)
		}
	case <-time.After(5 * time.Second):
		t.Fatal("termopen has not answered")
	}
}

// The end of a shell is told before it is there: not as a success.
func TestZleLast(t *testing.T) {
	sh := &shell{closing: true, zle: &zleState{}}
	if e := sh.zleLast(); e.code != 137 || e.why != "signal" {
		t.Errorf("being killed: %+v", e)
	}
	g := newLink(t, "PROMPT='<%~> ' HISTFILE=$HOME/.zsh_history\nzshexit() { sleep 0.3 }\n")
	t.Setenv("BEACON_TERM", "zle")
	g.call("termopen", nil)
	g.kind("prompt")
	old := g.shell()
	old.write(shellWrite{b: []byte("exit 5\r")})
	g.kind("begin")
	old.mu.Lock()
	old.closing = true // as probe finds it: it ends by itself
	old.mu.Unlock()
	if r := g.call("termopen", nil); r["fresh"] != true {
		t.Errorf("termopen: %v", r)
	}
	if e := g.kind("gone"); e["code"] != 5.0 || e["why"] != nil {
		t.Errorf("its own exit: %v", e)
	}
	g.kind("prompt")
	g.shut()
}

// Ctrl+X that has gone already stays the first half, whatever is taken out after it.
func TestZleOwn(t *testing.T) {
	for _, w := range []struct {
		in   []string
		want string
	}{
		{[]string{"\x18", "\x18\x1f\x1f"}, "\x18"},
		{[]string{"\x18", "\x1f\x1f"}, "\x18"},
		{[]string{"\x18", "\x1f", "\x1e"}, "\x18"},
		{[]string{"\x18\x18\x1f\x1f", "\x1f"}, "\x1f"},
		{[]string{"a\x18\x1fb", "\x18", "u\x1f"}, "ab\x18u\x1f"},
	} {
		z, got := &zleState{}, ""
		for _, s := range w.in {
			got += z.zleOwn(s)
		}
		if got != w.want {
			t.Errorf("%q: %q, not %q", w.in, got, w.want)
		}
	}
}

// Where the end is only guessed, or told by the widget, the keys of vi are still those of vi.
func TestZleViGuessed(t *testing.T) {
	g := newZle(t, "bindkey -v\n")
	if _, e := g.kind("prompt"); !e.vi {
		t.Errorf("at the start: %+v", e)
	}
	g.see("> ")
	if _, e := g.do("precmd_functions=()"); !e.vi {
		t.Errorf("without the hooks: %+v", e)
	}
	g.keys("exec /bin/zsh -i\r")
	if _, e := g.kind("end"); !e.vi {
		t.Errorf("another zsh: %+v", e)
	}
}

// What the hooks cost and that a command's $? and pipestatus outlive them.
func TestZleHookCost(t *testing.T) {
	g := newZle(t, `zmodload zsh/datetime; typeset -F SUM=0; typeset -i NUM=0
preexec() { T0=$EPOCHREALTIME }
meter() { [[ -n $T0 ]] && (( SUM += EPOCHREALTIME - T0, NUM++ )); T0= }
seen() { SEEN="$? $pipestatus" }
precmd_functions+=(seen meter)
`)
	g.see("> ")
	for _, vi := range []string{"-e", "-v"} {
		g.do("bindkey " + vi)
		g.do("true | (exit 3) | (exit 4)")
		if out, _ := g.do(`print -r -- "[$? $pipestatus] [$SEEN]"`); !strings.HasPrefix(out, "[4 0 3 4] [4 0 3 4]\n") {
			t.Errorf("bindkey %s: %q", vi, out)
		}
	}
	// the folder is cleaned away: the keys are still known, and it is not made anew by zsh
	_ = os.RemoveAll(g.sh.rcDir)
	if _, e := g.do("true"); !e.vi {
		t.Errorf("without the folder: %+v", e)
	}
	// and a link of somebody else in its place is not written through
	other := t.TempDir()
	_ = os.Symlink(other, g.sh.rcDir)
	if _, e := g.do("true"); !e.vi {
		t.Errorf("a link: %+v", e)
	}
	if l, _ := os.ReadDir(other); len(l) != 0 {
		t.Errorf("written through a link: %v", l)
	}
	_ = os.Remove(g.sh.rcDir)
	n, _ := strconv.Atoi(os.Getenv("ZLE_COST")) // ZLE_COST=200 go test -v -run ZleHookCost
	if n == 0 {
		return
	}
	_ = os.Mkdir(g.sh.rcDir, 0o700)
	g.do("SUM=0 NUM=0")
	for i := 0; i < n; i++ {
		g.do("true")
	}
	out, _ := g.do(`printf '%d commands, %.2f ms each\n' $NUM $(( SUM * 1000 / NUM ))`)
	t.Log(filepath.Base(g.sh.rcDir), out)
}

// Without BEACON_TERM a zsh user gets the line editor of zsh; "shell" and "line"
// bring the earlier ways back, and another shell never has a live one.
func TestZleDefault(t *testing.T) {
	g := newLink(t, "PROMPT='<%~> ' HISTFILE=$HOME/.zsh_history\n")
	for _, set := range []struct {
		mode, shell string
		live        bool
	}{{"shell", "/bin/zsh", false}, {"line", "/bin/zsh", false}, {"", "/bin/bash", false}, {"", "/bin/sh", false}, {"", "/bin/zsh", true}} {
		t.Setenv("BEACON_TERM", set.mode)
		t.Setenv("BEACON_SHELL", set.shell)
		if r := g.call("termopen", map[string]any{"cols": 80, "rows": 20}); r["ok"] != true || r["live"] != set.live {
			t.Errorf("%+v: termopen: %v", set, r)
		}
	}
	if r := g.call("term", map[string]any{"text": "echo no"}); r["err"] != "bad command" {
		t.Errorf("a line of the page: %v", r)
	}
}

// An Esc the program has not read dies with it at Ctrl+C, as in any terminal:
// left behind, it would make one key with the first letter of the next line.
func TestZleEscThenC(t *testing.T) {
	g := newZle(t, "")
	g.see("> ")
	g.keys("seq 1 300; sleep 30\r")
	g.kind("begin")
	g.see("\n300\n")
	g.keys("\x1b")
	time.Sleep(100 * time.Millisecond)
	g.keys("\x03")
	if _, e := g.kind("end"); e.code != 130 {
		t.Errorf("stopped: %+v", e)
	}
	g.see("> ")
	if out, e := g.do("echo ok"); !strings.HasPrefix(out, "ok\n") || e.code != 0 {
		t.Errorf("the next line: %q %+v", out, e)
	}
	// What is typed right after Ctrl+C, without waiting for the prompt, is kept.
	g.keys("sleep 30\r")
	g.kind("begin")
	time.Sleep(200 * time.Millisecond)
	g.keys("lost\x1b")
	g.keys("\x03")
	g.keys("echo af")
	g.keys("ter\r")
	g.kind("end")
	if out, e := g.kind("end"); !strings.Contains(out, "\nafter\n") || strings.Contains(out, "lost") || e.code != 0 {
		t.Errorf("typed after Ctrl+C: %q %+v", out, e)
	}
	g.see("> ")
	// And without Ctrl+C a line typed ahead reaches zsh as before.
	g.keys("sleep 1\r")
	g.kind("begin")
	g.keys("echo ahead\r")
	g.kind("end")
	if out, e := g.kind("end"); !strings.Contains(out, "\nahead\n") || e.code != 0 {
		t.Errorf("typed ahead: %q %+v", out, e)
	}
}

// ptyDropInput takes what is typed and leaves what is printed, both not read by anybody yet.
func TestPtyDropInput(t *testing.T) {
	m, s, err := ptyOpen()
	if err != nil {
		t.Fatal(err)
	}
	defer m.Close()
	defer s.Close()
	a, err := ptyAttr(s)
	if err != nil {
		t.Fatal(err)
	}
	a.Lflag &^= syscall.ECHO
	if err := ptySetTermios(s, a); err != nil {
		t.Fatal(err)
	}
	_, _ = s.WriteString("printed\n")
	_, _ = m.WriteString("whole\nhalf\x1b")
	if err := ptyDropInput(m); err != nil {
		t.Fatal(err)
	}
	_, _ = m.WriteString("next\n")
	b := make([]byte, 100)
	if n, _ := s.Read(b); string(b[:n]) != "next\n" {
		t.Errorf("typed: %q", b[:n])
	}
	if n, _ := m.Read(b); string(b[:n]) != "printed\r\n" {
		t.Errorf("printed: %q", b[:n])
	}
}

// The pager and the editor are those of the user: of the environment and of the
// rc files. Where the lines come from the page (TestShellColors) none can be driven.
func TestZlePager(t *testing.T) {
	t.Setenv("PAGER", "more")
	for _, k := range []string{"GIT_PAGER", "GIT_EDITOR"} { // may be set for the one who runs the tests
		t.Setenv(k, "")
		os.Unsetenv(k)
	}
	g := newZle(t, "export EDITOR=vim\n")
	if out, _ := g.do(`echo "[$PAGER:${GIT_PAGER-none}:${GIT_EDITOR-none}:$EDITOR:$TERM]"`); !strings.HasPrefix(out, "[more:none:none:vim:xterm-256color]") {
		t.Errorf("environment: %q", out)
	}
}
