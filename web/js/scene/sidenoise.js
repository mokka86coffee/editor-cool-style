// The menu on the left reads as part of the raw-text column under it: every row gets a grey glyph run in front of the label (data-n, kept when
// the markup already has one), a gap after it (--sg), a short run behind the label (data-t, after a gap --tg) and its own white for the label
// (--sl). All of it comes from the row's id, so a row looks the same on every load and every repaint; css/side.css draws it with ::before and
// ::after, so the label's text and the whole-row click stay as they are. Rows added later by other scripts (the minimap, effects) get the same
// through the observer: any button straight in #side, and the first button of a .srow.
const SIDE_GLYPHS = '%>x$:}f>[b=#/(~;.z]0&*-_{<|^1';
function sideNoise(b) {
  if (b.tagName !== 'BUTTON' || !b.id || b.dataset.t) return;
  let h = 2166136261; for (const c of b.id) h = Math.imul(h ^ c.charCodeAt(0), 16777619) >>> 0;
  const rnd = n => { h = (Math.imul(h, 1103515245) + 12345) >>> 0; return (h >>> 8) % n; };
  const run = n => { let s = ''; for (let i = 0; i < n; i++) s += SIDE_GLYPHS[rnd(SIDE_GLYPHS.length)]; return s; };
  if (!b.dataset.n) b.dataset.n = run(2 + rnd(4));
  b.dataset.t = run(1 + rnd(4));
  b.style.setProperty('--sg', [.4, .9, 1.5, 2.2, 3.1, 3.8, 4.6][rnd(7)] + 'em');
  b.style.setProperty('--tg', [1.2, 2, 3, 4.2][rnd(4)] + 'em');
  b.style.setProperty('--sl', ['.95', '.95', '.86', '.78'][rnd(4)]);
}
function sideNoiseAll() { const s = document.getElementById('side'); if (s) s.querySelectorAll(':scope > button, :scope > .srow > button:first-child').forEach(sideNoise); }
sideNoiseAll();
new MutationObserver(sideNoiseAll).observe(document.getElementById('side'), { childList: true });

// A row never runs past the code area: after layout, and whenever the menu, the code area or the window changes size or a row's text changes, a
// row whose right edge (noise and the −/+ buttons included) is closer than 12 px (or the strip of the line numbers) to the code area's left edge drops, in this order, the noise
// behind its label (sn-t), the gap after the leading noise (sn-o), the leading noise and the empty end of the row (sn-n). The label and the buttons are never clipped.
const SIDE_FIT = ['', 'sn-t', 'sn-t sn-o', 'sn-t sn-o sn-n'];
let sideFitQ = 0, sideFitDue = false;   // due: something changed while the menu was folded, the fit waits for it to unfold (sidemenu.js)
let sideFitRuns = 0, sideRO = null;
const sideW = new WeakMap();   // row -> its width after the last fit (0: not shown), so that the fit's own change of classes does not ask for another
function sideFit() {
  sideFitQ = 0; sideFitRuns++;
  const side = document.getElementById('side'), ed = document.getElementById('ed'); if (!side || !ed) return;
  const lim = ed.getBoundingClientRect().left - Math.max(12, GUT);   // GUT: the strip of the line numbers (view.js)
  side.querySelectorAll(':scope > button, :scope > .srow').forEach(row => {
    if (sideRO) sideRO.observe(row);
    const b = row.classList.contains('srow') ? row.querySelector('button') : row; if (!b || !row.offsetParent) { sideW.set(row, 0); return; }
    let w = 0;
    for (let i = 0; i < SIDE_FIT.length; i++) {
      b.classList.remove('sn-t', 'sn-o', 'sn-n'); if (SIDE_FIT[i]) b.classList.add(...SIDE_FIT[i].split(' '));
      const q = row.getBoundingClientRect(); w = q.width; if (q.right <= lim) break;
    }
    sideW.set(row, w);
  });
}
function sideFitSoon() { sideFitDue = !sideShown(); if (!sideFitDue && !sideFitQ) sideFitQ = requestAnimationFrame(sideFit); }
// a size changed: the code area's always asks for a fit, a row's only when its width is not the one the last fit left it with
function sideResized(es) { if (es.some(e => !sideW.has(e.target) || Math.abs(e.borderBoxSize[0].inlineSize - sideW.get(e.target)) > .05)) sideFitSoon(); }
{
  const side = document.getElementById('side'), ed = document.getElementById('ed');
  // the file tabs (#tabs) live inside #side and are redrawn on every switch and unsaved mark; they are not menu rows, so their records are skipped
  const inTabs = n => { const e = n.closest ? n : n.parentElement; return !!(e && e.closest('#tabs')); };
  new MutationObserver(ms => { if (ms.some(m => !inTabs(m.target))) sideFitSoon(); }).observe(side, { childList: true, characterData: true, subtree: true });
  if (window.ResizeObserver) { sideRO = new ResizeObserver(sideResized); if (ed) sideRO.observe(ed); }
  addEventListener('resize', sideFitSoon);
  if (document.fonts && document.fonts.ready) { document.fonts.ready.then(sideFitSoon); document.fonts.addEventListener('loadingdone', sideFitSoon); }
  sideFitSoon();
}
