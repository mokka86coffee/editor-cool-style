package main

import (
	"bufio"
	"encoding/json"
	"io"
	"net"
	"net/http"
	"net/http/httptest"
	"net/url"
	"os"
	"path/filepath"
	"strings"
	"testing"
	"time"
)

func taskItems(t *testing.T, s *server, root string) []json.RawMessage {
	t.Helper()
	r := s.tasksGet(root)
	if r["ok"] != true {
		t.Fatalf("tasks: %v", r)
	}
	return r["items"].([]json.RawMessage)
}

// Tasks live in ~/.beacon/tasks, one file per project, written whole; the page's fields are kept as sent.
func TestTasks(t *testing.T) {
	home := t.TempDir()
	t.Setenv("HOME", home)
	t.Setenv("USERPROFILE", home)
	s, a, b := &server{}, t.TempDir(), t.TempDir()
	if got := taskItems(t, s, a); len(got) != 0 {
		t.Fatalf("empty project: %s", got)
	}
	one := `{"id":"t1","num":"1","title":"Падает сохранение","body":"шаги","expected":"сохранилось","actual":"нет","time":"1765700000000","extra":{"x":[1,2]}}`
	if r := s.tasksSave(&request{Items: json.RawMessage("[" + one + `,{"id":"t2"}]`)}, a); r["ok"] != true {
		t.Fatalf("save: %v", r)
	}
	got := taskItems(t, s, a)
	if len(got) != 2 || string(got[0]) != one || string(got[1]) != `{"id":"t2"}` {
		t.Fatalf("project a: kept as sent: %s", got)
	}
	if got := taskItems(t, s, b); len(got) != 0 {
		t.Fatalf("project b sees a's tasks: %s", got)
	}
	if r := s.tasksSave(&request{Items: json.RawMessage(`[{"id":"b1"}]`)}, b); r["ok"] != true {
		t.Fatalf("save b: %v", r)
	}
	if got := taskItems(t, s, a); len(got) != 2 {
		t.Fatalf("a after b saved: %s", got)
	}
	if r := s.tasksSave(&request{Items: json.RawMessage(`[]`)}, a); r["ok"] != true {
		t.Fatalf("clear a: %v", r)
	}
	if got := taskItems(t, s, a); len(got) != 0 {
		t.Fatalf("a cleared: %s", got)
	}
	if got := taskItems(t, s, b); len(got) != 1 {
		t.Fatalf("b kept: %s", got)
	}

	dir := filepath.Join(home, ".beacon", "tasks")
	ents, err := os.ReadDir(dir)
	if err != nil {
		t.Fatalf("tasks folder: %v", err)
	}
	if len(ents) != 2 {
		t.Fatalf("one file per project and no temporary files: %v", ents)
	}
	for _, e := range ents {
		if !strings.HasSuffix(e.Name(), ".json") || strings.HasPrefix(e.Name(), ".") {
			t.Fatalf("stray file %s", e.Name())
		}
	}
	for _, p := range []string{a, b} {
		if ps, _ := os.ReadDir(p); len(ps) != 0 {
			t.Fatalf("nothing is written into the project: %v", ps)
		}
	}

	big := `[{"body":"` + strings.Repeat("x", tasksMax) + `"}]`
	for name, items := range map[string]string{
		"missing":    ``,
		"object":     `{"id":"x"}`,
		"string":     `"x"`,
		"null":       `null`,
		"not object": `[{"id":"x"},1]`,
		"array item": `[[1]]`,
		"too big":    big,
	} {
		if r := s.tasksSave(&request{Items: json.RawMessage(items)}, b); r["ok"] == true {
			t.Fatalf("%s: accepted", name)
		}
	}
	if got := taskItems(t, s, b); len(got) != 1 || string(got[0]) != `{"id":"b1"}` {
		t.Fatalf("b changed by a refused save: %s", got)
	}

	if err := os.WriteFile(filepath.Join(dir, tasksKey("", a)), []byte("broken"), 0o600); err != nil {
		t.Fatal(err)
	}
	if got := taskItems(t, s, a); len(got) != 0 {
		t.Fatalf("broken file is no tasks: %s", got)
	}
}

// taskssave's list arrives in the request's "items" field.
func TestTasksItemsField(t *testing.T) {
	var r request
	if err := json.Unmarshal([]byte(`{"id":1,"op":"taskssave","items":[{"id":"q"}]}`), &r); err != nil || string(r.Items) != `[{"id":"q"}]` {
		t.Fatalf("items field: %v %s", err, r.Items)
	}
}

// The key is the project folder's name, the same for any path with that name; over ssh the host's name goes in front.
func TestTasksKey(t *testing.T) {
	a, b := tasksKey("", "/Users/me/Work/consist/frontend"), tasksKey("", "/tmp/other/frontend/")
	if a != "frontend.json" || b != a {
		t.Fatalf("local: one key for one folder name: %q %q", a, b)
	}
	if k := tasksKey("", `C:\Users\me\Frontend`); k != a {
		t.Fatalf("a Windows path and another case: %q", k)
	}
	w, w2 := tasksKey("win", `~\Work\frontend`), tasksKey("work-mac", "~/Work/frontend")
	if w != "ssh-win-frontend.json" || w == a || w2 == w || w2 == a {
		t.Fatalf("ssh: the host keeps lists apart: %q %q %q", w, w2, a)
	}
	for _, k := range []string{tasksKey("", "/x/.."), tasksKey("", "/x/a b:c*d"), tasksKey("me@host:22", "/x/.git"), tasksKey("", "/"), tasksKey("", "")} {
		if k == "" || strings.ContainsAny(k, `/\: *@`) || strings.HasPrefix(k, ".") || !strings.HasSuffix(k, ".json") {
			t.Fatalf("unsafe file name %q", k)
		}
	}
}

// A list kept under the old key (a hash of the local path) is moved to the new one on first read, nothing lost.
func TestTasksMigrate(t *testing.T) {
	home := t.TempDir()
	t.Setenv("HOME", home)
	t.Setenv("USERPROFILE", home)
	dir := filepath.Join(home, ".beacon", "tasks")
	if err := os.MkdirAll(dir, 0o700); err != nil {
		t.Fatal(err)
	}
	root := filepath.Join(t.TempDir(), "frontend")
	old := filepath.Join(dir, tasksOldFile(root))
	if err := os.WriteFile(old, []byte(`[{"id":"a"},{"id":"b"}]`), 0o600); err != nil {
		t.Fatal(err)
	}
	s := &server{}
	if got := taskItems(t, s, root); len(got) != 2 {
		t.Fatalf("old list not read: %s", got)
	}
	if _, err := os.Stat(old); !os.IsNotExist(err) {
		t.Fatalf("old file still there: %v", err)
	}
	st, err := os.Stat(filepath.Join(dir, "frontend.json"))
	if err != nil || st.Mode().Perm() != 0o600 {
		t.Fatalf("new file: %v %v", st, err)
	}
	if got := taskItems(t, s, filepath.Join(t.TempDir(), "frontend")); len(got) != 2 {
		t.Fatalf("another path with the same folder name: %s", got)
	}
}

// Over ssh the far server neither reads nor writes tasks; the local beacon ssh process answers /tasks itself,
// only for its own cookie and address, and passes everything else on to the tunnel with the Host kept.
func TestTasksFar(t *testing.T) {
	home := t.TempDir()
	t.Setenv("HOME", home)
	t.Setenv("USERPROFILE", home)
	far := &server{far: true}
	if r := far.tasksGet("/x/frontend"); r["ok"] == true {
		t.Fatalf("far server read tasks: %v", r)
	}
	if r := far.tasksSave(&request{Items: json.RawMessage(`[]`)}, "/x/frontend"); r["ok"] == true {
		t.Fatalf("far server wrote tasks: %v", r)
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
	do := func(path, body, cookie string) *httptest.ResponseRecorder {
		r := httptest.NewRequest(http.MethodPost, "http://127.0.0.1:4321"+path, strings.NewReader(body))
		r.Header.Set("Origin", "http://127.0.0.1:4321")
		if cookie != "" {
			r.AddCookie(&http.Cookie{Name: "beacon4321", Value: cookie})
		}
		w := httptest.NewRecorder()
		front.ServeHTTP(w, r)
		return w
	}
	save := `{"op":"taskssave","root":"~\\Work\\frontend","items":[{"id":"w1"}]}`
	if w := do("/tasks", save, "abc"); w.Code != http.StatusForbidden {
		t.Fatalf("before the token is known: %d", w.Code)
	}
	tok = "abc"
	if w := do("/tasks", save, "nope"); w.Code != http.StatusForbidden {
		t.Fatalf("wrong cookie: %d", w.Code)
	}
	if w := do("/tasks", save, "abc"); w.Code != http.StatusOK || !strings.Contains(w.Body.String(), `"ok":true`) {
		t.Fatalf("save: %d %s", w.Code, w.Body)
	}
	b, err := os.ReadFile(filepath.Join(home, ".beacon", "tasks", "ssh-win-frontend.json"))
	if err != nil || string(b) != `[{"id":"w1"}]` {
		t.Fatalf("kept locally under the host's key: %s %v", b, err)
	}
	if w := do("/tasks", `{"op":"tasks","root":"~/Work/frontend"}`, "abc"); !strings.Contains(w.Body.String(), `"w1"`) {
		t.Fatalf("read: %s", w.Body)
	}
	if len(hits) != 0 {
		t.Fatalf("tasks went to the far server: %v", hits)
	}
	if w := do("/git", "", "abc"); w.Body.String() != "far" || len(hits) != 1 || hits[0] != "127.0.0.1:4321/git" {
		t.Fatalf("passed on with its Host: %s %v", w.Body, hits)
	}
}

// The page's socket goes through sshFront to the far server: the upgrade and the bytes after it.
func TestSSHFrontSocket(t *testing.T) {
	back := httptest.NewServer(http.HandlerFunc(func(w http.ResponseWriter, r *http.Request) {
		if r.URL.Path != "/ws" || r.Header.Get("Upgrade") != "websocket" || r.Host != "127.0.0.1:4321" || r.Header.Get("Origin") != "http://127.0.0.1:4321" {
			http.Error(w, "no", http.StatusBadRequest)
			return
		}
		c, rw, err := w.(http.Hijacker).Hijack()
		if err != nil {
			return
		}
		defer c.Close()
		_, _ = rw.WriteString("HTTP/1.1 101 Switching Protocols\r\nUpgrade: websocket\r\nConnection: Upgrade\r\n\r\n")
		_ = rw.Flush()
		b := make([]byte, 4)
		if _, err := io.ReadFull(rw, b); err == nil {
			_, _ = c.Write(append([]byte("re:"), b...))
		}
	}))
	defer back.Close()
	u, _ := url.Parse(back.URL)
	front := httptest.NewServer(sshFront(4321, "win", u, func() string { return "abc" }))
	defer front.Close()
	c, err := net.Dial("tcp", strings.TrimPrefix(front.URL, "http://"))
	if err != nil {
		t.Fatal(err)
	}
	defer c.Close()
	_ = c.SetDeadline(time.Now().Add(5 * time.Second))
	_, _ = io.WriteString(c, "GET /ws HTTP/1.1\r\nHost: 127.0.0.1:4321\r\nOrigin: http://127.0.0.1:4321\r\nUpgrade: websocket\r\nConnection: Upgrade\r\n\r\n")
	br := bufio.NewReader(c)
	head, err := http.ReadResponse(br, nil)
	if err != nil || head.StatusCode != http.StatusSwitchingProtocols {
		t.Fatalf("upgrade through the front: %v %v", head, err)
	}
	_, _ = io.WriteString(c, "ping") // a browser sends its frames after the 101, as here
	got, _ := io.ReadAll(br)
	if string(got) != "re:ping" {
		t.Fatalf("socket through the front: %q", got)
	}
}
