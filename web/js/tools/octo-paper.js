'use strict';
// ---- the pen of the file tree (Cmd/Ctrl+G): noise, a branch, a light. Pure drawing taken from the owner's mockup as it is; no state, nothing runs by itself ----
const ocCl = (a, b, x) => Math.max(a, Math.min(b, x)), ocLerp = (a, b, t) => a + (b - a) * t;
// a number 0…1 for a pair of whole numbers, always the same one; and the smooth noise over it
const ocHash = (x, y) => { let n = Math.imul(x, 374761393) + Math.imul(y, 668265263) | 0; n = Math.imul(n ^ n >>> 13, 1274126177); return ((n ^ n >>> 16) >>> 0) / 4294967296; };
function ocNoise(x, y) {
  const X = Math.floor(x), Y = Math.floor(y); let a = x - X, b = y - Y; a = a * a * (3 - 2 * a); b = b * b * (3 - 2 * b);
  return (ocHash(X, Y) * (1 - a) + ocHash(X + 1, Y) * a) * (1 - b) + (ocHash(X, Y + 1) * (1 - a) + ocHash(X + 1, Y + 1) * a) * b;
}
// a tapering stroke along the curve P (x0, y0, x1, y1, x2, y2, x3, y3), from the width a to the width b; k: how much of it is drawn
function ocVein(g, P, a, b, col, k = 1) {
  const N = Math.max(8, Math.ceil(Math.hypot(P[6] - P[0], P[7] - P[1]) / 9)), R = []; let m = 0;
  g.fillStyle = col; g.beginPath();
  for (let i = 0; i <= N * k; i++) {
    const t = i / N, u = 1 - t, x = u*u*u*P[0] + 3*u*u*t*P[2] + 3*u*t*t*P[4] + t*t*t*P[6], y = u*u*u*P[1] + 3*u*u*t*P[3] + 3*u*t*t*P[5] + t*t*t*P[7];
    const dx = 3*u*u*(P[2]-P[0]) + 6*u*t*(P[4]-P[2]) + 3*t*t*(P[6]-P[4]), dy = 3*u*u*(P[3]-P[1]) + 6*u*t*(P[5]-P[3]) + 3*t*t*(P[7]-P[5]), w = ocLerp(a, b, t) / 2 / (Math.hypot(dx, dy) || 1);
    if (m++) g.lineTo(x - dy * w, y + dx * w); else g.moveTo(x - dy * w, y + dx * w);
    R.push(x + dy * w, y - dx * w);
  }
  if (m < 2) return;
  for (let i = R.length - 2; i >= 0; i -= 2) g.lineTo(R[i], R[i + 1]);
  g.closePath(); g.fill();
}
// a round light: the core hi, the colour col round it, nothing at the radius r
function ocOrb(g, x, y, r, a, col, hi = col) {
  const q = g.createRadialGradient(x, y, 0, x, y, r); q.addColorStop(0, `rgba(${hi},${a})`); q.addColorStop(.16, `rgba(${col},${a * .75})`); q.addColorStop(1, `rgba(${col},0)`);
  g.fillStyle = q; g.fillRect(x - r, y - r, r * 2, r * 2);
}
