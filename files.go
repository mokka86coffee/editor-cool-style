// Files of the opened folder: the tree, opening and saving a file, path checks, watching for changes.
package main

import (
	"bytes"
	"errors"
	"io/fs"
	"os"
	"path/filepath"
	"sort"
	"strings"
	"time"
	"unicode/utf8"
)

// folders that are never listed
var skipDirs = map[string]bool{".git": true, "node_modules": true, ".venv": true, "venv": true, "__pycache__": true,
	"dist": true, "build": true, ".idea": true, ".next": true, "target": true, ".cache": true, ".DS_Store": true}

func (s *server) tree(root string) ([]string, bool) {
	files, cut := []string{}, false
	_ = filepath.WalkDir(root, func(p string, d fs.DirEntry, err error) error {
		if err != nil {
			return nil
		}
		if d.IsDir() {
			if p != root && skipDirs[d.Name()] {
				return filepath.SkipDir
			}
			return nil
		}
		if !d.Type().IsRegular() || d.Name() == ".DS_Store" {
			return nil
		}
		if len(files) >= maxTree {
			cut = true
			return filepath.SkipAll
		}
		rel, _ := filepath.Rel(root, p)
		files = append(files, filepath.ToSlash(rel))
		return nil
	})
	sort.Strings(files)
	return files, cut
}

// resolve turns a path sent by the page into a real path, and refuses anything
// that would land outside the opened folder (.., absolute paths, symlinks out).
// watched is a file a page has open: the folder open and save found it in, and the mtime the page knows.
type watched struct {
	root  string
	mtime int64
}

// resolveIn is resolve for a folder the caller has already read.
func resolveIn(root, rel string) (string, error) {
	if rel == "" || strings.ContainsRune(rel, 0) || filepath.IsAbs(rel) || strings.HasPrefix(rel, "/") {
		return "", errors.New("bad path")
	}
	full := filepath.Join(root, filepath.FromSlash(rel))
	real, err := filepath.EvalSymlinks(full)
	if errors.Is(err, fs.ErrNotExist) { // a new file: its folder has to exist inside the root
		dir, e := filepath.EvalSymlinks(filepath.Dir(full))
		if e != nil {
			return "", errors.New("folder not found")
		}
		real, err = filepath.Join(dir, filepath.Base(full)), nil
	}
	if err != nil {
		return "", errors.New("bad path")
	}
	if r, err := filepath.Rel(root, real); err != nil || r == ".." || strings.HasPrefix(r, ".."+string(filepath.Separator)) {
		return "", errors.New("outside the opened folder")
	}
	return real, nil
}

func mtimeMs(st fs.FileInfo) int64 { return st.ModTime().UnixMilli() }

func (s *server) open(c *conn, r *request, root string) map[string]any {
	p, err := resolveIn(root, r.Path)
	if err != nil {
		return fail(err.Error())
	}
	st, err := os.Stat(p)
	if err != nil || !st.Mode().IsRegular() {
		return fail("not a file")
	}
	if st.Size() > maxFile {
		return fail("file is too large")
	}
	b, err := os.ReadFile(p)
	if err != nil {
		return fail("cannot read")
	}
	if bytes.IndexByte(b, 0) >= 0 || !utf8.Valid(b) {
		return fail("not a text file")
	}
	// The page always gets LF. crlf is true when any line ends in CRLF (all of them, or a mixed file);
	// save looks at the file on disk to put the endings back.
	text := string(b)
	crlf := strings.Contains(text, "\r\n")
	if crlf {
		text = strings.ReplaceAll(text, "\r\n", "\n")
	}
	c.mu.Lock()
	c.watch[r.Path] = watched{root, mtimeMs(st)}
	c.mu.Unlock()
	return map[string]any{"ok": true, "text": text, "mtime": mtimeMs(st), "crlf": crlf}
}

// eolOf says how the lines of b end: "lf", "crlf" or "mixed"; a file without CRLF is "lf".
func eolOf(b []byte) string {
	switch n := bytes.Count(b, []byte("\r\n")); {
	case n == 0:
		return "lf"
	case n == bytes.Count(b, []byte("\n")):
		return "crlf"
	}
	return "mixed"
}

// keepEndings gives text (lines ending in LF) the line endings of old, a file with mixed endings.
// Lines before and after the edited part keep their own ending; a line inside it takes the ending
// of the old line at the same place, and a line past the old ones the last old ending.
// Unchanged text comes back as old byte for byte.
func keepEndings(old, text string) string {
	ol := strings.Split(old, "\n")
	ends := make([]string, len(ol)-1) // ends[i] follows old line i
	for i := range ends {
		ends[i] = "\n"
		if strings.HasSuffix(ol[i], "\r") {
			ol[i], ends[i] = ol[i][:len(ol[i])-1], "\r\n"
		}
	}
	nl := strings.Split(text, "\n")
	head, tail := 0, 0
	for head < len(ol) && head < len(nl) && ol[head] == nl[head] {
		head++
	}
	for tail < len(ol)-head && tail < len(nl)-head && ol[len(ol)-1-tail] == nl[len(nl)-1-tail] {
		tail++
	}
	var b strings.Builder
	b.Grow(len(text) + len(ends))
	for j, line := range nl {
		b.WriteString(line)
		if j == len(nl)-1 {
			break
		}
		i := j // the old line this one stands for
		if j >= len(nl)-tail {
			i = j - len(nl) + len(ol)
		}
		end := "\n"
		if len(ends) > 0 {
			end = ends[min(i, len(ends)-1)]
		}
		b.WriteString(end)
	}
	return b.String()
}

// inside says whether real (a path with no symlinks) is root or under it.
func inside(root, real string) bool {
	r, err := filepath.Rel(root, real)
	return err == nil && r != ".." && !strings.HasPrefix(r, ".."+string(filepath.Separator))
}

// savePath is where save writes rel: what open would read. A symlink on the way (a folder, or the
// file itself) is followed when its target is inside root, so save writes the target and the link
// stays a link; a link out of root or a dangling one is refused. missing lists the folders that do
// not exist yet, outermost first; save checks that the returned path is a regular file.
func savePath(root, rel string) (p string, missing []string, err error) {
	if rel == "" || strings.ContainsRune(rel, 0) || !filepath.IsLocal(filepath.FromSlash(rel)) {
		return "", nil, errors.New("bad path")
	}
	follow := func(p string) (string, error) { // a symlink at p: its target, if that is inside root
		real, err := filepath.EvalSymlinks(p)
		if err != nil {
			return "", errors.New("not a regular file") // dangling
		}
		if !inside(root, real) {
			return "", errors.New("outside the opened folder")
		}
		return real, nil
	}
	parts := strings.Split(filepath.Clean(filepath.FromSlash(rel)), string(filepath.Separator))
	dir := root
	for _, part := range parts[:len(parts)-1] {
		next := filepath.Join(dir, part)
		if missing != nil {
			missing = append(missing, next)
			dir = next
			continue
		}
		st, err := os.Lstat(next)
		switch {
		case errors.Is(err, fs.ErrNotExist):
			missing = append(missing, next)
		case err != nil:
			return "", nil, errors.New("bad path")
		case st.Mode()&fs.ModeSymlink != 0:
			if next, err = follow(next); err != nil {
				return "", nil, err
			}
			if st, err = os.Stat(next); err != nil || !st.IsDir() {
				return "", nil, errors.New("not a folder")
			}
		case !st.IsDir():
			return "", nil, errors.New("not a folder")
		}
		dir = next
	}
	p = filepath.Join(dir, parts[len(parts)-1])
	if st, err := os.Lstat(p); err == nil && st.Mode()&fs.ModeSymlink != 0 {
		if p, err = follow(p); err != nil {
			return "", nil, err
		}
	}
	return p, missing, nil
}

// writeInPlace rewrites the file itself (same inode, so its hard links stay one file), never
// following a symlink at p where the system allows saying so.
func writeInPlace(p, text string, mode fs.FileMode) error {
	f, err := os.OpenFile(p, os.O_WRONLY|os.O_CREATE|os.O_TRUNC|oNoFollow, mode)
	if err != nil {
		return err
	}
	_, err = f.WriteString(text)
	if err == nil {
		err = f.Sync()
	}
	if e := f.Close(); err == nil {
		err = e
	}
	return err
}

func (s *server) save(c *conn, r *request, root string) map[string]any {
	p, missing, err := savePath(root, r.Path)
	if err != nil {
		return fail(err.Error())
	}
	mode := fs.FileMode(0o644)
	st, err := os.Lstat(p) // symlinks are resolved: anything but a regular file here is refused, never replaced
	exists := err == nil
	switch {
	case err != nil && !errors.Is(err, fs.ErrNotExist):
		return fail("cannot read")
	case exists && !st.Mode().IsRegular():
		return fail("not a regular file")
	case exists && !canWrite(p, st):
		return fail("read only")
	case exists && !r.Force && mtimeMs(st) != r.Mtime:
		return fail("conflict") // changed on disk since the page read it
	case exists:
		mode = st.Mode().Perm()
	}
	text := r.Text
	// The page asks for CRLF when the file had any when opened; the file on disk decides how:
	// all CRLF → every line CRLF, mixed → each line keeps its own, all LF → as is (it became LF since).
	// No file on disk → CRLF as the page asks.
	if r.CRLF {
		eol := "crlf"
		if b, err := os.ReadFile(p); exists && err == nil && len(b) <= maxFile {
			if eol = eolOf(b); eol == "mixed" {
				text = keepEndings(string(b), text)
			}
		}
		if eol == "crlf" {
			text = strings.ReplaceAll(text, "\n", "\r\n")
		}
	}
	// the limits open has, so save never writes a file the editor then cannot open
	if len(text) > maxFile {
		return fail("file is too large")
	}
	if strings.IndexByte(text, 0) >= 0 || !utf8.ValidString(text) {
		return fail("not a text file")
	}
	for _, d := range missing {
		if os.Mkdir(d, 0o755) != nil {
			return fail("cannot write here")
		}
	}
	if exists && linkCount(st) > 1 { // a rename would split the hard links: write the file itself
		err = writeInPlace(p, text, mode)
	} else {
		err = s.writeRenamed(p, text, mode)
	}
	if errors.Is(err, fs.ErrPermission) {
		if exists {
			return fail("read only")
		}
		return fail("cannot write here")
	}
	if err != nil {
		return fail("write failed")
	}
	st, err = os.Lstat(p)
	if err != nil {
		return fail("write failed")
	}
	c.mu.Lock()
	c.watch[r.Path] = watched{root, mtimeMs(st)}
	c.mu.Unlock()
	// crlf: how the page should ask next time, from what was written (a mixed file that lost its
	// last CRLF line is LF from now on)
	return map[string]any{"ok": true, "mtime": mtimeMs(st), "crlf": strings.Contains(text, "\r\n")}
}

// writeRenamed writes a temporary file and renames it over p, so a crash never leaves half a file.
// The temporary file normally sits next to p; a remote server keeps it in its own folder instead, so
// a dropped connection cannot leave a stray file in the project. When there is no temporary file
// (a folder without write permission) or, on a remote server, the rename cannot reach p (another
// drive, the file held open), it writes p in place.
func (s *server) writeRenamed(p, text string, mode fs.FileMode) error {
	tmpDir := filepath.Dir(p)
	if s.tmp != "" {
		tmpDir = s.tmp
	}
	tmp, err := os.CreateTemp(tmpDir, ".beacon-*")
	if err != nil {
		return writeInPlace(p, text, mode)
	}
	if err == nil {
		name := tmp.Name()
		_, err = tmp.WriteString(text)
		if err == nil {
			err = tmp.Chmod(mode)
		}
		if err == nil {
			err = tmp.Sync()
		}
		if e := tmp.Close(); err == nil {
			err = e
		}
		if err == nil {
			err = os.Rename(name, p)
		}
		if err != nil {
			_ = os.Remove(name)
		}
	}
	if err != nil && s.tmp != "" {
		err = writeInPlace(p, text, mode)
	}
	return err
}

// goneMtime marks a watched file that is missing on disk: any file found there later differs from it.
const goneMtime = int64(-1 << 63)

// watchLoop tells the page when a file it has open changes, disappears or comes back.
func (s *server) watchLoop(c *conn, done <-chan struct{}) {
	t := time.NewTicker(time.Second)
	defer t.Stop()
	for {
		select {
		case <-done:
			return
		case <-t.C:
		}
		c.mu.Lock()
		paths := make(map[string]string, len(c.watch))
		for p, w := range c.watch {
			paths[p] = w.root
		}
		c.mu.Unlock()
		cur := s.rootDir()
		for rel, root := range paths {
			if root != cur { // opened in a folder the server has left: not this project's file, nothing to report until the folder is back
				continue
			}
			p, err := resolveIn(root, rel)
			if err != nil {
				continue
			}
			st, err := os.Stat(p)
			c.mu.Lock()
			known, still := c.watch[rel]
			var ev map[string]any
			switch {
			case !still || known.root != root:
			case err != nil:
				if known.mtime != goneMtime { // said once; the file stays watched and is reported again when it is back
					c.watch[rel] = watched{root, goneMtime}
					ev = map[string]any{"ev": "gone", "path": rel}
				}
			case mtimeMs(st) != known.mtime:
				c.watch[rel] = watched{root, mtimeMs(st)}
				ev = map[string]any{"ev": "changed", "path": rel, "mtime": mtimeMs(st)}
			}
			c.mu.Unlock()
			if ev != nil && c.push(ev) != nil {
				return
			}
		}
	}
}
