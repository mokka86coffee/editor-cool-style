// F15 · what TypeScript and ESLint say about the file, asked only after a save (op `diag`, diag.go; ESLint through live/eslint-host.js).
// Each document keeps its own set (d.dg): {text: the saved text asked about, ts, lint: the answers, by: line → items, edit: the first line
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
  d.dg = { text, ts: keep('ts'), lint: keep('lint'), edit: -1, at: o ? o.at : 0, by: null };
  dgIndex(d.dg);
  for (const src of DG_SRC) dgAsk(d, d.dg, src, 0);
}
function dgAsk(d, dg, src, tries) {
  call('diag', { path: d.path, text: dg.text, src }).then(r => {
    if (d.dg !== dg) return;                                                               // a later save asks again
    if (r.state === 'starting' && tries < 3) { setTimeout(() => d.dg === dg && dgAsk(d, dg, src, tries + 1), 1500); return; }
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
    for (let n = m.line + 1; n <= m.endLine; n++) put(n, Object.assign({}, m, { line: n, col: 0 }));   // over several lines: the rest marked whole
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
let dgTipAt = null;                                                                        // dgTipAt: {by, line, mouse, m}
const dgShown = (dg, line) => dg.by.has(line) && !(dg.edit >= 0 && line - 1 >= dg.edit);   // line from 1: has messages, not hidden by an edit
const dgLine = i => { const v = ta.value; return v.slice(starts[i], i + 1 < nLines ? starts[i + 1] - 1 : v.length); };
const dgSpan = (m, l) => { const a = Math.max(0, m.col - 1); return [a, m.endLine > m.line ? l.length : Math.max(a + 1, (m.endCol || m.col + 1) - 1)]; };   // as spotPaint marks it
function dgTipHide() { spotTip.hide(); dgTipAt = null; }
function dgTipShow(by, line, mouse, m) {                                                   // line from 1; m: the message whose place the tail points at
  const list = by.get(line), le = line - 1 >= hlTop ? hl.children[line - 1 - hlTop] : null; if (!list || !le) return dgTipHide();
  m = m || list[0];
  if (dgTipAt && dgTipAt.by === by && dgTipAt.line === line && dgTipAt.mouse === mouse && dgTipAt.m === m && spotTip.shown()) return;
  const lr = le.getBoundingClientRect(), l = dgLine(line - 1);
  let x = lr.left + Math.min(colX(l, l.length) / 2, 20 * CHW) + 4;                         // no column: the middle of the line's start
  if (m.col > 0) { const [a, b] = dgSpan(m, l); x = lr.left + (colX(l, Math.min(a, l.length)) + Math.max(colX(l, a) + CHW, colX(l, Math.min(b, l.length)))) / 2; }
  const html = [...new Set(list.map(dgText))].map(t => `<b></b>${esc(t)}`).join('<br>');
  spotTip.show({ x, top: lr.top, bottom: lr.bottom }, list[0].sev, html, 'above');
  dgTipAt = { by, line, mouse, m };
}
function dgHover(at) {                                                                     // the mouse over a marked place: its line's messages in the bubble
  if (!at) { if (dgTipAt && dgTipAt.mouse) { dgTipHide(); dgTipSync(); } return; }
  const dg = cur && cur.dg; if (!dg || !dg.by) { if (dgTipAt && dgTipAt.mouse) dgTipHide(); return; }
  let hit = null;
  if (dgShown(dg, at.line + 1)) {                                                          // the line under the mouse only: a map lookup and one column
    const c = at.colAt(), l = dgLine(at.line);
    for (const m of dg.by.get(at.line + 1)) {
      if (!(m.col > 0)) { hit = hit || m; continue; }                                      // no column: the whole line is the place
      const [a, b] = dgSpan(m, l); if (c >= a && c < b) { hit = m; break; }
    }
  }
  if (hit) dgTipShow(dg.by, at.line + 1, true, hit);
  else if (dgTipAt && dgTipAt.mouse) { dgTipHide(); dgTipSync(); }
}
function dgTipSync() {                                                                     // after each draw: a stale bubble goes; the caret on a message's line shows it
  const dg = cur && cur.dg, by = dg && dg.by;
  if (dgTipAt && (!by || dgTipAt.by !== by || !dgShown(dg, dgTipAt.line) || dgTipAt.line - 1 < hlTop || dgTipAt.line - 1 >= hlTop + hl.children.length)) dgTipHide();
  if (dgTipAt && dgTipAt.mouse) return;
  if (by && document.activeElement === ta && dgShown(dg, dgCurLn + 1)) dgTipShow(by, dgCurLn + 1, false); else dgTipHide();
}
drawAfter.push(dgTipSync);
spotHover.push(dgHover);
ta.addEventListener('keydown', () => { if (dgTipAt && dgTipAt.mouse) dgTipHide(); });   // the caret's tip comes back with the next draw if still on a dot's line
ta.addEventListener('blur', dgTipHide);
edBody.addEventListener('scroll', dgTipHide, { passive: true });
addEventListener('resize', dgTipHide);
