package main

import (
	"bytes"
	"net/http"
	"net/http/httptest"
	"regexp"
	"testing"
)

// ---------- D64: the fonts are Beacon's own, served at /fonts/ ----------

func TestFontsServed(t *testing.T) {
	s := keyServer()
	in := map[string]string{"Cookie": "beacon1=cookie-secret"}
	css, err := webFS.ReadFile("web/css/fonts.css")
	if err != nil {
		t.Fatal(err)
	}
	names := regexp.MustCompile(`url\(\.\./fonts/([a-z0-9-]+\.woff2)\)`).FindAllSubmatch(css, -1)
	if len(names) < 20 {
		t.Fatalf("fonts.css names %d font files", len(names))
	}
	for _, m := range names {
		w := hit(s, "GET", "/fonts/"+string(m[1]), in)
		if w.Code != http.StatusOK || w.Header().Get("Content-Type") != "font/woff2" || w.Body.Len() == 0 ||
			w.Header().Get("Cache-Control") != "public, max-age=31536000, immutable" || !bytes.HasPrefix(w.Body.Bytes(), []byte("wOF2")) {
			t.Fatalf("%s: %d %q %q %d bytes", m[1], w.Code, w.Header().Get("Content-Type"), w.Header().Get("Cache-Control"), w.Body.Len())
		}
	}
	ok := "/fonts/" + string(names[0][1])
	if w := hit(s, "GET", ok, nil); w.Code != http.StatusNotFound {
		t.Fatalf("without the cookie: %d", w.Code)
	}
	for _, p := range []string{"/fonts/../page.go", "/fonts/..%2Fpage.go", "/fonts/x.txt", "/fonts/LICENSE.txt", "/fonts/nope.woff2", "/fonts/", "/fonts/sub/a.woff2", "/fonts/A.woff2"} {
		if w := hit(s, "GET", p, in); w.Code != http.StatusNotFound {
			t.Fatalf("%s: %d, want 404", p, w.Code)
		}
	}
	r := httptest.NewRequest("GET", "http://evil.example"+ok, nil)
	r.Header.Set("Cookie", "beacon1=cookie-secret")
	w := httptest.NewRecorder()
	if s.ServeHTTP(w, r); w.Code != http.StatusForbidden {
		t.Fatalf("foreign Host: %d, want 403", w.Code)
	}
}

func TestFontsNoOutsideHost(t *testing.T) {
	s := keyServer()
	in := map[string]string{"Cookie": "beacon1=cookie-secret"}
	for _, p := range []string{"/", "/git"} {
		w := hit(s, "GET", p, in)
		b := w.Body.Bytes()
		if w.Code != http.StatusOK || bytes.Contains(b, []byte("googleapis")) || bytes.Contains(b, []byte("gstatic")) {
			t.Fatalf("%s: %d, outside font host in the document", p, w.Code)
		}
		if !bytes.Contains(b, []byte("font-family: 'JetBrains Mono'")) || !bytes.Contains(b, []byte("url(../fonts/jetbrains-mono-")) {
			t.Fatalf("%s: the @font-face rules are not in the document", p)
		}
	}
}
