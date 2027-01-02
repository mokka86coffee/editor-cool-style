'use strict';
// ---- the errors of the file in «камин», all of them: a disc with their number, a petal round it for each, the list on the rim of the big disc like the hours of a dial, a thread from each to its word; the rest of the code goes pale (kmDim). The view of the
// show for diag-show.js, a part of KM_ERR: what is in the list, when it opens and goes, the keys and the window of one error are there ----
// The rows and the turn of a long list are kmRimList (rim.js), as those of the functions; a row is one button, the phrase and the lens. One row is chosen: by the mouse on it or on its word; the code stands meanwhile, no window opens by a row.
// A click: the list goes, the code comes to the error (42 % of the height), its window stays there. What stands in the same place closes the list (kmEdSync), its button closes them (kmEdRoom).
// A scroll writes the threads of the words in sight alone; the mask goes with the code. At rest no frame, no timer but the one of the show (DG_T.hold). Loaded after dial.js ----
const KM_ED = kmRimList({ Y: 306, held: false, row: i => kmEdRow(i), from: () => 52 });
const kmEd = { o: null, sel: 0, x1: 0, th: new Map(), gs: [], calm: false };                  // o: the show drawn (dgOn); sel: the chosen one; x1: the left edge of the code; th: the threads in the document, by number; gs: the pieces of each petal; calm: the rows come without their motion
const KM_EDC = { light: { error: ['#d60c2e', '#fa4252', [214, 12, 46], [250, 66, 82], [118, 2, 24]], warn: ['#eea600', '#ffd02e', [238, 166, 0], [255, 208, 46], [156, 98, 0]] },
  dark: { error: ['#ec1e42', '#ff5c6a', [236, 30, 66], [255, 92, 106], [132, 6, 32]], warn: ['#f4b20c', '#ffda4e', [244, 178, 12], [255, 218, 78], [150, 98, 0]] } };   // the two colours of a thread; those of a petal: the cut, its other end, its shadow
const KM_EDP = 30, KM_EDT = 12;                                                              // the petals there is room for; more threads than that are one line each
Object.assign(KM_ERR, {
  lay: list => ({ html: '<div id="dgMove"></div><div id="kmErrs"><svg id="kmEdT" aria-hidden="true"></svg><button type="button" id="kmEdD" tabindex="-1" title="закрыть"><i></i><b></b></button><div class="pt"></div><div id="kmEdW"><div id="kmEdH"></div></div></div><div id="dgPop"></div>', items: list, ty: 0, live: null,
    sev: list.some(m => dgSev(m) === 'error') ? 'error' : 'warn' }),
  sparks() {}, still() {}, ride: o => kmEdRide(o), seat: o => kmEdSeat(o), go: m => kmEdGo(m),
});
function kmEdTell() {                                                                         // a picture has come or gone; after the functions have gone or come back (rail-panel.js)
  const o = dgOn && dgOn.items && dgView === KM_ERR ? dgOn : null; if (o === kmEd.o) return;
  if (kmEd.o) { if (KM_ED.held) removeEventListener('wheel', kmEdWheel, true); KM_ED.held = false; kmEd.th.clear(); KM_ED.rows.clear(); kmEd.gs = []; edIn.classList.remove('only-error', 'only-warn'); if (kmDm.at && kmDm.at[3]) kmDim(null); }
  kmEd.o = o; if (!o) return;
  const root = $('kmErrs'), kinds = new Set(o.items.map(dgSev)), kind = kinds.size > 1 ? 'all' : [...kinds][0]; kmEd.sel = 0; kmEd.calm = false; KM_ED.turn = 0; KM_ED.win = $('kmEdW'); KM_ED.hold = $('kmEdH'); kmEdBuild();
  root.addEventListener('mouseover', e => { const b = e.target.closest('[data-j]'); if (b) kmEdPick(+b.dataset.j); });
  root.addEventListener('click', e => { const b = e.target.closest('button'); if (!b) return; if (b.id) dgOff(); else dgGo(o.items[+b.dataset.j]); });
  if (KM_ED.held = KM_ED.long) addEventListener('wheel', kmEdWheel, { capture: true, passive: false });
  if (kind !== 'all') edIn.classList.add('only-' + kind); kmDim(0, 0, .27, false, kind);
}
const kmEdWheel = e => { if (kmRimWheel(KM_ED, e)) kmEdThreads(); };
function kmEdBuild() {                                                                        // once when it opens, and for another theme
  const o = kmEd.o, list = o.items, n = list.length, kind = SC().kamin, T = KM_MAT[kind], cx = Math.max(196, W * .165), cy = 178, d = $('kmEdD'), pt = d.nextSibling, P = Math.min(n, KM_EDP), st = Math.min(27, 340 / P);
  d.style.left = cx - 50.5 + 'px'; d.style.top = cy - 50.5 + 'px'; kmVol(d, 50, 12, T); kmVol(d.firstChild, 32, 6, { ...T, hi: T.hi * .8, lo: T.lo * .8, ed: T.ed * .8 }, true); d.lastChild.textContent = n;
  const lens = (_, j) => { const a = 180 - (j - (P - 1) / 2) * st, r = a * Math.PI / 180; return kmLens(km2(Math.sin(r) * 58), km2(-Math.cos(r) * 58), 27, a, 76); }, all = Array.from({ length: P }, lens); kmEd.gs = Array(n);
  pt.style.left = cx + 'px'; pt.style.top = cy + 'px';
  pt.innerHTML = ['error', 'warn'].map(v => { const c = KM_EDC[kind][v], G = all.filter((_, j) => dgSev(list[j]) === v).flat(); return G.length ? `<svg data-v="${v}">${kmPieces(G, 'kmE' + v[0], { ...KM_PAPER[kind], o1: c[2], o2: c[3], o3: c[4] }, 2.2).replace(/x="-\d+%" y="-\d+%" width="\d+%" height="\d+%"/g, 'x="-300%" y="-300%" width="700%" height="700%"')}</svg>` : ''; }).join('');   // the box of the blur is for a large figure, a petal is 27 px
  for (const s of pt.children) { const g = s.querySelectorAll(':scope > g'); let k = 0; for (let j = 0; j < P; j++) if (dgSev(list[j]) === s.dataset.v) kmEd.gs[j] = [g[k++], g[k++]]; }
  kmEd.x1 = kmCodeX(); kmEd.th.clear(); $('kmEdT').textContent = ''; kmRimFit(KM_ED, n); kmEd.calm = true; kmEdMark(true); kmEdThreads();
}
function kmEdRow(i) {
  const m = kmEd.o.items[i], b = document.createElement('button'), at = [...KM_ED.rows.keys()][0] || 0; b.type = 'button'; b.tabIndex = -1; b.dataset.j = i; b.className = dgSev(m) + (i === kmEd.sel ? ' y' : '') + (kmEd.calm ? '' : ' in'); b.title = dgText(m);
  b.innerHTML = `<span><u>${m.line}</u>${dgPhrase(m)}</span><i></i>`; b.style.transform = kmRimPut(KM_ED, i); if (!kmEd.calm) b.style.setProperty('--i', i - at); return b;   // they come one after another, those that are seen
}
function kmEdMark(on) { const j = kmEd.sel, b = KM_ED.rows.get(j), t = kmEd.th.get(j); if (b) b.classList.toggle('y', on); for (const g of kmEd.gs[j] || []) g.classList.toggle('y', on); if (t) t.key = ''; }
function kmEdPick(j) { if (j === kmEd.sel || j < 0) return; kmEdMark(false); kmEd.sel = j; kmRimTo(KM_ED, j); kmEdMark(true); kmEdThreads(); }
// ---- the threads: from the rim, 22 px inside of it, to 2 px before the word, at its stroke. By numbers alone; the scroll to the side is the one dgMoved has read ----
function kmEdThreads() {
  const o = kmEd.o; if (!o) return; const svg = $('kmEdT'), L = o.items, R = kmRim()[2] - 22, y0 = ru.top + edPad - drawRaw + LH / 2, c = KM_EDC[SC().kamin]; if (!c) return;
  const a = kmErFind(L, r => y0 + r * LH > ru.top + 12), b = kmErFind(L, r => y0 + r * LH >= ru.bot - 24), many = b - a > KM_EDT, one = v => Math.max(0, Math.min(1, v));
  for (const [j, t] of kmEd.th) if (j < a || j >= b) { t.g.remove(); kmEd.th.delete(j); }
  for (let j = a; j < b; j++) {
    const m = L[j], an = kmRimAng(KM_ED, j) + KM_ED.turn, [l, p] = dgSpot(m), X = kmEd.x1 + colX(l, p ? p[0] : 0) - 2 - o.now[1], y = y0 + rowOf(m.line - 1) * LH, on = j === kmEd.sel, flat = many && !on, q = c[dgSev(m)];
    const f = kmRimSeen(KM_ED, an) && X > kmEd.x1 - 20 && X < W - 55 ? one((y - ru.top - 12) / 26) * one((ru.bot - 24 - y) / 40) : 0; let t = kmEd.th.get(j);
    if (!f) { if (t) { t.g.remove(); kmEd.th.delete(j); } continue; }
    if (t && t.flat !== flat) { t.g.remove(); t = null; }
    if (!t) {
      svg.insertAdjacentHTML('beforeend', `<g data-j="${j}">` + (flat ? `<path stroke="${q[0]}" stroke-width="1.2"/>` : `<linearGradient id="kmEt${j}" gradientUnits="userSpaceOnUse" y1="0" y2="0"><stop stop-color="${q[0]}"/><stop offset=".55" stop-color="${q[1]}" stop-opacity=".55"/><stop offset="1" stop-color="${q[0]}"/></linearGradient><path stroke="url(#kmEt${j})" stroke-width="1.2"/><path stroke="url(#kmEt${j})" stroke-width=".7" opacity=".5"/>`) + '</g>');
      const g = svg.lastChild; kmEd.th.set(j, t = { g, flat, key: '', gr: g.querySelector('linearGradient'), ps: [...g.querySelectorAll('path')] });
    }
    const [x0, yr] = kmRimP(an, R), ye = y + 9.5, k = km2((X - x0) * .5), key = [x0, yr, X, ye, f, on].map(v => +(+v).toFixed(1)).join(); if (key === t.key) continue; t.key = key;
    const way = u => `M${km2(x0)} ${km2(yr)}C${km2(x0 + k)} ${km2(yr + u)} ${km2(X - k)} ${km2(ye + u)} ${km2(X)} ${km2(ye + .01)}`;
    t.ps[0].setAttribute('d', way(0)); if (!flat) { t.ps[1].setAttribute('d', way(-6) + way(6)); t.gr.setAttribute('x1', km2(x0)); t.gr.setAttribute('x2', km2(X + 1)); } t.g.style.opacity = km2(f * (on ? 1 : .5));
  }
}
// ---- the window of the error whose word is under the mouse, and the click ----
function kmEdSeat(o) {
  const m = o.items[o.i], p = $('dgPop'), w = dgWhere(m), asks = dgAsks([m]), html = diHtml(`<div class="one ${dgSev(m)}">${dgFullHtml(m, true, true)}</div>`, asks); kmEdPick(o.i); o.under = true; o.seat = o.now; o.y = w.Y; o.f = w.f;
  if (o.html !== html) p.innerHTML = o.html = html; p.style.cssText = dgUnder(Math.max(w.L, w.x0 - KM_ERR.side), w.x1, w.Y, w.L, w.R, w.T, w.B, diHigh(asks), KM_ERR.gap(), KM_ERR.wide) + (w.seen ? '' : ';visibility:hidden');
}
function kmEdRide(o) {                                                                        // a scroll: it goes with its word
  if (o.i < 0) return; const s = $('dgPop').style, dy = o.seat[0] - o.now[0], out = o.y + dy < o.f.top || o.y + dy > o.f.bottom ? 'hidden' : '';
  s.transform = `translate(${o.seat[1] - o.now[1]}px,${dy}px)`; if (s.visibility !== out) s.visibility = out;
}
function kmEdGo(m) {
  const ln = Math.min(nLines, m.line) - 1, l = dgLine(ln), c = Math.min(Math.max(0, m.col - 1), l.length);
  kmGlide(ln, .42, { c, ms: 520, done() { const p = $('dgPop'); if (dgPin === m && (!p || p.style.bottom)) dgPop(m); } });   // it was out of sight, or so low that it stood over its word: under it now
  const x = colX(l, c), w = edBody.clientWidth - GUT; if (x > w - 120) edBody.scrollLeft = x - w / 2;
}
// ---- what stands in the same place ----
function kmEdSync() { if (kmEd.o && (oc.on || gitOpen || ['cm', 'peek', 'rq'].some(id => !$(id).hidden))) dgOff(); }   // from kmSync, by kmDialSync
function kmEdRoom() { for (const k of KM_LEFT) if (k !== 'fun' && KMF[k][0]()) KMF[k][2](); }   // the button of the count: the functions only step aside, they come back
function kmEdFit() { if (kmEd.o) kmEdBuild(); }                                            // from kmDialFit: another theme of «камин»
dgAfter.push(kmEdTell); drawAfter.push(kmEdThreads);
