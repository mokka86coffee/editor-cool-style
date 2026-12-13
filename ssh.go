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
	"os"
	"os/exec"
	"path/filepath"
	"strings"
)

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
