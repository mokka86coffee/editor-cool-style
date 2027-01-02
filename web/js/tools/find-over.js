'use strict';
// ---- «over the code»: the look of the search when a word is selected (the owner's mockup, D496, variant 5) ---- the editor stays: the block of the search stands at the
// top of the code, the lines without the word are dim (`pkHook`, view.js), the word is ringed, the scale takes the place of the minimap, the path is at the bottom right.
// peek.js finds and chooses; the field, the switches, the counter and the path are its nodes, moved here while it is open. The rings, the bright words and the numbers
// are one layer in .ed-in (#pkMarks): it rides with the code by itself and is made for the painted rows only. Nothing here runs by time, and closed it leaves no listener
const OV = { hits: null, line: 0, B: 0, at: [], num: [], face: '', scale: '', acc: 0, cx: null };
const OV_TOP = 110, ovEl = document.createElement('div'); ovEl.id = 'pkMarks'; ovEl.setAttribute('aria-hidden', 'true'); ovEl.innerHTML = '<div></div><div></div>'; edIn.appendChild(ovEl);
const ovSize = window.ResizeObserver ? new ResizeObserver(() => { if (edBody.clientHeight !== OV.B) ovPaint(); }) : null;
function ovShow(on) {
  if (on === (pk.view === 'over')) return; pk.view = on ? 'over' : '';
  const top = $('pkIn').parentNode, bar = $('pkX').closest('.pk-bar');
  if (on) { top.append($('pkCount')); $('pkOver').append(top, $('pkTip'), $('pkPath')); }
  else { bar.append($('pkPath'), $('pkCount')); bar.after(top, $('pkTip')); }
  const top0 = () => edIn.getBoundingClientRect().top + edBody.scrollTop, y = edBody.scrollTop, t = top0();   // top0: where the first line stands at the scroll 0
  $('pkOver').hidden = !on; $('ed').classList.toggle('pk-over', on); pkPad = on ? OV_TOP : 0; kmPad(); edBody.scrollTop = y + Math.round(top0() - t);   // the room over the first line comes and goes (OV_TOP; in «камин» also its heading, and the field goes down), the code stands
  OV.hits = null; OV.line = OV.acc = 0; OV.at = []; OV.num = []; OV.scale = ''; pkHook = null; pk.k = 0;
  if (on) { OV.B = edBody.clientHeight; if (typeof dgOn !== 'undefined' && dgOn) dgOff(); edBody.addEventListener('mousedown', ovPress); edBody.addEventListener('wheel', ovWheel, { passive: false }); if (ovSize) ovSize.observe(edBody); return; }
  edBody.removeEventListener('mousedown', ovPress); edBody.removeEventListener('wheel', ovWheel); if (ovSize) ovSize.disconnect(); for (const e of ovEl.children) e.textContent = ''; draw();
}
// closed, the caret on the chosen place, the code where it stands. go (Enter, a double click): the place is brought back if it was scrolled away. to: another place, {a, b}
function ovLeave(go, to) {
  const h = pk.hits[pk.sel], m = h && (h.m[pk.k] || h.m[0]), b = h && starts[h.line - 1]; if (!to && h && cur && h.path === cur.path) to = { a: b + m[0], b: b + m[1] };
  ovShow(false); pk.press = null; clearTimeout(pk.t); pk.seq++; if (!cur) return;
  if (to) ta.setSelectionRange(to.a, to.b); ta.focus({ preventScroll: true });
  if (go && h) { const y = rowOf(h.line - 1) * LH - codeTop(); if (y < 0 || y + LH > edBody.clientHeight) reveal(); }
  draw();
}
function ovPaint() {
  const h = pk.hits[pk.sel], n = pk.hits.length; OV.B = edBody.clientHeight;
  if (OV.hits !== pk.hits) { OV.hits = pk.hits; pkHook = new Set(pk.hits.map(x => x.line - 1)); }
  $('pkOver').classList.toggle('bad', !!pk.bad); $('ed').classList.toggle('pk-none', !n); $('pkNone').textContent = n ? '' : pk.note; $('pkCount').innerHTML = n ? `<b>${pk.sel + 1}</b> из ${n}` : pk.bad ? 'ошибка' : '0';
  const cut = h ? h.path.lastIndexOf('/') + 1 : 0; $('pkPath').innerHTML = h ? '\u200e' + esc(h.path.slice(0, cut)) + `<b>${esc(h.path.slice(cut))}</b>` : '';
  peekTip(); if (h) ovSee(h); ovScale(h); queueDraw();
}
// the chosen line at 46% of the field, as in the mockup; when the search has only opened, or the line is the same, a line in clear view stays where it is
function ovSee(h) {
  const i = h.line - 1; if (FOLD.list.some(b => i > b.a && i <= b.a + b.n)) foldOpen(starts[i], starts[i]);
  const y = OV_TOP + rowOf(i) * LH, at = y - edBody.scrollTop;
  if (OV.line && OV.line !== h.line || at < OV_TOP || at + LH > OV.B - 60) edBody.scrollTop = y - OV.B * .46;
  OV.line = h.line;
  const l = lineText(i, ta.value), m = h.m[pk.k] || h.m[0], x = 16 + colX(l, m[0]), z = 16 + colX(l, m[1]), w = edWidth(), s = edBody.scrollLeft;
  if (x < s + 30) edBody.scrollLeft = Math.max(0, x - 90); else if (z > s + w - 110) edBody.scrollLeft = Math.min(x - 30, z - w + 130);
}
const ovY = i => 120 + (OV.B - 240) * i / Math.max(1, nLines - 1);
function ovScale(h) {
  const key = [OV.B, nLines].join(), t = $('pkTick'); t.hidden = !h; if (h) { t.style.transform = `translateY(${(ovY(h.line - 1) - 1.5).toFixed(1)}px)`; t.firstChild.textContent = h.line; }
  if (OV.scale === key && OV.scaled === pk.hits) return; OV.scale = key; OV.scaled = pk.hits;
  $('pkScale').querySelector('.a').setAttribute('d', pk.hits.length ? `M42 ${ovY(0)}V${ovY(nLines - 1)}` : '');
  $('pkScale').querySelector('.t').setAttribute('d', [...new Set(pk.hits.map(x => ovY(x.line - 1).toFixed(nLines > OV.B ? 0 : 1)))].map(y => `M28 ${y}h14`).join(''));   // the ticks of one pixel are one
}
// an oval drawn by hand round a word: the mockup's, its margins by the height of the line (25 there)
function ovRing(x, y, w, s, lh = LH) {
  const z = lh / 25, a = w / 2 + 7 * z, b = 12 * z; let d = '';
  for (let i = 0; i <= 44; i++) { const t = -2.4 + i / 44 * 6.75, k = 1 + .035 * Math.sin(t * 2 + s) + i * .0011; d += (i ? 'L' : 'M') + (x + w / 2 + Math.cos(t) * a * k).toFixed(1) + ' ' + (y + Math.sin(t) * b * k).toFixed(1); }
  return d;
}
const ovSame = (a, b) => a.length === b.length && a.every((x, i) => x === b[i]);
function ovMarks() {                                                                       // after each draw(): one comparison while the painted rows, the places and the choice are the same
  if (pk.view !== 'over') return; const v = ta.value, now = pk.hits[pk.sel], ln = now ? now.line - 1 : -1, [box, nums] = ovEl.children;
  const rows = [hlTop, hlRows.length, LH, CHW, FOLD.ver, nLines]; let wide = '';
  const seen = new Map(); pk.hits.forEach((h, i) => { const r = rowOf(h.line - 1); if (r >= hlTop && r < hlTop + hlRows.length && lineOf(r) === h.line - 1) { seen.set(h.line - 1, i); if (ta.value && starts[h.line] - starts[h.line - 1] > LONG) wide = edBody.scrollLeft >> 9; } });
  const at = [...rows, pk.hits, pk.sel, pk.k, wide]; if (ovSame(at, OV.at)) return; OV.at = at;
  if (!ovSame(rows, OV.num)) { OV.num = rows; nums.innerHTML = hlRows.map((_, k) => `<i style="top:${(hlTop + k) * LH}px">${lineOf(hlTop + k) + 1}</i>`).join(''); }
  for (let k = 0; k < hlRows.length; k++) { const i = lineOf(hlTop + k), c = i === ln ? 'on' : seen.has(i) ? 'h' : ''; if (nums.children[k].className !== c) nums.children[k].className = c; }
  const face = document.documentElement.style.getPropertyValue('--code-ff') + document.documentElement.style.getPropertyValue('--code-fs') + CHW;
  if (face !== OV.face) {                                                                  // the bolder face keeps the width of the code's letters
    OV.face = face; const cs = getComputedStyle(hl), cx = OV.cx || (OV.cx = document.createElement('canvas').getContext('2d')); cx.font = `600 ${cs.fontSize} ${cs.fontFamily}`;
    ovEl.style.setProperty('--ls', (CHW - cx.measureText('0'.repeat(40)).width / 40).toFixed(3) + 'px');
  }
  let rings = '', words = '', glow = '';
  for (const [i, n] of seen) {
    const l = lineText(i, v), y = rowOf(i) * LH, lit = i !== ln ? -1 : pk.hits[n].m[pk.k] ? pk.k : 0, from = wide === '' || l.length <= LONG ? -Infinity : (wide - 1) * 512, to = from + edBody.clientWidth + 1536;
    pk.hits[n].m.forEach(([a, b], j) => {
      const x = 16 + colX(l, a), w = 16 + colX(l, b) - x; if (from > -Infinity && (x + w < from || x > to)) return;
      const on = j === lit ? ' class="on"' : '';
      rings += `<path${on} d="${ovRing(x, y + LH / 2, w, n + j)}"/>`; words += `<b${on} style="left:${x.toFixed(2)}px;top:${y}px">${esc(l.slice(a, b))}</b>`;
      if (on) glow += `<s style="left:${(x + w / 2).toFixed(1)}px;top:${y + LH / 2}px;--r:${(w * .72).toFixed(1)}px"></s>`;
    });
  }
  box.innerHTML = glow + `<svg>${rings}</svg>` + words;
}
// the mouse in the code: a place found is chosen, twice — gone to; a dim line — closed, the caret there. The code moves under the mouse, so the second press takes what the first one pressed
function ovPress(e) {
  if (e.button) return; e.preventDefault(); const r = edIn.getBoundingClientRect(), row = Math.floor((e.clientY - r.top) / LH);
  if (e.detail === 2 && pk.press) return ovTwice();
  pk.press = null; if (!pk.hits.length || row < 0 || row >= nRows() || e.clientY - edBody.getBoundingClientRect().top < 74) return;
  const i = lineOf(row), l = lineText(i, ta.value), x = e.clientX - r.left - 16, n = pk.hits.findIndex(h => h.line === i + 1); let c = 0;
  if (plain(l)) c = Math.max(0, Math.min(l.length, Math.round(x / CHW))); else while (c < l.length && (colX(l, c) + colX(l, c + 1)) / 2 < x) c++;
  if (n < 0) return ovLeave(false, { a: starts[i] + c, b: starts[i] + c });
  const m = pk.hits[n].m; let k = 0; m.forEach(([a], j) => { if (c >= a) k = j; }); ovPick(n, k);
}
function ovPick(n, k) { pk.sel = n; pk.k = k; pk.press = [pk.hits[n], k]; ovPaint(); $('pkIn').focus(); }
function ovTwice() { const n = pk.hits.indexOf(pk.press[0]); if (n >= 0) { pk.sel = n; pk.k = pk.press[1]; } ovLeave(true); }
function ovWheel(e) {                                                                      // the next place, the step of the mockup; sideways the code scrolls as ever
  if (Math.abs(e.deltaX) > Math.abs(e.deltaY)) return; e.preventDefault(); OV.acc += e.deltaY * (e.deltaMode === 1 ? 25 : 1); if (Math.abs(OV.acc) > 40) { peekStep(Math.sign(OV.acc)); OV.acc = 0; }
}
$('pkScale').addEventListener('mousedown', e => {
  if (e.button) return; e.preventDefault(); if (e.detail === 2 && pk.press) return ovTwice();
  const y = e.clientY - $('pkOver').getBoundingClientRect().top; let n = -1, d = 8; pk.hits.forEach((h, i) => { const q = Math.abs(ovY(h.line - 1) - y); if (q <= d) { d = q; n = i; } }); pk.press = null; if (n >= 0) ovPick(n, 0);
});
$('pkScale').addEventListener('wheel', ovWheel, { passive: false });
drawAfter.push(ovMarks);
