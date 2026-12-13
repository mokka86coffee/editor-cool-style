//go:build !windows

package main

import (
	"bytes"
	"context"
	"os"
	"os/exec"
	"path/filepath"
	"strings"
	"sync"
	"syscall"
	"time"
)

// termCommand is the command for one line of the terminal strip. Stdin of the
// shell, its rc files included, and of the command is /dev/null.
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
	if filepath.Base(sh) == "bash" { // "bash -i" gives each command a process group of its own even without a terminal; then stopping the shell's group would miss it
		script = "set +m; " + script
	}
	cmd := exec.Command(sh, flag, script)
	cmd.Dir = dir
	cmd.Env = append(os.Environ(), "TERM=xterm-256color", "PAGER=cat", "GIT_PAGER=cat", "NO_COLOR=1", "GIT_EDITOR=true") // no editor can open here: a bare "git commit" ends with "empty message" instead of hanging
	cmd.SysProcAttr = &syscall.SysProcAttr{Setsid: true}                                                                 // its own session: no fight for the terminal the server was started from, and one group to stop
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

var (
	shellPathOnce sync.Once
	shellPathVal  string
)

// shellPath is the PATH of the user's own interactive shell. The server may
// have been started from somewhere that has less in it (no nvm, no Homebrew),
// and then a git hook would not find node or the linter, though the same
// commit works in a terminal window. Asked once, then remembered.
func shellPath() string {
	shellPathOnce.Do(func() {
		sh := os.Getenv("BEACON_SHELL")
		if sh == "" {
			sh = os.Getenv("SHELL")
		}
		if b := filepath.Base(sh); b != "zsh" && b != "bash" {
			return
		}
		ctx, cancel := context.WithTimeout(context.Background(), 8*time.Second)
		defer cancel()
		cmd := exec.CommandContext(ctx, sh, "-ilc", `printf '\036%s\036' "$PATH"`)
		cmd.Env = append(os.Environ(), "TERM=xterm-256color")
		cmd.Cancel = func() error { termKill(cmd, true); return nil }
		cmd.WaitDelay = 2 * time.Second
		var out bytes.Buffer
		cmd.Stdout = &out
		if startGroup(cmd) == nil {
			_ = cmd.Wait()
			endGroup(cmd)
		}
		if p := strings.Split(out.String(), "\x1e"); len(p) >= 3 && strings.Contains(p[1], "/") {
			shellPathVal = p[1]
		}
	})
	return shellPathVal
}
