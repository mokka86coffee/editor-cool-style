package main

import (
	"encoding/json"
	"net/http"
	"net/http/httptest"
	"strings"
	"testing"
	"time"
)

// ---------- D46, Р25: which commands hold up the socket, and which need the folder ----------

// Every command of the table goes through a real socket with its work replaced by one that waits for the test. What was sent after it is
// answered first only when the command runs beside the others, and without the folder only the commands that need none are let through.
func TestCommandsTurnAndPlace(t *testing.T) {
	real, goOn := commands, make(chan bool)
	stub := map[string]command{}
	for op, cmd := range real {
		if op != "hello" && op != "seen" {
			cmd.run = func(*server, *conn, *request, string) map[string]any { <-goOn; return map[string]any{"ok": true} }
		}
		stub[op] = cmd
	}
	commands = stub
	defer func() { commands = real }()

	_, _, root := saveEnv(t)
	s := &server{root: root}
	ts := httptest.NewServer(http.HandlerFunc(s.serveWS))
	defer ts.Close()
	ws := dialRaw(t, ts.URL)
	id := 0
	ask := func(op, root string) float64 {
		t.Helper()
		id++
		b, err := json.Marshal(map[string]any{"id": id, "op": op, "sid": "r25", "root": root})
		if err != nil {
			t.Fatal(err)
		}
		ws.send(t, string(b))
		return float64(id)
	}
	ask("hello", "")
	if r := ws.recv(t); r["ok"] != true || r["busy"] != false {
		t.Fatalf("hello: %v", r)
	}
	slow, free := " "+wasSlow+" ", " "+wasFree+" "
	for _, op := range strings.Fields(wasAll) {
		if op == "hello" || op == "seen" {
			continue
		}
		if !strings.Contains(free, " "+op+" ") {
			ask(op, "/another")
			if r := ws.recv(t); r["err"] != errFolder {
				t.Fatalf("%s with another folder: %v, want %q", op, r, errFolder)
			}
		}
		dir := s.display(root)
		if strings.Contains(free, " "+op+" ") {
			dir = "/another"
		}
		first, second := ask(op, dir), ask("seen", "")
		if strings.Contains(slow, " "+op+" ") {
			if r := ws.recv(t); r["id"] != second {
				t.Fatalf("%s holds up what is asked after it: %v", op, r)
			}
			goOn <- true
			if r := ws.recv(t); r["id"] != first || r["ok"] != true {
				t.Fatalf("%s: %v", op, r)
			}
			continue
		}
		_ = ws.nc.SetReadDeadline(time.Now().Add(20 * time.Millisecond))
		if r, err := ws.next(); err == nil {
			t.Fatalf("%s: what was asked after it is answered first: %v", op, r)
		}
		goOn <- true
		for _, want := range []float64{first, second} {
			if r := ws.recv(t); r["id"] != want || r["ok"] != true {
				t.Fatalf("%s: %v, want the answer %v", op, r, want)
			}
		}
	}
	ask("nosuch", s.display(root))
	if r := ws.recv(t); r["err"] != "unknown command" {
		t.Fatalf("a command that is not there: %v", r)
	}
}
