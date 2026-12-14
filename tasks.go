package main

// Tasks: the page's list of tasks for a project (web/js/scene/tasks.js). Like the pocket they are
// kept outside every project, in ~/.beacon/tasks/<hash of the project folder>.json, on the machine
// the server runs on (over ssh: the remote one), so they outlive a new port or address of the page.
// The server checks only that the list is an array of objects and is not too big; each task is
// kept exactly as the page sent it.

import (
	"bytes"
	"crypto/sha256"
	"encoding/hex"
	"encoding/json"
	"os"
	"path/filepath"
)

const tasksMax = 1 << 20 // bytes of the whole list at most

// tasksDir is ~/.beacon/tasks; "" when there is no home folder.
func tasksDir() string {
	home, err := os.UserHomeDir()
	if err != nil || home == "" {
		return ""
	}
	return filepath.Join(home, ".beacon", "tasks")
}

// tasksFile names the project's file, with the same key as the pocket's own cards.
func tasksFile(root string) string {
	h := sha256.Sum256([]byte(root))
	return hex.EncodeToString(h[:8]) + ".json"
}

// tasksParse takes a JSON array of objects; nil when it is anything else.
func tasksParse(b []byte) []json.RawMessage {
	var all []json.RawMessage
	if len(b) > tasksMax || json.Unmarshal(b, &all) != nil || all == nil {
		return nil
	}
	for i, t := range all {
		if len(t) == 0 || t[0] != '{' {
			return nil
		}
		var c bytes.Buffer
		if json.Compact(&c, t) != nil {
			return nil
		}
		all[i] = c.Bytes()
	}
	return all
}

// tasksGet answers op "tasks": the project's tasks; a missing or broken file is none.
func (s *server) tasksGet(root string) map[string]any {
	items := []json.RawMessage{}
	if dir := tasksDir(); dir != "" {
		if b, err := os.ReadFile(filepath.Join(dir, tasksFile(root))); err == nil {
			if all := tasksParse(b); all != nil {
				items = all
			}
		}
	}
	return map[string]any{"ok": true, "items": items}
}

// tasksSave answers op "taskssave": r.Items replaces the project's list, written whole through a
// temporary file and a rename.
func (s *server) tasksSave(r *request, root string) map[string]any {
	if len(r.Items) > tasksMax {
		return fail("tasks too big")
	}
	all := tasksParse(r.Items)
	if all == nil {
		return fail("bad tasks")
	}
	b, _ := json.Marshal(all)
	if len(b) > tasksMax {
		return fail("tasks too big")
	}
	dir := tasksDir()
	if dir == "" || os.MkdirAll(dir, 0o700) != nil {
		return fail("write failed")
	}
	if s.writeRenamed(filepath.Join(dir, tasksFile(root)), string(b), 0o600) != nil {
		return fail("write failed")
	}
	return map[string]any{"ok": true}
}
