//go:build darwin || linux

package main

import (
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
)

func needZsh(t *testing.T) {
	t.Helper()
	if _, err := os.Stat("/bin/zsh"); err != nil {
		t.Skip("no /bin/zsh")
	}
}

// The proof everything else stands on: a pseudo terminal without cgo, a zsh
// in it that keeps its state, and Close that breaks a waiting Read.
func TestPtyZsh(t *testing.T) {
	needZsh(t)
	m, s, err := ptyOpen()
	if err != nil {
		t.Fatal(err)
	}
	defer m.Close()
	cmd := exec.Command("/bin/zsh", "+Z", "-f", "-i")
	cmd.Env = append(os.Environ(), "TERM=dumb", "PS1=", "HISTFILE=")
	cmd.Stdin, cmd.Stdout, cmd.Stderr = s, s, s
	cmd.SysProcAttr = &syscall.SysProcAttr{Setsid: true, Setctty: true, Ctty: 0}
	err = cmd.Start()
	s.Close()
	if err != nil {
		t.Fatal(err)
	}
	defer func() { _ = cmd.Process.Kill(); _ = cmd.Wait() }()
	got := make(chan string, 256)
	ended := make(chan error, 1)
	go func() {
		b := make([]byte, 4096)
		for {
			n, err := m.Read(b)
			if n > 0 {
				got <- string(b[:n])
			}
			if err != nil {
				ended <- err
				return
			}
		}
	}()
	out := ""
	for _, l := range []string{"echo one", "cd /usr/bin", "export AB=two", `echo "[$AB:$PWD]"`} {
		if _, err := m.WriteString(l + "\r"); err != nil {
			t.Fatal(err)
		}
	}
	for limit := time.After(10 * time.Second); !strings.Contains(out, "[two:/usr/bin]"); {
		select {
		case x := <-got:
			out += x
		case <-limit:
			t.Fatalf("no answer: %q", out)
		}
	}
	if pg := ptyFg(m); pg != cmd.Process.Pid {
		t.Errorf("foreground group %d, shell %d", pg, cmd.Process.Pid)
	}
	m.Close()
	select {
	case <-ended:
	case <-time.After(2 * time.Second):
		t.Fatal("Close did not break Read")
	}
}

// shellRig is a live shell with everything it said.
type shellRig struct {
	t   *testing.T
	sh  *shell
	ev  chan shellEvent
	n   int
	bg  strings.Builder
	raw string // the output of the last run as it came, with \r\n
	dir string
}

func newRig(t *testing.T, rc string) *shellRig {
	t.Helper()
	needZsh(t)
	home := t.TempDir()
	if rc != "" {
		if err := os.WriteFile(filepath.Join(home, ".zshrc"), []byte(rc), 0o600); err != nil {
			t.Fatal(err)
		}
	}
	t.Setenv("HOME", home)
	t.Setenv("ZDOTDIR", "")
	os.Unsetenv("ZDOTDIR")
	return openRig(t, home)
}

func openRig(t *testing.T, dir string) *shellRig {
	t.Helper()
	g := &shellRig{t: t, dir: dir}
	g.open()
	return g
}

func (g *shellRig) open() {
	g.t.Helper()
	ch := make(chan shellEvent, 1<<14)
	sh, err := shellStart("/bin/zsh", g.dir, g.t.TempDir(), func(e shellEvent) { ch <- e })
	if err != nil {
		g.t.Fatal(err)
	}
	g.sh, g.ev = sh, ch
	g.t.Cleanup(sh.close)
}

func (g *shellRig) start(line string) int {
	g.t.Helper()
	g.n++
	if why := g.sh.run(g.n, line, "", 100, 24); why != "" {
		g.t.Fatalf("%s: %s", line, why)
	}
	return g.n
}

// until collects the output of the run up to the event want accepts.
func (g *shellRig) until(want func(out string, e shellEvent) bool) (string, shellEvent) {
	g.t.Helper()
	out := ""
	g.raw = ""
	for limit := time.After(15 * time.Second); ; {
		select {
		case e := <-g.ev:
			g.sh.ack(shellUnits(e.s))
			switch e.kind {
			case "out":
				if e.run != g.n {
					g.t.Errorf("output of run %d in run %d", e.run, g.n)
				}
				g.raw += e.s
				out = strings.ReplaceAll(out+e.s, "\r\n", "\n")
			case "bg":
				g.bg.WriteString(strings.ReplaceAll(e.s, "\r\n", "\n"))
			}
			if want(out, e) {
				return out, e
			}
		case <-limit:
			g.t.Fatalf("no answer, so far %.300q", out)
		}
	}
}

func (g *shellRig) wait() (string, shellEvent) {
	g.t.Helper()
	return g.until(func(_ string, e shellEvent) bool { return e.kind == "end" })
}

func (g *shellRig) see(text string) string {
	g.t.Helper()
	out, _ := g.until(func(out string, _ shellEvent) bool { return strings.Contains(out, text) })
	return out
}

func (g *shellRig) do(line, want string, code int) shellEvent {
	g.t.Helper()
	g.start(line)
	out, e := g.wait()
	if out != want || e.code != code || e.run != g.n {
		g.t.Errorf("%.80s: got %.300q code %d run %d, want %.300q code %d", line, out, e.code, e.run, want, code)
	}
	return e
}

func (g *shellRig) say(text string) {
	g.t.Helper()
	if why := g.sh.input(g.n, text, false); why != "" {
		g.t.Fatal(why)
	}
}

func pidGone(pid int) bool {
	for i := 0; i < 40; i++ {
		if syscall.Kill(pid, 0) != nil {
			return true
		}
		time.Sleep(50 * time.Millisecond)
	}
	return false
}

func readPid(t *testing.T, s string) int {
	t.Helper()
	m := regexp.MustCompile(`pid=(\d+)`).FindStringSubmatch(s)
	if m == nil {
		t.Fatalf("no pid in %q", s)
	}
	n, _ := strconv.Atoi(m[1])
	return n
}

func TestShellKeeps(t *testing.T) {
	g := newRig(t, "alias fromrc='echo rc alias'\n")
	g.do("echo one", "one\n", 0)
	g.do("export AB=two; plain=3", "", 0)
	g.do("alias hi='echo hello'", "", 0)
	g.do("f() { echo \"f:$1\" }", "", 0)
	g.do(`echo $AB $plain; hi; f x; fromrc; sh -c 'echo $AB'`, "two 3\nhello\nf:x\nrc alias\ntwo\n", 0)
	g.do("false", "", 1)
	g.do("echo $?", "1\n", 0)
	g.do("(exit 7)", "", 7)
	if e := g.do("cd /usr/bin", "", 0); e.cwd != "/usr/bin" {
		t.Errorf("folder %q", e.cwd)
	}
	g.do("pwd", "/usr/bin\n", 0)
	g.do("printf 'no newline'", "no newline", 0)
	g.do("stty size; [ -t 0 ] && echo tty; echo $TERM", "24 100\ntty\nxterm-256color\n", 0)
	g.do("echo \"[$HISTFILE]\"", "[]\n", 0)
	// the folder given with a command, also a long one with odd letters
	long := filepath.Join(g.dir, strings.Repeat("д", 100), "a 'b' $c", strings.Repeat("е", 100), strings.Repeat("ж", 100))
	if err := os.MkdirAll(long, 0o700); err != nil {
		t.Fatal(err)
	}
	g.n++
	if why := g.sh.run(g.n, "pwd", long, 100, 24); why != "" {
		t.Fatal(why)
	}
	if out, _ := g.wait(); out != long+"\n" {
		t.Errorf("folder: %q", out)
	}
	g.n++
	g.sh.run(g.n, "echo ran", "/no/such/folder", 100, 24)
	if out, e := g.wait(); strings.Contains(out, "ran") || e.code == 0 {
		t.Errorf("a command ran though its folder is gone: %q %d", out, e.code)
	}
	g.do("echo still $AB", "still two\n", 0)
	if why := g.sh.run(99, "echo a\necho b", "", 100, 24); why != "bad command" {
		t.Errorf("two lines: %q", why)
	}
}

func TestShellRc(t *testing.T) {
	g := newRig(t, `echo noise from rc
print -n 'half a line'
zmodload zsh/terminfo
p() { PROMPT='junk> '; RPROMPT=right; echo hook noise }
precmd_functions+=(p)
q() { echo before $1 }
preexec_functions+=(q)
HISTFILE=$HOME/.zsh_history
SAVEHIST=1000
setopt inc_append_history share_history
export PAGER=less TERM=xterm
`)
	hist := filepath.Join(g.dir, ".zsh_history")
	if err := os.WriteFile(hist, []byte("old\n"), 0o600); err != nil {
		t.Fatal(err)
	}
	for i := 0; i < 3; i++ { // what the hooks of the rc print after a command is part of its output
		g.start("echo two")
		if out, _ := g.wait(); strings.Contains(out, "junk") || strings.Contains(out, "before") || out != "two\nhook noise\n" {
			t.Errorf("command %d: %q", i+1, out)
		}
	}
	g.start(`echo "[${ZDOTDIR-unset}:$PAGER:$TERM]"`)
	if out, _ := g.wait(); !strings.HasPrefix(out, "[unset:cat:xterm-256color]\n") {
		t.Errorf("environment: %q", out)
	}
	if left, _ := filepath.Glob(filepath.Join(g.sh.tmp, "beacon-term-*")); len(left) > 0 {
		t.Errorf("left behind: %v", left)
	}
	g.start("exit")
	g.wait()
	if b, _ := os.ReadFile(hist); string(b) != "old\n" {
		t.Errorf("history written: %q", b)
	}

	// a ZDOTDIR of the user's own is given back and used
	z := filepath.Join(t.TempDir(), "it's mine")
	_ = os.Mkdir(z, 0o700)
	_ = os.WriteFile(filepath.Join(z, ".zshenv"), []byte("E=env\n"), 0o600)
	_ = os.WriteFile(filepath.Join(z, ".zshrc"), []byte("R=rc\n"), 0o600)
	t.Setenv("ZDOTDIR", z)
	openRig(t, g.dir).do(`echo "$ZDOTDIR:$E:$R"`, z+":env:rc\n", 0)
}

func TestShellInput(t *testing.T) {
	g := newRig(t, "")
	g.start(`printf 'Go? '; read x; echo "got [$x]"`)
	g.see("Go? ")
	g.say("да y")
	if out, _ := g.wait(); out != "да y\ngot [да y]\n" {
		t.Errorf("read: %q", out)
	}
	if why := g.sh.input(g.n, "late", false); why != "no run" {
		t.Errorf("input after the end: %q", why)
	}

	g.start(`printf 'Password: '; read -s p; echo; echo "len ${#p}"`)
	hidden := func(on bool) string {
		out, _ := g.until(func(_ string, e shellEvent) bool { return e.kind == "hide" && e.on == on && e.run == g.n })
		return out
	}
	hidden(true)
	g.say("secret")
	out, _ := g.wait()
	if strings.Contains(out, "secret") || !strings.Contains(out, "len 6") {
		t.Errorf("read -s: %q", out)
	}
	g.start("sh -c 'stty -echo; read a; stty echo; sleep 0.4; echo ok'")
	hidden(true)
	g.say("x")
	hidden(false)
	g.wait()
	g.start("stty -echo -icanon; sleep 0.4; stty sane") // a menu, not a password
	g.until(func(_ string, e shellEvent) bool {
		if e.kind == "hide" {
			t.Error("a menu taken for a password")
		}
		return e.kind == "end"
	})
	g.do("printf 'a\\nb\\n'", "a\nb\n", 0) // the terminal is as it was after stty sane

	// an answer nobody read is not run as a command
	g.start("sleep 0.4")
	g.say("echo WRONG > wrong.txt")
	g.wait()
	g.do("echo next; ls", "next\n", 0)
	g.start("echo go; cat")
	g.see("go")
	g.say("line")
	g.see("line\nline\n")
	if why := g.sh.input(g.n, "", true); why != "" {
		t.Fatal(why)
	}
	if out, e := g.wait(); e.code != 0 || strings.ContainsAny(out, "\x04\b") {
		t.Errorf("end of input: %q %d", out, e.code)
	}
}

func TestShellLong(t *testing.T) {
	g := newRig(t, "")
	for _, n := range []int{1500, 6000} { // 3000 and 12000 bytes
		s := strings.Repeat("я", n)
		g.do("echo "+s, s+"\n", 0)
		g.do("echo a"+s, "a"+s+"\n", 0)
	}
	g.start("echo 'open")
	if out, e := g.wait(); e.code == 0 || !strings.Contains(out, "unmatched") {
		t.Errorf("open quote: %q %d", out, e.code)
	}
	g.start("seq 1 100000; echo last")
	out, _ := g.wait()
	if l := strings.Split(out, "\n"); len(l) != 100002 || l[99999] != "100000" || l[100000] != "last" {
		t.Errorf("long output: %d lines", len(l))
	}
	g.do("echo after", "after\n", 0)
}

func TestShellStop(t *testing.T) {
	g := newRig(t, "")
	g.do("export KEEP=1", "", 0)
	stop := func(line string, min, max time.Duration) {
		t.Helper()
		g.start(line)
		g.see("go")
		t0 := time.Now()
		g.sh.stop(g.n)
		out, e := g.wait()
		if d := time.Since(t0); d < min || d > max || !e.killed || e.gone || e.code == 0 {
			t.Errorf("%s: %v %+v", line, d, e)
		}
		if strings.ContainsRune(out, 3) {
			t.Errorf("%s: %q", line, out)
		}
	}
	stop("echo go; sleep 311", 0, time.Second)
	stop("echo go; while :; do :; done", 0, time.Second)
	stop("yes go", 0, 2*time.Second)
	stop("(trap '' INT; echo go; sleep 312)", 1400*time.Millisecond, 3*time.Second)
	g.do("echo $KEEP", "1\n", 0)
	// told to stop before it began, or just as it begins
	for i := 0; i < 20; i++ {
		g.start("sleep 313")
		time.Sleep(time.Duration(i) * time.Millisecond / 2)
		g.sh.stop(g.n)
		t0 := time.Now()
		if _, e := g.wait(); !e.killed || e.gone || time.Since(t0) > time.Second {
			t.Errorf("early stop %d: %v %+v", i, time.Since(t0), e)
		}
	}
	// the shell itself is deaf: closed
	g.start("trap '' INT; echo go; while :; do :; done")
	g.see("go")
	g.sh.stop(g.n)
	if _, e := g.wait(); !e.killed || !e.gone {
		t.Errorf("deaf shell: %+v", e)
	}
	if !pidGone(g.sh.cmd.Process.Pid) {
		t.Error("the shell is still there")
	}
}

// Ctrl+C that lands in a slow hook of the rc, after the command itself has ended.
func TestShellStopInHook(t *testing.T) {
	g := newRig(t, "precmd_functions+=(slow)\nslow() { [[ -n $S ]] && sleep 0.6 }\n")
	g.do("S=1", "", 0)
	g.start("echo go")
	g.see("go")
	time.Sleep(200 * time.Millisecond)
	g.sh.stop(g.n)
	if _, e := g.wait(); e.gone {
		t.Errorf("the shell was lost: %+v", e)
	}
	g.do("echo $S", "1\n", 0)
}

func TestShellGone(t *testing.T) {
	g := newRig(t, "")
	g.start("echo bye; exit 3")
	if out, e := g.wait(); out != "bye\n" || e.code != 3 || !e.gone || e.killed {
		t.Errorf("exit 3: %q %+v", out, e)
	}
	if why := g.sh.run(77, "echo x", "", 80, 24); why == "" {
		t.Error("a dead shell took a command")
	}
	g.open()
	g.do("echo new", "new\n", 0)
	_ = g.sh.cmd.Process.Kill() // without a command
	g.until(func(_ string, e shellEvent) bool { return e.kind == "gone" })
}

func TestShellBackground(t *testing.T) {
	g := newRig(t, "")
	g.start("sleep 314 & echo pid=$!")
	out, _ := g.wait()
	pid := readPid(t, out)
	defer func() { _ = syscall.Kill(pid, syscall.SIGKILL) }()
	g.start("echo go; sleep 315")
	g.see("go")
	g.sh.stop(g.n)
	g.wait()
	if syscall.Kill(pid, 0) != nil {
		t.Error("Ctrl+C reached the background")
	}
	g.start("(sleep 0.5; echo late) &")
	g.wait()
	for i := 0; i < 40 && !strings.Contains(g.bg.String(), "late\n"); i++ {
		select {
		case e := <-g.ev:
			if e.kind == "bg" {
				g.bg.WriteString(strings.ReplaceAll(e.s, "\r\n", "\n"))
			}
		case <-time.After(100 * time.Millisecond):
		}
	}
	if !strings.Contains(g.bg.String(), "late\n") {
		t.Errorf("late output: %q", g.bg.String())
	}

	g.start("sh -c 'echo pid=$$; exec sleep 316'")
	front := readPid(t, g.see("\n"))
	shell := g.sh.cmd.Process.Pid
	g.sh.close()
	if !pidGone(front) || !pidGone(shell) {
		t.Error("close left the command or the shell")
	}
	if !pidGone(pid) {
		t.Error("close left the background")
	}
}

// Closing the shell ends what it has in the background, as closing the window
// of a terminal does: while it waits for a command, while one runs, with hup
// turned off by the rc files. What the user let go of (nohup, disown) stays.
func TestShellHup(t *testing.T) {
	for i, busy := range []bool{false, true} {
		g := newRig(t, "unsetopt hup\n")
		g.start(fmt.Sprintf("sleep 33%d & echo pid=$!", i))
		out, _ := g.wait()
		job := readPid(t, out)
		var free []int
		for _, line := range []string{"nohup sleep 334 >/dev/null 2>&1 & echo pid=$!", "sleep 335 >/dev/null 2>&1 & echo pid=$!; disown"} {
			g.start(line)
			out, _ = g.wait()
			pid := readPid(t, out)
			free = append(free, pid)
			defer func() { _ = syscall.Kill(pid, syscall.SIGKILL) }()
		}
		if syscall.Kill(job, 0) != nil {
			t.Error("the job is gone before the close")
		}
		if busy {
			g.start("echo go; sleep 336")
			g.see("go")
		}
		g.sh.close()
		if !pidGone(job) {
			_ = syscall.Kill(job, syscall.SIGKILL)
			t.Errorf("busy %v: the job outlived the shell", busy)
		}
		for _, pid := range free {
			if syscall.Kill(pid, 0) != nil {
				t.Errorf("busy %v: nohup or disown did not help", busy)
			}
		}
	}
}

// The live shell is a colour terminal with UTF-8, whatever the server was
// started with; the codes arrive as they were printed.
func TestShellColors(t *testing.T) {
	t.Setenv("NO_COLOR", "1")
	t.Setenv("TERM", "dumb")
	for _, k := range []string{"LANG", "LC_ALL", "LC_CTYPE"} {
		t.Setenv(k, "")
	}
	g := newRig(t, "export TERM=vt100\n")
	g.do(`echo "$TERM $COLORTERM [${NO_COLOR-none}] $PAGER $GIT_EDITOR"; locale charmap`, "xterm-256color truecolor [none] cat true\nUTF-8\n", 0)
	g.start(`printf '\033[31mred\033[0m\n50%%\r\033[2K'`)
	if g.wait(); g.raw != "\x1b[31mred\x1b[0m\r\n50%\r\x1b[2K" {
		t.Errorf("raw: %q", g.raw)
	}
	g.start("stty -a")
	if out, _ := g.wait(); !strings.Contains(out, "-ixon") {
		t.Errorf("Ctrl+S would freeze the output: %q", out)
	}
	t.Setenv("LC_ALL", "C")
	openRig(t, g.dir).do(`echo "$LC_ALL [$LANG]"`, "C []\n", 0) // the user's own choice stays
}

// The owner's own rc files, as in life. Nothing of them is printed.
func TestShellOwnRc(t *testing.T) {
	needZsh(t)
	home, err := os.UserHomeDir()
	if err != nil {
		t.Skip("no home")
	}
	if _, err := os.Stat(filepath.Join(home, ".zshrc")); err != nil {
		t.Skip("no .zshrc")
	}
	size := func() int64 {
		if st, err := os.Stat(filepath.Join(home, ".zsh_history")); err == nil {
			return st.Size()
		}
		return -1
	}
	was := size()
	t0 := time.Now()
	g := openRig(t, t.TempDir())
	for i, want := range []string{"beacon-first", "beacon-second", "beacon-third"} {
		g.start("echo " + want)
		out, e := g.wait()
		t.Logf("command %d: %v", i+1, time.Since(t0).Round(time.Millisecond))
		if out != want+"\n" || e.code != 0 {
			t.Errorf("command %d: %d bytes instead of %d, code %d", i+1, len(out), len(want)+1, e.code)
		}
		t0 = time.Now()
	}
	g.start("exit")
	g.wait()
	if now := size(); now != was {
		t.Errorf("history file: %d bytes, was %d", now, was)
	}
}

// An answer nobody read, left in a terminal the program put in raw mode, has
// no end of line the shell knows: the next command comes glued to it.
func TestShellRawLeft(t *testing.T) {
	g := newRig(t, "")
	for _, keys := range []string{"y\r", "\x03", "\x04", "да\r\x04"} {
		g.start("stty raw; echo go; sleep 0.4")
		g.see("go")
		g.sh.mu.Lock()
		g.sh.write(shellWrite{b: []byte(keys)})
		g.sh.mu.Unlock()
		g.wait()
		g.do("echo short", "short\n", 0)
		long := strings.Repeat("я", 700)
		g.start("stty raw; echo go; sleep 0.4")
		g.see("go")
		g.sh.mu.Lock()
		g.sh.write(shellWrite{b: []byte(keys)})
		g.sh.mu.Unlock()
		g.wait()
		g.n++
		g.sh.run(g.n, "pwd; echo "+long, "/usr", 100, 24)
		if out, e := g.wait(); out != "/usr\n"+long+"\n" || e.code != 0 {
			t.Errorf("%q: %.200q %d", keys, out, e.code)
		}
		g.do("cd "+g.dir, "", 0)
	}
}

// A command that rewrites the hooks, as "source ~/.zshrc" may, ends all the
// same, and so do the next ones; the history file stays off.
func TestShellHooksRewritten(t *testing.T) {
	rc := "precmd_functions=(mine)\npreexec_functions=()\nmine() { : }\nHISTFILE=$HOME/.zsh_history\nSAVEHIST=100\nsetopt zle prompt_sp inc_append_history\nunsetopt hist_ignore_space\n"
	g := newRig(t, rc)
	hist := filepath.Join(g.dir, ".zsh_history")
	if err := os.WriteFile(hist, []byte("old\n"), 0o600); err != nil {
		t.Fatal(err)
	}
	for _, line := range []string{"source ~/.zshrc", "precmd_functions=()", "preexec_functions=()", "unset precmd_functions preexec_functions", "source ~/.zshrc; false"} {
		g.start(line)
		_, e := g.until(func(_ string, e shellEvent) bool { return e.kind == "end" })
		if want := strings.HasSuffix(line, "false"); (e.code != 0) != want {
			t.Errorf("%s: code %d", line, e.code)
		}
		g.do("echo next", "next\n", 0)
	}
	g.start("source ~/.zshrc; echo go; sleep 317") // and when it is stopped half-way
	g.see("go")
	g.sh.stop(g.n)
	if _, e := g.wait(); !e.killed || e.gone {
		t.Errorf("stopped: %+v", e)
	}
	g.do("echo next", "next\n", 0)
	g.start("exit")
	g.wait()
	if b, _ := os.ReadFile(hist); string(b) != "old\n" {
		t.Errorf("history written: %q", b)
	}
}

// feedShell is a shell without a process, for what goes through feed and show.
func feedShell(zle bool) *shell {
	sh := &shell{mark: []byte(string(rune(termMark)) + "0123456789abcdef"), state: shRunning, runID: 1, wake: make(chan struct{}, 1)}
	if zle {
		sh.zle = &zleState{}
	}
	sh.sc = sh.scanner()
	return sh
}

func feedPiece() []byte {
	return []byte(strings.Repeat("\x1b[32mok\x1b[0m строка вывода 1234567890\r\n", shellPiece/52))
}

// A piece of output without a mark is copied into the queue and nowhere else
// under the lock. The string for the page is made by sendLoop.
func TestShellFeedAllocs(t *testing.T) {
	b := feedPiece()
	for _, zle := range []bool{true, false} {
		sh := feedShell(zle)
		if n := testing.AllocsPerRun(100, func() { sh.q, sh.qBytes = nil, 0; sh.feed(b) }); n > 3 {
			t.Errorf("zle %v: %v allocations for one piece", zle, n)
		}
	}
}

func BenchmarkShellFeed(b *testing.B) {
	p := feedPiece()
	for _, n := range []int{len(p), 1 << 10} { // one big piece; small ones that are joined in the queue
		b.Run(strconv.Itoa(n), func(b *testing.B) {
			sh := feedShell(true)
			b.SetBytes(int64(len(p)))
			b.ReportAllocs()
			for n0 := 0; n0 < b.N; n0++ {
				sh.q, sh.qBytes = nil, 0
				for i := 0; i < len(p); i += n {
					sh.feed(p[i:min(i+n, len(p))])
				}
			}
		})
	}
}

// However the output is cut, the page is given the same: a letter in halves, a
// byte that is no letter, the start of a mark, the echo of Ctrl+C and Ctrl+D.
func TestShellFeedCut(t *testing.T) {
	for _, zle := range []bool{true, false} {
		sh := feedShell(zle)
		in := "ё€😀 a\x1eb \x1e0123x\r\nbash: no such thing\r\n" + string(sh.mark[:9]) + "- end\r\n" + string(sh.mark[:4])
		for step := 1; step <= len(in); step++ {
			sh := feedShell(zle)
			got, buf := "", make([]byte, step)
			for i := 0; i < len(in); i += step { // one buffer for all, as in readLoop
				sh.feed(buf[:copy(buf, in[i:])])
			}
			sh.show(sh.sc.rest(), "out")
			for _, e := range shellTake(sh) {
				got += e.s
			}
			if got != in {
				t.Fatalf("zle %v by %d: %q", zle, step, got)
			}
		}
		sh.show([]byte("\x04\b\ba\x03b\x04c\x04\bd\xffe\x04\x04\b\b"), "out")
		want := "abc\bd\ufffde"
		if zle {
			want = "\x04\b\ba\x03b\x04c\x04\bd\ufffde\x04\x04\b\b"
		}
		if q := shellTake(sh); len(q) != 1 || q[0].s != want || sh.qBytes != 0 {
			t.Errorf("zle %v: %+v", zle, q)
		}
	}
}

// The two lines of bash without a terminal are taken out in both modes, and no others.
func TestShellFeedNoise(t *testing.T) {
	for in, want := range map[string]string{
		"a\r\nbash: no job control in this shell\r\nb":                             "a\r\nb",
		"bash: cannot set terminal process group (-1): Inappropriate ioctl\r\nb\n": "b\n",
		"bash: no job control in this shell\nbash: x: command not found\r\n":       "bash: x: command not found\r\n",
		"say bash: no job control in this shell\r\n":                               "say bash: no job control in this shell\r\n",
		"bash: no job control in this shell, is it\r\n":                            "bash: no job control in this shell, is it\r\n",
		"bash: no job control in this shell":                                       "bash: no job control in this shell",
	} {
		for _, zle := range []bool{true, false} {
			sh := feedShell(zle)
			got := ""
			sh.feed([]byte(in))
			for _, e := range shellTake(sh) {
				got += e.s
			}
			if got != want {
				t.Errorf("zle %v, %q: %q, want %q", zle, in, got, want)
			}
		}
	}
}

func shellTake(sh *shell) []shellEvent {
	q := sh.q
	sh.q, sh.qBytes = nil, 0
	for i := range q {
		q[i].s = string(q[i].b)
	}
	return q
}
