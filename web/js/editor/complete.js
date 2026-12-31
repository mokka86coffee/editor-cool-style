'use strict';
// ---- completion: after two typed characters of a name, up to 8 names that start so, from the open file (nearest the caret first) and the
// other tabs; below them the names with the typed part inside (`cmpRank`): from one letter after a dot and in the braces of an import, from
// three elsewhere. Such a row is not for an Enter that ends a line (`soft`), and a complete name in plain code opens no box for it. A keystroke costs the word before the caret, a look at the line up to it (comment or string?) and a binary search in the file's
// ready index; the index is built once per text, after 350 ms of quiet or at the first look. More sources (names from the project) go into
// `cmpCandidates`, the one place that gathers them.
// In .ts/.tsx/.js… files the project's TypeScript service (tsserver.go, started when the project opens) is asked too: also right after `.`
// and at an empty word after `{`/`,` inside braces (`const {updater, |}`). A keystroke only sets a 60 ms timer; one request is in flight at a
// time (one more is remembered); an answer counts only for the place it was asked about (file, start of the word, the line before it) and
// for a word that still starts with what was asked, which is then filtered here as the word grows. Its names come first, the file's after, within each rank.
// .go is asked the same way, of gopls (gopls.go). Without gopls the answer is `none` and the box is made of words, as in any other language.
// After a dot, while a new answer is on its way, the open box keeps its rows (`old`: seen, clicked, but Tab and Enter do not take them).
// After a dot, and in the braces of an import that has its `from`, only the service's names: no answer or an empty one — no box.
// The path of an import (`from './|'`, `import(`, `require(`) is the one string with a box: the files and folders the service names, never words.
const CMP = { el: null, open: false, items: [], i: 0, a: 0, pre: '', shut: -1, idx: new WeakMap(), t: 0, raf: 0, busy: false, off: false, q: '', fkey: '',
  top: 0, moved: false, want: null, ts: null, qt: 0, fly: false, again: false, old: false, soft: false, bad: 0, none: new Map() };
const CMP_MAX = 8, CMP_ALL = 30, CMP_BIG = 20000, CMP_WIN = 2000, CMP_TS = /\.([mc]?[jt]s|[jt]sx)$/i, CMP_GO = /\.go$/i;
// what a name is, in the code's own words (the code font may have no Cyrillic), and the colour of its spark: field, call, type
const CMP_KIND = { property: 'prop', getter: 'prop', setter: 'prop', 'enum member': 'member', method: 'method', function: 'fn', 'local function': 'fn',
  var: 'var', let: 'var', 'local var': 'var', parameter: 'var', const: 'const', class: 'class', interface: 'type', type: 'type', 'type parameter': 'type',
  enum: 'enum', module: 'module', alias: 'module', keyword: 'kw', script: 'file', directory: 'folder', 'external module name': 'module' };
const CMP_PATH = new Set(['script', 'directory', 'external module name']);                // what may stand in the path of an import
const CMP_FAM = { prop: 'f', member: 'f', method: 'm', fn: 'm', class: 't', type: 't', enum: 't', module: 't' };
const cmpW = /[\w$Ѐ-ӿ]/, cmpHead = /[A-Za-z_$Ѐ-ӿ]/, cmpRe = /[A-Za-z_$Ѐ-ӿ][\w$Ѐ-ӿ]*/g;
const CMP_BLOCK = ['pal', 'peek', 'pkOver', 'df', 'rv', 'cm', 'rq', 'gitView', 'lh', 'ses', 'wPop'];   // a window over the code: no box

function cmpBuild(text, at) {                                                             // names of 3+ characters → the lines they stand on, sorted by lower case
  let a = 0, b = text.length, ln = 0;
  if (text.length > CMP_BIG * 8) {                                                        // a long file: only the window of ±2000 lines around the caret
    let n = 0, p = -1; while (n < CMP_BIG && (p = text.indexOf('\n', p + 1)) >= 0) n++;
    if (n >= CMP_BIG) {
      a = at; for (let k = 0; k <= CMP_WIN && a > 0; k++) a = text.lastIndexOf('\n', a - 1); a = Math.max(0, a + 1);
      b = at; for (let k = 0; k < CMP_WIN && b >= 0 && b < text.length; k++) b = text.indexOf('\n', b + 1); if (b < 0) b = text.length;
      for (let q = text.indexOf('\n'); q >= 0 && q < a; q = text.indexOf('\n', q + 1)) ln++;
    }
  }
  const map = new Map(); let m, p = a; cmpRe.lastIndex = a;
  while ((m = cmpRe.exec(text)) && m.index < b) {
    const w = m[0]; if (w.length < 3 || (m.index <= at && at <= m.index + w.length)) continue;   // the word being typed is not a name yet
    for (let q = text.indexOf('\n', p); q >= 0 && q < m.index; q = text.indexOf('\n', p)) { ln++; p = q + 1; }
    const e = map.get(w); if (!e) map.set(w, { w, lw: w.toLowerCase(), lines: [ln] }); else if (e.lines[e.lines.length - 1] !== ln) e.lines.push(ln);
  }
  return [...map.values()].sort((x, y) => x.lw < y.lw ? -1 : x.lw > y.lw ? 1 : 0);
}
function cmpIndex(d) {                                                                    // the index of a tab: the open file's is rebuilt when the typing rests, another tab's when its text changed
  const live = d === cur, text = live ? ta.value : d.text; let e = CMP.idx.get(d);
  if (!e || (!live && e.text !== text)) { e = { text, list: cmpBuild(text, live ? ta.selectionStart : (d.sel ? d.sel[0] : 0)) }; CMP.idx.set(d, e); }
  return e.list;
}
function cmpRange(list, lp, f) {                                                          // every entry that starts with lp: a binary search, then a walk
  let lo = 0, hi = list.length; while (lo < hi) { const m = (lo + hi) >> 1; if (list[m].lw < lp) lo = m + 1; else hi = m; }
  for (let k = lo, n = 0; k < list.length && n < 3000 && list[k].lw.startsWith(lp); k++, n++) f(list[k]);
}
function cmpNear(lines, ln) { let lo = 0, hi = lines.length; while (lo < hi) { const m = (lo + hi) >> 1; if (lines[m] < ln) lo = m + 1; else hi = m; }
  return Math.min(lo < lines.length ? lines[lo] - ln : 1e9, lo > 0 ? ln - lines[lo - 1] : 1e9); }
const cmpL = /\p{L}/u, cmpUp = /\p{Lu}/u, cmpLow = /\p{Ll}/u;
function cmpHump(w, i) {                                                                  // a word begins at w[i], i > 0: MAX_Size, someType, HTMLElement
  const c = w[i], p = w[i - 1]; if (!cmpL.test(c) || !cmpL.test(p)) return cmpL.test(c);
  return cmpUp.test(c) && (cmpLow.test(p) || (cmpUp.test(p) && i + 1 < w.length && cmpLow.test(w[i + 1])));
}
function cmpRank(w, lp) {                                                                 // where the typed part stands: g 0 — at the start, 1 — at a word inside, 2 — anywhere, -1 — nowhere; `nameRank` in tsserver.go is the same rule
  const lw = w.toLowerCase(), at = lw.indexOf(lp); if (at <= 0) return { g: at, at };
  for (let i = at; i >= 0; i = lw.indexOf(lp, i + 1)) if (cmpHump(w, i)) return { g: 1, at: i };
  return { g: 2, at };
}
function cmpCandidates(pre, ln, skip, max = CMP_MAX, have = [], mid = false) {            // the sources in order: this file, then the other tabs; with `mid` and room left, the names with `pre` inside
  const lp = pre.toLowerCase(), seen = new Set([pre, skip, ...have]), out = [];
  const take = (arr, src) => { for (const c of arr) { if (out.length >= max) return; if (!seen.has(c.w)) { seen.add(c.w); out.push({ w: c.w, src, g: 0, at: 0 }); } } };
  const mine = []; cmpRange(cmpIndex(cur), lp, e => mine.push({ w: e.w, k: (e.w.startsWith(pre) ? 0 : 1e9) + cmpNear(e.lines, ln) }));
  take(mine.sort((x, y) => x.k - y.k || (x.w < y.w ? -1 : 1)), '');
  for (const d of order) {
    if (out.length >= max) break; if (d === cur) continue;
    const got = []; cmpRange(cmpIndex(d), lp, e => got.push({ w: e.w, k: e.w.startsWith(pre) ? 0 : 1 })); take(got.sort((x, y) => x.k - y.k), base(d.path));
  }
  if (!mid || out.length >= max) return out;
  const more = [], look = (d, src) => { for (const e of cmpIndex(d)) { if (!e.lw.includes(lp) || seen.has(e.w)) continue; const r = cmpRank(e.w, lp); if (r.g > 0) { seen.add(e.w); more.push({ w: e.w, src, g: r.g, at: r.at, k: src ? 1e9 : cmpNear(e.lines, ln) }); } } };
  look(cur, ''); for (const d of order) { if (out.length + more.length >= max) break; if (d !== cur) look(d, base(d.path)); }   // a file is always looked through: its list goes by the alphabet, not by rank
  return out.concat(more.sort((x, y) => x.g - y.g || x.k - y.k)).slice(0, max);
}
function cmpInCode(l, col, st, lg) { return scan(l.slice(0, col), lg, st).end === 0; }       // the line up to the caret: false inside a comment or a string
function cmpClose(keep) { if (keep !== true) { CMP.want = CMP.ts = null; clearTimeout(CMP.qt); } if (CMP.raf) { cancelAnimationFrame(CMP.raf); CMP.raf = 0; } if (!CMP.open) return; CMP.open = CMP.old = false; CMP.items = []; if (CMP.el) CMP.el.classList.remove('on'); }
function cmpBlocked() { if (CMP.off || !cur || sess || document.activeElement !== ta) return true; for (const id of CMP_BLOCK) { const e = $(id); if (e && !e.hidden) return true; } return false; }
function cmpDot(v, a) {                                                                   // a member of something: `a.b`, `a?.b`, `a!.b`; `a.#b`; not `1.`, not a spread
  if (v[a - 1] !== '.' || v[a - 2] === '.') return false;
  let b = a - 1; while (b > 0 && cmpW.test(v[b - 1])) b--; return !/\d/.test(v[b]);
}
const cmpNames = /^[\s\w$,Ѐ-ӿ]*$/, cmpImpOpen = /^\s*import\b[^'"`{}]*\{[\s\w$,Ѐ-ӿ]*$/, cmpImpFrom = /^[\s\w$,Ѐ-ӿ]*\}\s*from\b/;
function cmpInImport(v, a, ln) {                                                          // in the braces of an `import {`, its line or up to 40 above through lines of names only
  for (let k = ln; k >= 0 && k >= ln - 40; k--) { const t = k === ln ? v.slice(starts[k], a) : lineText(k, v); if (cmpImpOpen.test(t)) return true; if (!cmpNames.test(t)) return false; }
  return false;
}
const cmpPathAt = /^(?:.*;)?\s*(?:(?:import|export)\b[^'"`;()=]*\bfrom|[\s\w$,Ѐ-ӿ]*\}\s*from|import)\s*$|(?:^|[^\w$.Ѐ-ӿ])(?:import|require)\s*\(\s*$/;
function cmpPath(v, s, ln) {                                                              // the caret is in the path of an import: where its part starts (after the last `/` or the quote) and the quote, or null
  const t = v.slice(starts[ln], s), q = Math.max(t.lastIndexOf("'"), t.lastIndexOf('"')), i = t.lastIndexOf('/') + 1;
  if (q < 0 || !cmpPathAt.test(t.slice(0, q)) || !cmpInCode(t, q, states[ln], lang)) return null;
  const a = Math.max(q + 1, i), part = t.slice(a);
  return (part ? /^\.+$/.test(part) : a === q + 1) ? null : { a: starts[ln] + a, q: t[q] };                 // nothing but the quote, `.` or `..`: not asked
}
function cmpPathEnd(v, s, q, n) {                                                         // where `n` parts of the path end: a `/` or the closing quote; no closing quote on the line — the caret
  const e = v.indexOf('\n', s), t = v.slice(s, e < 0 ? v.length : e); if (t.split(q).length % 2) return s;   // an even number of quotes after the caret: they belong to other strings
  const end = t.indexOf(q); let i = -1; while (n-- > 0) { i = t.indexOf('/', i + 1); if (i < 0 || i > end) return s + end; }
  return s + i;
}
function cmpWhy(v, a, s, ln, imp) {                                                       // why the service is asked here, not after a dot: in braces, or a word of 2+
  let j = a; while (j > starts[ln] && (v[j - 1] === ' ' || v[j - 1] === '\t')) j--;
  if (imp && (j === starts[ln] || v[j - 1] === ',')) return 'brace';
  if (j > starts[ln] && (v[j - 1] === '{' || v[j - 1] === ',')) { let n = 0; for (let k = starts[ln]; k < j; k++) { const c = v.charCodeAt(k); if (c === 123) n++; else if (c === 125) n--; } if (n > 0) return 'brace'; }
  return s - a >= 2 ? 'word' : '';
}
function cmpFrom(src) {                                                                    // where an auto-import comes from, short: the module's last part, or the package
  const s = src.replace(/\\/g, '/').replace(/(\.d)?\.[mc]?[jt]sx?$/, '').replace(/\/index$/, '');
  return (/^[./]|^[A-Za-z]:/.test(s) ? s.slice(s.lastIndexOf('/') + 1) : s).slice(0, 24);
}
function cmpUpdate() {                                                                    // after an input or an answer: the word before the caret, and the box for it or none
  const s = ta.selectionStart; if (ta.selectionEnd !== s || cmpBlocked()) return cmpClose();
  const v = ta.value; let a = s; while (a > 0 && s - a < 64 && cmpW.test(v[a - 1])) a--;
  const ln = lineAt(s), col = s - starts[ln], js = !!cur.path && CMP_TS.test(cur.path), go = !!cur.path && CMP_GO.test(cur.path); if (js && v[a - 1] === '#' && v[a - 2] === '.') a--;   // `this.#name`: the service's name has the `#`
  if (col > LONG) return cmpClose();
  const code = cmpInCode(v.slice(starts[ln], s), col, states[ln], lang), inPath = !code && js ? cmpPath(v, s, ln) : null; if (inPath) a = inPath.a;
  if (a === s) CMP.shut = -1; else if ((!inPath && v[a] !== '#' && !cmpHead.test(v[a])) || CMP.shut === a) return cmpClose();
  if (!code && !inPath) return cmpClose();
  const ts = (js || go) && !(Date.now() - (CMP.none.get(cur.path) || 0) < 30000), dot = (js || ts) && !inPath && cmpDot(v, a);   // .go with no gopls: a dot is as in any other language, the words of the file
  const imp = ts && js && !dot && !inPath && cmpInImport(v, a, ln), why = dot || inPath ? ts : ts ? cmpWhy(v, a, s, ln, imp) : s - a >= 2; if (!why) return cmpClose();
  let z = s; if (inPath) z = cmpPathEnd(v, s, inPath.q, 1); else while (z < v.length && z - s < 64 && cmpW.test(v[z])) z++;
  const pre = v.slice(a, s), lp = pre.toLowerCase(), word = v.slice(a, z), got = []; let asks = false, known = false;
  const free = !dot && !imp && !inPath, mid = !inPath && (!free || lp.length >= 3);                   // plain code: a name by its middle only from three letters; a path by the start alone
  if (ts) {                                                                               // the service's names for this place, if an answer fits; else a request in 60 ms
    const key = cur.path + '\n' + a + '\n' + v.slice(starts[ln], a), r = CMP.ts; CMP.want = { d: cur, key, s, pre, ln, col, cut: inPath ? cmpPathEnd(v, s, inPath.q, Infinity) : s };
    const fit = r && r.key === key && lp.startsWith(r.lp);
    if (fit) for (const x of r.items) {
      if (x.name === word) { known = true; continue; } if ((dot && x.kind === 'warning') || (inPath && !CMP_PATH.has(x.kind))) continue;
      const { g, at } = cmpRank(x.name, lp); if (g === 0 || (g > 0 && mid)) got.push({ w: x.name, g, at, k: CMP_KIND[x.kind] || '', from: x.source ? cmpFrom(x.source) : '', ts: x });
    }
    got.sort((x, y) => x.g - y.g || (x.ts.sort < y.ts.sort ? -1 : x.ts.sort > y.ts.sort ? 1 : x.w < y.w ? -1 : x.w > y.w ? 1 : 0));
    if (!fit || ((go || r.items.length >= 50) && lp.length > r.lp.length)) {   // gopls leaves out part of what is not imported yet: asked with every letter
      asks = true; clearTimeout(CMP.qt); CMP.qt = setTimeout(cmpAsk, 60); }
  }
  const only = dot || inPath || (imp && cmpImpFrom.test(v.slice(s, s + 4000)));                      // the service's names alone; tsserver's own `warning` is a word of the file
  const max = ts ? CMP_ALL : CMP_MAX, items = (s - a >= 2 && !only ? got.concat(cmpCandidates(pre, ln, word, max, got.map(x => x.w), mid && !ts)).sort((x, y) => x.g - y.g) : got).slice(0, max);
  const inner = items.length > 0 && items[0].g > 0;                                       // no name starts so, only the middles
  if (inner && !known) cmpRange(cmpIndex(cur), word.toLowerCase(), e => { if (e.w === word) known = true; });
  if (inner && free && known) return cmpClose(true);                                      // the name is complete: Tab, Enter and the arrows are not for the box
  if (!items.length) { if (dot && asks && CMP.open && CMP.a === a) { CMP.old = true; return; } return cmpClose(true); }   // the answer replaces the rows or closes the box
  const again = CMP.open && CMP.a === a, was = again && CMP.moved && CMP.items[CMP.i] ? CMP.items[CMP.i].w : null, k = was == null ? -1 : items.findIndex(x => x.w === was);
  if (k < 0) CMP.moved = false; if (!again) CMP.top = 0;                                  // the row picked with the arrows is gone: the first one, not picked
  CMP.items = items; CMP.q = inPath ? inPath.q : ''; CMP.a = a; CMP.pre = pre; CMP.i = Math.max(0, k); CMP.soft = inner && (free || known); CMP.open = true; CMP.old = false; CMP.ln = ln;
  if (!CMP.raf) CMP.raf = requestAnimationFrame(cmpPaint);
}
function cmpAsk() {                                                                       // 60 ms after the last keystroke: one request for the place, or one more after the one in flight
  const w = CMP.want; if (!w || w.d !== cur || ta.selectionStart !== w.s) return;
  if (CMP.fly) { CMP.again = true; return; }
  clearTimeout(CMP.qt); CMP.fly = true; CMP.again = false; const q = { d: w.d, key: w.key, lp: w.pre.toLowerCase() };
  const v = ta.value, text = w.cut > w.s && v.slice(w.s, w.cut).includes('/') ? v.slice(0, w.s) + v.slice(w.cut) : v;   // `./su|x/deep`: the service looks in the folder of the whole path, so it gets the path up to the caret
  call('complete', { path: w.d.path, text, line: w.ln + 1, col: w.col + 1, prefix: w.pre }).then(r => cmpGot(q, r), () => cmpGot(q, null));
}
function cmpGot(q, r) {                                                                    // an answer: kept only for the place it was asked about, while the caret is still there
  CMP.fly = false;
  if (r && r.ok && r.state === 'none') CMP.none.set(q.d.path, Date.now());
  const w = CMP.want;
  if (w && w.d === q.d && w.d === cur && w.key === q.key && w.pre.toLowerCase().startsWith(q.lp) && ta.selectionStart === w.s) {
    const st = r && r.ok ? r.state : 'none', more = st === 'starting' || (st === 'busy' && ++CMP.bad < 3);
    if (st === 'ready') { CMP.bad = 0; CMP.ts = { key: q.key, lp: q.lp, items: r.items || [] }; cmpUpdate(); }
    else if (st === 'none' && r && r.ok && CMP_GO.test(q.d.path)) cmpUpdate();            // no gopls: the box of this very letter from the words of the file
    else { if (more) { clearTimeout(CMP.qt); CMP.qt = setTimeout(cmpAsk, 400); }           // starting or busy (late or failed): asked again soon, after three busy in a row only with the next letter
      if (CMP.old && !(more && st === 'busy')) cmpClose(true); }
  }
  if (CMP.again) { CMP.again = false; cmpAsk(); }
}
function cmpPaint() {                                                                     // in the frame: the rows, and the place under the word (above it at the bottom)
  CMP.raf = 0; if (!CMP.open) return;
  let el = CMP.el; if (!el) { el = CMP.el = document.createElement('div'); el.id = 'cmp'; el.setAttribute('role', 'listbox'); document.body.appendChild(el);
    el.addEventListener('mousedown', e => { e.preventDefault(); const r = e.target.closest('.cp-i'); if (r) { CMP.i = +r.dataset.i; cmpAccept(); } }); }
  const fk = CHW + ':' + LH; if (CMP.fkey !== fk) { CMP.fkey = fk; const cs = getComputedStyle(hl); for (const p of ['fontFamily', 'fontSize', 'fontWeight', 'letterSpacing', 'textTransform']) el.style[p] = cs[p]; el.style.setProperty('--ch', Math.round(LH * .92) + 'px'); }
  const n = CMP.pre.length, N = CMP.items.length;                                         // 8 rows at a time: the window follows the picked one
  CMP.top = Math.max(0, Math.min(CMP.i < CMP.top ? CMP.i : CMP.i >= CMP.top + CMP_MAX ? CMP.i - CMP_MAX + 1 : CMP.top, N - CMP_MAX));
  el.innerHTML = CMP.items.slice(CMP.top, CMP.top + CMP_MAX).map((c, j) => { const i = CMP.top + j, tag = c.k || c.from ? `<em data-k="${CMP_FAM[c.k] || ''}">${c.from ? `<i>${esc(c.from)}</i>` : ''}${c.k}</em>` : c.src ? `<em>${esc(c.src)}</em>` : '';
    return `<div class="cp-i${i === CMP.i ? ' on' : ''}" data-i="${i}"><span>${esc(c.w.slice(0, c.at))}<b>${esc(c.w.slice(c.at, c.at + n))}</b>${esc(c.w.slice(c.at + n))}</span>${tag}</div>`; }).join('');
  const v = ta.value, ln = CMP.ln, r = edBody.getBoundingClientRect(), x0 = r.left + GUT + 16 + colX(lineText(ln, v), CMP.a - starts[ln]) - edBody.scrollLeft - 14, y0 = r.top + rowOf(ln) * LH - edBody.scrollTop;
  if (y0 + LH < r.top || y0 > r.bottom) return cmpClose();
  const h = el.offsetHeight, w = el.offsetWidth, y = y0 + LH + 4 + h > innerHeight - 6 ? y0 - h - 4 : y0 + LH + 4, x = Math.max(6, Math.min(x0, innerWidth - w - 6));
  el.style.transform = `translate(${Math.round(x)}px, ${Math.round(y)}px)`; el.classList.toggle('up', y < y0); el.classList.add('on');
}
function cmpAccept() {                                                                    // the picked name instead of the typed part: one step of undo
  const c = CMP.items[CMP.i], s = ta.selectionStart, a = CMP.a, d = cur; cmpClose(); if (!c || !d) return;
  const v0 = ta.value, ln = lineAt(s), col = s - starts[ln];
  const was = d.hist[d.hist.length - 1]; if (was) was.lock = true;
  CMP.busy = true; ta.setSelectionRange(a, CMP.q ? cmpPathEnd(v0, s, CMP.q, c.w.split('/').length) : s); insert(c.w); CMP.busy = false;
  const h = d.hist[d.hist.length - 1], at = a + c.w.length; ta.setSelectionRange(at, at); if (h) { h.s0 = [s, s]; h.s1 = [at, at]; h.lock = true; }
  if (c.ts && c.ts.hasAction && h && !CMP.q) cmpImport(d, c.ts, v0, a, s, ln, col, h);
}
function cmpImport(d, x, v0, a, s, ln, col, h) {                                          // the import line of a name from another module: into the name's step of undo, or left out after 1.5 s
  const after = ta.value; let late = false; const tm = setTimeout(() => { late = true; }, 1500);
  call('completeApply', { path: d.path, text: v0, line: ln + 1, col: col + 1, name: x.name, source: x.source || '', data: x.data }).then(r => {
    clearTimeout(tm); if (late || !r || !r.ok || !r.edits || !r.edits.length || cur !== d || ta.value !== after || d.hist[d.hist.length - 1] !== h) return;
    const ls = [0]; for (let i = v0.indexOf('\n'); i >= 0; i = v0.indexOf('\n', i + 1)) ls.push(i + 1);
    const off = (l, c) => Math.min(v0.length, (l - 1 < ls.length ? ls[l - 1] : v0.length) + c - 1), ch = [{ p: a, q: s, t: x.name, me: true }];
    for (const e of r.edits) { const p = off(e.line, e.col), q = off(e.endLine, e.endCol); if (q < p || (p < s && q > a)) return; ch.push({ p, q, t: e.text }); }
    ch.sort((u, w) => w.p - u.p || (u.me ? -1 : 1)); let w = v0, at = a + x.name.length;   // the edits are for the text before the name: from the end, the name with them
    for (const k of ch) { w = w.slice(0, k.p) + k.t + w.slice(k.q); if (!k.me && k.q <= a) at += k.t.length - (k.q - k.p); }
    CMP.busy = true; swapText(w, () => [at, at], [s, s]); CMP.busy = false;
    const op = d.hist[d.hist.length - 1]; if (!op || op === h || d.hist[d.hist.length - 2] !== h) return;
    let p = 0, q = 0; const m = Math.min(v0.length, w.length);                              // the name's step and the import's become one: v0 → w
    while (p < m && v0.charCodeAt(p) === w.charCodeAt(p)) p++;
    while (q < m - p && v0.charCodeAt(v0.length - 1 - q) === w.charCodeAt(w.length - 1 - q)) q++;
    d.hist.splice(-2, 1); op.p = p; op.del = v0.slice(p, v0.length - q); op.ins = w.slice(p, w.length - q); op.s0 = [s, s]; op.s1 = [at, at];
  }, () => clearTimeout(tm));
}
function cmpKey(e) {                                                                      // before every other handler, and only while the box is open
  if (!CMP.open || e.isComposing) return;
  const k = e.key, plain = !e.metaKey && !e.ctrlKey && !e.altKey && !e.shiftKey;
  if (CMP.old && (k === 'Tab' || k === 'Enter')) return cmpClose();                       // the rows are not for what is typed: the key works as with no box
  if (CMP.soft && !CMP.moved && plain && k === 'Enter') return cmpClose();                // only names by the middle and none picked: Enter ends the line, Tab and a click insert
  if (plain && (k === 'ArrowDown' || k === 'ArrowUp')) { const n = CMP.items.length; CMP.i = (CMP.i + (k === 'ArrowDown' ? 1 : n - 1)) % n; CMP.moved = true; if (!CMP.raf) CMP.raf = requestAnimationFrame(cmpPaint); }
  else if (plain && (k === 'Tab' || k === 'Enter')) cmpAccept();
  else if (plain && k === 'Escape') { CMP.shut = CMP.a; cmpClose(); }
  else { if (CMP.q && k === CMP.q) return cmpClose();                                    // the closing quote ends the path; typed over a pair it gives no input
    if (!(k.length === 1 && !e.metaKey && !e.ctrlKey && !e.altKey) && !/^(Shift|Alt|Meta|Control|CapsLock|Backspace|Process|Dead)$/.test(k)) cmpClose(); return; }   // a character or Backspace: the input that follows decides
  e.preventDefault(); e.stopImmediatePropagation();
}
addEventListener('keydown', cmpKey, true);
ta.addEventListener('input', e => {
  clearTimeout(CMP.t); CMP.t = setTimeout(() => { const d = cur, x = d && CMP.idx.get(d); if (x && x.text !== ta.value) CMP.idx.set(d, { text: ta.value, list: cmpBuild(ta.value, ta.selectionStart) }); }, 350);   // 350 ms of quiet: the open file's index again, if it has one
  if (CMP.busy || e.isComposing || (e.inputType !== 'insertText' && e.inputType !== 'deleteContentBackward')) return cmpClose();
  CMP.bad = 0; cmpUpdate();
});
ta.addEventListener('blur', () => { if (!CMP.busy) cmpClose(); });
ta.addEventListener('mousedown', cmpClose);
edBody.addEventListener('scroll', () => { if (CMP.open && !CMP.raf) CMP.raf = requestAnimationFrame(cmpPaint); }, { passive: true });
addEventListener('resize', cmpClose);
