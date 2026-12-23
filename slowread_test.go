package main

import (
	"encoding/json"
	"net/http"
	"net/http/httptest"
	"os"
	"path/filepath"
	"testing"
	"time"
)

// ---------- Р01: reads that run git or open a file do not hold up the socket ----------

// The git of this test does not answer until the test lets it: a "save" sent
// after "githead" on the same socket must be answered before that.
func TestGitheadHoldsNothingUp(t *testing.T) {
	unixOnly(t) // the slow git is a sh script
	bin := t.TempDir()
	_, _, root := saveEnv(t)
	goOn := filepath.Join(bin, "go")
	if err := os.WriteFile(filepath.Join(bin, "git"), []byte("#!/bin/sh\ni=0\nwhile [ ! -e '"+goOn+"' ] && [ $i -lt 80 ]; do sleep .05; i=$((i+1)); done\necho head\n"), 0o755); err != nil {
		t.Fatal(err)
	}
	t.Setenv("PATH", bin+string(os.PathListSeparator)+os.Getenv("PATH"))
	put(t, filepath.Join(root, "a.txt"), "one\n")

	s := &server{root: root}
	ts := httptest.NewServer(http.HandlerFunc(s.serveWS))
	defer ts.Close()
	ws := dialRaw(t, ts.URL)
	ask := func(m map[string]any) {
		t.Helper()
		m["root"] = s.display(root)
		b, err := json.Marshal(m)
		if err != nil {
			t.Fatal(err)
		}
		ws.send(t, string(b))
	}
	ask(map[string]any{"id": 1, "op": "hello", "sid": "r01"})
	if r := ws.recv(t); r["ok"] != true || r["busy"] != false {
		t.Fatalf("hello: %v", r)
	}
	ask(map[string]any{"id": 2, "op": "open", "path": "a.txt"})
	o := ws.recv(t)
	if o["ok"] != true {
		t.Fatalf("open: %v", o)
	}

	sent := time.Now()
	ask(map[string]any{"id": 3, "op": "githead", "path": "a.txt"})
	ask(map[string]any{"id": 4, "op": "save", "path": "a.txt", "text": "two\n", "mtime": o["mtime"]})
	_ = ws.nc.SetReadDeadline(time.Now().Add(10 * time.Second))
	first, err := ws.next()
	if err != nil {
		t.Fatal(err)
	}
	t.Logf("the first answer after %v", time.Since(sent).Round(time.Millisecond))
	if first["id"] != float64(4) || first["ok"] != true {
		t.Fatalf("the first answer is %v, want the save (id 4): it waited for git", first)
	}
	if got := read(t, filepath.Join(root, "a.txt")); got != "two\n" {
		t.Errorf("saved %q", got)
	}
	put(t, goOn, "")
	if r := ws.recv(t); r["id"] != float64(3) || r["text"] != "head\n" {
		t.Errorf("githead: %v", r)
	}
}
