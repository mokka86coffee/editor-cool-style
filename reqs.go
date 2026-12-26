package main

// The window of requests: what is kept and the commands of the socket. The requests and the logins of their sites
// (cookies, tokens) are one list for the machine beacon was started on: ~/.beacon/requests.json (kept.go), an array
// of one object {v, sites: [{origin, headers}], items: [{id, name, method, url, body, headers, insecure}], last},
// put together by the page. Locally the page reads and writes it with ops reqs/reqssave; under 'beacon ssh <host>'
// the far server refuses both and the local beacon ssh process answers POST /reqs from the same file (keptHTTP).
// reqcurl, reqsend and reqstop work on the far server as here: the request leaves from the machine the code is on,
// and its values are there only in memory. Nothing of a request goes to the log.

import (
	"context"
	"encoding/json"
	"os"
	"path/filepath"
)

const (
	// errReqsFar is the answer of the far server of beacon ssh: the requests are kept where beacon ssh runs.
	errReqsFar = "requests are kept on the machine beacon ssh runs on"
	errReqBusy = "запрос уже идёт"
)

// reqsFile is ~/.beacon/requests.json; "" when there is no home folder.
func reqsFile() string {
	if d := beaconDir(); d != "" {
		return filepath.Join(d, "requests.json")
	}
	return ""
}

// reqsGet answers op "reqs": the list, and whether the file is there (has).
func (s *server) reqsGet() map[string]any {
	if s.far {
		return fail(errReqsFar)
	}
	return reqsRead()
}

// reqsSave answers op "reqssave": r.Items replaces the list.
func (s *server) reqsSave(r *request) map[string]any {
	if s.far {
		return fail(errReqsFar)
	}
	return s.reqsWrite(r.Items)
}

func reqsRead() map[string]any {
	items, has := keptRead(reqsFile())
	return map[string]any{"ok": true, "items": items, "has": has}
}

// reqsWrite replaces the list. A file that is no list (edited by hand) is put aside as requests.json.bad first, as
// with the coins; it may hold a login, so it is closed to others like the list itself.
func (s *server) reqsWrite(raw json.RawMessage) map[string]any {
	if p := reqsFile(); p != "" && keptParse(raw) != nil {
		if b, err := os.ReadFile(p); err == nil && keptParse(b) == nil && os.Rename(p, p+".bad") == nil {
			_ = os.Chmod(p+".bad", 0o600)
		}
	}
	return s.keptWrite(beaconDir(), reqsFile(), raw, "requests")
}

// opReqCurl answers op "reqcurl": the parts of the pasted command (reqcurl.go). It keeps nothing: the page puts
// them into the list.
func opReqCurl(r *request) map[string]any {
	q, ok := reqParse(r.Text)
	if !ok {
		return fail("nocurl")
	}
	return map[string]any{"ok": true, "method": q.Method, "url": q.URL, "origin": q.Origin, "own": q.Own, "login": q.Login, "body": q.Body, "insecure": q.Insecure}
}

// opReqSend answers op "reqsend" with what came back (reqsend.go). One request at a time on a socket. A stop or the
// end of the socket that came after the request was read, even before this has begun, counts (reqGen).
func opReqSend(c *conn, r *request) map[string]any {
	var q reqQuery
	if json.Unmarshal(r.Data, &q) != nil {
		return fail("bad request")
	}
	ctx, cancel := context.WithCancel(context.Background())
	defer cancel()
	c.mu.Lock()
	switch {
	case c.reqGen != r.reqGen:
		c.mu.Unlock()
		return map[string]any{"ok": true, "stopped": true}
	case c.reqStop != nil:
		c.mu.Unlock()
		return fail(errReqBusy)
	}
	c.reqStop = cancel
	c.mu.Unlock()
	defer func() {
		c.mu.Lock()
		if c.reqGen == r.reqGen { // after a stop reqStop is of a newer request
			c.reqStop = nil
		}
		c.mu.Unlock()
	}()
	return reqRun(ctx, q)
}

// stopReq ends the request in progress, if any: op "reqstop", and the end of the socket.
func (c *conn) stopReq() {
	c.mu.Lock()
	stop := c.reqStop
	c.reqStop = nil
	c.reqGen++
	c.mu.Unlock()
	if stop != nil {
		stop()
	}
}
