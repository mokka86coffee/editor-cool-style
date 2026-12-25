'use strict';
// The menu on the left is folded into a star (#sideStar): the mouse on it unfolds the rows, they stay while the mouse is in the menu and fold SIDE_HOLD ms
// after it has left. html.side-open: unfolded by the mouse or by the first load ever; html.side-pin (beacon-sidepin at this address, the tests): always
// unfolded, no listeners. No class: folded. The rows keep their places (only opacity, css/side.css); at rest nothing runs here. sideShown: captions.js.
let SIDE_HOLD = 15000, sideT = 0;
function sideOpen() {
  clearTimeout(sideT); sideT = 0;
  if (sideShown()) return;
  const t = $('tabs'), h = t.offsetHeight;
  document.documentElement.classList.add('side-open'); $('side').style.setProperty('--tabgap', Math.max(0, h - t.offsetHeight) + 'px'); const on = t.querySelector('.tab.on'); if (on) on.scrollIntoView({ block: 'nearest' }); sideClip(); if (sideFitDue) sideFitSoon();
}
function sideShut() {
  sideT = 0; document.documentElement.classList.remove('side-open');
  const a = document.activeElement; if (a && a.closest('#side') && !a.closest('#tabs')) $('ta').focus({ preventScroll: true });
  setTimeout(sideClip, 200);                                                              // once the rows have gone out: the running text does not run over them
}
function sideLeave() { clearTimeout(sideT); sideT = setTimeout(sideShut, SIDE_HOLD); }
{
  const side = $('side');
  // the star and the rows; the empty place beside the rows only while they are shown; the file tabs are not the menu
  const inMenu = e => !!(e && e.closest && e.closest('#side') && !e.closest('#tabs') && (e !== side || sideShown()));
  if (lsGet('beacon-sidepin', 0)) { document.documentElement.classList.add('side-pin'); sideClip(); sideFitSoon(); }
  else {
    side.addEventListener('mouseover', e => { if (inMenu(e.target)) sideOpen(); });
    side.addEventListener('mouseout', e => { if (sideShown() && inMenu(e.target) && !inMenu(e.relatedTarget)) sideLeave(); });
    if (!lsGet('beacon-sideseen', 0)) { lsSet('beacon-sideseen', 1); sideOpen(); sideLeave(); }   // the first load: seen going into the star
  }
}
