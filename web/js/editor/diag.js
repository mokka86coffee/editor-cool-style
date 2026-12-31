// F15 · what TypeScript (gopls for .go, the same `src: 'ts'`) and ESLint say about the file, asked only after a save (op `diag`, diag.go; ESLint through live/eslint-host.js).
// The request names the saved file by its mtime and the server reads it from the disk; the text goes only when the file there is another by then (Р68).
// Each document keeps its own set (d.dg): {text: the saved text asked about, mtime: of that save, ts, lint: the answers, by: line → items, edit: the first line
// changed since, -1 when none, at: when the answers came}. Р2 (owner, 2026-12-18): no message text in the line and no dot on the edge (D158,
// D163 cancelled): the place itself is marked through the shared spotPaint (spots.js, `SPOT_SRC.dg.list`), an error red, a warning yellow;
// no column — the whole line; a message over several lines marks each of them (`dgIndex` puts it on every line, the rest whole). The count
// and the text on hover are diag-show.js: it asks here (`dgList`, `dgHit`) and collects nothing itself. Only lines in view, from `draw()` (view.js asks `spotsFor`): nothing is measured per key.
// After an edit the changed line and every line below it lose their marks (Live has no way to move them with their lines) until the next
// save; a file written over from outside loses them the same way, from the first line that differs. Typing costs one `lineAt` in `beforeinput`; the mouse costs a map lookup and one column on its line.
const DG_EXT = /\.(ts|tsx|js|jsx|mts|cts|mjs|cjs|go)$/i, DG_SRC = ['ts', 'lint'], DG_RANK = { error: 2, warn: 1 };

function dgSaved(d, text) {                                                               // save() (docs.js), when the server has the text
  if (!DG_EXT.test(d.path)) return;
  const o = d.dg, keep = src => (o && o[src] || []).filter(m => o.edit < 0 || m.line - 1 < o.edit);   // what was in view stays until its answer comes
  d.dg = { text, mtime: d.mtime, ts: keep('ts'), lint: keep('lint'), edit: -1, at: o ? o.at : 0, by: null, show: d === cur, left: DG_SRC.length, t0: performance.now(),
    put: o && d.dirty ? o.put : null, past: false,                                         // put: names a click has imported since (diPick), the saved text may be without them yet; past: the formatter of a newer save has said its own places (fmtAsk)
    got: [], had: !!o && !!(o.by || o.had && o.got.length < DG_SRC.length) };              // left: sources that have not answered; got: those with a fresh answer; show: he saved the file he looks at; had: there were errors before this save, or nobody has said yet that they are gone
  if (typeof dgMark === 'function') dgMark(d.dg);                                          // diag-show.js: where he is now
  dgIndex(d.dg); if (d === cur) queueDraw();
  for (const src of DG_SRC) dgAsk(d, d.dg, src, 0);
}
const dgCame = (d, dg) => { if (d.dg === dg && !--dg.left && typeof dgShowFresh === 'function') dgShowFresh(d, dg); };   // the last word of a source, whatever it is; after the second one — the show (diag-show.js)
function dgAsk(d, dg, src, tries, full) {                                                  // full: with the text, not by the mtime of the save
  call('diag', full ? { path: d.path, text: dg.text, src } : { path: d.path, mtime: dg.mtime, src }).then(r => {
    if (d.dg !== dg) return;                                                               // a later save asks again
    if (!full && r.mtime !== dg.mtime) return dgAsk(d, dg, src, tries, true);              // the answer is not about the saved text: written over since, or a server that does not read the file
    if (r.state === 'starting' && tries < 3) { setTimeout(() => d.dg === dg && dgAsk(d, dg, src, tries + 1, full), 1500); return; }
    if (r.state === 'busy') return dgCame(d, dg);                                                        // no news: what is shown stays
    if (r.state !== 'starting' && r.state !== 'stale' && !r.err) dg.got.push(src);         // it has read the saved text: an empty list means no errors
    if (src === 'ts' && r.state === 'ready' && !dg.past) { if (r.more) dgPlaces(d, dg, full); else if (!r.askCut) diKeep(d.path); }   // more: some names are missing, where they can come from is a longer search, the errors do not wait for it
    dg[src] = r.items || []; dg.at = performance.now(); dgIndex(dg);
    if (d === cur) queueDraw();
    dgCame(d, dg);
  }).catch(() => dgCame(d, dg));
}
function dgPlaces(d, dg, full) {                                                            // the places to import the missing names from (diag-import.js), into the open window too; the errors are on the screen by now
  call('diag', full ? { path: d.path, text: dg.text, src: 'imports' } : { path: d.path, mtime: dg.mtime, src: 'imports' }).then(r => {
    if (d.dg !== dg || dg.past) return;                                                    // a later save asks for its own, or its formatter has just told them
    if (!full && r.mtime !== dg.mtime) return dgPlaces(d, dg, true);
    if (r.state !== 'ready' || r.askCut && (FIX_ASK.get(d.path) || []).length) return;     // askCut: there was no time for all, what the save gave is better
    if (diKeep(d.path, dg.put && r.ask ? r.ask.filter(a => !dg.put.has(a.name)) : r.ask) && d === cur) dgGrow();
  }).catch(() => {});                                                                      // no answer: the errors stay as they are
}
const dgText = m => m.msg.replace(/\s*\n\s*/g, ' ');
function dgIndex(dg) {                                                                     // by: line → its messages, the heaviest first; all: each message once, by line, weight, column
  const by = new Map(), all = [], put = (n, m) => { if (!by.has(n)) by.set(n, []); by.get(n).push(m); };
  const broken = (dg.ts || []).some(m => /^1\d{3}$/.test(m.code));                         // TypeScript cannot parse the file: the same from ESLint («Parsing error», no rule) is not said twice
  for (const src of DG_SRC) for (const m of dg[src] || []) {
    if (broken && src === 'lint' && !m.code && /^Parsing error:/.test(m.msg)) continue;
    m.short = typeof dgShort === 'function' ? dgShort(m) : esc(dgText(m));                 // html (diag-short.js)
    put(m.line, m); all.push(m);
    for (let n = m.line + 1; n <= m.endLine; n++) put(n, Object.assign({}, m, { line: n, col: 0, from: m }));   // over several lines: the rest marked whole
  }
  const heavy = (a, b) => DG_RANK[b.sev] - DG_RANK[a.sev] || a.col - b.col, seen = new Set();
  for (const list of by.values()) list.sort(heavy);
  dg.all = all.sort((a, b) => a.line - b.line || heavy(a, b)).filter(m => { const k = m.line + ' ' + m.col + ' ' + m.short; return !seen.has(k) && seen.add(k); });   // the same phrase twice at one place (TypeScript and ESLint) is one
  dg.by = by.size ? by : null;
}
function dgFreshList(dg) {                                                                 // of the fresh answers only: a source that did not answer keeps its errors of the save before in the code, not here
  if (dg.got.length === DG_SRC.length) return dgList(dg);
  const f = {}; for (const src of dg.got) f[src] = dg[src];
  dgIndex(f); return f.all;
}
function dgList(dg) {                                                                      // the messages an edit has not taken away; the same array until the answers or the edit change
  if (!dg || !dg.by) return [];
  const w = dg.list; if (w && w.by === dg.by && w.edit === dg.edit) return w.items;
  dg.list = { by: dg.by, edit: dg.edit, items: dg.edit < 0 ? dg.all : dg.all.filter(m => dgShown(dg, m.line)) };
  return dg.list.items;
}

ta.addEventListener('beforeinput', e => {                                                  // the cheap mark: the first line this edit touches
  const dg = cur && cur.dg; if (!dg || !dg.by) return;
  const back = e.inputType === 'deleteContentBackward' && ta.selectionStart === ta.selectionEnd, ln = lineAt(Math.max(0, ta.selectionStart - (back ? 1 : 0)));
  if (dg.edit < 0 || ln < dg.edit) dg.edit = ln;
});

let dgCurLn = -1, dgDraw = null;                                                           // the caret's line; dgDraw: what this draw() paints
function dgDiff(v, t) {                                                                    // v: the text of the field, t: the text asked about; the first line that differs
  let k = 0; const n = Math.min(v.length, t.length); while (k < n && v.charCodeAt(k) === t.charCodeAt(k)) k++;
  return lineAt(Math.max(0, k - 1));
}
function dgFor(d, ln) {                                                                    // from draw(): the lines with messages, or null; ln: the caret's line
  dgCurLn = ln; dgDraw = null; const dg = d && d.dg; if (!dg || !dg.by) return null;
  if (!d.dirty) {                                                                          // the text of the file: asked about, or another one from the disk (onDiskChange). of, cut: the text compared last and what came of it, so a draw costs two comparisons
    if (dg.of !== d.saved || dg.edit !== dg.cut) { dg.of = d.saved; dg.edit = dg.cut = d.saved === dg.text ? -1 : dgDiff(d.saved, dg.text); }   // edit is another one: typed and undone back
  } else if (dg.edit < 0 && ta.value !== dg.text) dg.edit = dgDiff(ta.value, dg.text);     // changed without typing (undo): once
  return (dgDraw = dg);
}
SPOT_SRC.dg = { list: n => dgDraw && dgShown(dgDraw, n) ? dgDraw.by.get(n) : null };       // the place, through spotPaint (spots.js)

const dgShown = (dg, line) => dg.by.has(line) && !(dg.edit >= 0 && line - 1 >= dg.edit);   // line from 1: has messages, not hidden by an edit
const dgLine = i => { const v = ta.value; return i >= nLines ? '' : v.slice(starts[i], i + 1 < nLines ? starts[i + 1] - 1 : v.length); };
const dgSpan = (m, l) => { const a = Math.max(0, m.col - 1); return [a, m.endLine > m.line ? l.length : Math.max(a + 1, (m.endCol || m.col + 1) - 1)]; };   // as spotPaint marks it
function dgPlace(m, l) {                                                                   // the text of the place on line l, [from, to), or null: an empty line, a place behind the end of the line — nothing to point at
  let [a, b] = m.col > 0 ? dgSpan(m, l) : [l.search(/\S|$/), l.trimEnd().length]; b = Math.min(b, l.length);
  return a < b ? [a, b] : null;
}
function dgHit(at) {                                                                       // the message under the mouse (at: spotHover, spots.js), or null: a map lookup and one column
  const dg = cur && cur.dg; if (!at || !dg || !dg.by || !dgShown(dg, at.line + 1)) return null;
  const c = at.colAt(), l = dgLine(at.line); let hit = null;
  for (const m of dg.by.get(at.line + 1)) {
    const p = dgPlace(m, l); if (!p || c < p[0] || c >= p[1]) continue;                    // right of the text colAt() gives its length: no place reaches it
    if (m.col > 0) return m; hit = hit || m;                                               // no column: the whole line is the place
  }
  return hit;
}
const DG_MOD = new Set(['Shift', 'Control', 'Alt', 'Meta', 'CapsLock']);                   // a key that alone changes nothing on the screen
