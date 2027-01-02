'use strict';
// ---- «камин»: what stands round the rim of the big disc like the hours of a clock (the functions, dial.js; the errors, err-disc.js). Arithmetic alone: the disc is that of kmRim (paper.js), t is the angle of a radius to the left,
// up is more; the point k on it is k px from the centre of the disc. Loaded after paper.js ----
const kmRimT = y => { const [, cy, R] = kmRim(); return Math.asin(Math.max(-1, Math.min(1, (cy - y) / R))); };   // the radius that comes to the rim at the height y
const kmRimP = (t, k) => { const [cx, cy] = kmRim(); return [cx - Math.cos(t) * k, cy - Math.sin(t) * k]; };
// how long a row may be along the radius t, outwards from k: to the disc of the butterfly in its corner (89, 76, radius 55) and 12 more, to 21 from the left of the window, and not down to the row of the
// buttons (H − 62, radius 22). 8: half of the height of the letters. even: to the left of the window as far on every radius as on the level one, so that a turn does not change it
function kmRimRoom(t, k, even) {
  const [cx, cy] = kmRim(), c = Math.cos(t), s = Math.sin(t), dx = cx - 89, dy = cy - 76, by = Math.max(0, Math.abs(dx * s - dy * c) - 8), r = 55 + 12; let to = (cx - 21) / (even ? 1 : c);
  if (by < r) to = Math.min(to, dx * c + dy * s - Math.sqrt(r * r - by * by)); if (s < 0) to = Math.min(to, (H - 88 - 8 - cy) / -s);
  return Math.max(0, to - k);
}
// a list of rows round the rim, one place for each thing that stands there. Y, LOW: the height of its first row and how far over the end of the window its last may be; the rows go by STEP px of height or closer, all of them on the screen; closer than
// MIN they would not be read: then it is long, they go by MIN px along the rim and the wheel turns it, by one transform of the holder (hold, in the centre of the disc); only the rows on the screen and EDGE more at each end are in the document.
// win: the whole window with the holder in it; row(i): the node of a row; from(i): how far outside of the rim its text ends
const kmRimList = o => ({ LOW: 150, STEP: 42, MIN: 18, EDGE: 4, n: 0, step: 0, da: 0, t0: 0, t1: 0, turn: 0, max: 0, long: false, rows: new Map(), win: null, hold: null, ...o });   // step: px between the rows; da: the angle between those of a long list; t0, t1: the radii of its first and last place; turn: how far it is turned, max: how far it can be; rows: those in the document, by number
const kmRimAng = (S, i) => S.long ? S.t0 - i * S.da : kmRimT(S.Y + i * S.step);               // the angle of a row in the holder
const kmRimPut = (S, i) => `rotate(${kmRimAng(S, i).toFixed(5)}rad) translateX(${(22 - kmRim()[2]).toFixed(2)}px)`;   // its right end is R − 22 from the centre
function kmRimFit(S, n) {                                                                     // n rows: once per list and per size of the window
  const [cx, cy, R] = kmRim(), low = H - S.LOW; S.n = n;
  S.step = Math.min(S.STEP, (low - S.Y) / Math.max(1, n - 1)); S.long = S.step < S.MIN; if (S.long) S.step = S.MIN;
  S.da = S.MIN / R; S.t0 = kmRimT(S.Y); S.t1 = kmRimT(low); S.max = S.long ? Math.max(0, (n - 1) * S.da - (S.t0 - S.t1)) : 0;
  S.hold.textContent = ''; S.rows.clear(); S.hold.style.left = cx + 'px'; S.hold.style.top = cy + 'px'; S.win.style.setProperty('--st', S.step + 'px');
  let cut = ''; if (S.long) {                                                                 // a wedge between two radii; the names melt in 26 px at each end of it. The clip also keeps the mouse off those outside
    const e = (S.MIN / 2 + 26) / R, m = 26 / R, a = 1.5 * Math.PI + S.t1 - e, b = 1.5 * Math.PI + S.t0 + e, p = t => kmRimP(t, cx * 2).map(v => v.toFixed(1) + 'px').join(' ');
    S.win.style.setProperty('--wedge', `conic-gradient(from 0rad at ${cx}px ${cy}px, transparent ${a}rad, #000 ${a + m}rad, #000 ${b - m}rad, transparent ${b}rad)`); cut = `polygon(${cx}px ${cy}px, ${p(S.t0 + e)}, ${p(S.t1 - e)})`;
  }
  S.win.classList.toggle('long', S.long); S.win.style.clipPath = cut; kmRimTurn(S, S.turn);
}
function kmRimTurn(S, a) {                                                                    // turned to a: one transform; the rows at the ends come and go
  S.turn = Math.max(0, Math.min(S.max, a)); const n = S.n, tr = S.turn ? `rotate(${S.turn.toFixed(5)}rad)` : ''; if (S.hold.style.transform !== tr) S.hold.style.transform = tr;
  const i0 = S.long ? Math.max(0, Math.ceil(S.turn / S.da) - S.EDGE) : 0, i1 = S.long ? Math.min(n - 1, Math.floor((S.turn + S.t0 - S.t1) / S.da) + S.EDGE) : n - 1;
  for (const [i, b] of S.rows) if (i < i0 || i > i1) { b.remove(); S.rows.delete(i); }
  const add = []; for (let i = i0; i <= i1; i++) {
    let b = S.rows.get(i); if (!b) { add.push(b = S.row(i)); S.rows.set(i, b); }
    const room = Math.floor(kmRimRoom(kmRimAng(S, i) + S.turn, kmRim()[2] + S.from(i), S.long) / 8) * 8; if (b._room !== room) b.style.setProperty('--room', (b._room = room) + 'px');   // by steps of 8: a turn writes it only near the butterfly and the buttons
  }
  if (add.length) S.hold.append(...add);
}
function kmRimTo(S, i) { if (!S.long || i < 0) return; const a = i * S.da, far = a - (S.t0 - S.t1); if (S.turn > a) kmRimTurn(S, a); else if (S.turn < far) kmRimTurn(S, far); }   // the row i is out of sight: turned to it
const kmRimSeen = (S, t) => !S.long || t < S.t0 + S.da && t > S.t1 - S.da;                     // t: the angle with the turn
function kmRimWheel(S, e) {                                                                   // over a long list: on a row or beside it, left of the rim; what lies over it keeps its own wheel. true: turned
  if (e.ctrlKey || e.metaKey || e.shiftKey || Math.abs(e.deltaX) > Math.abs(e.deltaY)) return;
  const [cx, cy, R] = kmRim(); if (Math.hypot(e.clientX - cx, e.clientY - cy) < R - 22 || e.clientX > cx) return;
  if (!e.target.closest('#kmDial, #dgShow, #ed')) { let c = e.target; while (c && c.parentNode !== kmFly.parentNode) c = c.parentElement; if (c && (+getComputedStyle(c).zIndex || 0) >= 6) return; }
  e.preventDefault(); e.stopPropagation(); kmRimTurn(S, S.turn + e.deltaY * (e.deltaMode === 1 ? S.MIN : 1) / R); return true;
}
function kmCodeX() { let x = 16; for (let e = hl; e; e = e.offsetParent) x += e.offsetLeft; return x; }   // the left edge of the code, without the transforms: the sheet may still be on its way back from the tree of files (tree.css)
