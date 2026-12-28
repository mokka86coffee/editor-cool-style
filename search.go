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
// lines that declare it come first and are marked; the switches of the window
// (hw) do not matter then. A wrong pattern is the error "bad pattern".
func (s *server) search(root, q string, def bool, hw how) map[string]any {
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
	fold := defRe == nil && !hw.Case
	var m *matcher // nil: a plain text, looked for without regexp
	if defRe == nil && (hw.Word || hw.Re) {
		var err error
		if m, err = newMatcher(q, hw); err != nil {
			return fail("bad pattern")
		}
	}
	if fold {
		q = strings.ToLower(q) // the case is off: both sides are lowered
	}
	deadline, cut, files := time.Now().Add(4*time.Second), false, 0
	walkFiles(root, func(p string, d fs.DirEntry) error {
		if len(hits) >= maxHits || time.Now().After(deadline) {
			cut = true
			return filepath.SkipAll
		}
		if st, err := d.Info(); err != nil || st.Size() > maxSearchLen || st.Size() == 0 {
			return nil
		}
		b, err := os.ReadFile(p)
		if err != nil || looksBinary(b) {
			return nil
		}
		if !hw.Re || defRe != nil { // a pattern has no text to look for in the whole file first
			hay := b
			if fold {
				hay = bytes.ToLower(b)
			}
			if !bytes.Contains(hay, []byte(q)) {
				return nil
			}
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
			at, n := -1, 0
			if m != nil {
				at, n = m.find(bytes.TrimSuffix(b[from:from+end], []byte("\r")))
			} else if at = findIn(b[from:from+end], q, fold, whole); at >= 0 {
				n = utf8.RuneCountInString(q)
			}
			if at >= 0 {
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
					"text": strings.ToValidUTF8(text[start:stop], "?"), "at": utf8.RuneCountInString(strings.ToValidUTF8(text[start:min(max(at, start), stop)], "?")), "n": n}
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

// how is the three switches of the search window.
type how struct{ Case, Word, Re bool }

// matcher finds whole words and patterns, a line at a time.
type matcher struct {
	re     *regexp.Regexp
	strict *regexp.Regexp // with whole words: re between two runes that are not of a word, its group 1 is the place
}

const notWord = `[^\p{L}\p{N}_]`

func newMatcher(q string, hw how) (*matcher, error) {
	src := regexp.QuoteMeta(q)
	if hw.Re {
		src = q
	}
	pre := ""
	if !hw.Case {
		pre = "(?i)"
	}
	re, err := regexp.Compile(pre + src)
	if err != nil || !hw.Word {
		return &matcher{re: re}, err
	}
	strict, err := regexp.Compile(pre + `(?:^|` + notWord + `)(` + src + `)(?:` + notWord + `|$)`)
	return &matcher{re: re, strict: strict}, err
}

// find is the byte offset of the first match in line and its length in runes,
// or -1. An empty match is none. A whole word is a match whose edges are not
// inside a word, as \b, for letters of any script. RE2 has no look-around, so
// strict finds what re alone would cut short (name|nameFrom at nameFrom), and re
// what has no word at its edge ("foo(" before a letter).
func (m *matcher) find(line []byte) (int, int) {
	at, end := -1, 0
	for _, p := range m.re.FindAllIndex(line, -1) {
		if p[0] < p[1] && (m.strict == nil || wordEdge(line, p[0]) && wordEdge(line, p[1])) {
			at, end = p[0], p[1]
			break
		}
	}
	if m.strict != nil {
		for _, p := range m.strict.FindAllSubmatchIndex(line, -1) {
			if p[2] < p[3] {
				if at < 0 || p[2] < at {
					at, end = p[2], p[3]
				}
				break
			}
		}
	}
	if at < 0 {
		return -1, 0
	}
	return at, utf8.RuneCount(line[at:end])
}

// wordEdge tells that the place i of line is not inside a word.
func wordEdge(line []byte, i int) bool {
	before, _ := utf8.DecodeLastRune(line[:i])
	after, _ := utf8.DecodeRune(line[i:])
	return !isWordRune(before) || !isWordRune(after)
}

func isWordRune(r rune) bool { return r != '$' && isNameRune(r) }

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
	b, _, err := readText(root, rel, maxFile)
	if err == errTooLarge {
		err = errNotFile
	}
	if err == errNoRead || bytes.IndexByte(b, 0) >= 0 {
		return fail("not a text file")
	}
	if err != nil {
		return fail(err.Error())
	}
	lines := strings.Split(plainText(b), "\n")
	line = min(max(line, 1), len(lines)) // the file may have become shorter since it was searched
	from := max(1, line-120)             // enough around the place to scroll through in the little window
	to := min(len(lines), line+120)
	return map[string]any{"ok": true, "from": from, "lines": lines[from-1 : to]}
}
