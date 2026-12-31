// Commands from the page: the request shape and handle, which sends each command to its code.
package main

import (
	"encoding/json"
	"os"
	"path/filepath"
	"sort"
	"strings"
)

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
	Case   bool            `json:"case"`  // search: the case counts
	Whole  bool            `json:"whole"` // search: whole words only
	Re     bool            `json:"re"`    // search: the text is a regular expression
	Files  []string        `json:"files"`
	Push   bool            `json:"push"`
	Sid    string          `json:"sid"`    // hello: the id of the page load; the git frame shows its parent's
	Take   bool            `json:"take"`   // hello: take the session from the tab that holds it
	Boot   string          `json:"boot"`   // hello: the bootStamp of the tab's first hello, '' before it
	Root   string          `json:"root"`   // all but the commands marked anywhere: the folder the page has open, as hello and chroot named it in "dir"
	Qual   string          `json:"qual"`   // def: what stands before the dot, for a.b
	From   string          `json:"from"`   // gitdiff, linehistat: the old name of a renamed file
	Src    string          `json:"src"`    // def: the text of the file as the page has it, when it is not saved; diag: "ts", "lint" or "imports"
	Buf    bool            `json:"buf"`    // def: src is sent, even when it is the empty string
	Col    int             `json:"col"`    // complete, completeApply: the caret's column, 1-based, in UTF-16 units
	Prefix string          `json:"prefix"` // complete: the part of the name before the caret
	Name   string          `json:"name"`   // completeApply: the chosen item's name, source and data as complete gave them
	Source string          `json:"source"`
	Data   json.RawMessage `json:"data"`  // reqsend: the request to send (reqQuery in reqsend.go)
	Items  json.RawMessage `json:"items"` // taskssave: the project's whole list of tasks; meetssave: the whole list of meetings; prefssave: the set of settings; coinssave: the positions of the coins; reqssave: the requests of the project and the logins of their sites
	Cwd    string          `json:"cwd"`   // tcomplete: the terminal's folder as the page has it
	Word   string          `json:"word"`  // tcomplete: the word to complete, unquoted
	Kind   string          `json:"kind"`  // tcomplete: path, dir, branch, rbranch, npm or root

	Run  int64  `json:"run"`  // terminput: the run the answer is for
	Eof  bool   `json:"eof"`  // terminput: the end of input (Ctrl+D) instead of text
	Cols int    `json:"cols"` // term, termsize: the grid of the page's terminal, for the live shell
	Rows int    `json:"rows"`
	S    string `json:"s"` // termkeys: raw bytes for the terminal
	N    int    `json:"n"` // termack: how much output the page has taken in, in UTF-16 units; linehist: how many lines, from line on

	On bool `json:"on"` // seen: the tab is on the screen

	NoHook bool `json:"noHook"` // gitprep: "git commit --no-verify", the pre-commit and commit-msg hooks do not run

	gen    [2]int64 // termGen and commitGen of the socket when the request was read: see runSteps
	reqGen int64    // the same for reqGen: see opReqSend
}

func fail(msg string) map[string]any { return map[string]any{"ok": false, "err": msg} }

// command is one command of the protocol. The rows of commands name no fields, so a row that leaves one of them out does not compile: whoever
// adds a command has to say whether it may hold up the socket and whether it needs the folder.
type command struct {
	turn  opTurn
	place opPlace
	run   func(s *server, c *conn, r *request, root string) map[string]any
}

// opTurn says whether what is asked next on the same socket waits for the command.
type opTurn bool

const (
	// inOrder: the next request is read after the answer. Commands that write (save, gitstage, pocketsave, taskssave) are here, slow or
	// not: for them the order matters.
	inOrder opTurn = false
	// beside: may take seconds (the network, a big tree, git on a big repository, the user's shell starting up); each runs beside the
	// others, so their answers may come in another order than they were asked.
	beside opTurn = true
)

// opPlace says whether the command works in the opened folder.
type opPlace bool

const (
	// inFolder: the command must name the folder the page has open (request.Root, as hello and chroot gave it in "dir"); handle refuses
	// it with errFolder when the root is missing or is not the server's folder, and otherwise the command works in exactly the folder
	// that was compared, whatever chroot does meanwhile.
	inFolder opPlace = false
	// anywhere: does not depend on the opened folder: hello enters the session, dirs and chroot choose a folder by their own path,
	// termkill commitkill livestop reqstop stop this socket's own process, close forgets a watched file, termack confirms what this socket's own
	// shell has printed, seen tells whether the tab is on the screen. The page keeps the same list as AWAY_OPS (web/js/net.js);
	// .claude/tests/root_check.py compares the two.
	anywhere opPlace = true
)

// commands is the protocol: every command the page may send, by its name in "op". The comment over a row names the fields of request it
// reads, besides id, op and root. After which of them the repository or the watched files are checked is said by repoOps (repo.go) and
// watchOps (watch.go).
var commands = map[string]command{
	// ---------- the session and the folder ----------

	// sid, take, boot
	"hello": {inOrder, anywhere, (*server).opHello},
	// on; the tab went out of sight or came back: nothing about the repository is checked for a page nobody looks at
	"seen": {inOrder, anywhere, func(s *server, c *conn, r *request, root string) map[string]any {
		s.repoSeen(r.On)
		return map[string]any{"ok": true}
	}},
	// path; subfolders of a folder under home, for the folder picker
	"dirs": {inOrder, anywhere, (*server).opDirs},
	// path; open another folder as the project: any folder under home, or one this server has already had open
	"chroot": {inOrder, anywhere, (*server).opChroot},

	// ---------- files ----------

	// no fields
	"tree": {beside, inFolder, func(s *server, c *conn, r *request, root string) map[string]any {
		files, cut := s.tree(root)
		return map[string]any{"ok": true, "files": files, "truncated": cut}
	}},
	// path
	"open": {inOrder, inFolder, (*server).open},
	// path, text, mtime, force, crlf
	"save": {inOrder, inFolder, (*server).save},
	// path; forgets a watched file
	"close": {inOrder, anywhere, func(s *server, c *conn, r *request, root string) map[string]any {
		c.mu.Lock()
		delete(c.watch, r.Path)
		c.mu.Unlock()
		if p, err := resolveIn(root, r.Path); err == nil {
			tsClose(p)
			goClose(p)
		}
		s.goIdleCheck() // the last .go file: gopls stops a minute later
		return map[string]any{"ok": true}
	}},
	// path, text
	"fmt": {beside, inFolder, (*server).fmtText},
	// path, text; fix.go
	"fix": {beside, inFolder, (*server).fix},
	// text, def
	"search": {beside, inFolder, func(s *server, c *conn, r *request, root string) map[string]any {
		return s.search(root, r.Text, r.Def, how{r.Case, r.Whole, r.Re})
	}},
	// path, line
	"peek": {beside, inFolder, func(s *server, c *conn, r *request, root string) map[string]any {
		return s.peek(root, r.Path, r.Line)
	}},

	// ---------- the code ----------

	// path, text, line, qual, src, buf
	"def": {beside, inFolder, func(s *server, c *conn, r *request, root string) map[string]any {
		return s.def(r, root)
	}},
	// path, text, line, col, prefix; completion from the project's TypeScript service (tsserver.go)
	"complete": {beside, inFolder, func(s *server, c *conn, r *request, root string) map[string]any {
		return s.complete(r, root)
	}},
	// path, text, line, col, name, source, data
	"completeApply": {beside, inFolder, func(s *server, c *conn, r *request, root string) map[string]any {
		return s.completeApply(r, root)
	}},
	// path, text, name, source; the import of a missing name from one of the places fix gave in ask (fix.go)
	"importApply": {beside, inFolder, func(s *server, c *conn, r *request, root string) map[string]any {
		return s.importApply(r, root)
	}},
	// path, text, mtime, src; messages of TypeScript or ESLint about a saved file, or the places to import its missing names from (diag.go)
	"diag": {beside, inFolder, func(s *server, c *conn, r *request, root string) map[string]any {
		return s.diag(r, root)
	}},
	// path
	"live": {inOrder, inFolder, (*server).live},
	// no fields
	"livestop": {inOrder, anywhere, func(s *server, c *conn, r *request, root string) map[string]any {
		c.stopLive()
		return map[string]any{"ok": true}
	}},

	// ---------- the terminal ----------

	// text, cols, rows
	"term": {inOrder, inFolder, (*server).term},
	// cols, rows; the shell with its line editor (termlink.go)
	"termopen": {inOrder, inFolder, (*server).termOpen},
	// run, text, eof; an answer to the running program (termlink.go)
	"terminput": {inOrder, inFolder, func(s *server, c *conn, r *request, root string) map[string]any {
		return c.termInput(r)
	}},
	// run, s; what the page's terminal answers to the running program
	"termkeys": {inOrder, inFolder, func(s *server, c *conn, r *request, root string) map[string]any {
		return c.termKeys(r)
	}},
	// n; the page has taken in this much of the output
	"termack": {inOrder, anywhere, func(s *server, c *conn, r *request, root string) map[string]any {
		return c.termAck(r)
	}},
	// cols, rows; the panel has another size
	"termsize": {inOrder, inFolder, func(s *server, c *conn, r *request, root string) map[string]any {
		return c.termSize(r)
	}},
	// no fields
	"termkill": {inOrder, anywhere, func(s *server, c *conn, r *request, root string) map[string]any {
		c.stopTerm()
		return map[string]any{"ok": true}
	}},
	// cwd, word, kind; Tab in the terminal (termcomplete.go)
	"tcomplete": {beside, inFolder, (*server).tcomplete},

	// ---------- git ----------

	// no fields
	"branch": {beside, inFolder, func(s *server, c *conn, r *request, root string) map[string]any {
		res := map[string]any{"ok": true}
		for k, v := range s.repoCheck(root, true).branch { // a copy: the state is shared
			res[k] = v
		}
		return res
	}},
	// path
	"githead": {beside, inFolder, func(s *server, c *conn, r *request, root string) map[string]any {
		return s.gitHead(root, r.Path)
	}},
	// def
	"gitchanges": {beside, inFolder, func(s *server, c *conn, r *request, root string) map[string]any {
		if r.Def { // opening the commit window: everything goes in first (D144)
			return s.gitChangesAdd(root)
		}
		rev := s.repoSettle(root) // before the list is read: it has seen at least this state
		return withRev(s.gitChanges(root), rev)
	}},
	// def, noHook; it stages, then git commit begins with a lock of the index: one check after both
	"gitprep": {beside, inFolder, func(s *server, c *conn, r *request, root string) map[string]any {
		defer s.repoHold()()
		return s.gitPrep(c, r, root)
	}},
	// text
	"gitmsg": {inOrder, inFolder, func(s *server, c *conn, r *request, root string) map[string]any {
		return s.gitMsg(c, r)
	}},
	// path, push
	"gitstage": {inOrder, inFolder, func(s *server, c *conn, r *request, root string) map[string]any {
		return s.gitStage(r, root)
	}},
	// no fields
	"gitpush": {beside, inFolder, (*server).gitPush},
	// no fields
	"commitkill": {inOrder, anywhere, func(s *server, c *conn, r *request, root string) map[string]any {
		c.commitCancel()
		return map[string]any{"ok": true}
	}},
	// path, force
	"gitbranchdel": {beside, inFolder, func(s *server, c *conn, r *request, root string) map[string]any {
		return gitBranchDelete(root, r.Path, r.Force)
	}},
	// path
	"gitpushdel": {beside, inFolder, func(s *server, c *conn, r *request, root string) map[string]any {
		return gitRemoteDelete(root, r.Path)
	}},
	// no fields
	"gitfetch": {beside, inFolder, func(s *server, c *conn, r *request, root string) map[string]any {
		return gitFetch(root)
	}},
	// path
	"gitlog": {beside, inFolder, func(s *server, c *conn, r *request, root string) map[string]any {
		return gitLog(root, r.Path)
	}},
	// hash
	"gitshow": {beside, inFolder, func(s *server, c *conn, r *request, root string) map[string]any {
		return gitShow(root, r.Hash)
	}},
	// hash, path, from
	"gitdiff": {beside, inFolder, func(s *server, c *conn, r *request, root string) map[string]any {
		return gitDiff(root, r.Hash, r.Path, r.From)
	}},
	// hashes; the files of many commits at once, for the history search
	"gitfind": {beside, inFolder, func(s *server, c *conn, r *request, root string) map[string]any {
		return gitFind(root, r.Hashes)
	}},
	// hash; the changes of every file of a commit at once
	"gitsheet": {beside, inFolder, func(s *server, c *conn, r *request, root string) map[string]any {
		return gitSheet(root, r.Hash)
	}},
	// path, line, n; the commits that changed these lines
	"linehist": {beside, inFolder, func(s *server, c *conn, r *request, root string) map[string]any {
		return s.lineHist(root, r.Path, r.Line, r.N)
	}},
	// hash, path, from; the file before and after one of these commits
	"linehistat": {beside, inFolder, func(s *server, c *conn, r *request, root string) map[string]any {
		return lineHistAt(root, r.Hash, r.Path, r.From)
	}},

	// ---------- what the page keeps on the server ----------

	// no fields
	"pocket": {inOrder, inFolder, func(s *server, c *conn, r *request, root string) map[string]any {
		return s.pocketGet(root)
	}},
	// text
	"pocketsave": {inOrder, inFolder, func(s *server, c *conn, r *request, root string) map[string]any {
		return s.pocketSave(r, root)
	}},
	// no fields
	"tasks": {inOrder, inFolder, func(s *server, c *conn, r *request, root string) map[string]any {
		return s.tasksGet(root)
	}},
	// items
	"taskssave": {inOrder, inFolder, func(s *server, c *conn, r *request, root string) map[string]any {
		return s.tasksSave(r, root)
	}},
	// no fields
	"meets": {inOrder, inFolder, func(s *server, c *conn, r *request, root string) map[string]any {
		return s.meetsGet()
	}},
	// items
	"meetssave": {inOrder, inFolder, func(s *server, c *conn, r *request, root string) map[string]any {
		return s.meetsSave(r)
	}},
	// no fields
	"prefs": {inOrder, inFolder, func(s *server, c *conn, r *request, root string) map[string]any {
		return s.prefsGet()
	}},
	// items
	"prefssave": {inOrder, inFolder, func(s *server, c *conn, r *request, root string) map[string]any {
		return s.prefsSave(r)
	}},
	// no fields
	"coins": {inOrder, inFolder, func(s *server, c *conn, r *request, root string) map[string]any {
		return s.coinsGet()
	}},
	// items
	"coinssave": {inOrder, inFolder, func(s *server, c *conn, r *request, root string) map[string]any {
		return s.coinsSave(r)
	}},

	// ---------- the window of requests (reqs.go) ----------

	// no fields
	"reqs": {inOrder, inFolder, func(s *server, c *conn, r *request, root string) map[string]any {
		return s.reqsGet(root)
	}},
	// items
	"reqssave": {inOrder, inFolder, func(s *server, c *conn, r *request, root string) map[string]any {
		return s.reqsSave(r, root)
	}},
	// text
	"reqcurl": {inOrder, inFolder, func(s *server, c *conn, r *request, root string) map[string]any {
		return opReqCurl(r)
	}},
	// data
	"reqsend": {beside, inFolder, func(s *server, c *conn, r *request, root string) map[string]any {
		return opReqSend(c, r)
	}},
	// no fields
	"reqstop": {inOrder, anywhere, func(s *server, c *conn, r *request, root string) map[string]any {
		c.stopReq()
		return map[string]any{"ok": true}
	}},
}

func (s *server) handle(c *conn, r *request) map[string]any {
	if r.Op != "hello" && !s.inSession(c) {
		return fail(errNoSession)
	}
	root := s.rootDir() // read once: what a command is checked against is what it then works in
	cmd := commands[r.Op]
	if cmd.place == inFolder && r.Root != s.display(root) {
		return fail(errFolder)
	}
	if repoOps[r.Op] {
		defer s.repoTouch() // repo.go
	}
	if d, ok := watchOps[r.Op]; ok {
		defer s.watchKick(d) // watch.go
	}
	if cmd.run == nil {
		return fail("unknown command")
	}
	return cmd.run(s, c, r, root)
}

// opHello lets the socket into the session, or tells that another tab holds it.
func (s *server) opHello(c *conn, r *request, _ string) map[string]any {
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
}

// opDirs lists the subfolders of a folder under home.
func (s *server) opDirs(c *conn, r *request, _ string) map[string]any {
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
}

// opChroot makes another folder the project.
func (s *server) opChroot(c *conn, r *request, _ string) map[string]any {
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
}
