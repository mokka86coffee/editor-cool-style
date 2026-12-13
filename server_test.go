package main

import (
	"os"
	"os/exec"
	"path/filepath"
	"runtime"
	"sync"
	"testing"
	"time"
)

// TestMain: the guard is this same binary started with "guard"; in a test
// binary that must be the guard too, not a second run of all the tests.
func TestMain(m *testing.M) {
	if os.Getenv("BEACON_GUARD") == "1" {
		os.Exit(guardMain())
	}
	os.Exit(m.Run())
}

func unixOnly(t *testing.T) {
	if runtime.GOOS == "windows" {
		t.Skip("uses sh and pgrep")
	}
}

func run(t *testing.T, dir string, name string, args ...string) {
	t.Helper()
	cmd := exec.Command(name, args...)
	cmd.Dir = dir
	if out, err := cmd.CombinedOutput(); err != nil {
		t.Fatalf("%s %v: %v %s", name, args, err, out)
	}
}

// gone waits up to a second for no process to match pattern (pgrep -f).
func gone(pattern string) bool {
	for i := 0; i < 10; i++ {
		if exec.Command("pgrep", "-f", "^"+pattern).Run() != nil {
			return true
		}
		time.Sleep(100 * time.Millisecond)
	}
	return false
}

// hungRemote is a repository whose remote "origin" is reached over ssh, and
// ssh is a script that sleeps: a server that never answers.
func hungRemote(t *testing.T, mark string) string {
	d := t.TempDir()
	repo := filepath.Join(d, "repo")
	run(t, d, "git", "init", "-q", repo)
	run(t, d, "git", "-C", repo, "-c", "user.name=t", "-c", "user.email=t@t", "commit", "-q", "--allow-empty", "-m", "first")
	run(t, d, "git", "-C", repo, "remote", "add", "origin", "ssh://nowhere/repo.git")
	ssh := filepath.Join(d, "ssh.sh")
	if err := os.WriteFile(ssh, []byte("#!/bin/sh\nsleep "+mark+"\nexit 1\n"), 0o755); err != nil {
		t.Fatal(err)
	}
	t.Setenv("GIT_SSH_COMMAND", ssh)
	old := netWait
	netWait = time.Second
	t.Cleanup(func() { netWait = old })
	return repo
}

// D11: fetch on a hung remote answers right after the limit, and git, its ssh
// and what that started are all gone.
func TestFetchTimeoutStopsGroup(t *testing.T) {
	unixOnly(t)
	repo := hungRemote(t, "611")
	t0 := time.Now()
	res := gitFetch(repo)
	took := time.Since(t0)
	if res["err"] != "fetch timed out" {
		t.Errorf("answer %v", res)
	}
	if took > 2500*time.Millisecond {
		t.Errorf("answered after %v with a limit of 1s", took)
	}
	if !gone("sleep 611") {
		t.Errorf("sleep of the hung ssh left behind")
	}
}

// D11: the same for the delete of a branch on the remote; deleting a local
// branch still works.
func TestRemoteDeleteTimeoutStopsGroup(t *testing.T) {
	unixOnly(t)
	repo := hungRemote(t, "612")
	run(t, repo, "git", "-C", repo, "branch", "feat")
	run(t, repo, "git", "-C", repo, "update-ref", "refs/remotes/origin/feat", "HEAD")
	t0 := time.Now()
	res := gitRemoteDelete(repo, "feat")
	if res["err"] != "push timed out" || time.Since(t0) > 2500*time.Millisecond {
		t.Errorf("answer %v after %v", res, time.Since(t0))
	}
	if !gone("sleep 612") {
		t.Errorf("sleep of the hung ssh left behind")
	}
	if res := gitBranchDelete(repo, "feat", true); res["ok"] != true {
		t.Errorf("local delete: %v", res)
	}
}

// D12: an rc file that hangs holds the first commit up for the limit only,
// and the shell is not asked again.
func TestShellPathHardLimit(t *testing.T) {
	unixOnly(t)
	zsh, err := exec.LookPath("zsh")
	if err != nil {
		t.Skip("no zsh")
	}
	z := t.TempDir()
	if err := os.WriteFile(filepath.Join(z, ".zshrc"), []byte("sleep 613\n"), 0o644); err != nil {
		t.Fatal(err)
	}
	t.Setenv("BEACON_SHELL", zsh)
	t.Setenv("ZDOTDIR", z)
	oldWait := shellPathWait
	shellPathOnce, shellPathVal, shellPathWait = sync.Once{}, "", time.Second // asked afresh, whatever ran before
	t.Cleanup(func() { shellPathOnce, shellPathVal, shellPathWait = sync.Once{}, "", oldWait })
	t0 := time.Now()
	p := shellPath()
	if took := time.Since(t0); took > 2*time.Second || p != "" {
		t.Errorf("first: %q after %v with a limit of 1s", p, took)
	}
	t0 = time.Now()
	shellPath()
	if took := time.Since(t0); took > 50*time.Millisecond {
		t.Errorf("second: %v, asked again", took)
	}
	if !gone("sleep 613") {
		t.Errorf("sleep of the rc file left behind")
	}
}

// D18: a panic in the handler of a request, also in the goroutine of a slow
// one, is answered with "internal error" and does not end the process.
func TestPanicAnswered(t *testing.T) {
	got := make(chan map[string]any)
	go func() {
		got <- safeAnswer("boom", func() map[string]any { var m map[string]int; m["x"] = 1; return nil })
	}()
	if res := <-got; res["ok"] != false || res["err"] != "internal error" {
		t.Errorf("answer %v", res)
	}
	if res := safeAnswer("fine", func() map[string]any { return map[string]any{"ok": true} }); res["ok"] != true {
		t.Errorf("a normal answer changed: %v", res)
	}
}
