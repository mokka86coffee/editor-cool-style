package main

// The terminal strip: one command at a time, run through the user's shell in
// the folder the strip is "in". Output is streamed to the page as it comes.
// With zsh on a Mac or Linux the lines go to one live shell in a pseudo-terminal
// (termlink.go), and a program can be answered. With another shell, on Windows
// and with BEACON_TERM=line each line gets a shell of its own on a pipe: programs
// that ask for something do not work there. Full-screen ones (vim, less) work in neither.

import (
	"bytes"
	"crypto/rand"
	"encoding/hex"
	"errors"
	"log"
	"os"
	"os/exec"
	"os/signal"
	"regexp"
	"runtime/debug"
	"strconv"
	"strings"
	"sync"
	"syscall"
	"time"
	"unicode/utf8"
)

const termMark = 0x1e // a command line holding it is refused

// termEndMark is a new mark for each command: after the command the shell
// prints <mark>exit code<mark>folder<mark>. It is 0x1e and 16 random hex
// digits, and the shell script spells it in pieces (termCommand), so neither
// what a command prints nor its own command line (ps) holds it by chance.
// Without random bytes there is no mark and the command is not started.
func termEndMark() (string, error) {
	b := make([]byte, 8)
	if _, err := rand.Read(b); err != nil {
		return "", err
	}
	return string(rune(termMark)) + hex.EncodeToString(b), nil
}

// termScanner splits what a run prints into what is shown and what comes from
// the end mark on (held). Without a mark everything is shown.
type termScanner struct {
	mark       []byte
	lead       []byte // dropped when it stands right before the mark
	pend, held []byte
}

// feed takes the next bytes and gives back those ready to show. It keeps back
// a character that arrived in halves and a piece that may be the start of the
// mark. The bytes given back are those of b where they can be: they are to be
// used before b is filled again.
func (t *termScanner) feed(b []byte) []byte {
	if t.held != nil {
		t.held = append(t.held, b...)
		return nil
	}
	if len(t.pend) > 0 {
		b = append(t.pend, b...)
	}
	if bytes.Contains(b, termNoJob) || bytes.Contains(b, termNoGroup) { // hardly ever: other output is neither copied nor matched
		b = termNoise.ReplaceAll(b, nil)
	}
	cut := len(b)
	if len(t.mark) > 0 {
		if i := bytes.Index(b, t.mark); i >= 0 {
			t.held = append([]byte{}, b[i:]...)
			cut = i
			if len(t.lead) > 0 && bytes.HasSuffix(b[:i], t.lead) {
				cut -= len(t.lead)
			} else if len(t.lead) > 2 && bytes.HasSuffix(b[:i], t.lead[2:]) {
				cut -= len(t.lead) - 2
			}
		} else {
			cut -= t.maybeMark(b)
		}
	}
	if t.held == nil {
		for k := 1; k <= 3 && k <= cut; k++ {
			if utf8.RuneStart(b[cut-k]) {
				if !utf8.FullRune(b[cut-k : cut]) {
					cut -= k
				}
				break
			}
		}
	}
	t.pend = nil
	if t.held == nil {
		t.pend = append(t.pend, b[cut:]...) // a new array: the one before is given back
	}
	return b[:cut]
}

// maybeMark is the length of the longest end of b that may grow into the
// mark, the lead and the mark, or the lead without its "\r\n" and the mark.
func (t *termScanner) maybeMark(b []byte) int {
	whole := [][]byte{t.mark}
	if len(t.lead) > 2 {
		whole = append(whole, append(append([]byte{}, t.lead...), t.mark...), append(append([]byte{}, t.lead[2:]...), t.mark...))
	}
	for k := min(len(b), len(t.lead)+len(t.mark)-1); k > 0; k-- {
		for _, w := range whole {
			if k < len(w) && bytes.HasPrefix(w, b[len(b)-k:]) {
				return k
			}
		}
	}
	return 0
}

// rest is what was kept back when the output ended without the mark.
func (t *termScanner) rest() []byte {
	if t.held != nil {
		return nil
	}
	out := t.pend
	t.pend = nil
	return out
}

// end reads the exit code and the folder after the mark.
func (t *termScanner) end() (code int, cwd string, ok bool) {
	if len(t.mark) == 0 {
		return 0, "", false
	}
	p := bytes.Split(t.held, t.mark)
	if len(p) < 3 {
		return 0, "", false
	}
	n, err := strconv.Atoi(strings.TrimSpace(string(p[1])))
	if err != nil {
		return 0, "", false
	}
	return n, string(p[2]), true
}

// termNoise is what bash says without a terminal; no line of it is without one
// of the two pieces below.
var (
	termNoJob   = []byte("bash: no job control in this shell")
	termNoGroup = []byte("bash: cannot set terminal process group")
)

var termNoise = regexp.MustCompile(`(?m)^bash: (cannot set terminal process group[^\n]*|no job control in this shell)\r?\n`)

var termLive sync.Map // commands running right now, so that none outlives the server

func termKillAll() {
	termLive.Range(func(k, _ any) bool { termKill(k.(*exec.Cmd), true); return true })
}

func init() {
	ch := make(chan os.Signal, 1)
	signal.Notify(ch, os.Interrupt, syscall.SIGTERM, syscall.SIGHUP) // SIGHUP: the window the server runs in was closed
	go func() {
		<-ch
		shutdown(130)
	}()
}

var (
	exitMu   sync.Mutex
	exitDone bool
	exitFns  []func()
)

// atExit adds a cleanup for shutdown to run.
func atExit(f func()) {
	exitMu.Lock()
	exitFns = append(exitFns, f)
	exitMu.Unlock()
}

// runCleanups runs the cleanups added by atExit, the last added first, once:
// a second call does nothing.
func runCleanups() {
	exitMu.Lock()
	fns := exitFns
	if exitDone {
		fns = nil
	}
	exitDone = true
	exitMu.Unlock()
	for i := len(fns) - 1; i >= 0; i-- {
		fns[i]()
	}
}

var (
	shutOnce sync.Once
	shutDone = make(chan struct{})
)

// shutdown is the one way the program ends on its own: on a signal (above),
// when a remote server's ssh connection is gone (remoteSetup), when beacon
// ssh gives up (sshMain) and when the server stops serving (main). The
// commands still running are stopped first, then the cleanups run, then the
// program exits with code. A second call (a second Ctrl+C, an error at the
// same moment) waits until the first one has cleaned up, then exits.
func shutdown(code int) {
	first := false
	shutOnce.Do(func() { first = true })
	if !first {
		<-shutDone
		os.Exit(code)
	}
	shellCloseAll() // first: it also takes the command in front, a group of its own
	termKillAll()
	runCleanups()
	close(shutDone)
	os.Exit(code)
}

// stopTerm and stopCommit stop the run in their slot. They also count the
// stop, so that a run asked for before it and not yet started does not start
// at all (see runSteps).
func (c *conn) stopTerm() {
	c.mu.Lock()
	c.termGen++
	stop := c.termStop
	c.mu.Unlock()
	if stop != nil {
		stop()
	}
}

func (c *conn) stopCommit() {
	c.mu.Lock()
	c.commitGen++
	stop := c.commitStop
	c.mu.Unlock()
	if stop != nil {
		stop()
	}
}

func (s *server) termDir(c *conn, root string) string {
	c.mu.Lock()
	if c.termRoot != root { // another folder was opened: start there
		c.termRoot, c.termCwd = root, root
	}
	cwd := c.termCwd
	c.mu.Unlock()
	there := termIsDir(cwd)
	c.mu.Lock()
	defer c.mu.Unlock()
	if !there && c.termCwd == cwd { // otherwise a command that has ended meanwhile has set another one
		c.termCwd = root
	}
	return c.termCwd
}

// termIsDir asks the disk whether dir is a folder. A network folder may answer
// late or never, so it is not to be called with conn.mu held: every message of
// the page takes it (serveWS). A variable for the test of that.
var termIsDir = func(dir string) bool {
	st, err := os.Stat(dir)
	return err == nil && st.IsDir()
}

// termStep is one command of a run; echo, if set, is printed before it starts.
// mark, if set, is the end mark the command prints (termEndMark).
// hold: after the command has exited, the run waits until nothing is left of
// its process group, telling the page so with "k": "wait" (git commit: what
// the post-commit hook left running in the background is part of the commit,
// and push must not start before it ends). check, if set, is asked after a
// clean exit; what it returns goes into the "end" message.
type termStep struct {
	cmd   *exec.Cmd
	echo  string
	mark  string
	hold  bool
	check func() map[string]any
}

func (s *server) term(c *conn, r *request, root string) map[string]any {
	line := strings.TrimSpace(r.Text)
	dir := s.termDir(c, root)
	mode, zsh := termMode()
	if line == "" { // live: the page draws the output as a terminal
		return map[string]any{"ok": true, "cwd": s.display(dir), "live": mode != "line"}
	}
	if strings.ContainsRune(line, termMark) || len(line) > 16<<10 {
		return fail("bad command")
	}
	switch mode {
	case "zle": // there a line is typed, see termOpen
		return fail("bad command")
	case "shell":
		return s.termShell(c, r, zsh, line, dir)
	}
	mark, err := termEndMark()
	if err != nil {
		return fail("cannot start")
	}
	return s.runSteps(c, r, []termStep{{cmd: termCommand(line, dir, mark), mark: mark}}, dir, "term", nil)
}

// runSteps runs the commands one after another, stopping at the first that
// fails, and streams what they print to the terminal strip of the page.
// A commit (ev "commit") has its own slot: a dev server left running in the
// terminal must not stand in its way.
//
// The run takes its slot under c.mu, and only if, at that moment, the socket
// is still in the session and the slot has not been told to stop since the
// request was read (r.gen). So a cancel or a closed tab that comes between
// the request and the start is not lost: nothing is started, the answer is
// "cancelled", and the slot stays free.
func (s *server) runSteps(c *conn, r *request, steps []termStep, dir string, ev string, after func()) map[string]any {
	slot, gen, seen := &c.termStop, &c.termGen, r.gen[0]
	if ev == "commit" {
		slot, gen, seen = &c.commitStop, &c.commitGen, r.gen[1]
	}
	pr, pw, err := os.Pipe()
	if err != nil {
		return fail("cannot start")
	}
	done := make(chan struct{})
	killed := false
	var live *exec.Cmd
	halt := func(cmd *exec.Cmd) { // Ctrl+C to the group, SIGKILL if that was not enough
		termKill(cmd, false)
		go func() {
			select {
			case <-done:
			case <-time.After(1500 * time.Millisecond):
				lateKill(cmd)
			}
		}()
	}
	c.mu.Lock()
	refuse := ""
	switch {
	case *gen != seen:
		refuse = "cancelled"
	case !s.inSession(c): // s.ses is never held while c.mu is taken: no lock-order trouble
		refuse = errNoSession
	case *slot != nil:
		refuse = "busy"
	}
	if refuse != "" {
		c.mu.Unlock()
		pr.Close()
		pw.Close()
		return fail(refuse)
	}
	c.termSeq++
	run := c.termSeq
	startRoot := c.termRoot // the folder the run started in
	*slot = func() {
		c.mu.Lock()
		killed = true
		cmd := live // set only once the command has started
		c.mu.Unlock()
		if cmd != nil {
			halt(cmd)
		}
	}
	c.mu.Unlock()

	sc := &termScanner{mark: []byte(steps[len(steps)-1].mark), lead: termLead()}
	read := make(chan struct{})
	go func() {
		defer close(read)
		show := func(b []byte) {
			if len(b) > 0 {
				_ = c.push(map[string]any{"ev": ev, "run": run, "k": "out", "s": string(bytes.ToValidUTF8(b, []byte("�")))})
			}
		}
		buf := make([]byte, 32<<10)
		for {
			n, err := pr.Read(buf)
			if n > 0 {
				show(sc.feed(buf[:n]))
			}
			if err != nil {
				show(sc.rest())
				return
			}
		}
	}()
	go func() {
		freed, piped := false, false
		var running *exec.Cmd // started and not yet let go by endGroup
		// A safeguard for a panic below: the running step is stopped, the pipe
		// closed, the slot given back and the page told the run is over.
		defer func() {
			p := recover()
			if p == nil {
				return
			}
			log.Printf("panic in a %s run: %v\n%s", ev, p, debug.Stack())
			if running != nil { // killed with its group, reaped, let go
				termKill(running, true)
				_ = running.Wait()
				endGroup(running)
			}
			if !piped {
				pw.Close()
				pr.Close()
				close(done)
			}
			if !c.mu.TryLock() { // the panic came while c.mu was held here: the slot cannot be given back
				log.Printf("%s run: its slot stays busy until the socket closes", ev)
				return
			}
			lost := !freed
			if lost {
				*slot = nil
			}
			c.mu.Unlock()
			if lost {
				if after != nil {
					after()
				}
				_ = c.push(map[string]any{"ev": ev, "run": run, "k": "end", "code": -1, "cwd": s.display(dir), "killed": false})
				s.repoTouch()
			}
		}()
		code := 0
		var extra map[string]any
		for _, st := range steps {
			c.mu.Lock()
			stop := killed
			c.mu.Unlock()
			if stop {
				code = -1
				break
			}
			if st.echo != "" {
				_, _ = pw.Write([]byte(st.echo + "\n"))
			}
			st.cmd.Stdout, st.cmd.Stderr = pw, pw
			if err := startGroup(st.cmd); err != nil {
				_, _ = pw.Write([]byte("cannot start: " + err.Error() + "\n"))
				code = -1
				break
			}
			running = st.cmd
			c.mu.Lock()
			live = st.cmd
			stop = killed // a stop that came while it was starting found nothing to stop: do it now
			c.mu.Unlock()
			if stop {
				halt(st.cmd)
			}
			werr := st.cmd.Wait()
			var ee *exec.ExitError
			if errors.As(werr, &ee) {
				code = ee.ExitCode()
			} else if werr != nil {
				code = -1
			}
			if st.hold && code == 0 && groupAlive(st.cmd) { // still listed for the guard and for halt, which stops the whole group
				_ = c.push(map[string]any{"ev": ev, "run": run, "k": "wait"})
				for groupAlive(st.cmd) {
					c.mu.Lock()
					stop := killed
					c.mu.Unlock()
					if stop {
						termKill(st.cmd, true) // what a hook put in the background ignores Ctrl+C
						code = -1
						break
					}
					time.Sleep(100 * time.Millisecond)
				}
			}
			endGroup(st.cmd)
			running = nil
			if code == 0 && st.check != nil {
				extra = st.check()
			}
			if code != 0 {
				break
			}
		}
		pw.Close()
		select { // something left in the background may still hold the pipe: do not wait for it
		case <-read:
		case <-time.After(400 * time.Millisecond):
		}
		pr.Close()
		<-read
		close(done)
		piped = true
		cwd := dir
		if n, p, ok := sc.end(); ok {
			code = n
			if termIsDir(p) {
				cwd = p
			}
		}
		c.mu.Lock()
		*slot, freed = nil, true
		if ev == "term" && c.termRoot == startRoot { // another folder opened meanwhile keeps its own
			c.termCwd = cwd
		}
		if after != nil {
			defer after()
		}
		wasKilled := killed
		c.mu.Unlock()
		end := map[string]any{"ev": ev, "run": run, "k": "end", "code": code, "cwd": s.display(cwd), "killed": wasKilled}
		for k, v := range extra {
			end[k] = v
		}
		_ = c.push(end)
		s.repoTouch() // the command may have changed the repository (repo.go)
	}()
	return map[string]any{"ok": true, "run": run}
}

// What shellPath (term_unix.go) asks the user's shell once and remembers; on
// Windows no shell is asked.
var (
	shellPathOnce sync.Once
	shellPathVal  string
	shellPathWait = 8 * time.Second // then the PATH of the server is used, and the shell is not asked again
)
