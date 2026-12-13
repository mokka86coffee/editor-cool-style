package main

import (
	"bufio"
	"fmt"
	"os"
	"path/filepath"
	"strings"
	"sync"
	"testing"
	"time"
)

// Live finds node, and the runner finds what it starts, on the PATH of the
// user's shell, not only on the PATH the server was started with.
func TestLiveShellPath(t *testing.T) {
	unixOnly(t)
	dir, _ := filepath.EvalSymlinks(t.TempDir())
	bin := filepath.Join(dir, "bin")
	if err := os.Mkdir(bin, 0o755); err != nil {
		t.Fatal(err)
	}
	// a stand-in for node: prints one runner line with the PATH it was given
	if err := os.WriteFile(filepath.Join(bin, "node"), []byte("#!/bin/sh\necho \"{\\\"p\\\":\\\"$PATH\\\"}\"\n"), 0o755); err != nil {
		t.Fatal(err)
	}
	src := filepath.Join(dir, "a.js")
	if err := os.WriteFile(src, []byte("1\n"), 0o644); err != nil {
		t.Fatal(err)
	}
	t.Setenv("HOME", dir) // the written-out runner scripts go to a cache folder under it
	t.Setenv("BEACON_DEV", "")
	t.Setenv("PATH", filepath.Join(dir, "none"))
	shellPathOnce, shellPathVal = sync.Once{}, ""
	shellPathOnce.Do(func() { shellPathVal = bin })
	t.Cleanup(func() { shellPathOnce, shellPathVal = sync.Once{}, "" })

	out := &syncBuf{}
	s := &server{}
	c := &conn{srv: s, rw: bufio.NewReadWriter(bufio.NewReader(strings.NewReader("")), bufio.NewWriterSize(out, 1<<20)), watch: map[string]watched{}}
	s.sesID, s.sesConns = "t", map[*conn]bool{c: true}
	r := s.live(c, &request{Path: "a.js"}, dir)
	if r["ok"] != true {
		t.Fatalf("live: %v", r)
	}
	for _, want := range []string{fmt.Sprintf(`"p":%q`, bin), `"type":"end"`} {
		t0 := time.Now()
		for !out.has(want) {
			if time.Since(t0) > 5*time.Second {
				t.Fatalf("no %s in %q", want, out.b.Bytes())
			}
			time.Sleep(5 * time.Millisecond)
		}
	}
}
