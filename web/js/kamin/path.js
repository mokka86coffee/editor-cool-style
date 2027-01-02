'use strict';
// ---- the path of the open file in the lower row of «камин», left of «сохранён» (#kmPath, a child of #tag), while the heading over the code (#kmHead) is out of sight. Its place is css alone (the end of fly.css): it goes with #tag.
// Seen: one comparison after each draw(), by the scroll that draw() has read; the class kmp of #tag. With no heading at all (the code over the whole window) it is always seen.
// The words are those under the heading. No room: whole folders go from the left, «…/», the name stays whole; no room for the last folder either: no path. The room is counted by one ResizeObserver, when the state, the count
// of the errors or the buttons of #strip have another size, so after the layout of the frame: nothing is measured by force, and nothing at all by a scroll or at rest. Loaded after err.js, which makes #kmErr ----
const kmPath = document.createElement('div'), kmPh = { path: '', cuts: [], room: 0, seen: false, face: false }, kmPhCx = document.createElement('canvas').getContext('2d');   // path: whose cuts they are; cuts: [words, width], the longest first; room: px for the words
kmPath.id = 'kmPath'; $('tag').prepend(kmPath);
function kmPathCuts(path) {
  const f = base(path), dir = dirOf(path), d = dir ? dir.split('/') : []; kmPh.path = path;
  kmPhCx.font = '400 12px "Avenir Next", Manrope, system-ui, sans-serif';                   // that of #kmPath in fly.css
  kmPh.cuts = (d.length ? d.map((_, i) => (i ? '…/' : '') + d.slice(i).join('/') + ' / ' + f) : [f]).map(s => [s, kmPhCx.measureText(s).width]);
  if (!kmPh.face && document.fonts) { kmPh.face = true; document.fonts.load('400 12px Manrope', 'aя').then(() => { kmPh.path = ''; kmPathPut(); }, () => {}); }   // no Avenir Next (Windows): the widths before it came are of another font
}
function kmPathPut() {                                                                     // reads no layout
  if (!SC().kamin) return; const path = cur ? cur.path : ''; if (path !== kmPh.path) kmPathCuts(path);
  const c = path && kmPh.cuts.find(c => c[1] <= kmPh.room), s = c ? c[0] : ''; if (kmPath.textContent !== s) kmPath.textContent = s;
}
{
  const near = [kmErr, ...$('strip').querySelectorAll('button')];
  const ro = new ResizeObserver(() => {
    if (!SC().kamin) return; let x = edFull ? 30 : Math.max(440, innerWidth * .356);       // the edge of the code; not by W, which is counted anew after this
    if (!edFull) for (const e of near) { const r = e.getBoundingClientRect(); if (r.width) x = Math.max(x, r.right); }   // over the whole window the code covers them
    kmPh.room = $('tag').getBoundingClientRect().left - x - 54; kmPathPut();                // 27 px at each end
  });
  for (const e of [$('tag'), $('strip'), ...near]) ro.observe(e);
}
on('tabs', () => { if ((cur ? cur.path : '') !== kmPh.path) kmPathPut(); });
drawAfter.push(() => { const v = !!SC().kamin && (!edPad || drawRaw >= edPad); if (v !== kmPh.seen) $('tag').classList.toggle('kmp', kmPh.seen = v); });
