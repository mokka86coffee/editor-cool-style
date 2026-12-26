'use strict';
// ---- the fan of the tree (rail-panel.js): from one point at the left edge, the root, a bundle of thin threads goes to the ring before the name of each function ----
// The look is the owner's sample of 26.12 («веер»). The longer the function, the more threads (1–6) and the bigger the ring; the threads part in the middle and meet at both ends.
// The current function (rcNear) and the one under the mouse have them in the accent of the theme; the root stands nearer to the current one. A file of one class has the name of
// the class as a header (rpHead): a dot of its own, and one line from it to the root.
// One canvas, #rcFan, under the seen part of the list and never larger than it: it is not scrolled, it is painted anew with the scroll in mind. Painted by events only (rcDraw, by its key):
// another tree, another current function, the mouse on a name, the scroll of the tree, the size, the accent. At rest there is no frame and no timer; the lights under the root and under the
// current ring are two elements with a css breath of their opacity (rail-fan.css), so they cost no painting. Another current function in the same tree: the root goes to its new place for
// RC.MOVE ms (rcStep, the only frames here), then one light runs along the first thread of the bundle, once (rcRunLight, an animation of the compositor); «эффекты: выключено», reduced motion: at once.
// The colours are those for the dark: a light scene inverts the whole layer (own.css); only the two lights lie outside it there, in #rpGlow: the breath under a filter has the video card
// filter anew in every frame. The place x is counted in the canvas, whose left edge is RC.M px left of the list.
// The thread to the name in the code and the oval round it: rail-link.js.
const RC = { M: 76, W: 250, X: 30, HX: 74, LV: [158, 190, 208, 226], TX: 14, HTX: 16, AIR: 16, MAX: 120, MOVE: 350, RUN: 1900, INK: '206,226,224',      // X: the root; HX: the dot of the header; LV: the rings by levels; TX, HTX: from a ring, from the dot to its name; AIR: free room over the first and under the last row; MAX: so many threads at most in one painting
  hov: -1, sel: -2, builds: -1, list: null, sizes: '', T: [], vh: 0, H: 0, st: 0, mid: 0, dpr: 0, th: '', acc: '', key: '', draws: 0, strokes: 0,
  cur: -1, from: 0, t0: 0, raf: 0, run: null, place: '' };   // hov: the function under the mouse; sel: the one the light is on; T: the threads, the ring and its place of each function; vh, st: the height of the list and its scroll; H: the height of the canvas; mid: the height of the root; th, acc: the accent as the theme has it and as «r,g,b»; draws, strokes: the paintings and the threads of the last one, for the tests; cur: the current function of the last painting, -1: another tree; from, t0, raf: the way of the root, where and when it began, its frame; run: the light on the bundle, place: what its way was counted from
rpEl.insertAdjacentHTML('afterbegin', '<i class="rc-gl" aria-hidden="true"></i><i class="rc-gl" aria-hidden="true"></i><canvas id="rcFan" width="0" height="0" aria-hidden="true"></canvas><i class="rc-run" aria-hidden="true"></i>');
const [rcGlRoot, rcGlCur, rcFan, rcRunEl] = rpEl.children;                                             // #rail is out of the document till it is shown
rcFan.style.left = rcGlRoot.style.left = rcGlCur.style.left = rcRunEl.style.left = RP.LEFT - RC.M + 'px'; rcFan.style.top = rcGlRoot.style.top = rcGlCur.style.top = rcRunEl.style.top = RP.TOP + 'px'; rcFan.style.width = RC.W + 'px';
rpList.style.marginLeft = -RC.M + 'px'; rpList.style.paddingLeft = RC.M + 'px';
const rcClamp = (x, a, b) => Math.min(b, Math.max(a, x));
const rcHash = i => { const q = Math.sin(i * 127.1 + 4.7) * 43758.5; return q - Math.floor(q); };   // the constant «chance» of the sample
const rcNear = () => { if (RAIL.cur >= 0) return RAIL.cur; let k = -1; RAIL.list.forEach((o, i) => { if (!o.d && (k < 0 || o.a <= RAIL.ln)) k = i; }); return k; };   // the current function: that of the caret; the caret outside the functions: the nearest one of the top level above it, or the first
const rcSel = () => RC.hov >= 0 ? RC.hov : rcNear();                                          // the function the light is on
const rcX = l => l < 0 ? RC.HX : RC.LV[Math.min(3, l)];                                       // the ring of the level l, -1: the header
const rcNX = l => rcX(l) - RC.M + (l < 0 ? RC.HTX : RC.TX);                                   // the name of the level l, from the left of the list
function rcSizes() {                                                                          // by the lengths of the functions: once per new list
  RC.list = RP.list; RC.T = RP.list.map(o => { const s = rcClamp(Math.log((o.b - o.a + 1) / 5) / Math.log(28), 0, 1), l = o.d - RP.head; return { n: 1 + Math.round(5 * s), r: +(2 + 2.6 * s).toFixed(1), x: rcX(l), l }; });
  RC.sizes = RC.T.map(t => t.n + ':' + t.r).join();
}
function rcAccent() {                                                                         // the accent of the theme, by its text: no style is read on the way of a key
  const h = THEMES[themeI][1]; if (h === RC.th) return; RC.th = h;
  const x = rcFan.getContext('2d'); x.fillStyle = h; RC.acc = [1, 3, 5].map(i => parseInt(x.fillStyle.slice(i, i + 2), 16)).join();
}
function rcThread(i, k, n, mid, y) {                                                          // the thread k of the n of the function i, from the root to its ring: the four points of the curve
  const x = RC.T[i].x, s = i * 11 + k, o = rcHash(s) - .5, X = RC.X;
  return [X + o * 3, mid + o * 5, X + 38 + rcHash(s + 3) * 16, mid + (y - mid) * .06 + o * 26, Math.min(x, RC.LV[1]) - 74 - rcHash(s + 5) * 16, y + o * 12, x - 5, y + (k - (n - 1) / 2) * .5];   // LV[1]: a deeper bundle comes in as one of the second level, not along the rings above it
}
function rcStep() {                                                                           // a frame of the way of the root; at its end the light
  RC.raf = 0; if (!RP.shown) return; const on = performance.now() - RC.t0 < RC.MOVE; if (on) RC.raf = requestAnimationFrame(rcStep);
  rcDraw(); if (!on) rcRunLight();
}
function rcRunLight() {
  const i = RC.cur, t = RC.T[i]; if (!fxOn() || !t || t.l < 0) return; const y = RP.y[i] + RP.row / 2 - RC.st; if (y < 8 || y > RC.vh - 8) return;   // the header has no bundle; the current one is scrolled out
  const p = rcThread(i, 0, t.n, RC.mid, y), at = (u, k) => { const v = 1 - u; return (v * v * v * p[k] + 3 * v * v * u * p[k + 2] + 3 * v * u * u * p[k + 4] + u * u * u * p[k + 6]).toFixed(1); };
  rcNoRun(); RC.run = rcRunEl.animate(Array.from({ length: 17 }, (_, q) => ({ transform: `translate(${at(q / 16, 0)}px,${at(q / 16, 1)}px)`, opacity: Math.sin(Math.PI * q / 16) })), RC.RUN);
}
function rcNoRun() { if (RC.run) RC.run.cancel(); RC.run = null; }
function rcDraw() {
  if (!RP.shown || !RC.vh || RC.builds !== RP.builds) return; if (RC.list !== RP.list) rcSizes(); rcAccent();
  const L = RP.list, cur = rcNear(), dpr = Math.min(2, devicePixelRatio || 1), paper = !!SC().light; RC.sel = rcSel();
  if (cur !== RC.cur) { if (RC.cur >= 0 && fxOn()) { RC.from = RC.mid; RC.t0 = performance.now(); if (!RC.raf) RC.raf = requestAnimationFrame(rcStep); } RC.cur = cur; }   // changes in a row: from where the root is now, in the same loop
  const left = RC.raf ? 1 - rcClamp((performance.now() - RC.t0) / RC.MOVE, 0, 1) : 0, place = [RP.builds, RC.sizes, cur, RC.st, RC.vh].join('|'), key = [place, RC.hov, dpr, RC.acc, paper, left].join('|');
  if (place !== RC.place) { RC.place = place; rcNoRun(); }
  if (key === RC.key) return; RC.key = key; RC.draws++;
  const g = rcFan.getContext('2d'), H = RC.vh, row = RP.row, A = RC.acc, { X, INK } = RC, Y = i => RP.y[i] + row / 2 - RC.st, on = i => i === cur || i === RC.hov;
  if (RC.H !== H || RC.dpr !== dpr) { rcFan.width = Math.round(RC.W * dpr); rcFan.height = Math.round(H * dpr); rcFan.style.height = H + 'px'; RC.H = H; RC.dpr = dpr; }
  g.setTransform(dpr, 0, 0, dpr, 0, 0); g.clearRect(0, 0, RC.W, H);
  // the root: between the current row, pressed to the edge when it is scrolled out, and the middle of the seen rows
  const at = rcClamp(Y(cur), RC.AIR, H - RC.AIR), to = at + ((Math.max(0, Y(0)) + Math.min(H, Y(L.length - 1))) / 2 - at) * .45, mid = RC.mid = to + (RC.from - to) * left ** 3;
  const seen = []; for (let i = 0; i < L.length; i++) if (Y(i) > -row && Y(i) < H + row) seen.push(i);
  // the threads: to the seen rows and the lit ones; too many — fewer in each bundle
  const line = (x0, y0, x1, y1, x2, y2, x3, y3) => { g.beginPath(); g.moveTo(x0, y0); g.bezierCurveTo(x1, y1, x2, y2, x3, y3); g.stroke(); };
  const quiet = seen.filter(i => !on(i) && RC.T[i].l >= 0), lit = [RC.hov, cur].filter((i, k, Q) => i >= 0 && RC.T[i].l >= 0 && Q.indexOf(i) === k), sum = quiet.reduce((s, i) => s + RC.T[i].n - 1, 0), room = RC.MAX - quiet.length - lit.reduce((s, i) => s + RC.T[i].n, 0), part = sum > room ? Math.max(0, room / sum) : 1;
  RC.strokes = 0;
  const bundle = (i, n, hot) => {
    for (let k = 0; k < n; k++) { RC.strokes++;
      if (hot) { g.strokeStyle = `rgba(${A},${k ? .5 : i === cur ? 1 : .8})`; g.lineWidth = k ? .9 : 1.7; } else { g.strokeStyle = `rgba(${INK},${.18 + rcHash(i * 3 + k) * .3})`; g.lineWidth = .85; }
      line(...rcThread(i, k, n, mid, Y(i))); } };
  for (const i of quiet) bundle(i, 1 + Math.floor((RC.T[i].n - 1) * part), false);
  for (const i of lit) bundle(i, RC.T[i].n, true);
  const dot = (x, y, r, c) => { g.fillStyle = c; g.beginPath(); g.arc(x, y, r, 0, 7); g.fill(); };
  const light = (x, y, r, a) => { const f = g.createRadialGradient(x, y, 0, x, y, r); f.addColorStop(0, `rgba(${A},${a})`); f.addColorStop(1, `rgba(${A},0)`); g.fillStyle = f; g.fillRect(x - r, y - r, 2 * r, 2 * r); };
  if (RP.head) { const y = Y(0), h = mid - y, hot = on(0); g.strokeStyle = hot ? `rgb(${A})` : `rgba(${INK},.7)`; g.lineWidth = 1.3; line(RC.HX, y, RC.HX - 40, y + Math.min(15, h * .2), X, y + Math.min(75, h * .7), X, mid); if (!hot) light(RC.HX, y, 20, .2); }
  for (const i of seen) { const t = RC.T[i], y = Y(i), r = t.l < 0 ? 4.2 : t.r;
    if (on(i)) { if (i !== cur) light(t.x, y, 17, .27); dot(t.x, y, t.l < 0 ? r : r + .6, `rgb(${A})`); } else if (t.l < 0) dot(t.x, y, r, `rgba(${INK},.95)`);
    else { g.strokeStyle = `rgba(${INK},.55)`; g.lineWidth = 1.2; g.beginPath(); g.arc(t.x, y, r, 0, 7); g.stroke(); } }
  dot(X, mid, 4, `rgb(${A})`);
  // the two lights: moved here, they breathe by themselves
  const box = paper ? rpGlow : rpEl; if (rcGlRoot.parentNode !== box) box.prepend(rcGlRoot, rcGlCur);
  const put = (e, x, y) => { e.style.transform = `translate(${x}px,${y.toFixed(1)}px)`; };
  const y = Y(cur), out = y < 8 || y > H - 8; put(rcGlRoot, X, mid); put(rcGlCur, RC.T[cur].x, out ? 0 : y); rcGlCur.style.visibility = out ? 'hidden' : '';
}
function rcDrop() { RC.builds = -1; RC.H = 0; RC.key = ''; RC.T = []; RC.list = null; rcNoRun(); rcFan.width = rcFan.height = 0; }   // the box has left the document: the canvas is let go
function rcBuilt() { RC.builds = RP.builds; RC.hov = -1; RC.cur = -1; cancelAnimationFrame(RC.raf); RC.raf = 0; RC.st = rpList.scrollTop; }          // another tree: its scroll is read once; a box put into the document again starts from its top
rpList.addEventListener('scroll', () => { RC.st = rpList.scrollTop; rcDraw(); }, { passive: true });
addEventListener('resize', rcDraw);                                                           // another screen or page zoom: the key has the pixel ratio
