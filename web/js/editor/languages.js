'use strict';
// ---- languages: just enough to colour words, strings and comments ----
let synMarks = false;                                                                      // «камин» is on (synPut, scene/looks.js): paint() tells two more things of a name, for the palettes of css/kamin/syntax.css. Off: the HTML of a line is what it always was
const KW = {
  js: 'export const let var return if else for while do switch case break continue default function new typeof instanceof import from as async await class extends implements interface type enum namespace declare readonly public private protected static get set of in try catch finally throw yield delete void this super',
  go: 'package import func return if else for range switch case default break continue fallthrough go defer select chan map struct interface type const var goto',
  py: 'def class return if elif else for while in not and or is import from as with try except finally raise lambda yield pass break continue global nonlocal assert del async await self',
  c: 'if else for while do switch case break continue default return struct class enum union typedef static const let var mut fn func fun pub impl trait use mod namespace using public private protected virtual override final abstract interface extends implements new delete try catch finally throw throws import package void int long short char float double bool boolean unsigned signed auto match where async await yield in as is val data object companion when guard defer self this super',
  sh: 'if then else elif fi for while do done case esac function return in export local echo exit def end class module require begin rescue ensure unless',
};
const KWS = {}; for (const k in KW) KWS[k] = new Set(KW[k].split(' '));
const NONE = new Set(), LIT = /^(true|false|null|undefined|nil|None|True|False|NaN|iota)$/, TYPES = /^(string|number|boolean|void|any|never|unknown|int|int8|int16|int32|int64|uint|uint8|uint16|uint32|uint64|float32|float64|byte|rune|bool|error|str|float|dict|list|tuple|object)$/;
function langOf(path) {
  const name = path.split('/').pop().toLowerCase(), ext = name.includes('.') ? name.split('.').pop() : name;
  const L = (kw, line, block, tpl, str = true) => ({ kw: kw ? KWS[kw] : NONE, line, block, tpl, str, code: !!kw, mem: (kw === 'js' || kw === 'go' || kw === 'py' || kw === 'c') && ext !== 'vue' && ext !== 'svelte' });   // code: a language with keywords, its dots and commas are drawn larger; mem: a.b is a member chain here (not in vue and svelte, where a line may be a CSS selector)
  const ts = /^[mc]?ts$/.test(ext);                                                         // .mts and .cts are .ts by another name
  if (ts || /^(js|jsx|tsx|mjs|cjs|vue|svelte)$/.test(ext)) return Object.assign(L('js', '//', ['/*', '*/'], true), { ts: ts || ext === 'tsx', jsx: !ts, rx: true });   // ts: TypeScript types and type arguments; jsx: <Tag> can stand in the code; rx: /regular expressions/
  if (ext === 'go') return Object.assign(L('go', '//', ['/*', '*/'], true), { raw: true });   // raw: in `...` a backslash is a backslash, it escapes nothing
  if (/^(c|h|cpp|hpp|cc|java|kt|kts|swift|rs|cs|php|scala|dart|proto)$/.test(ext)) return L('c', '//', ['/*', '*/'], false);
  if (/^(css|scss|less)$/.test(ext)) return L(null, ext === 'css' ? null : '//', ['/*', '*/'], false);
  if (/^(py|pyi)$/.test(ext)) return L('py', '#', null, false);
  if (/^(sh|bash|zsh|fish|yml|yaml|toml|rb|ini|conf|env|dockerfile|makefile|gitignore|mk)$/.test(ext) || name.startsWith('.env')) return L('sh', '#', null, false);
  if (/^(html|htm|xml|svg)$/.test(ext)) return L(null, null, ['<!--', '-->'], false);
  if (ext === 'sql') return L(null, '--', ['/*', '*/'], false);
  if (ext === 'json') return Object.assign(L(null, null, null, false), { json: true, pkg: name === 'package.json' });   // json: a key is told from a text value; pkg: the section "scripts" holds shell commands
  return L(null, null, null, false, false);                                               // plain text: no strings, an apostrophe is just an apostrophe
}
// Is the "/" at s[i] the start of a regular expression, and where does it end: the index after its closing "/" and flags, or 0 — a division, "</div>", "/>", a slash of
// the text. The one rule for scan (cmpInCode with it), paint and railParse: decided by what stands before it on its line, and a regular expression closes on
// its line. Only what an operator or an opening bracket (RX_BEFORE), "=>" or a word of RX_WORDS stands before is one; "<", ">" and "}" are left out for JSX.
// Asked only at a "/" that does not open a comment
const RX_BEFORE = new Set([...'(,=:[!&|?{;+-*%~^'].map(c => c.charCodeAt(0))), RX_WORDS = new Set('return typeof case default in do else void delete throw await yield instanceof new'.split(' ')), RX_MAX = 2000;
const rxWordCh = c => c >= 97 && c <= 122 || c >= 65 && c <= 90 || c >= 48 && c <= 57 || c === 95 || c === 36 || c >= 0x400 && c <= 0x4ff;
function rxMay(s, k) {                                                                      // can a value start after s[k], the spaces before it stepped over
  let c; while (k >= 0 && ((c = s.charCodeAt(k)) === 32 || c === 9)) k--;
  if (k < 0 || c === 10) return true;                                                       // nothing before it on the line
  if (rxWordCh(c)) { let a = k; while (a > 0 && k - a < 11 && rxWordCh(s.charCodeAt(a - 1))) a--; return s.charCodeAt(a - 1) !== 46 && RX_WORDS.has(s.slice(a, k + 1)); }
  if (c === 62) return s.charCodeAt(k - 1) === 61;                                          // =>
  if (c === 33) return rxMay(s, k - 1);                                                     // !/x/ but a! / b
  if ((c === 43 || c === 45) && s.charCodeAt(k - 1) === c) return false;                    // i++ / 2
  return RX_BEFORE.has(c);
}
// jsx: the "/" may stand in the text of JSX: "<p>: / {`/api`}</p>". From a text a quote of the code is reached only through a "{" or a tag, so what has
// a "{" (not {2,3}) or a "<a" in it is not taken for a regular expression there: its quotes are read as if there were no rule. The same for a backtick of
// the text itself, "- / `a / b`", when the backticks from the "/" to the end of the line go in pairs; for " and ' only when a space follows the "/"
const rxStick = c => rxWordCh(c) || c === 123 || c === 34 || c === 39 || c === 96 || c === 47 || c === 42 || c === 92, reTimes = /\{\d+(?:,\d*)?\}/y;   // rxStick: what never stands right after a regular expression and its flags
const rxFlag = c => c === 100 || c === 103 || c === 105 || c === 109 || c === 115 || c === 117 || c === 118 || c === 121;                              // d g i m s u v y
function rxPairs(s, i, q) {                                                                 // are the quotes q from i to the end of the line in pairs
  let n = 0; for (let k = i, e = Math.min(s.length, i + RX_MAX), c; k < e && (c = s.charCodeAt(k)) !== 10; k++) if (c === q) n++;
  return n % 2 === 0;
}
function rxEnd(s, i, jsx) {
  if (!rxMay(s, i - 1)) return 0;
  const c1 = s.charCodeAt(i + 1);
  if (c1 === 32 || c1 === 62) { let k = i - 1; while (k >= 0 && (s.charCodeAt(k) === 32 || s.charCodeAt(k) === 9)) k--; if (k < 0 || s.charCodeAt(k) === 10) return 0; }   // a line that starts with "/ b" goes on with a division, with "/>" it closes a tag
  let tick = false, one = false, two = false;                                               // the quotes met: ` ' "
  for (let k = i + 1, cls = false, e = Math.min(s.length, i + RX_MAX); k < e; k++) {
    const c = s.charCodeAt(k);
    if (c === 10) return 0;
    if (c === 92) { const d = s.charCodeAt(k + 1); if (d === 96) tick = true; if (d !== 10) k++; } else if (c === 91) cls = true; else if (c === 93) cls = false; else if (c === 47 && !cls) {
      if (jsx && (tick && rxPairs(s, i, 96) || one && rxPairs(s, i, 39) || two && rxPairs(s, i, 34))) return 0;
      while (rxFlag(s.charCodeAt(++k))); return rxStick(s.charCodeAt(k)) ? 0 : k;
    }
    if (jsx && (!cls || c1 === 32)) {
      if (c === 96) tick = true; else if (c1 === 32 && c === 39) one = true; else if (c1 === 32 && c === 34) two = true;
      if (c === 123) { reTimes.lastIndex = k; if (!reTimes.test(s)) return 0; }
      else if (c === 60) { const t = s.charCodeAt(k + 1) | 32; if (t >= 97 && t <= 122) return 0; }
    }
  }
  return 0;
}
// one pass over the text: where each line starts, and whether it starts inside a block comment (1) or a template string (2). st: the state it starts in;
// 5: inside the section "scripts" of package.json (lang.pkg), up to its first "}"; it is code, so end gives 0 for it.
// end: the state it ends in, also 3 — in a line comment, 4 — in a string not closed (a part of a line, cmpInCode)
const reScripts = /"scripts"\s*:\s*\{/y;
function scan(text, lang, st = 0) {
  const starts = [0], states = [st], n = text.length, B0 = lang.block && lang.block[0], B1 = lang.block && lang.block[1], LC = lang.line, raw = !!lang.raw, pkg = !!lang.pkg;
  let i = 0, col = 0, maxLen = 0, end = 0;
  // `a ${b ? `c` : d}`: the states know no ${ }, "c" between the inner backticks is code to them. sub: a ${ is open in the template, so the next backtick
  // opens an inner template; inner: the "code" now is the text of an inner one, and a "/" there is only a slash
  let sub = false, inner = false;
  while (i < n) {
    const ch = text.charCodeAt(i);
    if (ch === 10) { if (col > maxLen) maxLen = col; col = 0; i++; starts.push(i); states.push(st); continue; }
    col += ch === 9 ? 4 : 1;
    if (st === 1) { if (text.startsWith(B1, i)) { st = 0; i += B1.length; col += B1.length - 1; } else i++; continue; }
    if (st === 2) {
      if (ch === 92 && !raw && text.charCodeAt(i + 1) !== 10 && i + 1 < n) { i += 2; col++; continue; }
      if (ch === 96) { st = 0; inner = sub; } else if (ch === 125) sub = false; else if (ch === 123 && text.charCodeAt(i - 1) === 36) sub = true;
      i++; continue;
    }
    if (B0 && text.startsWith(B0, i)) { st = 1; i += B0.length; col += B0.length - 1; continue; }
    if (LC && text.startsWith(LC, i)) { let e = text.indexOf('\n', i); if (e < 0) { e = n; end = 3; } col += e - i - 1; i = e; continue; }
    if (lang.str && (ch === 39 || ch === 34)) {
      let j = i + 1, open = true;
      while (j < n) { const c = text.charCodeAt(j); if (c === 10) break; if (c === 92 && text.charCodeAt(j + 1) !== 10 && j + 1 < n) { j += 2; continue; } j++; if (c === ch) { open = false; break; } }
      if (open && j >= n) end = 4;
      if (pkg && st === 0) { reScripts.lastIndex = i; if (reScripts.test(text)) st = 5; }
      col += j - i - 1; i = j; continue;
    }
    if (lang.tpl && ch === 96) { st = 2; sub = inner; i++; continue; }
    if (ch === 47 && lang.rx && !inner) { const e = rxEnd(text, i, lang.jsx); if (e) { col += e - i - 1; i = e; continue; } }
    if (pkg && ch === 125) st = 0;
    i++;
  }
  if (col > maxLen) maxLen = col;
  return { starts, states, maxLen, end: end || (st === 5 ? 0 : st) };
}
const reWord = /[A-Za-z_$Ѐ-ӿ][\w$Ѐ-ӿ]*/y, reNum = /\d[\w.]*/y, reSp = /\s+/y;
// member chains (a.b.c, a?.b, a!.b, a line that starts with .b): the name at i comes after such a dot when something that can own a member stands before the dot,
// or nothing but indentation does; "...args" and "from .mod" are not chains. reMore: the chain goes on after the name: .c, ?.c, !.c, !!.c
const reOwner = /[\w$)\]}"'`?!Ѐ-ӿ]/, reMore = /\s*(?:\?|!+)?\.(?![.\d])/y, reIndent = /^\s*$/, reGen = /[\w$\s,.\[\]|?:*]/, CLOSER = { '(': ')', '[': ']', '<': '>' };
function closeOf(line, k) {                                                                // the index of the bracket that closes line[k]; -1 when it closes on another line, and for "<" also when what is inside cannot be type arguments
  if (line[k] === '<') return genEnd(line, k, false);
  const o = line[k], cl = CLOSER[o]; let d = 0;
  for (; k < line.length; k++) {
    const c = line[k];
    if (c === o) d++; else if (c === cl) { if (!--d) return k; }
    else if (c === '"' || c === "'" || c === '`') { for (k++; k < line.length && line[k] !== c; k++) if (line[k] === '\\') k++; }
  }
  return -1;
}
function memberMark(line, i, e) {                                                          // the mark for the name line[i..e): ' mb' the last name of a chain, called or not; ' mc' a call the chain goes on after: a.b().c; ' mi' a name inside a chain; '' not a member
  if (i > 1) { const c = line[i - 2]; if (c === '.' || !(reOwner.test(c) || ((c === ' ' || c === '\t') && reIndent.test(line.slice(0, i - 1))))) return ''; }
  let k = e, call = false;                                                                  // what belongs to the name itself is stepped over: (...) and [...], also after "?." or "!", and <...> right before "("
  for (;;) {
    let j = k; while (line[j] === '!') j++;
    if (line[j] === '?' && line[j + 1] === '.' && (line[j + 2] === '(' || line[j + 2] === '[')) j += 2;
    const c = line[j];
    if (c !== '(' && c !== '[' && c !== '<') break;
    const end = closeOf(line, j);
    if (c === '<') { if (end < 0 || line[end + 1] !== '(') break; }
    else if (end < 0) return ' mb';                                                         // a bracket that closes on another line counts as the end of the chain
    if (c === '(') call = true;
    k = end + 1;
  }
  reMore.lastIndex = k; return reMore.test(line) ? (call ? ' mc' : ' mi') : ' mb';
}
// the ">" that closes type arguments opened by line[k] === '<'; -1 when it is not on this line within 256 characters (the scan per name stays bounded, strings included),
// or when what is inside cannot be type arguments. ts: also {a: number}, () => void, A & B, with every kind of bracket balanced; "=>" does not close, "&&" is not a type
const reGenTs = /[\w$\s,.|?:*=&;]/, OPENER = { ')': '(', ']': '[', '}': '{' };
function genEnd(line, k, ts) {
  const lim = Math.min(line.length, k + 256), st = [];
  for (; k < lim; k++) {
    const c = line[k];
    if (c === '<' || (ts && (c === '(' || c === '[' || c === '{'))) st.push(c);
    else if (c === '>') { if (ts && line[k - 1] === '=') continue; if (st.pop() !== '<') return -1; if (!st.length) return k; }
    else if (ts && OPENER[c]) { if (st.pop() !== OPENER[c]) return -1; }
    else if (c === '"' || c === "'" || c === '`') { for (k++; k < lim && line[k] !== c; k++) if (line[k] === '\\') k++; }
    else if (ts && c === '&' && line[k + 1] === '&') return -1;
    else if (!(ts ? reGenTs : reGen).test(c)) return -1;
  }
  return -1;
}
// a call: name(, and in TypeScript also name<type arguments>( with "<" right after the name, the angle brackets closed on this line and no space just inside them ("a < b > (c)" is a comparison)
function isCall(line, e, ts) {
  if (line[e] === '(') return true;
  if (!ts || line[e] !== '<' || line[e + 1] === ' ') return false;              // other languages: "f<g>(h)" stays a comparison, as before
  const end = genEnd(line, e, true); return end > 0 && line[end - 1] !== ' ' && line[end + 1] === '(';
}
// a type name in TypeScript: Capitalized, or capitals before a lowercase letter (TCellCoord, HTMLElement), or one capital (T); ALL_CAPS are constants and painted earlier.
// Other languages keep the old rule: a capital and then a lowercase letter
const reType = /^[A-Z](?:[A-Z\d_]*[a-z][\w$]*)?$/, reTypeOld = /^[A-Z][a-z]/;
function jsxTag(line, i) {                                                                  // <Comp ...> and </Comp>: a tag name, not a type; "<" right after a name or ")" opens type arguments instead
  let k = i - 1; if (line[k] === '/') k--;
  if (line[k] !== '<') return false;
  const c = line[k - 1]; return !c || !/[\w$)\]]/.test(c);
}
function tplBody(line, i, lang) {                                                          // inside a template string from i; returns [html, next index, still open]
  let out = '', buf = '';
  for (; i < line.length; i++) {
    const ch = line[i];
    if (ch === '\\' && !lang.raw) { buf += line.substr(i, 2); i++; continue; }
    if (ch === '`') { out += span('s', buf + '`'); return [out, i + 1, false]; }
    if (ch === '$' && line[i + 1] === '{') {
      let k = i + 2, d = 1; while (k < line.length && d) { if (line[k] === '{') d++; else if (line[k] === '}') d--; k++; }
      out += span('s', buf) + span('p', '${') + paint(line.slice(i + 2, d ? k : k - 1), 0, lang) + (d ? '' : span('p', '}')); buf = ''; i = k - 1; continue;
    }
    buf += ch;
  }
  return [out + span('s', buf), i, true];
}
// a value of the section "scripts" of package.json, raw as it stands in the file, with its quotes. The only parser of a script: shPaint colours by it, pkg-vars.js
// finds the variables by it. It calls hit(kind, from, to), places in raw, left to right: NAME before "=", $NAME, ${NAME}, %NAME% are k, the "=" and the signs
// between commands o (never br: brackets.js does not count them), a flag x, the name of a command f2; gap: a sign that ends a word (a space, \n, \t, a single &,
// < > and round brackets, out of quotes); the rest is not told. cmd: the next plain word is a command — at the start, after a sign between commands and after
// NAME=value; at: a word can start here; q: the quote that is open, inside it only variables are told.
// Every step takes at least one sign and no regular expression goes back over what it took: one pass. Only numbers go round: nothing is cut out or put in a list
const shEsc = /\\\\(?:\\.|[$|;&'])|\\./y, shVar = /\$\{[A-Za-z_][^{}]*\}|\$[A-Za-z_]\w*|%[A-Za-z_]\w+%/y, shName = /[A-Za-z_]\w*(?==(?!=))/y, shFlag = /--?[A-Za-z\d][\w.:-]*/y,
  shCmd = /[^\s'"\\|;&<>(){}$%!=]+/y, shRun = /[^\s'"\\|;&<>()$%]+/y, shQuoted = /[^'"\\$%]+/y;
function shWalk(raw, hit) {
  const n = raw.length, take = re => { re.lastIndex = i; return re.test(raw) ? re.lastIndex : 0; };   // the end of the piece, or 0
  let i = 1, q = '', cmd = true, at = true, e;
  while (i < n) {
    const ch = raw[i];
    if (ch === '\\' && (e = q === "'" ? Math.min(i + 2, n) : take(shEsc))) {
      const c = e - i === 2 ? raw[i + 1] : '';
      if (c === '"') { if (!q) { q = '"'; if (at) cmd = false; } else if (q === '"') q = ''; }
      at = !q && (c === 'n' || c === 't'); if (at) hit('gap', i, e); i = e;
    } else if ((ch === '$' || ch === '%') && (e = take(shVar))) { hit('k', i, e); if (at && !q) cmd = false; at = false; i = e; }
    else if (ch === "'" && q !== '"') { if (q) q = ''; else { q = "'"; if (at) cmd = false; } at = false; i++; }
    else if (q) i = take(shQuoted) || i + 1;
    else if (ch === ' ') { at = true; hit('gap', i, ++i); }
    else if (ch === '|' || ch === ';' || ch === '&' && raw[i + 1] === '&') { hit('o', i, ++i); if (raw[i] === ch && ch !== ';') hit('o', i, ++i); cmd = at = true; }
    else if (at && (e = take(shName))) { hit('k', i, e); hit('o', e, i = e + 1); cmd = true; at = false; }
    else if (at && (e = take(shFlag))) { hit('x', i, e); cmd = at = false; i = e; }
    else if (at && cmd && (ch === '(' || ch === '{' || ch === '!')) { if (ch === '(') hit('gap', i, i + 1); i++; }
    else if (at && cmd && (e = take(shCmd))) { hit('f2', i, e); cmd = at = false; i = e; }
    else { if ((e = take(shRun))) i = e; else { if (ch === '&' || ch === '<' || ch === '>' || ch === '(' || ch === ')') hit('gap', i, i + 1); i++; } at = false; }
  }
}
let shpRaw = '', shpOut = '', shpAt = 0;                                                      // of shPaint, never inside itself; shpAt: painted up to here
function shHit(c, a, b) { if (c === 'gap') return; if (a > shpAt) shpOut += span('s', shpRaw.slice(shpAt, a)); shpOut += span(c, shpRaw.slice(a, b)); shpAt = b; }
function shPaint(raw) { shpRaw = raw; shpOut = ''; shpAt = 0; shWalk(raw, shHit); return shpAt < raw.length ? shpOut + span('s', raw.slice(shpAt)) : shpOut; }   // what is not told is s
const reKey = /\s*:/y;
// the marks of «камин», one more word in the class of the same span, as the mock-up tells them: ' dcl' a name right after const, let, function, type; ' prp' a name before ":" and a space or the end of the line, also "?:", or before =" and ={ — with
// its hyphens, aria-label. A word of the language is such a name in the JavaScript family alone: "else:" of Python is none. A Capitalized name stays a type. synDa: where a declared name stands, synPe: the end of a name with hyphens, both in the line that is being painted
const reDecl = /^(?:const|let|function|type)$/, reProp = /(?:-[\w$]+)*(?=\??:(?:\s|$)|=["{])/y;
let synDa = -1, synPe = 0;
function synMark(line, i, e, k, lang) {
  if (k === 'k' && reDecl.test(line.slice(i, e))) { reSp.lastIndex = e; if (reSp.test(line)) { synDa = reSp.lastIndex; return ''; } }
  if (i === synDa) { synDa = -1; if (k !== 'k' && k !== 'n') return ' dcl'; }
  if (i < synPe) return ' prp';
  if (k === 'x' || k === 'v' || k === 't' || k === 'k' && lang.rx) { reProp.lastIndex = e; if (reProp.test(line)) { synPe = reProp.lastIndex; return ' prp'; } }
  return '';
}
function paint(line, st, lang) {
  if (line.length > 2000) return esc(line);                                                // minified monsters stay plain
  if (synMarks) { synDa = -1; synPe = 0; }
  let out = '', i = 0, rx = 0, m;                                                          // rx: the end of the regular expression i is in: its words and signs are painted as in the code, but a quote, a // or a /* in it opens nothing
  if (st === 1) { const e = line.indexOf(lang.block[1]); if (e < 0) return span('c', line); out = span('c', line.slice(0, e + lang.block[1].length)); i = e + lang.block[1].length; }
  else if (st === 2) { const r = tplBody(line, 0, lang); out = r[0]; i = r[1]; }
  while (i < line.length) {
    const ch = line[i];
    if (i >= rx) {
      if (lang.line && line.startsWith(lang.line, i)) { out += span('c', line.slice(i)); break; }
      if (lang.block && line.startsWith(lang.block[0], i)) { const e = line.indexOf(lang.block[1], i + lang.block[0].length), end = e < 0 ? line.length : e + lang.block[1].length; out += span('c', line.slice(i, end)); i = end; continue; }
      if (lang.str && (ch === "'" || ch === '"')) { let j = i + 1; while (j < line.length) { if (line[j] === '\\') { j += 2; continue; } if (line[j++] === ch) break; } const w = line.slice(i, j); if (lang.json && ch === '"') { reKey.lastIndex = j; out += reKey.test(line) ? span('x', w) : st === 5 ? shPaint(w) : span('s', w); } else out += span('s', w); i = j; continue; }
      if (lang.tpl && ch === '`') { const r = tplBody(line, i + 1, lang); out += span('s', '`') + r[0]; i = r[1]; continue; }
      if (ch === '/' && lang.rx) rx = rxEnd(line, i, lang.jsx);
    }
    reNum.lastIndex = reWord.lastIndex = reSp.lastIndex = i;
    if ((m = reSp.exec(line))) { out += m[0]; i += m[0].length; continue; }
    if ((m = reNum.exec(line))) { out += span('n', m[0]); i += m[0].length; continue; }
    if ((m = reWord.exec(line))) { const w = m[0], k = LIT.test(w) ? 'n' : lang.kw.has(w) ? 'k' : /^[A-Z][A-Z0-9_]+$/.test(w) ? 'u' : isCall(line, i + w.length, lang.ts) ? 'f2' : TYPES.test(w) ? 't' : (lang.ts ? reType : reTypeOld).test(w) && !(lang.jsx && jsxTag(line, i)) ? 't2' : i > 0 && line[i - 1] === '.' ? 'v' : 'x'; out += span(k + (lang.mem && i > 0 && line.charCodeAt(i - 1) === 46 ? memberMark(line, i, i + w.length) : '') + (synMarks ? synMark(line, i, i + w.length, k, lang) : ''), w); i += w.length; continue; }
    if (st === 5 && ch === '}') st = 0;                                                     // the section "scripts" ends here, the rest of the line is outside it
    out += span(ch === ':' || (ch === '.' && (line[i + 1] === '.' || line[i - 1] === '.' || (line[i + 1] >= '0' && line[i + 1] <= '9'))) || ((ch === '.' || ch === ',') && !lang.code) ? 'p' : ch === ';' || ch === ',' || ch === '.' || '()[]{}'.includes(ch) ? 'o br' : synMarks && i < synPe ? 'o prp' : 'o', ch); i++;   // operators and brackets are drawn larger, in a language with keywords also commas and the dot of a.b; a colon, the dots of "..." and the dot of ".5" stay small, as do dots and commas in prose, markup and data
  }
  return out;
}
