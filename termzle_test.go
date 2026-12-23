//go:build darwin || linux

package main

import (
	"os"
	"os/exec"
	"path/filepath"
	"regexp"
	"strings"
	"syscall"
	"testing"
	"time"
)

// zleHome is a home of the test's own: the history and the rc files of the
// user are never touched.
func zleHome(t *testing.T, rc string) string {
	t.Helper()
	needZsh(t)
	home, _ := filepath.EvalSymlinks(t.TempDir())
	if err := os.WriteFile(filepath.Join(home, ".zshrc"), []byte("HISTFILE=$HOME/.zsh_history HISTSIZE=100 SAVEHIST=100\nPROMPT='<%~> '\n"+rc), 0o600); err != nil {
		t.Fatal(err)
	}
	t.Setenv("HOME", home)
	t.Setenv("HISTFILE", filepath.Join(home, ".zsh_history"))
	t.Setenv("ZDOTDIR", "")
	os.Unsetenv("ZDOTDIR")
	return home
}

// The proof the zle mode stands on, with nothing but a pseudo terminal: the
// prompt comes, the marks of the hooks come with it, and the hidden widget
// changes the folder and keeps the line begun.
func TestPtyZle(t *testing.T) {
	home := zleHome(t, "setopt prompt_subst; PROMPT='<$(print -r -- $PWD)> '\n")
	dir, err := shellRc(t.TempDir(), "KEY", zleHooks)
	if err != nil {
		t.Fatal(err)
	}
	m, s, err := ptyOpen()
	if err != nil {
		t.Fatal(err)
	}
	defer m.Close()
	cmd := exec.Command("/bin/zsh", "-il")
	cmd.Dir, cmd.Env = home, shellEnv(dir, true)
	cmd.Stdin, cmd.Stdout, cmd.Stderr = s, s, s
	cmd.SysProcAttr = &syscall.SysProcAttr{Setsid: true, Setctty: true, Ctty: 0}
	_ = ptySize(m, 100, 24)
	err = cmd.Start()
	s.Close()
	if err != nil {
		t.Fatal(err)
	}
	defer func() { _ = cmd.Process.Kill(); _ = cmd.Wait() }()
	got := make(chan string, 256)
	go func() {
		b := make([]byte, 4096)
		for {
			n, err := m.Read(b)
			if err != nil {
				return
			}
			got <- string(b[:n])
		}
	}()
	see := func(text string) {
		t.Helper()
		out := ""
		for limit := time.After(10 * time.Second); !strings.Contains(out, text); {
			select {
			case x := <-got:
				out += x
			case <-limit:
				t.Fatalf("no %q in %q", text, out)
			}
		}
		t.Logf("%q", out)
	}
	mark := "\x1eKEY"
	end := func(code, dir string) string { return mark + code + mark + dir + mark }
	see(end("0", home))
	see("<" + home + "> ")
	_, _ = m.WriteString("(exit 7)\r")
	see(mark + "B")
	see(end("7", home))
	see("<" + home + "> ")
	_, _ = m.WriteString("echo be")
	see("e")
	time.Sleep(200 * time.Millisecond)
	if a, err := ptyAttr(m); err != nil || !zleReads(a) {
		t.Errorf("the line editor is not seen: %+v", a)
	}
	_ = os.WriteFile(filepath.Join(dir, "cd"), []byte("/usr/bin\n"), 0o600)
	_, _ = m.WriteString(zleCdKeys)
	see(end("C", "/usr/bin"))
	see("</usr/bin> ")
	_, _ = m.WriteString("gun-$PWD\r")
	see("begun-/usr/bin\r\n")
}

// zleRig is a live shell with its line editor on.
type zleRig struct {
	t    *testing.T
	sh   *shell
	ev   chan shellEvent
	home string
}

func newZle(t *testing.T, rc string) *zleRig {
	t.Helper()
	g := &zleRig{t: t, home: zleHome(t, rc)}
	g.open()
	return g
}

func (g *zleRig) open() {
	g.t.Helper()
	ch := make(chan shellEvent, 1<<14)
	sh, err := zleStart("/bin/zsh", g.home, g.t.TempDir(), 100, 24, func(e shellEvent) { ch <- e })
	if err != nil {
		g.t.Fatal(err)
	}
	g.sh, g.ev = sh, ch
	g.t.Cleanup(sh.close)
}

var zleCodes = regexp.MustCompile(`\x1b\[[0-9;?]*[A-Za-z]|\r`)

// until takes events up to the one want accepts; out is what was printed, without codes.
func (g *zleRig) until(what string, want func(out string, e shellEvent) bool) (string, shellEvent) {
	g.t.Helper()
	raw := ""
	for limit := time.After(10 * time.Second); ; {
		select {
		case e := <-g.ev:
			g.sh.ack(shellUnits(e.s))
			raw += e.s
			if strings.Contains(e.s, g.sh.key) || strings.Contains(e.s, "\x1e") {
				g.t.Errorf("a mark is shown: %q", e.s)
			}
			if out := zleCodes.ReplaceAllString(raw, ""); want(out, e) {
				return out, e
			}
		case <-limit:
			g.t.Fatalf("no %s, so far %.400q", what, raw)
		}
	}
}

func (g *zleRig) kind(k string) (string, shellEvent) {
	g.t.Helper()
	return g.until(k, func(_ string, e shellEvent) bool { return e.kind == k })
}

func (g *zleRig) see(text string) string {
	g.t.Helper()
	out, _ := g.until(text, func(out string, _ shellEvent) bool { return strings.Contains(out, text) })
	return out
}

func (g *zleRig) keys(s string) {
	g.t.Helper()
	if why := g.sh.zleKeys(s); why != "" {
		g.t.Fatalf("%q: %s", s, why)
	}
}

// do types a line and gives back what it printed and how it ended; it leaves off at the next prompt.
func (g *zleRig) do(line string) (string, shellEvent) {
	g.t.Helper()
	g.keys(line + "\r")
	g.kind("begin")
	out, e := g.kind("end")
	g.see("> ")
	return out, e
}

// The prompt, the command and its end come apart; an empty line is no command.
func TestZleMarks(t *testing.T) {
	g := newZle(t, "pick() { sh -c 'sleep 0.7' }; zle -N pick; bindkey '^G' pick\n")
	if _, e := g.kind("prompt"); e.cwd != g.home {
		t.Errorf("the folder at the start: %q", e.cwd)
	}
	g.see("<~> ")
	if out, e := g.do("echo один; cd /usr/bin; (exit 7)"); !strings.HasPrefix(out, "один\n") || e.code != 7 || e.cwd != "/usr/bin" {
		t.Errorf("got %q %+v", out, e)
	}
	g.keys("\r")
	if _, e := g.until("prompt", func(_ string, e shellEvent) bool { return e.kind == "prompt" || e.kind == "end" }); e.kind != "prompt" {
		t.Errorf("an empty line: %+v", e)
	}
	g.see("> ")
	g.keys("read -s x; echo got-$x\r")
	if _, e := g.kind("hide"); !e.on {
		t.Error("hidden input is not told")
	}
	g.keys("secret\r")
	if out, _ := g.kind("end"); strings.Contains(strings.ReplaceAll(out, "got-secret", ""), "secret") || !strings.Contains(out, "got-secret") {
		t.Errorf("hidden input: %q", out)
	}
	g.see("> ")
	g.keys("sh -c 'sleep 0.6'\r")
	g.kind("begin")
	if _, e := g.kind("fg"); !e.on {
		t.Error("a program in front is not told")
	}
	g.kind("end") // and nobody is in front again
	g.see("> ")
	g.keys("\x07") // a program run by a widget: in front, but no command
	if _, e := g.until("fg", func(_ string, e shellEvent) bool { return e.kind == "fg" || e.kind == "begin" }); !e.on {
		t.Errorf("a widget: %+v", e)
	}
	if _, e := g.until("fg off", func(_ string, e shellEvent) bool { return e.kind == "fg" || e.kind == "begin" }); e.kind != "fg" || e.on {
		t.Errorf("a widget is over: %+v", e)
	}
	g.keys("exit 3\r")
	if _, e := g.kind("gone"); e.code != 3 || e.why != "" {
		t.Errorf("exit: %+v", e)
	}
}

// A command or the rc files wipe the hooks: the end is told all the same and they are back.
func TestZleHooksGone(t *testing.T) {
	g := newZle(t, "precmd_functions=() preexec_functions=()\n")
	g.kind("prompt")
	g.do("precmd_functions=()")
	if _, e := g.do("cd /usr; precmd_functions=() preexec_functions=()"); e.cwd != "/usr" {
		t.Errorf("%+v", e)
	}
	if out, e := g.do("echo back; false"); !strings.HasPrefix(out, "back\n") || e.code != 1 {
		t.Errorf("after: %q %+v", out, e)
	}
	// another zsh has neither the hooks nor the widgets: the begin and the end are guessed
	g.keys("exec /bin/zsh -f\r")
	g.kind("end")
	g.keys("echo go; sleep 1\r")
	g.kind("begin")
	g.kind("end")
	g.keys("echo o''k\r")
	g.see("ok\n")
}

func TestZleCd(t *testing.T) {
	odd := "с пробелом $x 'и"
	g := newZle(t, "chpwd() { echo noise }\n")
	if err := os.Mkdir(filepath.Join(g.home, odd), 0o700); err != nil {
		t.Fatal(err)
	}
	g.see("<~> ")
	g.keys("echo be")
	g.see("e")
	g.sh.cd(filepath.Join(g.home, odd))
	if out, e := g.kind("cwd"); e.cwd != filepath.Join(g.home, odd) || !e.on || strings.Contains(out, "noise") {
		t.Errorf("%q %+v", out, e)
	}
	g.see(odd + "> echo be")
	g.keys("gun\r")
	g.see("begun\n")
	g.kind("end")
	g.see("> ")
	// during a command: after it, and the program gets nothing typed
	g.keys("cat -v\r")
	g.kind("begin")
	g.sh.cd("/usr/bin")
	time.Sleep(400 * time.Millisecond)
	g.keys("\x04")
	if out, e := g.kind("end"); strings.Contains(out, "^X") || e.code != 0 {
		t.Errorf("the program got %q %+v", out, e)
	}
	if out, e := g.kind("cwd"); e.cwd != "/usr/bin" || strings.Contains(out, "^X") {
		t.Errorf("%q %+v", out, e)
	}
	g.see("</usr/bin> ")
	g.sh.cd("/no/such")
	if _, e := g.kind("cwd"); e.cwd != "/usr/bin" || e.on {
		t.Errorf("no folder: %+v", e)
	}
}

// The history is the user's own file, by the user's own settings, and nothing of ours is in it.
func TestZleHistory(t *testing.T) {
	g := newZle(t, "")
	g.see("> ")
	g.do("echo first")
	g.sh.cd("/usr")
	g.kind("cwd")
	g.do("echo second")
	g.sh.close()
	file := filepath.Join(g.home, ".zsh_history")
	if b, _ := os.ReadFile(file); string(b) != "echo first\necho second\n" {
		t.Errorf("saved: %q", b)
	}
	g.open()
	g.see("> ")
	g.keys("\x1b[A")
	g.see("echo second")
	g.keys("\r")
	g.see("second\n")
	g.kind("end")
	g.see("> ")
	g.keys("sleep 337\r") // closed in the middle of a command
	g.kind("begin")
	g.sh.close()
	if b, _ := os.ReadFile(file); !strings.HasSuffix(string(b), "sleep 337\n") {
		t.Errorf("saved with a command running: %q", b)
	}
}

func TestZleSize(t *testing.T) {
	g := newZle(t, "")
	g.see("> ")
	if out, _ := g.do("stty size"); !strings.HasPrefix(out, "24 100\n") {
		t.Errorf("at the start: %q", out)
	}
	g.keys("echo be")
	g.see("e")
	g.sh.size(60, 20)
	g.see("> echo be") // redrawn, with the line begun
	g.keys("gun $COLUMNS; stty size; read x; stty size\r")
	g.see("begun 60\n20 60\n")
	g.sh.size(70, 21)
	g.keys("\r")
	g.see("21 70\n")
}

func TestZleClose(t *testing.T) {
	g := newZle(t, "unsetopt hup\n")
	g.see("> ")
	pid := func(line string) int {
		g.keys(line + "\r")
		out, _ := g.until("a pid", func(out string, _ shellEvent) bool { return regexp.MustCompile(`pid=\d+\n`).MatchString(out) })
		return readPid(t, out)
	}
	job := pid("sleep 338 & echo pid=$!")
	g.kind("end")
	free := pid("nohup sleep 339 >/dev/null 2>&1 & echo pid=$!")
	defer func() { _ = syscall.Kill(free, syscall.SIGKILL) }()
	g.kind("end")
	stopped := pid("sh -c 'echo pid=$$; exec sleep 340'")
	g.keys("\x1a")
	if _, e := g.kind("end"); e.code != 128+int(syscall.SIGTSTP) {
		t.Errorf("Ctrl+Z: %+v", e)
	}
	g.see("> ")
	front := pid("sh -c 'echo pid=$$; exec sleep 341'")
	g.sh.close()
	for name, p := range map[string]int{"&": job, "Ctrl+Z": stopped, "in front": front, "the shell": g.sh.cmd.Process.Pid} {
		if !pidGone(p) {
			_ = syscall.Kill(p, syscall.SIGKILL)
			t.Errorf("%s outlived the shell", name)
		}
	}
	if syscall.Kill(free, 0) != nil {
		t.Error("nohup did not help")
	}
	if _, err := os.Stat(g.sh.rcDir); err == nil {
		t.Error("the folder of the shell is left")
	}
}

// One Ctrl+C only asks; three in two seconds end what does not listen.
func TestZleTripleC(t *testing.T) {
	g := newZle(t, "")
	g.see("> ")
	g.keys("echo no")
	g.see("o")
	g.keys("\x03") // the line begun is dropped, that is no command
	g.kind("prompt")
	g.see("> ")
	g.keys("sh -c 'trap \"\" INT; echo pid=$$; while :; do sleep 0.2; done'\r")
	out, _ := g.until("a pid", func(out string, _ shellEvent) bool { return regexp.MustCompile(`pid=\d+\n`).MatchString(out) })
	pid := readPid(t, out)
	g.keys("\x03")
	time.Sleep(1700 * time.Millisecond)
	g.keys("\x03")
	time.Sleep(600 * time.Millisecond)
	if syscall.Kill(pid, 0) != nil {
		t.Fatal("one Ctrl+C has ended a program that ignores it")
	}
	time.Sleep(1500 * time.Millisecond)
	for i := 0; i < 3; i++ {
		g.keys("\x03")
	}
	if _, e := g.kind("end"); e.code != 128+int(syscall.SIGKILL) || !pidGone(pid) {
		t.Errorf("three: %+v", e)
	}
	g.see("> ")
	g.keys("trap '' INT; while :; do :; done\r") // the shell itself: only a new one helps
	g.kind("begin")
	time.Sleep(200 * time.Millisecond)
	for i := 0; i < 3; i++ {
		g.keys("\x03")
	}
	if _, e := g.kind("gone"); e.why != "killed" {
		t.Errorf("the shell: %+v", e)
	}
}

// Through the socket: what the page of the next step stands on.
func TestZleLink(t *testing.T) {
	g := newLink(t, "PROMPT='<%~> ' HISTFILE=$HOME/.zsh_history\n")
	g.see0(t)
	t.Setenv("BEACON_TERM", "zle")
	r := g.call("termopen", map[string]any{"cols": 90, "rows": 31})
	if r["ok"] != true || r["live"] != true || r["fresh"] != true {
		t.Fatalf("termopen: %v", r)
	}
	if e := g.kind("prompt"); e["cwd"] != g.root {
		t.Errorf("prompt: %v, the folder %s", e, g.root)
	}
	text := func(want string) {
		t.Helper()
		raw := ""
		g.until(func(_ string, e map[string]any) bool {
			if e["k"] == "out" {
				if _, has := e["run"]; has {
					t.Errorf("run in %v", e)
				}
				raw += e["s"].(string)
			}
			return strings.Contains(zleCodes.ReplaceAllString(raw, ""), want)
		})
	}
	typed := func(s string) {
		t.Helper()
		if r := g.call("termkeys", map[string]any{"s": s}); r["ok"] != true {
			t.Fatalf("termkeys: %v", r)
		}
	}
	text("> ")
	typed("stty size; mkdir -p ../next; cd ..\r")
	g.kind("begin")
	if e := g.kind("end"); e["code"] != 0.0 || e["cwd"] != "~" {
		t.Errorf("end: %v", e)
	}
	if r := g.call("termopen", nil); r["fresh"] != nil || r["live"] != true || r["cwd"] != "~" {
		t.Errorf("again: %v", r)
	}
	if r := g.call("term", map[string]any{"text": "echo no"}); r["ok"] == true {
		t.Errorf("a line in the zle mode: %v", r)
	}
	r = g.call("chroot", map[string]any{"path": filepath.Join(g.s.home, "next")})
	if r["ok"] != true {
		t.Fatalf("chroot: %v", r)
	}
	g.root = r["dir"].(string)
	g.call("termopen", nil)
	if e := g.kind("cwd"); e["cwd"] != g.root || e["bad"] != nil {
		t.Errorf("another folder: %v", e)
	}
	typed("yes\r")
	g.kind("begin")
	time.Sleep(300 * time.Millisecond)
	typed("\x03")
	if e := g.kind("end"); e["code"] != 130.0 {
		t.Errorf("yes: %v", e)
	}
	sh := g.shell()
	typed("exit\r")
	if e := g.kind("gone"); e["code"] != 130.0 || e["why"] != nil {
		t.Errorf("gone: %v", e)
	}
	<-sh.done
	if r := g.call("termkeys", map[string]any{"s": "x"}); r["err"] != "no shell" {
		t.Errorf("no shell: %v", r)
	}
	if r := g.call("termopen", nil); r["fresh"] != true {
		t.Errorf("a new one: %v", r)
	}
	sh = g.shell()
	_ = g.ws.nc.Close()
	select {
	case <-sh.done:
	case <-time.After(5 * time.Second):
		t.Error("the shell outlived its socket")
	}
}

// see0: without the switch the page is told to work the old way.
func (g *linkRig) see0(t *testing.T) {
	t.Helper()
	if r := g.call("termopen", nil); r["ok"] != true || r["live"] != false {
		t.Errorf("termopen without zle: %v", r)
	}
}

// Inside a command the editor may read too (vared, zed, select): that is not the end of it.
func TestZleVared(t *testing.T) {
	g := newZle(t, "")
	g.see("> ")
	still := func(what string) {
		t.Helper()
		for limit := time.After(1800 * time.Millisecond); ; {
			select {
			case e := <-g.ev:
				if e.kind == "end" || e.kind == "prompt" {
					t.Fatalf("%s is taken for the end: %+v", what, e)
				}
			case <-limit:
				return
			}
		}
	}
	g.keys("x=ab; vared x; echo got-$x; (exit 4)\r")
	g.kind("begin")
	still("vared")
	g.keys("c")
	still("vared after a key")
	g.keys("\r")
	if out, e := g.kind("end"); !strings.Contains(out, "got-abc\n") || e.code != 4 {
		t.Errorf("vared: %q %+v", out, e)
	}
	g.see("> ")
	g.keys("select y in one two; do echo got-$y; break; done\r")
	g.kind("begin")
	still("select")
	g.keys("2\r")
	if out, _ := g.kind("end"); !strings.Contains(out, "got-two\n") {
		t.Errorf("select: %q", out)
	}
	g.see("> ")
	g.keys("vared x; precmd_functions=()\r") // and a hook that is gone is still seen after it
	g.kind("begin")
	still("vared")
	g.keys("\r")
	g.kind("end")
	if _, e := g.do("(exit 5)"); e.code != 5 {
		t.Errorf("after: %+v", e)
	}
}

// The page cannot run the hidden widgets, and a folder is gone to once.
func TestZleForeign(t *testing.T) {
	g := newZle(t, "")
	g.see("> ")
	g.sh.cd("/usr/bin")
	g.kind("cwd")
	g.do("cd /usr")
	quiet := func(what string) {
		t.Helper()
		g.keys("\x03") // whatever is begun is dropped
		n := 0
		g.until("prompt", func(_ string, e shellEvent) bool {
			if e.kind == "cwd" || e.kind == "end" {
				t.Errorf("%s has run a widget: %+v", what, e)
			}
			if e.kind == "prompt" {
				n++
				if e.cwd != "/usr" {
					t.Errorf("%s: the folder %q", what, e.cwd)
				}
			}
			return n > 0
		})
		select {
		case e := <-g.ev:
			if e.kind != "out" {
				t.Errorf("%s: one more event %+v", what, e)
			}
		case <-time.After(300 * time.Millisecond):
		}
	}
	for _, s := range []string{"a" + zleCdKeys + "b", "\x18\x18\x1f\x1f", "a" + zleRehookKeys} {
		g.keys(s)
		time.Sleep(200 * time.Millisecond)
		quiet(strings.Trim(s, "ab"))
	}
	g.keys("\x18")
	g.keys("\x1f")
	time.Sleep(200 * time.Millisecond)
	quiet("in two pieces")
	g.sh.write(shellWrite{b: []byte(zleCdKeys)}) // were it to get through
	g.none("nobody has asked for it", 300*time.Millisecond, "cwd")
	if out, _ := g.do("pwd"); !strings.HasPrefix(out, "/usr\n") {
		t.Errorf("gone to the folder of the last time: %q", out)
	}
}

// A line zsh is slow to take up: what is meant for the widget must not get to the program.
func TestZleSlow(t *testing.T) {
	g := newZle(t, "zmodload zsh/zselect; slow() { zselect -t 60 }; zle -N zle-line-finish slow; nothing() { : }; zle -N nothing; bindkey '^J' nothing\n")
	g.see("> ")
	check := func(what, dir string) {
		t.Helper()
		time.Sleep(400 * time.Millisecond)
		g.keys("\x04")
		if out, e := g.kind("end"); strings.Contains(out, "^X") || e.code != 0 {
			t.Errorf("%s: the program got %q %+v", what, out, e)
		}
		if _, e := g.kind("cwd"); e.cwd != dir || !e.on {
			t.Errorf("%s: %+v", what, e)
		}
		g.see("> ")
	}
	g.keys("cat -v\r")
	g.sh.cd("/usr")
	g.kind("begin")
	check("at once", "/usr")
	g.keys("sleep 1\r")
	g.kind("begin")
	g.keys("cat -v\r")
	g.sh.cd("/usr/bin")
	g.kind("end")
	g.kind("begin")
	check("typed ahead", "/usr/bin")
	g.keys("\n") // Enter that runs nothing (a menu, fzf) does not put it off for ever
	g.sh.cd("/usr")
	if _, e := g.kind("cwd"); e.cwd != "/usr" {
		t.Errorf("after Enter without a command: %+v", e)
	}
}

// Our folder in the temporary one may be cleaned away, and somebody else's may stand in its place.
func TestZleFolder(t *testing.T) {
	g := newZle(t, "")
	g.see("> ")
	if err := os.RemoveAll(g.sh.rcDir); err != nil {
		t.Fatal(err)
	}
	g.sh.cd("/usr")
	if _, e := g.kind("cwd"); e.cwd != "/usr" || !e.on {
		t.Errorf("cleaned away: %+v", e)
	}
	g.see("> ")
	other := t.TempDir()
	_ = os.Chmod(other, 0o700)
	for what, put := range map[string]func() error{
		"a link":           func() error { return os.Symlink(other, g.sh.rcDir) },
		"open to everyone": func() error { _ = os.Mkdir(g.sh.rcDir, 0o700); return os.Chmod(g.sh.rcDir, 0o777) },
	} {
		_ = os.RemoveAll(g.sh.rcDir)
		if err := put(); err != nil {
			t.Fatal(err)
		}
		g.sh.cd("/usr/bin")
		if _, e := g.kind("cwd"); e.on || e.cwd != "/usr" {
			t.Errorf("%s: %+v", what, e)
			g.sh.cd("/usr")
			g.kind("cwd")
		}
		if _, err := os.Stat(filepath.Join(g.sh.rcDir, "cd")); err == nil {
			t.Errorf("%s: written to", what)
		}
	}
	_ = os.RemoveAll(g.sh.rcDir)
}

// Ctrl+C throws away what is not typed yet: nobody is to go on waiting for it.
func TestZleDrain(t *testing.T) {
	sh := &shell{in: make(chan shellWrite, 8), zle: &zleState{sent: true, asked: time.Now()}}
	c := shellWrite{b: []byte{3}, done: make(chan struct{})}
	for _, w := range []shellWrite{{b: []byte(zleCdKeys)}, {b: []byte(zleRehookKeys)}, c, {b: []byte("text")}} {
		sh.write(w)
	}
	sh.drain()
	if sh.zle.sent {
		t.Error("the change of folder counts as sent")
	}
	if !sh.zle.asked.IsZero() {
		t.Error("the hooks count as asked for")
	}
	select {
	case <-c.done:
	default:
		t.Error("the Ctrl+C before will send its signal")
	}
	if len(sh.in) != 0 {
		t.Error("not drained")
	}
}

// A new shell is opened while the old one is still ending: the page hears of both, in order.
func TestZleGone(t *testing.T) {
	g := newLink(t, "PROMPT='<%~> ' HISTFILE=$HOME/.zsh_history\n")
	t.Setenv("BEACON_TERM", "zle")
	g.call("termopen", nil)
	g.kind("prompt")
	g.call("termkeys", map[string]any{"s": "trap '' INT HUP; while :; do :; done\r"})
	g.kind("begin")
	time.Sleep(200 * time.Millisecond)
	old := g.shell()
	g.call("termkeys", map[string]any{"s": "\x03\x03\x03"})
	for i := 0; i < 100 && !old.over(); i++ {
		time.Sleep(20 * time.Millisecond)
	}
	if r := g.call("termopen", nil); r["fresh"] != true {
		t.Fatalf("termopen: %v", r)
	}
	_, e := g.until(func(_ string, e map[string]any) bool { return e["k"] == "gone" || e["k"] == "prompt" })
	if e["k"] != "gone" || e["why"] != "killed" || e["gone"] != true {
		t.Errorf("the old one: %v", e)
	}
	if e["k"] != "prompt" {
		g.kind("prompt")
	}
	<-old.done
	g.call("termkeys", map[string]any{"s": "(exit 6)\r"})
	if _, e := g.until(func(_ string, e map[string]any) bool { return e["k"] == "gone" || e["k"] == "end" }); e["code"] != 6.0 {
		t.Errorf("the new one: %v", e)
	}
	g.shut()
}

// The page is told when the keys of the line are those of vi: Esc is then for zsh.
func TestZleVi(t *testing.T) {
	g := newLink(t, "PROMPT='<%~> ' HISTFILE=$HOME/.zsh_history\nbindkey -v\n")
	t.Setenv("BEACON_TERM", "zle")
	g.call("termopen", nil)
	if e := g.kind("prompt"); e["vi"] != true {
		t.Errorf("at the start: %v", e)
	}
	for _, w := range []struct {
		line string
		vi   any
	}{{"(exit 3)", true}, {"bindkey -e", nil}, {"true", nil}, {"set -o vi", true}, {"bindkey -N my-vivid emacs; bindkey -A my-vivid main", nil}} {
		g.call("termkeys", map[string]any{"s": w.line + "\r"})
		if e := g.kind("end"); e["vi"] != w.vi || w.line == "(exit 3)" && e["code"] != 3.0 {
			t.Errorf("%s: %v", w.line, e)
		}
	}
	g.shut()
}

// shut closes the socket and waits for its shell: it may be saving its history in the home that is about to go.
func (g *linkRig) shut() {
	sh := g.shell()
	_ = g.ws.nc.Close()
	<-sh.done
}
