// The server's state and the one-tab session: who may talk to the server, and the opened folder.
package main

import (
	"crypto/rand"
	"encoding/hex"
	"errors"
	"os"
	"path/filepath"
	"strings"
	"sync"
	"time"
)

type server struct {
	mu    sync.RWMutex
	root  string          // absolute, symlinks resolved; the page may switch it to another folder under home, or back to one in roots even outside home
	roots map[string]bool // every folder that has been root during this run, by real path: a tab may put the server back into its own even outside home
	home  string          // the user's home folder: the widest area a folder may be picked from
	token string          // the cookie's value: lets a browser in for the life of this process
	keyMu sync.Mutex
	key   string // the one-time key of the printed link; "" once a browser has spent it
	jar   string // the cookie's name, one per port: two servers on one machine must not sign each other out
	hosts map[string]bool
	label string // set when this server runs on another machine: the name it was reached by
	far   bool   // the far end of 'beacon ssh': keeps no tasks, meetings, settings, coins or requests, they stay where beacon ssh runs (kept.go)
	tmp   string // where a file is written before it replaces the real one; "" = next to that file

	ses      sync.Mutex
	sesID    string         // the page load that holds the session: one editor tab per server, because the opened folder is shared
	sesConns map[*conn]bool // its open sockets: the page's own and the one of its git frame

	repo  repoState // the state of the opened repository (repo.go)
	watch watcher   // the open files and the .git folder (watch.go)
}

// bootStamp names this run of the server: random, made once at start-up and sent in hello. A tab remembers the stamp of its first hello
// and sends it back in every later one; a tab that shows another stamp is from an earlier run (the server was started again, maybe in
// another folder, and the new link refreshed the cookie of that tab too) and is not let into the session: hello answers it and nothing more.
var bootStamp = func() string { b := make([]byte, 8); _, _ = rand.Read(b); return hex.EncodeToString(b) }()

// errNoSession answers every command but hello from a socket outside the current session.
const errNoSession = "not in session"

// errFolder answers a command that works in the folder (inFolder in ops.go) and whose page has another folder open than the server.
const errFolder = "folder changed"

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
	s.watchKick(0) // its files are not watched any more (watch.go)
	s.goLeave(c)
}

func (s *server) inSession(c *conn) bool {
	s.ses.Lock()
	defer s.ses.Unlock()
	return s.sesConns[c]
}

// sessionConns are the open sockets of the session.
func (s *server) sessionConns() []*conn {
	s.ses.Lock()
	defer s.ses.Unlock()
	l := make([]*conn, 0, len(s.sesConns))
	for c := range s.sesConns {
		l = append(l, c)
	}
	return l
}

// evict ends a socket whose session moved to another tab: one last event that
// says so, then everything it was running is stopped and the socket is closed.
func (c *conn) evict() {
	c.lastWrites(2 * time.Second) // a frozen tab must not hold up the one taking over
	_ = c.send(map[string]any{"ev": "session", "k": "moved"})
	c.stopLive()
	c.stopFmt()
	c.stopReq()
	c.stopTerm()
	go c.closeShell() // the new tab does not wait for it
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
// folder, and refuses anything outside the home folder. With back it also
// accepts a folder outside home that has been this server's root during this
// run, by whatever path leads to it: the folder the server was started in may
// be anywhere, and a tab that works there has to be able to return to it.
// display(x) of such a folder is its absolute path, so folder(display(x), true) == x.
func (s *server) folder(p string, back bool) (string, error) {
	tilde := p == "" || p == "~" || strings.HasPrefix(p, "~/")
	switch {
	case tilde && s.home == "":
		return "", errors.New("no home folder")
	case tilde:
		if strings.HasPrefix(p, "~/") {
			p = filepath.Join(s.home, filepath.FromSlash(p[2:]))
		} else {
			p = s.home
		}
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
	if back {
		s.mu.RLock()
		was := s.roots[real]
		s.mu.RUnlock()
		if was {
			return real, nil
		}
	}
	if s.home == "" {
		return "", errors.New("no home folder")
	}
	if r, err := filepath.Rel(s.home, real); err != nil || r == ".." || strings.HasPrefix(r, ".."+string(filepath.Separator)) {
		return "", errors.New("outside the home folder")
	}
	return real, nil
}
