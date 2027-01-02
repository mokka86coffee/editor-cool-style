'use strict';
// ---- stage: the layout around the beacon, the column of digits, the frame loop ----
let W = 0, H = 0, DPR = 1, bx = 0, by = 0, RAD = 0, narrow = false, tiles = [], statics = null;
// the bundle: strands gathering from the raw text into a throat and on into the beacon, with light running along them
const flC = document.getElementById('fl'), fl = flC.getContext('2d'); let strands = [], flow = [], flowT = 0, flBox = [0, 0, 0, 0];
const bez = (c, t) => { const u = 1 - t, a = u * u * u, b = 3 * u * u * t, d = 3 * u * t * t, e = t * t * t; return [a * c[0] + b * c[2] + d * c[4] + e * c[6], a * c[1] + b * c[3] + d * c[5] + e * c[7]]; };
const strandPt = (st, t) => t < .7 ? bez(st.a, t / .7) : bez(st.b, (t - .7) / .3);
// running digits: a column of raw text whose words keep turning into bits, and a wall of bits that flips and ripples
const TEAL = ['#2c8e89', '#4fd1c5', '#7fe3da', '#c4f5f0'], HOT = ['#ff9a3c', '#ffffff', '#ffd08a'];
let words = [], flick = [], tFont = '', tlh = 12, cells = [], rowLen = [], ripples = [], cw = 9, ch = 14, wFont = '', rowsN = 0, wy0 = 0, ripT = 0;
function drawCell(ctx, cl, color, alpha) {
  ctx.globalAlpha = alpha;
  if (cl.big) { ctx.beginPath(); ctx.arc(cl.x, cl.y, cw * .36, 0, 6.283); ctx.lineWidth = 1.2; ctx.strokeStyle = color; ctx.stroke(); }
  else { ctx.fillStyle = color; ctx.fillText(cl.d, cl.x, cl.y); }
}
// the colour «r,g,b» of a line on the scene's own canvases: in a light scene its inversion with the hue turned back, the same as the filter of own.css gives the other layers.
// These canvases are the size of the window or change in every second frame, so they are drawn in it at once and need no filter
function ink(c) {
  const L = SC().light; if (!L) return c; const [r, g, b] = c.split(',').map(v => 255 - v);
  if (L.ink && b - r < 100) return L.ink;                                      // the theme's own ink (LIGHTS, light.js), for all but the warm accents
  const f = v => Math.round(Math.min(255, Math.max(0, v)));
  return [f(-.574 * r + 1.43 * g + .144 * b), f(.426 * r + .43 * g + .144 * b), f(.426 * r + 1.43 * g - .856 * b)].join();
}
const inkMix = () => SC().light ? 'source-over' : 'lighter';                  // light on the dark adds up, ink on the light covers
function buildDigits() {
  const r = mulberry(11), chars = '01{}[]();:=<>/_.-#$%&*abcdefxyz'; words = []; flick = []; cells = []; rowLen = []; ripples = [];
  // ---- raw text down the left edge ----
  if (!narrow) {
    tlh = Math.max(9.5, H / 76); const fs = tlh * .72, tw = W * .15; tFont = `${fs}px ui-monospace, Menlo, Consolas, monospace`; dg.font = tFont;
    hero.style.setProperty('--dgf', tFont); hero.style.setProperty('--dgl', tlh + 'px');
    for (let y = H * .1; y < H * .66; y += tlh) {                                               // the top of the column is covered by the tabs and the menu (#side): sideClip() clips it there
      let x = 6, n = 1 + (r() * 5 | 0);
      for (let k = 0; k < n && x < tw; k++) {
        let wd = ''; const len = 2 + (r() * 9 | 0); for (let i = 0; i < len; i++) wd += chars[(r() * chars.length) | 0];
        const w = { x, y, n: len, s: wd, w: 0, col: r() < .08 ? `rgba(${ink('255,170,90')},.8)` : `rgba(${ink('170,205,210')},${(.2 + r() * .4) * (1 - x / tw * .6)})` };
        w.w = dg.measureText(wd).width; words.push(w); x += w.w + fs * (.6 + r() * 1.6);
      }
    }
  }
  // the canvas covers only the column: the strips runDigits clears plus 2 px, on a 4 px grid so that x0 * DPR (1, 1.25, 1.5) is a whole pixel
  // and every word lands on the same device pixels as on a full-scene canvas
  if (!words.length) { dgC.width = dgC.height = 0; dgC.style.display = 'none'; rowsN = 0; return; }
  let a = Infinity, b = Infinity, c = -Infinity, d = -Infinity;
  for (const w of words) { a = Math.min(a, w.x - 1); b = Math.min(b, w.y - tlh / 2); c = Math.max(c, w.x + w.w + 1); d = Math.max(d, w.y + tlh / 2); }
  const x0 = Math.max(0, Math.floor((a - 2) / 4) * 4), y0 = Math.max(0, Math.floor((b - 2) / 4) * 4), bw = Math.ceil((c + 2 - x0) / 4) * 4, bh = Math.ceil((d + 2 - y0) / 4) * 4;
  Object.assign(dgC.style, { display: '', left: x0 + 'px', top: y0 + 'px', width: bw + 'px', height: bh + 'px' });
  if (dgC.dataset.clip) dgC.style.clipPath = `inset(${Math.max(0, dgC.dataset.clip - y0)}px 0 0 0)`;   // sideClip's line under the menu, in the scene's coordinates
  dgC.width = Math.round(bw * DPR); dgC.height = Math.round(bh * DPR); dg.setTransform(DPR, 0, 0, DPR, -x0 * DPR, -y0 * DPR);
  dg.font = tFont; dg.textAlign = 'left'; dg.textBaseline = 'middle';
  for (const w of words) { dg.fillStyle = w.col; dg.fillText(w.s, w.x, w.y); }
  rowsN = 0;
  dg.globalAlpha = 1;
}
function runDigits(t, dt, h) {
  // words of the raw text flip into bits for a moment, then come back
  dg.font = tFont; dg.textAlign = 'left'; dg.textBaseline = 'middle'; dg.globalAlpha = 1;
  while (flick.length < 22 && words.length) { const w = words[(Math.random() * words.length) | 0]; if (!w.busy) { w.busy = true; flick.push({ w, until: t + .5 + Math.random() * 1.8, next: 0, hot: Math.random() < .2 }); } else break; }
  for (let i = flick.length - 1; i >= 0; i--) {
    const f = flick[i], w = f.w, done = t > f.until; if (!done && t < f.next) continue; f.next = t + .07;
    dg.clearRect(w.x - 1, w.y - tlh / 2, w.w + 2, tlh);
    if (done) { dg.fillStyle = w.col; dg.fillText(w.s, w.x, w.y); w.busy = false; flick.splice(i, 1); continue; }
    let s2 = ''; for (let k = 0; k < w.n; k++) s2 += Math.random() < .5 ? '0' : '1';
    dg.fillStyle = `rgba(${ink(f.hot ? '255,180,100' : '235,248,250')},.95)`; dg.fillText(s2, w.x, w.y);
  }
}
// the name of the file, GIT, COMMIT and ЗАПРОСЫ: beside the object of the theme where there is room (ownPlace, scene/own.js), else inside the ring
function placeTag() {
  if (ownPlace()) return;
  const tag = document.getElementById('tag'); tag.style.left = bx + 16 + 'px'; tag.style.top = by + 'px';
  const gm = document.getElementById('gitBtn'), cb = document.getElementById('cmBtn'), rq = document.getElementById('rqBtn'); gm.style.left = cb.style.left = rq.style.left = bx + 'px'; gm.style.top = by + RAD * .46 + 'px'; cb.style.top = by + RAD * .46 + 42 + 'px'; rq.style.top = by + RAD * .46 + 84 + 'px';
}
// the places kept for what changes with the open file, by selector: the code field (and the terminal in it) at its full height, the column of the tabs, the caption's
// whole row, the line and column. The folder name on the ring stays off these, not off the boxes of the moment, so opening a file does not move it (D356)
function sceneHold() {
  if (narrow || typeof EDH === 'undefined') return {};
  const h = hero.getBoundingClientRect(), t = document.getElementById('tag').getBoundingClientRect(), x = h.left + W * .19, top = Math.min(20, Math.max(12, innerHeight * .018));   // .ed in code.css
  const out = { '.ed': { left: x, top: h.top, right: h.right, bottom: h.top + top + innerHeight * EDH[Math.min(edHi, EDH.length - 1)] / 100 }, '#side': { left: h.left, top: h.top, right: x, bottom: h.bottom },
    '#pos': { left: h.right - 300, top: h.bottom - 26, right: h.right, bottom: h.bottom } };
  if (!document.documentElement.classList.contains('edfull')) out['#tag'] = { left: t.left, top: t.top, right: h.right, bottom: t.bottom };
  for (const k in out) { const q = out[k]; q.width = q.right - q.left; q.height = q.bottom - q.top; }
  return out;
}
// a scene without frames (SC().rest): the sizes, the caption, the code, the radar and its own paper; nothing of the common scene is drawn and its canvases are let go
function buildRest() {
  sizeGL(); placeTag(); statics = null; tiles = []; strands = []; flow = []; words = []; flick = [];
  for (const c of [hudC, flC, dgC]) c.width = c.height = 0; flC.style.display = dgC.style.display = 'none';
  paintTag(); relayout(); ownFit(); typeof rdLayout === 'function' && rdLayout(); typeof kmBuild === 'function' && kmBuild(); typeof kmFlyBuild === 'function' && kmFlyBuild(); typeof kmGaBuild === 'function' && kmGaBuild(); lastT = 0;
}
function build() {
  W = hero.clientWidth; H = hero.clientHeight; DPR = Math.min(devicePixelRatio || 1, 1.5); narrow = W < 860;
  bx = W * (narrow ? .5 : .58); by = H * (narrow ? .74 : .71); RAD = Math.min(W * (narrow ? .28 : .12), H * .23);
  typeof rnSpinRun === 'function' && rnSpinRun();                                                // the letter on the ring sleeps in a scene at rest and wakes after it
  if (SC().rest) { if (boltF) { boltF = 0; document.getElementById('hl').style.filter = ''; } return buildRest(); }   // out of the storm in the middle of a strike: no frame would take its light off the code
  hudC.width = Math.round(W * DPR); hudC.height = Math.round(H * DPR); hud.setTransform(DPR, 0, 0, DPR, 0, 0);
  sizeGL();
  placeTag();
  [['g1', .2, .6], ['g2', .23, .86], ['g3', .66, .4]].forEach(([id, x, y]) => { document.getElementById(id).style.cssText = `left:${W * x}px;top:${H * y}px`; });

  // ---- things that never change, drawn once: sample frames, wire volumes, columns of readouts ----
  statics = document.createElement('canvas'); statics.width = hudC.width; statics.height = hudC.height;
  const g = statics.getContext('2d'), own = SC().own, off = c => { c.beginPath(); c.rect(0, 0, W, H); c.arc(bx, by, RAD * 1.03, 0, 6.2832); c.clip('evenodd'); const b = SC().bare; if (b) { c.beginPath(); c.rect(0, 0, W, H); c.rect(bx + b[0] * RAD, by + b[1] * RAD, (b[2] - b[0]) * RAD, H); c.clip('evenodd'); } };   // off: nothing is drawn over the object of the theme
  g.setTransform(DPR, 0, 0, DPR, 0, 0); if (own) off(g); const r = mulberry(31);
  tiles = []; for (let i = 0; i < (narrow ? 5 : 9); i++) { const s = RAD * (.2 + r() * .34); tiles.push({ x: bx + (r() * 2 - 1) * RAD * 3 - s / 2, y: by + (r() * 2 - 1) * RAD * 1.5 - s / 2, s }); }
  if (!narrow) {
    // small wire volumes scattered in the depth, tied together with hairlines
    const u = Math.min(W * .075, H * .14), pts = [];
    const box = (ox, oy, s, al) => { const dx = s * .34, dy = -s * .22, A = [[0, 0], [s, 0], [s, s * .8], [0, s * .8]]; g.strokeStyle = `rgba(${ink('79,209,197')},${al})`; g.beginPath();
      for (const o of [[0, 0], [dx, dy]]) { A.forEach(([x, y], i) => (i ? g.lineTo : g.moveTo).call(g, ox + x + o[0], oy + y + o[1])); g.closePath(); }
      A.forEach(([x, y]) => { g.moveTo(ox + x, oy + y); g.lineTo(ox + x + dx, oy + y + dy); }); g.stroke(); pts.push([ox + s + dx, oy + dy], [ox, oy + s * .8]); };
    const mesh = (ox, oy, s, al) => { g.strokeStyle = `rgba(${ink('79,209,197')},${al})`; g.beginPath(); for (let i = 0; i <= 5; i++) { g.moveTo(ox + s * i / 5, oy); g.lineTo(ox + s * i / 5, oy + s); g.moveTo(ox, oy + s * i / 5); g.lineTo(ox + s, oy + s * i / 5); } g.stroke(); pts.push([ox, oy], [ox + s, oy + s]); };
    g.lineWidth = .8;
    box(W * .66, H * .3, u, .32); box(W * .8, H * .5, u * .8, .26); box(W * .56, H * .68, u * .7, .22); box(W * .9, H * .22, u * .6, .22); box(W * .25, H * .12, u * .6, .18);
    mesh(W * .74, H * .68, u * .8, .22); mesh(W * .88, H * .74, u * .6, .18); mesh(W * .6, H * .16, u * .55, .18); mesh(W * .1, H * .72, u * .6, .14);
    g.strokeStyle = `rgba(${ink('79,209,197')},.16)`; g.beginPath();
    [[0, 3], [1, 10], [2, 11], [5, 13], [6, 12], [4, 15]].forEach(([i, j]) => { g.moveTo(pts[i][0], pts[i][1]); g.lineTo(pts[j][0], pts[j][1]); });
    g.moveTo(pts[1][0], pts[1][1]); g.lineTo(bx + RAD * 1.08, by + RAD * .2); g.stroke();
    g.font = '8px ui-monospace, Menlo, monospace';
    [[.5, .88, `rgba(${ink('79,209,197')},.6)`], [.9, .16, `rgba(${ink('200,225,120')},.6)`]].forEach(([fx, fy, col]) => {
      for (let i = 0; i < 4; i++) { g.fillStyle = col; g.globalAlpha = 1 - i * .22; let t = ''; const n = 10 + (r() * 14 | 0); for (let j = 0; j < n; j++) t += r() < .2 ? ' ' : '0123456789ABCDEF.:'[(r() * 18) | 0]; g.fillText(t, W * fx, H * fy + i * 11); } });
    g.globalAlpha = 1;
  }
  paintTag(); relayout();
  // static layer, painted once
  hud.clearRect(0, 0, W, H); hud.save(); if (own) off(hud);
  hud.drawImage(statics, 0, 0, W, H);
  tiles.forEach(q => { hud.fillStyle = `rgba(${ink('150,180,195')},.1)`; hud.fillRect(q.x, q.y, q.s, q.s); hud.strokeStyle = `rgba(${ink('200,220,230')},.16)`; hud.lineWidth = 1; hud.strokeRect(q.x + .5, q.y + .5, q.s, q.s); });
  // the bundle, painted once on the static layer
  strands = []; flow = [];
  if (narrow) { flC.width = flC.height = 0; flC.style.display = 'none'; }                          // no bundle in a narrow window
  else {
    const strip = document.getElementById('strip'), sr = mulberry(5), R2 = (a, b) => a + sr() * (b - a), tx = bx - RAD * 1.42, ty = by, ex = own ? x => tx + (x - tx) * .39 / 1.38 : x => x;   // ex: the second half of a strand ends at the object's edge, not at the centre
    hud.globalCompositeOperation = inkMix(); hud.lineWidth = .8;
    // the left ends: the lowest at the top of the coin's name (#coins), the fan .32 of the height tall, but starting under the first height of the code area (EDH[0]);
    // a strand strays up to .035 H from the middle of its group
    const jit = H * .035, low = strip.offsetTop + strip.querySelector('#coins').offsetTop - jit, high = Math.min(low, Math.max(low - H * .25, H * .54 + jit));
    for (const [k, cnt] of [[0, 8], [.28, 9], [.56, 10], [.8, 10], [1, 10]]) {                      // k: from the highest group to the lowest
      const y0 = high + (low - high) * k, far = (y0 - ty) / H, x0 = W * R2(0, .1), reach = tx * R2(.3, .75), lift = H * R2(-.02, .14) * far * 2.4;
      for (let i = 0; i < cnt; i++) {
        const sy = y0 + R2(-.035, .035) * H, sx = x0 + R2(-.02, .05) * W, tyy = ty + R2(-.022, .022) * H, j = R2(-.012, .012) * H;
        const a = [sx, sy, sx + reach + R2(-.02, .02) * W, sy + lift + j, tx - W * R2(.035, .06), tyy + (sy - ty) * (.3 + Math.abs(far) * .9) + j, tx, tyy];
        const b = [tx, tyy, ex(tx + RAD * .5), tyy - (a[5] - tyy) * .25, ex(bx - RAD * .5), by + R2(-.3, .3) * RAD, ex(bx - RAD * .04), by + R2(-.06, .06) * RAD];
        strands.push({ a, b }); hud.strokeStyle = `rgba(${ink('210,224,255')},${R2(.14, .38)})`;
        hud.beginPath(); hud.moveTo(a[0], a[1]); hud.bezierCurveTo(a[2], a[3], a[4], a[5], a[6], a[7]); hud.bezierCurveTo(b[2], b[3], b[4], b[5], b[6], b[7]); hud.stroke();
      }
    }
    if (!SC().light) {                                                                         // the glow of the knot: inverted, it would be a dirty spot
    const g = hud.createRadialGradient(tx, ty, 0, tx, ty, RAD * .5); g.addColorStop(0, 'rgba(235,242,255,.5)'); g.addColorStop(.3, 'rgba(190,210,255,.14)'); g.addColorStop(1, 'rgba(190,210,255,0)');
    hud.fillStyle = g; hud.beginPath(); hud.arc(tx, ty, RAD * .5, 0, 6.283); hud.fill();
    }
    hud.globalCompositeOperation = 'source-over';
    flBox = [0, H * .3, bx + 12, H * .7];                                                         // from .3 H to the scene's bottom
    // the canvas covers only flBox, down to the bottom, its top on a 4 px grid so that every dot lands on the same pixels as on a full-scene canvas;
    // the top is taken from the highest dot along the strands (radius 1.4) with 4 px to spare, never below flBox's own top
    let minY = Infinity; for (const st of strands) for (let i = 0; i <= 200; i++) minY = Math.min(minY, strandPt(st, i / 200)[1] - 1.4);
    const top = Math.max(0, Math.floor(Math.min(H * .3, minY - 4) / 4) * 4), bw = Math.ceil((bx + 12) / 4) * 4, bh = H - top;
    Object.assign(flC.style, { display: '', left: '0px', top: top + 'px', width: bw + 'px', height: bh + 'px' });
    flC.width = bw; flC.height = bh; fl.setTransform(1, 0, 0, 1, 0, -top);
  }
  hud.restore(); ownFit();
  // ring sprites: arcs on one, tick marks on the other, each drawn once and rotated by CSS
  const ringEl = document.getElementById('ring'), S = Math.ceil(RAD * 1.2 + 34) * 2, cs = ringEl.querySelectorAll('canvas'), pulse = ringEl.querySelector('.pulse');
  ringEl.style.left = bx + 'px'; ringEl.style.top = by + 'px';
  { const pr = RAD * .9, sz = pr * 2 + 12, sv = document.getElementById('pomo'); sv.setAttribute('width', sz); sv.setAttribute('height', sz); sv.style.margin = -sz / 2 + 'px'; for (const c of sv.children) { c.setAttribute('cx', sz / 2); c.setAttribute('cy', sz / 2); c.setAttribute('r', pr); c.setAttribute('pathLength', 1); } }
  cs.forEach((c, i) => {
    c.width = c.height = Math.round(S * DPR); c.style.cssText = `width:${S}px;height:${S}px;left:${-S / 2}px;top:${-S / 2}px`;
    const h = c.getContext('2d'); h.setTransform(DPR, 0, 0, DPR, 0, 0); h.translate(S / 2, S / 2); h.globalCompositeOperation = 'lighter';
    const arc = (rad, a0, a1, w, al) => { h.strokeStyle = `rgba(255,128,44,${al})`; h.lineWidth = w; h.beginPath(); h.arc(0, 0, rad, a0, a1); h.stroke(); };
    if (!i) { h.shadowColor = 'rgba(255,110,24,.95)'; h.shadowBlur = 22; arc(RAD, -2.3, 2.5, 2.6, .9); arc(RAD, -2.3, 2.5, 7, .14); h.shadowBlur = 10; arc(RAD * 1.08, -.9, -.1, 1, .5); arc(RAD * 1.08, 2.9, 3.5, 1, .35); }
    else { h.strokeStyle = 'rgba(255,150,60,.5)'; h.lineWidth = 1; h.beginPath(); for (let j = 0; j < 22; j++) { const a = .1 + j * .034, r0 = RAD * 1.11, r1 = RAD * (j % 5 ? 1.14 : 1.18); h.moveTo(Math.cos(a) * r0, Math.sin(a) * r0); h.lineTo(Math.cos(a) * r1, Math.sin(a) * r1); } h.stroke(); }
  });
  const pd = RAD * 1.84; pulse.style.cssText = `width:${pd}px;height:${pd}px;margin:${-pd / 2}px`;
  typeof rdLayout === 'function' && rdLayout();                                                   // the radar follows the beacon (scene/radar.js)
  buildDigits(); lastT = 0;
  drawFrame(performance.now());
}
let lastT = 0, odd = false, oddT = 0, holds = false, fpsN = 0, fpsT = 0, slow = 0, energy = 0, clock = 0, glowE = -1;   // energy: 0 calm … 1 typing hard
// lightning for the storm scene: a strike every 7-20 seconds, two quick flickers and a fade; the code brightens with it
function boltFlash(t) {
  if (t > bolt.at + 1.2) { bolt.at = t + 7 + Math.random() * 13; bolt.seed = Math.random(); }
  const d = t - bolt.at; return d < 0 ? 0 : d < .09 ? 1 : d < .16 ? .25 : d < .26 ? .9 : Math.exp(-(d - .26) * 5.5) * .8;
}
function drawFrame(ms) {                                   // per frame: only the shader (every second frame, and at once after a lost one) and a few patched words
  if (SC().rest) return;                                   // also a frame asked for before the theme changed, and the calls past kick() under reduced motion
  const t = ms / 1000, dt = Math.min(.05, lastT ? t - lastT : 0); lastT = t; odd = !odd;
  // a frame was lost since the last draw (oddT): draw now and leave out the next one. It only adds a draw, parity stays the rule: 120 Hz keeps its 60 draws a second. Not where the
  // page does not hold its frame rate (holds, set by the governor below): there every frame would be late and the card would get twice the work
  if (!odd && holds && t - oddT >= .03) odd = true;
  const step = Math.min(.1, Math.max(0, t - oddT)); if (odd) oddT = t;                      // step: from draw to draw, for what moves only in the frames that draw
  energy = Math.max(0, energy - dt * .5); clock += dt * (1 + energy * 2.4);                 // the matter flows faster while you type and settles when you stop
  const zap = scene === 'storm' && !still ? boltFlash(t) : 0; if (zap !== boltF) { boltF = zap; document.getElementById('hl').style.filter = zap > .02 ? `brightness(${(1 + zap * .2).toFixed(2)})` : ''; }
  if (gl && prog && (odd || still || zap > 0)) { const S = SC(); if (S.own) { gl.uniform1f(uV, ownSv(t)); ownTick(t); } gl.uniform1f(uT, still ? 40 : S.realT ? t : clock); gl.uniform1f(uE, energy); gl.uniform1f(uF, zap); gl.uniform1f(uL, bolt.seed); if (!S.flat || glDirty) { glDirty = false; if (S.ground) glGround(S); if (S.pre) S.pre(); gl.drawArrays(gl.TRIANGLE_STRIP, 0, 4); } }
  if (Math.abs(energy - glowE) > .02) { glowE = energy; const g = ringEl.querySelector('.glow'); if (g) { g.style.transform = `scale(${1 + energy * .55})`; g.style.filter = energy > .02 ? `brightness(${1 + energy * .6})` : ''; } }
  // governor: if the page cannot hold its frame rate, render the matter a step smaller (it is stretched back, only a little softer)
  fpsN++; if (t - fpsT > 2.5) { const fps = fpsN / (t - fpsT); fpsN = 0; fpsT = t; holds = fps >= 44; if (!still && dt > 0 && fps < 44 && SC().gov !== false && glScale > .5 && ++slow >= 2) { slow = 0; glScale = Math.max(.5, glScale - .13); try { sessionStorage.setItem('beacon-q', glScale); } catch (e) {} sizeGL(); } else if (fps >= 44) slow = 0; }
  if (!still) runDigits(t, dt, hud);
  typeof fxTick === 'function' && fxTick(t, dt);                                         // sparks and the screensaver, only while alive (scene/fx.js)
  typeof ocTick === 'function' && ocTick(t, dt);                                         // the folder tree, nothing while closed (tools/octo.js)
  if (!still && strands.length && odd) {                                                  // light running along the bundle
    fl.clearRect(flBox[0], flBox[1], flBox[2], flBox[3]); fl.globalCompositeOperation = inkMix(); const fc = ink('220,232,255');
    flowT += step * (1 + energy * 3); while (flowT > .075) { flowT -= .075; flow.push({ c: strands[(Math.random() * strands.length) | 0], t: 0, v: (.36 + Math.random() * .42) * (1 + energy * .9) }); }
    for (let i = flow.length - 1; i >= 0; i--) {
      const p = flow[i]; p.t += p.v * step; if (p.t >= 1) { flow.splice(i, 1); continue; }
      for (let j = 0; j < 4; j++) { const q = strandPt(p.c, Math.max(0, p.t - j * .013)); fl.fillStyle = `rgba(${fc},${(.9 - j * .22) * Math.min(1, p.t * 6)})`; fl.beginPath(); fl.arc(q[0], q[1], 1.4 - j * .25, 0, 6.283); fl.fill(); }
    }
    fl.globalCompositeOperation = 'source-over';
  }
}
// one loop only, however many things ask for it: the scene sleeps off screen, in a theme at rest (SC().rest), under the git view, under the code area over the whole window, and with reduced motion
let running = false, edFull = false, slabOn = false, lhOn = false;                         // edFull: the code area covers the whole window (js/editor/height.js); slabOn: «плита» does (js/editor/slab.js), which has frames of its own; lhOn: the history of the lines does (js/tools/line-hist.js), opaque like the git screen
function kick() { if (slabOn) return slab.wake(); if (!running && !still && !SC().rest && vis && !gitOpen && !lhOn && !edFull) { running = true; requestAnimationFrame(frame); } }
// woke: the next frame is the first after a sleep. The time asleep is not a slow frame, so the governor (drawFrame) starts a new window at it, and its count of slow windows too
let woke = true; document.addEventListener('visibilitychange', () => { woke = true; });   // a hidden tab gets no frames, though the loop is `running`
function frame(ms) {
  running = false; if (woke) { woke = false; fpsN = -1; fpsT = ms / 1000; slow = 0; }     // -1: this frame opens the window and is not counted in it
  drawFrame(ms); kick(); if (running) return;
  if (SC().rest && typeof fxPump === 'function') fxPump();                                     // sparks alive at the change of the theme go on by frames of their own (fx.js)
  woke = true; if (boltF) { boltF = 0; document.getElementById('hl').style.filter = ''; }      // asleep in the middle of a strike: no frame would come to take its light off the code
}
