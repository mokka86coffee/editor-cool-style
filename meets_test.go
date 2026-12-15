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

// Meetings: one list for the machine, ~/.beacon/meets.json (folder 0700, file 0600), the same for every project;
// has says whether the file is there (the page moves a list from before in localStorage only when it is not).
func TestMeets(t *testing.T) {
	home := t.TempDir()
	t.Setenv("HOME", home)
	t.Setenv("USERPROFILE", home)
	s := &server{}
	if r := s.meetsGet(); r["ok"] != true || r["has"] != false || len(r["items"].([]json.RawMessage)) != 0 {
		t.Fatalf("no file yet: %v", r)
	}
	for name, bad := range map[string]string{"not a list": `{"at":"10:30"}`, "not objects": `[1]`, "null": `null`} {
		if r := s.meetsSave(&request{Items: json.RawMessage(bad)}); r["ok"] == true {
			t.Fatalf("%s saved: %v", name, r)
		}
	}
	list := `[{"at":"10:30","title":"standup","wd":1},{"at":"15:00","title":"demo","day":"2026-12-15"}]`
	if r := s.meetsSave(&request{Items: json.RawMessage(list)}); r["ok"] != true {
		t.Fatalf("save: %v", r)
	}
	p := filepath.Join(home, ".beacon", "meets.json")
	b, err := os.ReadFile(p)
	if err != nil || string(b) != list {
		t.Fatalf("kept as sent: %s %v", b, err)
	}
	if runtime.GOOS != "windows" {
		fi, _ := os.Stat(p)
		di, _ := os.Stat(filepath.Dir(p))
		if fi.Mode().Perm() != 0o600 || di.Mode().Perm() != 0o700 {
			t.Fatalf("modes: file %v, folder %v", fi.Mode(), di.Mode())
		}
	}
	r := (&server{}).meetsGet() // another server (another project, another port): the same list
	if r["ok"] != true || r["has"] != true || len(r["items"].([]json.RawMessage)) != 2 {
		t.Fatalf("read: %v", r)
	}
	if r := s.meetsSave(&request{Items: json.RawMessage(`[]`)}); r["ok"] != true {
		t.Fatalf("empty list: %v", r)
	}
	if r := s.meetsGet(); r["has"] != true || len(r["items"].([]json.RawMessage)) != 0 {
		t.Fatalf("an empty list is still a file: %v", r)
	}
}

// Over ssh the far server keeps no meetings; the local beacon ssh process answers POST /meets itself, for its own
// cookie and address only, in the same ~/.beacon/meets.json as without ssh; nothing reaches the far server.
func TestMeetsFar(t *testing.T) {
	home := t.TempDir()
	t.Setenv("HOME", home)
	t.Setenv("USERPROFILE", home)
	far := &server{far: true}
	if r := far.meetsGet(); r["ok"] == true {
		t.Fatalf("far server read meetings: %v", r)
	}
	if r := far.meetsSave(&request{Items: json.RawMessage(`[]`)}); r["ok"] == true {
		t.Fatalf("far server wrote meetings: %v", r)
	}
	if _, err := os.Stat(filepath.Join(home, ".beacon")); !os.IsNotExist(err) {
		t.Fatalf("the far server made ~/.beacon: %v", err)
	}

	var hits []string
	back := httptest.NewServer(http.HandlerFunc(func(w http.ResponseWriter, r *http.Request) {
		hits = append(hits, r.Host+r.URL.Path)
		_, _ = io.WriteString(w, "far")
	}))
	defer back.Close()
	u, _ := url.Parse(back.URL)
	tok := ""
	front := sshFront(4321, "win", u, func() string { return tok })
	do := func(path, body, cookie, origin string) *httptest.ResponseRecorder {
		r := httptest.NewRequest(http.MethodPost, "http://127.0.0.1:4321"+path, strings.NewReader(body))
		r.Header.Set("Origin", origin)
		if cookie != "" {
			r.AddCookie(&http.Cookie{Name: "beacon4321", Value: cookie})
		}
		w := httptest.NewRecorder()
		front.ServeHTTP(w, r)
		return w
	}
	const page = "http://127.0.0.1:4321"
	save := `{"op":"meetssave","items":[{"at":"09:00","title":"sync","wd":1}]}`
	if w := do("/meets", save, "abc", page); w.Code != http.StatusForbidden {
		t.Fatalf("before the token is known: %d", w.Code)
	}
	tok = "abc"
	if w := do("/meets", save, "nope", page); w.Code != http.StatusForbidden {
		t.Fatalf("wrong cookie: %d", w.Code)
	}
	if w := do("/meets", save, "abc", "http://evil.test"); w.Code != http.StatusForbidden {
		t.Fatalf("another origin: %d", w.Code)
	}
	if w := do("/meets", `{"op":"taskssave","root":"x","items":[]}`, "abc", page); !strings.Contains(w.Body.String(), `"ok":false`) {
		t.Fatalf("a task op on /meets: %s", w.Body)
	}
	if w := do("/meets", save, "abc", page); w.Code != http.StatusOK || !strings.Contains(w.Body.String(), `"ok":true`) {
		t.Fatalf("save: %d %s", w.Code, w.Body)
	}
	b, err := os.ReadFile(filepath.Join(home, ".beacon", "meets.json"))
	if err != nil || string(b) != `[{"at":"09:00","title":"sync","wd":1}]` {
		t.Fatalf("kept locally: %s %v", b, err)
	}
	if r := (&server{}).meetsGet(); len(r["items"].([]json.RawMessage)) != 1 {
		t.Fatalf("the same list as without ssh: %v", r)
	}
	if w := do("/meets", `{"op":"meets"}`, "abc", page); !strings.Contains(w.Body.String(), `"sync"`) || !strings.Contains(w.Body.String(), `"has":true`) {
		t.Fatalf("read: %s", w.Body)
	}
	if len(hits) != 0 {
		t.Fatalf("meetings went to the far server: %v", hits)
	}
}
