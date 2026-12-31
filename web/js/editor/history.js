'use strict';
// ---- undo that belongs to the file, not to the text box: it survives switching tabs ----
let selWas = null;
ta.addEventListener('beforeinput', e => {
  if (e.inputType === 'historyUndo' || e.inputType === 'historyRedo') { e.preventDefault(); return histStep(e.inputType === 'historyRedo' ? 1 : -1); }
  selWas = [ta.selectionStart, ta.selectionEnd];
});
// How many characters two texts share from the start, or from the end, up to max. Halving with whole pieces compared: walking the text one
// character at a time costs 2.4 ms a key in a file of 4900 lines.
function sameHead(a, b, max) { let n = 0; while (n < max) { const k = (n + max + 1) >> 1; if (a.slice(n, k) === b.slice(n, k)) n = k; else max = k - 1; } return n; }
function sameTail(a, b, max) { const A = a.length, B = b.length; let n = 0; while (n < max) { const k = (n + max + 1) >> 1; if (a.slice(A - k, A - n) === b.slice(B - k, B - n)) n = k; else max = k - 1; } return n; }
function histRecord() {
  const d = cur; if (!d) return; const a = d.last == null ? d.text : d.last, b = ta.value; if (a === b) return;
  const m = Math.min(a.length, b.length), p = sameHead(a, b, m), q = sameTail(a, b, m - p), ea = a.length - q, eb = b.length - q;
  const op = { p, del: a.slice(p, ea), ins: b.slice(p, eb), s0: selWas || [ea, ea], s1: [ta.selectionStart, ta.selectionEnd], t: performance.now() }, last = d.hist[d.hist.length - 1];
  selWas = null; d.last = b; d.redo.length = 0;
  if (last && !last.lock && op.t - last.t < 900) {                                         // a run of typing, or of backspaces, is one step
    if (!op.del && !last.del && op.ins.length === 1 && op.ins !== '\n' && op.p === last.p + last.ins.length && !(/\s/.test(last.ins.slice(-1)) && /\S/.test(op.ins))) { last.ins += op.ins; last.s1 = op.s1; last.t = op.t; return; }
    if (!op.ins && !last.ins && op.del.length === 1 && op.p + 1 === last.p) { last.del = op.del + last.del; last.p = op.p; last.s1 = op.s1; last.t = op.t; return; }
  }
  d.hist.push(op); if (d.hist.length > 800) d.hist.shift();
}
// swapText puts w in place of the current file's text as one step of the history of its own (one Cmd/Ctrl+Z gives the old text back).
// Only the part that differs is replaced, through insert, the way typing and paste go: the unsaved mark, the marks. caret(p, q) is where the
// caret goes, p and q being the lengths of the unchanged head and tail; sel0 is where undo puts it back (the same place when not given). fold: the folded blocks
// it opens on the way are folded again (foldBack, fold.js). Only the formatter gives fold, and its answer comes seconds after Cmd+S: when the keyboard is
// in another field by then (the palette, the terminal, the frame of git), the text is replaced without insert, which would take the focus to the code.
function swapText(w, caret, sel0, fold) {
  const d = cur, v = ta.value; if (!d || v === w) return;
  let p = 0, q = 0; const m = Math.min(v.length, w.length);
  while (p < m && v.charCodeAt(p) === w.charCodeAt(p)) p++;
  while (q < m - p && v.charCodeAt(v.length - 1 - q) === w.charCodeAt(w.length - 1 - q)) q++;
  const was = d.hist[d.hist.length - 1]; if (was) was.lock = true;                         // not glued to the typing before it
  const kept = fold ? foldKeep() : null;
  const at0 = document.activeElement;
  if (fold && at0 && at0 !== ta && at0 !== document.body) { ta.setRangeText(w.slice(p, w.length - q), p, v.length - q, 'end'); ta.dispatchEvent(new Event('input')); }
  else { ta.setSelectionRange(p, v.length - q); insert(w.slice(p, w.length - q)); }
  const at = caret(p, q); ta.setSelectionRange(at[0], at[1]); const op = d.hist[d.hist.length - 1]; if (op) { op.s0 = sel0 || at; op.s1 = at; op.lock = true; }
  foldBack(kept);
}
function histStep(dir) {
  const d = cur; if (!d) return; histRecord();
  const op = (dir < 0 ? d.hist : d.redo).pop(); if (!op) return;
  const v = ta.value, put = dir < 0 ? op.del : op.ins, gone = dir < 0 ? op.ins : op.del, sel = dir < 0 ? op.s0 : op.s1;
  op.lock = true; (dir < 0 ? d.redo : d.hist).push(op);
  ta.value = d.last = v.slice(0, op.p) + put + v.slice(op.p + gone.length); ta.setSelectionRange(Math.min(sel[0], ta.value.length), Math.min(sel[1], ta.value.length));
  ta.dispatchEvent(new Event('input')); reveal(); draw();
}

// ---- changed lines: the buffer against the last commit, as you type ----
function lineMarks(A, B, hunks) {                                                          // per line of B: 1 added, 2 changed, 4 lines were removed just above.
  // hunks (optional): gets every changed stretch as {a, na, b, nb}: lines a… of A (na of them) stand where lines b… of B (nb of them) stand; the stretches are the runs the marks show
  const out = new Uint8Array(B.length + 1); let s = 0, ea = A.length, eb = B.length;
  while (s < ea && s < eb && A[s] === B[s]) s++;
  while (ea > s && eb > s && A[ea - 1] === B[eb - 1]) { ea--; eb--; }
  const n = ea - s, m = eb - s, blk = (ai, bi, na, nb) => { for (let k = 0; k < nb; k++) out[bi + k] |= k < na ? 2 : 1; if (!nb && na) out[bi] |= 4; if (hunks && (na || nb)) hunks.push({ a: ai, na, b: bi, nb }); };
  if (!n || !m) { blk(s, s, n, m); return out; }
  const ids = new Map(), id = x => { let v = ids.get(x); if (v === undefined) ids.set(x, v = ids.size); return v; }, a = new Int32Array(n), b = new Int32Array(m);
  for (let i = 0; i < n; i++) a[i] = id(A[s + i]); for (let j = 0; j < m; j++) b[j] = id(B[s + j]);
  const MAX = Math.min(n + m, 500), off = MAX + 1, V = new Int32Array(2 * MAX + 3), trace = []; let found = -1;
  for (let d = 0; d <= MAX && found < 0; d++) {
    trace.push(V.slice());
    for (let k = -d; k <= d; k += 2) {
      let x = (k === -d || (k !== d && V[off + k - 1] < V[off + k + 1])) ? V[off + k + 1] : V[off + k - 1] + 1, y = x - k;
      while (x < n && y < m && a[x] === b[y]) { x++; y++; }
      V[off + k] = x; if (x >= n && y >= m) { found = d; break; }
    }
  }
  if (found < 0) { blk(s, s, n, m); return out; }                                             // too different to bother: the whole stretch is changed
  const delA = new Uint8Array(n), insB = new Uint8Array(m); let x = n, y = m;
  for (let d = found; d > 0; d--) {
    const Vp = trace[d], k = x - y, pk2 = (k === -d || (k !== d && Vp[off + k - 1] < Vp[off + k + 1])) ? k + 1 : k - 1, px = Vp[off + pk2], py = px - pk2;
    if (pk2 === k + 1) insB[py] = 1; else delA[px] = 1;
    x = px; y = py;
  }
  let i = 0, j = 0;
  while (i < n || j < m) {
    if (i < n && j < m && !delA[i] && !insB[j]) { i++; j++; continue; }
    let na = 0, nb = 0; const bj = j;
    for (;;) { if (i < n && delA[i]) { i++; na++; } else if (j < m && insB[j]) { j++; nb++; } else break; }
    if (!na && !nb) break;
    blk(s + i - na, s + bj, na, nb);
  }
  return out;
}
let marksT = 0;
const sameMarks = (a, b) => { if (!a || !b) return !a && !b; if (a.length !== b.length) return false; for (let i = 0; i < a.length; i++) if (a[i] !== b[i]) return false; return true; };
function marksNow(d) {                                                                     // a frame only for other marks; the same ones stay the same array, the minimap compares it by identity
  d = d || cur; if (!d) return;
  const h = d.hunks = [], mk = typeof d.head === 'string' ? lineMarks(d.head.split('\n'), (d === cur ? ta.value : d.text).split('\n'), h) : null;
  if (sameMarks(d.marks, mk)) return;
  d.marks = mk; if (d === cur) queueDraw();
}
function marksSoon() { clearTimeout(marksT); marksT = setTimeout(() => marksNow(), 140); }
async function headFetch(d) { if (!online) return; d.headStale = false; const my = d.headSeq = (d.headSeq || 0) + 1; try { const r = await call('githead', { path: d.path }); if (my !== d.headSeq) return; const h = r.none ? null : r.text; if (h !== d.head) { d.head = h; marksNow(d); } } catch (e) { if (my === d.headSeq) d.headStale = true; } }   // the server may answer in another order: only the request sent last counts
on('repo', () => { if (cur && cur.headStale) headFetch(cur); });                              // HEAD that could not be read: again at the next event or focus
on('repo:head', () => { for (const d of order) d === cur ? headFetch(d) : d.headStale = true; });   // the marks of a tab out of sight are read when it is shown (show in docs.js)
ta.addEventListener('input', () => { histRecord(); marksSoon(); });
