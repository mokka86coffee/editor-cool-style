'use strict';
// ---- the spheres of the tree (rail-panel.js): a function is an egg of thin crossed threads on one axis left of the names, over its own row and the rows of all that is in it ----
// The look is the owner's sample of 25.12, «только тоньше»: all the spheres of the top level are of one width, about .7 of the sample's, and each as tall as its function is long
// (rpLayout); those inside are of one width of their own. Small blue figures in a sphere of the top level: the conditions and loops of its function, lilac: its long returns (RP.bl), on
// the height of their lines (rcAt); they stand, a picture made once (rcCore), so they cost a frame one copy. The threads are sines from one end to the other, about half of them twisted one way, the rest the other; the current sphere turns, the others stand.
// #rcDim: the axis, the leads, the dots and the faint light of the inner spheres, painted once per new tree (RP.builds), width of the list or pixel ratio. #rcLit over it:
// the glow, the bright leads and dots of the current function and those it is in, once per other current function. #rcLive: the spheres, the only thing painted every
// frame, by one loop of our own (rcTick): a sphere that stands is a ready picture (rcBall), copied; only the threads of the current one are drawn. The canvas is as tall as
// the seen part of the list plus PAD on both sides, not as the tree; the sines are counted once (rcShape), a frame is two multiplications a point. The loop stands
// while there is nothing to see (rcOn) and reads no layout. #rcSpark: the warm heart on the line of the caret, one transform.
// All lie in #rcArt inside the scrolled list, under the rows, and go with it. The shape is the owner's sample (Документация/Модули/Дерево функций).
// The thread from the current function to its name in the code and the oval round that name: the second half of the file (RL).
// The top level is teal, what is inside it is blue and lilac. One sphere is always lit (rcNear).
// AX: the axis; W0, W1: half the width of a sphere of the top level and of one inside; LW: the width of the live canvas, just that of the sphere; K0, K1: the brightness of a sphere at rest and of the current one; NX: where the names of the top level start; DS: the step of a level.
// The heights in px; the pairs: from the least, in a crowded tree, to the usual (rpLayout). STEP: from a name to the next one inside a function of the top level; TAIL: how far its sphere goes on
// below the last row of what is in it; GAP: between two spheres of the top level. MINH: a sphere of the top level is that and PX px a line of its function, MAXH at most, LOW at least when
// crowded; FIT: so many functions of the top level are on the screen whole, more are scrolled; AIR: free room over the first and under the last one, for their light.
const RC = { AX: 29, W0: 33, W1: 14, LW: 70, K0: .5, K1: 1.15, NX: 97, DS: 18, STEP: [21, 60], TAIL: [2, 54], GAP: [3, 12], MINH: 84, PX: 3, MAXH: 240, LOW: 22, FIT: 15, AIR: 38, M: 76, HUE: ['120,214,200', '126,170,255', '182,152,242'], WARM: '255,226,190',      // M: how far the canvases go left of the list, room for the glow
  lw: 0, hov: -1, builds: -1, end: [], w: 0, h: 0, dpr: 0, sel: -2, box: null, ln: -1, list: null,
  PAD: 150, vh: 0, st: 0, y0: 0, H: 0, T: [], ph: [], lit: [], up: new Set(), raf: 0, last: 0, draws: 0, lits: 0, ms: 0, frames: 0, ft: 0 };   // hov: the function under the mouse; vh, st: the height of the list and its scroll; y0, H: the place of the live canvas; T, ph, lit: the shape, the phase and the brightness of each sphere; draws, lits, ms, frames, ft: the paintings and their time, for the tests
rpList.insertAdjacentHTML('afterbegin', '<div id="rcArt" aria-hidden="true"><canvas id="rcDim" width="0" height="0"></canvas><canvas id="rcLit" width="0" height="0"></canvas><canvas id="rcLive" width="0" height="0"></canvas><i id="rcSpark"></i></div>');
const rcArt = rpList.firstChild, [rcDim, rcLitCv, rcLive, rcSpark] = rcArt.children;       // #rail is out of the document till it is shown
rpList.style.marginLeft = -RC.M + 'px'; rpList.style.paddingLeft = RC.M + 'px';
const rcMix = (a, b, t) => a + (b - a) * t, rcClamp = (x, a, b) => Math.min(b, Math.max(a, x));
const rcHash = i => { const q = Math.sin(i * 127.1 + 11.3) * 43758.5; return q - Math.floor(q); };
rpEl.style.setProperty('--rc-nx', RC.NX + 'px'); rpEl.style.setProperty('--rc-ds', RC.DS + 'px');
const rcNear = () => { if (RAIL.cur >= 0) return RAIL.cur; let k = -1; RAIL.list.forEach((o, i) => { if (!o.d && (k < 0 || o.a <= RAIL.ln)) k = i; }); return k; };   // the function that is lit: that of the caret; the caret outside the functions: the nearest one of the top level above it, or the first
function rcEnds(L) { const end = []; for (let i = L.length - 1; i >= 0; i--) { let e = i; while (e + 1 < L.length && L[e + 1].d > L[i].d) e = end[e + 1]; end[i] = e; } return end; }   // the last row of all that is in the function
function rcGlow(g, x, y, r, c, a) { const f = g.createRadialGradient(x, y, 0, x, y, r); f.addColorStop(0, `rgba(${c},${a})`); f.addColorStop(1, `rgba(${c},0)`); g.fillStyle = f; g.fillRect(x - r, y - r, 2 * r, 2 * r); }
const rcSpan = i => { const e = RC.end[i], d = RP.list[i].d, a0 = RP.y[i] + 2, a1 = d ? RP.y[e] + RP.step - 2 : (e + 1 < RP.list.length ? RP.y[e + 1] - RP.gap : RP.y[e + 1]) - 2; return [a0, a1]; };   // top, bottom
function rcHalo(i) { const [a0, a1] = rcSpan(i), h = a1 - a0, y = (a0 + a1) / 2 + h * .12; return [y, Math.min(132, h * .55 + 22, y, RC.h - y)]; }   // the light of a lit sphere: its middle and radius, never cut by the canvas
function rcAt(i, ln) {                                                                          // the height of the line ln (its top; + .5: its middle) in the sphere i: even between its ends and the spheres of the functions right in it, which keep their rows
  const L = RP.list, [a0, a1] = rcSpan(i), h = a1 - a0; let l0 = L[i].a, y0 = a0 + h * .05, l1 = L[i].b + 1, y1 = a1 - h * .05;
  for (let k = i + 1; k <= RC.end[i]; k = RC.end[k] + 1) { const [b0, b1] = rcSpan(k); if (ln <= L[k].a) { l1 = L[k].a; y1 = b0; break; } if (ln < L[k].b + 1) { l0 = L[k].a; y0 = b0; l1 = L[k].b + 1; y1 = b1; break; } l0 = L[k].b + 1; y0 = b1; }
  return rcMix(y0, Math.max(y0, y1), rcClamp((ln - l0) / Math.max(1, l1 - l0), 0, 1));
}
function rcFigures(L, i, a0, a1, w) {                                                          // the small figures in the sphere i: {a0, a1, w, c}, 17 px at least, one under another; one with no room before the next function inside, or before the end, is left out
  const out = []; let y = a0 + 6;
  for (const b of RP.bl[i]) {
    let lim = a1 - 6; for (let k = i + 1; k <= RC.end[i]; k = RC.end[k] + 1) { const [b0, b1] = rcSpan(k); if (L[k].a > b.b) { lim = Math.min(lim, b0); break; } y = Math.max(y, b1); }
    const t0 = rcAt(i, b.a), t1 = rcAt(i, b.b + 1), h = Math.max(17, t1 - t0), y0 = Math.max(y, Math.min((t0 + t1 - h) / 2, lim - h)), y1 = Math.min(lim, y0 + h); if (y1 - y0 < 16) continue;
    out.push({ a0: y0, a1: y1, w: Math.min(w * .56, 6 + (y1 - y0) * .2, .8 * w * Math.pow(Math.sin(Math.PI * ((y0 + y1) / 2 - a0) / (a1 - a0)), .6)), c: RC.HUE[b.k === 'ret' ? 2 : 1] }); y = y1 + 2;
  }
  return out;
}
function rcShape(L, i) {                                                                       // the sphere i: the points of its threads as A·sin(phase) ± B·cos(phase) at the heights Y
  const d = L[i].d, [a0, a1] = rcSpan(i), h = a1 - a0, w = d ? RC.W1 : RC.W0, n = d ? 10 : 20, r = d ? 7 : 11, N = rcClamp(Math.round(h / 5), 10, 46), A = [], B = [], Y = [], white = [], own = [];
  for (let m = 0; m <= N; m++) { const u = m / N, e = w * Math.pow(Math.max(0, Math.sin(Math.PI * u)), .6); A.push(e * Math.cos(u * 1.9)); B.push(e * Math.sin(u * 1.9)); Y.push(rcMix(a0, a1, u)); }
  for (let j = 0; j < n; j++) (rcHash(i * 31 + j) < .24 ? white : own).push([(j < r ? j / r : (j - r) / (n - r)) * 2 * Math.PI, j < r ? 1 : -1]);   // r threads twisted one way, n - r the other, two numbers with no common divisor: with equal ones every thread falls on one of the other twist at the same moment of the turn, a flash of the whole sphere (D347); about a quarter are nearly white
  return { a0, a1, h, w, A, B, Y, img: null, core: null, bl: d ? [] : rcFigures(L, i, a0, a1, w), sets: [[white, 'rgb(232,246,250)'], [own, `rgb(${RC.HUE[Math.min(2, d)]})`]] };
}
function rcNet(g, o, p) {                                                                      // the threads of the sphere o at the phase p, round the axis x = 0
  const { A, B, Y } = o, N = Y.length;
  for (const [set, c] of o.sets) { g.strokeStyle = c;
    for (const [f, dir] of set) { const s = Math.sin(f + p), q = dir * Math.cos(f + p); g.beginPath(); g.moveTo(A[0] * s + B[0] * q, Y[0]); for (let m = 1; m < N; m++) g.lineTo(A[m] * s + B[m] * q, Y[m]); g.stroke(); } }
}
const rcPen = g => { g.lineCap = 'round'; g.lineWidth = .8; g.globalCompositeOperation = 'lighter'; };
function rcPic(o) { const D = Math.min(RC.dpr, 2), c = document.createElement('canvas'), g = (c.width = Math.ceil(2 * (o.w + 2) * D), c.height = Math.ceil((o.h + 4) * D), c.getContext('2d')); g.setTransform(D, 0, 0, D, (o.w + 2) * D, (2 - o.a0) * D); rcPen(g); g.globalAlpha = .5 * RC.K1; return [c, g]; }   // an empty picture of the size of a sphere
const rcPut = (g, o, c) => g.drawImage(c, -o.w - 2, o.a0 - 2, 2 * (o.w + 2), o.h + 4);
function rcCore(i) {                                                                           // the picture of the figures in a sphere, made when first seen
  const o = RC.T[i]; if (o.core) return o.core; const [c, g] = rcPic(o); o.core = c;
  o.bl.forEach((b, q) => { const N = rcClamp(Math.round((b.a1 - b.a0) / 4), 10, 24), f = rcHash(i * 9 + q) * 6.283;
    for (let j = 0; j < 10; j++) { const p = f + (j >> 1) / 5 * 6.283, dir = j % 2 ? 1 : -1; g.strokeStyle = rcHash((i * 9 + q) * 31 + j) < .24 ? 'rgb(232,246,250)' : `rgb(${b.c})`; g.beginPath();
      for (let m = 0; m <= N; m++) { const u = m / N; g.lineTo(Math.sin(p + dir * u * 1.5) * b.w * Math.pow(Math.max(0, Math.sin(Math.PI * u)), .6), rcMix(b.a0, b.a1, u)); } g.stroke(); } });
  return c;
}
function rcBall(i) {                                                                           // the picture of a sphere that stands, as bright as the current one; made when first seen, and again after it has turned
  const o = RC.T[i]; if (o.img) return o.img;
  const [c, g] = rcPic(o); o.img = c; rcNet(g, o, RC.ph[i]); if (o.bl.length) { g.globalAlpha = 1; rcPut(g, o, rcCore(i)); } return c;
}
function rcStill(g, L, i, k, lit) {                                                            // what stands still of a sphere: the light round it, the lead to the name, the dot; k: the brightness, lit: 1 for the current one, less for those it is in, 0 at rest
  const { AX, NX, DS } = RC, d = L[i].d, c = RC.HUE[Math.min(2, d)], X = RC.M + AX, { a0, a1, h, w } = RC.T[i], hot = lit === 1;
  if (lit) { const [y, r] = rcHalo(i); rcGlow(g, X, y, r, c, .26 * lit); if (!d) rcGlow(g, X, y, Math.min(60, r), c, .22 * lit); } else if (d) rcGlow(g, X, (a0 + a1) / 2, h * .6 + 6, c, .13);
  for (const b of RC.T[i].bl) rcGlow(g, X, (b.a0 + b.a1) / 2, (b.a1 - b.a0) * .6 + 6, b.c, lit ? .11 * lit : .13);
  const zx = RC.M + NX + d * DS - 12, zy = RP.y[i] + RP.pt[i] + 11, ax = X + w * .86, ay = rcClamp(zy, a0 + h * .22, a1 - h * .2), lx = zx - ax, f = g.createLinearGradient(ax, 0, zx, 0);
  f.addColorStop(0, `rgba(${c},${.25 * k})`); f.addColorStop(1, `rgba(${c},${Math.min(1, .85 * k)})`); g.strokeStyle = f; g.lineWidth = hot ? 1.5 : .9;
  g.beginPath(); g.moveTo(ax, ay); g.bezierCurveTo(ax + lx * .45, ay, zx - lx * .55, zy, zx, zy); g.stroke();
  if (hot) rcGlow(g, zx, zy, 17, c, .55 * k);
  g.beginPath(); g.arc(zx, zy, hot ? 3.6 : 2.7, 0, 7);
  if (hot) { g.fillStyle = `rgb(${c})`; g.fill(); } else { g.lineWidth = 1.2; g.strokeStyle = `rgba(${c},${Math.max(.6, k)})`; g.stroke(); }
}
function rcSize(c, D) { c.width = Math.round(RC.w * D); c.height = Math.round(RC.h * D); c.style.width = RC.w + 'px'; c.style.height = RC.h + 'px'; const g = c.getContext('2d'); g.setTransform(c.width / RC.w, 0, 0, c.height / RC.h, 0, 0); g.lineCap = 'round'; g.globalCompositeOperation = 'lighter'; return g; }   // a new size clears the canvas
function rcBuild() {                                                                          // the common picture, whole; the bright layer is empty after it
  const t0 = performance.now(), L = RP.list, { AX, NX, DS } = RC; RC.st = rpList.scrollTop;   // a box put into the document again starts from its top
  RC.end = rcEnds(L); RC.w = Math.ceil(RC.M + NX + Math.max(3, ...L.map(o => o.d)) * DS + 10); RC.h = RP.y[L.length] + RC.AIR; RC.dpr = devicePixelRatio || 1;
  const D = Math.min(RC.dpr, 2, Math.sqrt(1.6e6 / (RC.w * RC.h)));                            // 1.6 Mpx at most: a very long tree gets a slightly softer picture
  RC.T = L.map((o, i) => rcShape(L, i)); RC.ph = L.map((o, i) => RC.ph[i] ?? .66 + rcHash(i + 7)); RC.lit = L.map(() => 0); RC.up = new Set(); RC.hov = -1;
  rcArt.style.width = RC.w + 'px'; rcArt.style.height = RC.h + 'px'; rcSize(rcLitCv, D);
  const g = rcSize(rcDim, D); g.lineWidth = .8; g.strokeStyle = `rgba(${RC.HUE[0]},.28)`; g.beginPath(); g.moveTo(RC.M + AX, 0); g.lineTo(RC.M + AX, RC.h); g.stroke();
  for (let i = 0; i < L.length; i++) rcStill(g, L, i, RC.K0, 0);
  RC.H = 0; rcWindow();
  RC.builds = RP.builds; RC.sel = -2; RC.box = null; RC.list = null; RC.draws++; RC.ms = performance.now() - t0;
}
function rcLit(s) {                                                                           // the current function s and those it is in; only the band of the last ones is cleared
  const g = rcLitCv.getContext('2d'), L = RP.list; if (RC.T[RC.sel]) RC.T[RC.sel].img = null; RC.sel = s;   // the last one stops where it has turned to
  if (RC.box) { g.clearRect(0, RC.box[0], RC.w, RC.box[1] - RC.box[0]); RC.box = null; } RC.up = new Set();
  if (s < 0 || s >= L.length) return;
  let y0 = Infinity, y1 = 0; const up = []; for (let p = L[s].p; p >= 0; p = L[p].p) up.unshift(p); RC.up = new Set(up);
  const one = (i, k, lit) => { const [a0, a1] = rcSpan(i), [y, r] = rcHalo(i); y0 = Math.min(y0, a0 - 12, y - r - 1); y1 = Math.max(y1, a1 + 1, y + r + 1); rcStill(g, L, i, k, lit); };
  for (const p of up) one(p, .9, .62); one(s, RC.K1, 1);
  RC.box = [y0, y1]; RC.lits++;
  if (!still) rcLitCv.animate([{ opacity: .35 }, { opacity: 1 }], { duration: 250, easing: 'ease-out' });
}
function rcWindow() {                                                                         // the live canvas over the seen part of the list: moved only when the scroll comes to its edge
  const H = Math.min(RC.h, RC.vh + 2 * RC.PAD), out = RC.st < RC.y0 || RC.st + RC.vh > RC.y0 + RC.H; if (!RC.vh || H === RC.H && (!out || H === RC.h)) return;
  if (H !== RC.H) { const D = Math.min(RC.dpr, 2), g = (rcLive.width = Math.round(RC.LW * D), rcLive.height = Math.round(H * D), rcLive.getContext('2d')); RC.H = H;
    rcLive.style.width = RC.LW + 'px'; rcLive.style.left = RC.M + RC.AX - RC.LW / 2 + 'px'; rcLive.style.height = H + 'px'; rcPen(g); }
  RC.y0 = Math.round(rcClamp(RC.st - RC.PAD, 0, RC.h - H)); rcLive.style.top = RC.y0 + 'px'; rcThreads(0);
}
function rcThreads(dt) {                                                                      // the spheres in the live canvas, dt seconds later: the current one turns, the others are copied; 0: as they stand, the brightness at once
  const g = rcLive.getContext('2d'), X = RC.LW / 2, e = dt ? 1 - Math.exp(-dt * 9) : 1, kx = rcLive.width / RC.LW, ky = rcLive.height / RC.H, b = RC.y0 + RC.H;
  g.setTransform(kx, 0, 0, ky, 0, 0); g.clearRect(0, 0, RC.LW, RC.H); g.setTransform(kx, 0, 0, ky, X * kx, -RC.y0 * ky);
  for (let i = 0; i < RC.T.length; i++) {
    const o = RC.T[i], hot = i === RC.sel, z = hot ? 1 : RC.up.has(i) ? .62 : 0; if (o.a0 > b) break; if (o.a1 < RC.y0) { RC.lit[i] = z; continue; }
    const k = rcMix(RC.K0, RC.K1, RC.lit[i] = rcMix(RC.lit[i], z, e));
    if (hot) { g.globalAlpha = .5 * k; rcNet(g, o, RC.ph[i] = (RC.ph[i] + dt * .42) % (2 * Math.PI)); if (o.bl.length) { g.globalAlpha = k / RC.K1; rcPut(g, o, rcCore(i)); } }
    else { g.globalAlpha = k / RC.K1; rcPut(g, o, rcBall(i)); }
  }
}
const rcOn = () => RC.builds >= 0 && RC.H > 0 && RP.shown && !document.hidden && fxOn();   // the only place that decides whether the current sphere turns
function rcTick(now) {
  RC.raf = 0; if (!rcOn()) return; RC.raf = requestAnimationFrame(rcTick);
  const dt = now - RC.last; if (dt < 12) return;                                               // a screen of 120 Hz: every second frame
  const t0 = performance.now(); RC.last = now; rcThreads(Math.min(.05, dt / 1000)); RC.frames++; RC.ft = performance.now() - t0;
}
function rcWake() { if (!RC.raf && rcOn()) { RC.last = performance.now() - 16; RC.raf = requestAnimationFrame(rcTick); } }
function rcSparkAt(ln) {                                                                      // the line of the caret on the axis, in the body of the sphere of its function, not on its ends; outside the functions: of the one that is lit
  const c = rcNear(); rcSpark.style.opacity = c < 0 ? 0 : 1; if (c < 0) return;
  const [top, bot] = rcSpan(c), h = bot - top, m = Math.min(26, h * .15), y = rcClamp(rcAt(c, ln + .5), top + m, bot - m);
  const v = `translate(${RC.M + RC.AX}px,${y.toFixed(1)}px)`; if (v !== RC.at) rcSpark.style.transform = RC.at = v;
}
// ---- the thread to the code and the oval ----
// #rcWay in #rail: an svg of four strands and two sparks. #rcOval in .ed-in: a ready picture (dgOvalArt, diag-ring.js), it rides with the code by itself. Both are
// placed by rcLink alone, in a frame of its own; everything else only puts them out with one class (rcHush) and lets the timer bring them back when it has been quiet
// for STILL ms, so there is never a jump: a scroll puts out the thread, another function both. Neither the key nor the scroll reads the layout. They are seen
// only while the tree is shown. Nothing runs at rest: the sparks and the drawing of the strands are finite. A while after they came both go dim (rcFade); the mouse on a name of the
// tree calls the light, the thread and the oval to that function (RC.hov), bright as long as it is there.
const RL = { STILL: 100, N: 4, doc: null, s: -1, a: -1, starts: null, lh: 0, chw: 0, fold: 0, way: false, oval: false, why: 0, last: 0, tm: 0, raf: 0, links: 0, src: '', hot: false, dims: [] };   // s: the function they go to, a: its line; why: how they come back: 0 as they were, 1 with the sparks, 2 drawn anew; links: the countings, for the tests; hot: the mouse is on the name; dims: the two animations of the brightness
Object.assign(DG_ART.rgb, { rc0: RC.HUE[0], rc1: RC.HUE[1], rc2: RC.HUE[2] });               // the colours of the levels for dgOvalArt
rpEl.insertAdjacentHTML('beforeend', '<div id="rcWay" aria-hidden="true"><svg id="railLink" width="1" height="1"><defs><linearGradient id="rcInk" gradientUnits="userSpaceOnUse"><stop stop-color="currentColor" stop-opacity=".55"/><stop offset="1" stop-color="currentColor" stop-opacity=".75"/></linearGradient></defs>'
  + '<path pathLength="1"/>'.repeat(RL.N) + '</svg><i class="rc-sp"></i><i class="rc-sp"></i></div>');
hl.insertAdjacentHTML('afterend', '<div id="rcOval" aria-hidden="true"><img alt="" decoding="sync" draggable="false"></div>');
const rcWay = rpEl.lastChild, rcOval = $('rcOval'), rcOvalImg = rcOval.firstChild, rcInk = rcWay.querySelector('#rcInk'), rcStrands = [...rcWay.querySelectorAll('path')], rcSparks = [...rcWay.querySelectorAll('.rc-sp')];
const rcSel = () => RC.hov >= 0 ? RC.hov : rcNear();                                                                 // the function the light is on
function rcShow(way, oval) { if (way !== RL.way) rcWay.classList.toggle('on', RL.way = way); if (oval !== RL.oval) rcOval.classList.toggle('on', RL.oval = oval); }
function rcHush(why, both) {                                                                  // out now, back when it is quiet
  if (!RP.shown) return; RL.why = Math.max(RL.why, why); rcShow(false, RL.oval && !both);
  RL.last = performance.now(); if (!RL.tm) RL.tm = setTimeout(rcSettle, RL.STILL);
}
function rcSettle() { const left = RL.STILL - (performance.now() - RL.last); RL.tm = left > 2 ? setTimeout(rcSettle, left) : 0; if (!RL.tm) rcDue(); }
function rcDue() { if (!RL.raf) RL.raf = requestAnimationFrame(rcLink); }
function rcCol(o) {                                                                           // where the name stands in the line of the declaration: {x, w} px from the start of the line, or null
  const l = lineText(o.a, ta.value), W = o.name.match(/[\p{L}\p{N}_$]+/gu); if (!W) return null;
  const w = o.k === 'c' ? W[0] : W[W.length - 1], in1 = /[\p{L}\p{N}_$]/u;                      // a call block is named after the call; `Type.method` after the method
  for (let i = l.indexOf(w); i >= 0; i = l.indexOf(w, i + 1)) if (!(i && in1.test(l[i - 1])) && !in1.test(l[i + w.length] || '')) { const x = colX(l, i); return { x, w: colX(l, i + w.length) - x }; }
  return null;
}
function rcLink() {                                                                           // in a frame: first all the reads, then the writes
  RL.raf = 0; if (RL.tm) return; const o = RP.shown && RP.list && RP.list[RL.s], c = o && rcCol(o), row = c && hl.firstElementChild;
  if (o && !c && RAIL.t) return;                                                              // the name is being typed: the list with the new one comes with the parse
  const why = RL.why, was = why ? rcBright() : 0; RL.why = 0; RL.links++; if (!row) return rcShow(false, false);
  const h = row.getBoundingClientRect(), f = edBody.getBoundingClientRect(), r = rpEl.getBoundingClientRect(), q = RP.rows[RL.s].lastChild.getBoundingClientRect(), top = stick.hidden ? f.top : stick.getBoundingClientRect().bottom;
  const at = rowOf(o.a), x = h.left + c.x, y = h.top + (at - hlTop + .5) * LH, seen = lineOf(at) === o.a && y > top && y < f.bottom - LH / 2 && x > Math.max(f.left - 1, r.right - 12) && x < f.right;   // a function in a folded block has no name on the screen (fold.js); the pinned headers cover the lines under them, the tree the start of the lines (the whole window)
  if (!seen) return rcShow(false, false);
  const A = [q.right + 8 - r.left, (q.top + q.bottom) / 2 - r.top], Z = [x - 17 - r.left, y - r.top], way = A[1] > RP.TOP && A[1] < RP.TOP + rpList.clientHeight;   // from the end of the line number; the name scrolled out of the list: the oval only; its height is read: the observer of RP.h may come after this frame
  const d = Math.min(2, o.d), art = dgOvalArt(c.w, 'rc' + d), m = Math.max(A[0] + 24, h.left - 34 - r.left), n = v => v.toFixed(1);
  if (art.src !== RL.src) { rcOvalImg.src = RL.src = art.src; rcOvalImg.width = art.w; rcOvalImg.height = art.h; }
  rcOval.style.transform = `translate(${n(c.x + c.w / 2 - art.w / 2)}px,${n((at + .5) * LH - art.h / 2)}px)`;
  if (way) {
    const P = rcStrands.map((e, i) => [[A[0], A[1] + (i - 1.5) * 1.6], [m, A[1] + Math.sin(3 + i) * 5], [m - 6, Z[1] + Math.sin(2.4 + i * 2) * 6], [Z[0], Z[1] + (i - 1.5) * 1.8]]);   // the sample's strands, as they stand
    rcWay.style.color = `rgb(${RC.HUE[d]})`; for (const [k, v] of [['x1', A[0]], ['y1', A[1]], ['x2', Z[0]], ['y2', Z[1]]]) rcInk.setAttribute(k, n(v));
    P.forEach((p, i) => rcStrands[i].setAttribute('d', 'M' + p.map(q => q.map(n).join(' ')).join(' ').replace(/^(\S+ \S+) /, '$1C')));
    if (why === 2 && !still) rcStrands.forEach((e, i) => e.animate([{ strokeDasharray: '1 1', strokeDashoffset: 1 }, { strokeDasharray: '1 1', strokeDashoffset: 0 }], { duration: 650, delay: i * 26, easing: 'cubic-bezier(.2,.7,.3,1)', fill: 'backwards' }));
    if (why) { RL.hot = RC.hov >= 0; rcRun(P[0]); }
  }
  if (why) rcFade(was);
  rcShow(way, true);
}
const rcBright = () => +getComputedStyle(rcOvalImg).opacity;
function rcFade(was) {                                                                         // from the brightness they have: bright, and under the mouse they stay so; else dim after a while
  const hot = RL.hot = RC.hov >= 0; for (const a of RL.dims) a.cancel(); RL.dims = [];
  rcWay.classList.toggle('hot', hot); rcOval.classList.toggle('hot', hot); if (still) return;
  const to = hot ? [[{ opacity: was }, { opacity: 1 }], 200] : [[{ opacity: was }, { opacity: 1, offset: .08 }, { opacity: 1, offset: .62 }, { opacity: .16 }], 2400];
  RL.dims = [rcWay.firstChild, rcOvalImg].map(e => e.animate(to[0], to[1]));
}
function rcHover(i) {                                                                         // the mouse has come to a name of the tree or left it
  if (i === RC.hov) return; RC.hov = i; if (!RP.shown || RC.builds !== RP.builds) return;
  if (RC.sel !== rcSel()) { rcLit(rcSel()); if (RC.H && !rcOn()) rcThreads(0); }
  if (rcSel() === RL.s && !RL.tm) rcFade(rcBright()); else rcLinkSync(false);
}
function rcRun(p) {                                                                           // the two sparks go along the first strand, once
  if (!fxOn()) return; const at = u => [0, 1].map(k => { const v = 1 - u; return v * v * v * p[0][k] + 3 * v * v * u * p[1][k] + 3 * v * u * u * p[2][k] + u * u * u * p[3][k]; });
  const keys = Array.from({ length: 13 }, (_, i) => { const [x, y] = at(i / 12); return { transform: `translate(${x.toFixed(1)}px,${y.toFixed(1)}px)`, opacity: .85 * Math.sin(Math.PI * i / 12) }; });
  rcSparks.forEach((e, i) => { for (const a of e.getAnimations()) a.cancel(); e.animate(keys, { duration: RL.hot ? 3100 : 1900, delay: 100 + i * 400 }); });
}
function rcLinkSync(built) {                                                                  // after each draw(), by comparisons: another function, or its place in the text or on the screen
  const s = rcSel(), o = RP.list[s];
  if (cur !== RL.doc || s !== RL.s) { RL.doc = cur; RL.s = s; rcHush(2, true); }
  else if (o && (built || o.a !== RL.a || LH !== RL.lh || CHW !== RL.chw || FOLD.ver !== RL.fold || starts !== RL.starts && RAIL.ln === o.a)) rcDue();
  RL.a = o ? o.a : -1; RL.starts = starts; RL.lh = LH; RL.chw = CHW; RL.fold = FOLD.ver;
}
edBody.addEventListener('scroll', () => rcHush(1, false), { passive: true });
rpList.addEventListener('scroll', () => rcHush(1, false), { passive: true });
rpRows.addEventListener('mouseover', e => { const r = e.target.closest('.rp-it'); rcHover(r ? +r.dataset.i : -1); });
rpRows.addEventListener('mouseout', e => { if (!e.relatedTarget || !e.relatedTarget.closest || !e.relatedTarget.closest('.rp-it')) rcHover(-1); });
new ResizeObserver(() => rcHush(0, false)).observe(edBody); addEventListener('resize', () => rcHush(0, false));   // the oval stays with its word
function rcSync() {                                                                           // after each draw(), after rpSync: comparisons, no reading of the layout
  if (!RP.shown) {                                                                            // the show is over: the oval goes with it, the canvases are let go when the box has left the document
    rcShow(false, false); RL.doc = null; RC.hov = -1; if (RC.builds >= 0 && !rpEl.isConnected) { RC.builds = -1; RC.H = 0; RC.T = []; for (const c of [rcDim, rcLitCv, rcLive]) c.width = c.height = 0; } return;
  }
  if (!RC.vh) return;                                                                         // the first size comes from the observer below, before this frame is painted
  const built = RC.builds !== RP.builds; if (built) rcBuild(); rcLinkSync(built);
  if (RC.sel !== rcSel()) { rcLit(rcSel()); if (RC.H && !rcOn()) rcThreads(0); }
  if (RC.ln !== RAIL.ln || RC.list !== RP.list) { RC.ln = RAIL.ln; RC.list = RP.list; rcSparkAt(RC.ln); }
  rcWake();
}
new ResizeObserver(([e]) => { const w = Math.round(e.contentRect.width), h = Math.ceil(e.contentRect.height); if (!w || !h) return rcSync(); RC.vh = h;
  if (w !== RC.lw) { RC.lw = w; RC.builds = -1; } else if (RC.builds >= 0) rcWindow(); rcSync(); }).observe(rpList);
rpList.addEventListener('scroll', () => { RC.st = rpList.scrollTop; if (RC.builds >= 0) rcWindow(); }, { passive: true });
addEventListener('resize', () => { if (RC.builds >= 0 && (devicePixelRatio || 1) !== RC.dpr) { RC.builds = -1; rcSync(); } });   // another screen or page zoom
document.addEventListener('visibilitychange', () => { if (document.hidden) { cancelAnimationFrame(RC.raf); RC.raf = 0; } else rcWake(); });
drawAfter.push(rcSync);
