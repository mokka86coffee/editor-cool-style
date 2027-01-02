'use strict';
// ---- the functions of the file in «камин»: a dial round the rim of the big disc. A view for rail-panel.js (KM_DIAL): what is in the list, when it is seen, the key and the current one are there ----
// A row is a button: the number of the line, the name, a lens on the rim; that of the current one stands open. Its place is one transform: turned by its angle round the centre of the disc (#kmDialH stands there).
// The rows stand by 42 px of height or closer, all of them on the screen, as in the mock-up; closer than 18 they would not be read: then they go by 18 px along the rim and the wheel turns the dial, by one
// transform of the holder; only the rows on the screen and 4 more at each end are in the document (KM_D.rows). A name too long for its radius ends in «…» (kmRimRoom): the wings and the buttons are never covered.
// The thread (#kmThread) goes from the lens to the line of the function: after each draw(), by numbers alone, and nothing is written when its ends are the same. To another lens it flows in frames of its own, which stop.
// kmGlide: the smooth way of the code to a line. At rest no frame and no timer. Loaded after rail-link.js and rim.js ----
// The left edge of the code (x1) is counted without the transforms: the sheet may still be on its way back from the tree of files (tree.css).
const KM_D = { Y: 172, LOW: 150, STEP: 42, MIN: 18, EDGE: 4, AT: .26, PALE: .42, step: 0, da: 0, t0: 0, t1: 0, turn: 0, max: 0, long: false, rows: new Map(), x1: 0, held: false };   // step: px between the rows; da: the angle between the rows of a long list; t0, t1: the radii of its first and last place; turn: how far it is turned, max: how far it can be; rows: those in the document, by number; x1: the left edge of the code
const kmDial = document.createElement('div'); kmDial.id = 'kmDial'; kmDial.hidden = true; kmDial.setAttribute('role', 'navigation'); kmDial.setAttribute('aria-label', 'Функции файла');
kmDial.innerHTML = '<div id="kmDialW"><div id="kmDialH"></div></div><svg id="kmThread" aria-hidden="true"><defs><linearGradient id="kmTh" gradientUnits="userSpaceOnUse" y1="0" y2="0"><stop/><stop offset=".22"/><stop offset="1"/></linearGradient></defs>' + '<path/>'.repeat(6) + '<path class="tip"/></svg>';
$('rpGlow').after(kmDial);
const kmDialW = kmDial.firstChild, kmDialH = kmDialW.firstChild, kmThread = kmDial.lastChild, kmThL = [...kmThread.querySelectorAll('path')], kmThG = kmThread.querySelector('linearGradient');

// ---- the rows ----
const kmDialT = i => KM_D.long ? KM_D.t0 - i * KM_D.da : kmRimT(KM_D.Y + i * KM_D.step);      // the angle of a row in the holder
function kmDialBuild() {                                                                      // once per new list and per size of the window; the holder is filled by kmDialTurn
  const n = RAIL.list.length, [cx, cy, R] = kmRim(), low = H - KM_D.LOW; RP.list = RAIL.list; RP.rows = Array(n); RP.cur = -2; RP.builds++;
  KM_D.step = Math.min(KM_D.STEP, (low - KM_D.Y) / Math.max(1, n - 1)); KM_D.long = KM_D.step < KM_D.MIN; if (KM_D.long) KM_D.step = KM_D.MIN;
  KM_D.da = KM_D.MIN / R; KM_D.t0 = kmRimT(KM_D.Y); KM_D.t1 = kmRimT(low); KM_D.max = KM_D.long ? Math.max(0, (n - 1) * KM_D.da - (KM_D.t0 - KM_D.t1)) : 0;
  kmDialH.textContent = ''; KM_D.rows.clear(); kmDialH.style.left = cx + 'px'; kmDialH.style.top = cy + 'px'; kmDial.style.setProperty('--st', KM_D.step + 'px');
  let cut = ''; if (KM_D.long) {                                                              // a wedge between two radii; the names melt in 26 px at each end of it. The clip also keeps the mouse off those outside
    const e = (KM_D.MIN / 2 + 26) / R, m = 26 / R, a = 1.5 * Math.PI + KM_D.t1 - e, b = 1.5 * Math.PI + KM_D.t0 + e, p = t => kmRimP(t, cx * 2).map(v => v.toFixed(1) + 'px').join(' ');
    kmDialW.style.setProperty('--wedge', `conic-gradient(from 0rad at ${cx}px ${cy}px, transparent ${a}rad, #000 ${a + m}rad, #000 ${b - m}rad, transparent ${b}rad)`); cut = `polygon(${cx}px ${cy}px, ${p(KM_D.t0 + e)}, ${p(KM_D.t1 - e)})`;
  }
  kmDialW.classList.toggle('long', KM_D.long); kmDialW.style.clipPath = cut; KM_D.x1 = 16; for (let e = hl; e; e = e.offsetParent) KM_D.x1 += e.offsetLeft; kmDialTurn(KM_D.turn);
}
function kmDialRow(i) {
  const o = RP.list[i], b = document.createElement('button'), t = kmDialT(i), R = kmRim()[2]; b.type = 'button'; b.tabIndex = -1; b.dataset.i = i; b.className = 'd' + Math.min(2, o.d) + (i === RP.cur ? ' cur' : ''); b.title = o.name;
  b.innerHTML = `<u>${o.a + 1}</u><b>${esc(o.name)}</b><i></i>`; b.style.transform = `rotate(${t.toFixed(5)}rad) translateX(${(22 - R).toFixed(2)}px)`; return b;
}
function kmDialTurn(a) {                                                                      // turned to a: one transform; the rows at the ends come and go
  KM_D.turn = Math.max(0, Math.min(KM_D.max, a)); const n = RP.list.length, tr = KM_D.turn ? `rotate(${KM_D.turn.toFixed(5)}rad)` : ''; if (kmDialH.style.transform !== tr) kmDialH.style.transform = tr;
  const i0 = KM_D.long ? Math.max(0, Math.ceil(KM_D.turn / KM_D.da) - KM_D.EDGE) : 0, i1 = KM_D.long ? Math.min(n - 1, Math.floor((KM_D.turn + KM_D.t0 - KM_D.t1) / KM_D.da) + KM_D.EDGE) : n - 1;
  for (const [i, b] of KM_D.rows) if (i < i0 || i > i1) { b.remove(); KM_D.rows.delete(i); }
  const add = []; for (let i = i0; i <= i1; i++) {
    let b = KM_D.rows.get(i); if (!b) { add.push(b = kmDialRow(i)); KM_D.rows.set(i, b); }
    const room = Math.floor(kmRimRoom(kmDialT(i) + KM_D.turn, kmRim()[2] + (RP.list[i].d > 1 ? 74 : 44), KM_D.long) / 8) * 8; if (b._room !== room) b.style.setProperty('--room', (b._room = room) + 'px');   // by steps of 8: a turn writes it only near the butterfly and the buttons
  }
  if (add.length) kmDialH.append(...add);
}
function kmDialNums() { RP.list = RAIL.list; for (const [i, b] of KM_D.rows) { const u = b.firstChild, t = String(RP.list[i].a + 1); if (u.textContent !== t) u.textContent = t; } }   // the same functions, other lines
function kmDialMark() {                                                                       // another current one: two classes; out of sight, the dial turns to it
  const c = RP.cur, was = kmDialH.querySelector('.cur'); if (was) was.classList.remove('cur');
  if (KM_D.long && c >= 0) { const a = c * KM_D.da, far = a - (KM_D.t0 - KM_D.t1); if (KM_D.turn > a) kmDialTurn(a); else if (KM_D.turn < far) kmDialTurn(far); }
  const b = KM_D.rows.get(c); if (b) b.classList.add('cur'); kmDialDim();
}
function kmDialDim() {                                                                        // the code outside the current function goes pale; the edges go there only to another function of the same file (or when the dial opens)
  const o = RP.shown && rpView === KM_DIAL && RP.list && RP.list[RP.cur]; if (!o) return; const was = KM_D.dim, now = KM_D.dim = [RP.doc, RP.cur];
  if (was && was[0] === now[0] && was[1] === now[1]) { const d = kmDm.at; if (!d || d[0] !== o.a || d[1] !== o.b) kmDim(o.a, o.b, KM_D.PALE); } else kmDim(o.a, o.b, KM_D.PALE, !was || was[0] === now[0]);
}
function kmDialWheel(e) {                                                                     // over a long list: on a row or beside it, left of the rim; what lies over it keeps its own wheel
  if (e.ctrlKey || e.metaKey || e.shiftKey || Math.abs(e.deltaX) > Math.abs(e.deltaY)) return;
  const [cx, cy, R] = kmRim(); if (Math.hypot(e.clientX - cx, e.clientY - cy) < R - 22 || e.clientX > cx) return;
  if (!e.target.closest('#kmDial, #ed')) { let c = e.target; while (c && c.parentNode !== kmDial.parentNode) c = c.parentElement; if (c && (+getComputedStyle(c).zIndex || 0) >= 6) return; }
  e.preventDefault(); e.stopPropagation(); kmDialTurn(KM_D.turn + e.deltaY * (e.deltaMode === 1 ? KM_D.MIN : 1) / R); kmThRun(true);
}
function kmDialHold() { const on = RP.shown && KM_D.long; if (on === KM_D.held) return; KM_D.held = on; (on ? addEventListener : removeEventListener)('wheel', kmDialWheel, { capture: true, passive: false }); }
function kmDialDown() { kmDial.hidden = true; kmDialH.textContent = ''; KM_D.rows.clear(); RP.list = null; RP.key = ''; cancelAnimationFrame(kmTh.raf); kmTh.raf = 0; kmTh.on = false; KM_D.dim = null; kmDim(null); }   // at once, as in the mock-up
const KM_DIAL = {
  on: () => kmOn(), build: kmDialBuild, nums: kmDialNums, mark: kmDialMark, hold: kmDialHold, down: kmDialDown, free: kmDialDown, place() {}, size() {}, other: () => false, moved: () => false,   // another size: kmDialFit
  up() { kmDial.hidden = false; }, top() { kmDialTurn(0); },
  away: () => oc.on || !$('peek').hidden,                                                    // the tree of files and the search stand in the same place
};
rpViews.push(KM_DIAL);
// from kmFlyBuild: the window has another size, or the theme has come; from kmSync: a window of the left has opened or closed
function kmDialFit() { if (rpView !== KM_DIAL || !RP.shown) return; RP.list = null; RP.key = ''; rpSync(); kmThRun(true); }
function kmDialSync() { if (rpView === KM_DIAL && RAIL.mm) rpSync(); }
kmDialH.addEventListener('mousedown', e => e.preventDefault());                              // the focus stays in the code
kmDialH.addEventListener('click', e => { const b = e.target.closest('button'), o = b && RP.list && RP.list[+b.dataset.i]; if (o) kmGlide(o.a, KM_D.AT); });
kmDialH.addEventListener('wheel', e => { if (e.ctrlKey || KM_D.long) return; const u = e.deltaMode === 1 ? LH : 1; edBody.scrollTop += e.deltaY * u; edBody.scrollLeft += e.deltaX * u; }, { passive: true });   // a short list gives it to the code

// ---- the thread ----
const kmTh = { x: 0, y: 0, yl: 0, on: false, raf: 0, t: 0, key: '' };                        // x, y: its end at the lens, on the way to the current one; yl: that at the code
const KM_THR = [0, 1, 2, 3, 4, 5].map(q => [5, 7].map(b => { const v = Math.sin(q * 127.1 + b * 311.7 + 7.3) * 43758.5453; return (v - Math.floor(v) - .5) * 15; }));   // how far the strands part, as in the mock-up
function kmThRun(now) {                                                                       // now: with no way, the dial itself has moved
  if (rpView !== KM_DIAL || !RP.shown) return; const o = RP.list && RP.list[RP.cur], t = o ? kmDialT(RP.cur) + KM_D.turn : 0;
  const seen = !!o && (!KM_D.long || t < KM_D.t0 + KM_D.da && t > KM_D.t1 - KM_D.da), v = seen ? '' : 'hidden'; if (kmThread.style.visibility !== v) kmThread.style.visibility = v;
  if (!seen) { kmTh.on = false; return; }
  const [x, y] = kmRimP(t, kmRim()[2] - 2), far = Math.abs(x - kmTh.x) + Math.abs(y - kmTh.y) > .3;
  if (now || !kmTh.on || !far || kmCalm.matches) { kmTh.x = x; kmTh.y = y; } else if (!kmTh.raf) { kmTh.t = performance.now(); kmTh.raf = requestAnimationFrame(kmThTick); }
  kmTh.on = true; kmTh.to = [x, y]; kmThPaint(o);
}
function kmThTick() {
  kmTh.raf = 0; if (!kmTh.on) return; const t = performance.now(), k = 1 - Math.exp(-Math.min(50, t - kmTh.t) / 1000 * 11), dx = kmTh.to[0] - kmTh.x, dy = kmTh.to[1] - kmTh.y; kmTh.t = t;
  if (Math.abs(dx) + Math.abs(dy) > .3) { kmTh.x += dx * k; kmTh.y += dy * k; kmTh.raf = requestAnimationFrame(kmThTick); } else [kmTh.x, kmTh.y] = kmTh.to;
  kmThPaint(RP.list[RP.cur]);
}
function kmThPaint(o) {
  const y = ru.top + edPad - drawRaw + (rowOf(o.a) + .5) * LH, yl = Math.max(ru.top + 26, Math.min(ru.bot - 60, y)), X = KM_D.x1 - 16, n = v => +v.toFixed(1), x = n(kmTh.x), y0 = n(kmTh.y), y1 = n(yl), dim = Math.abs(y - yl) > 3, key = [x, y0, y1, X, dim].join();
  if (key === kmTh.key) return; kmTh.key = key; const m = (X - x) / 2;
  KM_THR.forEach(([u, w], i) => kmThL[i].setAttribute('d', `M${x} ${y0}C${n(x + m)} ${n(y0 + u)} ${n(X - m)} ${n(y1 + w)} ${n(X)} ${y1}`));
  kmThL[6].setAttribute('d', `M${n(X - 7)} ${y1}Q${n(X + 1)} ${n(y1 - 6)} ${n(X + 9)} ${y1}Q${n(X + 1)} ${n(y1 + 6)} ${n(X - 7)} ${y1}Z`);
  kmThG.setAttribute('x1', n(x - 4)); kmThG.setAttribute('x2', n(X + 16)); kmThread.style.opacity = dim ? .35 : '';
}
drawAfter.push(() => { kmDialDim(); kmThRun(); });

// ---- the smooth way of the code: the line ln (from 0) comes to the part `at` of the height of the field, the caret is in it at once (one can type). .42 s, one loop of frames; the wheel, a key, the mouse or another scroll breaks it ----
const kmGl = { raf: 0, from: 0, to: 0, t: 0, y: 0, MS: 420 };
const kmGlStop = () => { cancelAnimationFrame(kmGl.raf); kmGl.raf = 0; for (const t of ['wheel', 'keydown', 'pointerdown']) removeEventListener(t, kmGlStop, true); };
function kmGlide(ln, at) {
  kmGlStop(); if (slabOn) slab.off(); ta.focus({ preventScroll: true }); ta.setSelectionRange(starts[ln], starts[ln]); edBody.scrollLeft = 0;
  const h = edBody.clientHeight, r = rowOf(ln); kmGl.from = kmGl.y = edBody.scrollTop; kmGl.to = Math.min(codeTo(r * LH - h * at, r || 1), edBody.scrollHeight - h); draw();
  if (kmCalm.matches) { edBody.scrollTop = kmGl.to; return draw(); } if (Math.abs(kmGl.to - kmGl.from) < 1) return;
  for (const t of ['wheel', 'keydown', 'pointerdown']) addEventListener(t, kmGlStop, { capture: true, passive: true }); kmGl.t = performance.now(); kmGl.raf = requestAnimationFrame(kmGlTick);
}
function kmGlTick() {                                                                         // it draws the code itself, in the same frame: after the event of the scroll new lines would come a frame late
  kmGl.raf = 0; if (Math.abs(edBody.scrollTop - kmGl.y) > 2) return kmGlStop();
  const u = Math.min(1, (performance.now() - kmGl.t) / kmGl.MS), e = u < .5 ? 4 * u ** 3 : 1 - (2 - 2 * u) ** 3 / 2; edBody.scrollTop = kmGl.from + (kmGl.to - kmGl.from) * e; kmGl.y = edBody.scrollTop; draw();
  if (u < 1) kmGl.raf = requestAnimationFrame(kmGlTick); else kmGlStop();
}
