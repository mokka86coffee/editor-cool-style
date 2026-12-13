//go:build !windows

// Files on Unix: how many names a file has, whether this process may write it, and opening
// without following a symlink.
package main

import (
	"io/fs"
	"syscall"
)

const oNoFollow = syscall.O_NOFOLLOW

func linkCount(st fs.FileInfo) uint64 {
	if s, ok := st.Sys().(*syscall.Stat_t); ok {
		return uint64(s.Nlink)
	}
	return 1
}

// canWrite asks the system (owner, group, others, root), not the owner bit alone.
func canWrite(p string, _ fs.FileInfo) bool { return syscall.Access(p, 2) == nil } // 2 = W_OK
