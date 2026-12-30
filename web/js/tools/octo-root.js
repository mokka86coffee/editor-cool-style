'use strict';
// ---- the view «корень» of the file tree (octo.js): the whole list in one column, a living root goes down through it, every open folder is a branch ----
// A view: dim() the ground under it; lay() the names to show, [{ n, x, y, o, ttl }] with the place and the opacity (x0, y0, o0: where one that was off the screen
// comes from); draw(g, k) the picture, k: the part of the motion done; at(n) the point of a name's light; step, enter, back: a key moves oc.sel, oc.dir, oc.open;
// max: how far it scrolls; box: what of the window the canvas has to cover. Numbers are the mockup's. The place of a row is arithmetic from its number:
// rows is built again only when another set of folders is open, lay() gives the visible rows only.
const OC_ROOT = {
  ST: 22, TOP: 96, IN: 62, max: 0, x: 0, scr: 0, key: null, tree: null, rows: [], ix: new Map(), opens: [], base: new Map(), deep: 0, was: null, box: null,
  dim: () => `radial-gradient(56% 78% at 47% 48%, ${ocVeil(.93)} 45%, ${ocVeil(0)})`,
  fold() {                                                                                  // the open part of the tree as a flat list
    const key = [...oc.open].join('\n'); if (key === this.key && oc.root === this.tree) return;
    this.key = key; this.tree = oc.root; this.rows = []; this.ix = new Map(); this.opens = []; this.base = new Map(); this.deep = 0;
    // base: where the folder's row would stand were only its parents open. The noise of its trunk counts from it: nothing flickers while rows move and scroll
    const go = (d, y) => {
      this.opens.push(d); this.base.set(d, d.up ? y + 13 : 80);
      d.kids.forEach((n, i) => { this.ix.set(n, this.rows.length); this.rows.push(n); this.deep = Math.max(this.deep, n.lv); if (n.dir && oc.open.has(n.path)) go(n, y + this.ST * (i + 1)); });
    };
    go(oc.root, this.TOP - this.ST);
  },
  spot(n, i, x, scr) { const y = this.TOP + i * this.ST - scr; return { n, x: x + 40 + n.lv * this.IN, y, o: ocCl(0, 1, (y - this.TOP + 26) / 26) * ocCl(0, 1, (oc.h - 56 - y) / 34) }; },
  lay() {
    const was = oc.pos.size ? { ix: this.ix, x: this.x, scr: this.scr } : null; this.was = was; this.fold();
    const i = this.ix.get(oc.sel), S = this.ST, room = oc.h - 70 - this.TOP; this.max = Math.max(0, this.rows.length * S - room);
    this.x = Math.round(Math.max(40, Math.min(oc.w / 2 - 250, oc.w - 240 - 40 - this.IN * this.deep)));   // the deepest name keeps 240 px
    if (oc.keep && i !== undefined) oc.scr = ocCl(i * S - room + 60, i * S - 60, oc.scr);
    oc.keep = false; this.scr = oc.scr = ocCl(0, this.max, oc.scr);
    const L = [{ n: oc.root, x: this.x - 14, y: 52, o: 1, ttl: true }], to = Math.min(this.rows.length - 1, Math.floor((oc.h - 57 - this.TOP + this.scr) / S));
    for (let j = Math.max(0, Math.ceil((this.scr - 25) / S)); j <= to; j++) {
      const n = this.rows[j], o = this.spot(n, j, this.x, this.scr), k = was && !oc.pos.has(n) ? was.ix.get(n) : undefined;
      if (k !== undefined) { const a = this.spot(n, k, was.x, was.scr); o.x0 = a.x; o.y0 = a.y; o.o0 = a.o; }   // it was off the screen: comes from its old place, not out of nothing
      L.push(o);
    }
    const seen = new Set(L.map(o => o.n)); for (const n of oc.pos.keys()) { const j = this.ix.get(n); if (j !== undefined && !seen.has(n)) L.push(this.spot(n, j, this.x, this.scr)); }   // leaves the screen: goes to its place there
    const l = Math.floor(Math.min(this.x, was ? was.x : this.x) - 60); this.box = [l, 0, Math.ceil(Math.max(this.x, was ? was.x : 0) + 60 + this.IN * this.deep) - l, oc.h];
    return L;
  },
  where(n, k) {                                                                             // now, on the screen or off it
    const p = oc.pos.get(n); if (p) return p;
    const a = this.spot(n, this.ix.get(n), this.x, this.scr), j = k < 1 && this.was ? this.was.ix.get(n) : undefined; if (j === undefined) return a;
    const b = this.spot(n, j, this.was.x, this.was.scr); return { x: ocLerp(b.x, a.x, k), y: ocLerp(b.y, a.y, k), o: a.o };
  },
  draw(g, k) {
    const C = oc.cols, H = oc.h, path = new Set(), by = new Map(); for (let q = oc.sel; q; q = q.up) path.add(q);
    for (const n of oc.pos.keys()) if (n.up) { const l = by.get(n.up); if (l) l.push(n); else by.set(n.up, [n]); }
    g.lineCap = 'round';
    for (const d of this.opens) {
      if (!d.kids.length) continue;
      const p = this.where(d, k), top = !d.up, x0 = top ? p.x + 16 : p.x - 14, y0 = top ? 80 : p.y + 13, last = this.where(d.kids[d.kids.length - 1], k).y + 11, end = last - 8;
      if (y0 > H - 44 || end < 60) continue;
      const lv = d.lv + 1, dy = this.base.get(d) - y0, thick = Math.min(16, 2.2 + Math.sqrt(d.kids.length) * (top ? 2 : 1.25));
      const wx = y => x0 + (ocNoise((y + dy) / 46, lv + 3) - .5) * 13 * ocCl(0, 1, (y - y0) / 40) + (ocNoise((y + dy) / 13, lv + 20) - .5) * 2.4;
      this.trunk(g, y0, last, Math.min(end, H - 44), dy, lv, thick, wx);
      for (const n of by.get(d) || []) {
        const q = oc.pos.get(n), y = q.y + 11, o = q.o * (n.dir ? .95 : .55), yy = Math.max(y0, y - 13); if (o < .02 || yy > end + 14) continue;
        const x = wx(yy); ocVein(g, [x, yy, x + 2, y - 3, q.x - 34, y + 1, q.x - (n.dir ? 14 : 9), y], n.dir ? 4.2 : 2.2, n.dir ? 1.8 : .7, `rgba(${path.has(n) ? C.lit : n.dir ? '176,134,84' : C.wire},${o})`);
      }
    }
    for (const [n, q] of oc.pos) if (n.up) ocDot(g, n, q.x - 11, q.y + 11, q.o);
    ocOrb(g, oc.pos.get(oc.root).x + 16, 80, 46, .55 * C.glow, C.gold, C.core);
  },
  trunk(g, y0, last, yb, dy, lv, thick, wx) {
    const H = oc.h, ya = y0 < 60 ? y0 + 3 * Math.ceil((60 - y0) / 3) : y0; if (yb <= ya + 2) return;
    const Lf = [], Rt = [], Hl = [];
    for (let y = ya; y <= yb; y += 3) {
      const s = y + dy, i = Math.round(s), x = wx(y), h = ocLerp(thick, 1, (y - y0) / Math.max(1, last - y0)) / 2, b = (ocNoise(s / 7, lv + 50) - .5) * h * .7;
      Lf.push([x - h + b * .6, y]); Rt.push([x + h + b, y]); Hl.push([x - h * .35 + b * .4, y]);
      if (ocHash(i, lv + 40) > .80) {                                                       // a rootlet
        const e = ocHash(i, 7) > .28 ? -1 : 1, l = 9 + ocHash(i, 8) * 30; g.strokeStyle = `rgba(206,164,110,${.2 * ocCl(0, 1, (H - 50 - y) / 40)})`; g.lineWidth = .7;
        g.beginPath(); g.moveTo(x, y); g.quadraticCurveTo(x + e * l * .5, y + 3, x + e * l, y + 7 + ocHash(i, 9) * 14); g.stroke();
      }
    }
    const gy = g.createLinearGradient(0, 60, 0, H - 44); for (const [t, c] of [[0, '232,184,120,1'], [.12, '160,120,74,1'], [.6, '124,94,60,1'], [.94, '110,84,56,.9'], [1, '110,84,56,0']]) gy.addColorStop(t, `rgba(${c})`);
    g.fillStyle = gy; g.beginPath(); Lf.forEach((p, i) => i ? g.lineTo(p[0], p[1]) : g.moveTo(p[0], p[1])); Rt.reverse().forEach(p => g.lineTo(p[0], p[1])); g.closePath(); g.fill();
    const hg = g.createLinearGradient(0, 60, 0, H - 60); hg.addColorStop(0, 'rgba(255,226,178,.9)'); hg.addColorStop(1, 'rgba(255,226,178,0)');
    g.strokeStyle = hg; g.lineWidth = Math.max(.7, thick * .16); g.beginPath(); Hl.forEach((p, i) => i ? g.lineTo(p[0], p[1]) : g.moveTo(p[0], p[1])); g.stroke();
  },
  at(n) { const p = oc.pos.get(n); return p ? [p.x - 11, p.y + 11] : null; },
  step(dx, dy) {
    const n = oc.sel, R = this.rows, i = this.ix.has(n) ? this.ix.get(n) : -1;
    if (dy) { if (R.length) oc.sel = R[ocCl(0, R.length - 1, i + dy)]; }
    else if (n.up && n.dir && oc.open.has(n.path) !== dx > 0) return this.enter(n);         // right opens a closed folder, left closes an open one
    else if (dx < 0 && n.up && n.up.up) oc.sel = n.up;                                      // left on a closed one: its folder, which stays open
    oc.dir = oc.sel.up || oc.root;
  },
  enter(n) {
    if (!n.up) return this.step(0, 1);                                                      // the project itself: the first row
    oc.sel = n; if (oc.open.delete(n.path)) oc.dir = n.up; else { oc.open.add(n.path); oc.dir = n; }
  },
  back() { if (oc.sel.up) { oc.sel = oc.sel.up; oc.dir = oc.sel.up || oc.root; } },         // to the folder above; nothing closes
};
