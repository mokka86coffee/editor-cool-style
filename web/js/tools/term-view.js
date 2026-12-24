'use strict';
// ---- the screen of a terminal on the page: draws the model of term-screen.js as engraved lines. Does nothing until termView() is called ----
//   const v = termView($('tmLog'), termScreen(cols, rows), { answer: s => ..., parsed: n => ... });
//   v.feed(data);  v.resize(cols, rows);  v.show(on);  v.caret(on);  v.fx(on);  v.clear();  v.line(s, end);  v.over();  v.quiet(on);  v.bottom();  v.font();  v.cell();  v.size();  v.back();  v.picked();  v.copied();  v.point(e);  v.stop()
// A line is <div class="tl">, in it one <span class="v-r"> for each row of the model (a soft wrap: several). A row of the screen (.v-on) is a block
// of the exact height with rigid columns; gone up into the past it is inline, the same node, and the browser wraps the whole line again.
// The page is touched once a frame: only changed rows are drawn, no geometry is read. The width of a cell comes from a ResizeObserver on a hidden
// probe, so a new font, a loaded one or another window size is noticed by itself; characters are measured on a canvas, each once per font.
// The height of a row is --tl of terminal.css, in em. opt.wide(): the program went to the second screen or left it (tmWide in terminal.js).
// opt.mouse(on): the program has asked for the mouse or gave it back (term-keys.js).

// the 16 colours as --t0…--t15 on #term: setTheme calls it, what is already drawn follows without redrawing. Red, green and yellow mean the same in
// any theme; blue, magenta and cyan are the palette of the theme (t[6]) with a little of its accent (t[1])
function termPalette(t) {
  const rgb = c => [1, 3, 5].map(i => parseInt(c.slice(i, i + 2), 16));
  const mix = (a, b, k) => { const p = rgb(a), q = rgb(b); return '#' + p.map((v, i) => Math.round(v + (q[i] - v) * k).toString(16).padStart(2, '0')).join(''); };
  const own = c => mix(c, t[1], .15), c = ['#1d2a22', '#ff6b70', '#7dff9a', t[6][3], own(t[6][1]), own(t[6][2]), own(t[6][0]), '#b4e8b4', '#5a7a62'];
  for (let i = 1; i < 7; i++) c.push(mix(c[i], '#ffffff', .25));
  c.push('#d6ffdc'); c.forEach((v, i) => $('term').style.setProperty('--t' + i, v));
}

// the elements of a view and the grid that fits them: shared by the view and by termSize, which only measures (no screen yet, but zsh must begin with the right width)
function termFrame(host, box) {
  const mk = (at, tag, cls) => { const e = document.createElement(tag); e.className = cls; return at.appendChild(e); };
  const root = mk(host, 'div', 'tv'), hold = mk(box, 'div', 'tpb'), probe = mk(hold, 'span', 'tp'); probe.textContent = '0'.repeat(100);
  return { root, hold, probe };
}
const termCell = probe => probe.getBoundingClientRect().width / 100;
const termRow = (root, em) => parseFloat(getComputedStyle(root).lineHeight) || em * 1.85;
function termGrid(root, box, cw, row) {                          // null: the panel is closed
  const w = root.getBoundingClientRect().width, h = parseFloat(getComputedStyle(box).maxHeight) || box.clientHeight; if (!cw || !w) return null;
  return { cols: Math.max(20, Math.min(400, Math.floor(w / cw + .01))), rows: Math.max(4, Math.floor(h / row + .01)) };
}
function termSize(host) {
  const box = host.closest('#term') || host, { root, hold, probe } = termFrame(host, box);
  const g = termGrid(root, box, termCell(probe), termRow(root, parseFloat(getComputedStyle(probe).fontSize) || 10)); root.remove(); hold.remove(); return g;
}

function termView(host, m, opt) {
  opt = opt || {};
  const AT = termScreen.AT, LIMIT = opt.limit || 1500, BATCH = 100, BUDGET = 6;   // rows in the page; new rows drawn in one frame, besides the screen; ms a frame for parsing, and for drawing before the next frame is skipped
  const box = opt.box || host.closest('#term') || host, mk = (tag, cls) => { const e = document.createElement(tag); e.className = cls; return e; };
  const { root, hold, probe } = termFrame(host, box), caret = root.appendChild(mk('div', 'tc')), mark = caret.appendChild(mk('span', ''));
  let shown = true, wantCaret = true, wantFx = true, dead = false;

  // ---- the cell and the odd characters: whose width is not the cell's
  const pen = document.createElement('canvas').getContext('2d'); let cw = 0, rh = 0, em = 10, base = '', zero = 0, odd = new Map();
  function font() {                                               // the font may be another one: what is not plain ASCII is drawn again, in portions
    const c = getComputedStyle(probe); em = parseFloat(c.fontSize) || 10; base = c.fontSize + ' ' + c.fontFamily; odd = new Map();
    pen.font = c.fontWeight + ' ' + base; zero = pen.measureText('0').width;
    for (const r of list) { const s = segs.get(r); if (s && s.odd) stale.add(r); }
    plan();
  }
  const gauge = () => cell(termCell(probe));
  function cell(w) { if (!w || w === cw) return; cw = w; root.style.setProperty('--tw', w + 'px'); font(); if (opt.cell) opt.cell(w); }
  function off(ch, face) {                                        // how much the character lacks to the cell, in em
    const k = face + ch; let d = odd.get(k); if (d !== undefined) return d;
    pen.font = (face || '400') + ' ' + base; d = zero - pen.measureText(ch).width; d = Math.abs(d) < .004 ? 0 : +(d / em).toFixed(5);
    odd.set(k, d); return d;
  }
  // icons of Nerd fonts live in the private area, no font here has them: the branch is ⎇, the rest a neutral dot. The model keeps the original
  const icon = ch => { const c = ch.codePointAt(0); return c === 0xe0a0 ? '⎇' : c >= 0xe000 && c < 0xf900 || c >= 0xf0000 ? '•' : ch; };

  // ---- styles: a style of the model as classes, and a colour of its own as inline css
  const looks = new WeakMap();                                    // by the object: numbers are given out again
  function rgb(n) {
    if (n > 255) return [n >> 16 & 255, n >> 8 & 255, n & 255];
    if (n > 231) return [0, 0, 0].fill(8 + (n - 232) * 10);
    n -= 16; return [n / 36 | 0, (n / 6 | 0) % 6, n % 6].map(v => v && 55 + v * 40);
  }
  const luma = c => c[0] * .299 + c[1] * .587 + c[2] * .114;
  function light(c) { const l = luma(c), k = l < 90 ? (90 - l) / (255 - l) : 0; return c.map(v => Math.round(v + (255 - v) * k)); }   // dark text would drown in the scene
  function look(id) {
    const s = m.styles[id]; let l = looks.get(s); if (l) return l;
    let { fg, bg, at } = s, css = ''; const cls = [], inv = at & AT.INVERSE; if (inv) [fg, bg] = [bg, fg];
    const back = inv || bg >= 0;
    if (fg < 0) { if (inv) cls.push('v-iv'); } else if (fg < 16) cls.push('v-c', 'v-f' + (!fg && !back ? 8 : fg)); else { cls.push('v-c'); css = '--c:rgb(' + (back ? rgb(fg) : light(rgb(fg))) + ')'; }
    if (back && (fg < 0 ? inv : fg < 16 ? !fg : luma(rgb(fg)) < (bg > 15 ? luma(rgb(bg)) : 90))) cls.push('v-dk');   // dark letters on a light cell: only for the selection
    if (back) { cls.push('v-g'); if (bg < 0) cls.push('v-ib'); else if (bg < 16) cls.push('v-b' + bg); else css += (css && ';') + '--b:rgb(' + rgb(bg) + ')'; }
    for (const [bit, name] of [[AT.BOLD, 'bo'], [AT.DIM, 'di'], [AT.ITALIC, 'it'], [AT.UNDER, 'un'], [AT.STRIKE, 'st'], [AT.HIDDEN, 'hi']]) if (at & bit) cls.push('v-' + name);
    l = { cls: cls.join(' '), css, box: !!(back || at & (AT.UNDER | AT.STRIKE)), face: (at & AT.ITALIC ? 'italic ' : '') + (at & AT.BOLD ? '700' : at & AT.ITALIC ? '400' : '') };   // box: seen on a blank too
    looks.set(s, l); return l;
  }

  // ---- a row
  const segs = new WeakMap(), stale = new Set(); let list = [], no = 0;   // segs: row → { row, el, tl, on, cont, odd, no, ch }, ch: the cells it was drawn from, for copying; stale: rows to draw again when there is time
  const LETTER = /^\p{L}/u, PLAIN = { cls: '', css: '', box: false, face: '' };
  function length(r, n) {                                         // the cells worth drawing; a row written to its edge keeps the blanks: the line may go on
    if (r.end >= n) return n;
    while (n && r.ch[n - 1] === ' ' && !(r.st[n - 1] && look(r.st[n - 1]).box)) n--;
    return n;
  }
  function draw(s) {
    const r = s.row, edge = s.on ? Math.min(r.ch.length, m.cols) : r.ch.length, n = length(r, edge), out = [];
    let l = PLAIN, d = 0, text = ''; s.no = no; s.blank = !n; s.odd = false; s.ch = r.ch.slice(0, Math.max(n, Math.min(r.end, edge))); stale.delete(r); fx.delete(s);
    const span = (cls, l, text) => { const e = mk('span', cls); if (l.css) e.style.cssText = l.css; e.textContent = text; out.push(e); return e; };
    const flush = () => { if (text) { if (l === PLAIN && !d) out.push(text); else { const e = span(l.cls, l, text); if (d) e.style.letterSpacing = 'calc(var(--cl, .1em) + ' + d + 'em)'; } } text = ''; };
    for (let i = 0; i < n; i++) {
      let ch = r.ch[i], k = r.st[i] ? look(r.st[i]) : PLAIN, e = 0, fix = 0; if (ch === '') continue;
      if (k !== PLAIN && !k.cls) k = PLAIN;
      if (ch === ' ' && !k.box) { if (!l.box && !d) { text += ' '; continue; } k = PLAIN; }   // a blank has no colour: it does not cut a run
      else if (r.ch[i + 1] === '') { fix = 2; ch = icon(ch); }
      else if (k.face || ch > '~') { ch = icon(ch); s.odd = true; e = off(ch, k.face); if (e && !(ch <= '~' || LETTER.test(ch))) fix = 1; }   // letters of a fallback font: one run with its own spacing, not a span each
      if (fix) { flush(); l = PLAIN; d = 0; span((k.cls + ' v-w' + fix).trim(), k, ch); continue; }
      if (k !== l || e !== d) { flush(); l = k; d = e; }
      text += ch;
    }
    flush(); s.el.replaceChildren(...out);
  }

  // ---- the lines: the page holds the end of (past + screen), up to LIMIT rows. After a flood (over BATCH new rows in a frame) what
  // was drawn stays, the last of the new rows go below it, and those between them (gap) come in portions
  let from = 0, total = 0, count = 0, alt = false;                // from, total: the first row in the page and the end of the past, counted with m.base; count: rows of the screen shown
  let gap = null;                                                 // { a, b }: the rows of the past from a to b, counted with m.base, are not drawn yet; those above a and from b on are
  // cut: rows gone from the top of the page; same: the rows after them, all of the past, nothing about them has changed and they are not walked; next: what
  // the page holds below them; past: where the screen begins, counted in the new list. All anew: cut and same are 0
  function sync(cut, same, next, past, born) {
    const keep = new Set(next), drop = r => { const s = segs.get(r); s.el.remove(); if (s.tl) s.tl.remove(); segs.delete(r); stale.delete(r); fx.delete(s); young.delete(s); };
    for (let i = 0; i < cut; i++) drop(list[i]);
    for (let i = cut + same; i < list.length; i++) if (!keep.has(list[i])) drop(list[i]);
    list.splice(cut + same, Infinity, ...next); list.splice(0, cut);
    let L = root.firstChild, S = null, tl = null, i = 0;          // L, S: the node expected next among the lines, and in the line
    const hole = gap ? gap.a - from : Infinity, lost = gap ? gap.b - gap.a : 0;   // hole: the first row below the gap, it does not go on the line above
    if (same) {
      if (!segs.get(list[0]).tl) { let n = 1; while (n < same && list[n].cont) n++; lay(n); }   // the line was cut at the top: its rest needs a node of its own
      const e = segs.get(list[same - 1]).el; i = same; tl = e.parentNode; S = e.nextSibling; L = tl.nextSibling;
    }
    lay(list.length);
    function lay(to) { for (; i < to; i++) {
      const r = list[i], on = i >= past; let s = segs.get(r); if (i === hole) tl = null;
      if (!s) { s = { row: r, el: mk('span', on ? 'v-r v-on' : 'v-r'), tl: null, on, cont: false, odd: false, no }; segs.set(r, s); draw(s); if (!s.blank) born.push(s); s.late = !on && from + i + (i >= hole ? lost : 0) < total; }
      else if (s.on !== on) { s.on = on; s.el.className = on ? 'v-r v-on' : 'v-r'; if (r.ch.length > m.cols) draw(s); }
      s.cont = r.cont;
      if (r.cont && tl) { if (s.tl) { if (L === s.tl) L = L.nextSibling; s.tl.remove(); s.tl = null; } }
      else { tl = s.tl || (s.tl = mk('div', 'tl')); if (tl === L) L = L.nextSibling; else root.insertBefore(tl, L); S = tl.firstChild; }
      if (s.el === S) S = S.nextSibling; else tl.insertBefore(s.el, S);
    } }
  }
  let away = null, wipes = 0;                                     // away: where the reader was before the second screen, null: at the end, or the end was asked for since; wipes: m.wipes seen
  function paint() {                                              // false: nothing is drawn, the reader is up in rows that would have to go; the rows wait in the model till the end is asked for
    const c = m.cursor(), end = m.base + m.hist.length, grown = Math.max(0, end - total), born = [], swap = alt !== m.alt;
    let k = m.rows.length; if (!m.alt && !m.full) while (k && !(wantCaret && k - 1 <= c.y) && !length(m.rows[k - 1], m.cols)) k--;   // blank rows below the cursor are not there
    const low = gap && !follow ? m.base : floor(end, k);          // a gap is closed for a reader gone up too: the rows over LIMIT wait for that
    if (!follow && !swap && !m.alt && from < low) { settle(); return false; }   // what is being decoded ends here: no frame would finish it
    no++; const { changed, moved } = m.take(), back = swap && !m.alt && away; let first = from, hole = null;
    if (swap && m.alt) { away = follow ? null : { from, top }; goal = null; follow = true; }
    if (!m.alt) {
      const more = Math.max(0, BATCH - grown);
      if (swap) first = back ? away.from : end - BATCH;
      else if (grown > BATCH && follow) {
        let a = gap ? gap.a : total, over = 0;                    // over: rows of the old screen written over since. They stay and are drawn again in this frame, so they count in BATCH
        if (!gap) for (; a < end - BATCH && segs.has(m.hist[a - m.base]); a++) if (changed.includes(m.hist[a - m.base])) over++;
        hole = { a, b: Math.min(end, end - BATCH + over) };
      }
      else if (gap) hole = { a: gap.a, b: gap.b - more };
      else first -= more;
      if (hole && Math.max(first, low) >= hole.a) { first = hole.b; hole = null; }   // nothing is left above the gap
      else if (hole && hole.b <= hole.a) hole = null;
      first = Math.min(end, Math.max(first, low));
    }
    let again = moved || swap || k !== count || first !== from || !!(gap || hole);
    if (!again) for (const r of changed) { const s = segs.get(r); if (s && s.cont !== r.cont) again = true; }
    if (again) {                                                  // the past only grows at its end and goes from its top: what the page has of it stays, unless rows come back above it or the screen is another one
      const kept = !swap && !m.alt && first >= from && !(gap && first >= gap.a), cut = kept ? Math.min(first, total) - from : 0;
      const same = kept ? Math.max(0, Math.min(total, gap ? gap.a : total) - first) : 0, at = first + same - m.base; from = first; gap = hole;
      const next = m.alt ? m.rows.slice() : (gap ? m.hist.slice(at, gap.a - m.base).concat(m.hist.slice(gap.b - m.base)) : m.hist.slice(at)).concat(m.rows.slice(0, k));
      sync(cut, same, next, m.alt ? 0 : end - from - (gap ? gap.b - gap.a : 0), born);
    }
    for (const r of changed) { const s = segs.get(r); if (s && s.no !== no) { const was = s.blank; draw(s); if (was && !s.blank) born.push(s); } }
    if (stale.size) for (let i = list.length - 1, n = 0; i >= 0 && n < BATCH && stale.size; i--) if (stale.has(list[i])) { draw(segs.get(list[i])); n++; }
    total = end; count = k; alt = m.alt;
    effects(born, swap || m.wipes > 1 && m.wipes !== wipes, c.y); wipes = m.wipes;   // cleared again and again: a program that redraws itself
    place(c, k); if (back) { follow = false; box.scrollTop = goal = away.top; away = null; } else if (again && follow) box.scrollTop = 1e9;
    return true;
  }
  const floor = (end, k) => Math.max(m.base, end + k - LIMIT);
  let put = '', sign = '', form = 0;
  function place(c, k) {                                          // the caret hangs from the bottom: rows of the screen have the exact height, lines of the past may not
    const on = wantCaret && c.on && c.y < k; if (caret.hidden === on) caret.hidden = !on; if (!on && !(opt.field && c.y < k)) return;   // opt.field: the empty field of term-keys.js, it goes with the caret, a hidden one too
    const at = 'translate(calc(var(--tw) * ' + c.x + '), calc(var(--tl, 1.85) * ' + (c.y + 1 - k) + 'em))', ch = icon(m.rows[c.y].ch[c.x] || ' ');
    if (at !== put) { caret.style.transform = put = at; if (opt.field) opt.field.style.transform = at; }
    if (ch !== sign) mark.textContent = sign = ch;
    if (m.shape !== form) { form = m.shape; caret.className = 'tc' + (form > 4 ? ' c-bar' : form > 2 ? ' c-un' : '') + (form && form % 2 === 0 ? ' c-still' : ''); }
  }

  // ---- a new line flashes, a finished one is "decoded" (TMG and the pace are those of tmFx in terminal.js): only the output on the main screen, in small portions
  const young = new Set(), fx = new Map(); let fxAt = 0;          // young: drawn, not finished yet
  function effects(born, swap, y) {                               // a row rewritten (over) was seen already, a line of the page (own) only flashes
    const calm = still || !wantFx || m.alt || swap; born = born.filter(s => !s.late && !s.row.over && !s.row.plain);
    if (calm || born.length > 30) young.clear();
    else for (const s of born) { young.add(s); if (s.tl) s.tl.classList.add('new'); }
    for (const s of young) {
      if (s.row.over) { young.delete(s); continue; }
      if (s.on && m.rows.indexOf(s.row) >= y) continue;
      young.delete(s); if (s.row.own || fx.size > 40 || s.el.parentNode.textContent.length > 160) continue;
      const parts = []; let len = 0; for (const e of s.el.childNodes) if (!/v-w[12]$/.test(e.className || '')) { const t = e.nodeType === 3 ? e : e.firstChild; parts.push([t, t.data]); len += t.data.length; }
      if (len > 1) fx.set(s, { parts, len, at: 0 });
    }
    const t = performance.now(); if (!fx.size || t - fxAt < 34) return;
    fxAt = t; for (const [s, f] of fx) { f.at += Math.max(2, Math.ceil(f.len / 7)); noise(f); if (f.at >= f.len) fx.delete(s); }
  }
  function noise(f) {
    let left = f.at;
    for (const [node, text] of f.parts) { const n = Math.max(0, Math.min(left, text.length)); left -= text.length; node.data = text.slice(0, n) + text.slice(n).replace(/\S/g, () => TMG[Math.random() * TMG.length | 0]); }
  }
  function settle() { for (const f of fx.values()) { f.at = f.len; noise(f); } fx.clear(); young.clear(); }
  root.addEventListener('animationend', e => { if (e.target.classList.contains('new')) e.target.classList.remove('new'); });   // or it would flash again when the panel is opened

  // ---- selecting with the mouse: while the button is down, and while something here is selected, nothing is drawn, or the browser would lose the selection
  // with the nodes. Parsing goes on, and the memory is bounded as for a reader up in the past: LIMIT rows here, as many in the model. Then one paint
  let press = false, chosen = false, end = null;                  // end: the end was followed when the button went down, scrolled to here; null: the reader was up
  function over() {                                               // the browser scrolls by itself under a mouse near the edge: a few rows of that are not a reader gone up
    if (end !== null && Math.abs(top - end) < em * 6) { follow = true; box.scrollTop = 1e9; }
    end = null; plan();
  }
  function pick() {                                               // on every selectionchange of the page, the caret in the code too: a field in focus has a selection of its own
    const a = document.activeElement, was = chosen, s = a && /^(TEXTAREA|INPUT)$/.test(a.tagName) ? null : getSelection();
    chosen = !!s && !s.isCollapsed && (root.contains(s.anchorNode) || root.contains(s.focusNode));
    if (chosen && !was) settle(); else if (was && !chosen && !press) over();
  }
  // the click taken by a program (tmPress in term-keys.js, it hears it first) is not for selecting. mouseup may never come (a menu on Ctrl+click has eaten
  // it): the menu itself, or a move with no button down, ends the wait too
  function grab(e) { if (e.button === 0 && !e.defaultPrevented) { if (!chosen) end = follow ? top : null; press = true; settle(); } }   // what is being decoded ends before the browser looks where the text is
  function drop() { if (press) { press = false; pick(); if (!chosen) over(); } }
  // heard only while the panel is shown (show): what the mouse has begun ends when it closes, and what became of the selection meanwhile is asked on opening
  const ears = [[box, 'mousedown', grab, true], [window, 'mouseup', drop, true], [window, 'dragend', drop, true], [window, 'contextmenu', drop, true], [window, 'mousemove', e => { if (press && !e.buttons) drop(); }, true], [window, 'blur', e => { if (e.target === window) drop(); }, true], [document, 'selectionchange', pick, true], [document, 'visibilitychange', wake]];
  tmHear(ears, true);
  function cellAt(s, node, at, up) {                              // the cell of a row at a point of its nodes; up: a character cut in half counts whole
    const r = document.createRange(); r.setStart(s.el, 0); r.setEnd(node, at); let left = r.toString().length, i = 0;
    for (; left > 0 && i < s.ch.length; i++) left -= icon(s.ch[i]).length;
    return left < 0 && !up ? i - 1 : i;
  }
  function copied() {                                             // the selected text as the program printed it: a line wrapped by the width is one, no blanks at the ends, the icons are the original ones. '': nothing of ours
    const g = getSelection(); if (!chosen || !g.rangeCount) return '';
    const r = g.getRangeAt(0), out = []; let rest = '';           // rest: what is left of the last row behind the selection
    const h = gap ? gap.a - from : 0, has = i => r.intersectsNode(segs.get(list[i]).el);   // selected across the gap: its rows are in the model
    const rows = h && has(h - 1) && has(h) ? list.slice(0, h).concat(m.hist.slice(Math.max(0, gap.a - m.base), Math.max(0, gap.b - m.base)), list.slice(h)) : list;
    for (const row of rows) {
      const s = segs.get(row) || { ch: row.ch.slice(0, Math.max(length(row, row.ch.length), Math.min(row.end, row.ch.length))), cont: row.cont }; if (s.el && !r.intersectsNode(s.el)) continue;
      const head = !!s.el && s.el.contains(r.startContainer), tail = !!s.el && s.el.contains(r.endContainer), a = head ? cellAt(s, r.startContainer, r.startOffset, false) : 0, b = tail ? cellAt(s, r.endContainer, r.endOffset, true) : s.ch.length;
      if ((head || tail) && a >= b) continue;                     // only touched: a triple click ends at the start of the next line
      const t = s.ch.slice(a, b).join(''); rest = s.ch.slice(b).join('').trim(); if (s.cont && out.length) out[out.length - 1] += t; else out.push(t);
    }
    return out.map((t, i) => rest && i === out.length - 1 ? t : t.replace(/ +$/, '')).join('\n').replace(/\n+$/, '');
  }

  // ---- the queue and the frame
  const queue = []; let wide = false, mouse = false, spent = 0, raf = 0, timer = 0, skip = false;
  const seen = () => shown && !document.hidden;
  function own({ line, end, stay }) {                                   // a line of the page itself, on a row of its own below all the text; end: the program is over, the modes it left are put right
    const full = m.full; m.feed(end ? '\x18\x1b[?1049l\x1b[!p' : '\x18'); if (stay) { m.full = full; return; }   // a cleared screen stays cleared
    const c = m.cursor(); let k = m.rows.length; while (k && !m.text(m.rows[k - 1])) k--;
    if (k > c.y) m.feed('\x1b[' + k + ';1H\r\n'); else if (c.x) m.feed('\r\n');
    if (line == null) return;
    m.feed(line); for (let i = m.cursor().y; i >= 0; i--) { m.rows[i].own = true; if (!m.rows[i].cont) break; }
    m.feed('\x1b[m\r\n');
  }
  // what zsh draws at its prompt (row.plain) neither flashes nor is decoded; the mark comes with the text, in the queue: a short command begins and ends within a frame
  let prompt = false, first = null;                               // first: the row where the prompt begins (m.resize)
  function hush(on) { prompt = on; first = on ? m.rows[m.cursor().y] : null; if (!on) for (let i = m.cursor().y; i < m.rows.length; i++) m.rows[i].plain = false; }
  function pump(all) {                                            // parses for BUDGET ms a frame, the rest waits; all: to the end
    let n = 0;
    while (queue.length && (all || spent < BUDGET)) {
      if (queue[0].line !== undefined) { own(queue.shift()); continue; }
      if (queue[0].quiet !== undefined) { hush(queue.shift().quiet); continue; }
      const t = performance.now(), q = queue[0], part = q.length > 8192 ? q.slice(0, 8192) : q; if (part === q) queue.shift(); else queue[0] = q.slice(8192);
      const row = prompt && m.rows[m.cursor().y], a = m.feed(part); if (prompt) for (let i = Math.max(0, m.rows.indexOf(row)); i < m.rows.length; i++) m.rows[i].plain = true;
      n += part.length; spent += performance.now() - t; if (a && opt.answer) opt.answer(a);
    }
    if (wide !== m.alt) { wide = m.alt; if (opt.wide) opt.wide(); }
    if (mouse !== m.mouse > 0) { mouse = !mouse; if (opt.mouse) opt.mouse(mouse); }
    if (n && opt.parsed) opt.parsed(n);
  }
  function plan() { if (dead) return; if (seen()) { if (!raf) raf = requestAnimationFrame(frame); } else if (queue.length && !timer) timer = setTimeout(() => { timer = 0; spent = 0; pump(document.hidden); plan(); }, 16); }
  function frame() {
    raf = 0; spent = 0; pump(); if (!seen() || m.held()) return plan();   // held: half a frame of the program (?2026), looked at again until it is whole or too late
    if (press || chosen) { if (queue.length) plan(); return; }     // the end of the selection asks for a frame
    if (skip) { skip = false; return plan(); }
    const t = performance.now(), done = paint(); skip = performance.now() - t > BUDGET;
    if (!done) { if (queue.length) plan(); return; }
    if (queue.length || stale.size || fx.size || gap || !m.alt && from > floor(total, count)) plan();
  }
  function wake() { if (document.hidden) pump(true); if (!seen()) { settle(); cancelAnimationFrame(raf); raf = 0; } plan(); }

  // ---- scrolling back: the end is followed until the reader goes up. Geometry is read here, on the event, not in the frame that draws
  let follow = true, top = 0, goal = null;                       // goal: where the reader was, till the panel is back to its width (back)
  function scrolled() { const t = top = box.scrollTop, was = follow; follow = box.scrollHeight - box.clientHeight - t < 8; if (follow && !was) plan(); tmFade(box, t > 2 && !(opt.field && follow && m.full)); }   // a screen cleared by zsh: its prompt is the first row, no fading there
  box.addEventListener('scroll', scrolled, { passive: true }); document.fonts.addEventListener('loadingdone', font);
  const watch = new ResizeObserver(e => cell(e[0].contentRect.width / 100)); watch.observe(probe);
  gauge(); plan();

  return {
    m, root,
    feed(data) { if (dead || !data.length) return; queue.push(data); pump(document.hidden); plan(); },   // a hidden tab: at once, its timers are choked and the program would wait for them
    line(s, end) { if (dead) return; queue.push({ line: s == null ? null : s, end }); pump(document.hidden); plan(); },   // s: text with colours, null: only begin a new row
    over() { if (!dead) { queue.push({ line: null, end: true, stay: true }); plan(); } },   // the program is over: only its modes are put right, the cursor stays
    quiet(on) { queue.push({ quiet: on }); plan(); },
    app: () => m.app, pasting: () => m.paste,
    resize(cols, rows) { m.resize(cols, rows, opt.field ? first : undefined); for (const r of m.rows) if (segs.has(r)) stale.add(r); if (follow) box.scrollTop = 1e9; scrolled(); plan(); },
    cell() { gauge(); return cw; },                                // measured now: the look of the panel has just changed
    size() {                                                      // the grid that fits the panel; null: it is closed. Reads geometry: call it when the size changes, not per frame
      gauge(); rh = termRow(root, em); return termGrid(root, box, cw, rh);
    },
    back() { if (goal !== null) { box.scrollTop = goal; goal = null; scrolled(); } },   // the panel has its width again after the second screen
    show(on) { shown = on; tmHear(ears, on); if (on) pick(); else drop(); wake(); },
    caret(on) { wantCaret = on; plan(); },
    fx(on) { wantFx = on; if (!on) settle(); },
    clear() { pump(true); m.wipe(); follow = true; away = null; plan(); },
    picked: () => chosen, copied,
    // the cell of the screen under the mouse, from 0; above the screen, in the past, y < 0. Rows are counted from the bottom, as the caret hangs. One
    // rectangle is read, on the event; the size of a cell is known. row: the height of one
    point(e) {
      const r = root.getBoundingClientRect(), row = rh || em * 1.85, y = count - 1 - Math.floor((r.bottom - e.clientY) / row);
      return { x: Math.max(0, Math.min(m.cols - 1, Math.floor((e.clientX - r.left) / cw))), y: Math.min(m.rows.length - 1, y), row };
    },
    bottom(soft) { if (soft && !follow) return; if (!soft) away = goal = null; follow = true; box.scrollTop = 1e9; plan(); },   // soft: not if the reader is up
    font,
    stop() { dead = true; cancelAnimationFrame(raf); clearTimeout(timer); watch.disconnect(); tmHear(ears, false); box.removeEventListener('scroll', scrolled); document.fonts.removeEventListener('loadingdone', font); root.remove(); hold.remove(); },
  };
}
