// Beacon: a tiny local server for the Beacon editor page.
//
//	beacon [flags] [folder]
//
// It serves one page on 127.0.0.1 and talks to it over a WebSocket: list the
// folder, read a file, write a file, tell the page when a file changes on disk.
// Standard library only.
package main

import (
	"crypto/rand"
	"encoding/hex"
	"flag"
	"fmt"
	"log"
	"net"
	"net/http"
	"os"
	"path/filepath"
)

// serverVer grows when the page needs something new from the server.
const serverVer = 58

const (
	maxFile  = 4 << 20  // largest file the page may open
	maxFrame = 16 << 20 // largest websocket message accepted
	maxTree  = 30000    // files listed at most
)

func main() {
	if len(os.Args) > 2 && os.Args[1] == "git-editor" { // git called us for the commit message
		os.Exit(beaconEditor(os.Args[2]))
	}
	if len(os.Args) == 2 && os.Args[1] == "guard" && os.Getenv("BEACON_GUARD") == "1" { // started by the server: see guard.go
		os.Exit(guardMain())
	}
	if len(os.Args) > 1 && os.Args[1] == "ssh" {
		sshMain(os.Args[2:])
		return
	}
	port := flag.Int("port", 4777, "port to listen on (0 = any free port)")
	_ = flag.Bool("no-open", false, "accepted and ignored: the browser is never opened, the link is only printed")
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
	// The user's shell is asked for its PATH in the background at start, so
	// that the first Live run and the first git hook find it ready (both wait
	// for the rest of the asking if it is not over yet).
	go shellPath()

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
	buf, key := make([]byte, 16), make([]byte, 16)
	if _, err := rand.Read(buf); err != nil {
		log.Fatalf("beacon: %v", err)
	}
	if _, err := rand.Read(key); err != nil {
		log.Fatalf("beacon: %v", err)
	}
	home, _ := os.UserHomeDir()
	if h, err := filepath.EvalSymlinks(home); err == nil {
		home = h
	}
	s := &server{root: root, roots: map[string]bool{root: true}, home: home, token: hex.EncodeToString(buf), key: hex.EncodeToString(key), label: *label, jar: fmt.Sprintf("beacon%d", p),
		hosts: map[string]bool{fmt.Sprintf("127.0.0.1:%d", p): true, fmt.Sprintf("localhost:%d", p): true}}
	if *remote {
		remoteSetup(s)
	}
	shellClean(s.tmp)

	// The browser is never opened from here: the link is only printed, and its
	// key lets in one browser once (see spendKey).
	url := fmt.Sprintf("http://127.0.0.1:%d/?t=%s", p, s.key)
	if *remote { // for the local beacon ssh only, which keeps it to itself: it answers the page's tasks and meetings (sshFront)
		fmt.Printf("token:  %s\n", s.token)
	}
	fmt.Printf("beacon: %s\nopen:   %s\n", root, url)
	if *remote { // the far end of 'beacon ssh': the owner sees this line on their own machine
		fmt.Println("        the link works once, in one browser; another browser needs 'beacon ssh' run again")
	} else {
		fmt.Println("        the link works once, in one browser; another browser needs a restart of beacon")
	}
	log.Printf("beacon: %v", http.Serve(ln, s))
	shutdown(1)
}
