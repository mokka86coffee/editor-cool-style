'use strict';
// ---- project radar: the changed files of the opened folder, a column of names: a dot in the colour of the state (modified in the radar colour, new green,
// deleted red) and the name, for files of one name also the folder that tells them apart (D485) ----
// Where the name and the buttons stand beside the object of the theme (html[data-own-row], ownPlace in scene/own.js) the column lies on the object, from its
// top to its bottom, over the code too (D487); where they stand inside the beacon's ring it is to the left of the ring, under the code.
// RD_ROWS names are seen, the rest by the wheel or by the thumb at the right. Plain HTML: a row is a div, JS says where it stands, radar.css how it looks.
// Written on events only — data, resize, theme, the height of the code, the wheel; no timer and no frame of its own.
const RD_ROWS = 15, RD_STEP = 23, RD_TIGHT = 15.5, RD_LEAST = 60;                                    // names seen at once; to the left of the ring: the step of the rows, px, and the least one (with less room fewer rows are seen)
const RD_SIZE = .0815, RD_TALL = 1.66, RD_GAP = .146;                                 // on the object, in its radii, by the owner's mockup: the letters of the middle row, from the first row to the last, the largest step
const RD_OWN = { 'лёд': '#6fd6ff', 'кислота': '#9dff5a', 'уголь': '#ff5a5f', 'гроза': '#bcd4ff', 'янтарь': '#ffc94a', 'пурпур': '#d58cff' }, RD_DEF = '#ff9a3c', RD_NEW = '#7dffb0', RD_DEL = '#ff6b70';   // radar colour by theme, orange where the theme has none of its own
const RD_TINT = { 'гроза': 'hue-rotate(190deg) saturate(.4) brightness(1.15)' };   // a pale theme colour a hue turn of the orange ring cannot give
// chg: the changed files; lay: the picture (rdPaint), null while the radar is off; top: the first file seen; at, hov: the row under the pointer and its file
const rd = { chg: [], msg: '', hov: null, at: -1, seq: 0, lay: null, th: -1, soon: 0, eh: -1, top: 0, acc: 0, low: 0 };
const rdBox = document.createElement('div'), RD_ST = { M: 'изменён', A: 'новый', D: 'удалён' };
rdBox.id = 'rd'; rdBox.innerHTML = '<div id="rdVeil"></div><div id="rdList" aria-hidden="true"><div id="rdPad"></div><div id="rdRows"></div><div id="rdThumb"></div></div><div id="rdPath" class="cap"></div>'; hero.appendChild(rdBox);
const RD_CALM = 'изменений нет';                                                    // a theme with its own object does not show it (own.css)
const rdList = $('rdList'), rdRows = $('rdRows'), rdPad = $('rdPad'), rdThumb = $('rdThumb'), rdVeil = $('rdVeil'), rdPathEl = $('rdPath');

// ---- data: gitchanges, kept to the opened folder, paths relative to it ----
// git's two letters → D, A or M: deleted only when the file is gone from the worktree (worktree D, or a staged removal);
// new for an untracked, added or copied file; a renamed one is modified
function rdSt(x, y) { return y === 'D' || (x === 'D' && y === ' ') ? 'D' : x === '?' || x === 'A' || x === 'C' ? 'A' : 'M'; }
// rdSoon: the changed files are other ones. Under the git screen or in a narrow window nobody sees them (the octopus takes its marks from here
// too): rd.old stays, and rdWake loads them when the radar or the octopus is on the screen again. It stays after a failed answer too: the topic
// 'repo', told at every focus of the window as well, asks again
function rdSoon() { rd.old = true; rdWake(); }
function rdWake() { if (!rd.old || gitOpen || (!rdOn() && !oc.on)) return; clearTimeout(rd.soon); rd.soon = setTimeout(rdLoad, 250); }
on('repo:files', rdSoon); on('repo', () => rdWake()); addEventListener('resize', () => rdWake());
async function rdLoad() {
  const my = ++rd.seq; let r; rd.old = false; clearTimeout(rd.soon);
  try { r = await repoList(); } catch (e) { r = { err: true }; }
  if (my !== rd.seq) return;                                                       // a later request is on its way: only the latest paints
  if (r.err) rd.old = true;
  rd.chg = []; rd.msg = r.none ? 'папка не под git' : r.err || !r.ok ? 'изменения не получены' : '';
  if (r.ok && !r.none) {
    const pre = r.prefix || '';
    const seen = new Set((r.files || []).map(f => f.path));
    for (const f of r.files || []) {
      if (!f.path.startsWith(pre) || f.path.length === pre.length) continue;        // above the opened folder: not on the radar
      rd.chg.push({ path: f.path.slice(pre.length), st: rdSt(f.x, f.y), add: f.add, del: f.del, mt: f.mt || 0 });
    }
    // a staged rename (R, after "git add -A" of the commit window) is one entry for two files: the place it left is still a deleted file
    for (const f of r.files || []) {
      const o = f.x === 'R' && f.from;
      if (!o || seen.has(o) || !o.startsWith(pre) || o.length === pre.length) continue;
      seen.add(o); rd.chg.push({ path: o.slice(pre.length), st: 'D', add: -1, del: -1, mt: 0 });
    }
    if (!rd.chg.length) rd.msg = RD_CALM;
  }
  rdLayout();
}

// ---- the files, the long names in the middle (rdLens): a save of a changed file moves none; for files of one name the folder that tells them apart ----
function rdOn() { return !narrow && W >= 860; }
// labels for the files of one name, pairwise different: the nearest folder no other of them has at that depth (select/index.ts, multiselect/index.ts:
// «select», «multiselect»); when one folder is not enough for that, the shortest tail of each path no other one ends with (a/x, b/x, a); with none, all of it
function rdWhere(same) {
  const up = same.map(q => q.path.split('/').slice(0, -1).reverse()), root = rootName || './';
  const one = up.map((own, i) => own.length ? own[own.findIndex((x, d) => up.every((o, j) => j === i || o[d] !== x))] : root);
  if (!one.includes(undefined) && new Set(one).size === same.length) return one;
  const tail = (o, d) => o.slice(0, d).reverse().join('/');
  return up.map((own, i) => {
    if (!own.length) return up.some(o => o[0] === root) ? './' : root;
    for (let d = 1; d < own.length; d++) if (up.every((o, j) => j === i || tail(o, d) !== tail(own, d))) return tail(own, d);
    return tail(own, own.length);
  });
}
function rdLayout() {
  const on = rdOn(); hero.classList.toggle('rd-on', on);
  if (!on) rd.lay = null;
  else {
    const files = rd.chg.slice().sort((p, q) => p.path < q.path ? -1 : 1), by1 = new Map();
    for (const f of files) { f.name = f.path.split('/').pop(); by1.set(f.name, [...by1.get(f.name) || [], f]); }
    for (const same of by1.values()) { const d = same.length > 1 ? rdWhere(same) : ['']; same.forEach((f, i) => f.dir = d[i]); }
    rd.lay = { files: rdLens(files) };
  }
  typeof ringName === 'function' && ringName(); rdPaint();
}

// ---- colours: the theme's own, else orange; new and deleted stay green and red ----
function rdColors() {
  const t = THEMES[themeI] || THEMES[0], own = SC().rdCol || RD_OWN[t[0]];
  hero.style.setProperty('--rdh', (own ? t[4] : 0) + 'deg'); hero.style.setProperty('--rdc', own || RD_DEF);
  hero.style.setProperty('--rds', RD_TINT[t[0]] || '');
  return { M: own || RD_DEF, A: RD_NEW, D: RD_DEL };
}
const rdRGB = h => [1, 3, 5].map(i => parseInt(h.slice(i, i + 2), 16)).join(',');
const rdSprites = new Map();                                                        // one soft light per colour, drawn once (the octopus, tools/octo.js)
function rdSprite(c) {
  let s = rdSprites.get(c); if (s) return s;
  s = document.createElement('canvas'); s.width = s.height = 64; const g = s.getContext('2d'), gr = g.createRadialGradient(32, 32, 0, 32, 32, 32);
  gr.addColorStop(0, 'rgba(255,255,255,1)'); gr.addColorStop(.18, `rgba(${c},.9)`); gr.addColorStop(.5, `rgba(${c},.2)`); gr.addColorStop(1, `rgba(${c},0)`);
  g.fillStyle = gr; g.fillRect(0, 0, 64, 64); rdSprites.set(c, s); return s;
}

// ---- the picture: where the column stands, its rows, the thumb ----
// the order, as in the mockup: the shortest names at the top and at the bottom, the longest in the middle. By the number of letters; equal ones by the path
const rdLen = f => f.name.length + f.dir.length;
function rdLens(files) {
  const top = [], low = []; files.sort((p, q) => rdLen(p) - rdLen(q)).forEach((f, k) => k % 2 ? low.unshift(f) : top.push(f)); return top.concat(low);
}
const rdWide = L => Math.max(...L.files.map(rdLen)) * .53;                             // about the widest row, in the size of its letters: a place for the column and the thumb; a longer name gets … (radar.css)
// the items of the bottom row (its own box is wide, tall and mostly empty), in the hero's pixels; the bottom of the free place between x0 and x1
function rdItems() {
  const o = hero.getBoundingClientRect();
  return [...document.querySelectorAll('#strip > *')].map(e => e.getBoundingClientRect()).filter(r => r.width && r.height).map(r => ({ left: r.left - o.left, right: r.right - o.left, top: r.top - o.top }));
}
function rdLow(x0, x1) { return rdItems().reduce((y, r) => r.left < x1 && r.right > x0 ? Math.min(y, r.top - 6) : y, H - 8); }
function rdPaint() {
  const L = rd.lay; rdBox.hidden = !L; if (L) rdPathPaint();
  const all = L ? L.files.length : 0, onObj = 'ownRow' in document.documentElement.dataset; rdList.hidden = !all; rdVeil.hidden = !all || !onObj;
  if (!all) { rd.top = 0; rdHover(-1); return; }
  rdColors();
  while (rdRows.children.length < Math.min(RD_ROWS, all)) rdRows.insertAdjacentHTML('beforeend', '<div class="rd-row"><i></i><span class="rd-n"></span><span class="rd-w"></span></div>');
  (onObj ? rdOnObject : rdByRing)(L, all);
  rdPad.hidden = onObj || all <= L.n; rdThumb.hidden = all <= L.n;
  [...rdRows.children].forEach((g, k) => { g.hidden = k >= L.n; });
  rdFill();
}
// a row: the middle of it in the box of the column, its widest, px; lat: how far from the middle of the object, in radii (radar.css makes the letters smaller and the tilt from it)
function rdPut(k, x, y, wide, lat) { const s = rdRows.children[k].style; s.left = x + 'px'; s.top = y + 'px'; s.maxWidth = wide + 'px'; s.setProperty('--lat', lat); }
// the box of the column and the size of the letters of its middle row
function rdFrame(x, y, w, h, size, st) { for (const e of [rdList, rdVeil]) Object.assign(e.style, { left: x + 'px', top: y + 'px', width: w + 'px', height: h + 'px' }); rdList.style.setProperty('--sz', size + 'px'); rdList.style.setProperty('--st', st + 'px'); }
// on the object: everything in its radii, whatever the height of the code
function rdOnObject(L, all) {
  const n = Math.min(RD_ROWS, all), step = Math.min(RD_GAP, RD_TALL / Math.max(1, n - 1)), R = RAD; rdFrame(bx - R, by - R, 2 * R, 2 * R, R * RD_SIZE, step * R);
  for (let k = 0; k < n; k++) { const lat = (k - (n - 1) / 2) * step; rdPut(k, R * .975, R * (1 + lat), 2 * R * .98 * Math.sqrt(1 - lat * lat), lat); }
  const half = Math.min(R * .98, rdWide(L) * R * RD_SIZE / 2 + R * .03);
  Object.assign(L, { n, st: step * R, h: n * step * R, y: R - n * step * R / 2, tx: R + half });
}
// to the left of the ring: down from the code field at its full height (sceneHold, stage.js) to the bottom row
function rdByRing(L, all) {
  const y0 = sceneHold()['.ed'].bottom - hero.getBoundingClientRect().top + 4, xr = bx - RAD - 60, xl = W * .19 + 10;   // to the right the ring with the folder name round it
  const half = Math.min(rdWide(L) * 6.3 + 13, (xr - xl) / 2), x0 = xr - 2 * half;
  // a low item at the left (the coins) does not end the column: the rows beside it move right and get narrower, RD_LEAST at least
  const far = bx - RAD - 30, y1 = rdLow(Math.max(x0, far - RD_LEAST), xr + 18), free = y1 - y0 - 6;   // far: how far right a row may go
  let n = Math.min(RD_ROWS, all), st = Math.min(RD_STEP, free / n);
  if (st < RD_TIGHT) { st = RD_TIGHT; n = Math.max(1, Math.min(n, Math.floor(free / st))); }   // one row at least, however little room
  const top = Math.max(y0, Math.min(by - n * st / 2, y1 - 6 - n * st)), items = rdItems(); rd.items = JSON.stringify(items);
  let lim = x0, end = xr;
  for (let k = 0; k < n; k++) {
    const low = top + (k + 1) * st + 4; let a = x0, b = xr;
    for (const r of items) if (r.left < xr && r.right > a && r.top - 6 < low && r.right + 6 <= far - RD_LEAST) a = r.right + 6;
    if (a > x0) { b = Math.min(far, Math.max(xr, a + half * 2)); lim = Math.max(lim, a); end = Math.max(end, b); }
    rdPut(k, (a + b) / 2 - x0, (k + .5) * st, b - a, (k - (n - 1) / 2) * st / RAD);
  }
  rdFrame(x0, top, end - x0 + 18, n * st, Math.min(12.6, st * .74), st);
  Object.assign(rdPad.style, { left: lim - x0 + 'px', right: 0, top: 0, bottom: 0 });  // the wheel works between the names too; the pad keeps off the items
  Object.assign(L, { n, st, h: n * st, y: 0, tx: end - x0 });
}
// the names seen now go into the rows
function rdFill() {
  const L = rd.lay, { n, h } = L, all = L.files.length; rd.top = Math.max(0, Math.min(rd.top, all - n));
  for (let k = 0; k < n; k++) {
    const f = L.files[rd.top + k], g = rdRows.children[k], [, name, dir] = g.children; g.rdF = f; g.className = 'rd-row ' + f.st; name.textContent = f.name; dir.textContent = f.dir;
    g.style.setProperty('--big', Math.min(1, Math.log(1 + Math.max(0, f.add) + Math.max(0, f.del)) / Math.log(100)).toFixed(2));   // the more lines changed, the larger the dot
  }
  const th = Math.min(28, h * .6); L.run = h - th;                                      // the thumb is short: a hint that there is more, not a scale
  if (all > n) Object.assign(rdThumb.style, { left: L.tx + 'px', top: L.y + L.run * rd.top / (all - n) + 'px', height: th + 'px' });
  rdCur(); if (rd.at >= 0) rdHover(rd.at < n ? rd.at : -1);                              // other files under a still pointer
}
function rdCur() { if (rd.lay) for (const g of rdRows.children) g.classList.toggle('cur', !!cur && !!g.rdF && g.rdF.path === cur.path); }   // the open file is brighter (paintTag, editor/captions.js)
function rdTo(top) { const L = rd.lay; top = Math.max(0, Math.min(Math.round(top), L.files.length - L.n)); if (top !== rd.top) { rd.top = top; rdFill(); } }

// ---- the quiet line under the beacon (not a git folder, no changes) ----
function rdPathPaint() { rdPathEl.textContent = rd.msg; rdPathEl.hidden = !rd.msg; rdPathEl.classList.toggle('calm', rd.msg === RD_CALM); rdPathEl.style.left = bx + 'px'; rdPathEl.style.top = by + 26 + 'px'; }

// ---- hover, click, scroll ----
function rdHover(at) {                                                              // the caption by the beacon tells of the file under the pointer (tagText, editor/captions.js)
  const f = at < 0 ? null : rdRows.children[at].rdF; rd.at = at; if (f === rd.hov) return; rd.hov = f; tagText();
}
function rdShow(path) { for (let d = path; d; d = dirOf(d)) expanded.add(d); }       // the folder becomes the open branch of the palette's tree (Cmd/Ctrl+P), as a walk down to it does
function rdPick(f) {                                                                // a file opens in the code; its folder is the palette's, without opening the palette
  if (f.st === 'D') { flash('удалён · Alt+G'); return; }
  rdHover(-1); rdShow(dirOf(f.path)); openFile(f.path);                              // the hover is over: with the mouse left on the row the caption tells of the open file, saved or not
}
const rdRow = e => { const g = e.target.closest('.rd-row'); return g ? [...rdRows.children].indexOf(g) : -1; };
rdList.addEventListener('mouseover', e => { if (rd.put !== e.clientX + ',' + e.clientY) { rd.put = ''; rdHover(rdRow(e)); } });   // put: where a click opened a file; a window closed over a mouse left there is no hover
rdList.addEventListener('mouseleave', () => rdHover(-1));
rdList.addEventListener('mousedown', e => e.preventDefault());                       // the caret stays in the code
rdList.addEventListener('click', e => { const k = rdRow(e); if (k < 0) return; rd.put = e.clientX + ',' + e.clientY; rdPick(rdRows.children[k].rdF); });
rdList.addEventListener('wheel', e => {
  const L = rd.lay; if (e.ctrlKey || !L || L.files.length <= L.n) return; e.preventDefault();
  rd.acc += e.deltaY * (e.deltaMode ? L.st : 1); const k = Math.trunc(rd.acc / L.st); if (k) { rd.acc -= k * L.st; rdTo(rd.top + k); }
}, { passive: false });
rdThumb.addEventListener('pointerdown', e => { if (e.button) return; rdThumb.setPointerCapture(e.pointerId); rd.drag = [e.clientY, rd.top]; rdThumb.classList.add('on'); });
rdThumb.addEventListener('pointermove', e => { const L = rd.lay; if (rd.drag && L && L.run > 0) rdTo(rd.drag[1] + (e.clientY - rd.drag[0]) / L.run * (L.files.length - L.n)); });
for (const ev of ['pointerup', 'pointercancel', 'lostpointercapture']) rdThumb.addEventListener(ev, () => { rd.drag = null; rdThumb.classList.remove('on'); });
// a new theme sets --hot on <html>, a new height of the code field --edh: to the left of the ring the column keeps off its full height. Opening or closing a file moves nothing
new MutationObserver(() => { if (rd.lay && (rd.th !== themeI || rd.eh !== edHi)) { rd.th = themeI; rd.eh = edHi; ringName(); rdPaint(); } }).observe(document.documentElement, { attributes: true, attributeFilter: ['style'] });
// the bottom row gets its items later (the weather, the coins): the column stands off them
new ResizeObserver(() => { const L = rd.lay; if (L && L.files.length && JSON.stringify(rdItems()) !== rd.items) rdPaint(); }).observe($('strip'));
