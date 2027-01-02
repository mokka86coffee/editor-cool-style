'use strict';
// ---- the minimap «созвездие»: the whole file as a strip of dots at the right edge of the code ----
// A dot is a line (or a group of lines when the file is taller than the strip): the longer the line, the larger and brighter the dot, the deeper
// its indentation, the further right. Changed lines (the change marks, `cur.marks`) glow in the gutter's colours (added green, changed amber,
// next to removed lines red; on light themes in colours of their own, larger, with a dark outline), and neighbours are joined by a thin line; matches of the search window in this file are white. The dots are painted on the canvas only when the text, the marks, the matches, the
// size, the font or the theme change; scrolling only moves the frame (a DOM element over the canvas). Nothing animates while idle, except the beacons
// of TypeScript and ESLint messages (`mapBeacons`), which blink by one CSS animation and cost the page no frames.
const MAP_W = 58, MAP_GAP = 8, MAP_MIN = 520, MAP_PAD = 6, MAP_PITCH = 4, MAP_BIG = 5000;   // strip width, gap to the code, narrowest code area that keeps it, top/bottom margin, max px per line, lines after which an edit waits for a pause
const MAP_MARK = 1.7, MAP_MARK_RIM = 2.4, MAP_RIM = 3.3;   // the radius of a changed line's dot; of one with an outline (light themes), and of the outline's disc under it
const mmap = { on: lsGet('beacon-map', 1) ? 1 : 0, shown: false, redraws: 0, ms: 0, W: MAP_W, H: 0, B: 0, k: 1, n: 1, pitch: 1,
  s: null, d: null, mk: null, hits: null, dgBy: undefined, dgEdit: -1, dgP: 0, lh: 0, len: null, ind: null, q: 0, t: 0, drag: null, hot: '', col: null };
const mapEl = document.createElement('div'), mapCv = document.createElement('canvas'), mapBox = document.createElement('i'), mapDg = document.createElement('div'), mapCx = mapCv.getContext('2d');
mapEl.id = 'map'; mapEl.hidden = true; mapEl.setAttribute('aria-hidden', 'true'); mapEl.title = 'Мини-карта: клик или перетаскивание прокручивают код; маячок ошибки — к её строке';
mapDg.className = 'mdgs'; mapEl.append(mapCv, mapBox, mapDg); $('ed').appendChild(mapEl);

function mapColours() {                                                                    // read once per theme: canvas needs plain values
  const cs = getComputedStyle(mapEl), g = n => cs.getPropertyValue(n).trim();
  // light themes give the marks colours of their own and a dark outline, `--mka`, `--mkc`, `--mkd`, `--mko` (css/scene/minimap.css, D501)
  const own = g('--mkd') ? { add: `rgb(${g('--mka')})`, chg: `rgb(${g('--mkc')})`, del: `rgb(${g('--mkd')})`, rim: `rgb(${g('--mko')})` } : mapMarkColours();
  mmap.col = Object.assign({ hot: g('--hot') || g('--teal'), dot: g('--mute') || g('--ink'), hit: SC().light && !edInv() ? '#1d2022' : '#fff' }, own);
}
function mapMarkColours() {                     // the colours of the gutter's marks (css/editor/marks.css): green bar added, amber bar changed, red tick deletion
  const hl = $('hl'), probe = (cls, el, pseudo, def) => { const l = document.createElement('span'); l.className = cls; l.style.visibility = 'hidden';
    const t = el ? l.appendChild(document.createElement(el)) : l; if (el) t.className = 'dl'; hl.appendChild(l);
    const c = getComputedStyle(t, pseudo).backgroundColor; l.remove(); return c && c !== 'rgba(0, 0, 0, 0)' ? c : def; };
  return { add: probe('l ma', null, '::before', '#5fd38a'), chg: probe('l mm', null, '::before', '#e0b34f'), del: probe('l', 's', null, '#ff6b5c') };
}
function mapHits() {                                                                       // the search window's matches, while it searches this file
  if (!cur || !pkOn() || pk.view === 'over' || pk.scope !== 'file' || !pk.hits.length || pk.hits[0].path !== cur.path) return null;
  return pk.hits;
}
// per line: the length without the indentation and the indentation in columns. Counted from `starts`, reading only the leading blanks of each line
function mapData() {
  const v = ta.value, n = nLines, len = new Uint16Array(n), ind = new Uint8Array(n);
  for (let i = 0; i < n; i++) {
    const s = starts[i], e = i + 1 < n ? starts[i + 1] - 1 : v.length; let k = s, c = 0;
    for (; k < e && c < 64; k++) { const ch = v.charCodeAt(k); if (ch === 32) c++; else if (ch === 9) c += 4; else break; }
    while (k < e && (v.charCodeAt(k) === 32 || v.charCodeAt(k) === 9)) k++;
    ind[i] = c; len[i] = Math.min(65535, e - k);
  }
  mmap.len = len; mmap.ind = ind;
}
// the strip is as tall as the code one can read: outside the whole-window size the code area dissolves towards its bottom (the mask of .ed-body,
// css/editor/code.css), and the strip ends where that fade turns faint (--edfade), not below it over the scene; the whole file always fits in it
function mapSize() {
  const k = Math.min(devicePixelRatio || 1, 2), B = edBody.clientHeight, f = parseFloat(getComputedStyle(edBody).getPropertyValue('--edfade')) || 100;
  const H = Math.max(40, Math.round(B * Math.min(100, f) / 100));
  if (H === mmap.H && B === mmap.B && k === mmap.k && mapCv.width) return false;
  mmap.H = H; mmap.B = B; mmap.k = k; mapCv.width = Math.round(MAP_W * k); mapCv.height = Math.round(H * k); mapCv.style.height = H + 'px'; return true;
}
const mapY = i => MAP_PAD + (i + .5) * mmap.pitch;
const mapX = i => 9 + Math.min(mmap.ind[i], 16) * 2.1 + ((i * 37) % 5 - 2) * .5;
function mapPaint() {
  mmap.q = 0; clearTimeout(mmap.t); mmap.t = 0; if (!mmap.shown) return;
  const t0 = performance.now();
  if (mmap.s !== starts || mmap.d !== cur || !mmap.len) { mapData(); mmap.s = starts; mmap.d = cur; }
  if (!mmap.col) mapColours();
  mapSize();
  const { W, H, k, col } = mmap, n = mmap.n = nLines, len = mmap.len, ind = mmap.ind, cx = mapCx;
  const mk = mmap.mk = cur && cur.marks, hl = mmap.hits = mapHits(), hit = new Set(hl ? hl.map(h => h.line - 1) : []);
  mmap.lh = LH; mmap.pitch = Math.min(MAP_PITCH, (H - 2 * MAP_PAD) / Math.max(1, n));
  cx.setTransform(k, 0, 0, k, 0, 0); cx.clearRect(0, 0, W, H);
  if (n > 1 || len[0]) {
    // one dot per group of lines: two pixels of strip per dot at most; in a group a match wins, then a change, then the longest line
    // a line is changed by its own marks; the last one also by a deletion below it (flag 8 at index n), as the editor's gutter shows it
    // the lines of merge conflict blocks (tools/conflict.js) count as changed and take the deletion colour
    const cfl = cfLineSet(), ch = i => !!(mk && (mk[i] & 7 || i === n - 1 && mk[n] & 8)) || !!(cfl && cfl.has(i));
    // the dots take the gutter's colours: changed (flag 2) amber, added (flag 1) green, lines removed next to it (flags 4 and 8) red; a line both
    // changed or added and next to removed ones is a red dot in a ring of its bar's colour, as the gutter shows the bar beside the red tick
    const del = i => !!(mk && (mk[i] & 12 || i === n - 1 && mk[n] & 8)) || !!(cfl && cfl.has(i));
    const G = Math.max(1, Math.ceil(n * 2 / Math.max(2, H - 2 * MAP_PAD))), pick = [];
    for (let a = 0; a < n; a += G) {
      let best = -1, bs = -1;
      for (let i = a, b = Math.min(n, a + G); i < b; i++) { const s = (hit.has(i) ? 3e5 : 0) + (ch(i) ? 2e5 : 0) + len[i]; if (s > bs) { bs = s; best = i; } }
      pick.push(best);
    }
    cx.strokeStyle = col.hot; cx.globalAlpha = .55; cx.lineWidth = 1; cx.beginPath();   // changed dots in a row are joined, like stars of one constellation
    for (let j = 0; j + 1 < pick.length; j++) if (ch(pick[j]) && ch(pick[j + 1])) { cx.moveTo(mapX(pick[j]), mapY(pick[j])); cx.lineTo(mapX(pick[j + 1]), mapY(pick[j + 1])); }
    cx.stroke();
    if (col.rim) {                                                                       // the outline: one path of discs under all the changed dots, so neighbours share one contour
      cx.fillStyle = col.rim; cx.globalAlpha = .75; cx.beginPath();
      for (const i of pick) if (ch(i)) { const x = mapX(i), y = mapY(i); cx.moveTo(x + MAP_RIM, y); cx.arc(x, y, MAP_RIM, 0, 6.2832); }
      cx.fill();
    }
    for (const i of pick) {
      const l = Math.min(len[i], 70) / 70, h = hit.has(i), c = ch(i); if (!len[i] && !h && !c) continue;
      const x = mapX(i), y = mapY(i), tw = .82 + .18 * Math.sin(i * 1.7);                  // brightness varies a little from line to line and stays fixed for each dot
      let r = .55 + l * .75, a = Math.min(1, (.28 + l * .6) * tw), fill = col.dot, glow = 0;
      if (h) { fill = col.hit; r = 1.5; a = .95; glow = 7; }
      const dl = c && del(i);
      const bar = mk && mk[i] & 2 ? col.chg : col.add;
      if (c) { fill = dl ? col.del : bar; r = col.rim ? MAP_MARK_RIM : MAP_MARK; a = 1; glow = col.rim ? 0 : 9; }
      cx.globalAlpha = a; cx.fillStyle = fill; cx.shadowColor = fill; cx.shadowBlur = glow;
      cx.beginPath(); cx.arc(x, y, r, 0, 6.2832); cx.fill();
      if (h && c) { cx.shadowBlur = 0; cx.strokeStyle = col.hit; cx.globalAlpha = .9; cx.beginPath(); cx.arc(x, y, r + 2.2, 0, 6.2832); cx.stroke(); }
      else if (dl && mk && mk[i] & 3) {
        cx.shadowBlur = 0; cx.globalAlpha = .9; cx.beginPath(); cx.arc(x, y, r + 2.2, 0, 6.2832);
        if (col.rim) { cx.strokeStyle = col.rim; cx.lineWidth = 2.6; cx.stroke(); cx.lineWidth = 1; }   // the ring lies outside the dot's outline, so it has its own
        cx.strokeStyle = bar; cx.stroke();
      }
    }
    cx.shadowBlur = 0; cx.globalAlpha = 1;
  }
  mmap.redraws++; mmap.ms = performance.now() - t0;
  if (mapDgOld()) mapBeacons();                                                          // typing repaints the dots, the beacons only when the scale moved
  mapFrame();
}
// TypeScript and ESLint messages (`d.dg`, js/editor/diag.js) are beacons in a lane at the strip's right edge: an error blinks red, a warning
// yellow (a still red dot is a deletion); the blinking is one CSS animation (css/scene/minimap.css). The rule of the notes in the code: after an
// edit, the edited line and the lines below lose theirs until the next save. Rebuilt only when the messages, the first edited line or the scale
// change, never with the dots. Beacons closer than 3 px are one, the heavier message wins; hovering shows its text, a click goes to it (`mapDgGo`)
function mapDgOld() { const dg = cur && cur.dg; return mmap.dgBy !== (dg && dg.by || null) || mmap.dgEdit !== (dg ? dg.edit : -1) || mmap.dgP !== mmap.pitch; }
function mapBeacons() {
  const dg = cur && cur.dg, by = dg && dg.by || null, edit = dg ? dg.edit : -1, put = [];
  mmap.dgBy = by; mmap.dgEdit = edit; mmap.dgP = mmap.pitch;
  if (by) for (const line of [...by.keys()].sort((a, b) => a - b)) {
    if (line < 1 || line > mmap.n || edit >= 0 && line - 1 >= edit) continue;
    const m = by.get(line)[0], y = mapY(line - 1), o = put[put.length - 1];
    if (o && y - o.y < 3) { if (DG_RANK[m.sev] > DG_RANK[o.m.sev]) o.m = m; continue; }
    put.push({ m, y });
  }
  const f = document.createDocumentFragment();
  for (const { m, y } of put) {
    const b = document.createElement('b'); b.className = 'mdg ' + (m.sev === 'error' ? 'error' : 'warn'); b.dataset.line = m.line; b.dataset.col = m.col;
    b.style.top = (y - 5.5).toFixed(1) + 'px'; b.title = `${m.line}: ${m.msg || ''}`; f.append(b);
  }
  mapDg.replaceChildren(f);
}
function mapDgGo(line, col) {                                                              // the caret on the message's line, at its column
  gotoLine(line);
  const ln = Math.max(0, Math.min(nLines - 1, line - 1)), end = ln + 1 < nLines ? starts[ln + 1] - 1 : ta.value.length, p = Math.min(end, starts[ln] + Math.max(0, (col || 1) - 1));
  if (p !== ta.selectionStart) { ta.setSelectionRange(p, p); draw(); }
}
// the part on screen: moved, never painted. The scroll is the one `draw()` has read (drawTop, editor/view.js), the code area's height (B) is the one
// `mapSize` keeps from the ResizeObserver: reading scrollTop or clientHeight right after `draw()` rewrote the highlight would force a layout on every keystroke and scroll frame. Scrolled to the end, the frame's bottom is
// the last line's dot, so it stays inside the strip, which is shorter than the code area. The strip shows the whole file, folded lines too (fold.js):
// the frame goes from the line of the top row to that of the bottom one
function mapFrame() {
  const p = mmap.pitch, r0 = drawTop / LH, r1 = Math.max(r0, (codeTop(Math.max(0, drawRaw)) + mmap.B) / LH), hid = r => lineOf(r) - r;       // hid: the lines hidden above row r
  const top = MAP_PAD + (r0 + hid(Math.floor(r0))) * p, h = Math.max(4, (r1 - r0 + hid(Math.ceil(r1) - 1) - hid(Math.floor(r0))) * p);
  const a = Math.max(0, Math.min(mmap.H - 4, top)), b = Math.min(mmap.H, Math.max(a + 4, top + h));
  mapBox.style.transform = `translateY(${a}px)`; mapBox.style.height = (b - a) + 'px';
}
function mapQueue(wait) {
  if (!mmap.shown || mmap.q) return;
  if (wait) { clearTimeout(mmap.t); mmap.t = setTimeout(() => { mmap.t = 0; mapQueue(false); }, 150); return; }
  mmap.q = requestAnimationFrame(mapPaint);
}
// run after every `draw()` (`drawAfter`): compares what the dots are made of and moves the frame
function mapSync() {
  if (!mmap.shown) return;
  if (mmap.s !== starts || mmap.d !== cur) mapQueue(mmap.d === cur && nLines > MAP_BIG);        // typing in a big file: painted in the first pause
  else if (mmap.mk !== (cur && cur.marks) || mmap.hits !== mapHits() || mmap.lh !== LH) mapQueue(false);   // a new height comes through the ResizeObserver
  if (mmap.s === starts && mmap.d === cur && mapDgOld()) mapBeacons();                     // otherwise the coming repaint places them
  mapFrame();
}
function mapLayout() {                                                                     // shown when switched on and the code area is wide enough
  const fits = !!mmap.on && $('ed').clientWidth + GUT - 22 >= MAP_MIN, show = fits && !kmOn();   // what the ruler took (--gsh, code.css) does not count: the strip is there in the same windows as before it
  const other = kmMapShow(fits && !show);                                                  // «камин» has a plate in its place (kamin/map.js)
  if (show !== mmap.shown || other) { mmap.shown = show; mapEl.hidden = !show; $('ed').classList.toggle('map-on', show); rescan(); draw(); }
  if (show && mapSize()) mapQueue(false);
}
// pointer: a click puts the clicked line in the middle of the readable part, a drag keeps scrolling, also outside the strip; no text selection starts from here
function mapGo(e) {
  const r = mapCv.getBoundingClientRect(), i = Math.max(0, Math.min(mmap.n - 1, (e.clientY - r.top - MAP_PAD) / mmap.pitch - .5)), l = Math.floor(i + .5);
  edBody.scrollTop = codeTo((i + .5 - l + rowOf(l)) * LH - mmap.H / 2);                    // a folded line: its header
}
mapEl.addEventListener('pointerdown', e => { if (e.button) return; e.preventDefault();
  const bk = e.target.closest && e.target.closest('.mdg'); if (bk) { mapDgGo(+bk.dataset.line, +bk.dataset.col); return; }   // a beacon: to its line, no scroll drag
  mmap.drag = e.pointerId; mapEl.setPointerCapture(e.pointerId); mapGo(e); });
mapEl.addEventListener('mousedown', e => e.preventDefault());                               // the focus stays in the editor's textarea
mapEl.addEventListener('pointermove', e => { if (mmap.drag === e.pointerId) mapGo(e); });
for (const t of ['pointerup', 'pointercancel', 'lostpointercapture']) mapEl.addEventListener(t, e => { if (mmap.drag === e.pointerId) mmap.drag = null; });
mapEl.addEventListener('wheel', e => { const u = e.deltaMode === 1 ? LH : 1; edBody.scrollTop += e.deltaY * u; edBody.scrollLeft += e.deltaX * u; }, { passive: true });   // deltaMode 1: lines (Firefox)
// the search window's list is rewritten on every search, and the window opens and closes: the matches may have changed
new MutationObserver(() => { if (mmap.shown && mmap.hits !== mapHits()) mapQueue(false); kmMapSync(); }).observe($('peek'), { attributes: true, attributeFilter: ['hidden'], childList: true, subtree: true });
// the theme sets --hot on <html>: colours are read again only when that value changes
new MutationObserver(() => { const h = document.documentElement.style.getPropertyValue('--hot'); if (h === mmap.hot) return; mmap.hot = h; mmap.col = null; mapQueue(false); })
  .observe(document.documentElement, { attributes: true, attributeFilter: ['style'] });
if (window.ResizeObserver) { const ro = new ResizeObserver(() => mapLayout()); ro.observe($('ed')); ro.observe(edBody); }
addEventListener('resize', () => mapLayout());                                               // also a change of devicePixelRatio
// the switch in the left menu, next to «звук»
const mapBtn = document.createElement('button'); mapBtn.id = 'mapBtn'; mapBtn.type = 'button'; mapBtn.dataset.n = '*.:*'; mapBtn.title = 'Мини-карта файла справа от кода';
$('sndBtn').after(mapBtn);
function mapPaintBtn() { mapBtn.textContent = 'карта'; mapBtn.classList.toggle('off', !mmap.on); }
function mapToggle() { mmap.on = mmap.on ? 0 : 1; lsSet('beacon-map', mmap.on); mapPaintBtn(); mapLayout(); }
drawAfter.push(mapSync); mapBtn.addEventListener('click', mapToggle); mapPaintBtn(); mmap.hot = document.documentElement.style.getPropertyValue('--hot'); mapLayout();
