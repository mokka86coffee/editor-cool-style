package main

import (
	"bytes"
	"encoding/json"
	"io/fs"
	"os"
	"path"
	"path/filepath"
	"regexp"
	"sort"
	"strings"
	"time"
	"unicode"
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
	maxFileDefs = 50    // declarations of one name cut out of one file
	maxFolder   = 200   // declarations gathered from the whole folder
	maxWindows  = 500   // places of a name looked at on one long line
	maxReexport = 24    // files a chain of re-exports is followed through
	maxParents  = 8     // classes looked through from this.name up
	maxType     = 4096  // bytes the type of a result may take
	maxJsHead   = 80    // lines a class header, or the head of a member, may take
	defTime     = 3 * time.Second
)

var (
	defNameRe   = regexp.MustCompile(`^[\p{L}_$][\p{L}\p{N}_$]{0,79}$`)
	callRe      = regexp.MustCompile(`^[\w$.]+\s*\(\s*(.*)$`)             // memo(X), styled(connect(X)): what is wrapped
	leadIdentRe = regexp.MustCompile(`^([A-Za-z_$][\w$]*)\s*(?:[,);]|$)`) // a name that stands alone at the start
	exportsAsRe = regexp.MustCompile(`=\s*([A-Za-z_$][\w$]*)\s*;?\s*$`)   // exports.x = helper
	declHeadRe  = regexp.MustCompile(`^(?:export\s+)?(?:default\s+)?(?:declare\s+)?(?:async\s+)?(?:abstract\s+)?(?:function|class|interface|enum|namespace)\b`)
	ctlWords    = map[string]bool{"if": true, "while": true, "for": true, "with": true}
	pyFromRe    = regexp.MustCompile(`(?m)^from[ \t]+(\.*[\w.]*)[ \t]+import[ \t]+(?:\(([^)]*)\)|([^\n#(]+))`)
	pyNoteRe    = regexp.MustCompile(`#[^\n]*`)
	codeLineRe  = regexp.MustCompile(`^(?:export\s+)?(?:const|let|var|function|class|type|interface|enum|def|func)\s+[\w$]+\s*[=(:{<]`) // commented-out code, not prose
	lastIdentRe = regexp.MustCompile(`[\p{L}_$][\p{L}\p{N}_$]*$`)
	fnHeadRe    = regexp.MustCompile(`\bfunction\b[\s*]*[\p{L}\p{N}_$]*|^\s*(?:async\s+)?def\s+[\p{L}\p{N}_]+|^\s*func\s+[\p{L}\p{N}_]+|\bcatch\b`)
	methHeadRe  = regexp.MustCompile(`^\s*(?:(?:export|public|private|protected|static|async|readonly|declare|abstract|override|get|set)\s+)*[*#]?([\p{L}_$][\p{L}\p{N}_$]*)\??\s*`)
	methTailRe  = regexp.MustCompile(`^\)(?::|\s*\{)`) // after the parameters of a method: the type of its result or its body
	goFuncRe    = regexp.MustCompile(`\bfunc\b`)
	goGapRe     = regexp.MustCompile(`^\s*[\p{L}\p{N}_]*(?:\[[^\]]*\])?\s*`)
	lambdaRe    = regexp.MustCompile(`\blambda\s+([^:]*):`)
	unpackRe    = regexp.MustCompile(`(?:^|[^\p{L}\p{N}_$.])(?:const|let|var)\s*[{\[]`)
	condWords   = map[string]bool{"if": true, "while": true, "for": true, "with": true, "switch": true, "catch": true} // a condition in brackets, not the parameters of a method
	goTopRe     = regexp.MustCompile(`^(?:func|var|const|type|import|package)\b|^\}`)                                  // what no function of Go goes over
	goLabelRe   = regexp.MustCompile(`^\s*[\p{L}_][\p{L}\p{N}_]*:\s*$`)
	goHeadRe    = regexp.MustCompile(`^\s*(?:\}\s*else\s+)?(?:if|for|switch|case)\b`) // names declared here hold in its block only
	goTypeRe    = regexp.MustCompile(uni(`(?:\[[^\[\]{}()\n]*\]|map\[[^\[\]{}()\n]*\]|\*)*[\w.]+(?:\[[^{}()\n]*\])?$`))
	goIndexRe   = regexp.MustCompile(uni(`^\s*(?:type\s+)?[\w]+(?:\[[^\]]*\s[^\]]*\])?\s+(?:=\s*)?(?:map)?\[`)) // a named map or slice
	goGroupRe   = regexp.MustCompile(`^\s*(?:var|const)\s*\($`)
	pyBlockRe   = regexp.MustCompile(`^\s*(?:async\s+)?(def|class)\b`)
	pyNames     = `([(*\s]*[\w]+(?:[\s),]*,[(*\s]*[\w]+)*[\s),]*)` // a, (b, *c)
	pySetRe     = regexp.MustCompile(uni(`^\s*` + pyNames + `(?::[^=()]*)?=(?:[^=]|$)`))
	pyForRe     = regexp.MustCompile(uni(`^\s*(?:async\s+)?for\s+` + pyNames + `\s*\bin\b`))
	pyEachRe    = regexp.MustCompile(uni(`(?:^|[^\w.])for\s+` + pyNames + `\s*\bin\b`)) // of a comprehension
	constListRe = regexp.MustCompile(`^\s*(?:export\s+)?(?:const|let|var)(?:\s|$)`)
	cListRe     = regexp.MustCompile(uni(`^\s*(?:[\w:<>]+[\s*&]+)+[\w]+\s*(?:=[^(){}]*)?,\s*$`)) // int a = 1,
	enumRe      = regexp.MustCompile(`(?:^|[^\p{L}\p{N}_$.])enum(?:\s[^{]*)?\{\s*$`)
	importRe    = regexp.MustCompile(`\bimport\s+(?:type\s+)?([^'";]*?)\s*\bfrom\s*['"]([^'"\n]+)['"]`)
	importEqRe  = regexp.MustCompile(`\bimport\s+([\w$]+)\s*=\s*require\(\s*['"]([^'"\n]+)['"]\s*\)`)
	requireRe   = regexp.MustCompile(`\b(?:const|let|var)\s+(\{[^}]*\}|[\w$]+)\s*=\s*require\(\s*['"]([^'"\n]+)['"]\s*\)`)
	exportRe    = regexp.MustCompile(`\bexport\s+(?:type\s+)?\{([^}]*)\}(?:\s*from\s*['"]([^'"\n]+)['"])?`)
	exportAllRe = regexp.MustCompile(`\bexport\s+(?:type\s+)?\*\s*(?:as\s+([\w$]+)\s+)?from\s*['"]([^'"\n]+)['"]`)
	exportDefRe = regexp.MustCompile(`(?m)^[ \t]*(?:export\s+default|export\s*=|module\.exports\s*=)\s*(.*)$`)
	identOnlyRe = regexp.MustCompile(`^([A-Za-z_$][\w$]*)\s*;?\s*$`)
	asRe        = regexp.MustCompile(`\s+as\s+|\s*:\s*`)
	jsExts      = []string{".ts", ".tsx", ".d.ts", ".js", ".jsx", ".mjs", ".cjs", ".vue", ".svelte"}
	contWords   = map[string]bool{"extends": true, "implements": true, "return": true, "typeof": true, "new": true, "in": true, "of": true, "as": true, "keyof": true, "infer": true, "await": true, "yield": true, "else": true, "satisfies": true, "instanceof": true}
	regexWords  = map[string]bool{"return": true, "typeof": true, "case": true, "in": true, "of": true, "delete": true, "void": true, "throw": true, "new": true, "else": true, "do": true, "instanceof": true, "yield": true, "await": true}
	valueDeclRe = regexp.MustCompile(`^\s*(?:(?:export|declare|default|abstract)\s+)*(?:const|let|var|type|interface|class|enum)\b`) // not an overload: a value or a type of its own
	stmtWordRe  = regexp.MustCompile(`^(?:export|declare|function|class|interface|type|enum|const|let|var|async|abstract|namespace|module|func|struct|def|fn|impl|trait)\b`)
	leadNameRe  = regexp.MustCompile(`^[\p{L}_$][\p{L}\p{N}_$]*`)
	mbrNameRe   = regexp.MustCompile(`^#?[\p{L}_$][\p{L}\p{N}_$]*`)
	genMemberRe = regexp.MustCompile(`^\*\s*(?:#?[\p{L}_$][\p{L}\p{N}_$]*\s*[(<]|\[)`)
	classGoesRe = regexp.MustCompile(`^(?:(?:extends|implements)(?:[^\w$]|$)|[<{])`)
	classBaseRe = regexp.MustCompile(`(?:^|\s)extends\s+([\p{L}_$][\p{L}\p{N}_$]*)(?:\s*\.\s*([\p{L}_$][\p{L}\p{N}_$]*))?\s*(?:implements\s.*)?$`)
	tagTextRe   = regexp.MustCompile(`(?:^|[^\w$.)\]])</?[\w.:-]*(?:\s[^<>]*)?>[^<>{}=()]*$`) // a tag and the text after it
	objOpenRe   = regexp.MustCompile(`(?:^|[^=])(?:[(,=:\[?|&]|\b(?:return|default))$`)       // a "{" after it opens an object, not a block
	typeWords   = map[string]bool{"keyof": true, "typeof": true, "readonly": true, "unique": true, "infer": true, "new": true, "abstract": true, "asserts": true, "import": true}
	codeWords   = map[string]bool{"function": true, "return": true, "if": true, "for": true, "while": true, "const": true, "let": true, "var": true}
	partOpenRe  = regexp.MustCompile(`(?:^|[{,\s])(methods|computed|watch)\s*:$`)
	fnWordRe    = regexp.MustCompile(`^(|.*[^\p{L}\p{N}_$.])function\s*\*?\s*([\p{L}\p{N}_$]*)\s*(?:<[^()]*>)?$`)
	methodRe    = regexp.MustCompile(`(?:^|[{,\s*}])([\p{L}\p{N}_$]+|#?[\p{L}\p{N}_$]+|\[.*\])\s*(?:<[^()]*>)?$`)
	keyRe       = regexp.MustCompile(`(?:^|[{,])\s*([\p{L}\p{N}_$]+)\s*:\s*((?:[\p{L}\p{N}_$]+\.)*(?:debounce|throttle)\(\s*)?(?:async)?$`)
	ownFnRe     = regexp.MustCompile(`(?:^|[^\p{L}\p{N}_$.])this\s*\.\s*[\p{L}\p{N}_$]+\s*=\s*(?:async)?$`)
	protoFnRe   = regexp.MustCompile(`(?:^|[^\p{L}\p{N}_$.])([\p{L}\p{N}_$.]+)\.prototype\.[\p{L}\p{N}_$]+\s*=\s*(?:async)?$`)
	protoObjRe  = regexp.MustCompile(`(?:^|[^\p{L}\p{N}_$.])([\p{L}\p{N}_$.]+)\.prototype\s*=$`)
	constFnRe   = regexp.MustCompile(`(?:^|[^\p{L}\p{N}_$.])([\p{L}\p{N}_$.]+)\s*(?::[^=]*)?=\s*(?:async)?$`)
	setRe       = regexp.MustCompile(`^\s*=(?:[^=>]|$)`)
	boundRe     = regexp.MustCompile(`^\s*(?:\.\s*bind\(\s*this\s*[,)]|,\s*this\s*\))`) // function () {}.bind(this), map(function () {}, this)
	dataFnRe    = regexp.MustCompile(`^(?:async\s+)?data\s*(?:\(|:\s*(?:async\s+)?(?:function\b|[\p{L}\p{N}_$]+\s*=>|\([^()]*\)\s*(?::[^=]*)?=>))`)
	arrowObjRe  = regexp.MustCompile(`=>\s*\($`)
	exprRe      = regexp.MustCompile(`(?:[(,=:?&|!+\[]|(?:^|[^\p{L}\p{N}_$.])(?:return|new|typeof|void|throw|await|yield))$`) // a function after it is a value: its name is seen only inside it
	returnObjRe = regexp.MustCompile(`(?:^|[^\p{L}\p{N}_$.])return\s*\(?$`)
	hookRe      = regexp.MustCompile(`^(?:beforeCreate|created|beforeMount|mounted|beforeUpdate|updated|beforeUnmount|unmounted|beforeDestroy|destroyed|activated|deactivated|render)$`) // the hooks of a component
	blockWords  = map[string]bool{"if": true, "while": true, "for": true, "with": true, "switch": true, "catch": true, "await": true}
	controlRe   = regexp.MustCompile(`(?:^|[^\p{L}\p{N}_$.#])(if|while|for|with|switch|catch|await)$`)            // before the "(" of a block that is not a function
	loopNameRe  = regexp.MustCompile(`^\(\s*(?:let|const)\s(?:[^=]*?\s(?:of|in)\s|[^=]*)`)                        // the names a loop declares
	spaceRe     = regexp.MustCompile(`(?:^|[^\p{L}\p{N}_$.])(?:(?:namespace|module)\s+[\p{L}\p{N}_$.]+|static)$`) // a block with a var of its own
	varWordRe   = regexp.MustCompile(`(?:^|[^\p{L}\p{N}_$.])(var|let|const)\s`)
	memberMods  = map[string]bool{"declare": true, "public": true, "private": true, "protected": true, "static": true, "async": true, "readonly": true, "abstract": true, "override": true, "accessor": true, "get": true, "set": true}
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
	name            string // the name declared, when it is known
	top             bool   // declared at the top level of its file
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
	dirs map[string]map[string]bool // the names in a folder, as written on disk
	deep bool                       // a chain of re-exports went past maxReexport
	stop time.Time                  // the look through the folder gives up at this moment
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
	b, _, err := readText(d.root, rel, maxFile)
	if err != nil || looksBinary(b) {
		return "", false
	}
	t := plainText(b)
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
	return err == nil && st.Mode().IsRegular() && d.spelled(rel)
}

// spelled tells whether the last part of a path is written as on disk: on a
// disk that ignores case "./M" would otherwise lead to m.ts.
func (d *defLook) spelled(rel string) bool {
	dir := path.Dir(rel)
	names, ok := d.dirs[dir]
	if !ok {
		names = map[string]bool{}
		if p, err := resolveIn(d.root, dir+"/."); err == nil || dir == "." {
			if dir == "." {
				p = d.root
			}
			if es, err := os.ReadDir(p); err == nil {
				for _, e := range es {
					names[e.Name()] = true
				}
			}
		}
		if d.dirs == nil {
			d.dirs = map[string]map[string]bool{}
		}
		d.dirs[dir] = names
	}
	return names[path.Base(rel)]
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
	base     string // the folder baseUrl names, from the root
	hasBase  bool
	paths    map[string][]string
	pathsDir string // the folder of the config that set paths: they resolve there when there is no baseUrl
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
	// a BOM, and a trailing comma with a comment after it (the first pass drops the comment, the second the comma)
	if json.Unmarshal([]byte(stripJSONC(stripJSONC(strings.TrimPrefix(t, "\ufeff")))), &raw) != nil {
		return nil
	}
	dir, c := path.Dir(rel), &tsconfig{}
	var exts []string // "extends" is a string or a list; a later one overrides an earlier one
	switch e := raw.Extends.(type) {
	case string:
		exts = []string{e}
	case []any:
		for _, x := range e {
			if s, ok := x.(string); ok {
				exts = append(exts, s)
			}
		}
	}
	for _, ext := range exts {
		if !strings.HasPrefix(ext, ".") || depth >= 5 {
			continue
		}
		f := path.Join(dir, ext)
		if !d.isFile(f) {
			f += ".json"
		}
		if up := d.loadConfig(f, depth+1); up != nil {
			if up.paths != nil {
				c.paths, c.pathsDir = up.paths, up.pathsDir
			}
			if up.hasBase {
				c.base, c.hasBase = up.base, true
			}
		}
	}
	if raw.CompilerOptions.BaseURL != nil {
		c.base, c.hasBase = path.Join(dir, *raw.CompilerOptions.BaseURL), true
	}
	if raw.CompilerOptions.Paths != nil {
		c.paths, c.pathsDir = raw.CompilerOptions.Paths, dir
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
	base := c.pathsDir
	if c.hasBase {
		base = c.base
	}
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
		return d.file(path.Join(c.base, spec))
	}
	return ""
}

// pyModule turns the module of a Python "from m import x" into a file of the folder, or "".
func (d *defLook) pyModule(mod string) string {
	dots := len(mod) - len(strings.TrimLeft(mod, "."))
	p := strings.ReplaceAll(mod[dots:], ".", "/")
	if p == "" {
		return ""
	}
	var bases []string // the folder of the file and each one above it: src/, backend/ and the like
	for b := path.Dir(d.cur); ; b = path.Dir(b) {
		bases = append(bases, b)
		if b == "." || b == "/" {
			break
		}
	}
	if dots > 0 {
		b := path.Dir(d.cur)
		for i := 1; i < dots; i++ {
			b = path.Dir(b)
		}
		bases = []string{b}
	}
	for _, b := range bases {
		for _, f := range []string{p + ".py", p + "/__init__.py"} {
			if r := path.Join(b, f); d.isFile(r) {
				return r
			}
		}
	}
	return ""
}

// pyImport finds the "from m import orig as name" that brings a name into a Python file.
func pyImport(src, name string) (mod, orig string, ok bool) {
	for _, m := range pyFromRe.FindAllStringSubmatch(src, -1) {
		for _, it := range strings.Split(pyNoteRe.ReplaceAllString(m[2]+m[3], ""), ",") {
			f := strings.Fields(it)
			switch {
			case len(f) == 1 && f[0] == name:
				return m[1], name, true
			case len(f) == 3 && f[1] == "as" && f[2] == name:
				return m[1], f[0], true
			}
		}
	}
	return "", "", false
}

// exported finds what a file gives out under a name ("default" for the default export), through re-exports too.
func (d *defLook) exported(rel, name string, depth int) *defBlock {
	key := rel + "\x00" + name
	if depth > maxReexport {
		d.deep = true
		return nil
	}
	if d.seen[key] {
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
		expr := src[m[2]:m[3]]
		for n := 0; n < 3; n++ { // export default memo(Name): the name inside the call
			if c := callRe.FindStringSubmatch(expr); c != nil && identOnlyRe.FindStringSubmatch(expr) == nil {
				expr = c[1]
			}
		}
		if id := leadIdentRe.FindStringSubmatch(expr); id != nil { // export default Name;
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
			was := d.deep
			if b := d.exported(f, name, depth+1); b != nil {
				return b
			}
			d.deep = was // a long chain behind an export * that does not have the name is no reason to stop
		}
	}
	if m := regexp.MustCompile(`(?m)^[ \t]*(?:module\.)?exports\.` + regexp.QuoteMeta(name) + `\s*=.*$`).FindStringIndex(src); m != nil {
		if id := exportsAsRe.FindStringSubmatch(src[m[0]:m[1]]); id != nil { // exports.x = helper: helper itself
			if b := d.local(rel, src, id[1], depth+1); b != nil {
				return b
			}
		}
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
func declLines(lines []string, name, kind string, stop time.Time) []int {
	is, out := declarer(name, kind, stop), []int{}
	for i, l := range lines {
		if i&1023 == 1023 && !stop.IsZero() && time.Now().After(stop) {
			break
		}
		if strings.Contains(l, name) && (is(l) || (kind == "go" && goGroup(lines, i, name) >= 0)) {
			out = append(out, i)
		}
	}
	return out
}

// declarer tells whether a line declares a name: defPattern, the forms it
// does not know (function *gen, const {a, b} =, let a = 1, b = 2, a Python
// assignment at the top of a module), never inside a comment, and on a long
// line around each place the name stands.
func declarer(name, kind string, stop time.Time) func(string) bool {
	re, n := regexp.MustCompile(uni(defPattern(name).String())), regexp.QuoteMeta(name)
	var more *regexp.Regexp
	switch kind {
	case "py":
		more = regexp.MustCompile(`^` + n + `\s*(?::[^=]*)?=(?:[^=]|$)`)
	case "go":
	default:
		more = regexp.MustCompile(uni(`(?:^|[^\w$.])function\s*\*\s*` + n + `(?:[^\w$]|$)` +
			`|(?:^|[^\w$.])(?:const|let|var)\s+[\w$]+\s*=\s*[^,;(){}\[\]]*(?:,\s*[\w$]+\s*=\s*[^,;(){}\[\]]*)*,\s*` + n + `\s*(?:[=,;]|$)`))
	}
	match := func(l string) bool {
		return re.MatchString(l) || more != nil && more.MatchString(l) || kind != "py" && kind != "go" && unpacks(l, name, kind)
	}
	return func(l string) bool {
		t := strings.TrimSpace(l)
		if strings.HasPrefix(t, "//") || strings.HasPrefix(t, "/*") || (kind == "py" || kind == "") && strings.HasPrefix(t, "#") ||
			kind != "py" && kind != "go" && (t == "*" || strings.HasPrefix(t, "* ")) {
			return false // commented-out code, or the text of a comment
		}
		if len(l) < 2000 {
			return match(l)
		}
		for at, n := 0, 0; ; at++ { // a long line: a window around each place where the whole name stands
			k := strings.Index(l[at:], name)
			if k < 0 || n >= maxWindows || n&63 == 63 && !stop.IsZero() && time.Now().After(stop) {
				return false
			}
			at += k
			b, _ := utf8.DecodeLastRuneInString(l[:at])
			a, _ := utf8.DecodeRuneInString(l[at+len(name):])
			if at > 0 && nameRune(b) || at+len(name) < len(l) && nameRune(a) {
				continue
			}
			n++
			if match(l[max(0, at-200):min(len(l), at+len(name)+300)]) {
				return true
			}
		}
	}
}

// declAll cuts every declaration of a name out of a file, at most maxFileDefs of them.
func declAll(rel string, lines []string, name string) []*defBlock {
	return declUntil(rel, lines, name, time.Time{})
}

// declUntil is declAll that gives up at stop (zero: never).
func declUntil(rel string, lines []string, name string, stop time.Time) []*defBlock {
	var blocks []*defBlock
	for _, i := range declLines(lines, name, langKind(rel), stop) {
		if n := len(blocks); n > 0 && i+1 < blocks[n-1].from+blocks[n-1].all { // an overload, or a line inside the block before it
			continue
		}
		if len(blocks) >= maxFileDefs {
			break
		}
		blocks = append(blocks, blockAt(rel, lines, i, name))
	}
	return blocks
}

// declIn finds the declaration of a name in one file. near (a line from 1, or
// 0) picks the one closest above that line; otherwise an exported one wins.
func declIn(rel, src, name string, near int) *defBlock {
	if !strings.Contains(src, name) {
		return nil
	}
	lines := strings.Split(src, "\n")
	blocks := declAll(rel, lines, name)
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

// goGroup reports the line that opens the "const (", "var (" or "type (" group a Go line belongs to, when that line declares the name there.
func goGroup(lines []string, at int, name string) int {
	m := goMemberRe.FindStringSubmatch(lines[at])
	if m == nil || !regexp.MustCompile(`^\s+(?:[A-Za-z_]\w*\s*,\s*)*`+regexp.QuoteMeta(name)+`(?:\W|$)`).MatchString(lines[at]) {
		return -1
	}
	for i := at - 1; i >= 0 && at-i < 400; i-- {
		l := lines[i]
		if strings.HasPrefix(l, "const (") || strings.HasPrefix(l, "var (") || strings.HasPrefix(l, "type (") {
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
				b := cutBlock(rel, lines, at, blockStart(lines, g, kind), end)
				b.name = name
				return b
			}
		}
	}
	var again *regexp.Regexp
	if name != "" {
		again = defPattern(name)
	}
	end, ok := at, false
	switch kind {
	case "py":
		end, ok = pyEnd(lines, at), true
	case "js", "go", "c":
		var body bool
		end, body, ok = stmtEnd(lines, at, kind)
		for n := 0; ok && !body && kind == "js" && name != "" && !valueDeclRe.MatchString(lines[at]) && n < 30; n++ { // signatures without a body: the overloads and the implementation go together
			next := end + 1
			for next < len(lines) && strings.TrimSpace(lines[next]) == "" {
				next++
			}
			if next >= len(lines) || !again.MatchString(lines[next]) {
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
	b := cutBlock(rel, lines, at, blockStart(lines, at, kind), end)
	if !ok && b.from-1+b.all < len(lines) && strings.TrimSpace(lines[b.from-1+b.all]) != "" {
		b.cut = true // the end was not found: what follows may belong to it
	}
	b.name = name
	return b
}

func cutBlock(rel string, lines []string, at, from, end int) *defBlock {
	end = min(max(end, at), len(lines)-1)
	b := &defBlock{path: rel, line: at + 1, from: from + 1, all: end - from + 1, top: indent(lines[at]) == 0}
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
		case strings.HasPrefix(t, "//") && kind != "py", strings.HasPrefix(t, "#") && (kind == "py" || kind == ""):
			if codeComment(t) { // commented-out old code is not a comment about the declaration
				return from
			}
			from--
		case strings.HasPrefix(t, "@") && kind != "go":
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

// codeComment says whether a // or # line holds commented-out code rather than prose.
func codeComment(t string) bool {
	c := strings.TrimSpace(strings.TrimLeft(t, "/#"))
	return codeLineRe.MatchString(c) || strings.HasSuffix(c, ";") || strings.HasSuffix(c, "{") || strings.HasSuffix(c, "}")
}

// pyEnd finds the last line of a Python def or class: everything indented deeper than its first line.
func pyEnd(lines []string, at int) int {
	in, depth, i := indent(lines[at]), 0, at
	for ; i < len(lines) && i-at < 200; i++ { // the signature may run over several lines
		l := pyCode(lines[i])
		depth += strings.Count(l, "(") + strings.Count(l, "[") - strings.Count(l, ")") - strings.Count(l, "]")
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
		if t := strings.TrimSpace(lines[j]); t == "" || strings.HasPrefix(t, "#") { // a comment may stand in any column
			continue
		}
		if indent(lines[j]) <= in {
			break
		}
		end, triple = j, odd
	}
	return end
}

// pyCode is a Python line without its strings and its comment, for counting brackets.
func pyCode(l string) string {
	var b strings.Builder
	for i := 0; i < len(l); i++ {
		switch c := l[i]; c {
		case '#':
			return b.String()
		case '"', '\'':
			k := closeQuote(l, i, c)
			if k < 0 {
				return b.String()
			}
			i = k
		default:
			b.WriteByte(c)
		}
	}
	return b.String()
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
		quoted // a string that goes on to the next line after a backslash
	)
	mode, depth := code, 0
	var tpl []int // the depth at each ${ that is open
	var last, prev, qc byte
	word, sig := "", false
	var ctl []bool  // for each open bracket: whether it follows if, while, for
	ctlEnd := false // the ")" just read closed the condition of an if, while, for: a "/" after it starts a regular expression
	head := strings.TrimSpace(lines[at])
	member := !stmtWordRe.MatchString(head) // a field or a method: a comma ends it too
	decl := kind == "js" && declHeadRe.MatchString(head)
	for i := at; i < len(lines) && i-at < maxDefScan; i++ {
		line := lines[i]
		for j := 0; j < len(line); j++ {
			c := line[j]
			switch mode {
			case quoted:
				k := closeQuote(line, j-1, qc)
				if k < 0 {
					if !strings.HasSuffix(line, `\`) {
						mode = code
					}
					j = len(line)
				} else {
					j, mode = k, code
					prev, last, word, sig = last, '"', "", true
				}
				continue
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
				} else if kind == "js" && strings.HasSuffix(line, `\`) {
					mode, qc, j = quoted, c, len(line)
					continue
				}
			case c == '`' && (kind == "js" || kind == "go"):
				mode = template
				sig = true
				continue
			case c == '/' && kind == "js" && j+1 < len(line) && line[j+1] != '>' && line[j+1] != ' ' && line[j+1] != '=' &&
				(!sig || strings.IndexByte("(,=:[!&|?{;+-*%~^", last) >= 0 && last != 0 || regexWords[word] || last == '>' && prev == '=' || last == ')' && ctlEnd):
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
				ctl = append(ctl, c == '(' && last == 'a' && ctlWords[word])
			case ')', ']', '}':
				if c == '}' && len(tpl) > 0 && depth == tpl[len(tpl)-1] {
					tpl, mode = tpl[:len(tpl)-1], template
					continue
				}
				if n := len(ctl); n > 0 {
					ctlEnd, ctl = ctl[n-1], ctl[:n-1]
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
		if decl && body && last == '}' { // a function or a class: a line after it that starts with ( or [ is another statement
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
		if last == '>' && strings.HasSuffix(strings.TrimRight(line, " \t"), " >") && next != "" && !stmtWordRe.MatchString(next) {
			continue // "a >" with the right side on the next line
		}
		if next == "" || strings.IndexByte("|&.?:+-*/%)]}=,([{<>`", next[0]) < 0 && !nextContRe.MatchString(next) {
			return i, body, true
		}
	}
	return at, body, false
}

// unpacks tells whether a const { … } or const [ … ] of the line declares the name.
func unpacks(l, name, kind string) bool {
	if !strings.Contains(l, name) {
		return false
	}
	for _, m := range unpackRe.FindAllStringIndex(l, -1) {
		if nameAmong(l, m[1], skipOver(l, m[1], len(l), "", false, kind), l[m[1]-1], name, kind) >= 0 {
			return true
		}
	}
	return false
}

const (
	maxScope = 2000    // lines above a name where its parameter is looked for
	maxHead  = 60      // lines of one header
	maxLine  = 1 << 16 // a longer line is not read as a header
)

// paramAt finds the parameter a name at line at (from 0) stands for: in the
// headers of the functions around it, the nearest first, or in the line itself.
// A header may take several lines, and so may a const { … } above, which is
// found here too. line has the name, from and to are the lines of the header;
// line is -1 when the name is no parameter.
func paramAt(lines []string, at int, name, kind string) (line, from, to int) {
	if at < 0 || at >= len(lines) {
		return -1, -1, -1
	}
	in := indent(lines[at])
	for i := at; i >= 0 && at-i < maxScope; i-- {
		t := strings.TrimSpace(lines[i])
		if t == "" || i < at && indent(lines[i]) > in || len(t) > maxLine {
			continue
		}
		beside := i < at && indent(lines[i]) == in // not around the name: only the end of a const { … } counts
		if beside && t[0] != '}' && t[0] != ']' {
			continue
		}
		in = indent(lines[i])
		ends := []int{i}
		if !beside {
			ends = append(ends, headEnds(lines, i, 1)...)
		}
		for _, o := range append([]int{i}, headEnds(lines, i, -1)...) {
			for _, c := range ends {
				if c > i && c < at || beside && o == i {
					continue
				}
				if n := headName(lines, o, c, name, kind, beside); n >= 0 {
					return n, o, c
				}
			}
		}
	}
	return -1, -1, -1
}

// headEnds gives the lines where the brackets left open at the end of line i
// close (dir 1), or where those closed at its start open (dir -1). A line of
// both kinds, "}: Props, {", leads on to the next one.
func headEnds(lines []string, i, dir int) (out []int) {
	opens := func(l string) bool {
		if k := strings.Index(l, " //"); k >= 0 {
			l = l[:k]
		}
		l = strings.TrimRight(l, " \t\r")
		return l != "" && strings.IndexByte("([{", l[len(l)-1]) >= 0
	}
	closes := func(l string) bool {
		l = strings.TrimLeft(l, " \t")
		return l != "" && strings.IndexByte(")]}", l[0]) >= 0
	}
	near, far := opens, closes
	if dir < 0 {
		near, far = closes, opens
	}
	in := indent(lines[i])
	for k := i; near(lines[k]); {
		n := k + dir
		for n >= 0 && n < len(lines) && (n-i)*dir < maxHead && (strings.TrimSpace(lines[n]) == "" || indent(lines[n]) > in) {
			n += dir
		}
		if n < 0 || n >= len(lines) || (n-i)*dir >= maxHead || indent(lines[n]) != in || !far(lines[n]) || len(lines[n]) > maxLine {
			break
		}
		out, k = append(out, n), n
	}
	return out
}

// headName gives the line where the name is declared by a list of names that
// opens on line o and closes on line c: parameters, or const { … } over several
// lines (the only ones looked at when vars is set). -1: there is none.
func headName(lines []string, o, c int, name, kind string, vars bool) int {
	l := strings.Join(lines[o:c+1], "\n")
	if !strings.Contains(l, name) {
		return -1
	}
	first, last := len(lines[o]), len(l)-len(lines[c])
	var spans [][2]int
	if !vars {
		spans = paramSpans(l, kind)
	}
	if o < c && kind != "py" && kind != "go" {
		for _, m := range unpackRe.FindAllStringIndex(l, -1) {
			spans = append(spans, [2]int{m[1], skipOver(l, m[1], len(l), "", false, kind)})
		}
	}
	for _, p := range spans {
		if p[0] > first || p[1] < last || p[1] > len(l) {
			continue
		}
		open := byte('(')
		if p[0] > 0 && (l[p[0]-1] == '{' || l[p[0]-1] == '[') {
			open = l[p[0]-1]
		}
		if k := nameAmong(l, p[0], p[1], open, name, kind); k >= 0 {
			return o + strings.Count(l[:k], "\n")
		}
	}
	return -1
}

// paramSpans gives the places of the parameter lists of the functions a text
// opens: before each =>, after function, def, func and catch, and of a method.
func paramSpans(l, kind string) (out [][2]int) {
	add := func(o int) int { // the list that opens at o
		if o < 0 || o >= len(l) || l[o] != '(' {
			return -1
		}
		c := bracket(l, o, 1)
		if c > o {
			out = append(out, [2]int{o + 1, c})
		}
		return c
	}
	if kind == "go" { // the receiver, the parameters and the named results
		for _, m := range goFuncRe.FindAllStringIndex(l, -1) {
			for i := m[1]; ; {
				c := add(i + len(goGapRe.FindString(l[i:])))
				if c < 0 {
					break
				}
				i = c + 1
			}
		}
		return out
	}
	for _, m := range fnHeadRe.FindAllStringIndex(l, -1) {
		add(pastTypes(l, m[1]))
	}
	if kind == "py" {
		for _, m := range lambdaRe.FindAllStringSubmatchIndex(l, -1) {
			out = append(out, [2]int{m[2], m[3]})
		}
		return out
	}
	for k := 0; ; {
		j := strings.Index(l[k:], "=>")
		if j < 0 {
			break
		}
		j += k
		e := strings.TrimRight(l[:j], " \t\n")
		if c := resultColon(e); c > 0 { // (a: A): Result =>
			e = e[:c]
		}
		if strings.HasSuffix(e, ")") {
			if o := bracket(e, len(e)-1, -1); o >= 0 {
				out = append(out, [2]int{o + 1, len(e) - 1})
			}
		} else if id := lastIdentRe.FindString(e); id != "" {
			out = append(out, [2]int{len(e) - len(id), len(e)})
		}
		k = j + 2
	}
	if _, o, c := method(l); o >= 0 {
		out = append(out, [2]int{o + 1, c})
	}
	return out
}

// method reads a text that starts with a method, with a body or as a signature
// with the type of its result: its name and the brackets of its parameters.
func method(l string) (name string, open, end int) {
	m := methHeadRe.FindStringSubmatchIndex(l)
	if m == nil || condWords[l[m[2]:m[3]]] {
		return "", -1, -1
	}
	o := pastTypes(l, m[1])
	if o >= len(l) || l[o] != '(' {
		return "", -1, -1
	}
	c := bracket(l, o, 1)
	if c < 0 || !methTailRe.MatchString(l[c:]) {
		return "", -1, -1
	}
	return l[m[2]:m[3]], o, c
}

// pastTypes steps over spaces and the <…> of a generic function.
func pastTypes(l string, i int) int {
	i += len(l[i:]) - len(strings.TrimLeft(l[i:], " \t\n"))
	if i < len(l) && l[i] == '<' {
		i = skipOver(l, i+1, len(l), ">", true, "js") + 1
		if i < len(l) {
			i += len(l[i:]) - len(strings.TrimLeft(l[i:], " \t\n"))
		}
	}
	return min(i, len(l))
}

// resultColon finds the colon of the result type at the end of an arrow head: "(a): T" gives its place, -1 when there is no type.
func resultColon(e string) int {
	depth := 0
	for i := len(e) - 1; i > 0; i-- {
		switch e[i] {
		case ')', ']', '}':
			depth++
		case '>':
			if e[i-1] == '=' {
				if depth == 0 {
					return -1
				}
				i--
			} else {
				depth++
			}
		case '(', '[', '{', '<':
			if depth--; depth < 0 {
				return -1
			}
		case ':':
			if depth == 0 {
				if e[i-1] == ')' {
					return i
				}
				return -1
			}
		case ';', ',', '=':
			if depth == 0 {
				return -1
			}
		}
	}
	return -1
}

// skipText gives the place after the string or the comment that starts at i; i itself when there is none.
func skipText(l string, i int, kind string) int {
	upTo := func(from int, end string) int {
		if k := strings.Index(l[from:], end); k >= 0 {
			return from + k + len(end)
		}
		return -1
	}
	k := -1
	switch c := l[i]; {
	case c == '"' || c == '\'' || c == '`':
		for k = i + 1; k < len(l) && l[k] != c; k++ {
			if l[k] == '\\' {
				k++
			} else if l[k] == '\n' && c != '`' {
				return i
			}
		}
		if k++; k > len(l) {
			return i
		}
	case kind == "py" && c == '#' || kind != "py" && strings.HasPrefix(l[i:], "//"):
		if k = strings.IndexByte(l[i:], '\n'); k < 0 {
			return len(l)
		}
		k += i
	case kind != "py" && strings.HasPrefix(l[i:], "/*"):
		k = upTo(i+2, "*/")
	}
	return max(i, k)
}

// skipOver walks from i to the first of the bytes in stop, or to the bracket
// that closes what i is in; brackets in between are passed whole. typ: the text
// is a type, where < > are brackets.
func skipOver(l string, i, end int, stop string, typ bool, kind string) int {
	depth := 0
	for i < end {
		if k := skipText(l, i, kind); k > i {
			i = k
			continue
		}
		c := l[i]
		if typ && c == '=' && i+1 < end && l[i+1] == '>' {
			i += 2
			continue
		}
		if depth == 0 && strings.IndexByte(stop, c) >= 0 {
			return i
		}
		switch {
		case strings.IndexByte("([{", c) >= 0 || typ && c == '<':
			depth++
		case strings.IndexByte(")]}", c) >= 0 || typ && c == '>':
			if depth--; depth < 0 {
				return i
			}
		}
		i++
	}
	return end
}

// nameAmong finds a name among those a list declares, l[i:end] inside the
// bracket open: not in a type, a default value or the key of "key: name". In a
// C-like or an unknown language any whole word counts.
func nameAmong(l string, i, end int, open byte, name, kind string) int {
	end = min(end, len(l))
	if i > end {
		return -1
	}
	if kind == "go" {
		return goAmong(l, i, end, name)
	}
	pat := []byte{open}
	for i < end {
		if k := skipText(l, i, kind); k > i {
			i = k
			continue
		}
		r, n := utf8.DecodeRuneInString(l[i:])
		top := pat[len(pat)-1]
		switch {
		case nameRune(r):
			k := i
			for k < end {
				r, n := utf8.DecodeRuneInString(l[k:])
				if !nameRune(r) {
					break
				}
				k += n
			}
			key := top == '{' && strings.HasPrefix(strings.TrimLeft(l[k:end], " \t\n"), ":")
			if l[i:k] == name && !key {
				return i
			}
			i = k
			continue
		case kind != "js" && kind != "py": // the type stands before the name
		case r == '@': // a decorator
			for i++; i < end && (l[i] == '.' || l[i] == '$' || wordByte(l[i])); i++ {
			}
			continue
		case r == '(':
			i = skipOver(l, i+1, end, "", false, kind)
		case r == '{' || r == '[':
			pat = append(pat, l[i])
		case (r == '}' || r == ']') && len(pat) > 1:
			pat = pat[:len(pat)-1]
		case r == ':' && top != '{':
			i = skipOver(l, i+1, end, ",=", true, kind)
			continue
		case r == '=':
			i = skipOver(l, i+1, end, ",", false, kind)
			continue
		}
		i += n
	}
	return -1
}

// goAmong is nameAmong for Go: the first word of each part, unless the list has types only.
func goAmong(l string, i, end int, name string) int {
	found, named := -1, false
	for i < end {
		k := skipOver(l, i, end, ",", false, "go")
		part := l[i:k]
		from := i + len(part) - len(strings.TrimLeft(part, " \t\n"))
		word := leadNameRe.FindString(strings.TrimSpace(part))
		if word == name && found < 0 {
			found = from
		}
		named = named || word != "" && strings.ContainsAny(strings.TrimSpace(part)[len(word):], " \t")
		i = k + 1
	}
	if !named {
		return -1
	}
	return found
}

// localAt finds the local variable of Go or Python a name at line at (from 0)
// stands for: the line that declares it in the function around, or -1. param is
// the line of the parameter of that name, or -1.
func localAt(lines []string, at, param int, name, kind string) int {
	switch {
	case at < 0 || at >= len(lines):
	case kind == "go":
		return goLocal(lines, at, name)
	case kind == "py":
		return pyLocal(lines, at, param, name)
	}
	return -1
}

// goLocal walks up to the head of the function and takes the nearest
// declaration whose block, told by the indentation, is still open at line at.
// "a, name :=" only assigns when the name is declared above in the same block:
// again keeps that line while the rest of the block is looked through.
func goLocal(lines []string, at int, name string) int {
	n, more := regexp.QuoteMeta(name), `(?:[\w]+\s*,\s*)*`
	short := regexp.MustCompile(uni(`^\s*(?:(?:\}\s*else\s+)?(?:if|for|switch)\s+|case\s+)?` + more + n + `\s*(?:,\s*[\w]+\s*)*:=`))
	long := regexp.MustCompile(uni(`^\s*(?:var|const)\s+` + more + n + `(?:[^\w]|$)`))
	member := regexp.MustCompile(uni(`^\s*` + more + n + `(?:[^\w.(]|$)`))
	in, closed := indent(lines[at]), false // closed: a block in the row of line in has ended above line at
	again := -1
	for i := at; i >= 0 && at-i < maxScope; i-- {
		l := lines[i]
		ind := indent(l)
		if ind == 0 && l != "" {
			if i == at || goTopRe.MatchString(l) {
				return again
			}
			continue // the text of a raw string, a label, the end of a long header
		}
		if i < at && ind > in || len(l) > maxLine || goLabelRe.MatchString(l) && strings.TrimSpace(l) != "default:" {
			continue
		}
		c := strings.TrimRight(bareLine(l, "go"), " \t\r")
		t := strings.TrimSpace(c)
		if t == "" {
			continue
		}
		if again >= 0 && ind < in { // the head of its block
			return again
		}
		beside := i < at && ind == in
		if ind < in {
			in, closed = ind, false
		}
		if beside && t[0] == '}' && !strings.HasSuffix(t, "{") {
			closed = true
		}
		if goGroupRe.MatchString(c) { // var ( … ): its last member of that name
			found, row := -1, -1
			for j := i + 1; j <= at && !(indent(lines[j]) == ind && strings.HasPrefix(lines[j][ind:], ")")); j++ {
				if b := bareLine(lines[j], "go"); strings.TrimSpace(b) != "" {
					if row < 0 {
						row = indent(lines[j])
					}
					if indent(lines[j]) == row && member.MatchString(b) {
						found = j
					}
				}
			}
			if found >= 0 {
				return found
			}
		}
		if !strings.Contains(l, name) {
			continue
		}
		head := goHeadRe.MatchString(c)
		if long.MatchString(c) {
			if !inText(lines, i, name, "go") {
				return i
			}
		} else if short.MatchString(c) && (i == at || !head || again < 0 && !closed && !strings.HasSuffix(t, "}") && !(beside && strings.HasPrefix(t, "case"))) && !inText(lines, i, name, "go") {
			if head {
				return i
			}
			again = i
		}
	}
	return again
}

// pyLocal looks in the function around line at, then in the ones around it. A
// name belongs to the whole function: for, with, except and import declare it
// each time, an assignment only when nothing above it in the function did.
func pyLocal(lines []string, at, param int, name string) int {
	word := regexp.MustCompile(uni(`(?:^|[^\w])` + regexp.QuoteMeta(name) + `(?:[^\w]|$)`))
	has := func(re *regexp.Regexp, l string) bool {
		for _, m := range re.FindAllStringSubmatch(l, -1) {
			if word.MatchString(m[1]) {
				return true
			}
		}
		return false
	}
	n := regexp.QuoteMeta(name)
	as := regexp.MustCompile(uni(`\sas\s+(?:` + n + `|\((?:[\w]+\s*,\s*)*` + n + `)(?:[^\w.\[(]|$)`))
	walrus := regexp.MustCompile(uni(`(?:^|[^\w.])` + n + `\s*:=`))
	outside := regexp.MustCompile(uni(`^\s*(global|nonlocal)\s+(?:[\w]+\s*,\s*)*` + n + `(?:[^\w]|$)`))
	last := at
	for h, in := at-1, indent(lines[at]); h >= 0 && in > 0 && at-h < maxScope; h-- {
		m := pyBlockRe.FindStringSubmatch(lines[h])
		if m == nil || indent(lines[h]) >= in || pyEnd(lines, h) < at {
			continue
		}
		in = indent(lines[h])
		to := last
		last = h - 1
		if m[1] == "class" { // its names are not seen from its methods
			continue
		}
		code, depth := pyScan(lines[h : to+1])
		found, over := -1, false
		if param >= h {
			found = param
		}
		for i := h + 1; i <= to; i++ {
			c, d := code[i-h], depth[i-h]
			if d == 0 && pyBlockRe.MatchString(c) { // a function beside
				if e := pyEnd(lines, i); e < at {
					i = e
					continue
				}
			}
			if !strings.Contains(c, name) {
				continue
			}
			if m := outside.FindStringSubmatch(c); m != nil {
				if m[1] == "global" {
					return -1
				}
				over = true
				break
			}
			switch {
			case i == at && has(pyEachRe, c), as.MatchString(c), d == 0 && has(pyForRe, c):
				found = i
			case found < 0 && (d == 0 && has(pySetRe, c) || walrus.MatchString(c)):
				found = i
			}
		}
		if found >= 0 && !over {
			return found
		}
	}
	return -1
}

// alien tells whether a name on line at (from 0) is not the local variable but a
// name of what is called or made there: the argument in f(name=1) of Python, the
// field in T{name: 1} of Go. The column is not known, so each place of the name
// on the line has to be one; a name after a dot is not counted. field is the
// declaration of the field, when its type is in the folder.
func (d *defLook) alien(lines []string, at int, name, kind string) (field *defBlock, ok bool) {
	if at < 0 || at >= len(lines) || len(lines[at]) > maxLine {
		return nil, false
	}
	sign := map[string]string{"py": `\s*=(?:[^=]|$)`, "go": `\s*:(?:[^=]|$)`}[kind]
	if sign == "" || !regexp.MustCompile(regexp.QuoteMeta(name)+sign).MatchString(lines[at]) {
		return nil, false
	}
	after := regexp.MustCompile(`^` + sign)
	var src string // the code up to the end of the line
	if kind == "py" {
		code, _ := pyScan(lines[:at+1])
		src = strings.Join(code, "\n")
	} else {
		src = goCode(strings.Join(lines[:at+1], "\n"))
	}
	var open []int // the brackets not closed yet
	found, last := false, ""
	for i, row := 0, strings.LastIndexByte(src, '\n')+1; i < len(src); i++ {
		switch src[i] {
		case '(', '[', '{':
			open = append(open, i)
			continue
		case ')', ']', '}':
			open = open[:max(0, len(open)-1)]
			continue
		}
		if i < row || !strings.HasPrefix(src[i:], name) {
			continue
		}
		b, _ := utf8.DecodeLastRuneInString(src[:i])
		a, _ := utf8.DecodeRuneInString(src[i+len(name):])
		if i > 0 && (nameRune(b) || b == '.') || i+len(name) < len(src) && nameRune(a) {
			continue
		}
		prev := strings.TrimRight(src[:i], " \t\r\n")
		if len(open) == 0 || !after.MatchString(src[i+len(name):]) || prev == "" {
			return nil, false
		}
		if c := prev[len(prev)-1]; c != ',' && c != src[open[len(open)-1]] {
			return nil, false
		}
		if kind == "go" {
			t := goLiteral(src, open)
			if t == "" || t[0] == '[' || strings.HasPrefix(t, "map[") { // not a literal, or its keys are values
				return nil, false
			}
			if t != last && t != "struct" {
				if file, ls, row := d.goType(t); row >= 0 {
					if goIndexRe.MatchString(ls[row]) {
						return nil, false
					}
					field = goField(file, ls, row, name)
				}
			}
			last = t
		}
		found = true
	}
	return field, found
}

// goCode is the text of Go with spaces for the comments and quotes for the strings, byte for byte.
func goCode(src string) string {
	out := []byte(src)
	for i := 0; i < len(src); {
		k := skipText(src, i, "go")
		if k == i {
			i++
			continue
		}
		fill := byte('"')
		if src[i] == '/' {
			fill = ' '
		}
		for ; i < k; i++ {
			if out[i] != '\n' {
				out[i] = fill
			}
		}
	}
	return string(out)
}

// goLiteral gives the type of the literal the last open bracket belongs to, ""
// when it is not one: gofmt puts a space before the "{" of a block. A "{" with
// no type takes the one of the elements of the literal around.
func goLiteral(src string, open []int) string {
	if len(open) == 0 || src[open[len(open)-1]] != '{' {
		return ""
	}
	src = src[:open[len(open)-1]]
	if strings.HasSuffix(src, "}") { // struct{ … }{
		k, depth := len(src)-1, 0
		for ; k >= 0; k-- {
			if src[k] == '}' {
				depth++
			} else if src[k] == '{' {
				if depth--; depth == 0 {
					break
				}
			}
		}
		src = strings.TrimRight(src[:max(0, k)], " ")
	}
	if t := goTypeRe.FindString(src); t != "" {
		return t
	}
	if t := strings.TrimRight(src, " \t\r\n"); t == "" || strings.IndexByte("{,:", t[len(t)-1]) < 0 {
		return ""
	}
	t := goLiteral(src, open[:len(open)-1])
	if k := strings.IndexByte(t, '['); k == 0 || strings.HasPrefix(t, "map[") {
		for depth := 0; k < len(t); k++ {
			if t[k] == '[' {
				depth++
			} else if t[k] == ']' {
				if depth--; depth == 0 {
					return strings.TrimLeft(t[k+1:], "*")
				}
			}
		}
	}
	return t
}

// goType finds the declaration of a named type of Go: in the package of the
// file, or for pkg.T in a folder of that name. row is -1 when there is none.
func (d *defLook) goType(t string) (file string, lines []string, row int) {
	t, _, _ = strings.Cut(t, "[")
	pkg, name, far := strings.Cut(t, ".")
	if !far {
		name = t
	}
	is := regexp.MustCompile(uni(`^\s*(?:type\s+)?` + regexp.QuoteMeta(name) + `(?:\[[^\]]*\s[^\]]*\])?\s+(?:=\s*)?[\w*\[]`))
	blocks, _ := d.folder(name, "go")
	for _, b := range blocks {
		if dir := path.Dir(b.path); far && path.Base(dir) != pkg || !far && dir != path.Dir(d.cur) {
			continue
		}
		if text, ok := d.read(b.path); ok {
			if ls := strings.Split(text, "\n"); b.line <= len(ls) && is.MatchString(ls[b.line-1]) {
				return b.path, ls, b.line - 1
			}
		}
	}
	return "", nil, -1
}

// goField finds the field of the struct declared on line row, or gives nil.
func goField(file string, lines []string, row int, name string) *defBlock {
	n := regexp.QuoteMeta(name)
	names := `(?:[\w]+\s*,\s*)*` + n + `(?:\s*,\s*[\w]+)*\s+[\w*\[(<]`
	if regexp.MustCompile(uni(`\sstruct\s*\{(?:.*;)?\s*` + names)).MatchString(lines[row]) { // on one line
		return blockAt(file, lines, row, name)
	}
	if !strings.HasSuffix(strings.TrimSpace(bareLine(lines[row], "go")), "struct {") {
		return nil
	}
	is := regexp.MustCompile(uni(`^\s*(?:` + names + `|\*?(?:[\w]+\.)?` + n + `(?:\[.*\])?\s*(?:""\s*)?$)`)) // the second: an embedded type
	for i := row + 1; i < len(lines); i++ {
		if t := strings.TrimSpace(lines[i]); t != "" && indent(lines[i]) <= indent(lines[row]) {
			break
		}
		if indent(lines[i]) == indent(lines[row])+1 && is.MatchString(bareLine(lines[i], "go")) && !inText(lines, i, name, "go") {
			return blockAt(file, lines, i, name)
		}
	}
	return nil
}

// pyScan gives the lines of Python with "" for a string, without comments, and
// for each line how many brackets are open where it begins.
func pyScan(lines []string) (code []string, depth []int) {
	d, long := 0, "" // long: the quotes that end the long string a line is in
	for _, l := range lines {
		depth = append(depth, d)
		var b strings.Builder
		for i := 0; i < len(l); {
			if long != "" {
				k := strings.Index(l[i:], long)
				if k < 0 {
					break
				}
				i, long = i+k+3, ""
				b.WriteString(`""`)
				continue
			}
			c := l[i]
			if c == '#' {
				break
			}
			if c == '"' || c == '\'' {
				if q := strings.Repeat(string(c), 3); strings.HasPrefix(l[i:], q) {
					i, long = i+3, q
					continue
				}
				k := closeQuote(l, i, c)
				if k < 0 {
					break
				}
				b.WriteString(`""`)
				i = k + 1
				continue
			}
			if strings.IndexByte("([{", c) >= 0 {
				d++
			} else if strings.IndexByte(")]}", c) >= 0 {
				d = max(0, d-1)
			}
			b.WriteByte(c)
			i++
		}
		code = append(code, b.String())
	}
	return code, depth
}

// bareLine is a line without its comments, with "" for a string.
func bareLine(l, kind string) string {
	if strings.IndexAny(l, "\"'`/") < 0 {
		return l
	}
	var b strings.Builder
	for i := 0; i < len(l); {
		if k := skipText(l, i, kind); k > i {
			if l[i] != '/' {
				b.WriteString(`""`)
			}
			i = k
			continue
		}
		b.WriteByte(l[i])
		i++
	}
	return b.String()
}

// inText tells whether the name on line at stands in a comment or a string that began on a line above.
func inText(lines []string, at int, name, kind string) bool {
	start := max(0, strings.Index(lines[at], name))
	for _, l := range lines[:at] {
		start += len(l) + 1
	}
	row := start - max(0, strings.Index(lines[at], name))
	src := strings.Join(lines, "\n")
	for i := 0; i < row; {
		k := skipText(src, i, kind)
		if k > start {
			return true
		}
		i = max(i+1, k)
	}
	return false
}

// before is the code of the nearest line above that is not empty.
func before(lines []string, at int, kind string) string {
	for i := at - 1; i >= 0; i-- {
		if t := strings.TrimSpace(bareLine(lines[i], kind)); t != "" {
			return t
		}
	}
	return ""
}

// outer gives the nearest line above that is indented less, with the line before it when it is a lone "{".
func outer(lines []string, at int) string {
	for i := at - 1; i >= 0 && at-i < maxScope; i-- {
		if t := strings.TrimSpace(lines[i]); t != "" && indent(lines[i]) < indent(lines[at]) {
			if t == "{" && i > 0 {
				return lines[i-1] + " {"
			}
			return lines[i]
		}
	}
	return ""
}

// ownLine tells whether line at (from 0) declares the name in a form declarer
// does not know: a field, a key, a signature, a member of an enum, a local
// variable. Asked only when no declaration was found, to tell it from a use.
// "name =" alone is one only as a field of a class, a member of an enum, or
// after a comma of const, let, var; "name:" is not after the "?" of a condition.
func (d *defLook) ownLine(lines []string, at int, name, kind string) bool {
	if at < 0 || at >= len(lines) || len(lines[at]) > maxLine {
		return false
	}
	var f *jsFile
	depth := 0
	switch kind {
	case "js":
		if time.Until(d.stop) < time.Second { // the folder may have taken all the time
			d.stop = time.Now().Add(time.Second)
		}
		if f = d.jsFile(d.cur); f == nil || at >= len(f.mask) {
			return false
		}
		lines = f.mask // no comments, no text of strings and templates
	case "py":
		code, depths := pyScan(lines[:at+1])
		lines, depth = code, depths[at]
	case "go", "c":
		if inText(lines, at, name, kind) {
			return false
		}
	}
	l, n := lines[at], regexp.QuoteMeta(name)
	is := func(re string) bool { return regexp.MustCompile(uni(re)).MatchString(l) }
	switch kind {
	case "js":
		prev := f.before(at, 0)
		cond := strings.HasSuffix(prev, "?") // c ? name : other
		for _, c := range append([]int{at}, headEnds(lines, at, 1)...) {
			if m, _, _ := method(strings.Join(lines[at:c+1], "\n")); m == name && !cond {
				return true
			}
		}
		if is(`^\s*(?:[\w]+\s+)*#?` + n + `\s*=(?:[^=>]|$)`) {
			if c := f.around(at); c != nil {
				for _, m := range f.members(*c, d.stop) {
					if m.at == at && strings.TrimPrefix(m.name, "#") == strings.TrimPrefix(name, "#") {
						return true
					}
				}
			}
			if o := outer(lines, at); enumRe.MatchString(o) || constListRe.MatchString(o) && (strings.HasSuffix(prev, ",") || constListRe.MatchString(prev) && !strings.Contains(prev, " ")) {
				return true
			}
		}
		return !cond && is(`^\s*(?:(?:export|public|private|protected|static|readonly|declare|abstract|override|accessor)\s+)*#?`+n+`\s*[?!]?:`) ||
			is(`^\s*(?:(?:export|declare)\s+)*(?:interface|type)\s.*[{;,]\s*(?:readonly\s+)?`+n+`\??[:(]`) ||
			is(`(?:^|[^\w$.])(?:const|let|var)\s+(?:[^;(){}\[\]]*,\s*)?`+n+`\s*(?:[,=;:]|$)`) ||
			is(`(?:^|\s)enum\s[^{]*\{(?:.*[,{\s])?`+n+`\s*[,=}]`) ||
			is(`^\s*`+n+`\s*(?:,|$|/[/*])`) && regexp.MustCompile(`(?:^|\s)enum\s[^{]*\{\s*$`).MatchString(outer(lines, at))
	case "py":
		return depth == 0 && (is(`^\s*(?:[\w]+\s*,\s*)*`+n+`\s*(?:,\s*[\w]+\s*)*(?::[^=]*)?=(?:[^=]|$)`) || is(`^\s*`+n+`\s*:\s*\S`)) || // not an argument of a call
			is(`(?:^|[^\w])for\s+\(?(?:[\w]+\s*,\s*)*`+n+`\s*(?:,\s*[\w]+\s*)*\)?\s+in\s`) || is(`\sas\s+`+n+`(?:[^\w]|$)`) || is(`\(\s*`+n+`\s*:=`)
	case "go":
		return is(`(?:^|[\s;{(])(?:[\w]+\s*,\s*)*`+n+`\s*(?:,\s*[\w]+\s*)*:=`) || is(`(?:^|\s)(?:var|const)\s+(?:[\w]+\s*,\s*)*`+n+`(?:[^\w]|$)`) ||
			is(`(?:struct|interface)\s*\{(?:.*;)?\s*`+n+`[\s(]`) ||
			is(`^\s+(?:(?:[\w]+\s*,\s*)*`+n+`(?:\s*,\s*[\w]+)*\s+[\w*\[(<]|`+n+`\()`) && regexp.MustCompile(`(?:^|[^\w])(?:struct|interface)\s*\{\s*$`).MatchString(outer(lines, at))
	}
	set, key := is(`^\s*["']?`+n+`["']?\s*=(?:[^=]|$)`), is(`^\s*["']?`+n+`["']?\s*:(?:[^:=]|$)`)
	if kind == "c" && (set || key) {
		prev, o := before(lines, at, kind), outer(lines, at)
		key = key && !strings.HasSuffix(prev, "?")
		set = set && (name[0] == '$' || enumRe.MatchString(o) || strings.HasSuffix(prev, ",") && cListRe.MatchString(o))
	}
	if set || key || is(`^\s*(?:--|[.#@$])`+n+`(?:[^\w-]|$)`) || is(`[(,]\s*(?:mut\s+)?`+n+`\s*:`) {
		return true
	}
	for _, m := range regexp.MustCompile(uni(`([\w]+)[>\]*&?]*\s+[*&]*`+n+`\s*(?:[=;,({\[):]|$)`)).FindAllStringSubmatch(l, -1) { // Type name
		if !notTypes[m[1]] {
			return true
		}
	}
	return false
}

// notTypes are the words of C-like languages after which a name is used.
var notTypes = map[string]bool{"return": true, "new": true, "throw": true, "else": true, "case": true, "in": true, "is": true, "as": true, "await": true, "yield": true, "delete": true,
	"typeof": true, "instanceof": true, "goto": true, "using": true, "import": true, "package": true, "extends": true, "implements": true, "throws": true, "and": true, "or": true, "not": true, "echo": true}

// bracket finds the bracket that pairs with the one at i, walking in the direction dir; -1 when there is none.
func bracket(l string, i, dir int) int {
	depth := 0
	for ; i >= 0 && i < len(l); i += dir {
		switch l[i] {
		case '(':
			depth += dir
		case ')':
			depth -= dir
		}
		if depth == 0 {
			return i
		}
	}
	return -1
}

// inScope tells whether a nested declaration on line decl still holds on line at: no line between is indented less.
func inScope(lines []string, decl, at int) bool {
	in := indent(lines[decl])
	for i := decl + 1; i <= at && i < len(lines); i++ {
		if strings.TrimSpace(lines[i]) != "" && indent(lines[i]) < in {
			return false
		}
	}
	return true
}

// uni makes the word boundaries of a pattern Unicode: \w inside its classes becomes letters, digits and _.
func uni(re string) string { return strings.ReplaceAll(re, `\w`, `\p{L}\p{N}_`) }

// nameRune tells whether a rune can be part of a name.
func nameRune(r rune) bool { return r == '_' || r == '$' || unicode.IsLetter(r) || unicode.IsDigit(r) }

// folder looks through the files of the folder for the lines that declare a
// name, by the whole name, in files of the asking file's language. The asking
// file is read as the page has it. It stops after maxFolder declarations or
// when d.stop has passed; more says it stopped.
func (d *defLook) folder(name, kind string) (blocks []*defBlock, more bool) {
	add := func(rel, t string) bool {
		if !strings.Contains(t, name) {
			return true
		}
		for _, b := range declUntil(rel, strings.Split(t, "\n"), name, d.stop) {
			if len(blocks) >= maxFolder {
				more = true
				return false
			}
			blocks = append(blocks, b)
		}
		return true
	}
	if !add(d.cur, d.src) {
		return
	}
	root := d.root
	walkFiles(root, func(p string, e fs.DirEntry) error {
		if time.Now().After(d.stop) {
			more = true
			return filepath.SkipAll
		}
		rel, err := filepath.Rel(root, p)
		if rel = filepath.ToSlash(rel); err != nil || rel == d.cur || kind != "" && langKind(rel) != kind {
			return nil
		}
		if st, err := e.Info(); err != nil || st.Size() > maxFile || st.Size() == 0 {
			return nil
		}
		b, err := os.ReadFile(p)
		if err != nil || looksBinary(b) || !bytes.Contains(b, []byte(name)) {
			return nil
		}
		if !add(rel, plainText(b)) {
			return filepath.SkipAll
		}
		return nil
	})
	return
}

// ---------- this.name: the member of the class around the caret, or of its parents ----------

// jsMask blanks what is not code, byte for byte: comments and the text of
// templates become spaces, strings and regular expressions zeros. The code in
// the ${ } of a template stays. What it cannot pair on a line is left as it is.
//
// The text of a JSX tag is not parsed, so a "/*" or a single "`" in it looks
// like the start of a literal and would blank the file up to the next one or to
// its end. One that has no end on its line and stands as in prose (strayOpen,
// not in .ts) is therefore blanked alone; a "/*" that a "*/" below closes only
// after a tag on its line or as in a path (pathOpen): after code it is a comment. Where that is not enough, the caller
// asks again with alone: then no template goes over a line, and a comment does
// only from the start of a line. text is the lines without such openers, for
// stmtEnd; whole is false when a literal was still open at the end.
func jsMask(lines []string, jsx, alone bool, stop time.Time) (out, text []string, whole bool) {
	const (
		code = iota
		comment
		template
		quoted // a string that goes on to the next line after a backslash
	)
	out, text = append([]string(nil), lines...), lines
	lastEnd := len(lines) - 1 // the last line that can close a comment
	for lastEnd >= 0 && !strings.Contains(lines[lastEnd], "*/") {
		lastEnd--
	}
	mode, depth := code, 0
	var tpl []int // the depth of braces at each ${ that is open
	var last, prev, qc byte
	word, ctlEnd := "", false
	var ctl []bool // for each open "(": whether it follows if, while, for
	for i, line := range lines {
		if i&255 == 255 && time.Now().After(stop) {
			return out, text, true
		}
		var b []byte
		noTick, noEnd := false, false // the rest of the line has no "`", no "*/"
		fill := func(from, to int, c byte) {
			if b == nil {
				b = []byte(line)
			}
			for ; from < to; from++ {
				b[from] = c
			}
		}
		stray := func(j, n int) { // n bytes that open nothing
			fill(j, j+n, ' ')
			if &text[0] == &lines[0] {
				text = append([]string(nil), lines...)
			}
			text[i] = text[i][:j] + strings.Repeat(" ", n) + text[i][j+n:]
		}
		for j := 0; j < len(line); j++ {
			c := line[j]
			switch mode {
			case quoted:
				k := closeQuote(line, j-1, qc)
				if k >= 0 || !strings.HasSuffix(line, `\`) {
					mode = code
				}
				if k < 0 {
					k = len(line) - 1
				}
				fill(j, k+1, '0')
				j, last, word = k, '"', ""
				continue
			case comment:
				k := strings.Index(line[j:], "*/")
				if k < 0 {
					fill(j, len(line), ' ')
					j = len(line)
				} else {
					fill(j, j+k+2, ' ')
					j, mode = j+k+1, code
				}
				continue
			case template:
				fill(j, j+1, ' ')
				switch {
				case c == '\\' && j+1 < len(line):
					fill(j+1, j+2, ' ')
					j++
				case c == '`':
					fill(j, j+1, '0')
					mode, last, word = code, '"', ""
				case c == '$' && j+1 < len(line) && line[j+1] == '{':
					fill(j+1, j+2, ' ')
					tpl, mode, last, word = append(tpl, depth), code, '(', ""
					j++
				}
				continue
			}
			if c == ' ' || c == '\t' || c == '\r' {
				continue
			}
			if c == '/' && j+1 < len(line) && line[j+1] == '/' {
				fill(j, len(line), ' ')
				break
			}
			if c == '/' && j+1 < len(line) && line[j+1] == '*' {
				noEnd = noEnd || !strings.Contains(line[j+2:], "*/")
				if noEnd {
					first := strings.TrimSpace(line[:j]) == ""
					glued := j+2 < len(line) && strings.IndexByte(" \t\r*", line[j+2]) < 0
					if alone && (!first || glued || lastEnd <= i) || jsx && !first && (lastEnd <= i && strayOpen(line, j, "") || glued && pathOpen(line, j) || tagTextRe.MatchString(line[max(0, j-200):j])) {
						stray(j, 2)
						j++
						continue
					}
				}
				fill(j, j+2, ' ')
				mode = comment
				j++
				continue
			}
			k := -1 // the last byte of a literal that starts here
			switch {
			case c == '"' || c == '\'':
				if c == '\'' && j > 0 && wordByte(line[j-1]) && j+1 < len(line) && wordByte(line[j+1]) {
					break // an apostrophe inside a word, as in the text of a JSX tag
				}
				if k = closeQuote(line, j, c); k < 0 && strings.HasSuffix(line, `\`) {
					mode, qc, k = quoted, c, len(line)-1
				}
			case c == '`':
				noTick = noTick || strings.IndexByte(line[j+1:], '`') < 0
				if noTick && (alone || jsx && j > 0 && strayOpen(line, j, word) && (line[j-1] == ' ' || !wordByte(line[j-1]))) {
					stray(j, 1)
					continue
				}
				fill(j, j+1, '0')
				mode = template
				continue
			case c == '/' && j+1 < len(line) && line[j+1] != '>' && line[j+1] != ' ' && line[j+1] != '=' &&
				(strings.IndexByte("\x00(,=:[!&|?{;+-*%~^", last) >= 0 || regexWords[word] || last == '>' && prev == '=' || last == ')' && ctlEnd):
				k = closeQuote(line, j, '/')
			}
			if k > 0 {
				fill(j, k+1, '0')
				j, prev, last, word = k, last, '"', ""
				continue
			}
			if wordByte(c) {
				k := j
				for k < len(line) && wordByte(line[k]) {
					k++
				}
				prev, last, word = last, 'a', line[j:k]
				j = k - 1
				continue
			}
			switch c {
			case '(':
				ctl = append(ctl, last == 'a' && ctlWords[word])
			case ')':
				ctlEnd = false
				if n := len(ctl); n > 0 {
					ctlEnd, ctl = ctl[n-1], ctl[:n-1]
				}
			case '{':
				depth++
			case '}':
				if n := len(tpl); n > 0 && depth == tpl[n-1] {
					fill(j, j+1, ' ')
					tpl, mode = tpl[:n-1], template
					continue
				}
				depth--
			}
			prev, last, word = last, c, ""
		}
		if b != nil {
			out[i] = string(b)
		}
		if alone && (mode == template || len(tpl) > 0) {
			mode, tpl = code, nil
		}
	}
	return out, text, mode == code && len(tpl) == 0
}

// strayOpen tells whether what stands on a line before a "/*" or a "`" is
// prose: the text of a tag, or a word that no operator follows. word is the
// last one, when a template may go on after it (return `…`).
func strayOpen(line string, j int, word string) bool {
	left := strings.TrimRight(line[max(0, j-200):j], " \t")
	if left == "" || regexWords[word] || word == "default" {
		return false
	}
	c := left[len(left)-1]
	return wordByte(c) || c == '.' || c == '/' || tagTextRe.MatchString(left)
}

// pathOpen tells whether a "/*" stands as in a path, src/*.ts, on a line with no code before it.
func pathOpen(line string, j int) bool {
	return j > 0 && (wordByte(line[j-1]) || line[j-1] == '/') && !strings.ContainsAny(line[:j], ";=({")
}

// balanced tells whether the braces of a masked text pair up.
func balanced(mask []string) bool {
	depth := 0
	for _, l := range mask {
		for j := 0; j < len(l); j++ {
			if l[j] == '{' {
				depth++
			} else if l[j] == '}' {
				if depth--; depth < 0 {
					return false
				}
			}
		}
	}
	return depth == 0
}

// jsClass is a class of a file: its header, the brace that opens its body and its last line (lines from 0).
type jsClass struct {
	name, base, sub    string // class name extends base.sub
	at, open, col, end int
}

// jsMember is a member of a class: the line of its name, and its first and last lines.
type jsMember struct {
	name          string
	at, from, end int
	call, body    bool   // a method; one with a body, not an overload
	args          string // the parameters of the constructor, what is nested in them blanked
	argsAt        int
}

// jsFile is a file as a lookup of a member sees it.
type jsFile struct {
	rel     string
	lines   []string
	mask    []string // jsMask
	text    []string
	classes []jsClass
}

func (d *defLook) jsFile(rel string) *jsFile {
	src, ok := d.read(rel)
	if !ok {
		return nil
	}
	f := &jsFile{rel: rel, lines: strings.Split(src, "\n")}
	ext := strings.ToLower(path.Ext(rel))
	jsx := ext != ".ts" && ext != ".mts" && ext != ".cts"
	var whole bool
	f.mask, f.text, whole = jsMask(f.lines, jsx, false, d.stop)
	if !whole || !balanced(f.mask) { // a literal that never opened, or was never closed, has hidden code
		if mask, text, _ := jsMask(f.lines, jsx, true, d.stop); !whole || balanced(mask) {
			f.mask, f.text = mask, text
		}
	}
	f.findClasses(d.stop)
	return f
}

// findClasses lists the classes of the file, in the order of the text.
func (f *jsFile) findClasses(stop time.Time) {
	opens := map[[2]int]int{}
	for i, l := range f.mask {
		for from := 0; ; {
			k := strings.Index(l[from:], "class")
			if k < 0 {
				break
			}
			j := from + k
			from = j + len("class")
			if j > 0 && (wordByte(l[j-1]) || strings.IndexByte(".#-", l[j-1]) >= 0) || from < len(l) && wordByte(l[from]) {
				continue
			}
			if c, ok := f.classHead(i, from); ok {
				opens[[2]int{c.open, c.col}] = len(f.classes)
				f.classes = append(f.classes, c)
			}
		}
		if i&255 == 255 && time.Now().After(stop) {
			return
		}
	}
	if len(f.classes) == 0 {
		return
	}
	var stack []int // for each open brace: its class, or -1
	for i, l := range f.mask {
		for j := 0; j < len(l); j++ {
			switch l[j] {
			case '{':
				n, ok := opens[[2]int{i, j}]
				if !ok {
					n = -1
				}
				stack = append(stack, n)
			case '}':
				if n := len(stack); n > 0 {
					if c := stack[n-1]; c >= 0 {
						f.classes[c].end = i
					}
					stack = stack[:n-1]
				}
			}
		}
	}
	for n := range f.classes { // a brace misread somewhere shifts the ends: the last line has to stand under the header, or the indentation decides
		c := &f.classes[n]
		in := indent(f.lines[c.at])
		if c.end == c.open || c.end > c.open && indent(f.lines[c.end]) == in && strings.HasPrefix(strings.TrimSpace(f.mask[c.end]), "}") {
			continue
		}
		c.end = c.open
		for i := c.open + 1; i < len(f.lines); i++ {
			if t := strings.TrimSpace(f.mask[i]); t != "" {
				if indent(f.lines[i]) <= in {
					if t[0] == '}' {
						c.end = i
					}
					break
				}
				c.end = i
			}
			if i&255 == 255 && time.Now().After(stop) {
				return
			}
		}
	}
}

// classHead reads the header of a class from after the word "class" to the
// brace of its body: a brace inside < > or ( ) belongs to a type.
func (f *jsFile) classHead(at, col int) (c jsClass, ok bool) {
	c = jsClass{at: at, end: -1}
	rest := strings.TrimLeft(f.mask[at][col:], " \t")
	if nm := leadNameRe.FindString(rest); nm != "extends" && nm != "implements" {
		c.name, rest = nm, strings.TrimSpace(rest[len(nm):])
	}
	if rest == "" && c.name != "" { // "class name" at the end of a line may be prose: the next line has to go on with the header
		for k := at + 1; k < len(f.mask) && k < at+maxJsHead && rest == ""; k++ {
			rest = strings.TrimSpace(f.mask[k])
		}
		if rest != "{" && strings.HasPrefix(rest, "{") { // {value} after the text of a tag
			return c, false
		}
	}
	if !classGoesRe.MatchString(rest) || c.name == "" && rest[0] == '<' {
		return c, false
	}
	var head strings.Builder
	depth := 0
	for k := at; k < len(f.mask) && k < at+maxJsHead; k, col = k+1, 0 {
		l := f.mask[k]
		for j := col; j < len(l); j++ {
			switch ch := l[j]; {
			case ch == '{' && depth == 0:
				c.open, c.col = k, j
				if m := classBaseRe.FindStringSubmatch(head.String()); m != nil {
					c.base, c.sub = m[1], m[2]
				}
				return c, true
			case ch == ';' && depth == 0:
				return c, false
			case strings.IndexByte("<([{", ch) >= 0:
				if depth == 0 && ch != '<' {
					head.WriteByte(ch) // extends mixin(Base): not a name
				}
				depth++
			case ch == '>' && j > 0 && l[j-1] == '=':
			case strings.IndexByte(">)]}", ch) >= 0:
				if depth--; depth < 0 {
					return c, false
				}
			case depth == 0:
				head.WriteByte(ch)
			}
		}
		head.WriteByte(' ')
	}
	return c, false
}

// jsEntry is a member of a class or an entry of an object by its place: line and column of its start, last line.
type jsEntry struct {
	at, col, end int
	body         bool // ended by the brace of a body
}

// entries lists what stands directly inside the brace at line at, column col:
// sep is ";" for a class (a body and the end of a line end a member too) and
// "," for an object.
func (f *jsFile) entries(at, col, last int, sep byte, stop time.Time) (out []jsEntry) {
	depth, seen := 0, at
	fresh, open := false, false
	done := func(end int, body bool) {
		if open {
			out[len(out)-1].end, out[len(out)-1].body, open = end, body, false
		}
	}
	for i := at; i <= last && i < len(f.mask); i++ {
		if i&255 == 255 && time.Now().After(stop) {
			break
		}
		l, j := f.mask[i], 0
		if i == at {
			j = col
		}
		for ; j < len(l); j++ {
			c := l[j]
			if c == ' ' || c == '\t' || c == '\r' {
				continue
			}
			if fresh && depth == 1 && c != sep && c != '}' {
				out = append(out, jsEntry{at: i, col: j, end: i})
				fresh, open = false, true
			}
			switch c {
			case '(', '[', '{':
				if depth++; depth == 1 {
					fresh = true
				}
			case ')', ']', '}':
				if depth--; depth <= 0 {
					done(seen, false)
					return out
				}
				if depth == 1 && c == '}' && sep == ';' {
					if rest := strings.TrimLeft(l[j+1:], " \t"); rest == "" || strings.IndexByte("{.|&[(),?:", rest[0]) < 0 {
						done(i, true)
						fresh = true
					}
				}
			case sep:
				if depth == 1 {
					done(seen, false)
					fresh = true
				}
			}
			seen = i
		}
		if sep == ';' && depth == 1 {
			done(i, false)
		}
	}
	return out
}

// members walks the body of a class from member to member; what is nested in
// them is stepped over. It goes by lines; the members that begin in the middle
// of one, after another or after the brace of the class, are added from entries.
func (f *jsFile) members(c jsClass, stop time.Time) []jsMember {
	var out, deep []jsMember
	in := -1 // the indentation of the first member
	next := c.open + 1
	for _, e := range f.entries(c.open, c.col, c.end, ';', stop) {
		if e.at != c.open && strings.TrimSpace(f.mask[e.at][:e.col]) == "" {
			continue
		}
		if m, ok := f.member(e.at, e.col, e.end); ok {
			m.body = e.body
			deep = append(deep, m)
		}
		if e.at == c.open {
			next = max(next, e.end+1)
		}
	}
	for i := next; i < c.end && !time.Now().After(stop); {
		t := strings.TrimSpace(f.mask[i])
		if t == "" || strings.IndexByte("});]", t[0]) >= 0 {
			i++
			continue
		}
		end := f.memberEnd(i, c.end-1)
		if in < 0 {
			in = indent(f.lines[i])
		}
		if m, ok := f.member(i, 0, end); ok {
			if indent(f.lines[i]) > in { // a line out of the row of members: either odd formatting or the inside of a member whose end was misread
				deep = append(deep, m)
			} else {
				out = append(out, m)
			}
		}
		i = end + 1
	}
	return append(out, deep...)
}

// memberEnd is the last line of the member that begins on line at, not past
// the line to. stmtEnd takes "*gen()" and "[key]()" for the rest of the member
// before them, and may run on after a misread bracket: a line in the row of
// members that can only begin one ends the member before it.
func (f *jsFile) memberEnd(at, to int) int {
	end, _, ok := stmtEnd(f.text, at, "js")
	if !ok {
		end, _ = indentEnd(f.lines, at)
	}
	end = max(at, min(end, to))
	in, closed := indent(f.lines[at]), false
	for k := at + 1; k <= end; k++ {
		t := strings.TrimSpace(f.mask[k])
		if t == "" {
			continue
		}
		row := indent(f.lines[k]) == in
		if row && (t[0] == '[' || genMemberRe.MatchString(t) || closed && (t[0] == '@' || t[0] == '#' || leadNameRe.MatchString(t))) {
			return k - 1
		}
		closed = row && t[0] == '}' && (t == "}" || t == "};")
	}
	return end
}

// member reads the name of the member on the lines from…end, from column col, past its decorators and modifiers.
func (f *jsFile) member(from, col, end int) (m jsMember, ok bool) {
	s := strings.Join(f.mask[from:min(end+1, from+maxJsHead)], "\n")[col:]
	skip := func(p int) int {
		for p < len(s) && strings.IndexByte(" \t\r\n", s[p]) >= 0 {
			p++
		}
		return p
	}
	p := skip(0)
	for p < len(s) && s[p] == '@' {
		for p++; p < len(s) && (wordByte(s[p]) || s[p] == '.'); p++ {
		}
		if p < len(s) && s[p] == '(' {
			p = closeAt(s, p) + 1
		}
		p = skip(p)
	}
	for {
		if p < len(s) && s[p] == '*' {
			p = skip(p + 1)
		}
		n := len(mbrNameRe.FindString(s[p:]))
		if n == 0 {
			return m, false
		}
		q := skip(p + n)
		if memberMods[s[p:p+n]] && q < len(s) && (s[q] == '*' || s[q] == '[' || mbrNameRe.MatchString(s[q:])) {
			p = q
			continue
		}
		if q < len(s) && strings.IndexByte("(<:=;?!}", s[q]) < 0 && !strings.Contains(s[p+n:q], "\n") {
			return m, false
		}
		m = jsMember{name: s[p : p+n], at: from + strings.Count(s[:p], "\n"), from: from, end: end}
		m.call = q < len(s) && (s[q] == '(' || s[q] == '<')
		m.body = strings.HasSuffix(strings.TrimSpace(f.mask[end]), "}") // "x(): { a: number };" is a signature
		if m.name == "constructor" && m.call && s[q] == '(' {
			args, depth := []byte(s[q+1:closeAt(s, q)]), 0
			for i, ch := range args {
				if strings.IndexByte(")]}", ch) >= 0 {
					depth--
				}
				if depth > 0 && ch != '\n' {
					args[i] = ' '
				}
				if strings.IndexByte("([{", ch) >= 0 {
					depth++
				}
			}
			m.args, m.argsAt = string(args), from+strings.Count(s[:q], "\n")
		}
		return m, true
	}
}

// closeAt is the place of the bracket that closes the one at s[at], or the end of s.
func closeAt(s string, at int) int {
	depth := 0
	for i := at; i < len(s); i++ {
		switch s[i] {
		case '(', '[', '{':
			depth++
		case ')', ']', '}':
			if depth--; depth == 0 {
				return i
			}
		}
	}
	return len(s)
}

// block cuts out lines at…end with the comment and the decorators above them.
func (f *jsFile) block(at, end int, name string) *defBlock {
	b := cutBlock(f.rel, f.lines, at, blockStart(f.lines, at, "js"), end)
	b.name = name
	return b
}

// declared finds a member by name: a field, a method (of overloads the one
// with the body), or a parameter of the constructor with a modifier.
func (f *jsFile) declared(ms []jsMember, name string) *defBlock {
	param := regexp.MustCompile(`(?:^|[,\s])(?:(?:public|private|protected|readonly|override)\s+)+(` + regexp.QuoteMeta(name) + `)\s*(?:[?:,=]|$)`)
	var sig *jsMember
	for i, m := range ms {
		if m.name == name {
			if !m.call || m.body {
				return f.block(m.at, m.end, name)
			}
			if sig == nil {
				sig = &ms[i]
			}
		}
		if k := param.FindStringSubmatchIndex(m.args); k != nil {
			at := m.argsAt + strings.Count(m.args[:k[2]], "\n")
			if at == m.from { // on the line of the constructor: all of it
				return f.block(at, m.end, name)
			}
			return f.block(at, at, name)
		}
	}
	if sig != nil {
		return f.block(sig.at, sig.end, name)
	}
	return nil
}

// assigned finds the first "this.name = " of a class: in its constructor, then
// in the rest of it. The classes inside it have a this of their own.
func (f *jsFile) assigned(c jsClass, ms []jsMember, name string) *defBlock {
	re := regexp.MustCompile(`(?:^|[^\p{L}\p{N}_$.])this\s*\.\s*` + regexp.QuoteMeta(name) + `\s*=(?:[^=>]|$)`)
	own := func(i int) bool {
		for _, o := range f.classes {
			if o.at > c.at && o.end <= c.end && o.at <= i && i <= o.end {
				return false
			}
		}
		return true
	}
	look := func(from, end int) *defBlock {
		for i := from; i <= end && i < len(f.mask); i++ {
			if strings.Contains(f.mask[i], name) && re.MatchString(f.mask[i]) && own(i) {
				return blockAt(f.rel, f.lines, i, "")
			}
		}
		return nil
	}
	for _, m := range ms {
		if m.name == "constructor" {
			if b := look(m.from, m.end); b != nil {
				return b
			}
		}
	}
	return look(c.open, c.end)
}

// around is the innermost class that holds line at, or nil.
func (f *jsFile) around(at int) *jsClass {
	var in *jsClass
	for i := range f.classes {
		if c := &f.classes[i]; c.at <= at && at <= c.end {
			in = c
		}
	}
	return in
}

// parent finds the class that c extends: in its file, or through an import. A
// parent that comes from a package is answered with the name of the package.
func (d *defLook) parent(f *jsFile, c *jsClass) (*jsFile, *jsClass, string) {
	if c.base == "" {
		return nil, nil, ""
	}
	if c.sub == "" {
		var p *jsClass
		for i := range f.classes { // the nearest above, or the first below
			if o := &f.classes[i]; o.name == c.base && o.at != c.at && (p == nil || o.at < c.at) {
				p = o
			}
		}
		if p != nil {
			return f, p, ""
		}
	}
	for _, im := range imports(strings.Join(f.lines, "\n")) {
		if im.local != c.base {
			continue
		}
		if im.whole && im.orig == "*" && c.sub == "" || !im.whole && c.sub != "" {
			return nil, nil, "" // a module is not a class, and a name inside an imported value is not followed
		}
		d.seen = map[string]bool{} // each step up is a question of its own
		b := d.through(f.rel, im, c.sub, 0)
		if b == nil {
			if !strings.HasPrefix(im.spec, ".") && !strings.HasPrefix(im.spec, "/") && d.module(f.rel, im.spec) == "" {
				return nil, nil, im.spec
			}
			return nil, nil, ""
		}
		g := d.jsFile(b.path)
		if g == nil {
			return nil, nil, ""
		}
		for i := range g.classes { // by name: the line may be that of an interface with the same name
			if o := &g.classes[i]; b.name != "" && o.name == b.name {
				return g, o, ""
			}
		}
		for i := range g.classes { // export default class {, const Base = class {
			if o := &g.classes[i]; o.at == b.line-1 {
				return g, o, ""
			}
		}
		return nil, nil, ""
	}
	return nil, nil, ""
}

// before is the code that stands before a place: on its line, or else on the nearest line above that has any.
func (f *jsFile) before(at, col int) string {
	t := strings.TrimSpace(f.mask[at][max(0, col-200):col])
	for n := 0; t == "" && at > 0 && n < maxJsHead; n++ {
		at--
		t = strings.TrimSpace(f.mask[at])
	}
	return t
}

// entry finds a name among the entries of an object.
func (f *jsFile) entry(es []jsEntry, name string) *jsEntry {
	re := regexp.MustCompile(`^(?:(?:async|get|set)\s+)*\*?\s*` + regexp.QuoteMeta(name) + `\s*(?:[(:,}<]|$)`)
	for i, e := range es {
		if re.MatchString(f.mask[e.at][e.col:]) {
			return &es[i]
		}
	}
	return nil
}

// jsFrame is a "{" or a "(" of a file with what is around it.
type jsFrame struct {
	at, col      int
	end, endCol  int // where it closes; end is -1 when it does not
	round        bool
	up, brace    *jsFrame // the one around it; the nearest "{", itself included
	args         *jsFrame // the last ( ) closed directly inside, while it is open
	params, body *jsFrame // of a "{": the ( ) before it; of a "(": the "{" after it
	typ          bool     // a "(" in the type of a result
	known        bool     // this is what function has found
	this         *jsThis
	read, scope  bool   // scope is known; a var inside does not get out: the body of a function
	names        string // the code between "(" and ")" when it declares names for this "{"
}

// What stands between the ")" of parameters and a bracket after it.
const (
	noType   = iota // not the type of a result
	openType        // a type that is not finished: the bracket belongs to it
	allType         // a whole type: a "{" after it opens the body
)

// resultType reads the text from the ")" that closes p to line i, column j.
func (f *jsFile) resultType(p *jsFrame, i, j int) int {
	if i-p.end > maxJsHead {
		return noType
	}
	var s string
	for n, from := p.end, p.endCol+1; n <= i; n, from = n+1, 0 { // most often there is no ":", and nothing to read
		l := f.mask[n]
		if n == i {
			l = l[:j]
		}
		if l = l[from:]; s == "" {
			if l = strings.TrimLeft(l, " \t\r"); l != "" && l[0] != ':' {
				return noType
			}
		}
		if len(s)+len(l) > maxType {
			return noType
		}
		if l != "" {
			s += l + "\n"
		}
	}
	if s == "" {
		return noType
	}
	return typeText(s[1:])
}

// typeText steps over a TypeScript type, its nested brackets whole.
func typeText(s string) int {
	var open []byte // the brackets that are open
	want, params, ifs, word := true, false, 0, ""
	for i := 0; i < len(s); i++ {
		c := s[i]
		if c == ' ' || c == '\t' || c == '\r' || c == '\n' {
			continue
		}
		if wordByte(c) {
			k := i
			for i+1 < len(s) && wordByte(s[i+1]) {
				i++
			}
			w := s[k : i+1]
			switch {
			case codeWords[w]:
				return noType
			case len(open) > 0:
			case !want && (w == "is" || w == "extends"):
				want = true
			case want:
				want = typeWords[w]
			case word != "0" || w != "0": // the two ends of a masked template
				return noType
			}
			if word = w; len(open) == 0 {
				params = false
			}
			continue
		}
		word = ""
		arrow := c == '=' && i+1 < len(s) && s[i+1] == '>'
		if c == '=' && !arrow {
			return noType
		}
		if arrow {
			i++
		}
		if n := len(open); n > 0 {
			switch top := open[n-1]; {
			case strings.IndexByte("([{<", c) >= 0:
				open = append(open, c)
			case strings.IndexByte(")]}", c) >= 0 && top != "([{"[strings.IndexByte(")]}", c)], c == ';' && top != '{':
				return noType
			case strings.IndexByte(")]}", c) >= 0, c == '>' && top == '<':
				open = open[:n-1]
			}
			continue
		}
		was := params
		params = false
		switch {
		case arrow && was, c == '.' && !want, c == '|', c == '&', c == '-' && want:
			want = true
		case c == '?' && !want:
			want, ifs = true, ifs+1
		case c == ':' && !want && ifs > 0:
			want, ifs = true, ifs-1
		case c == '<', c == '[': // before the parameters of a function type, or after a name
			open = append(open, c)
			want = want && c == '<'
		case (c == '(' || c == '{') && want:
			open = append(open, c)
			want, params = false, c == '('
		default:
			return noType
		}
	}
	if want || len(open) > 0 {
		return openType
	}
	return allType
}

// jsThis is what this means at a place: the ordinary function around it, and
// what that function belongs to, an object or a constructor.
type jsThis struct {
	fn    *jsFrame
	obj   *jsFrame // the object the function is an entry of
	key   string   // under this name
	comp  *jsFrame // the component, when obj is its methods, computed or watch
	part  string   // which of them
	owner string   // Name: function Name, Name = function, Name.prototype.f = function, Name.prototype = { }
}

// same tells whether two functions have one this. Owners of one name are one
// only when the name is declared in one place.
func (a *jsThis) same(b *jsThis, names *jsNames) bool {
	root := func(t *jsThis) *jsFrame {
		if t.comp != nil {
			return t.comp
		}
		return t.obj
	}
	return a.fn == b.fn || root(a) != nil && root(a) == root(b) ||
		a.owner != "" && a.owner == b.owner && names.place(a.owner, a.fn.up) == names.place(b.owner, b.fn.up)
}

// jsNames finds where the names of owners are declared.
type jsNames struct {
	f    *jsFile
	all  []*jsFrame // the brackets of the file in their order
	stop time.Time
	decl map[string]map[*jsFrame]bool // for a name: the "{" its declarations stand in, nil for the top of the file
	word map[string]*regexp.Regexp    // the whole name
}

// at finds the innermost bracket around a place.
func (n *jsNames) at(at, col int) *jsFrame {
	i := sort.Search(len(n.all), func(i int) bool { o := n.all[i]; return o.at > at || o.at == at && o.col >= col })
	if i == 0 {
		return nil
	}
	in := n.all[i-1]
	for o := in; o != nil; o = o.up { // what is around a closed bracket may be closed too
		if o.end >= 0 && (o.end < at || o.end == at && o.endCol < col) {
			in = o.up
		}
	}
	return in
}

// between is the code from one place to another; a long line is not copied.
func (f *jsFile) between(at, col, end, endCol int) string {
	if at == end {
		return f.mask[at][col:endCol]
	}
	return f.mask[at][col:] + "\n" + strings.Join(append(f.mask[at+1:end:end], f.mask[end][:endCol]), "\n")
}

// kind tells whether the block o is the body of a function, and which names
// its head declares: the blocks of if, for, try … are not functions.
func (f *jsFile) kind(o *jsFrame) {
	if o.read {
		return
	}
	o.read = true
	before := f.before(o.at, o.col)
	arrow := strings.HasSuffix(before, "=>")
	o.scope = arrow || spaceRe.MatchString(before)
	p := o.params
	if p == nil || o.at-p.end > maxJsHead {
		return
	}
	ret := strings.TrimSpace(f.between(p.end, p.endCol+1, o.at, o.col))
	if arrow && ret != "=>" && !strings.HasPrefix(ret, ":") || !arrow && ret != "" && f.resultType(p, o.at, o.col) != allType {
		return // the ( ) is not of this block
	}
	word := ""
	if m := controlRe.FindStringSubmatch(f.before(p.at, p.col)); m != nil && !arrow {
		word = m[1]
	}
	o.scope = o.scope || word == ""
	if p.end-p.at > maxJsHead {
		return
	}
	s := f.between(p.at, p.col, p.end, p.endCol)
	switch word {
	case "", "catch":
		o.names = s
	case "for", "await":
		o.names = loopNameRe.FindString(s)
	}
}

// scope is the body of the function around o, o included; nil for the top of the file.
func (n *jsNames) scope(o *jsFrame) *jsFrame {
	for k := 1; o != nil; k++ {
		if k&15 == 0 && time.Now().After(n.stop) {
			return &jsFrame{}
		}
		if n.f.kind(o); o.scope {
			return o
		}
		if o = o.up; o != nil {
			o = o.brace
		}
	}
	return nil
}

// place is the "{" whose code declares the name seen from in, nil for the top
// of the file; var and function belong to the function around them, not to a
// block. For a name with no declaration around, the function around in.
func (n *jsNames) place(owner string, in *jsFrame) *jsFrame {
	name, _, _ := strings.Cut(owner, ".")
	decl, ok := n.decl[name]
	if !ok {
		decl = map[*jsFrame]bool{}
		word := regexp.QuoteMeta(name)
		n.word[name] = regexp.MustCompile(`(?:^|[^\p{L}\p{N}_$.])` + word + `(?:[^\p{L}\p{N}_$]|$)`)
		re := regexp.MustCompile(`(?:^|[^\p{L}\p{N}_$.])(function(?:\s*\*\s*|\s+)|(?:class|var|let|const)\s+|,\s*)(` + word + `)(?:[^\p{L}\p{N}_$]|$)`)
		for i, l := range n.f.mask {
			if !strings.Contains(l, name) {
				continue
			}
			for _, k := range re.FindAllStringSubmatchIndex(l, -1) {
				if time.Now().After(n.stop) {
					return &jsFrame{}
				}
				before := strings.TrimSpace(l[max(0, k[0]-200):k[4]])
				if strings.HasSuffix(before, ",") && !setRe.MatchString(l[k[5]:]) { // var a = 1, Name = …
					continue
				}
				o := n.at(i, k[4])
				if o != nil && o.round { // a parameter, or a function that is a value
					continue
				}
				kw := strings.TrimRight(l[k[2]:k[3]], " \t*")
				if kw == "," {
					if all := varWordRe.FindAllStringSubmatch(before, -1); all != nil {
						kw = all[len(all)-1][1]
					}
				}
				if kw == "var" || kw == "function" {
					if fn := n.scope(o); fn != o && (kw == "var" || !exprRe.MatchString(n.f.before(i, k[2]))) {
						o = fn
					}
				}
				decl[o] = true
			}
		}
		n.decl[name] = decl
	}
	if in != nil {
		in = in.brace
	}
	for o, k := in, 1; o != nil; k++ {
		if k&15 == 0 && time.Now().After(n.stop) {
			return &jsFrame{} // equal to no other
		}
		if decl[o] {
			return o
		}
		n.f.kind(o)
		if strings.Contains(o.names, name) && n.word[name].MatchString(o.names) {
			return o
		}
		if o = o.up; o != nil {
			o = o.brace
		}
	}
	if decl[nil] {
		return nil
	}
	return n.scope(in)
}

func (f *jsFile) isObject(o *jsFrame) bool {
	return o != nil && !o.round && objOpenRe.MatchString(f.before(o.at, o.col))
}

// whose climbs from a place to the nearest ordinary function: arrows and
// blocks have the this of what is around them. nil: there is none.
func (f *jsFile) whose(in *jsFrame, stop time.Time) *jsThis {
	for n := 0; in != nil; in, n = in.up, n+1 {
		if n&15 == 15 && time.Now().After(stop) {
			return nil
		}
		b := in
		if b.round { // the parameters belong to the function as well
			b = b.body
		}
		if b != nil && b.params != nil {
			if !b.known {
				b.this, b.known = f.function(b), true
			}
			if b.this != nil {
				return b.this
			}
		}
	}
	return nil
}

// function tells what this is in the block b, when that is the body of an ordinary function.
func (f *jsFile) function(b *jsFrame) *jsThis {
	p := b.params
	if b.at-p.end > maxJsHead {
		return nil
	}
	ret := strings.Join(f.mask[p.end:b.at+1], "\n") // between the ")" and the "{": nothing, or the type of the result
	ret = strings.TrimSpace(ret[p.endCol+1 : len(ret)-len(f.mask[b.at])+b.col])
	if ret != "" && f.resultType(p, b.at, b.col) != allType {
		return nil
	}
	t := &jsThis{fn: b}
	head := f.before(p.at, p.col)
	m := fnWordRe.FindStringSubmatch(head)
	if m == nil {
		k := methodRe.FindStringSubmatch(head)
		if k != nil && blockWords[k[1]] {
			return nil
		}
		if k != nil && f.isObject(b.up) {
			t.obj, t.key = b.up, k[1]
		}
	} else {
		if b.end >= 0 && boundRe.MatchString(f.mask[b.end][b.endCol+1:]) {
			return nil
		}
		left := strings.TrimSpace(m[1])
		if left == "" {
			left = f.before(p.at, 0)
		}
		var k []string
		if left != "" && strings.IndexByte(":(c", left[len(left)-1]) >= 0 {
			k = keyRe.FindStringSubmatch(left)
		}
		o := b.up
		if k != nil && k[2] != "" && o != nil { // key: debounce(function
			o = o.up
		}
		if left == "" || strings.IndexByte("=:(c", left[len(left)-1]) < 0 { // no key, "=" or async before it
			if !exprRe.MatchString(left) {
				t.owner = m[2]
			}
		} else if ownFnRe.MatchString(left) { // this.f = function: called on the same object
			return nil
		} else if k != nil && f.isObject(o) {
			t.obj, t.key = o, k[1]
		} else if k := protoFnRe.FindStringSubmatch(left); k != nil {
			t.owner = k[1]
		} else if k := constFnRe.FindStringSubmatch(left); k != nil {
			t.owner = k[1]
		} else if !exprRe.MatchString(left) {
			t.owner = m[2]
		}
	}
	if t.obj != nil {
		pre := f.before(t.obj.at, t.obj.col)
		if k := protoObjRe.FindStringSubmatch(pre); k != nil {
			t.owner = k[1]
		} else if k := partOpenRe.FindStringSubmatch(pre); k != nil && f.isObject(t.obj.up) {
			t.comp, t.part = t.obj.up, k[1]
		}
	}
	return t
}

// option finds a name in what the options of a component give to its this:
// what data() returns, computed and methods. An object with neither data() nor
// a hook around the caret (sure) is not a component.
func (f *jsFile) option(es []jsEntry, name string, sure bool, stop time.Time) *defBlock {
	last := len(f.mask) - 1
	if o := f.entry(es, "data"); o != nil && dataFnRe.MatchString(strings.Join(f.mask[o.at:min(o.end+1, o.at+maxJsHead)], "\n")[o.col:]) {
		sure = true
		depth, from := 0, o.col
		for i := o.at; i <= o.end && !time.Now().After(stop); i, from = i+1, 0 {
			for j := from; j < len(f.mask[i]); j++ {
				switch f.mask[i][j] {
				case '{':
					if t := f.before(i, j); depth == 0 && arrowObjRe.MatchString(t) || depth == 1 && returnObjRe.MatchString(t) {
						if e := f.entry(f.entries(i, j, last, ',', stop), name); e != nil {
							return f.block(e.at, e.end, name)
						}
					}
					depth++
				case '}':
					depth--
				}
			}
		}
	}
	if !sure {
		return nil
	}
	for _, part := range []string{"computed", "methods"} {
		o := f.entry(es, part)
		if o == nil {
			continue
		}
		for i, from := o.at, o.col; i <= o.end; i, from = i+1, 0 {
			if j := strings.IndexByte(f.mask[i][from:], '{'); j >= 0 {
				if j += from; strings.HasSuffix(f.before(i, j), ":") {
					if e := f.entry(f.entries(i, j, last, ',', stop), name); e != nil {
						return f.block(e.at, e.end, name)
					}
				}
				break
			}
		}
	}
	return nil
}

// thisOutside finds what this.name means outside of all classes, in this file
// only and only in what the ordinary function around the caret belongs to: an
// entry of its object (then, for a component, what data returns, computed and
// methods; in a hook these are first), Name.prototype.name = … or an entry of Name.prototype = { }, then
// this.name = … in a function of the same owner, the nearest above first.
func (f *jsFile) thisOutside(at int, name string, stop time.Time) *defBlock {
	if at < 0 || at >= len(f.mask) {
		return nil
	}
	type place struct {
		at int
		in *jsFrame
	}
	q := regexp.QuoteMeta(name)
	use := regexp.MustCompile(`this\s*\??\.\s*` + q)
	proto := regexp.MustCompile(`(?:^|[^\p{L}\p{N}_$.])([\p{L}\p{N}_$.]+)\.prototype\.` + q + `\s*=(?:[^=>]|$)`)
	var asked, sets []place // this.name on the line of the caret; this.name = … in the file
	type named struct {
		owner   string
		at, col int
		obj     *jsFrame
	}
	var protos []named
	var in *jsFrame
	names := &jsNames{f: f, stop: stop, decl: map[string]map[*jsFrame]bool{}, word: map[string]*regexp.Regexp{}}
	var outer jsFrame // holds what is closed outside of all brackets
	for i, l := range f.mask {
		if i&255 == 255 && time.Now().After(stop) {
			return nil
		}
		var cols [][2]int // the places on this line, and whether each is an assignment
		if strings.Contains(l, name) {
			for _, k := range use.FindAllStringIndex(l, -1) {
				b, _ := utf8.DecodeLastRuneInString(l[:k[0]])
				a, _ := utf8.DecodeRuneInString(l[k[1]:])
				if k[0] > 0 && (b == '.' || nameRune(b)) || k[1] < len(l) && nameRune(a) {
					continue
				}
				set := 0
				if setRe.MatchString(l[k[1]:]) {
					set = 1
				}
				cols = append(cols, [2]int{k[0], set})
			}
			for _, m := range proto.FindAllStringSubmatchIndex(l, -1) {
				protos = append(protos, named{owner: l[m[2]:m[3]], at: i, col: m[2]})
			}
		}
		for j := 0; j < len(l); j++ {
			if len(cols) > 0 && cols[0][0] == j {
				if i == at {
					asked = append(asked, place{i, in})
				}
				if cols[0][1] == 1 && f.around(i) == nil {
					sets = append(sets, place{i, in})
				}
				cols = cols[1:]
			}
			c := l[j]
			if c != '{' && c != '(' && c != '}' && c != ')' {
				continue
			}
			around := in
			if around == nil {
				around = &outer
			}
			switch c {
			case '{', '(':
				n := &jsFrame{at: i, col: j, end: -1, round: c == '(', up: in, brace: around.brace}
				if c == '{' {
					n.brace = n
					if p := around.args; p != nil && f.resultType(p, i, j) != openType {
						n.params, around.args = p, nil
						p.body = n
					}
					if strings.Contains(l[max(0, j-200):j], ".prototype") || strings.TrimSpace(l[max(0, j-200):j]) == "" {
						if m := protoObjRe.FindStringSubmatch(f.before(i, j)); m != nil {
							protos = append(protos, named{m[1], i, j, n})
						}
					}
				}
				if c == '(' && around.args != nil {
					n.typ = f.resultType(around.args, i, j) == openType
				}
				names.all = append(names.all, n)
				in = n
			case ')':
				if in != nil && in.round {
					in.end, in.endCol = i, j
					if around = in.up; around == nil {
						around = &outer
					}
					if !in.typ {
						around.args = in
					}
					in = in.up
				}
			case '}': // a "(" left open inside is from the text of a tag
				if in != nil && in.brace != nil {
					in = in.brace
					in.end, in.endCol = i, j
					in = in.up
				}
			}
		}
	}
	if len(asked) == 0 {
		return nil
	}
	t := f.whose(asked[0].in, stop)
	for _, a := range asked[1:] {
		if time.Now().After(stop) {
			return nil
		}
		// the request has no column: names that mean different things are not told apart
		if o := f.whose(a.in, stop); (o == nil) != (t == nil) || t != nil && !t.same(o, names) {
			return nil
		}
	}
	if t == nil {
		return nil
	}
	last := len(f.mask) - 1
	find := func(o *jsFrame) *defBlock {
		if e := f.entry(f.entries(o.at, o.col, last, ',', stop), name); e != nil {
			return f.block(e.at, e.end, name)
		}
		return nil
	}
	if t.comp != nil {
		if t.part != "watch" { // a watcher has the name of what it watches
			if b := find(t.obj); b != nil {
				return b
			}
		}
		if b := f.option(f.entries(t.comp.at, t.comp.col, last, ',', stop), name, true, stop); b != nil {
			return b
		}
	} else if t.obj != nil {
		hook := hookRe.MatchString(t.key)
		if !hook { // not known to be a component: its own key is before what data() returns
			if b := find(t.obj); b != nil {
				return b
			}
		}
		if b := f.option(f.entries(t.obj.at, t.obj.col, last, ',', stop), name, hook, stop); b != nil {
			return b
		}
		if b := find(t.obj); hook && b != nil {
			return b
		}
	}
	if t.owner != "" {
		for _, p := range protos {
			if p.owner != t.owner || names.place(p.owner, names.at(p.at, p.col)) != names.place(t.owner, t.fn.up) {
				continue
			}
			if p.obj == nil {
				return blockAt(f.rel, f.lines, p.at, name)
			}
			if b := find(p.obj); b != nil {
				return b
			}
		}
	}
	mine := func(p place) bool {
		o := f.whose(p.in, stop)
		return o != nil && t.same(o, names)
	}
	below := sort.Search(len(sets), func(i int) bool { return sets[i].at >= at })
	for i := below - 1; i >= 0 && !time.Now().After(stop); i-- {
		if mine(sets[i]) {
			return blockAt(f.rel, f.lines, sets[i].at, "")
		}
	}
	for i := below; i < len(sets) && !time.Now().After(stop); i++ {
		if mine(sets[i]) {
			return blockAt(f.rel, f.lines, sets[i].at, "")
		}
	}
	return nil
}

// thisMember finds what this.name means on line at (from 0) of the asking
// file: a member declared in the class around it or in a parent, and only when
// none of them declares it, the first this.name = … in the same order. Not
// found: nil, and the package a parent comes from, if one does.
func (d *defLook) thisMember(at int, name string) (*defBlock, string) {
	f := d.jsFile(d.cur)
	if f == nil {
		return nil, ""
	}
	c := f.around(at)
	if c == nil {
		if name[0] == '#' {
			return nil, ""
		}
		return f.thisOutside(at, name, d.stop), ""
	}
	type step struct {
		f  *jsFile
		c  *jsClass
		ms []jsMember
	}
	var steps []step
	pkg := ""
	for n := 0; c != nil && n < maxParents; n++ {
		ms := f.members(*c, d.stop)
		if b := f.declared(ms, name); b != nil {
			return b, ""
		}
		steps = append(steps, step{f, c, ms})
		f, c, pkg = d.parent(f, c)
	}
	if name[0] != '#' { // a private name is always declared
		for _, s := range steps {
			if b := s.f.assigned(*s.c, s.ms, name); b != nil {
				return b, ""
			}
		}
	}
	return nil, pkg
}

// privateThis tells whether every whole name on a line stands in this.#name:
// the page sends no "this" for it, and does not say which of the names it is.
func privateThis(line, name string) bool {
	found := false
	for at := 0; ; at += len(name) {
		k := strings.Index(line[at:], name)
		if k < 0 {
			return found
		}
		at += k
		b, _ := utf8.DecodeLastRuneInString(line[:at])
		a, _ := utf8.DecodeRuneInString(line[at+len(name):])
		if at > 0 && nameRune(b) || at+len(name) < len(line) && nameRune(a) {
			continue
		}
		if !strings.HasSuffix(line[:at], "this.#") && !strings.HasSuffix(line[:at], "this?.#") {
			return false
		}
		found = true
	}
}

// def answers a click on a name: decl only when that line declares it (the page
// then lists where the name is used), pkg (the module) with no blocks when an
// import brings it from a package, otherwise the blocks that declare it: for a
// parameter its function, for a local variable its statement, and none at all when no declaration is found.
func (s *server) def(r *request, root string) map[string]any {
	name := r.Text
	if !defNameRe.MatchString(name) {
		return fail("bad name")
	}
	if len(r.Src) > maxFile {
		return fail("too big")
	}
	p, err := resolveIn(root, r.Path)
	if err != nil {
		return fail(err.Error())
	}
	cur := path.Clean(filepath.ToSlash(r.Path))
	d := &defLook{root: root, cur: "", seen: map[string]bool{}, text: map[string]*string{}, cfg: map[string]*tsconfig{}, stop: time.Now().Add(defTime)}
	src := strings.ReplaceAll(r.Src, "\r\n", "\n")
	if !r.Buf && src == "" { // the page sends the text (with buf) only when it differs from the file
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
	usages := map[string]any{"ok": true, "decl": true}
	none := func(pkg string) map[string]any {
		out := map[string]any{"ok": true, "defs": []map[string]any{}}
		if pkg != "" {
			out["pkg"] = pkg
		}
		return out
	}
	// one answers with a block, and with the other top-level declarations of
	// the same name in its file: in TypeScript a type and a value may share it
	one := func(b *defBlock) map[string]any {
		out := []map[string]any{b.json()}
		if t, ok := d.read(b.path); ok && b.name != "" && langKind(b.path) == "js" {
			ls := strings.Split(t, "\n")
			if b.line <= len(ls) && indent(ls[b.line-1]) == 0 {
				for _, o := range declAll(b.path, ls, b.name) {
					if o.line != b.line && indent(ls[o.line-1]) == 0 && (o.line < b.from || o.line >= b.from+b.all) {
						out = append(out, o.json())
					}
				}
			}
		}
		return map[string]any{"ok": true, "defs": out}
	}
	if member := name; kind == "js" { // this.name: a member of the class around the caret or of its parents, and never a list of the folder
		if r.Qual == "" && privateThis(here, name) {
			member = "#" + name
		}
		if r.Qual == "this" || member != name {
			b, from := d.thisMember(r.Line-1, member)
			switch {
			case b == nil:
				return none(from)
			case b.name == "" && b.path == cur && b.line == r.Line: // the caret is on the this.name = … that stands for the declaration
				return usages
			}
			return map[string]any{"ok": true, "defs": []map[string]any{b.json()}} // a member has no other declaration at the top of the file
		}
	}
	pkg := "" // the package an import names, answered only when the folder has no declaration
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
		if r.Qual == "this" { // other languages: in this file or nowhere
			if b := declIn(cur, src, name, r.Line); b != nil {
				return one(b)
			}
			return none("")
		}
	} else {
		var via *binding
		for i, im := range ims {
			if im.local == name || (im.orig == name && r.Line >= im.l0 && r.Line <= im.l1) {
				via = &ims[i]
				break
			}
		}
		if via == nil && here != "" && (declarer(name, kind, d.stop)(here) || (kind == "go" && goGroup(lines, r.Line-1, name) >= 0)) {
			return usages
		}
		b := declIn(cur, src, name, r.Line)
		if via == nil { // a local variable or a parameter, unless a declaration nearer to the caret hides it
			at := r.Line - 1
			p, from, to := paramAt(lines, at, name, kind)
			first := func(l int) bool { // l is nearer to the caret than b
				return l >= 0 && (b == nil || b.line-1 <= l || b.line > r.Line || !inScope(lines, b.line-1, at))
			}
			if l := localAt(lines, at, p, name, kind); l > p && first(l) {
				if l == at {
					return usages
				}
				field, other := d.alien(lines, at, name, kind)
				if field != nil {
					return one(field)
				}
				if !other {
					return one(blockAt(cur, lines, l, name))
				}
				p = -1 // the local variable hides the parameter, and it is neither
			}
			if first(p) {
				if p == at || at >= from && at < to && d.ownLine(lines, at, name, kind) { // the second: a key in the type of the parameter
					return usages
				}
				f := blockAt(cur, lines, from, "") // the whole function, the line of the name marked
				if p-from >= len(f.lines) {
					f = cutBlock(cur, lines, p, from, to)
				}
				f.line = p + 1
				return map[string]any{"ok": true, "defs": []map[string]any{f.json()}}
			}
		}
		if via != nil {
			if b != nil && b.line > via.l1 && b.line <= r.Line && indent(lines[b.line-1]) > 0 && inScope(lines, b.line-1, r.Line-1) { // a local name that hides the import
				return one(b)
			}
			if b := d.through(cur, *via, "", 0); b != nil {
				return one(b)
			}
			if d.deep { // the chain of re-exports was too long: no guess
				return none("")
			}
			if sp := via.spec; !strings.HasPrefix(sp, ".") && !strings.HasPrefix(sp, "/") && d.module(cur, sp) == "" {
				pkg = sp // a package, unless the folder has it: a monorepo, an alias of a bundler
			}
		} else if b != nil {
			return one(b)
		}
		if kind == "py" {
			if mod, orig, ok := pyImport(src, name); ok {
				f := d.pyModule(mod)
				if f == "" && !strings.HasPrefix(mod, ".") {
					pkg = mod
				}
				if t, ok := d.read(f); f != "" && ok {
					if b := declIn(f, t, orig, 0); b != nil {
						return one(b)
					}
				}
			}
		}
	}
	// not led anywhere by an import: every declaration of the name in the folder, this file first
	blocks, more := d.folder(name, kind)
	rank := func(b *defBlock) int {
		switch {
		case b.path == cur:
			return 0
		case langKind(b.path) == kind:
			return 2
		}
		return 4
	}
	rank0 := rank
	rank = func(b *defBlock) int { // in each group a top-level declaration goes before a nested one
		if b.path == cur || b.top {
			return rank0(b)
		}
		return rank0(b) + 1
	}
	sort.SliceStable(blocks, func(i, j int) bool { return rank(blocks[i]) < rank(blocks[j]) })
	if len(blocks) > maxDefs {
		blocks, more = blocks[:maxDefs], true
	}
	if pkg != "" { // a package that the folder may hold itself: only a file under a path with its last part counts
		seg := pkg[strings.LastIndexAny(pkg, "/.")+1:]
		kept := blocks[:0]
		for _, b := range blocks {
			if p := "/" + strings.TrimSuffix(b.path, path.Ext(b.path)); seg != "" && (strings.Contains(p+"/", "/"+seg+"/")) {
				kept = append(kept, b)
			}
		}
		blocks = kept
	}
	if len(blocks) == 0 {
		if pkg != "" {
			return none(pkg)
		}
		if r.Qual == "" && d.ownLine(lines, r.Line-1, name, kind) {
			return usages
		}
		return none("")
	}
	defs := make([]map[string]any, len(blocks))
	for i, b := range blocks {
		defs[i] = b.json()
	}
	return map[string]any{"ok": true, "defs": defs, "more": more}
}
