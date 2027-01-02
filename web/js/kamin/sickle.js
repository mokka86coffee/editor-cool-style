'use strict';
// ---- the two sickles of «камин» left of the butterfly (#kmSe, in #km): long cuts along two arcs with fire in them, each half shut by a paper flap. The place where the flap stands open goes down with the
// file, from 12 to 88 % of the length. Drawn once for a theme and a size (kmSeBuild, from kmFlyBuild), a scroll only turns (kmSeTurn, from kmScroll). Of each sickle: a still picture with the flap open
// by the least; over it a window in the shape of the wave, which turns round the middle of the arcs; in the window a picture with the flap open by the most, turned back by as much, so it stands still,
// and the edge of the flap along the wave, which goes with the window. The mouse changes nothing here. The numbers are those of the mock-up. Loaded after paper.js ----
// r, a, b, w: the radius, the upper and the lower end in degrees, half of the width, in U
const KM_SE = [[196, 60, -36, 11], [156, 28, -62, 14.5]], KM_SE_M = 44, KM_SE_LEAST = .2, KM_SE_WAVE = .62;
const KM_SE_TONE = { light: { fire: ['#ff5a00', '#ff8a10'], flap: ['#fff', '#f1f2f4', '#c6c9ce'], sh: '58,64,72', so: .16, rim: .95 }, dark: { fire: ['#ff7a1a', '#ff9a3c'], flap: ['#3a3e43', '#2b2e32', '#1b1d20'], sh: '0,0,0', so: .5, rim: .2 } };
const kmSe = document.createElement('div'), se = { on: false, at: -1, parts: [] }; kmSe.id = 'kmSe'; $('km').append(kmSe);
function kmSeBuild() {
  const T = KM_SE_TONE[SC().kamin]; if (!T) return; kmSeDrop(); if (narrow) return;
  const q = Math.min(2, devicePixelRatio || 1), U = Math.min(H / 900, W / 1300), cx = 26 + 207 * U, cy = H * .59;
  se.parts = KM_SE.map(([r, a, b, w]) => {
    r *= U; w *= U; a *= Math.PI / 180; b *= Math.PI / 180;
    const wide = v => w * Math.pow(Math.sin(Math.PI * v), .9), at = (v, R) => { const t = a + (b - a) * v; return [cx - Math.cos(t) * R, cy - Math.sin(t) * R]; };
    const arc = (f, v0 = 0, v1 = 1, n = KM_SE_M) => Array.from({ length: n + 1 }, (_, j) => { const v = v0 + (v1 - v0) * j / n; return at(v, f(v)); });   // a line along the arc: f, its radius by the part of the length
    const out = arc(v => r + wide(v)), cut = [...out, ...arc(v => r - wide(v)).reverse()], flap = op => [...out, ...arc(v => r + wide(v) * (2 * op - 1)).reverse()];
    // the box of everything that is drawn or turned in, the shadow of the cut too
    const ys = cut.map(p => p[1]), top = Math.min(...ys), bot = Math.max(...ys), X = Math.floor(cx - r - w - 30), Y = Math.floor(top - 20), BW = Math.ceil(Math.max(...cut.map(p => p[0])) + 20) - X, BH = Math.ceil(bot + 36) - Y;
    const path = (g, L) => { const p = new Path2D(); L.forEach(([x, y], i) => i ? p.lineTo(x, y) : p.moveTo(x, y)); p.closePath(); return p; };
    const canvas = (x, y, cw, ch) => { const c = document.createElement('canvas'), g = c.getContext('2d'); c.width = Math.round(cw * q); c.height = Math.round(ch * q); Object.assign(c.style, { left: x + 'px', top: y + 'px', width: cw + 'px', height: ch + 'px' }); return [c, g]; };
    // a soft shape: only its shadow is on the canvas, the shape itself lies far outside it
    const soft = (g, p, x0, y0, dx, dy, col) => { g.save(); g.shadowColor = col; g.shadowBlur = 6.8 * q; g.shadowOffsetX = (dx + 9000) * q; g.shadowOffsetY = dy * q; g.fillStyle = '#000'; g.setTransform(q, 0, 0, q, -q * (x0 + 9000), -q * y0); g.fill(p); g.restore(); };
    const fire = g => { const G = g.createLinearGradient(0, top, 0, bot); T.fire.forEach((c, i) => G.addColorStop(i, c)); return G; };
    const paper = g => { const G = g.createLinearGradient(cx - r - w, 0, cx - r + w, 0); [0, .35, 1].forEach((o, i) => G.addColorStop(o, T.flap[i])); return G; };
    const picture = (op, sh) => {
      const [c, g] = canvas(X, Y, BW, BH), C = path(g, cut), F = path(g, flap(op)), put = () => g.setTransform(q, 0, 0, q, -q * X, -q * Y); put();
      if (sh) soft(g, C, X, Y, -7, 9, `rgba(${T.sh},${T.so})`);
      g.fillStyle = fire(g); g.fill(C); g.save(); g.clip(C); soft(g, F, X, Y, 5, 4, 'rgba(42,13,0,.6)'); g.restore();
      g.fillStyle = paper(g); g.fill(F); g.strokeStyle = `rgba(255,255,255,${T.rim})`; g.lineWidth = 1; g.stroke(F); return c;
    };
    // the wave at the top of the file, .6 of the length to each side of its middle
    const span = (a - b) * 180 / Math.PI, v0 = .12 - .62, v1 = .12 + .62, op = v => KM_SE_LEAST + KM_SE_WAVE * Math.exp(-(((v - .12) / .3) ** 2)), edge = v => r + w * (2 * op(v) - 1), wave = arc(edge, v0, v1), rim = arc(() => r - w - 2, v0, v1);
    const all = [...wave, ...rim], wx = Math.floor(Math.min(...all.map(p => p[0]))) - 2, wy = Math.floor(Math.min(...all.map(p => p[1]))) - 2, ww = Math.ceil(Math.max(...all.map(p => p[0]))) + 2 - wx, wh = Math.ceil(Math.max(...all.map(p => p[1]))) + 2 - wy;
    const [line, g] = canvas(0, 0, ww, wh); g.setTransform(q, 0, 0, q, -q * wx, -q * wy);
    const half = -span * .38 * Math.PI / 180, dx = 5 * Math.cos(half) + 4 * Math.sin(half), dy = 4 * Math.cos(half) - 5 * Math.sin(half);   // the light does not turn with the window: the shadow is right at the middle of the way
    soft(g, path(g, [...wave, ...arc(() => r + w + 8, v0, v1).reverse()]), wx, wy, dx, dy, 'rgba(42,13,0,.6)');
    for (let j = 0; j < KM_SE_M; j++) { const k = Math.min(1, (op(v0 + (v1 - v0) * (j + .5) / KM_SE_M) - KM_SE_LEAST) / .1); g.strokeStyle = `rgba(255,255,255,${(T.rim * k).toFixed(3)})`; g.lineWidth = 1; g.beginPath(); g.moveTo(...wave[j]); g.lineTo(...wave[j + 1]); g.stroke(); }   // where the wave ends the edge of the still flap goes on
    const d = (L, x, y) => `path("M${L.map(p => (p[0] - x).toFixed(2) + ' ' + (p[1] - y).toFixed(2)).join('L')}Z")`, box = (x, y, bw, bh, clip, ...kids) => { const e = document.createElement('div'); Object.assign(e.style, { left: x + 'px', top: y + 'px', width: bw + 'px', height: bh + 'px', clipPath: clip }); e.append(...kids); return e; };
    const most = picture(KM_SE_LEAST + KM_SE_WAVE); most.style.left = X - wx + 'px'; most.style.top = Y - wy + 'px';
    const win = box(wx - X, wy - Y, ww, wh, d([...arc(v => edge(v) + .5, v0, v1), ...rim.slice().reverse()], wx, wy), most, line);
    const deg = v => (a + (b - a) * v) * 180 / Math.PI, all2 = deg(v0) - deg(v1), fade = all2 * .14;   // both ends of the window are soft: what is under it goes on there without a seam
    win.style.webkitMaskImage = win.style.maskImage = `conic-gradient(from ${(270 + deg(v1)).toFixed(2)}deg at ${cx - wx}px ${cy - wy}px, transparent 0, #000 ${fade.toFixed(2)}deg, #000 ${(all2 - fade).toFixed(2)}deg, transparent ${all2.toFixed(2)}deg)`;
    win.style.transformOrigin = `${cx - wx}px ${cy - wy}px`; most.style.transformOrigin = `${cx - X}px ${cy - Y}px`;
    kmSe.append(picture(KM_SE_LEAST, true), box(X, Y, BW, BH, d([...arc(v => r + wide(v) * (2 * (KM_SE_LEAST + KM_SE_WAVE) - 1) + .5), ...arc(v => r - wide(v)).reverse()], X, Y), win));
    return [win, most, span * .76];
  });
  se.on = true; se.at = -1; kmSe.classList.add('now'); kmSeTurn(kmAt()); kmSe.getBoundingClientRect(); kmSe.classList.remove('now');   // at its place at once: it glides only after a scroll
}
function kmSeDrop() { se.on = false; se.parts = []; for (const c of kmSe.querySelectorAll('canvas')) c.width = c.height = 0; kmSe.textContent = ''; }
// at: the place in the file, 0…1. Less than .3 px of the way is not worth a turn
function kmSeTurn(at) {
  if (!se.on || at === se.at || Math.abs(at - se.at) < .0015 && at > 0 && at < 1) return; se.at = at;
  for (const [win, most, way] of se.parts) { win.style.transform = `rotate(${(-way * at).toFixed(3)}deg)`; most.style.transform = `rotate(${(way * at).toFixed(3)}deg)`; }
}
