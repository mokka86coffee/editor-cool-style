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
	"path/filepath"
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

// termStep is one command of a run; echo, if set, is printed before it starts.
type termStep struct {
	cmd  *exec.Cmd
	echo string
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
	return s.runSteps(c, []termStep{{cmd: termCommand(line, dir)}}, dir)
}

// runSteps runs the commands one after another, stopping at the first that
// fails, and streams what they print to the terminal strip of the page.
func (s *server) runSteps(c *conn, steps []termStep, dir string) map[string]any {
	pr, pw, err := os.Pipe()
	if err != nil {
		return fail("cannot start")
	}
	done := make(chan struct{})
	killed := false
	var live *exec.Cmd
	c.mu.Lock()
	if c.termStop != nil {
		c.mu.Unlock()
		pr.Close()
		pw.Close()
		return fail("busy")
	}
	c.termSeq++
	run := c.termSeq
	c.termStop = func() {
		c.mu.Lock()
		killed = true
		cmd := live
		c.mu.Unlock()
		if cmd == nil {
			return
		}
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
		code := 0
		for _, st := range steps {
			c.mu.Lock()
			stop := killed
			if !stop {
				live = st.cmd
			}
			c.mu.Unlock()
			if stop {
				code = -1
				break
			}
			if st.echo != "" {
				_, _ = pw.Write([]byte(st.echo + "\n"))
			}
			st.cmd.Stdout, st.cmd.Stderr = pw, pw
			if err := st.cmd.Start(); err != nil {
				_, _ = pw.Write([]byte("cannot start: " + err.Error() + "\n"))
				code = -1
				break
			}
			termLive.Store(st.cmd, true)
			werr := st.cmd.Wait()
			termLive.Delete(st.cmd)
			var ee *exec.ExitError
			if errors.As(werr, &ee) {
				code = ee.ExitCode()
			} else if werr != nil {
				code = -1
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
		if c.termCwd == dir || c.termCwd == "" {
			c.termCwd = cwd
		}
		wasKilled := killed
		c.mu.Unlock()
		_ = c.send(map[string]any{"ev": "term", "run": run, "k": "end", "code": code, "cwd": s.display(cwd), "killed": wasKilled})
	}()
	return map[string]any{"ok": true, "run": run}
}

// gitChanges lists what a commit could take: every changed, new and deleted
// file of the working tree, with the two status letters git gives it.
func (s *server) gitChanges() map[string]any {
	root := s.rootDir()
	topB, err := git(root, "rev-parse", "--show-toplevel")
	if err != nil {
		return map[string]any{"ok": true, "none": true}
	}
	top := strings.TrimSpace(string(topB))
	out, err := git(top, "status", "--porcelain", "-z", "--untracked-files=all")
	if err != nil {
		return fail("git status failed")
	}
	files := []map[string]any{}
	parts := strings.Split(string(out), "\x00")
	for i := 0; i < len(parts); i++ {
		e := parts[i]
		if len(e) < 4 {
			continue
		}
		x, y, path := e[0:1], e[1:2], e[3:]
		f := map[string]any{"x": x, "y": y, "path": path}
		if x == "R" || x == "C" { // the next entry is where it came from
			if i+1 < len(parts) {
				f["from"] = parts[i+1]
				i++
			}
		}
		files = append(files, f)
		if len(files) >= 2000 {
			break
		}
	}
	br, _ := git(top, "rev-parse", "--abbrev-ref", "HEAD")
	_, upErr := git(top, "rev-parse", "--abbrev-ref", "--symbolic-full-name", "@{u}")
	return map[string]any{"ok": true, "files": files, "branch": strings.TrimSpace(string(br)), "upstream": upErr == nil}
}

// gitCommit stages the chosen files (all of them when none are named),
// commits with the given message and, if asked, pushes. Everything git and its
// hooks print goes to the terminal strip, so a pre-commit hook is seen at work.
func (s *server) gitCommit(c *conn, r *request) map[string]any {
	msg := strings.TrimSpace(strings.ReplaceAll(r.Text, "\r\n", "\n"))
	if msg == "" {
		return fail("empty message")
	}
	if len(msg) > 20000 || strings.ContainsRune(msg, 0) {
		return fail("bad message")
	}
	root := s.rootDir()
	topB, err := git(root, "rev-parse", "--show-toplevel")
	if err != nil {
		return fail("not a git repository")
	}
	top := strings.TrimSpace(string(topB))
	for _, f := range r.Files {
		if f == "" || strings.ContainsRune(f, 0) || filepath.IsAbs(f) || strings.HasPrefix(f, "-") || f == ".." || strings.HasPrefix(f, "../") || strings.Contains(f, "/../") {
			return fail("bad path")
		}
	}
	if len(r.Files) > 2000 {
		return fail("too many files")
	}
	mk := func(args ...string) *exec.Cmd {
		cmd := exec.Command("git", append([]string{"-C", top, "-c", "core.quotepath=false"}, args...)...)
		cmd.Env = append(os.Environ(), "GIT_TERMINAL_PROMPT=0", "GIT_EDITOR=true")
		if os.Getenv("GIT_SSH_COMMAND") == "" {
			cmd.Env = append(cmd.Env, "GIT_SSH_COMMAND=ssh -oBatchMode=yes")
		}
		termPrepare(cmd)
		return cmd
	}
	subject := strings.SplitN(msg, "\n", 2)[0]
	var steps []termStep
	if len(r.Files) == 0 {
		steps = append(steps, termStep{mk("add", "-A"), "$ git add -A"}, termStep{mk("commit", "-m", msg), "$ git commit -m \"" + subject + "\""})
	} else {
		lit := make([]string, len(r.Files)) // names as they are, not patterns
		for i, f := range r.Files {
			lit[i] = ":(top,literal)" + f
		}
		steps = append(steps,
			termStep{mk(append([]string{"add", "-A", "--"}, lit...)...), "$ git add -- " + strconv.Itoa(len(lit)) + " file(s)"},
			termStep{mk(append([]string{"commit", "-m", msg, "--only", "--"}, lit...)...), "$ git commit -m \"" + subject + "\" -- " + strconv.Itoa(len(lit)) + " file(s)"})
	}
	if r.Push {
		if _, err := git(top, "rev-parse", "--abbrev-ref", "--symbolic-full-name", "@{u}"); err == nil {
			steps = append(steps, termStep{mk("push"), "$ git push"})
		} else {
			steps = append(steps, termStep{mk("push", "-u", "origin", "HEAD"), "$ git push -u origin HEAD"})
		}
	}
	return s.runSteps(c, steps, s.termDir(c))
}
