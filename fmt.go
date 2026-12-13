package main

import (
	"context"
	"errors"
	"os"
	"os/exec"
	"path/filepath"
	"runtime"
	"strings"
	"sync"
	"time"
)

// fmtWait is how long a formatter may take before it is stopped.
var fmtWait = 10 * time.Second

// fmtPrettier: the extensions handed to the project's prettier. Prettier itself
// still decides: a file it has no parser for, or one in .prettierignore, comes
// back unchanged.
var fmtPrettier = map[string]bool{".js": true, ".mjs": true, ".cjs": true, ".jsx": true, ".ts": true, ".mts": true, ".cts": true, ".tsx": true,
	".css": true, ".scss": true, ".less": true, ".json": true, ".json5": true, ".md": true, ".markdown": true, ".yaml": true, ".yml": true,
	".html": true, ".vue": true, ".graphql": true}

// fmtSame is the answer when there is nothing to change or no formatter for the file.
func fmtSame() map[string]any { return map[string]any{"ok": true, "same": true} }

// projectPrettier is node_modules/.bin/prettier (prettier.cmd on Windows) in the
// folder of p or the nearest folder above it, up to root and no further: only
// the project's own prettier, never a global one. It returns the program and
// the folder that holds that node_modules, or "" when there is none.
func projectPrettier(root, p string) (prog, dir string) {
	name := "prettier"
	if runtime.GOOS == "windows" {
		name = "prettier.cmd"
	}
	for d := filepath.Dir(p); inside(root, d); {
		f := filepath.Join(d, "node_modules", ".bin", name)
		if st, err := os.Stat(f); err == nil && st.Mode().IsRegular() && (runtime.GOOS == "windows" || st.Mode()&0o111 != 0) {
			return f, d
		}
		up := filepath.Dir(d)
		if up == d {
			break
		}
		d = up
	}
	return "", ""
}

// batchUnsafe: p holds a character that cmd.exe treats as its own (& | < > ^ %
// " !). A .cmd or .bat program runs through cmd.exe, so such a path in its
// arguments could run a command of its own or make the start fail.
func batchUnsafe(p string) bool { return strings.ContainsAny(p, "&|<>^%\"!") }

// cappedBuf keeps what is written up to max bytes; past that it keeps
// nothing more, notes it and calls over once (the formatter is stopped then).
// The copying goroutine may still write while the result is read (WaitDelay),
// so writes and reads go under mu.
type cappedBuf struct {
	mu   sync.Mutex
	b    []byte
	max  int
	full bool
	over func()
}

func (w *cappedBuf) Write(p []byte) (int, error) {
	w.mu.Lock()
	if w.full {
		w.mu.Unlock()
		return len(p), nil
	}
	if len(w.b)+len(p) > w.max {
		w.full = true
		w.b = nil
		w.mu.Unlock()
		if w.over != nil {
			w.over()
		}
		return len(p), nil
	}
	w.b = append(w.b, p...)
	w.mu.Unlock()
	return len(p), nil
}

// result is what was kept and whether the cap was passed.
func (w *cappedBuf) result() (string, bool) {
	w.mu.Lock()
	defer w.mu.Unlock()
	return string(w.b), w.full
}

// fmtText formats the text the page has for the open file r.Path (r.Text, the
// buffer, not the file on disk) with the project's prettier or with gofmt, and
// answers the formatted text, same: true when there is nothing to change or no
// formatter for the file, or the formatter's error. A newer fmt of the same
// connection stops the one in progress. On a server reached over SSH nothing
// is formatted.
func (s *server) fmtText(c *conn, r *request, root string) map[string]any {
	p, _, err := savePath(root, r.Path) // checked as save checks it: the text is meant for that file
	if err != nil {
		return fail(err.Error())
	}
	if s.label != "" || len(r.Text) > maxFile {
		return fmtSame()
	}
	sp := shellPath()
	var prog, dir string
	var args []string
	isPrettier := false
	switch ext := strings.ToLower(filepath.Ext(p)); {
	case ext == ".go":
		if sp != "" {
			prog = lookPathIn("gofmt", sp)
		}
		if prog == "" {
			prog, _ = exec.LookPath("gofmt")
		}
		dir = filepath.Dir(p)
	case fmtPrettier[ext]:
		prog, dir = projectPrettier(root, p)
		args, isPrettier = []string{"--stdin-filepath=" + p}, true // one argument: the path never reads as an option of its own
	}
	if prog == "" {
		return fmtSame()
	}
	if runtime.GOOS == "windows" && batchUnsafe(p) {
		if e := strings.ToLower(filepath.Ext(prog)); e == ".cmd" || e == ".bat" {
			return fmtSame() // the path cannot go through cmd.exe safely: saved as typed
		}
	}

	ctx, cancel := context.WithTimeout(context.Background(), fmtWait)
	defer cancel()
	c.mu.Lock()
	if c.fmtStop != nil {
		c.fmtStop() // a newer save asks: the older answer is of no use
	}
	c.fmtSeq++
	seq := c.fmtSeq
	stopped := false
	var stopMu sync.Mutex
	c.fmtStop = func() { stopMu.Lock(); stopped = true; stopMu.Unlock(); cancel() }
	c.mu.Unlock()
	defer func() {
		c.mu.Lock()
		if c.fmtSeq == seq {
			c.fmtStop = nil
		}
		c.mu.Unlock()
	}()

	cmd := exec.CommandContext(ctx, prog, args...)
	cmd.Dir = dir
	cmd.Env = os.Environ()
	if sp != "" { // prettier starts node through env: the PATH of the user's shell, as for Live and the hooks
		cmd.Env = append(cmd.Env, "PATH="+sp)
	}
	cmd.Stdin = strings.NewReader(r.Text)
	out := &cappedBuf{max: 4*len(r.Text) + 1<<20, over: cancel}
	errOut := &cappedBuf{max: 64 << 10}
	cmd.Stdout, cmd.Stderr = out, errOut
	cmd.Cancel = func() error { termKill(cmd, true); return nil } // the formatter and whatever it started, at once
	cmd.WaitDelay = time.Second
	if err := startGroup(cmd); err != nil {
		return fail("cannot start " + filepath.Base(prog))
	}
	err = cmd.Wait()
	endGroup(cmd)

	stopMu.Lock()
	wasStopped := stopped
	stopMu.Unlock()
	text, full := out.result()
	switch {
	case full:
		return fail("formatter output too large")
	case wasStopped:
		return fail("cancelled")
	case errors.Is(ctx.Err(), context.DeadlineExceeded):
		return fail("formatter timed out")
	case err != nil:
		e, _ := errOut.result()
		msg := strings.TrimSpace(e)
		// a file prettier has no parser for; a file in .prettierignore comes back unchanged with exit 0
		if isPrettier && strings.Contains(msg, "No parser could be inferred for file") {
			return fmtSame()
		}
		return fail(fmtMessage(msg, p, filepath.Base(prog)))
	}
	// the page sends \n; the line endings on disk are save's business, so a formatter's \r\n
	// (prettier's endOfLine: crlf) is not a change
	text = strings.ReplaceAll(text, "\r\n", "\n")
	if text == r.Text {
		return fmtSame()
	}
	return map[string]any{"ok": true, "text": text}
}

// fmtMessage is the formatter's error made short for the status line: the
// first lines, the file's full path cut down to its name.
func fmtMessage(msg, p, prog string) string {
	if msg == "" {
		return prog + " failed"
	}
	msg = strings.ReplaceAll(msg, p, filepath.Base(p))
	lines := strings.Split(msg, "\n")
	if len(lines) > 3 {
		lines = lines[:3]
	}
	msg = strings.Join(lines, " · ")
	if r := []rune(msg); len(r) > 300 {
		msg = string(r[:300]) + "…"
	}
	return msg
}

func (c *conn) stopFmt() {
	c.mu.Lock()
	stop := c.fmtStop
	c.fmtStop = nil
	c.mu.Unlock()
	if stop != nil {
		stop()
	}
}
