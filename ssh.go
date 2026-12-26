// Remote mode: beacon ssh starts this server on another machine and reaches it through a tunnel.
package main

import (
	"bufio"
	"crypto/sha1"
	"encoding/hex"
	"flag"
	"fmt"
	"io"
	"net"
	"net/http"
	"net/http/httputil"
	"net/url"
	"os"
	"os/exec"
	"path/filepath"
	"strconv"
	"strings"
	"sync"
)

// remoteSetup prepares a server started over ssh on another machine. It must
// leave nothing behind but its own files in ~/.beacon: it stops as soon as the
// ssh connection is gone (its standard input closes), keeps temporary files
// in its own folder in the home directory instead of the project, removes its
// commit folders on the way out, and at start clears out what older copies of
// itself left there. Its live-<stamp> folder stays on the way out: another
// server of the same build may be using it.
func remoteSetup(s *server) {
	s.far = true
	self, err := os.Executable()
	own := ""
	if err == nil {
		own = filepath.Dir(self)
		if tmp := filepath.Join(own, "tmp"); os.MkdirAll(tmp, 0o700) == nil {
			s.tmp = tmp
		}
	}
	atExit(func() { // registered before anything can call shutdown
		if s.tmp != "" {
			mine, _ := filepath.Glob(filepath.Join(s.tmp, commitPrefix+strconv.Itoa(os.Getpid())+"-*"))
			for _, d := range mine {
				_ = os.RemoveAll(d)
			}
		}
	})
	go func() {
		_, _ = io.Copy(io.Discard, os.Stdin)
		shutdown(0)
	}()
	if own == "" || !isHomeBeacon(own) { // cleaning only ever happens in ~/.beacon
		return
	}
	if old, err := os.ReadDir(s.tmp); err == nil && s.tmp != "" { // leftovers of a session that was cut off mid-save
		for _, e := range old {
			if !strings.HasPrefix(e.Name(), commitPrefix) { // commit folders: remoteClean
				_ = os.Remove(filepath.Join(s.tmp, e.Name()))
			}
		}
	}
	live, _, _ := liveEmbedded()
	remoteClean(own, s.tmp, live, pidAlive)
	if ents, err := os.ReadDir(own); err == nil {
		for _, e := range ents {
			if n := e.Name(); strings.HasPrefix(n, "beacon-") && n != filepath.Base(self) && !e.IsDir() {
				_ = os.Remove(filepath.Join(own, n)) // a copy that is still running cannot be removed; that is fine
			}
		}
	}
}

// isHomeBeacon tells whether dir is ~/.beacon.
func isHomeBeacon(dir string) bool {
	home, err := os.UserHomeDir()
	if err != nil {
		return false
	}
	a, err1 := filepath.EvalSymlinks(dir)
	b, err2 := filepath.EvalSymlinks(filepath.Join(home, ".beacon"))
	return err1 == nil && err2 == nil && a == b
}

// remoteClean removes what servers that are gone left in a remote server's
// folder: Live script folders (live-<stamp>) other than the one named live,
// and in tmp the commit folders (commitPrefix) whose server pid is not alive,
// or that carry no pid. Nothing without those prefixes is touched.
func remoteClean(own, tmp, live string, alive func(int) bool) {
	if ents, err := os.ReadDir(own); err == nil {
		for _, e := range ents {
			if n := e.Name(); e.IsDir() && strings.HasPrefix(n, "live-") && n != live {
				_ = os.RemoveAll(filepath.Join(own, n))
			}
		}
	}
	if tmp == "" {
		return
	}
	ents, err := os.ReadDir(tmp)
	if err != nil {
		return
	}
	for _, e := range ents {
		rest, ok := strings.CutPrefix(e.Name(), commitPrefix)
		if !ok || !e.IsDir() {
			continue
		}
		if p, _, hasPid := strings.Cut(rest, "-"); hasPid {
			if pid, err := strconv.Atoi(p); err == nil && pid > 0 && alive(pid) {
				continue
			}
		}
		_ = os.RemoveAll(filepath.Join(tmp, e.Name()))
	}
}

// ---------- beacon ssh: run the server on another machine and reach it through a tunnel ----------

// sshMain builds this program for the other machine, copies the one file into
// ~/.beacon there, starts it and forwards a local port to it. It uses the
// system ssh and scp, so keys, agents and ~/.ssh/config work as usual.
func sshMain(args []string) {
	fs := flag.NewFlagSet("ssh", flag.ExitOnError)
	_ = fs.Bool("no-open", false, "accepted and ignored: the browser is never opened, the link is only printed")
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
		shutdown(1)
	}
	if strings.HasPrefix(host, "-") || strings.ContainsAny(host, "\"' ") || strings.ContainsAny(rpath, "\"\n") {
		die("bad host or folder")
	}
	cwd, _ := os.Getwd()
	src := buildDir(srcDir(), cwd)
	if src == "" {
		die("Beacon's sources were not found: the server for the other machine is built from them. Build beacon inside its source folder (go build -o beacon .), set BEACON_DEV=<that folder> or run it from that folder")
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
	atExit(func() { _ = os.RemoveAll(tmp) }) // Ctrl+C or an error before the copy is done
	ext := ""
	if goos == "windows" {
		ext = ".exe"
	}
	built := filepath.Join(tmp, "beacon"+ext)
	build := exec.Command("go", "build", "-trimpath", "-o", built, ".")
	build.Dir = src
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
	_ = os.RemoveAll(tmp) // the build is on the other machine: nothing of it stays here

	sep := "/"
	if goos == "windows" {
		sep = "\\" // .beacon\name runs from both cmd and PowerShell
	}
	for attempt := 0; attempt < 4; attempt++ {
		l, err := net.Listen("tcp", "127.0.0.1:0") // the page's address: served by sshFront here for as long as the connection lasts
		if err != nil {
			die("%v", err)
		}
		port := l.Addr().(*net.TCPAddr).Port
		t, err := net.Listen("tcp", "127.0.0.1:0") // the tunnel's local end, behind sshFront
		if err != nil {
			die("%v", err)
		}
		tport := t.Addr().(*net.TCPAddr).Port
		t.Close()
		var tokMu sync.Mutex
		token := ""
		front := &http.Server{Handler: sshFront(port, host, &url.URL{Scheme: "http", Host: fmt.Sprintf("127.0.0.1:%d", tport)},
			func() string { tokMu.Lock(); defer tokMu.Unlock(); return token })}
		go func() { _ = front.Serve(l) }()
		command := fmt.Sprintf(".beacon%s%s -remote -no-open -strict-port -port %d -label \"%s\"", sep, name, port, host)
		if rpath != "" {
			command += fmt.Sprintf(" \"%s\"", rpath)
		}
		cmd := exec.Command("ssh", "-o", "ExitOnForwardFailure=yes", "-o", "ServerAliveInterval=15", "-o", "ServerAliveCountMax=3",
			"-L", fmt.Sprintf("127.0.0.1:%d:127.0.0.1:%d", tport, port), host, command)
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
			if v, ok := strings.CutPrefix(line, "token:"); ok { // the far server's cookie value: kept here, never printed
				tokMu.Lock()
				token = strings.TrimSpace(v)
				tokMu.Unlock()
				continue
			}
			if strings.Contains(line, "port busy") {
				busy = true
				continue
			}
			fmt.Println(line)
			if strings.HasPrefix(line, "open:") && !opened { // the link is only printed: its one-time key is left for the owner's browser
				opened = true
				fmt.Printf("beacon: connected to %s. Open the link above in the browser. Ctrl+C here disconnects and stops the server there.\n", host)
			}
		}
		_ = cmd.Wait()
		_ = stdin.Close()
		_ = front.Close()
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

// sshFront is what the page of 'beacon ssh' talks to on this machine, at 127.0.0.1:port: POST
// /tasks, /meets, /prefs, /coins and /reqs it answers itself (keptHTTP in kept.go), so the tasks stay on this machine under
// the key of host and the folder's name and the meetings, the settings, the positions of the coins and the requests are this machine's own; everything else, the socket included, goes on unchanged through the tunnel to
// the far server (far), with the page's own Host, so its checks and cookie stay as they are. token
// is the far server's cookie value ("" until it has printed it): the page's cookie is checked
// against it. When the tunnel is not there the page's connection is dropped, as with no server.
func sshFront(port int, host string, far *url.URL, token func() string) http.Handler {
	hosts := map[string]bool{fmt.Sprintf("127.0.0.1:%d", port): true, fmt.Sprintf("localhost:%d", port): true}
	jar := fmt.Sprintf("beacon%d", port)
	pass := &httputil.ReverseProxy{
		Rewrite:      func(r *httputil.ProxyRequest) { r.SetURL(far); r.Out.Host = r.In.Host },
		ErrorHandler: func(http.ResponseWriter, *http.Request, error) { panic(http.ErrAbortHandler) },
	}
	return http.HandlerFunc(func(w http.ResponseWriter, r *http.Request) {
		if r.URL.Path == "/tasks" || r.URL.Path == "/meets" || r.URL.Path == "/prefs" || r.URL.Path == "/coins" || r.URL.Path == "/reqs" {
			keptHTTP(w, r, hosts, jar, token(), host)
			return
		}
		pass.ServeHTTP(w, r)
	})
}

// buildDir answers which folder the server for the other machine is built
// from: src when it is set, else the working folder cwd if it is Beacon's own
// source folder (isSourceDir: go.mod names exactly the module beacon), else "".
// Only this build looks at the working folder; the page, the git screen and
// Live never do.
func buildDir(src, cwd string) string {
	if src != "" {
		return src
	}
	if cwd != "" && isSourceDir(cwd) {
		return cwd
	}
	return ""
}
