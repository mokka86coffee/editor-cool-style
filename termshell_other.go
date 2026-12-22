//go:build !darwin && !linux

package main

// shellZsh: there is no live shell here, each line gets a shell of its own (runSteps).
func shellZsh() (string, bool) { return "", false }
