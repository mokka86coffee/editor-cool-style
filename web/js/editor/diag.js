// F15 · what TypeScript and ESLint say about the file, asked only after a save (op `diag`, diag.go; ESLint through live/eslint-host.js).
// Each document keeps its own set (d.dg): {text: the saved text asked about, ts, lint: the answers, by: line → items, edit: the first line
// changed since, -1 when none, at: when the answers came (the fade in goes on across repaints)}. The page draws a message at the end of its
// line, after a Live value, and a thin glowing stroke under the range; only lines in view, from `draw()` (view.js asks `spotsFor`, spots.js, which calls `dgNote` through `SPOT_SRC.dg`). The layer
// lies under the textarea, so no hover: a cut message rolls to its end while the caret rests on its line.
// D158: a message never covers the code. With less than 14 columns of room after the code in view (a narrow window, a long line) the line
// gets a dot on the right edge of the field instead (it stands on the edge while scrolling sideways); the mouse over the dot shows the
// whole message in a tip (`dgHover`, only near the right edge); scrolled right far enough, the message itself comes back. All of it is
// worked out inside `draw()`, which already runs on scroll, resize and new answers: nothing is measured per key.
// After an edit the changed line and every line below it lose their messages (Live has no way to move notes with their lines), the lines
// above keep theirs at half strength, until the next save. Typing costs one `lineAt` in `beforeinput`; the mouse costs nothing.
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
  for (const src of DG_SRC) for (const m of dg[src] || []) { if (!by.has(m.line)) by.set(m.line, []); by.get(m.line).push(m); }
  for (const list of by.values()) list.sort((a, b) => DG_RANK[b.sev] - DG_RANK[a.sev] || a.col - b.col);
  dg.by = by.size ? by : null;
}

ta.addEventListener('beforeinput', e => {                                                  // the cheap mark: the first line this edit touches
  const dg = cur && cur.dg; if (!dg || !dg.by) return;
  const back = e.inputType === 'deleteContentBackward' && ta.selectionStart === ta.selectionEnd, ln = lineAt(Math.max(0, ta.selectionStart - (back ? 1 : 0)));
  if (dg.edit < 0 || ln < dg.edit) dg.edit = ln;
});

let dgCur = { line: -1, at: 0 }, dgCurLn = -1, dgDraw = null;   // dgDraw: what this draw() paints                                                           // the caret's line and since when: a cut message starts rolling after a short rest
function dgFor(d, ln) {                                                                    // from draw(): the lines with messages, or null; ln: the caret's line
  dgCurLn = ln; dgDraw = null; const dg = d && d.dg; if (!dg || !dg.by) return null;
  if (!dg.by.has(ln + 1)) dgCur.line = -1;
  if (dg.edit >= 0 && !d.dirty && d.saved === dg.text) dg.edit = -1;                       // undone back to the text asked about
  else if (dg.edit < 0 && d.dirty && ta.value !== dg.text) {                               // changed without typing (undo, a reload): once
    const v = ta.value, t = dg.text; let k = 0; const n = Math.min(v.length, t.length); while (k < n && v.charCodeAt(k) === t.charCodeAt(k)) k++;
    dg.edit = lineAt(Math.max(0, k - 1));
  }
  return (dgDraw = dg);
}
const dgText = m => m.msg.replace(/\s*\n\s*/g, ' ');
function dgNote(dg, line, l, liveHtml, isCur) {                                            // the html of one line's strokes and message
  const list = dg.by.get(line); if (!list || dg.edit >= 0 && line - 1 >= dg.edit) return '';
  const now = performance.now(), fade = now - dg.at < 220 ? `animation-delay:${-(now - dg.at).toFixed(0)}ms;` : 'animation:none;', old = dg.edit >= 0 ? ' old' : '';
  let html = '';
  for (const m of list) {                                                                  // the strokes, under each range of this line
    const a = Math.max(0, m.col - 1), b = m.endLine > m.line ? l.length : Math.max(a + 1, m.endCol - 1);
    const x = colX(l, a), w = Math.max(CHW, colX(l, Math.min(b, l.length)) - x);
    html += `<s class="dg-u ${m.sev}${old}" style="left:${x.toFixed(1)}px;width:${w.toFixed(1)}px;${fade}"></s>`;
  }
  const top = list[0]; let more = list.length > 1 ? `<em>+${list.length - 1}</em>` : '';
  const left = edBody.scrollLeft - 16, right = left + edBody.clientWidth - 30;
  const live = liveHtml ? liveHtml.replace(/<[^>]*>/g, '').length * CHW + 2.6 * CHW : 0;
  const end = (l.length > LONG ? l.length * CHW : colX(l, l.length)) + live + 2.4 * CHW, room = right - end;
  let words = esc(dgText(top));
  if (isCur && !old) {                                                                     // the caret on the line: a cut message rolls slowly to its end and back
    if (dgCur.line !== line) dgCur = { line, at: now };
    const w = (room >= 14 * CHW ? room : Math.min(46 * CHW, (right - left) * .5)) - 3 * CHW;
    if (dgText(top).length * CHW * .9 + (more ? 4 * CHW : 0) > w) words = `<span class="dg-roll" style="--mw:${w.toFixed(0)}px;animation-delay:${(500 - (now - dgCur.at)).toFixed(0)}ms">${words}${more}</span>`, more = '';
  }
  if (room >= 14 * CHW) html += `<span class="dg ${top.sev}${old}" style="max-width:${room.toFixed(0)}px;${fade}"><b></b>${words}${more}</span>`;
  else html += `<span class="dg-dot ${top.sev}${old}" data-line="${line}" style="left:${(left + edBody.clientWidth - 14).toFixed(0)}px;${fade}"></span>`;   // D158: no room after the code: a dot on the field's edge, never text over the code
  return html;
}
SPOT_SRC.dg = { note: (n, l, ln, nt) => dgDraw && dgDraw.by.has(n) ? dgNote(dgDraw, n, l, nt, n - 1 === ln) : '' };   // the place itself moves to spotPaint later (Ш4)

// The tip of a dot: the mouse over it (`dgHover`, only near the right edge) or the caret on its line (`dgTipSync`, after each draw). It goes
// with a key, a blur, the mouse leaving, a scroll, a resize, another file or new answers: never stale text over the code.
// The bubble itself is the shared one (spotTip, spots.js); the mouse comes from the shared spotHover, once per frame.
let dgTipAt = null;                                                                        // dgTipAt: {by, line, mouse}
function dgTipHide() { spotTip.hide(); dgTipAt = null; }
function dgTipShow(dot, by, mouse) {
  const line = +dot.dataset.line, list = by.get(line); if (!list) return dgTipHide();
  if (dgTipAt && dgTipAt.by === by && dgTipAt.line === line && dgTipAt.mouse === mouse && spotTip.shown()) return;
  const top = list[0], r = dot.getBoundingClientRect(), lr = (dot.closest('.l') || dot).getBoundingClientRect();
  spotTip.show({ x: (r.left + r.right) / 2, top: lr.top, bottom: lr.bottom }, top.sev, `<b></b>${esc(dgText(top))}${list.length > 1 ? `<em>+${list.length - 1}</em>` : ''}`, 'above');
  dgTipAt = { by, line, mouse };
}
function dgHover(at) {                                                                     // the mouse over a dot on the right edge: its line's message in a tip
  if (!at) { if (dgTipAt && dgTipAt.mouse) { dgTipHide(); dgTipSync(); } return; }
  const dg = cur && cur.dg; if (!dg || !dg.by) { if (dgTipAt && dgTipAt.mouse) dgTipHide(); return; }
  let hit = null;
  if (at.x > spotTip.box().right - 28) for (let i = at.line - 1; i <= at.line + 1 && !hit; i++) {   // the line under the mouse and its neighbours, no search over the field
    const le = i >= hlTop ? hl.children[i - hlTop] : null, d = le && le.querySelector('.dg-dot'); if (!d) continue;
    const r = d.getBoundingClientRect(); if (Math.abs(at.x - (r.left + r.right) / 2) < 12 && Math.abs(at.y - (r.top + r.bottom) / 2) < LH * .6) hit = d;
  }
  if (hit) dgTipShow(hit, dg.by, true); else if (dgTipAt && dgTipAt.mouse) { dgTipHide(); dgTipSync(); }
}
function dgTipSync() {                                                                     // after each draw: a stale tip goes; the caret on a dot's line shows its tip
  const dg = cur && cur.dg, by = dg && dg.by;
  if (dgTipAt && (!by || dgTipAt.by !== by || !hl.querySelector(`.dg-dot[data-line="${dgTipAt.line}"]`))) dgTipHide();
  if (dgTipAt && dgTipAt.mouse) return;
  const dot = by && document.activeElement === ta ? hl.querySelector(`.dg-dot[data-line="${dgCurLn + 1}"]`) : null;
  if (dot) dgTipShow(dot, by, false); else dgTipHide();
}
drawAfter.push(dgTipSync);
spotHover.push(dgHover);
ta.addEventListener('keydown', () => { if (dgTipAt && dgTipAt.mouse) dgTipHide(); });   // the caret's tip comes back with the next draw if still on a dot's line
ta.addEventListener('blur', dgTipHide);
edBody.addEventListener('scroll', dgTipHide, { passive: true });
addEventListener('resize', () => { dgTipHide(); if (cur && cur.dg && cur.dg.by) queueDraw(); });   // the room after the code changes with the width
