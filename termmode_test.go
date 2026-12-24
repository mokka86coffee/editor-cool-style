package main

import (
	"runtime"
	"testing"
)

// Which way the terminal goes: the system, BEACON_TERM and the shell of the user.
// Windows (and whatever has no pseudo terminal here) always goes line by line.
func TestTermMode(t *testing.T) {
	unix := runtime.GOOS == "darwin" || runtime.GOOS == "linux"
	for _, w := range []struct{ env, shell, mode string }{
		{"", "/bin/zsh", "zle"},
		{"zle", "/bin/zsh", "zle"},
		{"other", "/bin/zsh", "zle"},
		{"shell", "/bin/zsh", "shell"},
		{"line", "/bin/zsh", "line"},
		{"", "/bin/bash", "line"},
		{"zle", "/bin/bash", "line"},
		{"shell", "/bin/bash", "line"},
		{"line", "/bin/bash", "line"},
	} {
		t.Setenv("BEACON_TERM", w.env)
		t.Setenv("BEACON_SHELL", w.shell)
		want, zsh := w.mode, w.shell
		if !unix {
			want = "line"
		}
		if want == "line" {
			zsh = ""
		}
		if mode, sh := termMode(); mode != want || sh != zsh {
			t.Errorf("BEACON_TERM=%q, %s: %q %q, want %q %q", w.env, w.shell, mode, sh, want, zsh)
		}
	}
}
