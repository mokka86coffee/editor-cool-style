'use strict';
// ---- the blocks of a file (functions, methods, classes; in JS/TS also calls that take a function over several lines) ----
// railParse(text, ext) → { list, ok }: one pass over the characters, no DOM. A block is { name, a, b, d, p, k }: a, b — its first and last line
// (from 0, inclusive), d — depth, p — the index of its parent in `list` or -1, k — 'f' a function / method / class, 'c' a call block.
// `list` goes in the order of the file, a parent always before its children. ext: the file's extension; other languages give an empty list.
// What is not recognised is not a block; a broken file never throws here (an unclosed block ends by indentation).
const RAIL_JS = /^(js|jsx|ts|tsx|mjs|cjs)$/, RAIL_KW = /^(if|for|while|switch|catch|function|return|else|do|try|with|typeof|new|await|import|export|super|this)$/;
const RAIL_RX_BEFORE = '(,=:[!&|?{;+-*%~^';                                     // `<` `>` `}` are left out: `</div>`, `{x} />` in JSX are not regular expressions
function railLangOf(path) { const e = String(path || '').split('/').pop().toLowerCase().split('.').pop(); return RAIL_JS.test(e) ? e : e === 'go' ? 'go' : ''; }
function railParse(text, ext) {
  ext = String(ext || '').toLowerCase(); const js = RAIL_JS.test(ext), go = ext === 'go', jsx = ext === 'jsx' || ext === 'tsx';
  const list = []; if (!js && !go) return { list, ok: true };
  const lines = text.split('\n'), stack = [];                                            // stack: { ch, blk (index in list or -1), kind: 'cls' | 'obj' | '' }
  let mode = 0, q = '', pend = null, after = false;                                       // mode: 0 code, 1 string q, 2 template / Go raw string, 3 block comment
  const depthBlk = () => { for (let k = stack.length - 1; k >= 0; k--) if (stack[k].blk >= 0) return k; return -1; };
  const open = (ln) => {                                                                  // the body of the pending header opens here: the block starts
    const pk = depthBlk(); let d = 0; for (const s of stack) if (s.blk >= 0) d++;
    list.push({ name: pend.name, a: pend.a, b: -1, d, p: pk < 0 ? -1 : stack[pk].blk, k: pend.k, isCls: !!pend.cls, ind: pend.ind });
    const i = list.length - 1; pend = null; after = false; return i;
  };
  for (let ln = 0; ln < lines.length; ln++) {
    const l = lines[ln];
    if (mode === 0) {                                                                    // a header only at the start of a line in code
      const h = railHead(l, js, go, stack.length ? stack[stack.length - 1].kind : '');
      if (h) { pend = Object.assign(h, { a: ln, d0: stack.length, ind: railIndent(l) }); after = false; }
      else if (pend && ln - pend.a > 30) pend = null;
    }
    let prev = '', word = '';                                                            // the last significant character of code on this line, and the last word before it
    for (let i = 0; i < l.length; i++) {
      const c = l[i];
      if (mode === 3) { if (c === '*' && l[i + 1] === '/') { mode = 0; i++; } continue; }
      if (mode === 1) { if (c === '\\') i++; else if (c === q) { mode = 0; prev = q; } continue; }
      if (mode === 2) {
        if (go) { if (c === '`') { mode = 0; prev = '`'; } continue; }
        if (c === '\\') { i++; continue; }
        if (c === '`') { mode = 0; prev = '`'; continue; }
        if (c === '$' && l[i + 1] === '{') { stack.push({ ch: '${', blk: -1, kind: '' }); mode = 0; i++; prev = '{'; }
        continue;
      }
      if (c === ' ' || c === '\t' || c === '\r') continue;
      if (c === '/' && l[i + 1] === '/') break;
      if (c === '/' && l[i + 1] === '*') { mode = 3; i++; continue; }
      let ab = false;                                                                    // just after `=>`: a body in braces or parentheses, or an expression (not a block)
      if (after && pend) { after = false; if (c === '{' || c === '(') ab = true; else pend = null; }
      if (c === '"' || c === '`' && go) { mode = c === '`' ? 2 : 1; q = c; continue; }
      if (c === '\'') { if (!(jsx && railLetter(l.charCodeAt(i - 1)))) { mode = 1; q = c; } else prev = c; continue; }
      if (c === '`') { mode = 2; continue; }
      if (js && c === '/' && (!prev || RAIL_RX_BEFORE.includes(prev) || word === 'return' || word === 'typeof')) {   // a regular expression
        let cls = false; i++;
        for (; i < l.length; i++) { const r = l[i]; if (r === '\\') i++; else if (r === '[') cls = true; else if (r === ']') cls = false; else if (r === '/' && !cls) break; }
        prev = '/'; word = ''; continue;
      }
      if (railWord(l.charCodeAt(i))) { let j = i + 1; while (railWord(l.charCodeAt(j))) j++; word = l.slice(i, j); i = j - 1; prev = 'w'; continue; }
      if (c === '=' && l[i + 1] === '>') { if (pend && pend.arrow && stack.length === pend.d0) after = true; i++; prev = '='; word = ''; continue; }
      if ((c === ';' || c === ',') && pend && stack.length === pend.d0) pend = null;   // a statement or an item ended before any body: a TS overload, a plain value
      if (c === '{' || c === '(' || c === '[') {
        let blk = -1, kind = '';
        if (pend && stack.length === pend.d0 && (ab || !pend.arrow && pend.body === c && !(c === '{' && railTypeBrace(l, i)))) blk = open(ln);
        if (c === '{') kind = blk >= 0 ? (list[blk].isCls ? 'cls' : '') : prev && '=(,:[?'.includes(prev) || word === 'return' && prev === 'w' ? 'obj' : '';
        stack.push({ ch: c, blk, kind });
        prev = c; word = ''; continue;
      }
      if (c === '}' || c === ')' || c === ']') {
        const want = c === '}' ? '{' : c === ')' ? '(' : '[';
        let k = stack.length - 1;
        if (c === '}' && k >= 0 && stack[k].ch === '${') { stack.pop(); mode = 2; continue; }
        while (k >= 0 && stack[k].ch !== want && stack.length - k <= 3) k--;               // a missing closer just before: close what it left open, at most a few
        if (k >= 0 && stack[k].ch === want) { while (stack.length > k) { const s = stack.pop(); if (s.blk >= 0) list[s.blk].b = ln; } }
        if (pend && stack.length < pend.d0) pend = null;
        prev = c; word = ''; continue;
      }
      prev = c; word = '';
    }
    if (mode === 1) mode = 0;                                                             // a quote never runs past the end of its line
  }
  // what is still open at the end: it ends before the first non-empty line indented no deeper than its header
  for (const o of list) if (o.b < 0) {
    let e = lines.length - 1;
    for (let k = o.a + 1; k < lines.length; k++) if (lines[k].trim() && railIndent(lines[k]) <= o.ind) { e = k - 1; break; }
    o.b = Math.max(o.a, e);
  }
  // a call block whose function closed on its own line is not a block (a one-line callback); its children move up
  const keep = [], map = [];
  for (let i = 0; i < list.length; i++) {
    const o = list[i]; let p = o.p; while (p >= 0 && map[p] < 0) p = list[p].p;
    if (o.k === 'c' && o.b === o.a) { map[i] = -1; continue; }
    map[i] = keep.length; keep.push({ name: o.name, a: o.a, b: o.b, d: 0, p: p < 0 ? -1 : map[p], k: o.k === 'c' ? 'c' : 'f' });
  }
  for (const o of keep) o.d = o.p < 0 ? 0 : keep[o.p].d + 1;
  return { list: keep, ok: true };
}
// a brace of a return type (`interface{}`, `struct{}`, `Promise<{a: number}>`, `(): {a: number}`): it closes on this line and another `{` follows it
function railTypeBrace(l, i) {
  let n = 0;
  for (let k = i; k < l.length; k++) { const c = l[k]; if (c === '{') n++; else if (c === '}' && --n === 0) return l.indexOf('{', k + 1) >= 0; }
  return false;
}
// a character by its code, the same sets as [\w$] and [A-Za-z]; past the ends of a line the code is NaN: false
function railWord(n) { return n >= 97 && n <= 122 || n >= 65 && n <= 90 || n >= 48 && n <= 57 || n === 95 || n === 36; }
function railLetter(n) { return n >= 97 && n <= 122 || n >= 65 && n <= 90; }
function railIndent(l) { let n = 0; for (let i = 0; i < l.length; i++) { const c = l[i]; if (c === ' ') n++; else if (c === '\t') n += 4; else break; } return n; }
// the header at the start of a line: { name, k, body: '{' | '(', arrow } or null. top: the kind of the brace the line stands in ('cls', 'obj', '')
// It is asked for every line of code, so each regular expression runs only on a line that has what it cannot match without: its first word, `(`, `=>`, `function`
function railHead(l, js, go, top) {
  let m;
  if (go) {
    if (l.startsWith('func') && (m = /^func\s+(\(\s*\w*\s*\*?\s*(\w+)[^)]*\)\s*)?(\w+)/.exec(l))) return { name: m[2] ? m[2] + '.' + m[3] : m[3], k: 'f', body: '{' };
    return null;
  }
  const t = l.trimStart(), c0 = t.charCodeAt(0);
  if (!railWord(c0) && c0 !== 35 && c0 !== 42) return null;                                // 35 `#`, 42 `*`: a private or a generator method
  let e = 0; while (railWord(t.charCodeAt(e))) e++;
  const w = t.slice(0, e), exp = w === 'export', fn = t.includes('function'), arrow = t.includes('=>'), par = t.includes('(');
  if (fn && (exp || w === 'declare' || w === 'async' || w.startsWith('function')) && (m = /^(?:export\s+(?:default\s+)?)?(?:declare\s+)?(?:async\s+)?function\s*\*?\s*([\w$]+)/.exec(t))) return { name: m[1], k: 'f', body: '{' };
  if ((exp || w === 'declare' || w === 'abstract' || w === 'class') && (m = /^(?:export\s+(?:default\s+)?)?(?:declare\s+)?(?:abstract\s+)?class\s+([\w$]+)/.exec(t))) return { name: m[1], k: 'f', body: '{', cls: true };
  const decl = exp || w === 'const' || w === 'let' || w === 'var';
  if (!fn && !arrow && !par && !(decl && t.includes('<'))) return null;                    // everything below needs one of them, or the type parameters of an arrow left open: `const f = <T,`
  if (decl && (m = /^(?:export\s+)?(?:const|let|var)\s+([\w$]+)\s*(?::[^=]*)?=(?!=)\s*(.*)$/.exec(t))) {
    const r = m[2];
    if (fn && /^(?:async\s+)?function\b/.test(r)) return { name: m[1], k: 'f', body: '{' };
    if (par && /^(?:React\.)?(?:useCallback|useMemo|memo|forwardRef)\s*(?:<[^(]*>)?\s*\(/.test(r)) return { name: m[1], k: 'f', body: '(' };
    if (/^(?:async\s+)?(?:\(|[\w$]+\s*=>|<)/.test(r) && (r.includes('=>') || /[(,]\s*$/.test(r))) return { name: m[1], k: 'f', arrow: true };
    // a call that takes a function starting on this line: `const onSave = useQuery(() => {`, `const r = await api.retry(function () {` — a call block named
    // after the variable (one line long it is dropped, as any call block)
    if (par && (fn || arrow) && (m = /^(?:await\s+)?([\w$]+)(?:\s*\.\s*[\w$]+)*\s*(?:<[^(]*>)?\s*\((.*)$/.exec(r)) && !RAIL_KW.test(m[1]) && /=>|\bfunction\b/.test(m[2])) return { name: t.match(/(?:const|let|var)\s+([\w$]+)/)[1], k: 'c', body: '(' };
    return null;
  }
  // destructuring set to a call that takes a function: `const [value, setValue] = useState<T>(() => {`, `const { data } = await api.get(function () {` —
  // a call block named after the called function, since the pattern has no one name (one line long it is dropped, as any call block)
  if (decl && (m = /^(?:export\s+)?(?:const|let|var)\s+([[{])/.exec(t))) {
    let n = 0, i = m[0].length - 1;
    for (; i < t.length; i++) { const c = t[i]; if (c === '[' || c === '{') n++; else if ((c === ']' || c === '}') && --n === 0) break; }
    const r = i < t.length && /^\s*(?::[^=]*)?=(?!=)\s*(.*)$/.exec(t.slice(i + 1));
    return r ? railCall(r[1]) : null;
  }
  if (top === 'cls' || top === 'obj') {
    if (par && !arrow && (m = /^(?:(?:static|async|get|set|public|private|protected|readonly|override|abstract)\s+)*\*?\s*(#?[\w$]+)\s*(?:<[^(]*>)?\s*\(/.exec(t)) && !RAIL_KW.test(m[1])) return { name: m[1], k: 'f', body: '{' };
    if ((fn || arrow) && (m = /^(?:(?:static|public|private|protected|readonly|override)\s+)*(#?[\w$]+)\s*[:=]\s*(?:async\s+)?(function\b|\(.*=>|[\w$]+\s*=>)/.exec(t))) return m[2] === 'function' ? { name: m[1], k: 'f', body: '{' } : { name: m[1], k: 'f', arrow: true };
    if (top === 'cls') return null;
  }
  return par && (fn || arrow) ? railCall(t) : null;
}
// a call that takes a function starting on this line: `useEffect(() => {`, `describe('x', function () {`, `app.get('/', (q, r) => {`
function railCall(t) {
  const m = /^(?:await\s+|return\s+|export\s+default\s+)?([\w$]+(?:\s*\.\s*[\w$]+)*)\s*(?:<[^(]*>)?\s*\((.*)$/.exec(t);
  if (!m || RAIL_KW.test(m[1].split('.')[0]) || !/=>|\bfunction\b/.test(m[2])) return null;
  const f = /\bfunction\s*\*?\s*([\w$]+)\s*\(/.exec(m[2]), name = m[1].replace(/\s+/g, '');
  return { name: f ? name + ' (' + f[1] + ')' : name, k: 'c', body: '(' };
}
// the conditions, loops and returns of three lines or more right in the body of the block i (not those inside another one of them or in a block of `list` inside it), by the
// indents of the lines: [{ k: 'if' | 'loop' | 'ret', a, b }], 12 at most, the longest. lines: the text of the file by lines. For the figures in the spheres (rail-cocoon.js).
const RAIL_BL = /^(?:\}\s*)?(?:else\s+)?(if|switch|select|for|while|do|return)\b/, RAIL_ELIF = /^(?:\}\s*)?else\s+if\b/;
function railBlocks(lines, list, i) {
  const o = list[i], end = Math.min(o.b, lines.length), out = []; let q = i + 1;
  for (let n = o.a + 1; n < end; n++) {
    while (q < list.length && list[q].b < n) q++; if (q < list.length && list[q].a <= n && list[q].b <= o.b) { n = list[q].b; continue; }
    const m = RAIL_BL.exec(lines[n].trimStart()); if (!m) continue;
    const ind = railIndent(lines[n]); let e = n, j = n + 1;
    for (; j < end; j++) {
      const t = lines[j].trim(); if (!t) continue; if (railIndent(lines[j]) > ind) { e = j; continue; }
      if (RAIL_ELIF.test(t) || !/^[)}\]{]/.test(t)) break;                                  // the next one of the chain, or a line after a body with no closer of its own
      e = j; if (!/[{(]$/.test(t)) break;                                                   // `} else {`, `) {`: it goes on
    }
    if (m[1] !== 'return' || e - n >= 2) out.push({ k: m[1] === 'return' ? 'ret' : /^(if|s)/.test(m[1]) ? 'if' : 'loop', a: n, b: e });
    n = e;
  }
  return out.length <= 12 ? out : out.map((b, j) => [b, j]).sort((x, y) => (y[0].b - y[0].a) - (x[0].b - x[0].a) || x[1] - y[1]).slice(0, 12).sort((x, y) => x[1] - y[1]).map(x => x[0]);
}
