'use strict';
// ---- project radar: the changed files of the opened folder, drawn around the beacon in place of a plain ring ----
// An arc is a folder, a light is a changed file (modified in the radar colour, new green, deleted red), farther out = deeper.
// Only changed files and the folders that hold them are drawn. Painted on events only: data, resize, theme; hover only draws its own layer.
const RADAR_FLAT = 15;                     // threshold: up to it every changed file is a light of its own in the folder tree; past it the radar shows
                                           // only its top folders as groups («folder · N files»), files spread inside their sectors (D135)
const RD_RINGS = 4;                        // at most this many rings; the files deeper than the last ring are lights of their own on it
const RD_LAB = 3;                          // this many labels, on the freshest files; the others are named on hover
const RD_OWN = { 'лёд': '#6fd6ff', 'кислота': '#9dff5a', 'уголь': '#ff5a5f', 'гроза': '#bcd4ff', 'янтарь': '#ffc94a', 'пурпур': '#d58cff' }, RD_DEF = '#ff9a3c', RD_NEW = '#7dffb0', RD_DEL = '#ff6b70';   // radar colour by theme, orange where the theme has none of its own
const RD_TINT = { 'гроза': 'hue-rotate(190deg) saturate(.4) brightness(1.15)' };   // a pale theme colour a hue turn of the orange ring cannot give
const rd = { chg: [], msg: '', hov: null, seq: 0, ms: 0, lay: null, th: -1, soon: 0, eh: -1, key: '', cols: null, pos: new Map(), chip: null, chipT: 0, bc: new Map(), labs: new Map(), tmp: null, hDrawn: false, hvI: 0, hvK: '' };
const rdC = document.createElement('canvas'), rdG = rdC.getContext('2d'), rdBox = document.createElement('div');
rdC.id = 'rdC'; rdC.className = 'off'; rdC.setAttribute('aria-hidden', 'true'); ringEl.before(rdC);
// hover never touches the base canvas: the hovered file's bright threads and light go on a layer of their own (rdHC), cleared when the pointer
// leaves; the pointer is caught by SVG targets over the lights and arcs (rdHit, enter/leave only, no move listener)
const rdHC = document.createElement('canvas'), rdHG = rdHC.getContext('2d'), rdHit = document.createElementNS('http://www.w3.org/2000/svg', 'svg');
rdHC.id = 'rdH'; rdHC.className = 'off'; rdHC.setAttribute('aria-hidden', 'true'); rdHit.id = 'rdHit'; rdHit.setAttribute('aria-hidden', 'true'); rdC.after(rdHC, rdHit);
rdBox.id = 'rd'; rdBox.innerHTML = '<div id="rdBc" aria-hidden="true"></div><div id="rdLabs" aria-hidden="true"></div><div id="rdPath" class="cap"></div><div id="rdChip" hidden></div>'; hero.appendChild(rdBox);
const RD_CALM = 'изменений нет';                                                    // a theme with its own object does not show it (own.css)
const rdBcEl = $('rdBc'), rdHv = [0, 1].map(() => { const e = document.createElement('i'); e.className = 'rd-hv'; rdBcEl.appendChild(e); return e; });   // the glowing ring of the hovered light, two by turns (rdRing)
const rdLabs = $('rdLabs'), rdPathEl = $('rdPath'), rdChipEl = $('rdChip');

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

// ---- layout: the whole opened folder as a tree with squeezed chains, at most RD_RINGS rings; or the flat view past RADAR_FLAT ----
function rdNode(name, path) { return { name, path, kids: new Map(), files: [], n: 0 }; }
function rdSqueeze(n) {                                                             // a folder whose only content is one folder becomes one arc "a/b/c"
  for (const [key, k0] of n.kids) {
    let k = k0, name = k.name; while (!k.files.length && k.kids.size === 1) { k = k.kids.values().next().value; name += '/' + k.name; }
    const k2 = Object.assign({}, k, { name }); n.kids.set(key, k2); rdSqueeze(k2);
  }
}
function rdAll(k) { const all = []; (function walk(n) { all.push(...n.files); for (const c of n.kids.values()) walk(c); })(k); return all.sort((p, q) => p.path < q.path ? -1 : 1); }
function rdOn() { return !narrow && W >= 860; }
function rdLayout() {
  const on = rdOn(); hero.classList.toggle('rd-on', on); rd.hov = null; rdChipHide();
  if (!on) { rd.lay = null; typeof ringName === 'function' && ringName(); rdPaint(); return; }
  const under = rd.chg, root = rdNode('', ''), files = [], folds = [];
  for (const f of under) {
    const parts = f.path.split('/'); let n = root; n.n++;
    for (let i = 0; i < parts.length - 1; i++) { let k = n.kids.get(parts[i]); if (!k) n.kids.set(parts[i], k = rdNode(parts[i], (n.path ? n.path + '/' : '') + parts[i])); k.n++; n = k; }
    n.files.push(f);
  }
  const flat = under.length > RADAR_FLAT, A0 = -Math.PI / 2 + .05, A1 = Math.PI * 1.5 - .05;
  let rings = 1;
  if (flat) {                                                                       // one ring of top folders; files of each at different lengths of the ray
    const per = (A1 - A0) / Math.max(1, root.n); let a = A0, i = 0;
    const spread = (list, a0) => list.forEach((f, j) => { files.push(Object.assign(f, { a: a0 + per * (j + .5), d: 0, ray: ((i++ * .618034) % 1) })); });
    spread(root.files, a); a += per * root.files.length;
    for (const k of root.kids.values()) {                                         // a group of one file is that file: no arc, no label
      const all = rdAll(k); if (k.n > 1) folds.push({ name: k.name, path: k.path, d: 1, a0: a + .014, a1: a + per * k.n - .014, n: k.n }); spread(all, a); a += per * k.n; }
  } else {
    rdSqueeze(root);
    (function place(n, a0, a1, d) {
      const per = (a1 - a0) / Math.max(1, n.n); let a = a0;
      for (const f of n.files) { files.push(Object.assign(f, { a: a + per / 2, d, ray: -1 })); rings = Math.max(rings, d); a += per; }
      for (const k of n.kids.values()) {
        folds.push({ name: k.name, path: k.path, d, a0: a + .014, a1: a + per * k.n - .014, n: k.n }); rings = Math.max(rings, d);
        if (d < RD_RINGS) place(k, a, a + per * k.n, d + 1);
        else rdAll(k).forEach((f, j) => files.push(Object.assign(f, { a: a + per * (j + .5), d, ray: -1 })));   // past the last ring: its files on it, one light each
        a += per * k.n;
      }
    })(root, A0, A1, 1);
  }
  rd.lay = { flat, files, folds, rings, list: files.slice().sort((p, q) => p.a - q.a) };
  rdGeo();
  const key = JSON.stringify([W, H, themeI, rd.lay.rIn, rd.lay.rOut, files.map(f => [f.path, f.st])]);   // the same files on the same rings, read again: the labels keep their places
  if (key !== rd.key) { rd.key = key; rd.pos.clear(); }
  rdPaint();
}
// the rings fit the beacon's own ring and a little past it, never past the edge of the scene
function rdGeo() {
  const L = rd.lay; if (!L) return;
  const S = SC(), rIn = RAD * (S.rdIn || .42), rOut = Math.max(S.rdIn ? rIn + RAD * .3 : RAD * .9, Math.min(RAD * 1.5, H - by - 16, by - 16, bx - 16, W - bx - 16)), step = (rOut - rIn) / (L.flat ? 1 : L.rings);
  Object.assign(L, { rIn, rOut, step }); typeof ringName === 'function' && ringName();   // the folder name on the ring moves outside the outer ring (scene/ringname.js)
  for (const fd of L.folds) fd.r = L.flat ? rIn + step * .12 : rIn + step * (fd.d - .55);
  for (const f of L.files) {
    const r = L.flat ? rIn + step * (.3 + .7 * f.ray) : rIn + step * f.d;
    f.x = bx + Math.cos(f.a) * r; f.y = by + Math.sin(f.a) * r;
  }
}

// ---- colours: the theme's own, else orange; new and deleted stay green and red ----
function rdColors() {
  const t = THEMES[themeI] || THEMES[0], own = SC().rdCol || RD_OWN[t[0]];
  hero.style.setProperty('--rdh', (own ? t[4] : 0) + 'deg'); hero.style.setProperty('--rdc', own || RD_DEF);
  hero.style.setProperty('--rds', RD_TINT[t[0]] || '');
  return { M: own || RD_DEF, A: RD_NEW, D: RD_DEL };
}
const rdLamps = C => SC().lamps || C;                                               // the lights themselves: in a light scene they are not inverted and have colours for a light ground
const rdRGB = h => [1, 3, 5].map(i => parseInt(h.slice(i, i + 2), 16)).join(',');
const rdSprites = new Map();                                                        // one soft light per colour, drawn once
function rdSprite(c) {
  let s = rdSprites.get(c); if (s) return s;
  s = document.createElement('canvas'); s.width = s.height = 64; const g = s.getContext('2d'), gr = g.createRadialGradient(32, 32, 0, 32, 32, 32);
  gr.addColorStop(0, 'rgba(255,255,255,1)'); gr.addColorStop(.18, `rgba(${c},.9)`); gr.addColorStop(.5, `rgba(${c},.2)`); gr.addColorStop(1, `rgba(${c},0)`);
  g.fillStyle = gr; g.fillRect(0, 0, 64, 64); rdSprites.set(c, s); return s;
}
function rdRng(seed) { let s = seed % 2147483647 || 7; return () => (s = (s * 16807) % 2147483647) / 2147483647; }
function rdHash(p) { let h = 7; for (let i = 0; i < p.length; i++) h = (h * 31 + p.charCodeAt(i)) % 2147483647; return h; }

// ---- painting: the base picture on data, size and theme only; hover is drawn over it by rdHoverPaint ----
// the bundle of threads to a file: n strands, the same for the base and the hover layer (seeded by the path)
function rdThreads(g, f, c, n, a) {
  const r = rdRng(rdHash(f.path)), dx = f.x - bx, dy = f.y - by, len = Math.hypot(dx, dy) || 1, nx = -dy / len, ny = dx / len;
  for (let i = 0; i < n; i++) {
    const s1 = (r() - .5) * len * .3, s2 = (r() - .5) * len * .16, e = (r() - .5) * 4;
    g.strokeStyle = `rgba(${i % 3 ? '210,224,255' : c},${a * (.5 + r())})`;
    g.beginPath(); g.moveTo(bx + (r() - .5) * 6, by + (r() - .5) * 6);
    g.bezierCurveTo(bx + dx * .3 + nx * s1, by + dy * .3 + ny * s1, bx + dx * .7 + nx * s2, by + dy * .7 + ny * s2, f.x + nx * e, f.y + ny * e); g.stroke();
  }
}
function rdArc(g, fd, hi, M) {
  g.shadowColor = `rgba(${M},.9)`; g.shadowBlur = hi ? 14 : 0; g.strokeStyle = hi ? `rgba(${M},.95)` : 'rgba(79,209,197,.32)'; g.lineWidth = hi ? 2 : 1;
  g.beginPath(); g.arc(bx, by, fd.r, fd.a0, fd.a1); g.stroke(); g.lineWidth = 1; g.beginPath();
  for (const a of [fd.a0, fd.a1]) { g.moveTo(bx + Math.cos(a) * (fd.r - 4), by + Math.sin(a) * (fd.r - 4)); g.lineTo(bx + Math.cos(a) * (fd.r + 4), by + Math.sin(a) * (fd.r + 4)); }
  g.stroke(); g.shadowBlur = 0;
}
function rdPaint() {
  const t0 = performance.now(), dpr = Math.min(devicePixelRatio || 1, 2), L = rd.lay, own = SC().own;   // own: an object of the theme in the middle, only the lights stand round it
  for (const cv of [rdC, rdHC]) if (cv.width !== Math.round(W * dpr) || cv.height !== Math.round(H * dpr)) { cv.width = Math.round(W * dpr); cv.height = Math.round(H * dpr); }
  const g = rdG; g.setTransform(dpr, 0, 0, dpr, 0, 0); g.clearRect(0, 0, W, H);
  rdLabs.textContent = ''; rd.tmp = null; rd.labs.clear(); rdHit.textContent = ''; rdBox.hidden = rdHit.hidden = !rdOn(); rdC.classList.toggle('off', !rdOn());   // no full-screen layer while nothing is on it (П1)
  if (!rdOn()) { rdHoverPaint(); return; }
  rdPathPaint(); const shown = rdLabels();
  const C = rd.cols = rdColors(), M = rdRGB(C.M), lamp = rdLamps(C), col = f => rdRGB(lamp[f.st]);
  if (L) {
    // folders: thin arcs with end ticks; the name shows only on hover, as the chip
    g.save(); g.globalCompositeOperation = inkMix();
    if (!own) for (const fd of L.folds) rdArc(g, fd, false, M);
    // threads from the beacon: a bundle to the labelled files, a single thread to the rest
    g.lineWidth = .8; g.strokeStyle = 'rgba(210,224,255,.1)'; g.beginPath();
    if (!own) for (const f of L.files) if (!shown.has(f)) { g.moveTo(bx, by); g.quadraticCurveTo((bx + f.x) / 2 + (f.y - by) * .08, (by + f.y) / 2 - (f.x - bx) * .08, f.x, f.y); }
    g.stroke();
    if (!own) for (const f of shown) rdThreads(g, f, col(f), 16, .15);
    // lights at the files, one each; a deleted one is a red dot
    if (SC().disc) { g.fillStyle = SC().disc; for (const f of L.files) { g.beginPath(); g.arc(f.x, f.y, shown.has(f) ? 11 : 7, 0, 6.2832); g.fill(); } }   // the sheets of «оригами» have the colours of the lights: a spot of its paper under each
    for (const f of L.files) { const R = shown.has(f) ? 18 : 11; g.drawImage(rdSprite(col(f)), f.x - R, f.y - R, R * 2, R * 2); }
    g.restore();
    // the pointer targets: an arc is a wide transparent stroke, a light a circle of 13 px over it (lights first under the pointer)
    const NS = 'http://www.w3.org/2000/svg', frag = document.createDocumentFragment(), mk = (tag, at, k, v) => { const e = document.createElementNS(NS, tag); for (const a in at) e.setAttribute(a, at[a]); e.setAttribute('class', 'rd-hit'); e[k] = v; frag.appendChild(e); };
    if (!own) for (const fd of L.folds) mk('path', { d: `M${bx + Math.cos(fd.a0) * fd.r} ${by + Math.sin(fd.a0) * fd.r}A${fd.r} ${fd.r} 0 ${fd.a1 - fd.a0 > Math.PI ? 1 : 0} 1 ${bx + Math.cos(fd.a1) * fd.r} ${by + Math.sin(fd.a1) * fd.r}`, fill: 'none', stroke: 'transparent', 'stroke-width': 16 }, 'rdFd', fd);
    for (const f of L.files) mk('circle', { cx: f.x, cy: f.y, r: 13, fill: 'transparent' }, 'rdF', f);
    rdHit.appendChild(frag);
  }
  rdBeacons(L);
  // the targets were rebuilt and a removed one sends no mouseout: the hover is what is under the pointer now (its last boundary crossing), or nothing
  if (rd.hov) rd.hov = rd.px == null ? null : rdTgt(document.elementFromPoint(rd.px, rd.py));
  rdHoverPaint();
  rd.ms = performance.now() - t0;
}
// the hover layer: the hovered file's bundle of bright threads and its big light, the arcs that hold it; for a hovered arc, the arc and its labelled files.
// One label gets the class .on; a hovered file without a label gets one for the time of the hover, where it fits without moving the others.
function rdHoverPaint() {
  const t0 = performance.now(), dpr = Math.min(devicePixelRatio || 1, 2), g = rdHG, L = rd.lay, hv = rd.hov, hf = hv && hv.f, hd = hv && hv.fold;
  g.setTransform(dpr, 0, 0, dpr, 0, 0); if (rd.hDrawn) { g.clearRect(0, 0, W, H); rd.hDrawn = false; rdHC.classList.add('off'); }
  for (const el of rdLabs.querySelectorAll('.rd-lab.on')) if (el.rdF !== hf) { el.classList.remove('on'); if (el !== rd.tmp) rdHint(el, false); }
  if (rd.tmp && rd.tmp.rdF !== hf) { rdTmpOut(rd.tmp); rd.tmp = null; }
  if (!L || !hv || !rdOn()) { rdRing(null); return; }
  const C = rd.cols || rdColors(), M = rdRGB(C.M), lamp = rdLamps(C), col = f => rdRGB(lamp[f.st]);
  g.save(); g.globalCompositeOperation = inkMix();
  const own = SC().own; if (!own) for (const fd of L.folds) if (hd === fd || (hf && hf.path.startsWith(fd.path + '/'))) rdArc(g, fd, true, M);
  if (!own) for (const f of hf ? [hf] : L.files.filter(f => rd.labs.has(f.path) && f.path.startsWith(hd.path + '/'))) rdThreads(g, f, col(f), 26, .34);
  if (hf) g.drawImage(rdSprite(col(hf)), hf.x - 26, hf.y - 26, 52, 52);
  g.restore(); rd.hDrawn = true; rdHC.classList.remove('off'); rdRing(hf, hf && col(hf));
  if (hf) {
    let el = rd.labs.get(hf.path) || rd.tmp;
    if (!el) {                                                                      // no label of its own: one for the hover, off the others
      el = rdLabEl(hf); rdHint(el, true); el.classList.add('tmp');   // it may lie over other lights: it takes no pointer (radar.css), so they stay reachable
      rdLabs.appendChild(el); rdLabFit(el, hero.getBoundingClientRect());
      const placed = [...rd.labs.values(), ...rdLabs.querySelectorAll('.rd-fl')].map(e => e.getBoundingClientRect());
      const put = pad => rdPlace(el, hf, el.offsetWidth, el.offsetHeight, rdBusy(pad), placed, hero.getBoundingClientRect(), null, true);
      if (put(RD_PAD) || put(0)) rd.tmp = el; else el.remove();                      // no place clear of the folder name: closer to it rather than no name at all
      el = rd.tmp;
    }
    if (el) { rdHint(el, true); el.classList.add('on'); }                            // the frame round it comes with the class (radar.css)
  }
  rd.ms = performance.now() - t0;
}
// the ring round the hovered light: the one of the last file fades where it stands, the other comes up at the new one (radar.css: transitions of
// opacity and transform only); the same light again (a repaint under a still pointer) leaves it as it is
function rdRing(f, c) {
  const k = f ? [f.x, f.y, c].join() : ''; if (k === rd.hvK) return; rd.hvK = k;
  rdHv[rd.hvI].classList.remove('on'); if (!f) return;
  const e = rdHv[rd.hvI ^= 1]; e.style.left = f.x + 'px'; e.style.top = f.y + 'px'; e.style.setProperty('--c', `rgb(${c})`); e.classList.add('on');
}
// the label of the hover fades and goes at the end of its own fade: no timer
function rdTmpOut(el) {
  const from = getComputedStyle(el).opacity;                                        // before the class goes: it may still be coming up (rdLabIn)
  el.classList.remove('tmp'); el.classList.add('out');
  if (matchMedia('(prefers-reduced-motion: reduce)').matches) el.remove(); else el.animate({ opacity: [from, 0] }, { duration: 160, fill: 'forwards' }).onfinish = () => el.remove();
}
// a small live beacon over the light of each modified file: DOM over the canvas, the motion is CSS only (transform/opacity of two pseudo-elements);
// an element lives while its file stays modified, so a repaint (resize, theme) does not restart it; each file has its own phase; at most RD_BC of them
const RD_BC = 60;
function rdBeacons(L) {
  const keep = new Set(), M = rd.cols ? rdRGB(rdLamps(rd.cols).M) : '';
  if (L) for (const f of L.files) {
    if (f.st !== 'M' || keep.size >= RD_BC) continue;
    let e = rd.bc.get(f.path);
    if (!e) { e = document.createElement('i'); e.className = 'rd-bc'; e.dataset.p = f.path; e.style.setProperty('--ph', -(rdHash(f.path) % 3200) / 1000 + 's'); rd.bc.set(f.path, e); rdBcEl.appendChild(e); }
    e.style.left = f.x + 'px'; e.style.top = f.y + 'px'; keep.add(f.path);
  }
  for (const [p, e] of rd.bc) if (!keep.has(p)) { e.remove(); rd.bc.delete(p); }
  if (M) rdBcEl.style.setProperty('--c', `rgb(${M})`);
}

// ---- the labels, the name over the folder path and the count: the RD_LAB freshest files (by their time on disk), as long as they fit; one that would touch a caption, a button,
// another label or another file's light is dropped (a label over a light would take its hover and click); hover does not move them ----
// a file keeps the side and the step it had last time while that place is free, so a label does not jump on a repaint.
// The labels stay off the places kept for the code field, the tabs and the caption (sceneHold, stage.js), whatever file is open, and do not look at the windows that open over them (RD_OVER): D356.
// The bottom row is taken by its items: its own box is wide and tall (the coins stand upright) and mostly empty
const RD_BUSY = ['.ed', '#side', '.nav', '#tag', '#gitBtn', '#cmBtn', '#rqBtn', '#strip > *','#term', '.ghost', '#pos', '#rdPath', '#peek', '.pal-in', '#df', '#rv', '#cm', '#rq', '#wPop', '#ses', '#gitView'];
const RD_TRY = 40, RD_MISS = 12;                                                    // at most this many files are tried per paint; this many misses in a row end the search
const RD_NAME = ['#tag', '#gitBtn', '#cmBtn', '#rqBtn'], RD_PAD = 20;                         // a label keeps this much more off the folder name and its buttons (24 px with rdPlace's own 4), so the two do not read as one column
const RD_OVER = ['#peek', '.pal-in', '#df', '#rv', '#cm', '#rq', '#wPop', '#ses', '#gitView'];
function rdBusy(pad = 0, hold = null) {                                             // hold: for the labels that stay; without it the boxes of the moment (the hover label, the chip)
  const out = [], add = (s, r) => out.push(pad && RD_NAME.includes(s) ? { left: r.left - pad, top: r.top - pad, right: r.right + pad, bottom: r.bottom + pad } : r);
  for (const s of RD_BUSY) if (hold && hold[s]) add(s, hold[s]); else if (!hold || !RD_OVER.includes(s)) for (const e of document.querySelectorAll(s)) {
    if (e.hidden || e.closest('[hidden]')) continue; const r = e.getBoundingClientRect(); if (r.width < 1 || r.height < 1 || getComputedStyle(e).visibility === 'hidden') continue;
    add(s, r);
  }
  if (typeof ringNameBoxes === 'function') out.push(...ringNameBoxes());          // the letters of the folder name on the ring (scene/ringname.js)
  return out;
}
const rdHit2 = (a, b, m) => a.left < b.right + m && b.left < a.right + m && a.top < b.bottom + m && b.top < a.bottom + m;
function rdLabEl(f) {
  const el = document.createElement('div'), dir = f.path.includes('/') ? f.path.slice(0, f.path.lastIndexOf('/')) : './', name = f.path.split('/').pop();
  const num = f.st === 'D' ? (f.del > 0 ? '−' + f.del : '') : [f.add > 0 ? '+' + f.add : '', f.del > 0 ? '−' + f.del : ''].filter(Boolean).join(' ');
  el.className = 'rd-lab ' + f.st; el.rdF = f; el.style.setProperty('--c', 'rgb(' + rdRGB((rd.cols || rdColors())[f.st]) + ')');   // the state is told by the colour of the strip and the count
  const u = document.createElement('u'), b = document.createElement('b'), i = document.createElement('i');
  u.textContent = el.rdN = num; b.textContent = name; i.textContent = dir; el.append(u, b, i); return el;
}
// a deleted file's plate says «Alt+G» while hovered: the label is measured and placed with it, so the wider plate has its room; at rest only the count
function rdHint(el, on) { if (el.rdF.st === 'D') el.children[0].textContent = on ? (el.rdN && el.rdN + ' · ') + 'Alt+G' : el.rdN; }
const rdNumW = el => { const w = el.children[0].offsetWidth; return w ? w + 8 : 0; };   // the count stands after the folder path, 8 px off it (radar.css)
// the name is never cut: what the free scene on the label's wider side cannot hold first loses letter-spacing, then (down to a floor) font size;
// only the folder path gives way, from its start, so the nearest folders stay
function rdLabFit(el, hr) {
  const f = el.rdF, b = el.children[1], i = el.children[2], avail = Math.max(hr.width - 4 - (f.x + 14), f.x - 14 - 4) - 25, line = avail - rdNumW(el);   // 25: the plate's sides and edges
  if (b.offsetWidth > avail) { b.style.letterSpacing = '0'; if (b.offsetWidth > avail) b.style.fontSize = Math.max(9, 15 * avail / b.offsetWidth - .1) + 'px'; }
  if (i.offsetWidth > line) { const full = i.textContent; let t = full; while (t.length > 1 && i.offsetWidth > line) { t = t.slice(1); i.textContent = '…' + t; } }
}
// a label with no place in full gives way rather than be dropped (D136: long folder paths made every label too wide, none was shown):
// step 1 cuts its folder line to the name's width, keeping the nearest folders; step 2 leaves the name alone, without the folder line
function rdLabCut(el, step) {
  const b = el.children[1], i = el.children[2]; if (!i) return;
  if (step > 1) { i.remove(); return; }
  const max = Math.max(b.offsetWidth, 180) - rdNumW(el), full = i.textContent.replace(/^…/, ''); if (i.offsetWidth <= max) return;
  let n = Math.max(1, Math.floor(full.length * max / i.offsetWidth) - 1); i.textContent = '…' + full.slice(-n);
  while (n > 1 && i.offsetWidth > max) { n--; i.textContent = '…' + full.slice(-n); }
}
// a free place beside the light: the last one first, then outward, then the other side, a few steps up and down on each; the box is set, or null; overLights: it may cover other lights (the hover label).
// With every near place taken, the label of a file goes further off its light (RD_FAR, the closest first) rather than be dropped: the code field at 70 % ends at the height
// of the lights and pushes the folder name along the ring right beside one of them (D336). A place is [side, step up or down, gap to the light]
const RD_GAP = 14, RD_FAR = [RD_GAP, 40, 66, 96, 124].flatMap(d => [0, 1, 2, 3, 4, 5, 6, 7, 8].flatMap(k => d === RD_GAP && k < 4 ? [] : k ? [[-k, d], [k, d]] : [[0, d]])).sort((p, q) => Math.hypot(p[0] * 28, p[1]) - Math.hypot(q[0] * 28, q[1]));
function rdPlace(el, f, w, h, busy, placed, hr, last, overLights) {
  const L = rd.lay, right = Math.cos(f.a) >= -.05, tries = [];
  if (last) tries.push(last);
  for (const side of [right, !right]) for (const k of [0, -1, 1, -2, 2, -3, 3]) tries.push([side, k, RD_GAP]);
  if (f.path) for (const [k, d] of RD_FAR) tries.push([right, k, d], [!right, k, d]);   // a group has other points of its arc to try (rdFoldLabels)
  for (const [side, k, d] of tries) {
    const x0 = side ? f.x + d : f.x - d - w, top = f.y - h / 2 + k * h * .55;
    const r = { left: hr.left + x0, top: hr.top + top, right: hr.left + x0 + w, bottom: hr.top + top + h };
    if (r.left < hr.left + 4 || r.right > hr.right - 4 || r.top < hr.top + 4 || r.bottom > hr.bottom - 4) continue;
    if (busy.some(q => rdHit2(r, q, 4)) || placed.some(q => rdHit2(r, q, 3))) continue;
    if (!overLights && L.files.some(o => o !== f && o.x > x0 - 10 && o.x < x0 + w + 10 && o.y > top - 10 && o.y < top + h + 10)) continue;
    const grow = !side && f.st === 'D';                                           // it widens on hover (rdHint): held by the edge at its light, it grows away from it
    el.style.left = grow ? 'auto' : x0 + 'px'; el.style.right = grow ? hr.width - x0 - w + 'px' : ''; el.style.top = top + 'px'; return [r, side, k, d];
  }
  return null;
}
// the label of a group (the flat view, past RADAR_FLAT): the folder name and how many files, outside the outer ring at its sector, off the beacon
function rdNum(n) { const t = n % 100 > 10 && n % 100 < 20 ? 5 : n % 10; return n + (t === 1 ? ' файл' : t > 1 && t < 5 ? ' файла' : ' файлов'); }
function rdFoldLabels(busy, placed, hr) {
  const L = rd.lay, els = [];
  for (const fd of L.folds) {
    const el = document.createElement('div'), b = document.createElement('b'), i = document.createElement('i');
    el.className = 'rd-fl'; el.rdFd = fd; b.textContent = fd.name + '/'; i.textContent = rdNum(fd.n); el.append(b, i); els.push(el);
  }
  rdLabs.append(...els); const size = els.map(el => [el.offsetWidth, el.offsetHeight]);
  for (const [n, el] of els.entries()) {
    const fd = el.rdFd, [w, h] = size[n]; let ok = null;
    for (const t of [.5, .3, .7, .15, .85]) for (const k of [10, 24]) {               // along the sector from its middle, just past the outer ring
      if (ok) break; const m = fd.a0 + (fd.a1 - fd.a0) * t;
      ok = rdPlace(el, { x: bx + Math.cos(m) * (L.rOut + k), y: by + Math.sin(m) * (L.rOut + k), a: m }, w, h, busy, placed, hr, null);
    }
    if (ok) placed.push(ok[0]); else el.remove();
  }
}
function rdLabels() {
  const L = rd.lay, shown = new Set(); if (!L || !L.files.length) return shown;
  const busy = rdBusy(RD_PAD, sceneHold()), placed = [], hr = hero.getBoundingClientRect(), frag = document.createDocumentFragment(), els = []; let miss = 0;
  if (L.flat) rdFoldLabels(busy, placed, hr);
  const fresh = L.list.slice().sort((p, q) => q.mt - p.mt);                        // the freshest first; same time: the list order
  fresh.unshift(...fresh.splice(0, RD_LAB).sort((p, q) => rd.pos.has(q.path) - rd.pos.has(p.path)));   // of those to be named, the ones already standing keep their places: a save changes the order only
  for (const f of fresh.slice(0, RD_TRY)) { const el = rdLabEl(f); rdHint(el, true); frag.appendChild(el); els.push(el); }   // all the candidates go in at once and are measured in one pass
  rdLabs.appendChild(frag);
  for (const el of els) rdLabFit(el, hr);
  const size = els.map(el => [el.offsetWidth, el.offsetHeight]);
  for (const [n, el] of els.entries()) {
    const f = el.rdF, [w, h] = size[n];
    if (miss >= RD_MISS || shown.size >= RD_LAB) { el.remove(); continue; }
    let ok = rdPlace(el, f, w, h, busy, placed, hr, rd.pos.get(f.path));
    for (let s = 1; !ok && s <= 2; s++) { rdLabCut(el, s); ok = rdPlace(el, f, el.offsetWidth, el.offsetHeight, busy, placed, hr, rd.pos.get(f.path)); }
    if (!ok) { el.remove(); miss++; continue; }
    miss = 0; placed.push(ok[0]); rd.pos.set(f.path, ok.slice(1)); rd.labs.set(f.path, el); shown.add(f);
  }
  for (const el of rd.labs.values()) rdHint(el, false);
  return shown;
}

// ---- the quiet line under the beacon (not a git folder, no changes) ----
function rdPathPaint() { rdPathEl.textContent = rd.msg; rdPathEl.hidden = !rd.msg; rdPathEl.classList.toggle('calm', rd.msg === RD_CALM); rdPathEl.style.left = bx + 'px'; rdPathEl.style.top = by + 26 + 'px'; }

// ---- the folder chip: an arc under the pointer shows its path beside it with a spark; it stays 5 s after the pointer leaves, a click on it opens the palette there ----
function rdChipHide() { clearTimeout(rd.chipT); rd.chipT = 0; rd.chip = null; rdChipEl.hidden = true; }
function rdChipLater() { clearTimeout(rd.chipT); rd.chipT = setTimeout(rdChipHide, 5000); }
function rdChipShow(fd) {
  clearTimeout(rd.chipT); rd.chipT = 0;
  if (rd.chip === fd && !rdChipEl.hidden) return;
  rd.chip = fd; rdChipEl.textContent = fd.path + '/'; rdChipEl.hidden = false;
  rdChipEl.classList.remove('spark'); void rdChipEl.offsetWidth; rdChipEl.classList.add('spark');
  const w = rdChipEl.offsetWidth, h = rdChipEl.offsetHeight, hr = hero.getBoundingClientRect(), busy = rdBusy();
  for (const e of rdLabs.children) if (!e.classList.contains('out')) busy.push(e.getBoundingClientRect());
  let ok = null;
  for (const t of [.5, .3, .7, .15, .85]) {                                          // along the arc from its middle, just outside it; a few steps up and down at each point
    const m = fd.a0 + (fd.a1 - fd.a0) * t, px = bx + Math.cos(m) * (fd.r + 10), py = by + Math.sin(m) * (fd.r + 10), x0 = Math.cos(m) >= 0 ? px : px - w;
    for (const k of [0, -1, 1, -2, 2]) {
      const top = py - h / 2 + k * h, r = { left: hr.left + x0, top: hr.top + top, right: hr.left + x0 + w, bottom: hr.top + top + h };
      if (r.left < hr.left + 4 || r.right > hr.right - 4 || r.top < hr.top + 4 || r.bottom > hr.bottom - 4 || busy.some(q => rdHit2(r, q, 3))) continue;
      ok = [x0, top]; break;
    }
    if (ok) break;
  }
  if (!ok) { rdChipEl.hidden = true; rd.chip = null; return; }                       // no free place beside the arc: no path rather than a path over the code or a caption
  rdChipEl.style.left = ok[0] + 'px'; rdChipEl.style.top = ok[1] + 'px';
}
rdChipEl.addEventListener('mouseenter', () => { clearTimeout(rd.chipT); rd.chipT = 0; });
rdChipEl.addEventListener('mouseleave', rdChipLater);
rdChipEl.addEventListener('click', () => { if (rd.chip) rdFolder(rd.chip); });

// ---- hover, click ----
function rdHover(h) {
  const same = h === rd.hov || (h && rd.hov && h.f === rd.hov.f && h.fold === rd.hov.fold);
  if (!same) { rd.hov = h; rdHoverPaint(); }
  if (h && h.fold) rdChipShow(h.fold); else if (rd.chip && !rd.chipT && !rdChipEl.matches(':hover')) rdChipLater();   // after the paint: the path keeps off the fresh labels
}
function rdShow(path) { for (let d = path; d; d = dirOf(d)) expanded.add(d); }       // the folder becomes the open branch of the palette's tree (Cmd/Ctrl+P), as a walk down to it does
function rdPick(f) {                                                                // a file opens in the code; its folder is the palette's, without opening the palette
  if (f.st === 'D') { flash('удалён · Alt+G'); return; }
  rdShow(dirOf(f.path)); openFile(f.path);
}
function rdFolder(fd) {                                                             // a folder: the palette opens on it, its row selected, the search starting from there
  rdChipHide(); rdShow(fd.path); palette('tree');
  if ($('pal').hidden) return; const i = palHits.findIndex(r => r.t === 'dir' && r.path === fd.path); if (i >= 0) { palSel = i; palPaint(); }
}
// a light, an arc (the SVG targets) and a label are hit targets of their file or folder: entering one hovers it, leaving to nothing of the radar ends the hover
document.addEventListener('mouseover', e => { rd.px = e.clientX; rd.py = e.clientY; }, { capture: true, passive: true });   // boundary crossings only, for rdPaint
const rdTgt = t => { const e = t && t.closest && t.closest('.rd-lab, .rd-fl, .rd-hit'); return !e ? null : e.rdF ? { f: e.rdF } : e.rdFd ? { fold: e.rdFd } : null; };
for (const box of [rdHit, rdLabs]) {
  box.addEventListener('mouseover', e => { const h = rdTgt(e.target); if (h) rdHover(h); });
  box.addEventListener('mouseout', e => { if (rdTgt(e.target) && !rdTgt(e.relatedTarget)) rdHover(null); });
  box.addEventListener('click', e => { const h = rdTgt(e.target); if (!h) return; if (h.f) rdPick(h.f); else rdFolder(h.fold); });
}
// a new theme sets --hot on <html>, a new height of the code field --edh: the labels stand off its full height (the folder name first: they keep off its letters). Opening or closing a file repaints nothing
new MutationObserver(() => { if (rd.lay && (rd.th !== themeI || rd.eh !== edHi)) { rd.th = themeI; rd.eh = edHi; ringName(); rdPaint(); } }).observe(document.documentElement, { attributes: true, attributeFilter: ['style'] });
