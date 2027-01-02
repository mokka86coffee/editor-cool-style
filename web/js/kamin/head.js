'use strict';
// ---- the heading of the file in «камин» (#kmHead, the first child of .ed-body): the name without its ending and «folder / file» under it. It goes with the code by the scroll itself. Loaded after captions.js, before paper.js ----
const kmHead = $('kmHead'), KM_HEAD = 112;                                                  // KM_HEAD: 34 of room, the name 34, 2, the path 21, 21 to the first line
const kmOn = () => !!SC().kamin && !edFull && !narrow;                                      // the layout of «камин»: not over the whole window, not in a narrow one
const kmFs = () => typeof pk === 'object' && pk.view === 'km';                              // the search in the file is open (find.js, loaded later)
const kmLn = () => { const h = kmFs() && pk.hits[pk.sel]; return h ? h.line - 1 : caret()[0]; };   // the line the scale and the plate go by: of the place chosen, else of the caret
// the room for the heading (edPad, view.js): called by whatever may change it (kmBuild, kmDrop, setEdH, ovShow). The heading is put in before the scroll is moved
// and taken away after it. Its place is held by its own style, for the mark of the theme is gone before kmDrop comes; the browser must not move the scroll by itself meanwhile
function kmPad() {
  const n = kmOn() && !(typeof pk === 'object' && pk.view === 'over') ? KM_HEAD : 0; if (n === edPad) return;
  edBody.style.overflowAnchor = 'none';
  if (n) { kmHead.style.cssText = `display:block;height:${n}px`; edPadSet(n); } else { edPadSet(0); kmHead.style.cssText = ''; }
  void edBody.scrollTop; edBody.style.overflowAnchor = '';
  if (typeof mapLayout === 'function') mapLayout();
  if (typeof kmRuBox === 'function') { if (kmOn() && !ru.on) kmRuBuild(); else kmRuBox(); }   // the field may stand lower with the same height
}
function kmTitle() {
  const f = cur ? base(cur.path) : '', dir = cur ? dirOf(cur.path) : '', dot = f.lastIndexOf('.'), [b, s] = kmHead.children;
  const name = dot > 0 ? f.slice(0, dot) : f, path = (dir ? dir + ' / ' : '') + f;
  if (b.textContent !== name) b.textContent = name; if (s.textContent !== path) s.textContent = path;
}
// the row of the open files (#tabs, its look is in kamin.css): capsules of 124 at the right edge, a step of 145. No room for them right of the heading: html.km-nar, the row starts at the left edge
// of the code, a little lower and narrower (--kmw), the field stands 52 lower; the capsules are not made narrower than 90, past that the row is scrolled
let kmKey = '';
function kmRow() {
  const k = !!SC().kamin, n = order.length, x0 = Math.max(440, W * .356), nar = kmOn() && W - 55 - 145 * n < x0 + 210, w = nar ? Math.min(62, Math.max(45, (W - x0 - 21) / n / 2 - 5)) * 2 : 124;
  if (k) kmTitle();
  const key = k ? [W, nar, w, n, edFull].join() : ''; if (key === kmKey) return; kmKey = key;
  const root = document.documentElement.classList, was = root.contains('km-nar'), box = $('tabs'); root.toggle('km-nar', nar);
  if (!k) { box.style.removeProperty('--kmw'); $('ed').style.removeProperty('--kmhw'); } else { box.style.setProperty('--kmw', w.toFixed(2) + 'px'); $('ed').style.setProperty('--kmhw', (nar ? W - 55 - x0 : W - 55 - 145 * n - x0).toFixed(1) + 'px'); }
  const cap = box.querySelector('.tab.on'); if (cap) cap.scrollIntoView({ block: 'nearest', inline: 'nearest' });
  if (was !== nar) { edHeight(); draw(); if (typeof mapLayout === 'function') mapLayout(); if (typeof kmRuBox === 'function') kmRuBox(); }   // another height of the field
}
on('tabs', kmRow);
$('tabs').addEventListener('wheel', e => { if (SC().kamin && Math.abs(e.deltaY) > Math.abs(e.deltaX)) $('tabs').scrollLeft += e.deltaY; }, { passive: true });   // the row lies, a wheel of a mouse goes down
