package main

// The terminal strip: one command at a time, run through the user's shell in
// the folder the strip is "in". Output is streamed to the page as it comes.
// There is no pseudo-terminal behind it, so full-screen programs (vim, less)
// and password prompts do not work here; everything that just prints does.

import (
	"bytes"
	"errors"
	"os"
	"os/exec"
	"os/signal"
	"regexp"
	"strconv"
	"strings"
	"sync"
	"syscall"
	"time"
	"unicode/utf8"
)

const termMark = 0x1e // the shell prints <mark>exit code<mark>folder<mark> after the command

var termNoise = regexp.MustCompile(`(?m)^bash: (cannot set terminal process group[^\n]*|no job control in this shell)\r?\n`)

var termLive sync.Map // commands running right now, so that none outlives the server

func termKillAll() {
	termLive.Range(func(k, _ any) bool { termKill(k.(*exec.Cmd), true); return true })
}

func init() {
	ch := make(chan os.Signal, 1)
	signal.Notify(ch, os.Interrupt, syscall.SIGTERM)
	go func() {
		<-ch
		termKillAll()
		os.Exit(130)
	}()
}

func (c *conn) stopTerm() {
	c.mu.Lock()
	stop := c.termStop
	c.mu.Unlock()
	if stop != nil {
		stop()
	}
}

func (s *server) termDir(c *conn) string {
	root := s.rootDir()
	c.mu.Lock()
	defer c.mu.Unlock()
	if c.termRoot != root { // another folder was opened: start there
		c.termRoot, c.termCwd = root, root
	}
	if st, err := os.Stat(c.termCwd); err != nil || !st.IsDir() {
		c.termCwd = root
	}
	return c.termCwd
}

func (s *server) term(c *conn, r *request) map[string]any {
	line := strings.TrimSpace(r.Text)
	dir := s.termDir(c)
	if line == "" {
		return map[string]any{"ok": true, "cwd": s.display(dir)}
	}
	if strings.ContainsRune(line, termMark) || len(line) > 16<<10 {
		return fail("bad command")
	}
	c.mu.Lock()
	busy := c.termStop != nil
	c.mu.Unlock()
	if busy {
		return fail("busy")
	}
	cmd := termCommand(line, dir)
	pr, pw, err := os.Pipe()
	if err != nil {
		return fail("cannot start")
	}
	cmd.Stdout, cmd.Stderr = pw, pw
	if err := cmd.Start(); err != nil {
		pr.Close()
		pw.Close()
		return fail("cannot start the shell: " + err.Error())
	}
	termLive.Store(cmd, true)
	done := make(chan struct{})
	killed := false
	c.mu.Lock()
	c.termSeq++
	run := c.termSeq
	c.termStop = func() {
		c.mu.Lock()
		killed = true
		c.mu.Unlock()
		termKill(cmd, false)
		go func() {
			select {
			case <-done:
			case <-time.After(1500 * time.Millisecond):
				termKill(cmd, true)
			}
		}()
	}
	c.mu.Unlock()

	var held []byte // from the mark on: not shown
	read := make(chan struct{})
	go func() {
		defer close(read)
		buf := make([]byte, 32<<10)
		var pend []byte
		for {
			n, err := pr.Read(buf)
			if n > 0 {
				if held != nil {
					held = append(held, buf[:n]...)
				} else {
					pend = append(pend, buf[:n]...)
					pend = termNoise.ReplaceAll(pend, nil)
					if i := bytes.IndexByte(pend, termMark); i >= 0 {
						held = append([]byte{}, pend[i:]...)
						pend = pend[:i]
					}
					cut := len(pend)
					if held == nil { // keep back a character that arrived in halves
						for k := 1; k <= 3 && k <= cut; k++ {
							if utf8.RuneStart(pend[cut-k]) {
								if !utf8.FullRune(pend[cut-k:]) {
									cut -= k
								}
								break
							}
						}
					}
					if cut > 0 {
						_ = c.send(map[string]any{"ev": "term", "run": run, "k": "out", "s": string(bytes.ToValidUTF8(pend[:cut], []byte("�")))})
					}
					pend = append(pend[:0], pend[cut:]...)
				}
			}
			if err != nil {
				return
			}
		}
	}()
	go func() {
		werr := cmd.Wait()
		termLive.Delete(cmd)
		pw.Close()
		select { // something left in the background may still hold the pipe: do not wait for it
		case <-read:
		case <-time.After(400 * time.Millisecond):
		}
		pr.Close()
		<-read
		close(done)
		code := 0
		var ee *exec.ExitError
		if errors.As(werr, &ee) {
			code = ee.ExitCode()
		} else if werr != nil {
			code = -1
		}
		cwd := dir
		if p := strings.Split(string(held), string(rune(termMark))); len(p) >= 3 {
			if n, err := strconv.Atoi(strings.TrimSpace(p[1])); err == nil {
				code = n
			}
			if st, err := os.Stat(p[2]); err == nil && st.IsDir() {
				cwd = p[2]
			}
		}
		c.mu.Lock()
		c.termStop = nil
		c.termCwd = cwd
		wasKilled := killed
		c.mu.Unlock()
		_ = c.send(map[string]any{"ev": "term", "run": run, "k": "end", "code": code, "cwd": s.display(cwd), "killed": wasKilled})
	}()
	return map[string]any{"ok": true, "run": run}
}
