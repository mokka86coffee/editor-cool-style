'use strict';
// ---- the octopus: Cmd/Ctrl+O shows one folder in the centre and its contents as tentacles round it; Cmd/Ctrl+P (palette.js) stays as it is ----
// Data: `tree`/`fileList` of palette.js (asked again on every opening, by treeSeq), statuses from the radar's rd.chg (scene/radar.js).
// Folders are thick, files thin (clean tentacles, no rings on them), «..» short and white in the upper left; a changed or new file glows at its tip.
// The picture is one canvas the size of the octopus, the labels are DOM placed once per level. Closed = no work: #oc hidden,
// the canvas 0×0, ocTick returns at once, no listener on window, no timer.
// Motion: ocTick from the scene's frame (stage.js) sways the tentacles (bending, root and tip still) at 15 Hz and grows them for 0.5 s on
// every new level; while the scene's loop stands (reduced motion, the code over the whole window, a hidden tab) one still picture per event.
// gs: the groups entered (by extension, then by alphabet), the last is shown; mode: how the level was laid out (for the tests).
const oc = { on: false, dir: '', gs: [], items: [], sel: -1, q: '', best: '', R: 0, Rx: 0, cx: 0, cy: 0, w: 0, h: 0, mode: '', chgRef: null, th: -1,
  cols: null, st: new Map(), dirN: new Map(), t: 0, drawT: -1, dirty: false, gr0: -1, odd: false, draws: 0, ticks: 0, msS: 0, msN: 0 };
const OC_BODY = 54, OC_CUT = 24;                                                           // the body's radius; a longer name is cut in the middle
const ocG = () => oc.gs[oc.gs.length - 1] || null;
const ocLive = () => !still && vis && !gitOpen && !edFull && !document.hidden;           // the scene's loop runs: sway and grow
const ocMc = document.createElement('canvas').getContext('2d'), ocWid = new Map();        // label widths, measured once per text
const OC_FONT = { dir: '500 13px "Avenir Next", "Helvetica Neue", system-ui, sans-serif', file: '13px "JetBrains Mono", "SF Mono", ui-monospace, Menlo, Consolas, monospace', up: '600 18px "JetBrains Mono", "SF Mono", ui-monospace, Menlo, Consolas, monospace' };
const OC_LS = { dir: .24 * 13, file: .04 * 13, up: .2 * 18 };                             // letter spacing in px, as in octo.css
function ocKind(it) { return it.t === 'dir' ? 'dir' : it.t === 'up' ? 'up' : 'file'; }
function ocWidth(it) {
  const k = ocKind(it), s = k === 'dir' ? it.lab.toUpperCase() : it.lab, key = k + '\n' + s; let w = ocWid.get(key);
  if (w === undefined) { ocMc.font = OC_FONT[k]; w = ocMc.measureText(s).width + s.length * OC_LS[k]; ocWid.set(key, w); }
  return w + 6;                                                                            // a little air: the browser's font may be a pixel wider
}
const ocCut = s => s.length > OC_CUT ? s.slice(0, 11) + '…' + s.slice(-12) : s;
const ocExt = p => { const b = base(p), i = b.lastIndexOf('.'); return i > 0 ? b.slice(i + 1) : ''; };
function ocNode(dir) { let n = tree; for (const p of dir ? dir.split('/') : []) { if (!n) return null; n = n.dirs.get(p); } return n || null; }

// ---- statuses and colours: again only when the radar's list or the theme changed (an O(1) check) ----
function ocStatus() {
  oc.chgRef = rd.chg; oc.th = themeI; oc.st = new Map(); oc.dirN = new Map(); const have = new Set(fileList);
  for (const f of rd.chg) if ((f.st === 'M' || f.st === 'A') && have.has(f.path)) {   // deleted files are not in the tree, so not counted
    oc.st.set(f.path, f.st);
    for (let d = dirOf(f.path); ; d = dirOf(d)) { oc.dirN.set(d, (oc.dirN.get(d) || 0) + 1); if (!d) break; }
  }
  const cs = getComputedStyle($('oc')), C = rdColors(), rgb = (v, def) => { v = (v || '').trim() || def; if (/^#[0-9a-f]{6}$/i.test(v)) return rdRGB(v); const m = v.match(/[\d.]+/g); return m && m.length >= 3 ? m.slice(0, 3).join(',') : rdRGB(def); };
  oc.cols = { dir: rgb(cs.getPropertyValue('--lv1'), '#4fd1c5'), chg: rgb(cs.getPropertyValue('--lv2'), '#6aa8ff'), file: '159,179,196', M: rdRGB(C.M), A: rdRGB(C.A), up: '255,255,255' };
  $('oc').style.setProperty('--ocD', `rgb(${oc.cols.dir.split(',').map(v => Math.round(255 * .7 + v * .3)).join(',')})`);   // folder labels: 70 % white + 30 % the folder colour (19.12)
  $('oc').style.setProperty('--ocM', C.M); $('oc').style.setProperty('--ocA', C.A);
}
function ocFresh() { if (oc.on && (rd.chg !== oc.chgRef || themeI !== oc.th)) { ocStatus(); ocLevel(true); } }
function ocCol(it) {
  const C = oc.cols; return it.t === 'up' ? C.up : it.t === 'dir' ? (oc.dirN.get(it.path) ? C.chg : C.dir) : it.st ? C[it.st] : C.file;
}

// ---- one level: «..», folders, files; or groups by extension, or by alphabet, when the rings cannot hold the labels ----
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
// the tentacle's curve; t and gr stay 0 and 1 in step 1, the root and the direction never move, the tip at most ±3 px
function ocGeom(it, i, t, gr) {
  const r0 = OC_BODY * .6, a = it.a, len = r0 + (it.len - r0) * gr, ph = i * 1.7, amp = 24 * Math.min(1, it.len / 170) * gr;
  const wob = k => Math.sin(t * 1.1 / 3 + ph + k) * amp, ca = Math.cos(a), sa = Math.sin(a), nx = -sa, ny = ca;
  const p0 = [ca * r0, sa * r0], p1 = [ca * len * .35 + nx * wob(0), sa * len * .35 + ny * wob(0)];
  const p2 = [ca * len * .7 - nx * wob(1.3), sa * len * .7 - ny * wob(1.3)], k3 = Math.sin(t * 1.1 / 3 + ph + 2.4) * 3;
  const p3 = [ca * len + nx * k3, sa * len + ny * k3], pts = [];
  const N = it.t === 'dir' || it.t === 'grp' ? 16 : 10;                                  // thin limbs need fewer points
  for (let k = 0; k <= N; k++) { const s = k / N, u = 1 - s; pts.push([u*u*u*p0[0] + 3*u*u*s*p1[0] + 3*u*s*s*p2[0] + s*s*s*p3[0], u*u*u*p0[1] + 3*u*u*s*p1[1] + 3*u*s*s*p2[1] + s*s*s*p3[1]]); }
  return { pts, tip: p3 };
}
// angles: from the top, counter-clockwise (the alphabet goes down the left side, 19.12); «..» keeps its slot just left of the top, with half a step more room.
// tentacles are 20 % longer than the ring's radius gives, counted from the body's edge (19.12); the window limit (oc.R) is applied first.
// mode 0: one ring of short tentacles (as in the owner's picture), 1: one ring as long as the window allows, 2: two rings (1.0 and 0.62)
function ocPlace(its, mode) {
  const up = its[its.length - 1] && its[its.length - 1].t === 'up', n = its.length - (up ? 1 : 0), step = Math.PI * 2 / Math.max(1, n + (up ? 1.5 : 0));
  const L = mode ? oc.R : Math.min(oc.R, OC_BODY * 3.3); oc.Rx = 0;
  its.forEach((it, i) => {
    it.a = it.t === 'up' ? -Math.PI / 2 - step * .75 : -Math.PI / 2 - step * (i + .5 + (up ? 1.5 : 0));
    it.len = L * (mode === 2 && it.t !== 'up' && i % 2 ? .62 : 1) * (it.t === 'up' ? .62 : it.t === 'dir' ? .92 : .8);
    it.len = OC_BODY + Math.max(0, it.len - OC_BODY) * 1.2;
    it.tip = ocGeom(it, i, 0, 1).tip; oc.Rx = Math.max(oc.Rx, it.len);
  });
  // the label beyond the tip on the outer side; if it would cross one placed before (or the centre's text), under or over the tip
  const boxes = [oc.midBox || [0, 0, 0, 0]], free = b => !boxes.some(a => a[0] < b[2] && b[0] < a[2] && a[1] < b[3] && b[1] < a[3]);
  for (const it of its) {
    const w = ocWidth(it), s = Math.sin(it.a), co = Math.cos(it.a); let c;
    for (const d of [0, 22]) {                                                         // if nothing is free at the tip, a little further out
      const x = it.tip[0] + co * d, y = it.tip[1] + s * d, under = ['c', [x - w / 2, y + 9, x + w / 2, y + 25]], over = ['c', [x - w / 2, y - 25, x + w / 2, y - 9]];
      const r = ['r', [x + 13, y - 8, x + 13 + w, y + 8]], l = ['l', [x - 13 - w, y - 8, x - 13, y + 8]];
      c = [Math.abs(s) > .92 ? (s > 0 ? under : over) : co >= -.05 ? r : l, s > 0 ? under : over, s > 0 ? over : under, r, l].find(c => free(c[1]));
      if (c) break;
    }
    if (!c) return false;
    it.side = c[0]; it.box = c[1]; boxes.push(c[1]);
  }
  return true;
}
function ocLevel(keep) {
  const n = ocNode(oc.dir); if (!n && oc.dir) { oc.dir = dirOf(oc.dir); oc.gs = []; return ocLevel(); }
  const was = keep && oc.items[oc.sel] ? oc.items[oc.sel].path + '\n' + oc.items[oc.sel].name : '', G = ocG();
  ocSize(); oc.midBox = ocMidSet(n); let its;
  // the chain: one ring, groups by extension, two rings, groups by alphabet (folders always stay single tentacles)
  const A = G ? [['plain', 0], ['plain', 1], ['plain', 2]] : [['plain', 0], ['plain', 1], ['ext', 1], ['ext', 2]];
  for (const k of [16, 12, 10, 8, 6, 5, 4, 3, 2]) A.push(['alpha', 2, k]);
  for (const [how, mode, k] of A) {
    its = ocItems(n, how, k); if (oc.dir || G) its.push({ t: 'up', name: '..', path: G ? oc.dir : dirOf(oc.dir) });
    for (const it of its) it.lab = it.t === 'up' ? '..' : ocCut(it.name);
    oc.mode = how + mode; if (ocPlace(its, mode)) break;
  }
  if (!keep) oc.gr0 = ocLive() ? performance.now() / 1000 : -1;                             // a new level grows from the body (the scene's t is on this clock)
  oc.items = its;
  oc.sel = was ? its.findIndex(it => it.path + '\n' + it.name === was) : -1;
  if (oc.sel < 0 && cur) oc.sel = its.findIndex(it => it.t === 'file' && it.path === cur.path);
  ocLabels(n); oc.dirty = true; ocDraw();
}
function ocSize() { const r = $('oc').getBoundingClientRect(); oc.w = r.width; oc.h = r.height; oc.cx = r.width * .5; oc.cy = r.height * .42; oc.R = Math.min(r.width * .22, r.height * .23); }

// ---- labels: placed once per level; the selection, the letters and the hover line only switch classes ----
function ocSub(it) {
  if (it.t === 'up') return it.path ? it.path : (rootName || 'папка') + ' · корень';
  if (it.t === 'dir') { const k = it.n.dirs.size + it.n.files.length, m = oc.dirN.get(it.path) || 0; return k + ' внутри' + (m ? ' · изменено ' + m : ''); }
  if (it.t === 'grp') { const m = it.files.filter(p => oc.st.has(p)).length; return it.files.length + ' файлов' + (m ? ' · изменено ' + m : ''); }
  return (it.lab !== it.name ? it.name + (it.st ? ' · ' : '') : '') + (it.st === 'M' ? 'изменён' : it.st === 'A' ? 'новый' : '');
}
// the centre: name, path, «N · изменено M»; set before the labels are placed, so they keep off its box (returned, relative to the body)
function ocMidSet(n) {
  const G = ocG(), g = !!G, name = g ? G.title : oc.dir ? base(oc.dir) : rootName || 'папка';
  const path = g ? (rootName || '') + (oc.dir ? '/' + oc.dir : '') + '/' : oc.dir ? (rootName || '') + '/' + (dirOf(oc.dir) ? dirOf(oc.dir) + '/' : '') : 'корень проекта';
  const k = g ? G.files.length : n ? n.dirs.size + n.files.length : 0, m = g ? G.files.filter(p => oc.st.has(p)).length : oc.dirN.get(oc.dir) || 0;
  const mid = $('ocMid'); mid.innerHTML = `<b>${esc(name)}</b><i>${esc(path)}</i><u>${k} · изменено ${m}</u>`;
  mid.style.left = oc.cx + 'px'; mid.style.top = oc.cy + OC_BODY + 36 + 'px';
  const w = mid.offsetWidth / 2 + 8, h = mid.offsetHeight / 2 + 4; return [-w, OC_BODY + 36 - h, w, OC_BODY + 36 + h];
}
function ocLabels(n) {
  const L = $('ocLabs'), T = { c: 'translate(-50%,0)', r: '', l: 'translate(-100%,0)' };
  L.innerHTML = oc.items.map((it, i) => `<div class="oc-lab ${ocKind(it)}${it.st && it.t === 'file' ? ' ' + it.st : ''}${cur && it.t === 'file' && it.path === cur.path ? ' now' : ''}" data-i="${i}" style="left:${(oc.cx + (it.side === 'l' ? it.box[2] : it.side === 'c' ? (it.box[0] + it.box[2]) / 2 : it.box[0])).toFixed(1)}px;top:${(oc.cy + it.box[1]).toFixed(1)}px;transform:${T[it.side]}">${esc(it.lab)}</div>`).join('') + '<div id="ocHov" hidden></div>';
  $('ocQ').style.top = oc.cy + oc.Rx + 56 + 'px';
  ocMark();
}
function ocHit(it) { const q = oc.q; return !!q && it.t !== 'up' && (it.t === 'grp' ? it.files.some(p => base(p).toLowerCase().includes(q)) : it.name.toLowerCase().includes(q)); }
const ocDim = it => !!oc.q && it.t !== 'up' && !ocHit(it);
function ocMark() {
  const labs = $('ocLabs').querySelectorAll('.oc-lab');
  oc.items.forEach((it, i) => { const l = labs[i]; if (l) { l.classList.toggle('sel', i === oc.sel); l.classList.toggle('dim', ocDim(it)); } });
  const hov = $('ocHov'), it = oc.items[oc.sel], sub = it ? ocSub(it) : '';
  if (hov) { hov.hidden = !sub; if (sub) { hov.textContent = sub; const l = labs[oc.sel]; hov.style.left = l.style.left; hov.style.top = parseFloat(l.style.top) + 19 + 'px'; hov.style.transform = l.style.transform; } }
  oc.best = '';
  if (oc.q && !oc.items.some(ocHit)) {                                                     // nothing here: the best file of the whole project, as Cmd+P would rank it
    const q = oc.q.trim().toLowerCase().replace(/\s+/g, ''); let b = -1;
    if (q) for (const p of fileList) { const r = rank(q, p); if (r > b) { b = r; oc.best = p; } }
  }
  $('ocQ').innerHTML = oc.q ? esc(oc.q) + (oc.best ? `<small>Enter → ${esc(oc.best)}</small>` : oc.items.some(ocHit) ? '' : '<small>ничего не найдено</small>') : '';
}

// ---- the picture: the body, tentacles in batches (one fill per colour), glows as sprites ----
const ocBuf = new Float64Array(64);
const ocEase = x => 1 - Math.pow(1 - Math.min(1, Math.max(0, x)), 3);
function ocDraw() {
  if (!oc.on) return;
  const t0 = performance.now(), live = ocLive(); if (!live) oc.gr0 = -1;
  const now = performance.now() / 1000; if (oc.gr0 >= 0 && now - oc.gr0 >= .5) oc.gr0 = -1;   // grown even if no frame came (a stalled loop)
  const t = still ? 0 : oc.t, gr = oc.gr0 < 0 ? 1 : ocEase((now - oc.gr0) / .5), lo = Math.round(gr * 20) / 20;
  if (oc.lo !== lo) { oc.lo = lo; $('ocLabs').style.opacity = lo; }                         // labels fade in with the growth: one style write per step
  const cv = $('ocC'), dpr = Math.min(2, devicePixelRatio || 1), S = Math.ceil(2 * (oc.Rx + 34)), px = Math.round(S * dpr);
  if (cv.width !== px) { cv.width = cv.height = px; cv.style.width = cv.style.height = S + 'px'; }
  cv.style.left = oc.cx - S / 2 + 'px'; cv.style.top = oc.cy - S / 2 + 'px';
  const g = cv.getContext('2d'); g.setTransform(dpr, 0, 0, dpr, 0, 0); g.clearRect(0, 0, S, S); g.translate(S / 2, S / 2);
  const C = oc.cols, B = C.dir;
  g.globalAlpha = .75; g.drawImage(rdSprite(B), -OC_BODY * 2.4, -OC_BODY * 2.4, OC_BODY * 4.8, OC_BODY * 4.8); g.globalAlpha = 1;   // the body: a soft light and a ring
  for (const [w, a] of [[7, .06], [3.5, .14], [1.2, .55]]) { g.strokeStyle = `rgba(${B},${a})`; g.lineWidth = w; g.beginPath(); g.arc(0, 0, OC_BODY, 0, Math.PI * 2); g.stroke(); }
  const fills = new Map(), glows = [], add = (m, k) => { let p = m.get(k); if (!p) m.set(k, p = new Path2D()); return p; };
  oc.items.forEach((it, i) => {
    const { pts, tip } = ocGeom(it, i, t, gr), c = ocCol(it), on = i === oc.sel, dim = ocDim(it) ? .2 : 1;
    const w0 = it.t === 'dir' ? 17 : it.t === 'grp' ? 12 : it.t === 'up' ? 6 : 8;
    const limb = (p, w0, w1) => {                                                         // a filled limb, wide at the body and thin at the tip
      const m = pts.length - 1, B = ocBuf;
      for (let k = 0; k <= m; k++) {
        const a = pts[k], b = pts[k < m ? k + 1 : m], c = pts[k ? k - 1 : 0];
        let dx = b[0] - c[0], dy = b[1] - c[1]; const w = (w0 + (w1 - w0) * k / m) / 2 / (Math.hypot(dx, dy) || 1); dx *= w; dy *= w;
        if (k) p.lineTo(a[0] - dy, a[1] + dx); else p.moveTo(a[0] - dy, a[1] + dx);
        B[2 * k] = a[0] + dy; B[2 * k + 1] = a[1] - dx;
      }
      for (let k = m; k >= 0; k--) p.lineTo(B[2 * k], B[2 * k + 1]);
      p.closePath();
    };
    limb(add(fills, `rgba(${c},${((on ? .58 : .34) * dim).toFixed(3)})`), w0, 1.2);
    if (on) limb(add(fills, `rgba(${c},${(.1 * dim).toFixed(3)})`), w0 * 2.2, 6);          // the chosen one: a soft halo, not a solid fill
    if (it.st || on) glows.push([tip, c, on, !!it.st, dim]);
    if (cur && it.t === 'file' && it.path === cur.path) glows.push([tip, '255,255,255', false, false, dim, true]);
  });
  for (const [k, p] of fills) { g.fillStyle = k; g.fill(p); }
  for (const [[x, y], c, on, st, dim, ring] of glows) {
    g.globalAlpha = dim;
    if (ring) { g.strokeStyle = 'rgba(255,255,255,.85)'; g.lineWidth = 1.2; g.beginPath(); g.arc(x, y, 7, 0, Math.PI * 2); g.stroke(); continue; }   // the file open now
    const r = on ? 16 : 11; g.drawImage(rdSprite(c), x - r, y - r, r * 2, r * 2);
    if (st) { g.fillStyle = `rgb(${c})`; g.beginPath(); g.arc(x, y, 3.2, 0, Math.PI * 2); g.fill(); }
  }
  g.globalAlpha = 1; oc.draws++; oc.dirty = false; oc.drawT = oc.t; oc.msS += performance.now() - t0; oc.msN++;
}
// from the scene's frame (stage.js): 15 pictures a second while swaying, every second frame while growing; closed = nothing
function ocTick(t) {
  if (!oc.on) return;
  oc.t = t; oc.odd = !oc.odd; oc.ticks++; ocFresh();
  if (!ocLive()) { if (oc.dirty) ocDraw(); return; }
  if (oc.gr0 >= 0) { if (t - oc.gr0 >= .5) { oc.gr0 = -1; ocDraw(); } else if (oc.odd) ocDraw(); return; }
  if (oc.dirty || t - oc.drawT >= 1 / 15 - .004) ocDraw();
}

// ---- open, close, move ----
function ocOpen() {
  if (toolStop(false, true)) return;                                                       // offline, away, under the session card
  palette(false); if (!$('peek').hidden) peekClose();
  oc.on = true; $('oc').hidden = false; oc.q = ''; oc.gs = []; oc.dir = cur ? dirOf(cur.path) : '';
  ocStatus(); ocLevel(); $('ocIn').value = ''; $('ocIn').focus({ preventScroll: true });
  if (online && !away) { const my = ++treeSeq; call('tree').then(r => { if (my !== treeSeq) return; setFiles(r.files); if (oc.on) { ocStatus(); ocLevel(true); } }).catch(() => {}); }
}
function ocClose(refocus) {
  if (!oc.on) return; oc.on = false; oc.lo = -1; $('oc').hidden = true; oc.q = ''; oc.items = []; oc.sel = -1;
  const cv = $('ocC'); cv.width = cv.height = 0; $('ocLabs').innerHTML = '';                 // the buffer is freed
  if (refocus && cur) ta.focus({ preventScroll: true });
}
function ocToggle() { if (oc.on) ocClose(true); else ocOpen(); }
function ocEsc() { if (oc.q) { oc.q = ''; ocMark(); ocDraw(); } else ocClose(true); }
function ocGo(dir) { oc.dir = dir; oc.gs = []; oc.q = ''; ocLevel(); }
function ocUp() {
  if (oc.gs.length) { const e = oc.gs.pop().title; oc.q = ''; ocLevel(); oc.sel = oc.items.findIndex(it => it.t === 'grp' && it.title === e); }
  else if (oc.dir) { const from = oc.dir; ocGo(dirOf(from)); oc.sel = oc.items.findIndex(it => it.t === 'dir' && it.path === from); }
  else return;
  ocMark(); ocDraw();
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
  if (m && m.t === 'grp') { ocClose(true); return openFile(m.files.find(p => base(p).toLowerCase().includes(oc.q))); }
  if (m) return ocAct(m);
  if (oc.best) { const p = oc.best; ocClose(true); openFile(p); }
}
function ocStep(d) {
  const n = oc.items.length; if (!n) return;
  let i = oc.sel < 0 ? (d < 0 ? 1 : n - 2) : oc.sel;   // nothing chosen: right/down takes the first item, left/up the last, as before the turn
  for (let k = 0; k < n; k++) { i = (i + d + n) % n; if (!oc.q || ocHit(oc.items[i])) { oc.sel = i; break; } }
  ocMark(); ocDraw();
}
// the tentacle under the mouse: by angle, between the body and a little beyond the tips; -1 on the body and outside
function ocAt(e) {
  const lab = e.target.closest && e.target.closest('.oc-lab'); if (lab) return +lab.dataset.i;
  const r = $('oc').getBoundingClientRect(), x = e.clientX - r.left - oc.cx, y = e.clientY - r.top - oc.cy, d = Math.hypot(x, y);
  if (d < OC_BODY || d > oc.Rx + 24 || !oc.items.length) return -1;
  const a = Math.atan2(y, x); let best = -1, bd = 9;
  oc.items.forEach((it, i) => { const da = Math.abs(Math.atan2(Math.sin(a - it.a), Math.cos(a - it.a))); if (da < bd) { bd = da; best = i; } });
  return best;
}
$('oc').addEventListener('mousedown', e => { if (e.target !== $('ocIn')) e.preventDefault(); });   // the focus stays in the box: letters keep coming
$('oc').addEventListener('mousemove', e => { ocFresh(); const i = ocAt(e); if (i >= 0 && i !== oc.sel) { oc.sel = i; ocMark(); ocDraw(); } });
$('oc').addEventListener('click', e => {
  const i = ocAt(e); if (i >= 0) return ocAct(oc.items[i]);
  const r = $('oc').getBoundingClientRect();
  if (Math.hypot(e.clientX - r.left - oc.cx, e.clientY - r.top - oc.cy) > oc.Rx + 24) ocClose(true);   // the empty background closes, the body does nothing
});
// letters go to oc.q; spaces before the first letter are dropped; an IME composition is left alone until it ends
function ocType(el) {
  let v = el.value.toLowerCase(); el.value = ''; if (!oc.q) v = v.replace(/^\s+/, ''); if (!v) return;
  oc.q += v; if (oc.items[oc.sel] && !ocHit(oc.items[oc.sel])) oc.sel = oc.items.findIndex(ocHit); ocMark(); ocDraw();
}
$('ocIn').addEventListener('input', e => { if (!e.isComposing) ocType(e.target); });
$('ocIn').addEventListener('compositionend', e => ocType(e.target));
$('ocIn').addEventListener('keydown', e => {
  if (e.isComposing || e.keyCode === 229) return;
  ocFresh();
  if (e.metaKey || e.ctrlKey || e.altKey) return;                                          // the editor's chords (typing.js) close or keep it
  if (e.key === 'ArrowRight' || e.key === 'ArrowDown') ocStep(-1);   // the index runs counter-clockwise: right/down still go clockwise on screen
  else if (e.key === 'ArrowLeft' || e.key === 'ArrowUp') ocStep(1);
  else if (e.key === 'Enter') ocEnter();
  else if (e.key === 'Backspace') { if (oc.q) { oc.q = oc.q.slice(0, -1); ocMark(); ocDraw(); } else ocUp(); }
  else if (e.key === 'Escape') ocEsc();
  else return;
  e.preventDefault();
});
// another window took the focus (the palette, Cmd+F, the terminal, git, the theme button): the octopus closes, without touching their files
$('ocIn').addEventListener('blur', () => setTimeout(() => { if (oc.on && document.hasFocus() && document.activeElement !== $('ocIn')) ocClose(false); }, 0));
new ResizeObserver(() => { if (oc.on) ocLevel(true); }).observe($('oc'));
