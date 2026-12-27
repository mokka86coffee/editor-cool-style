'use strict';
// ---- project radar: the changed files of the opened folder, a column of names: a dot in the colour of the state (modified in the radar colour, new green,
// deleted red) and the name, for files of one name also the folder that tells them apart (D485) ----
// Where the name and the buttons stand beside the object of the theme (html[data-own-row], ownPlace in scene/own.js) the column lies on the object;
// where they stand inside the beacon's ring it is to the left of the ring. RD_ROWS names are seen, the rest by the wheel or by the thumb at the right.
// A still picture (SVG): written on events only — data, resize, theme, the height of the code, the wheel; no timer and no frame of its own.
const RD_ROWS = 15, RD_STEP = 23, RD_TIGHT = 15.5, RD_LEAST = 60;                                    // names seen at once; the step of the rows, px, and the least one: with less room fewer rows are seen
const RD_OWN = { 'лёд': '#6fd6ff', 'кислота': '#9dff5a', 'уголь': '#ff5a5f', 'гроза': '#bcd4ff', 'янтарь': '#ffc94a', 'пурпур': '#d58cff' }, RD_DEF = '#ff9a3c', RD_NEW = '#7dffb0', RD_DEL = '#ff6b70';   // radar colour by theme, orange where the theme has none of its own
const RD_TINT = { 'гроза': 'hue-rotate(190deg) saturate(.4) brightness(1.15)' };   // a pale theme colour a hue turn of the orange ring cannot give
const RD_FONT = '"Avenir Next", "Helvetica Neue", system-ui, sans-serif';           // the same in radar.css: the names are measured before they are drawn
// chg: the changed files; lay: the picture (rdPaint), null while the radar is off; top: the first file seen; at, hov: the row under the pointer and its file
const rd = { chg: [], msg: '', hov: null, at: -1, seq: 0, lay: null, th: -1, soon: 0, eh: -1, top: 0, acc: 0, low: 0 };
const rdBox = document.createElement('div'), RD_ST = { M: 'изменён', A: 'новый', D: 'удалён' };
rdBox.id = 'rd'; rdBox.innerHTML = '<svg id="rdList" aria-hidden="true"><defs>' + ['M', 'A', 'D'].map(k => `<radialGradient id="rdDot${k}"><stop offset="0"/><stop offset=".2"/><stop offset=".3" stop-opacity=".42"/><stop offset="1" stop-opacity="0"/></radialGradient>`).join('')
  + '</defs><rect id="rdPad"/><g id="rdRows"></g><g id="rdThumb"><rect class="hit"/><rect class="bar"/></g></svg><div id="rdPath" class="cap"></div>'; hero.appendChild(rdBox);
const RD_CALM = 'изменений нет';                                                    // a theme with its own object does not show it (own.css)
const rdList = $('rdList'), rdRows = $('rdRows'), rdPad = $('rdPad'), rdThumb = $('rdThumb'), rdPathEl = $('rdPath'), rdInk = document.createElement('canvas').getContext('2d');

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

// ---- the files in the order of their paths, so a save moves none; for files of one name the folder that tells them apart ----
function rdOn() { return !narrow && W >= 860; }
const rdSet = (e, at) => { for (const k in at) e.setAttribute(k, at[k]); };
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
    // the shortest labels at the top and at the bottom, the longest in the middle of the column
    const len = f => f.name.length + f.dir.length, top = [], bot = [];
    files.sort((p, q) => len(p) - len(q) || (p.path < q.path ? -1 : 1)).forEach((f, i) => i % 2 ? bot.unshift(f) : top.push(f));
    rd.lay = { files: top.concat(bot) };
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
const rdWide = (f, sz) => { rdInk.font = '600 ' + sz + 'px ' + RD_FONT; let w = rdInk.measureText(f.name).width; if (f.dir) { rdInk.font = sz * .88 + 'px ' + RD_FONT; w += 5 + rdInk.measureText(f.dir).width; } return w; };
// the items of the bottom row (its own box is wide, tall and mostly empty), in the hero's pixels; the bottom of the free place between x0 and x1
function rdItems() {
  const o = hero.getBoundingClientRect();
  return [...document.querySelectorAll('#strip > *')].map(e => e.getBoundingClientRect()).filter(r => r.width && r.height).map(r => ({ left: r.left - o.left, right: r.right - o.left, top: r.top - o.top }));
}
function rdLow(x0, x1) { return rdItems().reduce((y, r) => r.left < x1 && r.right > x0 ? Math.min(y, r.top - 6) : y, H - 8); }
function rdPaint() {
  const L = rd.lay; rdBox.hidden = !L; if (L) rdPathPaint();
  const all = L ? L.files.length : 0; rdList.style.display = all ? '' : 'none';
  if (!all) { rd.top = 0; rdHover(-1); return; }
  const C = rdColors(), onObj = 'ownRow' in document.documentElement.dataset;
  for (const k in C) $('rdDot' + k).querySelectorAll('stop').forEach((e, i) => e.setAttribute('stop-color', i || (SC().light && !onObj) ? C[k] : '#fff'));   // the middle of a dot is white; to the left of the ring in a light scene, where the column is inverted (own.css), it would be a black spot
  // down: from the code field at its full height (sceneHold, stage.js) to the bottom row; on an object no lower than the object
  const lap = sceneHold()['.ed'], y0 = lap.bottom - hero.getBoundingClientRect().top + 4, wide = Math.max(...L.files.map(f => rdWide(f, 12.6))) / 2 + 13;
  const room = onObj ? (SC().tagX || 1.5) * RAD - 14 - 18 : 0, xr = bx - RAD - 60, xl = W * .19 + 10;   // to the right the name and the buttons, or the ring with the folder name round it; 18 px of it for the thumb
  const half = Math.min(wide, onObj ? room : (xr - xl) / 2), X = onObj ? bx : xr - half;
  // to the left of the ring a low item at the left (the coins) does not end the column: the rows beside it move right and get narrower, RD_LEAST at least
  const far = onObj ? X + half : bx - RAD - 30;                                       // how far right a row may go
  L.x0 = X - half; L.x1 = X + half + 18; L.lx = onObj ? L.x0 : Math.max(L.x0, far - RD_LEAST); rd.low = rdLow(L.lx, L.x1);
  const y1 = onObj ? Math.min(rd.low, by + RAD) : rd.low, free = y1 - y0 - 6;
  let n = Math.min(RD_ROWS, all), st = Math.min(RD_STEP, free / n, onObj ? Math.max(18, RAD * 1.66 / Math.max(1, n - 1)) : RD_STEP);
  if (st < RD_TIGHT) { st = RD_TIGHT; n = Math.max(1, Math.min(n, Math.floor(free / st))); }   // one row at least, however little room
  const top = Math.max(y0, Math.min(by - n * st / 2, y1 - 6 - n * st));
  const items = rdItems(); rd.items = JSON.stringify(items);
  let lim = L.x0, end = X + half;
  L.span = Array.from({ length: n }, (_, k) => {                                      // each row: its middle and half width, from the column's left edge
    const low = top + (k + 1) * st + 4; let a = L.x0;
    if (!onObj) for (const r of items) if (r.left < X + half && r.right > a && r.top - 6 < low && r.right + 6 <= far - RD_LEAST) a = r.right + 6;
    if (a === L.x0) return [half, half];
    const b = Math.min(far, Math.max(X + half, a + half * 2)); lim = Math.max(lim, a); end = Math.max(end, b);
    return [(a + b) / 2 - L.x0, (b - a) / 2];
  });
  Object.assign(L, { n, st, half, h: n * st, tx: end - L.x0 });
  // the picture is no larger than the column: a small layer over the moving scene
  Object.assign(rdList.style, { left: X - half + 'px', top: top + 'px', width: L.tx + 18 + 'px', height: n * st + 6 + 'px' });
  rdSet(rdPad, { x: lim - L.x0, width: L.tx + 18 - (lim - L.x0), height: n * st }); rdPad.style.display = rdThumb.style.display = all > n ? '' : 'none';   // the pad keeps off the items too
  while (rdRows.children.length < n) rdRows.insertAdjacentHTML('beforeend', `<g class="rd-row"><path class="ln" id="rdLn${rdRows.children.length}"/><path class="hit"/><circle/><text><textPath href="#rdLn${rdRows.children.length}" startOffset="20"><tspan></tspan><tspan class="w" dx="5"></tspan></textPath></text></g>`);
  [...rdRows.children].forEach((g, k) => { g.style.display = k < n ? '' : 'none'; });
  rdFill();
}
// the names seen now go into the rows; a row lies on the object: a little arc, the letters smaller toward the top and the bottom
function rdFill() {
  const L = rd.lay, { n, st, half } = L, all = L.files.length; rd.top = Math.max(0, Math.min(rd.top, all - n));
  for (let k = 0; k < n; k++) {
    const f = L.files[rd.top + k], g = rdRows.children[k], [ln, hit, , text] = g.children, [name, dir] = text.firstChild.children, lat = (k - (n - 1) / 2) * st / RAD, [mid, wing] = L.span[k], max = wing * 2 - 26;
    let sz = Math.min(12.6, st * .74) - 3 * Math.min(1, lat * lat), w = rdWide(f, sz), t = f.name;
    if (w > max) { sz = Math.max(9, sz * max / w); w = rdWide(f, sz); }                 // a name too long for its place: smaller letters, then its end gives way
    while (w > max && t.length > 4) { t = t.slice(0, -1); w = rdWide({ name: t + '…', dir: f.dir }, sz); }
    name.textContent = t === f.name ? t : t + '…'; dir.textContent = f.dir; text.setAttribute('font-size', sz.toFixed(2) + 2); dir.setAttribute('font-size', (sz * .88).toFixed(2));
    const hw = w / 2 + 13, b = Math.min(13, 13 * hw / RAD) + 5 * lat, y = (k + .5) * st + 4, d = v => `M${mid - hw} ${v}Q${mid} ${v + b} ${mid + hw} ${v}`, u = 9.5 / (hw * 2);
    ln.setAttribute('d', d(y)); rdSet(hit, { d: d(y - 4), 'stroke-width': st }); rdSet(g.children[2], { cx: mid - hw + 9.5, cy: y - 4 + 2 * u * (1 - u) * b, fill: `url(#rdDot${f.st})` });
    g.setAttribute('class', 'rd-row ' + f.st); g.rdF = f;
  }
  const th = Math.max(Math.min(26, L.h * .6), L.h * n / all); L.run = L.h - th;                             // the thumb is as long as the part that is seen
  if (all > n) rdThumb.childNodes.forEach((e, i) => rdSet(e, { x: L.tx + (i ? 10 : 3), y: L.run * rd.top / (all - n), width: i ? 3 : 15, height: th, rx: 1.5 }));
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
// a new theme sets --hot on <html>, a new height of the code field --edh: the column keeps off its full height. Opening or closing a file moves nothing
new MutationObserver(() => { if (rd.lay && (rd.th !== themeI || rd.eh !== edHi)) { rd.th = themeI; rd.eh = edHi; ringName(); rdPaint(); } }).observe(document.documentElement, { attributes: true, attributeFilter: ['style'] });
// the bottom row gets its items later (the weather, the coins): the column stands off them
new ResizeObserver(() => { const L = rd.lay; if (L && L.files.length && JSON.stringify(rdItems()) !== rd.items) rdPaint(); }).observe($('strip'));
