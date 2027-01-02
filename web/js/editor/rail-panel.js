'use strict';
// ---- the tree of the functions of the file: a helper beside the code ----
// Alt+S (typing.js → railTreeToggle) opens it, and only Alt+S closes it (owner, 25.12): not Esc, a click, typing, time, another file. RAIL.mm is «the tree is asked
// for», kept in memory only; it also makes rail.js keep the list with «подсветка» off. RP.shown is «it is seen»: asked for, and nothing in its way (rpWant) — the show
// of the errors, git, the commit window, a file without functions; it comes back by itself after them. Unseen, #rail is not in the document, no canvas, no frame, no timer.
// Its layer #rpLayer is its own, under that of the errors (diag-show.js), with a dark like theirs (dgShade). It reads only what rail.js keeps (RAIL.list, RAIL.cur).
// rpSync, after each draw(), shows or hides it, builds the rows only for another list, and moves classes for another current one. The fan left of the names: rail-fan.js.
// It stands from the top of the window, at one distance from the left edge in every view of the code (rpLeft); as tall as its tree (--rph, capped by the css).
// The rows are even, 21 to 32 px by the height of the window and the number of the functions; a tree taller than the window even so is scrolled. A file whose only block of the top level holds others
// has it as a header (RP.head): larger, left of the rest, whose levels are counted from it.
// What is asked for, when it is seen, the list and its key are here for every view (rpSync, rpUp, rpDown, railTreeToggle). How it looks is a view: RP_TREE below, the tree with its fan and thread; another one
// adds itself to rpViews with an on() of its own and is taken while that says so (rpViewNow). The places and the sizes of RP, rpRows, rail-fan.js and rail-link.js belong to RP_TREE alone, and are still under another view.
const RP = { list: null, key: '', builds: 0, cur: -2, shown: false, rows: [], lit: null, at: [], tone: null, doc: null, h: 0, ROW: [21, 32], TOP: 61, IN: [20, 50], LEFT: 11, W: 284, OVER: 48, tall: 0, y: [], row: 0, head: 0, over: 0, ih: 0, long: false };   // TOP, LEFT: where the list starts in the box (its padding, set below); IN: how much further from the left and the top of the window the tree stands than the dark counts on; W: the width of the box; at: the tree and the window the dark was made for; doc: the file of the rows; tall: the height of the tree; y: the top of each row in the list; row: the height of a row; head: 1 with a header; over: how much further to the right than usual the rows and the dark go for a long name, OVER at most; ih: the height of the window the rows were measured for; long: the tree is taller than the window
const rpEl = document.createElement('nav'); rpEl.id = 'rail'; rpEl.setAttribute('aria-label', 'Функции файла');
rpEl.innerHTML = '<div id="railList"><div id="railRows"></div></div>';
rpEl.style.paddingTop = RP.TOP + 'px'; rpEl.style.paddingLeft = RP.LEFT + 'px'; rpEl.style.width = RP.W + 'px';
const rpList = rpEl.firstChild, rpRows = rpList.firstChild;
const rpLeft = () => Math.round(Math.min(36, Math.max(16, innerWidth * .024))) + 10 + RP.IN[0];
const rpOff = () => typeof kmOn === 'function' && kmOn() ? 97 + 110 : 0, rpHigh = () => innerHeight - rpOff();   // the height the tree has: the whole window, in «камин» what was between the butterfly in the corner and the row of the buttons: there the dial stands now (kamin/dial.js), so it is 0
let rpFont = null;
function rpWide(L) {                                                                          // the end of the longest row from the left of the list, by the widths of the letters: no layout is read
  if (!rpFont) { const c = getComputedStyle(document.documentElement), x = document.createElement('canvas').getContext('2d'); rpFont = [x, c.getPropertyValue('--caps'), c.getPropertyValue('--mono')]; }
  const [x, caps, mono] = rpFont, w = (f, t) => { x.font = f; return x.measureText(t).width; }; let m = 0;
  for (const o of L) { const l = o.d - RP.head, z = l < 0 ? 17 : l ? 14 : 15; m = Math.max(m, rcNX(l) + w(`600 ${z}px ${caps}`, o.name) + o.name.length * z * .01 + 12 + w(`400 11px ${mono}`, String(o.a + 1)) + 6); }   // 600: as wide as when it is the current one
  return Math.ceil(m);
}
function rpBuild() {                                                                          // the rows, once per new list
  // a node is the name and, right of it, the line number; the names of one level stand on one ruler, right of the rings (rail-fan.js)
  const L = RAIL.list; RP.ih = rpHigh(); RP.off = rpOff(); RP.head = L.length > 1 && !L.some((o, i) => i && !o.d) ? 1 : 0;
  RP.row = Math.floor(rcClamp((RP.ih - RP.TOP - 11 - 2 * RC.AIR) / L.length, ...RP.ROW)); RP.y = L.map((o, i) => RC.AIR + i * RP.row);
  RP.over = rcClamp(rpWide(L) - (RP.W - RP.LEFT + 26), 0, RP.OVER); rpList.style.marginRight = -35 - RP.over + 'px';
  rpRows.style.padding = RC.AIR + 'px 0'; let h = '';
  for (let i = 0; i < L.length; i++) { const o = L[i], l = o.d - RP.head;
    h += `<div class="rp-it${l < 0 ? ' hd' : l ? ' in' : ''}" data-i="${i}" data-d="${o.d}" style="padding-left:${rcNX(l)}px"><span class="nm">${esc(o.name)}</span><span class="ln">${o.a + 1}</span></div>`; }
  rpRows.innerHTML = h; RP.rows = Array.from(rpRows.children);
  RP.tall = L.length * RP.row + 2 * RC.AIR + RP.TOP + 11; RP.long = RP.tall > RP.ih; rpEl.style.setProperty('--rph', RP.tall + 'px'); rpEl.style.setProperty('--row', RP.row + 'px');   // the panel as tall as its tree (the css caps it)
  RP.list = L; RP.cur = -2; RP.lit = null; RP.builds++;
}
function rpKey(L) { let k = cur ? cur.path : ''; for (const o of L) k += '\n' + o.d + ',' + o.p + ',' + o.name; return k; }   // what the tree shows, without the line numbers
function rpNums() {                                                                          // the same tree, other line numbers (Enter, a parse): only the numbers
  const L = RAIL.list; RP.list = L;
  for (let i = 0; i < L.length; i++) { const e = RP.rows[i].lastChild, t = String(L[i].a + 1); if (e.textContent !== t) e.textContent = t; }
}
function rpMark() {                                                                           // the current row (rcNear): a class only
  if (RP.lit) RP.lit.classList.remove('cur'); RP.lit = null;
  const c = RP.cur; if (c < 0 || c >= RP.rows.length) return;
  (RP.lit = RP.rows[c]).classList.add('cur'); rpReveal();
}
function rpReveal() {                                                                         // the current row in the visible part of the list, by numbers
  const c = RP.cur; if (c < 0 || !RP.shown || rpView !== RP_TREE) return;
  const h = RP.h || rpList.clientHeight, t = rpList.scrollTop, y = RP.y[c], y1 = y + RP.row;
  if (y >= t && y1 <= t + h) return;
  rpList.scrollTop = y < t ? y - RC.AIR : y1 + RC.AIR - h; RC.st = rpList.scrollTop;           // the fan is painted in its place at once, not after the event of the scroll, which would cut off the light just started
}
const RP_TREE = {                                                                              // a view: build, nums, mark (RP.list, RP.cur → the picture), up and down (RP.shown is set already), and
  build: rpBuild, nums: rpNums, mark: rpMark, up: rpUp, down: rpDown, place: rpPlace, hold: rpHold,
  other: () => RP.shown ? RP.off !== rpOff() : !!RP.list && RP.ih !== rpHigh(),                // the rows are of another size: build them anew. The code over the whole window and back, a theme: another place for it
  moved: () => RP.tall !== RP.at[0] || RP.over !== RP.at[3] || themeTone() !== RP.tone,        // it stands elsewhere or in other colours: place it anew
  top() { rpList.scrollTop = 0; },                                                              // another file
  size() { if (RP.ih !== rpHigh()) { RP.list = null; RP.key = ''; rpTell(); } rpPlace(); },     // the window has another size
  free() { rcQuit(); clearTimeout(rpTm); rpLayer.textContent = rpGlow.textContent = ''; RP.at = []; RP.rows = []; RP.lit = null; rcDrop(); },   // another view takes its place: nothing of this one is left, and nothing of it runs
};
const rpViews = [], rpViewNow = () => rpViews.find(v => v.on()) || RP_TREE; let rpView = RP_TREE;
function rpSwap(v) { if (RP.shown) { RP.shown = false; rpView.hold(); document.documentElement.classList.remove('rp-show'); } rpView.free(); rpView = v; RP.list = null; RP.key = ''; RP.cur = -2; }   // the same function, if it is asked for, is shown by the other view in the same rpSync
const rpWant = () => !!(RAIL.mm && cur && RAIL.doc === cur && railLangOf(cur.path) && RAIL.list.length && !gitOpen && !lhOn && !slabOn && $('cm').hidden && !(dgOn && dgOn.items) && !(rpView.away && rpView.away()));   // away: something of the view's own stands in its place
function rpSync() {                                                                           // after each draw() and when what stood in its way has come or gone
  const v = rpViewNow(); if (v !== rpView) rpSwap(v);
  if (!rpWant()) return rpHide();
  if (v.other()) { RP.list = null; RP.key = ''; if (RP.shown) RP.at = []; }
  if (RAIL.list !== RP.list) { const k = rpKey(RAIL.list); if (k !== RP.key || RP.rows.length !== RAIL.list.length) { RP.key = k; v.build(); if (RP.doc !== cur) { RP.doc = cur; v.top(); } } else v.nums(); }
  if (!RP.shown) { v.up(); RP.shown = true; RP.cur = -2; document.documentElement.classList.add('rp-show'); } else if (v.moved()) v.place();
  const c = rcNear(); if (c !== RP.cur) { RP.cur = c; v.mark(); }
  v.hold();
}
function rpHide() { if (!RP.shown) return; RP.shown = false; rpView.hold(); document.documentElement.classList.remove('rp-show'); rpView.down(); }
const rpTell = () => { rpSync(); rcSync(); };
const rpLayer = document.createElement('div'); rpLayer.id = 'rpLayer'; const rpGlow = document.createElement('div'); rpGlow.id = 'rpGlow'; $('peek').before(rpLayer, rpGlow);   // rpGlow: over it, for the breathing lights of a light scene (rcDraw)
let rpTm = 0, rpSz = 0;                                                                       // the end of the fade; the end of a change of the window's size
function rpPlace() {                                                                          // the box and the spot under it, of the tone of the theme (it only takes the code away from under the names): whole under the names (it is stretched 1.5 times, dgShade) and to the end of the tree; the tree stands lower and more to the right in it (RP.IN); no layout is read
  const x = rpLeft(), was = $('rpShade'), html = dgShade([[-300, 30, (x - RP.IN[0] + RP.W + RP.over - 12) / 1.5, Math.min(RP.tall - RP.IN[1], rpHigh())]], 'rpShade', RP.tone = themeTone());
  RP.at = [RP.tall, innerWidth, rpHigh(), RP.over]; if (was) was.remove(); rpLayer.insertAdjacentHTML('afterbegin', html); rpEl.style.left = rpGlow.style.left = x + 'px';
}
function rpUp() {                                                                             // closed a moment ago, it may still be in the document: then it goes on as it stood
  clearTimeout(rpTm); if (!rpEl.isConnected) rpLayer.appendChild(rpEl);
  if (!$('rpShade') || RP.tone !== themeTone() || [RP.tall, innerWidth, rpHigh(), RP.over].some((v, i) => v !== RP.at[i])) rpPlace();
}
function rpDown() {                                                                           // one class (rpHide); the empty layer and the canvas follow when the fade is over
  clearTimeout(rpTm); rpTm = setTimeout(() => { rpLayer.textContent = rpGlow.textContent = ''; rcSync(); }, 140);
}
rpRows.addEventListener('wheel', e => {                                                       // the wheel on a name: that of a tree taller than the window is the tree's (rpWheel), a short one gives it to the code
  if (e.ctrlKey || RP.long) return; const u = e.deltaMode === 1 ? LH : 1; edBody.scrollTop += e.deltaY * u; edBody.scrollLeft += e.deltaX * u;
}, { passive: true });
function rpWheel(e) {                                                                         // only the names take the mouse, so that a click between them is one in the code; but the wheel anywhere over the column of a long tree is the tree's (D361). What lies over the tree (a menu, a window) keeps its own
  if (e.ctrlKey || e.metaKey || e.shiftKey || e.clientX >= rpLeft() + RP.W + 26 + RP.over || Math.abs(e.deltaX) > Math.abs(e.deltaY)) return;   // 26: the names go so much past the box (rail-panel.css). On a name as well: scrolled here, the names and the fan go in one frame. Shift: across the code; Ctrl, Cmd: the zoom
  if (e.target.closest('#term')) return;                                                      // the terminal of a narrow window, come into the column: its wheel scrolls it
  let c = e.target; while (c && c.parentNode !== rpLayer.parentNode) c = c.parentElement;
  const z = q => +getComputedStyle(q).zIndex || 0, d = c ? z(c) - z(rpLayer) : 0; if (d > 0 || c && !d && rpLayer.compareDocumentPosition(c) & 4) return;
  e.preventDefault(); e.stopPropagation(); rpList.scrollTop += e.deltaY * (e.deltaMode === 1 ? RP.row : 1);
}
let rpHeld = false;
function rpHold() { const on = RP.shown && RP.long; if (on === rpHeld) return; rpHeld = on; (on ? addEventListener : removeEventListener)('wheel', rpWheel, { capture: true, passive: false }); }   // the wheel is held only while a long tree is seen
dgAfter.push(rpTell); $('themeBtn').addEventListener('click', rpTell);
{ const o = new MutationObserver(rpTell); for (const id of ['gitView', 'cm']) o.observe($(id), { attributes: true, attributeFilter: ['hidden'] }); }   // git and the commit window: open or closed, by whatever way
addEventListener('resize', () => { if (!RP.shown) return; clearTimeout(rpSz); rpSz = setTimeout(() => { if (RP.shown) rpView.size(); }, 120); });
new ResizeObserver(() => { RP.h = rpList.clientHeight; rpReveal(); }).observe(rpList);
rpRows.addEventListener('mousedown', e => {                                                  // a click on a row: to the function, the focus stays in the code
  const r = e.target.closest('.rp-it'); if (!r || e.button !== 0) return; e.preventDefault();
  const o = RP.list && RP.list[+r.dataset.i]; if (o) gotoLine(o.a + 1);
});
function railTreeToggle() {                                                                  // Alt+S (typing.js); no menu item, no button, nothing is kept
  if (gitOpen || lhOn || !$('cm').hidden) return;                                                    // they lie over it: nothing would be seen
  if (pk.view === 'km') { peekClose(); if (RAIL.mm) return rpTell(); }                              // it stands in the same place: asked for before the search, they come back
  if (dgOn && dgOn.items) { if (!RAIL.mm) { RAIL.mm = 1; railReset(); } return dgOff(); }      // over the show of the errors: the tree instead of it
  if (RAIL.mm) { RAIL.mm = 0; return rpTell(); }
  if (cur) { RAIL.mm = 1; railReset(); }
}
drawAfter.push(rpSync);
