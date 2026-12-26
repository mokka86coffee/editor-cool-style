package main

// Tasks: the page's list of tasks for a project (web/js/scene/tasks.js). Like the pocket they are
// kept outside every project, in ~/.beacon/tasks/<key>.json, and always on the machine beacon was
// started on: the key is the project folder's name (tasksKey), so the same folder name anywhere on
// this machine has one list. Locally the page reads and writes them with ops tasks/taskssave. Under
// 'beacon ssh <host>' the far server keeps no tasks (it refuses both ops); the local beacon ssh
// process answers POST /tasks on the page's own address itself (sshFront in ssh.go) under the key
// ssh-<host>-<folder name> (keptHTTP in kept.go), and passes everything else on to the tunnel. A
// list from before, kept under a hash of the local path, is moved to the new key on first use.
// Reading, checking and writing the list go the way of every kept list (kept.go): an array of
// objects, not too big, each task kept exactly as the page sent it.

import (
	"crypto/sha256"
	"encoding/hex"
	"encoding/json"
	"os"
	"path/filepath"
	"strings"
	"unicode"
)

// tasksDir is ~/.beacon/tasks; "" when there is no home folder.
func tasksDir() string {
	if d := beaconDir(); d != "" {
		return filepath.Join(d, "tasks")
	}
	return ""
}

// tasksKey names a project's file (here and in reqs.go): the last element of root (a path of this machine or, over ssh,
// of the far one: both / and \ split it), lower case, everything but letters, digits, '-' and '_'
// made '_'. host is "" locally; over ssh it is the host as given to beacon ssh, put in front as
// ssh-<host>-, so a folder of the same name on another machine keeps its own list.
func tasksKey(host, root string) string {
	root = strings.TrimRight(root, `/\`)
	if i := strings.LastIndexAny(root, `/\`); i >= 0 {
		root = root[i+1:]
	}
	key := tasksName(root)
	if host != "" {
		key = "ssh-" + tasksName(host) + "-" + key
	}
	return key + ".json"
}

// tasksName makes s safe as (part of) a file name; never empty, never a dot in it.
func tasksName(s string) string {
	var b strings.Builder
	n := 0
	for _, c := range strings.ToLower(s) {
		if n == 64 {
			break
		}
		if unicode.IsLetter(c) || unicode.IsDigit(c) || c == '-' || c == '_' {
			b.WriteRune(c)
		} else {
			b.WriteByte('_')
		}
		n++
	}
	if b.Len() == 0 {
		return "_"
	}
	return b.String()
}

// tasksOldFile is the file a project's list had before tasksKey: a hash of its local path.
func tasksOldFile(root string) string {
	h := sha256.Sum256([]byte(root))
	return hex.EncodeToString(h[:8]) + ".json"
}

// tasksPath is the file of key in dir. abs is the project's local path ("" over ssh): when key has
// no file yet and the old one of abs is there, that one is renamed to key first.
func tasksPath(dir, key, abs string) string {
	p := filepath.Join(dir, key)
	if abs != "" {
		if _, err := os.Lstat(p); os.IsNotExist(err) {
			_ = os.Rename(filepath.Join(dir, tasksOldFile(abs)), p) // no old file: nothing to move
		}
	}
	return p
}

// errTasksFar is the answer of the far server of beacon ssh: the tasks are kept where beacon ssh runs.
const errTasksFar = "tasks are kept on the machine beacon ssh runs on"

// tasksGet answers op "tasks": the project's tasks.
func (s *server) tasksGet(root string) map[string]any {
	if s.far {
		return fail(errTasksFar)
	}
	return tasksRead(tasksKey("", root), root)
}

// tasksSave answers op "taskssave": r.Items replaces the project's list.
func (s *server) tasksSave(r *request, root string) map[string]any {
	if s.far {
		return fail(errTasksFar)
	}
	return s.tasksWrite(tasksKey("", root), root, r.Items)
}

// tasksRead is the list kept under key; a missing or broken file is none.
func tasksRead(key, abs string) map[string]any {
	p := ""
	if dir := tasksDir(); dir != "" {
		p = tasksPath(dir, key, abs)
	}
	items, _ := keptRead(p)
	return map[string]any{"ok": true, "items": items}
}

// tasksWrite replaces the list kept under key with raw (keptWrite).
func (s *server) tasksWrite(key, abs string, raw json.RawMessage) map[string]any {
	dir, p := tasksDir(), ""
	if dir != "" {
		p = tasksPath(dir, key, abs)
	}
	return s.keptWrite(dir, p, raw, "tasks")
}
