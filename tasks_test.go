package main

import (
	"encoding/json"
	"os"
	"path/filepath"
	"strings"
	"testing"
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

	if err := os.WriteFile(filepath.Join(dir, tasksFile(a)), []byte("broken"), 0o600); err != nil {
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
