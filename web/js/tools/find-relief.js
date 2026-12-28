'use strict';
// ---- the things of the search window «окончательный макет» (D498), counted in a worker of their own ---- the page never calls this function: the server gives out one
// page with all the scripts in it, no file of a worker, so find-ring.js (rgAsk) makes the worker of its text, and ends it after the last answer. Nothing from outside is seen in it.
// Pixels go out, not an ImageBitmap: one that has not been drawn yet is empty once its worker has ended The ink with a torn edge; the strip of torn paper or the tear with the blue depth under it; the seal without its number. The strip, the tear and the seal are
// maps of heights, pixel by pixel, lit from the upper left; the shadow is baked into the picture. In: { w, h, col, q, light, ink, parts }; out: a message for each part
function findRelief() {
  const hash = (x, y) => { let n = Math.imul(x, 374761393) + Math.imul(y, 668265263) | 0; n = Math.imul(n ^ n >>> 13, 1274126177); return ((n ^ n >>> 16) >>> 0) / 4294967296; };
  const noise = (x, y) => { const X = Math.floor(x), Y = Math.floor(y); let u = x - X, v = y - Y; u = u * u * (3 - 2 * u); v = v * v * (3 - 2 * v); return (hash(X, Y) * (1 - u) + hash(X + 1, Y) * u) * (1 - v) + (hash(X, Y + 1) * (1 - u) + hash(X + 1, Y + 1) * u) * v; };
  const sm = (a, b, x) => { x = Math.min(1, Math.max(0, (x - a) / (b - a))); return x * x * (3 - 2 * x); };
  const OUT = 122, PAD = 26;   // px of the ink past the box; px of a picture round its thing, for the shadow
  // the ink: the box a little drawn in, its edge torn by two noises, at half the size of the screen
  function ink({ w, h, ink }) {
    const q = 2, W = Math.ceil((w + 2 * OUT) / q), H = Math.ceil((h + 2 * OUT) / q), im = new ImageData(W, H), d = im.data, [r, gr, b, al] = ink;
    const fb = (x, y) => noise(x, y) * .5 + noise(x * 2.1 + 5, y * 2.1 + 9) * .27 + noise(x * 4.3 + 2, y * 4.3 + 7) * .15 + noise(x * 9.1, y * 9.1) * .08;
    const cx = OUT + w / 2, cy = OUT + h / 2, a = w / 2 - 34, e = h / 2 - 34;
    for (let j = 0, k = 0; j < H; j++) for (let i = 0; i < W; i++, k += 4) {
      const x = i * q, y = j * q, dx = Math.abs(x - cx) - a, dy = Math.abs(y - cy) - e, s = Math.hypot(Math.max(dx, 0), Math.max(dy, 0)) + Math.min(Math.max(dx, dy), 0) - 66; let v = s < -70 ? 1 : 0;
      if (s >= -70 && s < 90) {
        let z = s + (fb(x / 62, y / 62) - .5) * 118;
        if (z <= -28) v = 1; else if (z < 28) { z += (fb(x / 13 + 30, y / 13) - .5) * 30; v = Math.min(1, Math.max(0, (13 - z) / 26)); v = v * v * (3 - 2 * v); }   // the small noise moves the edge by 15 at the most: further off it is not asked
      }
      d[k] = r; d[k + 1] = gr; d[k + 2] = b; d[k + 3] = v * al;
    }
    return { im };
  }
  // f(x, y, o, k, j) fills o: a: is it here (0…1), h: the height in px, t: how much of the second colour, s: a shade of its own; k, j: the column and the row of the pixel. m: the stuff
  function relief(w, h, q, m, f) {
    const W = Math.ceil(w * q), H = Math.ceil(h * q), t = new OffscreenCanvas(W, H), g = t.getContext('2d', { willReadFrequently: true }), im = g.createImageData(W, H), d = im.data, A = new Float32Array(W * H), Z = new Float32Array(W * H), C = new Float32Array(W * H), S = new Float32Array(W * H), o = {};
    for (let j = 0, i = 0; j < H; j++) for (let k = 0; k < W; k++, i++) { o.a = o.h = o.t = 0; o.s = 1; f(k / q, j / q, o, k, j); A[i] = o.a; Z[i] = o.h; C[i] = o.t; S[i] = o.s; }
    const lx = -.46, ly = -.62, lz = .635, hx = lx / 1.81, hy = ly / 1.81, hz = 1.635 / 1.81;
    for (let j = 0, i = 0; j < H; j++) for (let k = 0; k < W; k++, i++) {
      if (A[i] <= 0) continue;
      let nx = ((k ? Z[i - 1] : 0) - (k < W - 1 ? Z[i + 1] : 0)) * q / 2, ny = ((j ? Z[i - W] : 0) - (j < H - 1 ? Z[i + W] : 0)) * q / 2; const n = 1 / Math.hypot(nx, ny, 1); nx *= n; ny *= n;
      const e = (m.am + (1 - m.am) * Math.max(0, nx * lx + ny * ly + n * lz) / lz) * S[i], s = m.sp ? Math.max(0, nx * hx + ny * hy + n * hz) : 0, sp = s ? 255 * (s ** m.p * m.sp + s ** 9 * m.sb) : 0, c = C[i], x = i * 4;
      for (let z = 0; z < 3; z++) d[x + z] = (m.c[z] * (1 - c) + m.c2[z] * c) * e + sp; d[x + 3] = A[i] * 255;
    }
    g.putImageData(im, 0, 0); const c = new OffscreenCanvas(W + PAD * 2 * q, H + PAD * 2 * q), G = c.getContext('2d', { willReadFrequently: true });
    if (m.sh) { G.shadowColor = `rgba(${m.sh})`; G.shadowBlur = m.blur * q; G.shadowOffsetX = 2.5 * q; G.shadowOffsetY = 5 * q; G.drawImage(t, PAD * q, PAD * q); G.shadowColor = 'transparent'; }   // twice, as in the mockup: the edge is denser
    G.drawImage(t, PAD * q, PAD * q); return { im: G.getImageData(0, 0, c.width, c.height), G, W, Z, C };
  }
  const each = (n, q, f) => Float32Array.from({ length: Math.ceil(n * q) }, (_, i) => f(i / q));   // the noise of an edge is by the column or the row alone: counted once
  // a strip torn from a sheet: fibres on the torn edge, the paper under it is lighter. From X - 38, -16 of the box
  function strip({ w, col, q }) {
    const ln = w - 8 - col * .44, W = ln + 38, H = 112, wave = (y, a, b) => x => (noise((x - 32) / 27 + 9, y) - .5) * a + (noise((x - 32) / 5 + 9, y + 3) - .5) * b;
    const top = each(W, q, wave(2, 8, 3.4)), bot = each(W, q, x => (noise((x - 32) / 31 + 9, 12) - .5) * 8 + (noise((x - 32) / 5 + 9, 15) - .5) * 3.4), right = each(H, q, y => (noise(4, y / 9) - .5) * 13 + (noise(8, y / 2.6) - .5) * 5), left = each(H, q, y => (noise(14, y / 9) - .5) * 13 + (noise(18, y / 2.6) - .5) * 5);
    return relief(W, H, q, { c: [222, 201, 163], c2: [250, 243, 230], am: .5, sh: '50,34,16,.34', blur: 11 }, (x0, y, o, k, j) => {
      const x = x0 - 32, c = y - 62 + (x - ln / 2) * .0035, e = Math.min(c < 0 ? 50 + c + top[k] : 35 - c + bot[k], ln - 4 - x + right[j], x + 26 + left[j]); o.a = sm(-.5, .8, e); if (!o.a) return;
      if (e < 7) { const lip = 3.4 + (noise(x / 7, y / 7) - .5) * 4; o.t = 1 - sm(lip - .8, lip + .6, e); }
      o.h = noise(x / 2.6, y / 2.6) * .55 + noise(x / 60, y / 26) * 5 + sm(0, 3, e) * .8 + (1 - o.t) * .9; o.s = .97 + noise(x / 1.3, y / 5) * .06;
    });
  }
  // the paper is torn through, light is under it: the hole of the number and the tear of the field. From X - 64, -20 of the box
  function tear({ w, col, q }) {
    const X = col * .44, W = w - 8 - X + 70, H = 158, f0 = col + 14 - 126 - X + 64, n1 = each(W, q, x => (noise(x / 30, 2) - .5) * 11 + (noise(x / 6, 5) - .5) * 4), n2 = each(W, q, x => (noise(x / 30, 12) - .5) * 11 + (noise(x / 6, 15) - .5) * 4);
    const tip = each(W, q, x => Math.min(1, Math.sqrt(Math.max(0, x - f0) / 44), Math.sqrt(Math.max(0, W - 10 - x) / 60)));
    return relief(W, H, q, { c: [11, 84, 98], c2: [92, 98, 102], am: .5 }, (x, yy, o, k) => {
      const y = yy - 14, cx = x - 64, c1 = y - 69, c2 = y - 52, r = Math.hypot(cx, c1); let h1 = 41 - r;
      if (r < 62) { const a = Math.atan2(c1, cx); h1 += (noise(a * 2.2 + 9, 3) - .5) * 9 + (noise(a * 9 + 40, 6) - .5) * 5; }
      const p = tip[k], h2 = p < .06 ? -99 : Math.min((44 + n1[k]) * p + c2, (31 + n2[k]) * p - c2), e = Math.max(h1, h2), lip = e < 8 && e > -8 ? 3.8 + (noise(x / 6, y / 6) - .5) * 5 : 3.8; o.a = sm(-lip - .8, -lip + .8, e); if (!o.a) return;
      if (e < 0) { o.t = 1; o.h = 3 - sm(-lip, 0, e) * 2.4 + noise(x / 2, y / 2) * .7; return; }
      const hole = h1 > h2, top = hole ? c1 + 41 : c2 + 44;
      o.s = (.16 + .84 * sm(2, 24, Math.min(e + 5, top - 1))) * (.74 + .5 * noise(x / 90, y / 40) + .26 * Math.exp(-(((x - (hole ? 64 : f0 + 40)) / 260) ** 2))) * (.5 + .85 * (Math.max(0, top) / (hole ? 82 : 75)) ** 1.4);
    });
  }
  // the seal: poured wax, a round die with threads along its edge. The number is the page's (rgStamp): it gets the heights, the gold and the pixels of the middle, 60×60, and the wax
  function seal({ q }) {
    const N = 124, m = { c: [164, 30, 22], c2: [246, 196, 128], am: .34, p: 46, sp: .62, sb: .1, sh: '40,18,10,.42', blur: 12 };
    const { im, G, W, Z, C } = relief(N, N, q, m, (x, y, o) => {
      const dx = x - N / 2, dy = y - N / 2, r = Math.hypot(dx, dy); if (r > 66) return;
      const a = Math.atan2(dy, dx), ca = Math.cos(a), sa = Math.sin(a), d = 50 + (noise(ca * 1.7 + 5, sa * 1.7 + 5) - .5) * 13 + (noise(ca * 4 + 15, sa * 4 + 9) - .5) * 5 + 5 * Math.exp(-(((a - 2.2) / .22) ** 2)) - r; o.a = sm(-.5, .7, d); if (!o.a) return;
      const i = 37 - r, e = d < 9 ? 7.4 * Math.sqrt(Math.max(0, 1 - (1 - d / 9) ** 2)) : 7.4; o.h = e + (2.4 - e) * sm(-2.2, 2.2, i) + (noise(x / 13, y / 13) - .5) * 2 * (i > 0 ? .4 : 1.2);
      if (i > 1.5 && i < 11) { let z = 0; for (let k = 0; k < 6; k++) z = Math.max(z, Math.exp(-(((r - (31 + 2.6 * Math.sin(a * (2 + k % 3) + k * 1.9) + (k - 2.5) * .55)) / .75) ** 2))); o.h += z * 1.25; o.t = z * .16; }
    });
    const n = 60 * q, from = 32 * q, z = new Float32Array(n * n), t = new Float32Array(n * n); for (let j = 0; j < n; j++) for (let i = 0; i < n; i++) { const k = (from + j) * W + from + i; z[j * n + i] = Z[k]; t[j * n + i] = C[k]; }
    return { px: G.getImageData((PAD + 32) * q, (PAD + 32) * q, n, n).data, z, t, m, im };
  }
  onmessage = ({ data }) => {
    for (const part of data.parts) { const r = part === 'ink' ? ink(data) : part === 'seal' ? seal(data) : { im: (data.light ? strip : tear)(data).im }; postMessage({ part, ...r }, [r.im.data.buffer]); }
  };
}
