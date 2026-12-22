package main

import (
	"bytes"
	"os"
	"syscall"
	"unsafe"
)

const (
	ptyGetAttr = syscall.TIOCGETA
	ptySetAttr = syscall.TIOCSETA
)

// ptySlave grants and unlocks the other end of the pseudo terminal and tells its name.
func ptySlave(master *os.File) (string, error) {
	if err := ptyIoctl(master, syscall.TIOCPTYGRANT, nil); err != nil {
		return "", err
	}
	if err := ptyIoctl(master, syscall.TIOCPTYUNLK, nil); err != nil {
		return "", err
	}
	var name [128]byte
	if err := ptyIoctl(master, syscall.TIOCPTYGNAME, unsafe.Pointer(&name[0])); err != nil {
		return "", err
	}
	n := bytes.IndexByte(name[:], 0)
	if n < 0 {
		n = len(name)
	}
	return string(name[:n]), nil
}
