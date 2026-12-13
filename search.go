// Search across the folder, and a look at one place of a file without opening it.
package main

import (
	"bytes"
	"io/fs"
	"os"
	"path/filepath"
	"regexp"
	"strings"
	"time"
	"unicode"
	"unicode/utf8"
)

// ---------- search across the folder, and a look at a place without opening the file ----------

const (
	maxHits      = 400
	maxSearchLen = 1500 << 10 // files larger than this are skipped
)

// defPattern matches the lines that declare a name, in the languages the editor paints.
func defPattern(name string) *regexp.Regexp {
	n := regexp.QuoteMeta(name)
	mods := `(?:(?:export|default|declare|public|private|protected|static|async|readonly|abstract|override|get|set)\s+)*`
	return regexp.MustCompile(`(?:^|[^\p{L}\p{N}_$.])(?:function\*?|class|interface|type|enum|namespace|module|const|let|var|def|func|struct|trait|fn)\s+` + n + `(?:[^\p{L}\p{N}_$]|$)` +
		`|func\s*\([^)]*\)\s*` + n + `(?:[^\p{L}\p{N}_$]|$)` +
		`|^\s*` + mods + n + `\s*(?:<[^>]*>)?\s*\([^)]*\)\s*(?::\s*[^{;]+)?\{\s*$` +
		`|^\s*` + mods + n + `\s*[:=]\s*(?:async\s*)?(?:function\b|\([^)]*\)\s*(?::[^=]+)?=>|[\w$]+\s*=>)` +
		`|^\s*` + n + `\s+(?:struct|interface|func)\b`)
}

// search looks for a text in the files of the folder. With def set, the query
// is a name: only the whole name counts (not a part of a longer one), and the
// lines that declare it come first and are marked.
func (s *server) search(root, q string, def bool) map[string]any {
	hits := []map[string]any{}
	var defs []map[string]any
	var defRe *regexp.Regexp
	if def && nameRe.MatchString(q) {
		defRe = defPattern(q)
	}
	if len(strings.TrimSpace(q)) < 2 {
		return map[string]any{"ok": true, "hits": hits}
	}
	whole := defRe != nil
	fold := q == strings.ToLower(q) && defRe == nil
	deadline, cut, files := time.Now().Add(4*time.Second), false, 0
	_ = filepath.WalkDir(root, func(p string, d fs.DirEntry, err error) error {
		if err != nil {
			return nil
		}
		if d.IsDir() {
			if p != root && skipDirs[d.Name()] {
				return filepath.SkipDir
			}
			return nil
		}
		if !d.Type().IsRegular() {
			return nil
		}
		if len(hits) >= maxHits || time.Now().After(deadline) {
			cut = true
			return filepath.SkipAll
		}
		if st, err := d.Info(); err != nil || st.Size() > maxSearchLen || st.Size() == 0 {
			return nil
		}
		b, err := os.ReadFile(p)
		if err != nil || bytes.IndexByte(b[:min(len(b), 4096)], 0) >= 0 {
			return nil
		}
		hay := b
		if fold {
			hay = bytes.ToLower(b)
		}
		if !bytes.Contains(hay, []byte(q)) {
			return nil
		}
		found := false
		rel, _ := filepath.Rel(root, p)
		rel = filepath.ToSlash(rel)
		line, from := 1, 0
		for from <= len(b) && len(hits) < maxHits {
			end := bytes.IndexByte(b[from:], '\n')
			if end < 0 {
				end = len(b) - from
			}
			if at := findIn(b[from:from+end], q, fold, whole); at >= 0 {
				found = true
				text := strings.TrimRight(string(b[from:from+end]), "\r")
				lead := len(text) - len(strings.TrimLeft(text, " \t"))
				start := lead
				if at-start > 60 { // a long line: keep the part around the match
					start = at - 60
				}
				stop := min(len(text), start+220)
				for start > 0 && !utf8.RuneStart(text[start]) {
					start--
				}
				for stop < len(text) && !utf8.RuneStart(text[stop]) {
					stop++
				}
				h := map[string]any{"path": rel, "line": line, "col": utf8.RuneCountInString(text[:min(at, len(text))]),
					"text": strings.ToValidUTF8(text[start:stop], "?"), "at": utf8.RuneCountInString(strings.ToValidUTF8(text[start:min(max(at, start), stop)], "?")), "n": utf8.RuneCountInString(q)}
				if defRe != nil && len(text) < 2000 && defRe.MatchString(text) {
					h["def"] = true
					defs = append(defs, h)
				} else {
					hits = append(hits, h)
				}
			}
			from += end + 1
			line++
		}
		if found {
			files++
		}
		return nil
	})
	return map[string]any{"ok": true, "hits": append(defs, hits...), "truncated": cut, "files": files, "defs": len(defs)}
}

// nameRe is a name: letters of any script, digits, _ and $.
var nameRe = regexp.MustCompile(`^[\p{L}\p{N}_$]{1,80}$`)

// isNameRune tells the runes a name is made of, as nameRe does.
func isNameRune(r rune) bool {
	return unicode.IsLetter(r) || unicode.IsNumber(r) || r == '_' || r == '$'
}

// maxMisses caps the places on one line where q is only a part of a longer name.
const maxMisses = 1000

// findIn is the byte offset of q in line, or -1. With whole only a place where
// q is not part of a longer name counts: the first such place on the line.
// With fold the line is lowered once and walked with two offsets, one in the
// lowered line and one in the line itself (lowering can change lengths).
func findIn(line []byte, q string, fold, whole bool) int {
	if !whole {
		return lineIndex(line, q, fold)
	}
	hay := line
	if fold {
		hay = bytes.ToLower(line)
	}
	i, j := 0, 0 // the same place: i in line, j in hay
	step := func() rune {
		r, w := utf8.DecodeRune(line[i:])
		if fold {
			j += utf8.RuneLen(unicode.ToLower(r)) // bytes.ToLower lowers rune by rune, a broken byte becomes U+FFFD
		} else {
			j += w
		}
		i += w
		return r
	}
	for miss := 0; miss < maxMisses && j <= len(hay); miss++ {
		k := bytes.Index(hay[j:], []byte(q))
		if k < 0 {
			return -1
		}
		k += j
		for j < k && i < len(line) {
			step()
		}
		at := i
		for j < k+len(q) && i < len(line) {
			step()
		}
		before, _ := utf8.DecodeLastRune(line[:at])
		after, _ := utf8.DecodeRune(line[i:])
		if (at == 0 || !isNameRune(before)) && (i == len(line) || !isNameRune(after)) {
			return at
		}
		for i < len(line) { // the rest of this longer name holds no whole q
			if r, _ := utf8.DecodeRune(line[i:]); !isNameRune(r) {
				break
			}
			step()
		}
	}
	return -1
}

// lineIndex is the byte offset of q in line, or -1. With fold the line is
// lowered by itself: lowering can change the length of a letter or of a broken
// byte, so the place found in the lowered line is walked back to the original.
func lineIndex(line []byte, q string, fold bool) int {
	if !fold {
		return bytes.Index(line, []byte(q))
	}
	at := bytes.Index(bytes.ToLower(line), []byte(q))
	if at < 0 {
		return -1
	}
	if bytes.IndexFunc(line, func(r rune) bool { return r >= utf8.RuneSelf }) < 0 {
		return at // plain ASCII keeps its length when lowered
	}
	i := 0
	for j := 0; j < at && i < len(line); { // bytes.ToLower lowers rune by rune, a broken byte becomes U+FFFD
		r, w := utf8.DecodeRune(line[i:])
		j += utf8.RuneLen(unicode.ToLower(r))
		i += w
	}
	return i
}

// peek returns a few lines around one place of a file, for a look without opening it.
func (s *server) peek(root, rel string, line int) map[string]any {
	p, err := resolveIn(root, rel)
	if err != nil {
		return fail(err.Error())
	}
	st, err := os.Stat(p)
	if err != nil || !st.Mode().IsRegular() || st.Size() > maxFile {
		return fail("not a file")
	}
	b, err := os.ReadFile(p)
	if err != nil || bytes.IndexByte(b, 0) >= 0 {
		return fail("not a text file")
	}
	lines := strings.Split(strings.ReplaceAll(strings.ToValidUTF8(string(b), "?"), "\r\n", "\n"), "\n")
	line = min(max(line, 1), len(lines)) // the file may have become shorter since it was searched
	from := max(1, line-120)             // enough around the place to scroll through in the little window
	to := min(len(lines), line+120)
	return map[string]any{"ok": true, "from": from, "lines": lines[from-1 : to]}
}
