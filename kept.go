package main

// Kept lists: what the page keeps in ~/.beacon on the machine beacon was started on, never in a project and
// never on the far machine of 'beacon ssh': the tasks (tasks.go, a file per project), the meetings (meets.go,
// one file), the settings (prefs.go, one file), the positions of the coins (coins.go, one file) and the requests
// (reqs.go, a file per project, and one file with the logins of their sites). Each is a JSON array of objects, kept exactly as the page sent it after a check that it is one and
// is not too big, written whole through a temporary file and a rename (folder 0700, file 0600). Locally the page
// reads and writes them with ops over the socket; the far server of beacon ssh refuses those ops, and the local
// beacon ssh process answers the page's POST /tasks, /meets, /prefs, /coins and /reqs on its own address itself (keptHTTP, sshFront in
// ssh.go) with the same answers.

import (
	"bytes"
	"crypto/subtle"
	"encoding/json"
	"net/http"
	"os"
	"path/filepath"
)

const keptMax = 1 << 20 // bytes of a whole list at most

// beaconDir is ~/.beacon; "" when there is no home folder.
func beaconDir() string {
	home, err := os.UserHomeDir()
	if err != nil || home == "" {
		return ""
	}
	return filepath.Join(home, ".beacon")
}

// keptParse takes a JSON array of objects; nil when it is anything else.
func keptParse(b []byte) []json.RawMessage {
	var all []json.RawMessage
	if len(b) > keptMax || json.Unmarshal(b, &all) != nil || all == nil {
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

// keptRead is the list in file p ("" = none); has: the file is there. A missing or broken file is no items.
func keptRead(p string) (items []json.RawMessage, has bool) {
	items = []json.RawMessage{}
	if p == "" {
		return items, false
	}
	b, err := os.ReadFile(p)
	if err != nil {
		return items, !os.IsNotExist(err)
	}
	if all := keptParse(b); all != nil {
		items = all
	}
	return items, true
}

// keptWrite replaces file p in folder dir with the list raw; what names the list in the errors.
func (s *server) keptWrite(dir, p string, raw json.RawMessage, what string) map[string]any {
	if len(raw) > keptMax {
		return fail(what + " too big")
	}
	all := keptParse(raw)
	if all == nil {
		return fail("bad " + what)
	}
	b, _ := json.Marshal(all)
	if len(b) > keptMax {
		return fail(what + " too big")
	}
	if dir == "" || p == "" || os.MkdirAll(dir, 0o700) != nil {
		return fail("write failed")
	}
	if s.writeRenamed(p, string(b), 0o600) != nil {
		return fail("write failed")
	}
	return map[string]any{"ok": true}
}

// keptHTTP answers the page's POST /tasks, /meets, /prefs, /coins and /reqs on the local end of beacon ssh: {op, root, items} as the
// ops would get them; the tasks and the requests are kept under the key of host and root. Only for a request to the page's own
// address (hosts), from the page itself (Origin), with the cookie jar holding token; anything else, and anything
// before token is known, is 403. An op that is not of the path is a bad request.
func keptHTTP(w http.ResponseWriter, r *http.Request, hosts map[string]bool, jar, token, host string) {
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
	if json.NewDecoder(http.MaxBytesReader(w, r.Body, 2*keptMax)).Decode(&q) == nil {
		switch r.URL.Path + " " + q.Op {
		case "/tasks tasks":
			if q.Root != "" {
				ans = tasksRead(tasksKey(host, q.Root), "")
			}
		case "/tasks taskssave":
			if q.Root != "" {
				ans = (&server{}).tasksWrite(tasksKey(host, q.Root), "", q.Items)
			}
		case "/meets meets":
			ans = meetsRead()
		case "/meets meetssave":
			ans = (&server{}).meetsWrite(q.Items)
		case "/prefs prefs":
			ans = prefsRead()
		case "/prefs prefssave":
			ans = (&server{}).prefsWrite(q.Items)
		case "/coins coins":
			ans = coinsRead()
		case "/coins coinssave":
			ans = (&server{}).coinsWrite(q.Items)
		case "/reqs reqs":
			if q.Root != "" {
				ans = reqsRead(tasksKey(host, q.Root))
			}
		case "/reqs reqssave":
			if q.Root != "" {
				ans = (&server{}).reqsWrite(tasksKey(host, q.Root), q.Items)
			}
		}
	}
	w.Header().Set("Content-Type", "application/json")
	w.Header().Set("Cache-Control", "no-store")
	_ = json.NewEncoder(w).Encode(ans)
}
