package main

// Sends one request of the requests window with the curl of this machine. The
// whole request (address, method, headers, body) goes to curl through its
// standard input as a configuration ("-K -"), and the settings of curl on the
// machine (curlrc) are not read ("-q"): the arguments are always the same, and no value of the request is put into them, into the environment,
// into a file or into the log. Redirects are not followed, a packed answer is
// not asked for, cookies of the answer are not kept.

import (
	"bytes"
	"context"
	"os"
	"os/exec"
	"path/filepath"
	"runtime"
	"strconv"
	"strings"
	"sync"
	"time"
	"unicode/utf8"
)

const (
	reqMax    = 8 << 20 // how much of the answer (headers and body) is read; past that curl is stopped
	reqNoCurl = "на этой машине нет curl"
	reqBadURL = "адрес должен начинаться с http:// или https://"
	reqLate   = "сайт не ответил вовремя"

	reqBadMethod = "метод — одно слово латинскими буквами"
	reqBadByte   = "в запросе есть служебный знак (код 0 или 26), так он не уйдёт"
)

var reqWait = 125 * time.Second // a little longer than curl's own --max-time; the tests shorten it

// reqQuery is one request, ready to be sent: the headers of the site and of
// the request are already joined.
type reqQuery struct {
	Method   string      `json:"method"`
	URL      string      `json:"url"`
	Headers  [][2]string `json:"headers"`
	Body     string      `json:"body"`
	Insecure bool        `json:"insecure"`
}

// reqProg is the path of curl, "" when there is none.
func reqProg() string {
	if p, err := exec.LookPath("curl"); err == nil {
		return p
	}
	if runtime.GOOS == "windows" {
		if p, err := exec.LookPath(filepath.Join(os.Getenv("SystemRoot"), "System32", "curl.exe")); err == nil {
			return p
		}
	}
	return ""
}

// reqArgs are the arguments of curl, the same for every request. -q has to be
// the first: a curlrc could follow redirects with the login in the headers,
// add an address or write the answer or a trace to the disk.
func reqArgs() []string {
	return []string{"-q", "-sS", "-i", "--suppress-connect-headers", "--max-time", "120", "-K", "-"}
}

var reqQuote = strings.NewReplacer(`\`, `\\`, `"`, `\"`, "\n", `\n`, "\r", `\r`, "\t", `\t`)

// reqConfig writes the request as a configuration of curl, an option a line. A
// value stays inside its quotes whatever it holds, so it cannot add an option.
func reqConfig(q reqQuery) []byte {
	var b bytes.Buffer
	opt := func(name, value string) {
		b.WriteString(name + ` = "`)
		reqQuote.WriteString(&b, value)
		b.WriteString("\"\n")
	}
	b.WriteString("globoff\n") // [ and { in an address are not a pattern
	opt("url", q.URL)
	method := q.Method
	if method == "" {
		method = "GET"
		if q.Body != "" {
			method = "POST"
		}
	}
	head := strings.EqualFold(method, "HEAD")
	if head {
		b.WriteString("head\n") // with request = "HEAD" curl would wait for a body
	} else {
		opt("request", method)
	}
	for _, h := range q.Headers {
		name, value := h[0], strings.NewReplacer("\r", " ", "\n", " ").Replace(h[1])
		switch {
		case !reqToken(name): // not a header name; one that starts with @ would make curl read a file
		case strings.TrimSpace(value) == "":
			opt("header", name+";") // curl's way to send an empty header: "Name:" would take the header away
		default:
			opt("header", name+": "+value)
		}
	}
	if q.Body != "" && !head { // curl refuses head together with data
		opt("data-raw", q.Body) // not data-binary: a body that starts with @ is not a file
	}
	if q.Insecure {
		b.WriteString("insecure\n")
	}
	return b.Bytes()
}

// reqToken tells whether s may be a header name (a token of RFC 9110).
func reqToken(s string) bool {
	for _, c := range s {
		if !(c >= 'a' && c <= 'z' || c >= 'A' && c <= 'Z' || c >= '0' && c <= '9' || strings.ContainsRune("!#$%&'*+-.^_`|~", c)) {
			return false
		}
	}
	return s != ""
}

// broken tells whether the request has a byte at which curl would stop reading
// the line of its configuration (0) or, on Windows, the whole of it (Ctrl+Z).
func (q reqQuery) broken() bool {
	const bad = "\x00\x1a"
	for _, h := range q.Headers {
		if strings.ContainsAny(h[1], bad) {
			return true
		}
	}
	return strings.ContainsAny(q.URL, bad) || strings.ContainsAny(q.Body, bad)
}

// headBuf keeps the first max bytes of what is written; at the first byte past
// them it calls over. (cappedBuf keeps nothing then, and here the start is wanted.)
type headBuf struct {
	mu   sync.Mutex
	b    []byte
	max  int
	full bool
	over func()
}

func (w *headBuf) Write(p []byte) (int, error) {
	w.mu.Lock()
	defer w.mu.Unlock()
	n := min(len(p), w.max-len(w.b))
	w.b = append(w.b, p[:n]...)
	if n < len(p) && !w.full {
		w.full = true
		w.over()
	}
	return len(p), nil
}

func (w *headBuf) result() ([]byte, bool) {
	w.mu.Lock()
	defer w.mu.Unlock()
	return w.b[:len(w.b):len(w.b)], w.full
}

func reqDown(why string) map[string]any { return map[string]any{"ok": true, "down": why} }

// reqRun sends the request and answers what came back (reqAnswer, and ms);
// down: the reason when nothing did; stopped when ctx was ended meanwhile.
func reqRun(ctx context.Context, q reqQuery) map[string]any {
	q.URL = strings.TrimSpace(q.URL)
	if u := strings.ToLower(q.URL); !strings.HasPrefix(u, "http://") && !strings.HasPrefix(u, "https://") {
		return reqDown(reqBadURL) // curl would read a file:// address, too
	}
	if q.Method != "" && !reqToken(q.Method) {
		return reqDown(reqBadMethod)
	}
	if q.broken() {
		return reqDown(reqBadByte)
	}
	prog := reqProg()
	if prog == "" {
		return reqDown(reqNoCurl)
	}
	run, cancel := context.WithTimeout(ctx, reqWait)
	defer cancel()
	cmd := exec.CommandContext(run, prog, reqArgs()...)
	cmd.Env = os.Environ() // as for a curl typed by hand, the proxy variables too
	cmd.Stdin = bytes.NewReader(reqConfig(q))
	out := &headBuf{max: reqMax, over: cancel}
	errOut := &headBuf{max: 64 << 10, over: func() {}}
	cmd.Stdout, cmd.Stderr = out, errOut
	cmd.Cancel = func() error { termKill(cmd, true); return nil }
	cmd.WaitDelay = time.Second
	start := time.Now()
	if err := startGroup(cmd); err != nil {
		if ctx.Err() != nil {
			return map[string]any{"ok": true, "stopped": true}
		}
		return reqDown("curl не запустился")
	}
	err := cmd.Wait()
	endGroup(cmd)
	ms := time.Since(start).Milliseconds()

	raw, cut := out.result()
	switch {
	case ctx.Err() != nil:
		return map[string]any{"ok": true, "stopped": true}
	case cut: // stopped by over: the error of Wait is ours
	case run.Err() != nil:
		return reqDown(reqLate)
	case err != nil:
		e, _ := errOut.result()
		return reqDown(reqReason(string(e), cmd.ProcessState.ExitCode()))
	}
	m := reqAnswer(raw, cut)
	m["ms"] = ms
	return m
}

// reqReason is curl's own line about the failure, "curl: (7) Failed to…";
// nothing else it printed goes to the page.
func reqReason(stderr string, code int) string {
	for _, l := range strings.Split(stderr, "\n") {
		if l = strings.TrimSpace(l); strings.HasPrefix(l, "curl: (") {
			return l
		}
	}
	return "curl завершился с кодом " + strconv.Itoa(code)
}

// reqAnswer takes apart what curl -i printed: the status line, the headers, an
// empty line, the body. The blocks 1xx before the answer are passed over.
func reqAnswer(raw []byte, cut bool) map[string]any {
	for {
		head, body, _ := bytes.Cut(raw, []byte("\r\n\r\n"))
		lines := strings.Split(string(head), "\r\n")
		f := strings.Fields(lines[0])
		if len(f) < 2 || !strings.HasPrefix(f[0], "HTTP/") {
			return reqDown("ответ не похож на HTTP")
		}
		status, err := strconv.Atoi(f[1])
		if err != nil {
			return reqDown("ответ не похож на HTTP")
		}
		if status >= 100 && status < 200 && status != 101 {
			raw = body
			continue
		}
		headers := [][2]string{}
		for _, l := range lines[1:] {
			if name, value, ok := strings.Cut(l, ":"); ok {
				headers = append(headers, [2]string{name, strings.TrimSpace(value)})
			}
		}
		size := len(body)
		if cut { // the end may have fallen inside a letter
			for i := 1; i < utf8.UTFMax && i <= len(body); i++ {
				if c := body[len(body)-i]; utf8.RuneStart(c) {
					if !utf8.FullRune(body[len(body)-i:]) {
						body = body[:len(body)-i]
					}
					break
				}
			}
		}
		bin := !utf8.Valid(body)
		if bin {
			body = nil
		}
		return map[string]any{"ok": true, "status": status, "proto": f[0], "headers": headers, "body": string(body), "bin": bin, "size": size, "cut": cut}
	}
}
