package main

// The commit window works the way "git commit" does in a terminal: git runs
// the pre-commit hook first (linter, tests) and only then asks for the
// message. Here git is started as soon as the window opens, what the hook
// prints goes to the page, and when git calls its editor that editor is this
// same program (beaconEditor): it waits until the page hands the message over.

import (
	"bytes"
	"context"
	"encoding/json"
	"errors"
	"io"
	"os"
	"os/exec"
	"path/filepath"
	"slices"
	"sort"
	"strconv"
	"strings"
	"sync"
	"time"
)

// commitPrefix starts the name of every commit folder, followed by the pid of
// the server that made it: "beacon-commit-<pid>-<random>". The pid tells a
// folder left by a server that is gone (removed at the next remote start)
// from one in use.
const commitPrefix = "beacon-commit-"

// gitTop is the top folder of the repository the folder root belongs to.
func gitTop(root string) (string, bool) {
	top, _, ok := gitPlace(root)
	return top, ok
}

// gitPlace is gitTop and where root sits under it: "" at the top, "web/" one
// level down. No git process: the top is workTop's (repo.go).
func gitPlace(root string) (top, prefix string, ok bool) {
	real, err := filepath.EvalSymlinks(root) // as git names it
	if err != nil || gitRepoMark(real) == "" {
		return "", "", false
	}
	top = workTop(real)
	if real == top {
		return top, "", true
	}
	rel, err := filepath.Rel(top, real)
	if err != nil {
		return "", "", false
	}
	prefix = filepath.ToSlash(rel) + "/"
	if strings.HasPrefix(prefix, ".git/") { // git's own folder is no work tree
		return "", "", false
	}
	return top, prefix, true
}

// gitRefuses: git does not work in this folder at all (no git, a broken repository or somebody else's), so for the page there is none.
func gitRefuses(top string) bool {
	_, err := git(top, "rev-parse", "--show-toplevel")
	return err != nil
}

// statusHead reads the header of "git status --porcelain -b" (LC_ALL=C):
//
//	## main...origin/main [gone]    the branch, its upstream if one is set, "[gone]" if git has no such ref
//	## No commits yet on main       HEAD points at a branch that has no commits yet
//	## HEAD (no branch)             a detached HEAD: branch is ""
//
// A branch name holds neither a space nor "..", so the cuts are exact. For a
// branch with no commits git writes "[gone]" even when the upstream is there:
// then "unsure" is set and only git can tell.
func statusHead(h string) (branch string, upstream, unsure bool) {
	h = strings.TrimPrefix(h, "## ")
	if h == "HEAD (no branch)" {
		return "", false, false
	}
	h, fresh := strings.CutPrefix(h, "No commits yet on ")
	branch, up, set := strings.Cut(h, "...")
	gone := strings.HasSuffix(up, " [gone]")
	return branch, set && !gone, fresh && gone
}

func gitEnv() []string {
	env := append(os.Environ(), "GIT_TERMINAL_PROMPT=0")
	if os.Getenv("GIT_SSH_COMMAND") == "" {
		env = append(env, "GIT_SSH_COMMAND=ssh -oBatchMode=yes")
	}
	if p := shellPath(); p != "" { // hooks must find what the user's terminal finds: node, the linter, the test runner
		env = append(env, "PATH="+p)
	}
	return env
}

func gitCmd(top string, env []string, args ...string) *exec.Cmd {
	cmd := exec.Command("git", append([]string{"-C", top, "-c", "core.quotepath=false"}, args...)...)
	cmd.Env = env
	termPrepare(cmd)
	return cmd
}

// badRepoPath refuses a path that may leave the repository, the same on every
// system: empty, NUL, a start with "/" or "\" (rooted, UNC, device), a drive
// ("C:", "C:x"), a ".." part between either separator. A name that starts
// with "-" or ":" is fine: it goes to git after "--", as a literal pathspec.
func badRepoPath(f string) bool {
	if f == "" || strings.ContainsRune(f, 0) || filepath.IsAbs(f) || f[0] == '/' || f[0] == '\\' {
		return true
	}
	if len(f) >= 2 && f[1] == ':' && ('a' <= f[0]|0x20 && f[0]|0x20 <= 'z') {
		return true
	}
	for _, p := range strings.FieldsFunc(f, func(r rune) bool { return r == '/' || r == '\\' }) {
		if p == ".." {
			return true
		}
	}
	return false
}

// gitChanges lists the changed, new and deleted files of the working tree
// with git's two status letters; "staged" says whether the file is (also) in
// the index, that is, whether the next commit takes it. Paths run from the top
// of the repository; "prefix" is where the opened folder sits under it ("" at
// the top, "web/" one level down). "add" and "del" count the lines against the
// last commit, staged and unstaged together; a new untracked file counts all
// its lines (a regular file only, never through a symlink; at most 200 files
// and 8 MB per call), a binary, too big or uncounted file has -1 in both.
// "branch" is the one HEAD points at, even before its first commit; a detached
// HEAD has none. The page asks often, so this is three git processes, no more.
func (s *server) gitChanges(root string) map[string]any {
	top, prefix, ok := gitPlace(root)
	if !ok {
		return map[string]any{"ok": true, "none": true}
	}
	// the header needs only whether there is an upstream, not how far away it is
	out, err := git(top, "status", "--porcelain", "-b", "--no-ahead-behind", "-z", "--untracked-files=all")
	if err != nil {
		if gitRefuses(top) {
			return map[string]any{"ok": true, "none": true}
		}
		return fail("git status failed")
	}
	files := []map[string]any{}
	some := false
	parts := strings.Split(string(out), "\x00")
	branch, upstream, unsure := statusHead(parts[0])
	if unsure {
		_, err := git(top, "rev-parse", "--abbrev-ref", "--symbolic-full-name", "@{u}")
		upstream = err == nil
	}
	parts = parts[1:]
	for i := 0; i < len(parts); i++ {
		e := parts[i]
		if len(e) < 4 {
			continue
		}
		x, y, path := e[0:1], e[1:2], e[3:]
		if x == "?" && nestedRepo(path) {
			continue
		}
		staged := x != " " && x != "?"
		some = some || staged
		f := map[string]any{"x": x, "y": y, "path": path, "staged": staged, "partly": staged && y != " ", "add": -1, "del": -1}
		if x == "R" || x == "C" { // the next entry is where it came from
			if i+1 < len(parts) {
				f["from"] = parts[i+1]
				i++
			}
		}
		files = append(files, f)
		if len(files) >= 2000 {
			break
		}
	}
	// line counts: one diff of the whole working tree against the last commit
	nu, _ := git(top, "diff", "-z", "-M", "--numstat", workBase(top))
	counts := numCounts(nu)
	bud := &lineBudget{files: 200, bytes: 8 << 20} // untracked files: the first 200 in git's order, 8 MB in all
	for _, f := range files {
		path := f["path"].(string)
		if st, err := os.Lstat(filepath.Join(top, filepath.FromSlash(path))); err == nil && !badRepoPath(path) {
			f["mt"] = st.ModTime().UnixMilli() // when it last changed: the radar labels the freshest files
		}
		if c, ok := counts[path]; ok {
			f["add"], f["del"] = c[0], c[1]
		} else if f["x"] == "?" && !badRepoPath(path) {
			f["add"] = fileLines(filepath.Join(top, filepath.FromSlash(path)), bud)
			if f["add"] != -1 {
				f["del"] = 0
			}
		}
	}
	return map[string]any{"ok": true, "files": files, "anyStaged": some, "branch": branch, "upstream": upstream, "prefix": prefix}
}

// gitChangesAdd is gitChanges after addAll: opening the commit window takes
// everything (D144), a file resolved after a merge conflict included, so the
// ticks show what git really has. A file that still holds a conflict block is
// left out: a merge conflict stays unresolved until it is fixed on disk. The
// answer then says so as gitPrep would (conflictStop), and the page does not
// call it. "rev" is the state after the git add: its event has nothing new for
// the page.
func (s *server) gitChangesAdd(root string) map[string]any {
	var stop map[string]any
	if top, ok := gitTop(root); ok {
		untickedFrom.Lock()
		for k := range untickedFrom.m {
			if k[0] == top {
				delete(untickedFrom.m, k)
			}
		}
		untickedFrom.Unlock()
		left, err := addAll(top)
		s.repoTouch()
		if err != nil && !gitRefuses(top) {
			return fail("git could not change the index")
		}
		if len(left) > 0 { // else gitPrep looks for the conflicts in the index
			stop = conflictStop(top, left)
		}
	}
	rev := s.repoSettle(root)
	res := s.gitChanges(root)
	for k, v := range stop {
		res[k] = v
	}
	return withRev(res, rev)
}

// conflictStop is the answer to a commit that must not start: "markers" are the
// files in conflict (commitConflicts) with those addAll left out, "markErr"
// says that git could not tell. nil: nothing stops it.
func conflictStop(top string, left []string) map[string]any {
	m, err := commitConflicts(top)
	if err != nil {
		return map[string]any{"ok": true, "markErr": err.Error()}
	}
	if m = mergeSorted(m, left); len(m) > 0 {
		return map[string]any{"ok": true, "markers": m}
	}
	return nil
}

// addAll is "git add -A" without the files that still hold a conflict block
// (markerFiles); it names those it left out. Taken into the index, a file in
// conflict would count as resolved, and "git reset" cannot bring the conflict
// back. Git takes a file in conflict even when an exclude pathspec names it,
// so with a file to leave out the others are named one by one, through stdin
// (no limit on the command line). When git cannot tell which files hold a
// block, nothing is added. A repository inside this one (nestedRepo) is left out
// by an exclude pathspec: git would take it as a gitlink, or fail as a whole on
// one without commits.
func addAll(top string) ([]string, error) {
	left, rest, nested, err := markerFiles(top)
	if err != nil {
		return nil, err
	}
	if len(left) == 0 && len(nested) == 0 {
		return nil, gitIndex(top, nil, "add", "-A")
	}
	if len(rest) == 0 {
		return left, nil
	}
	var in strings.Builder
	for _, p := range rest {
		in.WriteString(":(top,literal)" + p + "\x00")
	}
	for _, p := range nested {
		in.WriteString(":(exclude,top,literal)" + strings.TrimSuffix(p, "/") + "\x00")
	}
	if err := gitIndex(top, strings.NewReader(in.String()), "add", "-A", "--pathspec-from-file=-", "--pathspec-file-nul"); err != nil {
		return nil, err
	}
	return left, nil
}

// markerFiles are the files "git add -A" would take with a conflict block in
// their new lines (left): a tracked one in the lines it adds to the index, a
// file in conflict or a new one in all its lines. rest are the other files
// "git add -A" would take, nested the repositories inside this one (nestedRepo).
func markerFiles(top string) (left, rest, nested []string, err error) {
	out, err := git(top, "diff", "-U0", "--no-color", "--no-ext-diff", "--no-renames", "--no-prefix", "--diff-filter=u")
	if err != nil {
		return nil, nil, nil, err
	}
	in := map[string]bool{}
	for _, p := range diffMarkers(out) {
		in[p] = true
	}
	set, err := unmergedSet(top)
	if err != nil {
		return nil, nil, nil, err
	}
	news, err := git(top, "ls-files", "-o", "--exclude-standard", "-z")
	if err != nil {
		return nil, nil, nil, err
	}
	changed, err := git(top, "diff", "--name-only", "--no-renames", "-z")
	if err != nil {
		return nil, nil, nil, err
	}
	isNew := map[string]bool{}
	for _, p := range strings.Split(string(news), "\x00") {
		isNew[p] = true
	}
	for _, p := range strings.Split(string(changed)+string(news), "\x00") {
		if p == "" {
			continue
		}
		if isNew[p] && nestedRepo(p) {
			nested = append(nested, p)
			continue
		}
		if (set[p] || isNew[p]) && !badRepoPath(p) && fileMarkers(filepath.Join(top, filepath.FromSlash(p))) {
			in[p] = true
		}
		if in[p] {
			left = append(left, p)
		} else {
			rest = append(rest, p)
		}
	}
	sort.Strings(left)
	return slices.Compact(left), rest, nested, nil
}

// fileMarkers tells whether a file on disk holds a conflict block, by the
// rule of diffMarkers. A file over 8 MB is not read: no editor merges it.
func fileMarkers(path string) bool {
	if st, err := os.Stat(path); err != nil || !st.Mode().IsRegular() || st.Size() > 8<<20 {
		return false
	}
	b, err := os.ReadFile(path)
	if err != nil {
		return false
	}
	open := false
	for _, l := range strings.Split(string(b), "\n") {
		l = strings.TrimSuffix(l, "\r")
		if conflictMark(l, "<<<<<<<") {
			open = true
		} else if open && conflictMark(l, ">>>>>>>") {
			return true
		}
	}
	return false
}

// commitConflicts are the files that stop a commit: those git still holds in
// conflict and the staged ones whose new lines hold a conflict block.
func commitConflicts(top string) ([]string, error) {
	files, err := stagedMarkers(top)
	if err != nil {
		return nil, err
	}
	set, err := unmergedSet(top)
	if err != nil {
		return nil, err
	}
	for _, p := range files {
		delete(set, p)
	}
	for p := range set {
		files = append(files, p)
	}
	sort.Strings(files)
	return files, nil
}

// conflictMark: a line starting with seven of m, then a space or the end.
func conflictMark(l, m string) bool { return strings.HasPrefix(l, m) && (len(l) == 7 || l[7] == ' ') }

// stagedMarkers are the staged files whose added lines hold a conflict block:
// a line starting with "<<<<<<<" and a later one starting with ">>>>>>>"
// (seven characters, then a space or the end of the line, a CR dropped; as in
// conflict.js). A lone "=======" is markdown, not a conflict. A "+++ " line is
// a file's name only outside a hunk: inside one it is an added "++ " line.
// An error means git could not tell, and the commit must not start.
func stagedMarkers(top string) ([]string, error) {
	out, err := git(top, "diff", "--cached", "-U0", "--no-color", "--no-ext-diff", "--no-renames", "--no-prefix")
	if err != nil {
		if ee, ok := err.(*exec.ExitError); ok && len(bytes.TrimSpace(ee.Stderr)) > 0 {
			return nil, errors.New(strings.TrimSpace(string(ee.Stderr)))
		}
		return nil, err
	}
	return diffMarkers(out), nil
}

// diffMarkers are the files of a "git diff -U0 --no-prefix" whose added lines
// hold a conflict block, by the rule of stagedMarkers.
func diffMarkers(out []byte) []string {
	mark := conflictMark
	count := func(r string) int { // "a,b" or "a": b lines, 1 when b is left out
		if _, n, ok := strings.Cut(r, ","); ok {
			v, _ := strconv.Atoi(n)
			return v
		}
		return 1
	}
	var files []string
	path, open, found := "", false, false
	oldN, newN := 0, 0 // lines of the hunk still to come
	for _, l := range strings.Split(string(out), "\n") {
		l = strings.TrimSuffix(l, "\r")
		if oldN > 0 || newN > 0 { // inside a hunk
			switch {
			case strings.HasPrefix(l, "+"):
				newN--
				if path == "" || found {
					continue
				}
				if mark(l[1:], "<<<<<<<") {
					open = true
				} else if open && mark(l[1:], ">>>>>>>") {
					found = true
					files = append(files, path)
				}
			case strings.HasPrefix(l, "-"):
				oldN--
			case strings.HasPrefix(l, " "):
				oldN--
				newN--
			}
			continue
		}
		switch {
		case strings.HasPrefix(l, "diff --git "):
			path, open, found = "", false, false
		case strings.HasPrefix(l, "+++ "):
			path = strings.TrimSuffix(l[4:], "\t") // git ends a name with a space in it with a tab
			if strings.HasPrefix(path, "\"") {
				if u, err := strconv.Unquote(path); err == nil {
					path = u
				}
			}
		case strings.HasPrefix(l, "@@ -"):
			f := strings.Fields(l)
			if len(f) >= 3 {
				oldN, newN = count(f[1]), count(f[2])
			}
		}
	}
	return files
}

// numCounts reads `git diff -z --numstat` into added and removed lines by the
// (new) path; a binary file has -1 in both. With -z a rename is
// "add\tdel\t", then the old and the new name as fields of their own.
func numCounts(nu []byte) map[string][2]int {
	counts := map[string][2]int{}
	nums := strings.Split(string(nu), "\x00")
	for i := 0; i < len(nums); i++ {
		n := strings.SplitN(nums[i], "\t", 3)
		if len(n) < 3 {
			continue
		}
		path := n[2]
		if path == "" {
			if i+2 >= len(nums) {
				break
			}
			path = nums[i+2]
			i += 2
		}
		c := [2]int{-1, -1}
		if a, err := strconv.Atoi(n[0]); err == nil {
			c[0] = a
		}
		if d, err := strconv.Atoi(n[1]); err == nil {
			c[1] = d
		}
		counts[path] = c
	}
	return counts
}

// lineBudget is what one gitchanges call may still read to count the lines of
// untracked files: how many files and how many bytes in all.
type lineBudget struct {
	files int
	bytes int64
}

// fileLines counts the lines of a file git does not track yet; -1 for anything
// but a regular file (a symlink is never followed), a file larger than maxFile
// or than what is left of the budget, one past the budget's file count, one
// that cannot be read, or a binary one (a NUL in its first 8000 bytes, the test
// git itself uses).
func fileLines(path string, bud *lineBudget) int {
	st, err := os.Lstat(path)
	if err != nil || !st.Mode().IsRegular() || st.Size() > maxFile || st.Size() > bud.bytes || bud.files <= 0 {
		return -1
	}
	bud.files--
	f, err := os.Open(path)
	if err != nil {
		return -1
	}
	defer f.Close()
	if ost, err := f.Stat(); err != nil || !os.SameFile(st, ost) { // replaced between the look and the open
		return -1
	}
	limit := min(int64(maxFile), bud.bytes)
	b, err := io.ReadAll(io.LimitReader(f, limit+1))
	bud.bytes -= int64(len(b))
	if err != nil || int64(len(b)) > limit || bytes.IndexByte(b[:min(len(b), 8000)], 0) >= 0 {
		return -1
	}
	n := bytes.Count(b, []byte{'\n'})
	if len(b) > 0 && b[len(b)-1] != '\n' {
		n++
	}
	return n
}

// mergeSorted is a and b sorted, each path once.
func mergeSorted(a, b []string) []string {
	seen, out := map[string]bool{}, []string{}
	for _, p := range append(append([]string{}, a...), b...) {
		if !seen[p] {
			seen[p] = true
			out = append(out, p)
		}
	}
	sort.Strings(out)
	return out
}

// untickedFrom remembers the renames gitStage took out of the index: the old
// name by the repository and the new one. Out of the index git no longer sees
// a rename, but the page may still show it as one row, and its tick has to
// bring all of it back. Opening the window (gitChangesAdd) forgets those of
// its repository.
var untickedFrom = struct {
	sync.Mutex
	m map[[2]string]string
}{m: map[[2]string]string{}}

// gitStage puts one file into the index or takes it out (the checkbox). A
// renamed file goes with the removal of its old name, both ways: that removal
// alone would make the commit delete the file (D452).
func (s *server) gitStage(r *request, root string) map[string]any {
	top, ok := gitTop(root)
	if !ok {
		return fail("not a git repository")
	}
	if badRepoPath(r.Path) {
		return fail("bad path")
	}
	const lit = ":(top,literal)"
	key := [2]string{top, r.Path}
	untickedFrom.Lock()
	defer untickedFrom.Unlock()
	args := []string{"reset", "-q", "--", lit + r.Path}
	from := ""
	if r.Push { // "on"
		args = []string{"add", "-A", "--", lit + r.Path}
		if old := untickedFrom.m[key]; old != "" && goneFile(top, old) {
			args = append(args, lit+old)
		}
	} else {
		var err error
		if from, err = stagedFrom(top, r.Path); err != nil {
			return fail("git status failed")
		}
		if from != "" {
			args = append(args, lit+from)
		}
	}
	if err := gitIndex(top, nil, args...); err != nil {
		return fail("git could not change the index")
	}
	if r.Push {
		delete(untickedFrom.m, key)
	} else if from != "" {
		untickedFrom.m[key] = from
	}
	return map[string]any{"ok": true}
}

// stagedFrom is the old name of a file the index holds as renamed, "" for any
// other. It asks the way gitChanges does, so the pairs are those of the page's
// list; a pathspec would hide the old name from git. The old name of a copy is
// a file of its own and does not count.
func stagedFrom(top, path string) (string, error) {
	out, err := git(top, "status", "--porcelain", "-z", "--untracked-files=no")
	if err != nil {
		return "", err
	}
	parts := strings.Split(string(out), "\x00")
	for i := 0; i+1 < len(parts); i++ {
		e := parts[i]
		if len(e) < 4 || e[0] != 'R' && e[0] != 'C' {
			continue
		}
		i++ // the next entry is where it came from
		if e[0] == 'R' && e[3:] == path {
			return parts[i], nil
		}
	}
	return "", nil
}

// goneFile: the index has the file, the disk does not.
func goneFile(top, path string) bool {
	if _, err := os.Lstat(filepath.Join(top, filepath.FromSlash(path))); !os.IsNotExist(err) {
		return false
	}
	out, err := git(top, "ls-files", "-z", "--", ":(top,literal)"+path)
	return err == nil && len(out) > 0
}

// gitIndex runs a git command that changes the index; in, if any, is its
// input. Not through gitRun: that makes a group of its own, which shutdown
// kills outright, and git would leave index.lock behind.
func gitIndex(top string, in io.Reader, args ...string) error {
	ctx, cancel := context.WithTimeout(context.Background(), 20*time.Second)
	defer cancel()
	cmd := gitProc(ctx, gitStages, top, args...)
	cmd.Stdin = in
	_, err := cmd.CombinedOutput()
	return err
}

// commitArgs are those of "git commit" in gitPrep. --no-verbose: with
// commit.verbose set git puts the diff into what it hands the editor, and the
// page would take it for the message prepared by a hook.
var commitArgs = []string{"commit", "--cleanup=whitespace", "--no-verbose"}

// prepHold lets one gitPrep of the socket at a time call git: two "git add"
// would meet at index.lock. While another prepares, or its commit runs, the
// answer is "busy". One cancelled meanwhile (the window closed and opened
// again) is only finishing its git add: it is waited for. seen is commitGen
// when the request was read, as in runSteps. free is called on every way out.
func (c *conn) prepHold(seen int64) (free func(), refuse string) {
	for {
		c.mu.Lock()
		on, cancelled := c.prepOn, c.prepGen != c.commitGen
		switch {
		case c.commitGen != seen:
			refuse = "cancelled"
		case !cancelled && (on != nil || c.commitStop != nil):
			refuse = "busy"
		case on == nil:
			mine := make(chan struct{})
			c.prepOn, c.prepGen = mine, seen
			free = func() {
				c.mu.Lock()
				c.prepOn = nil
				c.mu.Unlock()
				close(mine)
			}
		}
		c.mu.Unlock()
		if free != nil || refuse != "" {
			return free, refuse
		}
		<-on
	}
}

// gitPrep starts "git commit": the hooks run at once, then git waits for the
// message in beaconEditor. With all set, everything is staged first (addAll):
// a new try after a failed one; at the opening gitChangesAdd has done it.
// A conflict stops it before git runs: a file git still holds in conflict, a
// staged one with a conflict block in its new lines, or, with all set, one
// addAll left out for its block. The answer names the files (markers) and has
// no run (D144). That check is Beacon's own, not a hook: noHook (the "без
// проверок" tick) skips the pre-commit and commit-msg hooks, never it.
func (s *server) gitPrep(c *conn, r *request, root string) map[string]any {
	top, ok := gitTop(root)
	if !ok {
		return fail("not a git repository")
	}
	free, refuse := c.prepHold(r.gen[1])
	if refuse != "" {
		return fail(refuse)
	}
	defer free() // by then a started run has the commit slot
	var left []string
	if r.Def { // "all"
		var err error
		if left, err = addAll(top); err != nil {
			return fail("git could not change the index")
		}
	}
	if stop := conflictStop(top, left); stop != nil {
		return stop
	}
	self, err := os.Executable()
	if err != nil {
		return fail("cannot find myself")
	}
	base := s.tmp
	dir, err := os.MkdirTemp(base, commitPrefix+strconv.Itoa(os.Getpid())+"-")
	if err != nil {
		return fail("cannot make a temporary folder")
	}
	env := append(gitEnv(), "BEACON_COMMIT_DIR="+dir, "GIT_EDITOR=\""+filepath.ToSlash(self)+"\" git-editor")
	var steps []termStep
	trace := filepath.Join(dir, "trace2")
	commitEnv := append(append([]string{}, env...), "GIT_TRACE2_EVENT="+trace) // how each hook ended: git itself ignores a failed post-commit
	args, echo := commitArgs, "$ git commit"
	if r.NoHook {
		args, echo = append(append([]string{}, commitArgs...), "--no-verify"), "$ git commit --no-verify"
	}
	steps = append(steps, termStep{cmd: gitCmd(top, commitEnv, args...), echo: echo, hold: true, check: func() map[string]any {
		if n := postCommitCode(trace); n != 0 {
			return map[string]any{"hookCode": n}
		}
		return nil
	}})
	stop, wake := make(chan struct{}), make(chan struct{}, 1)
	res := s.runSteps(c, r, steps, top, "commit", func() {
		close(stop)
		c.mu.Lock()
		if c.commitDir == dir {
			c.commitDir, c.commitWake = "", nil
		}
		c.mu.Unlock()
		_ = os.RemoveAll(dir)
	})
	run, started := res["run"].(int64)
	if !started {
		_ = os.RemoveAll(dir)
		return res
	}
	c.mu.Lock()
	c.commitDir, c.commitWake = dir, wake
	c.mu.Unlock()
	go func() { // which step git is at (from its trace2 events), and git has called its editor: the hooks are through, the message is wanted
		var tr traceSteps
		ready := false
		gap := 80 * time.Millisecond // trace2 goes to a file read as it grows: git on Windows cannot write it to a pipe (an fd number needs ExtraFiles, af_unix is Unix-only)
		for {
			select {
			case <-stop:
				return
			case <-time.After(gap):
			}
			now := false
			if !ready {
				_, err := os.Stat(filepath.Join(dir, "ready"))
				now = err == nil
			}
			if ready {
				gap = 250 * time.Millisecond
			}
			for _, st := range tr.read(trace) { // before "ready": what git did before calling the editor comes first
				st["ev"], st["run"], st["k"] = "commit", run, "step"
				_ = c.push(st)
			}
			if now {
				ready = true
				pre, _ := os.ReadFile(filepath.Join(dir, "prefill"))
				var keep []string
				for _, l := range strings.Split(strings.ReplaceAll(string(pre), "\r\n", "\n"), "\n") {
					if !strings.HasPrefix(l, "#") {
						keep = append(keep, l)
					}
				}
				_ = c.push(map[string]any{"ev": "commit", "run": run, "k": "ready", "msg": strings.TrimRight(strings.TrimLeft(strings.ToValidUTF8(strings.Join(keep, "\n"), "?"), "\n"), "\n")})
				select { // git stands in its editor and writes nothing: no reading till the message or the cancel; the first read after it comes 80 ms later
				case <-stop:
					return
				case <-wake:
				}
			}
		}
	}()
	return res
}

// traceSteps reads the trace2 events git appends to its file, from where it
// stopped the last time, and turns the start and the end of each hook of git
// itself (not of the git commands a hook runs: their sid has a "/") into
// {"hook": name, "on": true/false, "code": n}.
type traceSteps struct {
	off   int64
	hooks map[int]string
}

func (t *traceSteps) read(trace string) []map[string]any {
	f, err := os.Open(trace)
	if err != nil {
		return nil
	}
	defer f.Close()
	b, err := io.ReadAll(io.NewSectionReader(f, t.off, 1<<40))
	if err != nil {
		return nil
	}
	n := bytes.LastIndexByte(b, '\n') + 1 // a line git is still writing waits for the next time
	t.off += int64(n)
	if t.hooks == nil {
		t.hooks = map[int]string{}
	}
	var out []map[string]any
	for _, l := range strings.Split(string(b[:n]), "\n") {
		var e struct {
			Event, Sid, Child_class, Hook_name string
			Child_id, Code                     int
		}
		if json.Unmarshal([]byte(l), &e) != nil || strings.Contains(e.Sid, "/") {
			continue
		}
		if e.Event == "child_start" && e.Child_class == "hook" {
			t.hooks[e.Child_id] = e.Hook_name
			out = append(out, map[string]any{"hook": e.Hook_name, "on": true})
		} else if name, ok := t.hooks[e.Child_id]; ok && e.Event == "child_exit" {
			delete(t.hooks, e.Child_id)
			out = append(out, map[string]any{"hook": name, "on": false, "code": e.Code})
		}
	}
	return out
}

// postCommitCode reads the trace2 events git wrote during the commit and
// returns the exit code of its post-commit hook (0 if it did not run). Only
// the events of git itself count, not those of the git commands the hook ran
// (their sid has a "/").
func postCommitCode(trace string) int {
	b, err := os.ReadFile(trace)
	if err != nil {
		return 0
	}
	id := -1
	for _, l := range strings.Split(string(b), "\n") {
		var e struct {
			Event, Sid, Hook_name string
			Child_id, Code        int
		}
		if json.Unmarshal([]byte(l), &e) != nil || strings.Contains(e.Sid, "/") {
			continue
		}
		if e.Event == "child_start" && e.Hook_name == "post-commit" {
			id = e.Child_id
		} else if e.Event == "child_exit" && e.Child_id == id {
			return e.Code
		}
	}
	return 0
}

// gitMsg hands the message to the waiting git.
func (s *server) gitMsg(c *conn, r *request) map[string]any {
	msg := strings.TrimSpace(strings.ReplaceAll(r.Text, "\r\n", "\n"))
	if msg == "" {
		return fail("empty message")
	}
	if len(msg) > 20000 || strings.ContainsRune(msg, 0) {
		return fail("bad message")
	}
	c.mu.Lock()
	dir, wake := c.commitDir, c.commitWake
	c.mu.Unlock()
	if dir == "" {
		return fail("git is not waiting for a message")
	}
	tmp := filepath.Join(dir, "message.part")
	if err := os.WriteFile(tmp, []byte(msg+"\n"), 0o600); err != nil {
		return fail("cannot hand the message over")
	}
	if err := os.Rename(tmp, filepath.Join(dir, "message")); err != nil {
		return fail("cannot hand the message over")
	}
	commitGoesOn(wake)
	return map[string]any{"ok": true}
}

// commitGoesOn has gitPrep read the trace2 file again. Nothing git wrote in
// between is lost: the reading goes on from where it stopped.
func commitGoesOn(wake chan struct{}) {
	select {
	case wake <- struct{}{}:
	default: // told already
	}
}

// commitCancel tells the waiting editor to give up, then stops the run.
func (c *conn) commitCancel() {
	c.mu.Lock()
	dir, wake := c.commitDir, c.commitWake
	c.mu.Unlock()
	if dir != "" {
		_ = os.WriteFile(filepath.Join(dir, "cancel"), nil, 0o600)
		commitGoesOn(wake)
	}
	c.stopCommit()
}

// gitPush pushes the current branch, with -u the first time.
func (s *server) gitPush(c *conn, r *request, root string) map[string]any {
	top, ok := gitTop(root)
	if !ok {
		return fail("not a git repository")
	}
	env := gitEnv()
	if _, err := git(top, "rev-parse", "--abbrev-ref", "--symbolic-full-name", "@{u}"); err == nil {
		return s.runSteps(c, r, []termStep{{cmd: gitCmd(top, env, "push"), echo: "$ git push"}}, top, "commit", nil)
	}
	return s.runSteps(c, r, []termStep{{cmd: gitCmd(top, env, "push", "-u", "origin", "HEAD"), echo: "$ git push -u origin HEAD"}}, top, "commit", nil)
}

// beaconEditor is what git runs as its editor during a commit from the page:
// "beacon git-editor <file>". It shows the page what git prepared, says that
// git is ready, and waits for the message.
func beaconEditor(file string) int {
	dir := os.Getenv("BEACON_COMMIT_DIR")
	if dir == "" || file == "" {
		return 1
	}
	if b, err := os.ReadFile(file); err == nil {
		_ = os.WriteFile(filepath.Join(dir, "prefill"), b, 0o600)
	}
	if err := os.WriteFile(filepath.Join(dir, "ready"), nil, 0o600); err != nil {
		return 1
	}
	for {
		if b, err := os.ReadFile(filepath.Join(dir, "message")); err == nil {
			if os.WriteFile(file, b, 0o600) != nil {
				return 1
			}
			return 0
		}
		if _, err := os.Stat(filepath.Join(dir, "cancel")); err == nil {
			return 1
		}
		if _, err := os.Stat(dir); err != nil { // the server is gone
			return 1
		}
		time.Sleep(80 * time.Millisecond)
	}
}
