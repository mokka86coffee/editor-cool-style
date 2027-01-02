'use strict';
// ---- the plate of «камин» (#kmMap) instead of the minimap «созвездие»: a disc at the right edge of the window, the file goes round it, a ray for a line (past 130 lines a ray for a group of them);
// a ray with a message is long and ends with a bead. The disc is painted once for a theme and a size, the rays are made from what the minimap is made of (mapData, the marks, the messages, the
// matches) and only when that changes; a scroll repaints the petal of the part on the screen on a small canvas, writes the number and moves the tone of the rays at the ends of the petal.
// The numbers are those of the mock-up. Loaded after ruler.js, before minimap.js, whose mapLayout says when the plate is shown ----
const KM_PL = { r: 74, ray: 98, k: .52, max: 130, hit: 152, bead: 157, room: 190 };          // the radii: of the disc, where the rays begin, of the mouse, of the beads; k: px for a character; room: what the plate takes of the width of the code
const pl = { on: false, cx: 0, cy: 0, x0: 0, y0: 0, n: 1, q: 1, m: 1, sp: 1, rays: [], at: [], i: 0, j: 0, a: 0, b: 0, num: '', s: null, d: null, seen: [], view: [], t: 0, drag: null, fn: null, builds: 0, views: 0 };
const kmMap = document.createElement('div'), kmMl = document.createElement('div'); kmMap.id = 'kmMap'; kmMl.id = 'kmMl'; kmMap.hidden = true; kmMap.setAttribute('aria-hidden', 'true'); kmMl.setAttribute('aria-hidden', 'true');
kmMap.innerHTML = '<canvas width="0" height="0"></canvas><canvas width="0" height="0"></canvas><b></b><i></i><svg><defs><radialGradient id="kmBd"><stop offset="0" stop-opacity=".21"/><stop offset=".27" stop-opacity=".18"/><stop offset=".52" stop-opacity=".1"/><stop offset=".78" stop-opacity=".03"/><stop offset="1" stop-opacity="0"/></radialGradient></defs><g></g><g></g></svg>';
$('ed').append(kmMap, kmMl);
const [kmPlC, kmPtC, kmPlN, kmPlHit, kmPlS] = kmMap.children, [, kmRays, kmBeads] = kmPlS.children, KM_NS = 'http://www.w3.org/2000/svg';
const kmTurn = l => pl.sp / 2 - l / (pl.m * pl.q) * pl.sp, kmPt = (r, t) => [pl.cx - Math.cos(t) * r, pl.cy - Math.sin(t) * r];   // the angle of a line (from 0, a part of one too), a point on the page

// shown or not: from mapLayout (minimap.js). True: it has changed, the width of the code is another
function kmMapShow(v) {
  if (v === pl.on) return false; pl.on = v; kmMap.hidden = !v;
  if (v) kmMapBuild(); else { clearTimeout(pl.t); pl.t = 0; pl.s = pl.d = pl.fn = null; pl.seen = []; pl.view = []; pl.rays = []; kmRays.textContent = kmBeads.textContent = ''; kmPlC.width = kmPlC.height = kmPtC.width = kmPtC.height = 0; kmMl.classList.remove('on'); }
  return true;
}
// the place, the disc and the bowl in it: a theme, a size (kmBuild, paper.js). The place depends on the window alone, a terminal does not move it
function kmMapBuild() {
  if (!pl.on) return; const q = Math.min(2, devicePixelRatio || 1), T = KM_TONE[SC().kamin]; if (!T) return;
  pl.cx = W - 21; pl.cy = Math.max(268, H * .31); pl.x0 = Math.floor(pl.cx - 170); pl.y0 = Math.floor(pl.cy - 170); pl.builds++;
  Object.assign(kmMap.style, { left: pl.x0 + 'px', top: pl.y0 + 'px', width: W - pl.x0 + 'px', height: '340px' });
  const x = pl.cx - pl.x0, y = pl.cy - pl.y0, size = (c, l, t, w, h) => { c.width = Math.round(w * q); c.height = Math.round(h * q); Object.assign(c.style, { left: l + 'px', top: t + 'px', width: w + 'px', height: h + 'px' }); const g = c.getContext('2d'); g.setTransform(q, 0, 0, q, -q * (pl.x0 + l), -q * (pl.y0 + t)); return g; };
  const g = size(kmPlC, 0, 0, W - pl.x0, 340); kmDisc(g, pl.cx, pl.cy, KM_PL.r, 13, T, T.plate); kmDisc(g, pl.cx, pl.cy, KM_PL.r * .6, 6, T, T.bowl, true);
  size(kmPtC, 60, 60, W - pl.x0 - 60, 220); kmPlS.setAttribute('viewBox', `${pl.x0} ${pl.y0} ${W - pl.x0} 340`);
  kmPlHit.style.clipPath = `circle(${KM_PL.hit}px at ${x}px ${y}px)`; kmPlN.style.left = x - 16 + 'px'; kmPlN.style.top = y + 'px';
  for (const o of pl.rays) o.key = ''; pl.seen = []; pl.view = []; kmMapSync();
}
// after every draw(). Another text, other marks, messages or matches: the rays; then the part on the screen
function kmMapSync(late) {
  if (!pl.on || !kmOn()) return;                                                             // on the way out of the theme: mapLayout comes later
  const dg = cur && cur.dg, text = pl.s !== starts || pl.d !== cur;
  if (text && pl.d === cur && nLines > MAP_BIG && late !== true) { clearTimeout(pl.t); pl.t = setTimeout(() => { pl.t = 0; kmMapSync(true); }, 150); }   // typing in a big file: in the first pause
  else {
    const now = [starts, cur, cur && cur.marks, kmFs() ? null : dg && dg.by, dg ? dg.edit : -1, mapHits(), cfLineSet()];
    if (!now.every((x, i) => x === pl.seen[i])) { if (text) mapData(); pl.s = starts; pl.d = cur; pl.seen = now; kmMapRays(now); }
  }
  const ln = kmLn(), v = [drawRaw, drawView, LH, edPad, FOLD.ver, ln, pl.n]; if (!v.every((x, i) => x === pl.view[i])) { pl.view = v; kmMapView(ln); }
}
// what a ray says, the heavier wins: 2 an error, 3 a warning, 4 a match, 6 a line of a conflict, 1 a changed line (also one beside removed ones), 5 a new one
const KM_RANK = [0, 2, 6, 5, 4, 1, 3];
function kmMapRays([, doc, mk, by, edit, hits, cfl]) {
  const n = pl.n = nLines, q = pl.q = Math.max(1, Math.ceil(n / KM_PL.max)), m = pl.m = Math.ceil(n / q), sp = pl.sp = Math.min(152, m * 2.6) * Math.PI / 180, { len, ind } = mmap, hit = new Set(hits ? hits.map(h => h.line - 1) : []), say = new Map();
  if (by) for (const [line, list] of by) { const i = line - 1; if (i < 0 || i >= n || edit >= 0 && i >= edit) continue; const o = list.find(o => !o.from); if (o) say.set(i, o); }
  const R = KM_PL.ray, z = KM_PL.k, f = v => v.toFixed(2);
  while (pl.rays.length > m) { const o = pl.rays.pop(); o.p.remove(); if (o.b) o.b.remove(); }
  while (pl.rays.length < m) { const p = document.createElementNS(KM_NS, 'path'); kmRays.appendChild(p); pl.rays.push({ p, b: null, key: '', cls: '', in: false, line: 0, msg: null }); }
  for (let k = 0; k < m; k++) {
    let a = 99, b = 0, kind = 0, line = k * q, msg = null;
    for (let i = k * q, e = Math.min(n, i + q); i < e; i++) {
      if (len[i]) { a = Math.min(a, ind[i]); b = Math.max(b, ind[i] + len[i]); }
      const w = say.get(i), g = mk ? mk[i] | (i === n - 1 && mk[n] & 8) : 0, t = w ? w.sev === 'error' ? 2 : 3 : hit.has(i) ? 4 : cfl && cfl.has(i) ? 6 : g & 2 ? 1 : g & 1 ? 5 : g & 12 ? 1 : 0;
      if (KM_RANK[t] > KM_RANK[kind]) { kind = t; line = i; msg = w || null; }
    }
    a = Math.min(a, b); b = Math.min(92, b); const o = pl.rays[k], bead = kind > 1 && kind < 5, t = kmTurn((k + .5) * q), key = [a, b, kind, m, q, n].join(); o.line = line; o.msg = msg; if (key === o.key) continue;
    o.key = key; const [x1, y1] = kmPt(bead ? R + 1 : R + a * z, t), [x2, y2] = kmPt(bead ? R + 53 : R + Math.max(a + 3, b) * z, t), cls = kind ? 'm' + kind : '';   // a blank line has no ray
    o.p.setAttribute('d', b || bead ? `M${f(x1)} ${f(y1)}L${f(x2)} ${f(y2)}` : ''); if (cls !== o.cls) { o.cls = cls; o.p.setAttribute('class', cls + (o.in ? ' in' : '')); }
    if (!bead) { if (o.b) o.b.remove(); o.b = null; continue; }
    const [x, y] = kmPt(KM_PL.bead, t); if (!o.b) { o.b = kmBeads.appendChild(document.createElementNS(KM_NS, 'g')); o.b._ray = o; }
    o.b.setAttribute('class', cls); o.b.innerHTML = `<circle class="sh" cx="${f(x - 1.5)}" cy="${f(y + 2.5)}" r="9.5"/><circle class="bd" cx="${f(x)}" cy="${f(y)}" r="4.4"/><circle class="ht" cx="${f(x)}" cy="${f(y)}" r="8.5"/>`;
  }
  pl.view = []; pl.i = pl.j = -1;
}
// the part on the screen, by what draw() has read: the lines, folded ones too, as mapFrame counts them
function kmMapView(ln) {
  const n = pl.n, hid = r => lineOf(Math.max(0, Math.min(nRows() - 1, Math.floor(r)))) - Math.max(0, Math.min(nRows() - 1, Math.floor(r))), row = y => { const r = (drawRaw + y - edPad) / LH; return Math.max(0, Math.min(n, r + hid(r))); };
  const a = pl.a = row(14), b = pl.b = Math.max(a, row(drawView - 34)), q = pl.q, i = Math.floor(a / q), j = Math.ceil(b / q); pl.views++;
  if (i !== pl.i || j !== pl.j) { pl.i = i; pl.j = j; pl.rays.forEach((o, k) => { const on = k >= i && k < j; if (on !== o.in) { o.in = on; o.p.classList.toggle('in', on); } }); }
  const num = String(ln >= a && ln <= b ? ln + 1 : Math.max(1, Math.round((a + b) / 2))); if (num !== pl.num) kmPlN.textContent = pl.num = num;
  // the petal: along the radius 85, no shorter than 4 px
  const all = pl.m * q, min = 4 / 85 / pl.sp * all; let l0 = a, l1 = b; if (l1 - l0 < min) { const c = Math.max(min / 2, Math.min(all - min / 2, (a + b) / 2)); l0 = c - min / 2; l1 = c + min / 2; } pl.p0 = l0; pl.p1 = l1;
  const g = kmPtC.getContext('2d'), k = kmPtC.width / parseFloat(kmPtC.style.width), O = [], I = []; let y0 = 1e9, y1 = -1e9;
  for (let s = 0; s <= 30; s++) { const t = kmTurn(l0 + (l1 - l0) * s / 30), w = 6.5 * Math.pow(Math.sin(Math.PI * s / 30), .6), A = kmPt(85 + w, t), B = kmPt(85 - w, t); O.push(A); I.push(B); y0 = Math.min(y0, A[1], B[1]); y1 = Math.max(y1, A[1], B[1]); }
  g.clearRect(pl.x0, pl.y0, 400, 400); const T = KM_TONE[SC().kamin], G = g.createLinearGradient(0, y0, 0, y1); G.addColorStop(0, T.fire[0]); G.addColorStop(1, T.fire[1]);
  g.beginPath(); O.concat(I.reverse()).forEach((p, s) => s ? g.lineTo(...p) : g.moveTo(...p)); g.closePath();
  g.fillStyle = G; g.shadowColor = `rgba(${T.sh},.3)`; g.shadowBlur = 4.8 * k; g.shadowOffsetX = -3 * k; g.shadowOffsetY = 4 * k; g.fill(); g.shadowColor = 'transparent';
  g.strokeStyle = `rgba(255,255,255,${T.petal})`; g.lineWidth = 1; g.stroke();
}
// how much of the width of the code the plate takes at the caret's row (reveal, view.js): 0 above and below it
function kmMapRoom(row) { if (!pl.on) return 0; const y = edBody.getBoundingClientRect().top + edPad + (row + .5) * LH - edBody.scrollTop; return Math.abs(y - pl.cy) < KM_PL.bead + LH ? KM_PL.room - 50 : 0; }

// ---- the mouse: a click brings the line to 46 % of the height, slowly; a drag at once; the caret and the focus stay. A bead of a message: the caret on its place, as in the minimap ----
const kmAng = e => Math.asin(Math.max(-1, Math.min(1, (pl.cy - e.clientY) / Math.max(1, Math.hypot(e.clientX - pl.cx, e.clientY - pl.cy))))), kmLineAt = e => (pl.sp / 2 - kmAng(e)) / pl.sp * pl.m * pl.q;
const kmMid = () => { const r = (edBody.scrollTop + edBody.clientHeight * .46 - edPad) / LH, k = Math.max(0, Math.min(nRows() - 1, Math.floor(r))); return r + lineOf(k) - k; };   // the line that is there now
function kmMapGo(l, soft) { l = Math.max(0, Math.min(pl.n - 1, l)); const i = Math.floor(l); edBody.scrollTo({ top: codeTo((rowOf(i) + l - i) * LH - edBody.clientHeight * .46), behavior: soft && !kmCalm.matches ? 'smooth' : 'auto' }); }
function kmFn(l) {                                                                         // the innermost function line l is in. The list is kept by rail.js while «подсветка» is on; without it the text is parsed at the first wish
  let L = RAIL.list; if (!(RAIL.on || RAIL.mm)) { if (!pl.fn || pl.fn.s !== starts) { let list = []; try { if (railLangOf(cur.path)) list = railParse(ta.value, railLangOf(cur.path)).list; } catch (e) {} pl.fn = { s: starts, list }; } L = pl.fn.list; }
  let s = ''; for (const o of L) if (l >= o.a && l <= o.b) s = o.name; return s;
}
const KM_SAY = ['', 'изменена', 'ошибка', 'предупреждение', 'найдено', 'новая', 'конфликт'];
function kmMapSay(e, ray) {
  if (!cur || !pl.rays.length) return; let l = Math.max(0, Math.min(pl.n - 1, Math.floor(kmLineAt(e)))); ray = ray || pl.rays[Math.floor(l / pl.q)]; const kind = +ray.cls.slice(1) || 0; if (kind) l = ray.line;   // a group speaks by the line it is coloured for
  const s = (i, t, c) => { const x = document.createElement('i'); x.textContent = t; if (c) x.className = c; return x; };
  kmMl.replaceChildren(kmFn(l) || lineText(l, ta.value).trim().slice(0, 34) || 'пусто', s(0, l + 1), ...kind ? [s(0, KM_SAY[kind], ray.cls)] : []);
  const [x, y] = kmPt(158, kmAng(e)); kmMl.style.left = x.toFixed(1) + 'px'; kmMl.style.top = y.toFixed(1) + 'px'; kmMl.classList.add('on');
}
const kmRayOf = e => { const g = e.target.closest && e.target.closest('#kmMap svg g g'); return g ? g._ray : null; };
kmMap.addEventListener('pointerdown', e => {
  if (e.button || !cur) return; e.preventDefault(); const r = kmRayOf(e); if (r && r.msg) { mapDgGo(r.msg.line, r.msg.col); return; }
  const l = r ? r.line : kmLineAt(e), pad = 6 / 85 / pl.sp * pl.m * pl.q, on = !r && l >= pl.p0 - pad && l <= pl.p1 + pad;   // the petal is taken 6 px beyond its ends
  pl.drag = { id: e.pointerId, by: on ? l - kmMid() : 0, x: e.clientX, y: e.clientY, go: false }; kmMap.setPointerCapture(e.pointerId); kmMap.classList.add('drag'); if (!on) kmMapGo(l, true); kmMapSay(e, r);
});
kmMap.addEventListener('mousedown', e => e.preventDefault());                              // the focus stays in the code
kmMap.addEventListener('pointermove', e => {
  const d = pl.drag; if (!d) return kmMapSay(e, kmRayOf(e)); if (d.id !== e.pointerId) return;
  if (!d.go && Math.hypot(e.clientX - d.x, e.clientY - d.y) < 3) return; d.go = true; kmMapGo(kmLineAt(e) - d.by); kmMapSay(e);
});
kmMap.addEventListener('pointerleave', () => { if (!pl.drag) kmMl.classList.remove('on'); });
for (const t of ['pointerup', 'pointercancel', 'lostpointercapture']) kmMap.addEventListener(t, e => { if (!pl.drag || pl.drag.id !== e.pointerId) return; pl.drag = null; kmMap.classList.remove('drag'); if (!kmMap.matches(':hover')) kmMl.classList.remove('on'); });
kmMap.addEventListener('wheel', e => { const u = e.deltaMode === 1 ? LH : 1; edBody.scrollTop += e.deltaY * u; edBody.scrollLeft += e.deltaX * u; }, { passive: true });
drawAfter.push(kmMapSync);
