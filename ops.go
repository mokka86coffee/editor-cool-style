// Commands from the page: the request shape and handle, which sends each command to its code.
package main

import (
	"encoding/json"
	"os"
	"path/filepath"
	"sort"
	"strings"
)

// freeOps are the commands that do not depend on the opened folder: hello
// enters the session, dirs and chroot choose a folder by their own path,
// termkill commitkill livestop stop this socket's own process, close forgets a
// watched file, termack confirms what this socket's own shell has printed, seen
// tells whether the tab is on the screen. Every other command must name the folder the page has open
// (request.Root, as hello and chroot gave it in "dir"); handle refuses it with
// errFolder when the root is missing or is not the server's folder, and
// otherwise the command works in exactly the folder that was compared,
// whatever chroot does meanwhile. The page keeps the same list as AWAY_OPS
// (web/js/net.js); .claude/tests/root_check.py compares the two.
var freeOps = map[string]bool{"hello": true, "dirs": true, "chroot": true, "termkill": true, "commitkill": true, "livestop": true, "close": true, "termack": true, "seen": true}

// ---------- commands ----------

// slowOps may take seconds (the network, a big tree, git on a big repository,
// the user's shell starting up); each runs beside the others, so their answers
// may come in another order than they were asked. Commands that write
// (gitstage, pocketsave, taskssave) stay out: for them the order matters.
var slowOps = map[string]bool{"gitfetch": true, "gitpushdel": true, "gitbranchdel": true, "search": true, "gitprep": true, "gitpush": true, "gitlog": true, "def": true,
	"gitchanges": true, "gitshow": true, "gitdiff": true, "gitsheet": true, "gitfind": true, "branch": true, "tree": true, "fmt": true, "fix": true, "complete": true, "completeApply": true, "diag": true, "tcomplete": true,
	"githead": true, "peek": true}

type request struct {
	ID     int64           `json:"id"`
	Op     string          `json:"op"`
	Path   string          `json:"path"`
	Text   string          `json:"text"`
	Mtime  int64           `json:"mtime"`
	Force  bool            `json:"force"`
	CRLF   bool            `json:"crlf"`
	Hash   string          `json:"hash"`
	Hashes []string        `json:"hashes"` // gitfind: the commits whose files are asked, at most 200
	Line   int             `json:"line"`
	Def    bool            `json:"def"`
	Files  []string        `json:"files"`
	Push   bool            `json:"push"`
	Sid    string          `json:"sid"`    // hello: the id of the page load; the git frame shows its parent's
	Take   bool            `json:"take"`   // hello: take the session from the tab that holds it
	Boot   string          `json:"boot"`   // hello: the bootStamp of the tab's first hello, '' before it
	Root   string          `json:"root"`   // all but freeOps: the folder the page has open, as hello and chroot named it in "dir"
	Qual   string          `json:"qual"`   // def: what stands before the dot, for a.b
	From   string          `json:"from"`   // gitdiff: the old name of a renamed file
	Src    string          `json:"src"`    // def: the text of the file as the page has it, when it is not saved; diag: "ts" or "lint"
	Buf    bool            `json:"buf"`    // def: src is sent, even when it is the empty string
	Col    int             `json:"col"`    // complete, completeApply: the caret's column, 1-based, in UTF-16 units
	Prefix string          `json:"prefix"` // complete: the part of the name before the caret
	Name   string          `json:"name"`   // completeApply: the chosen item's name, source and data as complete gave them
	Source string          `json:"source"`
	Data   json.RawMessage `json:"data"`
	Items  json.RawMessage `json:"items"` // taskssave: the project's whole list of tasks; meetssave: the whole list of meetings; prefssave: the set of settings
	Cwd    string          `json:"cwd"`   // tcomplete: the terminal's folder as the page has it
	Word   string          `json:"word"`  // tcomplete: the word to complete, unquoted
	Kind   string          `json:"kind"`  // tcomplete: path, dir, branch, rbranch, npm or root

	Run  int64  `json:"run"`  // terminput: the run the answer is for
	Eof  bool   `json:"eof"`  // terminput: the end of input (Ctrl+D) instead of text
	Cols int    `json:"cols"` // term, termsize: the grid of the page's terminal, for the live shell
	Rows int    `json:"rows"`
	S    string `json:"s"` // termkeys: raw bytes for the terminal
	N    int    `json:"n"` // termack: how much output the page has taken in, in UTF-16 units

	On bool `json:"on"` // seen: the tab is on the screen

	NoHook bool `json:"noHook"` // gitprep: "git commit --no-verify", the pre-commit and commit-msg hooks do not run

	gen [2]int64 // termGen and commitGen of the socket when the request was read: see runSteps
}

func fail(msg string) map[string]any { return map[string]any{"ok": false, "err": msg} }

func (s *server) handle(c *conn, r *request) map[string]any {
	if r.Op != "hello" && !s.inSession(c) {
		return fail(errNoSession)
	}
	root := s.rootDir() // read once: what a command is checked against is what it then works in
	if !freeOps[r.Op] && r.Root != s.display(root) {
		return fail(errFolder)
	}
	if repoOps[r.Op] {
		defer s.repoTouch() // repo.go
	}
	if d, ok := watchOps[r.Op]; ok {
		defer s.watchKick(d) // watch.go
	}
	switch r.Op {
	case "hello":
		_, stamp := page()
		if r.Boot != "" && r.Boot != bootStamp { // a tab from an earlier run: stays out and learns only that the run is another, not this run's folder
			return map[string]any{"ok": true, "v": serverVer, "page": stamp, "boot": bootStamp, "old": true}
		}
		in := s.enter(c, r.Sid, r.Take)
		root := s.rootDir()
		if in {
			lintServer.Store(s)
			servicesOpen(root) // the project is open: its services start in the background, at once (services.go)
			s.repoSeen(true)
			s.repoTouch()
		}
		res := map[string]any{"ok": true, "root": filepath.Base(root), "dir": s.display(root), "v": serverVer, "page": stamp, "label": s.label, "far": s.far, "busy": !in, "boot": bootStamp}
		if in {
			s.repoTell(root, res)
		}
		return res
	case "seen": // the tab went out of sight or came back: nothing about the repository is checked for a page nobody looks at
		s.repoSeen(r.On)
		return map[string]any{"ok": true}
	case "tree":
		files, cut := s.tree(root)
		return map[string]any{"ok": true, "files": files, "truncated": cut}
	case "open":
		return s.open(c, r, root)
	case "fmt":
		return s.fmtText(c, r, root)
	case "fix":
		return s.fix(c, r, root) // fix.go
	case "save":
		return s.save(c, r, root)
	case "branch":
		res := map[string]any{"ok": true}
		for k, v := range s.repoCheck(root, true).branch { // a copy: the state is shared
			res[k] = v
		}
		return res
	case "search":
		return s.search(root, r.Text, r.Def)
	case "githead":
		return s.gitHead(root, r.Path)
	case "peek":
		return s.peek(root, r.Path, r.Line)
	case "def":
		return s.def(r, root)
	case "complete": // completion from the project's TypeScript service (tsserver.go)
		return s.complete(r, root)
	case "completeApply":
		return s.completeApply(r, root)
	case "diag": // messages of TypeScript or ESLint about a saved file (diag.go)
		return s.diag(r, root)
	case "live":
		return s.live(c, r, root)
	case "term":
		return s.term(c, r, root)
	case "termopen": // the shell with its line editor (termlink.go)
		return s.termOpen(c, r, root)
	case "gitchanges":
		if r.Def { // opening the commit window: everything goes in first (D144)
			defer s.repoTouch()
			return s.gitChangesAdd(root)
		}
		return s.gitChanges(root)
	case "gitprep": // it stages, then git commit begins with a lock of the index: one check after both
		defer s.repoHold()()
		return s.gitPrep(c, r, root)
	case "gitmsg":
		return s.gitMsg(c, r)
	case "gitstage":
		return s.gitStage(r, root)
	case "gitpush":
		return s.gitPush(c, r, root)
	case "commitkill":
		c.commitCancel()
		return map[string]any{"ok": true}
	case "tcomplete": // Tab in the terminal (termcomplete.go)
		return s.tcomplete(c, r, root)
	case "terminput": // an answer to the running program (termlink.go)
		return c.termInput(r)
	case "termkeys": // what the page's terminal answers to the running program
		return c.termKeys(r)
	case "termack": // the page has taken in this much of the output
		return c.termAck(r)
	case "termsize": // the panel has another size
		return c.termSize(r)
	case "termkill":
		c.stopTerm()
		return map[string]any{"ok": true}
	case "livestop":
		c.stopLive()
		return map[string]any{"ok": true}
	case "gitbranchdel":
		return gitBranchDelete(root, r.Path, r.Force)
	case "gitpushdel":
		return gitRemoteDelete(root, r.Path)
	case "gitfetch":
		return gitFetch(root)
	case "gitlog":
		return gitLog(root, r.Path)
	case "gitshow":
		return gitShow(root, r.Hash)
	case "gitdiff":
		return gitDiff(root, r.Hash, r.Path, r.From)
	case "gitfind": // the files of many commits at once, for the history search
		return gitFind(root, r.Hashes)
	case "gitsheet": // the changes of every file of a commit at once
		return gitSheet(root, r.Hash)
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
		s.repoForget()
		s.repoTouch()
		lintServer.Store(s)
		servicesOpen(dir) // the services of the folder left stop, the ones this one needs start in the background (services.go)

		c.mu.Lock()
		c.watch = map[string]watched{}
		c.mu.Unlock()
		return map[string]any{"ok": true, "root": filepath.Base(dir), "dir": s.display(dir)}
	case "pocket":
		return s.pocketGet(root)
	case "pocketsave":
		return s.pocketSave(r, root)
	case "tasks":
		return s.tasksGet(root)
	case "taskssave":
		return s.tasksSave(r, root)
	case "meets":
		return s.meetsGet()
	case "meetssave":
		return s.meetsSave(r)
	case "prefs":
		return s.prefsGet()
	case "prefssave":
		return s.prefsSave(r)
	case "close":
		c.mu.Lock()
		delete(c.watch, r.Path)
		c.mu.Unlock()
		if p, err := resolveIn(root, r.Path); err == nil {
			tsClose(p)
		}
		return map[string]any{"ok": true}
	}
	return fail("unknown command")
}
