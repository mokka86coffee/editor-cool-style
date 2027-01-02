'use strict';
// ---- what the windows of «камин» share: the disc with a fire in its groove, the lock of threads, the page under a window. Nothing here knows a window by its look: the sizes come as arguments, the places are of the
// window's own sheet (kamin/commit.css), the state is an attribute (data-ring of the disc, data-lit of the lock, css/kamin/disc.css) that the look of the window puts on. No frame and no timer here.
// The classes for the sheets — .kmdk-sheet, .kmdk-well, .kmdk-in — are in the css alone. Loaded before fly.js (kmVol, KM_MAT are asked at the first call) ----
const kmDkH = (a, b) => { const v = Math.sin(a * 127.1 + b * 311.7 + 7.3) * 43758.5453; return v - Math.floor(v); };   // the chance of the mock-up (hh2): the same threads each time
function kmDkDefs() {                                                                       // one drawing with the colours for all the discs of the page
  if ($('kmDkG')) return;
  const line = (id, at, n) => `<linearGradient id="${id}" ${at}>${Array.from({ length: n }, (_, i) => `<stop offset="${i / (n - 1)}"/>`).join('')}</linearGradient>`;
  document.body.insertAdjacentHTML('beforeend', '<svg id="kmDkG" aria-hidden="true"><defs>' + line('kmDkF', 'gradientUnits="userSpaceOnUse" x1="65" y1="-65" x2="-65" y2="65"', 3) + line('kmDkL', 'x1="1" y1="0" x2="0" y2="1"', 2) + '</defs></svg>');
}
// the disc in el, R its radius. The first call puts the nodes in, the next ones change the size and the volume. Returns the place for the sign of the window, in the middle
function kmDkDisc(el, R) {
  if (!el.querySelector('.kmdk-mark')) {
    kmDkDefs(); el.classList.add('kmdk'); const ring = c => `<circle class="${c}" r="74.5" pathLength="100" transform="rotate(-90)"/>`, box = t => `<svg viewBox="-100 -100 200 200" aria-hidden="true">${t}</svg>`;
    el.insertAdjacentHTML('beforeend', '<i class="kmdk-v"></i><i class="kmdk-v"></i>' + box(ring('tr') + ring('en')) + `<i class="kmdk-f">${box(ring('fi'))}</i><span class="kmdk-mark"></span>`);
  }
  const T = KM_MAT[SC().kamin], [a, b] = el.children, px = v => v.toFixed(2) + 'px'; el.style.width = el.style.height = px(R * 2);
  const put = (e, r) => { e.style.left = e.style.top = px(R - r - .5); e.style.width = e.style.height = px(r * 2 + 1); };
  if (T) { put(a, R); kmVol(a, R, R * .13, T); put(b, R * .83); kmVol(b, R * .83, R * .06, { ...T, hi: T.hi * .8, lo: T.lo * .8, ed: T.ed * .8 }, true); }
  return el.lastElementChild;
}
// eleven threads in el, len long: from, to — how far they part at the left and at the right end, bend — where they turn, seed — which ones. Their middle is the top of el
function kmDkLock(el, { from, to, seed, bend = .5, len }) {
  const n = v => v.toFixed(2), d = Array.from({ length: 11 }, (_, k) => {
    const a = (kmDkH(k, seed) - .5) * from, b = (kmDkH(k, seed + 1) - .5) * to, u = (kmDkH(k, seed + 2) - .5) * (from + to) * .35, m = len * bend;
    return `<path d="M0 ${n(a)}C${n(m)} ${n(a + u)} ${n(m)} ${n(b + u)} ${n(len)} ${n(b)}"/>`;
  }).join('');
  el.classList.add('kmdk-lock'); el.style.width = n(len) + 'px'; el.innerHTML = `<svg aria-hidden="true"><g class="g">${d}</g><g class="h">${d}</g></svg>`;
}

// ---- the page under a window: data-over on .hero, what goes is in the css. One window at a time: another one that comes shuts the one before by its own function ----
const kmCv = { id: '' }, KM_CV = {                                                          // shut: how the window is closed; held: it may not be closed from outside now
  cm: { shut: () => cmClose(), held: () => cm.armed || cm.phase === 'save' ? 'идёт коммит · Esc — остановить' : '' },
  rq: { shut: () => rqClose() }, pal: { shut: () => palette(false) },
};
function kmCover(id, on) {
  if (on === (kmCv.id === id)) return; if (on && kmCv.id) KM_CV[kmCv.id].shut();
  kmCv.id = on ? id : ''; if (on) hero.dataset.over = id; else delete hero.dataset.over;
  emit('covers');
}
// something else wants the place: the window that covers the page is shut. keep: unless it is this one. false: it may not be shut now, and has said why
function kmCoverOff(keep) {
  const w = kmCv.id && kmCv.id !== keep && KM_CV[kmCv.id]; if (!w) return true;
  const why = w.held && w.held(); if (why) { flash(why); return false; }
  w.shut(); return true;
}

// ---- the theme or the size of the window is another one: every window here looks at itself (kmDkLooks: a function each, it goes away by itself if nothing has changed for it).
// The theme and the code over the whole window are marks of <html>; `narrow` is counted 180 ms after the last resize (boot.js) ----
const kmDkLooks = []; let kmDkT = 0;
function kmDkSee() { for (const f of kmDkLooks) f(); }
new MutationObserver(kmDkSee).observe(document.documentElement, { attributes: true, attributeFilter: ['class', 'data-kamin'] });
addEventListener('resize', () => { kmDkSee(); clearTimeout(kmDkT); kmDkT = setTimeout(kmDkSee, 250); });
