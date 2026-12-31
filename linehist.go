// The history of chosen lines of a file: which commits changed them (linehist), and the file before and after one of these commits (linehistat).
// Both work only when the opened folder is itself the root of a repository.
package main

import (
	"bufio"
	"bytes"
	"context"
	"errors"
	"fmt"
	"io"
	"os/exec"
	"path/filepath"
	"regexp"
	"strconv"
	"strings"
	"time"
)

const (
	lineHistMax   = 60      // commits in one answer; "more" says there are others
	lineHistLines = 3000    // lines that may be asked about at once
	lineHistOut   = 4 << 20 // bytes of git's output that are read
	lineHistWait  = 15 * time.Second
	lineHistHunks = 5000 // hunks of a file in one commit; "hmore" says there are others
)

// lineHist gives the commits that changed n lines of a file, from line (from
// 1) on, the newest first. The lines are counted in the committed text, as
// githead gives it; what is not committed is not here. An item is
// {hash, t, a, msg, body, path, from, o, n}: path and from are the names of
// the file after and before the commit, from the top of the repository, from
// is "" where the file was born; o and n are the place of the lines before and
// after, [first line, how many]. None before means the lines were born there:
// the first line is then the one they were put in front of (unlike in git diff,
// one past the end when they were added last), or 0 with the file itself. Merges are left out: git
// gives no change for them, and the commits they brought are in the list.
func (s *server) lineHist(root, rel string, line, n int) map[string]any {
	if line < 1 || n < 1 {
		return fail("bad request")
	}
	if n > lineHistLines {
		return fail("too many lines")
	}
	if !lineHistRoot(root) {
		return fail("no git in this folder")
	}
	p, err := resolveIn(root, rel)
	if err != nil {
		return fail(err.Error())
	}
	in, err := filepath.Rel(root, p)
	if err != nil {
		return fail("bad path")
	}
	// git itself would cut a range that ends after the last line without a word
	head, err := lineHistBlob(root, "HEAD:./"+filepath.ToSlash(in))
	if err != nil {
		return fail("the file has no history")
	}
	if !lineHistText(head) {
		return fail("the file is too large or not text")
	}
	text := string(head)
	have := strings.Count(text, "\n")
	if text != "" && !strings.HasSuffix(text, "\n") {
		have++
	}
	if line > have || n > have-line+1 {
		return fail("no such lines in the last commit")
	}
	ctx, cancel := context.WithTimeout(context.Background(), lineHistWait)
	defer cancel()
	// everything the user's settings could change in the lines that are parsed is named
	cmd := lineHistProc(ctx, root, "-c", "diff.relative=false", "log",
		fmt.Sprintf("-L%d,%d:%s", line, line+n-1, filepath.ToSlash(in)), "-n", strconv.Itoa(lineHistMax+1), "--no-merges",
		"-M", "--no-color", "--no-ext-diff", "--no-textconv", "--no-show-signature", "--encoding=UTF-8", "--src-prefix=a/", "--dst-prefix=b/",
		"--format=%x01%H%x00%at%x00%an%x00%B%x00")
	pipe, err := cmd.StdoutPipe()
	if err != nil || cmd.Start() != nil {
		return fail("cannot read the history")
	}
	out, rerr := io.ReadAll(io.LimitReader(pipe, lineHistOut+1))
	big := len(out) > lineHistOut
	if big {
		cancel() // what is left unread is not needed
	}
	werr := cmd.Wait()
	cut := big || ctx.Err() != nil // too much or too long: the whole commits that did come are given
	items := parseLineHist(out, cut)
	if (werr != nil || rerr != nil) && !cut || cut && len(items) == 0 {
		return fail("cannot read the history")
	}
	more := cut || len(items) > lineHistMax
	return map[string]any{"ok": true, "items": items[:min(len(items), lineHistMax)], "more": more}
}

// lineHistProc is a git of the line history: it only reads, and in a partial
// clone it does not go to the network for objects that are not here.
func lineHistProc(ctx context.Context, root string, args ...string) *exec.Cmd {
	cmd := gitProc(ctx, gitReads, root, args...)
	cmd.Env = append(cmd.Env, "GIT_NO_LAZY_FETCH=1")
	return cmd
}

// lineHistRoot: the folder is itself the top of a work tree, not a folder
// inside one. git prints the top and then the way down to the folder, which is
// empty at the top; in .git and in a bare repository it fails.
func lineHistRoot(root string) bool {
	ctx, cancel := context.WithTimeout(context.Background(), 6*time.Second)
	defer cancel()
	out, err := lineHistProc(ctx, root, "rev-parse", "--show-toplevel", "--show-prefix").Output()
	return err == nil && bytes.HasSuffix(out, []byte("\n\n"))
}

// lineHistBlob is the content of a file git has; a folder is refused, as in gitHead.
func lineHistBlob(root, name string) ([]byte, error) {
	ctx, cancel := context.WithTimeout(context.Background(), 6*time.Second)
	defer cancel()
	return lineHistProc(ctx, root, "cat-file", "blob", name).Output()
}

// lineHistText: small enough and text, as gitHead takes it.
func lineHistText(b []byte) bool {
	return len(b) <= 2<<20 && bytes.IndexByte(b[:min(len(b), 4096)], 0) < 0
}

// lineHunkRe is the header of a hunk: where its lines were and where they are.
var lineHunkRe = regexp.MustCompile(`^@@ -(\d+)(?:,(\d+))? \+(\d+)(?:,(\d+))? @@`)

// lineSpan is the place that takes in all the hunks of a commit: lines lo … end-1.
type lineSpan struct {
	lo, end int
	set     bool
}

func (p *lineSpan) add(start, count string) {
	a, _ := strconv.Atoi(start)
	c := 1
	if count != "" {
		c, _ = strconv.Atoi(count)
	}
	if !p.set || a < p.lo {
		p.lo = a
	}
	if !p.set || a+c > p.end {
		p.end = a + c
	}
	p.set = true
}

// at is [first line, how many].
func (p *lineSpan) at() [2]int { return [2]int{p.lo, p.end - p.lo} }

// parseLineHist reads what git log -L printed in the format of lineHist. When
// the output was cut, its last commit may be incomplete and is dropped.
func parseLineHist(out []byte, cut bool) []map[string]any {
	items := []map[string]any{}
	// A commit begins with \x01 at the start of a line; a line of a patch begins with a sign, and
	// the message, where anything may stand, ends at a NUL, which it cannot hold.
	for len(out) > 0 && out[0] == 1 {
		f := bytes.SplitN(out[1:], []byte{0}, 5)
		if len(f) < 5 {
			break
		}
		body, next := f[4], []byte(nil)
		if i := bytes.Index(body, []byte("\n\x01")); i >= 0 {
			body, next = body[:i+1], body[i+1:]
		}
		out = next
		if cut && next == nil {
			break
		}
		path, from := "", ""
		var o, n lineSpan
		for len(body) > 0 {
			var l []byte
			l, body, _ = bytes.Cut(body, []byte("\n"))
			if m := lineHunkRe.FindSubmatch(l); m != nil {
				o.add(string(m[1]), string(m[2]))
				n.add(string(m[3]), string(m[4]))
			} else if !n.set { // after the first @@ "--- " may be a removed line
				if name, ok := bytes.CutPrefix(l, []byte("--- ")); ok {
					from = patchName(string(name), "a/")
				} else if name, ok := bytes.CutPrefix(l, []byte("+++ ")); ok {
					path = patchName(string(name), "b/")
				}
			}
		}
		if path == "" || !n.set {
			continue
		}
		t, _ := strconv.ParseInt(string(f[1]), 10, 64)
		msg := dropTrailers(strings.TrimSpace(strings.ToValidUTF8(string(f[3]), "?")))
		subject, _, _ := strings.Cut(msg, "\n")
		items = append(items, map[string]any{"hash": string(f[0]), "t": t, "a": strings.ToValidUTF8(string(f[2]), "?"),
			"msg": strings.TrimSpace(subject), "body": commitBody(msg), "path": path, "from": from, "o": o.at(), "n": n.at()})
	}
	return items
}

// patchName is the path of a "---" or "+++" line without its prefix; "" for
// /dev/null. After a name with a space git puts a tab.
func patchName(s, prefix string) string {
	s = unquotePath(strings.TrimSuffix(s, "\t"))
	if s == "/dev/null" {
		return ""
	}
	return strings.TrimPrefix(s, prefix)
}

// lineHistAt gives the whole text of a file before and after a commit: "old"
// and "new". path and from are as linehist named them; without from the name
// was the same. There is no "old" where the commit has no parent or the file
// was not there yet. Text too big or not text at all, on either side: "none".
// With "old" come the hunks of the whole file, as lineHistMarks puts them.
func lineHistAt(root, hash, path, from string) map[string]any {
	if !hashRe.MatchString(hash) || path == "" || strings.ContainsRune(path+from, 0) {
		return fail("bad request")
	}
	if !lineHistRoot(root) {
		return fail("no git in this folder")
	}
	if from == "" {
		from = path
	}
	res := map[string]any{"ok": true}
	for _, side := range [][2]string{{"new", hash + "^{commit}:" + path}, {"old", hash + "^:" + from}} {
		out, err := lineHistBlob(root, side[1])
		if err != nil {
			var exit *exec.ExitError
			if side[0] == "old" && errors.As(err, &exit) && exit.ExitCode() > 0 { // git answered that there is none
				continue
			}
			return fail("cannot read the file")
		}
		if !lineHistText(out) {
			return map[string]any{"ok": true, "none": true}
		}
		res[side[0]] = strings.ReplaceAll(strings.ToValidUTF8(string(out), "?"), "\r\n", "\n")
	}
	if _, ok := res["old"]; ok {
		if !lineHistMarks(res, root, hash+"^:"+from, hash+"^{commit}:"+path) {
			return fail("cannot read the file")
		}
	}
	return res
}

// lineHistMarks puts into res the hunks between two files git has: "h" does not
// count spaces and indents, "hs" counts every change; "hmore" says that one of
// the two has more than are given.
func lineHistMarks(res map[string]any, root, old, new string) bool {
	ctx, cancel := context.WithTimeout(context.Background(), 6*time.Second)
	defer cancel()
	var (
		hs     [][4]int
		moreS  bool
		errS   error
		spaced = make(chan struct{})
	)
	go func() {
		defer close(spaced)
		hs, moreS, errS = lineHistDiff(ctx, root, old, new)
	}()
	h, more, err := lineHistDiff(ctx, root, old, new, "-w")
	<-spaced
	if err != nil || errS != nil {
		return false
	}
	res["h"], res["hs"] = h, hs
	if more || moreS {
		res["hmore"] = true
	}
	return true
}

// lineHistDiff gives the hunks between two files git has, each
// [oStart, oCount, nStart, nCount] as in "@@ -oStart,oCount +nStart,nCount @@"
// of git diff -U0: where nothing is on a side, the start is the line the change
// comes after. more: there are others.
func lineHistDiff(ctx context.Context, root, old, new string, how ...string) (h [][4]int, more bool, err error) {
	ctx, cancel := context.WithCancel(ctx)
	defer cancel()
	// the settings and the attributes that change which hunks there are are overridden
	args := append([]string{"-c", "diff.noprefix=false", "-c", "diff.algorithm=myers", "diff",
		"--no-color", "--no-ext-diff", "--no-textconv", "--text", "-U0", "--inter-hunk-context=0"}, how...)
	cmd := lineHistProc(ctx, root, append(args, old, new, "--")...)
	pipe, err := cmd.StdoutPipe()
	if err != nil {
		return nil, false, err
	}
	if err := cmd.Start(); err != nil {
		return nil, false, err
	}
	lim := &io.LimitedReader{R: pipe, N: lineHistOut + 1}
	r := bufio.NewReader(lim)
	h = [][4]int{}
	start := true // the next piece begins a line
	for !more {
		l, rerr := r.ReadSlice('\n') // a long line of the patch comes in pieces and is not kept
		if m := lineHunkRe.FindSubmatch(l); start && m != nil {
			if len(h) == lineHistHunks {
				more = true
				break
			}
			num := func(b []byte) int {
				if len(b) == 0 {
					return 1
				}
				v, _ := strconv.Atoi(string(b))
				return v
			}
			h = append(h, [4]int{num(m[1]), num(m[2]), num(m[3]), num(m[4])})
		}
		start = rerr != bufio.ErrBufferFull
		if rerr != nil && start {
			break
		}
	}
	more = more || lim.N == 0
	if more {
		cancel() // what is left unread is not needed
	}
	if err := cmd.Wait(); err != nil && !more {
		return nil, false, err
	}
	return h, more, nil
}
