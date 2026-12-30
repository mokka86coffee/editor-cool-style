package main

import (
	"encoding/json"
	"os"
	"path/filepath"
	"regexp"
	"sort"
	"strconv"
	"strings"
	"time"
	"unicode"
	"unicode/utf8"
)

// Fixing on save (F16, op fix): for a JavaScript or TypeScript file the text
// goes through four steps, in this order: unused imports out (the project's
// TypeScript service, organizeImports in RemoveUnused mode), missing imports in
// (getCodeFixes, then a search in the files, fix_search.go; only a name with
// one place to come from), the fixes of the
// project's ESLint rules (the ESLint host with fix: true), then the formatter
// (fmtText, as the op fmt does it). A step that is not ready, fails or takes
// too long is skipped and the others go on; a step never sees a text the
// steps before it did not hand over whole. A Go file has two steps: its imports,
// unused and missing together, by gopls (goImports), then gofmt. Any other file
// is formatted only.
var (
	fixImportsWait = 2 * time.Second // unused and missing imports together
	fixMissingWait = 1200 * time.Millisecond
	fixLintWait    = 4 * time.Second
	fixSearchWait  = 200 * time.Millisecond // the search in the files on a save, within fixImportsWait
	askSearchWait  = time.Second            // … for the list of places: nobody waits for it (tsImports)
	importPickWait = 4 * time.Second        // the user has clicked and waits for this one import
)

// fixExt: the extensions that get the imports and ESLint steps.
var fixExt = map[string]bool{".ts": true, ".tsx": true, ".js": true, ".jsx": true, ".mts": true, ".cts": true, ".mjs": true, ".cjs": true}

// fix answers {ok, text} or {ok, same} with steps: [{step, state, ms}], state
// being "changed", "same" or why the step was skipped, and with ask when some
// missing names have several places to come from. When the formatter
// fails (a syntax error) the answer is its error, as fmt gives it: the page
// then saves the buffer as typed. A panic gives an error too: the user's
// text is never lost to a fix.
func (s *server) fix(c *conn, r *request, root string) (res map[string]any) {
	defer func() {
		if e := recover(); e != nil {
			res = fail("fix failed")
		}
	}()
	p, _, err := savePath(root, r.Path)
	if err != nil {
		return fail(err.Error())
	}
	steps := []map[string]any{}
	t0 := time.Now()
	step := func(name, state string) { // ms: how long the step took, so a slow save can tell which one it was (D134)
		steps = append(steps, map[string]any{"step": name, "state": state, "ms": time.Since(t0).Milliseconds()})
		t0 = time.Now()
	}
	text := r.Text
	var asks []fixAsk
	if s.label == "" && len(text) <= maxFile && isGo(p) {
		t, state := goImports(root, p, text) // gopls.go; no ESLint, and nobody is asked
		step("imports", state)
		text = t
	} else if s.label == "" && len(text) <= maxFile && fixExt[strings.ToLower(filepath.Ext(p))] {
		text, asks = fixImports(root, p, text, step)
		t, state := fixLint(root, p, text)
		step("eslint", state)
		text = t
	}
	f := s.fmtText(c, &request{Op: "fmt", Path: r.Path, Text: text}, root)
	switch {
	case f["ok"] != true:
		f["steps"] = steps
		return f
	case f["same"] == true:
		step("format", "same")
	default:
		if t, ok := f["text"].(string); ok {
			text = t
			step("format", "changed")
		} else {
			step("format", "error")
		}
	}
	res = map[string]any{"ok": true, "steps": steps}
	if text == r.Text {
		res["same"] = true
	} else {
		res["text"] = text
	}
	if asks = askPlaces(text, asks); len(asks) > 0 {
		res["ask"] = asks
	}
	return res
}

// fixImports takes the unused imports out of text and adds the missing ones
// through the project's TypeScript service, telling step the state of both. The
// unused go first: a request given up on still runs in the service, and the
// ones after it wait, so a slow search for missing names must come last. A
// text with syntax errors is left alone (an import may look unused only
// because the code using it does not parse), and so is a TypeScript older than
// 4.9, which has no RemoveUnused mode and would sort.
func fixImports(root, p, text string, step func(name, state string)) (string, []fixAsk) {
	skip := func(state string) (string, []fixAsk) {
		step("imports", state)
		step("missing", state)
		return text, nil
	}
	sv := tsFor(root, p)
	if sv == nil {
		return skip("none")
	}
	if !tsHasRemoveUnused(sv.tsjs) {
		return skip("old")
	}
	end := time.Now().Add(fixImportsWait)
	all := end
	sv.newSave(p)
	resp, state := sv.query(p, text, true, "syntacticDiagnosticsSync", map[string]any{"file": p}, end)
	if resp == nil {
		return skip(state)
	}
	var diags []json.RawMessage
	if json.Unmarshal(resp.Body, &diags) != nil || len(diags) > 0 {
		return skip("syntax")
	}
	text, state = fixUnused(sv, p, text, end)
	step("imports", state)
	if e := time.Now().Add(fixMissingWait); e.Before(end) {
		end = e
	}
	text, state, asks := fixMissing(sv, p, text, nil, end, all, true)
	step("missing", state)
	return text, asks
}

// fixUnused takes the unused imports out of text.
func fixUnused(sv *tsService, p, text string, end time.Time) (string, string) {
	resp, state := sv.query(p, text, true, "organizeImports", map[string]any{"scope": map[string]any{"type": "file", "args": map[string]any{"file": p}},
		"mode": "RemoveUnused"}, end)
	if resp == nil {
		return text, state
	}
	var body []tsFileChange
	if json.Unmarshal(resp.Body, &body) != nil {
		return text, "error"
	}
	out, ok := tsApply(text, tsEditsOf(p, body))
	switch {
	case !ok:
		return text, "error"
	case out == text:
		return text, "same"
	}
	return out, "changed"
}

// fixAsk is a missing name with the places to import it from: several, or one
// that was not added (diag, or the service had no time). The page
// lets the user pick one and sends its source to importApply. Line and Col are
// those of its first use, 1-based, in UTF-16 units.
type fixAsk struct {
	Name    string      `json:"name"`
	Line    int         `json:"line"`
	Col     int         `json:"col"`
	Sources []askSource `json:"sources"`
	after   int         // how many times the name occurs after this use: no step changes that, and the lines move
}

type askSource struct {
	Source string `json:"source"` // as the import line spells it
	Label  string `json:"label"`  // short: cmpFrom of the page
}

// missingCodes: TypeScript's errors for a name that is not there: "Cannot find
// name" (2304; 2552 with a name alike), "Cannot find namespace" (2503), no
// value for a shorthand property (18004). The ones advising to install types
// (describe, process, $) are left out: such names are often real globals.
var missingCodes = map[int]bool{2304: true, 2552: true, 2503: true, 18004: true}

type missingName struct {
	name string
	code int
	tail int // from its start to the end of the text: imports are added above it, so this stays
}

// missingNames gives the names text uses and does not have, each once, from
// resp, the service's semantic check of text; nil: it is asked for. Past end
// nothing is asked: the service would do the work for no one.
func missingNames(sv *tsService, p, text string, resp *tsResp, end time.Time) ([]missingName, string) {
	if resp == nil {
		if !time.Now().Before(end) {
			return nil, "busy"
		}
		var state string
		if resp, state = sv.query(p, text, true, "semanticDiagnosticsSync", map[string]any{"file": p}, end); resp == nil {
			return nil, state
		}
	}
	var diags []struct {
		Start tsLoc `json:"start"`
		End   tsLoc `json:"end"`
		Code  int   `json:"code"`
	}
	if json.Unmarshal(resp.Body, &diags) != nil {
		return nil, "error"
	}
	var names []missingName
	seen := map[string]bool{}
	starts := lineStarts(text)
	for _, d := range diags {
		a, b := tsAt(text, starts, d.Start.Line, d.Start.Offset), tsAt(text, starts, d.End.Line, d.End.Offset)
		if !missingCodes[d.Code] || a < 0 || b <= a || seen[text[a:b]] {
			continue
		}
		seen[text[a:b]] = true
		names = append(names, missingName{text[a:b], d.Code, len(text) - a})
	}
	return names, "same"
}

type importFix struct {
	source string // the module, as the import line spells it
	edits  []tsEdit
}

var importFrom = regexp.MustCompile(`"([^"]+)"$`) // Add import from "./b", Update import from "./b"

// importFixes gives the ways to import m, without the fixes that name no
// module (x → ns.x); nil and the state without an answer.
func importFixes(sv *tsService, p, text string, m missingName, end time.Time) ([]importFix, string) {
	off := len(text) - m.tail
	if off < 0 || !strings.HasPrefix(text[off:], m.name) {
		return nil, "same"
	}
	if !time.Now().Before(end) {
		return nil, "busy"
	}
	l, o := tsEnd(text[:off])
	l2, o2 := tsEnd(text[:off+len(m.name)])
	resp, state := sv.query(p, text, true, "getCodeFixes", map[string]any{"file": p, "startLine": l, "startOffset": o, "endLine": l2, "endOffset": o2,
		"errorCodes": []int{m.code}}, end)
	if resp == nil {
		return nil, state
	}
	var body []struct {
		FixName     string         `json:"fixName"`
		Description string         `json:"description"`
		Changes     []tsFileChange `json:"changes"`
	}
	if json.Unmarshal(resp.Body, &body) != nil {
		return nil, "error"
	}
	var fixes []importFix
	for _, f := range body {
		q := importFrom.FindStringSubmatch(f.Description)
		if f.FixName != "import" || q == nil {
			continue
		}
		x := importFix{q[1], tsEditsOf(p, f.Changes)}
		if !strings.Contains(text, "\r\n") { // on Windows the service writes its own line ends
			for i := range x.edits {
				x.edits[i].Text = strings.ReplaceAll(x.edits[i].Text, "\r\n", "\n")
			}
		}
		again := false // one module may have the name twice, as itself and as its default: one place, and the import is by name
		for i := range fixes {
			if fixes[i].source == x.source {
				if again = true; byDefault(fixes[i], m.name) && !byDefault(x, m.name) {
					fixes[i] = x
				}
			}
		}
		if !again {
			fixes = append(fixes, x)
		}
	}
	return fixes, "same"
}

// byDefault: x takes name as the default of the module (import name from,
// or "name, " put before the names of an import there is).
func byDefault(x importFix, name string) bool {
	for _, e := range x.edits {
		if t := strings.TrimPrefix(strings.TrimSpace(e.Text), "import "); t == name+"," || strings.HasPrefix(t, name+" from ") || strings.HasPrefix(t, name+", {") {
			return true
		}
	}
	return false
}

// fixMissing adds the import of each missing name that has exactly one place
// to come from; the names with several are given back. The names go one by
// one, each on the text with the imports before it, so that two names of one
// module share its import. What was added by end stays. The names the service
// has no place for, or no time, are looked for in the files (exportSearch) till
// all; what is found there is added only when the service has said it has none
// and it is the one place, a plain declaration of a value. Without add nothing
// is added, every place is given back. sem is as in missingNames.
func fixMissing(sv *tsService, p, text string, sem *tsResp, end, all time.Time, add bool) (string, string, []fixAsk) {
	stop := sv.saveStop(p)
	names, state := missingNames(sv, p, text, sem, end)
	was, late := text, false
	var asks []fixAsk
	take := func(m missingName, fixes []importFix, sure bool) {
		if len(fixes) == 1 && add && sure {
			if out, ok := tsApply(text, fixes[0].edits); ok {
				text = out
			}
			return
		}
		ask, off := fixAsk{Name: m.name}, len(text)-m.tail
		for _, f := range fixes {
			ask.Sources = append(ask.Sources, askSource{f.source, sourceLabel(f.source)})
		}
		for _, i := range wordPlaces(text, m.name) {
			if i > off {
				ask.after++
			}
		}
		asks = append(asks, ask)
	}
	var lost []missingName
	var words []string
	said := map[string]bool{} // the service has answered about the name
	for _, m := range names {
		var fixes []importFix
		if !late {
			var st string
			if fixes, st = importFixes(sv, p, text, m, end); st == "ready" { // it refused
				st = "error"
			}
			if said[m.name] = st == "same"; st != "same" {
				state, late = st, st != "error"
			}
		}
		if len(fixes) > 0 {
			take(m, fixes, true)
		} else {
			lost, words = append(lost, m), append(words, m.name)
		}
	}
	if len(lost) > 0 {
		wait := askSearchWait
		if add {
			wait = fixSearchWait
		}
		if e := time.Now().Add(wait); e.Before(all) {
			all = e
		}
		found, whole := exportSearch(sv.root, p, words, all, stop)
		if !whole {
			state = "busy"
		}
		for _, m := range lost {
			var fixes []importFix
			plain := true
			for _, x := range found[m.name] {
				if f, ok := importOf(p, text, m.name, x); ok {
					fixes, plain = append(fixes, f), plain && x.plain
				} else {
					plain = false
				}
			}
			if len(fixes) > 0 {
				take(m, fixes, said[m.name] && whole && plain)
			}
		}
	}
	if text != was {
		state = "changed"
	}
	return text, state, asks
}

// newSave tells the searches for file that go on that it is being saved again.
func (sv *tsService) newSave(file string) {
	sv.mu.Lock()
	defer sv.mu.Unlock()
	if sv.saves == nil {
		sv.saves = map[string]int{}
	}
	sv.saves[file]++
}

// saveStop gives whether file has been saved again since now.
func (sv *tsService) saveStop(file string) func() bool {
	n := func() int {
		sv.mu.Lock()
		defer sv.mu.Unlock()
		return sv.saves[file]
	}
	was := n()
	return func() bool { return n() != was }
}

// askPlaces gives asks with their places in text, the one the page gets.
func askPlaces(text string, asks []fixAsk) []fixAsk {
	var out []fixAsk
	for _, a := range asks {
		at := wordPlaces(text, a.Name)
		if i := len(at) - 1 - a.after; i >= 0 {
			a.Line, a.Col = tsEnd(text[:at[i]])
			out = append(out, a)
		}
	}
	return out
}

// wordPlaces gives where name stands in text as a whole word.
func wordPlaces(text, name string) []int {
	in := func(r rune) bool { return r == '_' || r == '$' || unicode.IsLetter(r) || unicode.IsDigit(r) }
	var at []int
	for i := 0; ; {
		k := strings.Index(text[i:], name)
		if k < 0 {
			return at
		}
		a := i + k
		i = a + len(name)
		before, _ := utf8.DecodeLastRuneInString(text[:a])
		after, _ := utf8.DecodeRuneInString(text[i:])
		if !in(before) && !in(after) {
			at = append(at, a)
		}
	}
}

var sourceExt = regexp.MustCompile(`(\.d)?\.[mc]?[jt]sx?$`)

// sourceLabel: the module's last part, or the package (cmpFrom in complete.js).
func sourceLabel(source string) string {
	s := strings.TrimSuffix(sourceExt.ReplaceAllString(source, ""), "/index")
	if strings.HasPrefix(s, ".") || strings.HasPrefix(s, "/") {
		s = s[strings.LastIndex(s, "/")+1:]
	}
	return s
}

// importApply: {path, text, name, source} → {state, edits}: the import of the
// missing name from source, one of those fix gave in ask. completeApply cannot
// do it: the service has no completion details for a name already typed whole.
// No edits: the name is there by now, or cannot come from source.
func (s *server) importApply(r *request, root string) map[string]any {
	p, err := resolveIn(root, r.Path)
	if err != nil {
		return fail(err.Error())
	}
	res := map[string]any{"ok": true, "state": "none", "edits": []tsEdit{}}
	sv := tsFor(root, p)
	if sv == nil || r.Name == "" || r.Source == "" {
		return res
	}
	end := time.Now().Add(importPickWait)
	names, state := missingNames(sv, p, r.Text, nil, end)
	for _, m := range names {
		if m.name != r.Name {
			continue
		}
		var fixes []importFix
		fixes, state = importFixes(sv, p, r.Text, m, end)
		for _, f := range fixes {
			if f.source == r.Source {
				res["state"], res["edits"] = "ready", f.edits
				return res
			}
		}
		found, _ := exportSearch(sv.root, p, []string{m.name}, time.Now().Add(askSearchWait), func() bool { return false })
		for _, x := range found[m.name] {
			if f, ok := importOf(p, r.Text, m.name, x); ok && f.source == r.Source {
				res["state"], res["edits"] = "ready", f.edits
				return res
			}
		}
	}
	if state == "same" {
		state = "ready"
	}
	res["state"] = state
	return res
}

// tsHasRemoveUnused: whether the typescript of tsjs (…/typescript/lib/tsserver.js)
// is 4.9 or newer.
func tsHasRemoveUnused(tsjs string) bool {
	b, err := os.ReadFile(filepath.Join(filepath.Dir(filepath.Dir(tsjs)), "package.json"))
	if err != nil {
		return false
	}
	var pkg struct {
		Version string `json:"version"`
	}
	if json.Unmarshal(b, &pkg) != nil {
		return false
	}
	v := strings.SplitN(pkg.Version, ".", 3)
	if len(v) < 2 {
		return false
	}
	major, e1 := strconv.Atoi(v[0])
	minor, e2 := strconv.Atoi(v[1])
	return e1 == nil && e2 == nil && (major > 4 || major == 4 && minor >= 9)
}

// lineStarts gives where each line of text begins.
func lineStarts(text string) []int {
	starts := []int{0}
	for i := 0; i < len(text); i++ {
		if text[i] == '\n' {
			starts = append(starts, i+1)
		}
	}
	return starts
}

// tsAt gives the byte of text at the service's line and offset; -1: not there.
func tsAt(text string, starts []int, line, off int) int {
	if line < 1 || line > len(starts) || off < 1 {
		return -1
	}
	i, u := starts[line-1], 1
	for u < off {
		if i >= len(text) || text[i] == '\n' {
			return -1
		}
		r, n := utf8.DecodeRuneInString(text[i:])
		i += n
		if r >= 0x10000 {
			u += 2
		} else {
			u++
		}
	}
	if u != off {
		return -1
	}
	return i
}

// tsApply applies the service's edits (1-based lines, offsets in UTF-16
// units) to text; false when one of them does not fit it or they overlap.
func tsApply(text string, edits []tsEdit) (string, bool) {
	starts := lineStarts(text)
	type span struct {
		a, b int
		s    string
	}
	spans := make([]span, 0, len(edits))
	for _, e := range edits {
		a, b := tsAt(text, starts, e.Line, e.Col), tsAt(text, starts, e.EndLine, e.EndCol)
		if a < 0 || b < a {
			return text, false
		}
		spans = append(spans, span{a, b, e.Text})
	}
	sort.SliceStable(spans, func(i, j int) bool { return spans[i].a > spans[j].a })
	limit := len(text)
	for _, sp := range spans {
		if sp.b > limit {
			return text, false
		}
		text = text[:sp.a] + sp.s + text[sp.b:]
		limit = sp.a
	}
	return text, true
}

// fixLint gives text with the fixes of the project's ESLint rules.
func fixLint(root, p, text string) (string, string) {
	if packageAbove(root, p, lintIn) == "" {
		return text, "none"
	}
	h := lintFor(root)
	state, seq, ch := h.ask(map[string]any{"file": p, "text": text, "fix": true})
	if ch == nil {
		return text, state
	}
	t := time.NewTimer(fixLintWait)
	defer t.Stop()
	select {
	case r := <-ch:
		switch {
		case r == nil:
			return text, "starting"
		case !r.Ok:
			return text, "error"
		case r.Output == nil || *r.Output == text:
			return text, "same"
		}
		return *r.Output, "changed"
	case <-t.C:
		h.mu.Lock()
		delete(h.pending, seq)
		h.mu.Unlock()
		return text, "busy"
	}
}
