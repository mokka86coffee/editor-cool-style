package main

import (
	"bufio"
	"crypto/rand"
	"encoding/json"
	"fmt"
	"io"
	"net"
	"net/http"
	"net/http/httptest"
	"strings"
	"testing"
	"time"
)

// ---------- D45: a request the server cannot read still gets an answer ----------

// rawWS is a bare WebSocket client: masked text frames out, unmasked frames in.
type rawWS struct {
	nc net.Conn
	br *bufio.Reader
}

func dialRaw(t *testing.T, url string) *rawWS {
	t.Helper()
	nc, err := net.Dial("tcp", strings.TrimPrefix(url, "http://"))
	if err != nil {
		t.Fatal(err)
	}
	t.Cleanup(func() { nc.Close() })
	fmt.Fprintf(nc, "GET /ws HTTP/1.1\r\nHost: x\r\nUpgrade: websocket\r\nConnection: Upgrade\r\nSec-WebSocket-Key: dGhlIHNhbXBsZSBub25jZQ==\r\nSec-WebSocket-Version: 13\r\n\r\n")
	br := bufio.NewReader(nc)
	resp, err := http.ReadResponse(br, nil)
	if err != nil || resp.StatusCode != 101 {
		t.Fatalf("handshake: %v %v", resp, err)
	}
	return &rawWS{nc: nc, br: br}
}

func (w *rawWS) send(t *testing.T, s string) {
	t.Helper()
	p := []byte(s)
	h := []byte{0x81}
	if len(p) < 126 {
		h = append(h, 0x80|byte(len(p)))
	} else {
		h = append(h, 0x80|126, byte(len(p)>>8), byte(len(p)))
	}
	var mask [4]byte
	_, _ = rand.Read(mask[:])
	h = append(h, mask[:]...)
	for i := range p {
		p[i] ^= mask[i&3]
	}
	if _, err := w.nc.Write(append(h, p...)); err != nil {
		t.Fatal(err)
	}
}

func (w *rawWS) recv(t *testing.T) map[string]any {
	t.Helper()
	_ = w.nc.SetReadDeadline(time.Now().Add(3 * time.Second))
	m, err := w.next()
	if err != nil {
		t.Fatalf("no answer: %v", err)
	}
	return m
}

// next reads one frame and may be called outside the goroutine of the test.
func (w *rawWS) next() (map[string]any, error) {
	var h [2]byte
	if _, err := io.ReadFull(w.br, h[:]); err != nil {
		return nil, err
	}
	n := uint64(h[1] & 0x7f)
	if n >= 126 {
		b := make([]byte, 8)
		if n == 126 {
			b = b[:2]
		}
		if _, err := io.ReadFull(w.br, b); err != nil {
			return nil, err
		}
		n = 0
		for _, x := range b {
			n = n<<8 | uint64(x)
		}
	}
	p := make([]byte, n)
	if _, err := io.ReadFull(w.br, p); err != nil {
		return nil, err
	}
	var m map[string]any
	if err := json.Unmarshal(p, &m); err != nil {
		return nil, fmt.Errorf("answer %q: %v", p, err)
	}
	return m, nil
}

func TestBadRequestIsAnswered(t *testing.T) {
	s := &server{}
	ts := httptest.NewServer(http.HandlerFunc(s.serveWS))
	defer ts.Close()
	ws := dialRaw(t, ts.URL)

	cases := []struct {
		name, msg string
		id        any // nil: the id cannot be read, the answer has none
	}{
		{"wrong field type", `{"id":7,"op":"open","path":42}`, float64(7)},
		{"wrong id type", `{"id":"7","op":"open"}`, nil},
		{"broken json", `{"id":8,"op":"open"`, nil},
		{"not an object", `[1,2]`, nil},
		{"null id", `{"id":null,"op":"open","path":42}`, nil},
		{"fractional id", `{"id":1.5,"op":"open","path":42}`, nil},
		{"id out of range", `{"id":99999999999999999999,"op":"open"}`, nil},
		{"array id", `{"id":[],"op":"open"}`, nil},
		{"negative id", `{"id":-3,"op":"open","path":42}`, float64(-3)},
	}
	for _, c := range cases {
		ws.send(t, c.msg)
		res := ws.recv(t)
		if res["ok"] != false || res["err"] != "bad request" {
			t.Errorf("%s: answer %v, want ok:false err:bad request", c.name, res)
		}
		if res["id"] != c.id {
			t.Errorf("%s: id %v, want %v", c.name, res["id"], c.id)
		}
	}
	// the socket goes on: a good request after them is answered with its id
	// (a boot stamp of another run keeps hello off the session, which this bare server lacks)
	ws.send(t, `{"id":9,"op":"hello","boot":"another run"}`)
	if res := ws.recv(t); res["id"] != float64(9) || res["ok"] != true || res["v"] != float64(serverVer) {
		t.Errorf("hello after bad requests: %v", res)
	}
}
