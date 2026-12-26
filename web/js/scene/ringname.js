// ---- the open folder's name set along the beacon ring, on its upper-left arc (about half past ten), read left to right going up ----
// An SVG <textPath> inside #ring, so it shares the ring's centre and its hue-rotate (theme / radar colour). It does not move: it is laid out
// only when the name, the beacon's place or the radar's outer radius changes (stage build, rdLayout / rdGeo, paintTag) or a box around it is resized, never per frame.
// A long name first loses letter-spacing, then font size down to a floor, then is cut with an ellipsis at 32 % of the circumference.
// The baseline sits close outside the outermost drawn circle: a letter's height past the ring, or 8 px past the radar's outer ring.
// It is never hidden while the ring shows (only with the code over the whole window, css): where letters would cross the code area, the menu,
// the strip, the side column, the git marks or the window edge, the arc slides along the ring to the nearest free stretch; with none free,
// it stays where the fewest letters cross and only those letters are dimmed (D118). Now and then (4–8 s) one or two letters spin through
// the wake line's glyphs for half a second, drawn over their own cell so nothing shifts (not with reduced motion, a hidden tab, the git screen or edfull).
const RN_NS = 'http://www.w3.org/2000/svg', RN_MID = -Math.PI * .73, RN_FS = 12, RN_MIN = 7, RN_SP = .42, RN_SP2 = .16, RN_SPAN = .32, RN_BUSY = ['.ed', '.nav', '#strip', '#side', '#tag', '#gitBtn', '#cmBtn', '#rqBtn', '#term'];
const rnSvg = document.createElementNS(RN_NS, 'svg'), rnPath = document.createElementNS(RN_NS, 'path'), rnText = document.createElementNS(RN_NS, 'text'), rnTP = document.createElementNS(RN_NS, 'textPath');
rnSvg.id = 'ringName'; rnSvg.setAttribute('aria-hidden', 'true'); rnPath.id = 'ringNameArc';
rnTP.setAttribute('href', '#ringNameArc'); rnTP.setAttribute('startOffset', '50%'); rnText.setAttribute('text-anchor', 'middle');
rnText.appendChild(rnTP); rnSvg.append(rnPath, rnText); document.getElementById('ring').appendChild(rnSvg);
let rnKey = '', rnBoxes = [], rnCells = [];                                   // rnCells: { t: tspan, i: its first UTF-16 index in the text, ch }
function rnBusy(hold = {}) {                                                  // the page boxes the letters stay off, read fresh on every call; hold: the kept places instead of what changes with the open file (sceneHold, stage.js)
  const out = []; for (const s of RN_BUSY) if (hold[s]) out.push(hold[s]); else for (const e of document.querySelectorAll(s)) {
    if (e.hidden || e.closest('[hidden]')) continue; const q = e.getBoundingClientRect(); if (q.width >= 1 && q.height >= 1) out.push(q); }
  return out;
}
function ringName() {
  const name = (typeof rootName === 'string' ? rootName : '').trim(), L = typeof rd === 'object' && rd.lay, busy = rnBusy(sceneHold()), now = rnBusy();   // busy: where the letters stand, the same for any open file; now: which of them are dimmed
  const r = Math.round(Math.max(RAD + RN_FS * 1.2, L && L.rOut && L.files.length ? L.rOut + 8 : 0));
  const key = [name, bx, by, r, W, H, innerWidth, innerHeight, typeof edHi === 'number' ? edHi : 0, [...busy, ...now].map(q => [q.left, q.top, q.right, q.bottom].map(Math.round)).join(';')].join('|');
  if (key === rnKey) return; rnKey = key; rnSpinEnd();
  rnSvg.style.display = name ? '' : 'none'; if (!name) { rnBoxes = []; return; }
  const c = r + 60, span = Math.PI * 2 * RN_SPAN, max = r * span;
  const arc = mid => { const a0 = mid - span / 2, a1 = mid + span / 2;
    rnPath.setAttribute('d', `M${c + Math.cos(a0) * r} ${c + Math.sin(a0) * r}A${r} ${r} 0 0 1 ${c + Math.cos(a1) * r} ${c + Math.sin(a1) * r}`); };
  arc(RN_MID); rnSvg.setAttribute('width', c * 2); rnSvg.setAttribute('height', c * 2); rnSvg.removeAttribute('viewBox'); rnSvg.style.visibility = '';
  let fs = RN_FS, sp = RN_SP; const up = name.toUpperCase();
  const fit = t => { rnTP.textContent = t; rnText.style.fontSize = fs + 'px'; rnText.style.letterSpacing = sp + 'em'; return rnText.getComputedTextLength() + fs * sp <= max; };
  if (!fit(up)) { sp = RN_SP2; if (!fit(up)) { fs = Math.max(RN_MIN, Math.floor(fs * max / (rnText.getComputedTextLength() + fs * sp))); let t = up;
    while (!fit(t === up ? t : t + '…') && t.length > 1) t = t.slice(0, -1); if (t !== up) rnTP.textContent = t.trimEnd() + '…'; } }
  // one tspan per letter: a crossing letter can be dimmed alone, a spinning one hidden under its glyph, with the layout unchanged
  const fin = rnTP.textContent; rnTP.textContent = ''; rnCells = []; let u = 0;
  for (const ch of fin) { const t = document.createElementNS(RN_NS, 'tspan'); t.textContent = ch; rnTP.appendChild(t); rnCells.push({ t, i: u, ch }); u += ch.length; }
  // the svg box shrinks to the letters (plus room for the glow); the letters' own boxes, in page coordinates, are what the radar labels
  // avoid (ringNameBoxes, scene/radar.js rdBusy) and what is tested against the busy boxes and the window
  const hit = (a, q) => a.left < q.right && q.left < a.right && a.top < q.bottom && q.top < a.bottom, p = 12;
  const lay = mid => {
    arc(mid); rnSvg.removeAttribute('viewBox'); const b = rnText.getBBox();
    rnSvg.setAttribute('viewBox', `${b.x - p} ${b.y - p} ${b.width + p * 2} ${b.height + p * 2}`); rnSvg.setAttribute('width', b.width + p * 2); rnSvg.setAttribute('height', b.height + p * 2);
    rnSvg.style.left = b.x - p - c + 'px'; rnSvg.style.top = b.y - p - c + 'px';
    const m = rnText.getScreenCTM(), boxes = [];
    for (let i = 0; i < rnText.getNumberOfChars(); i++) {
      const e = rnText.getExtentOfChar(i), xs = [], ys = [];
      for (const [x, y] of [[e.x, e.y], [e.x + e.width, e.y], [e.x, e.y + e.height], [e.x + e.width, e.y + e.height]]) { const q = new DOMPoint(x, y).matrixTransform(m); xs.push(q.x); ys.push(q.y); }
      boxes.push({ left: Math.min(...xs), top: Math.min(...ys), right: Math.max(...xs), bottom: Math.max(...ys) });
    }
    const bad = boxes.map(g => g.left < 0 || g.top < 0 || g.right > innerWidth || g.bottom > innerHeight || busy.some(q => hit(g, q)));
    return { mid, boxes, bad, n: bad.filter(Boolean).length };
  };
  let best = null;                                                            // the default place, then ever further either way along the ring
  for (let k = 0; k <= 10 && !(best && best.n === 0); k++) for (const sg of k ? [-1, 1] : [1]) {
    const o = lay(RN_MID + sg * k * .1); if (!best || o.n < best.n) best = o; if (best.n === 0) break; }
  if (best.mid !== RN_MID || best.n) best = lay(best.mid);                    // lay the chosen one again (the last try may have been another)
  rnBoxes = best.boxes;
  const dim = best.boxes.map(g => g.left < 0 || g.top < 0 || g.right > innerWidth || g.bottom > innerHeight || now.some(q => hit(g, q)));
  for (const cl of rnCells) cl.t.classList.toggle('rn-dim', !!dim[cl.i]);
  rnSpinNext();
}
// the spin: one rare timer for the next turn, a short run of frames only while it lasts. The turn has its moment (rnSpinAt, 0: none), waited for only
// while the ring can be seen (not in a hidden tab, not under the git screen): back in view, a moment that has passed is now
const RN_GL = 'ｱｲｳｴｵｶｷｸｹｺｻｼｽｾｿﾀﾁﾂﾃﾄ0123456789:=*+<>';
let rnSpinT = 0, rnSpinAt = 0, rnSpinRaf = 0, rnSpinEls = [];
const rnStill = () => (typeof still === 'boolean' ? still : matchMedia('(prefers-reduced-motion: reduce)').matches);
const rnSeen = () => !document.hidden && !gitOpen;
function rnSpinNext() {
  if (rnSpinT || rnStill()) return; const now = performance.now(); if (!rnSpinAt) rnSpinAt = now + 4000 + Math.random() * 4000;
  if (rnSeen()) rnSpinT = setTimeout(rnSpin, Math.max(0, rnSpinAt - now));
}
function rnSpinRun() { if (!rnSeen()) { clearTimeout(rnSpinT); rnSpinT = 0; } else if (rnSpinAt) rnSpinNext(); }
function rnSpinEnd() {
  if (rnSpinRaf) cancelAnimationFrame(rnSpinRaf); rnSpinRaf = 0;
  for (const s of rnSpinEls) { s.el.remove(); s.cl.t.classList.remove('rn-off'); } rnSpinEls = [];
}
function rnSpin() {
  rnSpinT = rnSpinAt = 0; ringName();                                         // a cheap re-check first: the boxes around may have moved since
  const off = rnStill() || document.hidden || rnSvg.style.display === 'none' || document.documentElement.classList.contains('edfull');
  const pool = rnCells.filter(cl => cl.ch.trim() && cl.ch !== '…');
  if (off || !pool.length || rnSpinEls.length) { rnSpinNext(); return; }
  for (let n = Math.random() < .5 ? 1 : 2; n > 0 && pool.length; n--) {
    const cl = pool.splice(Math.random() * pool.length | 0, 1)[0], a = rnText.getStartPositionOfChar(cl.i), b = rnText.getEndPositionOfChar(cl.i);
    const x = (a.x + b.x) / 2, y = (a.y + b.y) / 2, el = document.createElementNS(RN_NS, 'text');
    el.setAttribute('class', 'rn-spin'); el.dataset.i = cl.i; el.setAttribute('x', x); el.setAttribute('y', y); el.setAttribute('text-anchor', 'middle');
    el.setAttribute('transform', `rotate(${rnText.getRotationOfChar(cl.i)} ${x} ${y})`); el.style.fontSize = rnText.style.fontSize;
    rnSvg.appendChild(el); cl.t.classList.add('rn-off'); rnSpinEls.push({ el, cl, last: 0 });
  }
  const t0 = performance.now();
  const step = now => {
    rnSpinRaf = 0; if (now - t0 >= 500) { rnSpinEnd(); rnSpinNext(); return; }
    for (const s of rnSpinEls) if (now - s.last > 55) { s.last = now; s.el.textContent = RN_GL[Math.random() * RN_GL.length | 0]; }
    rnSpinRaf = requestAnimationFrame(step);
  };
  rnSpinRaf = requestAnimationFrame(step);
}
const ringNameBoxes = () => rnSvg.style.display === 'none' || document.documentElement.classList.contains('edfull') ? [] : rnBoxes;
let rnRz = 0; addEventListener('resize', () => { clearTimeout(rnRz); rnRz = setTimeout(ringName, 250); });   // the window and the boxes around change without a radar layout
document.addEventListener('visibilitychange', rnSpinRun); if (window.ResizeObserver) new ResizeObserver(rnSpinRun).observe(document.getElementById('gitView'));
// the git marks (another branch, the commit button) and the side column change their size by themselves: the name looks for its place then, in the same frame
if (window.ResizeObserver) { const ro = new ResizeObserver(() => { const at = () => rnBoxes.map(g => Math.round(g.left) + ',' + Math.round(g.top)).join(), k = at(); ringName(); if (k !== at() && typeof rd === 'object' && rd.lay && rdOn()) rdPaint(); });   // the name moved: the radar's labels keep off its letters
  for (const id of ['gitBtn', 'cmBtn', 'rqBtn', 'side', 'ed']) ro.observe(document.getElementById(id), { box: 'border-box' }); }
