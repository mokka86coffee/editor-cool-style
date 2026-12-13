'use strict';
// ---- how tall the code area is: Alt+E steps through, Alt+Shift+E steps back ----
const EDH = [52, 70, 90];                                                                  // percent of the screen height
let edHi = Math.min(EDH.length - 1, Math.max(0, +lsGet('beacon-edh', 0) || 0));
function setEdH(i, quiet) {
  edHi = (i + EDH.length) % EDH.length; document.documentElement.style.setProperty('--edh', EDH[edHi] + 'vh'); lsSet('beacon-edh', edHi);
  if (!quiet) { try { rescan(); reveal(); draw(); kick(); } catch (e) {} flash('поле кода · ' + EDH[edHi] + '% экрана'); }
}
setEdH(edHi, true);
