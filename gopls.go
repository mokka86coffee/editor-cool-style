// What gopls, the language server of Go, says about a .go file: the process, its
// protocol (LSP over stdin and stdout), the errors for the op diag, the names for
// the op complete and the imports for the op fix.
package main

import (
	"bufio"
	"context"
	"encoding/json"
	"errors"
	"io"
	"io/fs"
	"log"
	"net/url"
	"os"
	"os/exec"
	"path/filepath"
	"runtime"
	"strconv"
	"strings"
	"sync"
	"sync/atomic"
	"time"
	"unicode"
	"unicode/utf16"
)

// One gopls, for the current root only. It is started by the first .go file
// opened or asked about, never by the opening of a project; it is stopped on a
// change of root, with the server (startGroup, termKillAll) and goIdle after
// the last .go file has been closed (goIdleCheck). After a crash the next
// request starts it again, not sooner than tsRestartGap after the last start.
// Nothing runs while it waits: no polling, and the one timer is the stop.
var (
	goMu    sync.Mutex
	goSv    *goService  // nil: none
	goRoot  string      // the project's root, as goStopOther last heard it
	goNone  bool        // no gopls or no go on this machine: "none" until the server is started again
	goTimer *time.Timer // the stop to come; nil: some .go file is open, or there is no service

	goIdle     = goIdleTime()
	goInitWait = 30 * time.Second // a gopls that has not answered initialize by then is given up
	goLogged   atomic.Bool        // a failed start has been told about in the log: once is enough
)

func goIdleTime() time.Duration {
	if d, err := time.ParseDuration(os.Getenv("BEACON_GOPLS_IDLE")); err == nil && d > 0 {
		return d
	}
	return 60 * time.Second
}

type goService struct {
	root string

	diskMu sync.Mutex
	disk   map[string]goStamp // the .go and go.* files as gopls last heard of them

	mu        sync.Mutex
	cmd       *exec.Cmd // nil: not running
	out       chan []byte
	done      chan struct{} // closed when the process has been reaped
	inited    bool          // it has answered initialize: files may be sent
	ready     bool          // it has said something about an open file: the project is loaded
	launching bool
	stopped   bool // for good: another service takes its place
	started   time.Time
	first     goText // what it opens first, once it has answered initialize; empty: closed meanwhile
	seq       int    // ids of requests
	ver       int    // versions of texts, one count for all files: a file closed and opened again never gets an old one
	pending   map[int]chan *lspMsg
	files     map[string]goFile // the open files, by goKey
	news      chan struct{}     // closed and made anew when messages have come
}

type goFile struct {
	path string
	n    int
	h    uint64
	ver  int
	got  int // the version the messages are about, 0: none yet
	msgs []lspDiag
	// typed: the text came with a request for names, it may be not saved yet
	typed bool
}

type goText struct {
	path, text string
	typed      bool
}

type goStamp struct{ mtime, size int64 }

type lspMsg struct {
	ID     json.RawMessage `json:"id"`
	Method string          `json:"method"`
	Params json.RawMessage `json:"params"`
	Result json.RawMessage `json:"result"`
	Error  *struct {
		Message string `json:"message"`
	} `json:"error"`
}

// lspPos counts from 0, in UTF-16 units; the page counts them from 1.
type lspPos struct {
	Line int `json:"line"`
	Char int `json:"character"`
}

type lspRange struct {
	Start lspPos `json:"start"`
	End   lspPos `json:"end"`
}

type lspEdit struct {
	Range lspRange `json:"range"`
	Text  string   `json:"newText"`
}

type lspDiag struct {
	Range    lspRange        `json:"range"`
	Severity int             `json:"severity"`
	Code     json.RawMessage `json:"code"`
	Message  string          `json:"message"`
}

func isGo(p string) bool { return strings.EqualFold(filepath.Ext(p), ".go") }

// ---------- paths ----------

// lspURI: /a b/c.go → file:///a%20b/c.go, C:\a\c.go → file:///C:/a/c.go.
func lspURI(p string, win bool) string {
	if win {
		p = "/" + strings.ReplaceAll(p, `\`, "/")
	}
	return (&url.URL{Scheme: "file", Path: p}).String()
}

// lspPath is the way back; "" when it is not a file of this machine.
func lspPath(uri string, win bool) string {
	u, err := url.Parse(uri)
	if err != nil || u.Scheme != "file" || u.Host != "" {
		return ""
	}
	if win {
		return strings.ReplaceAll(strings.TrimPrefix(u.Path, "/"), "/", `\`)
	}
	return u.Path
}

func goURI(p string) string { return lspURI(p, runtime.GOOS == "windows") }

// goKey is the path to compare by.
func goKey(p string) string {
	if runtime.GOOS == "windows" {
		return strings.ToLower(p)
	}
	return p
}

// ---------- the programs ----------

// goEnv is the environment of gopls and of every go it runs. None of them may
// go to the network, whatever the user's settings are (go env -w included, the
// environment wins over it):
//   - GOPROXY=off: no module is downloaded, no newer toolchain either;
//   - GONOPROXY=none: else the modules of GOPRIVATE are asked for past the
//     proxy, at their own repository;
//   - GOSUMDB=off: with GOPROXY=off alone go asks sum.golang.org directly
//     about a module it has in the cache and go.sum does not name;
//   - GO_TELEMETRY_CHILD=2: no child that uploads the counters of go and gopls
//     (with "go telemetry on");
//   - GOPACKAGESDRIVER=off: packages are listed by go, not by a program of the project.
func goEnv(path string) []string {
	env := os.Environ()
	if path != "" {
		env = append(env, "PATH="+path)
	}
	return append(env, "GOPROXY=off", "GONOPROXY=none", "GOSUMDB=off", "GO_TELEMETRY_CHILD=2", "GOPACKAGESDRIVER=off")
}

// goplsFind looks for gopls and go: BEACON_GOPLS (a path, for the tests too),
// the PATH of the user's shell, the server's, then where "go install" puts it.
func goplsFind() (prog string, env []string, err error) {
	path := os.Getenv("PATH")
	if sp := shellPath(); sp != "" {
		path = sp + string(filepath.ListSeparator) + path
	}
	look := func(name string) string {
		if runtime.GOOS != "windows" {
			return lookPathIn(name, path)
		}
		p, _ := exec.LookPath(name)
		return p
	}
	if look("go") == "" {
		return "", nil, errors.New("go is not found")
	}
	env = goEnv(path)
	if p := os.Getenv("BEACON_GOPLS"); p != "" {
		if !isFile(p) {
			return "", nil, errors.New("BEACON_GOPLS: no such file")
		}
		return p, env, nil
	}
	if p := look("gopls"); p != "" {
		return p, env, nil
	}
	dirs := []string{os.Getenv("GOBIN")}
	for _, d := range filepath.SplitList(os.Getenv("GOPATH")) {
		dirs = append(dirs, filepath.Join(d, "bin"))
	}
	if home, e := os.UserHomeDir(); e == nil {
		dirs = append(dirs, filepath.Join(home, "go", "bin"))
	}
	name := "gopls"
	if runtime.GOOS == "windows" {
		name += ".exe"
	}
	for _, d := range dirs {
		if p := filepath.Join(d, name); d != "" && isFile(p) {
			return p, env, nil
		}
	}
	return "", nil, errors.New("gopls is not found")
}

var (
	goNamesOnce sync.Once
	goNames     map[string]bool
)

// goAnalyses turns the analyzers off: their advice is not an error and is not
// shown, and they cost memory. The names are of this gopls; nil when it did not
// tell them. assign stays on: gopls 0.24.0 fails with none at all.
func goAnalyses(prog string, env []string) map[string]bool {
	goNamesOnce.Do(func() {
		ctx, cancel := context.WithTimeout(context.Background(), 3*time.Second)
		defer cancel()
		cmd := exec.CommandContext(ctx, prog, "api-json")
		cmd.Env = env
		b, err := groupOutput(cmd, false)
		var api struct{ Analyzers []struct{ Name string } }
		if err != nil || json.Unmarshal(b, &api) != nil || len(api.Analyzers) == 0 {
			return
		}
		goNames = map[string]bool{}
		for _, a := range api.Analyzers {
			goNames[a.Name] = a.Name == "assign"
		}
	})
	return goNames
}

// ---------- which service lives ----------

// goFor gives the service of root, nil when there is none to have.
func goFor(root string) *goService {
	if os.Getenv("BEACON_GOPLS") == "off" {
		return nil
	}
	goMu.Lock()
	defer goMu.Unlock()
	if goNone || root == "" || root != goRoot { // a late request of the folder left starts nothing
		return nil
	}
	if goSv == nil {
		goSv = &goService{root: root, news: make(chan struct{})}
	}
	return goSv
}

// goStopOther: root is the project now; the service of another one stops.
func goStopOther(root string) {
	goMu.Lock()
	defer goMu.Unlock()
	goRoot = root
	if goSv != nil && goSv.root != root {
		goDrop()
	}
}

// goDrop stops the service away from the caller; goMu is held.
func goDrop() {
	if goTimer != nil {
		goTimer.Stop()
		goTimer = nil
	}
	if goSv != nil {
		go goSv.stop()
		goSv = nil
	}
}

// goIdleCheck is called when a .go file may have been closed or opened: with
// none open in any tab the service stops goIdle later.
func (s *server) goIdleCheck() {
	goMu.Lock()
	sv := goSv
	goMu.Unlock()
	if sv == nil {
		return
	}
	open := s.goOpen(sv.root)
	goMu.Lock()
	defer goMu.Unlock()
	switch {
	case goSv != sv:
	case open:
		if goTimer != nil {
			goTimer.Stop()
			goTimer = nil
		}
	case goTimer == nil:
		var t *time.Timer
		t = time.AfterFunc(goIdle, func() {
			open := s.goOpen(sv.root)
			goMu.Lock()
			defer goMu.Unlock()
			if goTimer != t { // called off
				return
			}
			goTimer = nil
			if goSv == sv && !open {
				goDrop()
			}
		})
		goTimer = t
	}
}

// goOpen: a tab has a .go file of root open.
func (s *server) goOpen(root string) bool {
	for _, c := range s.sessionConns() {
		c.mu.Lock()
		for rel, f := range c.watch {
			if f.root == root && isGo(rel) {
				c.mu.Unlock()
				return true
			}
		}
		c.mu.Unlock()
	}
	return false
}

// goWarm: the page has just read file: the service starts, or hears the text.
func (s *server) goWarm(root, rel, text string) {
	p, err := resolveIn(root, rel)
	if err != nil {
		return
	}
	if sv := goFor(root); sv != nil {
		sv.mu.Lock()
		if sv.up(p, text, false) == "ready" {
			sv.sync(p, text, false, false)
		}
		sv.mu.Unlock()
		s.goIdleCheck()
	}
}

// goClose tells the service that the page has closed file.
func goClose(file string) {
	goMu.Lock()
	sv := goSv
	goMu.Unlock()
	if sv != nil {
		sv.mu.Lock()
		sv.drop(file)
		sv.mu.Unlock()
	}
}

// goLeave: the socket c has closed, with no close for its files. Those no other
// tab has open are closed in gopls: a text typed and not saved is nowhere now.
func (s *server) goLeave(c *conn) {
	files := map[string]string{} // rel → root
	c.mu.Lock()
	for rel, f := range c.watch {
		if isGo(rel) {
			files[rel] = f.root
		}
	}
	c.mu.Unlock()
	for _, o := range s.sessionConns() {
		o.mu.Lock()
		for rel, root := range files {
			if f, open := o.watch[rel]; open && f.root == root {
				delete(files, rel)
			}
		}
		o.mu.Unlock()
	}
	for rel, root := range files {
		if p, err := resolveIn(root, rel); err == nil {
			goClose(p)
		}
	}
	s.goIdleCheck()
}

// goPid is the pid of the running service, 0 when none (for tests).
func goPid() int {
	goMu.Lock()
	sv := goSv
	goMu.Unlock()
	if sv == nil {
		return 0
	}
	sv.mu.Lock()
	defer sv.mu.Unlock()
	if sv.cmd == nil {
		return 0
	}
	return sv.cmd.Process.Pid
}

// ---------- the process ----------

func (sv *goService) stop() {
	sv.mu.Lock()
	sv.stopped = true
	cmd, done := sv.cmd, sv.done
	sv.mu.Unlock()
	stopProc(cmd, done)
}

// up says how the service is, and starts it when it is not running: "ready",
// "starting" or "none". One that is still loading hears the text at once: the
// file it was started with may be closed by now, and it is ready only when it
// has said something about an open one. sv.mu is held.
func (sv *goService) up(file, text string, typed bool) string {
	switch {
	case sv.stopped:
		return "none"
	case sv.ready:
		return "ready"
	case sv.inited:
		sv.sync(file, text, false, typed)
		return "starting"
	case sv.cmd != nil || sv.launching:
		if sv.first.path == "" { // the file it was started with has been closed
			sv.first = goText{file, text, typed}
		}
		return "starting"
	case !sv.started.IsZero() && time.Since(sv.started) < tsRestartGap:
		return "starting"
	}
	sv.launching, sv.started, sv.first = true, time.Now(), goText{file, text, typed}
	go sv.launch()
	return "starting"
}

// goGiveUp: there is no gopls to have until the server is started again.
func goGiveUp(sv *goService, err error) {
	goMu.Lock()
	defer goMu.Unlock()
	goNone = true
	if goSv == sv {
		goDrop()
	}
	goFailed(err.Error() + "; .go files are not checked")
}

// goFailed writes one line to the log of the server, the first time only.
func goFailed(what string) {
	if goLogged.CompareAndSwap(false, true) {
		log.Print("gopls: " + what)
	}
}

// launch finds gopls and starts it away from the request: the user's shell may
// take a second to say its PATH. The service is ready with the first messages
// about the file, which is when the project has been loaded.
func (sv *goService) launch() {
	prog, env, err := goplsFind()
	if err != nil {
		goGiveUp(sv, err)
		return
	}
	names := goAnalyses(prog, env)
	disk, _ := goDisk(sv.root) // before the start: a change made while it loads is told again, never missed
	sv.diskMu.Lock()
	sv.disk = disk
	sv.diskMu.Unlock()

	sv.mu.Lock()
	sv.launching = false
	if sv.stopped {
		sv.mu.Unlock()
		return
	}
	if err := sv.start(prog, env); err != nil {
		goFailed("not started: " + err.Error())
		sv.mu.Unlock()
		return
	}
	cmd := sv.cmd
	opts := map[string]any{"staticcheck": false, "vulncheck": "Off"}
	if names != nil {
		opts["analyses"] = names
	}
	uri := goURI(sv.root)
	ch := sv.ask("initialize", map[string]any{
		"processId": os.Getpid(), "rootUri": uri,
		"workspaceFolders":      []map[string]any{{"uri": uri, "name": filepath.Base(sv.root)}},
		"initializationOptions": opts,
		"capabilities": map[string]any{
			"textDocument": map[string]any{
				"publishDiagnostics": map[string]any{"versionSupport": true},
				"completion":         map[string]any{"completionItem": map[string]any{"snippetSupport": false}},
			},
			"workspace": map[string]any{"configuration": false},
		},
	})
	sv.mu.Unlock()
	limit := time.NewTimer(goInitWait)
	defer limit.Stop()
	select {
	case r := <-ch:
		if r != nil && r.Error == nil {
			break
		}
		sv.mu.Lock()
		stopped := sv.stopped
		sv.mu.Unlock()
		switch {
		case stopped: // by us, before it could answer
		case r == nil:
			goFailed("ended at the start")
		default:
			goFailed("initialize: " + r.Error.Message)
		}
		termKill(cmd, true)
		return
	case <-limit.C:
		goGiveUp(sv, errors.New("no answer at the start"))
		return
	}
	sv.mu.Lock()
	if sv.cmd == cmd {
		sv.tell("initialized", map[string]any{})
		sv.inited = true
		if f := sv.first; f.path != "" {
			sv.sync(f.path, f.text, false, f.typed)
		}
		sv.first = goText{}
	}
	sv.mu.Unlock()
}

// start runs gopls; sv.mu is held.
func (sv *goService) start(prog string, env []string) error {
	cmd := exec.Command(prog)
	cmd.Dir, cmd.Env = sv.root, env
	in, err := cmd.StdinPipe()
	if err != nil {
		return err
	}
	stdout, err := cmd.StdoutPipe()
	if err != nil {
		return err
	}
	if err := startGroup(cmd); err != nil {
		return err
	}
	sv.cmd, sv.inited, sv.ready = cmd, false, false
	sv.out, sv.done = make(chan []byte, 256), make(chan struct{})
	sv.pending, sv.files = map[int]chan *lspMsg{}, map[string]goFile{}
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
	return nil
}

// read takes what the process says until it ends, then lets it go.
func (sv *goService) read(cmd *exec.Cmd, stdout io.Reader, done chan struct{}) {
	br := bufio.NewReaderSize(stdout, 64<<10)
	for {
		b, err := tsReadFrame(br)
		if err != nil {
			break
		}
		var m lspMsg
		if json.Unmarshal(b, &m) != nil {
			continue
		}
		sv.mu.Lock()
		switch {
		case sv.cmd != cmd:
		case m.Method == "textDocument/publishDiagnostics":
			sv.heard(m.Params)
		case m.Method != "" && len(m.ID) > 0: // a question of gopls: it waits for some answer
			sv.write(map[string]any{"id": m.ID, "result": nil})
		case m.Method == "":
			id, _ := strconv.Atoi(string(m.ID))
			if ch := sv.pending[id]; ch != nil {
				delete(sv.pending, id)
				ch <- &m
			}
		}
		sv.mu.Unlock()
	}
	termKill(cmd, true) // the output is closed: whatever is left of the group goes
	_ = cmd.Wait()
	endGroup(cmd)
	sv.mu.Lock()
	if sv.cmd == cmd {
		sv.cmd, sv.inited, sv.ready = nil, false, false
		close(sv.out)
		for _, ch := range sv.pending {
			close(ch)
		}
		sv.pending, sv.files = nil, nil
	}
	sv.mu.Unlock()
	close(done)
}

// ---------- what is said to gopls; sv.mu is held ----------

// write queues one message; false when gopls has not read the last 256.
func (sv *goService) write(m map[string]any) bool {
	m["jsonrpc"] = "2.0"
	b, _ := json.Marshal(m)
	select {
	case sv.out <- append([]byte("Content-Length: "+strconv.Itoa(len(b))+"\r\n\r\n"), b...):
		return true
	default:
		return false
	}
}

func (sv *goService) tell(method string, params any) bool {
	return sv.write(map[string]any{"method": method, "params": params})
}

// ask sends a request; the answer comes on the channel, closed without one when the process ends.
func (sv *goService) ask(method string, params any) chan *lspMsg {
	sv.seq++
	ch := make(chan *lspMsg, 1)
	if sv.write(map[string]any{"id": sv.seq, "method": method, "params": params}) {
		sv.pending[sv.seq] = ch
	} else {
		close(ch)
	}
	return ch
}

// sync gives gopls the page's text of file, whole, when it differs from the one
// it has, or anyway with force: gopls says its messages anew for every version.
// typed: the text may differ from the file on the disk. It returns the version
// of the text.
func (sv *goService) sync(file, text string, force, typed bool) int {
	k, n, h := goKey(file), len(text), tsHash(text)
	f, open := sv.files[k]
	if open && f.n == n && f.h == h && !force {
		if f.typed && !typed {
			f.typed = false
			sv.files[k] = f
		}
		return f.ver
	}
	ver, sent := sv.ver+1, false
	if open {
		sent = sv.tell("textDocument/didChange", map[string]any{
			"textDocument":   map[string]any{"uri": goURI(file), "version": ver},
			"contentChanges": []map[string]any{{"text": text}}})
	} else {
		sent = sv.tell("textDocument/didOpen", map[string]any{
			"textDocument": map[string]any{"uri": goURI(file), "languageId": "go", "version": ver, "text": text}})
	}
	sv.ver = ver
	if sent {
		f.path, f.n, f.h, f.ver, f.typed = file, n, h, ver, typed
		sv.files[k] = f
	}
	return ver
}

// drop closes file in gopls: from now on it reads it from the disk.
func (sv *goService) drop(file string) {
	if goKey(sv.first.path) == goKey(file) {
		sv.first = goText{}
	}
	if _, open := sv.files[goKey(file)]; open && sv.tell("textDocument/didClose", map[string]any{"textDocument": map[string]any{"uri": goURI(file)}}) {
		delete(sv.files, goKey(file))
	}
}

// heard keeps the messages of an open file and wakes those who wait for them.
func (sv *goService) heard(params json.RawMessage) {
	var p struct {
		URI         string    `json:"uri"`
		Version     int       `json:"version"`
		Diagnostics []lspDiag `json:"diagnostics"`
	}
	if json.Unmarshal(params, &p) != nil {
		return
	}
	k := goKey(lspPath(p.URI, runtime.GOOS == "windows"))
	f, open := sv.files[k]
	if !open || p.Version == 0 || p.Version < f.got {
		return
	}
	f.got, f.msgs = p.Version, p.Diagnostics
	sv.files[k] = f
	sv.ready = true
	close(sv.news)
	sv.news = make(chan struct{})
}

// ---------- the disk ----------

// goDisk lists what gopls has to know about on the disk; false when the folder
// is too large to be gone through whole.
func goDisk(root string) (map[string]goStamp, bool) {
	disk, seen := map[string]goStamp{}, 0
	_ = filepath.WalkDir(root, func(p string, d fs.DirEntry, err error) error {
		if err != nil {
			return nil
		}
		if seen++; seen > 10*maxTree {
			return filepath.SkipAll
		}
		if d.IsDir() {
			if p != root && (skipDirs[d.Name()] || linkedTree(p)) {
				return filepath.SkipDir
			}
			return nil
		}
		switch n := d.Name(); {
		case !d.Type().IsRegular():
		case isGo(n), n == "go.mod", n == "go.sum", n == "go.work", n == "go.work.sum":
			if st, err := d.Info(); err == nil {
				disk[p] = goStamp{st.ModTime().UnixNano(), st.Size()}
			}
		}
		return nil
	})
	return disk, seen <= 10*maxTree
}

// diskNews tells gopls which files have changed on the disk since the last
// time: it does not watch the disk itself. An open file changed there, other
// than file, is closed in gopls: its text is an old one, unless it has been
// typed and not saved: then it stays, as it does in its tab. One that is gone from
// the disk is closed in any case: moved, it would declare its names twice.
func (sv *goService) diskNews(file string) {
	sv.diskMu.Lock()
	defer sv.diskMu.Unlock()
	now, whole := goDisk(sv.root)
	const created, changed, deleted = 1, 2, 3
	list := []map[string]any{}
	add := func(p string, what int) { list = append(list, map[string]any{"uri": goURI(p), "type": what}) }
	for p, st := range now {
		if old, was := sv.disk[p]; !was {
			add(p, created)
		} else if old != st {
			add(p, changed)
		}
	}
	for p := range sv.disk {
		if _, is := now[p]; !is && whole {
			add(p, deleted)
		}
	}
	if len(list) == 0 {
		return
	}
	sv.mu.Lock()
	defer sv.mu.Unlock()
	if !sv.inited {
		return
	}
	for p, st := range now {
		if old, was := sv.disk[p]; was && old != st && goKey(p) != goKey(file) && !sv.files[goKey(p)].typed {
			sv.drop(p)
		}
	}
	for p := range sv.disk {
		if _, is := now[p]; !is && whole && goKey(p) != goKey(file) {
			sv.drop(p)
		}
	}
	if sv.tell("workspace/didChangeWatchedFiles", map[string]any{"changes": list}) {
		sv.disk = now
	}
}

// ---------- the op diag ----------

// goDiag gives the errors of the file, as tsDiag does for TypeScript: what the
// compiler would say. The advice of the analyzers is left out.
func goDiag(root, p, text string) map[string]any {
	res := map[string]any{"ok": true, "state": "none", "items": []diagItem{}}
	sv := goFor(root)
	if sv == nil {
		return res
	}
	sv.mu.Lock()
	state := sv.up(p, text, false)
	sv.mu.Unlock()
	res["state"] = state
	if state != "ready" {
		return res
	}
	limit := time.NewTimer(diagWait)
	defer limit.Stop()
	sv.diskNews(p)
	sv.mu.Lock()
	if !sv.ready {
		sv.mu.Unlock()
		res["state"] = "starting" // it has just ended: the next request starts it
		return res
	}
	ver, done := sv.sync(p, text, true, false), sv.done
	for {
		f, news := sv.files[goKey(p)], sv.news
		sv.mu.Unlock()
		switch {
		case f.got == ver:
			res["state"], res["items"] = "ready", goItems(f.msgs)
			return res
		case f.got > ver || f.ver != ver: // a later text is there already, or the file has been closed
			res["state"] = "busy"
			return res
		}
		select {
		case <-news:
		case <-done:
			res["state"] = "starting"
			return res
		case <-limit.C:
			res["state"] = "busy"
			return res
		}
		sv.mu.Lock()
	}
}

// goItems: the errors among the messages, for the page.
func goItems(msgs []lspDiag) []diagItem {
	items := []diagItem{}
	for _, m := range msgs {
		if m.Severity != 1 {
			continue
		}
		var code string
		_ = json.Unmarshal(m.Code, &code) // a name (UndeclaredName); a number or none leaves it empty
		a, b := m.Range.Start, m.Range.End
		items = append(items, diagItem{a.Line + 1, a.Char + 1, b.Line + 1, b.Char + 1, "error", m.Message, code})
	}
	return items
}

// ---------- the ops complete and completeApply ----------

// goEdits: the edits of gopls as those of tsserver, counted from 1.
func goEdits(l []lspEdit) []tsEdit {
	edits := make([]tsEdit, 0, len(l))
	for _, x := range l {
		a, b := x.Range.Start, x.Range.End
		edits = append(edits, tsEdit{a.Line + 1, a.Char + 1, b.Line + 1, b.Char + 1, x.Text})
	}
	return edits
}

// goKinds: the kinds of LSP in the words of tsserver, which the page knows. 7
// is a named type that is no struct: Go has no classes.
var goKinds = map[int]string{2: "method", 3: "function", 4: "function", 5: "property", 6: "var", 7: "type", 8: "interface",
	9: "module", 14: "keyword", 21: "const", 22: "type"}

// goComplete gives the names for the place, as complete does for TypeScript.
// The edits of a name's import come with it and go to the page as its data.
func goComplete(root, p string, r *request) map[string]any {
	res := map[string]any{"ok": true, "state": "none", "items": []tsItem{}}
	sv := goFor(root)
	if sv == nil || r.Line < 1 || r.Col < 1 {
		return res
	}
	raw, state := sv.names(p, r.Text, lspPos{r.Line - 1, r.Col - 1})
	res["state"] = state
	if raw == nil {
		return res
	}
	var body struct {
		Items []struct {
			Label  string    `json:"label"`
			Kind   int       `json:"kind"`
			Detail string    `json:"detail"`
			Sort   string    `json:"sortText"`
			Edits  []lspEdit `json:"additionalTextEdits"`
		} `json:"items"`
	}
	if json.Unmarshal(raw, &body) != nil {
		return res
	}
	list := make([]tsItem, 0, len(body.Items))
	for _, e := range body.Items {
		if !goName(e.Label) { // os.ProcAttr, []int{}: more than the word being typed
			continue
		}
		it := tsItem{Name: e.Label, Kind: goKinds[e.Kind], Sort: e.Sort}
		if len(e.Edits) > 0 {
			it.HasAction, it.Source = true, goSource(e.Detail)
			it.Data, _ = json.Marshal(goEdits(e.Edits))
		}
		list = append(list, it)
	}
	res["items"] = rankItems(list, r.Prefix, goMember(r.Text, r.Line, r.Col, r.Prefix))
	return res
}

// names asks gopls for the names at pos and waits tsWait; without an answer it
// gives nil and the state.
func (sv *goService) names(p, text string, pos lspPos) (json.RawMessage, string) {
	t := time.NewTimer(tsWait)
	defer t.Stop()
	raw, _, state := sv.query(p, text, "textDocument/completion", map[string]any{"textDocument": map[string]any{"uri": goURI(p)}, "position": pos}, t.C)
	if state == "error" {
		state = "busy" // no answer, the page asks again
	}
	return raw, state
}

// query asks gopls about text, the page's text of file p, saved or not, and waits
// until end; then it takes the request back. It gives the answer, nil without
// one, the version of the text it is about, and the state.
func (sv *goService) query(p, text, method string, params any, end <-chan time.Time) (json.RawMessage, int, string) {
	sv.mu.Lock()
	if state := sv.up(p, text, true); state != "ready" {
		sv.mu.Unlock()
		return nil, 0, state
	}
	ver := sv.sync(p, text, false, true) // the very text that was read or saved stays marked as such
	ch := sv.ask(method, params)
	id := sv.seq
	sv.mu.Unlock()
	select {
	case m := <-ch:
		switch {
		case m == nil:
			return nil, ver, "starting" // the process ended: the next request starts it
		case m.Error != nil:
			return nil, ver, "error"
		}
		return m.Result, ver, "ready"
	case <-end:
		sv.mu.Lock()
		if sv.pending[id] == ch {
			delete(sv.pending, id)
			sv.tell("$/cancelRequest", map[string]any{"id": id})
		}
		sv.mu.Unlock()
		return nil, ver, "busy"
	}
}

// goName: a word the page can complete, letters, digits and _.
func goName(s string) bool {
	for i, c := range s {
		if c != '_' && !unicode.IsLetter(c) && (i == 0 || !unicode.IsDigit(c)) {
			return false
		}
	}
	return s != ""
}

// goSource: the package of a name that is not imported yet, the last thing in
// quotes: `func(a ...any) (n int, err error) (from "fmt")`, `"net/http"`.
func goSource(detail string) string {
	if q := strings.Split(detail, `"`); len(q) > 2 {
		return q[len(q)-2]
	}
	return ""
}

// goMember: the word typed so far (prefix, up to the caret) stands after a dot.
func goMember(text string, line, col int, prefix string) bool {
	for ; line > 1; line-- {
		_, rest, ok := strings.Cut(text, "\n")
		if !ok {
			return false
		}
		text = rest
	}
	text, _, _ = strings.Cut(text, "\n")
	u := utf16.Encode([]rune(text))
	i := col - 2 - len(utf16.Encode([]rune(prefix)))
	return i >= 0 && i < len(u) && u[i] == '.'
}

// goCompleteApply gives back the edits goComplete has sent along with the name.
func goCompleteApply(r *request) map[string]any {
	edits := []tsEdit{}
	if json.Unmarshal(r.Data, &edits) != nil || edits == nil {
		edits = []tsEdit{}
	}
	return map[string]any{"ok": true, "state": "ready", "edits": edits}
}

// ---------- the op fix ----------

// goImports takes the unused imports out of text and adds the missing ones, as
// fixImports does for TypeScript, in one request; state is that of the step.
// Where two packages have the name gopls picks one itself. Without an answer
// within fixImportsWait, or with a syntax error, the text stays as it is.
func goImports(root, p, text string) (string, string) {
	sv := goFor(root)
	if sv == nil {
		return text, "none"
	}
	t := time.NewTimer(fixImportsWait)
	defer t.Stop()
	news := make(chan struct{})
	go func() { // the disk may be slow: the save does not wait for it longer than for gopls
		sv.diskNews(p)
		close(news)
	}()
	select {
	case <-news:
	case <-t.C:
		return text, "busy"
	}
	raw, ver, state := sv.query(p, text, "textDocument/codeAction", map[string]any{
		"textDocument": map[string]any{"uri": goURI(p)}, "range": lspRange{},
		"context": map[string]any{"diagnostics": []any{}, "only": []string{"source.organizeImports"}}}, t.C)
	if raw == nil {
		return text, state
	}
	var acts []struct {
		Edit struct {
			Changes []struct {
				Doc struct {
					URI     string `json:"uri"`
					Version int    `json:"version"`
				} `json:"textDocument"`
				Edits []lspEdit `json:"edits"`
			} `json:"documentChanges"`
		} `json:"edit"`
	}
	if json.Unmarshal(raw, &acts) != nil {
		return text, "error"
	}
	edits := []tsEdit{}
	for _, a := range acts {
		for _, c := range a.Edit.Changes {
			if goKey(lspPath(c.Doc.URI, runtime.GOOS == "windows")) != goKey(p) {
				continue
			}
			if c.Doc.Version != ver { // about a later text: it does not fit this one
				return text, "busy"
			}
			edits = append(edits, goEdits(c.Edits)...)
		}
	}
	out, ok := tsApply(text, edits)
	switch {
	case !ok:
		return text, "error"
	case out == text:
		return text, "same"
	}
	return out, "changed"
}
