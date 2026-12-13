//go:build !windows

package main

import (
	"context"
	"os"
	"os/exec"
	"path/filepath"
	"strings"
	"sync"
	"syscall"
	"time"
)

// termGuard is put before the command. The shell gets the read end of a pipe
// as fd 3; the only write end is held by the server. The guard, a background
// process with nothing of the output pipe, waits on fd 3, and the shell closes
// fd 3 for the user's command. Stdin of the shell, its rc files included, and of
// the command stays /dev/null. When the server is gone in any way (crash,
// SIGKILL, its window closed) the write end closes, the guard reads end of file
// and, if the shell is still running, kills its process group, as Ctrl+C on the
// server does. After a normal end the server closes the write end only once the
// shell has exited: the guard finds no shell ($$) and ends. What the user put
// in the background on purpose (its own process group under job control, or
// started by a command that is already over) is left alone. Without fd 3 there
// is no guard: under "bash -ilc" with the rc files of macOS bash 3.2 fd 3 is
// already closed when the command starts, so bash is not covered.
const termGuard = "[ -p /dev/fd/3 ] && (trap '' INT HUP; { read -r __beacon_g <&3; kill -0 $$ && kill -s KILL -$$; } </dev/null >/dev/null 2>&1 &)\nexec 3<&-\n"

// termCommand is the command for one line of the terminal strip; done, called
// after the command has ended (or did not start), lets its guard go.
func termCommand(line, dir string) (*exec.Cmd, func()) {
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
	gr, gw, err := os.Pipe()
	if err == nil {
		script = termGuard + script
	}
	cmd := exec.Command(sh, flag, script)
	done := func() {}
	if err == nil {
		cmd.ExtraFiles = []*os.File{gr}
		var once sync.Once
		done = func() { once.Do(func() { gr.Close(); gw.Close() }) }
	}
	cmd.Dir = dir
	cmd.Env = append(os.Environ(), "TERM=xterm-256color", "PAGER=cat", "GIT_PAGER=cat", "NO_COLOR=1", "GIT_EDITOR=true") // no editor can open here: a bare "git commit" ends with "empty message" instead of hanging
	cmd.SysProcAttr = &syscall.SysProcAttr{Setsid: true}                                                                 // its own session: no fight for the terminal the server was started from, and one group to stop
	return cmd, done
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
		cmd.SysProcAttr = &syscall.SysProcAttr{Setsid: true}
		out, _ := cmd.Output()
		if p := strings.Split(string(out), "\x1e"); len(p) >= 3 && strings.Contains(p[1], "/") {
			shellPathVal = p[1]
		}
	})
	return shellPathVal
}
