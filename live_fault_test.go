package main

import (
	"bufio"
	"encoding/json"
	"os"
	"os/exec"
	"path/filepath"
	"strings"
	"sync"
	"testing"
	"time"
)

// runDriver runs live/driver.js on one file with the real node and gives back its lines.
func runDriver(t *testing.T, name, src string, timeoutMs int) []map[string]any {
	t.Helper()
	node, err := exec.LookPath("node")
	if err != nil {
		t.Skip("no node")
	}
	dir := t.TempDir()
	file := filepath.Join(dir, name)
	if err := os.WriteFile(file, []byte(src), 0o644); err != nil {
		t.Fatal(err)
	}
	req, _ := json.Marshal(map[string]any{"file": file, "root": dir, "timeoutMs": timeoutMs})
	cmd := exec.Command(node, filepath.Join("live", "driver.js"))
	cmd.Stdin = strings.NewReader(string(req))
	b, err := cmd.Output()
	if err != nil {
		t.Fatalf("driver: %v", err)
	}
	var out []map[string]any
	for _, l := range strings.Split(strings.TrimSpace(string(b)), "\n") {
		var m map[string]any
		if json.Unmarshal([]byte(l), &m) == nil {
			out = append(out, m)
		}
	}
	return out
}

func count(ms []map[string]any, typ string) (n int, last map[string]any) {
	for _, m := range ms {
		if m["type"] == typ {
			n++
			last = m
		}
	}
	return
}

// Ш6: errors of the start itself come as one fault event, not as a value on line 1.
func TestLiveDriverFault(t *testing.T) {
	ms := runDriver(t, "lib.go", "package lib\n\nfunc Two() int { return 2 }\n", 0)
	if n, f := count(ms, "fault"); n != 1 || f["code"] != "nomain" {
		t.Fatalf("lib.go: want one fault nomain, got %v", ms)
	}
	if n, _ := count(ms, "value"); n != 0 {
		t.Fatalf("lib.go: no values wanted, got %v", ms)
	}

	ms = runDriver(t, "loop.js", "while (true) {}\n", 1000)
	if n, f := count(ms, "fault"); n != 1 || f["code"] != "timeout" || f["sec"] != float64(1) {
		t.Fatalf("loop.js: want one fault timeout sec 1, got %v", ms)
	}
	if n, _ := count(ms, "value"); n != 0 {
		t.Fatalf("loop.js: no values wanted, got %v", ms)
	}

	ms = runDriver(t, "ok.js", "const a = 1 + 2\na //?\nthrow new Error('boom')\n", 0)
	if n, _ := count(ms, "fault"); n != 0 {
		t.Fatalf("ok.js: no fault wanted, got %v", ms)
	}
	if n, _ := count(ms, "value"); n == 0 {
		t.Fatalf("ok.js: values wanted, got %v", ms)
	}
}

// Ш6 review: the user's own output that looks like the runner's words stays a value at its line, no fault.
func TestLiveDriverFaultNotFromUser(t *testing.T) {
	cases := []struct{ name, src string }{
		{"a.js", "console.log('Live Compile: остановлено через 5 мс')\n"},
		{"p.go", "package main\n\nimport \"fmt\"\n\nfunc main() {\n\tfmt.Println(\"Live Compile для Go: нужен package main\") //?\n}\n"},
		{"f.go", "package main\n\nimport \"log\"\n\nfunc main() {\n\tlog.Fatal(\"Не удалось запустить сервер\")\n}\n"},
	}
	for _, c := range cases {
		if strings.HasSuffix(c.name, ".go") {
			if _, err := exec.LookPath("go"); err != nil {
				if _, err := os.Stat("/opt/homebrew/bin/go"); err != nil {
					continue
				}
			}
		}
		ms := runDriver(t, c.name, c.src, 0)
		if n, _ := count(ms, "fault"); n != 0 {
			t.Fatalf("%s: no fault wanted, got %v", c.name, ms)
		}
		if n, _ := count(ms, "value"); n == 0 {
			t.Fatalf("%s: a value wanted, got %v", c.name, ms)
		}
	}
}

// Ш6: the server's own limit ends the run with end why:"timeout"; a stop by hand ends it without why.
func TestLiveEndWhy(t *testing.T) {
	unixOnly(t)
	dir, _ := filepath.EvalSymlinks(t.TempDir())
	bin := filepath.Join(dir, "bin")
	if err := os.Mkdir(bin, 0o755); err != nil {
		t.Fatal(err)
	}
	if err := os.WriteFile(filepath.Join(bin, "node"), []byte("#!/bin/sh\nexec /bin/sleep 30\n"), 0o755); err != nil {
		t.Fatal(err)
	}
	if err := os.WriteFile(filepath.Join(dir, "a.js"), []byte("1\n"), 0o644); err != nil {
		t.Fatal(err)
	}
	t.Setenv("HOME", dir)
	t.Setenv("BEACON_DEV", "")
	t.Setenv("PATH", bin)
	shellPathOnce, shellPathVal = sync.Once{}, ""
	shellPathOnce.Do(func() { shellPathVal = bin })
	old := liveLimit
	liveLimit = 300 * time.Millisecond
	t.Cleanup(func() { shellPathOnce, shellPathVal = sync.Once{}, ""; liveLimit = old })

	wait := func(out *syncBuf, want string) {
		t0 := time.Now()
		for !out.has(want) {
			if time.Since(t0) > 8*time.Second {
				t.Fatalf("no %s in %q", want, out.b.Bytes())
			}
			time.Sleep(5 * time.Millisecond)
		}
	}
	mk := func() (*conn, *syncBuf, *server) {
		out := &syncBuf{}
		s := &server{}
		c := &conn{srv: s, rw: bufio.NewReadWriter(bufio.NewReader(strings.NewReader("")), bufio.NewWriterSize(out, 1<<20)), watch: map[string]watched{}}
		s.sesID, s.sesConns = "t", map[*conn]bool{c: true}
		return c, out, s
	}

	c, out, s := mk()
	if r := s.live(c, &request{Path: "a.js"}, dir); r["ok"] != true {
		t.Fatalf("live: %v", r)
	}
	wait(out, `"why":"timeout"`)

	liveLimit = 30 * time.Second
	c, out, s = mk()
	if r := s.live(c, &request{Path: "a.js"}, dir); r["ok"] != true {
		t.Fatalf("live: %v", r)
	}
	time.Sleep(100 * time.Millisecond)
	c.stopLive()
	wait(out, `"type":"end"`)
	if out.has(`"why"`) {
		t.Fatalf("stopped by hand: no why wanted, got %q", out.b.Bytes())
	}
}
