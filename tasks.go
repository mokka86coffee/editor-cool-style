package main

// Tasks: the page's list of tasks for a project (web/js/scene/tasks.js). Like the pocket they are
// kept outside every project, in ~/.beacon/tasks/<key>.json, and always on the machine beacon was
// started on: the key is the project folder's name (tasksKey), so the same folder name anywhere on
// this machine has one list. Locally the page reads and writes them with ops tasks/taskssave. Under
// 'beacon ssh <host>' the far server keeps no tasks (it refuses both ops); the local beacon ssh
// process answers POST /tasks on the page's own address itself (sshFront in ssh.go) under the key
// ssh-<host>-<folder name>, and passes everything else on to the tunnel. A list from before, kept
// under a hash of the local path, is moved to the new key on first use. The server checks only
// that the list is an array of objects and is not too big; each task is kept exactly as the page
// sent it.

import (
	"bytes"
	"crypto/sha256"
	"crypto/subtle"
	"encoding/hex"
	"encoding/json"
	"net/http"
	"os"
	"path/filepath"
	"strings"
	"unicode"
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

// tasksKey names a project's file: the last element of root (a path of this machine or, over ssh,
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
	items := []json.RawMessage{}
	if dir := tasksDir(); dir != "" {
		if b, err := os.ReadFile(tasksPath(dir, key, abs)); err == nil {
			if all := tasksParse(b); all != nil {
				items = all
			}
		}
	}
	return map[string]any{"ok": true, "items": items}
}

// tasksWrite replaces the list kept under key with raw, written whole through a temporary file
// and a rename; the folder is 0700, the file 0600.
func (s *server) tasksWrite(key, abs string, raw json.RawMessage) map[string]any {
	if len(raw) > tasksMax {
		return fail("tasks too big")
	}
	all := tasksParse(raw)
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
	if s.writeRenamed(tasksPath(dir, key, abs), string(b), 0o600) != nil {
		return fail("write failed")
	}
	return map[string]any{"ok": true}
}

// tasksHTTP answers the page's POST /tasks on the local end of beacon ssh: {op, root, items} as
// the ops would get them, kept under the key of host and root. Only for a request to the page's
// own address (hosts), from the page itself (Origin), with the cookie jar holding token; anything
// else, and anything before token is known, is 403.
func tasksHTTP(w http.ResponseWriter, r *http.Request, hosts map[string]bool, jar, token, host string) {
	c, err := r.Cookie(jar)
	if r.Method != http.MethodPost || !hosts[r.Host] || r.Header.Get("Origin") != "http://"+r.Host || token == "" ||
		err != nil || subtle.ConstantTimeCompare([]byte(c.Value), []byte(token)) != 1 {
		http.Error(w, "forbidden", http.StatusForbidden)
		return
	}
	var q struct {
		Op    string          `json:"op"`
		Root  string          `json:"root"`
		Items json.RawMessage `json:"items"`
	}
	ans := fail("bad request")
	if json.NewDecoder(http.MaxBytesReader(w, r.Body, 2*tasksMax)).Decode(&q) == nil && q.Root != "" {
		switch q.Op {
		case "tasks":
			ans = tasksRead(tasksKey(host, q.Root), "")
		case "taskssave":
			ans = (&server{}).tasksWrite(tasksKey(host, q.Root), "", q.Items)
		}
	}
	w.Header().Set("Content-Type", "application/json")
	w.Header().Set("Cache-Control", "no-store")
	_ = json.NewEncoder(w).Encode(ans)
}
