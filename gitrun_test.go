package main

import (
	"os"
	"path/filepath"
	"strings"
	"testing"
)

// Р14: every git command of git.go and gitlog.go is started in one place. A
// stand-in git writes down what each of them got: a read takes no index lock,
// a write and the network never ask for a password, only the network gets the
// ssh that asks nothing.
func TestGitRunEnv(t *testing.T) {
	unixOnly(t)
	bin, dir := t.TempDir(), t.TempDir()
	log := filepath.Join(bin, "log")
	put(t, filepath.Join(bin, "git"), `#!/bin/sh
echo "$*|locks=$GIT_OPTIONAL_LOCKS|prompt=$GIT_TERMINAL_PROMPT|lc=$LC_ALL|ssh=$GIT_SSH_COMMAND" >> "$GIT_STANDIN_LOG"
case "$*" in *for-each-ref*upstream*) printf 'origin\037refs/heads/feat\n';; esac
`)
	if err := os.Chmod(filepath.Join(bin, "git"), 0o755); err != nil {
		t.Fatal(err)
	}
	t.Setenv("PATH", bin+string(os.PathListSeparator)+os.Getenv("PATH"))
	t.Setenv("GIT_STANDIN_LOG", log)
	for _, k := range []string{"GIT_OPTIONAL_LOCKS", "GIT_TERMINAL_PROMPT", "LC_ALL", "GIT_SSH_COMMAND"} {
		t.Setenv(k, "")
	}
	const rd, wr, net = "|locks=0|prompt=|lc=C|ssh=", "|locks=|prompt=0|lc=C|ssh=", "|locks=|prompt=0|lc=C|ssh=ssh -oBatchMode=yes"
	hash := strings.Repeat("a", 40)
	for _, k := range []struct {
		name, cmd, env string
		f              func()
	}{
		{"read", " rev-parse HEAD", rd, func() { _, _ = git(dir, "rev-parse", "HEAD") }},
		{"sheet", " --dst-prefix=b/", rd, func() { gitSheet(dir, hash) }},
		{"branch delete", " branch -d -- feat", wr, func() { gitBranchDelete(dir, "feat", false) }},
		{"forced branch delete", " branch -D -- feat", wr, func() { gitBranchDelete(dir, "feat", true) }},
		{"fetch", " fetch --quiet", net, func() { gitFetch(dir) }},
		{"remote delete", " push origin --delete refs/heads/feat", net, func() { gitRemoteDelete(dir, "feat") }},
	} {
		_ = os.Remove(log)
		k.f()
		got := logText(log)
		if !strings.Contains(got, k.cmd+k.env+"\n") {
			t.Errorf("%s: want %q in\n%s", k.name, k.cmd+k.env, got)
		}
	}
	// the user's own ssh command is kept
	t.Setenv("GIT_SSH_COMMAND", "myssh")
	_ = os.Remove(log)
	gitFetch(dir)
	if got := logText(log); !strings.Contains(got, " fetch --quiet|locks=|prompt=0|lc=C|ssh=myssh\n") {
		t.Errorf("own ssh command: %s", got)
	}
}

// logText is the text of a file, "" when there is none.
func logText(p string) string {
	b, _ := os.ReadFile(p)
	return string(b)
}
