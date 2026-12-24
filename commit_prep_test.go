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

// Two gitprep at once (a double Alt+K): one runs, the other is "busy" before
// it calls git, so two "git add" never meet at index.lock. And the hold is let
// go on every way out: an error of git add, a cancel, a closed socket.
func TestGitPrepOneAtATime(t *testing.T) {
	unixOnly(t)
	t.Setenv("GIT_CONFIG_GLOBAL", os.DevNull) // not the owner's signing or hooks
	t.Setenv("GIT_CONFIG_NOSYSTEM", "1")

	open := func(t *testing.T) (*conn, string, func() map[string]any) {
		dir := d144Repo(t)
		run(t, dir, "git", "config", "core.hooksPath", filepath.Join(dir, ".git", "hooks"))
		s := &server{tmp: t.TempDir()}
		c := &conn{srv: s, rw: bufio.NewReadWriter(bufio.NewReader(strings.NewReader("")), bufio.NewWriterSize(&syncBuf{}, 1<<20)), watch: map[string]watched{}}
		s.sesID, s.sesConns = "t", map[*conn]bool{c: true}
		return c, dir, func() map[string]any { // as ws.go does: commitGen is read with the request
			c.mu.Lock()
			g := c.commitGen
			c.mu.Unlock()
			return s.gitPrep(c, &request{Def: true, gen: [2]int64{0, g}}, dir)
		}
	}
	until := func(t *testing.T, what string, ok func() bool) {
		t.Helper()
		for t0 := time.Now(); !ok(); time.Sleep(2 * time.Millisecond) {
			if time.Since(t0) > 15*time.Second {
				t.Fatalf("never came: %s", what)
			}
		}
	}
	stop := func(t *testing.T, c *conn) { // a cancel, and the run is over
		t.Helper()
		c.commitCancel()
		until(t, "the end of the run", func() bool {
			c.mu.Lock()
			defer c.mu.Unlock()
			return c.commitStop == nil
		})
	}
	runs := func(t *testing.T, r map[string]any) {
		t.Helper()
		if r["run"] == nil {
			t.Fatalf("gitprep did not run: %v", r)
		}
	}
	// slow makes "git add" hold index.lock for a while; the answer waits for that moment.
	slow := func(t *testing.T, dir string) func() {
		d144Write(t, dir, ".gitattributes", "slow.txt filter=slow\n")
		run(t, dir, "git", "config", "filter.slow.clean", "sleep 0.4; cat")
		d144Write(t, dir, "slow.txt", "s\n")
		return func() {
			t.Helper()
			until(t, "index.lock", func() bool {
				_, err := os.Stat(filepath.Join(dir, ".git", "index.lock"))
				return err == nil
			})
		}
	}

	t.Run("two at once", func(t *testing.T) {
		c, dir, prep := open(t)
		for i := 0; i < 20; i++ {
			d144Write(t, dir, "base.txt", fmt.Sprintf("try %d\n", i))
			got := make(chan map[string]any, 2)
			for k := 0; k < 2; k++ {
				go func() { got <- prep() }()
			}
			a, b := <-got, <-got
			if a["run"] == nil {
				a, b = b, a
			}
			if a["run"] == nil || b["err"] != "busy" {
				t.Errorf("try %d: %v, %v", i, a, b)
			}
			if r := prep(); r["err"] != "busy" {
				t.Errorf("try %d, a commit is running: %v", i, r)
			}
			stop(t, c)
		}
	})
	t.Run("git add failed", func(t *testing.T) {
		c, dir, prep := open(t)
		d144Write(t, dir, "base.txt", "two\n")
		d144Write(t, dir, ".git/index.lock", "")
		if r := prep(); r["err"] != "git could not change the index" {
			t.Fatalf("with a lock in the way: %v", r)
		}
		if err := os.Remove(filepath.Join(dir, ".git", "index.lock")); err != nil {
			t.Fatal(err)
		}
		runs(t, prep())
		stop(t, c)
	})
	t.Run("a conflict", func(t *testing.T) {
		c, dir, prep := open(t)
		d144Write(t, dir, "base.txt", "<<<<<<< a\none\n=======\ntwo\n>>>>>>> b\n")
		if r := prep(); r["markers"] == nil {
			t.Fatalf("a conflict was not seen: %v", r)
		}
		d144Write(t, dir, "base.txt", "two\n")
		runs(t, prep())
		stop(t, c)
	})
	t.Run("after the opening of the window", func(t *testing.T) { // gitchanges with def has staged: gitprep without def runs no "git add"
		c, dir, _ := open(t)
		d144Write(t, dir, "base.txt", "two\n")
		if r := c.srv.gitChangesAdd(dir); r["ok"] != true || r["markers"] != nil {
			t.Fatalf("opening: %v", r)
		}
		d144Write(t, dir, "late.txt", "late\n")
		runs(t, c.srv.gitPrep(c, &request{gen: [2]int64{0, c.commitGen}}, dir))
		if out, err := git(dir, "status", "--porcelain"); err != nil || string(out) != "M  base.txt\n?? late.txt\n" {
			t.Errorf("the index after gitprep: %q %v", out, err)
		}
		stop(t, c)
	})
	t.Run("cancelled during git add", func(t *testing.T) { // the window closed and opened again: the new one waits, it is not "busy"
		c, dir, prep := open(t)
		locked := slow(t, dir)
		first := make(chan map[string]any, 1)
		go func() { first <- prep() }()
		locked()
		c.commitCancel() // the closed socket does the same (ws.go)
		r := prep()
		if a := <-first; a["err"] != "cancelled" {
			t.Errorf("the cancelled one: %v", a)
		}
		runs(t, r)
		stop(t, c)
	})
}
