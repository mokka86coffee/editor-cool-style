package main

import (
	"bufio"
	"bytes"
	"encoding/binary"
	"io"
	"net/http"
	"net/http/httptest"
	"os/exec"
	"strconv"
	"sync"
	"testing"
	"time"
)

// wsOps reads the frames of a server up to the end and gives back their kinds.
func wsOps(t *testing.T, r io.Reader) (ops []byte) {
	t.Helper()
	for {
		h := make([]byte, 2)
		if _, err := io.ReadFull(r, h); err != nil {
			return ops
		}
		n := uint64(h[1])
		switch n {
		case 126:
			b := make([]byte, 2)
			_, _ = io.ReadFull(r, b)
			n = uint64(binary.BigEndian.Uint16(b))
		case 127:
			b := make([]byte, 8)
			_, _ = io.ReadFull(r, b)
			n = binary.BigEndian.Uint64(b)
		}
		if _, err := io.CopyN(io.Discard, r, int64(n)); err != nil {
			t.Errorf("half a frame: %v", err)
			return ops
		}
		ops = append(ops, h[0]&15)
	}
}

// The close frame is the last one, whoever else is sending at that moment.
func TestWsCloseLast(t *testing.T) {
	var out bytes.Buffer
	c := &conn{rw: bufio.NewReadWriter(bufio.NewReader(&out), bufio.NewWriter(&out))}
	var wg sync.WaitGroup
	for i := 0; i < 4; i++ {
		wg.Add(1)
		go func() {
			defer wg.Done()
			for n := 0; n < 50; n++ {
				_ = c.send(map[string]any{"n": n})
			}
		}()
	}
	_ = c.frame(8, nil)
	wg.Wait()
	if c.send(map[string]any{"ev": "late"}) == nil {
		t.Error("a frame after the close one is taken")
	}
	_ = c.frame(8, nil)
	ops := wsOps(t, &out)
	if at := bytes.IndexByte(ops, 8); at < 0 || at != len(ops)-1 {
		t.Errorf("close is frame %d of %d", at+1, len(ops))
	}
}

// The same on a real socket: the page leaves while the answers of slow requests are on their way.
func TestWsCloseSlow(t *testing.T) {
	root := t.TempDir()
	if out, err := exec.Command("git", "init", "-q", root).CombinedOutput(); err != nil {
		t.Skipf("git: %v %s", err, out)
	}
	ts := httptest.NewServer(http.HandlerFunc((&server{}).serveWS))
	defer ts.Close()
	for i := 0; i < 20; i++ {
		w := dialRaw(t, ts.URL)
		_ = w.nc.SetDeadline(time.Now().Add(10 * time.Second))
		for id := 1; id <= 10; id++ {
			w.send(t, `{"op":"branch","id":`+strconv.Itoa(id)+`,"root":`+strconv.Quote(root)+`}`)
		}
		time.Sleep(time.Duration(i) * time.Millisecond)
		_, _ = w.nc.Write([]byte{0x88, 0x80, 0, 0, 0, 0})
		ops := wsOps(t, w.br)
		if at := bytes.IndexByte(ops, 8); at >= 0 && at != len(ops)-1 {
			t.Fatalf("try %d: close is frame %d of %d", i, at+1, len(ops))
		}
	}
}
