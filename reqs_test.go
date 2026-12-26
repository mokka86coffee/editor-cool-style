package main

import (
	"encoding/json"
	"io"
	"net/http"
	"net/http/httptest"
	"net/url"
	"os"
	"path/filepath"
	"reflect"
	"runtime"
	"strings"
	"testing"
	"time"
)

// The commands of the requests window, asked as the page asks them: through the table of commands or a socket.
// The home folder is a temporary one, the sites are servers of the test on 127.0.0.1, all values are made up.

func reqsHome(t *testing.T) (file string) {
	t.Helper()
	home := t.TempDir()
	t.Setenv("HOME", home)
	t.Setenv("USERPROFILE", home)
	return filepath.Join(home, ".beacon", "requests.json")
}

// reqsAsk sends commands to a server, near or far, past the socket.
func reqsAsk(far bool) func(r request) map[string]any {
	s := &server{far: far}
	c := &conn{srv: s}
	s.sesConns = map[*conn]bool{c: true}
	return func(r request) map[string]any { return s.handle(c, &r) }
}

const reqsSet = `[{"v":1,"sites":[{"origin":"https://api.example.test","headers":[["Cookie","demo-value-not-real"]]}],` +
	`"items":[{"id":"a","name":"orders","method":"POST","url":"https://api.example.test/v1/orders","body":"{\n  \"id\": 1042\n}","headers":[["Accept","x/y"]],"insecure":false}],"last":"a"}]`

func TestReqsKept(t *testing.T) {
	p := reqsHome(t)
	ask := reqsAsk(false)
	if r := ask(request{Op: "reqs"}); r["ok"] != true || r["has"] != false || len(r["items"].([]json.RawMessage)) != 0 {
		t.Fatalf("no file yet: %v", r)
	}
	for _, bad := range []string{`{}`, `[1]`, `null`} {
		if r := ask(request{Op: "reqssave", Items: json.RawMessage(bad)}); r["ok"] == true {
			t.Fatalf("%s saved: %v", bad, r)
		}
	}
	if r := ask(request{Op: "reqssave", Items: json.RawMessage(reqsSet)}); r["ok"] != true {
		t.Fatalf("save: %v", r)
	}
	if b, err := os.ReadFile(p); err != nil || string(b) != reqsSet {
		t.Fatalf("kept as sent: %s %v", b, err)
	}
	if runtime.GOOS != "windows" {
		fi, _ := os.Stat(p)
		di, _ := os.Stat(filepath.Dir(p))
		if fi.Mode().Perm() != 0o600 || di.Mode().Perm() != 0o700 {
			t.Fatalf("modes: file %v, folder %v", fi.Mode(), di.Mode())
		}
	}
	r := reqsAsk(false)(request{Op: "reqs"})
	if it := r["items"].([]json.RawMessage); r["has"] != true || len(it) != 1 || "["+string(it[0])+"]" != reqsSet {
		t.Fatalf("read: %v", r)
	}
	if ents, _ := os.ReadDir(filepath.Dir(p)); len(ents) != 1 {
		t.Fatalf("more than the one file: %v", ents)
	}
}

// A file that is no list is put aside before the page's list replaces it, still closed to others.
func TestReqsBroken(t *testing.T) {
	p := reqsHome(t)
	if err := os.Mkdir(filepath.Dir(p), 0o700); err != nil {
		t.Fatal(err)
	}
	put(t, p, `[{"v":1`)
	if r := reqsAsk(false)(request{Op: "reqssave", Items: json.RawMessage(reqsSet)}); r["ok"] != true {
		t.Fatalf("save: %v", r)
	}
	if b, _ := os.ReadFile(p + ".bad"); string(b) != `[{"v":1` {
		t.Fatalf("the broken file: %q", b)
	}
	if fi, err := os.Stat(p + ".bad"); runtime.GOOS != "windows" && (err != nil || fi.Mode().Perm() != 0o600) {
		t.Fatalf("the broken file is open to others: %v %v", fi, err)
	}
}

type reqsKeep struct {
	V     int              `json:"v"`
	Sites []reqsSite       `json:"sites"`
	Items []map[string]any `json:"items"`
	Last  string           `json:"last"`
}

type reqsSite struct {
	Origin  string      `json:"origin"`
	Headers [][2]string `json:"headers"`
}

// The way of a pasted cURL, with the part of the page (it puts the parts into the list) played by the test:
// reqcurl, reqssave, reqs. A fresh cURL of the same site gives the same origin, so its login takes the place of
// the old one, and the requests kept before stay as they were.
func TestReqsCurlKept(t *testing.T) {
	reqsHome(t)
	ask := reqsAsk(false)
	paste := func(k reqsKeep, id, text string) reqsKeep {
		t.Helper()
		b, _ := json.Marshal(ask(request{Op: "reqcurl", Text: text}))
		var q struct {
			OK bool `json:"ok"`
			reqParsed
		}
		if json.Unmarshal(b, &q) != nil || !q.OK {
			t.Fatalf("reqcurl: %s", b)
		}
		site := reqsSite{q.Origin, q.Login}
		found := false
		for i := range k.Sites {
			if k.Sites[i].Origin == q.Origin {
				k.Sites[i], found = site, true
			}
		}
		if !found {
			k.Sites = append(k.Sites, site)
		}
		k.V, k.Last = 1, id
		k.Items = append([]map[string]any{{"id": id, "name": id, "method": q.Method, "url": q.URL, "body": q.Body, "headers": q.Own, "insecure": q.Insecure}}, k.Items...)
		set, _ := json.Marshal([]reqsKeep{k})
		if r := ask(request{Op: "reqssave", Items: set}); r["ok"] != true {
			t.Fatalf("save: %v", r)
		}
		var back []reqsKeep
		got, _ := json.Marshal(ask(request{Op: "reqs"})["items"])
		if json.Unmarshal(got, &back) != nil || len(back) != 1 {
			t.Fatalf("read: %s", got)
		}
		return back[0]
	}
	one := paste(reqsKeep{}, "one", `curl 'https://api.example.test/v1/a' -H 'Accept: x/y' -b 's=old-not-real' --data-raw '{"n": 1}'`)
	first, _ := json.Marshal(one.Items[0])
	if want := `{"body":"{\"n\": 1}","headers":[["Accept","x/y"]],"id":"one","insecure":false,"method":"POST","name":"one","url":"https://api.example.test/v1/a"}`; string(first) != want {
		t.Fatalf("got  %s\nwant %s", first, want)
	}
	two := paste(one, "two", `curl 'https://API.example.test:443/v1/b' -b 's=`+reqDemo+`'`)
	if want := []reqsSite{{"https://api.example.test", [][2]string{{"Cookie", "s=" + reqDemo}}}}; !reflect.DeepEqual(two.Sites, want) {
		t.Fatalf("one login for the site, the fresh one: %v", two.Sites)
	}
	if again, _ := json.Marshal(two.Items[1]); len(two.Items) != 2 || string(again) != string(first) {
		t.Fatalf("the first request changed: %s", again)
	}
	if r := ask(request{Op: "reqcurl", Text: "wget " + reqDemo}); !reflect.DeepEqual(r, map[string]any{"ok": false, "err": "nocurl"}) {
		t.Fatalf("not a cURL: %v", r)
	}
}

// Under beacon ssh the far server takes a cURL apart and sends, but keeps nothing: not a file, not a folder in
// its home. The local beacon ssh process answers POST /reqs itself, and the values do not go to the far server.
func TestReqsFar(t *testing.T) {
	reqTestCurl(t) // before reqsHome: it sets a home of its own
	p := reqsHome(t)
	tmp := t.TempDir()
	for _, k := range []string{"TMPDIR", "TMP", "TEMP"} {
		t.Setenv(k, tmp)
	}
	far := reqsAsk(true)
	site := reqTestServer(t, func(w http.ResponseWriter, r *http.Request) {
		w.Header().Set("Set-Cookie", "s="+reqDemo)
		b, _ := io.ReadAll(r.Body)
		_, _ = io.WriteString(w, r.Header.Get("Cookie")+" "+string(b))
	})
	for _, r := range []request{{Op: "reqs"}, {Op: "reqssave", Items: json.RawMessage(reqsSet)}} {
		if a := far(r); a["ok"] != false || a["err"] != errReqsFar {
			t.Fatalf("far %s: %v", r.Op, a)
		}
	}
	if r := far(request{Op: "reqcurl", Text: "curl http://api.example.test/ -b s=" + reqDemo}); r["ok"] != true || r["origin"] != "http://api.example.test" {
		t.Fatalf("far reqcurl: %v", r)
	}
	data, _ := json.Marshal(reqQuery{Method: "POST", URL: site.URL, Headers: [][2]string{{"Cookie", reqDemo}}, Body: "x"})
	if r := far(request{Op: "reqsend", Data: data}); r["status"] != 200 || r["body"] != reqDemo+" x" {
		t.Fatalf("far reqsend: %v", r)
	}
	for _, d := range []string{filepath.Dir(filepath.Dir(p)), tmp} {
		if ents, err := os.ReadDir(d); err != nil || len(ents) != 0 {
			t.Fatalf("left on the far machine: %v %v", ents, err)
		}
	}

	hits := 0
	back := httptest.NewServer(http.HandlerFunc(func(w http.ResponseWriter, r *http.Request) { hits++ }))
	defer back.Close()
	u, _ := url.Parse(back.URL)
	front := sshFront(4321, "win", u, func() string { return "abc" })
	do := func(body, cookie string) *httptest.ResponseRecorder {
		r := httptest.NewRequest(http.MethodPost, "http://127.0.0.1:4321/reqs", strings.NewReader(body))
		r.Header.Set("Origin", "http://127.0.0.1:4321")
		r.AddCookie(&http.Cookie{Name: "beacon4321", Value: cookie})
		w := httptest.NewRecorder()
		front.ServeHTTP(w, r)
		return w
	}
	save := `{"op":"reqssave","items":` + reqsSet + `}`
	if w := do(save, "nope"); w.Code != http.StatusForbidden {
		t.Fatalf("wrong cookie: %d", w.Code)
	}
	if w := do(`{"op":"coins"}`, "abc"); !strings.Contains(w.Body.String(), `"ok":false`) {
		t.Fatalf("an op of the coins on /reqs: %s", w.Body)
	}
	if w := do(save, "abc"); w.Code != http.StatusOK || !strings.Contains(w.Body.String(), `"ok":true`) {
		t.Fatalf("save: %d %s", w.Code, w.Body)
	}
	if b, _ := os.ReadFile(p); string(b) != reqsSet {
		t.Fatalf("kept here: %s", b)
	}
	if w := do(`{"op":"reqs"}`, "abc"); !strings.Contains(w.Body.String(), reqDemo) || !strings.Contains(w.Body.String(), `"has":true`) {
		t.Fatalf("read: %s", w.Body)
	}
	if hits != 0 {
		t.Fatalf("the list went to the far server: %d", hits)
	}
}

// Over a real socket: an answer; one request at a time; stop ends the one that runs and the next one goes; the
// socket closed or taken over by another tab ends it, too. The site sees that curl is gone.
func TestReqsStop(t *testing.T) {
	reqTestCurl(t)
	reqsHome(t)
	came, left := make(chan bool, 9), make(chan bool, 9)
	site := reqTestServer(t, func(w http.ResponseWriter, r *http.Request) {
		if r.URL.Path != "/slow" {
			w.WriteHeader(422)
			_, _ = io.WriteString(w, `{"n": 1}`)
			return
		}
		came <- true
		<-r.Context().Done()
		left <- true
	})
	t.Cleanup(site.CloseClientConnections) // before site.Close: a curl left behind must fail the test, not hold it up
	wait := func(what string, ch chan bool) {
		t.Helper()
		select {
		case <-ch:
		case <-time.After(5 * time.Second):
			t.Fatalf("waited for: %s", what)
		}
	}
	s := &server{root: t.TempDir()}
	ts := httptest.NewServer(http.HandlerFunc(s.serveWS))
	defer ts.Close()
	id := 0.0
	send := func(ws *rawWS, m map[string]any) float64 {
		id++
		m["id"], m["root"] = id, s.display(s.root)
		b, _ := json.Marshal(m)
		ws.send(t, string(b))
		return id
	}
	answer := func(ws *rawWS, id float64) map[string]any { // events and other answers are passed over
		t.Helper()
		for {
			if m := ws.recv(t); m["id"] == id {
				return m
			}
		}
	}
	enter := func(sid string, take bool) *rawWS {
		t.Helper()
		ws := dialRaw(t, ts.URL)
		if r := answer(ws, send(ws, map[string]any{"op": "hello", "sid": sid, "take": take})); r["busy"] != false {
			t.Fatalf("hello: %v", r)
		}
		return ws
	}
	req := func(path string) map[string]any {
		return map[string]any{"op": "reqsend", "data": map[string]any{"method": "GET", "url": site.URL + path, "headers": [][2]string{{"Cookie", reqDemo}}}}
	}

	ws := enter("one", false)
	if r := answer(ws, send(ws, req("/"))); r["ok"] != true || r["status"] != 422.0 || r["body"] != `{"n": 1}` {
		t.Fatalf("answer: %v", r)
	}
	if r := answer(ws, send(ws, map[string]any{"op": "reqstop"})); r["ok"] != true {
		t.Fatalf("nothing to stop: %v", r)
	}
	slow := send(ws, req("/slow"))
	wait("the slow request", came)
	if r := answer(ws, send(ws, req("/"))); r["ok"] != false || r["err"] != errReqBusy {
		t.Fatalf("a second one meanwhile: %v", r)
	}
	start := time.Now()
	send(ws, map[string]any{"op": "reqstop"})
	if r := answer(ws, slow); r["stopped"] != true || time.Since(start) > 2*time.Second {
		t.Fatalf("stopped: %v after %v", r, time.Since(start))
	}
	wait("curl gone after stop", left)

	first := send(ws, req("/slow")) // stop right behind it, whether curl has started or not
	send(ws, map[string]any{"op": "reqstop"})
	if r := answer(ws, first); r["stopped"] != true {
		t.Fatalf("stopped at once: %v", r)
	}
	if r := answer(ws, send(ws, req("/"))); r["status"] != 422.0 {
		t.Fatalf("the next one after stop: %v", r)
	}
	for len(came) > 0 { // the one stopped at once may have reached the site
		<-came
		wait("curl gone after a stop at once", left)
	}

	send(ws, req("/slow"))
	wait("the request of the first tab", came)
	ws2 := enter("two", true)
	wait("curl gone after another tab took over", left)

	send(ws2, req("/slow"))
	wait("the request of the second tab", came)
	ws2.nc.Close()
	wait("curl gone after the socket closed", left)
}
