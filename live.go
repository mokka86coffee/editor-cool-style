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

var (
	liveOnce sync.Once
	livePath string
	liveErr  error
)

// liveDir is where the runner scripts are on disk. Run from the source folder
// it is ./live; otherwise the embedded copies are written out once.
func (s *server) liveDir() (string, error) {
	liveOnce.Do(func() {
		if _, err := os.Stat(filepath.Join("live", "driver.js")); err == nil {
			livePath, liveErr = filepath.Abs("live")
			return
		}
		ents, err := liveFS.ReadDir("live")
		if err != nil {
			liveErr = err
			return
		}
		h := sha1.New()
		files := map[string][]byte{}
		for _, e := range ents {
			b, _ := liveFS.ReadFile("live/" + e.Name())
			files[e.Name()] = b
			h.Write([]byte(e.Name()))
			h.Write(b)
		}
		base := os.TempDir()
		if self, err := os.Executable(); err == nil && s.tmp != "" {
			base = filepath.Dir(self) // a remote server keeps everything in its own folder
		} else if c, err := os.UserCacheDir(); err == nil {
			base = filepath.Join(c, "beacon")
		}
		dir := filepath.Join(base, "live-"+hex.EncodeToString(h.Sum(nil)[:4]))
		if liveErr = os.MkdirAll(dir, 0o700); liveErr != nil {
			return
		}
		for name, b := range files {
			if st, err := os.Stat(filepath.Join(dir, name)); err == nil && st.Size() == int64(len(b)) {
				continue
			}
			if liveErr = os.WriteFile(filepath.Join(dir, name), b, 0o600); liveErr != nil {
				return
			}
		}
		livePath = dir
	})
	return livePath, liveErr
}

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
	node, err := exec.LookPath("node")
	if err != nil {
		return fail("node not found")
	}
	dir, err := s.liveDir()
	if err != nil {
		return fail("cannot prepare the live runner")
	}
	c.stopLive()
	ctx, cancel := context.WithTimeout(context.Background(), 150*time.Second)
	cmd := exec.CommandContext(ctx, node, filepath.Join(dir, "driver.js"))
	cmd.Dir = filepath.Dir(p)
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
		_ = c.push(map[string]any{"ev": "live", "path": r.Path, "run": run, "type": "end"})
	}()
	return map[string]any{"ok": true, "run": run}
}
