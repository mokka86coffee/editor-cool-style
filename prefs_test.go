package main

import (
	"encoding/json"
	"io"
	"net/http"
	"net/http/httptest"
	"net/url"
	"os"
	"path/filepath"
	"runtime"
	"strings"
	"testing"
)

// Settings: one set for the machine, ~/.beacon/prefs.json (folder 0700, file 0600), the same for every port; has
// says whether the file is there (the page moves its whole set from localStorage only when it is not).
func TestPrefs(t *testing.T) {
	home := t.TempDir()
	t.Setenv("HOME", home)
	t.Setenv("USERPROFILE", home)
	s := &server{}
	if r := s.prefsGet(); r["ok"] != true || r["has"] != false || len(r["items"].([]json.RawMessage)) != 0 {
		t.Fatalf("no file yet: %v", r)
	}
	for name, bad := range map[string]string{"not a list": `{"beacon-theme":"1"}`, "not objects": `[1]`, "null": `null`} {
		if r := s.prefsSave(&request{Items: json.RawMessage(bad)}); r["ok"] == true {
			t.Fatalf("%s saved: %v", name, r)
		}
	}
	set := `[{"beacon-theme":"3","beacon-coins":"[\"BTC\"]"}]`
	if r := s.prefsSave(&request{Items: json.RawMessage(set)}); r["ok"] != true {
		t.Fatalf("save: %v", r)
	}
	p := filepath.Join(home, ".beacon", "prefs.json")
	if b, err := os.ReadFile(p); err != nil || string(b) != set {
		t.Fatalf("kept as sent: %s %v", b, err)
	}
	if runtime.GOOS != "windows" {
		fi, _ := os.Stat(p)
		di, _ := os.Stat(filepath.Dir(p))
		if fi.Mode().Perm() != 0o600 || di.Mode().Perm() != 0o700 {
			t.Fatalf("modes: file %v, folder %v", fi.Mode(), di.Mode())
		}
	}
	r := (&server{}).prefsGet() // another server (another project, another port): the same set
	if it := r["items"].([]json.RawMessage); r["ok"] != true || r["has"] != true || len(it) != 1 || "["+string(it[0])+"]" != set {
		t.Fatalf("read: %v", r)
	}
}

// Over ssh the far server keeps no settings; the local beacon ssh process answers POST /prefs from the same file.
func TestPrefsFar(t *testing.T) {
	home := t.TempDir()
	t.Setenv("HOME", home)
	t.Setenv("USERPROFILE", home)
	far := &server{far: true}
	if r := far.prefsGet(); r["ok"] == true {
		t.Fatalf("far server read settings: %v", r)
	}
	if r := far.prefsSave(&request{Items: json.RawMessage(`[{}]`)}); r["ok"] == true {
		t.Fatalf("far server wrote settings: %v", r)
	}
	if _, err := os.Stat(filepath.Join(home, ".beacon")); !os.IsNotExist(err) {
		t.Fatalf("the far server made ~/.beacon: %v", err)
	}
	hits := 0
	back := httptest.NewServer(http.HandlerFunc(func(w http.ResponseWriter, r *http.Request) {
		hits++
		_, _ = io.WriteString(w, "far")
	}))
	defer back.Close()
	u, _ := url.Parse(back.URL)
	front := sshFront(4321, "win", u, func() string { return "abc" })
	do := func(body, cookie string) *httptest.ResponseRecorder {
		r := httptest.NewRequest(http.MethodPost, "http://127.0.0.1:4321/prefs", strings.NewReader(body))
		r.Header.Set("Origin", "http://127.0.0.1:4321")
		r.AddCookie(&http.Cookie{Name: "beacon4321", Value: cookie})
		w := httptest.NewRecorder()
		front.ServeHTTP(w, r)
		return w
	}
	save := `{"op":"prefssave","items":[{"beacon-theme":"3"}]}`
	if w := do(save, "nope"); w.Code != http.StatusForbidden {
		t.Fatalf("wrong cookie: %d", w.Code)
	}
	if w := do(`{"op":"meets"}`, "abc"); !strings.Contains(w.Body.String(), `"ok":false`) {
		t.Fatalf("an op of the meetings on /prefs: %s", w.Body)
	}
	if w := do(save, "abc"); w.Code != http.StatusOK || !strings.Contains(w.Body.String(), `"ok":true`) {
		t.Fatalf("save: %d %s", w.Code, w.Body)
	}
	if r := (&server{}).prefsGet(); r["has"] != true || len(r["items"].([]json.RawMessage)) != 1 {
		t.Fatalf("the same set as without ssh: %v", r)
	}
	if w := do(`{"op":"prefs"}`, "abc"); !strings.Contains(w.Body.String(), `"beacon-theme":"3"`) || !strings.Contains(w.Body.String(), `"has":true`) {
		t.Fatalf("read: %s", w.Body)
	}
	if hits != 0 {
		t.Fatalf("settings went to the far server: %d", hits)
	}
}
