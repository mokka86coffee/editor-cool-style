package main

import (
	"encoding/binary"
	"io/fs"
	"os"
	"syscall"
)

// watchFiles: a folder tells what is written into its files too.
const watchFiles = false

// onlyRead: a reading is not told here, and a write into a file does not show on its folder.
func onlyRead(was, now fs.FileInfo) bool { return false }

// sysWatch is an inotify queue; the id of a place is its watch descriptor, the same for two paths to one thing.
type sysWatch struct{ f *os.File }

// noEventsOn are the file systems where another machine or a program may write past this kernel: NFS, SMB, CIFS, SMB2, FUSE, 9p.
var noEventsOn = map[uint32]bool{0x6969: true, 0x517b: true, 0xff534d42: true, 0xfe534d42: true, 0x65735546: true, 0x01021997: true}

func sysWatchOpen() (*sysWatch, error) {
	fd, err := syscall.InotifyInit1(syscall.IN_CLOEXEC | syscall.IN_NONBLOCK)
	if err != nil {
		return nil, err
	}
	return &sysWatch{os.NewFile(uintptr(fd), "inotify")}, nil
}

// ctl gives the descriptor without os.File.Fd, which would make it blocking.
func (w *sysWatch) ctl(do func(fd int)) error {
	rc, err := w.f.SyscallConn()
	if err != nil {
		return err
	}
	return rc.Control(func(fd uintptr) { do(int(fd)) })
}

func (w *sysWatch) add(path string, dir, git bool) (id int, err error) {
	var vol syscall.Statfs_t
	if err := syscall.Statfs(path, &vol); err != nil {
		return 0, err
	}
	if noEventsOn[uint32(vol.Type)] {
		return 0, errNoEvents
	}
	mask := uint32(syscall.IN_MODIFY | syscall.IN_ATTRIB | syscall.IN_DELETE_SELF | syscall.IN_MOVE_SELF)
	if dir {
		mask = syscall.IN_CREATE | syscall.IN_DELETE | syscall.IN_MOVED_FROM | syscall.IN_MOVED_TO | syscall.IN_DELETE_SELF | syscall.IN_MOVE_SELF
		if !git { // in the folders of git a new name is enough: it writes a lock file first
			mask |= syscall.IN_MODIFY | syscall.IN_ATTRIB
		}
	}
	if e := w.ctl(func(fd int) { id, err = syscall.InotifyAddWatch(fd, path, mask) }); e != nil {
		err = e
	}
	return id, err
}

func (w *sysWatch) drop(id int) {
	_ = w.ctl(func(fd int) { _, _ = syscall.InotifyRmWatch(fd, uint32(id)) })
}

func (w *sysWatch) wait() (map[int]bool, error) {
	var buf [16 << 10]byte
	for {
		n, err := w.f.Read(buf[:])
		if err != nil {
			return nil, err
		}
		hits := map[int]bool{}
		for b := buf[:n]; len(b) >= syscall.SizeofInotifyEvent; { // wd, mask, cookie, len, then len bytes of a name
			id, mask := int(int32(binary.NativeEndian.Uint32(b))), binary.NativeEndian.Uint32(b[4:])
			b = b[min(len(b), syscall.SizeofInotifyEvent+int(binary.NativeEndian.Uint32(b[12:]))):]
			if mask&syscall.IN_IGNORED == 0 { // it only confirms a drop or follows IN_DELETE_SELF; an overflow has the id -1
				hits[id] = hits[id] || mask&(syscall.IN_DELETE_SELF|syscall.IN_MOVE_SELF|syscall.IN_UNMOUNT) != 0
			}
		}
		if len(hits) > 0 {
			return hits, nil
		}
	}
}

func (w *sysWatch) close() { _ = w.f.Close() }
