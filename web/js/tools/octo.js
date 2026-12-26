'use strict';
// ---- the octopus: Cmd/Ctrl+B shows one folder in the centre and its contents round it; Cmd/Ctrl+P (palette.js) stays as it is ----
// Data: `tree`/`fileList` of palette.js (asked again on every opening, by treeLoad), statuses from the radar's rd.chg (scene/radar.js).
// The look «монограммы» (19.12): folders on the left half-circle, files on the right one, each side by alphabet from the top down,
// «..» above the body. At each tip a ring with the name's two first letters (a folder: the folder colour; a file: by type), the name
// beside it with the same two letters in the ring's colour; folders in a capsule with their count. A changed or new file: a dot, no counts.
// The picture is one canvas (the body, cached, and the rays); rings and names are DOM built once per level and never touched per frame.
// Closed = no work: #oc hidden, the canvas 0×0, ocTick returns at once, no listener on window, no timer.
// The mouse: mousemove only remembers the point; the frame finds the item (ocHover) and draws, by the window's box remembered in ocSize.
// Motion: ocTick from the scene's frame (stage.js) sways the middles of the rays (the root and the ring still) at 15 Hz and grows them
// for 0.5 s on every new level; while the scene's loop stands (reduced motion, the code over the whole window, a hidden tab) one still picture per event.
// gs: the groups entered (by extension, then by alphabet), the last is shown; mode: how the level was laid out (for the tests).
const oc = { on: false, dir: '', gs: [], items: [], sel: -1, q: '', best: '', B: 0, Rx: 0, cx: 0, cy: 0, w: 0, h: 0, mode: '', sig: '', chgRef: null, th: -1,
  cols: null, st: new Map(), t: 0, drawT: -1, dirty: false, gr0: -1, odd: false, draws: 0, ticks: 0, msS: 0, msN: 0, body: null, midBox: null,
  // mv: the last move of the mouse, looked at once a frame (ocHover); cvL, lo: the canvas' left and the labels' opacity as written; have: the paths of `list` (fileList)
  left: 0, top: 0, labs: [], selL: null, mv: null, raf: 0, cvL: null, lo: -1, list: null, have: null };
const OC_RING = 15, OC_GAP = 34, OC_M = 38;                                               // the ring's radius, the least step between rows, the window margin
const ocCv = $('ocC'), ocLabs = $('ocLabs');
const ocG = () => oc.gs[oc.gs.length - 1] || null;
const ocLive = () => !still && vis && !gitOpen && !edFull && !document.hidden;           // the scene's loop runs: sway and grow
const ocMc = document.createElement('canvas').getContext('2d'), ocWid = new Map();        // label widths, measured once per text
// the labels' fonts and letter spacing by kind (dir: a folder, grp: a group, file, n: the count): read from octo.css once, at the first opening
const OC_FONT = {}, OC_LS = {};
function ocFonts() {
  if (OC_FONT.file) return;
  ocLabs.innerHTML = '<div class="oc-lab dir"><span class="oc-nm"><small></small></span></div><div class="oc-lab grp"><span class="oc-nm"></span></div><div class="oc-lab file"></div>';
  for (const [k, q] of [['dir', '.dir .oc-nm'], ['grp', '.grp .oc-nm'], ['file', '.file'], ['n', 'small']]) {
    const c = getComputedStyle(ocLabs.querySelector(q)); OC_FONT[k] = `${c.fontWeight} ${c.fontSize} ${c.fontFamily}`; OC_LS[k] = parseFloat(c.letterSpacing) || 0;
  }
  ocLabs.innerHTML = '';
}
function ocKind(it) { return it.t === 'dir' ? 'dir' : it.t === 'up' ? 'up' : it.t === 'grp' ? 'grp' : 'file'; }
function ocMeasure(k, s) {
  const key = k + '\n' + s; let w = ocWid.get(key);
  if (w === undefined) { ocMc.font = OC_FONT[k]; w = ocMc.measureText(s).width + s.length * OC_LS[k]; ocWid.set(key, w); }
  return w + 6;                                                                            // a little air: the browser's font may be a pixel wider
}
// the longest start of the name that fits `room` px, with «…» and the extension kept
function ocFit(s, k, room) {
  const file = k === 'file';
  const W = t => ocMeasure(k, file ? t : t.toUpperCase()); if (W(s) <= room) return s;
  const d = file ? s.lastIndexOf('.') : -1, ex = d > 0 && s.length - d <= 6 ? s.slice(d) : '', b = ex ? s.slice(0, d) : s;
  let lo = 1, hi = b.length - 1;
  while (lo < hi) { const m = (lo + hi + 1) >> 1; if (W(b.slice(0, m) + '…' + ex) <= room) lo = m; else hi = m - 1; }
  return b.slice(0, lo) + '…' + ex;
}
// a name in parts: what comes before the first letter («__», «*.»), the two first letters, the rest, the extension
function ocSplit(s, file) {
  const d = file ? s.lastIndexOf('.') : -1, b = d > 0 ? s.slice(0, d) : s, ex = d > 0 ? s.slice(d) : '', o = b.match(/^[^\p{L}\p{N}]*/u)[0].length;
  return { pre: b.slice(0, o), hd: b.slice(o, o + 2), rs: b.slice(o + 2), ex };
}
const ocExt = p => { const b = base(p), i = b.lastIndexOf('.'); return i > 0 ? b.slice(i + 1) : ''; };
const OC_EXT = { js: '240,208,110', jsx: '240,208,110', mjs: '240,208,110', cjs: '240,208,110', ts: '111,182,255', tsx: '111,182,255' }, OC_NEU = '200,212,220';
function ocHc(it) { return it.t === 'dir' ? oc.cols.dir : OC_EXT[it.t === 'grp' ? it.ext || '' : ocExt(it.path)] || OC_NEU; }   // the ring's colour, for a dark ground
const ocInk = c => SC().light && c !== oc.cols.dir ? ltText(c.split(',').map(Number)).join() : c;
function ocNode(dir) { let n = tree; for (const p of dir ? dir.split('/') : []) { if (!n) return null; n = n.dirs.get(p); } return n || null; }

// ---- statuses and colours: read again only when the radar's list or the theme is another one (an O(1) check); the level is built again only when
// what it shows did change: ocSig is all that its look comes from but the size ----
function ocStatus() {
  oc.chgRef = rd.chg; oc.th = themeI; oc.st = new Map(); if (oc.list !== fileList) { oc.list = fileList; oc.have = new Set(fileList); }
  for (const f of rd.chg) if ((f.st === 'M' || f.st === 'A') && oc.have.has(f.path)) oc.st.set(f.path, f.st);   // deleted files are not in the tree
  const C = rdColors();
  oc.cols = { dir: rdRGB(C.M), file: '159,179,196', up: '255,255,255' };                  // the octopus takes the radar's colour of the theme (radar.js rdColors)
  if (SC().light) { oc.cols = { dir: LT_ACC.join(), file: '120,134,140', up: '40,48,50' }; }   // on the light veil: ink and the accent
  $('oc').style.setProperty('--ocM', SC().light ? SC().lamps.M : C.M); $('oc').style.setProperty('--ocA', oc.cols.dir); // the dot of a changed file; the octopus colour for css
}
function ocSig() {
  const n = ocNode(oc.dir), G = ocG(); if (!n) return '';
  const fs = (G ? G.files : n.files).map(p => p + '\t' + (oc.st.get(p) || '')), ds = G ? [] : [...n.dirs].map(([name, d]) => name + '\t' + (d.dirs.size + d.files.length));
  return [oc.th, rootName, cur ? cur.path : '', oc.dir, G ? G.title : '', ds.join('\n'), fs.join('\n')].join('\n\n');
}
function ocRenew() { ocStatus(); if (ocSig() !== oc.sig) ocLevel(true); else if (oc.q) ocMark(); }   // the hint under the letters looks through the whole project
function ocFresh() { if (oc.on && (rd.chg !== oc.chgRef || themeI !== oc.th)) ocRenew(); }
function ocCol(it) { return it.t === 'up' ? oc.cols.up : it.t === 'dir' ? oc.cols.dir : oc.cols.file; }

// ---- one level: «..», folders, files; or groups by extension, or by alphabet, when a side cannot hold its rows ----
const ocShort = p => { const b = base(p); return b.length > 10 ? b.slice(0, 9) + '…' : b; };
function ocItems(n, how, k) {
  const its = [], G = ocG(), file = p => ({ t: 'file', name: base(p), path: p, st: oc.st.get(p) || '' });
  const files = (G ? G.files : n ? n.files : []).slice().sort((a, b) => base(a).toLowerCase() < base(b).toLowerCase() ? -1 : 1);
  const grp = (ps, name, title, ext) => {
    if (ps.length < 2) return its.push(file(ps[0]));
    const st = ps.some(p => oc.st.get(p) === 'M') ? 'M' : ps.some(p => oc.st.get(p) === 'A') ? 'A' : '';
    its.push({ t: 'grp', name: name + ' · ' + ps.length, title, ext, files: ps, path: oc.dir, st });
  };
  if (!G && n) for (const [name, d] of [...n.dirs].sort((a, b) => a[0].toLowerCase() < b[0].toLowerCase() ? -1 : 1)) its.push({ t: 'dir', name, path: d.path, n: d });
  if (how === 'plain') { for (const p of files) its.push(file(p)); return its; }
  if (how === 'ext') {
    const by = new Map(); for (const p of files) { const e = ocExt(p); if (!by.has(e)) by.set(e, []); by.get(e).push(p); }
    for (const [e, ps] of by) { const t = e ? '*.' + e : 'без расширения'; grp(ps, t, t, e); }
    return its;
  }
  const size = Math.ceil(files.length / k);                                                // by alphabet: k runs of neighbours
  for (let i = 0; i < files.length; i += size) { const ps = files.slice(i, i + size), t = ocShort(ps[0]) + ' – ' + ocShort(ps[ps.length - 1]); grp(ps, t, t, null); }
  return its;
}
// the ray: from inside the body straight out, bending to arrive level at the ring's inner edge; t sways the middle only, gr grows it from the root.
// The points go to ocPts as x, y, x, y… (one buffer for all: a picture makes no garbage); returned: the number of the last point
const ocPts = new Float64Array(34);
function ocGeom(it, i, t, gr) {
  const up = it.t === 'up', ex = up ? it.x : it.x - Math.sign(it.x) * OC_RING, ey = up ? it.y + 12 : it.y;
  const a = Math.atan2(ey, ex), r0 = oc.B * .72, x0 = Math.cos(a) * r0, y0 = Math.sin(a) * r0;
  const dx = ex - x0, dy = ey - y0, L = Math.hypot(dx, dy) || 1, nx = -dy / L, ny = dx / L;
  const amp = Math.min(14, L * .06), ph = i * 1.7, w1 = Math.sin(t * 1.1 / 3 + ph) * amp, w2 = Math.sin(t * 1.1 / 3 + ph + 1.3) * amp;
  const x1 = x0 + Math.cos(a) * L * .4 + nx * w1, y1 = y0 + Math.sin(a) * L * .4 + ny * w1;
  const x2 = up ? ex : ex - Math.sign(ex) * L * .35 - nx * w2, y2 = up ? ey + L * .3 : ey - ny * w2;
  const N = it.t === 'dir' || it.t === 'grp' ? 16 : 10;                                  // thin rays need fewer points
  for (let k = 0; k <= N; k++) {
    const s = k / N * gr, u = 1 - s;
    ocPts[2 * k] = u*u*u*x0 + 3*u*u*s*x1 + 3*u*s*s*x2 + s*s*s*ex; ocPts[2 * k + 1] = u*u*u*y0 + 3*u*u*s*y1 + 3*u*s*s*y2 + s*s*s*ey;
  }
  return N;
}
// the two half-circles: rows spread evenly in height, pushed apart to OC_GAP; x from the arc (the middle rows furthest out),
// kept clear of the centre's caption. A side that cannot hold its rows = false (the caller folds files into groups); force: squeeze them in.
function ocPlace(its, force) {
  const B = oc.B, top = OC_M - oc.cy, bot = oc.h - OC_M - oc.cy, half = oc.w / 2, mid = oc.midBox || [0, 0, 0, 0];
  const Yr = Math.max(-top, bot) + 20, ym = (top + bot) / 2, Ry = (bot - top) / 2, X0 = B * 1.2, X1 = Math.min(B * 1.6, (half - B) * .42);
  const sides = { l: its.filter(it => it.t === 'dir'), r: its.filter(it => it.t === 'file' || it.t === 'grp') };
  let Rx = B * 1.4;
  for (const k of ['l', 'r']) {
    const s = sides[k], n = s.length; if (!n) continue;
    if ((n - 1) * OC_GAP > bot - top) { if (!force) return false; s.forEach((it, i) => it.y = top + (bot - top) * (n > 1 ? i / (n - 1) : .5)); }
    else {
      const f = Math.min(.94, .12 + n * .08);                                             // a few rows round the middle, many over the whole height
      s.forEach((it, i) => it.y = ym + Ry * f * (2 * (i + .5) / n - 1));
      for (let i = 1; i < n; i++) s[i].y = Math.max(s[i].y, s[i - 1].y + OC_GAP);
      s[n - 1].y = Math.min(s[n - 1].y, bot);
      for (let i = n - 2; i >= 0; i--) s[i].y = Math.min(s[i].y, s[i + 1].y - OC_GAP);
    }
    for (const it of s) {
      let D = X0 + X1 * Math.sqrt(Math.max(0, 1 - (it.y / Yr) ** 2));
      if (it.y + OC_RING > mid[1] - 6 && it.y - OC_RING < mid[3] + 6) D = Math.max(D, mid[2] + OC_RING + 14);
      it.x = k === 'l' ? -D : D; it.side = k; Rx = Math.max(Rx, D + OC_RING + 10);
      const cap = it.t !== 'file', name = it.t === 'grp' ? it.title : it.name;
      const extra = cap ? 12 + ocMeasure('n', String(it.t === 'dir' ? it.n.dirs.size + it.n.files.length : it.files.length)) : 0;
      it.lab = ocFit(name, it.t, half - D - OC_RING - 10 - 14 - extra);
      const p = ocSplit(name, it.t === 'file'); it.mono = (p.hd || name.slice(0, 2)).toLowerCase();
    }
  }
  for (const it of its) if (it.t === 'up') { it.x = -B * .25; it.y = -B - 30; it.side = 'u'; it.lab = '..'; }
  its.forEach((it, i) => { const m = ocGeom(it, i, 0, 1); it.g = ocPts.slice(0, 2 * m + 2); });                                       // still shapes for the mouse
  oc.Rx = Rx; return true;
}
// keep: the same level again, the selection stays; want: what to select on a new one
function ocLevel(keep, want) {
  const n = ocNode(oc.dir); if (!n && oc.dir) { oc.dir = dirOf(oc.dir); oc.gs = []; return ocLevel(false, want); }
  const was = keep && oc.items[oc.sel] ? oc.items[oc.sel].path + '\n' + oc.items[oc.sel].name : '', G = ocG();
  ocSize(); oc.midBox = ocMidSet(n); let its;
  // the chain: every file on its own, groups by extension, groups by alphabet (folders always stay single); the last is squeezed in
  const A = G ? [['plain']] : [['plain'], ['ext']];
  for (const k of [16, 12, 10, 8, 6, 5, 4, 3, 2]) A.push(['alpha', k]);
  for (let j = 0; j < A.length; j++) {
    const [how, k] = A[j]; its = ocItems(n, how, k); if (oc.dir || G) its.push({ t: 'up', name: '..', path: G ? oc.dir : dirOf(oc.dir) });
    oc.mode = how; if (ocPlace(its, j === A.length - 1)) break;
  }
  if (!keep) oc.mv = null;                                                                 // a move over the level that is gone
  if (!keep) oc.gr0 = ocLive() ? performance.now() / 1000 : -1;                             // a new level grows from the body (the scene's t is on this clock)
  for (const it of its) it.low = it.t === 'grp' ? it.files.map(p => base(p).toLowerCase()) : it.t === 'up' ? [] : [it.name.toLowerCase()];   // what the letters are looked for in
  oc.items = its; ocHits();
  oc.sel = want ? its.findIndex(want) : was ? its.findIndex(it => it.path + '\n' + it.name === was) : -1;
  if (oc.sel < 0 && cur && !want) oc.sel = its.findIndex(it => it.t === 'file' && it.path === cur.path);
  oc.sig = ocSig(); ocLabels(); oc.dirty = true; ocDraw();
}
function ocSize() { const r = $('oc').getBoundingClientRect(); oc.left = r.left; oc.top = r.top; oc.w = r.width; oc.h = r.height; oc.cx = r.width * .5; oc.cy = r.height * .45; oc.B = Math.max(46, Math.min(r.height * .11, r.width * .075)); }

// ---- labels: built once per level; the selection and the letters only switch classes ----
function ocSub(it) {
  if (it.t === 'up') return it.path ? it.path : (rootName || 'папка') + ' · корень';
  const full = it.t === 'grp' ? it.title : it.name, cut = it.lab !== full ? full : '';
  return it.t === 'file' ? [cut, it.st === 'M' ? 'изменён' : it.st === 'A' ? 'новый' : ''].filter(Boolean).join(' · ') : cut;
}
// the centre: name, path, the number of items; set before the rows are placed, so they keep off its box (returned, relative to the body)
function ocMidSet(n) {
  const G = ocG(), g = !!G, name = g ? G.title : oc.dir ? base(oc.dir) : rootName || 'папка';
  const path = g ? (rootName || '') + (oc.dir ? '/' + oc.dir : '') + '/' : oc.dir ? (rootName || '') + '/' + (dirOf(oc.dir) ? dirOf(oc.dir) + '/' : '') : 'корень проекта';
  const k = g ? G.files.length : n ? n.dirs.size + n.files.length : 0, y = oc.B + 46;
  const mid = $('ocMid'); mid.innerHTML = `<b>${esc(name)}</b><i>${esc(path)}</i><u>${k}</u>`;
  mid.style.left = oc.cx + 'px'; mid.style.top = oc.cy + y + 'px';
  const w = mid.offsetWidth / 2 + 8, h = mid.offsetHeight / 2 + 4; return [-w, y - h, w, y + h];
}
function ocLabels() {
  ocLabs.innerHTML = oc.items.map((it, i) => {
    const k = ocKind(it), pos = `left:${(oc.cx + it.x).toFixed(1)}px;top:${(oc.cy + it.y).toFixed(1)}px`;
    if (k === 'up') return `<div class="oc-lab up" data-i="${i}" style="${pos}">..</div>`;
    const p = ocSplit(it.lab, k === 'file'), n = k === 'dir' ? it.n.dirs.size + it.n.files.length : k === 'grp' ? it.files.length : -1;
    return `<div class="oc-lab ${k} ${it.side}${cur && k === 'file' && it.path === cur.path ? ' now' : ''}" data-i="${i}" style="${pos};--hc:${ocInk(ocHc(it))}">` +
      `<b class="oc-ring" data-m="${esc(it.mono)}"></b><span class="oc-nm">${esc(p.pre)}<span class="oc-hd">${esc(p.hd)}</span>${esc(p.rs)}` +
      `${p.ex ? `<span class="oc-ex">${esc(p.ex)}</span>` : ''}${n >= 0 ? `<small data-n="${n}"></small>` : ''}</span>${it.st ? '<i class="oc-dot"></i>' : ''}</div>`;
  }).join('') + '<div id="ocHov" hidden></div>';
  oc.labs = [...ocLabs.querySelectorAll('.oc-lab')]; oc.selL = null;
  $('ocQ').style.top = oc.cy + oc.midBox[3] + 14 + 'px';
  ocMark();
}
// does an item match the letters: decided once per letter and per level (it.hit), the pictures only read it
function ocHits() { const q = oc.q; for (const it of oc.items) it.hit = !!q && it.low.some(s => s.includes(q)); }
function ocLetters(q) { oc.q = q; ocHits(); }
const ocHit = it => it.hit;
const ocDim = it => !!oc.q && it.t !== 'up' && !ocHit(it);
// the selection: only the label it left and the one it came to, and the line under it
function ocSelMark() {
  const l = oc.labs[oc.sel] || null, hov = $('ocHov'), it = oc.items[oc.sel], sub = it ? ocSub(it) : '';
  if (l !== oc.selL) { if (oc.selL) oc.selL.classList.remove('sel'); if (l) l.classList.add('sel'); oc.selL = l; }
  if (hov) { hov.hidden = !sub; if (sub) { hov.textContent = sub; hov.style.left = l.style.left; hov.style.top = parseFloat(l.style.top) + 17 + 'px';
    hov.style.transform = it.side === 'l' ? 'translate(calc(-100% - 25px), 0)' : it.side === 'r' ? 'translate(25px, 0)' : 'translate(-50%, 0)'; } }
}
// the letters: every label dimmed or not, the line under the octopus
function ocMark() {
  oc.items.forEach((it, i) => { const l = oc.labs[i]; if (l) l.classList.toggle('dim', ocDim(it)); }); ocSelMark();
  oc.best = '';
  const any = oc.items.some(ocHit);
  if (oc.q && !any) {                                                                      // nothing here: the best file of the whole project, as Cmd+P would rank it
    const q = oc.q.trim().toLowerCase().replace(/\s+/g, ''); let b = -1;
    if (q) for (const p of fileList) { const r = rank(q, p); if (r > b) { b = r; oc.best = p; } }
  }
  $('ocQ').innerHTML = oc.q ? esc(oc.q) + (oc.best ? `<small>Enter → ${esc(oc.best)}</small>` : any ? '' : '<small>ничего не найдено</small>') : '';
}

// ---- the picture: the rays in batches (one fill per colour), the body over their roots from a cached image ----
const ocBuf = new Float64Array(34);
const OC_RAY = { dir: [14, 2.4, .45], grp: [7, 1.6, .3], up: [5, 1.4, .3], file: [5, 1, .2] };   // the width at the body and at the ring, the opacity
const ocEase = x => 1 - Math.pow(1 - Math.min(1, Math.max(0, x)), 3);
function ocBody(dpr) {                                                                     // the body: a soft light, a lit sphere, a ring; drawn once per size and colour
  const B = oc.B, C = oc.cols.dir, key = B + '|' + C + '|' + dpr; if (oc.body && oc.body.k === key) return oc.body.c;
  const E = B * 2.4, c = document.createElement('canvas'); c.width = c.height = Math.ceil(2 * E * dpr);
  const g = c.getContext('2d'); g.setTransform(dpr, 0, 0, dpr, E * dpr, E * dpr);
  g.globalAlpha = .6; g.drawImage(rdSprite(C), -E, -E, 2 * E, 2 * E); g.globalAlpha = 1;
  const s = g.createRadialGradient(0, 0, 0, 0, 0, B); const v = C.split(',').map(Number), hi = v.map(x => Math.round(255 - (255 - x) * .11)), lo = v.map(x => SC().light ? x : Math.round(x * .11));   // the lit centre and the dark rim, from the colour
  s.addColorStop(0, `rgba(${hi},.85)`); s.addColorStop(.14, `rgba(${C},.42)`); s.addColorStop(.55, `rgba(${C},.14)`); s.addColorStop(1, `rgba(${lo},${SC().light ? .3 : .9})`);
  g.fillStyle = s; g.beginPath(); g.arc(0, 0, B, 0, Math.PI * 2); g.fill();
  for (const [w, a] of [[8, .06], [4, .14], [1.6, .75]]) { g.strokeStyle = `rgba(${C},${a})`; g.lineWidth = w; g.beginPath(); g.arc(0, 0, B, 0, Math.PI * 2); g.stroke(); }
  oc.body = { k: key, c }; return c;
}
function ocDraw() {
  if (!oc.on) return;
  const t0 = performance.now(), live = ocLive(); if (!live) oc.gr0 = -1;
  const now = performance.now() / 1000; if (oc.gr0 >= 0 && now - oc.gr0 >= .5) oc.gr0 = -1;   // grown even if no frame came (a stalled loop)
  const t = still ? 0 : oc.t, gr = oc.gr0 < 0 ? 1 : ocEase((now - oc.gr0) / .5), lo = Math.round(gr * 20) / 20;
  if (oc.lo !== lo) { oc.lo = lo; ocLabs.style.opacity = lo; }                         // labels fade in with the growth: one style write per step
  const cv = ocCv, dpr = Math.min(2, devicePixelRatio || 1), S = Math.ceil(2 * oc.Rx), H = Math.ceil(oc.h), pw = Math.round(S * dpr), ph = Math.round(H * dpr);
  if (cv.width !== pw || cv.height !== ph) { cv.width = pw; cv.height = ph; cv.style.width = S + 'px'; cv.style.height = H + 'px'; }
  const left = oc.cx - S / 2; if (oc.cvL !== left) { oc.cvL = left; cv.style.left = left + 'px'; }
  const g = cv.getContext('2d'); g.setTransform(dpr, 0, 0, dpr, 0, 0); g.clearRect(0, 0, S, H); g.translate(S / 2, oc.cy);
  const fills = new Map(), add = k => { let p = fills.get(k); if (!p) fills.set(k, p = new Path2D()); return p; };
  oc.items.forEach((it, i) => {
    const m = ocGeom(it, i, t, gr), c = ocCol(it), on = i === oc.sel, dim = ocDim(it) ? .2 : 1, P = ocPts, Bf = ocBuf;
    const [w0, w1, a] = OC_RAY[it.t];
    const p = add(`rgba(${c},${(Math.min(.9, on ? a + .35 : a) * dim).toFixed(3)})`);
    for (let k = 0; k <= m; k++) {                                                         // a filled ray, wide at the body and thin at the ring
      const x = P[2 * k], y = P[2 * k + 1], b = 2 * (k < m ? k + 1 : m), e = 2 * (k ? k - 1 : 0);
      let dx = P[b] - P[e], dy = P[b + 1] - P[e + 1]; const w = (w0 + (w1 - w0) * k / m) / 2 / (Math.hypot(dx, dy) || 1); dx *= w; dy *= w;
      if (k) p.lineTo(x - dy, y + dx); else p.moveTo(x - dy, y + dx);
      Bf[2 * k] = x + dy; Bf[2 * k + 1] = y - dx;
    }
    for (let k = m; k >= 0; k--) p.lineTo(Bf[2 * k], Bf[2 * k + 1]);
    p.closePath();
  });
  for (const [k, p] of fills) { g.fillStyle = k; g.fill(p); }
  const E = oc.B * 2.4; g.drawImage(ocBody(dpr), -E, -E, 2 * E, 2 * E);
  oc.draws++; oc.dirty = false; oc.drawT = oc.t; oc.msS += performance.now() - t0; oc.msN++;
}
// from the scene's frame (stage.js): 15 pictures a second while swaying, every second frame while growing; closed = nothing
function ocTick(t) {
  if (!oc.on) return;
  oc.t = t; oc.odd = !oc.odd; oc.ticks++; ocFresh(); ocHover();
  if (!ocLive()) { if (oc.dirty) ocDraw(); return; }
  if (oc.gr0 >= 0) { if (t - oc.gr0 >= .5) { oc.gr0 = -1; ocDraw(); } else if (oc.odd) ocDraw(); return; }
  if (oc.dirty || t - oc.drawT >= 1 / 15 - .004) ocDraw();
}

// ---- open, close, move ----
function ocOpen() {
  if (toolStop(false, true)) return;                                                       // offline, away, under the session card
  palette(false); if (!$('peek').hidden) peekClose();
  oc.on = true; $('oc').hidden = false; oc.q = ''; oc.gs = []; oc.dir = cur ? dirOf(cur.path) : '';
  ocFonts(); ocStatus(); ocLevel(); $('ocIn').value = ''; $('ocIn').focus({ preventScroll: true });
  if (online && !away) treeLoad().then(() => { if (oc.on) ocRenew(); }).catch(() => {});
}
function ocClose(refocus) {
  if (!oc.on) return; oc.on = false; oc.lo = -1; $('oc').hidden = true; oc.q = ''; oc.items = []; oc.sel = -1; oc.mv = null; oc.labs = []; oc.selL = null;
  ocCv.width = ocCv.height = 0; ocLabs.innerHTML = '';                                 // the buffer is freed
  if (refocus && cur) ta.focus({ preventScroll: true });
}
function ocToggle() { if (oc.on) ocClose(true); else ocOpen(); }
function ocEsc() { if (oc.q) { ocLetters(''); ocMark(); ocDraw(); } else ocClose(true); }
function ocGo(dir, want) { oc.dir = dir; oc.gs = []; oc.q = ''; ocLevel(false, want); }
function ocUp() {                                                                         // what we came from is selected
  if (oc.gs.length) { const e = oc.gs.pop().title; oc.q = ''; ocLevel(false, it => it.t === 'grp' && it.title === e); }
  else if (oc.dir) { const from = oc.dir; ocGo(dirOf(from), it => it.t === 'dir' && it.path === from); }
}
function ocAct(it) {
  if (!it) return;
  if (it.t === 'up') return ocUp();
  if (it.t === 'dir') return ocGo(it.path);
  if (it.t === 'grp') { oc.gs.push({ title: it.title, files: it.files }); oc.q = ''; return ocLevel(); }
  ocClose(true); openFile(it.path);
}
function ocEnter() {
  if (!oc.q) return ocAct(oc.items[oc.sel]);
  const m = oc.items.find(ocHit);
  if (m && m.t === 'grp') { const p = m.files[m.low.findIndex(s => s.includes(oc.q))]; ocClose(true); return openFile(p); }
  if (m) return ocAct(m);
  if (oc.best) { const p = oc.best; ocClose(true); openFile(p); }
}
// the arrows: up/down along the side (from the top row up goes to «..»), left/right to the other side, to the row nearest in height
function ocNav(key) {
  const its = oc.items; if (!its.length) return;
  const ok = it => !oc.q || ocHit(it), c = its[oc.sel], up = its.findIndex(it => it.t === 'up');
  let best = -1, bd = Infinity;
  const pick = (f, d) => its.forEach((it, i) => { if (i !== oc.sel && ok(it) && f(it)) { const v = d(it); if (v < bd) { bd = v; best = i; } } });
  const first = s => pick(it => it.side === s, it => it.y);
  if (!c) { first(key === 'ArrowLeft' || key === 'ArrowUp' ? 'l' : 'r'); if (best < 0) pick(it => it.t !== 'up', it => it.y); }
  else if (key === 'ArrowUp' || key === 'ArrowDown') {
    const u = key === 'ArrowUp' ? -1 : 1;
    if (c.side === 'u') { if (u > 0) { first('l'); if (best < 0) first('r'); } }
    else { pick(it => it.side === c.side && (it.y - c.y) * u > 0, it => Math.abs(it.y - c.y)); if (best < 0 && u < 0 && up >= 0 && ok(its[up])) best = up; }
  } else {
    const s = key === 'ArrowLeft' ? 'l' : 'r';
    if (c.side === 'u') first(s); else if (c.side !== s) pick(it => it.side === s, it => Math.abs(it.y - c.y));
  }
  if (best >= 0) { oc.sel = best; ocSelMark(); ocDraw(); }
}
// the item under the mouse: its label, or near its ray; -1 on the body and on the empty background. x, y: from the centre
function ocAt(el, x, y) {
  const lab = el.closest && el.closest('.oc-lab'); if (lab && lab.isConnected) return +lab.dataset.i;
  if (Math.hypot(x, y) < oc.B) return -1;
  let best = -1, bd = 14 * 14;
  oc.items.forEach((it, i) => { for (let k = 0; k < it.g.length; k += 2) { const d = (it.g[k] - x) ** 2 + (it.g[k + 1] - y) ** 2; if (d < bd) { bd = d; best = i; } } });
  return best;
}
const ocX = e => e.clientX - oc.left - oc.cx, ocY = e => e.clientY - oc.top - oc.cy;
function ocHover() {                                                                       // the remembered move: from the frame, and before a key acts on the selection
  const m = oc.mv; if (!m) return; oc.mv = null;
  const i = ocAt(m.target, ocX(m), ocY(m)); if (i >= 0 && i !== oc.sel) { oc.sel = i; ocSelMark(); oc.dirty = true; }
}
$('oc').addEventListener('mousedown', e => { if (e.target !== $('ocIn')) e.preventDefault(); });   // the focus stays in the box: letters keep coming
$('oc').addEventListener('mousemove', e => {
  oc.mv = e; if (!running && !oc.raf) oc.raf = requestAnimationFrame(() => { oc.raf = 0; if (!oc.on) return; ocFresh(); ocHover(); if (oc.dirty) ocDraw(); });   // the scene stands: one frame of our own
});
$('oc').addEventListener('click', e => {
  const x = ocX(e), y = ocY(e), i = ocAt(e.target, x, y); if (i >= 0) return ocAct(oc.items[i]);
  if (Math.hypot(x, y) > oc.B) ocClose(true);                                              // the empty background closes, the body does nothing
});
// letters go to oc.q; spaces before the first letter are dropped; an IME composition is left alone until it ends
function ocType(el) {
  ocHover();
  let v = el.value.toLowerCase(); el.value = ''; if (!oc.q) v = v.replace(/^\s+/, ''); if (!v) return;
  ocLetters(oc.q + v); if (oc.items[oc.sel] && !ocHit(oc.items[oc.sel])) oc.sel = oc.items.findIndex(ocHit); ocMark(); ocDraw();
}
$('ocIn').addEventListener('input', e => { if (!e.isComposing) ocType(e.target); });
$('ocIn').addEventListener('compositionend', e => ocType(e.target));
$('ocIn').addEventListener('keydown', e => {
  if (e.isComposing || e.keyCode === 229) return;
  if (e.key === 'Tab') { e.preventDefault(); return; }                                    // Tab would take the focus away and close it
  ocFresh(); ocHover();
  if (e.metaKey || e.ctrlKey || e.altKey) return;                                          // the editor's chords (typing.js) close or keep it
  if (e.key.startsWith('Arrow')) ocNav(e.key);
  else if (e.key === 'Enter') ocEnter();
  else if (e.key === 'Backspace') { if (oc.q) { ocLetters(oc.q.slice(0, -1)); ocMark(); ocDraw(); } else ocUp(); }
  else if (e.key === 'Escape') ocEsc();
  else return;
  e.preventDefault();
});
// another window took the focus (the palette, Cmd+F, the terminal, git, the theme button): the octopus closes, without touching their files
$('ocIn').addEventListener('blur', () => setTimeout(() => { if (oc.on && document.hasFocus() && document.activeElement !== $('ocIn')) ocClose(false); }, 0));
// told once a frame at most; the opening itself is told too, with the size the level is already built for
new ResizeObserver(([e]) => { if (oc.on && (Math.abs(e.contentRect.width - oc.w) > .1 || Math.abs(e.contentRect.height - oc.h) > .1)) ocLevel(true); }).observe($('oc'));
