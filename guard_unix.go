//go:build !windows

package main

import (
	"os"
	"os/exec"
	"syscall"
	"time"
)

// guardSpawn starts "beacon guard" and returns the write end of its pipe, or
// nil if it cannot be started. The guard holds nothing of the server but that
// pipe: no output, no other descriptor, and "/" as its working folder.
func guardSpawn() *os.File {
	self, err := os.Executable()
	if err != nil {
		return nil
	}
	r, w, err := os.Pipe()
	if err != nil {
		return nil
	}
	cmd := exec.Command(self, "guard")
	cmd.Env = append(os.Environ(), "BEACON_GUARD=1")
	cmd.Dir = "/"
	cmd.Stdin = r // stdout and stderr stay /dev/null
	cmd.SysProcAttr = &syscall.SysProcAttr{Setsid: true}
	err = cmd.Start()
	r.Close()
	if err != nil {
		w.Close()
		return nil
	}
	go func() { _ = cmd.Wait() }()
	return w
}

// guardKill stops the groups left when the server is gone. SIGTERM first, so
// that git can take its lock files away; then SIGKILL for what is still there
// (an interactive shell ignores SIGTERM).
func guardKill(groups map[int]bool) {
	if len(groups) == 0 {
		return
	}
	for g := range groups {
		_ = syscall.Kill(-g, syscall.SIGTERM)
	}
	time.Sleep(300 * time.Millisecond)
	for g := range groups {
		_ = syscall.Kill(-g, syscall.SIGKILL)
	}
}

// pidAlive tells whether a process with this pid exists.
func pidAlive(pid int) bool {
	err := syscall.Kill(pid, 0)
	return err == nil || err == syscall.EPERM
}
