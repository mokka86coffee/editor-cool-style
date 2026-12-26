'use strict';
// ---- code folding (З13): the one source of what is folded ----
// The text box shows the text without the hidden lines; everything else on the page goes on asking `ta` for the whole document and for places
// in it. FOLD.list — the folded blocks { a, n }: line `a` of the document (from 0) is the header, the `n` lines after it are hidden; in the order
// of the file, never one inside another. ver grows with every change of the list; doc — the whole text, nat — what is in the box now;
// moves — how many times an edit was carried from the box into doc (for the checks of the price).
// Beside a and n a block keeps where its hidden text is in doc: s — the offset of the first hidden line, len — its length, the last line break
// included; so s - 1 is the end of the header and s + len the start of the row after the block. The list is the `folds` of the document d on
// screen (docs.js), a new array at every change; foldDoc of a document out of sight is the text its folds were counted for.
// Only foldClose folds: for a click (foldToggle) and after the formatter (foldBack); the signs and the plates a mouse presses are in fold-mark.js. A file with a merge conflict is never folded: foldClose refuses, and
// cfBlocks (tools/conflict.js) opens all when the blocks come. The plan: Документация/Архитектура/Сворачивание кода — план.md. A layer over the
// code stands at rowOf(line) * LH and reads the line under the mouse by lineOf; one that keeps its place has FOLD.ver in its key. Loaded before view.js,
// whose draw() asks for the rows, and before conflict.js, which puts its own `value` over the one of here.
const FOLD = { list: [], ver: 0, doc: '', nat: '', moves: 0, d: null };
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
// ---- the text ----
const FN = {}; for (const k of ['value', 'selectionStart', 'selectionEnd']) FN[k] = Object.getOwnPropertyDescriptor(HTMLTextAreaElement.prototype, k);   // the native members
for (const k of ['setSelectionRange', 'setRangeText']) FN[k] = HTMLTextAreaElement.prototype[k];
const foldGet = k => FN[k].get.call(ta), foldLf = t => t.split('\n').length - 1;
// a place in the box → in the document. At a seam (the start of the row after a block) it is the place after the hidden text; end — before it:
// so for the end of a changed stretch, and a line break taken out right before the hidden text never takes that text along
function foldDocAt(x, end) { for (const b of FOLD.list) { if (end ? x <= b.s : x < b.s) break; x += b.len; } return x; }
function foldNatAt(x) {                                                                    // the other way; a hidden place is the end of the header
  let hid = 0; for (const b of FOLD.list) { if (x < b.s) break; if (x < b.s + b.len) return b.s - 1 - hid; hid += b.len; }
  return x - hid;
}
function foldList(l) {
  const was = FOLD.ver; if (l.length !== FOLD.list.length || l.some((b, i) => b.a !== FOLD.list[i].a || b.n !== FOLD.list[i].n)) FOLD.ver++;
  FOLD.list = l; if (FOLD.d) FOLD.d.folds = l; if (was !== FOLD.ver) edHeight();
}
// The blocks after [p, e) of the text `was` is replaced with ins: those below are moved, those the change touches are gone. A line break put in
// at the end of a header touches the block too: the hidden lines would hang on another line
function foldMove(list, was, p, e, ins) {
  const by = ins.length - (e - p), ln = foldLf(ins) - foldLf(was.slice(p, e)), out = [];
  for (const b of list) {
    if (e < b.s - 1 || (e === b.s - 1 && !ins.includes('\n'))) out.push({ a: b.a + ln, n: b.n, s: b.s + by, len: b.len });
    else if (p >= b.s + b.len) out.push(b);
  }
  return out;
}
function foldPut() {                                                                       // doc without the hidden text goes into the box
  let t = '', at = 0; for (const b of FOLD.list) { t += FOLD.doc.slice(at, b.s); at = b.s + b.len; }
  t += FOLD.doc.slice(at); FOLD.nat = FOLD.list.length ? t : ''; if (!FOLD.list.length) FOLD.doc = '';
  if (foldGet('value') === t) return;
  const y = edBody.scrollTop, x = edBody.scrollLeft; FN.value.set.call(ta, t); edBody.scrollTop = y; edBody.scrollLeft = x;   // WebKit scrolls to the top at a new value
}
function foldSel(a, b, dir) { FN.setSelectionRange.call(ta, foldNatAt(a), foldNatAt(b), dir); }
// П2: what the browser changed in the box since the last look is carried into doc. The text right of the caret is unchanged after typing, paste and
// deletion, so the tail is matched from there first: a line pasted into its like would otherwise seem to stand on the other side of a seam.
function foldCarry() {
  if (!FOLD.list.length) return; const v = foldGet('value'), w = FOLD.nat; if (v === w) return;
  FOLD.moves++; const m = Math.min(v.length, w.length), sel = [foldGet('selectionStart'), foldGet('selectionEnd')], dir = ta.selectionDirection;
  const p = sameHead(w, v, m - sameTail(w, v, Math.min(m, v.length - sel[1]))), q = sameTail(w, v, m - p), e = w.length - q, ins = v.slice(p, v.length - q);
  const P = foldDocAt(p), E = e === p ? P : foldDocAt(e, true), was = FOLD.doc, doc = was.slice(0, P) + ins + was.slice(E), l = foldMove(FOLD.list, was, P, E, ins);
  const [a, b] = sel.map(x => x < p ? foldDocAt(x) : x <= p + ins.length ? P + x - p : doc.length - was.length + foldDocAt(x - p - ins.length + e));
  const gone = l.length < FOLD.list.length; foldList(l); FOLD.doc = doc; FOLD.nat = v;
  if (gone) { foldPut(); foldSel(a, b, dir); }
}
// ---- folding ----
const foldAt = i => FOLD.list.find(b => b.a === i) || null;
// the line that closes the last bracket line i leaves open; -1: no such bracket, no pair, or nothing between. far: how many lines to look through; the
// pair not met in them is taken to be there, and the answer is the last of them
function foldEnd(i, far = Infinity) {
  const v = ta.value, st = []; for (const [, c] of bmLine(i, v)) if ('([{'.includes(c)) st.push(c); else if (BM_MATE[c] === st[st.length - 1]) st.pop();
  const o = st.pop(), z = BM_MATE[o]; if (!o) return -1;
  for (let j = i + 1, d = 1, m = Math.min(nLines, i + far); j < m; j++) for (const [, c] of bmLine(j, v)) if (c === o) d++; else if (c === z && !--d) return j > i + 1 ? j : -1;
  return i + far < nLines ? i + far : -1;
}
// folds the block of line i, or opens it. Folded blocks inside go from the list: opened again, the outer one shows them open. The caret goes from
// the hidden lines to the end of the header. The answer: whether anything changed
function foldToggle(i) {
  foldCarry(); const b = foldAt(i); if (b) { foldOpen(b.s, b.s); draw(); return true; }
  if (!foldClose([i])) return false; draw(); return true;
}
function foldClose(lines) {                                                                // folds the blocks of these lines, those that can be; draws nothing
  if (!cur || cfBlocks().length) return false; let l = FOLD.list;
  for (const i of lines) {
    if (i < 0 || i >= nLines || l.some(b => i >= b.a && i <= b.a + b.n)) continue; const e = foldEnd(i); if (e < 0) continue;
    l = [...l.filter(b => b.a < i || b.a >= e), { a: i, n: e - i - 1, s: starts[i + 1], len: starts[e] - starts[i + 1] }].sort((x, y) => x.a - y.a);
  }
  if (l === FOLD.list) return false;
  const doc = ta.value, sel = [ta.selectionStart, ta.selectionEnd], dir = ta.selectionDirection;
  FOLD.d = cur; foldList(l); FOLD.doc = doc; foldPut(); foldSel(...sel, dir); return true;
}
// The formatter's text comes as an edit, and that opens what it touches: foldKeep remembers the headers before it, foldBack folds them again after it. A header above
// or below the changed lines is found by its place; one among them by its text, the indent aside: of several alike the one of the same number, and when there are more
// or fewer of them now, the nearest to where it would stand. A header the formatter wrote anew stays open
function foldKeep() { return FOLD.list.length ? { was: ta.value, at: FOLD.list.map(b => b.a) } : null; }
function foldBack(k) {
  if (!k) return; const A = k.was.split('\n'), B = ta.value.split('\n'), m = Math.min(A.length, B.length); let p = 0, q = 0;
  while (p < m && A[p] === B[p]) p++; while (q < m - p && A[A.length - 1 - q] === B[B.length - 1 - q]) q++;
  const ea = A.length - q, eb = B.length - q, like = (L, t, e) => { const o = []; for (let i = p; i < e; i++) if (L[i].trim() === t) o.push(i); return o; };
  foldClose(k.at.map(i => {
    if (i < p) return i; if (i >= ea) return i + eb - ea;
    const t = A[i].trim(), a = like(A, t, ea), b = like(B, t, eb), y = p + (i - p) * (eb - p) / (ea - p);
    return a.length === b.length ? b[a.indexOf(i)] : b.length ? b.reduce((x, j) => Math.abs(j - y) < Math.abs(x - y) ? j : x) : -1;
  }));
}
function foldOpen(p, q) {                                                                  // opens the blocks whose hidden text meets the places p…q of the document
  foldCarry(); const l = FOLD.list.filter(b => p >= b.s + b.len || q < b.s); if (l.length === FOLD.list.length) return;
  const a = ta.selectionStart, b = ta.selectionEnd, dir = ta.selectionDirection; foldList(l); foldPut(); foldSel(a, b, dir);
}
// П3: before an edit the blocks the selection touches are opened: it goes through one, or stands at the end of a header or at the start of the row
// after. The browser takes the box as it is after `beforeinput`, so the edit itself needs no repeating; document.execCommand sends no such event,
// so insert() (typing.js) calls it too
function foldTouch() { if (FOLD.list.length) foldOpen(ta.selectionStart - 1, ta.selectionEnd + 1); }
// All is opened: also when a conflict comes. A word, a line, a replacement by the browser (the spelling), a composition: how far it goes is not known here, in Safari a word may end over the seam
function foldAll() { if (FOLD.list.length) foldOpen(0, Infinity); }
ta.addEventListener('beforeinput', e => {
  if (!FOLD.list.length || e.inputType.startsWith('history')) return;
  if (/^delete(Word|(Entire)?SoftLine|HardLine)|^insertReplacement/.test(e.inputType)) foldAll(); else foldTouch();
});
ta.addEventListener('compositionstart', foldAll);                                          // a composition cannot be cancelled, and the box must not be written during it
ta.addEventListener('cut', foldTouch);                                                     // before the browser copies: the whole text goes to the clipboard, and the rest is a plain edit
ta.addEventListener('dragenter', () => { if (FOLD.list.length) { foldAll(); queueDraw(); } });   // text dragged with the mouse: all is opened before the place of the drop is known; the drop may never come, so it is drawn here
ta.addEventListener('copy', e => {                                                         // П6: through a block the whole text is copied, and nothing is opened
  const a = ta.selectionStart, b = ta.selectionEnd; if (!FOLD.list.some(f => a < f.s && b >= f.s + f.len) || !e.clipboardData) return;
  e.preventDefault(); e.clipboardData.setData('text/plain', ta.value.slice(a, b));
});
// ---- the text box ----
// The five members through which the page reads and writes the text and the places in it, on `ta` itself: always the whole document. With nothing
// folded they are the native ones, straight (П1): no comparison, no copy.
{
  const own = (k, d) => Object.defineProperty(ta, k, { configurable: true, ...d });
  own('value', { get() { if (FOLD.list.length) { foldCarry(); if (FOLD.list.length) return FOLD.doc; } return FN.value.get.call(this); },
    set(x) {                                                                               // П5: another document brings its blocks; in the same one those out of the changed stretch stay
      const l0 = FOLD.list.length; if (!l0 && (!cur || cur === FOLD.d || !cur.folds.length)) return FN.value.set.call(this, x);
      foldCarry(); if (cur !== FOLD.d) { if (FOLD.d) FOLD.d.foldDoc = FOLD.doc; FOLD.d = null; foldList(cur ? cur.folds : []); FOLD.d = cur; FOLD.doc = cur && cur.foldDoc || ''; }
      const t = String(x ?? '').replace(/\r\n?/g, '\n'), was = FOLD.doc;
      if (FOLD.list.length && t !== was) { const m = Math.min(t.length, was.length), p = sameHead(was, t, m), q = sameTail(was, t, m - p); foldList(foldMove(FOLD.list, was, p, was.length - q, t.slice(p, t.length - q))); }
      FOLD.doc = t; foldPut();
    } });
  for (const k of ['selectionStart', 'selectionEnd']) own(k, { get() { if (!FOLD.list.length) return FN[k].get.call(this); foldCarry(); return foldDocAt(FN[k].get.call(this)); },
    set(x) { if (!FOLD.list.length) return FN[k].set.call(this, x); const s = k === 'selectionStart'; this.setSelectionRange(s ? x : Math.min(this.selectionStart, x), s ? Math.max(this.selectionEnd, x) : x, this.selectionDirection); } });
  own('setSelectionRange', { writable: true, value(...a) {                                 // П4: an end in the hidden text opens its block
    if (!FOLD.list.length) return FN.setSelectionRange.apply(this, a);                     // ...a: the count of arguments means something to both
    foldCarry(); const n = this.value.length, q = Math.min(a[1] >>> 0, n), p = Math.min(a[0] >>> 0, q); foldOpen(p, p); foldOpen(q, q); foldSel(p, q, a[2]);
  } });
  own('setRangeText', { writable: true, value(...a) { if (FOLD.list.length) foldOpen(0, Infinity); return FN.setRangeText.apply(this, a); } });   // only a spare way of insert(): all is opened
}
