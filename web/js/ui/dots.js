'use strict';
/* ---------- the shared waiting dots (Live-запуск, Ш0/Ш2): three dots inside a button, lit in turn (one, two, three, again); no words ----------
   waitDots(el, on): on — the dots are there and moving, off — hidden (the animation stops with them). The three <i> are put in once.
   The motion is CSS only (opacity), no timers here. Not called anywhere yet. */
function waitDots(el, on) {
  if (!el) return;
  let w = el.querySelector(':scope > .wdots');
  if (on && !w) { w = document.createElement('span'); w.className = 'wdots'; w.setAttribute('aria-hidden', 'true'); w.innerHTML = '<i></i><i></i><i></i>'; el.appendChild(w); }
  if (w) w.hidden = !on;
  el.classList.toggle('waiting', !!on);
}
