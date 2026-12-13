//go:build windows

package main

import "os"

// guardSpawn: there is no guard on Windows; a process outliving a crashed
// server is not handled there.
func guardSpawn() *os.File { return nil }

func guardKill(map[int]bool) {}
