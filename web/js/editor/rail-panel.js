'use strict';
// ---- «минимап»: the tree of the blocks of the file in a panel (step 2 of the function rail) ----
// It reads only what rail.js keeps (RAIL.list, RAIL.cur) and builds nothing of its own. Two views of the code area that are not the whole window:
// the panel lies at the bottom over the radar (the menu and the tabs stay free); the whole window (`html.edfull`): on the left, the code moved right
// by its width (`html.rail-on`, rail-panel.css; the widths are measured again by relayout()). The rows are built again only when the list changes,
// the current one only moves classes; the branches are one svg inside the scrolled list, so scrolling the panel costs nothing. Nothing per frame.
const RP = { list: null, key: '', builds: 0, cur: -2, shown: false, rows: [], paths: [], lit: [], h: 0, ROW: 24 };
RAIL.mm = lsGet('beacon-rail', 1) ? 1 : 0;
const rpEl = document.createElement('nav'); rpEl.id = 'rail'; rpEl.hidden = true; rpEl.setAttribute('aria-label', 'Функции файла');
rpEl.innerHTML = '<div class="rp-bar"><span class="dots"><button type="button" id="railX" aria-label="Спрятать минимап" title="Спрятать · Cmd/Ctrl+B"></button><i></i><i></i></span>'
  + '<span class="cap" id="railCap"></span></div><div id="railList"><svg id="railWire" aria-hidden="true"></svg><div id="railRows"></div></div>';
$('top').appendChild(rpEl);
const rpList = $('railList'), rpWire = $('railWire'), rpRows = $('railRows');
function rpCount(n) { const t = n % 10, h = n % 100; return n + ' ' + (t === 1 && h !== 11 ? 'функция' : t >= 2 && t <= 4 && (h < 12 || h > 14) ? 'функции' : 'функций'); }
function rpBuild() {                                                                          // the rows and the branches, once per new list
  const L = RAIL.list, R = RP.ROW, NS = 'http://www.w3.org/2000/svg', x = d => d * 18 + 10, y = i => i * R + R / 2;
  let h = '';
  for (let i = 0; i < L.length; i++) { const o = L[i];
    h += `<div class="rp-it" data-i="${i}" data-d="${o.d}" style="--d:${o.d};--c:var(--lv${Math.min(4, o.d + 1)})"><span class="nm">${esc(o.name)}</span><span class="ln">${o.a + 1}</span></div>`; }
  rpRows.innerHTML = h; RP.rows = Array.from(rpRows.children);
  let s = '', tops = [];
  for (let i = 0; i < L.length; i++) { const o = L[i];
    if (o.p < 0) { tops.push(i); continue; }
    const px = x(L[o.p].d), py = y(o.p), cx = x(o.d), cy = y(i);
    s += `<path class="br" data-i="${i}" style="--c:var(--lv${Math.min(4, o.d + 1)})" d="M${px} ${py + 5}V${cy - 10}Q${px} ${cy} ${px + 10} ${cy}H${cx - 5}"/>`; }
  if (tops.length > 1) s = `<path class="sp" d="M${x(0)} ${y(tops[0])}V${y(tops[tops.length - 1])}"/>` + s;   // the spine of the top level
  rpWire.setAttribute('height', L.length * R); rpWire.style.height = L.length * R + 'px'; rpWire.innerHTML = s;
  RP.paths = []; for (const e of rpWire.querySelectorAll('path.br')) RP.paths[+e.dataset.i] = e;
  $('railCap').textContent = (cur ? cur.path.split('/').pop() : '') + ' · ' + rpCount(L.length);
  RP.list = L; RP.cur = -2; RP.lit = []; RP.builds++;
}
function rpKey(L) { let k = cur ? cur.path : ''; for (const o of L) k += '\n' + o.d + ',' + o.p + ',' + o.name; return k; }   // what the tree shows, without the line numbers
function rpNums() {                                                                          // the same tree, other line numbers (Enter, a parse): only the numbers
  const L = RAIL.list; RP.list = L;
  for (let i = 0; i < L.length; i++) { const e = RP.rows[i].lastChild, t = String(L[i].a + 1); if (e.textContent !== t) e.textContent = t; }
}
function rpMark() {                                                                           // the current row, its ancestors and the path up to it: classes only
  for (const e of RP.lit) e.classList.remove('cur', 'anc', 'hot'); RP.lit = [];
  const L = RAIL.list, c = RAIL.cur; RP.cur = c; if (c < 0 || c >= L.length) return;
  const add = (e, k) => { if (e) { e.classList.add(k); RP.lit.push(e); } };
  add(RP.rows[c], 'cur'); add(RP.paths[c], 'hot');
  for (let p = L[c].p; p >= 0; p = L[p].p) { add(RP.rows[p], 'anc'); add(RP.paths[p], 'hot'); }
  rpReveal();
}
function rpReveal() {                                                                         // the current row in the visible part of the list, by numbers
  const c = RP.cur; if (c < 0 || !RP.shown) return;
  const R = RP.ROW, h = RP.h || rpList.clientHeight, t = rpList.scrollTop, y = c * R;
  if (y < t) rpList.scrollTop = Math.max(0, y - R); else if (y + R > t + h) rpList.scrollTop = y + 2 * R - h;
}
function rpSync() {                                                                           // after each draw(): is the panel shown, has the list or the current block changed
  const show = !!(RAIL.mm && cur && RAIL.doc === cur && railLangOf(cur.path) && RAIL.list.length);
  if (show !== RP.shown) {
    RP.shown = show; rpEl.hidden = !show; document.documentElement.classList.toggle('rail-on', show); RP.cur = -2;
    if (edFull) queueMicrotask(() => { relayout(); try { mapLayout(); } catch (e) {} });  // the code area got narrower or wider: the widths again, before this frame is painted
  }
  if (!show) return;
  if (RAIL.list !== RP.list) { const k = rpKey(RAIL.list); if (k !== RP.key || RP.rows.length !== RAIL.list.length) { RP.key = k; rpBuild(); } else rpNums(); }
  if (RAIL.cur !== RP.cur) rpMark();
}
new ResizeObserver(() => { RP.h = rpList.clientHeight; rpReveal(); }).observe(rpList);
rpRows.addEventListener('mousedown', e => {                                                  // a click on a row: to the function, the focus stays in the code
  const r = e.target.closest('.rp-it'); if (!r || e.button !== 0) return; e.preventDefault();
  const o = RP.list && RP.list[+r.dataset.i]; if (o) gotoLine(o.a + 1);
});
// the switch in the left menu, after «подсветка»; the red button hides only the panel; Cmd+B / Ctrl+B (typing.js) both ways
const rpBtn = document.createElement('button'); rpBtn.id = 'rpBtn'; rpBtn.type = 'button'; rpBtn.title = 'Минимап: дерево функций файла · Cmd/Ctrl+B';
$('hlBtn').after(rpBtn);
function rpPaintBtn() { rpBtn.textContent = 'минимап'; rpBtn.classList.toggle('off', !RAIL.mm); }
function railPanelSet(on) { RAIL.mm = on ? 1 : 0; lsSet('beacon-rail', RAIL.mm); RAIL.doc = null; RAIL.ln = -1; rpPaintBtn(); draw(); }
rpBtn.addEventListener('click', () => railPanelSet(!RAIL.mm));
$('railX').addEventListener('mousedown', e => e.preventDefault()); $('railX').addEventListener('click', () => railPanelSet(0));   // the caret keeps its field
rpPaintBtn(); drawAfter.push(rpSync);
