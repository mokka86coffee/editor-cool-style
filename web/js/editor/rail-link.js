'use strict';
// ---- the thread from the tree (rail-fan.js) to the code and the oval ----
// #rcWay in #rail: an svg of four strands and two sparks. #rcOval in .ed-in: a ready picture (dgOvalArt, diag-ring.js), it rides with the code by itself. Both are
// placed by rcLink alone, in a frame of its own; everything else only puts them out with one class (rcHush) and lets the timer bring them back when it has been quiet
// for STILL ms, so there is never a jump: a scroll puts out the thread, another function both. Neither the key nor the scroll reads the layout. They are seen
// only while the tree is shown. Nothing runs at rest: the sparks and the drawing of the strands are finite. A while after they came both go dim (rcFade); the mouse on a name of the
// tree calls the light, the thread and the oval to that function (RC.hov), bright as long as it is there. All of it is of the view RP_TREE (rail-panel.js): under another one rcHush and rcSync do nothing, rcQuit has put the rest out.
const RL = { STILL: 100, N: 4, doc: null, s: -1, a: -1, starts: null, lh: 0, chw: 0, fold: 0, acc: '', way: false, oval: false, why: 0, last: 0, tm: 0, raf: 0, links: 0, src: '', hot: false, dims: [] };   // s: the function they go to, a: its line; why: how they come back: 0 as they were, 1 with the sparks, 2 drawn anew; links: the countings, for the tests; hot: the mouse is on the name; dims: the two animations of the brightness
rpEl.insertAdjacentHTML('beforeend', '<div id="rcWay" aria-hidden="true"><svg id="railLink" width="1" height="1"><defs><linearGradient id="rcInk" gradientUnits="userSpaceOnUse"><stop stop-color="currentColor" stop-opacity=".55"/><stop offset="1" stop-color="currentColor" stop-opacity=".75"/></linearGradient></defs>'
  + '<path pathLength="1"/>'.repeat(RL.N) + '</svg><i class="rc-sp"></i><i class="rc-sp"></i></div>');
hl.insertAdjacentHTML('afterend', '<div id="rcOval" aria-hidden="true"><img alt="" decoding="sync" draggable="false"></div>');
const rcWay = rpEl.lastChild, rcOval = $('rcOval'), rcOvalImg = rcOval.firstChild, rcInk = rcWay.querySelector('#rcInk'), rcStrands = [...rcWay.querySelectorAll('path')], rcSparks = [...rcWay.querySelectorAll('.rc-sp')];
function rcShow(way, oval) { if (way !== RL.way) rcWay.classList.toggle('on', RL.way = way); if (oval !== RL.oval) rcOval.classList.toggle('on', RL.oval = oval); }
function rcHush(why, both) {                                                                  // out now, back when it is quiet
  if (!RP.shown || rpView !== RP_TREE) return; RL.why = Math.max(RL.why, why); rcShow(false, RL.oval && !both);
  RL.last = performance.now(); if (!RL.tm) RL.tm = setTimeout(rcSettle, RL.STILL);
}
function rcQuit() { rcShow(false, false); clearTimeout(RL.tm); cancelAnimationFrame(RL.raf); RL.tm = RL.raf = RL.why = 0; RL.doc = null; RC.hov = -1; }   // at once and for good: another view
function rcSettle() { const left = RL.STILL - (performance.now() - RL.last); RL.tm = left > 2 ? setTimeout(rcSettle, left) : 0; if (!RL.tm) rcDue(); }
function rcDue() { if (!RL.raf) RL.raf = requestAnimationFrame(rcLink); }
function rcCol(o) {                                                                           // where the name stands in the line of the declaration: {x, w} px from the start of the line, or null
  const l = lineText(o.a, ta.value), W = o.name.match(/[\p{L}\p{N}_$]+/gu); if (!W) return null;
  const w = o.k === 'c' ? W[0] : W[W.length - 1], in1 = /[\p{L}\p{N}_$]/u;                      // a call block is named after the call; `Type.method` after the method
  for (let i = l.indexOf(w); i >= 0; i = l.indexOf(w, i + 1)) if (!(i && in1.test(l[i - 1])) && !in1.test(l[i + w.length] || '')) { const x = colX(l, i); return { x, w: colX(l, i + w.length) - x }; }
  return null;
}
function rcLink() {                                                                           // in a frame: first all the reads, then the writes
  RL.raf = 0; if (RL.tm) return; const o = RP.shown && RP.list && RP.list[RL.s], c = o && rcCol(o), row = c && hl.firstElementChild;
  if (o && !c && RAIL.t) return;                                                              // the name is being typed: the list with the new one comes with the parse
  const why = RL.why, was = why ? rcBright() : 0; RL.why = 0; RL.links++; if (!row) return rcShow(false, false);
  const h = row.getBoundingClientRect(), f = edBody.getBoundingClientRect(), r = rpEl.getBoundingClientRect(), q = RP.rows[RL.s].lastChild.getBoundingClientRect(), top = stick.hidden ? f.top : stick.getBoundingClientRect().bottom;
  const at = rowOf(o.a), x = h.left + c.x, y = h.top + (at - hlTop + .5) * LH, seen = lineOf(at) === o.a && y > top && y < f.bottom - LH / 2 && x > Math.max(f.left - 1, r.right - 12 + RP.over) && x < f.right;   // a function in a folded block has no name on the screen (fold.js); the pinned headers cover the lines under them, the tree the start of the lines (the whole window)
  if (!seen) return rcShow(false, false);
  const A = [q.right + 8 - r.left, (q.top + q.bottom) / 2 - r.top], Z = [x - 17 - r.left, y - r.top], way = A[1] > RP.TOP && A[1] < RP.TOP + rpList.clientHeight;   // from the end of the line number; the name scrolled out of the list: the oval only; its height is read: the observer of RP.h may come after this frame
  const hue = SC().light && !edInv() ? LT.acc.join() : edInv() ? RC.acc.split(',').map(v => Math.round(v / 1.3)).join() : RC.acc, art = (DG_ART.rgb['rc' + hue] = hue, dgOvalArt(c.w, 'rc' + hue)), m = Math.max(A[0] + 24, h.left - 34 - r.left), n = v => v.toFixed(1);   // hue: the accent; #ed of a light scene is brightened by 1.3 before the inversion (own.css), so darker by as much
  if (art.src !== RL.src) { rcOvalImg.src = RL.src = art.src; rcOvalImg.width = art.w; rcOvalImg.height = art.h; }
  rcOval.style.transform = `translate(${n(c.x + c.w / 2 - art.w / 2)}px,${n((at + .5) * LH - art.h / 2)}px)`;
  if (way) {
    const P = rcStrands.map((e, i) => [[A[0], A[1] + (i - 1.5) * 1.6], [m, A[1] + Math.sin(3 + i) * 5], [m - 6, Z[1] + Math.sin(2.4 + i * 2) * 6], [Z[0], Z[1] + (i - 1.5) * 1.8]]);   // the sample's strands, as they stand
    rcWay.style.color = `rgb(${RC.acc})`; for (const [k, v] of [['x1', A[0]], ['y1', A[1]], ['x2', Z[0]], ['y2', Z[1]]]) rcInk.setAttribute(k, n(v));
    P.forEach((p, i) => rcStrands[i].setAttribute('d', 'M' + p.map(q => q.map(n).join(' ')).join(' ').replace(/^(\S+ \S+) /, '$1C')));
    if (why === 2 && !still) rcStrands.forEach((e, i) => e.animate([{ strokeDasharray: '1 1', strokeDashoffset: 1 }, { strokeDasharray: '1 1', strokeDashoffset: 0 }], { duration: 650, delay: i * 26, easing: 'cubic-bezier(.2,.7,.3,1)', fill: 'backwards' }));
    if (why) { RL.hot = RC.hov >= 0; rcRun(P[0]); }
  }
  if (why) rcFade(was);
  rcShow(way, true);
}
const rcBright = () => +getComputedStyle(rcOvalImg).opacity;
function rcFade(was) {                                                                         // from the brightness they have: bright, and under the mouse they stay so; else dim after a while
  const hot = RL.hot = RC.hov >= 0; for (const a of RL.dims) a.cancel(); RL.dims = [];
  rcWay.classList.toggle('hot', hot); rcOval.classList.toggle('hot', hot); if (still) return;
  const to = hot ? [[{ opacity: was }, { opacity: 1 }], 200] : [[{ opacity: was }, { opacity: 1, offset: .08 }, { opacity: 1, offset: .62 }, { opacity: .16 }], 2400];
  RL.dims = [rcWay.firstChild, rcOvalImg].map(e => e.animate(to[0], to[1]));
}
function rcHover(i) {                                                                         // the mouse has come to a name of the tree or left it
  if (i === RC.hov) return; RC.hov = i; if (!RP.shown || RC.builds !== RP.builds) return;
  rcDraw();
  if (rcSel() === RL.s && !RL.tm) rcFade(rcBright()); else rcLinkSync(false);
}
function rcRun(p) {                                                                           // the two sparks go along the first strand, once
  if (!fxOn()) return; const at = u => [0, 1].map(k => { const v = 1 - u; return v * v * v * p[0][k] + 3 * v * v * u * p[1][k] + 3 * v * u * u * p[2][k] + u * u * u * p[3][k]; });
  const keys = Array.from({ length: 13 }, (_, i) => { const [x, y] = at(i / 12); return { transform: `translate(${x.toFixed(1)}px,${y.toFixed(1)}px)`, opacity: .85 * Math.sin(Math.PI * i / 12) }; });
  rcSparks.forEach((e, i) => { for (const a of e.getAnimations()) a.cancel(); e.animate(keys, { duration: RL.hot ? 3100 : 1900, delay: 100 + i * 400 }); });
}
function rcLinkSync(built) {                                                                  // after each draw(), by comparisons: another function, or its place in the text or on the screen
  const s = rcSel(), o = RP.list[s];
  if (cur !== RL.doc || s !== RL.s) { RL.doc = cur; RL.s = s; rcHush(2, true); }
  else if (o && (built || RC.acc !== RL.acc || o.a !== RL.a || LH !== RL.lh || CHW !== RL.chw || FOLD.ver !== RL.fold || starts !== RL.starts && RAIL.ln === o.a)) rcDue();
  RL.acc = RC.acc; RL.a = o ? o.a : -1; RL.starts = starts; RL.lh = LH; RL.chw = CHW; RL.fold = FOLD.ver;
}
edBody.addEventListener('scroll', () => rcHush(1, false), { passive: true });
rpList.addEventListener('scroll', () => rcHush(1, false), { passive: true });
rpRows.addEventListener('mouseover', e => { const r = e.target.closest('.rp-it'); rcHover(r ? +r.dataset.i : -1); });
rpRows.addEventListener('mouseout', e => { if (!e.relatedTarget || !e.relatedTarget.closest || !e.relatedTarget.closest('.rp-it')) rcHover(-1); });
new ResizeObserver(() => rcHush(0, false)).observe(edBody); addEventListener('resize', () => rcHush(0, false));   // the oval stays with its word
function rcSync() {                                                                           // after each draw(), after rpSync: comparisons, no reading of the layout
  if (rpView !== RP_TREE) return;
  if (!RP.shown) {                                                                            // the show is over: the oval goes with it, the canvas is let go when the box has left the document
    rcShow(false, false); RL.doc = null; RC.hov = -1; if (RC.builds >= 0 && !rpEl.isConnected) rcDrop(); return;
  }
  if (!RC.vh) return;                                                                         // the first size comes from the observer below, before this frame is painted
  const built = RC.builds !== RP.builds; if (built) rcBuilt(); rcDraw(); rcLinkSync(built);
}
new ResizeObserver(([e]) => { const h = Math.ceil(e.contentRect.height); if (h) RC.vh = h; rcSync(); }).observe(rpList);
drawAfter.push(rcSync);
