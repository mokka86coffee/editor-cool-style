'use strict';
// ---- «листы», a view of the tree of folders (Cmd/Ctrl+G): one sheet of dark paper for every folder of the way down, the open folder on top. The frame (octo.js) owns the keys, the names in the
// DOM and the frames of the movement; here are the places (lay), the paper (plates, slide, free), the thread and the dots (draw), and what the keys do (step, enter, back). oc.dir and oc.sel are
// nodes, places are pixels of #oc. The noise, the hash and the tapering stroke come from octo-paper.js: ocNoise, ocHash, ocVein ----
const OC_SH = { row: 28, head: 82, extra: 120, dx: 58, dy: 50, px: 1.5 };                  // the step of the rows, where they start, the sheet without them, the step of the levels, pixels of the paper's canvas per css pixel

// the colours of the paper: the owner's mockup, or a light scene's own (LIGHTS of light.js); the gold and the dots are oc.cols of the frame
function ocShCols() {
  const L = SC().light;
  if (!L) return { id: '', hole: '#0b0f10', paper: ['#2b3336', '#20272a', '#171d1f'], edge: 'rgba(236,238,228,.17)', shade: 'rgba(0,0,0,.75)', grain: 1, dark: .13 };
  const c = L.css, card = `rgb(${c.card})`;
  return { id: c.paper, hole: c.paper, paper: [card, card, c.paper], edge: `rgba(${c.line},.25)`, shade: `rgba(${L.shade.join()},.28)`, grain: .5, dark: .06 };
}

// the grain of the paper: one tile for the whole page, made at the first sheet
let ocGrainC = null;
function ocGrain() {
  if (ocGrainC) return ocGrainC;
  const c = document.createElement('canvas'); c.width = c.height = 256; const g = c.getContext('2d'), im = g.createImageData(256, 256), D = im.data;
  for (let i = 0; i < 65536; i++) {
    const x = i % 256, y = i >> 8, a = ocHash(x, y) * .6 + ocNoise(x / 3, y / 1.6) * .4, hi = a > .5, j = i * 4;
    if (hi) { D[j] = 235; D[j + 1] = D[j + 2] = 240; } D[j + 3] = hi ? (a - .5) * 34 : (.5 - a) * 90;
  }
  g.putImageData(im, 0, 0); return ocGrainC = c;
}

// the shadow of a sheet: blurred once for a colour, a small square; under a sheet its corners are put as they are and its sides are stretched. The blur of a whole sheet cost half of its drawing
let ocShadeC = null;
const OC_SHD = 48;                                                                         // pixels of the canvas from the edge to where the blur (30) is over, on both sides of it
function ocShade(col) {
  if (ocShadeC && ocShadeC.col === col) return ocShadeC.c;
  const n = OC_SHD * 4 + 1, c = document.createElement('canvas'); c.width = c.height = n; const g = c.getContext('2d');
  g.shadowColor = col; g.shadowBlur = 30; g.shadowOffsetX = n * 2; g.fillRect(OC_SHD - n * 2, OC_SHD, OC_SHD * 2 + 1, OC_SHD * 2 + 1);
  ocShadeC = { col, c }; return c;
}
function ocShadeUnder(g, x, y, w, h, col) {                                                // all in pixels of the canvas
  const c = ocShade(col), S = OC_SHD * 2, l = x - OC_SHD, t = y - OC_SHD, r = x + w - OC_SHD, b = y + h - OC_SHD, W = r - l - S, H = b - t - S;
  for (const [sx, dx, sw, dw] of [[0, l, S, S], [S, l + S, 1, W], [S + 1, r, S, S]]) for (const [sy, dy, sh, dh] of [[0, t, S, S], [S, t + S, 1, H], [S + 1, b, S, S]])
    if ((sw > 1 || sh > 1) && dw > 0 && dh > 0) g.drawImage(c, sx, sy, sw, sh, dx, dy, dw, dh);   // the middle is under the paper
}

// one sheet, w×h, in a canvas with room for the shadow (40 on the left, 30 above; w+80 × h+90 in all): a torn edge, the grain, 160 hairs. dark: how much of the light is taken away, 0…1
function ocSheet(g, w, h, seed, C, dark) {
  const x0 = 40, y0 = 30, p = new Path2D(); let first = true;
  const J = (t, k) => (ocNoise(t / 60, seed + k) - .5) * 9 + (ocNoise(t / 9, seed + k + 3) - .5) * 3 + (ocHash(t | 0, seed + k) - .5) * 1.2;
  const to = (x, y) => { if (first) p.moveTo(x, y); else p.lineTo(x, y); first = false; };
  for (let x = 0; x < w; x += 3) to(x0 + x, y0 + J(x, 1));
  for (let y = 0; y < h; y += 3) to(x0 + w + J(y, 2), y0 + y);
  for (let x = w; x > 0; x -= 3) to(x0 + x, y0 + h + J(x, 3));
  for (let y = h; y > 0; y -= 3) to(x0 + J(y, 4), y0 + y);
  p.closePath();
  const q = g.createLinearGradient(x0, y0, x0 + w * .7, y0 + h), k = OC_SH.px;
  g.save(); g.setTransform(1, 0, 0, 1, 0, 0); ocShadeUnder(g, Math.round(x0 * k) + 3, Math.round(y0 * k) + 9, Math.round(w * k), Math.round(h * k), C.shade); g.restore();
  C.paper.forEach((c, i) => q.addColorStop(i / 2, c)); g.fillStyle = q; g.fill(p);
  g.save(); g.globalAlpha = C.grain; g.fillStyle = g.createPattern(ocGrain(), 'repeat'); g.fill(p); g.clip(p); g.lineWidth = .7;
  const hair = [new Path2D(), new Path2D()];                                              // the light ones and the dark ones, each in one stroke: a stroke under a torn clip is dear
  for (let f = 0; f < 160; f++) {
    const x = x0 + ocHash(f, seed) * w, y = y0 + ocHash(f, seed + 1) * h, a = ocHash(f, seed + 2) * 6, l = 4 + ocHash(f, seed + 3) * 13, H = hair[ocHash(f, seed + 4) > .5 ? 0 : 1];
    H.moveTo(x, y); H.quadraticCurveTo(x + Math.cos(a) * l, y + Math.sin(a) * l, x + Math.cos(a + .6) * l * 1.7, y + Math.sin(a + .6) * l * 1.7);
  }
  g.strokeStyle = 'rgba(230,235,230,.06)'; g.stroke(hair[0]); g.strokeStyle = 'rgba(0,0,0,.16)'; g.stroke(hair[1]); g.restore();
  g.strokeStyle = C.edge; g.lineWidth = 1.1; g.stroke(p);
  ocShDim(g, w, h, dark);
}
// what is drawn gets darker, the transparent stays so: the same as filter: brightness(1 - a), but once
function ocShDim(g, w, h, a) { if (a > 0) { g.save(); g.globalCompositeOperation = 'source-atop'; g.fillStyle = `rgba(0,0,0,${a})`; g.fillRect(0, 0, w + 80, h + 90); g.restore(); } }

// a name no wider than its room, the extension stays whole; t: 'file', 'dir' or 'ttl' (the open folder)
let ocShG = null, ocShF = null;                                                             // ocShF: the faces of octo.css, read again when the size is counted
function ocShFit(s, t, room) {
  const g = ocShG || (ocShG = document.createElement('canvas').getContext('2d'));
  if (!ocShF) { const st = getComputedStyle($('oc')); ocShF = { file: '12.5px ' + st.getPropertyValue('--ocF'), dir: '500 11px ' + st.getPropertyValue('--caps'), ttl: '500 15px ' + st.getPropertyValue('--caps') }; }
  g.font = ocShF[t];
  const sp = t === 'file' ? 0 : t === 'ttl' ? 3.6 : 1.87, W = x => g.measureText(t === 'file' ? x : x.toUpperCase()).width + x.length * sp;
  if (W(s) <= room) return s;
  const d = t === 'file' ? s.lastIndexOf('.') : -1, ex = d > 0 && s.length - d <= 6 ? s.slice(d) : '', b = ex ? s.slice(0, d) : s;
  let lo = 1, hi = b.length - 1;
  while (lo < hi) { const m = (lo + hi + 1) >> 1; if (W(b.slice(0, m) + '…' + ex) <= room) lo = m; else hi = m - 1; }
  return b.slice(0, lo) + '…' + ex;
}

const OC_SHEETS = {
  id: 'sheets', max: 0, box: null, pl: new Map(), last: null, scr0: 0, grow: false,
  dim: () => `radial-gradient(66% 74% at 50% 46%, ${ocVeil(.9)} 40%, ${ocVeil(.35)})`,
  way() { const r = []; for (let n = oc.dir; n; n = n.up) r.unshift(n); return r; },
  // the size of everything for this window and this way: the step of the levels gets smaller when the way is too long for the window
  size() {
    const W = oc.w, H = oc.h, w = Math.min(800, W - 160), X = Math.round(W / 2 - w / 2 - 40), Y = Math.round(ocCl(190, 300, H * .31)), n = Math.max(1, this.way().length - 1);
    return Object.assign(this, { w, X, Y, col: (w - 60) / 3, dx: Math.min(OC_SH.dx, (W - 20 - X - w) / n), dy: Math.min(OC_SH.dy, (Y + 6) / n), Rmax: Math.max(3, Math.floor((H - 60 - Y - OC_SH.extra) / OC_SH.row)) });
  },
  // folders in the first column, files in the others; F: how many folders, R: rows, all of them; on the sheet there are not more than Rmax
  grid(d) { const F = d.kids.filter(n => n.dir).length, f = d.kids.length - F; return { F, R: Math.max(5, F, Math.ceil(f / (F ? 2 : 3))) }; },
  cell(n, i, G) { const j = n.dir ? i : i - G.F; return { c: n.dir ? 0 : (j / G.R | 0) + (G.F ? 1 : 0), r: n.dir ? j : j % G.R }; },
  // where every name goes: [{ n, x, y, o, ttl, lab }], x and y the left top corner, lab the name cut to its room. Only the rows on the sheet now or a moment ago (o = 0: on its way out)
  lay() {
    ocShF = null; this.size(); const P = this.way(), D = oc.dir, G = this.grid(D), S = OC_SH.row, rows = Math.min(G.R, this.Rmax), room = rows * S, L = [], same = this.last === D.path;   // the path: a new list makes new nodes
    if (!same) { this.grow = true; this.last = D.path; if (!oc.keep) oc.scr = 0; } else this.grow = false;
    this.max = (G.R - rows) * S; const i = D.kids.indexOf(oc.sel);
    if (oc.keep && i >= 0) { const y = this.cell(oc.sel, i, G).r * S; oc.scr = ocCl(y - room + 2 * S, y - S, oc.scr); }
    oc.keep = false; oc.scr = ocCl(0, this.max, oc.scr); const was = same ? this.scr0 : oc.scr; this.scr0 = oc.scr;
    const n = P.length - 1, x0 = Math.max(0, this.X - 20), y1 = Math.min(oc.h, Math.ceil(this.Y + OC_SH.head + room + 30));   // the canvas of the thread and the dots: no more of the window than they need
    this.box = [x0, 0, Math.min(oc.w, Math.ceil(this.X + Math.max(this.w, 66 + n * this.dx) + 20)) - x0, y1];
    const extra = n => 14 + 7 * String(n.kids.length).length + 14;                         // the number of the names inside, the dot of a change
    P.forEach((n, l) => {
      const b = P.length - 1 - l, t = b ? 'dir' : 'ttl';
      L.push({ n, x: this.X + 46 + b * this.dx, y: this.Y + 26 - b * this.dy, o: b ? .75 : 1, ttl: !b, lab: ocShFit(n.name, t, this.w - 76 - extra(n) - (b ? 0 : 30)) });   // 30: the plus of the open folder
    });
    const seen = y => ocCl(0, 1, (y + 26) / 26) * ocCl(0, 1, (room - y) / S);
    D.kids.forEach((n, j) => {
      const c = this.cell(n, j, G), y = c.r * S - oc.scr, o = seen(y); if (!o && !seen(c.r * S - was)) return;
      L.push({ n, x: this.X + 62 + c.c * this.col, y: this.Y + OC_SH.head + y, o, ttl: false, lab: ocShFit(n.name, n.dir ? 'dir' : 'file', this.col - 28 - (n.dir ? extra(n) : 14)) });
    });
    return L;
  },
  // the sheets of this way, after lay(): the ones that stay move to their new places, the top one is drawn at once, the others wait for slide()
  plates() {
    const P = this.way(), C = this.C = ocShCols(), live = new Set();
    P.forEach((d, l) => {
      const b = P.length - 1 - l, h = Math.min(this.grid(d).R, this.Rmax) * OC_SH.row + OC_SH.extra, key = [d.path, this.w, h, C.id].join('\n'), dark = Math.min(.8, b * C.dark);
      const to = [this.X - 40 + b * this.dx, this.Y - 30 - b * this.dy]; let s = this.pl.get(key); live.add(key);
      if (!s) this.pl.set(key, s = { c: null, h, at: to, has: -1 });
      Object.assign(s, { from: s.at, to, z: l, b, dark, seed: l * 17 + 5 });
      if (s.c) s.c.style.zIndex = l;
      if (s.c && dark > s.has) { ocShDim(s.c.getContext('2d'), this.w, h, 1 - (1 - dark) / (1 - s.has)); s.has = dark; }   // under a new sheet: darker over what is there, no second drawing
      if (!b && s.has !== dark) this.paint(s);
    });
    for (const [k, s] of this.pl) if (!live.has(k)) { this.drop(s); this.pl.delete(k); }
  },
  paint(s) {
    const k = OC_SH.px, isNew = !s.c, c = s.c || (s.c = document.createElement('canvas')); c.className = 'oc-plate'; if (ocCalm()) c.style.animation = 'none'; c.style.zIndex = s.z;
    c.width = Math.round((this.w + 80) * k); c.height = Math.round((s.h + 90) * k); c.style.width = this.w + 80 + 'px'; c.style.height = s.h + 90 + 'px';
    const g = c.getContext('2d'); g.scale(k, k); ocSheet(g, this.w, s.h, s.seed, this.C, s.dark); s.has = s.dark;
    if (isNew) { this.put(s); $('ocPl').append(c); }
  },
  put(s) { s.c.style.transform = `translate(${s.at[0]}px,${s.at[1]}px)`; },
  drop(s) { if (s.c) { s.c.remove(); s.c.width = s.c.height = 0; s.c = null; } },
  // a frame of the movement, k = 0…1: the sheets go to their places, one of those behind is drawn, the nearest first. true: there are more to draw, another frame is needed
  slide(k) {
    let next = null, left = 0;
    for (const s of this.pl.values()) {
      s.at = [s.from[0] + (s.to[0] - s.from[0]) * k, s.from[1] + (s.to[1] - s.from[1]) * k]; if (s.c) this.put(s);
      if (s.has !== s.dark) { left++; if (!next || s.b < next.b) next = s; }
    }
    if (next) this.paint(next); return left > 1;
  },
  // the tree is closed or shown the other way: no canvas is kept
  free() { this.box = null; for (const s of this.pl.values()) this.drop(s); this.pl.clear(); this.last = null; this.scr0 = 0; },
  // the thread that sews the sheets together, the ring at every level, the dots of the names; g in pixels of #oc
  draw(g, k) {
    const C = this.C || (this.C = ocShCols()), gold = oc.cols.gold, P = this.way(), at = n => oc.pos.get(n), kx = this.dx / OC_SH.dx, ky = this.dy / OC_SH.dy;   // a long way: the bends are as small as the steps
    for (let i = 0; i < P.length - 1; i++) {
      const a = at(P[i]), b = at(P[i + 1]); if (!a || !b) continue; const ax = a.x - 16, ay = a.y + 11, bx = b.x - 16, by = b.y + 11;
      ocVein(g, [ax, ay, ax - 34 * kx, ay + 6 * ky, bx - 14 * kx, by - 34 * ky, bx, by], 1.5, 1.5, `rgba(${gold},.85)`, this.grow && i === P.length - 2 ? k : 1);
    }
    g.lineWidth = 1;
    for (const n of P) { const p = at(n); if (!p) continue; g.fillStyle = C.hole; g.strokeStyle = `rgba(${gold},.7)`; g.beginPath(); g.arc(p.x - 16, p.y + 11.5, 3.4, 0, 7); g.fill(); g.stroke(); }
    for (const [n, p] of oc.pos) if (n.up === oc.dir && p.o > 0) ocDot(g, n, p.x - 13, p.y + 11, p.o);
  },
  // where the light of the chosen name goes; nothing for a name that is scrolled away
  at(n) { const p = oc.pos.get(n); return p && n.up === oc.dir && p.o > .5 ? [p.x - 13, p.y + 11] : null; },
  // is the point on a sheet: a click between the names does nothing
  paper(x, y) { for (const s of this.pl.values()) { const l = s.to[0] + 40, t = s.to[1] + 30; if (x >= l && x <= l + this.w && y >= t && y <= t + s.h) return true; } return false; },
  // the nearest name of the sheet that way, by the places of the whole list; nothing there: the choice stays
  step(dx, dy) {
    const K = oc.dir.kids, i = K.indexOf(oc.sel); oc.keep = true; if (i < 0) { oc.sel = K[0] || oc.sel; return; }
    const G = this.grid(oc.dir), p = this.cell(oc.sel, i, G), col = this.col || this.size().col; let to = null, m = 1e9;
    K.forEach((n, j) => {
      const q = this.cell(n, j, G), x = (q.c - p.c) * col, y = (q.r - p.r) * OC_SH.row, a = x * dx + y * dy, w = a + 4 * Math.abs(dx ? y : x);
      if (a >= 4 && w < m) { m = w; to = n; }
    });
    if (to) oc.sel = to;
  },
  // a folder, also one of those behind: its sheet is the top one, the first name is chosen; files are opened by the frame
  enter(n) { if (!n.dir) return; oc.dir = n; oc.sel = n.kids[0] || n; oc.scr = 0; oc.keep = true; },
  // the top sheet goes away, the folder it was is chosen
  back() { const d = oc.dir; if (!d.up) return; oc.sel = d; oc.dir = d.up; oc.keep = true; },
};
