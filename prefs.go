package main

// Settings: the coins, the city of the weather, the focus and the switches of the menu (the keys are PREFS in
// web/js/store.js). One set for the machine beacon was started on, the same for every project and port:
// ~/.beacon/prefs.json (kept.go), a list of one object, localStorage key -> its string. Locally the page reads and
// writes it with ops prefs/prefssave; under 'beacon ssh <host>' the far server refuses both and the local beacon
// ssh process answers POST /prefs from the same file (keptHTTP), as with the meetings (meets.go).

import (
	"encoding/json"
	"path/filepath"
)

// errPrefsFar is the answer of the far server of beacon ssh: the settings are kept where beacon ssh runs.
const errPrefsFar = "settings are kept on the machine beacon ssh runs on"

// prefsFile is ~/.beacon/prefs.json; "" when there is no home folder.
func prefsFile() string {
	if d := beaconDir(); d != "" {
		return filepath.Join(d, "prefs.json")
	}
	return ""
}

// prefsGet answers op "prefs": the set, and whether the file is there (has).
func (s *server) prefsGet() map[string]any {
	if s.far {
		return fail(errPrefsFar)
	}
	return prefsRead()
}

// prefsSave answers op "prefssave": r.Items replaces the set.
func (s *server) prefsSave(r *request) map[string]any {
	if s.far {
		return fail(errPrefsFar)
	}
	return s.prefsWrite(r.Items)
}

func prefsRead() map[string]any {
	items, has := keptRead(prefsFile())
	return map[string]any{"ok": true, "items": items, "has": has}
}

func (s *server) prefsWrite(raw json.RawMessage) map[string]any {
	return s.keptWrite(beaconDir(), prefsFile(), raw, "settings")
}
