//go:build darwin || linux

package main

import (
	"os"
	"time"
)

// The live shell (termshell.go) on the socket of the page. It is what a zsh
// user gets; BEACON_TERM=line brings back a shell of its own for each line. A
// socket has one shell, opened by its first command and closed with the socket
// or the server. A command takes the same slot (conn.termStop) by the same
// rules as in runSteps.

// termSendLimit is how long one frame may wait for a page that does not read.
// Then the socket is closed: otherwise the shell and its goroutines would wait
// for as long as the page stays silent.
var termSendLimit = 30 * time.Second

// shellSlot is the live shell of a socket; under conn.mu.
type shellSlot struct {
	sh   *shell // nil: none, the next command opens one
	gen  int    // which shell it is: an event of an earlier one may come late (shell.close)
	root string // the opened folder and the folder of the terminal when the command started
	dir  string
}

// shellOn tells whether a line goes to the live shell, and to which zsh.
func shellOn() (string, bool) {
	if os.Getenv("BEACON_TERM") == "line" {
		return "", false
	}
	return shellZsh()
}

// shellClean is called when the server starts.
func shellClean(tmp string) {
	if _, on := shellOn(); on {
		shellSweep(tmp)
	}
}

// termShell gives a line to the live shell of the socket and opens one if
// there is none ("fresh" in the answer; "live": the run takes terminput). c.mu is held throughout, so an event
// of the run, a stop and closeShell all find the slot filled in.
func (s *server) termShell(c *conn, r *request, zsh, line, dir string) map[string]any {
	if !shellText(line) || !shellText(dir) {
		return fail("bad command")
	}
	c.mu.Lock()
	defer c.mu.Unlock()
	switch {
	case c.termGen != r.gen[0]:
		return fail("cancelled")
	case !s.inSession(c):
		return fail(errNoSession)
	case c.termStop != nil:
		return fail("busy")
	}
	l, run := &c.live, c.termSeq+1
	why, fresh := "no shell", false
	if l.sh != nil {
		why = l.sh.run(int(run), line, dir, r.Cols, r.Rows)
	}
	if why == "no shell" { // none yet, or it has just died and its last event is on the way
		c.limitWrites(termSendLimit)
		l.gen++
		gen := l.gen
		sh, err := shellStart(zsh, dir, s.tmp, func(e shellEvent) { s.shellTell(c, gen, e) })
		if err != nil {
			l.sh = nil
			return fail("cannot start")
		}
		l.sh, fresh = sh, true
		why = sh.run(int(run), line, dir, r.Cols, r.Rows)
	}
	if why != "" {
		return fail(why)
	}
	c.termSeq = run
	l.root, l.dir = c.termRoot, dir
	sh := l.sh
	c.termStop = func() { sh.stop(int(run)) }
	res := map[string]any{"ok": true, "run": run, "live": true}
	if fresh {
		res["fresh"] = true
	}
	return res
}

// shellTell passes an event of the shell number gen to the page.
func (s *server) shellTell(c *conn, gen int, e shellEvent) {
	m := map[string]any{"ev": "term", "k": e.kind}
	c.mu.Lock()
	if c.live.gen != gen {
		c.mu.Unlock()
		return
	}
	switch e.kind {
	case "out":
		m["run"], m["s"] = e.run, e.s
	case "bg":
		m["s"] = e.s
	case "hide":
		m["run"], m["on"] = e.run, e.on
	case "end":
		cwd := e.cwd
		if st, err := os.Stat(cwd); err != nil || !st.IsDir() {
			cwd = c.live.dir
		}
		c.termStop = nil
		if c.termRoot == c.live.root { // another folder opened meanwhile keeps its own
			c.termCwd = cwd
		}
		m["run"], m["code"], m["cwd"], m["killed"] = e.run, e.code, s.display(cwd), e.killed
	case "gone":
		m["code"] = e.code
	}
	if e.gone {
		c.live.sh = nil
		c.live.gen++
		m["gone"] = true
		if e.why != "" {
			m["why"] = e.why
		}
	}
	c.mu.Unlock()
	if c.push(m) != nil && c.nc != nil && s.inSession(c) { // the page does not read, or is gone: serveWS cleans up
		_ = c.nc.Close()
	}
}

// termInput is "terminput": a line, or the end of input, for the program that
// is running. The text may be a password: it goes nowhere else.
func (c *conn) termInput(r *request) map[string]any {
	why := "no run"
	if sh := c.liveShell(); sh != nil {
		why = sh.input(int(r.Run), r.Text, r.Eof)
	}
	if why != "" {
		return fail(why)
	}
	return map[string]any{"ok": true}
}

// termKeys is "termkeys": the answer of the page's terminal to a question of
// the running program (where the cursor is, which colours there are).
func (c *conn) termKeys(r *request) map[string]any {
	why := "no run"
	if sh := c.liveShell(); sh != nil {
		why = sh.keys(int(r.Run), r.S)
	}
	if why != "" {
		return fail(why)
	}
	return map[string]any{"ok": true}
}

// termAck is "termack": the page has taken in N units of output.
func (c *conn) termAck(r *request) map[string]any {
	if sh := c.liveShell(); sh != nil {
		sh.ack(r.N)
	}
	return map[string]any{"ok": true}
}

// termSize is "termsize": the panel has another size.
func (c *conn) termSize(r *request) map[string]any {
	if sh := c.liveShell(); sh != nil {
		sh.size(r.Cols, r.Rows)
	}
	return map[string]any{"ok": true}
}

func (c *conn) liveShell() *shell {
	c.mu.Lock()
	defer c.mu.Unlock()
	return c.live.sh
}

// closeShell ends the live shell of a socket that is closing.
func (c *conn) closeShell() {
	c.mu.Lock()
	sh := c.live.sh
	if sh != nil {
		c.live.sh, c.termStop = nil, nil
		c.live.gen++
	}
	c.mu.Unlock()
	if sh != nil {
		sh.close()
	}
}
