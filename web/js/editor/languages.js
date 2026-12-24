'use strict';
// ---- languages: just enough to colour words, strings and comments ----
let hlDeep = false;                                                                       // a palette from SYN_DEEP on is chosen; written by setSyn (scene/looks.js) only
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
  if (/^(js|jsx|ts|tsx|mjs|cjs|vue|svelte)$/.test(ext)) return Object.assign(L('js', '//', ['/*', '*/'], true), { ts: ext === 'ts' || ext === 'tsx', jsx: ext !== 'ts' });   // ts: TypeScript types and type arguments; jsx: <Tag> can stand in the code
  if (ext === 'go') return L('go', '//', ['/*', '*/'], true);
  if (/^(c|h|cpp|hpp|cc|java|kt|kts|swift|rs|cs|php|scala|dart|proto)$/.test(ext)) return L('c', '//', ['/*', '*/'], false);
  if (/^(css|scss|less)$/.test(ext)) return L(null, ext === 'css' ? null : '//', ['/*', '*/'], false);
  if (/^(py|pyi)$/.test(ext)) return L('py', '#', null, false);
  if (/^(sh|bash|zsh|fish|yml|yaml|toml|rb|ini|conf|env|dockerfile|makefile|gitignore|mk)$/.test(ext) || name.startsWith('.env')) return L('sh', '#', null, false);
  if (/^(html|htm|xml|svg)$/.test(ext)) return L(null, null, ['<!--', '-->'], false);
  if (ext === 'sql') return L(null, '--', ['/*', '*/'], false);
  if (ext === 'json') return L(null, null, null, false);
  return L(null, null, null, false, false);                                               // plain text: no strings, an apostrophe is just an apostrophe
}
// one pass over the whole text: where each line starts, and whether it starts inside a block comment (1) or a template string (2)
function scan(text, lang) {
  const starts = [0], states = [0], n = text.length, B0 = lang.block && lang.block[0], B1 = lang.block && lang.block[1], LC = lang.line;
  let st = 0, i = 0, col = 0, maxLen = 0;
  while (i < n) {
    const ch = text.charCodeAt(i);
    if (ch === 10) { if (col > maxLen) maxLen = col; col = 0; i++; starts.push(i); states.push(st); continue; }
    col += ch === 9 ? 4 : 1;
    if (st === 1) { if (text.startsWith(B1, i)) { st = 0; i += B1.length; col += B1.length - 1; } else i++; continue; }
    if (st === 2) { if (ch === 92 && text.charCodeAt(i + 1) !== 10 && i + 1 < n) { i += 2; col++; } else { if (ch === 96) st = 0; i++; } continue; }
    if (B0 && text.startsWith(B0, i)) { st = 1; i += B0.length; col += B0.length - 1; continue; }
    if (LC && text.startsWith(LC, i)) { let e = text.indexOf('\n', i); if (e < 0) e = n; col += e - i - 1; i = e; continue; }
    if (lang.str && (ch === 39 || ch === 34)) {
      let j = i + 1;
      while (j < n) { const c = text.charCodeAt(j); if (c === 10) break; if (c === 92 && text.charCodeAt(j + 1) !== 10 && j + 1 < n) { j += 2; continue; } j++; if (c === ch) break; }
      col += j - i - 1; i = j; continue;
    }
    if (lang.tpl && ch === 96) { st = 2; i++; continue; }
    i++;
  }
  if (col > maxLen) maxLen = col;
  return { starts, states, maxLen };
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
    if (ch === '\\') { buf += line.substr(i, 2); i++; continue; }
    if (ch === '`') { out += span('s', buf + '`'); return [out, i + 1, false]; }
    if (ch === '$' && line[i + 1] === '{') {
      let k = i + 2, d = 1; while (k < line.length && d) { if (line[k] === '{') d++; else if (line[k] === '}') d--; k++; }
      out += span('s', buf) + span('p', '${') + paint(line.slice(i + 2, d ? k : k - 1), 0, lang) + (d ? '' : span('p', '}')); buf = ''; i = k - 1; continue;
    }
    buf += ch;
  }
  return [out + span('s', buf), i, true];
}
function paint(line, st, lang) {
  if (line.length > 2000) return esc(line);                                                // minified monsters stay plain
  let out = '', i = 0, m;
  if (st === 1) { const e = line.indexOf(lang.block[1]); if (e < 0) return span('c', line); out = span('c', line.slice(0, e + lang.block[1].length)); i = e + lang.block[1].length; }
  else if (st === 2) { const r = tplBody(line, 0, lang); out = r[0]; i = r[1]; }
  while (i < line.length) {
    const ch = line[i];
    if (lang.line && line.startsWith(lang.line, i)) { out += span('c', line.slice(i)); break; }
    if (lang.block && line.startsWith(lang.block[0], i)) { const e = line.indexOf(lang.block[1], i + lang.block[0].length), end = e < 0 ? line.length : e + lang.block[1].length; out += span('c', line.slice(i, end)); i = end; continue; }
    if (lang.str && (ch === "'" || ch === '"')) { let j = i + 1; while (j < line.length) { if (line[j] === '\\') { j += 2; continue; } if (line[j++] === ch) break; } out += span('s', line.slice(i, j)); i = j; continue; }
    if (lang.tpl && ch === '`') { const r = tplBody(line, i + 1, lang); out += span('s', '`') + r[0]; i = r[1]; continue; }
    reNum.lastIndex = reWord.lastIndex = reSp.lastIndex = i;
    if ((m = reSp.exec(line))) { out += m[0]; i += m[0].length; continue; }
    if ((m = reNum.exec(line))) { out += span('n', m[0]); i += m[0].length; continue; }
    if ((m = reWord.exec(line))) { const w = m[0]; out += span((LIT.test(w) ? 'n' : lang.kw.has(w) ? 'k' : /^[A-Z][A-Z0-9_]+$/.test(w) ? 'u' : isCall(line, i + w.length, lang.ts) ? 'f2' : TYPES.test(w) ? 't' : (lang.ts ? reType : reTypeOld).test(w) && !(lang.jsx && jsxTag(line, i)) ? 't2' : i > 0 && line[i - 1] === '.' ? 'v' : 'x') + (lang.mem && i > 0 && line.charCodeAt(i - 1) === 46 ? memberMark(line, i, i + w.length) : ''), w); i += w.length; continue; }
    out += span(ch === ':' || (ch === '.' && (line[i + 1] === '.' || line[i - 1] === '.' || (line[i + 1] >= '0' && line[i + 1] <= '9'))) || ((ch === '.' || ch === ',') && !lang.code) ? 'p' : ch === ';' || ch === ',' || ch === '.' || '()[]{}'.includes(ch) ? 'o br' : 'o', ch); i++;   // operators and brackets are drawn larger, in a language with keywords also commas and the dot of a.b; a colon, the dots of "..." and the dot of ".5" stay small, as do dots and commas in prose, markup and data
  }
  return out;
}
