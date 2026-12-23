// F15 · what TypeScript and ESLint say about the file, asked only after a save (op `diag`, diag.go; ESLint through live/eslint-host.js).
// The request names the saved file by its mtime and the server reads it from the disk; the text goes only when the file there is another by then (Р68).
// Each document keeps its own set (d.dg): {text: the saved text asked about, mtime: of that save, ts, lint: the answers, by: line → items, edit: the first line
// changed since, -1 when none, at: when the answers came}. Р2 (owner, 2026-12-18): no message text in the line and no dot on the edge (D158,
// D163 cancelled): the place itself is marked through the shared spotPaint (spots.js, `SPOT_SRC.dg.list`), an error red, a warning yellow;
// no column — the whole line; a message over several lines marks each of them (`dgIndex` puts it on every line, the rest whole). The text
// is in the bubble over the line (Р1, below). Only lines in view, from `draw()` (view.js asks `spotsFor`): nothing is measured per key.
// After an edit the changed line and every line below it lose their marks (Live has no way to move them with their lines) until the next
// save. Typing costs one `lineAt` in `beforeinput`; the mouse costs a map lookup and one column on its line.
const DG_EXT = /\.(ts|tsx|js|jsx|mts|cts|mjs|cjs)$/i, DG_SRC = ['ts', 'lint'], DG_RANK = { error: 2, warn: 1 };

function dgSaved(d, text) {                                                               // save() (docs.js), when the server has the text
  if (!DG_EXT.test(d.path)) return;
  const o = d.dg, keep = src => (o && o[src] || []).filter(m => o.edit < 0 || m.line - 1 < o.edit);   // what was in view stays until its answer comes
  d.dg = { text, mtime: d.mtime, ts: keep('ts'), lint: keep('lint'), edit: -1, at: o ? o.at : 0, by: null, pins: d === cur };   // pins: a bubble at every place till a key; not for a file in the background
  dgIndex(d.dg); if (d === cur) queueDraw();
  for (const src of DG_SRC) dgAsk(d, d.dg, src, 0);
}
function dgAsk(d, dg, src, tries, full) {                                                  // full: with the text, not by the mtime of the save
  call('diag', full ? { path: d.path, text: dg.text, src } : { path: d.path, mtime: dg.mtime, src }).then(r => {
    if (d.dg !== dg) return;                                                               // a later save asks again
    if (!full && r.mtime !== dg.mtime) return dgAsk(d, dg, src, tries, true);              // the answer is not about the saved text: written over since, or a server that does not read the file
    if (r.state === 'starting' && tries < 3) { setTimeout(() => d.dg === dg && dgAsk(d, dg, src, tries + 1, full), 1500); return; }
    if (r.state === 'busy') return;                                                        // no news: what is shown stays
    dg[src] = r.items || []; dg.at = performance.now(); dgIndex(dg);
    if (d === cur) queueDraw();
  }).catch(() => {});
}
function dgIndex(dg) {                                                                     // line → its messages, the heaviest first
  const by = new Map();
  const put = (n, m) => { if (!by.has(n)) by.set(n, []); by.get(n).push(m); };
  for (const src of DG_SRC) for (const m of dg[src] || []) {
    put(m.line, m);
    for (let n = m.line + 1; n <= m.endLine; n++) put(n, Object.assign({}, m, { line: n, col: 0, from: m }));   // over several lines: the rest marked whole
  }
  for (const list of by.values()) list.sort((a, b) => DG_RANK[b.sev] - DG_RANK[a.sev] || a.col - b.col);
  dg.by = by.size ? by : null;
}

ta.addEventListener('beforeinput', e => {                                                  // the cheap mark: the first line this edit touches
  const dg = cur && cur.dg; if (!dg || !dg.by) return;
  const back = e.inputType === 'deleteContentBackward' && ta.selectionStart === ta.selectionEnd, ln = lineAt(Math.max(0, ta.selectionStart - (back ? 1 : 0)));
  if (dg.edit < 0 || ln < dg.edit) dg.edit = ln;
});

let dgCurLn = -1, dgDraw = null;                                                           // the caret's line; dgDraw: what this draw() paints
function dgFor(d, ln) {                                                                    // from draw(): the lines with messages, or null; ln: the caret's line
  dgCurLn = ln; dgDraw = null; const dg = d && d.dg; if (!dg || !dg.by) return null;
  if (dg.edit >= 0 && !d.dirty && d.saved === dg.text) dg.edit = -1;                       // undone back to the text asked about
  else if (dg.edit < 0 && d.dirty && ta.value !== dg.text) {                               // changed without typing (undo, a reload): once
    const v = ta.value, t = dg.text; let k = 0; const n = Math.min(v.length, t.length); while (k < n && v.charCodeAt(k) === t.charCodeAt(k)) k++;
    dg.edit = lineAt(Math.max(0, k - 1));
  }
  return (dgDraw = dg);
}
const dgText = m => m.msg.replace(/\s*\n\s*/g, ' ');
SPOT_SRC.dg = { list: n => dgDraw && dgShown(dgDraw, n) ? dgDraw.by.get(n) : null };       // the place, through spotPaint (spots.js)

// The bubble over a line (Р1): the mouse over the marked place of a message (`dgHover` through the shared spotHover, once per frame) or the
// caret on its line (`dgTipSync`, after each draw) — all the line's messages, the tail at the place. It goes with a key, a blur, the mouse
// leaving, a scroll, a resize, another file or new answers: never stale text over the code. The bubble itself is spotTip (spots.js).
let dgTipOn = null;                                                                        // dgTipOn: {by, line, mouse, m}
const dgShown = (dg, line) => dg.by.has(line) && !(dg.edit >= 0 && line - 1 >= dg.edit);   // line from 1: has messages, not hidden by an edit
const dgLine = i => { const v = ta.value; return v.slice(starts[i], i + 1 < nLines ? starts[i + 1] - 1 : v.length); };
const dgSpan = (m, l) => { const a = Math.max(0, m.col - 1); return [a, m.endLine > m.line ? l.length : Math.max(a + 1, (m.endCol || m.col + 1) - 1)]; };   // as spotPaint marks it
function dgTipHide() { spotTip.hide(); dgTipOn = null; }
function dgTipAt(line, m, list) {                                                         // the bubble for a painted line (from 1): {at, sev, html}, or null
  const le = line - 1 >= hlTop ? hl.children[line - 1 - hlTop] : null; if (!le) return null;   // m: the message whose place the tail points at
  const lr = le.getBoundingClientRect(), l = dgLine(line - 1);
  let x = lr.left + Math.min(colX(l, l.length) / 2, 20 * CHW) + 4;                         // no column: the middle of the line's start
  if (m.col > 0) { const [a, b] = dgSpan(m, l); x = lr.left + (colX(l, Math.min(a, l.length)) + Math.max(colX(l, a) + CHW, colX(l, Math.min(b, l.length)))) / 2; }
  const html = [...new Set(list.map(dgText))].map(t => `<b></b>${esc(t)}`).join('<br>');
  return { at: { x, top: lr.top, bottom: lr.bottom }, sev: list[0].sev, html };
}
function dgTipShow(by, line, mouse, m) {                                                   // line from 1; m: the message whose place the tail points at
  const list = by.get(line); if (!list) return dgTipHide();
  m = m || list[0];
  if (dgTipOn && dgTipOn.by === by && dgTipOn.line === line && dgTipOn.mouse === mouse && dgTipOn.m === m && spotTip.shown()) return;
  const t = dgTipAt(line, m, list); if (!t) return dgTipHide();
  spotTip.show(t.at, t.sev, t.html, 'above');
  dgTipOn = { by, line, mouse, m };
}
function dgHover(at) {                                                                     // the mouse over a marked place: its line's messages in the bubble
  if (!at) { spotPins.mark(-1); if (dgTipOn && dgTipOn.mouse) { dgTipHide(); dgTipSync(); } return; }
  const dg = cur && cur.dg; if (!dg || !dg.by) { if (dgTipOn && dgTipOn.mouse) dgTipHide(); return; }
  let hit = null;
  if (dgShown(dg, at.line + 1)) {                                                          // the line under the mouse only: a map lookup and one column
    const c = at.colAt(), l = dgLine(at.line);
    for (const m of dg.by.get(at.line + 1)) {
      if (!(m.col > 0)) { hit = hit || m; continue; }                                      // no column: the whole line is the place
      const [a, b] = dgSpan(m, l); if (c >= a && c < b) { hit = m; break; }
    }
  }
  const pin = hit && dgPinLines && dgPinLines.has(at.line + 1); spotPins.mark(pin ? at.line + 1 : -1);
  if (pin) { if (dgTipOn && dgTipOn.mouse) dgTipHide(); }                                  // the place has its own bubble: that one brightens
  else if (hit) dgTipShow(dg.by, at.line + 1, true, hit);
  else if (dgTipOn && dgTipOn.mouse) { dgTipHide(); dgTipSync(); }
}
function dgTipSync() {                                                                     // after each draw: a stale bubble goes; the caret on a message's line shows it
  const dg = cur && cur.dg, by = dg && dg.by;
  if (dgTipOn && (!by || dgTipOn.by !== by || !dgShown(dg, dgTipOn.line) || dgTipOn.line - 1 < hlTop || dgTipOn.line - 1 >= hlTop + hl.children.length)) dgTipHide();
  if (dgTipOn && dgTipOn.mouse) return;
  if (by && document.activeElement === ta && dgShown(dg, dgCurLn + 1) && !(dgPinLines && dgPinLines.has(dgCurLn + 1))) dgTipShow(by, dgCurLn + 1, false); else dgTipHide();
}

// The bubbles after a save (owner, 2026-12-19, «при сохранении показываем все ошибки и предупреждения»): each place in view gets its own (spotPins),
// wherever the caret is, until a key (not a lone modifier, not the save itself), a click in the field, another save; a scroll or a resize hides
// them at once and they come back 150 ms after it stops; a blur keeps them (a commit saves with the focus away). Laid out again only when the
// answers, the edit line, the painted lines or the font change: on a plain draw (the caret blinking) one comparison.
let dgPinWas = null, dgPinLines = null, dgPinHold = 0, dgPinDoc = null;                  // dgPinWas: what they were laid out for; dgPinLines: lines with a bubble; dgPinDoc: the file of the last draw
const DG_MOD = new Set(['Shift', 'Control', 'Alt', 'Meta', 'CapsLock']);
function dgPinsDrop() { if (dgPinLines || spotPins.shown()) spotPins.hide(); dgPinLines = null; dgPinWas = null; }
function dgPinsOff() { if (cur && cur.dg && cur.dg.pins) { cur.dg.pins = false; dgPinsDrop(); queueDraw(); } }
function dgPinsSync() {                                                                   // another tab: the bubbles of the one left are gone for good (the git screen: gitToggle)
  if (dgPinDoc !== cur) { if (dgPinDoc && dgPinDoc.dg) dgPinDoc.dg.pins = false; dgPinDoc = cur; }
  const dg = cur && cur.dg; if (!dg || !dg.pins || !dg.by || dgPinHold) return dgPinsDrop();
  const w = dgPinWas, k = hl.children.length;
  if (w && w.dg === dg && w.by === dg.by && w.edit === dg.edit && w.top === hlTop && w.k === k && w.lh === LH && w.chw === CHW) return;
  dgPinWas = { dg, by: dg.by, edit: dg.edit, top: hlTop, k, lh: LH, chw: CHW };
  const f = spotPins.field(), seen = new Set(), items = [];
  for (let i = hlTop; i < hlTop + k; i++) {
    if (!dgShown(dg, i + 1)) continue;
    const list = dg.by.get(i + 1).filter(m => !seen.has(m.from || m)); if (!list.length) continue;   // over several lines: one bubble, at the first in view
    const t = dgTipAt(i + 1, list[0], list);
    if (!t || t.at.top < f.top - .5 || t.at.bottom > f.bottom + .5 || t.at.x < f.left || t.at.x > f.right) continue;
    for (const m of list) seen.add(m.from || m);
    t.line = i + 1; items.push(t);
  }
  const shown = items.length ? spotPins.show(items) : (spotPins.hide(), []);             // a place left out of a full column keeps the #dgTip on hover
  dgPinLines = shown.length ? new Set(shown) : null;
}
function dgPinsPause() {                                                                   // a scroll or a resize: hidden now, back once it stops
  dgTipHide(); const dg = cur && cur.dg; if (!dg || !dg.pins) return;
  dgPinsDrop(); clearTimeout(dgPinHold); dgPinHold = setTimeout(() => { dgPinHold = 0; queueDraw(); }, 150);
}
drawAfter.push(dgPinsSync, dgTipSync);
spotHover.push(dgHover);
ta.addEventListener('keydown', e => {
  if (dgTipOn && dgTipOn.mouse) dgTipHide();                                               // the caret's tip comes back with the next draw if still on a dot's line
  if (!DG_MOD.has(e.key) && !((e.metaKey || e.ctrlKey) && /^[sы]$/i.test(e.key))) dgPinsOff();
});
ta.addEventListener('mousedown', dgPinsOff);
ta.addEventListener('blur', dgTipHide);
edBody.addEventListener('scroll', dgPinsPause, { passive: true });
addEventListener('resize', dgPinsPause);
new ResizeObserver(() => { spotTip.reset(); dgPinsPause(); }).observe(edBody);           // the field's height, the whole-window code: as a resize, without the window's event
