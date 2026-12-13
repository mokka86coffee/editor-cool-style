package main

import (
	"encoding/json"
	"os"
	"path"
	"path/filepath"
	"regexp"
	"sort"
	"strings"
	"unicode/utf8"
)

// ---------- def: the block of code that declares a name, and nothing around it ----------
//
// The page asks with the file it is in, the name under the pointer, the line
// and (for a.b) what stands before the dot. The answer is either "this line
// declares it" (the page then lists where it is used) or the declaration's own
// lines: found through the imports of that file, then in the file itself, and
// only then by looking through the whole folder.

const (
	maxDefLines = 600   // a longer block is cut, and the page says so
	maxDefs     = 12    // candidates handed out when the import did not lead to one file
	maxDefScan  = 20000 // lines looked through for the end of a block
	defWindow   = 40    // lines shown when the block could not be delimited
)

var (
	defNameRe   = regexp.MustCompile(`^[A-Za-z_$][\w$]{0,79}$`)
	importRe    = regexp.MustCompile(`\bimport\s+(?:type\s+)?([^'";]*?)\s*\bfrom\s*['"]([^'"\n]+)['"]`)
	importEqRe  = regexp.MustCompile(`\bimport\s+([\w$]+)\s*=\s*require\(\s*['"]([^'"\n]+)['"]\s*\)`)
	requireRe   = regexp.MustCompile(`\b(?:const|let|var)\s+(\{[^}]*\}|[\w$]+)\s*=\s*require\(\s*['"]([^'"\n]+)['"]\s*\)`)
	exportRe    = regexp.MustCompile(`\bexport\s+(?:type\s+)?\{([^}]*)\}(?:\s*from\s*['"]([^'"\n]+)['"])?`)
	exportAllRe = regexp.MustCompile(`\bexport\s+(?:type\s+)?\*\s*(?:as\s+([\w$]+)\s+)?from\s*['"]([^'"\n]+)['"]`)
	exportDefRe = regexp.MustCompile(`(?m)^[ \t]*(?:export\s+default|module\.exports\s*=)\s*(.*)$`)
	identOnlyRe = regexp.MustCompile(`^([A-Za-z_$][\w$]*)\s*;?\s*$`)
	asRe        = regexp.MustCompile(`\s+as\s+|\s*:\s*`)
	jsExts      = []string{".ts", ".tsx", ".d.ts", ".js", ".jsx", ".mjs", ".cjs", ".vue", ".svelte"}
	contWords   = map[string]bool{"extends": true, "implements": true, "return": true, "typeof": true, "new": true, "in": true, "of": true, "as": true, "is": true, "keyof": true, "infer": true, "await": true, "yield": true, "else": true, "satisfies": true, "instanceof": true}
	regexWords  = map[string]bool{"return": true, "typeof": true, "case": true, "in": true, "of": true, "delete": true, "void": true, "throw": true, "new": true, "else": true, "do": true, "instanceof": true, "yield": true, "await": true}
	stmtWordRe  = regexp.MustCompile(`^(?:export|declare|function|class|interface|type|enum|const|let|var|async|abstract|namespace|module|func|struct|def|fn|impl|trait)\b`)
	nextContRe  = regexp.MustCompile(`^(?:extends|implements|instanceof|in|of|as|satisfies)(?:[^\w$]|$)`)
)

// langKind tells how the blocks of a file are delimited: "js" and "c" by
// brackets, "go" by brackets and the end of the line, "py" by indentation.
func langKind(p string) string {
	switch strings.ToLower(path.Ext(p)) {
	case ".ts", ".tsx", ".js", ".jsx", ".mjs", ".cjs", ".mts", ".cts", ".vue", ".svelte":
		return "js"
	case ".go":
		return "go"
	case ".py", ".pyi":
		return "py"
	case ".java", ".c", ".h", ".cc", ".cpp", ".hpp", ".cs", ".rs", ".kt", ".swift", ".php", ".dart", ".scala", ".css", ".scss", ".less":
		return "c"
	}
	return ""
}

// binding is one name a file takes from another module.
type binding struct {
	local, orig, spec string
	whole             bool // the module itself: a default or namespace import, or a plain require
	l0, l1            int  // the lines of the statement, from 1
}

func lineOf(src string, at int) int { return strings.Count(src[:at], "\n") + 1 }

// clause splits "a, b as c, type d" (or the "a, b: c" of a require) into pairs of original and local name.
func clause(s string) [][2]string {
	var out [][2]string
	for _, it := range strings.Split(s, ",") {
		it = strings.TrimSpace(it)
		it = strings.TrimSpace(strings.TrimPrefix(it, "type "))
		if it == "" {
			continue
		}
		p := asRe.Split(it, 2)
		a, b := strings.TrimSpace(p[0]), strings.TrimSpace(p[len(p)-1])
		if defNameRe.MatchString(a) && defNameRe.MatchString(b) {
			out = append(out, [2]string{a, b})
		}
	}
	return out
}

// imports lists what a TypeScript or JavaScript file brings in, and what it hands on with "export … from".
func imports(src string) []binding {
	var out []binding
	add := func(m []int, local, orig, spec string, whole bool) {
		out = append(out, binding{local, orig, spec, whole, lineOf(src, m[0]), lineOf(src, m[1])})
	}
	for _, m := range importRe.FindAllStringSubmatchIndex(src, -1) {
		what, spec := src[m[2]:m[3]], src[m[4]:m[5]]
		if i := strings.IndexByte(what, '{'); i >= 0 {
			j := strings.IndexByte(what, '}')
			if j < i {
				continue
			}
			for _, p := range clause(what[i+1 : j]) {
				add(m, p[1], p[0], spec, false)
			}
			what = what[:i]
		}
		for _, it := range strings.Split(what, ",") {
			it = strings.TrimSpace(it)
			if ns, ok := strings.CutPrefix(it, "*"); ok {
				if ns = strings.TrimSpace(strings.TrimPrefix(strings.TrimSpace(ns), "as")); defNameRe.MatchString(ns) {
					add(m, ns, "*", spec, true)
				}
			} else if defNameRe.MatchString(it) {
				add(m, it, "default", spec, true)
			}
		}
	}
	for _, m := range importEqRe.FindAllStringSubmatchIndex(src, -1) {
		add(m, src[m[2]:m[3]], "default", src[m[4]:m[5]], true)
	}
	for _, m := range requireRe.FindAllStringSubmatchIndex(src, -1) {
		what, spec := src[m[2]:m[3]], src[m[4]:m[5]]
		if strings.HasPrefix(what, "{") {
			for _, p := range clause(strings.Trim(what, "{}")) {
				add(m, p[1], p[0], spec, false)
			}
		} else {
			add(m, what, "default", spec, true)
		}
	}
	for _, m := range exportRe.FindAllStringSubmatchIndex(src, -1) {
		if m[4] < 0 {
			continue
		}
		for _, p := range clause(src[m[2]:m[3]]) {
			add(m, p[1], p[0], src[m[4]:m[5]], false)
		}
	}
	return out
}

// defBlock is one declaration: where it is and its own lines.
type defBlock struct {
	path            string
	line, from, all int // the line with the name, the first line shown, how many lines the block has
	lines           []string
	cut             bool
}

func (b *defBlock) json() map[string]any {
	return map[string]any{"path": b.path, "line": b.line, "from": b.from, "lines": b.lines, "cut": b.cut, "all": b.all}
}

// defLook carries one question through the files it leads to.
type defLook struct {
	root string // the folder handle checked the request against
	cur  string // the file the question came from, and its text as the page has it
	src  string
	seen map[string]bool
	text map[string]*string
	cfg  map[string]*tsconfig
}

// read gives the text of a file of the folder; the asking file comes as the page has it, saved or not.
func (d *defLook) read(rel string) (string, bool) {
	if rel == d.cur {
		return d.src, true
	}
	if t, ok := d.text[rel]; ok {
		if t == nil {
			return "", false
		}
		return *t, true
	}
	d.text[rel] = nil
	p, err := resolveIn(d.root, rel)
	if err != nil {
		return "", false
	}
	st, err := os.Stat(p)
	if err != nil || !st.Mode().IsRegular() || st.Size() > maxSearchLen {
		return "", false
	}
	b, err := os.ReadFile(p)
	if err != nil || strings.IndexByte(string(b[:min(len(b), 4096)]), 0) >= 0 {
		return "", false
	}
	t := strings.ReplaceAll(strings.ToValidUTF8(string(b), "?"), "\r\n", "\n")
	d.text[rel] = &t
	return t, true
}

func (d *defLook) isFile(rel string) bool {
	if rel == "" || rel == ".." || strings.HasPrefix(rel, "../") {
		return false
	}
	p, err := resolveIn(d.root, rel)
	if err != nil {
		return false
	}
	st, err := os.Stat(p)
	return err == nil && st.Mode().IsRegular()
}

// file finds the source file a module path stands for: itself, with an extension, or the index of a folder.
func (d *defLook) file(base string) string {
	base = path.Clean(base)
	if d.isFile(base) {
		return base
	}
	switch ext := path.Ext(base); ext { // "./x.js" written in TypeScript means x.ts
	case ".js", ".jsx", ".mjs", ".cjs":
		stem := strings.TrimSuffix(base, ext)
		for _, e := range []string{".ts", ".tsx", ".mts", ".cts", ".d.ts"} {
			if d.isFile(stem + e) {
				return stem + e
			}
		}
	}
	for _, e := range jsExts {
		if d.isFile(base + e) {
			return base + e
		}
	}
	for _, e := range jsExts {
		if d.isFile(base + "/index" + e) {
			return base + "/index" + e
		}
	}
	return ""
}

type tsconfig struct {
	dir     string // of the config that set baseUrl and paths
	baseURL string
	hasBase bool
	paths   map[string][]string
}

// stripJSONC removes comments and trailing commas, which tsconfig.json allows and encoding/json does not.
func stripJSONC(s string) string {
	var b strings.Builder
	for i := 0; i < len(s); i++ {
		c := s[i]
		switch {
		case c == '"':
			j := i + 1
			for j < len(s) && s[j] != '"' {
				if s[j] == '\\' {
					j++
				}
				j++
			}
			b.WriteString(s[i:min(j+1, len(s))])
			i = j
		case c == '/' && i+1 < len(s) && s[i+1] == '/':
			for i < len(s) && s[i] != '\n' {
				i++
			}
			b.WriteByte('\n')
		case c == '/' && i+1 < len(s) && s[i+1] == '*':
			j := strings.Index(s[i+2:], "*/")
			if j < 0 {
				return b.String()
			}
			i += j + 3
		case c == ',':
			j := i + 1
			for j < len(s) && (s[j] == ' ' || s[j] == '\t' || s[j] == '\n' || s[j] == '\r') {
				j++
			}
			if j < len(s) && (s[j] == '}' || s[j] == ']') {
				continue
			}
			b.WriteByte(c)
		default:
			b.WriteByte(c)
		}
	}
	return b.String()
}

// config reads the nearest tsconfig.json or jsconfig.json above a folder, following a relative "extends" for the aliases.
func (d *defLook) config(dir string) *tsconfig {
	if c, ok := d.cfg[dir]; ok {
		return c
	}
	var found *tsconfig
	for at := dir; found == nil; at = path.Dir(at) {
		for _, n := range []string{"tsconfig.json", "jsconfig.json"} {
			if f := path.Join(at, n); found == nil && d.isFile(f) {
				found = d.loadConfig(f, 0)
			}
		}
		if at == "." || at == "/" {
			break
		}
	}
	d.cfg[dir] = found
	return found
}

func (d *defLook) loadConfig(rel string, depth int) *tsconfig {
	t, ok := d.read(rel)
	if !ok {
		return nil
	}
	var raw struct {
		Extends         any `json:"extends"`
		CompilerOptions struct {
			BaseURL *string             `json:"baseUrl"`
			Paths   map[string][]string `json:"paths"`
		} `json:"compilerOptions"`
	}
	if json.Unmarshal([]byte(stripJSONC(t)), &raw) != nil {
		return nil
	}
	c := &tsconfig{dir: path.Dir(rel), paths: raw.CompilerOptions.Paths}
	if raw.CompilerOptions.BaseURL != nil {
		c.baseURL, c.hasBase = *raw.CompilerOptions.BaseURL, true
	}
	if ext, _ := raw.Extends.(string); ext != "" && strings.HasPrefix(ext, ".") && depth < 3 && (c.paths == nil || !c.hasBase) {
		f := path.Join(c.dir, ext)
		if !d.isFile(f) {
			f += ".json"
		}
		if up := d.loadConfig(f, depth+1); up != nil {
			if c.paths == nil && !c.hasBase {
				return up
			}
			if c.paths == nil && up.dir == c.dir {
				c.paths = up.paths
			}
		}
	}
	return c
}

// module turns what stands after "from" into a file of the folder, or "" for a package and anything unknown.
func (d *defLook) module(from, spec string) string {
	if strings.HasPrefix(spec, "./") || strings.HasPrefix(spec, "../") || spec == "." || spec == ".." {
		return d.file(path.Join(path.Dir(from), spec))
	}
	if strings.HasPrefix(spec, "/") {
		return ""
	}
	c := d.config(path.Dir(from))
	if c == nil {
		return ""
	}
	base := path.Join(c.dir, c.baseURL)
	keys := make([]string, 0, len(c.paths))
	for k := range c.paths {
		keys = append(keys, k)
	}
	sort.Slice(keys, func(i, j int) bool { return len(keys[i]) > len(keys[j]) }) // the longest pattern wins
	for _, k := range keys {
		star, pre, post, has := "", k, "", false
		if pre, post, has = strings.Cut(k, "*"); has {
			if !strings.HasPrefix(spec, pre) || !strings.HasSuffix(spec, post) || len(spec) < len(pre)+len(post) {
				continue
			}
			star = spec[len(pre) : len(spec)-len(post)]
		} else if spec != k {
			continue
		}
		for _, to := range c.paths[k] {
			if f := d.file(path.Join(base, strings.Replace(to, "*", star, 1))); f != "" {
				return f
			}
		}
	}
	if c.hasBase {
		return d.file(path.Join(base, spec))
	}
	return ""
}

// exported finds what a file gives out under a name ("default" for the default export), through re-exports too.
func (d *defLook) exported(rel, name string, depth int) *defBlock {
	key := rel + "\x00" + name
	if depth > 6 || d.seen[key] {
		return nil
	}
	d.seen[key] = true
	src, ok := d.read(rel)
	if !ok {
		return nil
	}
	for _, m := range exportRe.FindAllStringSubmatch(src, -1) { // export { a as name }, with or without "from"
		for _, p := range clause(m[1]) {
			if p[1] != name {
				continue
			}
			if m[2] == "" {
				if b := d.local(rel, src, p[0], depth+1); b != nil {
					return b
				}
			} else if f := d.module(rel, m[2]); f != "" {
				if b := d.exported(f, p[0], depth+1); b != nil {
					return b
				}
			}
		}
	}
	if name == "default" {
		m := exportDefRe.FindStringSubmatchIndex(src)
		if m == nil {
			return nil
		}
		if id := identOnlyRe.FindStringSubmatch(src[m[2]:m[3]]); id != nil { // export default Name;
			if b := d.local(rel, src, id[1], depth+1); b != nil {
				return b
			}
		}
		return blockAt(rel, strings.Split(src, "\n"), lineOf(src, m[0])-1, "")
	}
	if b := declIn(rel, src, name, 0); b != nil {
		return b
	}
	for _, m := range exportAllRe.FindAllStringSubmatch(src, -1) {
		f := d.module(rel, m[2])
		if f == "" {
			continue
		}
		if m[1] == name { // export * as name from: the module itself
			return d.top(f)
		}
		if m[1] == "" {
			if b := d.exported(f, name, depth+1); b != nil {
				return b
			}
		}
	}
	if m := regexp.MustCompile(`(?m)^[ \t]*(?:module\.)?exports\.` + regexp.QuoteMeta(name) + `\s*=`).FindStringIndex(src); m != nil {
		return blockAt(rel, strings.Split(src, "\n"), lineOf(src, m[0])-1, "")
	}
	return nil
}

// local finds a name inside one file: declared there, or brought in by an import that is then followed.
func (d *defLook) local(rel, src, name string, depth int) *defBlock {
	if b := declIn(rel, src, name, 0); b != nil {
		return b
	}
	for _, im := range imports(src) {
		if im.local == name {
			return d.through(rel, im, "", depth)
		}
	}
	return nil
}

// through follows one import to the declaration; member is the b of "a.b" when a is the module itself.
func (d *defLook) through(rel string, im binding, member string, depth int) *defBlock {
	f := d.module(rel, im.spec)
	if f == "" {
		return nil
	}
	switch {
	case member != "":
		return d.exported(f, member, depth+1)
	case im.orig == "*":
		return d.top(f)
	}
	return d.exported(f, im.orig, depth+1)
}

// top is the beginning of a file, for a name that stands for the whole module.
func (d *defLook) top(rel string) *defBlock {
	src, ok := d.read(rel)
	if !ok {
		return nil
	}
	lines := strings.Split(src, "\n")
	n := min(len(lines), defWindow)
	return &defBlock{path: rel, line: 1, from: 1, all: len(lines), lines: clip(lines[:n]), cut: n < len(lines)}
}

// declLines gives the lines (from 0) of a text that declare a name.
func declLines(lines []string, name, kind string) []int {
	re, out := defPattern(name), []int{}
	for i, l := range lines {
		if len(l) < 2000 && strings.Contains(l, name) && (re.MatchString(l) || (kind == "go" && goGroup(lines, i, name) >= 0)) {
			out = append(out, i)
		}
	}
	return out
}

// declIn finds the declaration of a name in one file. near (a line from 1, or
// 0) picks the one closest above that line; otherwise an exported one wins.
func declIn(rel, src, name string, near int) *defBlock {
	if !strings.Contains(src, name) {
		return nil
	}
	lines := strings.Split(src, "\n")
	var blocks []*defBlock
	for _, i := range declLines(lines, name, langKind(rel)) {
		if n := len(blocks); n > 0 && i+1 < blocks[n-1].from+blocks[n-1].all { // an overload, or a line inside the block before it
			continue
		}
		blocks = append(blocks, blockAt(rel, lines, i, name))
	}
	if len(blocks) == 0 {
		return nil
	}
	pick := blocks[0]
	if near > 0 {
		for _, b := range blocks {
			if b.from <= near {
				pick = b
			}
		}
		return pick
	}
	for _, b := range blocks {
		if strings.Contains(lines[b.line-1], "export") {
			return b
		}
	}
	return pick
}

var goMemberRe = regexp.MustCompile(`^\s+([A-Za-z_]\w*)(?:\s*,\s*[A-Za-z_]\w*)*(?:\s+[\w.\[\]*]+)?\s*(?:=|$|//)`)

// goGroup reports the line that opens the "const (" or "var (" group a Go line belongs to, when that line declares the name there.
func goGroup(lines []string, at int, name string) int {
	m := goMemberRe.FindStringSubmatch(lines[at])
	if m == nil || !regexp.MustCompile(`^\s+(?:[A-Za-z_]\w*\s*,\s*)*`+regexp.QuoteMeta(name)+`(?:\W|$)`).MatchString(lines[at]) {
		return -1
	}
	for i := at - 1; i >= 0 && at-i < 400; i-- {
		l := lines[i]
		if strings.HasPrefix(l, "const (") || strings.HasPrefix(l, "var (") {
			return i
		}
		if l != "" && l[0] != ' ' && l[0] != '\t' && !strings.HasPrefix(l, "//") {
			return -1
		}
	}
	return -1
}

func indent(l string) int { return len(l) - len(strings.TrimLeft(l, " \t")) }

// clip keeps very long lines (minified code) from travelling whole.
func clip(lines []string) []string {
	out := make([]string, len(lines))
	for i, l := range lines {
		if len(l) > 1000 {
			n := 1000
			for n > 0 && !utf8.RuneStart(l[n]) {
				n--
			}
			l = l[:n]
		}
		out[i] = l
	}
	return out
}

// blockAt cuts the declaration that has its name on line at (from 0) out of
// a file: up through decorators and an attached comment, down to its end.
// With a name, the overloads that follow are taken too.
func blockAt(rel string, lines []string, at int, name string) *defBlock {
	kind := langKind(rel)
	if kind == "go" && name != "" {
		if g := goGroup(lines, at, name); g >= 0 { // a member of a const or var group: the whole group
			end, _, ok := stmtEnd(lines, g, kind)
			if ok {
				return cutBlock(rel, lines, at, blockStart(lines, g, kind), end)
			}
		}
	}
	end, ok := at, false
	switch kind {
	case "py":
		end, ok = pyEnd(lines, at), true
	case "js", "go", "c":
		var body bool
		end, body, ok = stmtEnd(lines, at, kind)
		for n := 0; ok && !body && kind == "js" && name != "" && n < 30; n++ { // signatures without a body: the overloads and the implementation go together
			next := end + 1
			for next < len(lines) && strings.TrimSpace(lines[next]) == "" {
				next++
			}
			if next >= len(lines) || !defPattern(name).MatchString(lines[next]) {
				break
			}
			e, b, k := stmtEnd(lines, next, kind)
			if !k {
				break
			}
			end, body = e, b
		}
		if !ok { // brackets did not add up: trust the indentation
			end, ok = indentEnd(lines, at)
		}
	}
	if !ok { // an unknown language: up to the next empty line
		end = at
		for end+1 < len(lines) && end-at+1 < defWindow && strings.TrimSpace(lines[end+1]) != "" {
			end++
		}
	}
	return cutBlock(rel, lines, at, blockStart(lines, at, kind), end)
}

func cutBlock(rel string, lines []string, at, from, end int) *defBlock {
	end = min(max(end, at), len(lines)-1)
	b := &defBlock{path: rel, line: at + 1, from: from + 1, all: end - from + 1}
	if b.all > maxDefLines {
		end, b.cut = from+maxDefLines-1, true
	}
	b.lines = clip(lines[from : end+1])
	return b
}

// blockStart walks up from a declaration over what belongs to it: decorators and a comment with no empty line between.
func blockStart(lines []string, at int, kind string) int {
	from := at
	for from > 0 {
		t := strings.TrimSpace(lines[from-1])
		switch {
		case t == "":
			return from
		case strings.HasPrefix(t, "//") && kind != "py", strings.HasPrefix(t, "#") && (kind == "py" || kind == ""), strings.HasPrefix(t, "@") && kind != "go":
			from--
		case strings.HasSuffix(t, "*/") && kind != "py":
			k := from - 1
			for k > 0 && from-k < 400 && !strings.Contains(lines[k], "/*") {
				k--
			}
			if !strings.HasPrefix(strings.TrimSpace(lines[k]), "/*") {
				return from
			}
			from = k
		case (strings.HasSuffix(t, ")") || strings.HasSuffix(t, "),")) && (kind == "js" || kind == "py"): // the last line of a decorator written over several lines
			k, in := from-2, indent(lines[from-1])
			for k >= 0 && from-k < 40 && strings.TrimSpace(lines[k]) != "" && indent(lines[k]) > in {
				k--
			}
			if k < 0 || indent(lines[k]) != in || !strings.HasPrefix(strings.TrimSpace(lines[k]), "@") {
				return from
			}
			from = k
		default:
			return from
		}
	}
	return from
}

// pyEnd finds the last line of a Python def or class: everything indented deeper than its first line.
func pyEnd(lines []string, at int) int {
	in, depth, i := indent(lines[at]), 0, at
	for ; i < len(lines) && i-at < 200; i++ { // the signature may run over several lines
		depth += strings.Count(lines[i], "(") + strings.Count(lines[i], "[") - strings.Count(lines[i], ")") - strings.Count(lines[i], "]")
		if depth <= 0 {
			break
		}
	}
	end, triple := min(i, len(lines)-1), false
	for j := end + 1; j < len(lines) && j-at < maxDefScan; j++ {
		odd := (strings.Count(lines[j], `"""`)+strings.Count(lines[j], `'''`))%2 == 1
		if triple { // inside a long string the indentation means nothing
			end, triple = j, !odd
			continue
		}
		if strings.TrimSpace(lines[j]) == "" {
			continue
		}
		if indent(lines[j]) <= in {
			break
		}
		end, triple = j, odd
	}
	return end
}

// indentEnd is the fallback for code whose brackets could not be matched: the
// block ends where the indentation comes back to that of its first line.
func indentEnd(lines []string, at int) (int, bool) {
	in, last := indent(lines[at]), at
	for i := at + 1; i < len(lines) && i-at < maxDefScan; i++ {
		t := strings.TrimSpace(lines[i])
		if t == "" {
			continue
		}
		if indent(lines[i]) <= in {
			if t[0] == '}' || t[0] == ')' || t[0] == ']' {
				return i, true
			}
			return last, last > at
		}
		last = i
	}
	return last, false
}

func wordByte(c byte) bool {
	return c == '_' || c == '$' || c >= '0' && c <= '9' || c >= 'a' && c <= 'z' || c >= 'A' && c <= 'Z' || c >= 0x80
}

// closeQuote finds the end of a string or a regular expression that starts at line[from] and has to end on the same line.
func closeQuote(line string, from int, q byte) int {
	class := false
	for j := from + 1; j < len(line); j++ {
		switch c := line[j]; {
		case c == '\\':
			j++
		case q == '/' && c == '[':
			class = true
		case q == '/' && c == ']':
			class = false
		case c == q && !class:
			return j
		}
	}
	return -1
}

// stmtEnd reads one statement that begins on line at and reports its last
// line and whether it has a body in braces. Strings, template literals with
// their ${ }, regular expressions and comments are stepped over. It ends at a
// ";" outside all brackets, or at the end of a line outside all brackets when
// neither that line nor the next one says the statement goes on.
func stmtEnd(lines []string, at int, kind string) (end int, body, ok bool) {
	const (
		code = iota
		comment
		template
	)
	mode, depth := code, 0
	var tpl []int // the depth at each ${ that is open
	var last, prev byte
	word, sig := "", false
	member := !stmtWordRe.MatchString(strings.TrimSpace(lines[at])) // a field or a method: a comma ends it too
	for i := at; i < len(lines) && i-at < maxDefScan; i++ {
		line := lines[i]
		for j := 0; j < len(line); j++ {
			c := line[j]
			switch mode {
			case comment:
				k := strings.Index(line[j:], "*/")
				if k < 0 {
					j = len(line)
				} else {
					j, mode = j+k+1, code
				}
				continue
			case template:
				switch {
				case c == '\\' && kind != "go":
					j++
				case c == '`':
					mode, last, word = code, '`', ""
				case c == '$' && kind == "js" && j+1 < len(line) && line[j+1] == '{':
					tpl, mode = append(tpl, depth), code
					j++
				}
				continue
			}
			if c == ' ' || c == '\t' || c == '\r' {
				continue
			}
			if c == '/' && j+1 < len(line) && line[j+1] == '/' {
				break
			}
			if c == '/' && j+1 < len(line) && line[j+1] == '*' {
				mode = comment
				j++
				continue
			}
			lit := false
			switch {
			case c == '"' || c == '\'':
				if c == '\'' && j > 0 && wordByte(line[j-1]) && j+1 < len(line) && wordByte(line[j+1]) {
					break // an apostrophe inside a word, as in the text of a JSX tag
				}
				if k := closeQuote(line, j, c); k > 0 {
					j, lit = k, true
				}
			case c == '`' && (kind == "js" || kind == "go"):
				mode = template
				sig = true
				continue
			case c == '/' && kind == "js" && j+1 < len(line) && line[j+1] != '>' && line[j+1] != ' ' && line[j+1] != '=' &&
				(!sig || strings.IndexByte("(,=:[!&|?{;+-*%~^", last) >= 0 && last != 0 || regexWords[word]):
				if k := closeQuote(line, j, '/'); k > 0 {
					j, lit = k, true
				}
			}
			if lit {
				prev, last, word, sig = last, '"', "", true
				continue
			}
			if wordByte(c) {
				k := j
				for k < len(line) && wordByte(line[k]) {
					k++
				}
				prev, last, word, sig = last, 'a', line[j:k], true
				j = k - 1
				continue
			}
			switch c {
			case '(', '[', '{':
				if c == '{' && depth == 0 {
					body = true
				}
				depth++
			case ')', ']', '}':
				if c == '}' && len(tpl) > 0 && depth == tpl[len(tpl)-1] {
					tpl, mode = tpl[:len(tpl)-1], template
					continue
				}
				if depth--; depth < 0 { // the block around the statement closes: it ended before
					e := i - 1
					if strings.TrimSpace(line[:j]) != "" {
						e = i
					}
					for e > at && strings.TrimSpace(lines[e]) == "" {
						e--
					}
					return max(e, at), body, sig
				}
			case ';':
				if depth == 0 && kind != "go" {
					return i, body, true
				}
			}
			prev, last, word, sig = last, c, "", true
		}
		if mode != code || depth != 0 || !sig {
			continue
		}
		if kind == "go" {
			if strings.IndexByte("+-*/%&|^<=!,.([{:", last) < 0 {
				return i, body, true
			}
			continue
		}
		if member && last == ',' {
			return i, body, true
		}
		if strings.IndexByte("=|&,+-*?:([{<.!~^%", last) >= 0 || last == '>' && prev == '=' || contWords[word] {
			continue
		}
		next, inC := "", false // the next line with code on it; comments between do not count
		for k := i + 1; k < len(lines) && next == ""; k++ {
			t := strings.TrimSpace(lines[k])
			switch {
			case inC:
				inC = !strings.Contains(t, "*/")
			case strings.HasPrefix(t, "/*"):
				inC = !strings.Contains(t[2:], "*/")
			case !strings.HasPrefix(t, "//"):
				next = t
			}
		}
		if next == "" || strings.IndexByte("|&.?:+-*/%)]}=,([{<>`", next[0]) < 0 && !nextContRe.MatchString(next) {
			return i, body, true
		}
	}
	return at, body, false
}

// def answers a click on a name: decl when that line declares it, otherwise the blocks that do.
func (s *server) def(r *request, root string) map[string]any {
	name := r.Text
	if !defNameRe.MatchString(name) {
		return fail("bad name")
	}
	p, err := resolveIn(root, r.Path)
	if err != nil {
		return fail(err.Error())
	}
	cur := path.Clean(filepath.ToSlash(r.Path))
	d := &defLook{root: root, cur: "", seen: map[string]bool{}, text: map[string]*string{}, cfg: map[string]*tsconfig{}}
	src := strings.ReplaceAll(r.Src, "\r\n", "\n")
	if src == "" { // the page sends the text only when it differs from the file
		if st, err := os.Stat(p); err != nil || !st.Mode().IsRegular() || st.Size() > maxFile {
			return fail("not a file")
		}
		if src, _ = d.read(cur); src == "" {
			return fail("not a text file")
		}
	}
	d.cur, d.src = cur, src
	lines, kind := strings.Split(src, "\n"), langKind(cur)
	here := ""
	if r.Line >= 1 && r.Line <= len(lines) {
		here = lines[r.Line-1]
	}
	one := func(b *defBlock) map[string]any {
		return map[string]any{"ok": true, "defs": []map[string]any{b.json()}}
	}
	var ims []binding
	if kind == "js" {
		ims = imports(src)
	}
	if r.Qual != "" { // a.b: only a module can be followed; a field of an object is looked for by its name
		for _, im := range ims {
			if im.local == r.Qual && im.whole {
				if b := d.through(cur, im, name, 0); b != nil {
					return one(b)
				}
			}
		}
	} else {
		var via *binding
		for i, im := range ims {
			if im.local == name || (im.orig == name && r.Line >= im.l0 && r.Line <= im.l1) {
				via = &ims[i]
				break
			}
		}
		if via == nil && here != "" && len(here) < 2000 && (defPattern(name).MatchString(here) || (kind == "go" && goGroup(lines, r.Line-1, name) >= 0)) {
			return map[string]any{"ok": true, "decl": true}
		}
		if via != nil {
			if b := d.through(cur, *via, "", 0); b != nil {
				return one(b)
			}
		} else if b := declIn(cur, src, name, r.Line); b != nil {
			return one(b)
		}
	}
	// not led anywhere by an import: every declaration of the name in the folder, this file and its language first
	res := s.search(root, name, true)
	hits, _ := res["hits"].([]map[string]any)
	type cand struct {
		path string
		line int
	}
	var cands []cand
	for _, h := range hits {
		hp, _ := h["path"].(string)
		hl, _ := h["line"].(int)
		if h["def"] == true {
			cands = append(cands, cand{hp, hl})
		} else if langKind(hp) == "go" {
			if t, ok := d.read(hp); ok {
				if ls := strings.Split(t, "\n"); hl <= len(ls) && goGroup(ls, hl-1, name) >= 0 {
					cands = append(cands, cand{hp, hl})
				}
			}
		}
	}
	rank := func(c cand) int {
		switch {
		case c.path == cur:
			return 0
		case langKind(c.path) == kind:
			return 1
		}
		return 2
	}
	sort.SliceStable(cands, func(i, j int) bool { return rank(cands[i]) < rank(cands[j]) })
	defs, more := []map[string]any{}, false
	var got []*defBlock
next:
	for _, c := range cands {
		for _, b := range got {
			if b.path == c.path && c.line >= b.from && c.line < b.from+b.all {
				continue next
			}
		}
		if len(defs) >= maxDefs {
			more = true
			break
		}
		t, ok := d.read(c.path)
		if !ok {
			continue
		}
		ls := strings.Split(t, "\n")
		if c.line > len(ls) {
			continue
		}
		b := blockAt(c.path, ls, c.line-1, name)
		got = append(got, b)
		defs = append(defs, b.json())
	}
	return map[string]any{"ok": true, "defs": defs, "more": more}
}
