'use strict';
// ---- «камин»: what stands round the rim of the big disc like the hours of a clock (the functions, dial.js). Arithmetic alone: the disc is that of kmRim (paper.js), t is the angle of a radius to the left,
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
