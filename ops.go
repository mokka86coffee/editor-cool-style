// Commands from the page: the request shape and handle, which sends each command to its code.
package main

import (
	"os"
	"path/filepath"
	"sort"
	"strings"
)

// rootOps are the editor page's commands that write a file, run something in
// the opened folder, change the index or commit, or hand a file's text to a tab.
// Each must name the folder the page has open (request.Root, as hello and
// chroot gave it in "dir"); handle refuses it when that is not the server's
// folder, and otherwise the command works in exactly the folder that was
// compared, whatever chroot does meanwhile.
// Not checked: the git screen's commands (gitlog gitshow gitdiff gitfetch
// gitbranchdel gitpushdel), which do not send the folder, and the commands
// that only read (tree branch search peek def githead gitchanges).
var rootOps = map[string]bool{"open": true, "save": true, "live": true, "term": true, "gitstage": true, "gitprep": true, "gitpush": true}

// ---------- commands ----------

// slowOps may take seconds (the network, a big tree, the user's shell starting up); each runs beside the others.
var slowOps = map[string]bool{"gitfetch": true, "gitpushdel": true, "gitbranchdel": true, "search": true, "gitprep": true, "gitpush": true, "gitlog": true, "def": true}

type request struct {
	ID    int64    `json:"id"`
	Op    string   `json:"op"`
	Path  string   `json:"path"`
	Text  string   `json:"text"`
	Mtime int64    `json:"mtime"`
	Force bool     `json:"force"`
	CRLF  bool     `json:"crlf"`
	Hash  string   `json:"hash"`
	Line  int      `json:"line"`
	Def   bool     `json:"def"`
	Files []string `json:"files"`
	Push  bool     `json:"push"`
	Sid   string   `json:"sid"`  // hello: the id of the page load; the git frame shows its parent's
	Take  bool     `json:"take"` // hello: take the session from the tab that holds it
	Root  string   `json:"root"` // rootOps: the folder the page has open, as hello and chroot named it in "dir"
	Qual  string   `json:"qual"` // def: what stands before the dot, for a.b
	Src   string   `json:"src"`  // def: the text of the file as the page has it, when it is not saved
}

func fail(msg string) map[string]any { return map[string]any{"ok": false, "err": msg} }

func (s *server) handle(c *conn, r *request) map[string]any {
	if r.Op != "hello" && !s.inSession(c) {
		return fail(errNoSession)
	}
	root := s.rootDir() // read once: what a command of rootOps is checked against is what it then works in
	if rootOps[r.Op] && r.Root != s.display(root) {
		return fail(errFolder)
	}
	switch r.Op {
	case "hello":
		in := s.enter(c, r.Sid, r.Take)
		root := s.rootDir()
		_, stamp := page()
		return map[string]any{"ok": true, "root": filepath.Base(root), "dir": s.display(root), "v": serverVer, "page": stamp, "label": s.label, "busy": !in}
	case "tree":
		files, cut := s.tree()
		return map[string]any{"ok": true, "files": files, "truncated": cut}
	case "open":
		return s.open(c, r, root)
	case "save":
		return s.save(c, r, root)
	case "branch":
		if st := gitStatus(root); st != nil {
			st["ok"] = true
			return st
		}
		name, detached := gitBranch(root) // no git binary, or it failed: at least the branch name
		return map[string]any{"ok": true, "branch": name, "detached": detached}
	case "search":
		return s.search(r.Text, r.Def)
	case "githead":
		return s.gitHead(r.Path)
	case "peek":
		return s.peek(r.Path, r.Line)
	case "def":
		return s.def(r)
	case "live":
		return s.live(c, r, root)
	case "term":
		return s.term(c, r, root)
	case "gitchanges":
		return s.gitChanges()
	case "gitprep":
		return s.gitPrep(c, r, root)
	case "gitmsg":
		return s.gitMsg(c, r)
	case "gitstage":
		return s.gitStage(r, root)
	case "gitpush":
		return s.gitPush(c, root)
	case "commitkill":
		c.commitCancel()
		return map[string]any{"ok": true}
	case "termkill":
		c.stopTerm()
		return map[string]any{"ok": true}
	case "livestop":
		c.stopLive()
		return map[string]any{"ok": true}
	case "gitbranchdel":
		return gitBranchDelete(s.rootDir(), r.Path, r.Force)
	case "gitpushdel":
		return gitRemoteDelete(s.rootDir(), r.Path)
	case "gitfetch":
		return gitFetch(s.rootDir())
	case "gitlog":
		return gitLog(s.rootDir(), r.Path)
	case "gitshow":
		return gitShow(s.rootDir(), r.Hash)
	case "gitdiff":
		return gitDiff(s.rootDir(), r.Hash, r.Path)
	case "dirs": // subfolders of a folder under home, for the folder picker
		dir, err := s.folder(r.Path, false)
		if err != nil {
			return fail(err.Error())
		}
		ents, err := os.ReadDir(dir)
		if err != nil {
			return fail("cannot read folder")
		}
		names := []string{}
		for _, e := range ents {
			if e.IsDir() && !strings.HasPrefix(e.Name(), ".") {
				names = append(names, e.Name())
			}
		}
		sort.Slice(names, func(i, j int) bool { return strings.ToLower(names[i]) < strings.ToLower(names[j]) })
		return map[string]any{"ok": true, "path": s.display(dir), "dirs": names}
	case "chroot": // open another folder as the project: any folder under home, or one this server has already had open
		dir, err := s.folder(r.Path, true)
		if err != nil {
			return fail(err.Error())
		}
		s.mu.Lock()
		s.root = dir
		s.roots[dir] = true
		s.mu.Unlock()
		c.mu.Lock()
		c.watch = map[string]int64{}
		c.mu.Unlock()
		return map[string]any{"ok": true, "root": filepath.Base(dir), "dir": s.display(dir)}
	case "close":
		c.mu.Lock()
		delete(c.watch, r.Path)
		c.mu.Unlock()
		return map[string]any{"ok": true}
	}
	return fail("unknown command")
}
