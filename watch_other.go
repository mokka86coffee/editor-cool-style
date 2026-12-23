//go:build !darwin && !linux

package main

import "io/fs"

const watchFiles = false

func onlyRead(was, now fs.FileInfo) bool { return false }

// sysWatch: nothing here tells about files; the open ones are looked at every watchTick (watch.go).
type sysWatch struct{}

func sysWatchOpen() (*sysWatch, error)                          { return nil, errNoEvents }
func (w *sysWatch) add(path string, dir, git bool) (int, error) { return 0, errNoEvents }
func (w *sysWatch) drop(id int)                                 {}
func (w *sysWatch) wait() (map[int]bool, error)                 { return nil, errNoEvents }
func (w *sysWatch) close()                                      {}
