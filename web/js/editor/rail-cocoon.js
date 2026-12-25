'use strict';
// ---- the cocoons of the tree (rail-panel.js): a function is wound with thread on one axis left of the names, over its own row and the rows of all that is in it ----
// The net of threads flows from the bottom to the top all the time (in the sample too: each thread is a sine whose phase grows with time), faster in the current one.
// #rcDim: the axis, the leads and the dots, painted once per new tree (RP.builds), width of the list or pixel ratio. #rcLit over it: the glow, the bright leads and dots of
// the current function and those it is in, once per other current function. #rcLive: the threads, the only thing painted every frame, by one loop of our own (rcTick):
// the canvas is as tall as the seen part of the list plus PAD on both sides, not as the tree; the sines of a cocoon are counted once (rcShape), a frame is two
// multiplications a point. The loop stands while there is nothing to see (rcOn) and reads no layout. #rcSpark: the line of the caret, one transform.
// All lie in #rcArt inside the scrolled list, under the rows, and go with it. The shape is the owner's sample (Документация/Модули/Дерево функций).
// NX is the one number for «wider or narrower»: where the names of the top level start. The cocoon follows it, its left edge stays where it is.
// The heights, in rows (RP.ROW, 34px): STEP: from a name to the next one inside a function of the top level; TAIL: how far its cocoon goes on
// below the last row of what is in it. In px: MINH: the lowest cocoon of the top level; GAP: between two cocoons of the top level; AIR: free room over the first and under the last one, for their light.
const RC = { NX: 74, STEP: 1.5, TAIL: 1, MINH: 135, GAP: 8, AIR: 38, M: 40, HUE: ['120,214,200', '126,170,255', '182,152,242'], WARM: '255,226,190',      // M: how far the canvases go left of the list, room for the glow
  lw: 0, geo: null, builds: -1, end: [], w: 0, h: 0, dpr: 0, sel: -2, box: null, ln: -1, list: null,
  PAD: 150, vh: 0, st: 0, y0: 0, H: 0, T: [], ph: [], lit: [], up: new Set(), raf: 0, last: 0, draws: 0, lits: 0, ms: 0, frames: 0, ft: 0 };   // vh, st: the height of the list and its scroll; y0, H: the place of the live canvas; T, ph, lit: the shape, the phase and the brightness of each cocoon; draws, lits, ms, frames, ft: the paintings and their time, for the tests
rpList.insertAdjacentHTML('afterbegin', '<div id="rcArt" aria-hidden="true"><canvas id="rcDim" width="0" height="0"></canvas><canvas id="rcLit" width="0" height="0"></canvas><canvas id="rcLive" width="0" height="0"></canvas><i id="rcSpark"></i></div>');
const rcArt = $('rcArt'), rcDim = $('rcDim'), rcLitCv = $('rcLit'), rcLive = $('rcLive'), rcSpark = $('rcSpark');
rpList.style.marginLeft = -RC.M + 'px'; rpList.style.paddingLeft = RC.M + 'px';
const rcMix = (a, b, t) => a + (b - a) * t, rcClamp = (x, a, b) => Math.min(b, Math.max(a, x));
const rcHash = i => { const q = Math.sin(i * 127.1 + 11.3) * 43758.5; return q - Math.floor(q); };
function rcGeo(lw) {                                                                          // the measures for a list lw px wide: 189 in a window of 1280, 264 in the whole-window view
  const t = rcClamp((lw - 189) / 75, 0, 1), NX = RC.NX + 6 * t, W0 = NX / 2 + 1, g = { t, NX, DS: 12 + 6 * t, W0, AX: NX - 10 - W0 };   // W0: half of the widest cocoon; AX: the axis
  rpEl.style.setProperty('--rc-nx', NX + 'px'); rpEl.style.setProperty('--rc-ds', g.DS + 'px');
  return g;
}
function rcEnds(L) { const end = []; for (let i = L.length - 1; i >= 0; i--) { let e = i; while (e + 1 < L.length && L[e + 1].d > L[i].d) e = end[e + 1]; end[i] = e; } return end; }   // the last row of all that is in the function
function rcGlow(g, x, y, rx, ry, c, a) {
  g.save(); g.translate(x, y); g.scale(rx / ry, 1); const f = g.createRadialGradient(0, 0, 0, 0, 0, ry);
  f.addColorStop(0, `rgba(${c},${a})`); f.addColorStop(1, `rgba(${c},0)`); g.fillStyle = f; g.fillRect(-ry, -ry, 2 * ry, 2 * ry); g.restore();
}
const rcSpan = i => { const e = RC.end[i], d = RP.list[i].d, a0 = RP.y[i] + 2, a1 = d ? RP.y[e] + Math.round(RC.STEP * RP.ROW) - 2 : (e + 1 < RP.list.length ? RP.y[e + 1] - RC.GAP : RP.y[e + 1]) - 2; return [a0, a1, Math.min(90, (a1 - a0) * .6 + 12)]; };   // top, bottom, the radius of the glow
function rcShape(L, i) {                                                                       // the cocoon i: the points of its threads as A·sin(phase) + B·cos(phase) at the heights Y
  const { t, W0 } = RC.geo, d = L[i].d, [a0, a1] = rcSpan(i), h = a1 - a0, w = d ? Math.min(W0 * .4, h * .32) : Math.min(W0, h / 3.6);   // the lowest ones as in the sample: about twice as tall as wide
  const n = Math.round(d ? 7 + 2 * t : 14 + 3 * t), N = rcClamp(Math.round(h / 6), 12, 44), A = [], B = [], Y = [], white = [], own = [];
  for (let m = 0; m <= N; m++) { const u = m / N, e = w * Math.pow(Math.max(0, Math.sin(Math.PI * u)), .62); A.push(e * Math.cos(u * 2.6)); B.push(e * Math.sin(u * 2.6)); Y.push(rcMix(a0, a1, u)); }
  for (let j = 0; j < n; j++) (rcHash(i * 20 + j) < .22 ? white : own).push(j / n * 2 * Math.PI);   // about a fifth of the threads are nearly white
  return { a0, a1, h, w, A, B, Y, sets: [[white, 'rgb(232,246,250)'], [own, `rgb(${RC.HUE[Math.min(2, d)]})`]] };
}
function rcStill(g, L, i, k, glow, hot) {                                                      // what stands still of a cocoon: the light round it, the lead to the name, the dot; k: the brightness, glow: that of the light
  const { AX, NX, DS } = RC.geo, d = L[i].d, c = RC.HUE[Math.min(2, d)], X = RC.M + AX, [a0, a1, r] = rcSpan(i), { h, w } = RC.T[i];
  if (glow) rcGlow(g, X, (a0 + a1) / 2, Math.min(r, X), r, c, glow);
  const zx = RC.M + NX + d * DS - 8, zy = RP.y[i] + RP.pt[i] + 11, ax = X + w * .8, ay = rcClamp(zy, a0 + h * .2, a1 - h * .2), lx = zx - ax, f = g.createLinearGradient(ax, 0, zx, 0);
  f.addColorStop(0, `rgba(${c},${.3 * k})`); f.addColorStop(1, `rgba(${c},${.8 * k})`); g.strokeStyle = f; g.lineWidth = 1;
  g.beginPath(); g.moveTo(ax, ay); g.bezierCurveTo(ax + lx * .3, ay, zx - lx * .35, zy, zx, zy); g.stroke();
  if (hot) rcGlow(g, zx, zy, 17, 17, c, .55 * k);
  g.beginPath(); g.arc(zx, zy, hot ? 3.6 : 2.7, 0, 7);
  if (hot) { g.fillStyle = `rgba(${c},${Math.min(1, k)})`; g.fill(); } else { g.lineWidth = 1.2; g.strokeStyle = `rgba(${c},${Math.max(.5, k)})`; g.stroke(); }
}
function rcSize(c, D) { c.width = Math.round(RC.w * D); c.height = Math.round(RC.h * D); c.style.width = RC.w + 'px'; c.style.height = RC.h + 'px'; const g = c.getContext('2d'); g.setTransform(c.width / RC.w, 0, 0, c.height / RC.h, 0, 0); g.lineCap = 'round'; g.globalCompositeOperation = 'lighter'; return g; }   // a new size clears the canvas
function rcBuild() {                                                                          // the common picture, whole; the bright layer is empty after it
  const t0 = performance.now(), L = RP.list, { AX, NX, DS } = RC.geo;
  RC.end = rcEnds(L); RC.w = Math.ceil(RC.M + NX + Math.max(3, ...L.map(o => o.d)) * DS + 10); RC.h = RP.y[L.length] + RC.AIR; RC.dpr = devicePixelRatio || 1;
  const D = Math.min(RC.dpr, 2, Math.sqrt(1.6e6 / (RC.w * RC.h)));                            // 1.6 Mpx at most: a very long tree gets a slightly softer picture
  RC.T = L.map((o, i) => rcShape(L, i)); RC.ph = L.map((o, i) => RC.ph[i] ?? .66); RC.lit = L.map(() => 0); RC.up = new Set();
  rcArt.style.width = RC.w + 'px'; rcArt.style.height = RC.h + 'px'; rcSize(rcLitCv, D);
  const g = rcSize(rcDim, D); g.lineWidth = .8; g.strokeStyle = `rgba(${RC.HUE[0]},.25)`; g.beginPath(); g.moveTo(RC.M + AX, 0); g.lineTo(RC.M + AX, RC.h); g.stroke();
  for (let i = 0; i < L.length; i++) rcStill(g, L, i, .36, 0, false);
  RC.H = 0; rcWindow();
  RC.builds = RP.builds; RC.sel = -2; RC.box = null; RC.list = null; RC.draws++; RC.ms = performance.now() - t0;
}
function rcLit(s) {                                                                           // the current function s and those it is in; only the band of the last ones is cleared
  const g = rcLitCv.getContext('2d'), L = RP.list; RC.sel = s;
  if (RC.box) { g.clearRect(0, RC.box[0], RC.w, RC.box[1] - RC.box[0]); RC.box = null; } RC.up = new Set();
  if (s < 0 || s >= L.length) return;
  let y0 = Infinity, y1 = 0; const up = []; for (let p = L[s].p; p >= 0; p = L[p].p) up.unshift(p); RC.up = new Set(up);
  const one = (i, k, glow, hot) => { const [a0, a1, r] = rcSpan(i), m = (a0 + a1) / 2; y0 = Math.min(y0, a0 - 12, m - r - 1); y1 = Math.max(y1, a1 + 1, m + r + 1); rcStill(g, L, i, k, glow, hot); };
  for (const p of up) one(p, .82, .124, false); one(s, 1.1, .2, true);
  RC.box = [y0, y1]; RC.lits++;
  if (!still) rcLitCv.animate([{ opacity: .35 }, { opacity: 1 }], { duration: 250, easing: 'ease-out' });
}
function rcWindow() {                                                                         // the live canvas over the seen part of the list: moved only when the scroll comes to its edge
  const H = Math.min(RC.h, RC.vh + 2 * RC.PAD), out = RC.st < RC.y0 || RC.st + RC.vh > RC.y0 + RC.H; if (!RC.vh || H === RC.H && (!out || H === RC.h)) return;
  if (H !== RC.H) { const D = Math.min(RC.dpr, 2), g = (rcLive.width = Math.round(RC.w * D), rcLive.height = Math.round(H * D), rcLive.getContext('2d')); RC.H = H;
    rcLive.style.width = RC.w + 'px'; rcLive.style.height = H + 'px'; g.lineCap = 'round'; g.lineWidth = .8; g.globalCompositeOperation = 'lighter'; }
  RC.y0 = Math.round(rcClamp(RC.st - RC.PAD, 0, RC.h - H)); rcLive.style.top = RC.y0 + 'px'; rcThreads(0);
}
function rcThreads(dt) {                                                                      // the threads of the cocoons in the live canvas, dt seconds later; 0: as they stand, the brightness at once
  const g = rcLive.getContext('2d'), X = RC.M + RC.geo.AX, e = dt ? 1 - Math.exp(-dt * 9) : 1, kx = rcLive.width / RC.w, ky = rcLive.height / RC.H, b = RC.y0 + RC.H;
  g.setTransform(kx, 0, 0, ky, 0, 0); g.clearRect(0, 0, RC.w, RC.H); g.setTransform(kx, 0, 0, ky, X * kx, -RC.y0 * ky);
  for (let i = 0; i < RC.T.length; i++) {
    const o = RC.T[i], z = i === RC.sel ? 1 : RC.up.has(i) ? .62 : 0; if (o.a0 > b) break; if (o.a1 < RC.y0) { RC.lit[i] = z; continue; }
    const k = RC.lit[i] = rcMix(RC.lit[i], z, e), p = RC.ph[i] = (RC.ph[i] + dt * (i === RC.sel ? .52 : .22)) % (2 * Math.PI), { A, B, Y } = o, N = Y.length;
    g.globalAlpha = .42 * rcMix(.36, 1.1, k);
    for (const [set, c] of o.sets) { g.strokeStyle = c;
      for (const f of set) { const s = Math.sin(f + p), q = Math.cos(f + p); g.beginPath(); g.moveTo(A[0] * s + B[0] * q, Y[0]); for (let m = 1; m < N; m++) g.lineTo(A[m] * s + B[m] * q, Y[m]); g.stroke(); } }
  }
}
const rcOn = () => RC.builds >= 0 && RC.H > 0 && rpSeen() && !gitOpen && !document.hidden && fxOn();   // the only place that decides whether the threads flow
function rcTick(now) {
  RC.raf = 0; if (!rcOn()) return; RC.raf = requestAnimationFrame(rcTick);
  const dt = now - RC.last; if (dt < 12 || dgOn) return;                                       // a screen of 120 Hz: every second frame; under the show of an error the tree is not seen
  const t0 = performance.now(); RC.last = now; rcThreads(Math.min(.05, dt / 1000)); RC.frames++; RC.ft = performance.now() - t0;
}
function rcWake() { if (!RC.raf && rcOn()) { RC.last = performance.now() - 16; RC.raf = requestAnimationFrame(rcTick); } }
function rcSparkAt(ln) {                                                                      // the line of the caret on the axis, in the body of the cocoon of its function, not on its ends; outside the functions it is out
  const L = RP.list, R = RP.ROW, c = RAIL.cur; rcSpark.style.opacity = c < 0 ? 0 : 1; if (c < 0) return;
  const [top, bot] = rcSpan(c), h = bot - top, m = Math.min(26, h * .15); let y;
  if (RC.end[c] === c) y = top + h * (.3 + .4 * rcClamp((ln - L[c].a + .5) / (L[c].b - L[c].a + 1), 0, 1));   // nothing inside: about its heart
  else {
    let k = -1, a1 = L[c].b + 1; for (let i = c + 1; i <= RC.end[c]; i = RC.end[i] + 1) { if (L[i].b < ln) k = i; if (i === c + 1) a1 = L[i].a; }
    y = rcClamp(k >= 0 ? rcSpan(k)[1] + 2 : top + R * rcClamp((ln - L[c].a + .5) / Math.max(1, a1 - L[c].a), 0, 1), top + m, bot - m);
  }
  const v = `translate(${RC.M + RC.geo.AX}px,${y.toFixed(1)}px)`; if (v !== RC.at) rcSpark.style.transform = RC.at = v;
}
function rcSync() {                                                                           // after each draw(), after rpSync: comparisons, no reading of the layout
  if (!RP.shown) { if (RC.builds >= 0) { RC.builds = -1; RC.H = 0; for (const c of [rcDim, rcLitCv, rcLive]) c.width = c.height = 0; } return; }   // no tree: the canvases are let go
  if (!RC.geo) return;                                                                        // the first width comes from the observer below, before this frame is painted
  if (RC.builds !== RP.builds) rcBuild();
  if (RC.sel !== RAIL.cur) { rcLit(RAIL.cur); if (RC.H && !rcOn()) rcThreads(0); }
  if (RC.ln !== RAIL.ln || RC.list !== RP.list) { RC.ln = RAIL.ln; RC.list = RP.list; rcSparkAt(RC.ln); }
  rcWake();
}
new ResizeObserver(([e]) => { const w = Math.round(e.contentRect.width), h = Math.ceil(e.contentRect.height); if (!w || !h) return; RC.vh = h;
  if (w !== RC.lw) { RC.lw = w; RC.geo = rcGeo(w); RC.builds = -1; } else if (RC.builds >= 0) rcWindow(); rcSync(); }).observe(rpList);
rpList.addEventListener('scroll', () => { RC.st = rpList.scrollTop; if (RC.builds >= 0) rcWindow(); }, { passive: true });
addEventListener('resize', () => { if (RC.builds >= 0 && (devicePixelRatio || 1) !== RC.dpr) { RC.builds = -1; rcSync(); } });   // another screen or page zoom
document.addEventListener('visibilitychange', () => { if (document.hidden) { cancelAnimationFrame(RC.raf); RC.raf = 0; } else rcWake(); });
new ResizeObserver(rcWake).observe($('gitView'));                                              // the git screen closed
drawAfter.push(rcSync);
