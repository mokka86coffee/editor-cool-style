// Completion from the project's own TypeScript language service (tsserver):
// the ops complete and completeApply.
package main

import (
	"bufio"
	"bytes"
	"encoding/json"
	"errors"
	"hash/fnv"
	"io"
	"log"
	"os"
	"os/exec"
	"path/filepath"
	"runtime"
	"slices"
	"sort"
	"strconv"
	"strings"
	"sync"
	"time"
	"unicode"
	"unicode/utf8"
)

// One tsserver per typescript found (the one nearest above the file, up to the
// project root), all of them for the current root only: a new root stops the
// others. A service is started when the project is opened (services.go) or by
// the first request, and answers "starting" until the project is loaded; it
// lives as long as its root is the project: it is stopped on a change of root
// and with the server (it is a group of startGroup, so termKillAll gets it),
// and started again by the next request after a crash, not sooner than
// tsRestartGap after the last start.
var (
	tsMu         sync.Mutex
	tsAll        = map[string]*tsService{} // by the path of tsserver.js
	tsRoot       string                    // the project's root, as tsStopOther last heard it
	tsRestartGap = 5 * time.Second
	tsWait       = 1500 * time.Millisecond // a ready service answers in this time, or the page gets "busy"
)

type tsService struct {
	tsjs, root string

	mu        sync.Mutex
	cmd       *exec.Cmd // nil: not running
	out       chan []byte
	done      chan struct{} // closed when the process has been reaped
	gen       int           // counts the starts: a late answer of an old process changes nothing
	ready     bool          // the project is loaded
	seq       int
	pending   map[int]chan *tsResp
	files     map[string]tsFile // the text the service has for each file it has open
	started   time.Time
	logged    bool
	launching bool           // launch is under way
	noNode    bool           // node was not found: "none" from now on
	saves     map[string]int // by file: how many times it was saved (newSave)
	sem       tsSem          // for the search of imports that follows the messages (diag.go)
}

type tsFile struct {
	n             int
	h             uint64
	endLine, endO int // where the text ends, in tsserver's line and offset
}

type tsResp struct {
	Seq     int             `json:"request_seq"`
	Type    string          `json:"type"`
	Success bool            `json:"success"`
	Message string          `json:"message"`
	Body    json.RawMessage `json:"body"`
}

// tsItem is one completion for the page; Data goes back in completeApply.
type tsItem struct {
	Name      string          `json:"name"`
	Kind      string          `json:"kind"`
	Sort      string          `json:"sort"`
	Source    string          `json:"source,omitempty"`
	HasAction bool            `json:"hasAction,omitempty"`
	Data      json.RawMessage `json:"data,omitempty"`
}

// tsEdit is a change of the file: 1-based lines, columns in UTF-16 units.
type tsEdit struct {
	Line    int    `json:"line"`
	Col     int    `json:"col"`
	EndLine int    `json:"endLine"`
	EndCol  int    `json:"endCol"`
	Text    string `json:"text"`
}

type tsLoc struct {
	Line   int `json:"line"`
	Offset int `json:"offset"`
}

// tsFileChange is what the service wants changed in one file.
type tsFileChange struct {
	FileName    string `json:"fileName"`
	TextChanges []struct {
		Start   tsLoc  `json:"start"`
		End     tsLoc  `json:"end"`
		NewText string `json:"newText"`
	} `json:"textChanges"`
}

// tsEditsOf gives the changes of the file p; those of other files are left out.
func tsEditsOf(p string, changes []tsFileChange) []tsEdit {
	edits := []tsEdit{}
	for _, ch := range changes {
		if f := filepath.Clean(ch.FileName); f != p && (runtime.GOOS != "windows" || !strings.EqualFold(f, p)) {
			continue
		}
		for _, t := range ch.TextChanges {
			edits = append(edits, tsEdit{t.Start.Line, t.Start.Offset, t.End.Line, t.End.Offset, t.NewText})
		}
	}
	return edits
}

// tsReadFrame reads one message of tsserver: "Content-Length: N", an empty
// line, N bytes. Empty lines before the header are skipped.
func tsReadFrame(br *bufio.Reader) ([]byte, error) {
	n := -1
	for {
		line, err := br.ReadString('\n')
		if err != nil {
			return nil, err
		}
		line = strings.TrimRight(line, "\r\n")
		if line == "" {
			if n >= 0 {
				break
			}
			continue
		}
		if v, ok := strings.CutPrefix(line, "Content-Length:"); ok {
			if n, err = strconv.Atoi(strings.TrimSpace(v)); err != nil || n < 0 || n > maxFrame {
				return nil, errors.New("bad frame length")
			}
		}
	}
	b := make([]byte, n)
	_, err := io.ReadFull(br, b)
	return b, err
}

// tsEnd is where text ends for tsserver: line breaks are \r\n, \n, \r, U+2028
// and U+2029, offsets count UTF-16 units, both from 1.
func tsEnd(text string) (int, int) {
	line, off := 1, 0
	for i := 0; i < len(text); {
		r, size := utf8.DecodeRuneInString(text[i:])
		switch {
		case r == '\r':
			if i+1 < len(text) && text[i+1] == '\n' {
				size = 2
			}
			line, off = line+1, 0
		case r == '\n' || r == 0x2028 || r == 0x2029:
			line, off = line+1, 0
		case r >= 0x10000:
			off += 2
		default:
			off++
		}
		i += size
	}
	return line, off + 1
}

func tsHash(text string) uint64 {
	h := fnv.New64a()
	_, _ = io.WriteString(h, text)
	return h.Sum64()
}

// tsIn gives the tsserver.js of the typescript in dir, "" when there is none.
func tsIn(dir string) string {
	if p := filepath.Join(dir, "node_modules", "typescript", "lib", "tsserver.js"); isFile(p) {
		return p
	}
	return ""
}

// tsFor gives the service for file, nil when there is no typescript.
func tsFor(root, file string) *tsService {
	tsjs := packageAbove(root, file, tsIn)
	tsStopOther(root)
	tsMu.Lock()
	defer tsMu.Unlock()
	if tsjs == "" {
		return nil
	}
	sv := tsAll[tsjs]
	if sv == nil {
		sv = &tsService{tsjs: tsjs, root: root}
		tsAll[tsjs] = sv
	}
	return sv
}

// tsStopAll stops every service and waits for them to be gone (a change of
// root does this through tsFor).
func tsStopAll() {
	tsMu.Lock()
	all := tsAll
	tsAll = map[string]*tsService{}
	tsMu.Unlock()
	for _, sv := range all {
		sv.stop()
	}
}

// tsStopOther stops the services of other roots than root.
func tsStopOther(root string) {
	tsMu.Lock()
	tsRoot = root
	for k, sv := range tsAll {
		if sv.root != root {
			delete(tsAll, k)
			go sv.stop()
		}
	}
	tsMu.Unlock()
}

// tsPid is the pid of the running service of root, 0 when none (for tests).
func tsPid(root string) int {
	tsMu.Lock()
	defer tsMu.Unlock()
	for _, sv := range tsAll {
		sv.mu.Lock()
		cmd := sv.cmd
		sv.mu.Unlock()
		if sv.root == root && cmd != nil {
			return cmd.Process.Pid
		}
	}
	return 0
}

// tsClose tells the services that the page has closed file.
func tsClose(file string) {
	tsMu.Lock()
	all := make([]*tsService, 0, len(tsAll))
	for _, sv := range tsAll {
		all = append(all, sv)
	}
	tsMu.Unlock()
	for _, sv := range all {
		sv.mu.Lock()
		if _, open := sv.files[file]; open && sv.cmd != nil {
			delete(sv.files, file)
			sv.send("updateOpen", map[string]any{"closedFiles": []string{file}}, false)
		}
		sv.mu.Unlock()
	}
}

// stop kills the process and waits up to 3 s for it to be reaped.
func (sv *tsService) stop() {
	sv.mu.Lock()
	cmd, done := sv.cmd, sv.done
	sv.mu.Unlock()
	stopProc(cmd, done)
}

// tsNode finds node, for the services and for Live, and the environment to run
// it in: on the PATH of the user's shell (asked once,
// the first time may take a second), else on the server's.
func tsNode() (string, []string, error) {
	env, node := os.Environ(), ""
	if sp := shellPath(); sp != "" {
		env = append(env, "PATH="+sp)
		node = lookPathIn("node", sp)
	}
	if node == "" {
		var err error
		if node, err = exec.LookPath("node"); err != nil {
			return "", nil, err
		}
	}
	return node, env, nil
}

// start runs tsserver; sv.mu is held.
func (sv *tsService) start(node string, env []string) error {
	cmd := exec.Command(node, sv.tsjs, "--disableAutomaticTypingAcquisition", "--useInferredProjectPerProjectRoot", "--suppressDiagnosticEvents")
	cmd.Dir, cmd.Env = sv.root, env
	in, err := cmd.StdinPipe()
	if err != nil {
		return err
	}
	stdout, err := cmd.StdoutPipe()
	if err != nil {
		return err
	}
	sv.started = time.Now()
	if err := startGroup(cmd); err != nil {
		return err
	}
	sv.gen++
	sv.cmd, sv.ready, sv.seq = cmd, false, 0
	sv.out, sv.done = make(chan []byte, 256), make(chan struct{})
	sv.pending, sv.files = map[int]chan *tsResp{}, map[string]tsFile{}
	go func(out chan []byte) { // writes stay in order and never block a request
		for b := range out {
			if _, err := in.Write(b); err != nil {
				termKill(cmd, true)
				break
			}
		}
		for range out {
		}
		in.Close()
	}(sv.out)
	go sv.read(cmd, stdout, sv.done)
	sv.send("configure", map[string]any{"hostInfo": "beacon", "preferences": map[string]any{
		"includeCompletionsForModuleExports":        true,
		"includeCompletionsWithInsertText":          false,
		"includeCompletionsWithSnippetText":         false,
		"importModuleSpecifierPreference":           "relative",
		"includeCompletionsWithClassMemberSnippets": false,
	}}, false)
	return nil
}

// read takes the answers of the process until it ends, then lets it go.
func (sv *tsService) read(cmd *exec.Cmd, stdout io.Reader, done chan struct{}) {
	br := bufio.NewReaderSize(stdout, 64<<10)
	for {
		b, err := tsReadFrame(br)
		if err != nil {
			break
		}
		var r tsResp
		if json.Unmarshal(b, &r) != nil || r.Type != "response" {
			continue
		}
		sv.mu.Lock()
		if ch := sv.pending[r.Seq]; ch != nil && sv.cmd == cmd {
			delete(sv.pending, r.Seq)
			ch <- &r
		}
		sv.mu.Unlock()
	}
	termKill(cmd, true) // the output is closed: whatever is left of the group goes
	_ = cmd.Wait()
	endGroup(cmd)
	sv.mu.Lock()
	if sv.cmd == cmd {
		sv.cmd, sv.ready = nil, false
		close(sv.out)
		for _, ch := range sv.pending {
			close(ch)
		}
		sv.pending = nil
	}
	sv.mu.Unlock()
	close(done)
}

// send queues a request; with want, the answer comes on the channel (closed
// if the process ends first). sv.mu is held and the process is running.
func (sv *tsService) send(command string, args any, want bool) (int, chan *tsResp) {
	sv.seq++
	b, _ := json.Marshal(map[string]any{"seq": sv.seq, "type": "request", "command": command, "arguments": args})
	var ch chan *tsResp
	if want {
		ch = make(chan *tsResp, 1)
		sv.pending[sv.seq] = ch
	}
	select {
	case sv.out <- append(b, '\n'):
	default: // the service has not read the last 256 requests: it is stuck
		if want {
			delete(sv.pending, sv.seq)
			close(ch)
		}
	}
	return sv.seq, ch
}

// sync gives the service the page's text of file, when it differs from the
// one it has. sv.mu is held.
func (sv *tsService) sync(file, text string) {
	n, h := len(text), tsHash(text)
	f, open := sv.files[file]
	if open && f.n == n && f.h == h {
		return
	}
	if !open {
		sv.send("updateOpen", map[string]any{"openFiles": []map[string]any{{"file": file, "fileContent": text, "projectRootPath": sv.root}}}, false)
	} else { // the whole text replaced: changedFiles keeps the project, a close would drop it when it is the last open file
		sv.send("updateOpen", map[string]any{"changedFiles": []map[string]any{{"fileName": file, "textChanges": []map[string]any{{
			"start": tsLoc{1, 1}, "end": tsLoc{f.endLine, f.endO}, "newText": text}}}}}, false)
	}
	l, o := tsEnd(text)
	sv.files[file] = tsFile{n, h, l, o}
}

// ask syncs the text and sends a request to a ready service. It gives the
// state when there is no answer to wait for ("starting", "none").
func (sv *tsService) ask(file, text string, withText bool, command string, args any) (string, int, chan *tsResp) {
	sv.mu.Lock()
	defer sv.mu.Unlock()
	if sv.cmd == nil {
		if sv.noNode {
			return "none", 0, nil
		}
		if sv.launching || !sv.started.IsZero() && time.Since(sv.started) < tsRestartGap {
			return "starting", 0, nil
		}
		sv.launching, sv.started = true, time.Now()
		go sv.launch(file, text, withText, command, args)
		return "starting", 0, nil
	}
	if !sv.ready {
		return "starting", 0, nil
	}
	if withText {
		sv.sync(file, text)
	}
	seq, ch := sv.send(command, args, true)
	return "ready", seq, ch
}

// launch starts the process away from the request (finding node may take the
// user's shell a second) and sends it the first request, which loads the
// project; the service is ready when that is answered.
func (sv *tsService) launch(file, text string, withText bool, command string, args any) {
	node, env, err := tsNode()
	sv.mu.Lock()
	defer sv.mu.Unlock()
	sv.launching = false
	sv.noNode = err != nil
	if err == nil {
		err = sv.start(node, env)
	}
	if err != nil {
		if !sv.logged {
			log.Printf("tsserver: %v", err)
			sv.logged = true
		}
		return
	}
	if withText {
		sv.sync(file, text)
	}
	_, ch := sv.send(command, args, true)
	gen := sv.gen
	go func() {
		if r := <-ch; r != nil {
			sv.mu.Lock()
			if sv.gen == gen && sv.cmd != nil {
				sv.ready = true
			}
			sv.mu.Unlock()
		}
	}()
}

// query asks and waits for the answer until end; without an answer it gives
// nil and the state.
func (sv *tsService) query(file, text string, withText bool, command string, args any, end time.Time) (*tsResp, string) {
	state, seq, ch := sv.ask(file, text, withText, command, args)
	if ch == nil {
		return nil, state
	}
	return sv.waitFor(seq, ch, time.Until(end))
}

// waitFor waits d for the answer of seq.
func (sv *tsService) waitFor(seq int, ch chan *tsResp, d time.Duration) (*tsResp, string) {
	t := time.NewTimer(d)
	defer t.Stop()
	select {
	case r := <-ch:
		if r == nil {
			return nil, "starting" // the process ended: the next request starts it
		}
		if !r.Success && r.Message == "No content available." { // not a failure: there is nothing at this place
			r.Body = json.RawMessage("null")
			return r, "ready"
		}
		if !r.Success {
			return nil, "ready"
		}
		return r, "ready"
	case <-t.C:
		sv.mu.Lock()
		delete(sv.pending, seq)
		sv.mu.Unlock()
		return nil, "busy"
	}
}

// memberKinds are kept with an empty prefix where the service did not say it
// completes members: no global names without a typed letter. The last three are
// what stands in the path of an import: a file, a folder, a package.
var memberKinds = map[string]bool{"property": true, "method": true, "getter": true, "setter": true, "member": true,
	"script": true, "directory": true, "external module name": true}

// pathKinds are found by the start of the name only.
var pathKinds = map[string]bool{"script": true, "directory": true, "external module name": true}

// nameRank says where the typed letters (pre, in lower case) stand in a name,
// case ignored: 0 — at its start, 1 — at the start of a word inside it, 2 —
// anywhere else, -1 — nowhere. cmpRank in complete.js is the same rule.
func nameRank(name, pre string) int {
	low := strings.ToLower(name)
	if !strings.Contains(low, pre) {
		return -1
	}
	if strings.HasPrefix(low, pre) {
		return 0
	}
	rs, lr, p := []rune(name), []rune(low), []rune(pre)
	for i := 1; i+len(p) <= len(lr); i++ {
		if slices.Equal(lr[i:i+len(p)], p) && wordStart(rs, i) {
			return 1
		}
	}
	return 2
}

// wordStart: a word begins at rs[i], i > 0: MAX_Size, someType, HTMLElement.
func wordStart(rs []rune, i int) bool {
	c, prev := rs[i], rs[i-1]
	if !unicode.IsLetter(c) || !unicode.IsLetter(prev) {
		return unicode.IsLetter(c)
	}
	return unicode.IsUpper(c) && (unicode.IsLower(prev) || unicode.IsUpper(prev) && i+1 < len(rs) && unicode.IsLower(rs[i+1]))
}

// complete: {path, text, line, col, prefix} → {state, items}; at most 50
// items, those with prefix in the name (case ignored), by nameRank first; the
// parts of an import's path only by their start.
func (s *server) complete(r *request, root string) map[string]any {
	p, err := resolveIn(root, r.Path)
	if err != nil {
		return fail(err.Error())
	}
	if isGo(p) {
		return goComplete(root, p, r)
	}
	res := map[string]any{"ok": true, "state": "none", "items": []tsItem{}}
	sv := tsFor(root, p)
	if sv == nil || r.Line < 1 || r.Col < 1 {
		return res
	}
	resp, state := sv.query(p, r.Text, true, "completionInfo", map[string]any{"file": p, "line": r.Line, "offset": r.Col,
		"includeExternalModuleExports": true, "includeInsertTextCompletions": false}, time.Now().Add(tsWait))
	if resp == nil && state == "ready" {
		state = "busy" // the request failed: no answer, the page asks again
	}
	res["state"] = state
	if resp == nil {
		return res
	}
	var body struct {
		IsMember bool `json:"isMemberCompletion"`
		Entries  []struct {
			Name      string          `json:"name"`
			Kind      string          `json:"kind"`
			SortText  string          `json:"sortText"`
			Source    string          `json:"source"`
			HasAction bool            `json:"hasAction"`
			Data      json.RawMessage `json:"data"`
		} `json:"entries"`
	}
	if json.Unmarshal(resp.Body, &body) != nil {
		return res
	}
	list := make([]tsItem, 0, len(body.Entries))
	for _, e := range body.Entries {
		list = append(list, tsItem{e.Name, e.Kind, e.SortText, e.Source, e.HasAction, e.Data})
	}
	res["items"] = rankItems(list, r.Prefix, body.IsMember)
	return res
}

// rankItems picks what the page gets, for TypeScript and Go alike: at most 50
// names with prefix in them, by nameRank first. member: the place is after a
// dot, where an empty prefix lets every kind through.
func rankItems(list []tsItem, prefix string, member bool) []tsItem {
	pre := strings.ToLower(prefix)
	type ranked struct {
		tsItem
		rank int
	}
	found := []ranked{}
	for _, e := range list {
		if pre == "" && !member && !memberKinds[e.Kind] {
			continue
		}
		rank := nameRank(e.Name, pre)
		if rank < 0 || rank > 0 && pathKinds[e.Kind] {
			continue
		}
		found = append(found, ranked{e, rank})
	}
	sort.SliceStable(found, func(i, j int) bool {
		a, b := &found[i], &found[j]
		if a.rank != b.rank {
			return a.rank < b.rank
		}
		if a.Sort != b.Sort {
			return a.Sort < b.Sort
		}
		return a.Name < b.Name
	})
	items := []tsItem{}
	for _, f := range found[:min(len(found), 50)] {
		items = append(items, f.tsItem)
	}
	return items
}

// completeApply: {path, line, col, name, source, data[, text]} → {edits}: the
// changes of this file that go with the completion (its import line).
func (s *server) completeApply(r *request, root string) map[string]any {
	p, err := resolveIn(root, r.Path)
	if err != nil {
		return fail(err.Error())
	}
	if isGo(p) {
		return goCompleteApply(r)
	}
	res := map[string]any{"ok": true, "state": "none", "edits": []tsEdit{}}
	sv := tsFor(root, p)
	if sv == nil || r.Name == "" {
		return res
	}
	id := map[string]any{"name": r.Name}
	if r.Source != "" {
		id["source"] = r.Source
	}
	if len(r.Data) > 0 && !bytes.Equal(r.Data, []byte("null")) {
		id["data"] = r.Data
	}
	resp, state := sv.query(p, r.Text, r.Text != "", "completionEntryDetails", map[string]any{"file": p, "line": r.Line, "offset": r.Col,
		"entryNames": []any{id}}, time.Now().Add(tsWait))
	res["state"] = state
	if resp == nil {
		return res
	}
	var body []struct {
		CodeActions []struct {
			Changes []tsFileChange `json:"changes"`
		} `json:"codeActions"`
	}
	if json.Unmarshal(resp.Body, &body) != nil {
		return res
	}
	edits := []tsEdit{}
	for _, d := range body {
		for _, a := range d.CodeActions {
			edits = append(edits, tsEditsOf(p, a.Changes)...)
		}
	}
	res["edits"] = edits
	return res
}
