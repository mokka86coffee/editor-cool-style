'use strict';
// ---- the view «прорезь» of the file tree (tools/octo.js), the only one of «камин»: the sheet is cut, a folder is a cut down from its dot; the cuts are shut, the way to the chosen row stands open with the fire in it ----
// Loaded before octo.js. Keys, letters, marks, the new file are octo.js; «куда ведёт клавиша» is OC_ROOT's but for →. Here: the rows and their places, the picture, the scroll.
// What octo.js asks of this view only: gone (the deleted files are rows too), filter (letters leave the rows that have them), keys (a Russian letter is read by its key as well),
// row(o) what is written in a name, held (after lay: the same rows, so one picture and no motion), wheel(e), glide(now) a frame of its own, free().
// Places are those of the content: the scroll is one transform of #ocRoll, a picture is drawn again only when the spare rows (SP) are used up. The melting at the edges is a mask (tree.css).
const KT = { light: { pen: '89,97,106', md: '#eceef0', puck: '#fff', sh: 'rgba(43,48,54,.42)', wh: 'rgba(255,255,255,.98)', cut: '#8d949d', o: ['#8a3400', '#ff5a00', '#ff8a10'] },
  dark: { pen: '143,151,158', md: '#3b4046', puck: '#4b5157', sh: 'rgba(0,0,0,.7)', wh: 'rgba(255,255,255,.16)', cut: '#08090a', o: ['#7a3000', '#ff7a1a', '#ffa04a'] } };
const KT_LENS = '<svg viewBox="0 0 100 6" preserveAspectRatio="none"><path d="M0 3Q50 -2 100 3Q50 8 0 3Z"/></svg>';   // under the name of the open file
const KT_ST = { M: 'изменён', A: 'новый', D: 'удалён' };
const OC_SLIT = {
  ...OC_ROOT, id: 'slit', gone: true, filter: true, keys: true, ST: 23, TOP: 104, SP: 6, bx: 196, IN: 52, edge: 0, y: 0, to: 0, t: 0, a: 0, b: -1, held: false, el: null, pucks: {},
  dim: () => '',                                                                            // the ground is css: Cmd+E with the tree open does not ask for it again
  // ---- the rows: the open part of the tree, or with letters typed the names that have them and the folders over them ----
  fold() {
    const key = oc.hit ? '?' + oc.hit + '\n' + (oc.via ? oc.via.path : '') : oc.miss ? '-' : [...oc.open].join('\n'); if (key === this.key && oc.root === this.tree) return false;
    this.key = key; this.tree = oc.root; this.rows = []; this.ix = new Map(); this.opens = []; this.deep = 0; if (oc.miss) return true;
    let ok = null; const up = n => { for (let q = n; q && !ok.has(q); q = q.up) ok.add(q); };
    if (oc.hit) { ok = new Set(); if (oc.via) up(oc.via); else for (const n of oc.all) if (n.low.includes(oc.hit)) up(n); }
    const go = d => {
      const t = { d, last: null }; this.opens.push(t);
      for (const n of d.kids) { if (ok && !ok.has(n)) continue; t.last = n; this.ix.set(n, this.rows.length); this.rows.push(n); this.deep = Math.max(this.deep, n.lv + 1); if (n.dir && (ok ? n.kids.some(k => ok.has(k)) : oc.open.has(n.path))) go(n); }
      if (!t.last) this.opens.splice(this.opens.indexOf(t), 1);
    };
    go(oc.root); return true;
  },
  place(n, i, p) { return { n, x: p.bx + (n.lv + 1) * p.IN + 12, y: this.TOP + i * this.ST - 11.5, o: 1 }; },   // a name: 12 right of its dot, 11.5 over its middle
  lay() {
    const first = !this.el, was = { ix: this.ix, bx: this.bx, IN: this.IN, deep: this.deep }, fresh = this.fold(), W = oc.w, H = oc.h, S = this.ST, N = this.rows.length; this.held = !fresh && !first;
    if (!this.held) this.was = first ? null : was;
    this.bx = W < 1100 ? 168 : 196; this.edge = W * .254 + Math.round(Math.max(150, Math.min(W * .3, W - 820))) - 10;
    this.IN = Math.max(24, Math.min(52, Math.floor((this.edge - 102 - this.bx) / Math.max(1, this.deep))));   // the deepest name keeps 90 px
    const i = this.ix.get(oc.sel), room = H - 114 - this.TOP; this.max = Math.max(0, N * S - room); if (first) this.to = 0;
    if (oc.keep && i !== undefined) { this.to = ocCl(Math.max(0, i * S - room + 70), Math.max(0, i * S - 60), this.to); if (Math.abs(this.to - this.y) > H) this.y = this.to; }
    oc.keep = false; this.to = Math.round(ocCl(0, this.max, this.to)); if (first || ocCalm()) this.y = this.to;
    this.head(first); this.put(); this.more(performance.now());
    const [a0, b0] = this.seen(), a = this.a = Math.max(0, a0 - this.SP), b = this.b = Math.min(N - 1, b0 + this.SP), L = [], top = this.TOP - 11.5;
    const over = (n, ix) => { let q = n.up; while (q && q.up && !ix.has(q)) q = q.up; return q && q.up ? q : null; };   // the nearest folder above that has a row
    for (let j = a; j <= b; j++) {
      const n = this.rows[j], o = this.place(n, j, this); L.push(o); if (oc.pos.has(n)) continue;
      o.x0 = o.x; o.y0 = o.y; o.o0 = 1; if (this.held) continue;
      const k = first ? undefined : was.ix.get(n); if (k !== undefined) { const p = this.place(n, k, was); o.x0 = p.x; o.y0 = p.y; continue; }   // it was off the window
      o.o0 = 0; if (first) o.y0 = o.y - 14 - Math.max(0, j - a0) * 2; else { const q = over(n, was.ix); o.y0 = !q ? top : oc.pos.has(q) ? oc.pos.get(q).y : this.place(q, was.ix.get(q), was).y; }   // out of the row of its folder
    }
    for (const [n, p] of oc.pos) {
      const j = this.ix.get(n); if (j !== undefined) { if ((j < a || j > b) && !this.held) L.push({ ...this.place(n, j, this), off: true }); continue; }
      if (this.held) { const t = oc.T.get(n); if (t) L.push({ n, x: t.x, y: t.y, o: 0 }); continue; }
      const q = over(n, this.ix); L.push({ n, x: p.x, y: q ? this.place(q, this.ix.get(q), this).y : top, o: 0 });   // into the row of its folder
    }
    this.box = [this.bx - 24, a ? this.TOP + a * S - S : 60, Math.ceil(Math.max(this.deep, this.was ? this.was.deep : 0) * 52 + 48), Math.ceil(H + 9 * S)]; return L;   // the height is one for a size of the window: the buffer is not made again
  },
  row(o) {
    const n = o.n, d = n.dir ? -1 : n.name.lastIndexOf('.'), cut = d > 0 ? d : n.name.length, s = oc.hit, j = s ? n.low.indexOf(s) : -1, st = oc.st.get(n.path), w = Math.round(this.edge - o.x - (n.dir ? 50 : 24));
    const mk = (a, b) => { const t = n.name.slice(a, b), p = j < 0 ? 0 : ocCl(0, t.length, j - a), q = j < 0 ? 0 : ocCl(0, t.length, j + s.length - a); return q > p ? esc(t.slice(0, p)) + '<em>' + esc(t.slice(p, q)) + '</em>' + esc(t.slice(q)) : esc(t); };
    const long = n.name.length * 9 > w, body = mk(0, cut) + (cut < n.name.length ? `<s>${mk(cut, n.name.length)}</s>` : '');
    return `<b${n.gone ? ' class="del"' : ''}>${long ? `<q style="max-width:${w}px" title="${esc(n.name)}">${body}</q>` : body}${cur && !n.dir && n.path === cur.path ? KT_LENS : ''}</b>${n.dir ? `<small>${n.kids.length}</small>` : ''}` +
      (st || oc.inn.has(n.path) ? `<u class="${st || 'in'}" title="${KT_ST[st] || 'внутри есть изменения'}"></u>` : '');
  },
  head(first) {                                                                             // the project, its dot and the letters typed: over the mask, they do not scroll
    if (first) { this.el = document.createElement('div'); this.el.id = 'kmRoot'; this.el.className = 'oc-it ttl'; $('kmTree').after(this.el); }
    const e = this.el, h = `<i></i><b>${esc(oc.root.name)}</b>${oc.q ? `<span>${esc(oc.hit || oc.q)}</span>` : ''}${oc.miss ? '<small>ничего не найдено</small>' : ''}` + ocPlus({ n: oc.root }); e.ocN = oc.root;
    if (this.html !== h) e.innerHTML = this.html = h; const w = Math.round(this.edge - this.bx - 21) + 'px'; if (e.style.maxWidth !== w) e.style.maxWidth = w;
  },
  // ---- the scroll ----
  seen() { const f = y => (this.y + y - this.TOP) / this.ST, N = this.rows.length - 1; return [ocCl(0, Math.max(0, N), Math.floor(f(76))), ocCl(-1, N, Math.ceil(f(oc.h - 100)))]; },
  put() { const s = this.y ? `translateY(${(-this.y).toFixed(1)}px)` : ''; if (this.tf !== s) $('ocRoll').style.transform = this.tf = s; if (this.sc !== this.y > 1) $('kmTree').classList.toggle('sc', this.sc = this.y > 1); },
  more(now) { const on = this.y !== this.to; if (on && !this.on) this.t = now; if (on !== this.on) $('ocRoll').classList.toggle('mv', this.on = on); if (on && !oc.raf) oc.raf = requestAnimationFrame(ocFrame); },
  reach() { const [a, b] = this.seen(); if (a < this.a || b > this.b) ocShow(); },           // the spare is used up
  glide(now) {
    const d = this.to - this.y, dt = ocCl(.004, .05, (now - this.t) / 1000); this.t = now;
    if (d) { this.y = Math.abs(d) < .3 || ocCalm() ? this.to : this.y + d * (1 - Math.exp(-dt * 16)); this.put(); }
    if (oc.mv) ocPaint(now); this.reach(); this.more(now);
  },
  wheel(e) {
    if (e.clientX > this.edge) { edBody.scrollTop += e.deltaY; return; }                     // over the code: the code
    this.to = Math.round(ocCl(0, this.max, this.to + e.deltaY)); if (ocCalm()) { this.y = this.to; this.put(); this.reach(); } this.more(performance.now());
  },
  free() {
    if (this.el) this.el.remove(); this.y = this.to = 0; this.put(); this.more(0); this.was = this.el = null; this.html = ''; this.held = false; this.pucks = {};
  },
  // ---- the picture ----
  at: () => null,                                                                           // no light that catches up with the chosen one
  where(n, k) {                                                                             // now, on the window or off it
    const p = oc.pos.get(n); if (p) return p; const i = this.ix.get(n); if (i === undefined) return null;
    const a = this.place(n, i, this), j = k < 1 && this.was ? this.was.ix.get(n) : undefined; if (j === undefined) return a;
    const b = this.place(n, j, this.was); return { x: ocLerp(b.x, a.x, k), y: ocLerp(b.y, a.y, k), o: 1 };
  },
  puck(C, on, q) {                                                                          // the dot of a folder with its shadow, drawn once
    const id = [C.cut, on, q].join(); if (this.pucks[id]) return this.pucks[id];
    const c = this.pucks[id] = document.createElement('canvas'); c.width = c.height = 32 * q; const g = c.getContext('2d'); g.scale(q, q);
    g.shadowColor = C.sh; g.shadowBlur = 5 * q; g.shadowOffsetX = -2 * q; g.shadowOffsetY = 3 * q; g.beginPath(); g.arc(16, 16, 4.4, 0, 7); g.fillStyle = on ? C.o[1] : C.puck; g.fill();
    g.shadowColor = 'transparent'; g.strokeStyle = on ? C.wh : `rgba(${C.pen},.5)`; g.lineWidth = on ? 1 : .7; g.stroke(); return c;
  },
  draw(g, k) {
    const C = KT[SC().kamin] || KT.dark, top = this.box[1], bot = top + this.box[3], z = Math.min(2, devicePixelRatio || 1), way = new Map(), by = new Map(), T = []; for (let q = oc.sel; q.up; q = q.up) way.set(q.up, q);
    const on = n => n === oc.sel || way.has(n);
    for (const [n, p] of oc.pos) { const l = by.get(n.up); if (l) l.push([n, p]); else by.set(n.up, [[n, p]]); }
    const add = (d, y1) => {                                                                // a trunk: from under the dot of its folder to its last row
      const p = d.up ? this.where(d, k) : null; if (d.up && !p) return; const y0 = p ? p.y + 11.5 : 78, K = by.get(d) || []; if (y1 < top || y0 > bot) return;
      T.push({ d, K, y0, y1, x: p ? p.x - 12 : this.bx, o: d.up && K.length ? K.reduce((a, q) => Math.max(a, q[1].o), 0) : 1 });
    };
    const open = new Set(); for (const t of this.opens) { open.add(t.d); add(t.d, this.where(t.last, k).y + 11.5); }
    for (const [d, K] of by) if (!open.has(d)) add(d, K.reduce((a, q) => Math.max(a, q[1].y + 11.5), 0));   // being shut
    g.lineCap = 'round';
    for (const t of T.sort((a, b) => a.d.lv - b.d.lv)) {
      // the wave goes from the folder (that of the project from the top of the rows), so nothing flickers while it scrolls
      const lv = t.d.lv + 1, s0 = t.d.up ? t.y0 : 0, X = y => t.x + Math.sin((y - s0) / 74 + lv) * 4.5 * ocCl(0, 1, (y - s0) / 60), a = Math.max(top, t.y0 + 4), e = Math.min(bot, t.y1 - 12);
      const line = (dx, col, w) => { g.strokeStyle = col; g.lineWidth = w; g.beginPath(); for (let y = a; ; y += 5) { if (y > e) y = e; g.lineTo(X(y) + dx, y); if (y >= e) break; } g.stroke(); };
      const twig = (x0, y0, x1, y1) => { g.beginPath(); g.moveTo(x0, y0); g.bezierCurveTo(x0 + 2, y1 - 3, x1 - (x1 - x0) * .62, y1, x1, y1); g.stroke(); };
      g.globalAlpha = t.o; if (e > a) { line(1.5, C.wh, 1.6); line(0, C.cut, 1.2); }
      for (const [n, p] of t.K) { const y = p.y + 11.5, yy = Math.max(t.y0 + 4, y - 15), xx = X(yy), x1 = p.x - 15; g.globalAlpha = p.o; g.strokeStyle = C.wh; g.lineWidth = 1.5; twig(xx + 1, yy + 1.5, x1, y + 1.4); g.strokeStyle = C.cut; g.lineWidth = n.dir ? 1.1 : .7; twig(xx, yy, x1, y); }
      const w = way.get(t.d), q = w && this.where(w, k); if (!q) continue;
      const yw = q.y + 11.5, yb = Math.max(t.y0 + 4, yw - 15); g.globalAlpha = t.o; this.gape(g, C, t, yb, X, top, bot, z);
      if (yw > top && yb < bot) {                                                           // the burning branch, from 6 to 2
        const x0 = X(yb), x1 = q.x - 15, m = x1 - x0; g.beginPath(); g.moveTo(x0, yb - 4.8); g.bezierCurveTo(x0 + 2, yw - 7, x1 - m * .62, yw - 1, x1, yw - 1); g.lineTo(x1, yw + 1); g.bezierCurveTo(x1 - m * .62, yw + 1, x0 - 1, yw + 3, x0, yb + 1.2); g.closePath();
        g.fillStyle = C.o[1]; g.fill(); g.strokeStyle = C.wh; g.lineWidth = .7; g.stroke();
      }
    }
    for (const [n, p] of oc.pos) {
      const x = p.x - 12, y = p.y + 11.5, lit = on(n); g.globalAlpha = p.o; if (n.dir) { g.drawImage(this.puck(C, lit, z), x - 16, y - 16, 32, 32); continue; }
      g.beginPath(); g.arc(x, y, lit ? 3.6 : 2.3, 0, 7); g.fillStyle = lit ? C.o[1] : `rgba(${C.pen},.85)`; g.fill();
    }
    g.globalAlpha = 1;
  },
  gape(g, C, t, yb, X, top, bot, z) {                                                       // the cut stands open: as wide as it is long, no more than 12.6; only the part on the canvas is counted
    const len = yb - t.y0, N = Math.max(4, Math.ceil(len / 5)), hh = Math.min(11, 4 + len * .09), st = (len - 2) / N, i0 = Math.max(0, Math.floor((top - t.y0) / st) - 1), i1 = Math.min(N, Math.ceil((bot - t.y0) / st) + 1); if (i1 <= i0) return;
    const A = [], B = []; for (let i = i0; i <= i1; i++) { const u = i / N, y = t.y0 + 2 + st * i, h = (1.6 + hh * Math.sin(Math.PI * ocCl(0, 1, u * .92 + .04)) ** .6) / 2, x = X(y); A.push([x - h, y]); B.push([x + h, y]); }
    g.beginPath(); for (const p of A) g.lineTo(...p); for (const p of B.reverse()) g.lineTo(...p); g.closePath();
    g.shadowColor = C.sh; g.shadowBlur = 9 * z; g.shadowOffsetX = -5 * z; g.shadowOffsetY = 7 * z; g.fillStyle = C.md; g.fill(); g.shadowColor = 'transparent';
    const q = g.createLinearGradient(t.x + 8, 0, t.x - 8, 0); q.addColorStop(0, C.o[0]); q.addColorStop(.45, C.o[1]); q.addColorStop(1, C.o[2]); g.fillStyle = q; g.fill(); g.strokeStyle = C.wh; g.lineWidth = 1; g.stroke();
  },
  // ---- the keys: those of «корень», but → on an open folder goes in; with letters typed nothing folds ----
  step(dx, dy) {
    const n = oc.sel;
    if (dx > 0 && n.dir && (oc.q || oc.open.has(n.path))) { const k = this.rows[(this.ix.has(n) ? this.ix.get(n) : -1) + 1]; if (k && k.up === n) { oc.sel = k; oc.dir = n; } return; }
    if (dx && oc.q) { if (dx < 0 && n.up && n.up.up) { oc.sel = n.up; oc.dir = oc.sel.up; } return; }
    OC_ROOT.step.call(this, dx, dy);
  },
};
// a Russian letter by its key: «щсещюоы» is «octo.js»
const KT_RU = 'йцукенгшщзхъфывапролджэячсмитьбюё', KT_EN = "qwertyuiop[]asdfghjkl;'zxcvbnm,.`";
const ktKeys = s => s.replace(/[а-яё]/g, c => KT_EN[KT_RU.indexOf(c)] || c);
// the sheet goes aside and comes back by css alone (tree.css); the sparks (fx.js) measure the place of the code once, maybe on its way: anew when it stands
edBody.addEventListener('transitionend', e => { if (e.target === edBody && e.propertyName === 'translate') fx.geo = null; });
