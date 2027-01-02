'use strict';
// ---- «камин»: the code outside a few lines goes pale: a mask on #hl, which the code is painted in, so no row is touched. One for all that need it: the functions (dial.js, .42), later the list of the errors (.27) and the search ----
// kmDim(a, b, power, move): the lines a … b (from 0) in full strength, the rest at `power`, 26 px between them; move: the edges go there in .45 s (another function), else at once (a key, Enter: the edge must not lag behind the code).
// kmDim(null): all of it in full strength, at once. The edges are kept in the coordinates of the file (--kda, --kdb), the place of the painted block apart (--kdt): a scroll inside a block of 16 lines writes nothing, the mask
// rides with #hl; another block is one number. The strokes of the errors do not go pale: a small window in the mask for each (--kdx). While the search over the code or the window of a package have the code (pkHook), it is off.
// The caret and the selection are in #ta, they stay bright. At rest no frame and no timer. Loaded after view.js, before dial.js ----
try { for (const [n, v] of [['--kda', '0px'], ['--kdb', '0px'], ['--kdt', '0px']]) CSS.registerProperty({ name: n, syntax: '<length>', inherits: false, initialValue: v }); CSS.registerProperty({ name: '--kdw', syntax: '<number>', inherits: false, initialValue: '1' }); CSS.registerProperty({ name: '--kdx', syntax: '*', inherits: false, initialValue: 'none' }); } catch (e) {}   // not inherited: else each of them would count the styles of every painted row
const kmDm = { at: null, on: false, was: {}, writes: 0 };                                    // at: [a, b, power] asked for; on: the mask is there; was: what is written; writes: for the tests
function kmDimPut(k, v) { if (kmDm.was[k] === v) return; kmDm.was[k] = v; kmDm.writes++; hl.style.setProperty(k, v); }
function kmDim(a, b, power, move) { kmDm.at = a === null ? null : [a, b, power]; kmDimSync(move); }
function kmDimSync(move) {
  const on = !!kmDm.at && !pkHook && kmOn(), fresh = on && !kmDm.on;
  if (on !== kmDm.on) { kmDm.on = on; edIn.classList.toggle('km-dim', on); if (!on) { edIn.classList.remove('km-go'); stick.classList.remove('km-lo'); for (const k in kmDm.was) hl.style.removeProperty(k); kmDm.was = {}; } }
  if (!on) return; const [a, b, power] = kmDm.at, A = rowOf(a) * LH + 'px', B = (rowOf(b) + 1) * LH + 'px', go = move === true && !kmCalm.matches;
  kmDimPut('--kdt', hlTop * LH + 'px'); kmDimPut('--kdw', String(power)); kmDimPut('--kdx', kmDimErrs(a, b));
  if (kmDm.was['--kda'] !== A || kmDm.was['--kdb'] !== B) {
    if (fresh && go) { edIn.classList.remove('km-go'); kmDimPut('--kda', drawTop + 'px'); kmDimPut('--kdb', drawTop + drawView + 'px'); getComputedStyle(hl).getPropertyValue('--kda'); }   // it comes: from the edges of the screen
    edIn.classList.toggle('km-go', go); kmDimPut('--kda', A); kmDimPut('--kdb', B);
  }
  const top = lineOf(Math.max(0, Math.floor(drawTop / LH))), lo = !stick.hidden && (top < a || top > b); if (lo !== stick.classList.contains('km-lo')) stick.classList.toggle('km-lo', lo);   // the pinned headers are not in #hl: bright only over the lines of the function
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
drawAfter.push(() => { if (kmDm.at) kmDimSync(); });
