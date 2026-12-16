// Tab in the terminal: names for the word at the caret (web/js/tools/terminal.js).
// Read only: a folder listing, the repository's branches, the scripts of package.json.
package main

import (
	"encoding/json"
	"os"
	"path/filepath"
	"sort"
	"strings"
)

// tcompleteMax is how many names one answer carries at most.
const tcompleteMax = 50

// tcomplete answers the op of the same name: r.Cwd is the terminal's folder as
// the page has it (display form), r.Word the word to complete, unquoted, and
// r.Kind what it is: "path", "dir" (folders only), "branch" (local and
// remote-tracking names), "rbranch" (branch names without the remote, for push
// and pull), "npm" (scripts of package.json), "root" (only the root below).
// Every answer carries "root", the opened folder as an absolute path, for cd.
// Any failure is an empty list.
func (s *server) tcomplete(c *conn, r *request, root string) map[string]any {
	items := []string{}
	ans := map[string]any{"ok": true, "items": items, "root": root}
	if r.Kind == "root" {
		return ans
	}
	c.mu.Lock()
	tc := c.termCwd
	c.mu.Unlock()
	cwd, ok := s.termFolder(r.Cwd, tc)
	if !ok {
		return ans
	}
	switch r.Kind {
	case "path", "dir":
		items = s.pathNames(cwd, tc, r.Word, r.Kind == "dir", "/"+string(filepath.Separator))
	case "branch", "rbranch":
		items = branchNames(cwd, r.Word, r.Kind == "rbranch")
	case "npm":
		items = npmScripts(cwd, r.Word)
	}
	if len(items) > tcompleteMax {
		items = items[:tcompleteMax]
	}
	ans["items"] = items
	return ans
}

// termFolder turns a folder named by the page into a real one, checked as the
// other ops check theirs (folder): under home or a root of this run; or the
// terminal's own folder and what lies under it, wherever the terminal went.
func (s *server) termFolder(p, termCwd string) (string, bool) {
	if dir, err := s.folder(p, true); err == nil {
		return dir, true
	}
	if termCwd == "" {
		return "", false
	}
	if !filepath.IsAbs(p) && p != "~" && !strings.HasPrefix(p, "~/") {
		return "", false
	}
	dir := filepath.Clean(p)
	if strings.HasPrefix(p, "~") {
		if s.home == "" {
			return "", false
		}
		dir = filepath.Join(s.home, filepath.FromSlash(strings.TrimPrefix(strings.TrimPrefix(p, "~"), "/")))
	}
	if real, err := filepath.EvalSymlinks(dir); err == nil {
		dir = real
	}
	tc := termCwd
	if real, err := filepath.EvalSymlinks(tc); err == nil {
		tc = real
	}
	if rel, err := filepath.Rel(tc, dir); err != nil || rel == ".." || strings.HasPrefix(rel, ".."+string(filepath.Separator)) {
		return "", false
	}
	if st, err := os.Stat(dir); err != nil || !st.IsDir() {
		return "", false
	}
	return dir, true
}

// splitWord cuts a typed path at its last separator (any byte of seps):
// "src/co" → "src/", "co". On Windows seps holds both slashes.
func splitWord(word, seps string) (dir, base string) {
	i := strings.LastIndexAny(word, seps)
	return word[:i+1], word[i+1:]
}

// pathNames lists what the typed word can grow into: the word's folder part
// as typed, then each name that starts with the rest; folders end in "/".
// Exact-case matches first; with none, the case is ignored.
func (s *server) pathNames(cwd, termCwd, word string, dirsOnly bool, seps string) []string {
	if word == "~" {
		return []string{"~/"}
	}
	part, base := splitWord(word, seps)
	var at string
	switch {
	case part == "":
		at = cwd
	case strings.HasPrefix(part, "~/") || strings.HasPrefix(part, "~"+string(filepath.Separator)):
		if s.home == "" {
			return []string{}
		}
		at = filepath.Join(s.home, filepath.FromSlash(part[2:]))
	case filepath.IsAbs(part):
		at = filepath.Clean(part)
	default:
		at = filepath.Join(cwd, filepath.FromSlash(part))
	}
	dir, ok := s.termFolder(at, termCwd)
	if !ok {
		return []string{}
	}
	ents, err := os.ReadDir(dir)
	if err != nil {
		return []string{}
	}
	pick := func(fold bool) []string {
		out := []string{}
		for _, e := range ents {
			n := e.Name()
			if strings.HasPrefix(n, ".") && !strings.HasPrefix(base, ".") {
				continue
			}
			if fold && !strings.HasPrefix(strings.ToLower(n), strings.ToLower(base)) || !fold && !strings.HasPrefix(n, base) {
				continue
			}
			isDir := e.IsDir()
			if !isDir && e.Type()&os.ModeSymlink != 0 {
				if st, err := os.Stat(filepath.Join(dir, n)); err == nil && st.IsDir() {
					isDir = true
				}
			}
			if dirsOnly && !isDir {
				continue
			}
			if isDir {
				n += "/"
			}
			out = append(out, part+n)
		}
		return out
	}
	out := pick(false)
	if len(out) == 0 {
		out = pick(true)
	}
	sort.Slice(out, func(i, j int) bool { return strings.ToLower(out[i]) < strings.ToLower(out[j]) })
	return out
}

// branchNames: the local branches, then the remote-tracking ones (origin/x);
// with bare, the remote ones without their remote and without repeats.
// What git cannot list (no repository, no git) is no names.
func branchNames(dir, prefix string, bare bool) []string {
	out, err := git(dir, "for-each-ref", "--format=%(refname)", "refs/heads", "refs/remotes")
	names, seen := []string{}, map[string]bool{}
	if err != nil {
		return names
	}
	for _, ln := range strings.Split(strings.TrimSpace(string(out)), "\n") {
		var n string
		switch {
		case strings.HasPrefix(ln, "refs/heads/"):
			n = strings.TrimPrefix(ln, "refs/heads/")
		case strings.HasPrefix(ln, "refs/remotes/"):
			n = strings.TrimPrefix(ln, "refs/remotes/")
			if strings.HasSuffix(n, "/HEAD") || !strings.Contains(n, "/") {
				continue
			}
			if bare {
				n = n[strings.Index(n, "/")+1:]
			}
		}
		if n != "" && !seen[n] && strings.HasPrefix(n, prefix) {
			seen[n] = true
			names = append(names, n)
		}
	}
	return names
}

// npmScripts: the names of "scripts" in dir/package.json, sorted.
func npmScripts(dir, prefix string) []string {
	names := []string{}
	b, err := os.ReadFile(filepath.Join(dir, "package.json"))
	if err != nil || len(b) > 4<<20 {
		return names
	}
	var pj struct {
		Scripts map[string]json.RawMessage `json:"scripts"`
	}
	if json.Unmarshal(b, &pj) != nil {
		return names
	}
	for n := range pj.Scripts {
		if strings.HasPrefix(n, prefix) {
			names = append(names, n)
		}
	}
	sort.Strings(names)
	return names
}
