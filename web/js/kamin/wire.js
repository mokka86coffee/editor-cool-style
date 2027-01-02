'use strict';
// ---- the terminal of «камин»: under the code, over the whole width of it, its height is pulled by the white line between them (#kmWire, in #km; #kmGrip, in #kmFly, takes the mouse). The terminal itself is
// that of the other themes (js/tools/terminal.js): here only its place, by kamin.css, its grid asked for anew (tmRefit) and the height, a part of the window, in --kmth. That one is set on the three
// boxes themselves and is not inherited: else each step of the mouse would count the styles of every line of the code again. The line never changes its shape, it only goes up and down by a transform.
// kmWireBuild: with the layer of the butterfly (kmFlyBuild, fly.js), for a theme and a size; kmWireSync: the terminal opened or closed (kmSync); kmWireDrop: the theme goes. Loaded after paper.js ----
const kmWire = document.createElementNS('http://www.w3.org/2000/svg', 'svg'), kmGrip = document.createElement('div'); kmWire.id = 'kmWire'; kmGrip.id = 'kmGrip'; $('km').append(kmWire);
try { CSS.registerProperty({ name: '--kmth', syntax: '<number>', inherits: false, initialValue: '.382' }); } catch (e) {}
const KM_TH = [.25, .7], wi = { th: Math.max(KM_TH[0], Math.min(KM_TH[1], +lsGet('beacon-kmth', 0) || .382)), on: false, live: false, raf: 0, y: 0 };
function kmWirePut() { for (const e of [edBody, $('term'), kmGrip]) e.style.setProperty('--kmth', wi.th); kmWire.style.transform = `translateY(${(H * (1 - wi.th)).toFixed(1)}px)`; }
// the line: from under the plate down, round a corner of 55 and to the left; both ends fade
function kmWireBuild() {
  const T = KM_TONE[SC().kamin], x = W - 55, a = 610, b = 233, r = 55, p = 24; if (!T) return;
  kmLine(kmWire, 'kmWi', `M${x} ${-b}V${-r}A${r} ${r} 0 0 1 ${x - r} 0H${x - a}`, [x, -b, x - a, 0], [x - a - p, -b - p, a + 2 * p, b + 2 * p], T);
  kmWirePut(); if (!wi.live) { wi.live = true; wi.on = tm.on; tmRefit(); }                  // the theme comes: another width and height of the terminal
}
function kmWireDrop() { if (!wi.live) return; wi.live = false; cancelAnimationFrame(wi.raf); wi.raf = 0; for (const e of [edBody, $('term'), kmGrip]) e.style.removeProperty('--kmth'); tmRefit(); coinRun(); }
// another height of the field: the room under the last line, the picture
function kmWireField() { edHeight(); draw(); }
function kmWireSync() {
  if (!wi.live || wi.on === tm.on) return; wi.on = tm.on; coinRun(); if (!kmOn() || !cur) return;
  const y = rowOf(caret()[0]) * LH - codeTop(), seen = wi.on && y >= 0 && y < edBody.clientHeight + H * wi.th - 26; kmWireField(); if (seen) { reveal(); draw(); }   // the caret, if it was on the screen, does not go under the terminal
}
kmGrip.addEventListener('pointerdown', e => { if (e.button) return; e.preventDefault(); kmGrip.setPointerCapture(e.pointerId); kmGrip.classList.add('on'); });
kmGrip.addEventListener('pointermove', e => {
  if (!kmGrip.classList.contains('on')) return; wi.y = e.clientY; if (wi.raf) return;
  wi.raf = requestAnimationFrame(() => { wi.raf = 0; const th = Math.max(KM_TH[0], Math.min(KM_TH[1], +(1 - wi.y / H).toFixed(4))); if (th === wi.th) return; wi.th = th; kmWirePut(); kmWireField(); tmRefit(); });
});
for (const t of ['pointerup', 'pointercancel', 'lostpointercapture']) kmGrip.addEventListener(t, () => { if (!kmGrip.classList.contains('on')) return; kmGrip.classList.remove('on'); lsSet('beacon-kmth', wi.th); });
