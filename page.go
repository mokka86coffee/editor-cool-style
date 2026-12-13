// The page: the embedded editor and git screen, how the page is put together, and who may load it.
package main

import (
	"bytes"
	"crypto/sha1"
	"embed"
	"encoding/hex"
	"io/fs"
	"log"
	"net/http"
	"os"
	"path/filepath"
	"regexp"
	"sync"
)

// The editor's page: index.html holds the markup and names its style sheets
// (web/css) and scripts (web/js) in the order they apply.
//
//go:embed web/index.html web/css web/js
var webFS embed.FS

//go:embed web/git.html
var gitHTML []byte

// page returns the page to serve and a short stamp of its contents. When the
// program runs from its own folder (go run .), web/ is read from disk on every
// request, so an updated page only needs a refresh of the tab. Every style
// sheet and script that index.html names is put in place of its tag, so the
// browser gets one document and the stamp covers every part. A part that
// cannot be read is logged once and replaced by a script that says so in the
// browser console.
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
			name, open, end = string(m[2]), "<script>\n", "\n//# sourceURL="+string(m[2])+"\n</script>"
		}
		d, err := fs.ReadFile(src, name)
		if err != nil {
			if _, seen := pageMissing.LoadOrStore(name, true); !seen {
				log.Printf("page: part %s: %v", name, err)
			}
			return []byte(`<script>console.error("beacon: missing part ` + name + `")</script>`)
		}
		return append(append([]byte(open), d...), end...)
	})
	sum := sha1.Sum(b)
	stamp := hex.EncodeToString(sum[:4])
	return bytes.ReplaceAll(b, []byte("__BEACON_PAGE__"), []byte(stamp)), stamp
}

// pageMissing remembers the parts page could not read, so each is logged once.
var pageMissing sync.Map

// pagePart matches a tag of index.html that names one of the page's own files.
var pagePart = regexp.MustCompile(`<link rel="stylesheet" href="(css/[a-z0-9/-]+\.css)">|<script src="(js/[a-z0-9/-]+\.js)"></script>`)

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
