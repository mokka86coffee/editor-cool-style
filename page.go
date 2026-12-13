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
	"strings"
	"sync"
)

// The editor's page: index.html holds the markup and names its style sheets
// (web/css) and scripts (web/js) in the order they apply.
//
//go:embed web/index.html web/css web/js
var webFS embed.FS

//go:embed web/git.html
var gitHTML []byte

// page returns the page to serve and a short stamp of its contents. When
// Beacon's own source folder is known (srcDir), web/ is read from there on
// every request, so an updated page only needs a refresh of the tab; else the
// embedded copy is served. Every style
// sheet and script that index.html names is put in place of its tag, so the
// browser gets one document and the stamp covers every part. A part that
// cannot be read is logged once and replaced by a script that says so in the
// browser console.
func page() ([]byte, string) {
	var src fs.FS
	var b []byte
	if d := srcDir(); d != "" {
		src = os.DirFS(filepath.Join(d, "web"))
		b, _ = fs.ReadFile(src, "index.html")
	}
	if !bytes.Contains(b, []byte("__BEACON_PAGE__")) {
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

// srcDir is Beacon's own source folder on disk, found once at start, or ""
// when there is none: then the page, the git screen and the Live scripts are
// the copies embedded in the program. It is the only place that decides
// whether any of them is read from disk.
var srcDir = sync.OnceValue(func() string {
	exe, _ := os.Executable()
	d := sourceDir(exe, os.Getenv("BEACON_DEV"))
	if d != "" {
		log.Printf("page, git screen and Live scripts are read from %s", d)
	}
	return d
})

// sourceDir answers where Beacon's sources are: the folder named by BEACON_DEV
// if it is Beacon's source folder (nothing otherwise), or else the folder of
// the executable or one of its three nearest parents that is. The current
// working folder is never looked at: a project that happens to hold web/ or
// live/ is never served or run as Beacon's own.
func sourceDir(exe, dev string) string {
	if dev != "" {
		if d, err := filepath.Abs(dev); err == nil && isSourceDir(d) {
			return d
		}
		log.Printf("BEACON_DEV=%s is not Beacon's source folder: the embedded page is used", dev)
		return ""
	}
	if exe == "" {
		return ""
	}
	if r, err := filepath.EvalSymlinks(exe); err == nil {
		exe = r
	}
	d := filepath.Dir(exe)
	for i := 0; i < 4; i++ {
		if isSourceDir(d) {
			return d
		}
		up := filepath.Dir(d)
		if up == d {
			break
		}
		d = up
	}
	return ""
}

// isSourceDir: all of Beacon's own marks are there together: go.mod of the
// module beacon, main.go, web/index.html with the page stamp, web/git.html,
// live/driver.js and live/runtime.js.
func isSourceDir(d string) bool {
	mod, err := os.ReadFile(filepath.Join(d, "go.mod"))
	if err != nil {
		return false
	}
	named := false
	for _, l := range strings.Split(string(mod), "\n") {
		if strings.TrimSpace(l) == "module beacon" {
			named = true
		}
	}
	idx, err := os.ReadFile(filepath.Join(d, "web", "index.html"))
	if !named || err != nil || !bytes.Contains(idx, []byte("__BEACON_PAGE__")) {
		return false
	}
	for _, f := range []string{"main.go", "web/git.html", "live/driver.js", "live/runtime.js"} {
		if st, err := os.Stat(filepath.Join(d, filepath.FromSlash(f))); err != nil || !st.Mode().IsRegular() {
			return false
		}
	}
	return true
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
		if dir := srcDir(); dir != "" {
			if d, err := os.ReadFile(filepath.Join(dir, "web", "git.html")); err == nil && bytes.Contains(d, []byte("beacon-close-git")) {
				b = d
			}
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
