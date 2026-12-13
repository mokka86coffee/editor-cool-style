//go:build windows

package main

import (
	"os"
	"os/exec"
	"strconv"
	"strings"
	"syscall"
)

// termCommand: a process outliving a crashed server is not handled on Windows.
func termCommand(line, dir, mark string) *exec.Cmd {
	args, input := winTermScript(line, mark)
	cmd := exec.Command("cmd.exe")
	cmd.Dir = dir
	cmd.Env = append(os.Environ(), "NO_COLOR=1", "PROMPT="+winPrompt)
	cmd.Stdin = strings.NewReader(input)
	cmd.SysProcAttr = &syscall.SysProcAttr{CmdLine: "cmd.exe " + args, HideWindow: true}
	return cmd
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
