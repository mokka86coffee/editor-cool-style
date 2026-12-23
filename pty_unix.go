//go:build darwin || linux

package main

import (
	"os"
	"syscall"
	"unsafe"
)

// ptyIoctl goes through SyscallConn: Fd would turn the file to blocking mode,
// and then Close would not break a Read that waits.
func ptyIoctl(f *os.File, req uintptr, arg unsafe.Pointer) error {
	rc, err := f.SyscallConn()
	if err != nil {
		return err
	}
	var no syscall.Errno
	if err := rc.Control(func(fd uintptr) {
		_, _, no = syscall.Syscall(syscall.SYS_IOCTL, fd, req, uintptr(arg))
	}); err != nil {
		return err
	}
	if no != 0 {
		return no
	}
	return nil
}

// ptyOpen opens a pseudo terminal: the server keeps master, the shell gets slave.
// Output comes with \r\n, as programs expect, Ctrl+S does not freeze it, and ^C
// is not echoed (the page shows its own). ECHO stays on: an answer is drawn by the terminal, a password
// is not, because the program that asks for it turns the echo off.
func ptyOpen() (master, slave *os.File, err error) {
	fd, err := syscall.Open("/dev/ptmx", syscall.O_RDWR|syscall.O_NOCTTY|syscall.O_CLOEXEC|syscall.O_NONBLOCK, 0)
	if err != nil {
		return nil, nil, &os.PathError{Op: "open", Path: "/dev/ptmx", Err: err}
	}
	master = os.NewFile(uintptr(fd), "/dev/ptmx") // non-blocking already: goes to the poller
	name, err := ptySlave(master)
	if err == nil {
		slave, err = os.OpenFile(name, os.O_RDWR|syscall.O_NOCTTY, 0)
	}
	if err != nil {
		master.Close()
		return nil, nil, err
	}
	t, err := ptyAttr(slave)
	if err == nil {
		t.Oflag |= syscall.OPOST | syscall.ONLCR
		t.Iflag &^= syscall.IXON
		t.Lflag &^= syscall.ECHOCTL
		t.Lflag |= syscall.NOFLSH // Ctrl+C must not wipe what is not read yet: the mark of a command that has just ended (the input: ptyDropInput)
		err = ptySetTermios(slave, t)
	}
	if err != nil {
		master.Close()
		slave.Close()
		return nil, nil, err
	}
	return master, slave, nil
}

// ptyAttr and ptyFg are variables for the test that counts how often a shell at rest is looked at.
var ptyAttr = func(f *os.File) (*syscall.Termios, error) {
	t := new(syscall.Termios)
	return t, ptyIoctl(f, ptyGetAttr, unsafe.Pointer(t))
}

func ptySetTermios(f *os.File, t *syscall.Termios) error {
	return ptyIoctl(f, ptySetAttr, unsafe.Pointer(t))
}

// ptySize tells the terminal its size; when it is another one, the programs in
// front get SIGWINCH.
func ptySize(f *os.File, cols, rows int) error {
	ws := [4]uint16{uint16(rows), uint16(cols), 0, 0}
	return ptyIoctl(f, syscall.TIOCSWINSZ, unsafe.Pointer(&ws[0]))
}

// ptyFg is the process group in front, the one Ctrl+C goes to; 0 when not known.
var ptyFg = func(f *os.File) int {
	var pg int32
	if ptyIoctl(f, syscall.TIOCGPGRP, unsafe.Pointer(&pg)) != nil {
		return 0
	}
	return int(pg)
}
