'use strict';
// ---- the tree of the functions of the file: a show, as that of the errors ----
// Alt+E (typing.js → railTreeToggle) opens it in the layer of diag-show.js (dgShowTree): the dark, Esc, a click or a key in the code, the 60 s, «one picture at a time»
// are those of the errors. Out of the show #rail is not in the document, no canvas, no frame, no timer. RAIL.mm is «the tree is asked for»: it also makes
// rail.js keep the list with «подсветка» off. It reads only what rail.js keeps (RAIL.list, RAIL.cur). rpSync, after each draw(), opens it (rpUp), builds the rows
// only for another list, and moves classes for another current one; rpDown is called by the layer when the show has gone. The cocoons left of the names: rail-cocoon.js.
// It stands from the top of the window, at one distance from the left edge in every view of the code (rpLeft); as tall as its tree (--rph, capped by the css).
// y: the top of each row in the list, and the end of the last one; pt: how much lower the name stands in its row (rpLayout; the numbers are in RC, rail-cocoon.js).
const RP = { list: null, key: '', builds: 0, cur: -2, shown: false, rows: [], lit: [], h: 0, ROW: 34, TOP: 61, IN: [20, 50], LEFT: 11, W: 284, tall: 0, y: [], pt: [] };   // TOP, LEFT: where the list starts in the box (its padding, set below); IN: how much further from the left and the top of the window the tree stands than the dark counts on; W: the width of the box; tall: the height of the tree
const rpEl = document.createElement('nav'); rpEl.id = 'rail'; rpEl.setAttribute('aria-label', 'Функции файла');
rpEl.innerHTML = '<div id="railList"><div id="railRows"></div></div>';
rpEl.style.paddingTop = RP.TOP + 'px'; rpEl.style.paddingLeft = RP.LEFT + 'px'; rpEl.style.width = RP.W + 'px';
const rpList = rpEl.firstChild, rpRows = rpList.firstChild;
const rpLeft = () => Math.round(Math.min(36, Math.max(16, innerWidth * .024))) + 10 + RP.IN[0];
function rpLayout(L) {                                                                        // the rows inside one function of the top level stand close, the functions of the top level apart; returns the end of the last row
  const R = RP.ROW, end = rcEnds(L), step = Math.round(RC.STEP * R); let y = RC.AIR; RP.y = []; RP.pt = [];
  for (let i = 0, top = 0; i < L.length; i++) {
    if (!L[i].d) { top = i; if (i) y += RC.GAP; } const lone = !L[i].d && end[i] === i;
    RP.y.push(y); RP.pt.push(lone ? 14 : 0); y += step; if (i === end[top]) y = Math.max(lone ? 0 : y + Math.round(RC.TAIL * R), RP.y[top] + RC.MINH + 4);
  }
  RP.y.push(y); return y;
}
function rpBuild() {                                                                          // the rows, once per new list
  // a node is the name and, right of it, the line number; the names of one level stand on one ruler, right of the cocoons (rail-cocoon.js), --c is the colour of the cocoon
  const L = RAIL.list, y = rpLayout(L); let h = '';
  rpRows.style.padding = RC.AIR + 'px 0';
  for (let i = 0; i < L.length; i++) { const o = L[i];
    h += `<div class="rp-it" data-i="${i}" data-d="${o.d}" style="height:${RP.y[i + 1] - RP.y[i]}px;--pt:${RP.pt[i]}px;--d:${o.d};--c:rgb(${RC.HUE[Math.min(2, o.d)]})"><span class="nm">${esc(o.name)}</span><span class="ln">${o.a + 1}</span></div>`; }
  rpRows.innerHTML = h; RP.rows = Array.from(rpRows.children);
  RP.tall = y + RC.AIR + RP.TOP + 11; rpEl.style.setProperty('--rph', RP.tall + 'px');                     // the panel as tall as its tree (the css caps it)
  RP.list = L; RP.cur = -2; RP.lit = []; RP.builds++;
}
function rpKey(L) { let k = cur ? cur.path : ''; for (const o of L) k += '\n' + o.d + ',' + o.p + ',' + o.name; return k; }   // what the tree shows, without the line numbers
function rpNums() {                                                                          // the same tree, other line numbers (Enter, a parse): only the numbers
  const L = RAIL.list; RP.list = L;
  for (let i = 0; i < L.length; i++) { const e = RP.rows[i].lastChild, t = String(L[i].a + 1); if (e.textContent !== t) e.textContent = t; }
}
function rpMark() {                                                                           // the current row and its ancestors: classes only
  for (const e of RP.lit) e.classList.remove('cur', 'anc'); RP.lit = [];
  const L = RAIL.list, c = RAIL.cur; RP.cur = c; if (c < 0 || c >= L.length) return;
  const add = (e, k) => { if (e) { e.classList.add(k); RP.lit.push(e); } };
  add(RP.rows[c], 'cur');
  for (let p = L[c].p; p >= 0; p = L[p].p) add(RP.rows[p], 'anc');
  rpReveal();
}
function rpReveal() {                                                                         // the current row in the visible part of the list, by numbers
  const c = RP.cur; if (c < 0 || !RP.shown) return;
  const R = RP.ROW, h = RP.h || rpList.clientHeight, t = rpList.scrollTop, y = RP.y[c], y1 = y + RP.pt[c] + R;
  if (y < t) rpList.scrollTop = y - RC.AIR; else if (y1 > t + h) rpList.scrollTop = y1 + RC.AIR - h;
}
function rpSync() {                                                                           // after each draw(): is the tree asked for, has the list or the current block changed
  const show = !!(RAIL.mm && cur && RAIL.doc === cur && railLangOf(cur.path) && RAIL.list.length);
  if (!show) { RAIL.mm = 0; if (RP.shown) dgOff(); return; }                                 // no functions: nothing appears
  if (RAIL.list !== RP.list) { const k = rpKey(RAIL.list); if (k !== RP.key || RP.rows.length !== RAIL.list.length) { RP.key = k; rpBuild(); } else rpNums(); }
  if (!RP.shown) rpUp();
  if (RAIL.cur !== RP.cur) rpMark();
}
function rpUp() {                                                                             // into the layer, over the dark: the same spot as at the errors, whole under the names (it is stretched 1.5 times, dgShade) and to the end of the tree; the tree stands lower and more to the right in it (RP.IN); no layout is read
  const x = rpLeft(); dgShowTree(dgShade([[-300, 30, (x - RP.IN[0] + RP.W - 12) / 1.5, Math.min(RP.tall - RP.IN[1], innerHeight)]]) + '<div id="dgTree"></div>', rpDown);
  rpEl.style.left = x + 'px'; $('dgTree').appendChild(rpEl); RP.shown = true; RP.cur = -2;
}
function rpDown() { RAIL.mm = 0; RP.shown = false; rcSync(); }                                // the box itself leaves the document with the layer, when the fade is over
new ResizeObserver(() => { RP.h = rpList.clientHeight; rpReveal(); }).observe(rpList);
rpRows.addEventListener('mousedown', e => {                                                  // a click on a row: to the function, the focus stays in the code
  const r = e.target.closest('.rp-it'); if (!r || e.button !== 0) return; e.preventDefault();
  const o = RP.list && RP.list[+r.dataset.i]; if (o) gotoLine(o.a + 1);
});
function railTreeToggle() {                                                                  // Alt+E (typing.js); no menu item, no button, nothing is kept
  if (RP.shown) return dgOff();
  if (cur && !gitOpen) { RAIL.mm = 1; railReset(); }
}
drawAfter.push(rpSync);
