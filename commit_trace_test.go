package main

import (
	"bufio"
	"fmt"
	"os"
	"path/filepath"
	"strings"
	"testing"
	"time"
)

// Р66: while git waits for the message its trace2 file is not read; the steps
// of the hooks before and after the message still come, in order. The reads
// are seen from outside: a line put into the file while git waits must stay
// unread until the message is handed over.
func TestCommitTraceNotReadWhileWaiting(t *testing.T) {
	unixOnly(t)
	t.Setenv("GIT_CONFIG_GLOBAL", os.DevNull) // not the owner's signing or hooks
	t.Setenv("GIT_CONFIG_NOSYSTEM", "1")
	dir := d144Repo(t)
	hooks := filepath.Join(dir, ".git", "hooks")
	run(t, dir, "git", "config", "core.hooksPath", hooks)
	if err := os.MkdirAll(hooks, 0o755); err != nil {
		t.Fatal(err)
	}
	for _, h := range []string{"pre-commit", "commit-msg", "post-commit"} {
		if err := os.WriteFile(filepath.Join(hooks, h), []byte("#!/bin/sh\nsleep 0.6\n"), 0o755); err != nil {
			t.Fatal(err)
		}
	}
	d144Write(t, dir, "base.txt", "two\n")
	run(t, dir, "git", "add", ".")

	start := func(t *testing.T) (*server, *conn, *syncBuf, func(string), string) {
		out := &syncBuf{}
		s := &server{tmp: t.TempDir()}
		c := &conn{srv: s, rw: bufio.NewReadWriter(bufio.NewReader(strings.NewReader("")), bufio.NewWriterSize(out, 1<<20)), watch: map[string]watched{}}
		s.sesID, s.sesConns = "t", map[*conn]bool{c: true}
		wait := func(what string) {
			t.Helper()
			for t0 := time.Now(); !out.has(what); time.Sleep(5 * time.Millisecond) {
				if time.Since(t0) > 15*time.Second {
					t.Fatalf("never came: %s", what)
				}
			}
		}
		c.mu.Lock()
		g := c.commitGen
		c.mu.Unlock()
		r := s.gitPrep(c, &request{gen: [2]int64{0, g}}, dir)
		if r["ok"] != true || r["run"] == nil {
			t.Fatalf("gitprep: %v", r)
		}
		t.Cleanup(c.commitCancel)
		wait(`"k":"ready"`)
		for _, on := range []string{"true", "false"} {
			if !out.has(step("pre-commit", on)) {
				t.Fatalf("pre-commit on=%s did not come before ready", on)
			}
		}
		c.mu.Lock()
		trace := filepath.Join(c.commitDir, "trace2")
		c.mu.Unlock()
		f, err := os.OpenFile(trace, os.O_APPEND|os.O_WRONLY, 0)
		if err != nil {
			t.Fatal(err)
		}
		_, err = f.WriteString(`{"event":"child_start","sid":"x","child_class":"hook","hook_name":"probe","child_id":9999}` + "\n")
		f.Close()
		if err != nil {
			t.Fatal(err)
		}
		time.Sleep(800 * time.Millisecond)
		if out.has(step("probe", "true")) {
			t.Error("trace2 was read while git waits for the message")
		}
		return s, c, out, wait, fmt.Sprintf(`"run":%d}`, r["run"])
	}

	t.Run("cancel", func(t *testing.T) {
		_, c, _, wait, run := start(t)
		c.commitCancel()
		wait(`"k":"end","killed":true,` + run)
	})
	t.Run("message", func(t *testing.T) {
		s, c, out, wait, run := start(t)
		if r := s.gitMsg(c, &request{Text: " "}); r["ok"] == true {
			t.Fatal("an empty message was taken")
		}
		if r := s.gitMsg(c, &request{Text: "two"}); r["ok"] != true {
			t.Fatalf("gitmsg: %v", r)
		}
		order := []string{`"k":"ready"`, step("probe", "true"), step("commit-msg", "true"), step("commit-msg", "false"), step("post-commit", "true"), `"k":"end","killed":false,` + run}
		wait(order[len(order)-1])
		out.mu.Lock()
		all := out.b.String()
		out.mu.Unlock()
		for at, i := -1, 0; i < len(order); i++ { // one after another, as git goes
			n := strings.Index(all, order[i])
			if n <= at {
				t.Errorf("missing or out of order: %s", order[i])
			}
			at = n
		}
	})
}

// step is how a "step" event starts and ends a hook in what goes to the page.
func step(hook, on string) string {
	return `"hook":"` + hook + `","k":"step","on":` + on
}
