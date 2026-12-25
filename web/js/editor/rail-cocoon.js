'use strict';
// ---- the jellyfish of the tree (rail-panel.js): a function of the top level is a jellyfish left of the names, its tail as long as its block of rows ----
// What is inside the function are beads of light in the tail, each at the height of its name. The shape and the colours are the owner's sample (form 2 of 25.12, Документация/Модули/Дерево функций).
// #rcDim: the faint light in the bells, the leads and the dots, painted once per new tree (RP.builds), width of the list or pixel ratio. #rcLit over it: the big light, the bright leads
// and dots of the current function and those it is in, once per other current function. #rcRest: the dim jellyfish, standing still: each is painted once, and is not touched again.
// #rcLive: the lit one (rcRoot), the only thing painted every frame, by one loop of our own (rcTick); the one lit before it stays there till it has gone dim, then it is painted into
// #rcRest as it stands. The canvas is as tall as the seen part of the list plus PAD on both sides, not as the tree. The gradients (rcDye) and the halos (rcHalo) are made beforehand.
// The loop stands while there is nothing to see (rcOn) and reads no layout. #rcSpark: the warm light on the line of the caret, one transform.
// All lie in #rcArt inside the scrolled list, under the rows, and go with it.
// The thread from the current function to its name in the code and the oval round that name: the second half of the file (RL).
// AX: the axis; R: the widest bell; LW: the width of the narrow canvases, a jellyfish with the halos of its beads; NX: where the names of the top level start; DS: the step of a level.
// The heights, in rows (RP.ROW, 34px): STEP: from a name to the next one inside a function of the top level; TAIL: how far its block goes on
// below the last row of what is in it. In px: MINH: the lowest block of the top level; GAP: between two of them; AIR: free room over the first and under the last one, for their light.
// HUE: the jellyfish, the beads of the first level and of the deeper ones; WAY: the thread to the code, the oval and the light of the current name.
const RC = { AX: 29, R: 37, LW: 96, NX: 97, DS: 18, STEP: 1.75, TAIL: 1.7, MINH: 165, GAP: 12, AIR: 38, M: 76, HUE: ['120,214,200', '126,170,255', '182,152,242'], WAY: ['127,190,255', '126,170,255', '182,152,242'],      // M: how far the canvases go left of the list, room for the glow
  lw: 0, hov: -1, builds: -1, end: [], w: 0, h: 0, dpr: 0, sel: -2, root: -1, box: null, ln: -1, list: null,
  PAD: 150, vh: 0, st: 0, y0: 0, H: 0, T: [], ph: [], lit: [], raf: 0, last: 0, draws: 0, lits: 0, ms: 0, frames: 0, ft: 0 };   // hov: the function under the mouse; vh, st: the height of the list and its scroll; y0, H: the place of the live canvas; ph, lit: the time and the brightness of each jellyfish; ms, ft: the time of the last picture and of the last frame
rpList.insertAdjacentHTML('afterbegin', '<div id="rcArt" aria-hidden="true"><canvas id="rcDim" width="0" height="0"></canvas><canvas id="rcLit" width="0" height="0"></canvas><canvas id="rcRest" width="0" height="0"></canvas><canvas id="rcLive" width="0" height="0"></canvas><i id="rcSpark"></i></div>');
const rcArt = rpList.firstChild, [rcDim, rcLitCv, rcRest, rcLive, rcSpark] = rcArt.children;       // #rail is out of the document till it is shown
rpList.style.marginLeft = -RC.M + 'px'; rpList.style.paddingLeft = RC.M + 'px';
const rcMix = (a, b, t) => a + (b - a) * t, rcClamp = (x, a, b) => Math.min(b, Math.max(a, x));
const rcHash = i => { const q = Math.sin(i * 127.1 + 11.3) * 43758.5; return q - Math.floor(q); };
rpEl.style.setProperty('--rc-nx', RC.NX + 'px'); rpEl.style.setProperty('--rc-ds', RC.DS + 'px');
const rcNear = () => { if (RAIL.cur >= 0) return RAIL.cur; let k = -1; RAIL.list.forEach((o, i) => { if (!o.d && (k < 0 || o.a <= RAIL.ln)) k = i; }); return k; };   // the function that is lit: that of the caret; the caret outside the functions: the nearest one of the top level above it, or the first
function rcEnds(L) { const end = []; for (let i = L.length - 1; i >= 0; i--) { let e = i; while (e + 1 < L.length && L[e + 1].d > L[i].d) e = end[e + 1]; end[i] = e; } return end; }   // the last row of all that is in the function
function rcRoot(i) { while (i >= 0 && RP.list[i].p >= 0) i = RP.list[i].p; return i; }        // the function of the top level it is in: the jellyfish that is lit with it
function rcGlow(g, x, y, r, c, a) { const f = g.createRadialGradient(x, y, 0, x, y, r); f.addColorStop(0, `rgba(${c},${a})`); f.addColorStop(1, `rgba(${c},0)`); g.fillStyle = f; g.fillRect(x - r, y - r, 2 * r, 2 * r); }
const rcSpan = i => { const e = RC.end[i], d = RP.list[i].d; return [RP.y[i] + 2, d ? RP.y[e] + Math.round(RC.STEP * RP.ROW) - 2 : (e + 1 < RP.list.length ? RP.y[e + 1] - RC.GAP : RP.y[e + 1]) - 2]; };   // top, bottom of its block
const rcRowY = i => RP.y[i] + RP.pt[i] + 11;                                                  // the middle of its name
const rcTab = (n, f) => Array.from({ length: n + 1 }, (_, q) => f(q / n)), RC_W = '232,246,250', RC_TOP = 1.25, RC_DIM = .62;   // RC_TOP, RC_DIM: the brightness of the lit jellyfish and of the others
const RC_RIB = [rcTab(12, u => Math.sin(u * 1.62)), rcTab(12, u => Math.cos(u * 1.62))], RC_RIM = [rcTab(40, u => Math.cos(u * 2 * Math.PI)), rcTab(40, u => Math.sin(u * 2 * Math.PI))], RC_TAIL = [rcTab(22, u => Math.sin(u * 5) * (1.5 + 6 * u)), rcTab(22, u => Math.cos(u * 5) * (1.5 + 6 * u))];
const rcHalo = RC.HUE.map(c => { const e = document.createElement('canvas'); e.width = e.height = 128; rcGlow(e.getContext('2d'), 64, 64, 64, c, 1); return e; });   // the halo of a bead, ready
const rcCore = RC.HUE.map(c => { const e = document.createElement('canvas'), g = e.getContext('2d'); e.width = e.height = 32; g.fillStyle = `rgba(${c},.95)`; g.arc(16, 16, 15.2, 0, 7); g.fill(); return e; });   // ... and its core
function rcDye(y0, y1, c, at, a) {                                                            // the ink of a line that goes down from y0 to y1: at: the heights (0..1) where its brightness steps to the next of a; a small bright knot at each step, as in the sample
  const f = rcDim.getContext('2d').createLinearGradient(0, y0, 0, y1), e = .4 / (y1 - y0), put = (u, k) => f.addColorStop(rcClamp(u, 0, 1), `rgba(${c},${Math.min(1, k)})`);
  a.forEach((k, m) => { if (m) put(at[m - 1] + e, k); put(m < at.length ? at[m] - e : 1, k); if (m < at.length) { put(at[m] - e, k + a[m + 1]); put(at[m] + e, k + a[m + 1]); } }); return f;
}
function rcShape(L, i) {                                                                       // the jellyfish i: its measures, inks and beads; what is inside a function has no shape of its own
  if (L[i].d) return null; const [a0, a1] = rcSpan(i), h = a1 - a0, w = Math.min(RC.R, 9 + h * .2), Y = a0 + w, l = a1 - Y - 4, T = RC_TOP, bead = [];
  for (let k = i + 1; k <= RC.end[i]; k++) bead.push({ i: k, y: Math.max(Y + 6, rcRowY(k)), r: 15 + Math.min(16, (L[k].b - L[k].a) * 3), c: Math.min(2, L[k].d) });
  const rib = [RC_W, RC.HUE[0]].map(c => rcDye(Y - w * .95, Y, c, [.22, .78], [.65 * T, .51 * T, .37 * T])), at = [5 / 22, 10 / 22, 15 / 22, 20 / 22], fade = [0, 5, 10, 15, 20].map(q => T * rcMix(.6, .02, q / 23));
  return { a0, a1, h, w, Y, on: false, bead, ribs: rcTab(17, u => rib[rcHash(Math.round(u * 17) + i) < .25 ? 0 : 1]),
    tail: rcTab(16, u => { const j = Math.round(u * 16), n = l * (.55 + .45 * rcHash(i * 20 + j)); return { x: u * 2 - 1, n, s: Math.sin(j * .8 + i), c: Math.cos(j * .8 + i), w: j % 4 ? .7 : 1.1, ink: rcDye(Y + 3, Y + 3 + n, j % 5 === 2 ? RC_W : RC.HUE[0], at, fade) }; }) };
}
function rcBody(g, i, lit) {                                                                  // the jellyfish i as it stands at its time RC.ph[i], in the coordinates of the list, x from the axis; lit: 0..1
  const o = RC.T[i], t = RC.ph[i], k = rcMix(RC_DIM, RC_TOP, lit) / RC_TOP, br = 1 + .07 * Math.sin(t * 1.5 + i * 2), X = Math.sin(t * .4 + i * 2) * 3, Y = o.Y, Rx = o.w * br, Ry = o.w * .95 / br;
  g.globalAlpha = k; g.lineWidth = .85;
  for (let j = 0; j < 18; j++) { const f = j / 18 * 2 * Math.PI + t * .12, a = Math.cos(f) * Rx, b = Math.sin(f) * Rx * .24, [S, C] = RC_RIB; g.strokeStyle = o.ribs[j]; g.beginPath(); g.moveTo(X, Y - Ry); for (let q = 1; q < 13; q++) g.lineTo(X + S[q] * a, Y - C[q] * Ry + S[q] * b); g.stroke(); }
  g.strokeStyle = 'rgb(222,246,248)'; g.lineWidth = 1; const [C, S] = RC_RIM, wave = rcRim(t * 2);
  for (const [q, a] of [[1, .8], [.8, .3]]) { g.globalAlpha = a * k * RC_TOP; g.beginPath(); for (let z = 0; z <= 40; z++) { const x = X + C[z] * Rx * q, y = Y + S[z] * Rx * .24 * q + wave[z]; z ? g.lineTo(x, y) : g.moveTo(x, y); } g.stroke(); }
  g.globalAlpha = k; const s0 = Math.sin(t * 1.1), c0 = Math.cos(t * 1.1), [A, B] = RC_TAIL;
  for (const e of o.tail) { const c = c0 * e.c - s0 * e.s, s = s0 * e.c + c0 * e.s, x = e.x * Rx * .86; g.strokeStyle = e.ink; g.lineWidth = e.w; g.beginPath(); g.moveTo(X + x + B[0] * s, Y + 3); for (let q = 1; q < 23; q++) { const u = q / 22; g.lineTo(X + x * (1 - u * .45) + A[q] * c + B[q] * s, Y + 3 + u * e.n); } g.stroke(); }
  o.bead.forEach((e, j) => { const x = X + Math.sin(e.y * .05 + t * 1.1 + j * 2) * o.w * .35; g.globalAlpha = rcMix(.45, e.i === RC.sel ? .95 : .75, lit); g.drawImage(rcHalo[e.c], x - e.r, e.y - e.r, 2 * e.r, 2 * e.r); g.globalAlpha = 1; g.drawImage(rcCore[e.c], x - 2, e.y - 2, 4, 4); });
}
const rcRim = p => { const s = Math.sin(p) * .9, c = Math.cos(p) * .9; return RC_WAVE[0].map((v, z) => v * c + RC_WAVE[1][z] * s); }, RC_WAVE = [rcTab(40, u => Math.sin(u * 14 * Math.PI)), rcTab(40, u => Math.cos(u * 14 * Math.PI))];   // the edge of the bell waves
function rcRestAt(i) {                                                                        // the place of the jellyfish i in #rcRest: empty while it is lit, else as it stands
  const g = rcRest.getContext('2d'), o = RC.T[i]; g.clearRect(-RC.LW / 2, o.a0 - 4, RC.LW, o.h + 8); if (!o.on) rcBody(g, i, 0);
}
function rcStill(g, L, i, k, hot) {                                                            // the lead from the bell, or from the bead, to the name, and the dot; k: the brightness
  const { AX, NX, DS } = RC, d = L[i].d, c = RC.HUE[Math.min(2, d)], o = RC.T[i], X = RC.M + AX, zx = RC.M + NX + d * DS - 12, zy = rcRowY(i), ax = X + (o ? o.w + 5 : 15), ay = o ? o.Y : zy, lx = zx - ax, f = g.createLinearGradient(ax, 0, zx, 0);
  f.addColorStop(0, `rgba(${c},${o ? .25 * k : 0})`); f.addColorStop(1, `rgba(${c},${.85 * k})`); g.strokeStyle = f; g.lineWidth = hot ? 1.5 : .9;
  g.beginPath(); g.moveTo(ax, ay); g.bezierCurveTo(ax + lx * .55, ay, zx - lx * .6, zy, zx, zy); g.stroke();
  if (hot) rcGlow(g, zx, zy, 17, c, .55 * k);
  g.beginPath(); g.arc(zx, zy, hot ? 3.6 : 2.7, 0, 7);
  if (hot) { g.fillStyle = `rgba(${c},${k})`; g.fill(); } else { g.lineWidth = 1.2; g.strokeStyle = `rgba(${c},${Math.max(.6, k)})`; g.stroke(); }
}
function rcSize(c, D) { c.width = Math.round(RC.w * D); c.height = Math.round(RC.h * D); c.style.width = RC.w + 'px'; c.style.height = RC.h + 'px'; const g = c.getContext('2d'); g.setTransform(c.width / RC.w, 0, 0, c.height / RC.h, 0, 0); g.lineCap = 'round'; g.globalCompositeOperation = 'lighter'; return g; }   // a new size clears the canvas
function rcBuild() {                                                                          // the common picture, whole; the bright layer is empty after it
  const t0 = performance.now(), L = RP.list, { AX, NX, DS } = RC; RC.st = rpList.scrollTop;   // a box put into the document again starts from its top
  RC.end = rcEnds(L); RC.w = Math.ceil(RC.M + NX + Math.max(3, ...L.map(o => o.d)) * DS + 10); RC.h = RP.y[L.length] + RC.AIR; RC.dpr = devicePixelRatio || 1;
  const D = Math.min(RC.dpr, 2, Math.sqrt(1.6e6 / (RC.w * RC.h)));                            // 1.6 Mpx at most: a very long tree gets a slightly softer picture
  RC.T = L.map((o, i) => rcShape(L, i)); RC.ph = L.map((o, i) => RC.ph[i] ?? 3); RC.lit = L.map(() => 0); RC.hov = RC.root = -1; RC.sel = -2;
  rcArt.style.width = RC.w + 'px'; rcArt.style.height = RC.h + 'px'; rcSize(rcLitCv, D);
  const g = rcSize(rcDim, D), X = RC.M + AX, r = rcRest.getContext('2d'); rcRest.width = Math.round(RC.LW * D); rcRest.height = rcDim.height; rcRest.style.width = RC.LW + 'px'; rcRest.style.height = RC.h + 'px'; rcRest.style.left = X - RC.LW / 2 + 'px';
  r.setTransform(rcRest.width / RC.LW, 0, 0, rcRest.height / RC.h, rcRest.width / 2, 0); r.lineCap = 'round'; r.globalCompositeOperation = 'lighter';
  RC.T.forEach((o, i) => { if (o) { rcGlow(g, X, o.Y - o.w * .2, o.w * 1.2, RC.HUE[0], .16); rcRestAt(i); } rcStill(g, L, i, .5, false); });
  RC.H = 0; rcWindow();
  RC.builds = RP.builds; RC.box = null; RC.list = null; RC.draws++; RC.ms = performance.now() - t0;
}
function rcLit(s) {                                                                           // the current function s and those it is in, the light of their jellyfish; only the band of the last ones is cleared
  const g = rcLitCv.getContext('2d'), L = RP.list; RC.sel = s; RC.root = -1;
  if (RC.box) { g.clearRect(0, RC.box[0], RC.w, RC.box[1] - RC.box[0]); RC.box = null; }
  if (s < 0 || s >= L.length) return;
  const i = RC.root = rcRoot(s), { a0, a1, w, Y } = RC.T[i], X = RC.M + RC.AX, y = Y + w * .4, r = Math.min(w * 3.1, y);
  rcGlow(g, X, y, r, RC.HUE[0], .34); rcGlow(g, X, Y - w * .2, w * 1.2, RC.HUE[0], .2);
  for (let p = L[s].p; p >= 0; p = L[p].p) rcStill(g, L, p, .8, false); rcStill(g, L, s, 1, true);
  RC.box = [Math.min(a0 - 12, y - r - 1), Math.max(a1 + 12, y + r + 1)]; RC.lits++;
  if (!still) rcLitCv.animate([{ opacity: .35 }, { opacity: 1 }], { duration: 250, easing: 'ease-out' });
}
function rcWindow() {                                                                         // the live canvas over the seen part of the list: moved only when the scroll comes to its edge
  const H = Math.min(RC.h, RC.vh + 2 * RC.PAD), out = RC.st < RC.y0 || RC.st + RC.vh > RC.y0 + RC.H; if (!RC.vh || H === RC.H && (!out || H === RC.h)) return;
  if (H !== RC.H) { const D = Math.min(RC.dpr, 2), g = (rcLive.width = Math.round(RC.LW * D), rcLive.height = Math.round(H * D), rcLive.getContext('2d')); RC.H = H;
    rcLive.style.width = RC.LW + 'px'; rcLive.style.left = RC.M + RC.AX - RC.LW / 2 + 'px'; rcLive.style.height = H + 'px'; g.lineCap = 'round'; g.globalCompositeOperation = 'lighter'; }
  RC.y0 = Math.round(rcClamp(RC.st - RC.PAD, 0, RC.h - H)); rcLive.style.top = RC.y0 + 'px'; rcSwim(0);
}
function rcSwim(dt) {                                                                         // the lit jellyfish, and those going dim after it, dt seconds later; 0: as they stand, the brightness at once
  const g = rcLive.getContext('2d'), e = dt ? 1 - Math.exp(-dt * 9) : 1, kx = rcLive.width / RC.LW, ky = rcLive.height / RC.H;
  g.setTransform(kx, 0, 0, ky, 0, 0); g.clearRect(0, 0, RC.LW, RC.H); g.setTransform(kx, 0, 0, ky, rcLive.width / 2, -RC.y0 * ky);
  RC.T.forEach((o, i) => {
    const z = i === RC.root ? 1 : 0; if (!o || !z && !o.on) return;
    const k = RC.lit[i] = rcMix(RC.lit[i], z, e); if (!o.on || !z && k < .02) { o.on = !!z; rcRestAt(i); if (!z) return void (RC.lit[i] = 0); }
    RC.ph[i] += dt; if (o.a0 - 4 < RC.y0 + RC.H && o.a1 + 4 > RC.y0) rcBody(g, i, k);
  });
}
const rcOn = () => RC.builds >= 0 && RC.H > 0 && RP.shown && !document.hidden && fxOn();   // the only place that decides whether the lit jellyfish swims
function rcTick(now) {
  RC.raf = 0; if (!rcOn()) return; RC.raf = requestAnimationFrame(rcTick);
  const dt = now - RC.last; if (dt < 12) return;                                               // a screen of 120 Hz: every second frame
  const t0 = performance.now(); RC.last = now; rcSwim(Math.min(.05, dt / 1000)); RC.frames++; RC.ft = performance.now() - t0;
}
function rcWake() { if (!RC.raf && rcOn()) { RC.last = performance.now() - 16; RC.raf = requestAnimationFrame(rcTick); } }
function rcSparkAt(ln) {                                                                      // the line of the caret on the axis, in the block of its function, not on its ends and not over the edge of the bell; outside the functions: of the one that is lit
  const L = RP.list, R = RP.ROW, c = rcNear(); rcSpark.style.opacity = c < 0 ? 0 : 1; if (c < 0) return;
  const [top, bot] = rcSpan(c), h = bot - top, m = Math.min(26, h * .15); let y;
  if (RC.end[c] === c) y = top + h * (.3 + .4 * rcClamp((ln - L[c].a + .5) / (L[c].b - L[c].a + 1), 0, 1));   // nothing inside: about its heart
  else {
    let k = -1, a1 = L[c].b + 1; for (let i = c + 1; i <= RC.end[c]; i = RC.end[i] + 1) { if (L[i].b < ln) k = i; if (i === c + 1) a1 = L[i].a; }
    y = rcClamp(k >= 0 ? rcSpan(k)[1] + 2 : top + R * rcClamp((ln - L[c].a + .5) / Math.max(1, a1 - L[c].a), 0, 1), top + m, bot - m);
  }
  y = Math.max(y, RC.T[rcRoot(c)].Y - 4); const v = `translate(${RC.M + RC.AX}px,${y.toFixed(1)}px)`; if (v !== RC.at) rcSpark.style.transform = RC.at = v;
}
// ---- the thread to the code and the oval ----
// #rcWay in #rail: an svg of four strands and two sparks. #rcOval in .ed-in: a ready picture (dgOvalArt, diag-ring.js), it rides with the code by itself. Both are
// placed by rcLink alone, in a frame of its own; everything else only puts them out with one class (rcHush) and lets the timer bring them back when it has been quiet
// for STILL ms, so there is never a jump: a scroll puts out the thread, another function both. Neither the key nor the scroll reads the layout. They are seen
// only while the tree is shown. Nothing runs at rest: the sparks and the drawing of the strands are finite. A while after they came both go dim (rcFade); the mouse on a name of the
// tree calls the light, the thread and the oval to that function (RC.hov), bright as long as it is there.
const RL = { STILL: 100, N: 4, doc: null, s: -1, a: -1, starts: null, lh: 0, chw: 0, way: false, oval: false, why: 0, last: 0, tm: 0, raf: 0, links: 0, src: '', hot: false, dims: [] };   // s: the function they go to, a: its line; why: how they come back: 0 as they were, 1 with the sparks, 2 drawn anew; links: the countings, for the tests; hot: the mouse is on the name; dims: the two animations of the brightness
Object.assign(DG_ART.rgb, { rc0: RC.WAY[0], rc1: RC.WAY[1], rc2: RC.WAY[2] });               // the colours of the levels for dgOvalArt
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
  const x = h.left + c.x, y = h.top + (o.a - hlTop + .5) * LH, seen = y > top && y < f.bottom - LH / 2 && x > Math.max(f.left - 1, r.right - 12) && x < f.right;   // the pinned headers cover the lines under them, the tree the start of the lines (the whole window)
  if (!seen) return rcShow(false, false);
  const A = [q.right + 8 - r.left, (q.top + q.bottom) / 2 - r.top], Z = [x - 17 - r.left, y - r.top], way = A[1] > RP.TOP && A[1] < RP.TOP + rpList.clientHeight;   // from the end of the line number; the name scrolled out of the list: the oval only; its height is read: the observer of RP.h may come after this frame
  const d = Math.min(2, o.d), art = dgOvalArt(c.w, 'rc' + d), m = Math.max(A[0] + 24, h.left - 34 - r.left), n = v => v.toFixed(1);
  if (art.src !== RL.src) { rcOvalImg.src = RL.src = art.src; rcOvalImg.width = art.w; rcOvalImg.height = art.h; }
  rcOval.style.transform = `translate(${n(c.x + c.w / 2 - art.w / 2)}px,${n((o.a + .5) * LH - art.h / 2)}px)`;
  if (way) {
    const P = rcStrands.map((e, i) => [[A[0], A[1] + (i - 1.5) * 1.6], [m, A[1] + Math.sin(3 + i) * 5], [m - 6, Z[1] + Math.sin(2.4 + i * 2) * 6], [Z[0], Z[1] + (i - 1.5) * 1.8]]);   // the sample's strands, as they stand
    rcWay.style.color = `rgb(${RC.WAY[d]})`; for (const [k, v] of [['x1', A[0]], ['y1', A[1]], ['x2', Z[0]], ['y2', Z[1]]]) rcInk.setAttribute(k, n(v));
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
  if (RC.sel !== rcSel()) { rcLit(rcSel()); if (RC.H && !rcOn()) rcSwim(0); }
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
  else if (o && (built || o.a !== RL.a || LH !== RL.lh || CHW !== RL.chw || starts !== RL.starts && RAIL.ln === o.a)) rcDue();
  RL.a = o ? o.a : -1; RL.starts = starts; RL.lh = LH; RL.chw = CHW;
}
edBody.addEventListener('scroll', () => rcHush(1, false), { passive: true });
rpList.addEventListener('scroll', () => rcHush(1, false), { passive: true });
rpRows.addEventListener('mouseover', e => { const r = e.target.closest('.rp-it'); rcHover(r ? +r.dataset.i : -1); });
rpRows.addEventListener('mouseout', e => { if (!e.relatedTarget || !e.relatedTarget.closest || !e.relatedTarget.closest('.rp-it')) rcHover(-1); });
new ResizeObserver(() => rcHush(0, false)).observe(edBody); addEventListener('resize', () => rcHush(0, false));   // the oval stays with its word
function rcSync() {                                                                           // after each draw(), after rpSync: comparisons, no reading of the layout
  if (!RP.shown) {                                                                            // the show is over: the oval goes with it, the canvases are let go when the box has left the document
    rcShow(false, false); RL.doc = null; RC.hov = -1; if (RC.builds >= 0 && !rpEl.isConnected) { RC.builds = -1; RC.H = 0; for (const c of [rcDim, rcLitCv, rcRest, rcLive]) c.width = c.height = 0; } return;
  }
  if (!RC.vh) return;                                                                         // the first size comes from the observer below, before this frame is painted
  const built = RC.builds !== RP.builds; if (built) rcBuild(); rcLinkSync(built);
  if (RC.sel !== rcSel()) { rcLit(rcSel()); if (RC.H && !rcOn()) rcSwim(0); }
  if (RC.ln !== RAIL.ln || RC.list !== RP.list) { RC.ln = RAIL.ln; RC.list = RP.list; rcSparkAt(RC.ln); }
  rcWake();
}
new ResizeObserver(([e]) => { const w = Math.round(e.contentRect.width), h = Math.ceil(e.contentRect.height); if (!w || !h) return rcSync(); RC.vh = h;
  if (w !== RC.lw) { RC.lw = w; RC.builds = -1; } else if (RC.builds >= 0) rcWindow(); rcSync(); }).observe(rpList);
rpList.addEventListener('scroll', () => { RC.st = rpList.scrollTop; if (RC.builds >= 0) rcWindow(); }, { passive: true });
addEventListener('resize', () => { if (RC.builds >= 0 && (devicePixelRatio || 1) !== RC.dpr) { RC.builds = -1; rcSync(); } });   // another screen or page zoom
document.addEventListener('visibilitychange', () => { if (document.hidden) { cancelAnimationFrame(RC.raf); RC.raf = 0; } else rcWake(); });
drawAfter.push(rcSync);
