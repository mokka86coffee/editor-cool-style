// The page: the embedded editor and git screen, how the page is put together, and who may load it.
package main

import (
	"bytes"
	"crypto/sha1"
	"crypto/subtle"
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
// (web/css) and scripts (web/js) in the order they apply; web/fonts holds the
// font files that css/fonts.css names, served at /fonts/<name>.woff2; web/img
// holds the pictures of the scenes, served at /img/<theme>/<name>.webp.
//
//go:embed web/index.html web/css web/js web/fonts web/img
var webFS embed.FS

//go:embed web/git.html
var gitHTML []byte

// favicon is the tab's icon, the same as beacon.exe's; tools/winicon makes both.
//
//go:embed web/favicon.ico
var favicon []byte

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
	b = inlineParts(b, src)
	sum := sha1.Sum(b)
	stamp := hex.EncodeToString(sum[:4])
	return bytes.ReplaceAll(b, []byte("__BEACON_PAGE__"), []byte(stamp)), stamp
}

// inlineParts puts every style sheet and script that the document b names
// (pagePart) in place of its tag, read from src (the web folder).
func inlineParts(b []byte, src fs.FS) []byte {
	return pagePart.ReplaceAllFunc(b, func(tag []byte) []byte {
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
}

// gitPage is the git screen's document: web/git.html from the source folder
// when there is one (srcDir), else the embedded copy, with the style sheets it
// names (css/fonts.css) put in place as page does.
func gitPage() []byte {
	b := gitHTML
	src, _ := fs.Sub(webFS, "web")
	if dir := srcDir(); dir != "" {
		if d, err := os.ReadFile(filepath.Join(dir, "web", "git.html")); err == nil && bytes.Contains(d, []byte("beacon-close-git")) {
			b, src = d, os.DirFS(filepath.Join(dir, "web"))
		}
	}
	return inlineParts(b, src)
}

// fontName: the only names /fonts/ answers for; no folder, no other kind of file.
var fontName = regexp.MustCompile(`^[a-z0-9-]+\.woff2$`)

// fontFile is web/fonts/name from the source folder when there is one, else
// the embedded copy; nil when the name is not a font file Beacon has.
func fontFile(name string) []byte {
	if !fontName.MatchString(name) {
		return nil
	}
	return webFile("web/fonts/" + name)
}

// imgName: the only names /img/ answers for, a theme's folder and a picture in it.
var imgName = regexp.MustCompile(`^[a-z0-9-]+/[a-z0-9-]+\.webp$`)

// imgFile is web/img/name, found as fontFile finds a font; nil when the name
// is not a picture Beacon has.
func imgFile(name string) []byte {
	if !imgName.MatchString(name) {
		return nil
	}
	return webFile("web/img/" + name)
}

// webFile reads one of the page's own files (a checked name that starts with
// web/) from the source folder when there is one, else the embedded copy.
func webFile(name string) []byte {
	if dir := srcDir(); dir != "" {
		if d, err := os.ReadFile(filepath.Join(dir, filepath.FromSlash(name))); err == nil {
			return d
		}
	}
	d, _ := webFS.ReadFile(name)
	return d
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

// ServeHTTP lets in only requests addressed to this machine (right Host: no
// DNS rebinding) from a browser that holds this process's cookie. The cookie is
// given once, for the one-time key of the printed link (see spendKey), and is
// then good for the life of the process. Without it the page, /git and /ws
// answer 403, the same as a wrong or spent key; /fonts/, /img/ and other paths are 404.
func (s *server) ServeHTTP(w http.ResponseWriter, r *http.Request) {
	if !s.hosts[r.Host] {
		http.Error(w, "forbidden", http.StatusForbidden)
		return
	}
	authed := false
	if c, err := r.Cookie(s.jar); err == nil && subtle.ConstantTimeCompare([]byte(c.Value), []byte(s.token)) == 1 {
		authed = true
	}
	switch r.URL.Path {
	case "/":
		if t, ok := r.URL.Query()["t"]; ok { // the link: on success the address loses the key, so history and the address bar never keep it
			if !authed && !s.spendKey(r, t[0]) {
				http.Error(w, keyRefused, http.StatusForbidden)
				return
			}
			if !authed { // kept across a browser restart; the value itself dies with this process
				http.SetCookie(w, &http.Cookie{Name: s.jar, Value: s.token, Path: "/", MaxAge: 30 * 24 * 3600, HttpOnly: true, SameSite: http.SameSiteStrictMode})
			}
			http.Redirect(w, r, "/", http.StatusSeeOther)
			return
		}
		if !authed {
			http.Error(w, keyRefused, http.StatusForbidden)
			return
		}
		w.Header().Set("Content-Type", "text/html; charset=utf-8")
		w.Header().Set("Cache-Control", "no-store")
		w.Header().Set("Content-Security-Policy", frameOwn)
		b, _ := page()
		_, _ = w.Write(b)
	case "/git": // the git screen (for now a mock-up), shown by the editor in a frame
		if !authed {
			http.Error(w, "forbidden", http.StatusForbidden)
			return
		}
		w.Header().Set("Content-Type", "text/html; charset=utf-8")
		w.Header().Set("Cache-Control", "no-store")
		w.Header().Set("Content-Security-Policy", frameOwn)
		_, _ = w.Write(gitPage())
	case "/ws":
		if !authed || r.Header.Get("Origin") != "http://"+r.Host {
			http.Error(w, "forbidden", http.StatusForbidden)
			return
		}
		s.serveWS(w, r)
	case "/favicon.ico":
		if !authed { // as before the icon: other sites cannot tell by it that Beacon is here
			w.WriteHeader(http.StatusNoContent)
			return
		}
		w.Header().Set("Content-Type", "image/x-icon")
		w.Header().Set("Cache-Control", "public, max-age=86400")
		_, _ = w.Write(favicon)
	default:
		if name, ok := strings.CutPrefix(r.URL.Path, "/fonts/"); ok && authed { // the page's and the git screen's fonts (css/fonts.css)
			if d := fontFile(name); len(d) > 0 {
				w.Header().Set("Content-Type", "font/woff2")
				w.Header().Set("Cache-Control", "public, max-age=31536000, immutable")
				_, _ = w.Write(d)
				return
			}
		}
		if name, ok := strings.CutPrefix(r.URL.Path, "/img/"); ok && authed { // the pictures of the scenes (js/scene/pics.js)
			if d := imgFile(name); len(d) > 0 {
				w.Header().Set("Content-Type", "image/webp")
				w.Header().Set("Cache-Control", "public, max-age=31536000, immutable")
				_, _ = w.Write(d)
				return
			}
		}
		http.NotFound(w, r)
	}
}

// keyRefused is the whole answer (403, plain text) to a visit of the page
// without the cookie: a wrong key and a spent one read the same.
const keyRefused = "ссылка уже использована или неверна · для другого браузера перезапустите beacon и откройте новую ссылку"

// frameOwn: the page and the git screen may be put in a frame only by a page
// of this server (the editor shows /git in one).
const frameOwn = "frame-ancestors 'self'"

// spendKey answers whether t is the link's key and this request may spend it;
// it then is spent, so no later request gets in with it. Only a GET of the page
// that a browser makes to show it spends the key: not HEAD, not a prefetch or
// preview the browser makes on its own, not a frame, image or script. Of
// requests that race with the key, exactly one wins. A browser that already
// has the cookie is let in without spending it.
func (s *server) spendKey(r *http.Request, t string) bool {
	if r.Method != http.MethodGet || !pageVisit(r) {
		return false
	}
	s.keyMu.Lock()
	defer s.keyMu.Unlock()
	if s.key == "" || subtle.ConstantTimeCompare([]byte(t), []byte(s.key)) != 1 {
		return false
	}
	s.key = ""
	return true
}

// pageVisit: the request is not one a browser makes ahead of the person
// (prefetch, prerender, a preview) and, when the browser says what for, it is
// for showing a document.
func pageVisit(r *http.Request) bool {
	for _, h := range []string{"Sec-Purpose", "Purpose", "X-Purpose", "X-Moz"} {
		v := strings.ToLower(r.Header.Get(h))
		if strings.Contains(v, "prefetch") || strings.Contains(v, "prerender") || strings.Contains(v, "preview") {
			return false
		}
	}
	d := r.Header.Get("Sec-Fetch-Dest")
	return d == "" || d == "document"
}
