// The git screen's history: the branch list and graph, what a commit or the working tree changed, and patches.
package main

import (
	"bytes"
	"fmt"
	"os"
	"path/filepath"
	"regexp"
	"sort"
	"strconv"
	"strings"
	"time"
	"unicode/utf8"
)

// hashRe is a commit id, short or full: 40 hex digits in a SHA-1 repository, 64 in a SHA-256 one.
var hashRe = regexp.MustCompile(`^[0-9a-f]{7,64}$`)

// workTree stands for "what is changed right now and not committed yet" where a commit hash is expected.
const workTree = "WORKTREE"

const (
	maxRemotes = 15 // remote branches listed: the most recently updated ones
	graphDays  = 14 // branches touched within this many days are drawn in the graph
)

// maxFiles is how many changed files gitshow lists; "total" tells how many there are when it is more.
const maxFiles = 400

// goodRef says whether name can be a branch (or remote) name. git itself
// judges it, so any name git allows passes (Cyrillic, "#", "&"), and nothing
// that could read as an option or as revision syntax ("..", "@{", "^", ":",
// HEAD, "@") does.
func goodRef(name string) bool {
	if name == "" || name == "HEAD" || name == "@" || name[0] == '-' || strings.ContainsRune(name, 0) {
		return false
	}
	_, err := git(os.TempDir(), "check-ref-format", "refs/heads/"+name)
	return err == nil
}

// gitLog returns every local branch, the most recently updated remote
// branches, and a commit graph. Which graph depends on extra: empty is the
// current branch, a branch name is that branch, "*" is every branch touched
// lately drawn together. A local branch always comes with its upstream, so
// commits waiting on the remote are visible.
func gitLog(dir, extra string) map[string]any {
	st := gitStatus(dir)
	if st == nil {
		return fail("not a repository")
	}
	cur, _ := st["branch"].(string)
	const format = "--format=%(refname:short)%1f%(objectname)%1f%(committerdate:unix)%1f%(upstream:track,nobracket)%1f%(upstream:short)"
	fresh := time.Now().Add(-graphDays * 24 * time.Hour).Unix()
	args := []string{"log", "--date-order", "-n", "200", "--format=%H%x1f%P%x1f%an%x1f%ct%x1f%s%x1f%D%x1e"}
	all := extra == "*"                // every recent branch in one graph; otherwise the graph of one branch
	withUpstream := func(ref string) { // a branch and what is waiting for it on the remote
		args = append(args, ref)
		if _, err := git(dir, "rev-parse", "--verify", "--quiet", ref+"@{upstream}"); err == nil {
			args = append(args, ref+"@{upstream}")
		}
	}
	head := ""
	if out, err := git(dir, "rev-parse", "--verify", "--quiet", "HEAD"); err == nil {
		head = strings.TrimSpace(string(out))
	}
	scope := ""
	// on a branch with no commit yet HEAD names nothing, and git log fails on
	// it outright: the other branches are drawn without it
	if (all && head != "") || extra == "" {
		withUpstream("HEAD")
	}
	read := func(ns string, more ...string) []map[string]any {
		list := []map[string]any{}
		out, _ := git(dir, append([]string{"for-each-ref", ns, format}, more...)...)
		for _, ln := range strings.Split(strings.TrimSpace(string(out)), "\n") {
			f := strings.Split(ln, "\x1f")
			if len(f) < 4 || f[0] == "" || strings.HasSuffix(f[0], "/HEAD") || (ns == "refs/remotes" && !strings.Contains(f[0], "/")) {
				continue
			}
			tip, _ := strconv.ParseInt(f[2], 10, 64)
			var ahead, behind int
			for _, part := range strings.Split(f[3], ", ") {
				fmt.Sscanf(part, "ahead %d", &ahead)
				fmt.Sscanf(part, "behind %d", &behind)
			}
			up := ""
			if len(f) > 4 && !strings.Contains(f[3], "gone") {
				up = f[4] // the remote branch this one is tied to, if it still exists
			}
			list = append(list, map[string]any{"n": f[0], "h": f[1], "tip": tip, "ahead": ahead, "behind": behind, "cur": ns == "refs/heads" && f[0] == cur, "remote": ns == "refs/remotes", "up": up})
		}
		return list
	}
	locals := read("refs/heads") // all of them
	sort.SliceStable(locals, func(i, j int) bool {
		if ci, cj := locals[i]["cur"].(bool), locals[j]["cur"].(bool); ci != cj {
			return ci
		}
		return locals[i]["tip"].(int64) > locals[j]["tip"].(int64)
	})
	remotes := read("refs/remotes", "--sort=-committerdate") // newest first: a new one pushes the oldest out
	known := map[string]bool{}
	for _, b := range remotes {
		known[b["n"].(string)] = true
	}
	for _, b := range locals { // not tied to anything, but a branch of the same name sits on origin
		if b["up"] == "" && known["origin/"+b["n"].(string)] {
			b["up"] = "origin/" + b["n"].(string)
		}
	}
	if len(remotes) > maxRemotes {
		remotes = remotes[:maxRemotes]
	}
	if all {
		for _, b := range append(append([]map[string]any{}, locals...), remotes...) {
			if b["tip"].(int64) >= fresh {
				ns := "refs/heads/"
				if b["remote"].(bool) {
					ns = "refs/remotes/"
				}
				args = append(args, ns+b["n"].(string))
			}
		}
	} else if extra != "" && goodRef(extra) {
		if _, err := git(dir, "rev-parse", "--verify", "--quiet", "refs/heads/"+extra); err == nil {
			withUpstream("refs/heads/" + extra)
			scope = extra
		} else if _, err := git(dir, "rev-parse", "--verify", "--quiet", "refs/remotes/"+extra); err == nil {
			args = append(args, "refs/remotes/"+extra)
			scope = extra
		}
	}
	if !all && scope == "" && extra != "" { // the asked branch is gone: fall back to the current one
		withUpstream("HEAD")
	}
	commits := []map[string]any{}
	if out, err := git(dir, args...); err == nil {
		for _, rec := range strings.Split(string(out), "\x1e") {
			f := strings.Split(strings.TrimLeft(rec, "\n"), "\x1f")
			if len(f) < 6 {
				continue
			}
			t, _ := strconv.ParseInt(f[3], 10, 64)
			commits = append(commits, map[string]any{"h": f[0], "p": strings.Fields(f[1]), "a": f[2], "t": t, "s": f[4], "d": f[5]})
		}
	}
	prefix := "" // where the opened folder sits inside the repository: git speaks in paths from the repository top
	if out, err := git(dir, "rev-parse", "--show-prefix"); err == nil {
		prefix = strings.TrimSpace(string(out))
	}
	fl, _ := st["flags"].(string)
	dirty := strings.Trim(fl, "$") != "" // something differs from the last commit, or there is none yet (a stash alone does not count)
	if dirty && !strings.ContainsAny(fl, "?=") {
		// the marks speak of the index too: a file added to it and then
		// deleted from disk is marked, yet the working tree is the last commit
		_, err := git(dir, "diff", "--quiet", workBase(dir))
		dirty = err != nil
	}
	return map[string]any{"ok": true, "head": head, "dirty": dirty, "prefix": prefix, "branch": cur, "branches": locals, "remotes": remotes, "maxRemotes": maxRemotes, "commits": commits, "flags": st["flags"], "all": all, "scope": scope}
}

// diffBase picks what a commit is compared with: its first parent, or nothing
// for the very first commit.
func diffBase(dir, hash string) string {
	if out, err := git(dir, "rev-parse", "--verify", "--quiet", hash+"^1"); err == nil {
		return strings.TrimSpace(string(out))
	}
	return ""
}

// gitShow lists the files a commit changed, with added and removed line counts.
func gitShow(dir, hash string) map[string]any {
	if hash == workTree {
		return gitShowWorkTree(dir)
	}
	if !hashRe.MatchString(hash) {
		return fail("bad hash")
	}
	// a tree or a file has the same shape as a commit hash, and git would show
	// it too: ^{commit} makes git refuse anything that is not a commit (a tag
	// object is taken as the commit it points at)
	hash += "^{commit}"
	meta, err := git(dir, "show", "-s", "--format=%an%x1f%ct%x1f%B", hash)
	if err != nil {
		return fail("commit not found")
	}
	m := strings.SplitN(string(meta), "\x1f", 3)
	var ns, nu []byte
	if base := diffBase(dir, hash); base != "" {
		ns, _ = git(dir, "diff", "-z", "-M", "--name-status", base, hash)
		nu, _ = git(dir, "diff", "-z", "-M", "--numstat", base, hash)
	} else {
		ns, _ = git(dir, "show", "-z", "--format=", "-M", "--name-status", hash)
		nu, _ = git(dir, "show", "-z", "--format=", "-M", "--numstat", hash)
	}
	res := map[string]any{"ok": true}
	res["files"], res["total"] = clipFiles(nameStatus(ns, nu))
	if len(m) == 3 {
		t, _ := strconv.ParseInt(m[1], 10, 64)
		msg := strings.TrimSpace(m[2])
		res["a"], res["t"], res["msg"] = m[0], t, msg
		if b := commitBody(msg); b != "" {
			res["body"] = b
		}
	}
	return res
}

// maxBody caps the commit message body gitshow returns, in bytes.
const maxBody = 4000

// commitBody is the message without its subject line, trimmed and cut to
// maxBody bytes on a rune boundary; empty when the message is the subject alone.
func commitBody(msg string) string {
	i := strings.IndexByte(msg, '\n')
	if i < 0 {
		return ""
	}
	b := strings.TrimSpace(msg[i+1:])
	if len(b) > maxBody {
		b = b[:maxBody]
		for len(b) > 0 {
			if r, n := utf8.DecodeLastRuneInString(b); r != utf8.RuneError || n != 1 {
				break
			}
			b = b[:len(b)-1]
		}
	}
	return b
}

// nameStatus turns `git diff -z --name-status` and `-z --numstat` output into
// file entries. With -z git prints names as they are, NUL-terminated, instead
// of quoting the ones with a quote, a tab or a newline in them. A rename then
// takes several fields: "R100", old, new in --name-status and "add\tdel\t",
// old, new in --numstat; the entry of a renamed file carries the old name in "from".
func nameStatus(ns, nu []byte) []map[string]any {
	counts := numCounts(nu)
	files := []map[string]any{}
	names := strings.Split(string(ns), "\x00")
	for i := 0; i+1 < len(names); i += 2 {
		k, old := names[i], ""
		if k == "" {
			break
		}
		if k[0] == 'R' || k[0] == 'C' { // status, old name, new name
			if i+2 >= len(names) {
				break
			}
			old = names[i+1]
			i++
		}
		file := map[string]any{"k": k[:1], "path": names[i+1], "add": -1, "del": -1}
		if old != "" {
			file["from"] = old
		}
		if c, ok := counts[names[i+1]]; ok {
			file["add"], file["del"] = c[0], c[1]
		}
		files = append(files, file)
	}
	return files
}

// clipFiles keeps the first maxFiles entries and says how many there were in all.
func clipFiles(files []map[string]any) ([]map[string]any, int) {
	if len(files) > maxFiles {
		return files[:maxFiles], len(files)
	}
	return files, len(files)
}

// workBase is what the working tree is compared with: the last commit, or
// git's empty tree while the repository has no commit yet (HEAD names nothing
// then and `git diff HEAD` fails). The id of the empty tree is asked from git,
// since it depends on the hash the repository uses.
func workBase(dir string) string {
	if _, err := git(dir, "rev-parse", "--verify", "--quiet", "HEAD^{commit}"); err == nil {
		return "HEAD"
	}
	// no input at all (the null device, on every system) hashes to the empty tree
	if out, err := git(dir, "hash-object", "-t", "tree", "--stdin"); err == nil && len(bytes.TrimSpace(out)) > 0 {
		return strings.TrimSpace(string(out))
	}
	return "HEAD"
}

// gitShowWorkTree lists what differs from the last commit right now: staged
// and unstaged changes together, plus new files git does not track yet.
func gitShowWorkTree(dir string) map[string]any {
	base := workBase(dir)
	ns, err := git(dir, "diff", "-z", "-M", "--name-status", base)
	if err != nil {
		return fail("commit not found")
	}
	nu, _ := git(dir, "diff", "-z", "-M", "--numstat", base)
	files := markConflicts(nameStatus(ns, nu), unmerged(dir))
	// a file taken out of the index but left on disk is both deleted (from
	// what the next commit holds) and untracked: it is listed once, as deleted
	listed := map[string]bool{}
	for _, f := range files {
		listed[f["path"].(string)] = true
	}
	// ":/" lists from the top of the repository, like the diff above does, not
	// from the opened folder; --full-name keeps the paths relative to the top
	files, total := clipFiles(files)
	// new files git does not track yet: past maxFiles they are only counted
	if out, err := git(dir, "ls-files", "-z", "--others", "--exclude-standard", "--full-name", "--", ":/"); err == nil {
		for len(out) > 0 {
			end := bytes.IndexByte(out, 0)
			if end < 0 {
				end = len(out)
			}
			if end > 0 && !listed[string(out[:end])] {
				if total++; len(files) < maxFiles {
					files = append(files, map[string]any{"k": "A", "path": string(out[:end]), "add": -1, "del": -1, "new": true})
				}
			}
			out = out[min(end+1, len(out)):]
		}
	}
	return map[string]any{"ok": true, "files": files, "total": total, "a": "", "t": time.Now().Unix(), "msg": "Незакоммиченные изменения"}
}

// unmerged names the files git holds in conflict (a merge, a rebase or a stash
// pop that stopped): every unmerged XY state of `git status` (DD AU UD UA DU
// AA UU) is an unmerged index entry. `git ls-files -u -z` reads the index
// only and prints one line per stage ("<mode> <object> <stage>\t<path>"), up
// to three for one path, so the paths are taken after the tab once each.
func unmerged(dir string) map[string]bool {
	set := map[string]bool{}
	out, err := git(dir, "ls-files", "-u", "-z")
	if err != nil {
		return set
	}
	for _, l := range strings.Split(string(out), "\x00") {
		if i := strings.IndexByte(l, '\t'); i >= 0 && i+1 < len(l) {
			set[l[i+1:]] = true
		}
	}
	return set
}

// markConflicts sets "conflict": true on the entries of the files in conflict
// and puts them first, in their own order, so the list the server clips keeps
// them; a file in conflict that the diff did not list is added as changed.
func markConflicts(files []map[string]any, set map[string]bool) []map[string]any {
	if len(set) == 0 {
		return files
	}
	first, rest, seen := []map[string]any{}, []map[string]any{}, map[string]bool{}
	for _, f := range files {
		p := f["path"].(string)
		if set[p] && !seen[p] {
			seen[p] = true
			f["conflict"] = true
			first = append(first, f)
		} else if !set[p] {
			rest = append(rest, f)
		}
	}
	names := []string{}
	for p := range set {
		if !seen[p] {
			names = append(names, p)
		}
	}
	sort.Strings(names)
	for _, p := range names {
		first = append(first, map[string]any{"k": "M", "path": p, "add": -1, "del": -1, "conflict": true})
	}
	return append(first, rest...)
}

// specs limits a diff to one file; a renamed file needs its old name as well,
// or git sees only the new name and shows the whole file as added.
func specs(path, from string) []string {
	s := []string{"--", ":(top,literal)" + path}
	if from != "" && from != path && !strings.ContainsRune(from, 0) {
		s = append(s, ":(top,literal)"+from)
	}
	return s
}

// gitDiffWorkTree is the patch of one file against the last commit. A file git
// does not track yet is shown whole, as added.
func gitDiffWorkTree(dir, path, from string) map[string]any {
	out, err := git(dir, append([]string{"diff", "-M", "--unified=3", workBase(dir)}, specs(path, from)...)...)
	if err != nil {
		return fail("cannot read the diff")
	}
	if len(bytes.TrimSpace(out)) == 0 { // untracked: there is nothing to compare with
		top, err := git(dir, "rev-parse", "--show-toplevel")
		if err != nil {
			return fail("cannot read the diff")
		}
		// Only a file git itself lists as new is read from disk: an unchanged
		// file has no patch, and a path that leads out of the repository
		// ("../x", a link) must not be read at all.
		if nu, err := git(dir, "ls-files", "--others", "--exclude-standard", "--", ":(top,literal)"+path); err != nil || len(bytes.TrimSpace(nu)) == 0 {
			return map[string]any{"ok": true, "patch": ""}
		}
		full := filepath.Join(strings.TrimSpace(string(top)), filepath.FromSlash(path))
		st, err := os.Lstat(full)
		if err == nil && st.Mode()&os.ModeSymlink != 0 {
			// a link is shown the way git stores it, as the path it points
			// at: what is behind it is never read. A path may hold a line
			// break; each of its lines is an added line of the patch
			to, err := os.Readlink(full)
			if err != nil {
				return map[string]any{"ok": true, "patch": ""}
			}
			lines := strings.Split(to, "\n")
			p := fmt.Sprintf("@@ -0,0 +1,%d @@\n+%s\n", len(lines), strings.Join(lines, "\n+"))
			return map[string]any{"ok": true, "patch": strings.ToValidUTF8(p, "?"), "cut": false}
		}
		if err != nil || !st.Mode().IsRegular() || st.Size() == 0 { // an empty file has no lines to show
			return map[string]any{"ok": true, "patch": ""}
		}
		if st.Size() > maxFile {
			return map[string]any{"ok": true, "patch": "Binary files differ"}
		}
		b, err := os.ReadFile(full)
		if err != nil || bytes.IndexByte(b, 0) >= 0 {
			return map[string]any{"ok": true, "patch": "Binary files differ"}
		}
		lines := strings.Split(strings.TrimSuffix(strings.ReplaceAll(string(b), "\r\n", "\n"), "\n"), "\n")
		var sb strings.Builder
		fmt.Fprintf(&sb, "@@ -0,0 +1,%d @@\n", len(lines))
		for _, l := range lines {
			sb.WriteString("+" + l + "\n")
		}
		out = []byte(sb.String())
	}
	cut := false
	if len(out) > 300<<10 {
		out, cut = out[:300<<10], true
	}
	return map[string]any{"ok": true, "patch": strings.ToValidUTF8(string(out), "?"), "cut": cut}
}

// gitDiff returns the patch of one file in one commit; from is its old name when it was renamed.
func gitDiff(dir, hash, path, from string) map[string]any {
	if hash == workTree && path != "" && !strings.ContainsRune(path, 0) {
		return gitDiffWorkTree(dir, path, from)
	}
	if !hashRe.MatchString(hash) || path == "" || strings.ContainsRune(path, 0) {
		return fail("bad request")
	}
	hash += "^{commit}" // only a commit, as in gitShow
	// git reports paths from the top of the repository, but reads a plain path as relative to the opened folder:
	// say so explicitly, and take the name literally (no wildcards)
	spec := specs(path, from)
	var out []byte
	var err error
	if base := diffBase(dir, hash); base != "" {
		out, err = git(dir, append([]string{"diff", "-M", "--unified=3", base, hash}, spec...)...)
	} else {
		out, err = git(dir, append([]string{"show", "--format=", "-M", "--unified=3", hash}, spec...)...)
	}
	if err != nil {
		return fail("cannot read the diff")
	}
	cut := false
	if len(out) > 300<<10 {
		out, cut = out[:300<<10], true
	}
	if !utf8.Valid(out) {
		out = []byte(strings.ToValidUTF8(string(out), "?"))
	}
	return map[string]any{"ok": true, "patch": string(out), "cut": cut}
}
