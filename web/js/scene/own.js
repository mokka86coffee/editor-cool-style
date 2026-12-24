'use strict';
// ---- a theme with an object of its own in place of the beacon's ring (SC().own, scenes.js): the object's canvas, its answer to a save, the name and the buttons beside it ----
// Nothing here runs by itself: ownFit and ownPlace come from build(), ownTick from drawFrame in the frames of the shader, ownSaved from save() in docs.js.
const ownC = $('own'), ownG = ownC.getContext('2d');
let ownNow = null, ownAt = -1e9, ownT = 0, ownBox = [0, 0, 0];               // the description the canvas was made for; the time of the save, s; the last drawn frame, s; left, top, side
// seconds since the save, -1 when it is over
function ownSv(t) { const a = t - ownAt; return a >= 0 && a < 20 ? a : -1; }
function ownFit() {                                                          // a box round the beacon's point; 0 × 0 where there is no object
  const S = SC(); if (ownNow && ownNow.drop) ownNow.drop(); if (ownNow !== S) ownAt = -1e9;
  ownNow = S; ownT = 0;
  if (!S.own || !S.box) { ownC.width = ownC.height = 0; return; }
  const s = Math.ceil(S.box * RAD / 4) * 4, x = Math.round(bx - s / 2), y = Math.round(by - s / 2); ownBox = [x, y, s];
  Object.assign(ownC.style, { left: x + 'px', top: y + 'px', width: s + 'px', height: s + 'px' });
  ownC.width = ownC.height = Math.round(s * DPR); ownG.setTransform(DPR, 0, 0, DPR, -x * DPR, -y * DPR);
}
function ownTick(t) {
  const S = SC(); if (!S.draw || !ownC.width) return;
  const dt = ownT ? Math.min(.1, Math.max(0, t - ownT)) : 0; ownT = t;
  ownG.clearRect(ownBox[0], ownBox[1], ownBox[2], ownBox[2]); S.draw(ownG, t, dt, ownSv(t));
}
function ownSaved() { if (!SC().own) return; ownAt = performance.now() / 1000; if (still) drawFrame(performance.now()); else kick(); }
// the name to the right of the object and GIT, COMMIT in one row under it. GIT gives way when the row is too wide; where there is no room
// for it at all the answer is false, and placeTag (stage.js) puts them where the other themes have them
function ownPlace() {
  const S = SC(), root = document.documentElement, tag = $('tag'), gm = $('gitBtn'), cb = $('cmBtn'), x = bx + (S.tagX || 0) * RAD, y = by + RAD * .1;
  const max = S.own && !narrow ? W - 12 - x - 8 - cb.offsetWidth : 0;
  if (max < 90) { if ('ownRow' in root.dataset) { delete root.dataset.ownRow; tag.style.maxWidth = gm.style.maxWidth = ''; } return false; }
  root.dataset.ownRow = ''; tag.style.left = gm.style.left = x + 'px'; tag.style.top = y + 'px'; tag.style.maxWidth = W - 12 - x + 'px';
  gm.style.maxWidth = max + 'px'; cb.style.left = x + gm.offsetWidth + 8 + 'px'; gm.style.top = cb.style.top = y + 27 + 'px';
  return true;
}
{ const ro = new ResizeObserver(() => { if (SC().own && W) placeTag(); }); ro.observe($('gitBtn')); ro.observe($('cmBtn')); }   // another branch, other counters: another width. Whether the row fits does not depend on the width of GIT, so placing never calls itself back and forth
