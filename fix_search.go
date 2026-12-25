package main

import (
	"bytes"
	"io/fs"
	"os"
	"path"
	"path/filepath"
	"regexp"
	"strings"
	"sync"
	"time"
)

// The exports of the project by a search in its files, for the missing names
// the TypeScript service has no place for: it offers only what its program
// holds, as it holds it. A file out of the tsconfig's "files"/"include" is not
// there, and one the page opened once is there with the text it had then,
// whatever is on the disk now. "export *" and a default export without a name
// are not found this way.

const (
	searchMaxFiles = 5000
	searchMaxSize  = 200 << 10
)

var searchRead = os.ReadFile // a variable for the tests

// exportPlace is a file that exports the name; def: only as its default;
// plain: as a declaration of a value (export const name), the one kind that
// may be imported without asking.
type exportPlace struct {
	file       string
	def, plain bool
}

// fileExports is what is kept of a file read by exportSearch, good while the
// file has the same mtime and size.
type fileExports struct {
	mtime time.Time
	size  int64
	lines string // exportLines of its code
	sure  bool   // jsCode has read it to the end
}

// The files read by exportSearch, by path, at most searchMaxFiles: a search
// that is out of time leaves here what it has read, and the next one goes on
// from there (D349).
var (
	exportsMu  sync.Mutex
	exportsAll = map[string]fileExports{}
)

// exportsOf gives the exports of the file f, read again only when st says it
// has changed. When there are too many files, the ones the search has not
// seen go. false: it cannot be read.
func exportsOf(f string, st fs.FileInfo, seen map[string]bool) (fileExports, bool) {
	exportsMu.Lock()
	e, ok := exportsAll[f]
	exportsMu.Unlock()
	if ok && e.size == st.Size() && e.mtime.Equal(st.ModTime()) {
		return e, true
	}
	b, err := searchRead(f)
	if err != nil {
		return e, false
	}
	e = fileExports{mtime: st.ModTime(), size: st.Size(), sure: true}
	if bytes.Contains(b, []byte("export")) {
		code, sure := jsCode(string(b))
		e.lines, e.sure = exportLines(code), sure
	}
	exportsMu.Lock()
	defer exportsMu.Unlock()
	if _, ok := exportsAll[f]; !ok && len(exportsAll) >= searchMaxFiles {
		for k := range exportsAll {
			if !seen[k] {
				delete(exportsAll, k)
			}
		}
	}
	exportsAll[f] = e
	return e, true
}

// exportHead: an export up to where its names end: the braces of a list, or the
// words and the one byte after them (with the parameters of a default one,
// which tell a method from a call).
var exportHead = regexp.MustCompile(`^export\s+(?:(?:type\s+)?\{[^}]*\}?|default\s+(?:[\w$\s*]|[^\x00-\x7F])*(?:\([^)]*\)\s*)?(?s:.?)|(?:[\w$\s*]|[^\x00-\x7F])*(?s:.?))`)

// exportLines gives the exports of code, all that the expressions of
// exportSearch look at, each from the start of its line.
func exportLines(code string) string {
	var out strings.Builder // a copy: the text of the file is not held
	for i := 0; i < len(code); i++ {
		if strings.HasPrefix(code[i:], "export") {
			if h := exportHead.FindString(code[i:]); h != "" {
				if out.Len() > 0 {
					out.WriteByte('\n')
				}
				out.WriteString(h)
			}
		}
		k := strings.IndexByte(code[i:], '\n')
		if k < 0 {
			break
		}
		i += k
	}
	return out.String()
}

// exportSearch gives the files that export each of names, as the disk has them:
// those of the package p is in (the nearest package.json, else root), hidden
// folders, skipDirs and other work trees left out. false: not every file was
// looked at (end came, too many files, stop said so), there may be more.
func exportSearch(root, p string, names []string, end time.Time, stop func() bool) (map[string][]exportPlace, bool) {
	found, whole := map[string][]exportPlace{}, true
	type want struct {
		name              string
		plain, named, def *regexp.Regexp
	}
	var wants []want
	for _, n := range names {
		q := regexp.QuoteMeta(n)
		const kinds = `(?:abstract\s+)?(?:async\s+)?(?:const\s+enum|const|let|var|function\s*\*?|class|interface|type|enum|namespace)\s*\b`
		wants = append(wants, want{n,
			regexp.MustCompile(`(?m)^export\s+(?:const|let|var|(?:async\s+)?function(?:\s*\*)?|class|enum)\s*\b` + q + `(?:[^\w$]|$)`),
			regexp.MustCompile(`(?m)^export\s+(?:(?:declare\s+)?` + kinds + q + `(?:[^\w$]|$)|(?:type\s+)?\{(?:[^}]*[\s,])?` + q + `\s*[,}])`),
			regexp.MustCompile(`(?m)^export\s+default\s+(?:` + kinds + `)?` + q + `(?:[^\w$.(]|\s*\(\s*[^)]*\)\s*[:{]|$)`)})
	}
	js := strings.Contains(strings.ToLower(filepath.Ext(p)), "js")
	top := packageAbove(root, p, func(dir string) string {
		if isFile(filepath.Join(dir, "package.json")) {
			return dir
		}
		return ""
	})
	if top == "" {
		top = root
	}
	files, seen := 0, map[string]bool{}
	_ = filepath.WalkDir(top, func(f string, d fs.DirEntry, err error) error {
		n := ""
		if err == nil {
			n = d.Name()
		}
		switch {
		case !time.Now().Before(end) || files >= searchMaxFiles || stop():
			whole = false
			return filepath.SkipAll
		case err != nil:
			return nil
		case d.IsDir():
			if f != top && (skipDirs[n] || strings.HasPrefix(n, ".") || linkedTree(f)) {
				return filepath.SkipDir
			}
			return nil
		}
		ext := strings.ToLower(filepath.Ext(n))
		if f == p || !d.Type().IsRegular() || !fixExt[ext] || !js && strings.Contains(ext, "js") || strings.Contains(n, ".d.") {
			return nil
		}
		st, err := d.Info()
		if err != nil || st.Size() > searchMaxSize {
			return nil
		}
		files++
		seen[f] = true
		e, ok := exportsOf(f, st, seen)
		if !ok {
			return nil
		}
		for _, w := range wants {
			if !strings.Contains(e.lines, w.name) {
				continue
			}
			x := exportPlace{file: f}
			switch {
			case w.plain.MatchString(e.lines):
				x.plain = e.sure
			case w.named.MatchString(e.lines):
			case w.def.MatchString(e.lines):
				x.def = true
			default:
				continue
			}
			found[w.name] = append(found[w.name], x)
		}
		return nil
	})
	return found, whole
}

// jsCode gives text with its comments and the insides of its strings, regular
// expressions and templates blanked, byte for byte: what is left is code. Line
// ends inside comments and templates are blanked too, so a line that starts in
// one is not a line. false: a template or a comment has no end, the reading
// went wrong somewhere (a lone backtick in the text of JSX).
func jsCode(text string) (string, bool) {
	out := []byte(text)
	blank := func(a, b int) {
		for ; a < b && a < len(out); a++ {
			out[a] = ' '
		}
	}
	var depth []int // the open { of each ${ we are in; empty: plain code
	last := byte(0) // the last byte of code before i that is not a space
	word := 0       // where the word that ends at last starts
	i, n := 0, len(text)
	if strings.HasPrefix(text, "#!") {
		if i = strings.IndexByte(text, '\n'); i < 0 {
			i = n
		}
		blank(0, i)
	}
	isWord := func(c byte) bool {
		return c == '_' || c == '$' || c >= '0' && c <= '9' || c >= 'a' && c <= 'z' || c >= 'A' && c <= 'Z' || c >= 0x80
	}
	template := func(j int) (int, bool) { // from j inside a template to after its end or after ${
		for ; j < n; j++ {
			switch {
			case text[j] == '\\':
				j++
			case text[j] == '`':
				return j + 1, true
			case text[j] == '$' && j+1 < n && text[j+1] == '{':
				depth = append(depth, 0)
				return j + 2, true
			}
		}
		return n, false
	}
	for i < n {
		c, was, j, ok := text[i], len(depth), i+1, true
		switch {
		case c == '/' && j < n && text[j] == '/':
			if j = strings.IndexByte(text[i:], '\n'); j < 0 {
				j = n
			} else {
				j += i
			}
			blank(i, j)
			i = j
			continue
		case c == '/' && j < n && text[j] == '*':
			k := strings.Index(text[i+2:], "*/")
			if k < 0 {
				blank(i, n)
				return string(out), false
			}
			j = i + 2 + k + 2
			blank(i, j)
			i = j
			continue
		case c == '\'' || c == '"':
			for j < n && text[j] != c && text[j] != '\n' {
				if text[j] == '\\' {
					j++
				}
				j++
			}
			j = min(j, n)
			blank(i+1, j)
			if j < n && text[j] == c {
				j++
			}
		case c == '/' && jsRegexpAfter(last, text[word:i]):
			k, class := j, false
			for ; k < n && text[k] != '\n' && (class || text[k] != '/'); k++ {
				switch text[k] {
				case '\\':
					k++
				case '[':
					class = true
				case ']':
					class = false
				}
			}
			if k < n && text[k] == '/' { // else a division, or JSX
				blank(i+1, k)
				j = k + 1
			}
		case c == '`':
			j, ok = template(j)
			blank(i, j)
		case c == '{' && was > 0:
			depth[was-1]++
		case c == '}' && was > 0:
			if depth[was-1]--; depth[was-1] < 0 {
				depth = depth[:was-1]
				j, ok = template(j)
				blank(i, j)
			}
		}
		if was > 0 {
			blank(i, j)
		}
		if !ok {
			return string(out), false
		}
		if c != ' ' && c != '\t' && c != '\r' && c != '\n' {
			if !isWord(c) || !isWord(last) || i > 0 && !isWord(text[i-1]) {
				word = i
			}
			last = c
		}
		i = j
	}
	return string(out), len(depth) == 0
}

var jsBeforeRegexp = regexp.MustCompile(`^(?:return|typeof|case|in|of|delete|void|throw|new|else|do|yield|await)\s*$`)

// jsRegexpAfter: whether a / after the byte last starts a regular expression;
// word is the text from the last word on.
func jsRegexpAfter(last byte, word string) bool {
	return last == 0 || strings.IndexByte("(,=:[!&|?{};+-*%~^", last) >= 0 || jsBeforeRegexp.MatchString(word)
}

// On jsCode: an import statement (its names, the braces among them, the
// quotes of its source, the semicolon), and the directives the text starts with.
var (
	importStmt = regexp.MustCompile(`(?m)^import\b(\s*(?:[\w$*,\s]|[^\x00-\x7F])*(\{[^{}'"` + "`" + `;]*\})?\s*from\b)?\s*(['"])( *)['"][ \t]*(;?)`)
	headLines  = regexp.MustCompile(`^(?:\s*['"] *['"][ \t]*;?[ \t]*(?:\r?\n|$))*`)
	typeImport = regexp.MustCompile(`^\s+type\s*(?:[{*]|[\w$]+\s+from)`)
)

// importOf gives the import of name from x for the file p with text: into the
// braces of the import of that module when there is one, else a line after the
// last import, in the style of that one, the source relative. false: the text
// cannot be read well enough to say where.
func importOf(p, text, name string, x exportPlace) (importFix, bool) {
	rel, err := filepath.Rel(filepath.Dir(p), x.file)
	code, ok := jsCode(text)
	if err != nil || !ok {
		return importFix{}, false
	}
	bare := func(s string) string {
		return strings.TrimSuffix(path.Clean(sourceExt.ReplaceAllString(s, "")), "/index")
	}
	all := importStmt.FindAllStringSubmatchIndex(code, -1)
	src, nodeNext := sourceExt.ReplaceAllString(filepath.ToSlash(rel), ""), false
	for _, m := range all {
		s := text[m[8]:m[9]]
		nodeNext = nodeNext || strings.HasPrefix(s, ".") && strings.HasSuffix(s, ".js")
	}
	if nodeNext { // node16, nodenext: the file as it will run
		src += ".js"
	} else if s := strings.TrimSuffix(src, "/index"); s != src {
		src = s
	} else if src == "index" {
		src = "."
	}
	if !strings.HasPrefix(src, ".") {
		src = "./" + src
	}
	edit := func(at int, t string) (importFix, bool) {
		l, o := tsEnd(text[:at])
		return importFix{src, []tsEdit{{l, o, l, o, t}}}, true
	}
	for _, m := range all {
		if s := text[m[8]:m[9]]; x.def || m[4] < 0 || !strings.HasPrefix(s, ".") || bare(s) != bare(src) || typeImport.MatchString(code[m[2]:m[3]]) {
			continue
		}
		in := strings.TrimRight(code[m[4]+1:m[5]-1], " \t\r\n")
		at := m[4] + 1 + len(in)
		switch {
		case in == "":
			return edit(at, " "+name+" ")
		case !strings.HasSuffix(in, ","):
			return edit(at, ", "+name)
		}
		line := text[strings.LastIndexByte(text[:at], '\n')+1 : at]
		if !strings.Contains(code[at:m[5]], "\n") { // { a, }
			return edit(at, " "+name+",")
		}
		nl := "\n"
		if strings.Contains(text, "\r\n") {
			nl = "\r\n"
		}
		return edit(at, nl+line[:len(line)-len(strings.TrimLeft(line, " \t"))]+name+",")
	}
	quote, semi, nl, what := `"`, ";", "\n", "{ "+name+" }"
	if strings.Contains(text, "\r\n") {
		nl = "\r\n"
	}
	if x.def {
		what = name
	}
	at := len(headLines.FindString(code))
	if at == 0 && strings.HasPrefix(text, "#!") {
		at = nextLine(code, 0)
	}
	if len(all) > 0 {
		m := all[len(all)-1]
		quote, semi = text[m[6]:m[7]], text[m[10]:m[11]]
		at = nextLine(code, m[1])
	}
	line := "import " + what + " from " + quote + src + quote + semi + nl
	if at > 0 && code[at-1] != '\n' { // the import is the end of the text
		line = nl + line
	}
	return edit(at, line)
}

// nextLine gives where the line of code after the one with at starts.
func nextLine(code string, at int) int {
	if k := strings.IndexByte(code[at:], '\n'); k >= 0 {
		return at + k + 1
	}
	return len(code)
}
