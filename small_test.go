package main

import (
	"bufio"
	"os"
	"path/filepath"
	"strings"
	"testing"
	"time"
)

// D93: a run that ends after another folder was opened does not move the
// terminal folder of the new project.
func TestTermCwdKeepsNewRoot(t *testing.T) {
	unixOnly(t)
	if os.Getenv("BEACON_SHELL") == "" {
		t.Setenv("BEACON_SHELL", "/bin/sh")
	}
	a, _ := filepath.EvalSymlinks(t.TempDir())
	b, _ := filepath.EvalSymlinks(t.TempDir())
	if err := os.Mkdir(filepath.Join(a, "sub"), 0o755); err != nil {
		t.Fatal(err)
	}
	out := &syncBuf{}
	s := &server{}
	c := &conn{srv: s, rw: bufio.NewReadWriter(bufio.NewReader(strings.NewReader("")), bufio.NewWriterSize(out, 1<<20)), watch: map[string]watched{}}
	s.sesID, s.sesConns = "t", map[*conn]bool{c: true}
	if r := s.term(c, &request{Text: "cd sub && sleep 0.4"}, a); r["ok"] != true {
		t.Fatal(r)
	}
	s.termDir(c, b) // the folder is changed while the command runs
	t0 := time.Now()
	for {
		c.mu.Lock()
		busy := c.termStop != nil
		c.mu.Unlock()
		if !busy {
			break
		}
		if time.Since(t0) > 5*time.Second {
			t.Fatal("run did not end")
		}
		time.Sleep(5 * time.Millisecond)
	}
	if got := s.termDir(c, b); got != b {
		t.Fatalf("terminal folder %q, want %q", got, b)
	}
}
