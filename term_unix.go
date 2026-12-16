//go:build !windows

package main

import (
	"context"
	"fmt"
	"os"
	"os/exec"
	"path/filepath"
	"strings"
	"syscall"
	"time"
)

// termCommand is the command for one line of the terminal strip. Stdin of the
// shell, its rc files included, and of the command is /dev/null.
func termCommand(line, dir, mark string) *exec.Cmd {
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
	m := "" // the mark in octal escapes: printf prints it, the script does not hold it
	for _, b := range []byte(mark) {
		m += fmt.Sprintf("\\%03o", b)
	}
	script := line + "\n__beacon=$?; printf '" + m + "%s" + m + "%s" + m + "' \"$__beacon\" \"$PWD\""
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

// shellPath is the PATH of the user's own interactive shell. The server may
// have been started from somewhere that has less in it (no nvm, no Homebrew),
// and then a git hook would not find node or the linter, though the same
// commit works in a terminal window. Asked once, then remembered, also when
// the shell did not answer in time: a hung rc file must not hold up every
// commit. The wait is hard: the group is killed at the limit, and if something
// it left behind still holds the output, the answer is not waited for.
// groupAlive tells whether anything is left of the process group cmd leads,
// cmd itself or what it started, even after cmd has exited.
func groupAlive(cmd *exec.Cmd) bool {
	return cmd.Process != nil && syscall.Kill(-cmd.Process.Pid, 0) == nil
}

func shellPath() string {
	shellPathOnce.Do(func() {
		sh := os.Getenv("BEACON_SHELL")
		if sh == "" {
			sh = os.Getenv("SHELL")
		}
		if b := filepath.Base(sh); b != "zsh" && b != "bash" {
			return
		}
		ctx, cancel := context.WithTimeout(context.Background(), shellPathWait)
		defer cancel()
		cmd := exec.CommandContext(ctx, sh, "-ilc", `printf '\036%s\036' "$PATH"`)
		cmd.Env = append(os.Environ(), "TERM=xterm-256color")
		got := make(chan string, 1)
		go func() {
			out, _ := groupOutput(cmd, false)
			got <- string(out)
		}()
		select {
		case out := <-got:
			if p := strings.Split(out, "\x1e"); len(p) >= 3 && strings.Contains(p[1], "/") {
				shellPathVal = p[1]
			}
		case <-time.After(shellPathWait + 1500*time.Millisecond): // groupOutput should have given up by now: do not wait for it
		}
	})
	return shellPathVal
}
