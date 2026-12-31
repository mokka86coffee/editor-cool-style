'use strict';
// ---- merge conflicts in the open file: the blocks git leaves after a merge, a rebase, a cherry-pick or a stash pop ----
// A block is a line starting with `<<<<<<<` (seven characters, then a space or the end of the line), an optional `|||||||` line opening the
// base part (diff3 style), a line that is exactly `=======` and a line starting with `>>>>>>>`, in that order and unnested; a CR before the
// newline is not part of the line. With a `|||||||` line the middle is looked for after it: a `=======` before it is text of the top side. One
// more `=======` after the middle leaves it unknown which of them is the marker: the block is `odd`, and no side of it is ever applied (`cfAct`
// says so in the caption, the git screen shows a line instead of the buttons). The side between `<<<<<<<` and `|||||||`/`=======` is ours (the top), the side between `=======` and
// `>>>>>>>` theirs (the bottom). Markers without their pair stay plain text.
// The blocks are kept until the text changes: typing and paste (an `input` event, seen first by a capturing listener on the window) and every
// script that sets `ta.value` (a file switch, undo and redo, a reload from disk; the property of `ta` is wrapped for that) raise `cf.dirty`.
// `cfBlocks()`, asked from `draw()` through `drawAfter`, the caption by the beacon and the minimap, tests that flag and only then runs
// `cfScan`, which reads past one `indexOf` only when the text holds `<<<<<<<`.
// On screen (`cfPaint`, after each `draw()`): the marker lines keep their place and height, but their text is transparent and the layer
// `#cfLayer` (over the text box) draws a hairline with a caption on them: «OURS · <who>», «THEIRS · <who>» and the marker's own name paler,
// «как было до расхождения» on the base line; the line under the caret shows its raw text instead, so it can be edited. Who is who comes from
// the marker names («Updated upstream»/«Stashed changes»: a stash) and else from the repository's state (`gitOp`, the field `gitop` of the
// `branch` answer, read by tools/git.js): merge, rebase, cherry-pick; an unknown one says only «верхняя»/«нижняя сторона». Ours lines get a
// quiet teal tint with a bar on the left, theirs amber, the base part pale. The layer holds, for the visible blocks only, the elements a click
// may choose with: the side's caption and, on the middle line, the caption «оставить оба» (only these take the pointer); and the strip left
// of each side's text and of the middle line (the indent zone, as wide as the text box's left padding), drawn only: the pointer and the
// mouse go through it to the text box, which finds the strip under them by its rectangle. A plain single click on a side's caption keeps that
// side, on «оставить оба» both, ours first; a click with Shift, Ctrl, Cmd or Alt or a double click chooses nothing. On a side's strip the
// text box places the caret as usual (Shift+click extends the selection, a drag selects); a plain primary press without modifiers that is
// released within 4 px keeps that side, the selection put back as it was before the press. The rest of the middle line, its strip
// included, and the code text are never chosen by a click. Pointing at a side's caption or strip lights that side and dims and strikes
// through the other, pointing at «оставить оба» or the middle line's strip lights both and shows that caption (`cf.hot`: `pointerover`/
// `pointerout` on the layer for captions, `pointermove` on the text box for strips; applied to the lines as `cfh-u`/`cfh-n`/`cfh-b`).
// A choice is one step of the history (`swapText`): markers, base part and the losing side go at once and the kept lines flash once
// (not under reduced motion); then the view scrolls to the next block. The caption by the beacon counts the blocks (`cfNote`); when the last is resolved it says to save and
// `git add` until the file is saved. `cfCount` (blocks in an open document, cached by its text) marks its tab and its row in the commit window; the minimap shows
// the lines of the blocks in the deletion colour (`cfLineSet`).
const cf = { dirty: true, blocks: [], set: null, ver: 0, sig: '', hot: null, flash: null, tabs: false, wired: false, picked: 0 };
{
  const p = Object.getOwnPropertyDescriptor(ta, 'value') || Object.getOwnPropertyDescriptor(HTMLTextAreaElement.prototype, 'value');   // over the wrapper of editor/fold.js, not instead of it
  Object.defineProperty(ta, 'value', { configurable: true, get() { return p.get.call(this); }, set(x) { cf.dirty = true; p.set.call(this, x); } });
}
addEventListener('input', e => { if (e.target === ta) cf.dirty = true; }, true);
const cfLayer = document.createElement('div'); cfLayer.id = 'cfLayer'; edIn.appendChild(cfLayer);
const cfCalm = () => matchMedia('(prefers-reduced-motion: reduce)').matches;
const CF_OPEN = /^<{7}(?: |$)/, CF_BASE = /^\|{7}(?: |$)/, CF_CLOSE = /^>{7}(?: |$)/;
function cfBlocks() {                                                                     // the blocks of the open file, scanned again only after a change;
  if (!cur) { cfWire(false); return []; }                                                                 // a new count marks the tabs for one repaint after the draw (`cfPaint`)
  if (cf.dirty) {
    cf.dirty = false; cf.set = null; cf.ver++; cf.blocks = cfScan(ta.value);
    if ((cur.cfN || 0) !== cf.blocks.length) { cur.cfT = null; cur.cfN = cf.blocks.length; cf.tabs = true; }
    cfWire(cf.blocks.length > 0); if (cf.blocks.length && FOLD.list.length) { foldAll(); queueDraw(); }   // a file with a conflict is not folded: the places here are lines, not rows (editor/fold.js)
  }
  return cf.blocks;
}
function cfCount(d) {                                                                     // the blocks in an open document, kept by its text: the tab and the commit window ask
  const v = d === cur ? ta.value : d.text;
  if (d.cfT !== v) { d.cfT = v; d.cfN = v.indexOf('<<<<<<<') < 0 ? 0 : d === cur ? cfBlocks().length : cfScan(v).length; }
  return d.cfN;
}
function cfScan(v) {
  const out = [];
  if (v.indexOf('<<<<<<<') < 0) return out;
  let st = 0, b = null, was = null;                                                         // was: the middle found before a `|||||||` line
  for (let p = 0, ln = 0; ; ln++) {
    let e = v.indexOf('\n', p); if (e < 0) e = v.length;
    const c = v.charCodeAt(p);
    if (c === 60 || c === 124 || c === 61 || c === 62) {                                    // only lines that begin with a marker character are read
      const l = v.slice(p, e > p && v.charCodeAt(e - 1) === 13 ? e - 1 : e);
      if (c === 60 && CF_OPEN.test(l)) { b = { a: ln, a0: p, a1: e, base: -1, b0: -1, bn: '', mid: -1, m0: -1, m1: -1, odd: false, nu: l.slice(8).trim() }; st = 1; }
      else if (st && b.base < 0 && c === 124 && CF_BASE.test(l)) { was = st === 3 ? { mid: b.mid, m0: b.m0, m1: b.m1, odd: b.odd } : null; b.base = ln; b.b0 = p; b.bn = l.slice(8).trim(); b.odd = false; st = 2; }
      else if (st && l === '=======') { if (st === 3) b.odd = true; else { b.mid = ln; b.m0 = p; b.m1 = e; st = 3; } }
      else if (st && c === 62 && CF_CLOSE.test(l) && (st === 3 || (st === 2 && was))) {
        if (st === 2) Object.assign(b, was, { base: -1, b0: -1, bn: '' });                 // no middle after the `|||||||` line: it was text of the bottom side
        b.z = ln; b.z0 = p; b.z1 = e; b.nt = l.slice(8).trim(); out.push(b); b = null; st = 0;
      }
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
// who each side is, in words: by the marker names first (a stash), else by the operation the repository is in; never guessed
function cfWho(b) {
  const op = b.nu === 'Updated upstream' || b.nt === 'Stashed changes' ? 'stash' : gitOp;
  if (op === 'stash') return ['текущий код', 'ваши отложенные изменения'];
  if (op === 'rebase' || op === 'cherry') return ['ветка, на которую переносите', 'ваш коммит'];
  if (op === 'merge') return ['ваша ветка', 'пришло из ' + (b.nt || 'другой ветки')];
  return ['верхняя сторона', 'нижняя сторона'];
}
// the text that replaces a block: its kept sides with their own line endings; a block at the very end of a file without a final newline
// leaves the kept text without one too
function cfKeep(v, b, k) {
  const ours = v.slice(b.a1 + 1, b.base >= 0 ? b.b0 : b.m0), theirs = b.m1 < b.z0 ? v.slice(b.m1 + 1, b.z0) : '';
  let w = k === 'u' ? ours : k === 'n' ? theirs : ours + theirs;
  if (b.z1 >= v.length) w = w.replace(/\r?\n$/, '');
  return w;
}
function cfPick(bl, at) { for (const b of bl) if (b.z1 >= at) return b; return null; }  // the block holding the place, else the next one below it
function cfAct(k, b, sel) {                                                               // sel: the selection to keep in the history (else the current one)
  if (!cur || !b) return;
  if (ta.readOnly) return flash('конфликты: файл только для чтения');
  if (b.odd) return flash('в блоке лишняя строка ======= · поправьте руками');
  const v = ta.value, end = b.z1 < v.length ? b.z1 + 1 : b.z1, kept = cfKeep(v, b, k), w = v.slice(0, b.a0) + kept + v.slice(end), at = Math.min(b.a0, w.length);
  const nO = (b.base >= 0 ? b.base : b.mid) - b.a - 1, nT = b.z - b.mid - 1, nK = k === 'u' ? nO : k === 'n' ? nT : nO + nT;
  if (!cfCalm()) cf.flash = { a: b.a, z: b.a + nK - 1, t: performance.now() };
  cf.hot = null; ta.classList.remove('cf-pick');
  swapText(w, () => [at, at], sel || [ta.selectionStart, ta.selectionEnd]);
  ta.focus({ preventScroll: true }); cfShowNext(at + kept.length); draw(); paintTag();
}
function cfShowNext(at) {                                                                  // scroll the next block into view when it is out of it
  const b = cfPick(cfBlocks(), at); if (!b) return;
  const y = b.a * LH, h = edBody.clientHeight;
  if (y < edBody.scrollTop || (b.z + 1) * LH > edBody.scrollTop + h * .62) edBody.scrollTop = Math.max(0, Math.min(y - LH, (b.z + 1) * LH - h * .62));
}
// the painted lines, after each `draw()` (which keeps the elements of the lines that did not change): classes on the visible lines of blocks,
// taken back from the lines that are in none; the layer is built
// anew only when the visible blocks, the text, the caret's marker line, the operation or the line height changed
function cfPaint() {
  const bl = cfBlocks();
  if (cf.tabs) { cf.tabs = false; paintTabs(); }
  if (!bl.length) { if (cf.sig) { cf.sig = ''; cfLayer.textContent = ''; cf.hot = null; for (const r of hlRows) if (r.el.className !== r.cls) r.el.className = r.cls; } return; }
  const a = hlTop, z = a + hlRows.length - 1, ln = caret()[0];
  const fl = cf.flash && performance.now() - cf.flash.t < 900 ? cf.flash : (cf.flash = null);
  const vis = [], add = hlRows.map(() => '');                                                // add: the classes of each visible line, after its own
  for (let j = 0; j < bl.length; j++) {
    const b = bl[j]; if (b.z < a) continue; if (b.a > z) break;
    vis.push(j);
    const ob = b.base >= 0 ? b.base : b.mid, h = cf.hot && cf.hot.j === j ? ' cfh-' + cf.hot.k : '';
    for (let i = Math.max(a, b.a); i <= Math.min(z, b.z); i++) {
      const mk = i === b.a || i === b.base || i === b.mid || i === b.z;
      add[i - a] = (mk ? (i === ln ? ' cf-raw' : ' cf-m') : i < ob ? ' cf-u' : i < b.mid ? ' cf-b' : ' cf-t') + h;
    }
  }
  if (fl) for (let i = Math.max(a, fl.a); i <= Math.min(z, fl.z); i++) add[i - a] += ' cf-kept';
  hlRows.forEach((r, k) => {
    const c = r.cls + add[k]; if (r.el.className === c) return;
    if (fl && add[k].endsWith(' cf-kept') && !r.el.classList.contains('cf-kept')) r.el.style.animationDelay = -(performance.now() - fl.t) + 'ms';   // only where the animation starts: one that runs keeps its time
    r.el.className = c;
  });
  const raw = vis.some(j => { const b = bl[j]; return ln === b.a || ln === b.base || ln === b.mid || ln === b.z; }) ? ln : -1;
  const sig = [cf.ver, vis.join(','), raw, gitOp, LH].join('|');
  if (sig !== cf.sig) { cf.sig = sig; cfBuild(bl, vis, raw); }
}
function cfBuild(bl, vis, raw) {                                                           // the captions and the places a click chooses in; a lit side stays lit
  const keep = cf.hot && cfLayer.dataset.v === String(cf.ver) ? cf.hot : null;            // when the text is the same
  cfLayer.textContent = ''; cf.hot = null; cfLayer.dataset.v = cf.ver;
  const pad = parseFloat(getComputedStyle(ta).paddingLeft) || 16, f = document.createDocumentFragment();
  const box = (cls, top, h, j, k) => { const e = document.createElement('div'); e.className = cls; e.style.top = top * LH + 'px'; e.style.height = h * LH + 'px'; if (k) { e.dataset.j = j; e.dataset.k = k; } f.appendChild(e); return e; };
  const cap = (line, j, k, side, who, name) => {
    if (line === raw) return;
    const e = box('cf-cap ' + side, line, 1, j, k); e.style.left = pad + 'px'; e.style.lineHeight = LH + 'px';
    const s = document.createElement('span'); s.className = 'who';
    if (k) { s.dataset.j = j; s.dataset.k = k; }
    s.append(who);
    if (name) { const n = document.createElement('em'); n.textContent = name; s.append(n); }
    e.appendChild(s);
  };
  for (const j of vis) {
    const b = bl[j], ob = b.base >= 0 ? b.base : b.mid, [top, bot] = cfWho(b);
    cap(b.a, j, 'u', 'u', 'ours · ' + top, b.nu);
    if (b.base >= 0) cap(b.base, j, '', 'b', 'как было до расхождения', b.bn);
    cap(b.z, j, 'n', 'n', 'theirs · ' + bot, b.nt);
    if (b.mid !== raw) {                                                                   // the middle line: only its caption chooses; its strip only lights
      const e = box('cf-mid', b.mid, 1); e.dataset.m = j; e.style.left = pad + 'px'; e.style.lineHeight = LH + 'px';
      const s = document.createElement('span'); s.className = 'both'; s.dataset.j = j; s.dataset.k = 'b'; s.textContent = 'оставить оба'; e.appendChild(s);
      box('cf-strip m', b.mid, 1, j, 'b').style.width = pad + 'px';
    }
    if (ob - b.a > 1) box('cf-strip u', b.a + 1, ob - b.a - 1, j, 'u').style.width = pad + 'px';
    if (b.z - b.mid > 1) box('cf-strip n', b.mid + 1, b.z - b.mid - 1, j, 'n').style.width = pad + 'px';
  }
  cfLayer.appendChild(f);
  const el = keep && cfEl(keep);
  if (el) { el.classList.add('on'); cf.hot = { ...keep, el }; }
}
// the element marked `on` for a lit side: the middle line for both, else the strip (pointed from the text box, `s`) or the caption
const cfEl = h => cfLayer.querySelector(h.k === 'b' ? `.cf-mid[data-m="${h.j}"]` : `${h.s ? '.cf-strip' : '.who'}[data-j="${h.j}"][data-k="${h.k}"]`);
function cfHot(h) {                                                                        // light a side (or both) of one block on the painted lines, and mark the pointed element `on`
  const id = x => x ? x.j + x.k + (x.s ? 's' : '') : ''; if (id(cf.hot) === id(h)) return;
  if (cf.hot) { for (const el of hl.querySelectorAll('.cfh-' + cf.hot.k)) el.classList.remove('cfh-' + cf.hot.k); if (cf.hot.el) cf.hot.el.classList.remove('on'); }
  cf.hot = h; ta.classList.toggle('cf-pick', !!(h && h.s && h.k !== 'b'));             // a side's strip: the cursor of a button over the text box
  if (!h) return;
  h.el = cfEl(h); if (h.el) h.el.classList.add('on');
  const b = cfBlocks()[h.j], kids = hl.children, m = /translateY\((-?[\d.]+)px\)/.exec(hl.style.transform), a = m ? Math.round(+m[1] / LH) : 0;
  if (b) for (let i = Math.max(a, b.a); i <= Math.min(a + kids.length - 1, b.z); i++) kids[i - a].classList.add('cfh-' + h.k);
}
const cfTarget = e => { const t = e.target.closest && e.target.closest('[data-k]'); return t && cfLayer.contains(t) && t.dataset.k ? t : null; };
cfLayer.addEventListener('pointerover', e => { const t = cfTarget(e); cfHot(t ? { j: +t.dataset.j, k: t.dataset.k } : null); });
cfLayer.addEventListener('pointerout', e => { if (!e.relatedTarget || !cfLayer.contains(e.relatedTarget) || !cfTarget({ target: e.relatedTarget })) cfHot(null); });
// a plain press on a caption («оставить оба» included; for «ours»/«theirs» anywhere on its row) chooses, on the release: the side is the one
// pressed, a small drift before the release does not matter. A quick second press (click count 2) chooses too, unless the press before it
// already chose (`cf.picked`): the text moved under the pointer and it may now be over the next block
cfLayer.addEventListener('mousedown', e => {
  const t = cfTarget(e); if (!t) return;
  e.preventDefault();                                                                      // the caret and the focus stay in the text box
  if (e.button || e.shiftKey || e.ctrlKey || e.metaKey || e.altKey || (e.detail > 1 && performance.now() - cf.picked < 700)) return;
  if (+cfLayer.dataset.v !== cf.ver || cf.dirty) return;                                   // the text changed under the layer: choose nothing
  const d = { j: +t.dataset.j, k: t.dataset.k, x: e.clientX, y: e.clientY, v: cf.ver };
  window.addEventListener('mouseup', u => {
    if (u.button || Math.abs(u.clientX - d.x) > 12 || Math.abs(u.clientY - d.y) > 12 || cf.dirty || d.v !== cf.ver) return;
    cf.picked = performance.now(); cfAct(d.k, cfBlocks()[d.j]);
  }, { capture: true, once: true });
});
// the strips: drawn only, found by the text box under the pointer. The five listeners below (pointer moves and leave and presses on the
// text box, the selection, the release) exist only while the open file has a block: `cfWire`, called from `cfBlocks` after each scan and
// when no file is open, hangs them when the count becomes above zero and takes them off when it becomes zero (`cf.wired` keeps it once)
function cfStripAt(e) { for (const s of cfLayer.querySelectorAll('.cf-strip')) { const r = s.getBoundingClientRect(); if (e.clientX >= r.left && e.clientX < r.right && e.clientY >= r.top && e.clientY < r.bottom) return s; } return null; }
let cfDown = null, cfDrag = null;                                                          // a plain press on a side's strip, chosen on release unless it became a drag;
const cfOn = {                                                                              // the place a press on a strip put the caret, for a drag from there
  move(e) { if (e.buttons) return; const s = cfStripAt(e); if (s) cfHot({ j: +s.dataset.j, k: s.dataset.k, s: 1 }); else if (cf.hot && cf.hot.s) cfHot(null); },
  leave() { if (cf.hot && cf.hot.s) cfHot(null); },
  down(e) {
    const s = cfStripAt(e);
    if (s && !e.button && !e.shiftKey && e.detail === 1) setTimeout(() => { if (cfDrag === null) cfDrag = ta.selectionStart; });
    cfDown = s && s.dataset.k !== 'b' && !e.button && e.detail === 1 && !(e.shiftKey || e.ctrlKey || e.metaKey || e.altKey)
      ? { j: +s.dataset.j, k: s.dataset.k, x: e.clientX, y: e.clientY, v: cf.ver, sel: [ta.selectionStart, ta.selectionEnd] } : null;
  },
  // a press in the text box's left padding does not anchor a drag by itself: while the button is held the moving caret is spread from there
  sel() {
    if (cfDrag === null || document.activeElement !== ta || ta.selectionStart !== ta.selectionEnd) return;
    const f = ta.selectionStart; if (f !== cfDrag) ta.setSelectionRange(Math.min(f, cfDrag), Math.max(f, cfDrag), f < cfDrag ? 'backward' : 'forward');
  },
  up(e) {
    const d = cfDown; cfDown = null; setTimeout(() => { cfDrag = null; });
    if (!d || e.button || Math.abs(e.clientX - d.x) > 4 || Math.abs(e.clientY - d.y) > 4 || cf.dirty || d.v !== cf.ver) return;
    cfAct(d.k, cfBlocks()[d.j], d.sel);
  },
};
function cfWire(on) {
  if (cf.wired === on) return;
  cf.wired = on; const m = on ? 'addEventListener' : 'removeEventListener';
  ta[m]('pointermove', cfOn.move); ta[m]('pointerleave', cfOn.leave); ta[m]('mousedown', cfOn.down);
  document[m]('selectionchange', cfOn.sel); window[m]('mouseup', cfOn.up, true);
  if (!on) { cfDown = cfDrag = null; if (cf.hot && cf.hot.s) cfHot(null); ta.classList.remove('cf-pick'); }
}
drawAfter.push(cfPaint);
