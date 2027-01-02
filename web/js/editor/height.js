'use strict';
// ---- how tall the code area is: Cmd+E (Ctrl+E on Windows) steps round the sizes, typing.js ----
// EDH: percent of the screen height; the step after them is the whole window (`html.edfull`: the code area lies over
// everything else on an opaque background, the scene stops drawing, an open terminal hides and comes back with the next step
// or with its own key, which also returns the first height — terminal.js; the beacon's caption moves into a corner — code.css)
// «камин» has two places: down to the bottom of the window (kamin.css) and the whole window, whatever step is asked for. The step of the other themes waits in edWas
// meanwhile and comes back; it is kept in the same number, 2 + step, so a reload does not lose it
const EDH = [52, 70];
let edHi = Math.max(0, +lsGet('beacon-edh', 0) || 0), edWas = Math.min(EDH.length - 1, Math.max(0, edHi - EDH.length)); edHi = Math.min(EDH.length, edHi);
function setEdH(i, quiet) {
  const km = !quiet && !!SC().kamin && !narrow; if (km) i = edFull ? edWas : EDH.length; if (!quiet) edWas = km && !edFull ? edHi : 0;
  edHi = (i + EDH.length + 1) % (EDH.length + 1); edFull = edHi === EDH.length;
  document.documentElement.classList.toggle('edfull', edFull); document.documentElement.classList.toggle('ed70', edHi === 1); document.documentElement.style.setProperty('--edh', edFull ? '100vh' : EDH[edHi] + 'vh'); lsSet('beacon-edh', edFull ? EDH.length + edWas : edHi); if (!quiet) tmRefit();
  if (edFull && document.activeElement === tmIn && cur) ta.focus({ preventScroll: true });   // the terminal is hidden under it, still open (code.css)
  if (!quiet) { try { kmRow(); kmPad(); mapLayout(); rescan(); reveal(); draw(); kick(); } catch (e) {} flash('поле кода · ' + (edFull ? 'всё окно' : km ? 'до низа окна' : EDH[edHi] + '% экрана')); }
}
setEdH(edHi, true);
