package main

import (
	"os"
	"strconv"
	"syscall"
	"unsafe"
)

const (
	ptyGetAttr = syscall.TCGETS
	ptySetAttr = syscall.TCSETS
)

// ptySlave unlocks the other end of the pseudo terminal and tells its name.
func ptySlave(master *os.File) (string, error) {
	var lock, n int32
	if err := ptyIoctl(master, syscall.TIOCSPTLCK, unsafe.Pointer(&lock)); err != nil {
		return "", err
	}
	if err := ptyIoctl(master, syscall.TIOCGPTN, unsafe.Pointer(&n)); err != nil {
		return "", err
	}
	return "/dev/pts/" + strconv.Itoa(int(n)), nil
}
