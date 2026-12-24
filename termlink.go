//go:build darwin || linux

package main

import (
	"os"
	"sync"
	"time"
)

// The live shell (termshell.go) on the socket of the page. It is what a zsh
// user gets, with the line editor of zsh itself (termzle.go); BEACON_TERM=shell
// leaves the line to the page, BEACON_TERM=line brings back a shell of its own
// for each line. A socket has one shell, opened by its first command and closed with the socket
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

	out  []map[string]any // events for the page, in order; termFlush sends them
	send sync.Mutex       // held by termFlush, taken before conn.mu
}

// termMode is the one place that says which way the terminal goes: "zle", the
// live zsh with its line editor; "shell", the live zsh with the line of the page
// (BEACON_TERM=shell); "line", a shell for each line (BEACON_TERM=line, or a
// shell that is not zsh). It is asked before a shell is opened; one that is open
// stays what it is (shell.zle).
func termMode() (mode, zsh string) {
	zsh, on := shellZsh()
	switch env := os.Getenv("BEACON_TERM"); {
	case !on || env == "line":
		return "line", ""
	case env == "shell":
		return "shell", zsh
	}
	return "zle", zsh
}

// shellClean is called when the server starts.
func shellClean(tmp string) {
	if mode, _ := termMode(); mode != "line" {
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

// termOpen is "termopen": the shell with its line editor for a page that has the
// terminal on the screen. Asked again, it takes the shell of the socket to the
// folder opened since and to the new grid. "live" false: there is no such shell
// here, the page sends lines ("term").
func (s *server) termOpen(c *conn, r *request, root string) map[string]any {
	mode, zsh := termMode()
	if mode != "zle" {
		return map[string]any{"ok": true, "live": false}
	}
	dir := s.termDir(c, root)
	if !shellText(dir) {
		return fail("bad folder")
	}
	if sh := c.liveShell(); sh != nil && sh.zle != nil {
		sh.zleSettle()
	}
	defer c.termFlush() // after the unlock: the page may be slow to read
	c.mu.Lock()
	defer c.mu.Unlock()
	if !s.inSession(c) {
		return fail(errNoSession)
	}
	res := map[string]any{"ok": true, "live": true, "cwd": s.display(dir)}
	l := &c.live
	if l.sh != nil && !l.sh.over() {
		if r.Cols > 0 {
			l.sh.size(r.Cols, r.Rows)
		}
		if l.root != c.termRoot {
			l.sh.cd(dir)
		}
		l.root, l.dir = c.termRoot, dir
		return res
	}
	c.limitWrites(termSendLimit)
	if l.sh != nil { // still ending, or its last event is on the way: told now, for shellTell will not pass it after the new one
		e := l.sh.zleLast()
		m := map[string]any{"ev": "term", "k": e.kind, "code": e.code, "gone": true}
		if e.why != "" {
			m["why"] = e.why
		}
		l.out = append(l.out, m)
	}
	l.gen++
	gen := l.gen
	sh, err := zleStart(zsh, dir, s.tmp, r.Cols, r.Rows, func(e shellEvent) { s.shellTell(c, gen, e) })
	if err != nil {
		l.sh = nil
		return fail("cannot start")
	}
	l.sh, l.root, l.dir = sh, c.termRoot, dir
	res["fresh"] = true
	return res
}

// shellTell passes an event of the shell number gen to the page.
func (s *server) shellTell(c *conn, gen int, e shellEvent) {
	m := map[string]any{"ev": "term", "k": e.kind}
	there := false
	switch e.kind {
	case "end", "prompt", "cwd":
		there = termIsDir(e.cwd)
	}
	c.mu.Lock()
	if c.live.gen != gen {
		c.mu.Unlock()
		return
	}
	zle := c.live.sh.zle != nil // there is one: the number would be another without it
	switch e.kind {
	case "out":
		m["s"] = e.s
		if !zle {
			m["run"] = e.run
		}
	case "bg":
		m["s"] = e.s
	case "hide":
		m["on"] = e.on
		if !zle {
			m["run"] = e.run
		}
	case "fg":
		m["on"] = e.on
	case "begin":
	case "end", "prompt", "cwd":
		cwd := e.cwd
		if !there {
			cwd = c.live.dir
		}
		c.termStop = nil
		if c.termRoot == c.live.root { // another folder opened meanwhile keeps its own
			c.termCwd = cwd
		}
		m["cwd"] = s.display(cwd)
		if e.kind == "end" {
			m["code"] = e.code
		}
		if e.vi {
			m["vi"] = true
		}
		if e.kind == "cwd" && !e.on {
			m["bad"] = true
		}
		if !zle {
			m["run"], m["killed"] = e.run, e.killed
		}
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
	c.live.out = append(c.live.out, m)
	c.mu.Unlock()
	c.termFlush()
	if e.kind == "end" || e.gone {
		s.repoTouch() // the command may have changed the repository (repo.go)
	}
}

// termFlush sends the events of the live shell to the page in the order they
// were put into the slot, without conn.mu: a page that does not read holds up
// only those who tell it something. It returns when all are sent, the caller's
// own among them, so a shell is never further ahead than by one event.
func (c *conn) termFlush() {
	l := &c.live
	l.send.Lock()
	defer l.send.Unlock()
	for {
		c.mu.Lock()
		if len(l.out) == 0 {
			l.out = nil
			c.mu.Unlock()
			return
		}
		m := l.out[0]
		l.out = l.out[1:]
		c.mu.Unlock()
		if c.push(m) != nil && c.nc != nil && c.srv.inSession(c) { // the page does not read, or is gone: serveWS cleans up
			_ = c.nc.Close()
		}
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
// the running program (where the cursor is, which colours there are). With the
// line editor on it is everything that is typed.
func (c *conn) termKeys(r *request) map[string]any {
	why := "no shell"
	if sh := c.liveShell(); sh != nil && sh.zle != nil {
		why = sh.zleKeys(r.S)
	} else if sh != nil {
		why = sh.keys(int(r.Run), r.S)
	} else if mode, _ := termMode(); mode == "shell" {
		why = "no run"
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
