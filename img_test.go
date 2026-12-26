package main

import (
	"bytes"
	"net/http"
	"net/http/httptest"
	"testing"
)

// The pictures of the themes «закат» and «штукатурка», served at /img/<theme>/<name>.webp.
func TestImagesServed(t *testing.T) {
	s := keyServer()
	in := map[string]string{"Cookie": "beacon1=cookie-secret"}
	sizes := map[string]int{ // 0: any; the others are the bytes of the mock-up
		"zakat/in1": 15546, "zakat/in2": 25638, "zakat/out": 25966, "zakat/town": 135686, "zakat/soft": 0,
		"shtukaturka/ground": 91148, "shtukaturka/wall": 616962, "shtukaturka/lamp": 157170,
	}
	for name, size := range sizes {
		w := hit(s, "GET", "/img/"+name+".webp", in)
		b := w.Body.Bytes()
		if w.Code != http.StatusOK || w.Header().Get("Content-Type") != "image/webp" || w.Header().Get("Cache-Control") != "public, max-age=31536000, immutable" ||
			len(b) < 12 || !bytes.HasPrefix(b, []byte("RIFF")) || string(b[8:12]) != "WEBP" || size > 0 && len(b) != size {
			t.Errorf("%s: %d %q %q %d bytes", name, w.Code, w.Header().Get("Content-Type"), w.Header().Get("Cache-Control"), len(b))
		}
		if d, err := webFS.ReadFile("web/img/" + name + ".webp"); err != nil || !bytes.Equal(d, b) {
			t.Errorf("%s: the embedded copy differs from the served one: %v", name, err)
		}
	}
	const ok = "/img/zakat/town.webp"
	if w := hit(s, "GET", ok, nil); w.Code != http.StatusNotFound {
		t.Errorf("without the cookie: %d", w.Code)
	}
	for _, p := range []string{"/img/../page.go", "/img/..%2Fpage.go", "/img/zakat/../../index.html", "/img/zakat/..%2F..%2Findex.html", "/img/zakat/../shtukaturka/lamp.webp", "/img/../img/zakat/town.webp",
		"/img/zakat/nope.webp", "/img/nope/town.webp", "/img/town.webp", "/img/", "/img/zakat", "/img/zakat/", "/img//zakat/town.webp", "/img/zakat/a/town.webp", "/img/zakat/town.png", "/img/zakat/Town.webp", "/img/zakat%5Ctown.webp"} {
		if w := hit(s, "GET", p, in); w.Code != http.StatusNotFound {
			t.Errorf("%s: %d, want 404", p, w.Code)
		}
	}
	r := httptest.NewRequest("GET", "http://evil.example"+ok, nil)
	r.Header.Set("Cookie", "beacon1=cookie-secret")
	w := httptest.NewRecorder()
	if s.ServeHTTP(w, r); w.Code != http.StatusForbidden {
		t.Errorf("foreign Host: %d, want 403", w.Code)
	}
}
