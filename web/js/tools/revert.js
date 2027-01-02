'use strict';
// ---- revert: a click on a change mark at the left edge of the code opens a card by that line (#rv, the twin of the definition card #df) with the whole
// changed stretch: the lines it had in the last commit («−»), the lines it has now («+»), and a few unchanged lines around. Enter or the button puts the
// old lines back through the editor's own history, so Cmd/Ctrl+Z brings the new ones back; the file on disk stays as it is until it is saved. Esc closes.
// A stretch is one run of marked lines as lineMarks groups them (history.js); a removal is marked on the line it was removed above ----
const rv = { d: null, h: null, v: '', head: '', t: 0, busy: false, look: null };   // look: the view it was opened in (rvLooks); d: the file, h: the stretch {a, na, b, nb}, v: the text the card was made from, head: the committed text it was made from, t: the close timer, busy: the revert is playing
const RV_CTX = 2, RV_MAX = 300;                            // unchanged lines shown on each side; lines drawn per block, the rest is said in one row
function rvHunkAt(ln, low) {                               // the stretch marked on line ln (from 0) of the current file; low: the lower half of the line (a removal at the end of the file is marked there)
  const hs = cur && cur.marks && cur.hunks; if (!hs) return null;
  const end = hs.find(h => !h.nb && h.b === nLines && ln === nLines - 1);
  return (low && end) || hs.find(h => h.nb ? ln >= h.b && ln < h.b + h.nb : h.b === ln) || end || null;
}
const rvStrip = x => x >= 0 && x <= 12;                    // x px from the left edge of the code: on the strip of marks
function rvMarkAt(e) {                                     // the stretch under the pointer when it stands on the strip of marks at the left edge of the code
  const r = ta.getBoundingClientRect(), x = e.clientX - r.left, y = e.clientY - r.top;
  if (!rvStrip(x) || y < 0) return null;
  const r0 = Math.floor(y / LH), ln = lineOf(r0); return ln < nLines ? rvHunkAt(ln, y - r0 * LH > LH / 2) : null;
}
// How the window looks. tools/revert.js has what it is about (the stretch, the lines, the revert, the keys), a look has the rest. The first of rvLooks that is on() is taken when the window opens and kept till it closes (rv.look),
// whatever the theme is by then; with none of them it is RV_LOOK, the window of every theme but «камин» (kamin/rv.js). hit(e): the stretch under the pointer, or null; over(at): the same for the hand (at: spotHover), yes or no;
// fill(h, A, B): the lines into #rvCode, A, B: those of the last commit and of now; place(h): where it stands, and the focus into it; done(h): the revert has been made; shut(): what it has put into #rv goes;
// keep: the scroll stays at a revert; twice: a second click on the same stretch closes it
const rvLooks = [], rvLookNow = () => rvLooks.find(k => k.on()) || RV_LOOK;
const rvText = (l, st, Lg) => l.length > 600 ? esc(l.slice(0, 600)) + '…' : paint(l, st, Lg) || ' ', rvNote = k => `<span class="q note">… ещё ${k} строк</span>`;
function rvWas(h, A) {                                                                      // the lines of the last commit, painted, no more than RV_MAX
  // package.json: the lines above the change are the same in both texts, so «было» starts in the state of «сейчас» (inside "scripts" or not)
  const L = A.slice(h.a, h.a + Math.min(h.na, RV_MAX)), st = scan(L.join('\n'), lang, lang.pkg ? states[h.b] || 0 : 0).states; return L.map((l, i) => rvText(l, st[i], lang));
}
const RV_LOOK = rv.look = {
  hit: rvMarkAt, over: at => rvStrip(at.left) && at.line >= 0 && at.line < nLines && !!rvHunkAt(at.line), keep: false, twice: false,
  fill(h, A, B) {
    const row = (cls, n, sign, html) => `<span class="q ${cls}" data-n="${n}"><i>${sign}</i>${html}</span>`, c0 = Math.max(0, h.b - RV_CTX), c1 = Math.min(B.length, h.b + h.nb + RV_CTX); let html = '';
    for (let i = c0; i < h.b; i++) html += row('ctx', i + 1, ' ', rvText(B[i], states[i], lang));
    // .cut: the row the dividing line stands above (revert.css): the first «сейчас» row, or the first «было» row when nothing came instead
    if (h.na) { html += rvWas(h, A).map((t, i) => row(!i && !h.nb ? 'old cut' : 'old', h.a + i + 1, '−', t)).join(''); if (h.na > RV_MAX) html += rvNote(h.na - RV_MAX); }
    if (h.nb) { const k = Math.min(h.nb, RV_MAX); for (let i = h.b; i < h.b + k; i++) html += row(i === h.b ? 'new cut' : 'new', i + 1, '+', rvText(B[i], states[i], lang)); if (h.nb > k) html += rvNote(h.nb - k); }
    for (let i = h.b + h.nb; i < c1; i++) html += row('ctx', i + 1, ' ', rvText(B[i], states[i], lang));
    $('rvCode').innerHTML = html;
  },
  place(h) {
    const el = $('rv'), line = Math.min(h.b, nLines - 1) + 1;
    $('rvPath').textContent = '‎' + cur.path + ':' + line + ' · было в последнем коммите';
    el.classList.remove('go-in');
    cardPlace(el, $('rvCode'), line, 0, long => { $('rvHint').textContent = 'Enter откатить' + (long ? ' · ↑ ↓ листать' : '') + ' · Esc закрыть'; });
    const right = Math.min(innerWidth, hero.getBoundingClientRect().right) - 8;   // the button stands out of the card on the right; with no room for it there it goes inside
    if ($('rvGo').getBoundingClientRect().right > right) el.classList.add('go-in');
  },
  done() {
    if (matchMedia('(prefers-reduced-motion: reduce)').matches) return rvClose(false);
    $('rv').classList.add('done'); rv.t = setTimeout(() => rvClose(false), 650);   // the new lines drift left and fade, the old ones light up (revert.css)
  },
  shut() {},
};
function rvOpen(h) {
  if (toolStop(false, true) || !cur || typeof cur.head !== 'string') return;
  clearTimeout(rv.t); rv.busy = false; if (pkOn()) peekClose(); dfClose();
  const look = rvLookNow(); if (look !== rv.look) { rv.look.shut(); rv.look = look; }
  const d = cur, v = ta.value, el = $('rv'); rv.d = d; rv.h = h; rv.v = v; rv.head = d.head; el.classList.remove('done'); el.hidden = false;
  look.fill(h, d.head.split('\n'), v.split('\n')); look.place(h);
}
function rvClose(back) {
  clearTimeout(rv.t); rv.busy = false; const el = $('rv'); if (el.hidden) return;
  el.hidden = true; el.classList.remove('done'); $('rvCode').textContent = ''; rv.look.shut(); if (back && cur) ta.focus({ preventScroll: true });
}
function rvGo() {
  const d = rv.d, h = rv.h, el = $('rv'), look = rv.look; if (!h || el.hidden || rv.busy) return;
  if (d !== cur || ta.value !== rv.v || d.head !== rv.head || typeof d.head !== 'string') return rvClose(true);   // the text or the committed text moved on under the card: nothing to put back from it
  const v = rv.v, B = v.split('\n'), w = B.slice(0, h.b).concat(rv.head.split('\n').slice(h.a, h.a + h.na), B.slice(h.b + h.nb)).join('\n');
  const at = Math.min(w.length, h.b ? B.slice(0, h.b).join('\n').length + 1 : 0), y = edBody.scrollTop, x = edBody.scrollLeft;
  rv.busy = true; swapText(w, () => [at, at]);                // one step of its own in the history, the caret at the start of the stretch
  marksNow(d); if (look.keep) { edBody.scrollTop = y; edBody.scrollLeft = x; } else reveal(); draw();   // put back before draw(): the scale of «камин» never sees the other place
  look.done(h);
}
function rvPress(e) {                                                                       // a press on a mark; true: it was one
  if (e.button || e.metaKey || e.ctrlKey || e.altKey || e.shiftKey || !rvLookNow().hit(e)) return false;
  e.preventDefault(); marksNow(); const look = rvLookNow(), h = look.hit(e), o = rv.h; if (!h) return true;   // the marks are counted afresh: the last keystroke may not be in them yet
  if (look.twice && !$('rv').hidden && rv.d === cur && o.b === h.b && o.nb === h.nb && o.na === h.na) rvClose(true); else rvOpen(h);   // by the numbers: marksNow makes the stretches anew
  return true;
}
ta.addEventListener('mousedown', rvPress);
spotHover.push(at => ta.classList.toggle('on-mark', !!at && rvLookNow().over(at)));   // the hand over a mark (revert.css), once per frame
$('rv').addEventListener('keydown', e => { if (!sess) cardKey(e, $('rvCode'), rvClose, !(e.metaKey || e.ctrlKey || e.altKey) && rvGo); });   // sess: the session card has the keyboard (net.js)
$('rv').addEventListener('focusout', e => { if (!rv.busy && !$('rv').contains(e.relatedTarget) && document.hasFocus()) rvClose(); });   // anything else taking the keyboard closes it
$('rvX').addEventListener('click', () => rvClose(true)); $('rvGo').addEventListener('click', rvGo);
addEventListener('resize', () => rvClose());
