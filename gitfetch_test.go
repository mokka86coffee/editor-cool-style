package main

import (
	"path/filepath"
	"testing"
)

// Р62: the answer of a fetch says whether it moved any ref: a new commit, a
// new branch, a new tag or nothing at all.
func TestFetchSaysWhetherRefsChanged(t *testing.T) {
	t.Setenv("GIT_CONFIG_GLOBAL", "/dev/null") // the owner's settings (signing) stay out
	t.Setenv("GIT_CONFIG_NOSYSTEM", "1")
	d := t.TempDir()
	far, repo, other := filepath.Join(d, "far.git"), filepath.Join(d, "repo"), filepath.Join(d, "other")
	run(t, d, "git", "init", "-q", "--bare", far)
	run(t, d, "git", "init", "-q", other)
	commit := func(msg string) {
		run(t, d, "git", "-C", other, "-c", "user.name=t", "-c", "user.email=t@t", "commit", "-q", "--allow-empty", "-m", msg)
	}
	commit("first")
	run(t, d, "git", "-C", other, "branch", "-M", "main")
	run(t, d, "git", "-C", other, "remote", "add", "origin", far)
	run(t, d, "git", "-C", other, "push", "-q", "origin", "main")
	run(t, d, "git", "clone", "-q", "-b", "main", far, repo)
	fetch := func(what string, want bool) {
		t.Helper()
		if res := gitFetch(repo); res["ok"] != true || res["changed"] != want {
			t.Errorf("%s: answer %v, want changed %v", what, res, want)
		}
	}
	fetch("just cloned", false)
	commit("second")
	run(t, d, "git", "-C", other, "push", "-q", "origin", "main")
	fetch("a new commit", true)
	fetch("the same again", false)
	run(t, d, "git", "-C", other, "push", "-q", "origin", "main:feat")
	fetch("a new branch", true)
	run(t, d, "git", "-C", other, "tag", "v1")
	run(t, d, "git", "-C", other, "push", "-q", "origin", "v1")
	fetch("a new tag", true)
	fetch("nothing again", false)
}
