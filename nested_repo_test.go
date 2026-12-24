package main

import (
	"path/filepath"
	"strings"
	"testing"
)

// A work tree or a repository inside the project ("git worktree add
// .claude/worktrees/x") is not a changed file: not in the lists, not in the
// branch marks, not in the index. A submodule git tracks stays a changed one.
func TestNestedRepo(t *testing.T) {
	setup := func(t *testing.T) string {
		dir := t.TempDir()
		run(t, dir, "git", "init", "-q", "-b", "main")
		run(t, dir, "git", "config", "user.name", "t")
		run(t, dir, "git", "config", "user.email", "t@t")
		radarWrite(t, dir, "a.txt", "1\n")
		run(t, dir, "git", "add", ".")
		run(t, dir, "git", "commit", "-qm", "one")
		run(t, dir, "git", "worktree", "add", "-q", "-b", "side", filepath.Join(dir, ".claude", "worktrees", "agent-x"))
		run(t, dir, "git", "init", "-q", filepath.Join(dir, "empty")) // no commit: "git add -A" fails on it
		return dir
	}
	s := &server{}
	t.Run("nothing else changed", func(t *testing.T) {
		dir := setup(t)
		if by := radarFiles(t, s.gitChanges(dir)); len(by) != 0 {
			t.Errorf("gitchanges: %v", by)
		}
		if r := gitShowWorkTree(dir); len(r["files"].([]map[string]any)) != 0 || r["total"] != 0 {
			t.Errorf("the git screen: %v", r)
		}
		if st := gitStatusOf(dir); st == nil || len(st.paths) != 0 || len(st.entries) != 0 || strings.Contains(st.branch["flags"].(string), "?") {
			t.Errorf("the branch: %+v", st)
		}
		if left, err := addAll(dir); err != nil || len(left) != 0 {
			t.Errorf("addAll: %v %v", left, err)
		}
		if got := gitOut(t, dir, "ls-files"); got != "a.txt\n" {
			t.Errorf("the index: %q", got)
		}
	})
	t.Run("the other files are taken", func(t *testing.T) {
		dir := setup(t)
		radarWrite(t, dir, "a.txt", "2\n")
		radarWrite(t, dir, "new/мой файл.txt", "n\n")
		radarWrite(t, dir, "block.txt", "<<<<<<< a\n1\n=======\n2\n>>>>>>> b\n")
		if by := radarFiles(t, s.gitChanges(dir)); len(by) != 3 || by["new/мой файл.txt"] == nil {
			t.Errorf("gitchanges: %v", by)
		}
		if left, err := addAll(dir); err != nil || len(left) != 1 || left[0] != "block.txt" {
			t.Errorf("addAll: %v %v", left, err)
		}
		if got := gitOut(t, dir, "diff", "--cached", "--name-only", "-z"); got != "a.txt\x00new/мой файл.txt\x00" {
			t.Errorf("the index: %q", got)
		}
	})
	t.Run("a tracked submodule", func(t *testing.T) {
		dir := setup(t)
		wt := ".claude/worktrees/agent-x"
		run(t, dir, "git", "add", wt)
		run(t, dir, "git", "commit", "-qm", "gitlink")
		run(t, filepath.Join(dir, wt), "git", "commit", "-q", "--allow-empty", "-m", "two")
		if by := radarFiles(t, s.gitChanges(dir)); len(by) != 1 || by[wt] == nil {
			t.Errorf("gitchanges: %v", by)
		}
		if _, err := addAll(dir); err != nil {
			t.Error(err)
		}
		if got := gitOut(t, dir, "diff", "--cached", "--name-only"); got != wt+"\n" {
			t.Errorf("the index: %q", got)
		}
	})
}
