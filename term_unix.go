//go:build !windows

package main

import (
	"os"
	"os/exec"
	"path/filepath"
	"syscall"
)

func termCommand(line, dir string) *exec.Cmd {
	sh := os.Getenv("BEACON_SHELL")
	if sh == "" {
		sh = os.Getenv("SHELL")
	}
	flag := "-c"
	switch filepath.Base(sh) {
	case "zsh", "bash":
		flag = "-ilc" // as in a real terminal window: the PATH, aliases and functions from the rc files
	case "sh", "dash", "ksh":
	default:
		sh = "/bin/sh"
	}
	script := line + "\n__beacon=$?; printf '\\036%s\\036%s\\036' \"$__beacon\" \"$PWD\""
	cmd := exec.Command(sh, flag, script)
	cmd.Dir = dir
	cmd.Env = append(os.Environ(), "TERM=dumb", "PAGER=cat", "GIT_PAGER=cat", "NO_COLOR=1")
	cmd.SysProcAttr = &syscall.SysProcAttr{Setsid: true} // its own session: no fight for the terminal the server was started from, and one group to stop
	return cmd
}

// termPrepare makes a command that is not started through the shell stoppable the same way.
func termPrepare(cmd *exec.Cmd) {
	cmd.SysProcAttr = &syscall.SysProcAttr{Setsid: true}
}

func termKill(cmd *exec.Cmd, hard bool) {
	if cmd.Process == nil {
		return
	}
	sig := syscall.SIGINT
	if hard {
		sig = syscall.SIGKILL
	}
	_ = syscall.Kill(-cmd.Process.Pid, sig)
}
