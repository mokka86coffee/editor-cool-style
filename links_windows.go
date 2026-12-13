//go:build windows

// Files on Windows: the link count is not in os.Stat, so save always renames there; there is no
// open flag that refuses a symlink, the Lstat check in save is what refuses it.
package main

import "io/fs"

const oNoFollow = 0

func linkCount(fs.FileInfo) uint64 { return 1 }

// canWrite: the read-only attribute, which Go shows as a missing write bit.
func canWrite(_ string, st fs.FileInfo) bool { return st.Mode().Perm()&0o200 != 0 }
