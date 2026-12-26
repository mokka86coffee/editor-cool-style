// Command winicon draws Beacon's icon and writes the two files that hold it:
// rsrc_windows_amd64.syso, which go build links into beacon.exe by itself, and
// web/favicon.ico for the browser tab. Run it in the repository root after a
// change of the drawing: go run ./tools/winicon
package main

import (
	"bytes"
	"encoding/binary"
	"image"
	"image/color"
	"image/png"
	"log"
	"math"
	"os"
)

func main() {
	log.SetFlags(0)
	var pics []pic
	for _, size := range []int{16, 24, 32, 48, 64, 256} {
		m := draw(size)
		if size == 256 { // the only size Windows reads as PNG everywhere; the rest are plain bitmaps
			var b bytes.Buffer
			if err := png.Encode(&b, m); err != nil {
				log.Fatal(err)
			}
			pics = append(pics, pic{size, b.Bytes()})
		} else {
			pics = append(pics, pic{size, dib(m)})
		}
	}
	for name, data := range map[string][]byte{"web/favicon.ico": ico(pics), "rsrc_windows_amd64.syso": object(pics)} {
		if err := os.WriteFile(name, data, 0o644); err != nil {
			log.Fatal(err)
		}
		log.Printf("%s: %d bytes", name, len(data))
	}
}

// ---------- the drawing: a dark plate, the beacon's ring with a gap, the fire ----------

type rgb struct{ r, g, b float64 }

var (
	plateIn  = rgb{34, 26, 24}    // the plate near the fire
	plateOut = rgb{11, 15, 20}    // the plate at its edge
	orange   = rgb{255, 154, 60}  // #ff9a3c, the scene's ring (RD_DEF in web/js/scene/radar.js)
	fire     = rgb{255, 244, 226} // the middle of the fire
)

func mix(a, b rgb, k float64) rgb {
	k = math.Max(0, math.Min(1, k))
	return rgb{a.r + (b.r-a.r)*k, a.g + (b.g-a.g)*k, a.b + (b.b-a.b)*k}
}

// shape: the measures of the drawing as parts of the icon's side. Small icons
// get a thicker ring, a bigger fire and less glow, else they turn to mush.
type shape struct{ corner, ring, line, gap, dot, glow, rim float64 }

func shapeOf(size int) shape {
	switch {
	case size <= 16:
		return shape{corner: .19, ring: .345, line: .125, gap: .62, dot: .135, glow: .30, rim: 0}
	case size <= 32:
		return shape{corner: .20, ring: .330, line: .105, gap: .50, dot: .125, glow: .45, rim: 0}
	default:
		return shape{corner: .22, ring: .315, line: .080, gap: .40, dot: .105, glow: .60, rim: .012}
	}
}

// at is the colour of the point x, y (from the middle, y down) and whether the plate covers it.
func (s shape) at(x, y float64) (rgb, bool) {
	const half = .5
	qx, qy := math.Abs(x)-(half-s.corner), math.Abs(y)-(half-s.corner)
	edge := math.Hypot(math.Max(qx, 0), math.Max(qy, 0)) + math.Min(math.Max(qx, qy), 0) - s.corner // below 0 inside the plate
	if edge > 0 {
		return rgb{}, false
	}
	r := math.Hypot(x, y)
	c := mix(plateIn, plateOut, r/.5)
	if edge > -s.rim {
		c = mix(c, orange, .35)
	}
	// the ring's glow, then the fire's
	fromRing := s.fromRing(x, y, r)
	c = mix(c, orange, .30*s.glow*math.Exp(-math.Pow(math.Max(fromRing, 0)/.045, 2)))
	c = mix(c, orange, s.glow*math.Exp(-math.Pow(r/(s.dot*1.7), 2)))
	if fromRing <= 0 {
		c = orange
	}
	if r <= s.dot {
		c = mix(fire, rgb{255, 196, 120}, math.Pow(r/s.dot, 3))
	}
	return c, true
}

// fromRing is the distance to the ring's line, below 0 on it. The gap looks up
// and to the right; the ends of the line are round.
func (s shape) fromRing(x, y, r float64) float64 {
	const mid = -math.Pi / 4
	a := math.Remainder(math.Atan2(y, x)-mid, 2*math.Pi)
	if math.Abs(a) >= s.gap {
		return math.Abs(r-s.ring) - s.line/2
	}
	end := mid + math.Copysign(s.gap, a)
	return math.Hypot(x-s.ring*math.Cos(end), y-s.ring*math.Sin(end)) - s.line/2
}

// draw paints the icon; every pixel is the mean of n×n points in it.
func draw(size int) *image.NRGBA {
	const n = 16
	s, m := shapeOf(size), image.NewNRGBA(image.Rect(0, 0, size, size))
	for py := 0; py < size; py++ {
		for px := 0; px < size; px++ {
			var sum rgb
			in := 0.0
			for i := 0; i < n*n; i++ {
				x := (float64(px)+(float64(i%n)+.5)/n)/float64(size) - .5
				y := (float64(py)+(float64(i/n)+.5)/n)/float64(size) - .5
				if c, ok := s.at(x, y); ok {
					sum.r, sum.g, sum.b, in = sum.r+c.r, sum.g+c.g, sum.b+c.b, in+1
				}
			}
			if in > 0 {
				b := func(v float64) uint8 { return uint8(math.Round(v / in)) }
				m.SetNRGBA(px, py, color.NRGBA{R: b(sum.r), G: b(sum.g), B: b(sum.b), A: uint8(math.Round(255 * in / (n * n)))})
			}
		}
	}
	return m
}

// ---------- the files ----------

// pic is one size of the icon, as both files hold it.
type pic struct {
	size int
	data []byte
}

// put appends the values to b, little-endian.
func put(b *bytes.Buffer, vs ...any) {
	for _, v := range vs {
		if err := binary.Write(b, binary.LittleEndian, v); err != nil {
			log.Fatal(err)
		}
	}
}

// dib is m as an icon's bitmap: a header with a doubled height, 32-bit rows
// from the bottom up, then the 1-bit mask of the clear pixels.
func dib(m *image.NRGBA) []byte {
	size := m.Bounds().Dx()
	stride := (size + 31) / 32 * 4
	var b bytes.Buffer
	put(&b, uint32(40), int32(size), int32(2*size), uint16(1), uint16(32), uint32(0), uint32(4*size*size+stride*size), [4]uint32{})
	mask := make([]byte, stride*size)
	for row := 0; row < size; row++ {
		for x := 0; x < size; x++ {
			c := m.NRGBAAt(x, size-1-row)
			b.Write([]byte{c.B, c.G, c.R, c.A})
			if c.A == 0 {
				mask[row*stride+x/8] |= 0x80 >> (x % 8)
			}
		}
	}
	b.Write(mask)
	return b.Bytes()
}

// list is the table of the pictures: an .ico file's ends each line with the
// picture's place in the file, the resource's with the picture's id.
func list(pics []pic, last func(i int) any) []byte {
	var b bytes.Buffer
	put(&b, uint16(0), uint16(1), uint16(len(pics)))
	for i, p := range pics {
		put(&b, uint8(p.size), uint8(p.size), uint16(0), uint16(1), uint16(32), uint32(len(p.data)), last(i)) // 256 is written as 0
	}
	return b.Bytes()
}

func ico(pics []pic) []byte {
	at := uint32(6 + 16*len(pics))
	b := list(pics, func(i int) any {
		here := at
		at += uint32(len(pics[i].data))
		return here
	})
	for _, p := range pics {
		b = append(b, p.data...)
	}
	return b
}

// object is a COFF object for amd64 with one section, .rsrc: every picture as
// RT_ICON 1, 2, … and their list as RT_GROUP_ICON 1. The section holds the
// directories (type → id → language), the data entries, then the data. A data
// entry must hold an address in the finished exe, so each has a relocation.
func object(pics []pic) []byte {
	const (
		dirLen, entryLen, leafLen = 16, 8, 16
		sub                       = 1 << 31 // the entry leads to another directory
		english                   = 0x0409
	)
	type kind struct {
		id    uint32
		datas [][]byte
	}
	icons := kind{id: 3}
	for _, p := range pics {
		icons.datas = append(icons.datas, p.data)
	}
	kinds := []kind{icons, {id: 14, datas: [][]byte{list(pics, func(i int) any { return uint16(i + 1) })}}}

	all := len(pics) + 1
	idDirs := dirLen + entryLen*len(kinds)                // the directories of ids, one per kind
	langDirs := idDirs + dirLen*len(kinds) + entryLen*all // the directories of languages, one per resource
	leaves := langDirs + (dirLen+entryLen)*all            // the data entries
	at := leaves + leafLen*all                            // the data
	var top, ids, langs, leaf, data, relocs bytes.Buffer
	dir := func(b *bytes.Buffer, n int) { put(b, [3]uint32{}, uint16(0), uint16(n)) }
	dir(&top, len(kinds))
	n := 0
	for _, k := range kinds {
		put(&top, k.id, uint32(sub|(idDirs+ids.Len())))
		dir(&ids, len(k.datas))
		for i, d := range k.datas {
			put(&ids, uint32(i+1), uint32(sub|(langDirs+langs.Len())))
			dir(&langs, 1)
			put(&langs, uint32(english), uint32(leaves+leafLen*n))
			put(&relocs, uint32(leaves+leafLen*n), uint32(0), uint16(3)) // the entry's first field, symbol 0, IMAGE_REL_AMD64_ADDR32NB
			put(&leaf, uint32(at+data.Len()), uint32(len(d)), uint32(0), uint32(0))
			data.Write(d)
			data.Write(make([]byte, -len(d)&7))
			n++
		}
	}
	sec := bytes.Join([][]byte{top.Bytes(), ids.Bytes(), langs.Bytes(), leaf.Bytes(), data.Bytes()}, nil)

	const headers = 20 + 40
	name := [8]byte{'.', 'r', 's', 'r', 'c'}
	var b bytes.Buffer
	symbols := uint32(headers + len(sec) + relocs.Len())
	put(&b, uint16(0x8664), uint16(1), uint32(0), symbols, uint32(1), uint16(0), uint16(0))
	put(&b, name, uint32(0), uint32(0), uint32(len(sec)), uint32(headers), uint32(headers+len(sec)), uint32(0), uint16(all), uint16(0), uint32(0x40000040)) // initialized data, read only
	b.Write(sec)
	b.Write(relocs.Bytes())
	put(&b, name, uint32(0), int16(1), uint16(0), uint8(3), uint8(0)) // the symbol of the section itself, static
	put(&b, uint32(4))                                                // no long names
	return b.Bytes()
}
