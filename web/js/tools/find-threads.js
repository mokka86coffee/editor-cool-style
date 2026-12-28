'use strict';
// ---- «нити»: the look of the search in a file (the owner's mockup, D496, variant 2) ---- from the point at the field threads run to the found lines, which
// stand on an arc, and from the chosen one a thread runs to its place in the code. peek.js finds and chooses; here are the places and the drawing.
// Two small canvases: #pkFan (the point -> the rows) sways, 12 frames a second (its fastest line moves under half a pixel a second), #pkWay (the row -> the
// code) is drawn only when something changed. The timer lives while the window is open with something found, the tab is seen and motion is not reduced
const TH = { on: false, g: null, t: 0, raf: 0, rows: [], end: 0, hit: 0, hot: '', ln: '' };
const thHs = i => { const q = Math.sin(i * 127.1 + 4.7) * 43758.5; return q - Math.floor(q); };
// the places, from the size of the window; a narrow one (a screen under 1700) has no room for the numbers of the mockup
function thrGeo() {
  const el = $('peek'), W = el.offsetWidth, H = el.offsetHeight, wide = W >= 1360;
  const g = TH.g = { W, H, y0: H / 2 - 20, ...(wide ? { fl: 48, fw: Math.max(300, W / 2 - 380), lx: W / 2 - 230, lw: 330, cl: W / 2 + 150 } : { fl: 24, fw: 240, lx: 346, lw: 300, cl: 696 }) };
  g.ax = g.fl + g.fw + 2; g.n = Math.max(1, Math.floor((H - 60) / 34)); el.classList.toggle('nocode', W - g.cl < 180);
  for (const [k, v] of [['y0', g.y0], ['fl', g.fl], ['fw', g.fw], ['lx', g.lx], ['lw', g.lw], ['cl', g.cl]]) el.style.setProperty('--' + k, v + 'px');
  thrSize($('pkFan'), g.ax, g.lx + 4 - g.ax, H - 2); thrSize($('pkWay'), g.lx, g.cl + 12 - g.lx, H - 2);
}
function thrSize(c, x, w, h) { const k = Math.min(devicePixelRatio || 1, 2); c.width = w * k; c.height = h * k; c.style.left = x + 'px'; c.style.width = w + 'px'; c.style.height = h + 'px'; c.getContext('2d').setTransform(k, 0, 0, k, 0, 0); }
function thrColours() { TH.hot = getComputedStyle($('pkFan')).getPropertyValue('--hot').trim(); TH.ln = getComputedStyle($('pkFan')).color; }
const thrLook = new MutationObserver(() => { const h = TH.hot, l = TH.ln; thrColours(); if (h !== TH.hot || l !== TH.ln) { thrFan(); thrWay(); } });   // a new theme, only while the window is open
function thrShow(on) {
  if (on === TH.on) return; TH.on = on; $('peek').classList.toggle('thr', on);
  if (on) { thrGeo(); thrColours(); thrLook.observe(document.documentElement, { attributes: true, attributeFilter: ['style', 'data-scene', 'data-light'] }); document.addEventListener('visibilitychange', thrTimer); return; }
  thrLook.disconnect(); document.removeEventListener('visibilitychange', thrTimer); cancelAnimationFrame(TH.raf); TH.raf = 0; TH.rows = []; thrTimer();
}
function thrTimer() {
  const want = TH.on && TH.rows.length > 0 && !still && !document.hidden;
  if (want && !TH.t) TH.t = setInterval(thrFan, 83); else if (!want && TH.t) { clearInterval(TH.t); TH.t = 0; }
}
// the text of a row: the found word is never cut off, a long line starts a little before it
function thrCrop(h) {
  const b = starts[h.line - 1], raw = ta.value.slice(b, h.line < nLines ? starts[h.line] - 1 : ta.value.length), off = raw.length - raw.trimStart().length, room = 30;
  const x = h.m[0][0] - off, y = h.m[0][1] - off, from = off + (y > room ? Math.max(0, x - Math.max(4, room - (y - x) - 6)) : 0), end = from + 120; let out = from > off ? '…' : '', at = Math.min(from, h.m[0][0]);
  for (const [a, z] of h.m) { if (a >= end) break; out += esc(raw.slice(at, a)) + `<b>${esc(raw.slice(a, z))}</b>`; at = z; }
  return out + esc(raw.slice(at, Math.max(at, end)));
}
// the rows round the chosen one, as many as fit; their places are kept for the threads, so a tick reads no layout
function thrRows() {
  const g = TH.g, n = Math.min(pk.hits.length, g.n), a = Math.max(0, Math.min(pk.sel - (n >> 1), pk.hits.length - n)); TH.rows = [];
  if (!n) return `<div class="pr none">${esc(pk.note)}</div>`;
  return pk.hits.slice(a, a + n).map((h, k) => {
    const y = g.y0 + (k - (n - 1) / 2) * 34, u = (y - g.y0) / 420, x = g.lx + 74 * Math.sqrt(Math.max(0, 1 - u * u)) - 74, i = a + k, on = i === pk.sel; TH.rows.push({ x, y, i, on });
    return `<div class="pr${on ? ' on' : ''}" data-i="${i}" style="left:${x - g.lx + 12}px;top:${y - 15}px"><span class="w"><u>${h.line}</u></span><span class="x">${thrCrop(h)}</span></div>`;
  }).join('');
}
// after the list and the code were built: where the text of the chosen row ends and where its line of the code stands, read once
function thrDraw() {
  const on = $('pkList').querySelector('.on .x'), hit = $('pkPrev').querySelector('.hit');
  TH.end = on ? on.getBoundingClientRect().right - $('pkWay').getBoundingClientRect().left : 0; TH.hit = hit ? hit.offsetTop : -1;
  thrFan(); thrWay(); thrTimer();
}
const thrBez = (c, a, b, d, e, col, w, o) => { c.strokeStyle = col; c.lineWidth = w; c.globalAlpha = o; c.beginPath(); c.moveTo(a[0], a[1]); c.bezierCurveTo(b[0], b[1], d[0], d[1], e[0], e[1]); c.stroke(); };
function thrFan() {
  const g = TH.g, c = $('pkFan').getContext('2d'), t = still ? 0 : performance.now() / 1000; c.clearRect(0, 0, g.W, g.H); c.lineCap = 'round';
  for (const r of TH.rows) {
    const bx = r.x + 2 - g.ax, n = r.on ? 5 : 3;
    for (let k = 0; k < n; k++) {
      const s = r.i * 7 + k, o = thHs(s) - .5, w = Math.sin(t * .5 + s) * 2, main = r.on && !k;
      thrBez(c, [0, g.y0 + o * 5], [46, g.y0 + o * 26 + w], [bx - 52, r.y + o * 9], [bx, r.y + (k - (n - 1) / 2) * .6], r.on ? TH.hot : TH.ln, main ? 1.9 : .85, r.on ? (k ? .5 : 1) : .16 + thHs(s + 2) * .26);
    }
  }
}
function thrWay() {
  const g = TH.g, el = $('pkWay'), c = el.getContext('2d'), r = TH.rows.find(r => r.on), p = $('pkPrev'), y = TH.hit - p.scrollTop, room = p.clientHeight; c.clearRect(0, 0, g.W, g.H); c.lineCap = 'round';
  if (!r || TH.hit < 0 || !room || y < 0 || y > room - 25) return;                          // the found line was scrolled out of sight
  const a = [TH.end + 10, r.y], b = [g.cl + 8 - g.lx, p.offsetTop + y + 13], m = (b[0] - a[0]) * .5;
  for (let k = 0; k < 4; k++) { const o = thHs(k + 3) - .5; thrBez(c, [a[0], a[1] + o * 2], [a[0] + m, a[1] + o * 12], [b[0] - m, b[1] + o * 12], [b[0], b[1] + o * 2], TH.hot, k ? .8 : 1.7, k ? .45 : 1); }
}
$('pkPrev').addEventListener('scroll', () => { if (TH.on && !TH.raf) TH.raf = requestAnimationFrame(() => { TH.raf = 0; thrWay(); }); }, { passive: true });
let thAcc = 0;                                                                             // the wheel over the list: the next match, the step of the mockup
$('pkList').addEventListener('wheel', e => { if (!TH.on || !pk.hits.length) return; thAcc += e.deltaY * (e.deltaMode === 1 ? 25 : 1); if (Math.abs(thAcc) > 40) { peekStep(Math.sign(thAcc)); thAcc = 0; } }, { passive: true });
