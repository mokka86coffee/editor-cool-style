package main

import (
	"bufio"
	"fmt"
	"os"
	"path/filepath"
	"strings"
	"testing"
	"time"
)

// D62: a command stopped while it is still starting. Run under -race: the
// stop (stopTerm, termKillAll) and the start must not touch the command
// without a lock between them.
func TestTermStopWhileStarting(t *testing.T) {
	unixOnly(t)
	if os.Getenv("BEACON_SHELL") == "" {
		t.Setenv("BEACON_SHELL", "/bin/sh")
	}
	dir, _ := filepath.EvalSymlinks(t.TempDir())
	out := &syncBuf{}
	s := &server{}
	c := &conn{srv: s, rw: bufio.NewReadWriter(bufio.NewReader(strings.NewReader("")), bufio.NewWriterSize(out, 1<<20)), watch: map[string]watched{}}
	s.sesID, s.sesConns = "t", map[*conn]bool{c: true}
	for i := 0; i < 100; i++ {
		c.mu.Lock()
		g := c.termGen
		c.mu.Unlock()
		r := s.term(c, &request{Text: "sleep 5", gen: [2]int64{g, 0}}, dir)
		if r["ok"] != true {
			t.Fatalf("%d: %v", i, r)
		}
		if i%2 == 0 {
			go termKillAll()
		}
		c.stopTerm()
		end := fmt.Sprintf(`"ev":"term","k":"end","killed":true,"run":%d}`, r["run"])
		t0 := time.Now()
		for !out.has(end) {
			if time.Since(t0) > 5*time.Second {
				t.Fatalf("%d: no end of run %v", i, r["run"])
			}
			time.Sleep(time.Millisecond)
		}
		for {
			c.mu.Lock()
			busy := c.termStop != nil
			c.mu.Unlock()
			if !busy {
				break
			}
			time.Sleep(time.Millisecond)
		}
	}
}
