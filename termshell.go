//go:build darwin || linux

package main

import (
	"bytes"
	"os"
	"os/exec"
	"path/filepath"
	"runtime"
	"strconv"
	"strings"
	"sync"
	"syscall"
	"time"
	"unicode/utf8"
)

// The live shell: one zsh in a pseudo terminal that runs the lines of the
// terminal strip one after another, so that cd, export, aliases and functions
// stay. termlink.go connects it to the socket of the page.
//
// The shell tells the server where a command begins and ends by marks printed
// from its hooks (shellHooks), and between commands it waits for the next one
// inside a hook, reading lines that start with a secret key. Whatever else is
// in the terminal's input then (an answer no program has read) is thrown away
// and never run.

const (
	shellQuiet   = 3 * time.Second        // the rc files take longer: show what they print
	shellReady   = 20 * time.Second       // and longer than this without input: give up
	shellTick    = 150 * time.Millisecond // hidden input and the group in front are looked at this often, with a line editor only while something is awaited (zleWake)
	shellFrame   = 16 * time.Millisecond  // pause between two pieces of output
	shellPiece   = 32 << 10               // one piece at most
	shellBuffer  = 256 << 10              // not sent yet; more, and the program itself waits
	shellRcKeep  = 8 << 10                // of what the rc files print
	shellUnread  = 256 << 10              // sent and not confirmed by the page (ack): no more until it is
	shellBehind  = 64 << 10               // the page is behind by more than this at Ctrl+C: the rest of the output is dropped
	shellLineMax = 500                    // bytes of a command in one line: a Mac terminal takes 1024
)

// shellEvent is what the shell tells its owner, in order, from one goroutine:
//
//	out   run, s                        output of the command
//	hide  run, on                       the program asks for hidden input
//	end   run, code, cwd, killed, gone  the command is over; gone: and the shell too
//	bg    s                             output of the background between commands
//	gone  code                          the shell has ended without a command
//
// With the line editor on the events are others, see termzle.go.
//
// why is "timeout" when the shell was closed because its rc files did not finish.
type shellEvent struct {
	kind             string
	run, code        int
	s, cwd, why      string
	b                []byte // s while the event is in the queue (show): sendLoop makes the string
	on, killed, gone bool
	vi               bool // termzle.go
}

type shellState int

const (
	shStarting shellState = iota // the rc files are running
	shIdle
	shArmed   // a command is sent, its begin mark has not come: the terminal echoes the protocol
	shRunning // up to the end mark
	shDead
)

type shellCmd struct{ line, dir string }

// shellWrite is one write to the terminal. Before a command (cmd) the modes a
// program may have left behind are put right.
type shellWrite struct {
	b          []byte
	cmd        bool
	cols, rows int  // with cmd
	drop       bool // what was typed before and is not read yet is thrown away first
	done       chan struct{}
}

// shellLive holds every shell whose process may be there, for shutdown.
var shellLive sync.Map

// shellCloseAll closes all the live shells at once and waits, but not for ever.
func shellCloseAll() {
	var all sync.WaitGroup
	shellLive.Range(func(k, _ any) bool {
		all.Add(1)
		go func() { defer all.Done(); k.(*shell).close() }()
		return true
	})
	done := make(chan struct{})
	go func() { all.Wait(); close(done) }()
	select {
	case <-done:
	case <-time.After(3 * time.Second): // termKillAll and the guard get the rest
	}
}

type shell struct {
	cmd    *exec.Cmd
	master *os.File
	modes  *syscall.Termios // as ptyOpen made them
	key    string
	mark   []byte
	tmp    string
	rcDir  string
	emit   func(shellEvent)
	in     chan shellWrite
	wake   chan struct{} // something is in q
	done   chan struct{} // the process is reaped, the terminal closed

	mu      sync.Mutex
	room    *sync.Cond // q or unread got shorter, or closing, killed, mute, dead
	state   shellState
	epoch   int // counts commands, the start included: a timer of an old one does nothing
	runID   int // 0: no command
	next    *shellCmd
	sc      *termScanner
	early   []byte    // printed by the rc files, not shown yet
	loud    bool      // the rc files take long: their output is shown at once
	since   time.Time // the start, or the last input
	began   time.Time // the begin mark of the command
	cwd     string
	hidden  bool
	killed  bool
	cut     int // the last command stopped by Ctrl+C, see pass
	why     string
	front   int // group in front the guard knows about
	reads   int
	q       []shellEvent
	qBytes  int
	unread  int // sent and not confirmed yet, see shellUnread
	cols    int // the grid of the page
	rows    int
	closing bool
	mute    bool      // closed by the owner: nothing more is told
	zle     *zleState // nil: the lines come from the page (shellHooks); see termzle.go
}

// shellZsh tells which zsh to run live. With another shell each line keeps
// getting a shell of its own (runSteps).
func shellZsh() (string, bool) {
	sh := os.Getenv("BEACON_SHELL")
	if sh == "" {
		sh = os.Getenv("SHELL")
	}
	return sh, filepath.Base(sh) == "zsh"
}

// shellVars are set before the rc files and again after them; shellNoKeys too, when
// the lines come from the page: no key reaches a pager or an editor there. With the
// line editor of zsh they are those of the user, as in any terminal.
var (
	shellVars   = []string{"TERM=xterm-256color", "COLORTERM=truecolor"}
	shellNoKeys = []string{"PAGER=cat", "GIT_PAGER=cat", "GIT_EDITOR=true"}
)

func shellSet(zle bool) []string {
	if zle {
		return shellVars
	}
	return append(append([]string{}, shellVars...), shellNoKeys...)
}

func shellEnv(rcDir string, zle bool) []string {
	var env []string
	if os.Getenv("LC_ALL") == "" && os.Getenv("LC_CTYPE") == "" && os.Getenv("LANG") == "" { // started not from a terminal: Cyrillic would be printed as codes
		utf8 := "LANG=C.UTF-8"
		if runtime.GOOS == "darwin" {
			utf8 = "LANG=en_US.UTF-8"
		}
		env = append(env, utf8)
	}
	for _, v := range os.Environ() {
		if strings.HasPrefix(v, "NO_COLOR=") || v == "LANG=" { // NO_COLOR of the rc files stays
			continue
		}
		// With TERM_PROGRAM=Apple_Terminal the /etc/zshrc of a Mac brings back the session of a Terminal window.
		if !strings.HasPrefix(v, "TERM_PROGRAM") && !strings.HasPrefix(v, "TERM_SESSION_ID=") {
			env = append(env, v)
		}
	}
	return append(append(env, shellSet(zle)...), "ZDOTDIR="+rcDir)
}

// shellHooks is the .zshenv zsh reads instead of the user's: it gives ZDOTDIR
// back, so zsh finds all the other rc files itself, reads the user's own
// .zshenv and leaves a hook that sets things up once they are all done. The
// functions come first: an alias from the user's file must not get into them.
//
// __beacon_next, the last precmd hook, reports the end of a command and waits
// for the next: <key>+piece of text, <key>d (the text so far is the folder),
// <key>. (it is the command). The marks go to $TTY, so "exec >file" does not
// catch them. The key is looked for anywhere in the line: a program that left
// the terminal in raw mode may leave an answer without an end of line, and it
// comes glued to the front.
//
// __beacon_keep runs after every command (arm) and once at the start: what the
// command did to the hooks or to the settings they stand on ("source ~/.zshrc")
// is put right before zsh gets to them. hup is on (emulate turns it on in
// __beacon_next): closing the shell ends its background too, as closing the window
// of a terminal does. sched is the second way to __beacon_init, for rc files that
// set precmd_functions anew.
const shellHooks = `__beacon_next() {
  local code=$? x n=0 bad=0; emulate -L zsh; unsetopt check_jobs; trap '' INT; PROMPT= RPROMPT= PS2=
  print -rn -- $'\036'"${__beacon_key}$code"$'\036'"${__beacon_key}$PWD"$'\036'"$__beacon_key" >|$TTY
  __beacon_line=
  while :; do
    if ! IFS= read -r x <$TTY; then (( ++n > 20 )) && exit; continue; fi
    case $x in
      *"$__beacon_key"+*) __beacon_line+=${x#*"$__beacon_key"+} ;;
      *"$__beacon_key"d) builtin cd -q -- "$__beacon_line" 2>/dev/null || bad=1; __beacon_line= ;;
      *"$__beacon_key".) break ;;
    esac
  done
  (( bad )) && __beacon_line='print -u2 "beacon: folder not available"; false'
  return $code
}
__beacon_begin() { print -rn -- $'\036'"${__beacon_key}B" >|$TTY }
__beacon_hooks() {
  emulate -L zsh
  typeset -ga precmd_functions preexec_functions
  precmd_functions=("${(@)precmd_functions:#__beacon_(init|next)}" __beacon_next)
  preexec_functions=("${(@)preexec_functions:#__beacon_begin}" __beacon_begin)
}
__beacon_keep() {
  local code=$?
  __beacon_hooks
  unsetopt zle prompt_sp prompt_cr check_jobs
  setopt hist_ignore_space hup
  unset HISTFILE
  return $code
}
__beacon_init() {
  __beacon_keep
  export @VARS@
  unfunction __beacon_init
  __beacon_next
}
@ZDOTDIR@
[[ -r ${ZDOTDIR:-$HOME}/.zshenv ]] && . "${ZDOTDIR:-$HOME}/.zshenv"
typeset -g +x __beacon_key=@KEY@ __beacon_line=
precmd_functions=(__beacon_init)
unsetopt prompt_sp prompt_cr
zmodload zsh/sched 2>/dev/null && sched +0 '(( $+functions[__beacon_init] )) && __beacon_init'
`

// shellRcPrefix starts the name of the folder shellRc makes; the pid of the
// server follows.
const shellRcPrefix = "beacon-term-"

// shellSweep removes the folders of shellRc left by servers that died while a
// shell was starting. tmp is the same as for shellStart.
func shellSweep(tmp string) {
	if tmp == "" {
		tmp = os.TempDir()
	}
	old, _ := filepath.Glob(filepath.Join(tmp, shellRcPrefix+"*"))
	for _, d := range old {
		num, _, _ := strings.Cut(strings.TrimPrefix(filepath.Base(d), shellRcPrefix), "-")
		if pid, err := strconv.Atoi(num); err == nil && pid > 1 && !pidAlive(pid) {
			_ = os.RemoveAll(d)
		}
	}
}

func shellQuote(s string) string { return "'" + strings.ReplaceAll(s, "'", `'\''`) + "'" }

// shellRc writes the folder ZDOTDIR points to while the shell starts.
func shellRc(tmp, key, hooks string) (string, error) {
	dir, err := os.MkdirTemp(tmp, shellRcPrefix+strconv.Itoa(os.Getpid())+"-") // 0700
	if err != nil {
		return "", err
	}
	back := "unset ZDOTDIR"
	if old, ok := os.LookupEnv("ZDOTDIR"); ok {
		back = "export ZDOTDIR=" + shellQuote(old)
	}
	text := strings.NewReplacer("@VARS@", strings.Join(shellSet(hooks == zleHooks), " "), "@ZDOTDIR@", back, "@KEY@", key, "@DIR@", shellQuote(dir)).Replace(hooks)
	if err := os.WriteFile(filepath.Join(dir, ".zshenv"), []byte(text), 0o600); err != nil {
		os.RemoveAll(dir)
		return "", err
	}
	return dir, nil
}

// shellStart starts zsh in dir. A command may be given to it at once (run): it
// waits for the rc files. emit must not call close.
func shellStart(zsh, dir, tmp string, emit func(shellEvent)) (*shell, error) {
	return shellOpen(zsh, dir, tmp, nil, emit)
}

// shellOpen starts either kind of shell; with zle the grid is known already.
func shellOpen(zsh, dir, tmp string, zle *zleState, emit func(shellEvent)) (*shell, error) {
	mark, err := termEndMark()
	if err != nil {
		return nil, err
	}
	key := mark[1:]
	hooks, args := shellHooks, []string{"+Z", "-il"} // +Z: no line editor, nothing redraws the line
	if zle != nil {
		hooks, args = zleHooks, []string{"-il"}
	}
	rcDir, err := shellRc(tmp, key, hooks)
	if err != nil {
		return nil, err
	}
	master, slave, err := ptyOpen()
	if err != nil {
		os.RemoveAll(rcDir)
		return nil, err
	}
	sh := &shell{
		master: master, key: key, mark: []byte(mark), tmp: tmp, rcDir: rcDir, emit: emit, cwd: dir,
		in: make(chan shellWrite, 64), wake: make(chan struct{}, 1), done: make(chan struct{}),
		since: time.Now(), zle: zle,
	}
	sh.room = sync.NewCond(&sh.mu)
	sh.sc = sh.scanner()
	sh.modes, err = ptyAttr(slave)
	if err == nil && zle != nil {
		sh.cols, sh.rows = shellGrid(zle.cols, zle.rows)
		err = zleModes(slave, sh.modes, sh.cols, sh.rows)
	}
	if err == nil {
		sh.cmd = exec.Command(zsh, args...)
		sh.cmd.Dir = dir
		sh.cmd.Env = shellEnv(rcDir, zle != nil)
		sh.cmd.Stdin, sh.cmd.Stdout, sh.cmd.Stderr = slave, slave, slave
		sh.cmd.SysProcAttr = &syscall.SysProcAttr{Setsid: true, Setctty: true, Ctty: 0}
		err = startGroup(sh.cmd)
	}
	slave.Close()
	if err != nil {
		master.Close()
		os.RemoveAll(rcDir)
		return nil, err
	}
	shellLive.Store(sh, true)
	eof := make(chan struct{})
	go sh.readLoop(eof)
	go sh.writeLoop()
	go sh.sendLoop()
	go sh.waitLoop(eof)
	if zle != nil {
		sh.mu.Lock()
		sh.zleWake()
		sh.mu.Unlock()
	} else {
		go sh.watch(0)
	}
	return sh, nil
}

func (sh *shell) scanner() *termScanner { return &termScanner{mark: sh.mark} }

// shellText tells whether s can go through the terminal's input as it is.
func shellText(s string) bool {
	return !strings.ContainsFunc(s, func(r rune) bool { return r < ' ' && r != '\t' || r == 0x7f })
}

// shellGrid is the size of a terminal the page asks for, or the usual one.
func shellGrid(cols, rows int) (int, int) {
	if cols < 1 || cols > 1000 {
		cols = 80
	}
	if rows < 1 || rows > 1000 {
		rows = 24
	}
	return cols, rows
}

// size follows the panel of the page. Only a running program is told at once:
// the hook that waits for a command must not be woken by a signal.
func (sh *shell) size(cols, rows int) {
	sh.mu.Lock()
	defer sh.mu.Unlock()
	sh.cols, sh.rows = shellGrid(cols, rows)
	if sh.state == shRunning || sh.zle != nil && sh.state != shDead { // the line editor draws its line anew
		_ = ptySize(sh.master, sh.cols, sh.rows)
	}
}

// run gives the shell a command; dir "" is the folder it is in. The answer is
// the reason it was not taken, or "". run numbers start from 1.
func (sh *shell) run(id int, line, dir string, cols, rows int) string {
	if !shellText(line) || !shellText(dir) {
		return "bad command"
	}
	sh.mu.Lock()
	defer sh.mu.Unlock()
	switch {
	case sh.closing || sh.state == shDead:
		return "no shell"
	case sh.runID != 0:
		return "busy"
	}
	sh.runID, sh.killed = id, false
	sh.cols, sh.rows = shellGrid(cols, rows)
	sh.next = &shellCmd{line, dir}
	if sh.state == shIdle {
		sh.arm()
	}
	return ""
}

// arm sends the waiting command; under mu.
func (sh *shell) arm() {
	sh.drain() // answers to the command before, which has not read them
	c := sh.next
	sh.next = nil
	sh.show(sh.sc.rest(), "bg")
	sh.state, sh.sc = shArmed, sh.scanner()
	sh.epoch++
	var b bytes.Buffer
	text := func(s string) {
		for len(s) > 0 {
			n := min(len(s), shellLineMax)
			for k := n; n < len(s) && k > n-utf8.UTFMax; k-- { // not inside a character
				if utf8.RuneStart(s[k]) {
					n = k
					break
				}
			}
			b.WriteString(sh.key + "+" + s[:n] + "\n")
			s = s[n:]
		}
	}
	if c.dir != "" && c.dir != sh.cwd {
		text(c.dir)
		b.WriteString(sh.key + "d\n")
	}
	text(c.line)
	// eval: an open quote is an error, not a wait for more; always: also after
	// Ctrl+C; the backslash: the user may have an alias of that name; the space keeps the line out of the history.
	b.WriteString(sh.key + ".\n { \\eval -- \"$__beacon_line\"; } always { __beacon_keep; }\n")
	if !sh.write(shellWrite{b: b.Bytes(), cmd: true, cols: sh.cols, rows: sh.rows}) { // not after drain; but a command nobody will run must not look like a running one
		go sh.kill()
	}
	go sh.watch(sh.epoch)
}

// drain throws away what is not written yet; under mu, as every write is.
func (sh *shell) drain() {
	for {
		select {
		case w := <-sh.in:
			if sh.zle != nil { // nobody is to wait for what was not typed
				switch string(w.b) {
				case zleCdKeys:
					sh.zle.sent, sh.zle.asks = false, max(sh.zle.asks-1, 0)
				case zleRehookKeys:
					sh.zle.asked = time.Time{}
				}
				if w.done != nil {
					close(w.done)
				}
			}
		default:
			return
		}
	}
}

// signal goes to the process group fg, as ptyFg gave it: 0 is "not known", and
// kill(-1) or kill(0) would reach far more than the terminal.
func (sh *shell) signal(fg int, sig syscall.Signal) {
	if fg > 1 {
		_ = syscall.Kill(-fg, sig)
	}
}

// write never waits; false: the queue is full.
func (sh *shell) write(w shellWrite) bool {
	select {
	case sh.in <- w:
		return true
	default:
		return false
	}
}

// input sends a line, or the end of input, to the program that is running.
// Its text may be a password: it is never logged.
func (sh *shell) input(id int, text string, eof bool) string {
	if len(text) > 1000 || !shellText(text) {
		return "bad input"
	}
	b := []byte(text + "\r")
	if eof {
		b = []byte{4}
	}
	sh.mu.Lock()
	defer sh.mu.Unlock()
	if sh.runID == 0 || sh.runID != id || sh.state == shDead || sh.closing {
		return "no run"
	}
	if !sh.write(shellWrite{b: b}) {
		return "input full"
	}
	sh.since = time.Now()
	return ""
}

// keys sends the running program bytes as they are: what the page's terminal
// answers to its questions. Never logged either.
func (sh *shell) keys(id int, s string) string {
	if s == "" || len(s) > 4096 {
		return "bad input"
	}
	sh.mu.Lock()
	defer sh.mu.Unlock()
	if sh.runID == 0 || sh.runID != id || sh.state != shRunning || sh.closing {
		return "no run"
	}
	if !sh.write(shellWrite{b: []byte(s)}) {
		return "input full"
	}
	return ""
}

// ack: the page has taken in n more units of the output (shellUnits).
func (sh *shell) ack(n int) {
	if n < 1 {
		return
	}
	sh.mu.Lock()
	sh.unread = max(0, sh.unread-n)
	sh.room.Broadcast()
	sh.mu.Unlock()
}

// stop is Ctrl+C for the command id: the key itself, then SIGKILL to the group
// in front, then the whole shell.
func (sh *shell) stop(id int) {
	sh.mu.Lock()
	defer sh.mu.Unlock()
	if sh.runID == 0 || sh.runID != id || sh.killed || sh.state == shDead {
		return
	}
	sh.killed, sh.cut = true, id
	sh.room.Broadcast() // the end mark is behind output nobody may be taking: see show
	if sh.state == shStarting {
		// The command has not begun: it is taken back, and the rc files are read on for
		// the next one. Files that hang are ended by shellReady.
		sh.next, sh.loud, sh.hidden = nil, false, false
		sh.tell(shellEvent{kind: "end", run: id, code: 130, cwd: sh.cwd, killed: true})
		sh.runID = 0
		return
	}
	if sh.state == shRunning { // armed: at the begin mark, the hook that reads the command does not hear it
		sh.interrupt()
	}
	go sh.stopHard(sh.epoch)
}

// interrupt presses Ctrl+C; under mu.
func (sh *shell) interrupt() {
	sh.drain()
	pid := sh.cmd.Process.Pid
	young := time.Since(sh.began) < 200*time.Millisecond || ptyFg(sh.master) == pid
	w := shellWrite{b: []byte{3}, done: make(chan struct{})}
	sh.write(w)
	epoch := sh.epoch
	go func() {
		// A key pressed while zsh is still forking the program reaches
		// only zsh, and the program starts all the same: once more.
		if !sh.pressed(w, func() bool { return sh.epoch == epoch }) || !young {
			return
		}
		time.Sleep(100 * time.Millisecond)
		sh.mu.Lock()
		defer sh.mu.Unlock()
		if fg := ptyFg(sh.master); sh.epoch == epoch && fg > 0 && fg != pid {
			sh.write(shellWrite{b: []byte{3}})
		}
	}()
}

// pressed waits until Ctrl+C (w) has gone to the terminal. When it has not in
// 200 ms the program does not read and its input is full: the group in front gets
// the signal itself, if the command is still the same (same is asked under mu).
func (sh *shell) pressed(w shellWrite, same func() bool) bool {
	select {
	case <-w.done:
		return true
	case <-sh.done:
	case <-time.After(200 * time.Millisecond):
		sh.mu.Lock()
		defer sh.mu.Unlock()
		if same() {
			sh.signal(ptyFg(sh.master), syscall.SIGINT)
		}
	}
	return false
}

func (sh *shell) stopHard(epoch int) {
	t0 := time.Now()
	nudged := false
	for wait := 1500 * time.Millisecond; ; wait = 200 * time.Millisecond {
		select {
		case <-sh.done:
			return
		case <-time.After(wait):
		}
		sh.mu.Lock()
		if sh.epoch != epoch {
			sh.mu.Unlock()
			return
		}
		if time.Since(t0) >= 4*time.Second {
			sh.mu.Unlock()
			sh.kill()
			return
		}
		if fg := ptyFg(sh.master); fg > 1 && fg != sh.cmd.Process.Pid {
			sh.signal(fg, syscall.SIGKILL)
		} else if !nudged { // Ctrl+C may have cut the hooks short: an empty line makes the shell run them again
			nudged = true
			sh.write(shellWrite{b: []byte("\n")})
		}
		sh.mu.Unlock()
	}
}

// close ends the shell, the command in front and the background (hup in
// shellHooks; nohup and disown are left alone) and waits for the shell. Nothing more is told, except an event sendLoop has taken
// already: that one may still reach the owner after close has returned.
func (sh *shell) close() {
	sh.mu.Lock()
	sh.mute = true
	sh.q, sh.qBytes = nil, 0
	sh.room.Broadcast()
	sh.mu.Unlock()
	sh.kill()
	<-sh.done
}

func (sh *shell) kill() {
	sh.mu.Lock()
	if sh.closing || sh.state == shDead {
		sh.mu.Unlock()
		return
	}
	sh.closing = true
	sh.room.Broadcast()
	if fg := ptyFg(sh.master); fg != sh.cmd.Process.Pid {
		sh.signal(fg, syscall.SIGKILL)
	}
	sh.mu.Unlock()
	_ = sh.cmd.Process.Signal(syscall.SIGHUP)
	late := 300 * time.Millisecond
	if sh.zle != nil {
		late = zleLate
	}
	go func() {
		select {
		case <-sh.done:
		case <-time.After(late):
			lateKill(sh.cmd)
		}
	}()
}

// watch follows one command (or the start) every shellTick.
func (sh *shell) watch(epoch int) {
	tick := time.NewTicker(shellTick)
	defer tick.Stop()
	for {
		select {
		case <-sh.done:
			return
		case <-tick.C:
		}
		sh.mu.Lock()
		if sh.epoch != epoch || sh.state == shDead {
			sh.mu.Unlock()
			return
		}
		late := false
		if sh.state == shStarting {
			if !sh.loud && sh.runID != 0 && time.Since(sh.since) > shellQuiet {
				sh.loud = true
				sh.show(sh.early, "out")
				sh.early = nil
			}
			if late = time.Since(sh.since) > shellReady; late && !sh.closing {
				sh.why = "timeout"
			}
		}
		sh.look()
		fg := ptyFg(sh.master)
		if fg == sh.cmd.Process.Pid {
			fg = 0
		}
		sh.track(fg)
		sh.mu.Unlock()
		if late {
			sh.kill()
			return
		}
	}
}

// track keeps the guard informed about the group in front, so that a command
// does not outlive a server that crashed; under mu.
func (sh *shell) track(fg int) {
	if fg == sh.front {
		return
	}
	if sh.front != 0 {
		guardSend("-" + strconv.Itoa(sh.front))
	}
	if fg != 0 {
		guardSend("+" + strconv.Itoa(fg))
	}
	sh.front = fg
}

// look reports hidden input: whole lines and no echo. No echo without whole
// lines is a menu or an editor, not a password. Under mu.
func (sh *shell) look() {
	if sh.state != shRunning && !(sh.state == shStarting && sh.loud) {
		return
	}
	if t, err := ptyAttr(sh.master); err == nil {
		sh.lookAt(t)
	}
}

// lookAt is look for modes that have been read already.
func (sh *shell) lookAt(t *syscall.Termios) {
	if sh.state != shRunning && !(sh.state == shStarting && sh.loud) {
		return
	}
	if on := t.Lflag&syscall.ICANON != 0 && t.Lflag&syscall.ECHO == 0; on != sh.hidden {
		sh.hidden = on
		sh.tell(shellEvent{kind: "hide", run: sh.runID, on: on})
	}
}

// show queues output; under mu. After Ctrl+C what does not fit is dropped: the
// program must not wait for the page to take it, or its end would never be seen.
func (sh *shell) show(b []byte, kind string) {
	if sh.cutting() && sh.qBytes > shellBuffer || sh.closing && sh.qBytes > 2*shellBuffer { // closing: read to the end without waiting, see readLoop
		return
	}
	if kind == "out" && sh.zle == nil { // the terminal echoes Ctrl+C and Ctrl+D as they are
		b = shellNoKeysEcho(b)
	}
	if len(b) == 0 {
		return
	}
	if !utf8.Valid(b) {
		b = bytes.ToValidUTF8(b, []byte("�"))
	}
	run := 0
	if kind == "out" {
		run = sh.runID
	}
	if n := len(sh.q); n > 0 && sh.q[n-1].kind == kind && sh.q[n-1].run == run && len(sh.q[n-1].b)+len(b) <= shellPiece {
		if !sh.mute {
			sh.q[n-1].b = append(sh.q[n-1].b, b...)
			sh.qBytes += len(b)
		}
		return
	}
	sh.tell(shellEvent{kind: kind, run: run, b: append([]byte(nil), b...)}) // a copy: b is the buffer of readLoop
}

// shellNoKeysEcho takes out "^D" with its two steps back, Ctrl+C and Ctrl+D.
func shellNoKeysEcho(b []byte) []byte {
	if bytes.IndexByte(b, 3) < 0 && bytes.IndexByte(b, 4) < 0 {
		return b
	}
	out := make([]byte, 0, len(b))
	for i := 0; i < len(b); i++ {
		switch {
		case b[i] == 4 && bytes.HasPrefix(b[i+1:], []byte("\b\b")):
			i += 2
		case b[i] != 3 && b[i] != 4:
			out = append(out, b[i])
		}
	}
	return out
}

// tell queues an event; under mu.
func (sh *shell) tell(e shellEvent) {
	if sh.mute {
		return
	}
	sh.q = append(sh.q, e)
	sh.qBytes += len(e.b)
	select {
	case sh.wake <- struct{}{}:
	default:
	}
}

// pass waits until the page has taken in enough of what it was sent. The queue
// fills up meanwhile, then the program itself waits. False: e is not to be sent,
// its command was stopped and the page is far behind. A terminal throws such
// output away too, otherwise "yes" would run on over the screen after Ctrl+C.
// Once the shell is over nothing is waited for: what is left is no more than
// the queue holds, and the end has to be told.
func (sh *shell) pass(e shellEvent) bool {
	if e.kind != "out" && e.kind != "bg" {
		return true
	}
	sh.mu.Lock()
	defer sh.mu.Unlock()
	for {
		if e.kind == "out" && e.run == sh.cut && sh.unread > shellBehind && sh.cutting() {
			return false
		}
		if sh.unread < shellUnread || sh.mute || sh.closing || sh.state == shDead { // a shell that is over is not held up: its end is behind this
			break
		}
		sh.room.Wait()
	}
	sh.unread += shellUnits(e.s)
	return true
}

// sendLoop hands the queue to the owner: the first piece at once, more output
// not sooner than shellFrame later.
func (sh *shell) sendLoop() {
	for {
		sh.mu.Lock()
		q, dead := sh.q, sh.state == shDead
		sh.q, sh.qBytes = nil, 0
		sh.room.Broadcast()
		sh.mu.Unlock()
		for _, e := range q {
			e.s, e.b = string(e.b), nil
			if sh.pass(e) {
				sh.emit(e)
			}
		}
		if len(q) > 0 {
			time.Sleep(shellFrame)
			continue
		}
		if dead {
			return
		}
		<-sh.wake
	}
}

// probe looks, while the terminal is not being read (*on, under mu), whether the
// shell has died by itself. On a Mac the exit of the leader of a terminal waits
// until its output is read: without this neither would ever move again.
func (sh *shell) probe(on *bool) {
	time.AfterFunc(shellTick, func() {
		sh.mu.Lock()
		defer sh.mu.Unlock()
		if !*on {
			return
		}
		if _, err := syscall.Getpgid(sh.cmd.Process.Pid); err == syscall.ESRCH { // exiting or gone
			go sh.kill()
			return
		}
		sh.probe(on)
	})
}

func (sh *shell) writeLoop() {
	for {
		select {
		case <-sh.done:
			return
		case w := <-sh.in:
			if w.cmd {
				_ = ptySetTermios(sh.master, sh.modes)
				_ = ptySize(sh.master, w.cols, w.rows)
			}
			if w.drop {
				_ = ptyDropInput(sh.master)
			}
			_, _ = sh.master.Write(w.b) // an error: the terminal is closed, waitLoop tells
			if w.done != nil {
				close(w.done)
			}
		}
	}
}

func (sh *shell) readLoop(eof chan struct{}) {
	defer close(eof)
	buf := make([]byte, shellPiece)
	for {
		n, err := sh.master.Read(buf)
		sh.mu.Lock()
		sh.reads++
		if n > 0 {
			sh.feed(buf[:n])
			sh.look()
			if sh.zle != nil {
				sh.zleWake()
			}
		}
		if full := func() bool { return sh.qBytes > shellBuffer && !sh.closing && !sh.cutting() }; full() {
			on := true
			if sh.zle != nil {
				sh.zle.unread = true
			}
			sh.probe(&on)
			for full() {
				sh.room.Wait()
			}
			on = false
			if sh.zle != nil {
				sh.zle.unread = false
				sh.zleWake()
			}
		}
		sh.mu.Unlock()
		if err != nil {
			return
		}
	}
}

// feed sorts what came from the terminal by state; under mu.
func (sh *shell) feed(b []byte) {
	for more := true; more; {
		out := sh.sc.feed(b)
		switch {
		case sh.zle != nil:
			sh.show(out, "out")
		case sh.state == shIdle:
			sh.show(out, "bg")
		case sh.state == shRunning || sh.state == shStarting && sh.loud: // loud: there is a command, see stop
			sh.show(out, "out")
		case sh.state == shStarting:
			sh.early = append(sh.early, out[:min(len(out), shellRcKeep-len(sh.early))]...)
		} // armed: the echo of the protocol and the prompt
		if sh.zle != nil {
			b, more = sh.zleMarked()
		} else {
			b, more = sh.marked()
		}
	}
}

// takeMark takes a whole mark out of the scanner, if it holds one: "B", a command
// begins, or what the hook has printed (the exit code) and the folder. rest is
// what follows it. Under mu.
func (sh *shell) takeMark() (what, folder string, rest []byte, ok bool) {
	held := sh.sc.held
	if len(held) <= len(sh.mark) {
		return "", "", nil, false
	}
	if held[len(sh.mark)] == 'B' {
		sh.sc = sh.scanner()
		return "B", "", held[len(sh.mark)+1:], true
	}
	p := bytes.SplitN(held, sh.mark, 4) // "", what, folder, the rest
	if len(p) < 4 {
		return "", "", nil, false
	}
	sh.sc = sh.scanner()
	return string(p[1]), string(p[2]), p[3], true
}

// marked acts on a whole mark the scanner holds and gives back what follows it.
func (sh *shell) marked() ([]byte, bool) {
	what, folder, rest, ok := sh.takeMark()
	if !ok {
		return nil, false
	}
	if what == "B" {
		if sh.state == shArmed {
			sh.state, sh.began = shRunning, time.Now()
			_ = ptySize(sh.master, sh.cols, sh.rows) // it may have changed since arm
			if sh.killed {
				sh.interrupt()
			}
		}
		return rest, true
	}
	code, _ := strconv.Atoi(what)
	sh.cwd = folder
	starting := sh.state == shStarting
	sh.epoch++
	sh.state, sh.hidden = shIdle, false
	sh.track(0)
	if starting {
		sh.early = nil
		os.RemoveAll(sh.rcDir)
		if sh.next != nil {
			sh.arm()
		}
	} else if sh.runID != 0 {
		sh.tell(shellEvent{kind: "end", run: sh.runID, code: code, cwd: sh.cwd, killed: sh.killed})
		sh.runID = 0
	}
	return rest, true
}

// waitLoop reaps the shell and tells its end.
func (sh *shell) waitLoop(eof chan struct{}) {
	_ = sh.cmd.Wait()
	endGroup(sh.cmd)
	// What it printed last is still in the terminal; a program in the
	// background may hold it open for ever.
	last := -1
	for t0 := time.Now(); time.Since(t0) < 2*time.Second; {
		select {
		case <-eof:
		case <-time.After(200 * time.Millisecond):
			sh.mu.Lock()
			still := sh.mute || sh.reads == last && sh.qBytes <= shellBuffer
			last = sh.reads
			sh.mu.Unlock()
			if !still {
				continue
			}
		}
		break
	}
	sh.master.Close()
	os.RemoveAll(sh.rcDir)
	shellLive.Delete(sh)

	sh.mu.Lock()
	code := sh.cmd.ProcessState.ExitCode()
	if ws, ok := sh.cmd.ProcessState.Sys().(syscall.WaitStatus); ok && ws.Signaled() {
		code = 128 + int(ws.Signal())
	}
	if sh.state == shStarting { // the only trace of why it did not start
		sh.show(sh.early, "out")
	}
	if sh.state != shArmed {
		kind := "out"
		if sh.runID == 0 && sh.zle == nil {
			kind = "bg"
		}
		sh.show(sh.sc.rest(), kind)
	}
	sh.track(0)
	e := shellEvent{kind: "gone", code: code, cwd: sh.cwd, why: sh.why, gone: true}
	if sh.zle != nil {
		e.why, sh.zle.code = sh.zleWhy(), code
	} else if sh.runID != 0 {
		e.kind, e.run, e.killed = "end", sh.runID, sh.killed
	}
	sh.epoch++
	sh.state, sh.runID = shDead, 0
	sh.room.Broadcast()
	sh.tell(e)
	select { // also when muted: sendLoop has to end
	case sh.wake <- struct{}{}:
	default:
	}
	sh.mu.Unlock()
	close(sh.done)
}

// shellUnits is the length of s as the page counts it, in UTF-16 units.
func shellUnits(s string) int {
	n := 0
	for _, r := range s {
		n++
		if r > 0xffff {
			n++
		}
	}
	return n
}
