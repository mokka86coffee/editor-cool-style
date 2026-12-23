//go:build darwin || linux

package main

import (
	"bytes"
	"os"
	"path/filepath"
	"strconv"
	"strings"
	"syscall"
	"time"
)

// The live shell with the line editor of zsh on: what a zsh user gets. The page
// sends keys and zsh draws the prompt, the line, its hints and its history;
// the server only learns from the marks where a command begins and ends. The
// process, the queue and the terminal are those of termshell.go. The events:
//
//	out    s         everything the terminal prints, the prompt included
//	prompt cwd       a prompt comes next and no command has run: the start, an empty line, Ctrl+C
//	begin            a command begins
//	end    code, cwd it is over, a prompt comes next; hide and fg are off again, with prompt too
//	cwd    cwd, on   the folder was changed by cd; on is false when it could not be
//	hide   on        the running program asks for hidden input
//	fg     on        a program is in front, one run by a widget included (fzf)
//	                 prompt and end also carry vi: the keys of the line are those of vi
//	gone   code, why the shell is over. why: "" its own exit, "signal", "killed" (by three
//	                 Ctrl+C), "timeout" (the rc files), "start" (over before the first prompt)
//
// Keys go to the terminal whatever the state is, so a wrong guess of the state
// never loses input.

const (
	zleLate   = 1500 * time.Millisecond // from SIGHUP to SIGKILL: zsh saves the history
	zlePaste  = 256 << 10               // keys in one message
	zleTriple = 2 * time.Second         // three Ctrl+C in this time end the program
	zleMercy  = 300 * time.Millisecond  // after the third
	zleCut    = time.Second             // after Ctrl+C output the page is behind with is dropped for this long
	zleTyped  = 100 * time.Millisecond  // keys on their way: the hidden widgets wait
	zleEnter  = 2 * time.Second         // the same after an Enter zsh has not answered: it may run a program yet
	zleAnswer = time.Second             // a hidden widget answers sooner, if it is there
)

// zleState is what a shell with a line editor has besides; under shell.mu.
type zleState struct {
	cols, rows int // the grid at the start

	seq    int  // commands so far: the number of the next run
	begun  bool // the first prompt has come
	bare   bool // no hooks and no way to bring them back: begin and end are guessed
	fg     bool // told in fg
	unread bool // readLoop waits: marks may be in the terminal unread
	typed  time.Time
	enter  time.Time // Enter was typed and no prompt has come since; zero: it has
	ctrlX  bool      // the last key sent: the first half of the keys of a hidden widget
	half   byte      // the key zsh waits for the second half after (zleHalf); 0: it does not
	vi     bool      // the keys of the line at the last prompt, as told in vi
	asked  time.Time // when __beacon_rehook was run for this command; zero: it was not
	inner  bool      // and its answer was that the command itself reads with the editor (vared)
	folder string    // to go to; "": nowhere
	sent   bool      // __beacon_cd was run and has not answered
	sentAt time.Time
	asks   int    // how many times it was run and has not answered: one slow to answer is run again
	going  string // the folder it was run for
	stops  []time.Time
	cutAt  time.Time
	why    string
	code   int // of the shell itself, once it is dead

	tail  bool // zleLook is to come
	stir  bool // something was typed or printed since the last zleLook
	seen  int  // sh.reads at the last zleLook
	still int  // how many looks in a row, shellTick apart: the editor reads and nothing is printed
	away  int  // the editor does not read
	front int  // a program is in front
}

// zleHooks is the .zshenv of a shell with its line editor on.
// Like shellHooks it gives ZDOTDIR back and reads the user's own .zshenv; the
// rest is up to zsh and the user's rc files: the prompt, the history, Tab.
//
// The marks: __beacon_end, the first precmd hook, prints <mark>code<mark>folder<mark>
// before each prompt; __beacon_begin, the last preexec hook, prints <mark>B.
// After the code come the letters of __beacon_look: v, the keys of the line are
// those of vi; p, a line typed ahead is waiting and will run next.
// __beacon_end also puts the hooks, the settings and the keys back in place, so
// a command that has touched them ("source ~/.zshrc") spoils nothing for longer
// than itself. The two hidden widgets are run by the server (zleCdKeys,
// zleRehookKeys): one goes to the folder named in $__beacon_dir/cd and keeps the
// line begun, the other answers for a precmd hook that is gone (zle -I: from the start of a line, as the hook would)
// or, when it is the command that reads with the editor (vared, select), prints V: it goes on.
// The folder is read once: the file is emptied, and __beacon_cd run once more finds nothing there (N).
//
// __beacon_look runs before every prompt, so it starts no process: the answer of
// bindkey goes through a file. Only into a folder that is still our own (see
// zleDir); without it a process is started after all.
//
// __beacon_cd itself has no emulate: reset-prompt expands the prompt with the
// options it is called with, and prompt_subst is the user's.
const zleHooks = `__beacon_mark() { print -rn -- $'\036'"${__beacon_key}$1"$'\036'"${__beacon_key}$PWD"$'\036'"$__beacon_key" >|$TTY }
__beacon_begin() { print -rn -- $'\036'"${__beacon_key}B" >|$TTY }
__beacon_hooks() {
  emulate -L zsh
  typeset -ga precmd_functions preexec_functions
  [[ $precmd_functions[1] == __beacon_end && $precmd_functions[(I)__beacon_init] == 0 ]] ||
    precmd_functions=(__beacon_end "${(@)precmd_functions:#__beacon_(init|end)}")
  [[ $preexec_functions[-1] == __beacon_begin ]] ||
    preexec_functions=("${(@)preexec_functions:#__beacon_begin}" __beacon_begin)
  local m
  zle -N __beacon_cd; zle -N __beacon_rehook
  for m in emacs viins vicmd; do
    bindkey -M $m '^X^_' __beacon_cd
    bindkey -M $m '^X^^' __beacon_rehook
  done 2>/dev/null
}
__beacon_look() {
  emulate -L zsh
  local -a reply
  local keys f=$__beacon_dir/keys
  [[ -O $__beacon_dir && ! -L $__beacon_dir ]] && bindkey -lL main >|$f && IFS= read -r keys <$f
  [[ -n $keys ]] || keys=$(bindkey -lL main)
  [[ $keys == *' '(viins|vicmd)' main' ]] && __beacon_flags+=v
  zmodload zsh/zselect && zselect -t 0 -r 0 <$TTY && __beacon_flags+=p
} 2>/dev/null
__beacon_end() {
  local __beacon_code=$? __beacon_flags=
  __beacon_hooks
  setopt hup; unsetopt check_jobs
  __beacon_look
  __beacon_mark $__beacon_code$__beacon_flags
  return $__beacon_code
}
__beacon_rehook() {
  if [[ $CONTEXT == vared || $CONTEXT == select ]]; then __beacon_mark V; else zle -I; __beacon_end; fi
  return 0
}
__beacon_go() {
  emulate -L zsh
  local d r=N
  IFS= read -r d <$__beacon_dir/cd && r=X && : >|$__beacon_dir/cd && builtin cd -q -- "$d" && r=C
  __beacon_mark $r
} 2>/dev/null
__beacon_cd() { __beacon_go; zle reset-prompt }
__beacon_init() {
  local __beacon_code=$?
  export @VARS@
  unfunction __beacon_init
  return $__beacon_code
}
@ZDOTDIR@
[[ -r ${ZDOTDIR:-$HOME}/.zshenv ]] && . "${ZDOTDIR:-$HOME}/.zshenv"
typeset -g +x __beacon_key=@KEY@ __beacon_dir=@DIR@
precmd_functions=(__beacon_init __beacon_end)
zmodload zsh/sched 2>/dev/null && sched +0 '(( $+functions[__beacon_init] )) && { __beacon_init; __beacon_end }'
`

// What the server types to run the hidden widgets, only when the line editor is
// reading. Control characters alone: a zsh without the widgets (after "exec
// zsh") only beeps.
const (
	zleCdKeys     = "\x18\x1f"
	zleRehookKeys = "\x18\x1e"
)

// zleReads tells by the modes of the terminal whether the line editor is
// reading a key. INLCR with ICRNL is its own habit (it swaps the two ends of
// line): "read -k" and programs with an editor of their own leave it alone.
func zleReads(t *syscall.Termios) bool {
	return t.Lflag&(syscall.ICANON|syscall.ECHO) == 0 && t.Iflag&syscall.INLCR != 0
}

// zleOn tells whether the live shell is to have its line editor. It has one
// unless BEACON_TERM=shell asks for the shell of step 1, whose line is the
// page's own. Whether there is a live shell at all is up to shellOn.
func zleOn() bool { return os.Getenv("BEACON_TERM") != "shell" }

func zleStart(zsh, dir, tmp string, cols, rows int, emit func(shellEvent)) (*shell, error) {
	return shellOpen(zsh, dir, tmp, &zleState{cols: cols, rows: rows}, emit)
}

// zleModes: ^C is echoed as "^C", for here it is the terminal that shows it, and
// Backspace in a plain "read" takes a whole Cyrillic letter.
func zleModes(slave *os.File, t *syscall.Termios, cols, rows int) error {
	t.Lflag |= syscall.ECHOCTL
	t.Iflag |= syscall.IUTF8
	if err := ptySetTermios(slave, t); err != nil {
		return err
	}
	return ptySize(slave, cols, rows)
}

// cutting: after Ctrl+C output that does not fit is dropped. With the line
// editor a program may live on after it, so not for ever. Under mu.
func (sh *shell) cutting() bool {
	return sh.killed && (sh.zle == nil || time.Since(sh.zle.cutAt) < zleCut)
}

// zleWhy is the reason for gone; under mu, once the process is reaped.
func (sh *shell) zleWhy() string {
	ws, ok := sh.cmd.ProcessState.Sys().(syscall.WaitStatus)
	switch {
	case sh.why != "":
		return sh.why
	case sh.zle.why != "":
		return sh.zle.why
	case ok && ws.Signaled():
		return "signal"
	case !sh.zle.begun:
		return "start"
	}
	return ""
}

// zleMarked is marked for the marks of zleHooks; under mu.
func (sh *shell) zleMarked() ([]byte, bool) {
	held, z := sh.sc.held, sh.zle
	if len(held) <= len(sh.mark) {
		return nil, false
	}
	if held[len(sh.mark)] == 'B' {
		sh.sc, z.bare = sh.scanner(), false
		sh.zleBegin()
		return held[len(sh.mark)+1:], true
	}
	p := bytes.SplitN(held, sh.mark, 4) // "", code, folder, the rest
	if len(p) < 4 {
		return nil, false
	}
	sh.sc, sh.cwd = sh.scanner(), string(p[2])
	switch what := string(p[1]); what {
	case "C", "X", "N":
		z.asks = max(z.asks-1, 0)
		if what == "N" && (!z.sent || z.asks > 0) { // the one before has taken the folder, or the one after will
			break
		}
		if z.sent = false; z.folder == z.going { // otherwise another one was asked for meanwhile
			z.folder = ""
		}
		sh.tell(shellEvent{kind: "cwd", cwd: sh.cwd, on: what == "C"})
	case "V":
		z.inner = true
	default:
		num := strings.TrimRight(what, "vp")
		code, _ := strconv.Atoi(num)
		z.bare = false
		z.vi = strings.Contains(what[len(num):], "v")
		sh.zleEnd(code)
		if strings.HasSuffix(what, "p") {
			z.enter = time.Now()
		}
	}
	return p[3], true
}

func (sh *shell) zleBegin() {
	if sh.runID != 0 {
		return
	}
	sh.zle.seq++
	sh.state, sh.runID, sh.killed = shRunning, sh.zle.seq, false
	sh.zle.asked, sh.zle.inner, sh.zle.sent, sh.zle.asks = time.Time{}, false, false, 0
	sh.tell(shellEvent{kind: "begin", run: sh.runID})
}

func (sh *shell) zleEnd(code int) {
	vi := sh.zle.vi
	e := shellEvent{kind: "prompt", cwd: sh.cwd, vi: vi}
	if sh.runID != 0 {
		e = shellEvent{kind: "end", run: sh.runID, code: code, cwd: sh.cwd, vi: vi}
	}
	sh.state, sh.runID, sh.hidden = shIdle, 0, false
	sh.zle.begun, sh.zle.fg, sh.zle.asked, sh.zle.stops = true, false, time.Time{}, nil
	sh.zle.inner, sh.zle.enter = false, time.Time{}
	sh.track(0)
	sh.tell(e)
}

// over: the shell has ended or is being ended.
func (sh *shell) over() bool {
	sh.mu.Lock()
	defer sh.mu.Unlock()
	return sh.closing || sh.state == shDead
}

// zleLast is the gone event of a shell that is over, for an owner who will not
// wait for its own (termOpen waits a little). One still ending is given a kill.
func (sh *shell) zleLast() shellEvent {
	sh.mu.Lock()
	defer sh.mu.Unlock()
	e := shellEvent{kind: "gone", code: sh.zle.code, cwd: sh.cwd, gone: true}
	if sh.state == shDead {
		e.why = sh.zleWhy()
		return e
	}
	if e.why = sh.why; e.why == "" {
		e.why = sh.zle.why
	}
	if e.why == "" {
		e.why = "signal"
	}
	e.code = 128 + int(syscall.SIGKILL)
	return e
}

// zleSettle gives a shell that is ending by itself a moment to do it, so that
// zleLast knows its code. One that is killed for a reason is not waited for.
func (sh *shell) zleSettle() {
	sh.mu.Lock()
	wait := sh.closing && sh.state != shDead && sh.why == "" && sh.zle.why == ""
	sh.mu.Unlock()
	if wait {
		select {
		case <-sh.done:
		case <-time.After(zleAnswer):
		}
	}
}

// zleReading: the line editor of the shell itself waits for a key; under mu.
func (sh *shell) zleReading() bool {
	if ptyFg(sh.master) != sh.cmd.Process.Pid {
		return false
	}
	t, err := ptyAttr(sh.master)
	return err == nil && zleReads(t)
}

// zleWake: something was typed or printed, so the terminal is looked at shellTick
// later. No clock runs at rest: at the prompt and while a command is silent nobody
// looks. What a program changes without a word meanwhile (the echo, the group in
// front) is seen with the next key or output. Under mu.
func (sh *shell) zleWake() {
	sh.zle.stir = true
	sh.zleTail()
}

func (sh *shell) zleTail() {
	if !sh.zle.tail {
		sh.zle.tail = true
		time.AfterFunc(shellTick, sh.zleLook)
	}
}

// zleLook looks at the terminal once, and has itself called again while there is
// something to wait for (zleWaits). After zleWake it looks twice: the second time
// a whole shellTick later at least.
func (sh *shell) zleLook() {
	sh.mu.Lock()
	defer sh.mu.Unlock()
	z := sh.zle
	z.tail = false
	if sh.state == shDead || sh.closing {
		return
	}
	if sh.state == shStarting && time.Since(sh.since) > shellReady {
		sh.why = "timeout"
		go sh.kill()
		return
	}
	stir := z.stir
	z.stir = false
	t, err := ptyAttr(sh.master)
	if err == nil {
		sh.lookAt(t)
	}
	fg := ptyFg(sh.master)
	reading := fg == sh.cmd.Process.Pid && err == nil && zleReads(t)
	if fg == sh.cmd.Process.Pid {
		fg = 0
	}
	sh.track(fg)
	// A prompt runs programs too (starship): only one that stays is told.
	if z.front++; fg == 0 {
		z.front = 0
	}
	if on := z.front > 0; on != z.fg && (!on || z.front > 1) {
		z.fg = on
		sh.tell(shellEvent{kind: "fg", on: on})
	}
	if z.still++; !reading || z.unread || z.seen != sh.reads {
		z.still = 0
	}
	if z.away++; reading {
		z.away = 0
	}
	z.seen = sh.reads
	if z.inner && (z.away > 0 || z.typed.After(z.asked)) { // vared may be over by now
		z.inner, z.asked = false, time.Time{}
	}
	switch {
	case sh.state != shIdle && z.still > 1: // no mark, and the editor reads: the hooks are gone
		if z.asked.IsZero() {
			if z.half == 0 && time.Since(z.typed) > zleTyped && sh.write(shellWrite{b: []byte(zleRehookKeys)}) {
				z.asked = time.Now()
			}
		} else if !z.inner && time.Since(z.asked) > zleAnswer {
			z.bare = true
			sh.zleEnd(0)
		}
	case sh.state == shIdle && z.bare && z.away > 1:
		sh.zleBegin()
	}
	sh.zleGo(reading)
	if stir || sh.zleWaits(fg != 0, reading) {
		sh.zleTail()
	}
}

// zleWaits tells whether the terminal is to be looked at again though nothing may
// be typed or printed; under mu. Each of these comes to an end by itself, except a
// folder to go to while a widget of the user's is in front.
func (sh *shell) zleWaits(fg, reading bool) bool {
	z := sh.zle
	switch {
	case sh.state == shStarting, time.Since(z.typed) < zleEnter:
		return true
	case fg && !z.fg: // to be told, if it stays
		return true
	case !z.asked.IsZero() && !z.inner && time.Since(z.asked) <= zleAnswer:
		return true
	case sh.state != shIdle: // the hooks may be gone; with a half of a pair typed the next key is waited for
		return reading && !z.unread && !z.inner && (z.half == 0 || !z.asked.IsZero())
	case z.bare && !reading: // a command may have begun
		return true
	}
	return z.folder != "" && !z.sent && z.half == 0
}

// cd takes the shell to dir and keeps the line begun: at once, or when the
// editor reads again. What is typed to a program is never mixed with it, and
// the second half of a pair of keys (Ctrl+X Ctrl+E) is waited for.
func (sh *shell) cd(dir string) {
	if !shellText(dir) {
		return
	}
	sh.mu.Lock()
	defer sh.mu.Unlock()
	z := sh.zle
	z.folder = dir
	if time.Since(z.sentAt) > zleAnswer { // one at a time: they share the file; but its keys may have been lost (a menu took them)
		z.sent = false
	}
	sh.zleGo(sh.zleReading())
	sh.zleWake()
}

// zleGo runs __beacon_cd if there is a folder to go to and it can be done; reading
// is what zleReading tells. Under mu.
func (sh *shell) zleGo(reading bool) {
	z := sh.zle
	if z.folder == "" || z.sent || sh.state != shIdle || sh.closing || z.half != 0 || time.Since(z.typed) < zleTyped || !reading {
		return
	}
	if !z.enter.IsZero() && time.Since(z.enter) < zleEnter { // zsh may be slow to take it up, and the keys would get to the program
		return
	}
	if z.bare || z.folder == sh.cwd { // bare: there is no widget to run
		if z.bare {
			sh.tell(shellEvent{kind: "cwd", cwd: sh.cwd})
		}
		z.folder = ""
		return
	}
	if !zleDir(sh.rcDir) || os.WriteFile(filepath.Join(sh.rcDir, "cd"), []byte(z.folder+"\n"), 0o600) != nil {
		z.folder = ""
		sh.tell(shellEvent{kind: "cwd", cwd: sh.cwd})
		return
	}
	if z.sent, z.going, z.sentAt = sh.write(shellWrite{b: []byte(zleCdKeys)}), z.folder, time.Now(); z.sent {
		z.asks++
	}
}

// zleDir makes the folder of the shell again if the system has cleaned it away.
// The temporary folder may be common to all users: what stands there under this
// name has to be a folder of our own that nobody else can write to.
func zleDir(dir string) bool {
	_ = os.Mkdir(dir, 0o700)
	fi, err := os.Lstat(dir)
	if err != nil || !fi.IsDir() || fi.Mode().Perm()&0o077 != 0 {
		return false
	}
	st, ok := fi.Sys().(*syscall.Stat_t)
	return ok && int(st.Uid) == os.Getuid()
}

// zleOwn takes the keys of the hidden widgets out of what the page sends (a
// pasted text may hold them), also when they come in two messages; under mu.
// A first half that has been sent stays one until another key follows it.
func (z *zleState) zleOwn(s string) string {
	out := make([]byte, 0, len(s))
	first := func() bool {
		if n := len(out); n > 0 {
			return out[n-1] == zleCdKeys[0]
		}
		return z.ctrlX
	}
	for i := 0; i < len(s); i++ {
		if b := s[i]; b != zleCdKeys[1] && b != zleRehookKeys[1] || !first() {
			out = append(out, b)
		} else if n := len(out); n > 0 {
			out = out[:n-1]
		}
	}
	z.ctrlX = first()
	return string(out)
}

// zleHalf tells after which key zsh is waiting for another one once s is typed:
// Ctrl+X begins a pair, Ctrl+V (with the keys of vi Ctrl+Q too) takes the next key
// as it is. The keys of a hidden widget would be that other one.
func (z *zleState) zleHalf(s string) {
	for i := 0; i < len(s); i++ {
		switch b := s[i]; {
		case z.half != 0:
			z.half = 0
		case b == '\x18' || b == '\x16' || b == '\x11' && z.vi:
			z.half = b
		}
	}
}

// zleKeys types s, whatever is in front. It may be a password: it is never logged.
func (sh *shell) zleKeys(s string) string {
	if s == "" || len(s) > zlePaste {
		return "bad input"
	}
	sh.mu.Lock()
	defer sh.mu.Unlock()
	if sh.closing || sh.state == shDead {
		return "no shell"
	}
	now := time.Now()
	sh.since, sh.zle.typed = now, now
	if s = sh.zle.zleOwn(s); s == "" {
		return ""
	}
	sh.zleWake()
	t, err := ptyAttr(sh.master)
	if err == nil {
		sh.lookAt(t) // the echo may have gone off without a word
	}
	if err == nil && t.Lflag&syscall.ICANON == 0 && !zleReads(t) {
		sh.zle.half = 0 // it is for a program that takes keys as they are (nano), not for zsh
	} else {
		sh.zle.zleHalf(s)
	}
	if strings.ContainsAny(s, "\r\n\x0f") { // Ctrl+O runs the line too
		sh.zle.enter = now
	}
	if strings.Trim(s, "\x03") == "" {
		sh.zleStop(s, now)
		return ""
	}
	if !sh.write(shellWrite{b: []byte(s)}) {
		return "input full"
	}
	return ""
}

// zleStop is Ctrl+C: a key like any other for a program that takes keys as they
// are; otherwise it gets ahead of what is not typed yet and of output the page
// has not taken, and the third one in zleTriple ends the program. Under mu.
func (sh *shell) zleStop(s string, now time.Time) {
	t, err := ptyAttr(sh.master)
	if sh.state != shRunning || err != nil || t.Lflag&syscall.ISIG == 0 {
		sh.write(shellWrite{b: []byte(s)})
		return
	}
	z, id := sh.zle, sh.runID
	sh.drain()
	sh.killed, sh.cut, z.cutAt = true, id, now
	sh.room.Broadcast()
	// An Esc nobody has read would make one key with the first letter of the next line.
	w := shellWrite{b: []byte(s), drop: true, done: make(chan struct{})}
	sh.write(w)
	go func() {
		select {
		case <-w.done:
		case <-sh.done:
		case <-time.After(200 * time.Millisecond): // the program does not read and its input is full
			sh.mu.Lock()
			defer sh.mu.Unlock()
			if sh.runID == id && !sh.closing {
				sh.signal(ptyFg(sh.master), syscall.SIGINT)
			}
		}
	}()
	for range s {
		z.stops = append(z.stops, now)
	}
	for len(z.stops) > 0 && now.Sub(z.stops[0]) > zleTriple {
		z.stops = z.stops[1:]
	}
	if len(z.stops) < 3 {
		return
	}
	z.stops = nil
	time.AfterFunc(zleMercy, func() {
		sh.mu.Lock()
		if sh.runID != id || sh.closing || sh.state == shDead {
			sh.mu.Unlock()
			return
		}
		fg := ptyFg(sh.master)
		self := fg == sh.cmd.Process.Pid && !sh.zleReading()
		if self { // a loop of the shell itself
			z.why = "killed"
		} else if fg != sh.cmd.Process.Pid {
			sh.signal(fg, syscall.SIGKILL)
		}
		sh.mu.Unlock()
		if self {
			sh.kill()
		}
	})
}
