'use strict';
// ---- the functions of the file in «камин»: a dial round the rim of the big disc. A view for rail-panel.js (KM_DIAL): what is in the list, when it is seen, the key and the current one are there ----
// A row is a button: the number of the line, the name, a lens on the rim; that of the current one stands open. Its place is one transform: turned by its angle round the centre of the disc (#kmDialH stands there).
// The rows, the long list, the wheel: kmRimList (rim.js). A name too long for its radius ends in «…» (kmRimRoom): the wings and the buttons are never covered.
// The thread (#kmThread) goes from the lens to the line of the function: after each draw(), by numbers alone, and nothing is written when its ends are the same. To another lens it flows in frames of its own, which stop.
// kmGlide: the smooth way of the code to a line. At rest no frame and no timer. Loaded after rail-link.js and rim.js ----
const KM_D = kmRimList({ Y: 172, AT: .26, PALE: .42, x1: 0, held: false, row: i => kmDialRow(i), from: i => RP.list[i].d > 1 ? 74 : 44 });   // x1: the left edge of the code; held: the wheel is listened to
const kmDial = document.createElement('div'); kmDial.id = 'kmDial'; kmDial.hidden = true; kmDial.setAttribute('role', 'navigation'); kmDial.setAttribute('aria-label', 'Функции файла');
kmDial.innerHTML = '<div id="kmDialW"><div id="kmDialH"></div></div><svg id="kmThread" aria-hidden="true"><defs><linearGradient id="kmTh" gradientUnits="userSpaceOnUse" y1="0" y2="0"><stop/><stop offset=".22"/><stop offset="1"/></linearGradient></defs>' + '<path/>'.repeat(6) + '<path class="tip"/></svg>';
$('rpGlow').after(kmDial);
const kmDialW = kmDial.firstChild, kmDialH = kmDialW.firstChild, kmThread = kmDial.lastChild, kmThL = [...kmThread.querySelectorAll('path')], kmThG = kmThread.querySelector('linearGradient'); KM_D.win = kmDialW; KM_D.hold = kmDialH;

// ---- the rows ----
function kmDialBuild() {                                                                      // once per new list and per size of the window
  const n = RAIL.list.length; RP.list = RAIL.list; RP.rows = Array(n); RP.cur = -2; RP.builds++; KM_D.x1 = kmCodeX(); kmRimFit(KM_D, n);
}
function kmDialRow(i) {
  const o = RP.list[i], b = document.createElement('button'); b.type = 'button'; b.tabIndex = -1; b.dataset.i = i; b.className = 'd' + Math.min(2, o.d) + (i === RP.cur ? ' cur' : ''); b.title = o.name;
  b.innerHTML = `<u>${o.a + 1}</u><b>${esc(o.name)}</b><i></i>`; b.style.transform = kmRimPut(KM_D, i); return b;
}
function kmDialNums() { RP.list = RAIL.list; for (const [i, b] of KM_D.rows) { const u = b.firstChild, t = String(RP.list[i].a + 1); if (u.textContent !== t) u.textContent = t; } }   // the same functions, other lines
function kmDialMark() {                                                                       // another current one: two classes; out of sight, the dial turns to it
  const c = RP.cur, was = kmDialH.querySelector('.cur'); if (was) was.classList.remove('cur');
  kmRimTo(KM_D, c);
  const b = KM_D.rows.get(c); if (b) b.classList.add('cur'); kmDialDim();
}
function kmDialDim() {                                                                        // the code outside the current function goes pale; the edges go there only to another function of the same file (or when the dial opens)
  const o = RP.shown && rpView === KM_DIAL && RP.list && RP.list[RP.cur]; if (!o) return; const was = KM_D.dim, now = KM_D.dim = [RP.doc, RP.cur];
  if (was && was[0] === now[0] && was[1] === now[1]) { const d = kmDm.at; if (!d || d[0] !== o.a || d[1] !== o.b) kmDim(o.a, o.b, KM_D.PALE); } else kmDim(o.a, o.b, KM_D.PALE, !was || was[0] === now[0]);
}
const kmDialWheel = e => { if (kmRimWheel(KM_D, e)) kmThRun(true); };
function kmDialHold() { const on = RP.shown && KM_D.long; if (on === KM_D.held) return; KM_D.held = on; (on ? addEventListener : removeEventListener)('wheel', kmDialWheel, { capture: true, passive: false }); }
function kmDialDown() { kmDial.hidden = true; kmDialH.textContent = ''; KM_D.rows.clear(); RP.list = null; RP.key = ''; cancelAnimationFrame(kmTh.raf); kmTh.raf = 0; kmTh.on = false; KM_D.dim = null; kmDim(null); }   // at once, as in the mock-up
const KM_DIAL = {
  on: () => kmOn(), build: kmDialBuild, nums: kmDialNums, mark: kmDialMark, hold: kmDialHold, down: kmDialDown, free: kmDialDown, place() {}, size() {}, other: () => false, moved: () => false,   // another size: kmDialFit
  up() { kmDial.hidden = false; }, top() { kmRimTurn(KM_D, 0); },
  away: () => oc.on || !$('peek').hidden || kmFs(),                                                    // the tree of files and the search stand in the same place
};
rpViews.push(KM_DIAL);
// both also for the list of the errors (err-disc.js). From kmFlyBuild: the window has another size, or the theme has come; from kmSync: a window of the left has opened or closed
function kmDialFit() { kmEdFit(); if (rpView !== KM_DIAL || !RP.shown) return; RP.list = null; RP.key = ''; rpSync(); kmThRun(true); }
function kmDialSync() { kmEdSync(); if (rpView === KM_DIAL && RAIL.mm) rpSync(); }
kmDialH.addEventListener('mousedown', e => e.preventDefault());                              // the focus stays in the code
kmDialH.addEventListener('click', e => { const b = e.target.closest('button'), o = b && RP.list && RP.list[+b.dataset.i]; if (o) kmGlide(o.a, KM_D.AT); });
kmDialH.addEventListener('wheel', e => { if (e.ctrlKey || KM_D.long) return; const u = e.deltaMode === 1 ? LH : 1; edBody.scrollTop += e.deltaY * u; edBody.scrollLeft += e.deltaX * u; }, { passive: true });   // a short list gives it to the code

// ---- the thread ----
const kmTh = { x: 0, y: 0, yl: 0, on: false, raf: 0, t: 0, key: '' };                        // x, y: its end at the lens, on the way to the current one; yl: that at the code
const KM_THR = [0, 1, 2, 3, 4, 5].map(q => [5, 7].map(b => { const v = Math.sin(q * 127.1 + b * 311.7 + 7.3) * 43758.5453; return (v - Math.floor(v) - .5) * 15; }));   // how far the strands part, as in the mock-up
function kmThRun(now) {                                                                       // now: with no way, the dial itself has moved
  if (rpView !== KM_DIAL || !RP.shown) return; const o = RP.list && RP.list[RP.cur], t = o ? kmRimAng(KM_D, RP.cur) + KM_D.turn : 0;
  const seen = !!o && kmRimSeen(KM_D, t), v = seen ? '' : 'hidden'; if (kmThread.style.visibility !== v) kmThread.style.visibility = v;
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

// ---- the smooth way of the code: the line ln (from 0) comes to the part `at` of the height of the field, the caret is in it at once (one can type). .42 s, one loop of frames; the wheel, a key, the mouse or another scroll breaks it. c: the column of the caret; ms: how long; done: it is there ----
const kmGl = { raf: 0, from: 0, to: 0, t: 0, y: 0, MS: 420, ms: 0, done: null };
const kmGlStop = () => { cancelAnimationFrame(kmGl.raf); kmGl.raf = 0; for (const t of ['wheel', 'keydown', 'pointerdown']) removeEventListener(t, kmGlStop, true); };
function kmGlide(ln, at, { c = 0, ms = kmGl.MS, done = null } = {}) {
  kmGlStop(); if (slabOn) slab.off(); ta.focus({ preventScroll: true }); ta.setSelectionRange(starts[ln] + c, starts[ln] + c); edBody.scrollLeft = 0; kmGlideTo(ln, at, ms, done);
}
function kmGlideTo(ln, at, ms = kmGl.MS, done = null) {                                         // the way alone: the caret and the focus stay (the search, find.js)
  kmGlStop(); const h = edBody.clientHeight, r = rowOf(ln); kmGl.ms = ms; kmGl.done = done; kmGl.from = kmGl.y = edBody.scrollTop; kmGl.to = Math.min(codeTo(r * LH - h * at, r || 1), edBody.scrollHeight - h); draw();
  if (kmCalm.matches) { edBody.scrollTop = kmGl.to; return draw(); } if (Math.abs(kmGl.to - kmGl.from) < 1) return;
  for (const t of ['wheel', 'keydown', 'pointerdown']) addEventListener(t, kmGlStop, { capture: true, passive: true }); kmGl.t = performance.now(); kmGl.raf = requestAnimationFrame(kmGlTick);
}
function kmGlTick() {                                                                         // it draws the code itself, in the same frame: after the event of the scroll new lines would come a frame late
  kmGl.raf = 0; if (Math.abs(edBody.scrollTop - kmGl.y) > 2) return kmGlStop();
  const u = Math.min(1, (performance.now() - kmGl.t) / kmGl.ms), e = u < .5 ? 4 * u ** 3 : 1 - (2 - 2 * u) ** 3 / 2; edBody.scrollTop = kmGl.from + (kmGl.to - kmGl.from) * e; kmGl.y = edBody.scrollTop; draw();
  if (u < 1) kmGl.raf = requestAnimationFrame(kmGlTick); else { kmGlStop(); if (kmGl.done) kmGl.done(); }
}
