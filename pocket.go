package main

// The pocket: pieces of code the page keeps as cards (web/js/tools/pocket.js). They are kept in
// ~/.beacon/pocket, outside every project, on the machine the server runs on (over ssh: the remote
// one; remoteClean never touches this folder): pinned cards in pinned.json, shared by all projects,
// the others in <hash of the project folder>.json. A card keeps its code, the path it came from
// (from the project's root), the number and the trimmed text of the line it started at, the pinned flag and, once it was dragged, its
// place in the window.

import (
	"crypto/sha256"
	"encoding/hex"
	"encoding/json"
	"os"
	"path/filepath"
)

const (
	pocketMax     = 9         // cards in one file at most
	pocketCode    = 32 << 10  // bytes of code in one card at most
	pocketLine    = 1 << 10   // bytes of path and of first line at most
	pocketPosMax  = 10000     // a position is x and y in 1/10000 of the window
	pocketTextMax = 400 << 10 // the whole request at most
)

type pocketCard struct {
	Code  string `json:"code"`
	Path  string `json:"path"`
	Line  int    `json:"line"`
	First string `json:"first"`
	Pin   bool   `json:"pin"`
	Root  string `json:"root,omitempty"` // the project the card was made in, as the page names it (request.Root): a pinned card goes to its place only there
	Pos   []int  `json:"pos,omitempty"`  // [x, y] of the top left corner in 1/10000 of the window; empty: in the row under the code
}

// pocketDir is ~/.beacon/pocket; "" when there is no home folder.
func pocketDir() string {
	home, err := os.UserHomeDir()
	if err != nil || home == "" {
		return ""
	}
	return filepath.Join(home, ".beacon", "pocket")
}

// pocketFiles names the file of pinned cards and the file of the project's own cards.
func pocketFiles(dir, root string) (pinned, own string) {
	h := sha256.Sum256([]byte(root))
	return filepath.Join(dir, "pinned.json"), filepath.Join(dir, hex.EncodeToString(h[:8])+".json")
}

// pocketRead reads one file of cards; a missing or broken file is no cards, and only cards that
// pass pocketOK and have the expected pinned flag are taken.
func pocketRead(p string, pin bool) []pocketCard {
	b, err := os.ReadFile(p)
	if err != nil || len(b) > pocketTextMax {
		return nil
	}
	var all []pocketCard
	if json.Unmarshal(b, &all) != nil {
		return nil
	}
	out := []pocketCard{}
	for _, c := range all {
		if pocketOK(c) && c.Pin == pin && len(out) < pocketMax {
			out = append(out, c)
		}
	}
	return out
}

func pocketOK(c pocketCard) bool {
	return c.Code != "" && len(c.Code) <= pocketCode && len(c.Path) <= pocketLine && len(c.First) <= pocketLine && len(c.Root) <= pocketLine && c.Line >= 0 && (len(c.Pos) == 0 || len(c.Pos) == 2 && c.Pos[0] >= 0 && c.Pos[0] <= pocketPosMax && c.Pos[1] >= 0 && c.Pos[1] <= pocketPosMax)
}

// pocketGet answers op "pocket": the pinned cards, then the project's own.
func (s *server) pocketGet(root string) map[string]any {
	dir := pocketDir()
	if dir == "" {
		return map[string]any{"ok": true, "cards": []pocketCard{}}
	}
	pp, op := pocketFiles(dir, root)
	return map[string]any{"ok": true, "cards": append(pocketRead(pp, true), pocketRead(op, false)...)}
}

// pocketSave answers op "pocketsave": r.Text is every card the page has, as JSON. The pinned ones
// replace pinned.json, the others the project's file; each file is written whole through a
// temporary file and a rename.
func (s *server) pocketSave(r *request, root string) map[string]any {
	if len(r.Text) > pocketTextMax {
		return fail("pocket too big")
	}
	var all []pocketCard
	if err := json.Unmarshal([]byte(r.Text), &all); err != nil {
		return fail("bad pocket")
	}
	pin, own := []pocketCard{}, []pocketCard{}
	for _, c := range all {
		if !pocketOK(c) {
			return fail("bad pocket")
		}
		if c.Pin {
			pin = append(pin, c)
		} else {
			own = append(own, c)
		}
	}
	if len(pin) > pocketMax || len(own) > pocketMax {
		return fail("pocket too big")
	}
	dir := pocketDir()
	if dir == "" || os.MkdirAll(dir, 0o700) != nil {
		return fail("write failed")
	}
	pp, op := pocketFiles(dir, root)
	for _, f := range []struct {
		p string
		c []pocketCard
	}{{pp, pin}, {op, own}} {
		b, _ := json.Marshal(f.c)
		if s.writeRenamed(f.p, string(b), 0o600) != nil {
			return fail("write failed")
		}
	}
	return map[string]any{"ok": true}
}
