package main

import "testing"

// badRepoPath gives the same answer on every system.
func TestBadRepoPath(t *testing.T) {
	for f, bad := range map[string]bool{
		"":                 true,
		"a\x00b":           true,
		"/etc/passwd":      true,
		`\etc\passwd`:      true,
		`\\server\share\x`: true,
		"//server/share/x": true,
		`\\?\C:\x`:         true,
		`\\.\pipe\x`:       true,
		"C:":               true,
		"c:x":              true,
		`C:\Windows`:       true,
		"C:/Windows":       true,
		"..":               true,
		"../a":             true,
		`..\a`:             true,
		"a/../../b":        true,
		`a\..\..\b`:        true,
		`a/..\b`:           true,
		"a/..":             true,
		"a.txt":            false,
		"dir/a.txt":        false,
		`dir\a.txt`:        false,
		"with space.txt":   false,
		"папка/файл.txt":   false,
		"-x.txt":           false,
		":(glob)x":         false,
		":/x":              false,
		"ab:c":             false,
		"..a/b..":          false,
		"a/.../b":          false,
		"1:x":              false,
	} {
		if got := badRepoPath(f); got != bad {
			t.Errorf("badRepoPath(%q) = %v, want %v", f, got, bad)
		}
	}
}
