// Live: running a saved file with the Node runner and streaming what it prints to the page.
package main

import (
	"bufio"
	"bytes"
	"context"
	"crypto/sha1"
	"embed"
	"encoding/hex"
	"encoding/json"
	"errors"
	"os"
	"os/exec"
	"path/filepath"
	"runtime"
	"sync"
	"time"
)

// The Live Compile runner: Node scripts that execute a saved file and report
// values, console output, errors and test results line by line.
//
//go:embed live/*.js
var liveFS embed.FS

// ---------- live: run the saved file and show what it prints, next to the lines ----------

var liveMu sync.Mutex

// liveEmbedded returns the embedded runner scripts and the name of the folder
// they are written out to: "live-" and a stamp of their contents.
func liveEmbedded() (string, map[string][]byte, error) {
	ents, err := liveFS.ReadDir("live")
	if err != nil {
		return "", nil, err
	}
	h := sha1.New()
	files := map[string][]byte{}
	for _, e := range ents {
		b, _ := liveFS.ReadFile("live/" + e.Name())
		files[e.Name()] = b
		h.Write([]byte(e.Name()))
		h.Write(b)
	}
	return "live-" + hex.EncodeToString(h.Sum(nil)[:4]), files, nil
}

// liveDir is where the runner scripts are on disk: live/ in Beacon's own
// source folder (srcDir), or else the embedded copies, written out to a
// live-<stamp> folder in Beacon's own folder: ~/.beacon for a remote server,
// the user's cache folder otherwise (never the shared system temp: without
// an own folder Live answers with an error). The written copies are compared
// with the embedded ones on every run and written again where they differ
// or are missing.
func (s *server) liveDir() (string, error) {
	if d := srcDir(); d != "" {
		return filepath.Join(d, "live"), nil
	}
	liveMu.Lock()
	defer liveMu.Unlock()
	name, files, err := liveEmbedded()
	if err != nil {
		return "", err
	}
	base := ""
	if self, err := os.Executable(); err == nil && s.tmp != "" {
		base = filepath.Dir(self) // a remote server keeps everything in its own folder
	} else if c, err := os.UserCacheDir(); err == nil {
		base = filepath.Join(c, "beacon")
	}
	if base == "" {
		return "", errors.New("no folder of its own for the Live scripts (user cache folder unknown)")
	}
	dir := filepath.Join(base, name)
	if err := os.MkdirAll(dir, 0o700); err != nil {
		return "", err
	}
	for n, b := range files {
		if d, err := os.ReadFile(filepath.Join(dir, n)); err == nil && bytes.Equal(d, b) {
			continue
		}
		if err := os.WriteFile(filepath.Join(dir, n), b, 0o600); err != nil {
			return "", err
		}
	}
	return dir, nil
}

// lookPathIn finds an executable file named name in the folders of the list
// path (absolute folders only), or returns "".
func lookPathIn(name, path string) string {
	for _, d := range filepath.SplitList(path) {
		if !filepath.IsAbs(d) {
			continue
		}
		f := filepath.Join(d, name)
		if st, err := os.Stat(f); err == nil && st.Mode().IsRegular() && st.Mode()&0o111 != 0 {
			return f
		}
	}
	return ""
}

// liveLimit is the server's own limit on one run; past it the run ends with end why:"timeout" (a variable for the tests)
var liveLimit = 150 * time.Second

func (c *conn) stopLive() {
	c.mu.Lock()
	stop := c.liveStop
	c.liveStop = nil
	c.mu.Unlock()
	if stop != nil {
		stop()
	}
}

// live starts the runner for one saved file and returns at once; results
// arrive as "live" events tagged with the run number. A new run, or the page
// going away, stops the previous one.
func (s *server) live(c *conn, r *request, root string) map[string]any {
	p, err := resolveIn(root, r.Path)
	if err != nil {
		return fail(err.Error())
	}
	if st, err := os.Stat(p); err != nil || !st.Mode().IsRegular() {
		return fail("not a file")
	}
	// node, and what the runner starts (go, the test runner), are looked for
	// on the PATH of the user's shell, as in the user's terminal; without it,
	// on the PATH of the server.
	env, node := os.Environ(), ""
	if sp := shellPath(); sp != "" {
		env = append(env, "PATH="+sp)
		node = lookPathIn("node", sp)
	}
	if node == "" {
		if node, err = exec.LookPath("node"); err != nil {
			return fail("node not found")
		}
	}
	dir, err := s.liveDir()
	if err != nil {
		return fail("cannot prepare the live runner: " + err.Error())
	}
	c.stopLive()
	ctx, cancel := context.WithTimeout(context.Background(), liveLimit)
	cmd := exec.CommandContext(ctx, node, filepath.Join(dir, "driver.js"))
	cmd.Dir = filepath.Dir(p)
	cmd.Env = env
	// Stopped (a new run, livestop, the page gone, the time up): Ctrl+C to the
	// runner and everything it started, all of it killed if still there after
	// 2 s. The group is let go (endGroup) only after Wait, so the late kill
	// never reaches a group that is over.
	cmd.Cancel = func() error {
		termKill(cmd, false)
		time.AfterFunc(2*time.Second, func() { lateKill(cmd) })
		return nil
	}
	cmd.WaitDelay = 3 * time.Second
	req, _ := json.Marshal(map[string]any{"file": p, "root": root})
	cmd.Stdin = bytes.NewReader(req)
	out, err := cmd.StdoutPipe()
	if err == nil {
		err = startGroup(cmd) // a group of its own: the runner's children go with it, also if the server dies
	}
	if err != nil {
		cancel()
		return fail("cannot start node")
	}
	c.mu.Lock()
	c.liveSeq++
	run := c.liveSeq
	c.liveStop = cancel
	c.mu.Unlock()
	go func() {
		defer cancel()
		sc := bufio.NewScanner(out)
		sc.Buffer(make([]byte, 64<<10), 8<<20)
		for sc.Scan() {
			var m map[string]any
			if json.Unmarshal(sc.Bytes(), &m) != nil {
				continue
			}
			m["ev"], m["path"], m["run"] = "live", r.Path, run
			if c.push(m) != nil { // the page is gone: stop, but still wait, so that the group is let go
				cancel()
				break
			}
		}
		if runtime.GOOS != "windows" { // the run is over: what it started goes with it (the runner is not reaped yet, the group id is still its own)
			termKill(cmd, true)
		}
		_ = cmd.Wait()
		endGroup(cmd)
		end := map[string]any{"ev": "live", "path": r.Path, "run": run, "type": "end"}
		if ctx.Err() == context.DeadlineExceeded { // the limit, not a stop (a new run, livestop, the page gone): the page says so
			end["why"] = "timeout"
		}
		_ = c.push(end)
	}()
	return map[string]any{"ok": true, "run": run}
}
