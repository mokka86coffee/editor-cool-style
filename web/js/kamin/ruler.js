'use strict';
// ---- the scale of the lines in «камин» (#kmRu, a still canvas in #ed under the code): a cut for every row of the screen along the inside of the edge of the big disc, every fifth longer and with its
// number; the cut of the current line stands open, those beside it open less and less, a changed line stands ajar and is teal, under the caret too, one with a message wide open in its colour. Painted in the draw() of the code itself
// (drawAfter); when the current line changes, the cuts flow to it by frames of their own (kmRuTick) and stop. At rest no frame, no timer, and nothing of the page is ever changed by a scroll.
// It goes round the disc of the butterfly (fly.js) and straightens, in the same frames, when that leaves for the corner.
// The numbers are those of the mock-up. Loaded after paper.js ----
const kmRu = $('kmRu'), kmRuG = kmRu.getContext('2d');
// slot: a shut cut, its light edge and how dense that is; rim: the edge of an open one; open: the colours of an open one, from its upper right end: fire, an error, a warning, a changed line; low, ink, e, w: the numbers
const KM_RU = {
  light: { slot: '#9aa0a8', lip: .95, rim: .9, open: [['#8a3400', '#ff5a00', '#ff8a10'], ['#760218', '#d60c2e', '#fa4252'], ['#9c6200', '#eea600', '#ffd02e'], ['#05616b', '#0a98a5', '#5adbe0']], ink: ['#888d91', '#b80f2e', '#8a6200'], cur: '#1d2022' },
  dark: { slot: '#000', lip: .16, rim: .25, open: [['#a84300', '#ff7a1a', '#ff9a3c'], ['#840620', '#ec1e42', '#ff5c6a'], ['#966200', '#f4b20c', '#ffda4e'], ['#05616b', '#1fbac4', '#5adbe0']], ink: ['#7b8186', '#ff7288', '#ffd24f'], cur: '#e4e6e8' },
};
const kmCut = (g, L, w) => { const a = L / 2; g.moveTo(-a, 0); g.quadraticCurveTo(0, -w, a, 0); g.quadraticCurveTo(0, w, -a, 0); g.closePath(); return g; };   // a cut L long, half of w to each side
const KM_SHUT = { 19: kmCut(new Path2D(), 19, 2.4), 30: kmCut(new Path2D(), 30, 2.4) }, KM_OPEN = kmCut(new Path2D(), 1, 1);
const kmCalm = matchMedia('(prefers-reduced-motion: reduce)');
// x0, w: the left edge and the width of the canvas; top, bot: the field of the code; big: the row the open cuts stand around, on its way to the current one; v: how far the cuts on the screen are open, by rows; seen: what the last picture was made of; bow: how far it is pushed aside at the middle of the small disc
const ru = { bow: -1, on: false, face: '', x0: 0, w: 0, top: 0, bot: 0, big: 0, v: new Map(), raf: 0, t: 0, seen: [], doc: null, paints: 0, grad: [] };

// a new size or theme (kmBuild), or the field stands elsewhere (kmRuBox)
function kmRuBuild() {
  ru.on = kmOn(); if (!ru.on) return kmRuDrop();
  const q = Math.min(2, devicePixelRatio || 1), [cx, cy, R] = kmRim(), T = KM_RU[SC().kamin];
  ru.x0 = Math.floor(cx - R - 20); ru.w = Math.ceil(cx - Math.sqrt(Math.max(0, R * R - cy * cy)) * (R - 69) / R + 6) - ru.x0;   // to the inner end of the longest cut at the top of the window
  kmRu.width = Math.round(ru.w * q); kmRu.height = Math.round(H * q); Object.assign(kmRu.style, { left: ru.x0 + 'px', width: ru.w + 'px', height: H + 'px' }); ru.q = q;
  ru.grad = T.open.map(c => { const g = kmRuG.createLinearGradient(.5, -.5, -.5, .5); [0, .42, 1].forEach((o, i) => g.addColorStop(o, c[i])); return g; });   // in the box of a cut, 1 × 1
  ru.seen = []; kmRuBox(); kmRuSync();
}
// how far it has to be: the edge of the disc of the butterfly and 32 more
const kmRuBend = () => { const [cx, , R] = kmRim(); return document.documentElement.classList.contains('km-cor') ? 0 : Math.max(0, W * .2 + 106 * Math.min(H / 900, W / 1300) + 32 - (cx - R + 28)); };
function kmRuDrop() { ru.on = false; ru.bow = -1; cancelAnimationFrame(ru.raf); ru.raf = 0; kmRu.width = kmRu.height = 0; ru.v.clear(); ru.doc = null; }
// where the field stands: kept, so that a scroll reads nothing of the layout
function kmRuBox() {
  if (!ru.on) return; const r = edBody.getBoundingClientRect(); if (r.top === ru.top && r.bottom === ru.bot) return;
  ru.top = r.top; ru.bot = r.bottom; kmRuSync();
}
// the numbers are in the font of the code. A canvas does not wait for its font: loaded once for each, then the scale is painted again
function kmRuFace(f) { ru.face = f; if (document.fonts) Promise.allSettled([300, 400].map(w => document.fonts.load(`${w} 15px ${f}`, '0'))).then(() => { if (ru.on && ru.face === f) { ru.seen = []; kmRuSync(); } }); }
// after every draw(): the same picture is not painted again
function kmRuSync() {
  if (!ru.on) return; if (kmOn() === false) return kmRuDrop();
  const f = fontList()[fontAt()][1]; if (f !== ru.face) { ru.seen = []; kmRuFace(f); }
  const dg = cur && cur.dg, N = nRows(), y0 = ru.top + edPad - drawRaw, fs = kmFs(), c = rowOf(kmLn()), yc = y0 + (c + .5) * LH;
  const at = Math.max(0, Math.min(N - 1, yc > ru.top + 20 && yc < ru.bot - 40 ? c : Math.floor((ru.top + (ru.bot - ru.top) * .34 - y0) / LH)));   // the line of the caret, or with that off the screen one at a third of the field
  const now = [cur, y0, at, LH, N, FOLD.ver, ru.top, ru.bot, cur && cur.marks, fs ? null : dg && dg.by, dg ? dg.edit : -1, cfLineSet(), stick.hidden || fs ? 0 : stick.children.length, kmRuBend(), fs ? pk.hits : null];
  if (now.every((x, i) => x === ru.seen[i])) return;
  const fresh = ru.doc !== cur; ru.seen = now; ru.doc = cur; if (fresh) { ru.v.clear(); ru.big = at; }   // another file: at once
  kmRuPaint();
}
// its own frames, only while the cuts move. A draw() in the same frame has painted it or will: then this one only goes on
function kmRuTick() { ru.raf = 0; if (!ru.on) return; if (drawQ || performance.now() - ru.t < 4) ru.raf = requestAnimationFrame(kmRuTick); else kmRuPaint(); }
function kmRuPaint() {
  const g = kmRuG, T = KM_RU[SC().kamin], [cx, cy, R] = kmRim(), [doc, y0, at, , N, , top, bot, mk, by, edit, cfl, pins, bend, hits] = ru.seen; if (!T) return; const has = hits ? kmFsLines(hits) : null;
  const t0 = performance.now(), dt = ru.raf || ru.live ? Math.min(50, t0 - ru.t) / 1000 : 1 / 60, ease = k => kmCalm.matches ? 1 : 1 - Math.exp(-dt * k); let live = false; ru.t = t0; ru.paints++;
  if (Math.abs(at - ru.big) > 60) ru.big = at - Math.sign(at - ru.big) * 60;               // from far away only the end of the way is seen
  if (ru.big !== at) { ru.big += (at - ru.big) * ease(13); if (Math.abs(at - ru.big) < .01) ru.big = at; live = true; }
  if (ru.bow < 0) ru.bow = bend; else if (ru.bow !== bend) { ru.bow += (bend - ru.bow) * ease(7); if (Math.abs(bend - ru.bow) < .1) ru.bow = bend; live = true; }
  const by0 = H * .59, bw = 106 * Math.min(H / 900, W / 1300) * .74;                        // a bell round the middle of the disc
  const q = ru.q, kv = ease(12), must = FOLD.list.length ? foldNums() : null, r0 = Math.ceil((8 - y0) / LH - .5), r1 = Math.floor((H + 10 - y0) / LH - .5), pin = top + pins * LH;
  g.setTransform(1, 0, 0, 1, 0, 0); g.clearRect(0, 0, kmRu.width, kmRu.height); g.textAlign = 'right'; g.strokeStyle = '#fff';
  const nums = [[], [], [], []];                                                            // plain, of an error, of a warning, of the current line: a font is set once for each kind
  for (let r = r0; r <= r1; r++) {
    const y = y0 + (r + .5) * LH, on = !!doc && r >= 0 && r < N, i = on ? lineOf(r) : -1, n = i + 1, here = on && r === at;
    const m = on && by && by.has(n) && !(edit >= 0 && i >= edit) ? by.get(n).find(m => !m.from) : null, er = on && cfl && cfl.has(i) ? 1 : m ? m.sev === 'error' ? 1 : 2 : 0;   // a long message marks its first line alone
    const fd = on && has && has.has(i), long = on && (here || er || fd || n % 5 === 0 || must && must.has(n)), d = (r - ru.big) / 2.7;
    let w = on ? .98 * Math.exp(-d * d) : 0; if (on && mk && mk[i] & 3) w = Math.max(w, .4); if (er || fd) w = Math.max(w, .74);
    const v0 = ru.v.has(r) ? ru.v.get(r) : w, v = Math.abs(w - v0) > .003 ? (live = true, v0 + (w - v0) * kv) : w; ru.v.set(r, v);
    const s = Math.max(-1, Math.min(1, (cy - y) / R)), c = Math.sqrt(1 - s * s), L = long ? 30 : 19, k = R - 34 - L / 2, B = ru.bow && Math.abs(y - by0) < 3 * bw ? ru.bow * Math.exp(-(((y - by0) / bw) ** 2)) : 0;
    const a = (on ? 1 : .34) * (.12 + .88 * (pins && y < pin ? 0 : Math.max(0, Math.min(1, (y - top - 4) / 34)) * Math.max(0, Math.min(1, (bot - 14 - y) / 44))));
    const X = cx - c * k - ru.x0 + B, Y = cy - s * k, sx = here ? 1.16 : 1; g.setTransform(q * c * sx, q * s * sx, -q * s, q * c, q * X, q * Y);   // along the radius
    g.fillStyle = T.slot; g.globalAlpha = a * .5; g.fill(KM_SHUT[L]); g.translate(-.7, 1.1); g.globalAlpha = a * T.lip; g.lineWidth = .8; g.stroke(KM_SHUT[L]);
    if (v >= .02) { g.translate(.7, -1.1); g.lineWidth = .9; g.beginPath(); kmCut(g, L, 12 * v); g.scale(L, 12 * v); g.globalAlpha = a; g.fillStyle = ru.grad[er || (on && mk && mk[i] & 3 ? 3 : 0)]; g.fill(KM_OPEN); g.scale(1 / L, 1 / (12 * v)); g.globalAlpha = a * T.rim; g.stroke(); }
    if (long) nums[here ? 3 : er].push([n, cx - c * (R - 28) - ru.x0 + B, cy - s * (R - 28) + (here ? 5.4 : 3.8), a, er]);
  }
  g.setTransform(q, 0, 0, q, 0, 0);
  nums.forEach((list, k) => { if (list.length) g.font = (k === 3 ? '400 15' : k ? '300 12' : '300 10.5') + 'px ' + ru.face; for (const [n, x, y, a, er] of list) { g.globalAlpha = a; g.fillStyle = k === 3 && !er ? T.cur : T.ink[er]; g.fillText(n, x, y); } });
  for (const r of ru.v.keys()) if (r < r0 || r > r1) ru.v.delete(r);                        // only the rows on the screen
  ru.live = live; if (live && !ru.raf) ru.raf = requestAnimationFrame(kmRuTick);
}
drawAfter.push(kmRuSync);
if (window.ResizeObserver) new ResizeObserver(kmRuBox).observe(edBody);
