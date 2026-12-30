'use strict';
// ---- «плита» (D513): its drawing. The camera stands still, so everything that does not move is drawn once — for a file, a size of the window, a font (base);
// a frame is only the dust on the threads, soft dots, one px per px (dust). An open part has a canvas of its own, drawn when it opens and when its code is
// scrolled (heat); a frame then has a dot on each of its ties too. The numbers are those of the owner's mockup, but for one: the cards never grow
// over the size they have there in a window with F = CARDS (K, the architect's П4), and in a small window their letters are not less than LEAST. Opened, closed and listened to in slab.js; the parts come from slab-split.js ----
const slabDraw = (() => {
  const SX = 440, SZ = 320, CW = 292, CARDS = 1150, COLUMN = 566;                             // half the slab's sides, a card's width in units of the camera; F over which the cards stop growing; the height of a column
  const SHARP = 1.5, INK = 2.5, BARS = 2.5, THREADS = 600;                                // the sharpest a canvas is, px of the slab's picture to a unit, the least step of a line that still has letters, threads at most
  const LETTERS = 14.4, LEAST = 11;                                                         // the letters of a name on a card: units of the card, as in the mockup (in a full window CARDS makes them about 13 px); the least px of them on the screen, where the card has the place
  const COLUMNS = 'top';                                                                     // where the columns stand while the cards are smaller than in the mockup: 'slab' — by the slab, they grow up; 'top' — their names as high as there, the cards go down from them
  const COL = { c: '#6d8490', s: '#a9d99c', k: '#c9a2ff', t: '#f0cd8e', n: '#ffb983', f: '#9cc3ff', '': '#c4d2da' }, KIND = { c: 'c', s: 's', k: 'k', t: 't', t2: 't', n: 'n', u: 't', f2: 'f', mc: 'f' };
  const GOLD = '255,170,88', PALE = '255,232,204', COLD = '150,208,255', ICE = '226,244,255';
  let W = 0, H = 0, F = 1, rows = 60, WING = [], PART = [], CV = null, DOT = null, FLY = [], DUST = [], lg = null, last = 0, OPEN = null, HG = null, side = 0, text = null;
  const st = { bases: 0, inks: 0, dusts: 0, heats: 0 };                                                       // how many times each was drawn, for the tests
  const lerp = (a, b, t) => a + (b - a) * t, mix = (a, b, t) => [lerp(a[0], b[0], t), lerp(a[1], b[1], t)], at = (Q, u, w) => mix(mix(Q[0], Q[1], u), mix(Q[3], Q[2], u), w);
  const hs = i => { const x = Math.sin(i * 127.1 + 31.7) * 43758.5453; return x - Math.floor(x); }, bz = (a, b, c, d, t) => { const u = 1 - t; return u * u * u * a + 3 * u * u * t * b + 3 * u * t * t * c + t * t * t * d; };
  const C = (x, y, z) => { const dy = y - 560, dz = z - 1250, d = -.252 * dy - .968 * dz, u = .968 * dy - .252 * dz; return [W / 2 + F * x / d, H * .5 - F * u / d]; };   // the camera: a point of the scene on the screen
  function mat(w, h, [a, b, c, d]) {                                                         // a box w×h laid on four points of the screen
    const sx = a[0] - b[0] + c[0] - d[0], sy = a[1] - b[1] + c[1] - d[1], x1 = b[0] - c[0], x2 = d[0] - c[0], y1 = b[1] - c[1], y2 = d[1] - c[1], z = x1 * y2 - x2 * y1, g = (sx * y2 - x2 * sy) / z, k = (x1 * sy - sx * y1) / z;
    return `matrix3d(${(b[0] - a[0] + g * b[0]) / w},${(b[1] - a[1] + g * b[1]) / w},0,${g / w},${(d[0] - a[0] + k * d[0]) / h},${(d[1] - a[1] + k * d[1]) / h},0,${k / h},0,0,1,0,${a[0]},${a[1]},0,1)`;
  }
  const signs = l => cut(l).replace(/\t/g, '    '), cut = l => l.length > 600 ? l.slice(0, 600) + '…' : l;   // a line as it is seen in the middle; as it is there
  const colX = (c, u) => c ? 22 + u * (SX - 48) : -SX + 26 + u * (SX - 48), rowZ = k => -SZ + 30 + (k + .5) * (SZ * 2 - 60) / rows;
  const open2d = (cv, q) => { cv.width = Math.round(W * q); cv.height = Math.round(H * q); const g = cv.getContext('2d'); g.setTransform(q, 0, 0, q, 0, 0); return g; };
  function dot(r, c, soft) {
    const k = document.createElement('canvas'); k.width = k.height = r * 2; const g = k.getContext('2d'), q = g.createRadialGradient(r, r, 0, r, r, r);
    (soft ? [[0, 1], [.18, .75], [.45, .16], [1, 0]] : [[0, .55], [.78, .62], [.9, .8], [1, 0]]).forEach(([o, a]) => q.addColorStop(o, `rgba(${c},${a})`)); g.fillStyle = q; g.fillRect(0, 0, r * 2, r * 2); return k;
  }
  const glow = (g, s, x, y, r, a) => { g.globalAlpha = Math.max(0, Math.min(1, a)); g.drawImage(s, x - r, y - r, r * 2, r * 2); };

  // the wings of slabSplit get what the drawing needs: p.c the side, p.row / p.of its place in the column, p.pos its first row on the slab, p.L its lines without
  // the common indent, p.wide the longest of them in signs, p.Q the corners of its card on the screen, p.q those of its place on the slab. cv: { bk, slab, idle, hot0, hot1, live }
  function set(wings, lines, cv) {
    WING = wings; PART = []; CV = cv; rows = 60; OPEN = HG = null; side = 0;
    wings.forEach((w, c) => {
      let row = 0;
      w.parts.forEach((p, k) => {
        const L = lines.slice(p.a, p.b + 1); p.c = c; p.i = PART.length; p.row = k; p.of = w.parts.length; p.pos = row;
        const ind = L.reduce((m, l) => l.trim() ? Math.min(m, /^\s*/.exec(l)[0].length) : m, 1e9); p.L = L.map(l => l.slice(ind)); p.wide = p.L.reduce((n, l) => Math.max(n, signs(l).length), 0); row += L.length + 1; PART.push(p);
      });
      rows = Math.max(rows, row);
    });
    if (!DOT) DOT = { g: dot(32, GOLD, 1), p: dot(32, PALE, 1), c: dot(32, COLD, 1), bg: dot(40, '255,160,70'), bc: dot(40, '180,214,250') };
    DUST = Array.from({ length: 150 }, (_, i) => ({ q: hs(i * 7 + 3), v: .035 + hs(i * 3) * .07, s: hs(i * 11), h: Math.floor(hs(i * 13 + 5) * 1e6) }));
    return PART;
  }
  function lay(w, h, cards) {                                                                // the places of the cards and of the parts on the slab, for a window w×h
    W = w; H = h; F = Math.min(H * 1.5, W * .94);
    // a column is as high as in the mockup up to 15 cards in it (its fullest one); with more it grows up the window while the cards are smaller than there (K < 1)
    const X = (W / 2 - 62) * 1237 / F, K = Math.min(1, CARDS / F), most = Math.max(0, ...WING.map(x => x.parts.length)), high = Math.min(Math.max(COLUMN / 15 * most, COLUMN), COLUMN / K), up = COLUMNS === 'top' ? COLUMN - K * high : 0;
    for (const p of PART) {
      const step = Math.min(84, high / p.of), ch = step - Math.max(3, Math.min(7, step * .12)), s = p.c ? 1 : -1, y = high - p.row * step, tab = p.el ? Math.min(6, p.d) * 13 : 0, cw = CW - tab, u0 = p.c ? tab : 0;
      const q = (u, y) => { const k = K * (p.c ? CW - u : u); return C(s * (X - k * .87), up + K * y, 40 - k * .5); };
      p.Q = [q(u0, y), q(CW, y), q(CW, y - ch), q(u0, y - ch)];
      const tallOf = (a, b) => Math.hypot(a[0] - b[0], a[1] - b[1]) / ch, e0 = tallOf(p.Q[0], p.Q[3]), seen = Math.min(e0, (e0 + tallOf(p.Q[1], p.Q[2])) / 2), fs = Math.max(LETTERS, Math.min(LEAST / seen, (cw - 58) / (.65 * (p.name.length + .8 * p.tag.length))));   // px of the screen to a unit, by the edge or the middle of the card, whichever is farther: the name is between them; a long name with its tag grows only as far as the number of lines
      const el = cards[p.i], tall = ch > 50; el.classList.toggle('tall', tall); el.style.cssText = `width:${cw}px;height:${ch}px;--sb-h:${ch}px;--sb-card-fs:${fs}px;--sb-rl:${tall ? 26 : ch}px;transform:${mat(cw, ch, p.Q)}`;
      const z0 = rowZ(p.pos) - 1.5, z1 = rowZ(p.pos + p.L.length - 1) + 1.5; p.q = [C(colX(p.c, 0), 0, z0), C(colX(p.c, 1), 0, z0), C(colX(p.c, 1), 0, z1), C(colX(p.c, 0), 0, z1)];
    }
  }
  function heads(els) {                                                                      // the names over the columns; the right one never leaves the window
    const wide = els.map(e => e.offsetWidth), at = els.map(e => WING[+e.dataset.c].parts[0].Q[0]), y = Math.max(8, Math.min(...at.map(q => q[1])) - 54);   // on one height, as there: below the eye the corners of the two columns are not
    els.forEach((e, i) => { const c = +e.dataset.c, q = at[i], x = c ? Math.min(q[0], W - 22 - wide[i]) : Math.max(20, q[0]); e.style.transform = `translate(${x}px,${y}px)`; });
  }
  function thread(p, k, j) {                                                                 // from line k of a part on the slab to its card
    const c = p.c, s = c ? 1 : -1, i = p.i * 131 + k * 3 + j, r = hs(i + 7), e = hs(i * 3 + 1), z = hs(i * 5 + 2), a = C(colX(c, c ? .12 + r * .86 : .88 - r * .86), 0, rowZ(p.pos + k)), o = j ? 0 : z * .8, b = at(p.Q, c ? o : 1 - o, .08 + (k + .5) / p.L.length * .84), up = (60 + e * 130) * H / 900;
    return [a, [a[0] - s * 20, a[1] - up * 1.2], [b[0] - s * (150 + z * 90), b[1] + (e - .3) * 46], b];
  }
  // the pieces of a line as paint() colours them: [text, kind]; two things it does not tell apart are told here: the name of a tag (gold, with its `<` or `</`) and null, true, false (words of the language, not numbers)
  function toks(line, state, lang) {
    const out = [], up = []; let k = '', at = 0, tag = false;
    for (const m of paint(line, state, lang).matchAll(/<span class="([^"]*)"[^>]*>|<\/span>|([^<]+)/g)) {
      if (m[2] === undefined) { if (m[1] === undefined) k = up.pop() || ''; else { up.push(k); k = m[1].split(' ').map(x => KIND[x]).find(Boolean) || k; } continue; }
      const t = m[2].replace(/&lt;/g, '<').replace(/&gt;/g, '>').replace(/&quot;/g, '"').replace(/&#39;/g, "'").replace(/&amp;/g, '&'), word = /^[A-Za-z]/.test(t);
      if (lang.jsx && word && k !== 's' && k !== 'c' && (line.slice(at - 2, at) === '</' || jsxTag(line, at))) { let s = ''; while (out.length && s[0] !== '<') s = out.pop()[0] + s; out.push([s + t, 't']); tag = true; }   // `<`, `/` and the name are one piece; jsxTag alone does not take `text</b>`
      else if (tag && (t === '.' || (word && line[at - 1] === '.'))) out[out.length - 1][0] += t;   // <Foo.Bar
      else { tag = false; out.push([t, k === 'n' && LIT.test(t) ? 'k' : k]); }
      at += t.length;
    }
    return out;
  }
  function slabBody(A) {                                                                     // the slab itself, still with nothing on it
    const cv = CV.slab, w = SX * 2, h = SZ * 2;
    cv.width = w * INK; cv.height = h * INK; cv.style.cssText = `width:${w}px;height:${h}px;transform:${mat(w, h, A)}`;
    const g = cv.getContext('2d'); g.scale(INK, INK); const bg = g.createLinearGradient(0, 0, w, h); bg.addColorStop(0, '#0d141c'); bg.addColorStop(.6, '#0a1017'); bg.addColorStop(1, '#18222e');
    g.fillStyle = bg; g.beginPath(); g.roundRect(0, 0, w, h, 26); g.fill(); return g;
  }
  function slabInk(g, face, states, lang) {                                                  // the whole file on it
    st.inks++; const h = SZ * 2, step = rowZ(1) - rowZ(0), fs = Math.min(8.4, step * 1.3), bars = step < BARS;
    g.font = `${face.fw} ${fs}px ${face.ff}`; g.textBaseline = 'middle'; const cw = bars ? fs * .6 : g.measureText('0000000000').width / 10, most = Math.ceil((SX - 48) / cw);
    for (const p of PART) {
      const x0 = colX(p.c, 0) + SX, x1 = colX(p.c, 1) + SX; g.save(); g.beginPath(); g.rect(x0, 0, x1 - x0, h); g.clip(); if (bars) g.globalAlpha = .6;
      p.L.forEach((l, k) => {
        if (!l.trim()) return; const y = rowZ(p.pos + k) + SZ; let n = 0;
        for (const [s, c] of toks(l.slice(0, 500).replace(/\t/g, '    '), states[p.a + k] || 0, lang)) {
          if (n > most) break; const t = s.trimStart(), x = x0 + 8 + (n + s.length - t.length) * cw;
          if (t) { g.fillStyle = COL[c]; if (bars) g.fillRect(x, y - step * .28, t.trimEnd().length * cw, step * .56); else g.fillText(t.slice(0, most), x, y); } n += s.length;
        }
      });
      g.restore();
      const y0 = rowZ(p.pos) + SZ - step * .75, y1 = rowZ(p.pos + p.L.length - 1) + SZ + step * .75; g.lineWidth = .7; g.strokeStyle = 'rgba(255,176,100,.34)'; g.strokeRect(x0, y0, x1 - x0, y1 - y0); g.fillStyle = 'rgba(255,190,120,.95)'; g.fillRect(x0, y0 - .7, (x1 - x0) * .2, 1.4);
    }
  }
  // all that stands still. face: { ff, fw } of the code; states, lang: what paint() asks for; later: the letters of the slab wait for ink() — in a long file they take as long as all the rest
  function base(face, states, lang, later) {
    st.bases++; const A = [C(-SX, 0, -SZ), C(SX, 0, -SZ), C(SX, 0, SZ), C(-SX, 0, SZ)];
    let g = open2d(CV.bk, 1); g.save(); g.shadowColor = `rgba(${GOLD},.55)`; g.shadowBlur = 46; g.fillStyle = 'rgba(80,44,14,.5)'; g.beginPath(); A.forEach((p, i) => g[i ? 'lineTo' : 'moveTo'](p[0], p[1])); g.closePath(); g.fill(); g.restore();   // blurred things only: one px per px
    g.globalCompositeOperation = 'lighter'; for (let i = 0; i < 80; i++) { const r = (3 + hs(i + 40) ** 2 * 13) * H / 900; glow(g, hs(i + 60) > .62 ? DOT.bc : DOT.bg, W / 2 + (hs(i) < .6 ? -1 : 1) * W * (.05 + hs(i + 90) * .4), H * (.14 + hs(i + 70) * .54), r, .12 + hs(i + 20) * .38); }
    const sg = slabBody(A); text = () => { text = null; slabInk(sg, face, states, lang); }; if (!later) text();
    // its side, its rim and a thread from every line to its card
    g = open2d(CV.idle, Math.min(SHARP, devicePixelRatio || 1)); const lo = [C(-SX, -16, SZ), C(SX, -16, SZ)], sd = g.createLinearGradient(A[3][0], 0, A[2][0], 0); sd.addColorStop(0, '#2a1a0e'); sd.addColorStop(.5, '#10161d'); sd.addColorStop(1, '#5d7790'); g.fillStyle = sd;
    g.beginPath(); g.moveTo(A[3][0] + 22, A[3][1]); g.lineTo(A[2][0] - 22, A[2][1]); g.quadraticCurveTo(lo[1][0] - 10, lo[1][1], lo[1][0] - 40, lo[1][1]); g.lineTo(lo[0][0] + 40, lo[0][1]); g.quadraticCurveTo(lo[0][0] + 10, lo[0][1], A[3][0] + 22, A[3][1]); g.fill();
    g.globalCompositeOperation = 'lighter'; const r = g.createLinearGradient(A[3][0], A[3][1], A[1][0], A[1][1]); r.addColorStop(0, `rgba(${GOLD},.95)`); r.addColorStop(.6, `rgba(${GOLD},.35)`); r.addColorStop(1, `rgba(${COLD},.8)`); g.strokeStyle = r; g.lineWidth = 1.3; g.beginPath();
    [[-SX, -SZ, 1, 1], [SX, -SZ, -1, 1], [SX, SZ, -1, -1], [-SX, SZ, 1, -1]].forEach(([x, z, a, b], i) => { const e1 = i % 2 ? C(x + a * 26, 0, z) : C(x, 0, z + b * 26), e2 = i % 2 ? C(x, 0, z + b * 26) : C(x + a * 26, 0, z); g[i ? 'lineTo' : 'moveTo'](...e1); g.quadraticCurveTo(...C(x, 0, z), ...e2); }); g.closePath(); g.stroke();
    let full = 0; for (const p of PART) for (const l of p.L) if (l.trim()) full++;
    const each = Math.max(1, Math.ceil(full * 1.5 / THREADS)); FLY = []; st.threads = 0;     // warm: from every line, cold: from every second one; a long file has them from each `each`-th
    for (let j = 0; j < 2; j++) {
      g.beginPath(); const E = []; let n = 0;
      for (const p of PART) p.L.forEach((l, k) => {
        if (!l.trim() || n++ % each || (j && (each > 1 ? n / each & 1 : k % 2))) return; const [a, b, c, d] = thread(p, k, j); g.moveTo(a[0], a[1]); g.bezierCurveTo(b[0], b[1], c[0], c[1], d[0], d[1]); E.push(d); if (!j) FLY.push([a, b, c, d]);
      });
      g.strokeStyle = `rgba(${j ? COLD : GOLD},${j ? .09 : .19})`; g.lineWidth = j ? .7 : .9; g.stroke(); for (const e of E) glow(g, j ? DOT.c : DOT.p, e[0], e[1], j ? 1.6 : 2.8, .6); g.globalAlpha = 1; st.threads += E.length;
    }
    lg = open2d(CV.live, 1); lg.globalCompositeOperation = 'lighter';
  }
  const ink = () => { if (text) text(); };
  // the place of an open part: between the columns and down to y1; top — where the slab begins
  function room() { const inn = Math.max(0, ...PART.filter(p => !p.c).map(p => Math.max(p.Q[1][0], p.Q[2][0]))); return { x0: inn + 54, x1: W - inn - 54, y1: H * .9, top: C(0, 0, -SZ)[1] }; }
  // the open part: its place on the slab, the threads of its lines, its ties — gold from the very line to what it uses, cold from its name to those who use it. They
  // leave from the edge of the code, none goes over it. b: { x, y, w, h, wide — where its text ends, over — it has come down on the slab }; yOf(line) — how high
  // the line is now, 0 — scrolled away. how: '' opened, 'scroll' — on the same canvas, 'size' — the window or the font has changed
  function heat(p, b, yOf, how = '') {
    st.heats++; if (!how) { out(CV['hot' + side]); side ^= 1; } const cv = CV['hot' + side];
    if (how === 'scroll') HG.clearRect(0, 0, W, H); else { HG = open2d(cv, Math.min(SHARP, devicePixelRatio || 1)); HG.globalCompositeOperation = 'lighter'; }
    const g = HG, o = how ? OPEN : OPEN = { born: performance.now(), sparks: sparks(b) }; o.ties = [];
    if (how !== 'scroll') {
      o.place = new Path2D(); p.q.forEach((q, i) => o.place[i ? 'lineTo' : 'moveTo'](q[0], q[1])); o.place.closePath(); o.lines = new Path2D(); const each = Math.ceil(p.L.length / THREADS);
      if (!b.over) p.L.forEach((l, k) => { if (l.trim() && k % each === 0) curve(o.lines, thread(p, k, 0)); });
    }
    g.fillStyle = `rgba(${GOLD},.22)`; g.fill(o.place); g.strokeStyle = `rgba(${PALE},.85)`; g.lineWidth = 1.2; g.stroke(o.place); g.strokeStyle = `rgba(${GOLD},.42)`; g.stroke(o.lines);
    const add = (q, y, x, warm) => { const s = q.c ? 1 : -1, A = [q.c ? b.x + b.wide + 14 : x, y], B = at(q.Q, q.c ? 0 : 1, .5), d = s * Math.min(70, Math.abs(B[0] - A[0]) * .5); o.ties.push({ warm, t: [A, [A[0] + d, A[1]], [B[0] - d, B[1]], B] }); };
    for (const [q, k] of p.out) { const y = yOf(k); if (y) add(q, y, b.x + 22, true); }
    p.inn.forEach((q, i) => add(q, b.y + 26 + i * 5 % 22, b.x + 18, false));
    const a = Math.max(.34, Math.min(1, 6 / Math.max(1, p.out.length + p.inn.length)));
    for (const { warm, t: [A, m, n, B] } of o.ties) {
      for (let i = 0; i < 3; i++) { const z = (i - 1) * 10; g.strokeStyle = i === 1 ? `rgba(${warm ? PALE : ICE},${.95 * a})` : `rgba(${warm ? GOLD : COLD},${.5 * a})`; g.lineWidth = i === 1 ? 1.4 : .9; g.beginPath(); curve(g, [A, [m[0], m[1] + z], [n[0], n[1] + z], B]); g.stroke(); }
      const s = warm ? DOT.g : DOT.c; glow(g, s, ...B, 10, a); glow(g, s, ...A, 7, a); g.globalAlpha = 1;
    }
    cv.classList.add('in');
  }
  const curve = (g, [a, b, c, d]) => { g.moveTo(a[0], a[1]); g.bezierCurveTo(b[0], b[1], c[0], c[1], d[0], d[1]); };
  function sparks(b) {                                                                       // a few go off along the sides of the code while it comes up
    const z = Math.floor(Math.random() * 1e4);
    return Array.from({ length: 8 }, (_, i) => { const k = hs(i + z), e = i % 2, o = (hs(i * 7 + z) - .5) * 30; return { x: e ? b.x + b.wide + 18 + o : b.x + 10 + o, y: b.y + 16 + hs(i * 3 + z) * (b.h - 20), t: .1 + k * .9, l: .8 + hs(i + z + 9) * .9, r: 1.5 + hs(i * 7 + z) * 1.8, cold: hs(i * 11 + z) > .75, u: 10 + k * 16, w: (e ? 1 : -1) * 8 }; });
  }
  function cool() { if (CV) out(CV['hot' + side]); OPEN = null; }          // no part is open: its canvas goes out
  function out(cv) { cv.classList.remove('in'); if (getComputedStyle(cv).opacity === '0') drop(cv); }   // not seen yet: no transition, so no end of it would come
  function drop(cv) { if (!cv.classList.contains('in')) cv.width = cv.height = 0; }          // it has gone out: its pixels are not kept
  function dust(now) {                                                                       // the only thing of a frame, 30 times a second; 60 while a part comes up
    const q = OPEN ? (now - OPEN.born) / 1000 : 0, fresh = OPEN && q < 3.2, dim = OPEN ? .4 : 1;
    if (!lg || !FLY.length || now - last < (fresh ? 15 : 31)) return; const dt = Math.min(.06, (now - last) / 1000), g = lg; last = now; st.dusts++; g.clearRect(0, 0, W, H);
    for (const d of DUST) {
      d.q += d.v * dt; if (d.q > 1) { d.q = 0; d.h = Math.floor(Math.random() * 1e6); }
      const h = FLY[d.h % FLY.length], q = d.q; glow(g, d.s > .7 ? DOT.c : d.s > .35 ? DOT.g : DOT.p, bz(h[0][0], h[1][0], h[2][0], h[3][0], q), bz(h[0][1], h[1][1], h[2][1], h[3][1], q), 1.6 + d.s ** 3 * 9, Math.sin(q * 3.1416) ** .6 * .75 * dim);
    }
    if (fresh) for (const k of OPEN.sparks) { const a = (q - k.t) / k.l; if (a <= 0 || a >= 1) continue; const e = a < .18 ? a / .18 : (1 - a) / .82; glow(g, k.cold ? DOT.c : a < .3 ? DOT.p : DOT.g, k.x + k.w * a, k.y - k.u * a * a, k.r * (.7 + .5 * e), e * e * .36); }
    if (OPEN && q > .1) OPEN.ties.forEach(({ warm, t: [A, m, n, B] }, i) => { const v = (now / 2500 + i * .37) % 1, y = warm ? v : 1 - v; glow(g, warm ? DOT.p : DOT.c, bz(A[0], m[0], n[0], B[0], y), bz(A[1], m[1], n[1], B[1], y), 6, Math.min(1, q - .1) * Math.sin(v * 3.1416)); });
    g.globalAlpha = 1;
  }
  function free() {                                                                          // closed: not a pixel is kept
    if (CV) for (const c of Object.values(CV)) c.width = c.height = 0; if (DOT) for (const c of Object.values(DOT)) c.width = c.height = 0;
    CV = DOT = lg = OPEN = HG = text = null; WING = []; PART = []; FLY = []; DUST = [];
  }
  return { set, lay, heads, base, ink, dust, free, room, heat, cool, drop, toks, cut, st };
})();
