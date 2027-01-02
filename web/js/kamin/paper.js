'use strict';
// ---- the paper of «камин» (#km): a small disc and a big one, the rib of the sheet, the strand over the top. Drawn once by kmBuild (from buildRest, stage.js: a theme, a size of the window); a scroll
// moves only the two transforms of the fire (kmScroll); at rest and in the other themes nothing. The ground is two gradients of kamin.css. The numbers are those of the mock-up ----
const kmC = $('kmDisc'), kmDotC = $('kmDot'), kmPen = $('kmPen'), kmFire = $('kmFire'), kmFireC = kmFire.firstElementChild, kmRib = $('kmRib');
// a disc: [the shadow, the glint, the light inside the edge, the dark inside the edge, the rim], their opacities, for the big one, the small one, the plate of the map (map.js) and the bowl in it; petal: the rim of its petal; the rib: its colour, its shadow, how dense that is
// ink: the threads in pencil; fire: the threads in colour, by the number of the thread; glow: of every third
const KM_TONE = {
  light: { fill: ['#fdfdfe', '#e3e4e8'], sh: '58,64,72', big: [.34, .72, .90, .19, .81], small: [.30, .64, .80, .17, .72], plate: [.38, .80, 1, .21, .90], bowl: [0, 0, .80, .252, .72], petal: .95, rib: ['#fff', '#30363d', .3],
    ink: '#4c545b', fire: ['#ff5a00', '#ff8a10', '#ffa63d', '#8a3400'], glow: 'rgba(255,130,20,.30)' },
  dark: { fill: ['#33373b', '#1b1d20'], sh: '0,0,0', big: [.56, .07, .09, .45, .12], small: [.50, .06, .08, .40, .10], plate: [.62, .08, .10, .50, .13], bowl: [0, 0, .08, .60, .104], petal: .2, rib: ['#4a4f54', '#000', .6],
    ink: '#9aa3aa', fire: ['#ff7a1a', '#ff9a3c', '#ffd0a0', '#a84300'], glow: 'rgba(255,120,20,.55)' },
};
const KM_TOP = 150;                                                                         // the height of the strand's canvases
const KM_DOT = [290, 235];                                                                  // the box of the small disc with its shadow, in the lower left corner. A canvas of its own: the big one goes aside under the tree of the files (tree.css), this one stands
const km = { on: false, at: -1, from: 0, way: 0, half: 0 };                                  // the fire: its middle at the top of the file, the way of it to the end, half of its width
const kmMix = (a, b, t) => a + (b - a) * t;
function kmErf(x) { const s = Math.sign(x), t = 1 / (1 + .3275911 * Math.abs(x)); return s * (1 - (((((1.061405429 * t - 1.453152027) * t) + 1.421413741) * t - .284496736) * t + .254829592) * t * Math.exp(-x * x)); }
// A disc of the mock-up, h its height: the blurred shapes there are SVG filters, here radial gradients. The blurred edge of a circle this big depends on the distance from it alone: a filled one
// is ½(1 − erf(d / σ√2)), a line of the width w ½(erf((d + w/2) / σ√2) − erf((d − w/2) / σ√2))
// dn: pressed into the paper, not raised: no shadow outside, the light comes from the other side
function kmDisc(g, x, y, r, h, T, op, dn) {
  const ring = (dx, dy, span, rgb, f) => {
    const G = g.createRadialGradient(x + dx, y + dy, r - span, x + dx, y + dy, r + span);
    for (let i = 0; i <= 32; i++) G.addColorStop(i / 32, `rgba(${rgb},${Math.max(0, f(span * (i / 16 - 1))).toFixed(4)})`);
    g.fillStyle = G; g.fillRect(0, 0, W, H);
  };
  const S = h * .95 * Math.SQRT2, s = h * .3 * Math.SQRT2, w = h * .45, body = a => d => a * (1 - kmErf(d / S)) / 2, line = a => d => a * (kmErf((d + w) / s) - kmErf((d - w) / s)) / 2;
  const k = dn ? -1 : 1; if (!dn) { ring(-h * .8, h, h * 3, T.sh, body(op[0])); ring(h * .55, -h * .6, h * 3, '255,255,255', body(op[1])); }
  const p = new Path2D(); p.arc(x, y, r, 0, Math.PI * 2);
  const G = g.createLinearGradient(x + r * .62, y - r * .78, x - r * .62, y + r * .78); T.fill.forEach((c, i) => G.addColorStop(dn ? 1 - i : i, c)); g.fillStyle = G; g.fill(p);
  g.save(); g.clip(p); ring(-h * .3 * k, h * .34 * k, h * 1.5, '255,255,255', line(op[2])); ring(h * .42 * k, -h * .46 * k, h * 1.5, T.sh, line(op[3])); g.restore();
  g.strokeStyle = `rgba(255,255,255,${op[4]})`; g.lineWidth = 1; g.stroke(p);
}
// a raised line of 5 px along d, as an svg of the box [left, top, width, height]; it fades at both ends, [x0, y0, x1, y1]; id: of its gradients. Made anew each time, so it is drawn along again (kamin.css)
function kmLine(svg, id, d, [x0, y0, x1, y1], box, T) {
  const n = v => v.toFixed(2), [l, t, w, h] = box.map(n), [c, sh, op] = T.rib;
  const gr = (k, st) => `<linearGradient id="${id + k}" gradientUnits="userSpaceOnUse" x1="${n(x0)}" y1="${n(y0)}" x2="${n(x1)}" y2="${n(y1)}">${st.map(([o, k, a]) => `<stop offset="${o}" stop-color="${k}" stop-opacity="${a}"/>`).join('')}</linearGradient>`;
  Object.assign(svg.style, { left: box[0] + 'px', top: box[1] + 'px', width: box[2] + 'px', height: box[3] + 'px' }); svg.setAttribute('viewBox', [l, t, w, h].join(' '));
  svg.innerHTML = `<defs>${gr('A', [[0, c, 0], [.22, c, 1], [.75, c, .9], [1, c, 0]])}${gr('B', [[0, sh, 0], [.4, sh, op], [1, sh, 0]])}<filter id="${id}F" filterUnits="userSpaceOnUse" x="${l}" y="${t}" width="${w}" height="${h}"><feGaussianBlur stdDeviation="4"/></filter></defs>`
    + `<path pathLength="1" d="${d}" stroke="url(#${id}B)" filter="url(#${id}F)" transform="translate(-3 4.5)"/><path pathLength="1" d="${d}" stroke="url(#${id}A)" stroke-linecap="round"/>`;
}
// the rib: an arc 34 px outside the big disc
function kmRibDraw(cx, cy, R, T) {
  const at = a => [cx - Math.cos(a) * R, cy - Math.sin(a) * R], [x0, y0] = at(-.17), [x1, y1] = at(-.33), p = 24, n = v => v.toFixed(2);
  kmLine(kmRib, 'kmRib', `M${n(x0)} ${n(y0)}A${n(R)} ${n(R)} 0 0 0 ${n(x1)} ${n(y1)}`, [x0, y0, x1, y1], [Math.min(x0, x1) - p, Math.min(y0, y1) - p, Math.abs(x1 - x0) + 2 * p, Math.abs(y1 - y0) + 2 * p], T);
}
// the strand: 96 threads along one curve, gathered in a knot at .47 of it. The same every time: the spread comes from the number of the thread
function kmStrand(x0, q, T) {
  const P = [[x0 - 62, 62], [kmMix(x0, W, .30), -26], [kmMix(x0, W, .62), 78], [W + 60, 6]], rnd = (a, b) => { const v = Math.sin(a * 127.1 + b * 311.7 + 7.3) * 43758.5453; return v - Math.floor(v); };
  const bz = t => { const u = 1 - t; return [0, 1].map(k => u * u * u * P[0][k] + 3 * u * u * t * P[1][k] + 3 * u * t * t * P[2][k] + t * t * t * P[3][k]); };
  const [ink, fire] = [kmPen, kmFireC].map(c => { c.width = Math.round(W * q); c.height = KM_TOP * q; const g = c.getContext('2d'); g.scale(q, q); g.lineCap = 'round'; return g; });
  for (let n = 0; n < 96; n++) {
    const u = (rnd(n, 3) + rnd(n, 4) + rnd(n, 5)) / 1.5 - 1, wild = n % 11 === 0 ? 2.1 : 1, t0 = rnd(n, 6) * .30, t1 = 1 - rnd(n, 7) * .34, ph = rnd(n, 8) * 6.28, am = (1.5 + rnd(n, 9) * 5 * wild) * .6, L = [];
    for (let k = 0; k <= 70; k++) {
      const t = kmMix(t0, t1, k / 70), p = bz(t), p2 = bz(t + .004), dx = p2[0] - p[0], dy = p2[1] - p[1], l = Math.hypot(dx, dy) || 1, off = Math.abs(t - .47);
      const o = u * (2 + 44 * Math.pow(off, 1.55)) * wild + Math.sin(t * 7 + ph) * am * off * 2.2; L.push([p[0] - dy / l * o, p[1] + dx / l * o]);
    }
    const draw = (g, col, lw, a) => { for (let k = 0; k < 70; k += 5) { const e = Math.pow(Math.sin(Math.PI * (k + 2.5) / 70), .7); g.strokeStyle = col; g.globalAlpha = a * e; g.lineWidth = lw * (.45 + e * .75); g.beginPath(); g.moveTo(...L[k]); for (let j = k + 1; j <= k + 5; j++) g.lineTo(...L[j]); g.stroke(); } };
    draw(ink, T.ink, .6, .34); if (n % 5 === 0) continue;
    draw(fire, T.fire[n % 4], 1.15, .82); if (n % 3 === 0) { fire.shadowColor = T.glow; fire.shadowBlur = 16 * q; draw(fire, T.fire[n % 4], .8, .5); fire.shadowBlur = 0; }
  }
}
const kmRim = () => [W * 1.114, H / 2, W * .86];                                              // the big disc: its centre and radius. Also the scale of the lines goes along it (ruler.js)
function kmBuild() {
  const T = KM_TONE[SC().kamin]; if (!T) return; kmRow(); kmPad();
  const q = Math.min(2, devicePixelRatio || 1), [cx, cy, R] = kmRim(), x0 = Math.max(440, W * .356);
  kmC.width = Math.round(W * q); kmC.height = Math.round(H * q); const g = kmC.getContext('2d'); g.scale(q, q);
  const [dw, dh] = KM_DOT, d = kmDotC.getContext('2d'); kmDotC.width = dw * q; kmDotC.height = dh * q; Object.assign(kmDotC.style, { left: 0, top: H - dh + 'px', width: dw + 'px', height: dh + 'px' }); d.setTransform(q, 0, 0, q, 0, -q * (H - dh));
  kmDisc(d, 34, H + 21, 180, 21, T, T.small); kmDisc(g, cx, cy, R, 24, T, T.big); kmRibDraw(cx, cy, R + 34, T); kmRuBuild(); kmMapBuild();
  km.on = !narrow; if (narrow) return;                                                      // a narrow window: the code lies over the whole width, no strand
  kmStrand(x0, q, T);
  km.from = kmMix(x0, W - 40, .06); km.way = (W - 40 - x0) * .88; km.half = (W - x0) * .46; km.at = -1;
  kmFire.style.width = km.half * 2 + 'px'; kmFireC.style.width = W + 'px';
  kmFire.style.transition = kmFireC.style.transition = 'none'; kmScroll(); kmFire.getBoundingClientRect(); kmFire.style.transition = kmFireC.style.transition = '';   // at its place at once: it glides only after a scroll
}
// the other theme, or a new drawing (ownFit, own.js, calls drop): the canvases are let go
function kmDrop() { km.on = false; for (const c of [kmC, kmDotC, kmPen, kmFireC]) c.width = c.height = 0; kmRib.innerHTML = ''; kmRuDrop(); kmRow(); kmPad(); }
// the place in the file, 0…1, of the last draw(): by what draw() and edHeight() have kept (view.js), nothing is measured after the lines are painted
function kmAt() { const way = (parseFloat(edIn.style.height) || 0) + edPad + pkPad - drawView; return way > 4 ? Math.min(1, Math.max(0, drawRaw / way)) : 0; }
// the window with its soft edges goes along, the threads in it go back by as much, so they stand
function kmScroll() {
  if (!km.on) return; const at = kmAt(); if (at === km.at) return; km.at = at;
  const x = km.from + km.way * at - km.half; kmFire.style.transform = `translateX(${x}px)`; kmFireC.style.transform = `translateX(${-x}px)`;
  if (typeof se === 'object') kmSeTurn(at);                                                  // the sickles (sickle.js)
}
drawAfter.push(kmScroll);
