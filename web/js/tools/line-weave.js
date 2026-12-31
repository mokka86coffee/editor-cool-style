'use strict';
// ---- the threads of the smoke behind «история строк» (the owner's mockup, «фокус») ---- woven once for a size of the window: 215 veils of threads run through one slow field from the bottom right corner to
// the top left, red the quiet threads, green the bright ones; the soft body is a small blurred copy. line-smoke.js lights them. All three functions go as text into a worker, so they know nothing of the page
// the way of the smoke: t = 0 at the bottom right corner, where the newest commit is, 1 at the top left
function lineCourse(W, H) {
  const P = [[W * 1.05, H * .88], [W * .76, H * .66], [W * .44, H * .40], [-W * .05, H * .08]];
  const path = t => { const u = 1 - t, b = [u * u * u, 3 * u * u * t, 3 * u * t * t, t * t * t]; return [0, 1].map(k => b[0] * P[0][k] + b[1] * P[1][k] + b[2] * P[2][k] + b[3] * P[3][k]); };
  const tang = t => { const a = path(t - .01), b = path(t + .01), l = Math.hypot(b[0] - a[0], b[1] - a[1]); return [(b[0] - a[0]) / l, (b[1] - a[1]) / l]; };
  const wide = t => 1.05 * H * (.012 + .155 * Math.pow(t, .62) * (1 - .28 * t));
  const hash = (x, y) => { let n = Math.imul(x, 374761393) + Math.imul(y, 668265263) | 0; n = Math.imul(n ^ n >>> 13, 1274126177); return ((n ^ n >>> 16) >>> 0) / 4294967296; };
  return { P, path, tang, wide, hash };
}
// the loom on the canvas c, q dots to a pixel: one() weaves the next veil, front() is how far along the way the smoke is whole, body() the blurred copy
function lineLoom(c, W, H, q) {
  const { P, path, tang, wide, hash } = lineCourse(W, H), U = H / 900, sc = 150 * U, R = k => hash(k, 777), jobs = []; let done = 0;
  const noise = (x, y) => { const X = Math.floor(x), Y = Math.floor(y); let a = x - X, b = y - Y; a = a * a * (3 - 2 * a); b = b * b * (3 - 2 * b);
    return (hash(X, Y) * (1 - a) + hash(X + 1, Y) * a) * (1 - b) + (hash(X, Y + 1) * (1 - a) + hash(X + 1, Y + 1) * a) * b; };
  const field = (x, y) => noise(x, y) + noise(x * 2.1 + 9, y * 2.1 + 4) * .5 + noise(x * 4.3 + 21, y * 4.3 + 13) * .24;
  const ax = P[3][0] - P[0][0], ay = P[3][1] - P[0][1], along = (x, y) => Math.max(0, Math.min(1, ((x - P[0][0]) * ax + (y - P[0][1]) * ay) / (ax * ax + ay * ay)));
  c.width = Math.round(W * q); c.height = Math.round(H * q);
  const g = c.getContext('2d', { willReadFrequently: true });                // the strokes stay on the processor: 130 thousand of them would hold up the card, which the page needs meanwhile
  g.fillStyle = '#000'; g.fillRect(0, 0, c.width, c.height); g.scale(q, q); g.globalCompositeOperation = 'lighter'; g.lineCap = 'round';
  for (let v = 0; v < 215; v++) {
    const t = Math.pow(R(v * 9), .80) * .96, w = wide(t);
    jobs.push({ v, t, w, hot: R(v * 9 + 1) > .60, side: (R(v * 9 + 2) + R(v * 9 + 3) - 1) * 1.25, len: (46 + 72 * R(v * 9 + 4)) * (.55 + t * .7), N: 46 + R(v * 9 + 5) * 60 | 0, spread: (.12 + R(v * 9 + 6) * .5) * w });
  }
  jobs.sort((a, b) => a.t - b.t);
  function one() {
    const j = jobs[done++], c0 = path(j.t), T = tang(j.t), nx = -T[1], ny = T[0];
    for (let s = 0; s < j.N; s++) {
      const r = s / j.N, o = j.side * j.w + (r - .5) * j.spread + (hash(s, j.v) - .5) * 5 * U, back = (hash(s, j.v + 40) - .5) * 34 * U, z = r * .16, m = j.len * (.55 + hash(s, j.v + 9) * .6) | 0, base = 4 + hash(s, j.v + 3) * 10;
      let x = c0[0] + nx * o + T[0] * back, y = c0[1] + ny * o + T[1] * back, vx = T[0], vy = T[1]; const pts = [[x, y]];
      for (let k = 0; k < m; k++) {
        const a = field(x / sc + z, y / sc), fx = (field(x / sc + z, (y + 2) / sc) - a) / 2 * sc, fy = -(field((x + 2) / sc + z, y / sc) - a) / 2 * sc;
        const t = along(x, y), D = tang(t), curl = .42 + t * .85, p = path(t), pull = ((x - p[0]) * nx + (y - p[1]) * ny) / wide(t) * .16;
        vx = vx * .78 + (D[0] * .95 + fx * curl - nx * pull) * .22; vy = vy * .78 + (D[1] * .95 + fy * curl - ny * pull) * .22;
        const l = Math.hypot(vx, vy) || 1; x += vx / l * 3.4 * U; y += vy / l * 3.4 * U; pts.push([x, y]);
      }
      for (let k = 0; k < pts.length - 1; k += 7) {                           // brighter in the middle, gone at both ends
        const u = k / pts.length, a = Math.sin(Math.pow(u, .8) * Math.PI) * base; if (a < 1) continue;
        g.strokeStyle = j.hot ? `rgb(${a * .35 | 0},${a | 0},0)` : `rgb(${a | 0},${a * .22 | 0},0)`; g.lineWidth = (.55 + (1 - u) * .5) * U; g.beginPath(); g.moveTo(pts[k][0], pts[k][1]);
        for (let i = 1; i <= 7 && k + i < pts.length; i++) g.lineTo(pts[k + i][0], pts[k + i][1]); g.stroke();
      }
    }
  }
  // a sixth of the size, blurred by numbers (Safari has no filter of a canvas): red and green are all there is
  function body(small) {
    const w = small.width = Math.ceil(c.width / 6), h = small.height = Math.ceil(c.height / 6), b = small.getContext('2d', { willReadFrequently: true }); b.imageSmoothingQuality = 'high'; b.drawImage(c, 0, 0, w, h);
    const im = b.getImageData(0, 0, w, h), d = im.data, K = Array.from({ length: 17 }, (_, i) => Math.exp(-(i - 8) * (i - 8) / (2 * 2.6 * 2.6))), mid = new Float32Array(w * h * 2);
    const pass = (n, lines, step, row, get, put) => { for (let y = 0; y < lines; y++) for (let x = 0; x < n; x++) { let r = 0, e = 0, s = 0; for (let k = Math.max(-8, -x), to = Math.min(8, n - 1 - x); k <= to; k++) { const i = y * row + (x + k) * step, f = K[k + 8]; r += get(i, 0) * f; e += get(i, 1) * f; s += f; } put(y * row + x * step, r / s, e / s); } };
    pass(w, h, 1, w, (i, k) => d[i * 4 + k], (i, r, e) => { mid[i * 2] = r; mid[i * 2 + 1] = e; }); pass(h, w, w, 1, (i, k) => mid[i * 2 + k], (i, r, e) => { d[i * 4] = r; d[i * 4 + 1] = e; });
    return im;
  }
  return { one, body, left: () => jobs.length - done, front: () => done < jobs.length ? jobs[done].t : 9 };
}
// the worker: { W, H, q, whole } in, { tex, soft, front } out, three times as the smoke gets longer, or once when whole; { error } when it cannot weave
function lineWeaveWorker() {
  onmessage = async ({ data: { W, H, q, whole } }) => {
    try {
      const c = new OffscreenCanvas(1, 1), L = lineLoom(c, W, H, q), small = new OffscreenCanvas(1, 1), all = L.left();
      for (const part of whole ? [1] : [.4, .72, 1]) {
        while (all - L.left() < all * part) L.one();
        const soft = L.body(small), tex = part < 1 ? await createImageBitmap(c) : c.transferToImageBitmap(); postMessage({ tex, soft, front: L.front() }, [tex, soft.data.buffer]);
      }
      c.width = c.height = 1;
    } catch (e) { postMessage({ error: String(e) }); }      // an error here does not come to the page by itself
  };
}
