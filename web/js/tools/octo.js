'use strict';
// ---- the octopus: Cmd/Ctrl+O shows one folder in the centre and its contents as tentacles round it; Cmd/Ctrl+P (palette.js) stays as it is ----
// Data: `tree`/`fileList` of palette.js (asked again on every opening, by treeSeq), statuses from the radar's rd.chg (scene/radar.js).
// Folders are thick with suckers, files thin, «..» short and white in the upper left; a changed or new file glows at its tip.
// The picture is one canvas the size of the octopus, the labels are DOM placed once per level. Closed = no work: #oc hidden,
// the canvas 0×0, ocTick returns at once, no listener on window, no timer. Step 2 adds the motion in ocTick (t, gr), nothing else.
const oc = { on: false, dir: '', grp: null, items: [], sel: -1, q: '', best: '', R: 0, cx: 0, cy: 0, w: 0, h: 0, box: 0, ring: 1, chgRef: null, th: -1,
  cols: null, st: new Map(), dirN: new Map(), drawT: 0, dirty: false, gr0: 0, draws: 0 };
const OC_BODY = 46, OC_CUT = 24;                                                           // the body's radius; a longer name is cut in the middle
const ocMc = document.createElement('canvas').getContext('2d'), ocWid = new Map();        // label widths, measured once per text
const OC_FONT = { dir: '500 10px "Avenir Next", "Helvetica Neue", system-ui, sans-serif', file: '11px "JetBrains Mono", "SF Mono", ui-monospace, Menlo, Consolas, monospace', up: '500 13px "JetBrains Mono", "SF Mono", ui-monospace, Menlo, Consolas, monospace' };
const OC_LS = { dir: .26 * 10, file: .05 * 11, up: .2 * 13 };                              // letter spacing in px, as in octo.css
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
  $('oc').style.setProperty('--ocM', C.M); $('oc').style.setProperty('--ocA', C.A);
}
function ocFresh() { if (oc.on && (rd.chg !== oc.chgRef || themeI !== oc.th)) { ocStatus(); ocLevel(true); } }
function ocCol(it) {
  const C = oc.cols; return it.t === 'up' ? C.up : it.t === 'dir' ? (oc.dirN.get(it.path) ? C.chg : C.dir) : it.st ? C[it.st] : C.file;
}

// ---- one level: «..», folders, files (or groups by extension when one ring cannot hold the labels) ----
function ocItems(n, grouped) {
  const its = [], file = p => ({ t: 'file', name: base(p), path: p, st: oc.st.get(p) || '' });
  const files = n ? [...n.files].sort((a, b) => base(a).toLowerCase() < base(b).toLowerCase() ? -1 : 1) : [];
  if (oc.grp !== null) { for (const p of files) if (ocExt(p) === oc.grp) its.push(file(p)); return its; }
  if (n) for (const [name, d] of [...n.dirs].sort((a, b) => a[0].toLowerCase() < b[0].toLowerCase() ? -1 : 1)) its.push({ t: 'dir', name, path: d.path, n: d });
  if (!grouped) { for (const p of files) its.push(file(p)); return its; }
  const by = new Map(); for (const p of files) { const e = ocExt(p); if (!by.has(e)) by.set(e, []); by.get(e).push(p); }
  for (const [e, ps] of by) {
    if (ps.length < 2) { its.push(file(ps[0])); continue; }
    const st = ps.some(p => oc.st.get(p) === 'M') ? 'M' : ps.some(p => oc.st.get(p) === 'A') ? 'A' : '';
    its.push({ t: 'grp', name: (e ? '*.' + e : 'без расширения') + ' · ' + ps.length, ext: e, files: ps, path: oc.dir, st, glowOnly: true });
  }
  return its;
}
// the tentacle's curve; t and gr stay 0 and 1 in step 1, the root and the direction never move, the tip at most ±3 px
function ocGeom(it, i, t, gr) {
  const a = it.a, len = it.len * gr, ph = i * 1.7, wob = k => Math.sin(t * 1.1 / 3 + ph + k) * 26 * gr, ca = Math.cos(a), sa = Math.sin(a), nx = -sa, ny = ca;
  const p0 = [ca * 30, sa * 30], p1 = [ca * len * .35 + nx * wob(0), sa * len * .35 + ny * wob(0)];
  const p2 = [ca * len * .7 - nx * wob(1.3), sa * len * .7 - ny * wob(1.3)], k3 = Math.sin(t * 1.1 / 3 + ph + 2.4) * 3;
  const p3 = [ca * len + nx * k3, sa * len + ny * k3], pts = [];
  for (let k = 0; k <= 22; k++) { const s = k / 22, u = 1 - s; pts.push([u*u*u*p0[0] + 3*u*u*s*p1[0] + 3*u*s*s*p2[0] + s*s*s*p3[0], u*u*u*p0[1] + 3*u*u*s*p1[1] + 3*u*s*s*p2[1] + s*s*s*p3[1]]); }
  return { pts, tip: p3 };
}
// angles: from the top, clockwise; «..» takes the last slot (upper left) with half a step more room
function ocPlace(its) {
  const up = its[its.length - 1] && its[its.length - 1].t === 'up', n = its.length - (up ? 1 : 0), step = Math.PI * 2 / Math.max(1, n + (up ? 1.5 : 0));
  its.forEach((it, i) => {
    it.a = it.t === 'up' ? -Math.PI / 2 + step * (n + .75) : -Math.PI / 2 + step * (i + .5);
    it.len = oc.R * (it.t === 'up' ? .62 : it.t === 'dir' ? .92 : .78); it.tip = ocGeom(it, i, 0, 1).tip;
    const w = ocWidth(it), s = Math.sin(it.a), [x, y] = it.tip;                            // the label beyond the tip, on the outer side
    if (Math.abs(s) > .92) { it.side = 'c'; it.box = [x - w / 2, s > 0 ? y + 7 : y - 21, x + w / 2, s > 0 ? y + 21 : y - 7]; }
    else if (Math.cos(it.a) >= -.05) { it.side = 'r'; it.box = [x + 12, y - 7, x + 12 + w, y + 7]; }
    else { it.side = 'l'; it.box = [x - 12 - w, y - 7, x - 12, y + 7]; }
  });
  for (let i = 0; i < its.length; i++) for (let j = i + 1; j < its.length; j++) {
    const a = its[i].box, b = its[j].box; if (a[0] < b[2] && b[0] < a[2] && a[1] < b[3] && b[1] < a[3]) return false;
  }
  return true;
}
function ocLevel(keep) {
  const n = ocNode(oc.dir); if (!n && oc.dir) { oc.dir = dirOf(oc.dir); oc.grp = null; return ocLevel(); }
  const was = keep && oc.items[oc.sel] ? oc.items[oc.sel].path + '\n' + oc.items[oc.sel].name : '';
  ocSize(); let its;
  for (const grouped of oc.grp === null ? [false, true] : [false]) {                      // the chain: one ring, then groups by extension (step 2: two rings, alphabet)
    its = ocItems(n, grouped); if (oc.dir || oc.grp !== null) its.push({ t: 'up', name: '..', path: oc.grp !== null ? oc.dir : dirOf(oc.dir) });
    for (const it of its) it.lab = it.t === 'up' ? '..' : ocCut(it.name);
    if (ocPlace(its)) break;
  }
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
function ocLabels(n) {
  const L = $('ocLabs'), T = { c: 'translate(-50%,0)', r: '', l: 'translate(-100%,0)' };
  L.innerHTML = oc.items.map((it, i) => `<div class="oc-lab ${ocKind(it)}${it.st && it.t === 'file' ? ' ' + it.st : ''}${cur && it.t === 'file' && it.path === cur.path ? ' now' : ''}" data-i="${i}" style="left:${(oc.cx + (it.side === 'l' ? it.box[2] : it.side === 'c' ? (it.box[0] + it.box[2]) / 2 : it.box[0])).toFixed(1)}px;top:${(oc.cy + it.box[1]).toFixed(1)}px;transform:${T[it.side]}">${esc(it.lab)}</div>`).join('') + '<div id="ocHov" hidden></div>';
  const g = oc.grp !== null, name = g ? (oc.grp ? '*.' + oc.grp : 'без расширения') : oc.dir ? base(oc.dir) : rootName || 'папка';
  const path = g ? (rootName || '') + (oc.dir ? '/' + oc.dir : '') + '/' : oc.dir ? (rootName || '') + '/' + (dirOf(oc.dir) ? dirOf(oc.dir) + '/' : '') : 'корень проекта';
  const k = g ? oc.items.length - 1 : n ? n.dirs.size + n.files.length : 0, m = g ? oc.items.filter(it => it.st).length : oc.dirN.get(oc.dir) || 0;
  const mid = $('ocMid'); mid.innerHTML = `<b>${esc(name)}</b><i>${esc(path)}</i><u>${k} · изменено ${m}</u>`;
  mid.style.left = oc.cx + 'px'; mid.style.top = oc.cy + OC_BODY + 38 + 'px'; $('ocQ').style.top = oc.cy + oc.R + 48 + 'px';
  ocMark();
}
function ocHit(it) { const q = oc.q; return !!q && it.t !== 'up' && (it.t === 'grp' ? it.files.some(p => base(p).toLowerCase().includes(q)) : it.name.toLowerCase().includes(q)); }
const ocDim = it => !!oc.q && it.t !== 'up' && !ocHit(it);
function ocMark() {
  const labs = $('ocLabs').querySelectorAll('.oc-lab');
  oc.items.forEach((it, i) => { const l = labs[i]; if (l) { l.classList.toggle('sel', i === oc.sel); l.classList.toggle('dim', ocDim(it)); } });
  const hov = $('ocHov'), it = oc.items[oc.sel], sub = it ? ocSub(it) : '';
  if (hov) { hov.hidden = !sub; if (sub) { hov.textContent = sub; const l = labs[oc.sel]; hov.style.left = l.style.left; hov.style.top = parseFloat(l.style.top) + 16 + 'px'; hov.style.transform = l.style.transform; } }
  oc.best = '';
  if (oc.q && !oc.items.some(ocHit)) {                                                     // nothing here: the best file of the whole project, as Cmd+P would rank it
    const q = oc.q.trim().toLowerCase().replace(/\s+/g, ''); let b = -1;
    if (q) for (const p of fileList) { const r = rank(q, p); if (r > b) { b = r; oc.best = p; } }
  }
  $('ocQ').innerHTML = oc.q ? esc(oc.q) + (oc.best ? `<small>Enter → ${esc(oc.best)}</small>` : oc.items.some(ocHit) ? '' : '<small>ничего не найдено</small>') : '';
}

// ---- the picture: the body, tentacles in batches (one fill per colour), suckers in one stroke per colour, glows as sprites ----
function ocDraw() {
  if (!oc.on) return;
  const t = 0, gr = 1, cv = $('ocC'), dpr = Math.min(2, devicePixelRatio || 1), S = Math.ceil(2 * (oc.R + 16)), px = Math.round(S * dpr);
  if (cv.width !== px) { cv.width = cv.height = px; cv.style.width = cv.style.height = S + 'px'; }
  cv.style.left = oc.cx - S / 2 + 'px'; cv.style.top = oc.cy - S / 2 + 'px';
  const g = cv.getContext('2d'); g.setTransform(dpr, 0, 0, dpr, 0, 0); g.clearRect(0, 0, S, S); g.translate(S / 2, S / 2);
  const C = oc.cols, B = C.dir;
  g.globalAlpha = .75; g.drawImage(rdSprite(B), -OC_BODY * 2.4, -OC_BODY * 2.4, OC_BODY * 4.8, OC_BODY * 4.8); g.globalAlpha = 1;   // the body: a soft light and a ring
  for (const [w, a] of [[7, .06], [3.5, .14], [1.2, .55]]) { g.strokeStyle = `rgba(${B},${a})`; g.lineWidth = w; g.beginPath(); g.arc(0, 0, OC_BODY, 0, Math.PI * 2); g.stroke(); }
  const fills = new Map(), sucks = new Map(), glows = [], add = (m, k) => { let p = m.get(k); if (!p) m.set(k, p = new Path2D()); return p; };
  oc.items.forEach((it, i) => {
    const { pts, tip } = ocGeom(it, i, t, gr), c = ocCol(it), on = i === oc.sel, dim = ocDim(it) ? .2 : 1;
    const w0 = it.t === 'dir' ? 13 : it.t === 'grp' ? 9 : 7, p = add(fills, `rgba(${c},${((on ? .8 : .32) * dim).toFixed(3)})`), L = [], Rr = [];
    for (let k = 0; k < pts.length; k++) {                                                 // a filled limb, wide at the body and thin at the tip
      const [x, y] = pts[k], [x2, y2] = pts[Math.min(pts.length - 1, k + 1)], [x1, y1] = pts[Math.max(0, k - 1)];
      let dx = x2 - x1, dy = y2 - y1; const l = Math.hypot(dx, dy) || 1; dx /= l; dy /= l; const w = (w0 + (1.2 - w0) * k / (pts.length - 1)) / 2;
      L.push([x - dy * w, y + dx * w]); Rr.push([x + dy * w, y - dx * w]);
    }
    Rr.reverse(); p.moveTo(L[0][0], L[0][1]); for (const q of L) p.lineTo(q[0], q[1]); for (const q of Rr) p.lineTo(q[0], q[1]); p.closePath();
    if (it.t === 'dir') { const s = add(sucks, `rgba(${c},${(.8 * dim).toFixed(3)})`); for (let k = 3; k < pts.length - 3; k += 3) { const r = 2.2 * (1 - k / pts.length) + .8; s.moveTo(pts[k][0] + r, pts[k][1]); s.arc(pts[k][0], pts[k][1], r, 0, Math.PI * 2); } }
    if (it.st || on) glows.push([tip, c, on, !!it.st, dim]);
    if (cur && it.t === 'file' && it.path === cur.path) glows.push([tip, '255,255,255', false, false, dim, true]);
  });
  for (const [k, p] of fills) { g.fillStyle = k; g.fill(p); }
  g.lineWidth = 1; for (const [k, p] of sucks) { g.strokeStyle = k; g.stroke(p); }
  for (const [[x, y], c, on, st, dim, ring] of glows) {
    g.globalAlpha = dim;
    if (ring) { g.strokeStyle = 'rgba(255,255,255,.85)'; g.lineWidth = 1.2; g.beginPath(); g.arc(x, y, 7, 0, Math.PI * 2); g.stroke(); continue; }   // the file open now
    const r = on ? 16 : 11; g.drawImage(rdSprite(c), x - r, y - r, r * 2, r * 2);
    if (st) { g.fillStyle = `rgb(${c})`; g.beginPath(); g.arc(x, y, 3.2, 0, Math.PI * 2); g.fill(); }
  }
  g.globalAlpha = 1; oc.draws++; oc.dirty = false; oc.drawT = t;
}
function ocTick(t, dt) {                                                                    // from the scene's frame (stage.js); step 2 sways here
  if (!oc.on) return;
  ocFresh(); if (oc.dirty) ocDraw();
}

// ---- open, close, move ----
function ocOpen() {
  if (toolStop(false, true)) return;                                                       // offline, away, under the session card
  palette(false); if (!$('peek').hidden) peekClose();
  oc.on = true; $('oc').hidden = false; oc.q = ''; oc.grp = null; oc.dir = cur ? dirOf(cur.path) : '';
  ocStatus(); ocLevel(); $('ocIn').value = ''; $('ocIn').focus({ preventScroll: true });
  if (online && !away) { const my = ++treeSeq; call('tree').then(r => { if (my !== treeSeq) return; setFiles(r.files); if (oc.on) { ocStatus(); ocLevel(true); } }).catch(() => {}); }
}
function ocClose(refocus) {
  if (!oc.on) return; oc.on = false; $('oc').hidden = true; oc.q = ''; oc.items = []; oc.sel = -1;
  const cv = $('ocC'); cv.width = cv.height = 0; $('ocLabs').innerHTML = '';                 // the buffer is freed
  if (refocus && cur) ta.focus({ preventScroll: true });
}
function ocToggle() { if (oc.on) ocClose(true); else ocOpen(); }
function ocEsc() { if (oc.q) { oc.q = ''; ocMark(); ocDraw(); } else ocClose(true); }
function ocGo(dir) { oc.dir = dir; oc.grp = null; oc.q = ''; ocLevel(); }
function ocUp() {
  if (oc.grp !== null) { const e = oc.grp; oc.grp = null; oc.q = ''; ocLevel(); oc.sel = oc.items.findIndex(it => it.t === 'grp' && it.ext === e); }
  else if (oc.dir) { const from = oc.dir; ocGo(dirOf(from)); oc.sel = oc.items.findIndex(it => it.t === 'dir' && it.path === from); }
  else return;
  ocMark(); ocDraw();
}
function ocAct(it) {
  if (!it) return;
  if (it.t === 'up') return ocUp();
  if (it.t === 'dir') return ocGo(it.path);
  if (it.t === 'grp') { oc.grp = it.ext; oc.q = ''; return ocLevel(); }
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
  let i = oc.sel < 0 ? (d > 0 ? -1 : 0) : oc.sel;
  for (let k = 0; k < n; k++) { i = (i + d + n) % n; if (!oc.q || ocHit(oc.items[i])) { oc.sel = i; break; } }
  ocMark(); ocDraw();
}
// the tentacle under the mouse: by angle, between the body and a little beyond the tips; -1 on the body and outside
function ocAt(e) {
  const lab = e.target.closest && e.target.closest('.oc-lab'); if (lab) return +lab.dataset.i;
  const r = $('oc').getBoundingClientRect(), x = e.clientX - r.left - oc.cx, y = e.clientY - r.top - oc.cy, d = Math.hypot(x, y);
  if (d < OC_BODY || d > oc.R + 24 || !oc.items.length) return -1;
  const a = Math.atan2(y, x); let best = -1, bd = 9;
  oc.items.forEach((it, i) => { const da = Math.abs(Math.atan2(Math.sin(a - it.a), Math.cos(a - it.a))); if (da < bd) { bd = da; best = i; } });
  return best;
}
$('oc').addEventListener('mousedown', e => { if (e.target !== $('ocIn')) e.preventDefault(); });   // the focus stays in the box: letters keep coming
$('oc').addEventListener('mousemove', e => { ocFresh(); const i = ocAt(e); if (i >= 0 && i !== oc.sel) { oc.sel = i; ocMark(); ocDraw(); } });
$('oc').addEventListener('click', e => {
  const i = ocAt(e); if (i >= 0) return ocAct(oc.items[i]);
  const r = $('oc').getBoundingClientRect();
  if (Math.hypot(e.clientX - r.left - oc.cx, e.clientY - r.top - oc.cy) > oc.R + 24) ocClose(true);   // the empty background closes, the body does nothing
});
$('ocIn').addEventListener('input', e => { const v = e.target.value.toLowerCase(); e.target.value = ''; if (!v) return; oc.q += v; if (oc.items[oc.sel] && !ocHit(oc.items[oc.sel])) oc.sel = oc.items.findIndex(ocHit); ocMark(); ocDraw(); });
$('ocIn').addEventListener('keydown', e => {
  ocFresh();
  if (e.metaKey || e.ctrlKey || e.altKey) return;                                          // the editor's chords (typing.js) close or keep it
  if (e.key === 'ArrowRight' || e.key === 'ArrowDown') ocStep(1);
  else if (e.key === 'ArrowLeft' || e.key === 'ArrowUp') ocStep(-1);
  else if (e.key === 'Enter') ocEnter();
  else if (e.key === 'Backspace') { if (oc.q) { oc.q = oc.q.slice(0, -1); ocMark(); ocDraw(); } else ocUp(); }
  else if (e.key === 'Escape') ocEsc();
  else return;
  e.preventDefault();
});
// another window took the focus (the palette, Cmd+F, the terminal, git, the theme button): the octopus closes, without touching their files
$('ocIn').addEventListener('blur', () => setTimeout(() => { if (oc.on && document.hasFocus() && document.activeElement !== $('ocIn')) ocClose(false); }, 0));
new ResizeObserver(() => { if (oc.on) ocLevel(true); }).observe($('oc'));
