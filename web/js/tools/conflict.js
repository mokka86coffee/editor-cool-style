'use strict';
// ---- merge conflicts in the open file: the blocks git leaves after a merge, a rebase or a stash pop ----
// A block is a line starting with `<<<<<<<` (seven characters, then a space or the end of the line), an optional `|||||||` line opening the
// base part (diff3 style), a line that is exactly `=======` and a line starting with `>>>>>>>`, in that order and unnested; a CR before the
// newline is not part of the line. The side between `<<<<<<<` and `|||||||`/`=======` is ours, the side between `=======` and `>>>>>>>` theirs.
// The blocks are kept until the text changes: typing and paste (an `input` event, seen first by a capturing listener on the window) and every
// script that sets `ta.value` (a file switch, undo and redo, a reload from disk; the property of `ta` is wrapped for that) raise `cf.dirty`.
// `cfBlocks()`, asked from `draw()` through `drawAfter`, the caption and the minimap, tests that flag and only then runs `cfScan`, which reads
// past one `indexOf` only when the text holds `<<<<<<<`. In the code field ours lines are tinted in the gutter's "added" green, theirs in its
// "changed" amber (fixed colours, not the theme's accent, so the sides differ in every theme), the marker lines and the base part dimmed, and
// the `<<<<<<<` line carries a caption after its text, in the line's own flow: only the actions «ours · theirs · оба», each in its side's
// colour (the side names are read in the marker lines). When the field is too narrow for both, the caption is shifted left over the
// marker's text, by its width measured once per text, window, theme, font and size. A plain click on an action is caught by a mousedown on
// the text box, which lies over the painted lines; only the boxes of the three action words count, so a click anywhere else on the caption,
// or with Shift, Ctrl, Cmd or Alt held, goes to the text as usual. Alt+U keeps ours, Alt+N theirs, Alt+B both (ours then theirs) for the
// block under the caret or the next one below it; markers and the base part go. The four keys act only when the open file has a block, the
// focus is in the code field (or nowhere) and no palette, search, definition, commit window or git screen is open; otherwise they pass on
// untouched (macOS types its characters). A held key's repeats do nothing. Each is one step of the
// history (`swapText`): the caret lands where the kept lines begin and the view scrolls to the next block. Alt+J puts the caret on the next
// block, from the last to the first. The caption by the beacon counts the blocks (`cfNote`); when the last is resolved in this file it
// says to save and `git add` until the file is saved. The minimap shows the lines of the blocks in the deletion colour (`cfLineSet`).
const cf = { dirty: true, blocks: [], set: null, w: [] };          // w: the measured widths of the captions, by block
{
  const p = Object.getOwnPropertyDescriptor(HTMLTextAreaElement.prototype, 'value');
  Object.defineProperty(ta, 'value', { configurable: true, get() { return p.get.call(this); }, set(x) { cf.dirty = true; p.set.call(this, x); } });
}
addEventListener('input', e => { if (e.target === ta) cf.dirty = true; }, true);
addEventListener('resize', () => { cf.w = []; });
// the caption's width depends on the font: forget it after a theme, font or size change and when a web font has loaded
new MutationObserver(() => { cf.w = []; }).observe(document.documentElement, { attributes: true, attributeFilter: ['style', 'data-syn'] });
new MutationObserver(() => { cf.w = []; }).observe($('ed'), { attributes: true, attributeFilter: ['style'] });
if (document.fonts) {
  const again = () => { cf.w = []; if (cf.blocks.length) try { draw(); } catch (e) {} };
  document.fonts.ready.then(again); document.fonts.addEventListener('loadingdone', again);
}
const CF_OPEN = /^<{7}(?: |$)/, CF_BASE = /^\|{7}(?: |$)/, CF_CLOSE = /^>{7}(?: |$)/;
function cfBlocks() {                                                                     // the blocks of the open file, scanned again only after a change
  if (!cur) return [];
  if (cf.dirty) { cf.dirty = false; cf.set = null; cf.w = []; cf.blocks = cfScan(ta.value); }
  return cf.blocks;
}
function cfScan(v) {
  const out = [];
  if (v.indexOf('<<<<<<<') < 0) return out;
  let st = 0, b = null;
  for (let p = 0, ln = 0; ; ln++) {
    let e = v.indexOf('\n', p); if (e < 0) e = v.length;
    const c = v.charCodeAt(p);
    if (c === 60 || c === 124 || c === 61 || c === 62) {                                    // only lines that begin with a marker character are read
      const l = v.slice(p, e > p && v.charCodeAt(e - 1) === 13 ? e - 1 : e);
      if (c === 60 && CF_OPEN.test(l)) { b = { a: ln, a0: p, a1: e, base: -1, b0: -1, mid: -1, m0: -1, m1: -1, nu: l.slice(8).trim() }; st = 1; }
      else if (st === 1 && c === 124 && CF_BASE.test(l)) { b.base = ln; b.b0 = p; st = 2; }
      else if (st && st < 3 && l === '=======') { b.mid = ln; b.m0 = p; b.m1 = e; st = 3; }
      else if (st === 3 && c === 62 && CF_CLOSE.test(l)) { b.z = ln; b.z0 = p; b.z1 = e; b.nt = l.slice(8).trim(); out.push(b); b = null; st = 0; }
    }
    if (e >= v.length) break;
    p = e + 1;
  }
  return out;
}
function cfLineSet() {                                                                     // the lines of all blocks of the open file, or null
  const bl = cfBlocks(); if (!bl.length) return null;
  if (!cf.set) { cf.set = new Set(); for (const b of bl) for (let i = b.a; i <= b.z; i++) cf.set.add(i); }
  return cf.set;
}
function cfNote() {                                                                        // the caption by the beacon, or '' when there is nothing to say
  if (!cur) return '';
  const n = cfBlocks().length;
  if (n) { cur.cfHad = true; cur.cfDone = false; return 'конфликтов: ' + n; }
  if (cur.cfHad) { cur.cfHad = false; cur.cfDone = true; }
  return cur.cfDone && cur.dirty ? 'конфликты решены — сохраните и сделайте git add' : '';
}
// the text that replaces a block: its kept sides with their own line endings; a block at the very end of a file without a final newline
// leaves the kept text without one too
function cfKeep(v, b, k) {
  const ours = v.slice(b.a1 + 1, b.base >= 0 ? b.b0 : b.m0), theirs = b.m1 < b.z0 ? v.slice(b.m1 + 1, b.z0) : '';
  let w = k === 'u' ? ours : k === 'n' ? theirs : ours + theirs;
  if (b.z1 >= v.length) w = w.replace(/\r?\n$/, '');
  return w;
}
function cfPick(bl, at) { for (const b of bl) if (b.z1 >= at) return b; return null; }  // the block holding the caret, else the next one below it
function cfAct(k, b) {
  if (!cur) return;
  if (ta.readOnly) return flash('конфликты: файл только для чтения');
  const v = ta.value, bl = cfBlocks();
  if (!bl.length) return flash('в файле нет конфликтов');
  b = b || cfPick(bl, ta.selectionStart);
  if (!b) return flash('ниже каретки конфликтов нет · Alt+J — к первому');
  const end = b.z1 < v.length ? b.z1 + 1 : b.z1, w = v.slice(0, b.a0) + cfKeep(v, b, k) + v.slice(end), at = Math.min(b.a0, w.length);
  swapText(w, () => [at, at], [ta.selectionStart, ta.selectionEnd]);
  reveal(); cfShowNext(at); draw(); paintTag();
}
function cfShowNext(at) {                                                                  // scroll the next block into view when it is out of it
  const b = cfPick(cfBlocks(), at); if (!b) return;
  const y = b.a * LH, h = edBody.clientHeight;
  if (y < edBody.scrollTop || (b.z + 1) * LH > edBody.scrollTop + h * .62) edBody.scrollTop = Math.max(0, Math.min(y - LH, (b.z + 1) * LH - h * .62));
}
function cfJump() {
  if (!cur) return;
  const bl = cfBlocks(); if (!bl.length) return flash('в файле нет конфликтов');
  const at = ta.selectionStart, b = bl.find(x => x.a0 > at) || bl[0];
  ta.setSelectionRange(b.a0, b.a0); ta.focus({ preventScroll: true }); reveal(); cfShowNext(b.a0); draw();
}
function cfKey(e) {
  if (!e.altKey || e.metaKey || e.ctrlKey || e.shiftKey || !cur) return;
  const k = { KeyU: 'u', KeyN: 'n', KeyB: 'b', KeyJ: 'j' }[e.code]; if (!k) return;
  const f = document.activeElement; if (f && f !== ta && f !== document.body) return;     // keys in other fields (the terminal's too) stay theirs
  if (gitOpen || !$('pal').hidden || !$('peek').hidden || !$('df').hidden || !$('cm').hidden) return;
  if (!cfBlocks().length) return;                                                           // no conflict: the key goes on
  e.preventDefault(); e.stopPropagation();                                                  // macOS would type ¨, ˜, ∫ or ∆
  if (e.repeat) return;
  if (k === 'j') cfJump(); else cfAct(k);
}
addEventListener('keydown', cfKey, true);
// the painted lines: run after each `draw()` (which builds the lines of `#hl` anew, captions gone with them); only the visible lines of blocks
// are touched, and a caption's width is read from the page once per text, window, theme, font and size
function cfPaint() {
  const bl = cfBlocks(); if (!bl.length) return;
  const kids = hl.children, m = /translateY\((-?[\d.]+)px\)/.exec(hl.style.transform), a = m ? Math.round(+m[1] / LH) : 0, z = a + kids.length - 1, v = ta.value;
  for (let j = 0; j < bl.length; j++) {
    const b = bl[j]; if (b.z < a) continue; if (b.a > z) break;
    for (let i = Math.max(a, b.a); i <= Math.min(z, b.z); i++) {
      const el = kids[i - a]; if (!el || !el.classList.contains('l')) continue;
      el.classList.add(i === b.a || i === b.base || i === b.mid || i === b.z ? 'cf-m' : i < (b.base >= 0 ? b.base : b.mid) ? 'cf-u' : i < b.mid ? 'cf-b' : 'cf-t');
    }
    if (b.a >= a && b.a <= z && kids[b.a - a]) {                                           // after the marker's text; shifted left over it only when it would leave the field
      const line = v.slice(b.a0, b.a1).replace(/\r$/, ''), x = colX(line, line.length) + Math.round(3 * CHW);
      const lab = kids[b.a - a].appendChild(cfLabel(j, Math.round(3 * CHW))), room = edBody.scrollLeft + edBody.clientWidth - 40 - (cf.w[j] ??= lab.offsetWidth);
      if (x > room) lab.style.left = Math.round(Math.max(edBody.scrollLeft, room) - x) + 'px';
    }
  }
}
function cfLabel(j, gap) {                                                                 // the three actions, nothing else
  const lab = document.createElement('span');
  lab.className = 'cf-lab'; lab.dataset.j = j; lab.style.marginLeft = gap + 'px';
  for (const [k, txt] of [['u', 'ours'], ['n', 'theirs'], ['b', 'оба']]) { const u = document.createElement('u'); u.className = k; u.dataset.k = k; u.textContent = txt; lab.appendChild(u); }
  return lab;
}
drawAfter.push(cfPaint);
// a click on an action of a caption: the text box lies over the painted lines, so the press is matched against the actions' boxes
ta.addEventListener('mousedown', e => {
  if (e.button || e.shiftKey || e.ctrlKey || e.metaKey || e.altKey || !cf.blocks.length) return;
  for (const u of hl.querySelectorAll('.cf-lab u')) {
    const r = u.getBoundingClientRect();
    if (e.clientX >= r.left - 2 && e.clientX <= r.right + 2 && e.clientY >= r.top && e.clientY <= r.bottom) {
      e.preventDefault(); e.stopPropagation();
      const b = cfBlocks()[+u.parentNode.dataset.j]; if (b) cfAct(u.dataset.k, b);
      return;
    }
  }
}, true);
