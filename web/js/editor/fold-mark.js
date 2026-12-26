'use strict';
// ---- code folding (З13), what is seen of it: the signs in the strip of the ruler and the plate `⋯ n` after a folded header (the list itself: fold.js) ----
// A sign stands at the right end of the ruler, over the tick of its line, in the layer #foldCol: an own one in the scrolled field, because #nums takes no mouse
// and is hidden in a narrow window. The first 12 px of the code itself are taken by the change marks and the click on them (revert.js). A folded block always
// has its sign; the others that can be folded (foldCan) only while the mouse is over the strip or the left edge of the code, so typing and scrolling with the
// mouse elsewhere count nothing and the layer is empty. The mouse coming and going fills the layer alone and never calls draw().
// The plate is part of the row (foldTail, asked by draw() in view.js for a folded header alone, and so in the key of the row); its text is in the style sheet, for
// the text of a row stays that of its line. #ta lies over it, so the press on it is found by its rectangle (foldHit). Its look: css/editor/fold.css.
// FOLD_ICON: which of the three signs is on. Each is one drawing for both states; the class .shut turns one into the other by transforms.
//   1 — two arrows, one over the other: tips to each other — «fold this»; folded, they change places and look away — «open it»
//   2 — two ticks of the ruler, one over the other; folded, they close into one bright capsule
//   3 — two braces apart; folded, they close around a dot
const FOLD_ICON = 1;
const FOLD_SIGN = [, '<path class="fu" d="M6 4l6 4.8L18 4"/><path class="fw" d="M6 20l6-4.8 6 4.8"/>',
  '<rect class="fu" x="5" y="7" width="14" height="2.6" rx="1.3"/><rect class="fw" x="5" y="14.4" width="14" height="2.6" rx="1.3"/><rect class="fz" x="4" y="9" width="16" height="6" rx="3"/>',
  '<path class="fu" d="M9.5 5.5c-2.6 0-2 1.9-2 3.4S7 12 5.2 12c1.8 0 2.3 1.6 2.3 3.1s-.6 3.4 2 3.4"/><path class="fw" d="M14.5 5.5c2.6 0 2 1.9 2 3.4s.5 3.1 2.3 3.1c-1.8 0-2.3 1.6-2.3 3.1s.6 3.4-2 3.4"/><circle class="fz" cx="12" cy="12" r="2.5"/>'][FOLD_ICON];
const foldCol = document.createElement('div'); foldCol.id = 'foldCol'; foldCol.className = 'i' + FOLD_ICON; foldCol.setAttribute('aria-hidden', 'true'); edIn.appendChild(foldCol);
const FM = { over: false, raf: 0, els: new Map(), starts: null, lang: null, can: new Map() };   // els: header line → its sign; can: line → can it be folded, for the text `starts`
const FOLD_FAR = 1500;                                                                     // how far down the closing bracket is looked for before a sign is shown; a click looks to the end of the file
function foldCan(i) {                                                                      // two lines or more to hide
  if (FM.starts !== starts || FM.lang !== lang) { FM.starts = starts; FM.lang = lang; FM.can.clear(); }
  let c = FM.can.get(i); if (c === undefined) FM.can.set(i, c = foldEnd(i, FOLD_FAR) - i > 2); return c;
}
function foldSev(b) {                                                                      // the heaviest message in the hidden lines, as a class; dgDraw: what the last draw() showed (diag.js)
  let s = ''; if (dgDraw) for (const [n, l] of dgDraw.by) if (n - 1 > b.a && n - 1 <= b.a + b.n && dgShown(dgDraw, n)) { if (l[0].sev === 'error') return ' er'; s = ' wr'; }
  return s;
}
function foldTail(i) { const b = foldAt(i); return b ? `<em class="fold-n${foldSev(b)}" data-n="${b.n}"></em>` : ''; }
// A header longer than the field: its plate is held at the right edge (sticky, fold.css), and the text goes out before it: .fold-h, put round the text of such a row
// alone, has a mask up to --fx, --fw wide. Counted when the row, the scroll aside or the size is another, so typing beside a folded block measures no rectangle.
function foldFade() {
  const at = [edBody.scrollLeft, edBody.clientWidth, LH, CHW].join();
  for (const b of FOLD.list) {
    const e = hl.children[rowOf(b.a) - hlTop], p = e && e.querySelector('.fold-n'); if (!p || p._at === at) continue;
    p._at = at; const t = document.createRange(); t.setStart(e, 0); t.setEndBefore(p);
    const r = t.getBoundingClientRect(), x = p.getBoundingClientRect().left, by = r.right + parseFloat(getComputedStyle(p).marginLeft) - x; let h = e.querySelector('.fold-h');   // by: how far the plate stands over the text
    if (by < 1) { if (h) h.classList.remove('cut'); continue; }
    if (!h) { h = document.createElement('span'); h.className = 'fold-h'; h.append(t.extractContents()); e.insertBefore(h, p); }
    h.classList.add('cut'); h.style.setProperty('--fx', (x - r.left - 4).toFixed(1) + 'px'); h.style.setProperty('--fw', Math.min(4 * CHW, by).toFixed(1) + 'px');
  }
}
edBody.addEventListener('scroll', () => { if (FOLD.list.length) foldFade(); }, { passive: true });
function foldGut() {                                                                       // the signs of the painted rows; a sign lives on while its line has one
  FM.raf = 0; if (!FM.over && !FOLD.list.length && !FM.els.size) return; if (FOLD.list.length) foldFade();
  const was = FM.els, els = FM.els = new Map(), on = cur && !cfBlocks().length;
  if (on) for (let r = hlTop; r < hlTop + hlRows.length; r++) {
    const i = lineOf(r), b = foldAt(i); if (!b && !(FM.over && foldCan(i))) continue;
    let s = was.get(i); if (s) was.delete(i); else { s = { el: document.createElement('div'), cls: '', y: -1 }; s.el.innerHTML = `<svg viewBox="0 0 24 24">${FOLD_SIGN}</svg>`; foldCol.appendChild(s.el); }
    const cls = 'fs' + (b ? ' shut' + foldSev(b) : ''), y = r * LH; els.set(i, s); s.line = i; s.el._fold = s;
    if (s.cls !== cls) s.el.className = s.cls = cls; if (s.y !== y) s.el.style.transform = `translateY(${s.y = y}px)`;
  }
  for (const s of was.values()) s.el.remove();
}
function foldOver(v) { if (v === FM.over) return; FM.over = v; if (!FM.raf) FM.raf = requestAnimationFrame(foldGut); }
function foldHit(line, x, y) {                                                             // the folded block whose plate is under the point, or null; line: that of the row there
  const b = FOLD.list.length && foldAt(line), e = b && hl.children[rowOf(line) - hlTop], p = e && e.querySelector('.fold-n'); if (!p) return null;
  const r = p.getBoundingClientRect(); return x >= r.left && x <= r.right && y >= r.top && y <= r.bottom ? b : null;
}
drawAfter.push(foldGut);
foldCol.addEventListener('mouseenter', () => foldOver(true));
foldCol.addEventListener('mouseleave', e => foldOver(e.relatedTarget === ta));             // on to the code: the next line says in the same frame whether it is still its left edge
spotHover.push(at => { foldOver(!!at && at.left <= 16); const h = !!at && !!foldHit(at.line, at.x, at.y); if (h !== ta.classList.contains('on-fold')) ta.classList.toggle('on-fold', h); });
foldCol.addEventListener('mousedown', e => { if (e.target.closest('.fs')) e.preventDefault(); });   // the focus and the caret stay
foldCol.addEventListener('click', e => { const s = e.target.closest('.fs'); if (!s || !s._fold) return; ta.focus({ preventScroll: true }); const i = s._fold.line;
  if (!foldToggle(i)) { FM.can.set(i, false); foldGut(); }   // the sign was a guess (FOLD_FAR): there is no pair
});
let foldPress = false;                                                                     // the last press opened a block: the second one of a double click selects no word there
ta.addEventListener('mousedown', e => {
  if (foldPress && e.detail > 1) { e.preventDefault(); e.stopImmediatePropagation(); return; }
  foldPress = false; if (e.button || !FOLD.list.length) return;
  const b = foldHit(lineOf(Math.floor((e.clientY - ta.getBoundingClientRect().top) / LH)), e.clientX, e.clientY); if (!b) return;
  foldPress = true; e.preventDefault(); ta.focus({ preventScroll: true }); ta.classList.remove('on-fold'); foldToggle(b.a);
}, true);
