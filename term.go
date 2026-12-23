package main

// The terminal strip: one command at a time, run through the user's shell in
// the folder the strip is "in". Output is streamed to the page as it comes.
// With zsh on a Mac or Linux the lines go to one live shell in a pseudo-terminal
// (termlink.go), and a program can be answered. With another shell, on Windows
// and with BEACON_TERM=line each line gets a shell of its own on a pipe: programs
// that ask for something do not work there. Full-screen ones (vim, less) work in neither.

import (
	"bytes"
	"context"
	"crypto/rand"
	"encoding/hex"
	"encoding/json"
	"errors"
	"io"
	"log"
	"os"
	"os/exec"
	"os/signal"
	"path/filepath"
	"regexp"
	"runtime/debug"
	"slices"
	"sort"
	"strconv"
	"strings"
	"sync"
	"syscall"
	"time"
	"unicode/utf8"
)

const termMark = 0x1e // a command line holding it is refused

// termEndMark is a new mark for each command: after the command the shell
// prints <mark>exit code<mark>folder<mark>. It is 0x1e and 16 random hex
// digits, and the shell script spells it in pieces (termCommand), so neither
// what a command prints nor its own command line (ps) holds it by chance.
// Without random bytes there is no mark and the command is not started.
func termEndMark() (string, error) {
	b := make([]byte, 8)
	if _, err := rand.Read(b); err != nil {
		return "", err
	}
	return string(rune(termMark)) + hex.EncodeToString(b), nil
}

// termScanner splits what a run prints into what is shown and what comes from
// the end mark on (held). Without a mark everything is shown.
type termScanner struct {
	mark       []byte
	lead       []byte // dropped when it stands right before the mark
	pend, held []byte
}

// feed takes the next bytes and gives back those ready to show. It keeps back
// a character that arrived in halves and a piece that may be the start of the
// mark.
func (t *termScanner) feed(b []byte) []byte {
	if t.held != nil {
		t.held = append(t.held, b...)
		return nil
	}
	t.pend = append(t.pend, b...)
	t.pend = termNoise.ReplaceAll(t.pend, nil)
	cut := len(t.pend)
	if len(t.mark) > 0 {
		if i := bytes.Index(t.pend, t.mark); i >= 0 {
			t.held = append([]byte{}, t.pend[i:]...)
			cut = i
			if len(t.lead) > 0 && bytes.HasSuffix(t.pend[:i], t.lead) {
				cut -= len(t.lead)
			} else if len(t.lead) > 2 && bytes.HasSuffix(t.pend[:i], t.lead[2:]) {
				cut -= len(t.lead) - 2
			}
		} else {
			cut -= t.maybeMark()
		}
	}
	if t.held == nil {
		for k := 1; k <= 3 && k <= cut; k++ {
			if utf8.RuneStart(t.pend[cut-k]) {
				if !utf8.FullRune(t.pend[cut-k : cut]) {
					cut -= k
				}
				break
			}
		}
	}
	out := append([]byte{}, t.pend[:cut]...)
	t.pend = append(t.pend[:0], t.pend[cut:]...)
	if t.held != nil {
		t.pend = nil
	}
	return out
}

// maybeMark is the length of the longest end of pend that may grow into the
// mark, the lead and the mark, or the lead without its "\r\n" and the mark.
func (t *termScanner) maybeMark() int {
	whole := [][]byte{t.mark}
	if len(t.lead) > 2 {
		whole = append(whole, append(append([]byte{}, t.lead...), t.mark...), append(append([]byte{}, t.lead[2:]...), t.mark...))
	}
	for k := min(len(t.pend), len(t.lead)+len(t.mark)-1); k > 0; k-- {
		for _, w := range whole {
			if k < len(w) && bytes.HasPrefix(w, t.pend[len(t.pend)-k:]) {
				return k
			}
		}
	}
	return 0
}

// rest is what was kept back when the output ended without the mark.
func (t *termScanner) rest() []byte {
	if t.held != nil {
		return nil
	}
	out := t.pend
	t.pend = nil
	return out
}

// end reads the exit code and the folder after the mark.
func (t *termScanner) end() (code int, cwd string, ok bool) {
	if len(t.mark) == 0 {
		return 0, "", false
	}
	p := bytes.Split(t.held, t.mark)
	if len(p) < 3 {
		return 0, "", false
	}
	n, err := strconv.Atoi(strings.TrimSpace(string(p[1])))
	if err != nil {
		return 0, "", false
	}
	return n, string(p[2]), true
}

var termNoise = regexp.MustCompile(`(?m)^bash: (cannot set terminal process group[^\n]*|no job control in this shell)\r?\n`)

var termLive sync.Map // commands running right now, so that none outlives the server

func termKillAll() {
	termLive.Range(func(k, _ any) bool { termKill(k.(*exec.Cmd), true); return true })
}

func init() {
	ch := make(chan os.Signal, 1)
	signal.Notify(ch, os.Interrupt, syscall.SIGTERM, syscall.SIGHUP) // SIGHUP: the window the server runs in was closed
	go func() {
		<-ch
		shutdown(130)
	}()
}

var (
	exitMu   sync.Mutex
	exitDone bool
	exitFns  []func()
)

// atExit adds a cleanup for shutdown to run.
func atExit(f func()) {
	exitMu.Lock()
	exitFns = append(exitFns, f)
	exitMu.Unlock()
}

// runCleanups runs the cleanups added by atExit, the last added first, once:
// a second call does nothing.
func runCleanups() {
	exitMu.Lock()
	fns := exitFns
	if exitDone {
		fns = nil
	}
	exitDone = true
	exitMu.Unlock()
	for i := len(fns) - 1; i >= 0; i-- {
		fns[i]()
	}
}

var (
	shutOnce sync.Once
	shutDone = make(chan struct{})
)

// shutdown is the one way the program ends on its own: on a signal (above),
// when a remote server's ssh connection is gone (remoteSetup), when beacon
// ssh gives up (sshMain) and when the server stops serving (main). The
// commands still running are stopped first, then the cleanups run, then the
// program exits with code. A second call (a second Ctrl+C, an error at the
// same moment) waits until the first one has cleaned up, then exits.
func shutdown(code int) {
	first := false
	shutOnce.Do(func() { first = true })
	if !first {
		<-shutDone
		os.Exit(code)
	}
	shellCloseAll() // first: it also takes the command in front, a group of its own
	termKillAll()
	runCleanups()
	close(shutDone)
	os.Exit(code)
}

// commitPrefix starts the name of every commit folder, followed by the pid of
// the server that made it: "beacon-commit-<pid>-<random>". The pid tells a
// folder left by a server that is gone (removed at the next remote start)
// from one in use.
const commitPrefix = "beacon-commit-"

// stopTerm and stopCommit stop the run in their slot. They also count the
// stop, so that a run asked for before it and not yet started does not start
// at all (see runSteps).
func (c *conn) stopTerm() {
	c.mu.Lock()
	c.termGen++
	stop := c.termStop
	c.mu.Unlock()
	if stop != nil {
		stop()
	}
}

func (c *conn) stopCommit() {
	c.mu.Lock()
	c.commitGen++
	stop := c.commitStop
	c.mu.Unlock()
	if stop != nil {
		stop()
	}
}

func (s *server) termDir(c *conn, root string) string {
	c.mu.Lock()
	defer c.mu.Unlock()
	if c.termRoot != root { // another folder was opened: start there
		c.termRoot, c.termCwd = root, root
	}
	if st, err := os.Stat(c.termCwd); err != nil || !st.IsDir() {
		c.termCwd = root
	}
	return c.termCwd
}

// termStep is one command of a run; echo, if set, is printed before it starts.
// mark, if set, is the end mark the command prints (termEndMark).
// hold: after the command has exited, the run waits until nothing is left of
// its process group, telling the page so with "k": "wait" (git commit: what
// the post-commit hook left running in the background is part of the commit,
// and push must not start before it ends). check, if set, is asked after a
// clean exit; what it returns goes into the "end" message.
type termStep struct {
	cmd   *exec.Cmd
	echo  string
	mark  string
	hold  bool
	check func() map[string]any
}

func (s *server) term(c *conn, r *request, root string) map[string]any {
	line := strings.TrimSpace(r.Text)
	dir := s.termDir(c, root)
	if line == "" {
		_, on := shellOn() // live: the page draws the output as a terminal
		return map[string]any{"ok": true, "cwd": s.display(dir), "live": on}
	}
	if strings.ContainsRune(line, termMark) || len(line) > 16<<10 {
		return fail("bad command")
	}
	if zsh, on := shellOn(); on {
		return s.termShell(c, r, zsh, line, dir)
	}
	mark, err := termEndMark()
	if err != nil {
		return fail("cannot start")
	}
	return s.runSteps(c, r, []termStep{{cmd: termCommand(line, dir, mark), mark: mark}}, dir, "term", nil)
}

// runSteps runs the commands one after another, stopping at the first that
// fails, and streams what they print to the terminal strip of the page.
// A commit (ev "commit") has its own slot: a dev server left running in the
// terminal must not stand in its way.
//
// The run takes its slot under c.mu, and only if, at that moment, the socket
// is still in the session and the slot has not been told to stop since the
// request was read (r.gen). So a cancel or a closed tab that comes between
// the request and the start is not lost: nothing is started, the answer is
// "cancelled", and the slot stays free.
func (s *server) runSteps(c *conn, r *request, steps []termStep, dir string, ev string, after func()) map[string]any {
	slot, gen, seen := &c.termStop, &c.termGen, r.gen[0]
	if ev == "commit" {
		slot, gen, seen = &c.commitStop, &c.commitGen, r.gen[1]
	}
	pr, pw, err := os.Pipe()
	if err != nil {
		return fail("cannot start")
	}
	done := make(chan struct{})
	killed := false
	var live *exec.Cmd
	halt := func(cmd *exec.Cmd) { // Ctrl+C to the group, SIGKILL if that was not enough
		termKill(cmd, false)
		go func() {
			select {
			case <-done:
			case <-time.After(1500 * time.Millisecond):
				lateKill(cmd)
			}
		}()
	}
	c.mu.Lock()
	refuse := ""
	switch {
	case *gen != seen:
		refuse = "cancelled"
	case !s.inSession(c): // s.ses is never held while c.mu is taken: no lock-order trouble
		refuse = errNoSession
	case *slot != nil:
		refuse = "busy"
	}
	if refuse != "" {
		c.mu.Unlock()
		pr.Close()
		pw.Close()
		return fail(refuse)
	}
	c.termSeq++
	run := c.termSeq
	startRoot := c.termRoot // the folder the run started in
	*slot = func() {
		c.mu.Lock()
		killed = true
		cmd := live // set only once the command has started
		c.mu.Unlock()
		if cmd != nil {
			halt(cmd)
		}
	}
	c.mu.Unlock()

	sc := &termScanner{mark: []byte(steps[len(steps)-1].mark), lead: termLead()}
	read := make(chan struct{})
	go func() {
		defer close(read)
		show := func(b []byte) {
			if len(b) > 0 {
				_ = c.push(map[string]any{"ev": ev, "run": run, "k": "out", "s": string(bytes.ToValidUTF8(b, []byte("�")))})
			}
		}
		buf := make([]byte, 32<<10)
		for {
			n, err := pr.Read(buf)
			if n > 0 {
				show(sc.feed(buf[:n]))
			}
			if err != nil {
				show(sc.rest())
				return
			}
		}
	}()
	go func() {
		freed, piped := false, false
		var running *exec.Cmd // started and not yet let go by endGroup
		// A safeguard for a panic below: the running step is stopped, the pipe
		// closed, the slot given back and the page told the run is over.
		defer func() {
			p := recover()
			if p == nil {
				return
			}
			log.Printf("panic in a %s run: %v\n%s", ev, p, debug.Stack())
			if running != nil { // killed with its group, reaped, let go
				termKill(running, true)
				_ = running.Wait()
				endGroup(running)
			}
			if !piped {
				pw.Close()
				pr.Close()
				close(done)
			}
			if !c.mu.TryLock() { // the panic came while c.mu was held here: the slot cannot be given back
				log.Printf("%s run: its slot stays busy until the socket closes", ev)
				return
			}
			lost := !freed
			if lost {
				*slot = nil
			}
			c.mu.Unlock()
			if lost {
				if after != nil {
					after()
				}
				_ = c.push(map[string]any{"ev": ev, "run": run, "k": "end", "code": -1, "cwd": s.display(dir), "killed": false})
				s.repoTouch()
			}
		}()
		code := 0
		var extra map[string]any
		for _, st := range steps {
			c.mu.Lock()
			stop := killed
			c.mu.Unlock()
			if stop {
				code = -1
				break
			}
			if st.echo != "" {
				_, _ = pw.Write([]byte(st.echo + "\n"))
			}
			st.cmd.Stdout, st.cmd.Stderr = pw, pw
			if err := startGroup(st.cmd); err != nil {
				_, _ = pw.Write([]byte("cannot start: " + err.Error() + "\n"))
				code = -1
				break
			}
			running = st.cmd
			c.mu.Lock()
			live = st.cmd
			stop = killed // a stop that came while it was starting found nothing to stop: do it now
			c.mu.Unlock()
			if stop {
				halt(st.cmd)
			}
			werr := st.cmd.Wait()
			var ee *exec.ExitError
			if errors.As(werr, &ee) {
				code = ee.ExitCode()
			} else if werr != nil {
				code = -1
			}
			if st.hold && code == 0 && groupAlive(st.cmd) { // still listed for the guard and for halt, which stops the whole group
				_ = c.push(map[string]any{"ev": ev, "run": run, "k": "wait"})
				for groupAlive(st.cmd) {
					c.mu.Lock()
					stop := killed
					c.mu.Unlock()
					if stop {
						termKill(st.cmd, true) // what a hook put in the background ignores Ctrl+C
						code = -1
						break
					}
					time.Sleep(100 * time.Millisecond)
				}
			}
			endGroup(st.cmd)
			running = nil
			if code == 0 && st.check != nil {
				extra = st.check()
			}
			if code != 0 {
				break
			}
		}
		pw.Close()
		select { // something left in the background may still hold the pipe: do not wait for it
		case <-read:
		case <-time.After(400 * time.Millisecond):
		}
		pr.Close()
		<-read
		close(done)
		piped = true
		cwd := dir
		if n, p, ok := sc.end(); ok {
			code = n
			if st, err := os.Stat(p); err == nil && st.IsDir() {
				cwd = p
			}
		}
		c.mu.Lock()
		*slot, freed = nil, true
		if ev == "term" && c.termRoot == startRoot { // another folder opened meanwhile keeps its own
			c.termCwd = cwd
		}
		if after != nil {
			defer after()
		}
		wasKilled := killed
		c.mu.Unlock()
		end := map[string]any{"ev": ev, "run": run, "k": "end", "code": code, "cwd": s.display(cwd), "killed": wasKilled}
		for k, v := range extra {
			end[k] = v
		}
		_ = c.push(end)
		s.repoTouch() // the command may have changed the repository (repo.go)
	}()
	return map[string]any{"ok": true, "run": run}
}

// ---- commit --------------------------------------------------------------
//
// The commit window works the way "git commit" does in a terminal: git runs
// the pre-commit hook first (linter, tests) and only then asks for the
// message. Here git is started as soon as the window opens, what the hook
// prints goes to the page, and when git calls its editor that editor is this
// same program (beaconEditor): it waits until the page hands the message over.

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

// What shellPath (term_unix.go) asks the user's shell once and remembers; on
// Windows no shell is asked.
var (
	shellPathOnce sync.Once
	shellPathVal  string
	shellPathWait = 8 * time.Second // then the PATH of the server is used, and the shell is not asked again
)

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
// left out: a merge conflict stays unresolved until it is fixed on disk.
func (s *server) gitChangesAdd(root string) map[string]any {
	if top, ok := gitTop(root); ok {
		if _, err := addAll(top); err != nil && !gitRefuses(top) {
			return fail("git could not change the index")
		}
	}
	return s.gitChanges(root)
}

// addAll is "git add -A" without the files that still hold a conflict block
// (markerFiles); it names those it left out. Taken into the index, a file in
// conflict would count as resolved, and "git reset" cannot bring the conflict
// back. Git takes a file in conflict even when an exclude pathspec names it,
// so with a file to leave out the others are named one by one, through stdin
// (no limit on the command line). When git cannot tell which files hold a
// block, nothing is added.
func addAll(top string) ([]string, error) {
	left, rest, err := markerFiles(top)
	if err != nil {
		return nil, err
	}
	if len(left) == 0 {
		_, err = gitWrite(top, "add", "-A")
		return nil, err
	}
	if len(rest) == 0 {
		return left, nil
	}
	ctx, cancel := context.WithTimeout(context.Background(), 20*time.Second)
	defer cancel()
	cmd := exec.CommandContext(ctx, "git", "-C", top, "-c", "core.quotepath=false", "add", "-A", "--pathspec-from-file=-", "--pathspec-file-nul")
	cmd.Env = append(os.Environ(), "GIT_TERMINAL_PROMPT=0")
	var in strings.Builder
	for _, p := range rest {
		in.WriteString(":(top,literal)" + p + "\x00")
	}
	cmd.Stdin = strings.NewReader(in.String())
	if _, err := cmd.CombinedOutput(); err != nil {
		return nil, err
	}
	return left, nil
}

// markerFiles are the files "git add -A" would take with a conflict block in
// their new lines (left): a tracked one in the lines it adds to the index, a
// file in conflict or a new one in all its lines. rest are the other files
// "git add -A" would take.
func markerFiles(top string) (left, rest []string, err error) {
	out, err := git(top, "diff", "-U0", "--no-color", "--no-ext-diff", "--no-renames", "--no-prefix", "--diff-filter=u")
	if err != nil {
		return nil, nil, err
	}
	in := map[string]bool{}
	for _, p := range diffMarkers(out) {
		in[p] = true
	}
	set, err := unmergedSet(top)
	if err != nil {
		return nil, nil, err
	}
	news, err := git(top, "ls-files", "-o", "--exclude-standard", "-z")
	if err != nil {
		return nil, nil, err
	}
	changed, err := git(top, "diff", "--name-only", "--no-renames", "-z")
	if err != nil {
		return nil, nil, err
	}
	isNew := map[string]bool{}
	for _, p := range strings.Split(string(news), "\x00") {
		isNew[p] = true
	}
	for _, p := range strings.Split(string(changed)+string(news), "\x00") {
		if p == "" {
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
	return slices.Compact(left), rest, nil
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

// gitStage puts one file into the index or takes it out (the checkbox).
func (s *server) gitStage(r *request, root string) map[string]any {
	top, ok := gitTop(root)
	if !ok {
		return fail("not a git repository")
	}
	if badRepoPath(r.Path) {
		return fail("bad path")
	}
	lit := ":(top,literal)" + r.Path
	var err error
	if r.Push { // "on"
		_, err = gitWrite(top, "add", "-A", "--", lit)
	} else {
		_, err = gitWrite(top, "reset", "-q", "--", lit)
	}
	if err != nil {
		return fail("git could not change the index")
	}
	return map[string]any{"ok": true}
}

// gitWrite is git() for the few commands that change the repository.
func gitWrite(dir string, args ...string) ([]byte, error) {
	ctx, cancel := context.WithTimeout(context.Background(), 20*time.Second)
	defer cancel()
	cmd := exec.CommandContext(ctx, "git", append([]string{"-C", dir, "-c", "core.quotepath=false"}, args...)...)
	cmd.Env = append(os.Environ(), "GIT_TERMINAL_PROMPT=0")
	return cmd.CombinedOutput()
}

// commitArgs are those of "git commit" in gitPrep. --no-verbose: with
// commit.verbose set git puts the diff into what it hands the editor, and the
// page would take it for the message prepared by a hook.
var commitArgs = []string{"commit", "--cleanup=whitespace", "--no-verbose"}

// gitPrep starts "git commit": the hooks run at once, then git waits for the
// message in beaconEditor. With all set, everything is staged first (addAll).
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
	var left []string
	if r.Def { // "all"
		var err error
		if left, err = addAll(top); err != nil {
			return fail("git could not change the index")
		}
	}
	if m, err := commitConflicts(top); err != nil {
		return map[string]any{"ok": true, "markErr": err.Error()}
	} else if m = mergeSorted(m, left); len(m) > 0 {
		return map[string]any{"ok": true, "markers": m}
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
