'use strict';
// ---- revert: a click on a change mark at the left edge of the code opens a card by that line (#rv, the twin of the definition card #df) with the whole
// changed stretch: the lines it had in the last commit («−»), the lines it has now («+»), and a few unchanged lines around. Enter or the button puts the
// old lines back through the editor's own history, so Cmd/Ctrl+Z brings the new ones back; the file on disk stays as it is until it is saved. Esc closes.
// A stretch is one run of marked lines as lineMarks groups them (history.js); a removal is marked on the line it was removed above ----
const rv = { d: null, h: null, v: '', head: '', t: 0, busy: false };   // d: the file, h: the stretch {a, na, b, nb}, v: the text the card was made from, head: the committed text it was made from, t: the close timer, busy: the revert is playing
const RV_CTX = 2, RV_MAX = 300;                            // unchanged lines shown on each side; lines drawn per block, the rest is said in one row
function rvHunkAt(ln, low) {                               // the stretch marked on line ln (from 0) of the current file; low: the lower half of the line (a removal at the end of the file is marked there)
  const hs = cur && cur.marks && cur.hunks; if (!hs) return null;
  const end = hs.find(h => !h.nb && h.b === nLines && ln === nLines - 1);
  return (low && end) || hs.find(h => h.nb ? ln >= h.b && ln < h.b + h.nb : h.b === ln) || end || null;
}
function rvMarkAt(e) {                                     // the stretch under the pointer when it stands on the strip of marks at the left edge of the code
  const r = ta.getBoundingClientRect(), x = e.clientX - r.left, y = e.clientY - r.top;
  if (x < 0 || x > 12 || y < 0) return null;
  const ln = Math.floor(y / LH); return ln < nLines ? rvHunkAt(ln, y - ln * LH > LH / 2) : null;
}
function rvOpen(h) {
  if (toolStop(false, true) || !cur || typeof cur.head !== 'string') return;
  clearTimeout(rv.t); rv.busy = false; if (!$('peek').hidden) peekClose(); dfClose();
  const d = cur, A = d.head.split('\n'), v = ta.value, B = v.split('\n'), L = lang, el = $('rv'), code = $('rvCode');
  rv.d = d; rv.h = h; rv.v = v; rv.head = d.head; el.classList.remove('done'); el.hidden = false;
  const text = (l, st, Lg) => l.length > 600 ? esc(l.slice(0, 600)) + '…' : paint(l, st, Lg) || ' ';
  const row = (cls, n, sign, html) => `<span class="q ${cls}" data-n="${n}"><i>${sign}</i>${html}</span>`, note = k => `<span class="q note">… ещё ${k} строк</span>`;
  const c0 = Math.max(0, h.b - RV_CTX), c1 = Math.min(B.length, h.b + h.nb + RV_CTX); let html = '';
  for (let i = c0; i < h.b; i++) html += row('ctx', i + 1, ' ', text(B[i], states[i], L));
  // .cut: the row the dividing line stands above (revert.css): the first «сейчас» row, or the first «было» row when nothing came instead
  if (h.na) { const k = Math.min(h.na, RV_MAX), st = scan(A.slice(h.a, h.a + k).join('\n'), L).states; for (let i = 0; i < k; i++) html += row(!i && !h.nb ? 'old cut' : 'old', h.a + i + 1, '−', text(A[h.a + i], st[i], L)); if (h.na > k) html += note(h.na - k); }
  if (h.nb) { const k = Math.min(h.nb, RV_MAX); for (let i = h.b; i < h.b + k; i++) html += row(i === h.b ? 'new cut' : 'new', i + 1, '+', text(B[i], states[i], L)); if (h.nb > k) html += note(h.nb - k); }
  for (let i = h.b + h.nb; i < c1; i++) html += row('ctx', i + 1, ' ', text(B[i], states[i], L));
  code.innerHTML = html;
  const line = Math.min(h.b, nLines - 1) + 1;
  $('rvPath').textContent = '‎' + d.path + ':' + line + ' · было в последнем коммите';
  el.classList.remove('go-in');
  cardPlace(el, code, line, 0, long => { $('rvHint').textContent = 'Enter откатить' + (long ? ' · ↑ ↓ листать' : '') + ' · Esc закрыть'; });
  const right = Math.min(innerWidth, hero.getBoundingClientRect().right) - 8;   // the button stands out of the card on the right; with no room for it there it goes inside
  if ($('rvGo').getBoundingClientRect().right > right) el.classList.add('go-in');
}
function rvClose(back) {
  clearTimeout(rv.t); rv.busy = false; const el = $('rv'); if (el.hidden) return;
  el.hidden = true; el.classList.remove('done'); $('rvCode').textContent = ''; if (back && cur) ta.focus({ preventScroll: true });
}
function rvGo() {
  const d = rv.d, h = rv.h, el = $('rv'); if (!h || el.hidden || rv.busy) return;
  if (d !== cur || ta.value !== rv.v || d.head !== rv.head || typeof d.head !== 'string') return rvClose(true);   // the text or the committed text moved on under the card: nothing to put back from it
  const v = rv.v, B = v.split('\n'), w = B.slice(0, h.b).concat(rv.head.split('\n').slice(h.a, h.a + h.na), B.slice(h.b + h.nb)).join('\n');
  let p = 0, q = 0; const m = Math.min(v.length, w.length);
  while (p < m && v.charCodeAt(p) === w.charCodeAt(p)) p++;
  while (q < m - p && v.charCodeAt(v.length - 1 - q) === w.charCodeAt(w.length - 1 - q)) q++;
  const at = Math.min(w.length, h.b ? B.slice(0, h.b).join('\n').length + 1 : 0), was = d.hist[d.hist.length - 1];
  if (was) was.lock = true;                                // one step of its own, not glued to the typing before it
  rv.busy = true; ta.setSelectionRange(p, v.length - q); insert(w.slice(p, w.length - q));   // the way typing and paste go: the history, the unsaved mark, the marks
  ta.setSelectionRange(at, at); const op = d.hist[d.hist.length - 1]; if (op) { op.s0 = [at, at]; op.s1 = [at, at]; op.lock = true; }
  marksNow(d); reveal(); draw();
  if (matchMedia('(prefers-reduced-motion: reduce)').matches) return rvClose(false);
  el.classList.add('done'); rv.t = setTimeout(() => rvClose(false), 650);   // the new lines drift left and fade, the old ones light up (revert.css)
}
ta.addEventListener('mousedown', e => {
  if (e.button || e.metaKey || e.ctrlKey || e.altKey || e.shiftKey || !rvMarkAt(e)) return;
  e.preventDefault(); marksNow(); const h = rvMarkAt(e); if (h) rvOpen(h);   // the marks are counted afresh: the last keystroke may not be in them yet
});
ta.addEventListener('mousemove', e => ta.classList.toggle('on-mark', !!rvMarkAt(e)));
$('rv').addEventListener('keydown', e => {
  if (sess) return;                                        // the session card has the keyboard (net.js)
  const code = $('rvCode'), mod = e.metaKey || e.ctrlKey || e.altKey; let hit = true;
  if (e.key === 'Escape') rvClose(true);
  else if (e.key === 'Enter' && !mod) rvGo();
  else if (e.key === 'ArrowDown' || e.key === 'ArrowUp') code.scrollTop += (e.key === 'ArrowDown' ? 3 : -3) * 19;
  else if (e.key === 'PageDown' || e.key === 'PageUp') code.scrollTop += (e.key === 'PageDown' ? 1 : -1) * code.clientHeight * .8;
  else hit = false;
  if (hit) { e.preventDefault(); e.stopPropagation(); }
});
$('rv').addEventListener('focusout', e => { if (!rv.busy && !$('rv').contains(e.relatedTarget) && document.hasFocus()) rvClose(); });   // anything else taking the keyboard closes it
$('rvX').addEventListener('click', () => rvClose(true)); $('rvGo').addEventListener('click', rvGo);
addEventListener('resize', () => rvClose());
