'use strict';
// ---- the tree of the functions of the file: a helper beside the code ----
// Alt+E (typing.js → railTreeToggle) opens it, and only Alt+E closes it (owner, 25.12): not Esc, a click, typing, time, another file. RAIL.mm is «the tree is asked
// for», kept in memory only; it also makes rail.js keep the list with «подсветка» off. RP.shown is «it is seen»: asked for, and nothing in its way (rpWant) — the show
// of the errors, git, the commit window, a file without functions; it comes back by itself after them. Unseen, #rail is not in the document, no canvas, no frame, no timer.
// Its layer #rpLayer is its own, under that of the errors (diag-show.js), with a dark like theirs (dgShade). It reads only what rail.js keeps (RAIL.list, RAIL.cur).
// rpSync, after each draw(), shows or hides it, builds the rows only for another list, and moves classes for another current one. The spheres left of the names: rail-cocoon.js.
// It stands from the top of the window, at one distance from the left edge in every view of the code (rpLeft); as tall as its tree (--rph, capped by the css).
// A sphere of the top level is as tall as its function is long, so far as the window has room for them all. y: the top of each row in the list, and the end of the last one; pt: how much lower the name stands in its row (rpLayout; the numbers are in RC, rail-cocoon.js).
const RP = { list: null, key: '', builds: 0, cur: -2, shown: false, rows: [], lit: [], at: [], tone: null, doc: null, h: 0, ROW: 34, TOP: 61, IN: [20, 50], LEFT: 11, W: 284, tall: 0, y: [], pt: [], bl: [], ih: 0, old: false };   // TOP, LEFT: where the list starts in the box (its padding, set below); IN: how much further from the left and the top of the window the tree stands than the dark counts on; W: the width of the box; at: the tree and the window the dark was made for; doc: the file of the rows; tall: the height of the tree; bl: the conditions, loops and long returns of each function (railBlocks); ih: the height of the window the spheres were measured for; old: a body has changed since
const rpEl = document.createElement('nav'); rpEl.id = 'rail'; rpEl.setAttribute('aria-label', 'Функции файла');
rpEl.innerHTML = '<div id="railList"><div id="railRows"></div></div>';
rpEl.style.paddingTop = RP.TOP + 'px'; rpEl.style.paddingLeft = RP.LEFT + 'px'; rpEl.style.width = RP.W + 'px';
const rpList = rpEl.firstChild, rpRows = rpList.firstChild;
const rpLeft = () => Math.round(Math.min(36, Math.max(16, innerWidth * .024))) + 10 + RP.IN[0];
function rpLayout(L) {                                                                        // the rows inside one function of the top level stand close, the functions of the top level apart; returns the end of the last row
  const R = RP.ROW, end = rcEnds(L), step = Math.round(RC.STEP * R), tops = L.map((o, i) => i).filter(i => !L[i].d); let y = RC.AIR, px = RC.PX1; RP.y = []; RP.pt = []; RP.ih = innerHeight; RP.old = false;
  const high = i => Math.round(Math.max(end[i] === i ? 0 : (end[i] - i + 1) * step + RC.TAIL * R - 4, Math.min(RC.MAXH, RC.MINH + px * (L[i].b - L[i].a + 1))));   // the sphere i of the top level at px a line; never lower than what is in it needs
  const room = RP.ih - RP.TOP - 11 - 2 * RC.AIR - RC.GAP * (tops.length - 1) - 4 * tops.length; while (px > RC.PX0 && tops.reduce((s, i) => s + high(i), 0) > room) px -= .5;   // the most that fits the window
  for (let i = 0, top = 0; i < L.length; i++) {
    if (!L[i].d) { top = i; if (i) y += RC.GAP; }
    RP.y.push(y); RP.pt.push(!L[i].d && end[i] === i ? 14 : 0); y += step; if (i === end[top]) y = RP.y[top] + high(top) + 4;
  }
  RP.y.push(y); return y;
}
function rpBuild() {                                                                          // the rows, once per new list
  // a node is the name and, right of it, the line number; the names of one level stand on one ruler, right of the spheres (rail-cocoon.js), --c is the colour of the sphere
  const L = RAIL.list, y = rpLayout(L), T = ta.value.split('\n'); let h = ''; RP.bl = L.map((o, i) => o.d ? [] : railBlocks(T, L, i));
  rpRows.style.padding = RC.AIR + 'px 0';
  for (let i = 0; i < L.length; i++) { const o = L[i];
    h += `<div class="rp-it" data-i="${i}" data-d="${o.d}" style="height:${RP.y[i + 1] - RP.y[i]}px;--pt:${RP.pt[i]}px;--d:${o.d};--c:rgb(${RC.HUE[Math.min(2, o.d)]})"><span class="nm">${esc(o.name)}</span><span class="ln">${o.a + 1}</span></div>`; }
  rpRows.innerHTML = h; RP.rows = Array.from(rpRows.children);
  RP.tall = y + RC.AIR + RP.TOP + 11; rpEl.style.setProperty('--rph', RP.tall + 'px');                     // the panel as tall as its tree (the css caps it)
  RP.list = L; RP.cur = -2; RP.lit = []; RP.builds++;
}
function rpKey(L) { let k = cur ? cur.path : ''; for (const o of L) k += '\n' + o.d + ',' + o.p + ',' + o.name; return k; }   // what the tree shows, without the line numbers
function rpNums() {                                                                          // the same tree, other line numbers (Enter, a parse): only the numbers
  const L = RAIL.list; RP.list = L; RP.old = true;                                             // the spheres keep their size while they are seen: nothing jumps under the typing; measured again when the tree is opened again (rpSync)
  for (let i = 0; i < L.length; i++) { const e = RP.rows[i].lastChild, t = String(L[i].a + 1); if (e.textContent !== t) e.textContent = t; }
}
function rpMark() {                                                                           // the lit row (rcNear) and its ancestors: classes only
  for (const e of RP.lit) e.classList.remove('cur', 'anc'); RP.lit = [];
  const L = RAIL.list, c = rcNear(); RP.cur = c; if (c < 0 || c >= L.length) return;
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
const rpWant = () => !!(RAIL.mm && cur && RAIL.doc === cur && railLangOf(cur.path) && RAIL.list.length && !gitOpen && $('cm').hidden && !(dgOn && dgOn.items));
function rpSync() {                                                                           // after each draw() and when what stood in its way has come or gone
  if (!rpWant()) return rpDown();
  if (!RP.shown && RP.list && (RP.old || RP.ih !== innerHeight)) RP.list = null, RP.key = '';
  if (RAIL.list !== RP.list) { const k = rpKey(RAIL.list); if (k !== RP.key || RP.rows.length !== RAIL.list.length) { RP.key = k; rpBuild(); if (RP.doc !== cur) { RP.doc = cur; rpList.scrollTop = 0; } } else rpNums(); }
  if (!RP.shown) rpUp(); else if (RP.tall !== RP.at[0] || themeTone() !== RP.tone) rpPlace();
  if (rcNear() !== RP.cur) rpMark();
}
const rpTell = () => { rpSync(); rcSync(); };
const rpLayer = document.createElement('div'); rpLayer.id = 'rpLayer'; $('peek').before(rpLayer);
let rpTm = 0, rpSz = 0;                                                                       // the end of the fade; the end of a change of the window's size
function rpPlace() {                                                                          // the box and the spot under it, of the tone of the theme (it only takes the code away from under the names): whole under the names (it is stretched 1.5 times, dgShade) and to the end of the tree; the tree stands lower and more to the right in it (RP.IN); no layout is read
  const x = rpLeft(), was = $('rpShade'), html = dgShade([[-300, 30, (x - RP.IN[0] + RP.W - 12) / 1.5, Math.min(RP.tall - RP.IN[1], innerHeight)]], 'rpShade', RP.tone = themeTone());
  RP.at = [RP.tall, innerWidth, innerHeight]; if (was) was.remove(); rpLayer.insertAdjacentHTML('afterbegin', html); rpEl.style.left = x + 'px';
}
function rpUp() {                                                                             // closed a moment ago, it may still be in the document: then it goes on as it stood
  clearTimeout(rpTm); if (!rpEl.isConnected) rpLayer.appendChild(rpEl);
  if (!$('rpShade') || RP.tone !== themeTone() || [RP.tall, innerWidth, innerHeight].some((v, i) => v !== RP.at[i])) rpPlace();
  RP.shown = true; RP.cur = -2; document.documentElement.classList.add('rp-show');
}
function rpDown() {                                                                           // one class; the empty layer and the canvases follow when the fade is over
  if (!RP.shown) return; RP.shown = false; document.documentElement.classList.remove('rp-show');
  clearTimeout(rpTm); rpTm = setTimeout(() => { rpLayer.textContent = ''; rcSync(); }, 140);
}
rpRows.addEventListener('wheel', e => {                                                       // only the names take the mouse: over them the wheel scrolls a tree taller than the window by itself (#railList); a short one gives it to the code. Beside the names it is the code's own
  if (e.ctrlKey || RP.tall > innerHeight) return; const u = e.deltaMode === 1 ? LH : 1; edBody.scrollTop += e.deltaY * u; edBody.scrollLeft += e.deltaX * u;
}, { passive: true });
dgAfter.push(rpTell); $('themeBtn').addEventListener('click', rpTell);
{ const o = new MutationObserver(rpTell); for (const id of ['gitView', 'cm']) o.observe($(id), { attributes: true, attributeFilter: ['hidden'] }); }   // git and the commit window: open or closed, by whatever way
addEventListener('resize', () => { if (!RP.shown) return; clearTimeout(rpSz); rpSz = setTimeout(() => { if (!RP.shown) return; if (RP.ih !== innerHeight) { RP.list = null; RP.key = ''; rpTell(); } rpPlace(); }, 120); });
new ResizeObserver(() => { RP.h = rpList.clientHeight; rpReveal(); }).observe(rpList);
rpRows.addEventListener('mousedown', e => {                                                  // a click on a row: to the function, the focus stays in the code
  const r = e.target.closest('.rp-it'); if (!r || e.button !== 0) return; e.preventDefault();
  const o = RP.list && RP.list[+r.dataset.i]; if (o) gotoLine(o.a + 1);
});
function railTreeToggle() {                                                                  // Alt+E (typing.js); no menu item, no button, nothing is kept
  if (gitOpen || !$('cm').hidden) return;                                                    // they lie over it: nothing would be seen
  if (dgOn && dgOn.items) { if (!RAIL.mm) { RAIL.mm = 1; railReset(); } return dgOff(); }      // over the show of the errors: the tree instead of it
  if (RAIL.mm) { RAIL.mm = 0; return rpTell(); }
  if (cur) { RAIL.mm = 1; railReset(); }
}
drawAfter.push(rpSync);
