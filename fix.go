package main

import (
	"encoding/json"
	"os"
	"path/filepath"
	"runtime"
	"sort"
	"strconv"
	"strings"
	"time"
	"unicode/utf8"
)

// Fixing on save (F16, op fix): for a JavaScript or TypeScript file the text
// goes through three steps, in this order: unused imports out (the project's
// TypeScript service, organizeImports in RemoveUnused mode), the fixes of the
// project's ESLint rules (the ESLint host with fix: true), then the formatter
// (fmtText, as the op fmt does it). A step that is not ready, fails or takes
// too long is skipped and the others go on; a step never sees a text the
// steps before it did not hand over whole. Any other file is formatted only.
var (
	fixImportsWait = 2 * time.Second
	fixLintWait    = 4 * time.Second
)

// fixExt: the extensions that get the imports and ESLint steps.
var fixExt = map[string]bool{".ts": true, ".tsx": true, ".js": true, ".jsx": true, ".mts": true, ".cts": true, ".mjs": true, ".cjs": true}

// fix answers {ok, text} or {ok, same} with steps: [{step, state, ms}], state
// being "changed", "same" or why the step was skipped. When the formatter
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
	if s.label == "" && len(text) <= maxFile && fixExt[strings.ToLower(filepath.Ext(p))] {
		t, state := fixImports(root, p, text)
		step("imports", state)
		text = t
		t, state = fixLint(root, p, text)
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
	if text == r.Text {
		return map[string]any{"ok": true, "same": true, "steps": steps}
	}
	return map[string]any{"ok": true, "text": text, "steps": steps}
}

// fixImports takes the unused imports out of text through the project's
// TypeScript service. A text with syntax errors is left alone (an import may
// look unused only because the code using it does not parse), and so is a
// TypeScript older than 4.9, which has no RemoveUnused mode and would sort.
func fixImports(root, p, text string) (string, string) {
	sv := tsFor(root, p)
	if sv == nil {
		return text, "none"
	}
	if !tsHasRemoveUnused(sv.tsjs) {
		return text, "old"
	}
	end := time.Now().Add(fixImportsWait)
	state, seq, ch := sv.ask(p, text, true, "syntacticDiagnosticsSync", map[string]any{"file": p})
	if ch == nil {
		return text, state
	}
	resp, state := sv.waitFor(seq, ch, time.Until(end))
	if resp == nil {
		return text, state
	}
	var diags []json.RawMessage
	if json.Unmarshal(resp.Body, &diags) != nil || len(diags) > 0 {
		return text, "syntax"
	}
	state, seq, ch = sv.ask(p, text, true, "organizeImports", map[string]any{"scope": map[string]any{"type": "file", "args": map[string]any{"file": p}},
		"mode": "RemoveUnused"})
	if ch == nil {
		return text, state
	}
	resp, state = sv.waitFor(seq, ch, time.Until(end))
	if resp == nil {
		return text, state
	}
	var body []struct {
		FileName    string `json:"fileName"`
		TextChanges []struct {
			Start   tsLoc  `json:"start"`
			End     tsLoc  `json:"end"`
			NewText string `json:"newText"`
		} `json:"textChanges"`
	}
	if json.Unmarshal(resp.Body, &body) != nil {
		return text, "error"
	}
	edits := []tsEdit{}
	for _, ch := range body {
		if f := filepath.Clean(ch.FileName); f != p && (runtime.GOOS != "windows" || !strings.EqualFold(f, p)) {
			continue
		}
		for _, t := range ch.TextChanges {
			edits = append(edits, tsEdit{t.Start.Line, t.Start.Offset, t.End.Line, t.End.Offset, t.NewText})
		}
	}
	out, ok := tsApply(text, edits)
	switch {
	case !ok:
		return text, "error"
	case out == text:
		return text, "same"
	}
	return out, "changed"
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

// tsApply applies the service's edits (1-based lines, offsets in UTF-16
// units) to text; false when one of them does not fit it or they overlap.
func tsApply(text string, edits []tsEdit) (string, bool) {
	starts := []int{0}
	for i := 0; i < len(text); i++ {
		if text[i] == '\n' {
			starts = append(starts, i+1)
		}
	}
	at := func(line, off int) int {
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
	type span struct {
		a, b int
		s    string
	}
	spans := make([]span, 0, len(edits))
	for _, e := range edits {
		a, b := at(e.Line, e.Col), at(e.EndLine, e.EndCol)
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
