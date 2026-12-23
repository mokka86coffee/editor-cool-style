package main

import (
	"io/fs"
	"syscall"
)

const (
	oEvtOnly = 0x8000 // O_EVTONLY: the descriptor is for events only and does not hold a volume; not in syscall
	mntLocal = 0x1000 // MNT_LOCAL: other machines do not write here past this kernel; not in syscall
)

// watchFiles: a folder tells only what appears in it and disappears, a write is told by the file itself.
const watchFiles = true

// onlyRead: nothing but the time of the last reading differs. A large file read through a mapping, as git does, is told as NOTE_ATTRIB.
func onlyRead(was, now fs.FileInfo) bool {
	a, ok := was.Sys().(*syscall.Stat_t)
	b, ok2 := now.Sys().(*syscall.Stat_t)
	return ok && ok2 && a.Ino == b.Ino && a.Dev == b.Dev && a.Size == b.Size && a.Mode == b.Mode && a.Mtimespec == b.Mtimespec && a.Ctimespec == b.Ctimespec
}

// sysWatch is a kqueue; the id of a place is the descriptor open on it.
type sysWatch struct{ kq int }

func sysWatchOpen() (*sysWatch, error) {
	kq, err := syscall.Kqueue()
	if err != nil {
		return nil, err
	}
	syscall.CloseOnExec(kq)
	return &sysWatch{kq}, nil
}

func (w *sysWatch) add(path string, dir, git bool) (int, error) {
	fd, err := syscall.Open(path, oEvtOnly|syscall.O_NONBLOCK|syscall.O_CLOEXEC, 0) // a pipe in the place of a file is not waited for
	if err != nil {
		return 0, err
	}
	var vol syscall.Statfs_t
	if err = syscall.Fstatfs(fd, &vol); err == nil && vol.Flags&mntLocal == 0 {
		err = errNoEvents
	}
	if err == nil {
		_, err = syscall.Kevent(w.kq, []syscall.Kevent_t{{Ident: uint64(fd), Filter: syscall.EVFILT_VNODE, Flags: syscall.EV_ADD | syscall.EV_CLEAR,
			Fflags: syscall.NOTE_WRITE | syscall.NOTE_EXTEND | syscall.NOTE_ATTRIB | syscall.NOTE_DELETE | syscall.NOTE_RENAME | syscall.NOTE_REVOKE}}, nil, nil)
	}
	if err != nil {
		_ = syscall.Close(fd)
		return 0, err
	}
	return fd, nil
}

func (w *sysWatch) drop(id int) { _ = syscall.Close(id) } // the queue forgets a closed descriptor by itself

func (w *sysWatch) wait() (map[int]bool, error) {
	var evs [64]syscall.Kevent_t
	for {
		n, err := syscall.Kevent(w.kq, nil, evs[:], nil)
		if err == syscall.EINTR {
			continue
		}
		if err != nil {
			return nil, err
		}
		hits := map[int]bool{}
		for _, e := range evs[:n] {
			id := int(e.Ident)
			hits[id] = hits[id] || e.Fflags&(syscall.NOTE_DELETE|syscall.NOTE_RENAME|syscall.NOTE_REVOKE) != 0
		}
		return hits, nil
	}
}

func (w *sysWatch) close() { _ = syscall.Close(w.kq) }
