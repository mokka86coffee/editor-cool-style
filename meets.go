package main

// Meetings: the strip's list of meetings (web/js/scene/strip.js). One list for the machine beacon was started
// on, the same for every project and port: ~/.beacon/meets.json (kept.go). Locally the page reads and writes it
// with ops meets/meetssave; under 'beacon ssh <host>' the far server keeps none (it refuses both ops) and the
// local beacon ssh process answers POST /meets on the page's own address from the same file (keptHTTP), so the
// meetings are the same with and without ssh and nothing is written on the far machine. Each meeting is kept
// exactly as the page sent it.

import (
	"encoding/json"
	"path/filepath"
)

// errMeetsFar is the answer of the far server of beacon ssh: the meetings are kept where beacon ssh runs.
const errMeetsFar = "meetings are kept on the machine beacon ssh runs on"

// meetsFile is ~/.beacon/meets.json; "" when there is no home folder.
func meetsFile() string {
	if d := beaconDir(); d != "" {
		return filepath.Join(d, "meets.json")
	}
	return ""
}

// meetsGet answers op "meets": the list, and whether the file is there (has).
func (s *server) meetsGet() map[string]any {
	if s.far {
		return fail(errMeetsFar)
	}
	return meetsRead()
}

// meetsSave answers op "meetssave": r.Items replaces the list.
func (s *server) meetsSave(r *request) map[string]any {
	if s.far {
		return fail(errMeetsFar)
	}
	return s.meetsWrite(r.Items)
}

func meetsRead() map[string]any {
	items, has := keptRead(meetsFile())
	return map[string]any{"ok": true, "items": items, "has": has}
}

func (s *server) meetsWrite(raw json.RawMessage) map[string]any {
	return s.keptWrite(beaconDir(), meetsFile(), raw, "meetings")
}
