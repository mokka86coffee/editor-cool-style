//go:build windows

package main

import (
	"errors"
	"os"
	"syscall"
)

// guardSpawn: there is no guard on Windows; a process outliving a crashed
// server is not handled there.
func guardSpawn() *os.File { return nil }

func guardKill(map[int]bool) {}

// pidAlive tells whether a process with this pid exists: Windows opens a
// handle only to one that does, and refuses access only to one that does.
func pidAlive(pid int) bool {
	p, err := os.FindProcess(pid)
	if err != nil {
		return errors.Is(err, syscall.ERROR_ACCESS_DENIED)
	}
	_ = p.Release()
	return true
}
