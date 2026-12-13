//go:build windows

package main

import (
	"os"
	"os/exec"
	"strconv"
	"syscall"
)

// termCommand: done has nothing to let go here; a process outliving a crashed
// server is not handled on Windows.
func termCommand(line, dir string) (*exec.Cmd, func()) {
	script := "chcp 65001>nul & " + line + " & echo \x1e!errorlevel!\x1e!cd!\x1e"
	cmd := exec.Command("cmd.exe")
	cmd.Dir = dir
	cmd.Env = append(os.Environ(), "NO_COLOR=1")
	cmd.SysProcAttr = &syscall.SysProcAttr{CmdLine: `cmd.exe /d /v:on /s /c "` + script + `"`, HideWindow: true}
	return cmd, func() {}
}

func termPrepare(cmd *exec.Cmd) {
	cmd.SysProcAttr = &syscall.SysProcAttr{HideWindow: true}
}

func termKill(cmd *exec.Cmd, hard bool) {
	if cmd.Process == nil {
		return
	}
	k := exec.Command("taskkill", "/T", "/F", "/PID", strconv.Itoa(cmd.Process.Pid))
	k.SysProcAttr = &syscall.SysProcAttr{HideWindow: true}
	_ = k.Run()
}

// shellPath: on Windows the PATH of the server is the PATH of the user.
func shellPath() string { return "" }
