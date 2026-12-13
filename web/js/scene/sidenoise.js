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
