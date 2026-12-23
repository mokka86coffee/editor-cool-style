// Git for the editor: the branch, committed text, status marks, fetch and the two deleting commands.
package main

import (
	"bytes"
	"context"
	"fmt"
	"os"
	"os/exec"
	"path/filepath"
	"strings"
	"sync"
	"time"
)

// gitBranch reads the current branch straight from .git/HEAD of the opened
// folder or the nearest parent that has one (no git binary needed). It returns
// "" when the folder is not in a repository, and a short hash when HEAD is
// detached.
func gitBranch(dir string) (string, bool) {
	for i := 0; i < 16; i++ {
		gitPath := filepath.Join(dir, ".git")
		if st, err := os.Stat(gitPath); err == nil {
			if !st.IsDir() { // a worktree or submodule: the file points at the real git folder
				b, err := os.ReadFile(gitPath)
				if err != nil {
					return "", false
				}
				p := strings.TrimSpace(strings.TrimPrefix(strings.TrimSpace(string(b)), "gitdir:"))
				if !filepath.IsAbs(p) {
					p = filepath.Join(dir, p)
				}
				gitPath = p
			}
			b, err := os.ReadFile(filepath.Join(gitPath, "HEAD"))
			if err != nil {
				return "", false
			}
			head := strings.TrimSpace(string(b))
			if ref, ok := strings.CutPrefix(head, "ref: "); ok {
				return strings.TrimPrefix(ref, "refs/heads/"), false
			}
			if len(head) > 7 {
				head = head[:7]
			}
			return head, true
		}
		parent := filepath.Dir(dir)
		if parent == dir {
			break
		}
		dir = parent
	}
	return "", false
}

// gitHead returns the committed text of a file, for the changed-line marks.
func (s *server) gitHead(root, rel string) map[string]any {
	p, err := resolveIn(root, rel)
	if err != nil {
		return fail(err.Error())
	}
	in, err := filepath.Rel(root, p)
	if err != nil {
		return fail("bad path")
	}
	// cat-file blob: a folder is a tree in git, and "show" would list it
	out, err := git(root, "cat-file", "blob", "HEAD:./"+filepath.ToSlash(in))
	if err != nil || len(out) > 2<<20 || bytes.IndexByte(out[:min(len(out), 4096)], 0) >= 0 {
		return map[string]any{"ok": true, "none": true} // not in a repository, a new file, a folder, or not text
	}
	return map[string]any{"ok": true, "text": strings.ReplaceAll(strings.ToValidUTF8(string(out), "?"), "\r\n", "\n")}
}

// ---------- git, read-only ----------

// gitPaths is where git keeps, for one folder, the files read on every "branch"
// poll. Only the places are remembered, never what is in them.
type gitPaths struct {
	repo string    // the repository they belong to (gitRepoMark)
	op   [4]string // rebase-merge, rebase-apply, CHERRY_PICK_HEAD, MERGE_HEAD
	// the stash is shared by all worktrees: a file of its own, or a line in packed-refs, or inside the reftable folder
	stash, packed, reftable string
}

var gitPathsOf = struct {
	sync.Mutex
	m map[string]*gitPaths // by the real path of the folder
}{m: map[string]*gitPaths{}}

var evalSymlinks = filepath.EvalSymlinks // a variable for the tests

// gitPathsFor asks git for the paths of dir once and then answers from memory
// for as long as dir belongs to the same repository. The paths come from
// `git rev-parse --git-path`, so a linked worktree gets its own state files and
// the shared stash. nil when git fails.
func gitPathsFor(dir string) *gitPaths {
	real, err := evalSymlinks(dir) // git answers relative to the real folder
	repo := ""
	if err == nil {
		repo = gitRepoMark(real)
	} else {
		real = dir // a volume where links cannot be resolved: ask git every time, remember nothing
	}
	gitPathsOf.Lock()
	p := gitPathsOf.m[real]
	gitPathsOf.Unlock()
	if p != nil && repo != "" && p.repo == repo {
		return p
	}
	args := []string{"rev-parse"}
	for _, n := range []string{"rebase-merge", "rebase-apply", "CHERRY_PICK_HEAD", "MERGE_HEAD", "refs/stash", "packed-refs"} {
		args = append(args, "--git-path", n)
	}
	out, err := git(real, append(args, "--git-common-dir")...)
	if err != nil {
		return nil
	}
	l := strings.Split(strings.TrimSpace(string(out)), "\n")
	if len(l) != 7 {
		return nil
	}
	for i := range l {
		l[i] = strings.TrimSpace(l[i])
		if !filepath.IsAbs(l[i]) {
			l[i] = filepath.Join(real, l[i])
		}
	}
	p = &gitPaths{repo: repo, op: [4]string(l[:4]), stash: l[4], packed: l[5], reftable: filepath.Join(l[6], "reftable")}
	if repo != "" {
		gitPathsOf.Lock()
		gitPathsOf.m[real] = p
		gitPathsOf.Unlock()
	}
	return p
}

// gitRepoMark tells which repository dir is in without starting git: the
// nearest .git folder, or the .git file of a worktree or submodule with its
// text. "" when there is none.
func gitRepoMark(dir string) string {
	for {
		p := filepath.Join(dir, ".git")
		if st, err := os.Stat(p); err == nil {
			if !st.IsDir() {
				b, _ := os.ReadFile(p)
				return p + "\n" + string(b)
			}
			if _, err := os.Lstat(filepath.Join(p, "HEAD")); err == nil { // without HEAD git looks further up
				if real, err := filepath.EvalSymlinks(p); err == nil {
					return real
				}
			}
		}
		up := filepath.Dir(dir)
		if up == dir {
			return ""
		}
		dir = up
	}
}

// gitOp names the operation that left the repository of dir half done, by the
// files git keeps for it: "rebase" (rebase-merge or rebase-apply), "cherry"
// (CHERRY_PICK_HEAD), "merge" (MERGE_HEAD), or "" for none, or when git fails.
func gitOp(dir string) string {
	p := gitPathsFor(dir)
	if p == nil {
		return ""
	}
	for i, name := range []string{"rebase", "rebase", "cherry", "merge"} {
		if _, err := os.Stat(p.op[i]); err == nil {
			return name
		}
	}
	return ""
}

// gitHasStash tells whether the repository of dir has a stash. It reads the
// files of the ref itself; git is asked only when they cannot tell: refs kept
// as a reftable, or a ref file that is not a plain hash.
func gitHasStash(dir string) bool {
	if p := gitPathsFor(dir); p != nil {
		if _, err := os.Stat(p.reftable); os.IsNotExist(err) {
			b, err := os.ReadFile(p.stash)
			if err == nil && isHash(strings.TrimSpace(string(b))) {
				return true
			}
			if os.IsNotExist(err) { // looked at second: git writes packed-refs before it removes the file
				b, err = os.ReadFile(p.packed)
				if err == nil || os.IsNotExist(err) {
					return bytes.Contains(b, []byte(" refs/stash\n"))
				}
			}
		}
	}
	_, err := git(dir, "rev-parse", "--verify", "--quiet", "refs/stash")
	return err == nil
}

// isHash: a full object name, SHA-1 or SHA-256.
func isHash(s string) bool {
	return (len(s) == 40 || len(s) == 64) && strings.Trim(s, "0123456789abcdef") == ""
}

// git runs a git command in dir and returns its output. Nothing here writes to
// the repository: no fetch, no checkout, and no optional index locks.
func git(dir string, args ...string) ([]byte, error) {
	ctx, cancel := context.WithTimeout(context.Background(), 6*time.Second)
	defer cancel()
	cmd := exec.CommandContext(ctx, "git", append([]string{"-C", dir, "--no-optional-locks", "-c", "core.quotepath=false"}, args...)...)
	cmd.Env = append(os.Environ(), "GIT_OPTIONAL_LOCKS=0", "LC_ALL=C")
	return cmd.Output()
}

// netWait is how long a git command that talks to the remote (fetch, the
// delete on the server) may take; then it is stopped with all it started.
var netWait = 45 * time.Second

// gitFetch updates what is known about the remote (git fetch). It is the one
// git command here that touches the network and the repository, and it only
// moves remote-tracking refs: no merge, no checkout. It never asks anything:
// if the remote wants a password typed in, it fails instead of hanging.
// "changed" in the answer: some ref is not what it was before the fetch. If
// the refs could not be read, it is true: the page then reads everything again.
func gitFetch(dir string) map[string]any {
	refs := func() ([]byte, error) { return git(dir, "for-each-ref", "--format=%(objectname) %(refname)") }
	before, err0 := refs()
	ctx, cancel := context.WithTimeout(context.Background(), netWait)
	defer cancel()
	cmd := exec.CommandContext(ctx, "git", "-C", dir, "fetch", "--quiet")
	cmd.Env = append(os.Environ(), "GIT_TERMINAL_PROMPT=0", "LC_ALL=C")
	if os.Getenv("GIT_SSH_COMMAND") == "" {
		cmd.Env = append(cmd.Env, "GIT_SSH_COMMAND=ssh -oBatchMode=yes")
	}
	out, err := groupOutput(cmd, true)
	if ctx.Err() != nil {
		return fail("fetch timed out")
	}
	if err != nil {
		msg := strings.TrimSpace(string(out))
		if i := strings.IndexByte(msg, '\n'); i >= 0 {
			msg = msg[:i]
		}
		if len(msg) > 160 {
			msg = msg[:160]
		}
		if msg == "" {
			msg = "fetch failed"
		}
		return fail(msg)
	}
	after, err := refs()
	return map[string]any{"ok": true, "changed": err0 != nil || err != nil || !bytes.Equal(before, after)}
}

// ---------- the two commands that delete ----------

// firstLine trims git's answer to something that fits in a caption.
func firstLine(out []byte, fallback string) string {
	msg := strings.TrimSpace(string(out))
	if i := strings.IndexByte(msg, '\n'); i >= 0 {
		msg = msg[:i]
	}
	if len(msg) > 160 {
		msg = msg[:160]
	}
	if msg == "" {
		return fallback
	}
	return msg
}

// gitBranchDelete removes a local branch. Without force git itself refuses a
// branch whose commits are not merged anywhere; the page then asks again.
// The current branch is never deleted.
func gitBranchDelete(dir, name string, force bool) map[string]any {
	if !goodRef(name) {
		return fail("bad branch name")
	}
	if _, err := git(dir, "rev-parse", "--verify", "--quiet", "refs/heads/"+name); err != nil {
		return fail("no such local branch")
	}
	if cur, _ := gitBranch(dir); cur == name {
		return fail("this is the current branch")
	}
	flag := "-d"
	if force {
		flag = "-D"
	}
	ctx, cancel := context.WithTimeout(context.Background(), 10*time.Second)
	defer cancel()
	cmd := exec.CommandContext(ctx, "git", "-C", dir, "branch", flag, "--", name)
	cmd.Env = append(os.Environ(), "LC_ALL=C")
	if out, err := groupOutput(cmd, true); err != nil {
		if strings.Contains(string(out), "not fully merged") {
			return fail("not merged")
		}
		return fail(firstLine(out, "could not delete the branch"))
	}
	return map[string]any{"ok": true}
}

// gitRemoteDelete removes the remote counterpart of a local branch from the
// server (git push <remote> --delete refs/heads/<branch>). main and master are
// refused. The upstream must be a branch (refs/heads/…), and it goes to push by
// its full name: a short one git would read as any refspec (a tag, HEAD).
// Like fetch, it never asks for a password.
func gitRemoteDelete(dir, name string) map[string]any {
	if !goodRef(name) {
		return fail("bad branch name")
	}
	out, err := git(dir, "for-each-ref", "--format=%(upstream:remotename)%1f%(upstream:remoteref)", "refs/heads/"+name)
	if err != nil {
		return fail("no such local branch")
	}
	f := strings.Split(strings.TrimSpace(string(out)), "\x1f")
	remote, branch := "", ""
	if len(f) == 2 && f[0] != "" && f[1] != "" {
		if !strings.HasPrefix(f[1], "refs/heads/") {
			return fail("no remote branch")
		}
		remote, branch = f[0], strings.TrimPrefix(f[1], "refs/heads/")
	} else if _, err := git(dir, "rev-parse", "--verify", "--quiet", "refs/remotes/origin/"+name); err == nil {
		remote, branch = "origin", name
	}
	if remote == "" || !goodRef(remote) || !goodRef(branch) {
		return fail("no remote branch")
	}
	if branch == "main" || branch == "master" {
		return fail("protected branch")
	}
	ctx, cancel := context.WithTimeout(context.Background(), netWait)
	defer cancel()
	cmd := exec.CommandContext(ctx, "git", "-C", dir, "push", remote, "--delete", "refs/heads/"+branch)
	cmd.Env = append(os.Environ(), "GIT_TERMINAL_PROMPT=0", "LC_ALL=C")
	if os.Getenv("GIT_SSH_COMMAND") == "" {
		cmd.Env = append(cmd.Env, "GIT_SSH_COMMAND=ssh -oBatchMode=yes")
	}
	res, err := groupOutput(cmd, true)
	if ctx.Err() != nil {
		return fail("push timed out")
	}
	if err != nil {
		if strings.Contains(string(res), "remote ref does not exist") { // already gone on the server: forget our stale copy
			_, _ = git(dir, "update-ref", "-d", "refs/remotes/"+remote+"/"+branch)
			return map[string]any{"ok": true, "deleted": remote + "/" + branch}
		}
		return fail(firstLine(res, "could not delete on the remote"))
	}
	return map[string]any{"ok": true, "deleted": remote + "/" + branch}
}

// gitStatus asks git itself for the state of the working tree and folds it
// into the same marks a shell prompt shows: = conflicts, $ stash, ✘ deleted,
// » renamed, ! modified, + staged, ? untracked, plus commits ahead and behind
// the upstream as of the last fetch. It only reads: no fetch, no index lock.
// nil when the folder is not a repository or git is not installed.
func gitStatus(dir string) map[string]any {
	ctx, cancel := context.WithTimeout(context.Background(), 3*time.Second)
	defer cancel()
	cmd := exec.CommandContext(ctx, "git", "-C", dir, "--no-optional-locks", "status", "--porcelain=v2", "--branch")
	cmd.Env = append(os.Environ(), "GIT_OPTIONAL_LOCKS=0", "LC_ALL=C")
	out, err := cmd.Output()
	if err != nil {
		return nil
	}
	var branch, oid string
	var ahead, behind int
	var conflict, deleted, renamed, modified, staged, untracked bool
	for _, ln := range strings.Split(string(out), "\n") {
		switch {
		case strings.HasPrefix(ln, "# branch.head "):
			branch = ln[len("# branch.head "):]
		case strings.HasPrefix(ln, "# branch.oid "):
			oid = ln[len("# branch.oid "):]
		case strings.HasPrefix(ln, "# branch.ab "):
			fmt.Sscanf(ln[len("# branch.ab "):], "+%d -%d", &ahead, &behind)
		case strings.HasPrefix(ln, "u "):
			conflict = true
		case strings.HasPrefix(ln, "? "):
			untracked = true
		case (strings.HasPrefix(ln, "1 ") || strings.HasPrefix(ln, "2 ")) && len(ln) > 3:
			x, y := ln[2], ln[3]
			if ln[0] == '2' {
				renamed = true
			}
			if x != '.' {
				staged = true
			}
			if y == 'M' || y == 'T' {
				modified = true
			}
			if x == 'D' || y == 'D' {
				deleted = true
			}
		}
	}
	detached := branch == "(detached)"
	if detached {
		branch = oid
		if len(branch) > 7 {
			branch = branch[:7]
		}
	}
	flags := ""
	for _, f := range []struct {
		on bool
		c  string
	}{{conflict, "="}, {gitHasStash(dir), "$"}, {deleted, "✘"}, {renamed, "»"}, {modified, "!"}, {staged, "+"}, {untracked, "?"}} {
		if f.on {
			flags += f.c
		}
	}
	return map[string]any{"branch": branch, "detached": detached, "flags": flags, "ahead": ahead, "behind": behind}
}
