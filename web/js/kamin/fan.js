'use strict';
// ---- the changed files of «камин» (#kmFan): a fan at the left edge over the butterfly — a disc with their number, a petal for each, as long as its change, and the name past the end of it. What has changed, the hover, the click and
// the caption are of radar.js (rd.chg, rdHovF, rdPick); here is the look. Six files are seen whole, one more pale past an end; the wheel over the fan turns it round without an end, a file a step.
// Nine nodes for any number of files: the place p is a whole number without bounds, its file list[p mod n], its node nodes[p mod 9]; past the ends a petal grows out of the disc or goes into it and pushes its name.
// kmFan: from rdPaint (the files are other ones, the theme) and kmFlyBuild (the size); kmFanCur: another open file (rdCur). Frames only while it turns, about .6 s, and each writes the transform and the opacity of the nodes alone;
// open, hover and the rest are CSS. At rest no frame and no timer. The numbers are those of the mock-up. Loaded after find.js, before fly.js ----
const KM_FN = { SEEN: 6, STEP: 20.5, X: -5, NODES: 9 };
const KN = { list: [], key: null, geo: '', nodes: [], big: 1, m: 0, U: 1, y: 186, r0: 50, pos: 0, to: 0, raf: 0, t: 0, acc: 0, cur: null, seen: null, over: null };   // pos: the place at the upper end now, to: where it goes; cur: the open file the fan was brought to; over: the node under the mouse
const kmFanEl = document.createElement('div'); kmFanEl.id = 'kmFan'; kmFanEl.setAttribute('aria-hidden', 'true'); kmFind.after(kmFanEl);
const kmFnMod = (a, n) => (a % n + n) % n, kmFnAng = s => (s - (KN.m - 1) / 2) * KM_FN.STEP;     // the angle of a place counted from the upper end, in degrees
const kmFnLong = f => (22 + 34 * Math.sqrt(kmFnSum(f) / KN.big)) * KN.U, kmFnSum = f => Math.max(0, f.add) + Math.max(0, f.del);   // −1: git gives no number (radar.js)

function kmFanMake() {
  const half = (i, s) => `<g filter="url(#kmFnS)"><path class="out" data-d="${s}"/></g><path class="cut" data-d="${s}"/><clipPath id="kmFnC${i}${s}"><path data-d="${s}"/></clipPath><g clip-path="url(#kmFnC${i}${s})"><g filter="url(#kmFnT)"><path class="in" data-d="${s}"/></g></g><path class="fl" data-d="${s}" vector-effect="non-scaling-stroke"/>`;
  kmFanEl.innerHTML = '<svg class="df"></svg><div id="kmFnZ"></div><div id="kmFnD"></div><div id="kmFnI"></div><b id="kmFnN"></b>'
    + Array.from({ length: KM_FN.NODES }, (_, i) => `<div class="kf" style="--i:${i}"><svg>${half(i, 0)}${half(i, 1)}<path class="hit" data-d="0"/><path class="hit" data-d="1"/></svg><button type="button" class="fv" tabindex="-1"><b><i></i><i></i></b><em></em><u>новый</u><s></s></button></div>`).join('');
  KN.nodes = [...kmFanEl.querySelectorAll('.kf')].map(el => {
    const svg = el.firstChild, fv = el.lastChild, [name, dir, , num] = fv.children, all = c => [...svg.querySelectorAll(c)];
    return { el, svg, fv, head: name.firstChild, tail: name.lastChild, dir, num, d: [0, 1].map(s => all(`[data-d="${s}"]`)), cut: all('.cut'), fl: all('.fl'), out: all('.out'), f: null, L: 0, slot: null, op: -1 };
  });
  const at = e => { const k = e.target.closest('.kf'); return k ? KN.nodes.find(o => o.el === k) : null; }, over = o => { KN.over = o; rdHovF(o ? o.f : null); };
  kmFanEl.addEventListener('mouseover', e => { if (rd.put !== e.clientX + ',' + e.clientY) { rd.put = ''; over(at(e)); } });   // put: where a click opened a file, as in the column (radar.js)
  kmFanEl.addEventListener('mouseleave', () => over(null));
  kmFanEl.addEventListener('mousedown', e => e.preventDefault());                            // the caret stays in the code
  kmFanEl.addEventListener('click', e => { const o = at(e); if (!o) return; rd.put = e.clientX + ',' + e.clientY; KN.over = null; rdPick(o.f); });
  kmFanEl.addEventListener('wheel', e => {
    if (e.ctrlKey) return; e.preventDefault(); if (KN.list.length <= KM_FN.SEEN) return rdWheelCode(e);
    const d = e.deltaY * (e.deltaMode ? LH : 1); if (d * KN.acc < 0) KN.acc = 0; KN.acc += d; if (Math.abs(KN.acc) > 34) { kmFanTo(KN.to + Math.sign(KN.acc)); KN.acc = 0; }
  }, { passive: false });
}

// ---- the size of the window, the theme, the number of places ----
function kmFanFit(kind) {
  const T = KM_MAT[kind], P = KM_PAPER[kind], U = KN.U = Math.min(1, H / 900, W / 1300), r = KN.r0 = 50 * U, y = KN.y = Math.min(186, H * .207), put = (id, q, h, dn) => { const e = $(id); Object.assign(e.style, { left: KM_FN.X - q - .5 + 'px', top: y - q - .5 + 'px', width: q * 2 + 1 + 'px', height: q * 2 + 1 + 'px' }); kmVol(e, q, h, T, dn); };
  put('kmFnD', r, 10); put('kmFnI', r * .6, 5, true); $('kmFnN').style.top = y - 9.5 + 'px'; Object.assign($('kmFnZ').style, { width: 290 * U + 'px', top: y - 168 + 'px' });
  for (const [k, v] of [['--sh', P.sh], ['--ed', P.ed]]) kmFanEl.style.setProperty(k, v);
  // the light stands still while the petals turn: the colours of both halves for each place, along the petal. side 0 is the upper one; h as in kmPieces (fly.js)
  const mix = (a, b, t) => `rgb(${a.map((v, k) => Math.round(v + (b[k] - v) * t))})`, grad = (id, at, st) => `<linearGradient id="${id}" ${at}>${st.map(([o, c]) => `<stop offset="${o}" stop-color="${c}"/>`).join('')}</linearGradient>`; let defs = ''; KN.lit = {};
  for (let s = -1; s <= KN.m; s++) KN.lit[s] = [-1, 1].map((side, j) => {
    const a = kmFnAng(s) * Math.PI / 180, h = Math.min(1, Math.max(0, -Math.sin(a) * side * .93 - Math.cos(a) * side * .36)), id = `kmFn${s + 1}${j}`, [x, y] = [Math.sin(a) / 2, Math.cos(a) / 2];
    defs += grad(id + 'f', `x1="0" x2="0" y1="${j ? 0 : 1}" y2="${j ? 1 : 0}"`, [[0, mix(P.hi, P.lo, h * .1 + (1 - h) * .035)], [.34, mix(P.hi, P.lo, h * .3)], [1, mix(P.hi, P.lo, h * .92)]])
      + grad(id + 'o', `x1="${km2(.5 - x)}" y1="${km2(.5 - y)}" x2="${km2(.5 + x)}" y2="${km2(.5 + y)}"`, [[0, mix(P.o3, P.o1, .18 + h * .82)], [1, mix(P.o3, P.o2, .22 + h * .78)]]);
    return { id, sa: km2(P.sa * (1 - h * .55)), rim: km2(P.rim * (.35 + h * .65)) };
  });
  const blur = (id, v) => `<filter id="${id}" filterUnits="userSpaceOnUse" x="-60" y="-70" width="190" height="140"><feGaussianBlur stdDeviation="${v}"/></filter>`;
  kmFanEl.firstChild.innerHTML = `<defs>${blur('kmFnS', 9)}${blur('kmFnT', 2)}${defs}</defs>`; for (const o of KN.nodes) o.slot = null;
}
// how long a name may be on a place, D from the middle of the disc: to the top of the window, the rim, the field of the search with its switches, the butterfly and the outer sickle
function kmFanRoom(s, D) {
  const a = kmFnAng(s) * Math.PI / 180, b = a * .6, [cx, cy, R] = kmRim(), U = Math.min(H / 900, W / 1300), fx = parseFloat(kmFsF.style.left), fw = parseFloat(kmFsF.style.width), fy = parseFloat(kmFsF.style.top) + 19, t = kmRimT(fy), y1 = H * .59, sx = 26 + 207 * U;
  let n = 0; for (; n < 320; n += 4) {
    const x = KM_FN.X + Math.cos(a) * D + Math.cos(b) * n, y = KN.y + Math.sin(a) * D + Math.sin(b) * n, dx = fx + fw - x, dy = fy - y, along = dx * Math.cos(t) + dy * Math.sin(t), off = dx * Math.sin(t) - dy * Math.cos(t);
    if (y < 14 || Math.hypot(x - cx, y - cy) < R + 30 || along > -8 && along < fw + 8 && off > -22 && off < 53 || Math.hypot(x - W * .2, y - y1) < 106 * U + 20 || x < sx - 98 * U + 8 && Math.abs(Math.hypot(x - sx, y - y1) - 196 * U) < 11 * U + 10) break;
  }
  return Math.max(40, n);
}

// ---- the files ----
function kmFan() {
  const kind = SC().kamin; if (!kind) return; if (!KN.nodes.length) kmFanMake();
  const list = rd.lay ? rd.chg.slice().sort((p, q) => p.path < q.path ? -1 : 1) : [], n = list.length, key = list.map(f => f.st + f.path).join('\n'); hero.classList.toggle('km-fan', !!n); kmFanEl.classList.toggle('none', !n);
  if (key !== KN.key) {                                                                      // other files: a turn ends at once, the file at the upper end stays there; gone, the next one after it that is left
    kmFanStop(); const at = new Map(list.map((f, i) => [f.path, i])), was = KN.list, i0 = was.length && kmFnMod(KN.to, was.length); let i; for (let j = 0; j < was.length && i === undefined; j++) i = at.get(was[(i0 + j) % was.length].path);
    KN.pos = KN.to = n > KM_FN.SEEN && i || 0; KN.key = key; $('kmFnN').textContent = n || '';
  }
  KN.list = list; KN.m = Math.min(KM_FN.SEEN, n); KN.big = Math.max(1, ...list.map(kmFnSum)); if (!n) { KN.over = null; if (rd.hov) rdHovF(null); return; }
  const geo = [W, H, kind, KN.m].join(); if (geo !== KN.geo) { KN.geo = geo; kmFanFit(kind); }
  if (kmFanSeek()) KN.pos = KN.to;                                                           // the open file has come into the list: nothing to show a turn from
  kmFanPut(); kmFanMark(); if (rd.hov) rdHovF(KN.over ? KN.over.f : null);
}
// the open file past the six: the place the fan has to go to, by the shorter way round, of two equal ones not over the seam of the list. Once for a file: turned away by the wheel, the fan stays so
function kmFanSeek() {
  const path = cur ? cur.path : '', n = KN.list.length; if (path === KN.cur) return false; const i = KN.list.findIndex(f => f.path === path); if (i < 0) { KN.cur = null; return false; }
  KN.cur = path; const d = kmFnMod(i - KN.to, n), down = d - KM_FN.SEEN + 1, up = n - d; if (d < KM_FN.SEEN) return false;
  KN.to += down < up || down === up && i >= d ? down : -up; return true;
}
function kmFanMark() { for (const o of KN.nodes) o.el.classList.toggle('cur', !!cur && !!o.f && o.f.path === cur.path); }
function kmFanCur() {                                                                        // from rdCur, at every change of the caption too
  const p = cur ? cur.path : ''; if (!KN.list.length || p === KN.seen) return; KN.seen = p; if (kmFanSeek()) kmFanTo(KN.to); kmFanMark();
}

// ---- the turn ----
function kmFanTo(p) { KN.to = p; if (kmCalm.matches) { KN.pos = p; return kmFanPut(); } if (!KN.raf) { KN.t = 0; kmFanEl.classList.add('go'); KN.raf = requestAnimationFrame(kmFanTick); } }
function kmFanStop() { cancelAnimationFrame(KN.raf); KN.raf = 0; KN.pos = KN.to; kmFanEl.classList.remove('go'); }
function kmFanTick(now) {
  const dt = KN.t ? Math.min(34, now - KN.t) / 1000 : .016, d = KN.to - KN.pos; KN.t = now;
  if (Math.abs(d) <= .002 || !SC().kamin) { kmFanStop(); if (SC().kamin) kmFanPut(); return; }
  KN.pos += d * (1 - Math.exp(-dt * 10)); kmFanPut(); KN.raf = requestAnimationFrame(kmFanTick);
}
// each node to its place. out: how far past the six; to 1 it goes pale, from 1 to 2 into the disc. Of seven files the pale one is at the lower end only: at both it would be the same one
function kmFanPut() {
  const { list, m, U, r0, pos } = KN, n = list.length, turn = n > KM_FN.SEEN, k0 = Math.floor(pos) - 1;
  for (let j = 0; j < KM_FN.NODES; j++) {
    const k = k0 + j, o = KN.nodes[kmFnMod(k, KM_FN.NODES)], s = k - pos, out = Math.max(0, -s, s - m + 1), g = turn ? Math.min(1, Math.max(0, 2 - out)) : 1, pale = n === KM_FN.SEEN + 1 && s < 0 ? 0 : .16;
    const op = !turn && (k < 0 || k >= n) ? 0 : out > 1 ? pale * g : Math.max(pale, 1 - out * 1.15);
    if (op < .01) { if (o.op) { o.op = 0; o.el.style.visibility = 'hidden'; } continue; }
    const f = list[kmFnMod(k, n)], a = kmFnAng(s), slot = Math.min(m, Math.max(-1, Math.round(s))), L = kmFnLong(f), D = r0 + 8 + 10 * U;
    if (o.f !== f) kmFanFile(o, f);
    if (o.L !== L) { o.L = L; o.slot = null; const q = L.toFixed(2); o.d.forEach((P, i) => { for (const p of P) p.setAttribute('d', `M0 0A${q} ${q} 0 0 ${1 - i} ${q} 0Z`); }); }
    if (o.slot !== slot) {
      o.slot = slot; o.fv.style.maxWidth = kmFanRoom(slot, D + L) + 'px'; o.el.style.setProperty('--a', km2(kmFnAng(slot)) + 'deg');
      KN.lit[slot].forEach((l, i) => { o.cut[i].setAttribute('fill', `url(#${l.id}o)`); o.fl[i].setAttribute('fill', `url(#${l.id}f)`); o.fl[i].setAttribute('stroke-opacity', l.rim); o.out[i].style.setProperty('--sa', l.sa); });
    }
    if (!o.op || o.op < 0) o.el.style.visibility = ''; if (o.op !== op) { o.op = op; o.el.style.opacity = op.toFixed(3); o.el.classList.toggle('far', op < .5); }
    o.el.style.transform = `rotate(${a.toFixed(3)}deg)`; o.svg.style.transform = `translateX(${(r0 + 8).toFixed(2)}px) scale(${g.toFixed(4)})`; o.fv.style.transform = `translateX(${(D + L * g).toFixed(2)}px) rotate(${(-.4 * a).toFixed(3)}deg)`;
  }
}
function kmFanFile(o, f) {                                                                   // another file, or the same with other numbers: only what differs is written
  const set = (e, t) => { if (e.textContent !== t) e.textContent = t; }, k = f.name.length > 16 ? f.name.length - 8 : f.name.length, was = o.f; o.f = f;
  set(o.head, f.name.slice(0, k)); set(o.tail, f.name.slice(k)); set(o.dir, f.dir); set(o.num, [f.add > 0 && '+' + f.add, f.del > 0 && '−' + f.del].filter(Boolean).join(' '));   // a long name loses its middle, not its end
  if (o.fv.title !== f.path) o.fv.title = f.path; if (!was || was.st !== f.st) { o.el.classList.toggle('del', f.st === 'D'); o.el.classList.toggle('new', f.st === 'A'); }
  o.el.classList.toggle('cur', !!cur && f.path === cur.path); if (o === KN.over) rdHovF(f);
}
function kmFanDrop() { if (SC().kamin || !KN.nodes.length) return; kmFanStop(); KN.over = null; if (rd.hov) rdHovF(null); hero.classList.remove('km-fan'); }   // an old theme: the column (radar.js) is painted there
