package main

import (
	"bufio"
	"net"
	"os"
	"path/filepath"
	"testing"
	"time"
)

// A file that disappears and comes back (a branch switch there and back) is still watched:
// the page hears "gone" once, then "changed" when it is back and every time it changes after that.
func TestWatchFollowsFileBackAfterGone(t *testing.T) {
	s, c, root := saveEnv(t)
	s.root = root
	p := filepath.Join(root, "a.txt")
	put(t, p, "one")
	if o := s.open(c, &request{Path: "a.txt"}, root); o["ok"] != true {
		t.Fatalf("open: %v", o)
	}
	srvEnd, pageEnd := net.Pipe()
	t.Cleanup(func() { srvEnd.Close(); pageEnd.Close() })
	c.srv, c.nc = s, srvEnd
	c.rw = bufio.NewReadWriter(bufio.NewReader(srvEnd), bufio.NewWriter(srvEnd))
	s.sesConns = map[*conn]bool{c: true}
	done := make(chan struct{})
	t.Cleanup(func() { close(done) })
	go s.watchLoop(c, done)
	page := &rawWS{nc: pageEnd, br: bufio.NewReader(pageEnd)}

	if err := os.Remove(p); err != nil {
		t.Fatal(err)
	}
	if ev := page.recv(t); ev["ev"] != "gone" || ev["path"] != "a.txt" {
		t.Fatalf("after delete: %v", ev)
	}
	put(t, p, "two")
	ev := page.recv(t)
	if ev["ev"] != "changed" || ev["path"] != "a.txt" {
		t.Fatalf("after the file is back: %v", ev)
	}
	st, _ := os.Stat(p)
	if ev["mtime"] != float64(mtimeMs(st)) {
		t.Errorf("mtime %v, want %d", ev["mtime"], mtimeMs(st))
	}
	later := time.Now().Add(5 * time.Second)
	if err := os.Chtimes(p, later, later); err != nil {
		t.Fatal(err)
	}
	if ev := page.recv(t); ev["ev"] != "changed" || ev["mtime"] != float64(later.UnixMilli()) {
		t.Errorf("a change after the return: %v", ev)
	}
}
