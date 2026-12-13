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

func (s *server) save(c *conn, r *request, root string) map[string]any {
	p, err := resolveIn(root, r.Path)
	if err != nil {
		return fail(err.Error())
	}
	mode := fs.FileMode(0o644)
	if st, err := os.Stat(p); err == nil {
		if !st.Mode().IsRegular() {
			return fail("not a file")
		}
		if !r.Force && mtimeMs(st) != r.Mtime {
			return fail("conflict") // changed on disk since the page read it
		}
		mode = st.Mode().Perm()
	}
	text := r.Text
	if r.CRLF {
		text = strings.ReplaceAll(text, "\n", "\r\n")
	}
	// write a temporary file and rename it over the real one, so a crash never leaves half a file.
	// It normally sits next to the target; a remote server keeps it in its own folder instead, so a
	// dropped connection cannot leave a stray file in the project.
	tmpDir := filepath.Dir(p)
	if s.tmp != "" {
		tmpDir = s.tmp
	}
	tmp, err := os.CreateTemp(tmpDir, ".beacon-*")
	if err != nil && s.tmp == "" {
		return fail("cannot write here")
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
	if err != nil && s.tmp != "" { // another drive, or the file is held open: write it in place
		err = os.WriteFile(p, []byte(text), mode)
	}
	if err != nil {
		return fail("write failed")
	}
	st, err := os.Stat(p)
	if err != nil {
		return fail("write failed")
	}
	c.mu.Lock()
	c.watch[r.Path] = watched{root, mtimeMs(st)}
	c.mu.Unlock()
	return map[string]any{"ok": true, "mtime": mtimeMs(st)}
}

// watchLoop tells the page when a file it has open changes or disappears.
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
				delete(c.watch, rel)
				ev = map[string]any{"ev": "gone", "path": rel}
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
