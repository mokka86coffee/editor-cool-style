package main

import (
	"bytes"
	"compress/gzip"
	"context"
	"fmt"
	"io"
	"log"
	"net/http"
	"net/http/httptest"
	"os"
	"os/exec"
	"path/filepath"
	"reflect"
	"runtime"
	"strings"
	"sync/atomic"
	"testing"
	"time"
)

// Every request here goes to a server of the test itself on 127.0.0.1; all values are made up.
const reqDemo = "demo-value-not-real"

// reqTestCurl skips the test on a machine without curl and keeps curl away
// from the settings of whoever runs the test: no ~/.curlrc, no proxy.
func reqTestCurl(t *testing.T) {
	t.Helper()
	if reqProg() == "" {
		t.Skip("no curl on this machine")
	}
	home := t.TempDir()
	for _, k := range []string{"HOME", "USERPROFILE", "APPDATA", "CURL_HOME", "XDG_CONFIG_HOME"} {
		t.Setenv(k, home)
	}
	t.Setenv("NO_PROXY", "*")
	t.Setenv("no_proxy", "*")
}

func reqTestServer(t *testing.T, h http.HandlerFunc) *httptest.Server {
	t.Helper()
	s := httptest.NewServer(h)
	t.Cleanup(s.Close)
	return s
}

func reqTestHeader(m map[string]any, name string) (all []string) {
	hs, _ := m["headers"].([][2]string)
	for _, h := range hs {
		if strings.EqualFold(h[0], name) {
			all = append(all, h[1])
		}
	}
	return
}

// The first check of all: the curl of this machine reads globoff, data-raw,
// head and the escapes from its standard input as reqConfig writes them.
// A raw listener shows the request byte for byte: order and case of the names.
func TestReqSendWire(t *testing.T) {
	reqTestCurl(t)
	got := make(chan string, 1)
	s := reqTestServer(t, func(w http.ResponseWriter, r *http.Request) {
		body, _ := io.ReadAll(r.Body)
		c, rw, err := w.(http.Hijacker).Hijack()
		if err != nil {
			t.Error(err)
			return
		}
		defer c.Close()
		got <- r.Method + " " + r.RequestURI + "\n" + string(body)
		rw.WriteString("HTTP/1.1 200 Fine\r\nX-lower-Case: a: b\r\nConnection: close\r\n\r\nok")
		rw.Flush()
	})
	body := "@/etc/hosts {\"a\": \"C:\\\\dir\",\r\n\t\"b\": \"Привет 'x'\"}\nurl = \"nope\"\n"
	m := reqRun(context.Background(), reqQuery{Method: "PUT", URL: s.URL + "/a[1]{b,c}?q=%3D", Body: body, Headers: [][2]string{{"Content-Type", "application/json"}}})
	if m["ok"] != true || m["status"] != 200 || m["proto"] != "HTTP/1.1" || m["body"] != "ok" || m["size"] != 2 {
		t.Fatalf("answer: %v", m)
	}
	if want := "PUT /a[1]{b,c}?q=%3D\n" + body; <-got != want {
		t.Fatalf("the request is not what was asked")
	}
	if h := m["headers"].([][2]string); h[0] != [2]string{"X-lower-Case", "a: b"} {
		t.Fatalf("headers: %v", h)
	}
	if _, ok := m["ms"].(int64); !ok {
		t.Fatalf("ms: %T", m["ms"])
	}
}

func TestReqSendHeaderOrder(t *testing.T) {
	reqTestCurl(t)
	ln := reqTestRaw(t, "HTTP/1.1 204 No Content\r\n\r\n")
	m := reqRun(context.Background(), reqQuery{Method: "GET", URL: "http://" + ln.addr + "/", Headers: [][2]string{
		{"X-zeta", "1"}, {"Cookie", "a=" + reqDemo + "; b=\"q\\w\""}, {"sessionData", "я"}, {"X-Empty", ""}, {"Accept", "x/y"},
		{"X-Split", "one\"\r\nurl = \"http://127.0.0.1:1/\"\nX-Added: 1"},
		{"@/etc/hosts", "no"}, {"", "no"}, {"Bad Name", "no"},
	}})
	if m["status"] != 204 || m["body"] != "" {
		t.Fatalf("answer: %v", m)
	}
	lines := strings.Split(strings.TrimSpace(<-ln.got), "\r\n")
	var own []string
	for _, l := range lines[1:] {
		if !strings.HasPrefix(l, "Host:") && !strings.HasPrefix(l, "User-Agent:") {
			own = append(own, strings.TrimSpace(l))
		}
	}
	want := []string{"X-zeta: 1", "Cookie: a=" + reqDemo + "; b=\"q\\w\"", "sessionData: я", "X-Empty:", "Accept: x/y",
		`X-Split: one"  url = "http://127.0.0.1:1/" X-Added: 1`}
	// curl writes a header that replaces its own (Accept) in its own place: compared apart from the order of the rest
	drop := func(in []string) (out []string) {
		for _, l := range in {
			if l != "Accept: x/y" {
				out = append(out, l)
			}
		}
		return
	}
	if !reflect.DeepEqual(drop(own), drop(want)) || len(own) != len(want) {
		t.Fatalf("got  %q\nwant %q", own, want)
	}
}

// The pair ["Name", ""] is Chrome's -H 'Name;': the site has to see the header, empty.
func TestReqSendEmptyHeader(t *testing.T) {
	reqTestCurl(t)
	s := reqTestServer(t, func(w http.ResponseWriter, r *http.Request) { fmt.Fprintf(w, "%q", r.Header["X-Empty"]) })
	if m := reqRun(context.Background(), reqQuery{URL: s.URL, Headers: [][2]string{{"X-Empty", ""}}}); m["body"] != `[""]` {
		t.Fatalf("%v", m)
	}
}

func TestReqSendHead(t *testing.T) {
	reqTestCurl(t)
	s := reqTestServer(t, func(w http.ResponseWriter, r *http.Request) {
		w.Header().Set("X-Method", r.Method)
		w.Header().Set("Content-Length", "500")
	})
	start := time.Now()
	m := reqRun(context.Background(), reqQuery{Method: "HEAD", URL: s.URL, Body: "ignored"})
	if m["status"] != 200 || m["body"] != "" || !reflect.DeepEqual(reqTestHeader(m, "x-method"), []string{"HEAD"}) || time.Since(start) > 5*time.Second {
		t.Fatalf("%v", m)
	}
}

// A redirect is shown, not followed; cookies are shown and not kept.
func TestReqSendRedirectCookies(t *testing.T) {
	reqTestCurl(t)
	var followed, cookies atomic.Int32
	s := reqTestServer(t, func(w http.ResponseWriter, r *http.Request) {
		if r.Header.Get("Cookie") != "" {
			cookies.Add(1)
		}
		if r.URL.Path == "/login" {
			followed.Add(1)
			return
		}
		w.Header().Add("Set-Cookie", "a="+reqDemo)
		w.Header().Add("Set-Cookie", "b=2; Path=/")
		http.Redirect(w, r, "/login", http.StatusFound)
	})
	for i := 0; i < 2; i++ {
		m := reqRun(context.Background(), reqQuery{URL: s.URL + "/x"})
		if m["status"] != 302 || !reflect.DeepEqual(reqTestHeader(m, "Location"), []string{"/login"}) ||
			!reflect.DeepEqual(reqTestHeader(m, "set-cookie"), []string{"a=" + reqDemo, "b=2; Path=/"}) {
			t.Fatalf("%v", m)
		}
	}
	if followed.Load() != 0 || cookies.Load() != 0 {
		t.Fatalf("followed %d, cookies sent %d", followed.Load(), cookies.Load())
	}
}

func TestReqSendContinue(t *testing.T) {
	reqTestCurl(t)
	s := reqTestServer(t, func(w http.ResponseWriter, r *http.Request) {
		b, _ := io.ReadAll(r.Body) // reading makes the server answer 100 Continue first
		w.WriteHeader(http.StatusCreated)
		w.Write(b)
	})
	m := reqRun(context.Background(), reqQuery{Method: "POST", URL: s.URL, Body: "тело", Headers: [][2]string{{"Expect", "100-continue"}}})
	if m["status"] != 201 || m["body"] != "тело" {
		t.Fatalf("%v", m)
	}
}

// Nothing asks for a packed answer, so it comes plain; one that comes packed all the same is "not text".
func TestReqSendGzip(t *testing.T) {
	reqTestCurl(t)
	s := reqTestServer(t, func(w http.ResponseWriter, r *http.Request) {
		if !strings.Contains(r.Header.Get("Accept-Encoding"), "gzip") {
			io.WriteString(w, "plain")
			return
		}
		w.Header().Set("Content-Encoding", "gzip")
		z := gzip.NewWriter(w)
		io.WriteString(z, "packed")
		z.Close()
	})
	if m := reqRun(context.Background(), reqQuery{URL: s.URL}); m["body"] != "plain" || m["bin"] != false {
		t.Fatalf("%v", m)
	}
	m := reqRun(context.Background(), reqQuery{URL: s.URL, Headers: [][2]string{{"Accept-Encoding", "gzip"}}})
	if m["bin"] != true || m["body"] != "" || m["size"].(int) == 0 || m["status"] != 200 {
		t.Fatalf("%v", m)
	}
}

func TestReqSendTLS(t *testing.T) {
	reqTestCurl(t)
	s := httptest.NewUnstartedServer(http.HandlerFunc(func(w http.ResponseWriter, r *http.Request) { io.WriteString(w, r.Proto) }))
	s.EnableHTTP2 = true
	s.Config.ErrorLog = log.New(io.Discard, "", 0) // the refused handshake
	s.StartTLS()
	defer s.Close()
	m := reqRun(context.Background(), reqQuery{URL: s.URL})
	if down, _ := m["down"].(string); m["ok"] != true || !strings.HasPrefix(down, "curl: (60)") {
		t.Fatalf("a certificate nobody signed: %v", m)
	}
	m = reqRun(context.Background(), reqQuery{URL: s.URL, Insecure: true})
	if m["status"] != 200 {
		t.Fatalf("insecure: %v", m)
	}
	if v, _ := exec.Command(reqProg(), "--version").Output(); !bytes.Contains(v, []byte("HTTP2")) {
		t.Skip("this curl has no HTTP/2")
	}
	if m["proto"] != "HTTP/2" || m["body"] != "HTTP/2.0" {
		t.Fatalf("h2: %v", m)
	}
}

// While a request runs, its process has the constant arguments and the
// environment of the server, with no value of the request in them; stop ends
// the process at once; nothing is logged.
func TestReqSendStopAndSecrets(t *testing.T) {
	reqTestCurl(t)
	var logged bytes.Buffer
	old := log.Writer()
	log.SetOutput(&logged)
	defer log.SetOutput(old)
	in := make(chan string, 1)
	s := reqTestServer(t, func(w http.ResponseWriter, r *http.Request) {
		io.Copy(io.Discard, r.Body) // net/http notices that curl is gone only after the body is read
		in <- r.Header.Get("Cookie")
		<-r.Context().Done()
	})
	ctx, cancel := context.WithCancel(context.Background())
	defer cancel()
	done := make(chan map[string]any, 1)
	go func() {
		done <- reqRun(ctx, reqQuery{Method: "POST", URL: s.URL + "/" + reqDemo, Body: reqDemo, Headers: [][2]string{{"Cookie", reqDemo}}})
	}()
	select {
	case c := <-in:
		if c != reqDemo {
			t.Fatalf("cookie: %q", c)
		}
	case m := <-done:
		t.Fatalf("ended early: %v", m)
	case <-time.After(10 * time.Second):
		t.Fatal("the request did not come")
	}
	var cmd *exec.Cmd
	for i := 0; i < 200 && cmd == nil; i++ { // startGroup lists it right after the start: the request may be here a moment before
		if i > 0 {
			time.Sleep(10 * time.Millisecond)
		}
		termLive.Range(func(k, _ any) bool {
			if c := k.(*exec.Cmd); len(c.Args) > 1 && reflect.DeepEqual(c.Args[1:], reqArgs()) {
				cmd = c
			}
			return cmd == nil
		})
	}
	if cmd == nil {
		t.Fatal("the running curl is not listed")
	}
	pid := cmd.Process.Pid
	addr := strings.TrimPrefix(s.URL, "http://")
	seen := strings.Join(cmd.Args, " ") + "\n" + strings.Join(cmd.Env, "\n")
	if runtime.GOOS != "windows" {
		out, err := exec.Command("ps", "-ww", "-o", "args=", "-p", fmt.Sprint(pid)).Output()
		if err != nil || !strings.HasSuffix(strings.TrimSpace(string(out)), strings.Join(reqArgs(), " ")) {
			t.Fatalf("ps: %q %v", out, err)
		}
		seen += string(out)
	}
	if strings.Contains(seen, reqDemo) || strings.Contains(seen, addr) {
		t.Fatal("a value of the request is in the arguments or the environment")
	}
	start := time.Now()
	cancel()
	m := <-done
	if !reflect.DeepEqual(m, map[string]any{"ok": true, "stopped": true}) || time.Since(start) > 2*time.Second {
		t.Fatalf("stop: %v after %v", m, time.Since(start))
	}
	if pidAlive(pid) {
		t.Fatal("curl is still there")
	}
	reqRun(context.Background(), reqQuery{URL: "http://127.0.0.1:1/" + reqDemo, Headers: [][2]string{{"Cookie", reqDemo}}})
	if logged.Len() != 0 {
		t.Fatalf("logged: %q", logged.String())
	}
}

func TestReqSendTooLong(t *testing.T) {
	reqTestCurl(t)
	old := reqWait
	reqWait = 300 * time.Millisecond
	defer func() { reqWait = old }()
	s := reqTestServer(t, func(w http.ResponseWriter, r *http.Request) { <-r.Context().Done() })
	start := time.Now()
	m := reqRun(context.Background(), reqQuery{URL: s.URL})
	if down, _ := m["down"].(string); down == "" || time.Since(start) > 3*time.Second {
		t.Fatalf("%v", m)
	}
}

// An endless answer: the start is kept, the rest is not waited for.
func TestReqSendCut(t *testing.T) {
	reqTestCurl(t)
	s := reqTestServer(t, func(w http.ResponseWriter, r *http.Request) {
		io.WriteString(w, "start")
		chunk := bytes.Repeat([]byte("я"), 32<<10)
		for r.Context().Err() == nil {
			if _, err := w.Write(chunk); err != nil {
				return
			}
		}
	})
	m := reqRun(context.Background(), reqQuery{URL: s.URL})
	body, _ := m["body"].(string)
	if m["cut"] != true || m["bin"] != false || m["status"] != 200 || !strings.HasPrefix(body, "startяя") || len(body) > reqMax || len(body) < reqMax-4096 {
		t.Fatalf("cut %v bin %v status %v len %d", m["cut"], m["bin"], m["status"], len(body))
	}
}

func TestReqSendDown(t *testing.T) {
	reqTestCurl(t)
	s := httptest.NewServer(http.NotFoundHandler())
	url := s.URL
	s.Close()
	m := reqRun(context.Background(), reqQuery{URL: url + "/" + reqDemo})
	down, _ := m["down"].(string)
	if m["ok"] != true || !strings.HasPrefix(down, "curl: (7)") || strings.Contains(down, reqDemo) || strings.Contains(down, "\n") {
		t.Fatalf("%v", m)
	}
	for _, u := range []string{"", "file:///etc/hosts", "@/etc/hosts", "-V", "example.test/x"} {
		if m := reqRun(context.Background(), reqQuery{URL: u}); m["down"] != reqBadURL {
			t.Fatalf("%q: %v", u, m)
		}
	}
	empty := t.TempDir()
	t.Setenv("PATH", empty)
	t.Setenv("SystemRoot", empty)
	if m := reqRun(context.Background(), reqQuery{URL: url}); m["down"] != reqNoCurl {
		t.Fatalf("no curl: %v", m)
	}
}

// The settings of curl on this machine (~/.curlrc) have no say: they could write the answer with its cookies to the
// disk or take the headers to another host.
func TestReqSendCurlrc(t *testing.T) {
	reqTestCurl(t)
	dump := filepath.Join(t.TempDir(), "dump")
	rc := "location\ndump-header = \"" + filepath.ToSlash(dump) + "\"\n"
	for _, name := range []string{".curlrc", "_curlrc"} {
		put(t, filepath.Join(os.Getenv("HOME"), name), rc)
	}
	var followed atomic.Int32
	s := reqTestServer(t, func(w http.ResponseWriter, r *http.Request) {
		if r.URL.Path == "/login" {
			followed.Add(1)
			return
		}
		http.Redirect(w, r, "/login", http.StatusFound)
	})
	m := reqRun(context.Background(), reqQuery{URL: s.URL + "/x", Headers: [][2]string{{"Cookie", reqDemo}}})
	if m["status"] != 302 || followed.Load() != 0 {
		t.Errorf("followed %d: %v", followed.Load(), m)
	}
	if _, err := os.Stat(dump); !os.IsNotExist(err) {
		t.Errorf("curl wrote a file: %v", err)
	}
}

// What cannot be sent as it is, is refused before curl is started (there is none here): a method that is not one
// word, and the bytes at which curl ends a line of its configuration or the whole of it.
func TestReqSendRefused(t *testing.T) {
	empty := t.TempDir()
	t.Setenv("PATH", empty)
	t.Setenv("SystemRoot", empty)
	const u = "http://127.0.0.1:1/"
	for _, m := range []string{"GET x", "GET\r", "GET\nX: 1", " ", "ПОСТ", "GET\x00"} {
		if r := reqRun(context.Background(), reqQuery{Method: m, URL: u}); r["ok"] != true || r["down"] != reqBadMethod {
			t.Errorf("method %q: %v", m, r)
		}
	}
	for _, c := range []string{"\x00", "\x1a"} {
		for name, q := range map[string]reqQuery{
			"address": {URL: u + c + reqDemo}, "header": {URL: u, Headers: [][2]string{{"Cookie", "a" + c + reqDemo}}}, "body": {URL: u, Body: "a" + c + reqDemo},
		} {
			if r := reqRun(context.Background(), q); r["ok"] != true || r["down"] != reqBadByte {
				t.Errorf("%s with %q: %v", name, c, r)
			}
		}
	}
	for _, m := range []string{"", "PATCH", "M-SEARCH"} {
		if r := reqRun(context.Background(), reqQuery{Method: m, URL: u, Body: "a\r\n\tя"}); r["down"] != reqNoCurl {
			t.Errorf("method %q: %v", m, r)
		}
	}
}

func TestReqSendConfig(t *testing.T) {
	got := string(reqConfig(reqQuery{Method: "POST", URL: "https://example.test/a\"\nproxy = \"x", Insecure: true,
		Headers: [][2]string{{"Cookie", "a\"b\\"}}, Body: "@f\r\n\t\"\\n"}))
	want := "globoff\n" + `url = "https://example.test/a\"\nproxy = \"x"` + "\n" + `request = "POST"` + "\n" + `header = "Cookie: a\"b\\"` + "\n" +
		`data-raw = "@f\r\n\t\"\\n"` + "\ninsecure\n"
	if got != want {
		t.Fatalf("got\n%s\nwant\n%s", got, want)
	}
	for _, c := range []struct{ q, want reqQuery }{{reqQuery{}, reqQuery{Method: "GET"}}, {reqQuery{Body: "x"}, reqQuery{Method: "POST"}}} {
		if !strings.Contains(string(reqConfig(c.q)), "request = \""+c.want.Method+"\"\n") {
			t.Fatalf("default method: %s", reqConfig(c.q))
		}
	}
	if a := strings.Join(reqArgs(), " "); a != "-q -sS -i --suppress-connect-headers --max-time 120 -K -" {
		t.Fatalf("args: %s", a)
	}
}

func TestReqSendAnswer(t *testing.T) {
	for _, c := range []struct {
		name, raw string
		cut       bool
		status    int
		proto     string
		headers   [][2]string
		body      string
		bin       bool
		size      int
	}{
		{"hints before", "HTTP/1.1 100 Continue\r\n\r\nHTTP/1.1 103 Early Hints\r\nLink: x\r\n\r\nHTTP/1.1 200 OK\r\nA: 1\r\n\r\nx", false, 200, "HTTP/1.1", [][2]string{{"A", "1"}}, "x", false, 1},
		{"a body like an answer", "HTTP/2 401 \r\nb: 2\r\na:1\r\n\r\nHTTP/1.1 100 Continue\r\n\r\n", false, 401, "HTTP/2", [][2]string{{"b", "2"}, {"a", "1"}}, "HTTP/1.1 100 Continue\r\n\r\n", false, 25},
		{"cut inside a letter", "HTTP/1.1 200 OK\r\n\r\nя\xd1", true, 200, "HTTP/1.1", [][2]string{}, "я", false, 3},
		{"not text", "HTTP/1.1 200 OK\r\n\r\n\x89PNG", false, 200, "HTTP/1.1", [][2]string{}, "", true, 4},
		{"no headers, no body", "HTTP/1.1 200\r\n\r\n", false, 200, "HTTP/1.1", [][2]string{}, "", false, 0},
	} {
		want := map[string]any{"ok": true, "status": c.status, "proto": c.proto, "headers": c.headers, "body": c.body, "bin": c.bin, "size": c.size, "cut": c.cut}
		if m := reqAnswer([]byte(c.raw), c.cut); !reflect.DeepEqual(m, want) {
			t.Errorf("%s:\ngot  %v\nwant %v", c.name, m, want)
		}
	}
	for _, raw := range []string{"", "hello", "HTTP/1.1\r\n\r\n", "HTTP/1.1 abc\r\n\r\n", "HTTP/1.1 100 Continue\r\n\r\n"} {
		if m := reqAnswer([]byte(raw), false); m["ok"] != true || m["down"] == nil {
			t.Errorf("%q: %v", raw, m)
		}
	}
}

// reqTestRaw is a server that answers one connection with a fixed text and hands over the request as it came.
type reqRaw struct {
	addr string
	got  chan string
}

func reqTestRaw(t *testing.T, answer string) reqRaw {
	t.Helper()
	ln := httptest.NewUnstartedServer(nil).Listener // on 127.0.0.1, never served by net/http
	if !strings.HasPrefix(ln.Addr().String(), "127.0.0.1:") {
		t.Fatalf("listens on %s", ln.Addr())
	}
	t.Cleanup(func() { ln.Close() })
	r := reqRaw{ln.Addr().String(), make(chan string, 1)}
	go func() {
		c, err := ln.Accept()
		if err != nil {
			return
		}
		defer c.Close()
		c.SetDeadline(time.Now().Add(10 * time.Second))
		var b []byte
		buf := make([]byte, 4096)
		for !bytes.Contains(b, []byte("\r\n\r\n")) {
			n, err := c.Read(buf)
			b = append(b, buf[:n]...)
			if err != nil {
				break
			}
		}
		io.WriteString(c, answer)
		r.got <- string(b)
	}()
	return r
}
