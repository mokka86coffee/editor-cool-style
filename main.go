// Beacon: a tiny local server for the Beacon editor page.
//
//	beacon [flags] [folder]
//
// It serves one page on 127.0.0.1 and talks to it over a WebSocket: list the
// folder, read a file, write a file, tell the page when a file changes on disk.
// Standard library only.
package main

import (
	"bufio"
	"bytes"
	"context"
	"crypto/rand"
	"crypto/sha1"
	"embed"
	"encoding/base64"
	"encoding/binary"
	"encoding/hex"
	"encoding/json"
	"errors"
	"flag"
	"fmt"
	"io"
	"io/fs"
	"log"
	"net"
	"net/http"
	"os"
	"os/exec"
	"path/filepath"
	"regexp"
	"runtime"
	"sort"
	"strconv"
	"strings"
	"sync"
	"time"
	"unicode/utf8"
)

// The editor's page: index.html holds the markup and names its style sheets
// (web/css) and scripts (web/js) in the order they apply.
//
//go:embed web/index.html web/css web/js
var webFS embed.FS

//go:embed web/git.html
var gitHTML []byte

// The Live Compile runner: Node scripts that execute a saved file and report
// values, console output, errors and test results line by line.
//
//go:embed live/*.js
var liveFS embed.FS

// serverVer grows when the page needs something new from the server.
const serverVer = 24

// page returns the page to serve and a short stamp of its contents. When the
// program runs from its own folder (go run .), web/ is read from disk on every
// request, so an updated page only needs a refresh of the tab. Every style
// sheet and script that index.html names is put in place of its tag, so the
// browser gets one document and the stamp covers every part.
func page() ([]byte, string) {
	var src fs.FS
	b, err := os.ReadFile(filepath.Join("web", "index.html"))
	if err == nil && bytes.Contains(b, []byte("__BEACON_PAGE__")) {
		src = os.DirFS("web")
	} else {
		src, _ = fs.Sub(webFS, "web")
		b, _ = fs.ReadFile(src, "index.html")
	}
	b = pagePart.ReplaceAllFunc(b, func(tag []byte) []byte {
		m := pagePart.FindSubmatch(tag)
		name, open, end := string(m[1]), "<style>\n", "</style>"
		if name == "" {
			name, open, end = string(m[2]), "<script>\n", "//# sourceURL="+string(m[2])+"\n</script>"
		}
		d, err := fs.ReadFile(src, name)
		if err != nil {
			return tag
		}
		return append(append([]byte(open), d...), end...)
	})
	sum := sha1.Sum(b)
	stamp := hex.EncodeToString(sum[:4])
	return bytes.ReplaceAll(b, []byte("__BEACON_PAGE__"), []byte(stamp)), stamp
}

// pagePart matches a tag of index.html that names one of the page's own files.
var pagePart = regexp.MustCompile(`<link rel="stylesheet" href="(css/[a-z0-9/-]+\.css)">|<script src="(js/[a-z0-9/-]+\.js)"></script>`)

const (
	maxFile  = 4 << 20  // largest file the page may open
	maxFrame = 16 << 20 // largest websocket message accepted
	maxTree  = 30000    // files listed at most
)

// folders that are never listed
var skipDirs = map[string]bool{".git": true, "node_modules": true, ".venv": true, "venv": true, "__pycache__": true,
	"dist": true, "build": true, ".idea": true, ".next": true, "target": true, ".cache": true, ".DS_Store": true}

type server struct {
	mu    sync.RWMutex
	root  string // absolute, symlinks resolved; the page may switch it to another folder under home
	home  string // the user's home folder: the widest area a folder may be picked from
	token string
	jar   string // the cookie's name, one per port: two servers on one machine must not sign each other out
	hosts map[string]bool
	label string // set when this server runs on another machine: the name it was reached by
	tmp   string // where a file is written before it replaces the real one; "" = next to that file

	ses      sync.Mutex
	sesID    string         // the page load that holds the session: one editor tab per server, because the opened folder is shared
	sesConns map[*conn]bool // its open sockets: the page's own and the one of its git frame
}

// errNoSession answers every command but hello from a socket outside the current session.
const errNoSession = "not in session"

// errFolder answers a command of rootOps whose page has another folder open than the server.
const errFolder = "folder changed"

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

// enter is hello's part in the session rule. A socket joins when it shows the
// id of the page that holds the session, or when no socket of that page is
// left. Otherwise another tab is at work: the newcomer stays out (false) until
// it asks again with take, and then the old tab's sockets are told why, cleaned
// up and closed.
func (s *server) enter(c *conn, sid string, take bool) bool {
	if sid == "" {
		return false
	}
	for i := 0; ; i++ {
		s.ses.Lock()
		if sid == s.sesID || len(s.sesConns) == 0 {
			if sid != s.sesID || s.sesConns == nil {
				s.sesID, s.sesConns = sid, map[*conn]bool{}
			}
			s.sesConns[c] = true
			s.ses.Unlock()
			return true
		}
		if take {
			old := s.sesConns
			s.sesID, s.sesConns = sid, map[*conn]bool{c: true}
			s.ses.Unlock()
			for o := range old {
				o.evict()
			}
			return true
		}
		s.ses.Unlock()
		if i >= 12 { // a reloaded tab says hello while the sockets of its previous load are still closing: give them a moment
			return false
		}
		time.Sleep(50 * time.Millisecond)
	}
}

// leave forgets a socket that has closed.
func (s *server) leave(c *conn) {
	s.ses.Lock()
	delete(s.sesConns, c)
	s.ses.Unlock()
}

func (s *server) inSession(c *conn) bool {
	s.ses.Lock()
	defer s.ses.Unlock()
	return s.sesConns[c]
}

// evict ends a socket whose session moved to another tab: one last event that
// says so, then everything it was running is stopped and the socket is closed.
func (c *conn) evict() {
	_ = c.nc.SetWriteDeadline(time.Now().Add(2 * time.Second)) // a frozen tab must not hold up the one taking over
	_ = c.send(map[string]any{"ev": "session", "k": "moved"})
	c.stopLive()
	c.stopTerm()
	c.commitCancel()
	_ = c.frame(8, nil)
	_ = c.nc.Close()
}

// push sends an event, and only to a socket of the current session.
func (c *conn) push(v map[string]any) error {
	if !c.srv.inSession(c) {
		return errors.New(errNoSession)
	}
	return c.send(v)
}

func (s *server) rootDir() string {
	s.mu.RLock()
	defer s.mu.RUnlock()
	return s.root
}

// display shortens a path under the home folder to ~/…
func (s *server) display(p string) string {
	if s.home != "" {
		if p == s.home {
			return "~"
		}
		if r, err := filepath.Rel(s.home, p); err == nil && r != ".." && !strings.HasPrefix(r, ".."+string(filepath.Separator)) {
			return "~/" + filepath.ToSlash(r)
		}
	}
	return filepath.ToSlash(p)
}

// folder turns "~", "~/x" or an absolute path typed in the page into a real
// folder, and refuses anything outside the home folder.
func (s *server) folder(p string) (string, error) {
	if s.home == "" {
		return "", errors.New("no home folder")
	}
	switch {
	case p == "" || p == "~" || p == "~/":
		p = s.home
	case strings.HasPrefix(p, "~/"):
		p = filepath.Join(s.home, filepath.FromSlash(p[2:]))
	case !filepath.IsAbs(p) || strings.ContainsRune(p, 0):
		return "", errors.New("bad path")
	}
	real, err := filepath.EvalSymlinks(filepath.Clean(p))
	if err != nil {
		return "", errors.New("folder not found")
	}
	if st, err := os.Stat(real); err != nil || !st.IsDir() {
		return "", errors.New("folder not found")
	}
	if r, err := filepath.Rel(s.home, real); err != nil || r == ".." || strings.HasPrefix(r, ".."+string(filepath.Separator)) {
		return "", errors.New("outside the home folder")
	}
	return real, nil
}

func main() {
	if len(os.Args) > 2 && os.Args[1] == "git-editor" { // git called us for the commit message
		os.Exit(beaconEditor(os.Args[2]))
	}
	if len(os.Args) > 1 && os.Args[1] == "ssh" {
		sshMain(os.Args[2:])
		return
	}
	port := flag.Int("port", 4777, "port to listen on (0 = any free port)")
	noOpen := flag.Bool("no-open", false, "do not open the browser")
	remote := flag.Bool("remote", false, "run as the far end of 'beacon ssh': stop when the connection ends, keep temporary files out of the project")
	label := flag.String("label", "", "name shown in the page for a remote session")
	strict := flag.Bool("strict-port", false, "fail when the port is busy instead of taking another one")
	flag.Usage = func() {
		fmt.Fprintf(os.Stderr, "usage: beacon [flags] [folder]\n       beacon ssh <host> [folder on that machine]\n")
		flag.PrintDefaults()
	}
	flag.Parse()
	dir := "."
	if flag.NArg() > 0 {
		dir = flag.Arg(0)
	}
	root, err := filepath.Abs(dir)
	if err == nil {
		root, err = filepath.EvalSymlinks(root)
	}
	if err != nil {
		log.Fatalf("beacon: %v", err)
	}
	if st, err := os.Stat(root); err != nil || !st.IsDir() {
		log.Fatalf("beacon: %s is not a folder", root)
	}

	ln, err := net.Listen("tcp", fmt.Sprintf("127.0.0.1:%d", *port))
	if err != nil && *strict {
		fmt.Println("beacon: port busy")
		os.Exit(3)
	}
	if err != nil { // the port is taken: take any free one
		fmt.Printf("beacon: port %d is busy (is an older beacon still running?), using another one\n", *port)
		ln, err = net.Listen("tcp", "127.0.0.1:0")
	}
	if err != nil {
		log.Fatalf("beacon: %v", err)
	}
	p := ln.Addr().(*net.TCPAddr).Port
	buf := make([]byte, 16)
	if _, err := rand.Read(buf); err != nil {
		log.Fatalf("beacon: %v", err)
	}
	home, _ := os.UserHomeDir()
	if h, err := filepath.EvalSymlinks(home); err == nil {
		home = h
	}
	s := &server{root: root, home: home, token: hex.EncodeToString(buf), label: *label, jar: fmt.Sprintf("beacon%d", p),
		hosts: map[string]bool{fmt.Sprintf("127.0.0.1:%d", p): true, fmt.Sprintf("localhost:%d", p): true}}
	if *remote {
		remoteSetup(s)
	}

	url := fmt.Sprintf("http://127.0.0.1:%d/?t=%s", p, s.token)
	fmt.Printf("beacon: %s\nopen:   %s\n", root, url)
	if !*noOpen && !*remote {
		openBrowser(url)
	}
	log.Fatal(http.Serve(ln, s))
}

// remoteSetup prepares a server started over ssh on another machine. It must
// leave nothing behind: it stops as soon as the ssh connection is gone (its
// standard input closes), keeps temporary files in its own folder in the home
// directory instead of the project, and clears out older copies of itself.
func remoteSetup(s *server) {
	go func() {
		_, _ = io.Copy(io.Discard, os.Stdin)
		termKillAll()
		os.Exit(0)
	}()
	self, err := os.Executable()
	if err != nil {
		return
	}
	own := filepath.Dir(self)
	if tmp := filepath.Join(own, "tmp"); os.MkdirAll(tmp, 0o700) == nil {
		s.tmp = tmp
		if old, err := os.ReadDir(tmp); err == nil { // leftovers of a session that was cut off mid-save
			for _, e := range old {
				_ = os.Remove(filepath.Join(tmp, e.Name()))
			}
		}
	}
	if ents, err := os.ReadDir(own); err == nil {
		for _, e := range ents {
			if n := e.Name(); strings.HasPrefix(n, "beacon-") && n != filepath.Base(self) && !e.IsDir() {
				_ = os.Remove(filepath.Join(own, n)) // a copy that is still running cannot be removed; that is fine
			}
		}
	}
}

// ---------- beacon ssh: run the server on another machine and reach it through a tunnel ----------

// sshMain builds this program for the other machine, copies the one file into
// ~/.beacon there, starts it and forwards a local port to it. It uses the
// system ssh and scp, so keys, agents and ~/.ssh/config work as usual.
func sshMain(args []string) {
	fs := flag.NewFlagSet("ssh", flag.ExitOnError)
	noOpen := fs.Bool("no-open", false, "do not open the browser")
	fs.Usage = func() {
		fmt.Fprintf(os.Stderr, "usage: beacon ssh [flags] <host> [folder on that machine]\n       beacon ssh [flags] <host>:<folder>\n")
		fs.PrintDefaults()
	}
	_ = fs.Parse(args)
	if fs.NArg() < 1 {
		fs.Usage()
		os.Exit(2)
	}
	host, rpath := fs.Arg(0), ""
	if fs.NArg() > 1 {
		rpath = fs.Arg(1)
	} else if i := strings.IndexByte(host, ':'); i > 0 {
		host, rpath = host[:i], host[i+1:]
	}
	die := func(format string, a ...any) {
		fmt.Fprintf(os.Stderr, "beacon: "+format+"\n", a...)
		os.Exit(1)
	}
	if strings.HasPrefix(host, "-") || strings.ContainsAny(host, "\"' ") || strings.ContainsAny(rpath, "\"\n") {
		die("bad host or folder")
	}
	if _, err := os.Stat("main.go"); err != nil {
		die("run this from the editor's own folder: the server for the other machine is built from its source")
	}
	if _, err := os.Stat(filepath.Join("web", "index.html")); err != nil {
		die("web/index.html is missing next to main.go")
	}
	ask := func(command string) (string, error) { // one command on the other machine
		out, err := exec.Command("ssh", "-o", "ConnectTimeout=12", host, command).Output()
		return strings.TrimSpace(string(out)), err
	}

	fmt.Printf("beacon: asking %s what it is...\n", host)
	goos, goarch := "", ""
	if out, err := ask("uname -sm"); err == nil && out != "" {
		f := strings.Fields(out)
		switch f[0] {
		case "Linux":
			goos = "linux"
		case "Darwin":
			goos = "darwin"
		case "FreeBSD":
			goos = "freebsd"
		}
		if len(f) > 1 {
			switch f[1] {
			case "x86_64", "amd64":
				goarch = "amd64"
			case "aarch64", "arm64":
				goarch = "arm64"
			}
		}
	}
	if goos == "" { // no uname: Windows, with either cmd or PowerShell as the login shell
		out, err := ask("echo %PROCESSOR_ARCHITECTURE%")
		if err != nil {
			die("cannot reach %s over ssh (try: ssh %s)", host, host)
		}
		if strings.Contains(out, "%") {
			out, _ = ask("echo $env:PROCESSOR_ARCHITECTURE")
		}
		goos = "windows"
		switch strings.ToUpper(strings.TrimSpace(out)) {
		case "AMD64":
			goarch = "amd64"
		case "ARM64":
			goarch = "arm64"
		case "X86":
			goarch = "386"
		}
	}
	if goos == "" || goarch == "" {
		die("could not tell what kind of machine %s is", host)
	}
	fmt.Printf("beacon: %s is %s/%s, building the server for it...\n", host, goos, goarch)

	tmp, err := os.MkdirTemp("", "beacon-build-")
	if err != nil {
		die("%v", err)
	}
	defer os.RemoveAll(tmp)
	ext := ""
	if goos == "windows" {
		ext = ".exe"
	}
	built := filepath.Join(tmp, "beacon"+ext)
	build := exec.Command("go", "build", "-trimpath", "-o", built, ".")
	build.Env = append(os.Environ(), "GOOS="+goos, "GOARCH="+goarch, "CGO_ENABLED=0")
	if out, err := build.CombinedOutput(); err != nil {
		die("build failed:\n%s", out)
	}
	data, err := os.ReadFile(built)
	if err != nil {
		die("%v", err)
	}
	sum := sha1.Sum(data)
	name := "beacon-" + hex.EncodeToString(sum[:4]) + ext // a new name for every build: a copy that is still running is never overwritten

	// ~/.beacon on the other side: outside every project, so it can never be committed by accident
	_, _ = ask("mkdir .beacon")
	fmt.Printf("beacon: copying %s to %s:.beacon/ (%d KB)...\n", name, host, len(data)>>10)
	if out, err := exec.Command("scp", "-q", "-o", "ConnectTimeout=12", built, host+":.beacon/"+name).CombinedOutput(); err != nil {
		fmt.Printf("beacon: copy said: %s (going on: the same build may already be there)\n", firstLine(out, err.Error()))
	}

	sep := "/"
	if goos == "windows" {
		sep = "\\" // .beacon\name runs from both cmd and PowerShell
	}
	for attempt := 0; attempt < 4; attempt++ {
		l, err := net.Listen("tcp", "127.0.0.1:0")
		if err != nil {
			die("%v", err)
		}
		port := l.Addr().(*net.TCPAddr).Port
		l.Close()
		command := fmt.Sprintf(".beacon%s%s -remote -no-open -strict-port -port %d -label \"%s\"", sep, name, port, host)
		if rpath != "" {
			command += fmt.Sprintf(" \"%s\"", rpath)
		}
		cmd := exec.Command("ssh", "-o", "ExitOnForwardFailure=yes", "-o", "ServerAliveInterval=15", "-o", "ServerAliveCountMax=3",
			"-L", fmt.Sprintf("127.0.0.1:%d:127.0.0.1:%d", port, port), host, command)
		stdin, _ := cmd.StdinPipe() // held open: the far end stops when this pipe closes with the connection
		stdout, _ := cmd.StdoutPipe()
		cmd.Stderr = os.Stderr
		if err := cmd.Start(); err != nil {
			die("%v", err)
		}
		busy, opened := false, false
		sc := bufio.NewScanner(stdout)
		for sc.Scan() {
			line := sc.Text()
			if strings.Contains(line, "port busy") {
				busy = true
				continue
			}
			fmt.Println(line)
			if url, ok := strings.CutPrefix(line, "open:"); ok && !opened {
				opened = true
				fmt.Printf("beacon: connected to %s. Ctrl+C here disconnects and stops the server there.\n", host)
				if !*noOpen {
					openBrowser(strings.TrimSpace(url))
				}
			}
		}
		_ = cmd.Wait()
		_ = stdin.Close()
		if busy {
			continue // that port was taken on the other machine: try another
		}
		if !opened {
			die("the server did not start on %s", host)
		}
		fmt.Printf("beacon: disconnected from %s\n", host)
		return
	}
	die("could not find a free port on %s", host)
}

func openBrowser(url string) {
	var cmd *exec.Cmd
	switch runtime.GOOS {
	case "darwin":
		cmd = exec.Command("open", url)
	case "windows":
		cmd = exec.Command("rundll32", "url.dll,FileProtocolHandler", url)
	default:
		cmd = exec.Command("xdg-open", url)
	}
	_ = cmd.Start()
}

// ServeHTTP lets in only requests addressed to this machine by the page this
// process opened: right Host (no DNS rebinding), and the one-time token, which
// is swapped for a cookie on the first visit.
func (s *server) ServeHTTP(w http.ResponseWriter, r *http.Request) {
	if !s.hosts[r.Host] {
		http.Error(w, "forbidden", http.StatusForbidden)
		return
	}
	authed := false
	if c, err := r.Cookie(s.jar); err == nil && c.Value == s.token {
		authed = true
	}
	switch r.URL.Path {
	case "/":
		if r.URL.Query().Get("t") == s.token {
			http.SetCookie(w, &http.Cookie{Name: s.jar, Value: s.token, Path: "/", HttpOnly: true, SameSite: http.SameSiteStrictMode})
			http.Redirect(w, r, "/", http.StatusSeeOther)
			return
		}
		if !authed {
			http.Error(w, "open the link printed by beacon in the terminal", http.StatusForbidden)
			return
		}
		w.Header().Set("Content-Type", "text/html; charset=utf-8")
		w.Header().Set("Cache-Control", "no-store")
		b, _ := page()
		_, _ = w.Write(b)
	case "/git": // the git screen (for now a mock-up), shown by the editor in a frame
		if !authed {
			http.Error(w, "forbidden", http.StatusForbidden)
			return
		}
		b := gitHTML
		if d, err := os.ReadFile(filepath.Join("web", "git.html")); err == nil && bytes.Contains(d, []byte("beacon-close-git")) {
			b = d
		}
		w.Header().Set("Content-Type", "text/html; charset=utf-8")
		w.Header().Set("Cache-Control", "no-store")
		_, _ = w.Write(b)
	case "/ws":
		if !authed || r.Header.Get("Origin") != "http://"+r.Host {
			http.Error(w, "forbidden", http.StatusForbidden)
			return
		}
		s.serveWS(w, r)
	case "/favicon.ico":
		w.WriteHeader(http.StatusNoContent)
	default:
		http.NotFound(w, r)
	}
}

// ---------- websocket (RFC 6455), just enough for one trusted local page ----------

type conn struct {
	srv   *server
	rw    *bufio.ReadWriter
	nc    net.Conn
	wmu   sync.Mutex
	mu    sync.Mutex
	watch map[string]int64 // rel path -> mtime the page knows

	liveStop func() // stops the live run in progress, if any
	liveSeq  int64

	termStop   func() // stops the terminal command in progress, if any
	commitStop func() // the same for a commit
	commitDir  string // where the waiting git editor looks for the message
	termSeq    int64
	termRoot   string
	termCwd    string
}

func (s *server) serveWS(w http.ResponseWriter, r *http.Request) {
	key := r.Header.Get("Sec-WebSocket-Key")
	hj, ok := w.(http.Hijacker)
	if key == "" || !ok || !strings.EqualFold(r.Header.Get("Upgrade"), "websocket") {
		http.Error(w, "websocket expected", http.StatusBadRequest)
		return
	}
	nc, rw, err := hj.Hijack()
	if err != nil {
		return
	}
	defer nc.Close()
	sum := sha1.Sum([]byte(key + "258EAFA5-E914-47DA-95CA-C5AB0DC85B11"))
	fmt.Fprintf(rw, "HTTP/1.1 101 Switching Protocols\r\nUpgrade: websocket\r\nConnection: Upgrade\r\nSec-WebSocket-Accept: %s\r\n\r\n", base64.StdEncoding.EncodeToString(sum[:]))
	if rw.Flush() != nil {
		return
	}
	c := &conn{srv: s, rw: rw, nc: nc, watch: map[string]int64{}}
	done := make(chan struct{})
	defer close(done)
	defer s.leave(c)
	defer c.stopLive()
	defer c.stopTerm()
	defer c.commitCancel()
	go s.watchLoop(c, done)
	for {
		msg, err := c.read()
		if err != nil {
			return
		}
		var req request
		if json.Unmarshal(msg, &req) != nil {
			continue
		}
		if slowOps[req.Op] { // must not hold up what is asked next on this connection: a fetch can wait on the network for most of a minute
			go func(req request) {
				res := s.handle(c, &req)
				res["id"] = req.ID
				_ = c.send(res)
			}(req)
			continue
		}
		res := s.handle(c, &req)
		res["id"] = req.ID
		if c.send(res) != nil {
			return
		}
	}
}

// read returns the next complete text message, answering pings on the way.
func (c *conn) read() ([]byte, error) {
	var msg []byte
	for {
		var h [2]byte
		if _, err := io.ReadFull(c.rw, h[:]); err != nil {
			return nil, err
		}
		fin, op, masked, n := h[0]&0x80 != 0, h[0]&0x0f, h[1]&0x80 != 0, uint64(h[1]&0x7f)
		switch n {
		case 126:
			var b [2]byte
			if _, err := io.ReadFull(c.rw, b[:]); err != nil {
				return nil, err
			}
			n = uint64(binary.BigEndian.Uint16(b[:]))
		case 127:
			var b [8]byte
			if _, err := io.ReadFull(c.rw, b[:]); err != nil {
				return nil, err
			}
			n = binary.BigEndian.Uint64(b[:])
		}
		if !masked || n > maxFrame || uint64(len(msg))+n > maxFrame {
			return nil, errors.New("bad frame")
		}
		var mask [4]byte
		if _, err := io.ReadFull(c.rw, mask[:]); err != nil {
			return nil, err
		}
		p := make([]byte, n)
		if _, err := io.ReadFull(c.rw, p); err != nil {
			return nil, err
		}
		for i := range p {
			p[i] ^= mask[i&3]
		}
		switch op {
		case 8: // close
			_ = c.frame(8, nil)
			return nil, io.EOF
		case 9: // ping
			if err := c.frame(10, p); err != nil {
				return nil, err
			}
		case 10: // pong
		case 0, 1, 2:
			msg = append(msg, p...)
			if fin {
				return msg, nil
			}
		}
	}
}

func (c *conn) frame(op byte, p []byte) error {
	c.wmu.Lock()
	defer c.wmu.Unlock()
	h := []byte{0x80 | op}
	switch n := len(p); {
	case n < 126:
		h = append(h, byte(n))
	case n < 1<<16:
		h = append(h, 126, byte(n>>8), byte(n))
	default:
		h = append(h, 127)
		h = binary.BigEndian.AppendUint64(h, uint64(n))
	}
	if _, err := c.rw.Write(h); err != nil {
		return err
	}
	if _, err := c.rw.Write(p); err != nil {
		return err
	}
	return c.rw.Flush()
}

func (c *conn) send(v any) error {
	b, err := json.Marshal(v)
	if err != nil {
		return err
	}
	return c.frame(1, b)
}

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
		dir, err := s.folder(r.Path)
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
	case "chroot": // open another folder as the project
		dir, err := s.folder(r.Path)
		if err != nil {
			return fail(err.Error())
		}
		s.mu.Lock()
		s.root = dir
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

// gitBranch reads the current branch straight from .git/HEAD of the opened
// folder or the nearest parent that has one (no git binary needed). It returns
// "" when the folder is not in a repository, and a short hash when HEAD is
// detached.
func gitBranch(dir string) (string, bool) {
	for i := 0; i < 16; i++ {
		gitPath := filepath.Join(dir, ".git")
		if st, err := os.Stat(gitPath); err == nil {
			if !st.IsDir() { // a worktree or submodule: the file points at the real git folder
				b, err := os.ReadFile(gitPath)
				if err != nil {
					return "", false
				}
				p := strings.TrimSpace(strings.TrimPrefix(strings.TrimSpace(string(b)), "gitdir:"))
				if !filepath.IsAbs(p) {
					p = filepath.Join(dir, p)
				}
				gitPath = p
			}
			b, err := os.ReadFile(filepath.Join(gitPath, "HEAD"))
			if err != nil {
				return "", false
			}
			head := strings.TrimSpace(string(b))
			if ref, ok := strings.CutPrefix(head, "ref: "); ok {
				return strings.TrimPrefix(ref, "refs/heads/"), false
			}
			if len(head) > 7 {
				head = head[:7]
			}
			return head, true
		}
		parent := filepath.Dir(dir)
		if parent == dir {
			break
		}
		dir = parent
	}
	return "", false
}

// ---------- search across the folder, and a look at a place without opening the file ----------

const (
	maxHits      = 400
	maxSearchLen = 1500 << 10 // files larger than this are skipped
)

// search finds a piece of text in every text file of the folder. Letter case
// matters only when the query has a capital letter in it.
// gitHead returns the committed text of a file, for the changed-line marks.
func (s *server) gitHead(rel string) map[string]any {
	p, err := s.resolve(rel)
	if err != nil {
		return fail(err.Error())
	}
	root := s.rootDir()
	in, err := filepath.Rel(root, p)
	if err != nil {
		return fail("bad path")
	}
	out, err := git(root, "show", "HEAD:./"+filepath.ToSlash(in))
	if err != nil || len(out) > 2<<20 || bytes.IndexByte(out[:min(len(out), 4096)], 0) >= 0 {
		return map[string]any{"ok": true, "none": true} // not in a repository, a new file, or not text
	}
	return map[string]any{"ok": true, "text": strings.ReplaceAll(strings.ToValidUTF8(string(out), "?"), "\r\n", "\n")}
}

// defPattern matches the lines that declare a name, in the languages the editor paints.
func defPattern(name string) *regexp.Regexp {
	n := regexp.QuoteMeta(name)
	mods := `(?:(?:export|default|declare|public|private|protected|static|async|readonly|abstract|override|get|set)\s+)*`
	return regexp.MustCompile(`(?:^|[^\w$.])(?:function\*?|class|interface|type|enum|namespace|module|const|let|var|def|func|struct|trait|fn)\s+` + n + `(?:[^\w$]|$)` +
		`|func\s*\([^)]*\)\s*` + n + `(?:[^\w$]|$)` +
		`|^\s*` + mods + n + `\s*(?:<[^>]*>)?\s*\([^)]*\)\s*(?::\s*[^{;]+)?\{\s*$` +
		`|^\s*` + mods + n + `\s*[:=]\s*(?:async\s*)?(?:function\b|\([^)]*\)\s*(?::[^=]+)?=>|[\w$]+\s*=>)` +
		`|^\s*` + n + `\s+(?:struct|interface|func)\b`)
}

// search looks for a text in the files of the folder. With def set, the query
// is a name: lines that declare it come first and are marked.
func (s *server) search(q string, def bool) map[string]any {
	hits := []map[string]any{}
	var defs []map[string]any
	var defRe *regexp.Regexp
	if def && regexp.MustCompile(`^[\w$]{1,80}$`).MatchString(q) {
		defRe = defPattern(q)
	}
	if len(strings.TrimSpace(q)) < 2 {
		return map[string]any{"ok": true, "hits": hits}
	}
	fold := q == strings.ToLower(q) && defRe == nil
	root, deadline, cut, files := s.rootDir(), time.Now().Add(4*time.Second), false, 0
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
		if !d.Type().IsRegular() {
			return nil
		}
		if len(hits) >= maxHits || time.Now().After(deadline) {
			cut = true
			return filepath.SkipAll
		}
		if st, err := d.Info(); err != nil || st.Size() > maxSearchLen || st.Size() == 0 {
			return nil
		}
		b, err := os.ReadFile(p)
		if err != nil || bytes.IndexByte(b[:min(len(b), 4096)], 0) >= 0 {
			return nil
		}
		hay := b
		if fold {
			hay = bytes.ToLower(b)
		}
		if !bytes.Contains(hay, []byte(q)) {
			return nil
		}
		files++
		rel, _ := filepath.Rel(root, p)
		rel = filepath.ToSlash(rel)
		line, from := 1, 0
		for from <= len(b) && len(hits) < maxHits {
			end := bytes.IndexByte(b[from:], '\n')
			if end < 0 {
				end = len(b) - from
			}
			if at := bytes.Index(hay[from:from+end], []byte(q)); at >= 0 {
				text := strings.TrimRight(string(b[from:from+end]), "\r")
				lead := len(text) - len(strings.TrimLeft(text, " \t"))
				start := lead
				if at-start > 60 { // a long line: keep the part around the match
					start = at - 60
				}
				stop := min(len(text), start+220)
				for start > 0 && !utf8.RuneStart(text[start]) {
					start--
				}
				for stop < len(text) && !utf8.RuneStart(text[stop]) {
					stop++
				}
				h := map[string]any{"path": rel, "line": line, "col": utf8.RuneCountInString(text[:min(at, len(text))]),
					"text": strings.ToValidUTF8(text[start:stop], "?"), "at": utf8.RuneCountInString(strings.ToValidUTF8(text[start:min(max(at, start), stop)], "?")), "n": utf8.RuneCountInString(q)}
				if defRe != nil && len(text) < 2000 && defRe.MatchString(text) {
					h["def"] = true
					defs = append(defs, h)
				} else {
					hits = append(hits, h)
				}
			}
			from += end + 1
			line++
		}
		return nil
	})
	return map[string]any{"ok": true, "hits": append(defs, hits...), "truncated": cut, "files": files, "defs": len(defs)}
}

// peek returns a few lines around one place of a file, for a look without opening it.
func (s *server) peek(rel string, line int) map[string]any {
	p, err := s.resolve(rel)
	if err != nil {
		return fail(err.Error())
	}
	st, err := os.Stat(p)
	if err != nil || !st.Mode().IsRegular() || st.Size() > maxFile {
		return fail("not a file")
	}
	b, err := os.ReadFile(p)
	if err != nil || bytes.IndexByte(b, 0) >= 0 {
		return fail("not a text file")
	}
	lines := strings.Split(strings.ReplaceAll(strings.ToValidUTF8(string(b), "?"), "\r\n", "\n"), "\n")
	line = min(max(line, 1), len(lines)) // the file may have become shorter since it was searched
	from := max(1, line-120)             // enough around the place to scroll through in the little window
	to := min(len(lines), line+120)
	return map[string]any{"ok": true, "from": from, "lines": lines[from-1 : to]}
}

// ---------- live: run the saved file and show what it prints, next to the lines ----------

var (
	liveOnce sync.Once
	livePath string
	liveErr  error
)

// liveDir is where the runner scripts are on disk. Run from the source folder
// it is ./live; otherwise the embedded copies are written out once.
func (s *server) liveDir() (string, error) {
	liveOnce.Do(func() {
		if _, err := os.Stat(filepath.Join("live", "driver.js")); err == nil {
			livePath, liveErr = filepath.Abs("live")
			return
		}
		ents, err := liveFS.ReadDir("live")
		if err != nil {
			liveErr = err
			return
		}
		h := sha1.New()
		files := map[string][]byte{}
		for _, e := range ents {
			b, _ := liveFS.ReadFile("live/" + e.Name())
			files[e.Name()] = b
			h.Write([]byte(e.Name()))
			h.Write(b)
		}
		base := os.TempDir()
		if self, err := os.Executable(); err == nil && s.tmp != "" {
			base = filepath.Dir(self) // a remote server keeps everything in its own folder
		} else if c, err := os.UserCacheDir(); err == nil {
			base = filepath.Join(c, "beacon")
		}
		dir := filepath.Join(base, "live-"+hex.EncodeToString(h.Sum(nil)[:4]))
		if liveErr = os.MkdirAll(dir, 0o700); liveErr != nil {
			return
		}
		for name, b := range files {
			if st, err := os.Stat(filepath.Join(dir, name)); err == nil && st.Size() == int64(len(b)) {
				continue
			}
			if liveErr = os.WriteFile(filepath.Join(dir, name), b, 0o600); liveErr != nil {
				return
			}
		}
		livePath = dir
	})
	return livePath, liveErr
}

func (c *conn) stopLive() {
	c.mu.Lock()
	stop := c.liveStop
	c.liveStop = nil
	c.mu.Unlock()
	if stop != nil {
		stop()
	}
}

// live starts the runner for one saved file and returns at once; results
// arrive as "live" events tagged with the run number. A new run, or the page
// going away, stops the previous one.
func (s *server) live(c *conn, r *request, root string) map[string]any {
	p, err := resolveIn(root, r.Path)
	if err != nil {
		return fail(err.Error())
	}
	if st, err := os.Stat(p); err != nil || !st.Mode().IsRegular() {
		return fail("not a file")
	}
	node, err := exec.LookPath("node")
	if err != nil {
		return fail("node not found")
	}
	dir, err := s.liveDir()
	if err != nil {
		return fail("cannot prepare the live runner")
	}
	c.stopLive()
	ctx, cancel := context.WithTimeout(context.Background(), 150*time.Second)
	cmd := exec.CommandContext(ctx, node, filepath.Join(dir, "driver.js"))
	cmd.Dir = filepath.Dir(p)
	cmd.Cancel = func() error { // ask it to stop what it started, before it is killed
		if runtime.GOOS == "windows" {
			return cmd.Process.Kill()
		}
		return cmd.Process.Signal(os.Interrupt)
	}
	cmd.WaitDelay = 2 * time.Second
	req, _ := json.Marshal(map[string]any{"file": p, "root": root})
	cmd.Stdin = bytes.NewReader(req)
	out, err := cmd.StdoutPipe()
	if err == nil {
		err = cmd.Start()
	}
	if err != nil {
		cancel()
		return fail("cannot start node")
	}
	c.mu.Lock()
	c.liveSeq++
	run := c.liveSeq
	c.liveStop = cancel
	c.mu.Unlock()
	go func() {
		defer cancel()
		sc := bufio.NewScanner(out)
		sc.Buffer(make([]byte, 64<<10), 8<<20)
		for sc.Scan() {
			var m map[string]any
			if json.Unmarshal(sc.Bytes(), &m) != nil {
				continue
			}
			m["ev"], m["path"], m["run"] = "live", r.Path, run
			if c.push(m) != nil {
				return
			}
		}
		_ = cmd.Wait()
		_ = c.push(map[string]any{"ev": "live", "path": r.Path, "run": run, "type": "end"})
	}()
	return map[string]any{"ok": true, "run": run}
}

// ---------- git, read-only ----------

// git runs a git command in dir and returns its output. Nothing here writes to
// the repository: no fetch, no checkout, and no optional index locks.
func git(dir string, args ...string) ([]byte, error) {
	ctx, cancel := context.WithTimeout(context.Background(), 6*time.Second)
	defer cancel()
	cmd := exec.CommandContext(ctx, "git", append([]string{"-C", dir, "--no-optional-locks", "-c", "core.quotepath=false"}, args...)...)
	cmd.Env = append(os.Environ(), "GIT_OPTIONAL_LOCKS=0", "LC_ALL=C")
	return cmd.Output()
}

// gitFetch updates what is known about the remote (git fetch). It is the one
// git command here that touches the network and the repository, and it only
// moves remote-tracking refs: no merge, no checkout. It never asks anything:
// if the remote wants a password typed in, it fails instead of hanging.
func gitFetch(dir string) map[string]any {
	ctx, cancel := context.WithTimeout(context.Background(), 45*time.Second)
	defer cancel()
	cmd := exec.CommandContext(ctx, "git", "-C", dir, "fetch", "--quiet")
	cmd.Env = append(os.Environ(), "GIT_TERMINAL_PROMPT=0", "LC_ALL=C")
	if os.Getenv("GIT_SSH_COMMAND") == "" {
		cmd.Env = append(cmd.Env, "GIT_SSH_COMMAND=ssh -oBatchMode=yes")
	}
	out, err := cmd.CombinedOutput()
	if ctx.Err() != nil {
		return fail("fetch timed out")
	}
	if err != nil {
		msg := strings.TrimSpace(string(out))
		if i := strings.IndexByte(msg, '\n'); i >= 0 {
			msg = msg[:i]
		}
		if len(msg) > 160 {
			msg = msg[:160]
		}
		if msg == "" {
			msg = "fetch failed"
		}
		return fail(msg)
	}
	return map[string]any{"ok": true}
}

// ---------- the two commands that delete ----------

// firstLine trims git's answer to something that fits in a caption.
func firstLine(out []byte, fallback string) string {
	msg := strings.TrimSpace(string(out))
	if i := strings.IndexByte(msg, '\n'); i >= 0 {
		msg = msg[:i]
	}
	if len(msg) > 160 {
		msg = msg[:160]
	}
	if msg == "" {
		return fallback
	}
	return msg
}

// gitBranchDelete removes a local branch. Without force git itself refuses a
// branch whose commits are not merged anywhere; the page then asks again.
// The current branch is never deleted.
func gitBranchDelete(dir, name string, force bool) map[string]any {
	if !refRe.MatchString(name) {
		return fail("bad branch name")
	}
	if _, err := git(dir, "rev-parse", "--verify", "--quiet", "refs/heads/"+name); err != nil {
		return fail("no such local branch")
	}
	if cur, _ := gitBranch(dir); cur == name {
		return fail("this is the current branch")
	}
	flag := "-d"
	if force {
		flag = "-D"
	}
	ctx, cancel := context.WithTimeout(context.Background(), 10*time.Second)
	defer cancel()
	cmd := exec.CommandContext(ctx, "git", "-C", dir, "branch", flag, "--", name)
	cmd.Env = append(os.Environ(), "LC_ALL=C")
	if out, err := cmd.CombinedOutput(); err != nil {
		if strings.Contains(string(out), "not fully merged") {
			return fail("not merged")
		}
		return fail(firstLine(out, "could not delete the branch"))
	}
	return map[string]any{"ok": true}
}

// gitRemoteDelete removes the remote counterpart of a local branch from the
// server (git push <remote> --delete <branch>). main and master are refused.
// Like fetch, it never asks for a password.
func gitRemoteDelete(dir, name string) map[string]any {
	if !refRe.MatchString(name) {
		return fail("bad branch name")
	}
	out, err := git(dir, "for-each-ref", "--format=%(upstream:remotename)%1f%(upstream:remoteref)", "refs/heads/"+name)
	if err != nil {
		return fail("no such local branch")
	}
	f := strings.Split(strings.TrimSpace(string(out)), "\x1f")
	remote, branch := "", ""
	if len(f) == 2 && f[0] != "" && f[1] != "" {
		remote, branch = f[0], strings.TrimPrefix(f[1], "refs/heads/")
	} else if _, err := git(dir, "rev-parse", "--verify", "--quiet", "refs/remotes/origin/"+name); err == nil {
		remote, branch = "origin", name
	}
	if remote == "" || !refRe.MatchString(remote) || !refRe.MatchString(branch) {
		return fail("no remote branch")
	}
	if branch == "main" || branch == "master" {
		return fail("protected branch")
	}
	ctx, cancel := context.WithTimeout(context.Background(), 45*time.Second)
	defer cancel()
	cmd := exec.CommandContext(ctx, "git", "-C", dir, "push", remote, "--delete", branch)
	cmd.Env = append(os.Environ(), "GIT_TERMINAL_PROMPT=0", "LC_ALL=C")
	if os.Getenv("GIT_SSH_COMMAND") == "" {
		cmd.Env = append(cmd.Env, "GIT_SSH_COMMAND=ssh -oBatchMode=yes")
	}
	res, err := cmd.CombinedOutput()
	if ctx.Err() != nil {
		return fail("push timed out")
	}
	if err != nil {
		if strings.Contains(string(res), "remote ref does not exist") { // already gone on the server: forget our stale copy
			_, _ = git(dir, "update-ref", "-d", "refs/remotes/"+remote+"/"+branch)
			return map[string]any{"ok": true, "deleted": remote + "/" + branch}
		}
		return fail(firstLine(res, "could not delete on the remote"))
	}
	return map[string]any{"ok": true, "deleted": remote + "/" + branch}
}

var hashRe = regexp.MustCompile(`^[0-9a-f]{7,40}$`)

// workTree stands for "what is changed right now and not committed yet" where a commit hash is expected.
const workTree = "WORKTREE"

const (
	maxRemotes = 15 // remote branches listed: the most recently updated ones
	graphDays  = 14 // branches touched within this many days are drawn in the graph
)

var refRe = regexp.MustCompile(`^[\w][\w./@+-]*$`)

// gitLog returns every local branch, the most recently updated remote
// branches, and a commit graph. Which graph depends on extra: empty is the
// current branch, a branch name is that branch, "*" is every branch touched
// lately drawn together. A local branch always comes with its upstream, so
// commits waiting on the remote are visible.
func gitLog(dir, extra string) map[string]any {
	st := gitStatus(dir)
	if st == nil {
		return fail("not a repository")
	}
	cur, _ := st["branch"].(string)
	const format = "--format=%(refname:short)%1f%(objectname)%1f%(committerdate:unix)%1f%(upstream:track,nobracket)%1f%(upstream:short)"
	fresh := time.Now().Add(-graphDays * 24 * time.Hour).Unix()
	args := []string{"log", "--date-order", "-n", "200", "--format=%H%x1f%P%x1f%an%x1f%ct%x1f%s%x1f%D%x1e"}
	all := extra == "*"                // every recent branch in one graph; otherwise the graph of one branch
	withUpstream := func(ref string) { // a branch and what is waiting for it on the remote
		args = append(args, ref)
		if _, err := git(dir, "rev-parse", "--verify", "--quiet", ref+"@{upstream}"); err == nil {
			args = append(args, ref+"@{upstream}")
		}
	}
	scope := ""
	if all || extra == "" {
		withUpstream("HEAD")
	}
	read := func(ns string, more ...string) []map[string]any {
		list := []map[string]any{}
		out, _ := git(dir, append([]string{"for-each-ref", ns, format}, more...)...)
		for _, ln := range strings.Split(strings.TrimSpace(string(out)), "\n") {
			f := strings.Split(ln, "\x1f")
			if len(f) < 4 || f[0] == "" || strings.HasSuffix(f[0], "/HEAD") || (ns == "refs/remotes" && !strings.Contains(f[0], "/")) {
				continue
			}
			tip, _ := strconv.ParseInt(f[2], 10, 64)
			var ahead, behind int
			for _, part := range strings.Split(f[3], ", ") {
				fmt.Sscanf(part, "ahead %d", &ahead)
				fmt.Sscanf(part, "behind %d", &behind)
			}
			up := ""
			if len(f) > 4 && !strings.Contains(f[3], "gone") {
				up = f[4] // the remote branch this one is tied to, if it still exists
			}
			list = append(list, map[string]any{"n": f[0], "h": f[1], "tip": tip, "ahead": ahead, "behind": behind, "cur": ns == "refs/heads" && f[0] == cur, "remote": ns == "refs/remotes", "up": up})
		}
		return list
	}
	locals := read("refs/heads") // all of them
	sort.SliceStable(locals, func(i, j int) bool {
		if ci, cj := locals[i]["cur"].(bool), locals[j]["cur"].(bool); ci != cj {
			return ci
		}
		return locals[i]["tip"].(int64) > locals[j]["tip"].(int64)
	})
	remotes := read("refs/remotes", "--sort=-committerdate") // newest first: a new one pushes the oldest out
	known := map[string]bool{}
	for _, b := range remotes {
		known[b["n"].(string)] = true
	}
	for _, b := range locals { // not tied to anything, but a branch of the same name sits on origin
		if b["up"] == "" && known["origin/"+b["n"].(string)] {
			b["up"] = "origin/" + b["n"].(string)
		}
	}
	if len(remotes) > maxRemotes {
		remotes = remotes[:maxRemotes]
	}
	if all {
		for _, b := range append(append([]map[string]any{}, locals...), remotes...) {
			if b["tip"].(int64) >= fresh {
				ns := "refs/heads/"
				if b["remote"].(bool) {
					ns = "refs/remotes/"
				}
				args = append(args, ns+b["n"].(string))
			}
		}
	} else if extra != "" && refRe.MatchString(extra) {
		if _, err := git(dir, "rev-parse", "--verify", "--quiet", "refs/heads/"+extra); err == nil {
			withUpstream("refs/heads/" + extra)
			scope = extra
		} else if _, err := git(dir, "rev-parse", "--verify", "--quiet", "refs/remotes/"+extra); err == nil {
			args = append(args, "refs/remotes/"+extra)
			scope = extra
		}
	}
	if !all && scope == "" && extra != "" { // the asked branch is gone: fall back to the current one
		withUpstream("HEAD")
	}
	commits := []map[string]any{}
	if out, err := git(dir, args...); err == nil {
		for _, rec := range strings.Split(string(out), "\x1e") {
			f := strings.Split(strings.TrimLeft(rec, "\n"), "\x1f")
			if len(f) < 6 {
				continue
			}
			t, _ := strconv.ParseInt(f[3], 10, 64)
			commits = append(commits, map[string]any{"h": f[0], "p": strings.Fields(f[1]), "a": f[2], "t": t, "s": f[4], "d": f[5]})
		}
	}
	prefix := "" // where the opened folder sits inside the repository: git speaks in paths from the repository top
	if out, err := git(dir, "rev-parse", "--show-prefix"); err == nil {
		prefix = strings.TrimSpace(string(out))
	}
	head := ""
	if out, err := git(dir, "rev-parse", "--verify", "--quiet", "HEAD"); err == nil {
		head = strings.TrimSpace(string(out))
	}
	fl, _ := st["flags"].(string)
	dirty := strings.Trim(fl, "$") != "" // something differs from the last commit, or there is none yet (a stash alone does not count)
	return map[string]any{"ok": true, "head": head, "dirty": dirty, "prefix": prefix, "branch": cur, "branches": locals, "remotes": remotes, "maxRemotes": maxRemotes, "commits": commits, "flags": st["flags"], "all": all, "scope": scope}
}

// diffBase picks what a commit is compared with: its first parent, or nothing
// for the very first commit.
func diffBase(dir, hash string) string {
	if out, err := git(dir, "rev-parse", "--verify", "--quiet", hash+"^1"); err == nil {
		return strings.TrimSpace(string(out))
	}
	return ""
}

// gitShow lists the files a commit changed, with added and removed line counts.
func gitShow(dir, hash string) map[string]any {
	if hash == workTree {
		return gitShowWorkTree(dir)
	}
	if !hashRe.MatchString(hash) {
		return fail("bad hash")
	}
	meta, err := git(dir, "show", "-s", "--format=%an%x1f%ct%x1f%B", hash)
	if err != nil {
		return fail("commit not found")
	}
	m := strings.SplitN(string(meta), "\x1f", 3)
	var ns, nu []byte
	if base := diffBase(dir, hash); base != "" {
		ns, _ = git(dir, "diff", "-z", "-M", "--name-status", base, hash)
		nu, _ = git(dir, "diff", "-z", "-M", "--numstat", base, hash)
	} else {
		ns, _ = git(dir, "show", "-z", "--format=", "-M", "--name-status", hash)
		nu, _ = git(dir, "show", "-z", "--format=", "-M", "--numstat", hash)
	}
	res := map[string]any{"ok": true, "files": nameStatus(ns, nu, true)}
	if len(m) == 3 {
		t, _ := strconv.ParseInt(m[1], 10, 64)
		res["a"], res["t"], res["msg"] = m[0], t, strings.TrimSpace(m[2])
	}
	return res
}

// nameStatus turns `git diff -z --name-status` and `-z --numstat` output into
// file entries. With -z git prints names as they are, NUL-terminated, instead
// of quoting the ones with a quote, a tab or a newline in them. A rename then
// takes several fields: "R100", old, new in --name-status and "add\tdel\t",
// old, new in --numstat. from adds the old name of a renamed file to its entry.
func nameStatus(ns, nu []byte, from bool) []map[string]any {
	type count struct{ add, del int }
	counts := map[string]count{} // by the (new) path
	nums := strings.Split(string(nu), "\x00")
	for i := 0; i < len(nums); i++ {
		n := strings.SplitN(nums[i], "\t", 3)
		if len(n) < 3 {
			continue
		}
		path := n[2]
		if path == "" { // a rename: the old and the new name follow as fields of their own
			if i+2 >= len(nums) {
				break
			}
			path = nums[i+2]
			i += 2
		}
		c := count{-1, -1} // "-" for a binary file
		if a, err := strconv.Atoi(n[0]); err == nil {
			c.add = a
		}
		if d, err := strconv.Atoi(n[1]); err == nil {
			c.del = d
		}
		counts[path] = c
	}
	files := []map[string]any{}
	names := strings.Split(string(ns), "\x00")
	for i := 0; i+1 < len(names) && len(files) < 400; i += 2 {
		k, old := names[i], ""
		if k == "" {
			break
		}
		if k[0] == 'R' || k[0] == 'C' { // status, old name, new name
			if i+2 >= len(names) {
				break
			}
			old = names[i+1]
			i++
		}
		file := map[string]any{"k": k[:1], "path": names[i+1], "add": -1, "del": -1}
		if from && old != "" {
			file["from"] = old
		}
		if c, ok := counts[names[i+1]]; ok {
			file["add"], file["del"] = c.add, c.del
		}
		files = append(files, file)
	}
	return files
}

// workBase is what the working tree is compared with: the last commit, or
// git's empty tree while the repository has no commit yet (HEAD names nothing
// then and `git diff HEAD` fails). The id of the empty tree is asked from git,
// since it depends on the hash the repository uses.
func workBase(dir string) string {
	if _, err := git(dir, "rev-parse", "--verify", "--quiet", "HEAD^{commit}"); err == nil {
		return "HEAD"
	}
	// no input at all (the null device, on every system) hashes to the empty tree
	if out, err := git(dir, "hash-object", "-t", "tree", "--stdin"); err == nil && len(bytes.TrimSpace(out)) > 0 {
		return strings.TrimSpace(string(out))
	}
	return "HEAD"
}

// gitShowWorkTree lists what differs from the last commit right now: staged
// and unstaged changes together, plus new files git does not track yet.
func gitShowWorkTree(dir string) map[string]any {
	base := workBase(dir)
	ns, err := git(dir, "diff", "-z", "-M", "--name-status", base)
	if err != nil {
		return fail("commit not found")
	}
	nu, _ := git(dir, "diff", "-z", "-M", "--numstat", base)
	files := nameStatus(ns, nu, false)
	// ":/" lists from the top of the repository, like the diff above does, not
	// from the opened folder; --full-name keeps the paths relative to the top
	if out, err := git(dir, "ls-files", "-z", "--others", "--exclude-standard", "--full-name", "--", ":/"); err == nil {
		for _, p := range strings.Split(string(out), "\x00") {
			if p != "" && len(files) < 400 {
				files = append(files, map[string]any{"k": "A", "path": p, "add": -1, "del": -1, "new": true})
			}
		}
	}
	return map[string]any{"ok": true, "files": files, "a": "", "t": time.Now().Unix(), "msg": "Незакоммиченные изменения"}
}

// gitDiffWorkTree is the patch of one file against the last commit. A file git
// does not track yet is shown whole, as added.
func gitDiffWorkTree(dir, path string) map[string]any {
	out, err := git(dir, "diff", "-M", "--unified=3", workBase(dir), "--", ":(top,literal)"+path)
	if err != nil {
		return fail("cannot read the diff")
	}
	if len(bytes.TrimSpace(out)) == 0 { // untracked: there is nothing to compare with
		top, err := git(dir, "rev-parse", "--show-toplevel")
		if err != nil {
			return fail("cannot read the diff")
		}
		// Only a file git itself lists as new is read from disk: an unchanged
		// file has no patch, and a path that leads out of the repository
		// ("../x", a link) must not be read at all.
		if nu, err := git(dir, "ls-files", "--others", "--exclude-standard", "--", ":(top,literal)"+path); err != nil || len(bytes.TrimSpace(nu)) == 0 {
			return map[string]any{"ok": true, "patch": ""}
		}
		full := filepath.Join(strings.TrimSpace(string(top)), filepath.FromSlash(path))
		st, err := os.Lstat(full)
		if err == nil && st.Mode()&os.ModeSymlink != 0 {
			// a link is shown the way git stores it, as the path it points
			// at: what is behind it is never read
			to, err := os.Readlink(full)
			if err != nil {
				return map[string]any{"ok": true, "patch": ""}
			}
			return map[string]any{"ok": true, "patch": strings.ToValidUTF8("@@ -0,0 +1,1 @@\n+"+to+"\n", "?"), "cut": false}
		}
		if err != nil || !st.Mode().IsRegular() || st.Size() == 0 { // an empty file has no lines to show
			return map[string]any{"ok": true, "patch": ""}
		}
		if st.Size() > maxFile {
			return map[string]any{"ok": true, "patch": "Binary files differ"}
		}
		b, err := os.ReadFile(full)
		if err != nil || bytes.IndexByte(b, 0) >= 0 {
			return map[string]any{"ok": true, "patch": "Binary files differ"}
		}
		lines := strings.Split(strings.TrimSuffix(strings.ReplaceAll(string(b), "\r\n", "\n"), "\n"), "\n")
		var sb strings.Builder
		fmt.Fprintf(&sb, "@@ -0,0 +1,%d @@\n", len(lines))
		for _, l := range lines {
			sb.WriteString("+" + l + "\n")
		}
		out = []byte(sb.String())
	}
	cut := false
	if len(out) > 300<<10 {
		out, cut = out[:300<<10], true
	}
	return map[string]any{"ok": true, "patch": strings.ToValidUTF8(string(out), "?"), "cut": cut}
}

// gitDiff returns the patch of one file in one commit.
func gitDiff(dir, hash, path string) map[string]any {
	if hash == workTree && path != "" && !strings.ContainsRune(path, 0) {
		return gitDiffWorkTree(dir, path)
	}
	if !hashRe.MatchString(hash) || path == "" || strings.ContainsRune(path, 0) {
		return fail("bad request")
	}
	// git reports paths from the top of the repository, but reads a plain path as relative to the opened folder:
	// say so explicitly, and take the name literally (no wildcards)
	spec := ":(top,literal)" + path
	var out []byte
	var err error
	if base := diffBase(dir, hash); base != "" {
		out, err = git(dir, "diff", "-M", "--unified=3", base, hash, "--", spec)
	} else {
		out, err = git(dir, "show", "--format=", "-M", "--unified=3", hash, "--", spec)
	}
	if err != nil {
		return fail("cannot read the diff")
	}
	cut := false
	if len(out) > 300<<10 {
		out, cut = out[:300<<10], true
	}
	if !utf8.Valid(out) {
		out = []byte(strings.ToValidUTF8(string(out), "?"))
	}
	return map[string]any{"ok": true, "patch": string(out), "cut": cut}
}

// gitStatus asks git itself for the state of the working tree and folds it
// into the same marks a shell prompt shows: = conflicts, $ stash, ✘ deleted,
// » renamed, ! modified, + staged, ? untracked, plus commits ahead and behind
// the upstream as of the last fetch. It only reads: no fetch, no index lock.
// nil when the folder is not a repository or git is not installed.
func gitStatus(dir string) map[string]any {
	run := func(args ...string) ([]byte, error) {
		ctx, cancel := context.WithTimeout(context.Background(), 3*time.Second)
		defer cancel()
		cmd := exec.CommandContext(ctx, "git", append([]string{"-C", dir, "--no-optional-locks"}, args...)...)
		cmd.Env = append(os.Environ(), "GIT_OPTIONAL_LOCKS=0", "LC_ALL=C")
		return cmd.Output()
	}
	out, err := run("status", "--porcelain=v2", "--branch")
	if err != nil {
		return nil
	}
	var branch, oid string
	var ahead, behind int
	var conflict, deleted, renamed, modified, staged, untracked bool
	for _, ln := range strings.Split(string(out), "\n") {
		switch {
		case strings.HasPrefix(ln, "# branch.head "):
			branch = ln[len("# branch.head "):]
		case strings.HasPrefix(ln, "# branch.oid "):
			oid = ln[len("# branch.oid "):]
		case strings.HasPrefix(ln, "# branch.ab "):
			fmt.Sscanf(ln[len("# branch.ab "):], "+%d -%d", &ahead, &behind)
		case strings.HasPrefix(ln, "u "):
			conflict = true
		case strings.HasPrefix(ln, "? "):
			untracked = true
		case (strings.HasPrefix(ln, "1 ") || strings.HasPrefix(ln, "2 ")) && len(ln) > 3:
			x, y := ln[2], ln[3]
			if ln[0] == '2' {
				renamed = true
			}
			if x != '.' {
				staged = true
			}
			if y == 'M' || y == 'T' {
				modified = true
			}
			if x == 'D' || y == 'D' {
				deleted = true
			}
		}
	}
	detached := branch == "(detached)"
	if detached {
		branch = oid
		if len(branch) > 7 {
			branch = branch[:7]
		}
	}
	_, stashErr := run("rev-parse", "--verify", "--quiet", "refs/stash")
	flags := ""
	for _, f := range []struct {
		on bool
		c  string
	}{{conflict, "="}, {stashErr == nil, "$"}, {deleted, "✘"}, {renamed, "»"}, {modified, "!"}, {staged, "+"}, {untracked, "?"}} {
		if f.on {
			flags += f.c
		}
	}
	return map[string]any{"branch": branch, "detached": detached, "flags": flags, "ahead": ahead, "behind": behind}
}

func (s *server) tree() ([]string, bool) {
	root := s.rootDir()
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
func (s *server) resolve(rel string) (string, error) { return resolveIn(s.rootDir(), rel) }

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
	c.watch[r.Path] = mtimeMs(st)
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
	c.watch[r.Path] = mtimeMs(st)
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
		paths := make([]string, 0, len(c.watch))
		for p := range c.watch {
			paths = append(paths, p)
		}
		c.mu.Unlock()
		for _, rel := range paths {
			p, err := s.resolve(rel)
			if err != nil {
				continue
			}
			st, err := os.Stat(p)
			c.mu.Lock()
			known, still := c.watch[rel]
			var ev map[string]any
			switch {
			case !still:
			case err != nil:
				delete(c.watch, rel)
				ev = map[string]any{"ev": "gone", "path": rel}
			case mtimeMs(st) != known:
				c.watch[rel] = mtimeMs(st)
				ev = map[string]any{"ev": "changed", "path": rel, "mtime": mtimeMs(st)}
			}
			c.mu.Unlock()
			if ev != nil && c.push(ev) != nil {
				return
			}
		}
	}
}
