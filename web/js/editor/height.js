'use strict';
// ---- how tall the code area is: Cmd+E (Ctrl+E on Windows) steps round the sizes, typing.js ----
// EDH: percent of the screen height; the step after them is the whole window (`html.edfull`: the code area lies over
// everything else on an opaque background, the scene stops drawing, an open terminal hides and comes back with the next step
// or with its own key, which also returns the first height — terminal.js; the beacon's caption moves into a corner — code.css)
const EDH = [52, 70];
let edHi = Math.min(EDH.length, Math.max(0, +lsGet('beacon-edh', 0) || 0));
function setEdH(i, quiet) {
  edHi = (i + EDH.length + 1) % (EDH.length + 1); edFull = edHi === EDH.length;
  document.documentElement.classList.toggle('edfull', edFull); document.documentElement.classList.toggle('ed70', edHi === 1); document.documentElement.style.setProperty('--edh', edFull ? '100vh' : EDH[edHi] + 'vh'); lsSet('beacon-edh', edHi); if (!quiet) tmRefit();
  if (edFull && document.activeElement === tmIn && cur) ta.focus({ preventScroll: true });   // the terminal is hidden under it, still open (code.css)
  if (!quiet) { try { kmRow(); kmPad(); mapLayout(); rescan(); reveal(); draw(); kick(); } catch (e) {} flash('поле кода · ' + (edFull ? 'всё окно' : EDH[edHi] + '% экрана')); }
}
setEdH(edHi, true);
