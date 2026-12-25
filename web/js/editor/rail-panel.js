'use strict';
// ---- «минимап»: the tree of the blocks of the file, with no plate round it (step 2 of the function rail) ----
// It reads only what rail.js keeps (RAIL.list, RAIL.cur) and builds nothing of its own. Two views of the code area that are not the whole window:
// the tree hangs left of the code, over the menu, centred on the code window by the css (its real height goes there as --edb); the whole window (`html.edfull`): on the left, the code moved right
// by its width (`html.rail-on`, rail-panel.css; the widths are measured again by relayout()). The rows are built again only when the list changes,
// the current one only moves classes; the branches are one svg inside the scrolled list. The box is as tall as its tree (--rph, capped by the css).
// In the whole window a soft dark lies under the names along their silhouette (#railVeil), a still canvas: painted again only when the list, the size or
// the scroll changes. Those three only leave a mark (rpVeilDue); the measuring and the painting are done in the next frame of the scene (rpTick from
// drawFrame, stage.js) or, while the scene's loop is stopped, in one frame asked for here. Nothing on the key's path reads the layout for it.
// Between the dark and the names falls the golden rain (#railRain): threads of light with a spark at the end, some with a star. It is painted from
// the same rpTick and only while rpRainOn() holds; three sprites are drawn once, a frame is one clearRect and drawImage calls, no gradients.
// Over the rain, under the names, lies a second still canvas (#railShade), a narrower shape of the same silhouette: it quiets the rain at the names
// and leaves it as it is on the free space right of them. It is painted by the same mark as the dark, never by the rain.
const RP = { list: null, key: '', builds: 0, cur: -2, shown: false, rows: [], paths: [], lit: [], h: 0, ROW: 34,
  w: 0, TOP: 35, LEFT: 11, due: false, raf: 0, ends: [], full: edFull, lw: 0, edb: 0, veils: 0, rain: false, rainDraws: 0 };   // TOP, LEFT: where the list starts in the box (its padding, set below); ends: the right end of each name, 0 until the row is first in view; full, lw: the view and the width of the list they are for; edb: the height of the code window
const rpEl = document.createElement('nav'); rpEl.id = 'rail'; rpEl.hidden = true; rpEl.setAttribute('aria-label', 'Функции файла');
rpEl.innerHTML = '<canvas id="railVeil" aria-hidden="true"></canvas><canvas id="railShade" aria-hidden="true"></canvas><div id="railList"><svg id="railWire" aria-hidden="true"></svg><div id="railRows"></div></div>';
rpEl.style.paddingTop = RP.TOP + 'px'; rpEl.style.paddingLeft = RP.LEFT + 'px';
$('top').appendChild(rpEl);
function rpPlace(c, x, y) { c.style.left = x + 'px'; c.style.top = y + 'px'; }                // where a canvas stands in the box: once, when it is made; the numbers are only here, not in the css
const rpList = $('railList'), rpWire = $('railWire'), rpRows = $('railRows');
function rpHash(s, i) { let h = (2166136261 ^ (i * 2654435761)) >>> 0; for (let k = 0; k < s.length; k++) h = Math.imul(h ^ s.charCodeAt(k), 16777619); return (h >>> 0) / 4294967296; }
// the hues of the dots and branches (the names stay one grey): the block-frame palette (rail.js RAIL_COLORS without the grey), 
// from the name's hash, a neighbour never gets the colour of the row above; the same list, the same colours
const RP_HUES = ['#4f86e0', '#7c6ad8', '#d98a3a', '#3fb3a0', '#d06a9a', '#5fae6a'];
function rpBuild() {                                                                          // the rows and the branches, once per new list
  // a node is two lines: the name, the line number under it. Each row gets a small fixed shift (0..8px) from its name and index, so the names
  // do not stand on one ruler and the tree does not «breathe» when it is built again; the branches are cubic curves with their own bend.
  const L = RAIL.list, R = RP.ROW, NY = 10, j = L.map((o, i) => Math.round(rpHash(o.name, i) * 8)), x = i => L[i].d * 18 + 10 + j[i], y = i => i * R + NY;
  let h = '';
  let pk = -1;
  const cols = []; for (let i = 0; i < L.length; i++) { const o = L[i]; let k = Math.floor(rpHash(o.name, 31) * RP_HUES.length); if (k === pk) k = (k + 1) % RP_HUES.length; pk = k; cols[i] = RP_HUES[k];
    h += `<div class="rp-it" data-i="${i}" data-d="${o.d}" style="--d:${o.d};--j:${j[i]}px;--c:${RP_HUES[k]}"><span class="nm">${esc(o.name)}</span><span class="ln">${o.a + 1}</span></div>`; }
  rpRows.innerHTML = h; RP.rows = Array.from(rpRows.children);
  let s = '', tops = [];
  for (let i = 0; i < L.length; i++) { const o = L[i];
    if (o.p < 0) { tops.push(i); continue; }
    const r = rpHash(o.name, i + 7), px = x(o.p), py = y(o.p) + 4, cx = x(i) - 4.5, cy = y(i), b = (r - .5) * 9, k = .3 + r * .35, w = Math.max(.7, 1.5 - o.d * .25).toFixed(2);
    const d = `M${px} ${py}C${(px + b).toFixed(1)} ${(py + (cy - py) * k).toFixed(1)} ${(px + b * .25 + 1).toFixed(1)} ${cy} ${cx} ${cy}`;
    s += `<path class="br" data-i="${i}" style="--c:${cols[i]}" stroke-width="${w}" d="${d}"/><path class="gl" style="--c:${cols[i]}" d="${d}"/>`; }
  if (tops.length > 1) { let d = `M${x(tops[0])} ${y(tops[0]) + 4}`;                       // the spine of the top level: a slow wave from dot to dot
    for (let t = 1; t < tops.length; t++) { const a = tops[t - 1], c = tops[t], w = (rpHash(L[c].name, c) - .5) * 10, m = (y(a) + y(c)) / 2;
      d += `C${x(a) + w} ${m} ${x(c) - w} ${m} ${x(c)} ${y(c) - 4}` + (t < tops.length - 1 ? `M${x(c)} ${y(c) + 4}` : ''); }
    s = `<path class="sp" d="${d}"/>` + s; }
  rpWire.setAttribute('height', L.length * R); rpWire.style.height = L.length * R + 'px'; rpWire.innerHTML = s;
  rpEl.style.setProperty('--rph', (L.length * R + 34 + 18) + 'px');                          // the panel as tall as its tree (the css caps it)
  RP.paths = []; for (const e of rpWire.querySelectorAll('path.br')) RP.paths[+e.dataset.i] = e;
  RP.list = L; rpEndsNew(); RP.cur = -2; RP.lit = []; RP.builds++;
}
function rpEndsNew() { RP.ends = RP.rows.map(() => 0); rpVeilDue(); }                             // another list, view or width: the names are measured again, the dark is new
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
  if (edFull !== RP.full) { RP.full = edFull; rpEndsNew(); }
  const show = !!(RAIL.mm && cur && RAIL.doc === cur && railLangOf(cur.path) && RAIL.list.length);
  if (show !== RP.shown) {
    RP.shown = show; rpEl.hidden = !show; document.documentElement.classList.toggle('rail-on', show); RP.cur = -2; rpVeilDue();
    if (edFull) queueMicrotask(() => { relayout(); try { mapLayout(); } catch (e) {} });  // the code area got narrower or wider: the widths again, before this frame is painted
  }
  if (!show) return;
  if (RAIL.list !== RP.list) { const k = rpKey(RAIL.list); if (k !== RP.key || RP.rows.length !== RAIL.list.length) { RP.key = k; rpBuild(); } else rpNums(); }
  if (RAIL.cur !== RP.cur) rpMark();
}
new ResizeObserver(() => { const h = rpList.clientHeight, w = rpList.clientWidth; if (w && w !== RP.lw) { RP.lw = w; rpEndsNew(); } if (h !== RP.h) { RP.h = h; rpVeilDue(); } rpReveal(); }).observe(rpList);
// the height of the code window in the two smaller views (.ed is as tall as it): a file of a few lines has a lower one than --edh. .ed, not .ed-body: it stands
// higher in the page than the list, so the list's own observer still runs in the same frame
new ResizeObserver(([e]) => { const h = e.contentRect.height; if (!edFull && h && h !== RP.edb) { RP.edb = h; rpEl.style.setProperty('--edb', h + 'px'); } }).observe($('ed'));
rpList.addEventListener('scroll', rpVeilDue, { passive: true });
// ---- the soft dark under the names ----
const rpVeil = $('railVeil'), rpShade = $('railShade'), RP_VM = 120, rpR = document.createRange();                       // RP_VM: how far the canvas goes out of the box on each side, room for the blur
rpPlace(rpVeil, -RP_VM, -RP_VM); rpPlace(rpShade, -RP_VM, -RP_VM);
const rpSeen = () => RP.shown && W > 860;                                                     // in a narrow window the css hides the panel
function rpVeilDue() {                                                                        // only a mark; a frame of our own only when the scene's loop will not come
  RP.due = true;
  if (!RP.raf && !running && rpSeen()) RP.raf = requestAnimationFrame(() => { RP.raf = 0; if (RP.due) rpVeilPaint(); });
}
function rpInView(h, st) { const R = RP.ROW, n = RP.ends.length, a = Math.max(0, Math.min(n - 1, Math.floor(st / R))); return [a, Math.max(a, Math.min(n - 1, Math.ceil((st + h) / R) - 1))]; }   // the first and the last row in view
function rpOutline(h, st, m, coverEnds) {                                                            // the silhouette of the rows in view: down the right side m px past the end of each name, back up a wavy left side; coverEnds: the first and the last row covered as the others
  const R = RP.ROW, X = RP.LEFT, Y = RP.TOP, [a, b] = rpInView(h, st), e = RP.ends;
  const top = [X - 24, Y - 34], out = coverEnds ? [top, top] : [[X + 40, Y - 26]];
  if (coverEnds) out.push([X + m + e[a], Y - 34], [X + m + e[a], Y - 34]);
  for (let i = a; i <= b; i++) { const p = e[i], q = e[Math.max(a, i - 1)], s = e[Math.min(b, i + 1)]; out.push([X + m + Math.max(p, (p * 2 + q + s) / 4), Y + Math.max(0, Math.min(h, i * R - st + 14))]); }
  if (coverEnds) { const y = Y + Math.min(h, (b + 1) * R - st) + 30, q = [X + m + e[b], y], l = [X - 24, y]; out.push(q, q, l, l); }
  else out.push([X + 70, Y + h + 22]); for (let k = coverEnds ? 9 : 10; k >= (coverEnds ? 1 : 0); k--) out.push([X - 24 + Math.sin(k * 1.3) * 6, Y + h * k / 10]);
  return out;
}
function rpShape(c, w, ht, p, color, blur, times) {                                            // one blurred shape by the points p, at half the resolution; more times: denser, the edge still soft
  const cw = Math.ceil(w / 2), ch = Math.ceil(ht / 2), g = c.getContext('2d'), n = p.length, mx = (a, b) => (a[0] + b[0]) / 2, my = (a, b) => (a[1] + b[1]) / 2;
  if (c.width !== cw || c.height !== ch) { c.width = cw; c.height = ch; c.style.width = cw * 2 + 'px'; c.style.height = ch * 2 + 'px'; } else { g.setTransform(1, 0, 0, 1, 0, 0); g.clearRect(0, 0, cw, ch); }
  g.setTransform(.5, 0, 0, .5, RP_VM / 2 - 2000, RP_VM / 2);                                  // the shape itself is drawn off the canvas, only its shadow falls on it
  g.shadowColor = color; g.shadowBlur = blur; g.shadowOffsetX = 2000; g.fillStyle = '#fff';
  g.beginPath(); g.moveTo(mx(p[n - 1], p[0]), my(p[n - 1], p[0])); for (let i = 0; i < n; i++) { const q = p[(i + 1) % n]; g.quadraticCurveTo(p[i][0], p[i][1], mx(p[i], q), my(p[i], q)); } g.closePath();
  for (let i = 0; i < times; i++) g.fill();
}
function rpCut(c, x1, x2) {                                                                   // the drawn shape fades out from x1 to x2 (px from the canvas's left) and is gone right of it
  const g = c.getContext('2d'); g.save(); g.setTransform(.5, 0, 0, .5, 0, 0); g.shadowColor = 'transparent'; g.globalCompositeOperation = 'destination-in';
  const f = g.createLinearGradient(x1, 0, x2, 0); f.addColorStop(0, '#000'); f.addColorStop(1, 'transparent'); g.fillStyle = f; g.fillRect(0, 0, c.width * 2, c.height * 2); g.restore();
}
function rpVeilPaint() {                                                                      // in a frame: the sizes, the ends of the names that came into view for the first time since the list was built, then the dark and the shade over the rain
  if (!rpSeen()) return;                                                                     // the mark stays until the panel is seen
  RP.due = false; const h = RP.h = rpList.clientHeight, st = rpList.scrollTop; RP.w = rpEl.offsetWidth; if (!h || !RP.rows.length) return;
  const [a, b] = rpInView(h, st); let x0 = null;
  for (let i = a; i <= b; i++) if (!RP.ends[i]) { x0 = x0 || rpRows.getBoundingClientRect(); rpR.selectNodeContents(RP.rows[i].firstChild);   // .nm is as wide as its row: the text is measured by a Range
    RP.ends[i] = Math.min(x0.width - 6, rpR.getBoundingClientRect().right - x0.left); }
  const w = RP.w + 2 * RP_VM, ht = rpEl.offsetHeight + 2 * RP_VM;
  if (edFull) rpShape(rpVeil, w, ht, rpOutline(h, st, 44), 'rgba(5,8,13,.93)', 30, 3);
  rpShape(rpShade, w, ht, rpOutline(h, st, 44, true), 'rgba(5,8,13,.92)', 20, 1); RP.veils++;
  rpCut(rpShade, RP_VM + RP.w - 14, RP_VM + RP.w + 4);                                        // the ruler of the line numbers starts 6px right of the box
}
// ---- the golden rain ----
const RR = { N: 64, UP: 230, DOWN: 60, SIDE: 40, cv: null, g: null, sp: null, D: 0, dpr: 0, w: 0, h: 0, L: [] };   // threads; how far the canvas goes out of the list up (the longest tail), down and to the sides; dpr: the pixel ratio the canvas was sized for, D: the density it got
const rpRainOn = () => rpSeen() && !edFull && !gitOpen && fxOn();                              // the only place that decides; a hidden tab and a scene off the screen stop the loop itself
function rpSprite(w, h, k, paint) { const c = document.createElement('canvas'); c.width = Math.ceil(w * k); c.height = Math.ceil(h * k); const g = c.getContext('2d'); g.scale(c.width / w, c.height / h); paint(g); return c; }
function rpRainMake() {                                                                       // on the first frame of the rain: the canvas, the threads (the same ones every time)
  const c = RR.cv = document.createElement('canvas'), r = mulberry(5); c.id = 'railRain'; c.setAttribute('aria-hidden', 'true'); rpPlace(c, -RR.SIDE, RP.TOP - RR.UP); rpEl.insertBefore(c, rpShade); RR.g = c.getContext('2d');
  for (let i = 0; i < RR.N; i++) { const s = r(); RR.L.push({ u: (i + r() * .8) / RR.N, at: r(), len: 60 + r() * 110, p: r() * 6.28, v: 26 + s * 40, star: s > .85, x: 0, e: 0 }); }
}
function rpRainSize() {                                                                       // a new size of the box or another pixel ratio: the canvas, the places of the threads, the sprites
  const w = RP.w + 2 * RR.SIDE, h = RP.h + RR.UP + RR.DOWN, D = Math.min(DPR, Math.sqrt(810000 / (w * h))), c = RR.cv;   // 0.81 Mpx at most: a very tall tree gets a slightly softer rain
  c.width = Math.round(w * D); c.height = Math.round(h * D); c.style.width = w + 'px'; c.style.height = h + 'px'; RR.g.setTransform(D, 0, 0, D, 0, 0);
  for (const n of RR.L) { n.x = RR.SIDE - 34 + n.u * (RP.w + 68); n.e = Math.min(1, n.x / 45) * Math.min(1, Math.max(0, (w - n.x) / 60)); }   // e: it fades to the sides
  if (RR.D !== D) RR.sp = {
    line: rpSprite(1, 170, D, g => { const q = g.createLinearGradient(0, 0, 0, 170); q.addColorStop(0, 'rgba(255,190,110,0)'); q.addColorStop(1, 'rgba(255,205,140,.55)'); g.fillStyle = q; g.fillRect(0, 0, 1, 170); }),
    spark: rpSprite(9, 9, D * 2, g => { const q = g.createRadialGradient(4.5, 4.5, 0, 4.5, 4.5, 4.5); q.addColorStop(0, '#fff'); q.addColorStop(.2, 'rgba(255,190,110,.8)'); q.addColorStop(.5, 'rgba(255,190,110,.18)'); q.addColorStop(1, 'rgba(255,190,110,0)'); g.fillStyle = q; g.fillRect(0, 0, 9, 9); }),
    star: rpSprite(14, 14, D * 2, g => { g.fillStyle = '#fff'; g.beginPath(); for (let k = 0; k < 8; k++) { const a = k * Math.PI / 4, m = k % 2 ? 7 * .16 : 7; g.lineTo(7 + Math.cos(a) * m, 7 + Math.sin(a) * m); } g.fill(); }) };
  RR.D = D; RR.dpr = DPR; RR.w = RP.w; RR.h = RP.h;
}
function rpRain(t) {
  if (!RR.cv) rpRainMake();
  if (RR.w !== RP.w || RR.h !== RP.h || RR.dpr !== DPR) rpRainSize();
  const g = RR.g, H0 = RP.h, Y = RR.UP, S = RR.sp, run = H0 + 160;
  g.clearRect(0, 0, RP.w + 2 * RR.SIDE, H0 + RR.UP + RR.DOWN);
  for (const n of RR.L) {
    const d = (n.at * run + t * n.v) % run, y = d - 60, c = y < 0 ? 0 : y > H0 ? H0 : y;       // y: the head, from the top of the list; it is born 60px above it and is out 60px below
    const a = .75 * n.e * Math.min(1, (c + 35) / 45) * Math.min(1, (H0 + 30 - c) / 40) * Math.min(1, Math.max(0, (H0 + 60 - y) / 90)) * Math.min(1, d / 30);   // the last factor: it comes up softly, not at once
    if (a < .004) continue;
    const k = .6 + .4 * Math.sin(t * 7 + n.p);
    g.globalAlpha = a; g.drawImage(S.line, n.x - .5, Y + y - n.len, 1, n.len);
    g.globalAlpha = a * k; g.drawImage(S.spark, n.x - 4.5, Y + y - 4.5, 9, 9);
    if (n.star) { const r = 7 * k; g.globalAlpha = a; g.drawImage(S.star, n.x - r, Y + y - r, 2 * r, 2 * r); }
  }
  RP.rainDraws++;
}
function rpTick(t) {                                                                          // every frame of the scene (drawFrame, stage.js): the dark first, it stays with the effects off
  if (!rpSeen()) return;
  if (RP.due) rpVeilPaint();
  const on = rpRainOn() && RP.h > 0;
  if (on !== RP.rain) { RP.rain = on; if (RR.cv) { RR.cv.hidden = !on; if (!on) RR.g.clearRect(0, 0, RR.w + 2 * RR.SIDE, RR.h + RR.UP + RR.DOWN); } }
  if (on) rpRain(t);
}
rpRows.addEventListener('mousedown', e => {                                                  // a click on a row: to the function, the focus stays in the code
  const r = e.target.closest('.rp-it'); if (!r || e.button !== 0) return; e.preventDefault();
  const o = RP.list && RP.list[+r.dataset.i]; if (o) gotoLine(o.a + 1);
});
function railPanelSet(on) { RAIL.mm = on ? 1 : 0; lsSet('beacon-rail', RAIL.mm); railReset(); }   // no menu item, no button: only the key, Alt+E (typing.js); the choice is kept
drawAfter.push(rpSync);
