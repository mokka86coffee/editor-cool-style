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

// Positions of the coins: one list for the machine, ~/.beacon/coins.json (folder 0700, file 0600), the same for every port.
func TestCoins(t *testing.T) {
	home := t.TempDir()
	t.Setenv("HOME", home)
	t.Setenv("USERPROFILE", home)
	s := &server{}
	if r := s.coinsGet(); r["ok"] != true || r["has"] != false || len(r["items"].([]json.RawMessage)) != 0 {
		t.Fatalf("no file yet: %v", r)
	}
	for name, bad := range map[string]string{"not a list": `{"t":"BTC"}`, "not objects": `[1]`, "null": `null`} {
		if r := s.coinsSave(&request{Items: json.RawMessage(bad)}); r["ok"] == true {
			t.Fatalf("%s saved: %v", name, r)
		}
	}
	set := `[{"t":"BTC","in":60000.5,"sum":1000},{"t":"ETH","in":2000}]`
	if r := s.coinsSave(&request{Items: json.RawMessage(set)}); r["ok"] != true {
		t.Fatalf("save: %v", r)
	}
	p := filepath.Join(home, ".beacon", "coins.json")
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
	r := (&server{}).coinsGet() // another server (another project, another port): the same list
	if it := r["items"].([]json.RawMessage); r["ok"] != true || r["has"] != true || len(it) != 2 || "["+string(it[0])+","+string(it[1])+"]" != set {
		t.Fatalf("read: %v", r)
	}
}

// Over ssh the far server keeps no positions; the local beacon ssh process answers POST /coins from the same file.
func TestCoinsFar(t *testing.T) {
	home := t.TempDir()
	t.Setenv("HOME", home)
	t.Setenv("USERPROFILE", home)
	far := &server{far: true}
	if r := far.coinsGet(); r["ok"] == true {
		t.Fatalf("far server read positions: %v", r)
	}
	if r := far.coinsSave(&request{Items: json.RawMessage(`[{}]`)}); r["ok"] == true {
		t.Fatalf("far server wrote positions: %v", r)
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
		r := httptest.NewRequest(http.MethodPost, "http://127.0.0.1:4321/coins", strings.NewReader(body))
		r.Header.Set("Origin", "http://127.0.0.1:4321")
		r.AddCookie(&http.Cookie{Name: "beacon4321", Value: cookie})
		w := httptest.NewRecorder()
		front.ServeHTTP(w, r)
		return w
	}
	save := `{"op":"coinssave","items":[{"t":"BTC","in":60000}]}`
	if w := do(save, "nope"); w.Code != http.StatusForbidden {
		t.Fatalf("wrong cookie: %d", w.Code)
	}
	if w := do(`{"op":"meets"}`, "abc"); !strings.Contains(w.Body.String(), `"ok":false`) {
		t.Fatalf("an op of the meetings on /coins: %s", w.Body)
	}
	if w := do(save, "abc"); w.Code != http.StatusOK || !strings.Contains(w.Body.String(), `"ok":true`) {
		t.Fatalf("save: %d %s", w.Code, w.Body)
	}
	if r := (&server{}).coinsGet(); r["has"] != true || len(r["items"].([]json.RawMessage)) != 1 {
		t.Fatalf("the same list as without ssh: %v", r)
	}
	if w := do(`{"op":"coins"}`, "abc"); !strings.Contains(w.Body.String(), `"in":60000`) || !strings.Contains(w.Body.String(), `"has":true`) {
		t.Fatalf("read: %s", w.Body)
	}
	if hits != 0 {
		t.Fatalf("positions went to the far server: %d", hits)
	}
}

// A file that cannot be read as a list is not lost with the next change: it goes to coins.json.bad.
func TestCoinsBroken(t *testing.T) {
	home := t.TempDir()
	t.Setenv("HOME", home)
	t.Setenv("USERPROFILE", home)
	p := filepath.Join(home, ".beacon", "coins.json")
	if err := os.Mkdir(filepath.Dir(p), 0o700); err != nil {
		t.Fatal(err)
	}
	put(t, p, `[{"t":"BTC","in":60000`)
	s := &server{}
	if r := s.coinsSave(&request{Items: json.RawMessage(`[1]`)}); r["ok"] == true {
		t.Fatalf("a bad list saved: %v", r)
	}
	if b, _ := os.ReadFile(p); string(b) != `[{"t":"BTC","in":60000` {
		t.Fatalf("a refused save moved the file: %s", b)
	}
	for _, set := range []string{`[{"t":"ETH","in":2000}]`, `[{"t":"ETH","in":2100}]`} { // the second save finds a good file
		if r := s.coinsSave(&request{Items: json.RawMessage(set)}); r["ok"] != true {
			t.Fatalf("save: %v", r)
		}
		if b, _ := os.ReadFile(p); string(b) != set {
			t.Fatalf("kept: %s", b)
		}
		if b, _ := os.ReadFile(p + ".bad"); string(b) != `[{"t":"BTC","in":60000` {
			t.Fatalf("the broken file: %q", b)
		}
	}
}
