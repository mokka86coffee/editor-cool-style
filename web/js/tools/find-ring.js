'use strict';
// ---- the look of the search window, in the file and across the project (the owner's mockup, D498) ---- a spot of ink with a torn edge in place of a window; at the top the field lies on a strip of torn paper with a
// wax seal, the number of the places pressed in it (a light theme), or in a tear of the paper, the number in a hole beside it (a dark one). Under it the found names, a row for a place (across the project for a line, as the server finds them; the first row of a file has its folder and name),
// threads run to them from the seal, across the project of one colour for the rows of a file (D508); on the right the code, every place in an oval, and a thread from the chosen row along its line to its place. peek.js finds and chooses.
// The ink, the strip, the tear and the seal are pictures counted by a worker (find-relief.js) once for a size and a tone, first after the page has loaded, and kept; till they come a flat
// ground stands under the text. Nothing is drawn each frame: #pkFan (the seal -> the rows) sways 4 times a second, its fastest line moves .4 of a pixel a second; #pkWay (the row -> the
// place) is drawn with a choice and a scroll, the seal with a new number. Closed: no timer, no frame, no observer, no worker
const RG = { on: false, g: null, t: 0, raf: 0, late: 0, hits: null, list: [], first: [], names: null, tone: null, files: [], rows: [], end: 0, me: null, from: 0, to: 0, hot: '', hr: '', ln: '', ink: '', face: '', acc: 0,
  job: null, made: { ink: new Map(), obj: new Map(), seal: new Map() }, shown: {}, drawn: {}, num: '', wax: null, press: 0, hit: null, dig: null };   // job: the worker at work and what for; made: the pictures by their keys, two of a kind; shown, drawn: the tone and the key of the picture on each canvas; num: the number on the seal; tone: path -> which of files, the four colours of the threads
const RG_TOP = 80;   // the canvases of the threads start here
const RG_MORE = 50;   // the list is wider than the mockup's by this, the code begins as much further (the owner, D505). Not in rgSizes: the pictures, the seal and the threads are placed by col and stay
const rgHs = i => { const q = Math.sin(i * 127.1 + 4.7) * 43758.5; return q - Math.floor(q); };
const rgSizes = (w, top) => ({ w, h: Math.max(260, Math.min(640, hero.clientHeight - Math.round(top) - 90)), col: innerWidth <= 860 ? 328 : Math.round(Math.max(w * .25, Math.min(328, w * .36))) });
// the places, from the size of the window: the mockup's, but the list is never narrower than there; a screen up to 860 has no room for the code
function rgGeo() {
  const el = $('peek'), slim = innerWidth <= 860, { w, h, col } = rgSizes(el.offsetWidth, el.offsetTop), x = col * .44, list = col + (slim ? 0 : RG_MORE), cx = list + 14, cw = w - cx - 20;
  const lh = parseFloat(getComputedStyle($('pkPrev')).lineHeight) || 25, st = lh + 6, n = Math.max(1, Math.floor((h - 182) / st)), cn = Math.max(1, Math.floor((h - 128) / lh));
  RG.g = { w, h, col, list, x, cx, cw, lh, st, n, cn, slim }; el.classList.toggle('nocode', slim);
  for (const [k, v] of [['h', h], ['x', x], ['col', slim ? w : list], ['cx', cx], ['cw', cw], ['ch', cn * lh], ['st', st]]) el.style.setProperty('--rg-' + k, v + 'px');
  rgSize($('pkFan'), 0, RG_TOP, Math.max(x - 20, 80), h - RG_TOP);
}
function rgSize(c, x, y, w, h) {
  const k = Math.min(devicePixelRatio || 1, 2); c.width = Math.ceil(w * k); c.height = Math.ceil(h * k); c.style.left = x + 'px'; c.style.top = y + 'px'; c.style.width = w + 'px'; c.style.height = h + 'px';
  const g = c.getContext('2d'); g.setTransform(k, 0, 0, k, -x * k, -y * k); g.lineCap = g.lineJoin = 'round'; return g;   // drawn in the coordinates of the window
}
function rgColours() {
  const s = getComputedStyle($('pkFan')), g = $('pkFan').getContext('2d'); RG.hot = s.getPropertyValue('--hot').trim(); RG.ln = s.color; RG.ink = s.getPropertyValue('--rg-ink').trim();
  const p = getComputedStyle($('pkPrev')); RG.face = p.fontSize + p.fontFamily + p.fontWeight;
  g.fillStyle = RG.hot; const c = g.fillStyle; RG.hr = c[0] === '#' ? [1, 3, 5].map(i => parseInt(c.slice(i, i + 2), 16)).join() : (c.match(/[\d.]+/g) || []).slice(0, 3).join();
  // the colours of the files: the four levels of the theme (--lv1…4), read from its row, not from the page: light.js gives a window other ones. A light theme: turned as the code in the windows is
  const l = rgLight(); RG.files = (l ? [0, 2, 1, 3] : [0, 1, 3, 2]).map(k => { const c = [1, 3, 5].map(i => parseInt(THEMES[themeI][6][k].slice(i, i + 2), 16)); return `rgb(${l ? ltTurn(c, 1.3) : c})`; });
}
const rgLook = new MutationObserver(() => {
  const was = RG.hot + RG.ln + RG.ink, face = RG.face; rgColours(); if (face !== RG.face) { rgGeo(); pk.made = null; peekPaint(); }   // the font or its size, from the menu
  if (was !== RG.hot + RG.ln + RG.ink) { rgAsk(RG.g); rgPutAll(); rgFan(); rgWay(); }
});   // a new theme or font, only while the window is open
function rgShow(on) {
  if (on === RG.on) return; RG.on = on; $('peek').classList.toggle('rg', on); if (!on) $('peek').classList.remove('bare', 'waxed', 'empty', 'tip');
  if (on) {
    rgGeo(); rgColours(); rgAsk(RG.g); rgPutAll(); rgLook.observe(document.documentElement, { attributes: true, attributeFilter: ['style', 'data-scene', 'data-light'] });
    document.addEventListener('visibilitychange', rgTimer); return;
  }
  rgLook.disconnect(); document.removeEventListener('visibilitychange', rgTimer); cancelAnimationFrame(RG.raf); clearTimeout(RG.late); cancelAnimationFrame(RG.press); if (RG.hit) RG.hit.cancel(); rgDrop(); RG.raf = RG.late = RG.press = 0; RG.num = ''; RG.rows = []; RG.list = []; RG.hits = RG.me = RG.tone = null; rgTimer();
  $('pkPrev').textContent = ''; pk.made = null;                                             // the code goes with the window, also when the search goes over the code: left here, the next opening would lay it out only to throw it away
}
// a new size of the page: the places at once, the pictures as they were until the size has settled
function rgResize() { rgGeo(); clearTimeout(RG.late); RG.late = setTimeout(() => { RG.late = 0; rgAsk(RG.g); rgPutAll(); }, 120); }
function rgTimer() {
  const want = RG.on && RG.rows.length > 0 && !still && !document.hidden;
  if (want && !RG.t) RG.t = setInterval(rgFan, 250); else if (!want && RG.t) { clearInterval(RG.t); RG.t = 0; }
}
// ---- the pictures. A key holds all that a picture depends on: a change of the height counts the ink alone
const rgDense = () => (devicePixelRatio || 1) > 1 ? 2 : 1.5, rgLight = () => document.documentElement.hasAttribute('data-light');
function rgKeys({ w, h, col }) { const q = rgDense(), tone = getComputedStyle($('peek')).getPropertyValue('--rg-ink').trim(); return { ink: [w, h, tone].join(), obj: [w, col, tone, q].join(), seal: rgLight() ? 'q' + q : '' }; }
function rgDrop() { if (RG.job) { RG.job.w.terminate(); URL.revokeObjectURL(RG.job.url); } RG.job = null; }
function rgAsk(g) {
  const keys = rgKeys(g), key = Object.values(keys).join('|'), parts = Object.keys(keys).filter(p => keys[p] && !RG.made[p].has(keys[p])); if (RG.job && RG.job.key === key) return; rgDrop(); if (!parts.length) return;
  let w; const url = URL.createObjectURL(new Blob([`(${findRelief})()`], { type: 'text/javascript' })); try { w = new Worker(url); } catch (e) { return URL.revokeObjectURL(url); }           // no worker: the flat ground stays, the window works
  const job = RG.job = { w, key, url }; let left = parts.length; w.onerror = () => { if (RG.job === job) rgDrop(); };
  w.onmessage = ({ data }) => {
    if (RG.job !== job) return; const m = RG.made[data.part]; m.set(keys[data.part], { ...data, q: rgDense() }); if (m.size > 2) m.delete(m.keys().next().value);
    if (!--left) rgDrop(); if (RG.on) rgPut(data.part, rgKeys(RG.g), true);
  };
  w.postMessage({ ...g, q: rgDense(), light: rgLight(), ink: getComputedStyle($('peek')).getPropertyValue('--rg-ink').split(',').map(Number), parts });
}
function rgPutAll() { const keys = rgKeys(RG.g); for (const p of ['ink', 'obj', 'seal']) rgPut(p, keys); }
// a picture onto its canvas; late: it came with the window already open. Not made yet: the old one stays if it is of the same tone
function rgPut(part, keys, late) {
  const c = $({ ink: 'pkInk', obj: 'pkObj', seal: 'pkSeal' }[part]), m = RG.made[part].get(keys[part]), had = RG.shown[part] === RG.ink, el = $('peek'), bare = () => el.classList.toggle('bare', !RG.shown.ink);
  if (!m) { if (!had) { c.width = c.height = 0; RG.shown[part] = RG.drawn[part] = ''; } if (part === 'seal') el.classList.toggle('waxed', !!RG.shown.seal); bare(); return; }
  RG.made[part].delete(keys[part]); RG.made[part].set(keys[part], m);                       // the last ones shown are the ones kept
  const { im, q } = m, light = rgLight(), x = RG.g.x; if (RG.drawn[part] !== keys[part]) { c.width = im.width; c.height = im.height; c.getContext('2d').putImageData(im, 0, 0); } RG.shown[part] = RG.ink; RG.drawn[part] = keys[part];
  if (part !== 'ink') { const s = c.style; s.left = x - (part === 'seal' ? 88 : light ? 64 : 90) + 'px'; s.top = (part === 'seal' ? -25 : light ? -42 : -46) + 'px'; s.width = im.width / q + 'px'; s.height = im.height / q + 'px'; }
  if (part === 'seal') { el.classList.add('waxed'); RG.wax = m; if (RG.num) rgStamp(); }
  if (late && !had && !still) { const a = c.animate([{ opacity: 0 }, { opacity: 1 }], 120); if (part === 'ink') a.onfinish = bare; } else bare();
}
// the number pressed out of the wax and rubbed with gold: only the circle in the middle of the seal is lit anew, by the light of relief() in find-relief.js
const rgSize2 = n => n.length < 3 ? [32, 11.5] : n.length < 4 ? [24, 8.5] : n.length < 5 ? [18, 6.5] : [14, 5];
function rgStamp() {
  const s = RG.wax; if (!s || !RG.shown.seal) return; const { q, m } = s, N = 60 * q, d = RG.dig || (RG.dig = document.createElement('canvas')), [size, base] = rgSize2(RG.num); d.width = d.height = N;
  const g = d.getContext('2d', { willReadFrequently: true }); g.scale(q, q); g.textAlign = 'center'; g.font = `500 ${size}px "Avenir Next", "Helvetica Neue", system-ui, sans-serif`; g.fillText(RG.num, 30, 30 + base);
  const a = g.getImageData(0, 0, N, N).data, z = new Float32Array(s.z), im = new ImageData(new Uint8ClampedArray(s.px), N, N), o = im.data, t = new Float32Array(s.t), far = r => (i, j) => (i - N / 2) ** 2 + (j - N / 2) ** 2 < (r * q) ** 2, in27 = far(27), in29 = far(28.5);
  for (let j = 1; j < N - 1; j++) for (let i = 1; i < N - 1; i++) {
    if (!in27(i, j)) continue; const k = j * N + i, v = n => a[n * 4 + 3], w = (4 * v(k) + 2 * (v(k - 1) + v(k + 1) + v(k - N) + v(k + N)) + v(k - N - 1) + v(k - N + 1) + v(k + N - 1) + v(k + N + 1)) / 4080; if (w) { z[k] += w * 1.7; t[k] = Math.max(t[k], w * .82); }
  }
  for (let j = 1; j < N - 1; j++) for (let i = 1; i < N - 1; i++) {
    if (!in29(i, j)) continue; const k = j * N + i; let x = (z[k - 1] - z[k + 1]) * q / 2, y = (z[k - N] - z[k + N]) * q / 2; const n = 1 / Math.hypot(x, y, 1); x *= n; y *= n;
    const e = m.am + (1 - m.am) * Math.max(0, -.46 * x - .62 * y + .635 * n) / .635, h = Math.max(0, (-.46 * x - .62 * y + 1.635 * n) / 1.81), sp = 255 * (h ** m.p * m.sp + h ** 9 * m.sb);
    for (let c = 0; c < 3; c++) o[k * 4 + c] = (m.c[c] * (1 - t[k]) + m.c2[c] * t[k]) * e + sp;
  }
  $('pkSeal').getContext('2d').putImageData(im, 58 * q, 58 * q);
}
// a new number: written at once, pressed at most once a frame, with a stroke but for the first one
function rgNumber(n) {
  if (n === RG.num) return; const first = !RG.num; RG.num = n; $('pkCount').innerHTML = `<b class="n${Math.min(n.length, 5)}">${n}</b>`; if (!rgLight()) return; if (first) return rgStamp();
  if (!RG.press) RG.press = requestAnimationFrame(() => {
    RG.press = 0; rgStamp(); if (still || !RG.shown.seal) return; if (RG.hit) RG.hit.cancel();
    RG.hit = $('pkSeal').animate([{ transform: 'scale(1.09)', opacity: .75 }, { transform: 'scale(.985)', opacity: 1, offset: .7 }, { transform: 'none' }], { duration: 230, easing: 'ease-out' });
  });
}
// the first count: once, when the page has loaded and has nothing to do. The window is hidden, so its place is what the rules say
addEventListener('load', () => (window.requestIdleCallback || (f => setTimeout(f, 2000)))(() => { const s = getComputedStyle($('peek')); if (!RG.on) rgAsk(rgSizes(Math.round(parseFloat(s.width)) || innerWidth - 16, parseFloat(s.top))); }));
// a row is a place, not a line: RG.list is [the entry of pk.hits, which place of its line], RG.first the row the entry starts from
function rgList() {
  if (RG.hits === pk.hits) return; RG.hits = pk.hits; RG.list = []; RG.first = []; RG.names = pk.hits.length && !pk.hits[0].m ? rgNames([...new Set(pk.hits.map(h => h.path))]) : null;
  pk.hits.forEach((h, i) => { RG.first.push(RG.list.length); for (let k = 0; k < (h.m ? h.m.length : 1); k++) RG.list.push([i, k]); });
  RG.tone = RG.names && rgTones(pk.hits.map(h => h.path));
}
// path -> 0…3: the files in the order they come take the colours in turn, but for those of the files they stand next to; the declarations come first, so a file may stand in two places
function rgTones(paths) {
  const by = new Map(), near = new Map(paths.map(p => [p, new Set()])); let c = -1;
  paths.forEach((p, i) => { if (i && p !== paths[i - 1]) { near.get(p).add(paths[i - 1]); near.get(paths[i - 1]).add(p); } });
  for (const [p, beside] of near) { const no = new Set([...beside].map(q => by.get(q))); c = (c + 1) % 4; for (let k = 0; k < 3 && no.has(c); k++) c = (c + 1) % 4; by.set(p, c); }
  return by;
}
// across the project: path -> [the folders, the name] as a row shows them: the nearest folder, and one more for as long as two files read the same and the path has more
function rgNames(paths) {
  const all = paths.map(p => ({ p, s: p.split('/'), n: 2 })), text = f => f.s.slice(-f.n).join('/');
  for (let more = true; more;) {
    const by = new Map(); more = false; for (const f of all) { const t = text(f); by.set(t, (by.get(t) || 0) + 1); }
    for (const f of all.filter(f => f.n < f.s.length && by.get(text(f)) > 1)) { f.n++; more = true; }
  }
  return new Map(all.map(f => [f.p, [f.s.slice(-f.n, -1).join('/'), f.s[f.s.length - 1]]]));
}
function rgFile(path) {
  const [d, n] = RG.names.get(path); return `<u class="f">${d ? `<span class="fd${d.length < 8 ? ' all' : ''}">${esc(d)}</span>` : ''}<span class="fn">${d ? '/' : ''}${esc(n)}</span></u>`;
}
const rgCur = () => (RG.first[pk.sel] || 0) + pk.k;
function rgStep(d) { rgList(); const n = RG.list.length; [pk.sel, pk.k] = RG.list[(rgCur() + d + n) % n]; }
// the text of a row: the whole name round the place, then the rest of the line; what stands before the name is not shown
const RG_NAME = /[\p{L}\p{N}_$]/u;
function rgWord(h, k) {
  const raw = h.m ? lineText(h.line - 1, ta.value) : h.text, [x, y] = h.m ? h.m[k] : [h.at, h.at + h.n]; let a = x, b = y; while (a > 0 && x - a < 80 && RG_NAME.test(raw[a - 1])) a--; while (b < raw.length && b - y < 80 && RG_NAME.test(raw[b])) b++;
  return `${esc(raw.slice(a, x))}<b>${esc(raw.slice(x, Math.min(y, x + 200)))}</b>${esc(raw.slice(y, b))}<em>${esc(raw.slice(b, b + 120).trimEnd())}</em>`;
}
// as many rows as fit, the chosen one near the middle; their heights are kept for the threads, so a tick reads no layout
function rgRows() {
  rgList(); const g = RG.g, all = RG.list.length, n = Math.min(all, g.n), c = rgCur(), a = Math.max(0, Math.min(c - (g.n >> 1), all - n)); RG.rows = [];
  if (pk.note !== 'ищу…' || !RG.num) rgNumber(all + (all && pk.more ? '+' : '')); $('pkScope').innerHTML = `${peekWhere()}${all ? `<small>${c + 1}-е</small>` : ''}`;
  $('peek').classList.toggle('empty', !n); if (!n) return `<div class="pr none">${esc(pk.note)}</div>`;
  return RG.list.slice(a, a + n).map(([i, k], r) => {
    const h = pk.hits[i], name = !h.m && (!r || pk.hits[i - 1].path !== h.path) ? rgFile(h.path) : '', on = a + r === c, top = r * g.st + (g.st - 30) / 2; RG.rows.push({ y: 168 + top + 15, i: a + r, on, f: RG.tone ? RG.tone.get(h.path) : -1 });
    return `<div class="pr${on ? ' on' : ''}${h.def ? ' def' : ''}" data-i="${a + r}" style="top:${top}px"><span class="w"><u>${h.line}</u></span><span class="x">${rgWord(h, k)}</span>${name}</div>`;
  }).join('');
}
// where the code scrolls to for a line: the middle, by the lines alone (the glow of an oval on the last line makes the scroll a little longer)
const rgTop = line => Math.max(0, Math.min(line - pk.from - (RG.g.cn >> 1), pk.lines.length - RG.g.cn)) * RG.g.lh;
// after the list and the code were built (ready; not yet: the code of another file is read, the thread waits): where the chosen row ends and where the places in the code are. All is read first, then written: one layout for a step
function rgBuilt(ready) {
  const g = RG.g, on = $('pkList').querySelector('.on'), p = $('pkPrev'), hit = ready && p.querySelector('.hit'); RG.me = null;
  if (on && hit && !g.slim) {
    const el = $('peek').getBoundingClientRect(), y = p.scrollTop, x0 = p.scrollLeft, left = p.getBoundingClientRect().left - x0, w = rgPlaces(hit, left).get(pk.k), at = rgLines(y, left);
    RG.end = Math.min(on.getBoundingClientRect().right - el.left + 10, g.list - 4); RG.me = { y: hit.offsetTop, x: w ? w[0] : 66, w: w ? w[1] - w[0] : 0 };   // no mark: the place is past the 600 letters shown, the thread goes to the start of the line
    const x = RG.me.x + RG.me.w > g.cw - 40 ? Math.round(RG.me.x - g.cw * .4) : 0; if (x !== x0) p.scrollLeft = x;   // a place past the right edge is brought into sight
    for (const m of p.querySelectorAll('mark.me')) if (m.parentNode.closest('.q') !== hit || +m.dataset.k !== pk.k) m.removeAttribute('class'); for (const m of hit.querySelectorAll(`mark[data-k="${pk.k}"]`)) m.className = 'me';
    rgSize($('pkWay'), RG_TOP, RG_TOP, Math.min(g.cx + Math.max(RG.me.x, 80), g.w) - RG_TOP + 10, g.h - RG_TOP); rgOvals(at); rgSeen(y, x);
  } else $('pkWay').width = 0;
  rgFan(); rgTimer();
}
// the places of a line of the code, from its marks: a place that crosses the colours of the code is more than one mark
function rgPlaces(q, left) {
  const at = new Map(); for (const m of q.querySelectorAll('mark')) { const r = m.getBoundingClientRect(), a = r.left - left, b = r.right - left, w = at.get(+m.dataset.k); if (w) w[1] = b; else at.set(+m.dataset.k, [a, b]); } return at;
}
// the ovals: one layer at the end of the code, it rides with it. Made for the lines in view and as many above and below; rgSeen asks for more when they run out
function rgLines(y, left) {
  const p = $('pkPrev'), top = Math.floor(y / RG.g.lh), out = []; RG.from = Math.max(0, top - RG.g.cn); RG.to = top + 2 * RG.g.cn;
  for (let i = RG.from; i <= RG.to && i < pk.lines.length; i++) if (pk.lit.has(pk.from + i)) out.push([i, rgPlaces(p.children[i], left)]); return out;
}
function rgOvals(lines) {
  const p = $('pkPrev'), g = RG.g, m = RG.me; let rest = '', me = '', o = p.querySelector('.ov');
  for (const [i, at] of lines) for (const [k, [a, b]] of at) { const d = ovRing(a, (i + .5) * g.lh, b - a, i * 7 + k, g.lh); if (i * g.lh === m.y && k === pk.k) me = d; else rest += d; }
  if (!o) { o = document.createElement('i'); o.className = 'ov'; p.append(o); }
  o.innerHTML = (m.w ? `<s style="left:${(m.x + m.w / 2).toFixed(1)}px;top:${m.y + g.lh / 2}px;--r:${m.w.toFixed(1)}px"></s>` : '') + `<svg><path d="${rest}"/><path class="on" d="${me}"/></svg>`;
}
// what depends on the scroll of the code, y and x: the fading of its edges (at an end of the scroll the lines there are the first or the last ones and stay seen), the thread, more ovals
function rgSeen(y, x) {
  const p = $('pkPrev'), g = RG.g, top = Math.floor(y / g.lh); p.classList.toggle('t0', y < 1); p.classList.toggle('b0', y + g.cn * g.lh > pk.lines.length * g.lh - 1);
  if (top < RG.from && RG.from > 0 || top + g.cn > RG.to) rgOvals(rgLines(y, p.getBoundingClientRect().left - x)); rgWay(y, x);
}
const rgSpark = (c, x, y, r, a) => { const q = c.createRadialGradient(x, y, 0, x, y, r); q.addColorStop(0, `rgba(${RG.hr},${a})`); q.addColorStop(1, `rgba(${RG.hr},0)`); c.fillStyle = q; c.fillRect(x - r, y - r, r * 2, r * 2); };
// the threads go down the left edge together and leave one by one, each to its row; those of the chosen row are the last, over the others
function rgFan() {
  const g = RG.g, c = $('pkFan').getContext('2d'), t = still ? 1 : performance.now() / 1000, sx = g.x - 28, sy = 92; c.clearRect(0, 0, g.w, g.h);
  const line = (r, k, n) => {
    const s = r.i * 7 + k, o = rgHs(s) - .5, x = 25 + o * 9 + Math.sin(t * .5 + s) * .8, len = r.y - sy, turn = Math.min(30, len * .5);
    c.strokeStyle = r.f >= 0 ? RG.files[r.f] : r.on ? RG.hot : RG.ln; c.globalAlpha = r.on ? (k ? .5 : 1) : r.f >= 0 ? .6 + rgHs(s + 2) * .15 : .16 + rgHs(s + 2) * .26; c.lineWidth = r.on && !k ? 1.9 : .85; c.beginPath(); c.moveTo(sx + o * 3, sy);
    c.bezierCurveTo(sx + o * 3 - 20, sy + Math.min(46, len * .4), x, sy + Math.min(30, len * .3), x, r.y - turn); c.bezierCurveTo(x, r.y - turn * .25, x + 8, r.y, 58, r.y + (k - (n - 1) / 2) * .5); c.stroke();
  };
  for (const r of RG.rows) if (!r.on) for (let k = 0; k < 2; k++) line(r, k, 2);
  const r = RG.rows.find(r => r.on); if (r) { for (let k = 0; k < 3; k++) line(r, k, 3); c.globalAlpha = 1; c.fillStyle = RG.hot; c.beginPath(); c.arc(60, r.y, 2.6, 0, 7); c.fill(); rgSpark(c, 60, r.y, 13, .5); }
  c.globalAlpha = 1;
}
function rgWay(y0 = $('pkPrev').scrollTop, x0 = $('pkPrev').scrollLeft) {
  const g = RG.g, el = $('pkWay'), c = el.getContext('2d'), r = RG.rows.find(r => r.on), m = RG.me; if (el.width) c.clearRect(0, 0, g.w, g.h); if (!r || !m) return;
  const y = m.y - y0; if (y < 0 || y > g.cn * g.lh - g.lh) return;               // the found line was scrolled out of sight
  const up = 114 + y + 1.5, ex = g.cx + Math.min(m.x - x0, g.cw) - 9, ey = 114 + y + g.lh / 2; c.strokeStyle = RG.hot;
  for (let k = 0; k < 3; k++) {
    const o = rgHs(k + 3) - .5; c.globalAlpha = k ? .4 : .9; c.lineWidth = k ? .8 : 1.5; c.beginPath(); c.moveTo(RG.end, r.y + o * 3); c.bezierCurveTo(RG.end + 60, r.y + o * 10, g.cx - 30, up + o * 4, g.cx + 58, up + o * 2);
    if (ex - g.cx > 90) { c.lineTo(ex - 26, up + o * 2); c.quadraticCurveTo(ex - 6, up, ex + 2, ey - 5); } else c.lineTo(ex, ey - 4); c.stroke();
  }
}
$('pkPrev').addEventListener('scroll', () => { if (RG.on && !RG.raf) RG.raf = requestAnimationFrame(() => { RG.raf = 0; if (RG.me) rgSeen($('pkPrev').scrollTop, $('pkPrev').scrollLeft); }); }, { passive: true });
$('pkList').addEventListener('wheel', e => { if (!RG.on || !pk.hits.length) return; RG.acc += e.deltaY * (e.deltaMode === 1 ? 25 : 1); if (Math.abs(RG.acc) > 40) { peekStep(Math.sign(RG.acc)); RG.acc = 0; } }, { passive: true });   // over the list: the next place, the step of the mockup
$('pkIn').parentNode.addEventListener('mousedown', e => { if (!RG.on || e.target !== e.currentTarget) return; e.preventDefault(); const f = $('pkIn'); f.focus(); f.setSelectionRange(f.value.length, f.value.length); });   // the whole strip is the field
// here and not in peek.js, which is loaded before RG exists: both can come while the page is still loading
addEventListener('resize', () => { pk.made = null; if (!pkOn()) return; if (RG.on) rgResize(); peekPaint(); });
if (document.fonts && document.fonts.ready) document.fonts.ready.then(() => { pk.made = null; if (RG.on) rgGeo(); if (pkOn()) peekPaint(); });
