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

// ptyDropInput throws away what is typed and not read yet; the output stays.
// It is asked of the slave: for the master, input is what the programs print.
func ptyDropInput(master *os.File) error {
	name, err := ptySlave(master)
	if err != nil {
		return err
	}
	fd, err := syscall.Open(name, syscall.O_RDWR|syscall.O_NOCTTY|syscall.O_CLOEXEC|syscall.O_NONBLOCK, 0)
	if err != nil {
		return err
	}
	defer syscall.Close(fd)
	const tcflsh, tciflush = 0x540B, 0 // the same on amd64 and arm64
	if _, _, no := syscall.Syscall(syscall.SYS_IOCTL, uintptr(fd), tcflsh, tciflush); no != 0 {
		return no
	}
	return nil
}
