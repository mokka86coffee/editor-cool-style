// Messages about a saved file (F15): the errors of the project's TypeScript
// service (tsserver.go) or of gopls (gopls.go) and the messages of the project's ESLint, through a
// host process of Beacon's own (live/eslint-host.js). The op diag.
package main

import (
	"bufio"
	"encoding/json"
	"io"
	"log"
	"os"
	"os/exec"
	"path/filepath"
	"strconv"
	"strings"
	"sync"
	"sync/atomic"
	"time"
)

// diagItem is one message for the page: lines and columns from 1, columns in
// UTF-16 units, the end column after the last character.
type diagItem struct {
	Line    int    `json:"line"`
	Col     int    `json:"col"`
	EndLine int    `json:"endLine"`
	EndCol  int    `json:"endCol"`
	Sev     string `json:"sev"` // "error" | "warn"
	Msg     string `json:"msg"`
	Code    string `json:"code"` // the number of a TypeScript error, the name of an ESLint rule
}

var diagWait = 4 * time.Second // a ready service answers in this time, or the page gets "busy"

// diag: {path, src: "ts"|"lint"|"imports", mtime} → {state, items, mtime}
// ("imports": tsImports, {state, ask, askCut, mtime}). The page asks
// only after a save, and names the file by the mtime the save gave: the text is
// read from the disk, and mtime in the answer says so. When the file has changed
// since, the state is "stale", with no mtime, and the page asks again with text
// (the file as it was saved) in place of mtime.
func (s *server) diag(r *request, root string) map[string]any {
	p, err := resolveIn(root, r.Path)
	if err != nil {
		return fail(err.Error())
	}
	ask := map[string]func(root, p, text string) map[string]any{"ts": tsDiag, "lint": lintDiag, "imports": tsImports}[r.Src]
	if ask == nil {
		return fail("unknown src")
	}
	if isGo(p) { // gopls (gopls.go); there is no ESLint for Go, and no places to choose an import from
		if r.Src == "ts" {
			ask = goDiag
			defer s.goIdleCheck() // asked about a file closed since: the service it has started is not left
		} else {
			ask = func(root, p, text string) map[string]any {
				return map[string]any{"ok": true, "state": "none", "items": []diagItem{}}
			}
		}
	}
	if r.Mtime == 0 {
		return ask(root, p, r.Text)
	}
	text, ok := savedText(p, r.Mtime)
	if !ok {
		return map[string]any{"ok": true, "state": "stale", "items": []diagItem{}}
	}
	res := ask(root, p, text)
	res["mtime"] = r.Mtime
	return res
}

// savedText reads the file p with LF line ends, as the page has it; false when
// its mtime is not the given one, before or after the reading.
func savedText(p string, mtime int64) (string, bool) {
	same := func() bool {
		st, err := os.Stat(p)
		return err == nil && st.Mode().IsRegular() && mtimeMs(st) == mtime
	}
	if !same() {
		return "", false
	}
	b, err := os.ReadFile(p)
	if err != nil || !same() {
		return "", false
	}
	return strings.ReplaceAll(string(b), "\r\n", "\n"), true
}

// tsDiag gives the messages of the TypeScript service, as soon as it has them.
// more: some names are missing, and the places to import them from are to be
// asked for with src "imports" (tsImports), which can take seconds.
func tsDiag(root, p, text string) map[string]any {
	res := map[string]any{"ok": true, "state": "none", "items": []diagItem{}}
	sv := tsFor(root, p)
	if sv == nil {
		return res
	}
	items := []diagItem{}
	end := time.Now().Add(diagWait)
	var sem *tsResp // the last answer, the semantic one
	for _, command := range []string{"syntacticDiagnosticsSync", "semanticDiagnosticsSync"} {
		resp, state := sv.query(p, text, true, command, map[string]any{"file": p}, end)
		res["state"], sem = state, resp
		if resp == nil {
			if state == "ready" { // the service refused: nothing to say about this file
				continue
			}
			return res
		}
		var body []struct {
			Start    tsLoc  `json:"start"`
			End      tsLoc  `json:"end"`
			Text     string `json:"text"`
			Code     int    `json:"code"`
			Category string `json:"category"`
		}
		if json.Unmarshal(resp.Body, &body) != nil {
			continue
		}
		for _, d := range body {
			sev := "error"
			switch d.Category {
			case "error":
			case "warning":
				sev = "warn"
			default: // suggestions and messages are not shown
				continue
			}
			items = append(items, diagItem{d.Start.Line, d.Start.Offset, d.End.Line, d.End.Offset, sev, d.Text, "TS" + strconv.Itoa(d.Code)})
		}
	}
	res["items"] = items
	if sem == nil { // refused: what the save gave the page is all there is
		res["askCut"] = true
		return res
	}
	if names, _ := missingNames(sv, p, text, sem, end); len(names) > 0 {
		sv.keepSem(p, text, sem)
		res["more"] = true
	}
	return res
}

// tsImports gives, in ask, the places to import the missing names of text from
// (as fix does). The check of the file is the one tsDiag has just had.
func tsImports(root, p, text string) map[string]any {
	res := map[string]any{"ok": true, "state": "none"}
	sv := tsFor(root, p)
	if sv == nil {
		return res
	}
	res["state"] = "ready"
	end := time.Now().Add(fixMissingWait)
	_, state, asks := fixMissing(sv, p, text, sv.keptSem(p, text), end, end.Add(askSearchWait), false)
	if asks = askPlaces(text, asks); len(asks) > 0 {
		res["ask"] = asks
	}
	if state != "same" { // not all of them: the page keeps what the save gave it
		res["askCut"] = true
	}
	return res
}

// tsSem is the last semantic check with missing names: of which file and text.
type tsSem struct {
	file, text string
	resp       *tsResp
}

func (sv *tsService) keepSem(file, text string, resp *tsResp) {
	sv.mu.Lock()
	sv.sem = tsSem{file, text, resp}
	sv.mu.Unlock()
}

// keptSem gives the kept check of this very text, nil when it is of another.
func (sv *tsService) keptSem(file, text string) *tsResp {
	sv.mu.Lock()
	defer sv.mu.Unlock()
	if sv.sem.file != file || sv.sem.text != text {
		return nil
	}
	return sv.sem.resp
}

// One ESLint host per project, for the current root only, started when the
// project is opened (services.go) or by the first request; it answers
// "starting" until it has made its ESLint. It lives as long as its root is
// the project, with no stop for being idle: it is stopped on a change of root
// and with the server (a group of startGroup, so termKillAll gets it), and
// started again by the next request after a crash, not sooner than
// lintRestartGap after the last start.
var (
	lintMu         sync.Mutex
	lintAll        = map[string]*lintHost{} // by root
	lintRestartGap = 5 * time.Second
	lintServer     atomic.Pointer[server] // whose live folder has eslint-host.js (set by hello and chroot)
)

type lintHost struct {
	root string

	mu        sync.Mutex
	cmd       *exec.Cmd
	out       chan []byte
	done      chan struct{}
	gen       int
	ready     bool
	seq       int
	pending   map[int]chan *lintResp
	started   time.Time
	launching bool
	logged    bool
	noNode    bool
}

type lintResp struct {
	ID     int     `json:"id"`
	Ok     bool    `json:"ok"`
	Err    string  `json:"err"`
	Output *string `json:"output"` // a fix request: the text after ESLint's fixes, when they changed it
	Items  []struct {
		Line    int    `json:"line"`
		Col     int    `json:"col"`
		EndLine int    `json:"endLine"`
		EndCol  int    `json:"endCol"`
		Sev     int    `json:"sev"`
		Msg     string `json:"msg"`
		Rule    string `json:"rule"`
	} `json:"items"`
}

// lintIn gives the node_modules/eslint of dir, "" when there is none.
func lintIn(dir string) string {
	if p := filepath.Join(dir, "node_modules", "eslint"); isFile(filepath.Join(p, "package.json")) {
		return p
	}
	return ""
}

// lintFor gives the host of root, made when missing; the hosts of other
// roots stop.
func lintFor(root string) *lintHost {
	lintStopOther(root)
	lintMu.Lock()
	defer lintMu.Unlock()
	h := lintAll[root]
	if h == nil {
		h = &lintHost{root: root}
		lintAll[root] = h
	}
	return h
}

// lintStopOther stops the hosts of other roots than root.
func lintStopOther(root string) {
	lintMu.Lock()
	for k, h := range lintAll {
		if k != root {
			delete(lintAll, k)
			go h.stop()
		}
	}
	lintMu.Unlock()
}

// lintStopAll stops every host and waits for them to be gone.
func lintStopAll() {
	lintMu.Lock()
	all := lintAll
	lintAll = map[string]*lintHost{}
	lintMu.Unlock()
	for _, h := range all {
		h.stop()
	}
}

// lintPid is the pid of the running host of root, 0 when none (for tests).
func lintPid(root string) (int, bool) {
	lintMu.Lock()
	h := lintAll[root]
	lintMu.Unlock()
	if h == nil {
		return 0, false
	}
	h.mu.Lock()
	defer h.mu.Unlock()
	if h.cmd == nil {
		return 0, false
	}
	return h.cmd.Process.Pid, h.ready
}

func (h *lintHost) stop() {
	h.mu.Lock()
	cmd, done := h.cmd, h.done
	h.mu.Unlock()
	stopProc(cmd, done)
}

// lintWarm (services.go): the host of root starts and makes its ESLint.
func lintWarm(root, _ string) {
	lintFor(root).ask(nil)
}

// ask sends a request to a ready host (nil: only start it). It gives the
// state when there is no answer to wait for ("starting", "none").
func (h *lintHost) ask(req map[string]any) (string, int, chan *lintResp) {
	h.mu.Lock()
	defer h.mu.Unlock()
	if h.cmd == nil {
		if h.noNode {
			return "none", 0, nil
		}
		if h.launching || !h.started.IsZero() && time.Since(h.started) < lintRestartGap {
			return "starting", 0, nil
		}
		h.launching, h.started = true, time.Now()
		go h.launch()
		return "starting", 0, nil
	}
	if !h.ready || req == nil {
		return "starting", 0, nil
	}
	seq, ch := h.send(req)
	return "ready", seq, ch
}

// send queues a request; the answer comes on the channel (closed if the
// process ends first). h.mu is held and the process is running.
func (h *lintHost) send(req map[string]any) (int, chan *lintResp) {
	h.seq++
	req["id"] = h.seq
	b, _ := json.Marshal(req)
	ch := make(chan *lintResp, 1)
	h.pending[h.seq] = ch
	select {
	case h.out <- append(b, '\n'):
	default:
		delete(h.pending, h.seq)
		close(ch)
	}
	return h.seq, ch
}

// launch starts the process away from the request and has it make its
// ESLint (the "warm" request); the host is ready when that is answered.
func (h *lintHost) launch() {
	node, env, err := tsNode()
	dir := ""
	if err == nil {
		s := lintServer.Load()
		if s == nil {
			s = &server{}
		}
		dir, err = s.liveDir()
	}
	h.mu.Lock()
	defer h.mu.Unlock()
	h.launching = false
	if err != nil {
		h.noNode = dir == ""
		if !h.logged {
			log.Printf("eslint host: %v", err)
			h.logged = true
		}
		return
	}
	cmd := exec.Command(node, filepath.Join(dir, "eslint-host.js"))
	cmd.Dir, cmd.Env = h.root, env
	in, err1 := cmd.StdinPipe()
	stdout, err2 := cmd.StdoutPipe()
	if err1 != nil || err2 != nil {
		return
	}
	h.started = time.Now()
	if err := startGroup(cmd); err != nil {
		if !h.logged {
			log.Printf("eslint host: %v", err)
			h.logged = true
		}
		return
	}
	h.gen++
	h.cmd, h.ready, h.seq = cmd, false, 0
	h.out, h.done = make(chan []byte, 256), make(chan struct{})
	h.pending = map[int]chan *lintResp{}
	go func(out chan []byte) {
		for b := range out {
			if _, err := in.Write(b); err != nil {
				termKill(cmd, true)
				break
			}
		}
		for range out {
		}
		in.Close()
	}(h.out)
	go h.read(cmd, stdout, h.done)
	_, ch := h.send(map[string]any{"warm": true, "file": filepath.Join(h.root, "index.js")})
	gen := h.gen
	go func() {
		if r := <-ch; r != nil {
			h.mu.Lock()
			if h.gen == gen && h.cmd != nil {
				h.ready = true
			}
			h.mu.Unlock()
		}
	}()
}

// read takes the answers of the process until it ends, then lets it go.
func (h *lintHost) read(cmd *exec.Cmd, stdout io.Reader, done chan struct{}) {
	sc := bufio.NewScanner(stdout)
	sc.Buffer(make([]byte, 64<<10), maxFrame)
	for sc.Scan() {
		var r lintResp
		if json.Unmarshal(sc.Bytes(), &r) != nil {
			continue
		}
		h.mu.Lock()
		if ch := h.pending[r.ID]; ch != nil && h.cmd == cmd {
			delete(h.pending, r.ID)
			ch <- &r
		}
		h.mu.Unlock()
	}
	termKill(cmd, true)
	_ = cmd.Wait()
	endGroup(cmd)
	h.mu.Lock()
	if h.cmd == cmd {
		h.cmd, h.ready = nil, false
		close(h.out)
		for _, ch := range h.pending {
			close(ch)
		}
		h.pending = nil
	}
	h.mu.Unlock()
	close(done)
}

func lintDiag(root, p, text string) map[string]any {
	res := map[string]any{"ok": true, "state": "none", "items": []diagItem{}}
	if packageAbove(root, p, lintIn) == "" {
		return res
	}
	h := lintFor(root)
	state, seq, ch := h.ask(map[string]any{"file": p, "text": text})
	res["state"] = state
	if ch == nil {
		return res
	}
	t := time.NewTimer(diagWait)
	defer t.Stop()
	select {
	case r := <-ch:
		if r == nil {
			res["state"] = "starting" // the process ended: the next request starts it
			return res
		}
		items := []diagItem{}
		for _, m := range r.Items {
			sev := "warn"
			if m.Sev >= 2 {
				sev = "error"
			}
			if m.EndLine == 0 {
				m.EndLine, m.EndCol = m.Line, m.Col
			}
			items = append(items, diagItem{m.Line, m.Col, m.EndLine, m.EndCol, sev, m.Msg, m.Rule})
		}
		res["items"] = items
		if !r.Ok && r.Err != "" {
			res["err"] = r.Err
		}
	case <-t.C:
		h.mu.Lock()
		delete(h.pending, seq)
		h.mu.Unlock()
		res["state"] = "busy"
	}
	return res
}
