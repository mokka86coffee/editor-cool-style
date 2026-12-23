//go:build darwin || linux

package main

import (
	"os"
	"sync/atomic"
	"syscall"
	"testing"
	"time"
)

// ptyCount counts the looks at any terminal until the test and its shell are over.
func ptyCount(t *testing.T) *atomic.Int64 {
	n := new(atomic.Int64)
	attr, fg := ptyAttr, ptyFg
	ptyAttr = func(f *os.File) (*syscall.Termios, error) { n.Add(1); return attr(f) }
	ptyFg = func(f *os.File) int { n.Add(1); return fg(f) }
	t.Cleanup(func() { ptyAttr, ptyFg = attr, fg }) // registered before the shell: runs after its close
	return n
}

// Nothing typed and nothing printed: the server does not look at the terminal at all.
func TestZleRest(t *testing.T) {
	needZsh(t)
	n := ptyCount(t)
	g := newZle(t, "PROMPT='> '\n")
	rest := func(what string) {
		t.Helper()
		g.none(what, zleEnter+time.Second, "gone") // the tail
		was := n.Load()
		g.none(what, 3*time.Second, "gone")
		if d := n.Load() - was; d != 0 {
			t.Errorf("%s: %d looks at the terminal in 3 s", what, d)
		}
	}
	g.see("> ")
	rest("at the prompt")
	g.keys("sleep 30\r")
	g.until("fg", func(_ string, e shellEvent) bool { return e.kind == "fg" && e.on })
	rest("a silent command")
	g.keys("\x03")
	g.kind("end")
	rest("after it")
}

// The echo goes off long after the last key, and not a byte is printed: the first key tells.
func TestZleSilentHide(t *testing.T) {
	needZsh(t)
	g := newZle(t, "PROMPT='> '\n")
	g.see("> ")
	g.keys("sleep 4; read -s x\r")
	g.kind("begin")
	g.none("asleep", 5*time.Second, "end", "gone")
	g.keys("a")
	g.sh.mu.Lock()
	hidden := g.sh.hidden
	g.sh.mu.Unlock()
	if !hidden {
		t.Error("the first key has not told that the input is hidden")
	}
	g.keys("b\r")
	g.kind("end")
	if _, e := g.do("[[ $x == ab ]]"); e.code != 0 {
		t.Errorf("the answer was not read: %+v", e)
	}
}
