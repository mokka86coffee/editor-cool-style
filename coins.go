package main

// Positions of the coins: what the owner paid for a coin and how much was put in (web/js/scene/strip.js posSync).
// One list for the machine beacon was started on, the same for every project and port: ~/.beacon/coins.json
// (kept.go), objects {t, in, sum}: the ticker, the price of entry, the sum, both in dollars. The list of the coins
// shown is a setting (prefs.go). Locally the page reads and writes it with ops coins/coinssave; under
// 'beacon ssh <host>' the far server refuses both and the local beacon ssh process answers POST /coins from the
// same file (keptHTTP), as with the meetings (meets.go).

import (
	"encoding/json"
	"os"
	"path/filepath"
)

// errCoinsFar is the answer of the far server of beacon ssh: the positions are kept where beacon ssh runs.
const errCoinsFar = "positions are kept on the machine beacon ssh runs on"

// coinsFile is ~/.beacon/coins.json; "" when there is no home folder.
func coinsFile() string {
	if d := beaconDir(); d != "" {
		return filepath.Join(d, "coins.json")
	}
	return ""
}

// coinsGet answers op "coins": the list, and whether the file is there (has).
func (s *server) coinsGet() map[string]any {
	if s.far {
		return fail(errCoinsFar)
	}
	return coinsRead()
}

// coinsSave answers op "coinssave": r.Items replaces the list.
func (s *server) coinsSave(r *request) map[string]any {
	if s.far {
		return fail(errCoinsFar)
	}
	return s.coinsWrite(r.Items)
}

func coinsRead() map[string]any {
	items, has := keptRead(coinsFile())
	return map[string]any{"ok": true, "items": items, "has": has}
}

// coinsWrite replaces the list. A file that is no list (edited by hand) is put aside as coins.json.bad first: the
// page has read it as empty, and the positions in it would be gone.
func (s *server) coinsWrite(raw json.RawMessage) map[string]any {
	if p := coinsFile(); p != "" && keptParse(raw) != nil {
		if b, err := os.ReadFile(p); err == nil && keptParse(b) == nil {
			_ = os.Rename(p, p+".bad")
		}
	}
	return s.keptWrite(beaconDir(), coinsFile(), raw, "positions")
}
