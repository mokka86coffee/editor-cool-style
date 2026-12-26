'use strict';
// ---- a theme with an object of its own in place of the beacon's ring (SC().own, scenes.js): the object's canvas, its answer to a save, the name and the buttons beside it ----
// Nothing here runs by itself: ownFit and ownPlace come from build(), ownTick from drawFrame in the frames of the shader, ownSaved from save() in docs.js.
const ownC = $('own'), ownG = ownC.getContext('2d');
let ownNow = null, ownAt = -1e9, ownT = 0, ownBox = [0, 0, 0, 0];               // the description the canvas was made for; the time of the save, s; the last drawn frame, s; left, top, width, height
// seconds since the save, -1 when it is over
function ownSv(t) { const a = t - ownAt; return a >= 0 && a < 20 ? a : -1; }
function ownFit() {                                                          // a box round the beacon's point; 0 × 0 where there is no object
  const S = SC(); if (ownNow && ownNow.drop) ownNow.drop(); if (ownNow !== S) { ownAt = -1e9; ownGlFree(); picsFor(S.pics || ''); }   // the pictures come with the theme and go with it (pics.js)
  ownNow = S; ownT = 0;
  if (!S.own || !S.box) { ownC.width = ownC.height = 0; return; }
  const s = Math.ceil(S.box * RAD / 4) * 4, b = S.box; let x = Math.round(bx - s / 2), y = Math.round(by - s / 2), w = s, h = s;
  if (Array.isArray(b)) { x = Math.max(0, Math.floor(bx - b[0] * RAD)); y = Math.max(0, Math.floor(by - b[1] * RAD)); w = Math.min(W, Math.ceil(bx + b[2] * RAD)) - x; h = Math.min(H, Math.ceil(by + b[3] * RAD)) - y; }
  const k = Math.min(DPR, Math.sqrt((S.px || Infinity) / (w * h))); ownBox = [x, y, w, h];
  Object.assign(ownC.style, { left: x + 'px', top: y + 'px', width: w + 'px', height: h + 'px' });
  ownC.width = Math.round(w * k); ownC.height = Math.round(h * k); ownG.setTransform(k, 0, 0, k, -x * k, -y * k);
}
// the second canvas, WebGL, of an object the video card draws (dust.js): not in the page, its picture is copied on #own. One at a time, made in the first frame, let go with the theme;
// setup(g) builds what the card holds and gives its uniforms, again after a lost context, which is waited for on the same canvas. No context at all: one try, the next after the page's
// own picture comes back or a change of the theme. The answer: { c, g, u } in the size of #own, or null when there is nothing to draw with now
let ownGl = null;
function ownGlFor(attrs, setup) {
  if (!ownGl) {
    const c = document.createElement('canvas'), g = c.getContext('webgl', attrs), o = ownGl = { c, g, u: null }; if (!g) return null;
    c.addEventListener('webglcontextlost', e => { if (ownGl === o) e.preventDefault(); });   // without it the browser never gives it back
    c.addEventListener('webglcontextrestored', () => { if (ownGl !== o) return; o.u = setup(g); if (still) drawFrame(performance.now()); });
    if (!g.isContextLost()) o.u = setup(g);
  }
  const { c, g, u } = ownGl; if (!u || g.isContextLost()) return null;
  if (c.width !== ownC.width || c.height !== ownC.height) { c.width = ownC.width; c.height = ownC.height; }
  return ownGl;
}
function ownGlFree() { const x = ownGl && ownGl.g && ownGl.g.getExtension('WEBGL_lose_context'); ownGl = null; if (x) x.loseContext(); }
$('gl').addEventListener('webglcontextrestored', () => { if (ownGl && !ownGl.g) ownGl = null; }, true);   // true: before the handler of scenes.js, which draws a frame
function ownTick(t) {
  const S = SC(); if (!S.draw || !ownC.width) return;
  const dt = ownT ? Math.min(.1, Math.max(0, t - ownT)) : 0; ownT = t;
  ownG.clearRect(ownBox[0], ownBox[1], ownBox[2], ownBox[3]); S.draw(ownG, t, dt, ownSv(t));
}
function ownSaved() { const S = SC(), t = performance.now() / 1000; if (!S.own) return; if (S.saved) S.saved(ownSv(t)); ownAt = t; if (still) drawFrame(performance.now()); else kick(); }
// the name to the right of the object and GIT, COMMIT in one row under it; ЗАПРОСЫ ends the row where there is room for it, else it stands under GIT, so it
// never moves or narrows the two. GIT gives way when the row is too wide; where there is no room
// for it at all the answer is false, and placeTag (stage.js) puts them where the other themes have them
function ownPlace() {
  const S = SC(), root = document.documentElement, tag = $('tag'), gm = $('gitBtn'), cb = $('cmBtn'), rq = $('rqBtn'), x = bx + (S.tagX || 0) * RAD, y = by + RAD * .1;
  const max = S.own && !narrow ? W - 12 - x - 8 - cb.offsetWidth : 0;
  if (max < 90) { if ('ownRow' in root.dataset) { delete root.dataset.ownRow; tag.style.maxWidth = gm.style.maxWidth = ''; } return false; }
  root.dataset.ownRow = ''; tag.style.left = gm.style.left = x + 'px'; tag.style.top = y + 'px'; tag.style.maxWidth = W - 12 - x + 'px';
  gm.style.maxWidth = max + 'px'; cb.style.left = x + gm.offsetWidth + 8 + 'px'; gm.style.top = cb.style.top = y + 27 + 'px';
  const end = x + gm.offsetWidth + cb.offsetWidth + 16, fits = end + rq.offsetWidth <= W - 12; rq.style.left = (fits ? end : x) + 'px'; rq.style.top = y + (fits ? 27 : 65) + 'px';
  return true;
}
{ const ro = new ResizeObserver(() => { if (SC().own && W) placeTag(); }); ro.observe($('gitBtn')); ro.observe($('cmBtn')); ro.observe($('rqBtn')); }   // another branch, other counters: another width. Whether the row fits does not depend on the width of GIT, so placing never calls itself back and forth
