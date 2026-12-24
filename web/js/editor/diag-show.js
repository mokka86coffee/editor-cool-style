// The errors of the file at rest (owner, 2026-12-25): #dgDot — a small still ring with the count under the lower left corner of the code — and the
// picture of one error while the mouse is on its place: an oval round the word, a thread to a ring with the count, the full text left of the code.
// The messages come from diag.js only (`dgList`, `dgHit`); the short phrase is m.short (diag-short.js), the ring and the threads dgRingArt, dgWiresArt (diag-ring.js).
// Cheap by construction: a hover is two reads, then one write of the layer and one class on <html>; nothing is measured after the write and nothing
// asks for frames. What moves is opacity / transform / rotate of ready nodes (css/editor/diag-show.css): the ring's two halves, the arc of the oval, the spark.
// The layer lies over everything of the editor and takes no mouse; at rest it is empty: no animations, no timers.
const DG_WIRES = 3, DG_R = 52;                                                             // threads of one error; the ring's radius
const dgEl = (tag, id) => { const e = document.createElement(tag); e.id = id; return e; };
let dgLayer = null, dgDot = null, dgDotWas = '', dgPeekOn = null, dgPeekHeld = null, dgPeekT = 0;   // dgPeekOn: {m, doc, by, edit} shown now; dgPeekHeld: put away by a key or a click, quiet till the mouse leaves its place

function dgDotSync() {                                                                     // after each draw(): the count; one comparison when nothing changed
  const dg = cur && cur.dg, list = dgList(dg), key = list.length ? (list.some(m => m.sev === 'error') ? 'error ' : 'warn ') + list.length : '';
  if (dgPeekOn && (dgPeekOn.doc !== cur || !dg || dgPeekOn.by !== dg.by || dgPeekOn.edit !== dg.edit)) dgPeekOff();
  if (key === dgDotWas) return; dgDotWas = key;
  if (!key) { dgDot.remove(); dgDot = null; return; }
  if (!dgDot) { dgDot = dgEl('div', 'dgDot'); dgDot.addEventListener('mousedown', e => e.preventDefault()); $('ed').appendChild(dgDot); }   // the focus stays in the code
  const [sev, n] = key.split(' '); dgDot.className = sev; dgDot.innerHTML = dgRingHtml(sev) + `<b>${n}</b>`;
}
function dgRingHtml(sev) {                                                                 // the two halves of the ring; without diag-ring.js — two plain circles
  const a = typeof dgRingArt === 'function' ? dgRingArt(sev) : null;
  return a ? `<i style="background-image:url(${a.a})"></i><i style="background-image:url(${a.b})"></i>` : '<i class="plain"></i><i class="plain"></i>';
}
function dgFullHtml(m) {                                                                   // the short phrase, the names it lacks, the message as it came
  const text = dgText(m), mis = /missing the following properties from type .*?: ([\w$]+(?:, (?!and \d)[\w$]+)*)(?:, and (\d+) more)?/.exec(text);
  const names = mis ? `<div class="nm">${mis[1].split(', ').map(n => `<span>${esc(n)}</span>`).join('')}${mis[2] ? `<u>ещё ${mis[2]}</u>` : ''}</div>` : '';
  const raw = text.split(/(?<![\p{L}\p{N}])'(.+?)'(?![\p{L}\p{N}])/u).map((t, i) => i % 2 ? `<q>${esc(t)}</q>` : esc(t)).join('');   // code inside the message keeps the face of code
  const l = dgLine(m.line - 1), word = m.col > 0 && m.endLine === m.line ? l.slice(...dgSpan(m, l)) : '';
  const who = /^[\w$.]{1,40}$/.test(word) && !m.short.includes(word) ? `<b>${word}</b>: ` : '';   // the phrase does not name the place: its word goes first
  return m.short === esc(text) ? `<div class="hd">${raw}</div>${names}` : `<div class="hd">${who}${m.short}</div>${names}<div class="raw">${raw}</div>`;
}
function dgLay(m, n) {                                                                     // the layer for one error: {html, pts: the way of the spark}; reads first, the rest is arithmetic
  const first = hl.firstElementChild, h = first.getBoundingClientRect(), f = edBody.getBoundingClientRect();
  const sev = m.sev === 'warn' ? 'warn' : 'error', l = dgLine(m.line - 1), i = m.line - 1 - hlTop;
  const free = f.left + GUT, over = free < 330, col = over ? 372 : free;                   // the column ends where the code begins; no room there: it lies over the code on a dark ground of its own
  const x = (col - 40) / 2 + 14, y = Math.max(104, innerHeight * .17), ty = y + DG_R + 42, d = dgDot ? dgDot.getBoundingClientRect() : f;
  let [a, b] = m.col > 0 ? dgSpan(m, l) : [l.search(/\S|$/), l.trimEnd().length]; a = Math.min(a, l.length); b = Math.min(b, l.length);
  const x0 = Math.max(f.left, h.left + colX(l, a)), x1 = Math.min(f.right, Math.max(h.left + colX(l, a) + CHW, h.left + colX(l, b))), Y = h.top + (i + .5) * LH;
  const end = { x: 34, y: ty + 11 }, item = { x: -99, y: -99, sev, hot: true, p: end }, art = typeof dgRingArt === 'function' ? dgRingArt(sev) : {};   // end: the dot at the phrase
  let html = '', pts = null, wires = '';
  if (i >= 0 && i < hl.children.length && Y > f.top && Y < f.bottom && x1 > x0 && !(over && x0 < col)) {   // the place is in view and not under the column
    const w = x1 - x0 + CHW * 4.4, k = Math.max(26, LH * 1.7); item.x = x0 - CHW * 2.2; item.y = Y;
    html = `<div class="dg-ov" style="left:${item.x.toFixed(1)}px;top:${(Y - k / 2).toFixed(1)}px;width:${w.toFixed(1)}px;height:${k.toFixed(1)}px"><u><i style="--s:${Math.ceil(w)}px"></i></u></div>`;
  }
  if (typeof dgWiresArt === 'function') {
    const got = dgWiresArt([item], { x, y, r: DG_R }, col - 62, html ? DG_WIRES : 0); wires = got.html;
    if (html) { const q = got.d[0][1].match(/-?[\d.]+/g).map(Number); pts = Array.from({ length: 13 }, (_, s) => { const t = s / 12, v = 1 - t; return [0, 1].map(o => v * v * v * q[o] + 3 * v * v * t * q[o + 2] + 3 * v * t * t * q[o + 4] + t * t * t * q[o + 6]); }); }   // the spark goes along the middle thread
  }
  html = (over ? '<div id="dgBack"></div>' : '') + `<div id="dgWay" style="transform-origin:${x}px ${y}px">${wires}</div>` + html
    + `<div id="dgRing" style="left:${x - DG_R}px;top:${y - DG_R}px;--fx:${(d.left + 11 - x).toFixed(0)}px;--fy:${(d.top + 11 - y).toFixed(0)}px"><em style="background:${art.glow || 'none'}"></em>${dgRingHtml(sev)}<b>${n}</b></div>`
    + `<div class="dg-end" style="left:${end.x}px;top:${end.y}px"></div><div id="dgFull" style="top:${ty}px;width:${col - 116}px;max-height:${Math.max(60, innerHeight - ty - 16)}px">${dgFullHtml(m)}</div>` + (pts ? '<div class="dg-sp"></div>' : '');
  return { html, pts };
}
function dgPeek(at) {                                                                      // from spotHover, once per frame: the mouse came to an error, went to another, left
  const m = dgHit(at);
  if (!m) { dgPeekHeld = null; dgPeekOff(); return; }
  if (m === dgPeekHeld || dgPeekOn && dgPeekOn.m === m) return;
  dgPeekHeld = null; clearTimeout(dgPeekT); dgPeekT = 0;
  if (!dgLayer) { dgLayer = dgEl('div', 'dgShow'); $('peek').before(dgLayer); }
  const src = m.from || m, seen = src.line - 1 >= hlTop, lay = dgLay(seen ? src : Object.assign({}, m, { short: src.short }), dgList(cur.dg).length);   // over several lines and its first is out of view: the oval is on the line under the mouse
  dgLayer.className = m.sev === 'warn' ? 'warn' : 'error'; dgLayer.innerHTML = lay.html;
  if (!dgPeekOn) document.documentElement.classList.add('dg-peek');
  dgPeekOn = { m, doc: cur, by: cur.dg.by, edit: cur.dg.edit };
  if (lay.pts && !matchMedia('(prefers-reduced-motion: reduce)').matches) dgLayer.lastElementChild.animate(lay.pts.map((p, i) => ({ transform: `translate(${p[0].toFixed(1)}px,${p[1].toFixed(1)}px)`, opacity: i && i < 12 ? .9 : 0 })), { duration: 3200, iterations: Infinity });
}
function dgPeekOff() {                                                                     // one class; the empty layer follows when the fade is over
  if (!dgPeekOn) return; dgPeekOn = null;
  document.documentElement.classList.remove('dg-peek'); clearTimeout(dgPeekT); dgPeekT = setTimeout(() => { dgPeekT = 0; dgLayer.textContent = ''; }, 140);
}
const dgPeekHush = () => { if (dgPeekOn) { dgPeekHeld = dgPeekOn.m; dgPeekOff(); } };       // a key or a click: he is at the code now
drawAfter.push(dgDotSync);
spotHover.push(dgPeek);
ta.addEventListener('keydown', e => { if (!DG_MOD.has(e.key) && !((e.metaKey || e.ctrlKey) && /^[sы]$/i.test(e.key))) dgPeekHush(); });
ta.addEventListener('mousedown', dgPeekHush);
edBody.addEventListener('scroll', dgPeekOff, { passive: true });
addEventListener('resize', dgPeekOff);
new ResizeObserver(dgPeekOff).observe(edBody);                                             // the field's height, the whole-window code: without the window's event
