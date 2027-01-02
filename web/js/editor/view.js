'use strict';
// ---- view: only the lines on screen are painted ----
let lang = langOf('x.txt'), starts = [0], states = [0], nLines = 1, LH = 18, CHW = 6, drawQ = 0, hlTop = 0, drawTop = 0, drawRaw = 0, drawLeft = 0, drawView = 0;   // drawLeft: the scroll to the side of the last draw, for drawAfter: read there it would make a layout; hlTop: the first row painted in #hl (a row of the screen, not a line: folded lines have none, fold.js); drawTop: the scroll the last draw() was made at, counted from the first line, never below 0; drawRaw: the same scroll as the browser keeps it; drawView: the height of the field seen then
// The room a heading takes over the first line, inside the scroll (px; 0: none). A scroll is compared with lines and set by a line only through these two.
let edPad = 0;
const codeTop = (y = edBody.scrollTop) => y - edPad;                                       // the scroll counted from the first line: below 0 while the heading is in sight
const codeTo = (y, r) => r === 0 ? 0 : Math.max(0, y + edPad);                             // the scroll that brings y of the lines to the top. r: the row it is for, where it is known: the first one brings the heading too
// The one place that changes the room: the code on screen stands, in the other tabs as well; a file at its top stays there. The margin itself is the
// caller's: more room is put in before the call, less is taken away after it, or the browser cuts the scroll near the end of the file.
function edPadSet(n) {
  const by = n - edPad, to = y => y > 0 ? Math.max(0, y + by) : 0; if (!by) return;
  const y = to(edBody.scrollTop); edPad = n; for (const d of docs.values()) d.scroll[0] = to(d.scroll[0]);
  edBody.scrollTop = y; draw();
}
// Another height of a line without a change of the text (in and out of «камин», setTheme): f lays the code out anew, then every open file is brought to the
// line that was at its top. In lines, not in px, so it does not matter in what order f changes LH and edPad; a file at its top stays there
function rowsKeep(f) {
  const lh = LH, pad = edPad, row = y => y > 0 ? (y - pad) / lh : null, to = (r, y) => r === null ? 0 : r < 0 ? y : codeTo(r * LH), at = row(edBody.scrollTop), all = [...docs.values()].map(d => [d, row(d.scroll[0])]);
  f(); if (LH === lh) return;
  for (const [d, r] of all) d.scroll[0] = to(r, d.scroll[0]);
  edBody.scrollTop = to(at, edBody.scrollTop); draw();
}
// ---- pinned context ----
const stick = document.createElement('div'); stick.id = 'stick'; stick.hidden = true; $('ed').appendChild(stick); let stickKey = '';
const STICK_MAX = 3, indentOf = l => { let n = 0; for (let i = 0; i < l.length; i++) { const c = l[i]; if (c === ' ') n++; else if (c === '\t') n += 4; else break; } return n; };
const lineText = (i, v) => v.slice(starts[i], i + 1 < nLines ? starts[i + 1] - 1 : v.length);
function ancestors(at, v) {                                                                // the lines that open the blocks line `at` sits in, outermost first: by indentation, so it works for braces and for Python alike
  const out = []; let lim = -1, i = at;
  for (; i < nLines && i < at + 200; i++) { const l = lineText(i, v); if (l.trim()) { lim = indentOf(l) + (/^\s*[}\])]/.test(l) ? 1 : 0); break; } }
  for (let k = Math.min(at, i) - 1; k >= 0 && lim > 0; k--) {
    const l = lineText(k, v), t = l.trim(); if (!t) continue; const n = indentOf(l); if (n >= lim) continue;
    if (/^\}\s*(else|catch|finally)\b/.test(t)) { out.unshift(k); lim = n; continue; }          // "} else {" is the header of what follows it
    if (/^[}\])]/.test(t)) { lim = n + 1; continue; }                                        // any other closing line: what opened it is at the same depth
    if (/([{(\[:=,]|=>)\s*(\/\/.*)?$/.test(t) && !/^(\/\/|#|\*|\/\*|<!--)/.test(t)) out.unshift(k);   // only lines that open something: a statement carried over to the next line is not a block
    lim = n;
  }
  return out;
}
// the lines pinned over the code when row `first` is the one at its top
function stickAt(first, v) {
  let anc = [], n = 0; if (!cur || first <= 0) return anc;
  for (let pass = 0; pass < 3; pass++) { const at = lineOf(first + n); anc = ancestors(at, v).filter(k => k < at).slice(0, STICK_MAX); if (anc.length === n) break; n = anc.length; }
  return anc;
}
// How many rows to leave over `row` for it to be the first whole one under the pinned lines: counted for the place the code comes to, not for the one it
// leaves. One at least: with nothing pinned a line keeps a row of air over it
function stickOver(row, v) { let k = 1; while (k < STICK_MAX && stickAt(row - k, v).length > k) k++; return k; }
function stickPaint(top, v) {
  const anc = top > 1 ? stickAt(Math.floor(top / LH), v) : [];
  const key = anc.length ? cur.path + ':' + anc.join(',') + ':' + anc.map(k => starts[k + 1] - starts[k]).join(',') + (synMarks ? 'k' : '') : '';
  if (key === stickKey) return; stickKey = key; stick.hidden = !anc.length;
  stick.innerHTML = anc.map(k => `<span class="sl" data-l="${k + 1}"><u>${k + 1}</u>${paint(lineText(k, v), states[k], lang) || ' '}</span>`).join('');
}
stick.addEventListener('mousedown', e => { const sl = e.target.closest('.sl'); if (sl) { e.preventDefault(); gotoLine(+sl.dataset.l); ta.focus({ preventScroll: true }); } });
stick.addEventListener('wheel', e => { edBody.scrollTop += e.deltaY; }, { passive: true });
let lineK = 1.85;                                                                          // the line by the size of the letters: of the chosen font (fontPut, looks.js)
function measure() {
  // a whole number of pixels per line: fractional line heights are snapped differently by the two layers, and over thousands of lines the caret drifts off its text
  LH = Math.max(10, Math.round(parseFloat(getComputedStyle(hl).fontSize) * lineK)); $('ed').style.setProperty('--lh', LH + 'px'); $('ed').style.setProperty('--lhm', (LH >> 1) + 'px');   // --lhm: where the tick of a line is, on a whole pixel
  { const cs = getComputedStyle(hl); stick.style.fontFamily = cs.fontFamily; stick.style.fontSize = cs.fontSize; stick.style.fontWeight = cs.fontWeight; stick.style.letterSpacing = cs.letterSpacing; stick.style.tabSize = cs.tabSize; stick.style.textTransform = cs.textTransform; stickKey = '~';
    // the same face for the code shown outside the editor (a pocket card, the definition window): on the root, so a change of font or size in the menu
    // (scene/looks.js sets them on #ed only, relayout brings it here) reaches the cards and windows already open
    const rs = document.documentElement.style; rs.setProperty('--code-ff', cs.fontFamily); rs.setProperty('--code-fs', cs.fontSize); rs.setProperty('--code-lh', LH + 'px');
    rs.setProperty('--code-fw', cs.fontWeight); rs.setProperty('--code-ls', cs.letterSpacing); rs.setProperty('--code-tt', cs.textTransform); }
  // a long sample: the piece of a long line is placed tens of thousands of characters in, where the error of a short one adds up to pixels
  const s = document.createElement('span'); s.textContent = '0'.repeat(5000); s.style.visibility = 'hidden'; hl.appendChild(s); CHW = s.getBoundingClientRect().width / 5000 || 6; s.remove();
  // heavier brackets, dots, commas and called names (code.css, D131) must keep the width of a plain glyph: the difference per glyph of the bold face is taken back with letter-spacing
  { const cs = getComputedStyle(hl), w = (f) => { const e = document.createElement('span'); e.textContent = '(),.;[]{}ab'.repeat(4); e.style.cssText = 'visibility:hidden;font-weight:' + f; hl.appendChild(e); const r = e.getBoundingClientRect().width / 44; e.remove(); return r; };
    const fw = +cs.fontWeight || 400, d = w(fw) - w(fw + 100), ls = parseFloat(cs.letterSpacing) || 0;
    document.documentElement.style.setProperty('--code-bls', (ls + (Math.abs(d) < 0.003 ? 0 : d)).toFixed(3) + 'px'); }
  { const cs = getComputedStyle(hl); TAB = +cs.tabSize || 4; wideW.clear(); lineW = new Map(); plainC.clear();
    wideCtx.font = `${cs.fontStyle} ${cs.fontWeight} ${cs.fontSize} ${cs.fontFamily}`;     // by its parts: with font-variant-ligatures off («камин») cs.font is an empty string, and the canvas would keep the face it had
    wideCtx.letterSpacing = cs.letterSpacing === 'normal' ? '0px' : cs.letterSpacing; gutPut();
    // Latin, Greek and Cyrillic letters are as wide as ASCII in a monospaced font: then only the other characters make a line wider than its length
    const same = ch => Math.abs(wideCtx.measureText(ch).width - CHW) < CHW * .02;
    WIDE = same('é') && same('ω') && same('ж') ? '[^\\x00-\\x7f\\u00a0-\\u04ff]' : '[^\\x00-\\x7f]'; }
}
// GUT: the strip of the field left of the code, where the ruler is (--gut in the styles; the code area stands right of it by --gsh, code.css); edWidth: the
// visible code without it. The strip depends on the line height alone (room for the bend and five digits), so the code never moves with the length of the
// file. In a narrow window the ruler is hidden, and the strip is the plain margin. The window's resize comes here too, by relayout()
let GUT = 22; const slim = matchMedia('(max-width: 860px)');
const edWidth = () => edBody.clientWidth - GUT;
function gutPut() {
  const g = slim.matches ? 22 : Math.ceil(6.25 * LH); if (g === GUT) return;
  GUT = g; document.documentElement.style.setProperty('--gut', g + 'px');
}
slim.addEventListener('change', gutPut);   // at once with the styles of that width: relayout() comes later, and the bubbles would stand at the old strip
function rescan() {
  const r = scan(ta.value, lang); starts = r.starts; states = r.states; nLines = starts.length; edHeight();
  // a new width lays out the whole text of the field again, so past the window it goes by steps of 32 characters, not with each key in the longest line
  const w = Math.ceil(widest(ta.value, r.maxLen * CHW) + 8 * CHW) + 48 + (typeof pl === 'object' && pl.on ? KM_PL.room : 0), view = edWidth(), step = 32 * CHW;
  edIn.style.width = (w <= view ? view : Math.ceil(Math.ceil(w / step) * step)) + 'px';
}
function edHeight() {                                                                      // also by itself when blocks are folded or opened (foldList, fold.js): the text is the same then
  edIn.style.height = nRows() * LH + Math.round((parseFloat(getComputedStyle(edBody).maxHeight) || edBody.clientHeight) * .6) + 'px';      // room below the last line, so the end of the file scrolls up out of the dissolving zone
}
// the width of the widest line: `scan` counts characters, which is the width while every character is as wide as ASCII; lines with wider ones
// (`WIDE`: CJK, emoji, and the rest when the font sets them apart) are laid out by `colX`. The widths of one pass are kept by the text of their line
// and serve the next pass, so a keystroke measures only the line it changed, and lines that left the file leave the cache with it
let lineW = new Map(), WIDE = '[^\\x00-\\x7f]';
function widest(v, w) {
  const re = new RegExp(WIDE, 'g'), seen = new Map(); let m;
  while ((m = re.exec(v))) {
    const i = lineAt(m.index), l = v.slice(starts[i], i + 1 < nLines ? starts[i + 1] - 1 : v.length);
    let lw = lineW.get(l); if (lw === undefined) lw = colX(l, l.length);
    seen.set(l, lw); if (lw > w) w = lw;
    if (i + 1 >= nLines) break; re.lastIndex = starts[i + 1];
  }
  lineW = seen;
  return w;
}
function lineAt(off) { let a = 0, b = nLines - 1; while (a < b) { const m = (a + b + 1) >> 1; if (starts[m] <= off) a = m; else b = m - 1; } return a; }
function caret() { const at = ta.selectionDirection === 'backward' ? ta.selectionStart : ta.selectionEnd, ln = lineAt(at); return [ln, at - starts[ln]]; }
const LONG = 2000;                                                                         // longer lines (minified files) are not coloured, and only the part of them in view is laid out: shadowed text 100 000 characters wide takes seconds to paint
let TAB = 4; const wideW = new Map(), wideCtx = document.createElement('canvas').getContext('2d');   // the width of each character outside ASCII, measured once in the layer's font
function wideOf(ch) {                                                                     // a width within 2 % of ASCII is taken as ASCII, so such text adds up the same as `scan` counts it
  let w = wideW.get(ch); if (w === undefined) { w = wideCtx.measureText(ch).width; if (Math.abs(w - CHW) < CHW * .02) w = CHW; wideW.set(ch, w); } return w; }
const tabTo = x => { const s = TAB * CHW; return Math.ceil(x / s + 1e-6) * s - x; };       // from x to the next tab stop, as the textarea does, also after characters of fractional width
const plainC = new Map();                                                                  // whether a line has neither tabs nor wide characters, by its text: asked once per line
function plain(l) { let p = plainC.get(l); if (p === undefined) { if (plainC.size > 64) plainC.clear(); plainC.set(l, p = !new RegExp('\t|' + WIDE).test(l)); } return p; }
function colX(l, c) {                                                                      // the pixel x of column c of line l: a plain line is c characters wide, tabs and wide characters are laid out
  c = Math.min(c, l.length);
  if (plain(l)) return c * CHW;
  if (c === l.length && lineW.has(l)) return lineW.get(l);                                // the whole line: measured by `widest` in this pass or the last
  let x = 0;
  for (let k = 0; k < c;) { const ch = l.charCodeAt(k), n = ch >= 0xd800 && ch < 0xdc00 ? 2 : 1; x += ch === 9 ? tabTo(x) : ch < 128 ? CHW : wideOf(l.substr(k, n)); k += n; }
  return x;
}
function longPiece(l) {                                                                    // the piece of a long line around the visible part, plain, moved to where it stands in the line
  const from = edBody.scrollLeft - 200 * CHW, to = edBody.scrollLeft + edBody.clientWidth + 200 * CHW;
  let x = 0, k = 0, c0 = -1, x0 = 0;
  while (k < l.length && x < to) {                                                         // by code points, so the piece never cuts a surrogate pair
    if (c0 < 0 && x >= from) { c0 = k; x0 = x; }
    const c = l.charCodeAt(k), n = c >= 0xd800 && c < 0xdc00 ? 2 : 1;
    x += c === 9 ? tabTo(x) : c < 128 ? CHW : wideOf(l.substr(k, n));
    k += n;
  }
  if (c0 < 0) { c0 = k; x0 = x; }
  return `<span data-c0="${c0}" style="margin-left:${x0.toFixed(2)}px">${esc(l.slice(c0, k))}</span>`;
}
// The lines in #hl, one record for each element: `key` is all its content is made of (the state it starts in, the notes and marks after the text, the
// text), `cls` the class given here. draw() makes anew only the lines whose key is not among those of the last draw; a class alone is changed in place.
// So an element lives on from draw to draw: what is added to one in `drawAfter` has to be taken back there too (brackets.js, conflict.js)
let hlRows = [], hlN = 0, hlLang = null;                                                    // hlN: nRows() of the last draw
const hlTpl = document.createElement('template'), hlHas = (k, p, key) => k >= p && k < hlRows.length && hlRows[k].key === key;
function hlPut(rows) {
  const kept = new Set(rows); for (const r of hlRows) if (!kept.has(r)) r.el.remove();
  const fresh = rows.filter(r => !r.el);
  if (fresh.length) {
    hlTpl.innerHTML = fresh.map(r => r.html).join(''); const els = [...hlTpl.content.children]; fresh.forEach((r, k) => { r.el = els[k]; r.html = ''; });
    let at = hl.firstChild; for (const r of rows) if (r.el === at) at = at.nextSibling; else hl.insertBefore(r.el, at);
  }
  hlRows = rows;
}
// The ruler (code.css). It depends on the place in the file only, never on the text, so typing writes nothing here. The still part, .rs: ticks by its background
// and two texts, the fives and the tens, for whole blocks of 32 lines, written when the view enters another block (or the file ends inside one). The bend: one node
// for each of the 15 lines around the caret, line r is always pool[r % 15], so a step of the caret moves one node to the other end and gives all their new shape.
// The arc #rim goes after the caret by a transition; there is no loop of frames. After a jump of 15 rows or more no node keeps its line, so their motion would
// show nothing: with the class `far` they stand in their new shape at once and only the arc flies. The next near step takes the class off
// Places are rows of the screen, numbers are lines of the document (fold.js). With folded blocks the header of one and the row after it always have their
// numbers (foldNums; .mf in the bend); the long ticks move by the lines hidden above (--p), and a stretch with a fold inside has short ones only (.fd)
const rimShape = q => { const b = Math.exp(-q * q / 14); return [Math.exp(-q * q / 22), b, -Math.atan(34 * b * q / 7 / 24) * 180 / Math.PI]; };   // q lines from the caret: closeness, bend, the turn of the tick across the arc
const RIM = Array.from({ length: 15 }, (_, k) => { const [n, b, a] = rimShape(k - 7); return `--n:${n.toFixed(3)};--b:${b.toFixed(3)};--a:${a.toFixed(2)}deg`; });
const nums = $('nums'); let numKey = '', numAt = '', numRow = 0, numP = 0;
{ let d = ''; for (let y = 0; y <= 340; y += 4) d += (y ? 'L' : 'M') + (142 - 34 * rimShape((y - 170) / 24)[1]).toFixed(2) + ' ' + y;
  nums.innerHTML = '<div class="rs"><span class="t5"></span><span class="t10"></span></div><svg id="rim" viewBox="0 0 150 340"><defs><linearGradient id="rimG" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-opacity="0"/><stop offset=".5"/><stop offset="1" stop-opacity="0"/></linearGradient></defs>'
    + `<path d="${d}" fill="none" stroke="url(#rimG)" stroke-width="2"/></svg>` + '<span class="n"><b></b></span>'.repeat(15); }
const rs = nums.querySelector('.rs'), [t5, t10] = rs.children, rim = $('rim'), pool = [...nums.querySelectorAll('.n')].map(el => ({ el, b: el.firstChild, cls: 'n', txt: '' }));
const foldNums = () => new Set(FOLD.list.flatMap(f => [f.a + 1, f.a + f.n + 2]));
function numsPut(a, b, at0) {                                                              // rows: the painted ones and that of the caret
  const show = !!cur && !(typeof kmOn === 'function' && kmOn()); if (nums.hidden === show) nums.hidden = !show; if (!show) return;   // «камин» has a scale of its own (kamin/ruler.js)
  const a0 = a & ~31, N = nRows(), b0 = Math.min(N, (b + 31) & ~31), key = `${a0}:${b0}:${LH}:${FOLD.ver}`, at = `${at0}:${LH}:${Math.min(N, at0 + 8)}:${FOLD.ver}`;
  if (key !== numKey) {
    numKey = key; let s5 = '', s10 = ''; const must = foldNums(); for (let r = a0; r < b0; r++) { const k = lineOf(r) + 1; s5 += (k % 10 === 5 || k % 10 && must.has(k) ? k : '') + '\n'; s10 += (k % 10 ? '' : k) + '\n'; }
    const p = lineOf(a0) - a0, fd = b0 > a0 && lineOf(b0 - 1) - b0 + 1 !== p; if (p !== numP) rs.style.setProperty('--p', numP = p); if (fd !== rs.classList.contains('fd')) rs.classList.toggle('fd', fd);
    t5.textContent = s5; t10.textContent = s10; rs.style.setProperty('--a0', a0); rs.style.height = (b0 - a0) * LH + 'px';
  }
  if (at === numAt) return;
  numAt = at; if (at0 !== numRow) { nums.classList.toggle('far', Math.abs(at0 - numRow) >= pool.length); numRow = at0; }   // the same row drawn again (a fold, LH) keeps the class: this may be the frame of the jump
  const must = foldNums(); rs.style.setProperty('--c', at0); rim.style.transform = `translateY(${((at0 + .5) * LH - 170 * LH / 24).toFixed(1)}px)`;
  for (let r = at0 - 7; r <= at0 + 7; r++) {
    const e = pool[(r + 15) % 15], k = lineOf(r) + 1, on = r >= 0 && r < N, mf = must.has(k), cls = 'n' + (k % 10 ? k % 5 ? mf ? ' mf' : '' : ' m5' : ' m10') + (r === at0 ? ' cur' : ''), txt = on && (r === at0 || k % 5 === 0 || mf) ? String(k) : '';
    e.el.style.cssText = on ? `translate:0 ${r * LH}px;${RIM[r - at0 + 7]}` : 'display:none';
    if (cls !== e.cls) e.el.className = e.cls = cls; if (txt !== e.txt) e.b.textContent = e.txt = txt;
  }
}
function draw() {
  drawQ = 0; drawnFor = drawState();
  if (hlLang !== lang) { hl.textContent = ''; hlRows = []; hlLang = lang; }   // the same text in another language has other colours
  const top = codeTop(drawRaw = edBody.scrollTop), v = ta.value, [ln, col] = caret(), N = nRows();              // a, b, r, hlTop: rows of the screen; i, ln: lines of the document (fold.js)
  drawTop = Math.max(0, top); drawLeft = edBody.scrollLeft;
  const a = Math.max(0, Math.floor(top / LH) - 4) & ~15, b = Math.min(N, (Math.ceil((top + (drawView = edBody.clientHeight)) / LH) + 4 + 15) & ~15);   // whole blocks of 16 lines: a scroll inside a block changes no element, so the painted layer only moves
  const rows = [], d = N - hlN; let p = 0, past = false;                               // d: how far the rows below a change moved; p: the first line of the last draw not taken yet; past: below the first change
  const lv = cur && cur.lv && cur.lv.items.size ? cur.lv : null, mk = cur && cur.marks, dg = typeof dgFor === 'function' ? dgFor(cur, ln) : null;   // dg: TypeScript / ESLint messages (diag.js)
  const sh = pkHook; let rb = null; try { rb = railHook && !sh ? railHook(ln) : null; } catch (e) { rb = null; }   // a failure there never stops the editor painting
  const dmA = rb ? rb.a : -1, dmB = rb ? rb.b : Infinity;   // «подсветка» (rail.js): lines outside the block of the caret dim
  for (let r = a; r < b; r++) {
    const i = lineOf(r), l = v.slice(starts[i], i + 1 < nLines ? starts[i + 1] - 1 : v.length), f = mk ? mk[i] | (i === nLines - 1 && mk[nLines] ? 8 : 0) : 0, on = i === ln;
    const cls = `l${on ? ' cur' : ''}${(i < dmA || i > dmB) && !(rb && RAIL.hd.has(i)) ? ' dm' : ''}${sh && !sh.has(i) ? ' sd' : ''}${f & 2 ? ' mm' : f & 1 ? ' ma' : ''}`;
    const long = l.length > LONG ? longPiece(l) : '', nt = lv && lv.items.has(i + 1) ? liveNote(lv, i + 1) : '';
    const tail = `${FOLD.list.length ? foldTail(i) : ''}${nt}${typeof spotsFor === 'function' ? spotsFor(i + 1, l, ln, nt) : ''}${on ? '<i></i>' : ''}${f & 4 ? '<s class="dl"></s>' : ''}${f & 8 ? '<s class="dl b"></s>' : ''}`;
    const key = (long ? 'L' : states[i]) + (synMarks ? 'k' : '') + '\0' + tail + '\0' + (long || l);
    let k = r - hlTop - (past ? d : 0);                                                      // the same line in the last draw: above the change by its number, below it moved by d
    if (!hlHas(k, p, key)) { k = r - hlTop - (past ? 0 : d); if (!hlHas(k, p, key)) k = -1; past = true; }
    if (k < 0) { rows.push({ key, cls, el: null, html: `<span class="${cls}">${long || paint(l, states[i], lang) || ' '}${tail}</span>` }); continue; }
    const h = hlRows[k]; p = k + 1; rows.push(h);
    if (h.cls !== cls) { h.el.className = cls + h.el.className.slice(h.cls.length); h.cls = cls; }   // what others added to the class (conflict.js) stands after it
  }
  hlPut(rows); hlTop = a; hlN = N; hl.style.transform = `translateY(${a * LH}px)`; numsPut(a, b, rowOf(ln)); stickPaint(top, v);
  posEl.textContent = cur ? `стр ${ln + 1} · кол ${col + 1}` : '';
  $('tag').dataset.pos = posEl.textContent;                                                 // «камин» keeps its place left of the state (css/kamin/fly.css)
  for (const f of drawAfter) f();                                                           // what follows the painted lines: the minimap (scene/minimap.js)
}
let pkHook = null, pkPad = 0;                                                              // the search over the code (tools/find-over.js): the lines with a place found, the others dim; the room it takes over the first line
let railHook = null;                                                                       // «подсветка» (editor/rail.js, loaded later): the block of the caret line, or null
const drawAfter = [];                                                                      // functions run after each `draw()`, added by files loaded later
// What the last draw() was made for. A key draws at once (typing.js, `input`), and the selectionchange and the scroll it causes come after that: they
// ask `drawnNow()` and queue no second draw of the same picture. Marks, messages, Live and the rest are not in it: who changes them calls queueDraw().
// The width is that of the code, without the strip of the line numbers: the strip is no part of the picture of the code.
// A draw without the focus in the code does not count: the bubble of a message (diag.js) is shown only with it.
let drawnFor = null;
const drawState = () => document.activeElement !== ta ? null : [cur, starts, ta.selectionStart, ta.selectionEnd, ta.selectionDirection, edBody.scrollTop, edBody.scrollLeft, edWidth(), edBody.clientHeight, ta.value, FOLD.ver];
function drawnNow() { const was = drawnFor, now = was && drawState(); return !!now && now.every((x, i) => x === was[i]); }
const queueDraw = () => { if (!drawQ) drawQ = requestAnimationFrame(draw); };
function reveal() {                                                                        // keep the caret line in the clear part of the strip: under the pinned lines, not behind them
  const [ln, col] = caret(), y = rowOf(ln) * LH, h = edBody.clientHeight, w = edWidth(), v = ta.value;
  const x = 16 + colX(v.slice(starts[ln], ln + 1 < nLines ? starts[ln + 1] - 1 : v.length), col);
  const up = y - codeTop(), hid = up < LH || up < STICK_MAX * LH && up < stickAt(Math.floor(codeTop() / LH), v).length * LH;   // the pinned lines are counted only for a caret near the top
  if (hid || !y && edPad) edBody.scrollTop = codeTo(y - stickOver(y / LH, v) * LH, y / LH); else if (y + LH > codeTop() + h * .62) edBody.scrollTop = codeTo(y + LH - h * .62);
  const under = typeof pl === 'object' ? kmMapRoom(rowOf(ln)) : 0;                         // the plate of «камин» lies over the end of the line
  if (x < edBody.scrollLeft + 30) edBody.scrollLeft = Math.max(0, x - 90); else if (x > edBody.scrollLeft + w - 50 - under) edBody.scrollLeft = x - w + 130 + under;
}
function relayout() { measure(); rescan(); draw(); faceWait(); }
// A web font not loaded yet is measured by the glyphs of the fallback one. WebKit (Safari) sends no `loadingdone` (boot.js), so the faces of the code
// are waited for here, once per font and weight: the plain one and the heavier one of the brackets, with the letters `measure` asks about. The code is
// laid out again only when the measures came out different
let faceKey = '';
function faceWait() {
  const cs = getComputedStyle(hl), k = cs.fontWeight + ' ' + cs.fontFamily, fw = +cs.fontWeight || 400; if (k === faceKey || !document.fonts) return;
  faceKey = k;
  const face = w => document.fonts.load(`${w} ${cs.fontSize} ${cs.fontFamily}`, '0(éωж'), now = () => [CHW.toFixed(3), WIDE, document.documentElement.style.getPropertyValue('--code-bls')].join();
  Promise.allSettled([face(fw), face(fw + 100)]).then(() => { if (k !== faceKey) return; const was = now(); measure(); if (now() !== was) { rescan(); draw(); } });
}
