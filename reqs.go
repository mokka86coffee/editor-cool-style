package main

// The window of requests: what is kept and the commands of the socket. A project has requests of its own, in
// ~/.beacon/requests/<key>.json: an array of one object {v, items: [{id, name, method, url, body, headers, insecure}],
// last}, the key is that of its tasks (tasksKey). The logins of the sites (cookies, tokens) are one list for all the
// projects of the machine beacon was started on: sites [{origin, headers}] in ~/.beacon/requests.json. The page knows
// nothing of the two: it reads and writes {v, sites, items, last}. The common file may hold items and last too, from
// when the requests were one list: a project with no file of its own yet is shown those, and they are never taken out.
// Locally the page uses ops reqs/reqssave; under 'beacon ssh <host>' the far server refuses both and the local beacon
// ssh process answers POST /reqs from the same files (keptHTTP), the key made of the host and the page's folder.
// reqcurl, reqsend and reqstop work on the far server as here: the request leaves from the machine the code is on,
// and its values are there only in memory. Nothing of a request goes to the log.

import (
	"context"
	"encoding/json"
	"os"
	"path/filepath"
	"sync"
)

const (
	// errReqsFar is the answer of the far server of beacon ssh: the requests are kept where beacon ssh runs.
	errReqsFar = "requests are kept on the machine beacon ssh runs on"
	errReqBusy = "запрос уже идёт"
)

// reqsMu: the common file is read, changed and written by the sockets one at a time.
var reqsMu sync.Mutex

// reqsKept is the one object of a kept file, or of what the page sends; its parts stay as they came.
type reqsKept struct {
	V     json.RawMessage   `json:"v,omitempty"`
	Sites []json.RawMessage `json:"sites,omitempty"`
	Items json.RawMessage   `json:"items,omitempty"`
	Last  json.RawMessage   `json:"last,omitempty"`
}

// reqsFiles are the common file and that of the project key; "" when there is no home folder.
func reqsFiles(key string) (common, own string) {
	d := beaconDir()
	if d == "" {
		return "", ""
	}
	return filepath.Join(d, "requests.json"), filepath.Join(d, "requests", key)
}

// reqsGet answers op "reqs": the project's requests with the logins of all sites, and whether anything is kept (has).
func (s *server) reqsGet(root string) map[string]any {
	if s.far {
		return fail(errReqsFar)
	}
	return reqsRead(tasksKey("", root))
}

// reqsSave answers op "reqssave": r.Items replaces the project's requests and brings the logins of their sites.
func (s *server) reqsSave(r *request, root string) map[string]any {
	if s.far {
		return fail(errReqsFar)
	}
	return s.reqsWrite(tasksKey("", root), r.Items)
}

// reqsParse takes an array of one object with a list of sites, if any.
func reqsParse(b []byte) (k reqsKept, ok bool) {
	all := keptParse(b)
	ok = len(all) == 1 && json.Unmarshal(all[0], &k) == nil
	return k, ok
}

// reqsLoad reads a kept file; err: it is not there or cannot be read; !ok: it is no list (edited by hand).
func reqsLoad(p string) (k reqsKept, ok bool, err error) {
	b, err := os.ReadFile(p)
	if err != nil {
		return k, false, err
	}
	k, ok = reqsParse(b)
	return k, ok, nil
}

func reqsRead(key string) map[string]any {
	common, own := reqsFiles(key)
	reqsMu.Lock()
	k, _, err := reqsLoad(common)
	mine, _, errOwn := reqsLoad(own)
	reqsMu.Unlock()
	if !os.IsNotExist(errOwn) {
		k.V, k.Items, k.Last = mine.V, mine.Items, mine.Last
	}
	has := !os.IsNotExist(err) || !os.IsNotExist(errOwn)
	items := []json.RawMessage{}
	if b, err := json.Marshal(k); err == nil && string(b) != "{}" {
		items = append(items, b)
	}
	return map[string]any{"ok": true, "items": items, "has": has}
}

// reqsWrite keeps what the page sent: the requests in the project's file, then the logins in the common one.
func (s *server) reqsWrite(key string, raw json.RawMessage) map[string]any {
	k, ok := reqsParse(raw)
	if !ok {
		return fail("bad requests")
	}
	common, own := reqsFiles(key)
	reqsMu.Lock()
	defer reqsMu.Unlock()
	sites := k.Sites
	k.Sites = nil
	if _, ok, err := reqsLoad(own); err == nil && !ok {
		reqsAside(own)
	}
	if a := s.reqsPut(own, k); a["ok"] != true {
		return a
	}
	was, ok, err := reqsLoad(common)
	if err != nil && !os.IsNotExist(err) {
		return fail("write failed") // there, but not to be read: not written over
	}
	now := reqsSites(was.Sites, sites)
	a, _ := json.Marshal(was.Sites)
	if b, _ := json.Marshal(now); string(a) == string(b) {
		return map[string]any{"ok": true} // also when there is nothing to keep and no file, or a broken one
	}
	if err == nil && !ok {
		reqsAside(common)
	}
	if was.V == nil {
		was.V = json.RawMessage("1")
	}
	was.Sites = now
	return s.reqsPut(common, was)
}

func (s *server) reqsPut(p string, k reqsKept) map[string]any {
	b, _ := json.Marshal([]reqsKept{k})
	dir := ""
	if p != "" {
		dir = filepath.Dir(p)
	}
	return s.keptWrite(dir, p, b, "requests")
}

// reqsAside puts a file that is no list aside as <file>.bad, as with the coins; it may hold a login, so it is closed
// to others like the list itself.
func reqsAside(p string) {
	if os.Rename(p, p+".bad") == nil {
		_ = os.Chmod(p+".bad", 0o600)
	}
}

// reqsSites are the logins to keep: those sent take the place of the ones of the same site, those not sent stay (the
// page sends only what its own requests need). A login goes only when it is sent empty: the owner cleared it.
func reqsSites(was, sent []json.RawMessage) []json.RawMessage {
	fresh := map[string]json.RawMessage{}
	for _, s := range sent {
		o, _ := reqsOrigin(s)
		fresh[o] = s
	}
	var out []json.RawMessage
	for _, s := range append(append([]json.RawMessage{}, was...), sent...) {
		o, _ := reqsOrigin(s)
		if f, ok := fresh[o]; ok {
			s = f
			fresh[o] = nil // it has its place
		}
		if s == nil {
			continue
		}
		if _, empty := reqsOrigin(s); !empty {
			out = append(out, s)
		}
	}
	return out
}

// reqsOrigin is the origin of a kept login; empty: it has no headers left.
func reqsOrigin(site json.RawMessage) (origin string, empty bool) {
	var s struct {
		Origin  string            `json:"origin"`
		Headers []json.RawMessage `json:"headers"`
	}
	err := json.Unmarshal(site, &s)
	return s.Origin, err == nil && len(s.Headers) == 0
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
