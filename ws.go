// A hand-written WebSocket (RFC 6455), just enough for one trusted local page.
package main

import (
	"bufio"
	"crypto/sha1"
	"encoding/base64"
	"encoding/binary"
	"encoding/json"
	"errors"
	"fmt"
	"io"
	"log"
	"net"
	"net/http"
	"runtime/debug"
	"strings"
	"sync"
	"time"
)

// ---------- websocket (RFC 6455), just enough for one trusted local page ----------

type conn struct {
	srv   *server
	rw    *bufio.ReadWriter
	nc    net.Conn
	wmu   sync.Mutex
	shut  bool // the close frame has gone out, nothing may follow it; under wmu
	mu    sync.Mutex
	watch map[string]watched // rel path -> the folder it was opened in and the mtime the page knows

	watchBusy bool // events about the open files are on their way out (watch.go); under mu
	watchMiss bool // a check passed this socket over meanwhile
	repoBusy  bool // the same two for the event "repo" (repo.go)
	repoMiss  bool

	liveStop func() // stops the live run in progress, if any
	liveSeq  int64

	fmtStop func() // stops the formatter in progress, if any
	fmtSeq  int64

	reqStop func() // stops the request of the requests window in progress, if any (reqs.go)
	reqGen  int64  // how many times stopReq was called

	termStop   func()        // stops the terminal command in progress, if any
	commitStop func()        // the same for a commit
	commitDir  string        // where the waiting git editor looks for the message
	commitWake chan struct{} // the message or the cancel is given: git goes on, its trace2 file is read again (gitPrep)
	prepOn     chan struct{} // a gitPrep is at work, closed when it is over (prepHold)
	prepGen    int64         // commitGen when the last gitPrep began: another value now means it was cancelled
	termSeq    int64
	termGen    int64 // how many times stopTerm was called
	commitGen  int64 // the same for stopCommit
	termRoot   string
	termCwd    string
	live       shellSlot // the live shell (termlink.go)

	dmu      sync.Mutex
	writeMax time.Duration // how long a frame may take; 0: no limit, below 0: the socket is on its last ones (evict)
}

// limitWrites sets a time limit for every frame from now on.
func (c *conn) limitWrites(d time.Duration) {
	c.dmu.Lock()
	defer c.dmu.Unlock()
	if c.writeMax == 0 {
		c.writeMax = d
	}
}

// lastWrites gives the socket d for all it still has to send.
func (c *conn) lastWrites(d time.Duration) {
	c.dmu.Lock()
	defer c.dmu.Unlock()
	c.writeMax = -1
	_ = c.nc.SetWriteDeadline(time.Now().Add(d))
}

func (s *server) serveWS(w http.ResponseWriter, r *http.Request) {
	key := r.Header.Get("Sec-WebSocket-Key")
	hj, ok := w.(http.Hijacker)
	if key == "" || !ok || !strings.EqualFold(r.Header.Get("Upgrade"), "websocket") {
		http.Error(w, "websocket expected", http.StatusBadRequest)
		return
	}
	nc, rw, err := hj.Hijack()
	if err != nil {
		return
	}
	defer nc.Close()
	sum := sha1.Sum([]byte(key + "258EAFA5-E914-47DA-95CA-C5AB0DC85B11"))
	fmt.Fprintf(rw, "HTTP/1.1 101 Switching Protocols\r\nUpgrade: websocket\r\nConnection: Upgrade\r\nSec-WebSocket-Accept: %s\r\n\r\n", base64.StdEncoding.EncodeToString(sum[:]))
	if rw.Flush() != nil {
		return
	}
	c := &conn{srv: s, rw: rw, nc: nc, watch: map[string]watched{}}
	defer s.leave(c)
	defer c.stopLive()
	defer c.stopFmt()
	defer c.stopReq()
	defer c.closeShell()
	defer c.stopTerm()
	defer c.commitCancel()
	for {
		msg, err := c.read()
		if err != nil {
			return
		}
		var req request
		if json.Unmarshal(msg, &req) != nil {
			if c.send(badRequest(msg)) != nil {
				return
			}
			continue
		}
		c.mu.Lock() // here, in the order of arrival, not in the goroutine of a slow op
		req.gen, req.reqGen = [2]int64{c.termGen, c.commitGen}, c.reqGen
		c.mu.Unlock()
		if commands[req.Op].turn == beside { // must not hold up what is asked next on this connection: a fetch can wait on the network for most of a minute
			go func(req request) {
				res := safeAnswer(req.Op, func() map[string]any { return s.handle(c, &req) })
				res["id"] = req.ID
				_ = c.send(res)
			}(req)
			continue
		}
		res := safeAnswer(req.Op, func() map[string]any { return s.handle(c, &req) })
		res["id"] = req.ID
		if c.send(res) != nil {
			return
		}
	}
}

// badRequest answers a message that does not decode into a request (broken
// JSON, a field of the wrong type) without running it. The answer carries the
// message's id when that alone can be read as a number, so the page's waiting
// call ends; otherwise it has no id.
func badRequest(msg []byte) map[string]any {
	res := fail("bad request")
	var head struct {
		ID json.RawMessage `json:"id"`
	}
	var id int64
	if json.Unmarshal(msg, &head) == nil && string(head.ID) != "null" && json.Unmarshal(head.ID, &id) == nil {
		res["id"] = id
	}
	return res
}

// safeAnswer runs the handler of one request. A panic in it ends only that
// request: it is written to the log with its stack and answered with
// "internal error"; the server and the socket go on. Locks in the handlers
// are held only over assignments and map operations, so none is left held.
func safeAnswer(op string, h func() map[string]any) (res map[string]any) {
	defer func() {
		if p := recover(); p != nil {
			log.Printf("panic in %q: %v\n%s", op, p, debug.Stack())
			res = fail("internal error")
		}
	}()
	return h()
}

// read returns the next complete text message, answering pings on the way.
func (c *conn) read() ([]byte, error) {
	var msg []byte
	for {
		var h [2]byte
		if _, err := io.ReadFull(c.rw, h[:]); err != nil {
			return nil, err
		}
		fin, op, masked, n := h[0]&0x80 != 0, h[0]&0x0f, h[1]&0x80 != 0, uint64(h[1]&0x7f)
		switch n {
		case 126:
			var b [2]byte
			if _, err := io.ReadFull(c.rw, b[:]); err != nil {
				return nil, err
			}
			n = uint64(binary.BigEndian.Uint16(b[:]))
		case 127:
			var b [8]byte
			if _, err := io.ReadFull(c.rw, b[:]); err != nil {
				return nil, err
			}
			n = binary.BigEndian.Uint64(b[:])
		}
		if !masked || n > maxFrame || uint64(len(msg))+n > maxFrame {
			return nil, errors.New("bad frame")
		}
		var mask [4]byte
		if _, err := io.ReadFull(c.rw, mask[:]); err != nil {
			return nil, err
		}
		p := make([]byte, n)
		if _, err := io.ReadFull(c.rw, p); err != nil {
			return nil, err
		}
		for i := range p {
			p[i] ^= mask[i&3]
		}
		switch op {
		case 8: // close
			_ = c.frame(8, nil)
			return nil, io.EOF
		case 9: // ping
			if err := c.frame(10, p); err != nil {
				return nil, err
			}
		case 10: // pong
		case 0, 1, 2:
			msg = append(msg, p...)
			if fin {
				return msg, nil
			}
		}
	}
}

func (c *conn) frame(op byte, p []byte) error {
	c.wmu.Lock()
	defer c.wmu.Unlock()
	if c.shut { // a slow answer or the end of what ran is late
		return net.ErrClosed
	}
	c.shut = op == 8
	c.dmu.Lock()
	if c.writeMax > 0 && c.nc != nil {
		_ = c.nc.SetWriteDeadline(time.Now().Add(c.writeMax))
	}
	c.dmu.Unlock()
	h := []byte{0x80 | op}
	switch n := len(p); {
	case n < 126:
		h = append(h, byte(n))
	case n < 1<<16:
		h = append(h, 126, byte(n>>8), byte(n))
	default:
		h = append(h, 127)
		h = binary.BigEndian.AppendUint64(h, uint64(n))
	}
	if _, err := c.rw.Write(h); err != nil {
		return err
	}
	if _, err := c.rw.Write(p); err != nil {
		return err
	}
	return c.rw.Flush()
}

func (c *conn) send(v any) error {
	b, err := json.Marshal(v)
	if err != nil {
		return err
	}
	return c.frame(1, b)
}
