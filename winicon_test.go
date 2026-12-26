package main

import (
	"bytes"
	"debug/pe"
	"encoding/binary"
	"image/png"
	"net/http"
	"os"
	"slices"
	"testing"
)

// ---------- D390: beacon.exe has an icon of its own (rsrc_windows_amd64.syso, made by tools/winicon) ----------

// iconSizes: the pictures the icon must hold, smallest first.
var iconSizes = []int{16, 24, 32, 48, 64, 256}

// rsrcLeaves reads a .rsrc section: resource type → id → data. rva is the
// address the data offsets count from: the section's own in an exe, 0 in an object.
func rsrcLeaves(t *testing.T, d []byte, rva uint32) map[uint32]map[uint32][]byte {
	t.Helper()
	le := binary.LittleEndian
	type entry struct{ id, off uint32 }
	dir := func(at uint32) (es []entry) {
		n := uint32(le.Uint16(d[at+12:])) + uint32(le.Uint16(d[at+14:]))
		for i := uint32(0); i < n; i++ {
			es = append(es, entry{le.Uint32(d[at+16+8*i:]), le.Uint32(d[at+20+8*i:])})
		}
		return es
	}
	const sub = 1 << 31 // the entry leads to another directory
	out := map[uint32]map[uint32][]byte{}
	for _, typ := range dir(0) {
		out[typ.id] = map[uint32][]byte{}
		for _, name := range dir(typ.off &^ sub) {
			langs := dir(name.off &^ sub)
			if typ.off&sub == 0 || name.off&sub == 0 || len(langs) != 1 || langs[0].id != 0x0409 || langs[0].off&sub != 0 {
				t.Fatalf("resource %d/%d: languages %+v", typ.id, name.id, langs)
			}
			at := le.Uint32(d[langs[0].off:]) - rva
			out[typ.id][name.id] = d[at : at+le.Uint32(d[langs[0].off+4:])]
		}
	}
	return out
}

// checkIcon: the group with id 1 names one picture of every size, each is in
// the resources and holds what its size asks for.
func checkIcon(t *testing.T, res map[uint32]map[uint32][]byte) {
	t.Helper()
	const rtIcon, rtGroupIcon = 3, 14
	le := binary.LittleEndian
	g := res[rtGroupIcon][1]
	if len(g) != 6+14*len(iconSizes) || le.Uint16(g[2:]) != 1 || int(le.Uint16(g[4:])) != len(iconSizes) || len(res[rtIcon]) != len(iconSizes) {
		t.Fatalf("RT_GROUP_ICON 1: % x, %d pictures", g, len(res[rtIcon]))
	}
	var got []int
	for e := g[6:]; len(e) > 0; e = e[14:] {
		size := int(e[0])
		if size == 0 {
			size = 256
		}
		got = append(got, size)
		p := res[rtIcon][uint32(le.Uint16(e[12:]))]
		if len(p) == 0 || len(p) != int(le.Uint32(e[8:])) {
			t.Fatalf("%d: %d bytes, the group says %d", size, len(p), le.Uint32(e[8:]))
		}
		if size == 256 {
			m, err := png.Decode(bytes.NewReader(p))
			if err != nil || m.Bounds().Dx() != 256 || m.Bounds().Dy() != 256 {
				t.Fatalf("256: not a 256×256 PNG: %v", err)
			}
			continue
		}
		mask := (size + 31) / 32 * 4 * size
		if le.Uint32(p) != 40 || int(le.Uint32(p[4:])) != size || int(le.Uint32(p[8:])) != 2*size || le.Uint16(p[14:]) != 32 || len(p) != 40+4*size*size+mask {
			t.Fatalf("%d: not a 32-bit picture with a mask: % x, %d bytes", size, p[:40], len(p))
		}
	}
	if !slices.Equal(got, iconSizes) {
		t.Fatalf("sizes %v, want %v", got, iconSizes)
	}
}

func TestWinIconObject(t *testing.T) {
	f, err := pe.Open("rsrc_windows_amd64.syso")
	if err != nil {
		t.Fatal(err)
	}
	defer f.Close()
	s := f.Section(".rsrc")
	if f.Machine != pe.IMAGE_FILE_MACHINE_AMD64 || s == nil {
		t.Fatalf("machine %#x, .rsrc %v", f.Machine, s)
	}
	d, err := s.Data()
	if err != nil {
		t.Fatal(err)
	}
	checkIcon(t, rsrcLeaves(t, d, 0))
	if len(s.Relocs) != len(iconSizes)+1 { // one per picture and one for the group: without it the exe points nowhere
		t.Fatalf("%d relocations", len(s.Relocs))
	}
	const addr32NB = 3 // IMAGE_REL_AMD64_ADDR32NB
	for _, r := range s.Relocs {
		if r.Type != addr32NB {
			t.Fatalf("relocation %+v", r)
		}
	}
}

// TestWinIconExe checks a built program: BEACON_EXE=<path to beacon.exe>.
func TestWinIconExe(t *testing.T) {
	exe := os.Getenv("BEACON_EXE")
	if exe == "" {
		t.Skip("BEACON_EXE is not set")
	}
	f, err := pe.Open(exe)
	if err != nil {
		t.Fatal(err)
	}
	defer f.Close()
	dir := f.OptionalHeader.(*pe.OptionalHeader64).DataDirectory[pe.IMAGE_DIRECTORY_ENTRY_RESOURCE]
	s := f.Section(".rsrc")
	if s == nil || dir.Size == 0 || dir.VirtualAddress != s.VirtualAddress {
		t.Fatalf("resource directory %+v, .rsrc %v", dir, s)
	}
	d, err := s.Data()
	if err != nil {
		t.Fatal(err)
	}
	checkIcon(t, rsrcLeaves(t, d, s.VirtualAddress))
	t.Logf("resource directory at %#x, %d bytes", dir.VirtualAddress, dir.Size)
}

// The tab shows the same icon; without the cookie nothing tells that Beacon is here.
func TestFavicon(t *testing.T) {
	s := keyServer()
	w := hit(s, "GET", "/favicon.ico", map[string]string{"Cookie": "beacon1=cookie-secret"})
	if w.Code != http.StatusOK || w.Header().Get("Content-Type") != "image/x-icon" || !bytes.HasPrefix(w.Body.Bytes(), []byte{0, 0, 1, 0, byte(len(iconSizes)), 0}) {
		t.Fatalf("%d %q %d bytes", w.Code, w.Header().Get("Content-Type"), w.Body.Len())
	}
	if w := hit(s, "GET", "/favicon.ico", nil); w.Code != http.StatusNoContent || w.Body.Len() != 0 {
		t.Fatalf("without the cookie: %d, %d bytes", w.Code, w.Body.Len())
	}
	if b, _ := page(); !bytes.Contains(b, []byte(`<link rel="icon" href="/favicon.ico">`)) {
		t.Fatal("the page does not name its icon")
	}
}
