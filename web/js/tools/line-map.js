'use strict';
// ---- the thread at the left edge of the history of lines (#lhMap, css/tools/line-hist.css): the whole file of the commit from top to bottom. The beads on it are the changes: green — added, amber — changed,
// red — removed, one to one with the coloured marks in the code. The dot with a white middle and a wide light beside the thread, on its left: where the lines selected are, changed or not. The bright part is what is on the screen. A press leads both windows to the place, a held one goes on leading.
// The sizes, colours and light are those of the owner's mock-up, «2 нить». No frame and no timer of its own, but while the rows of a very large commit are still being counted ----
const lhm = { S: null, key: '', geo: '', want: 0 };                                           // S: the commit shown, null: no map; key: what was drawn; geo: the size of the canvas; want: the frame that will go on counting
const LM_X = 54, LM_TOP = .10, LM_HIGH = .74, LM_W = 46, LM_PAD = 20, LM_MS = 8, LM_DOT = 11, LM_GLOW = 17;              // the thread in px from the left; its top and height in parts of the page; the width of the zone of the mouse; the room for the light above and below; the longest count at once, ms; the dot of the lines selected: left of the thread, the radius of its light
const LM_ADD = 1, LM_CHG = 2, LM_DEL = 3, LM_INK = ['', '111,211,154', '236,184,104', '226,118,104'], LM_DIM = '150,170,178', LM_LIT = '236,244,245';

// ---- the rows of the map: both texts in one list, a pair of lines is one row, a line that only came or only went is a row of its own. S.map: N: how many; po, pn: row → the line of each side (the last one before it, where it has none);
// sp: the beads {a, b: rows, k: the colour}; h: the stretches counted, i, j: the next line of each side
function lhMapRows(S) {                                                                      // goes on with the count for LM_MS; true: all is counted
  const M = S.map || (S.map = { N: 0, po: [], pn: [], sp: [], h: 0, i: 0, j: 0, done: false }), t = performance.now(), put = () => { M.po.push(Math.max(0, M.i - 1)); M.pn.push(Math.max(0, M.j - 1)); M.N++; };
  for (; M.h < S.H.length; M.h++) {
    if (M.h && performance.now() - t > LM_MS) return false; const h = S.H[M.h], P = lhPaired(S, h);
    while (M.i < h.a) { M.i++; M.j++; put(); }                                                // between the stretches the lines go one to one
    for (const p of P) {
      const k = lhMapKind(S, P, p, p.o >= M.i, p.n >= M.j), l = M.sp[M.sp.length - 1]; if (p.o >= 0) M.i = p.o + 1; if (p.n >= 0) M.j = p.n + 1;
      if (k && l && l.b === M.N - 1 && l.k === k) l.b = M.N; else if (k) M.sp.push({ a: M.N, b: M.N, k }); put();
    }
    M.i = h.a + h.na; M.j = h.b + h.nb;
  }
  while (M.i < S.O.length || M.j < S.N.length) { if (M.i < S.O.length) M.i++; if (M.j < S.N.length) M.j++; put(); }
  return M.done = true;
}
function lhMapKind(S, P, p, fo, fn) {                                                        // the colour of a pair, as lhMarks gives it to the code; 0: none. fo, fn: the line is met for the first time: in a stretch broken into other lines it may be in several pairs, its mark counts once
  if (P.flow) {
    const ink = (v, own) => v === true ? own : !Array.isArray(v) ? 0 : v.length ? v.reduce((q, w) => q | (w[2] ? own : 2), 0) : 2, c = (fo ? ink(P.mo.get(p.o), 4) : 0) | (fn ? ink(P.mn.get(p.n), 1) : 0);   // 1: green, 2: amber, 4: red
    return c === 0 ? 0 : c === 1 ? LM_ADD : c === 4 ? LM_DEL : LM_CHG;
  }
  if (p.o < 0) return LM_ADD; if (p.n < 0) return LM_DEL; const a = S.O[p.o], b = S.N[p.n]; if (a.length > LH_LONG || b.length > LH_LONG) return LM_CHG; if (a === b) return 0;
  const x = lhTok(a), y = lhTok(b); return x.length === y.length && x.every((t, k) => t.t === y[k].t) ? 0 : LM_CHG;
}
function lhMapShow(S) {                                                                      // another commit, another size; S null: no map
  lhMapStop(); lhm.S = S; lhm.key = ''; $('lhMap').hidden = !S; if (S) lhMapCount();
}
function lhMapCount() { lhm.want = lhm.S.map && lhm.S.map.done || lhMapRows(lhm.S) ? 0 : requestAnimationFrame(lhMapCount); lhMapDraw(); }
function lhMapStop() { cancelAnimationFrame(lhm.want); lhm.want = 0; }

function lhMapSel(S) {                                                                       // the row in the middle of the lines selected in «стало»; none there: in «было»
  const [A, a, b] = S.n1 > S.n0 ? [S.map.pn, S.n0, S.n1] : [S.map.po, S.o0, S.o1];
  const first = x => { let l = 0, r = A.length - 1; while (l < r) { const m = (l + r) >> 1; if (A[m] < x) l = m + 1; else r = m; } return l; };
  return (first(a) + first(b - 1)) / 2;
}

// ---- the picture: drawn again only when other rows are on the screen; till all is counted the thread alone
function lhMapDraw() {
  const S = lhm.S; if (!lhOn || !S) return; const M = S.map, H = innerHeight, q = Math.min(2, devicePixelRatio || 1); let va = -1, vb = -1;
  if (M.done) {                                                                              // the rows seen in «стало», with the pointer on «было» — in it
    const old = lhs.w.length > 1 && lhs.ly.classList.contains('lh-f'), P = lhs.w[old ? 0 : lhs.w.length - 1], A = old ? M.po : M.pn, top = -lhTop(P) / P.lh;
    const inv = y => { let a = 0, b = M.N - 1; while (a < b) { const m = (a + b + 1) >> 1; if (A[m] <= y) a = m; else b = m - 1; } return a; }; va = inv(Math.max(0, top + .9)); vb = inv(top + P.h / P.lh - 1.9);
  }
  const key = [va, vb, H, q].join(); if (key === lhm.key) return; lhm.key = key;
  const box = $('lhMap'), c = box.firstElementChild, g = c.getContext('2d'), y0 = H * LM_TOP, h = H * LM_HIGH, left = LM_X - LM_W / 2 - 1, top = Math.floor(y0), cx = Math.floor(Math.min(left, LM_X - LM_DOT - LM_GLOW) * q) / q, cw = left + LM_W - cx, cy = Math.floor((y0 - LM_PAD) * q) / q, geo = H + ',' + q;
  if (geo !== lhm.geo) {                                                                     // the canvas begins on a whole dot of the screen, else the thread is blurred
    lhm.geo = geo; box.style.cssText = `left:${left}px;top:${top}px;width:${LM_W}px;height:${Math.ceil(y0 + h) - top}px`; c.width = Math.round(cw * q); c.height = Math.ceil((h + LM_PAD * 2) * q);
    c.style.cssText = `left:${cx - left}px;top:${cy - top}px;width:${c.width / q}px;height:${c.height / q}px`;
  }
  g.setTransform(q, 0, 0, q, -cx * q, -cy * q); g.clearRect(cx, cy, c.width / q, c.height / q); g.lineCap = 'round';
  const line = (a, b, w, ink, x = LM_X) => { g.strokeStyle = ink; g.lineWidth = w; g.beginPath(); g.moveTo(x, a); g.lineTo(x, b); g.stroke(); };
  const fade = (a, b, col, o, s) => { const G = g.createLinearGradient(0, a, 0, b); for (const [k, v] of [[0, 0], [s, o], [1 - s, o], [1, 0]]) G.addColorStop(k, `rgba(${col},${v})`); return G; };
  line(y0, y0 + h, 1, fade(y0, y0 + h, LM_DIM, .30, .06)); if (!M.done) return;
  const Y = k => y0 + (k + .5) / M.N * h, a = Y(va) - 6, b = Y(vb) + 6; line(a, b, 1.6, fade(a, b, LM_LIT, .95, .25));
  const lit = m => .62 + .38 * lhClamp(0, 1, Math.min(m - va + 3, vb - m + 3) / 3);           // brighter on the screen
  const glow = (x, y, r, al, ink) => {
    const G = g.createRadialGradient(x, y, 0, x, y, r); G.addColorStop(0, `rgba(${ink},${al})`); G.addColorStop(1, `rgba(${ink},0)`); g.fillStyle = G; g.fillRect(x - r, y - r, r * 2, r * 2);
  };
  const m = lhMapSel(S), x = LM_X - LM_DOT, y = Y(m), o = lit(m);                              // the dot first: its light reaches the thread, the beads lie over it
  glow(x, y, LM_GLOW, .7 * o, LM_INK[LM_CHG]); line(y, y + .01, 6, `rgba(${LM_INK[LM_CHG]},${o})`, x); g.fillStyle = '#fff'; g.beginPath(); g.arc(x, y, 1.7, 0, 7); g.fill();
  for (const s of M.sp) {
    const a = Y(s.a), b = Y(s.b), o = lit((s.a + s.b) / 2), ink = LM_INK[s.k]; glow(LM_X, (a + b) / 2, 10, .34 * o, ink); line(a, b + .01, 4, `rgba(${ink},${o})`);
  }
}

// ---- the mouse: the place under it, within 5 px of a bead its middle, goes to .44 of the height of both windows, as smoothly as the wheel goes
function lhMapTo(m) {                                                                        // m: the row, a part of one too
  const M = lhm.S && lhm.S.map; if (!M || !M.done) return; m = lhClamp(0, M.N - 1, m); const k = Math.floor(m), P = lhs.w[lhs.w.length - 1], at = A => A[k] + (A[Math.min(M.N - 1, k + 1)] - A[k]) * (m - k), n = at(M.pn) - P.at;
  for (const Q of lhs.w) Q.dt = Q.old ? at(M.po) - Q.at - n : 0; lhRoll(n * P.lh - lhs.to);      // dt first: lhRoll takes its limits from it
}
function lhMapAt(y) {
  const M = lhm.S && lhm.S.map; if (!M || !M.done) return; const h = innerHeight * LM_HIGH, m = (y - innerHeight * LM_TOP) / h * M.N - .5; let to = m, near = 5 / h * M.N;
  for (const s of M.sp) { const d = m < s.a ? s.a - m : m > s.b ? m - s.b : 0; if (d < near) { near = d; to = (s.a + s.b) / 2; } } lhMapTo(to);
}
$('lhMap').addEventListener('pointerdown', e => { if (!lhOn || e.button) return; e.currentTarget.setPointerCapture(e.pointerId); lhMapAt(e.clientY); });
$('lhMap').addEventListener('pointermove', e => { if (lhOn && e.currentTarget.hasPointerCapture(e.pointerId)) lhMapAt(e.clientY); });   // closed with the button held: the windows that go out stay where they are
