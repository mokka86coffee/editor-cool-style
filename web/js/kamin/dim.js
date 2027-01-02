'use strict';
// ---- «камин»: the code outside a few lines goes pale: a mask on #hl, which the code is painted in, so no row is touched. One for all that need it: the functions (dial.js, .42), later the list of the errors (.27) and the search ----
// kmDim(a, b, power, move): the lines a … b (from 0) in full strength, the rest at `power`, 26 px between them; move: the edges go there in .45 s (another function), else at once (a key, Enter: the edge must not lag behind the code).
// kmDim(null): all of it in full strength, at once. The edges are kept in the coordinates of the file (--kda, --kdb), the place of the painted block apart (--kdt): a scroll inside a block of 16 lines writes nothing, the mask
// rides with #hl; another block is one number. The strokes of the errors do not go pale: a small window in the mask for each (--kdx). While the search over the code or the window of a package have the code (pkHook), it is off.
// kmDim(0, 0, power, false, words): no line is bright but the words with an error and their strokes; words: 'error', 'warn' — of this kind alone — or 'all' (the list of the errors, err-disc.js).
// The caret and the selection are in #ta, they stay bright. At rest no frame and no timer. Loaded after view.js, before dial.js ----
try { for (const [n, v] of [['--kda', '0px'], ['--kdb', '0px'], ['--kdt', '0px']]) CSS.registerProperty({ name: n, syntax: '<length>', inherits: false, initialValue: v }); CSS.registerProperty({ name: '--kdw', syntax: '<number>', inherits: false, initialValue: '1' }); CSS.registerProperty({ name: '--kdx', syntax: '*', inherits: false, initialValue: 'none' }); } catch (e) {}   // not inherited: else each of them would count the styles of every painted row
const kmDm = { at: null, find: null, on: false, was: {}, writes: 0 };                                    // at: [a, b, power] asked for; on: the mask is there; was: what is written; writes: for the tests
function kmDimPut(k, v) { if (kmDm.was[k] === v) return; kmDm.was[k] = v; kmDm.writes++; hl.style.setProperty(k, v); }
function kmDim(a, b, power, move, words) { kmDm.at = a === null ? null : words ? [a, b, power, words] : [a, b, power]; kmDimSync(move); }
// the search in the file (find.js): all the code goes pale but the words found. lit: windows of the mask for them, as --kdx, their places in the file less --kdt. It is over whatever kmDim asks for, which comes back when it is gone; null: gone
function kmDimFind(power, lit) { kmDm.find = power === null ? null : [power, lit]; kmDimSync(); }
function kmDimSync(move) {
  const on = !!(kmDm.at || kmDm.find) && !pkHook && kmOn(), fresh = on && (!kmDm.on || kmDm.was['--kda'] === KM_DFAR);
  if (on !== kmDm.on) { kmDm.on = on; edIn.classList.toggle('km-dim', on); if (!on) { edIn.classList.remove('km-go'); stick.classList.remove('km-lo'); for (const k in kmDm.was) hl.style.removeProperty(k); kmDm.was = {}; } }
  if (!on) return;
  if (kmDm.find) { edIn.classList.remove('km-go'); stick.classList.remove('km-lo'); kmDimPut('--kdt', hlTop * LH + 'px'); kmDimPut('--kdw', String(kmDm.find[0])); kmDimPut('--kdx', kmDm.find[1]); kmDimPut('--kda', KM_DFAR); return kmDimPut('--kdb', KM_DFAR); }
  const [a, b, power, words] = kmDm.at, A = words ? KM_DFAR : rowOf(a) * LH + 'px', B = words ? KM_DFAR : (rowOf(b) + 1) * LH + 'px', go = move === true && !kmCalm.matches;
  kmDimPut('--kdt', hlTop * LH + 'px'); kmDimPut('--kdw', String(power)); kmDimPut('--kdx', words ? kmDimWords(words) : kmDimErrs(a, b));
  if (kmDm.was['--kda'] !== A || kmDm.was['--kdb'] !== B) {
    if (fresh && go) { edIn.classList.remove('km-go'); kmDimPut('--kda', drawTop + 'px'); kmDimPut('--kdb', drawTop + drawView + 'px'); getComputedStyle(hl).getPropertyValue('--kda'); }   // it comes: from the edges of the screen
    edIn.classList.toggle('km-go', go); kmDimPut('--kda', A); kmDimPut('--kdb', B);
  }
  const top = lineOf(Math.max(0, Math.floor(drawTop / LH))), lo = !stick.hidden && (!!words || top < a || top > b); if (lo !== stick.classList.contains('km-lo')) stick.classList.toggle('km-lo', lo);   // the pinned headers are not in #hl: bright only over the lines of the function
}
const KM_DFAR = '-99px';                                                                     // the bright lines are out of the file
function kmDimWords(kind) {                                                                   // two windows for each word with an error that is painted: the word, 1 px wider on each side, and its stroke; no place in the line — the whole of it
  const out = [], all = '#000, #000', at = {}; hlRows.forEach((h, k) => { for (const s of h.el.getElementsByTagName('s')) {
    const u = s.classList.contains('sp-u'); if (!u && !s.classList.contains('sp-line') || kind !== 'all' && !s.classList.contains(kind)) continue;
    const y = (hlTop + k) * LH, x = parseFloat(s.style.left) + 16, w = parseFloat(s.style.width), key = [y, x, w].join(); if (at[key]) continue; at[key] = 1;
    out.push(u ? `linear-gradient(${all}) ${(x - 1).toFixed(1)}px calc(${y}px - var(--kdt)) / ${(w + 2).toFixed(1)}px ${LH}px no-repeat` : `linear-gradient(${all}) 0 calc(${y}px - var(--kdt)) / 100% ${LH}px no-repeat`);
    if (u) out.push(`linear-gradient(${all}) ${(x - 4).toFixed(1)}px calc(${y + LH / 2 + 6.5}px - var(--kdt)) / ${(w + 8).toFixed(1)}px 8px no-repeat`);
  } });
  return out.join(', ') || 'none';
}
function kmDimErrs(a, b) {                                                                    // the strokes of the errors outside a … b, from what is painted: their own numbers, no layout is read
  const L = hl.getElementsByTagName('s'); if (!L.length) return 'none'; const out = [];
  for (const s of L) {
    const u = s.classList.contains('sp-u'); if (!u && !s.classList.contains('sp-line')) continue;
    const r = hlTop + hlRows.findIndex(h => h.el === s.parentNode), i = lineOf(r); if (i >= a && i <= b) continue;
    const y = `calc(${r * LH + LH / 2 + 6.5}px - var(--kdt))`; out.push(u ? `linear-gradient(#000, #000) ${(parseFloat(s.style.left) + 12).toFixed(1)}px ${y} / ${(parseFloat(s.style.width) + 8).toFixed(1)}px 8px no-repeat` : `linear-gradient(#000, #000) 0 ${y} / 100% 4px no-repeat`);
  }
  return out.join(', ') || 'none';
}
drawAfter.push(() => { if (kmDm.at || kmDm.find) kmDimSync(); });
