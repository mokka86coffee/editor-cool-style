'use strict';
// ---- code folding (З13): the one source of what is folded ----
// The text box shows the text without the hidden lines; everything else on the page goes on asking `ta` for the whole document and for places
// in it. FOLD.list — the folded blocks { a, n }: line `a` of the document (from 0) is the header, the `n` lines after it are hidden; in the order
// of the file, never one inside another. ver grows with every change of the list; doc — the whole text, nat — what is in the box now;
// moves — how many times an edit was carried from the box into doc (for the checks of the price).
// Ш1 of the plan (Документация/Архитектура/Сворачивание кода — план.md): nothing can be folded yet, the list is always empty.
// Loaded before view.js, whose draw() asks for the rows, and before conflict.js, which puts its own `value` over the one of here.
const FOLD = { list: [], ver: 0, doc: '', nat: '', moves: 0 };
// a line of the document ↔ a row of the screen, both from 0; a hidden line has the row of its header
function rowOf(i) {
  if (!FOLD.list.length) return i;
  let hid = 0;                                                                            // the hidden lines above
  for (const b of FOLD.list) { if (i <= b.a) break; if (i <= b.a + b.n) return b.a - hid; hid += b.n; }
  return i - hid;
}
function lineOf(r) {
  if (!FOLD.list.length) return r;
  for (const b of FOLD.list) { if (r <= b.a) break; r += b.n; }                           // r is a line already past the blocks gone through
  return r;
}
function nRows() { let n = nLines; for (const b of FOLD.list) n -= b.n; return n; }
// The five members of the text box through which the page reads and writes the text and the places in it, on `ta` itself. With nothing folded they
// are the native ones, straight: no comparison, no copy. The rules for a folded text (П2–П5 of the plan) come here in Ш2.
{
  const P = HTMLTextAreaElement.prototype, own = (k, d) => Object.defineProperty(ta, k, { configurable: true, ...d });
  for (const k of ['value', 'selectionStart', 'selectionEnd']) { const p = Object.getOwnPropertyDescriptor(P, k); own(k, { get() { return p.get.call(this); }, set(x) { p.set.call(this, x); } }); }
  for (const k of ['setSelectionRange', 'setRangeText']) { const f = P[k]; own(k, { writable: true, value(...a) { return f.apply(this, a); } }); }   // ...a: the count of arguments means something to both
}
