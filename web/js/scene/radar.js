'use strict';
// ---- project radar: the changed files of the opened folder, drawn around the beacon in place of a plain ring ----
// An arc is a folder, a light is a changed file (modified in the radar colour, new green, deleted red), farther out = deeper.
// Only changed files and the folders that hold them are drawn. Painted on events only: data, hover, focus, resize, theme.
const RADAR_FLAT = 15;                     // threshold: with more changed files the radar shows only its top folders, files spread inside their sectors
const RD_RINGS = 4;                        // at most this many rings; a folder on the last ring carries one light with the count of what is inside
const RD_OWN = { 'лёд': '#6fd6ff', 'янтарь': '#ffc94a', 'пурпур': '#d58cff' }, RD_DEF = '#ff9a3c', RD_NEW = '#7dffb0', RD_DEL = '#ff6b70';   // radar colour by theme, orange where the theme has none of its own
const RD_WORD = { M: 'изменён', A: 'новый', D: 'удалён' };
const rd = { chg: [], msg: '', hov: null, focus: false, seq: 0, ms: 0, lay: null, th: -1, soon: 0, raf: 0, mx: -1, my: 0, cols: null };
const rdC = document.createElement('canvas'), rdG = rdC.getContext('2d'), rdBox = document.createElement('div');
rdC.id = 'rdC'; rdC.setAttribute('aria-hidden', 'true'); ringEl.before(rdC);
rdBox.id = 'rd'; rdBox.innerHTML = '<div id="rdLabs" aria-hidden="true"></div><div id="rdPath" class="cap"></div><div id="rdList"></div>'; hero.appendChild(rdBox);
const rdLabs = $('rdLabs'), rdPathEl = $('rdPath'), rdListEl = $('rdList');

// ---- data: gitchanges, kept to the opened folder, paths relative to it ----
// git's two letters → D, A or M: deleted only when the file is gone from the worktree (worktree D, or a staged removal);
// new for an untracked, added or copied file; a renamed one is modified
function rdSt(x, y) { return y === 'D' || (x === 'D' && y === ' ') ? 'D' : x === '?' || x === 'A' || x === 'C' ? 'A' : 'M'; }
function rdSoon() { clearTimeout(rd.soon); rd.soon = setTimeout(rdLoad, 250); }
async function rdLoad() {
  const my = ++rd.seq; let r;
  try { r = await call('gitchanges'); } catch (e) { r = { err: true }; }
  if (my !== rd.seq) return;                                                       // a later request is on its way: only the latest paints
  rd.chg = []; rd.msg = r.none ? 'папка не под git' : r.err || !r.ok ? 'изменения не получены' : '';
  if (r.ok && !r.none) {
    const pre = r.prefix || '';
    for (const f of r.files || []) {
      if (!f.path.startsWith(pre) || f.path.length === pre.length) continue;        // above the opened folder: not on the radar
      rd.chg.push({ path: f.path.slice(pre.length), st: rdSt(f.x, f.y), add: f.add, del: f.del });
    }
    if (!rd.chg.length) rd.msg = 'изменений нет';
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
function rdOn() { return !narrow && W >= 860; }
function rdLayout() {
  const on = rdOn(); hero.classList.toggle('rd-on', on); rd.hov = null;
  if (!on) { rd.lay = null; rdPaint(); return; }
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
    for (const k of root.kids.values()) { const all = []; (function walk(n) { all.push(...n.files); for (const c of n.kids.values()) walk(c); })(k);
      all.sort((p, q) => p.path < q.path ? -1 : 1); folds.push({ name: k.name, path: k.path, d: 1, a0: a + .014, a1: a + per * k.n - .014, n: k.n, deep: false }); spread(all, a); a += per * k.n; }
  } else {
    rdSqueeze(root);
    (function place(n, a0, a1, d) {
      const per = (a1 - a0) / Math.max(1, n.n); let a = a0;
      for (const f of n.files) { files.push(Object.assign(f, { a: a + per / 2, d, ray: -1 })); rings = Math.max(rings, d); a += per; }
      for (const k of n.kids.values()) {
        const deep = d >= RD_RINGS; folds.push({ name: k.name, path: k.path, d, a0: a + .014, a1: a + per * k.n - .014, n: k.n, deep }); rings = Math.max(rings, d);
        if (!deep) place(k, a, a + per * k.n, d + 1); a += per * k.n;
      }
    })(root, A0, A1, 1);
  }
  rd.lay = { flat, files, folds, rings, list: files.slice().sort((p, q) => p.a - q.a) };
  rdGeo(); rdListPaint(); rdPaint();
}
// the rings fit the beacon's own ring and a little past it, never past the edge of the scene
function rdGeo() {
  const L = rd.lay; if (!L) return;
  const rIn = RAD * .42, rOut = Math.max(RAD * .9, Math.min(RAD * 1.5, H - by - 16, by - 16, bx - 16, W - bx - 16)), step = (rOut - rIn) / (L.flat ? 1 : L.rings);
  Object.assign(L, { rIn, rOut, step });
  for (const fd of L.folds) fd.r = L.flat ? rIn + step * .12 : rIn + step * (fd.d - .55);
  for (const f of L.files) {
    const r = L.flat ? rIn + step * (.3 + .7 * f.ray) : rIn + step * f.d;
    f.x = bx + Math.cos(f.a) * r; f.y = by + Math.sin(f.a) * r;
  }
  for (const fd of L.folds) if (fd.deep) { const m = (fd.a0 + fd.a1) / 2; fd.x = bx + Math.cos(m) * fd.r; fd.y = by + Math.sin(m) * fd.r; }
}

// ---- colours: the theme's own, else orange; new and deleted stay green and red ----
function rdColors() {
  const t = THEMES[themeI] || THEMES[0], own = RD_OWN[t[0]];
  hero.style.setProperty('--rdh', (own ? t[4] : 0) + 'deg'); hero.style.setProperty('--rdc', own || RD_DEF);
  return { M: own || RD_DEF, A: RD_NEW, D: RD_DEL };
}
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

// ---- painting ----
function rdPaint() {
  const t0 = performance.now(), dpr = Math.min(devicePixelRatio || 1, 2), L = rd.lay;
  if (rdC.width !== Math.round(W * dpr) || rdC.height !== Math.round(H * dpr)) { rdC.width = Math.round(W * dpr); rdC.height = Math.round(H * dpr); }
  const g = rdG; g.setTransform(dpr, 0, 0, dpr, 0, 0); g.clearRect(0, 0, W, H);
  rdLabs.textContent = ''; rdBox.hidden = !rdOn();
  if (!rdOn()) return;
  const C = rd.cols = rdColors(), M = rdRGB(C.M), col = f => rdRGB(C[f.st]), hv = rd.hov, hf = hv && hv.f, hd = hv && hv.fold;
  const inside = f => hd ? f.path.startsWith(hd.path + '/') : f === hf, dim = f => hv && !inside(f);
  if (L) {
    // folders: thin arcs with end ticks; the ones that hold the file in focus light up; names along the arc where they fit
    g.save(); g.globalCompositeOperation = 'lighter';
    for (const fd of L.folds) {
      const hi = (hf && hf.path.startsWith(fd.path + '/')) || hd === fd;
      g.shadowColor = `rgba(${M},.9)`; g.shadowBlur = hi ? 14 : 0; g.strokeStyle = hi ? `rgba(${M},.95)` : 'rgba(79,209,197,.32)'; g.lineWidth = hi ? 2 : 1;
      g.beginPath(); g.arc(bx, by, fd.r, fd.a0, fd.a1); g.stroke(); g.lineWidth = 1; g.beginPath();
      for (const a of [fd.a0, fd.a1]) { g.moveTo(bx + Math.cos(a) * (fd.r - 4), by + Math.sin(a) * (fd.r - 4)); g.lineTo(bx + Math.cos(a) * (fd.r + 4), by + Math.sin(a) * (fd.r + 4)); }
      g.stroke();
    }
    g.shadowBlur = 0; g.font = '500 8.5px "Avenir Next", "Helvetica Neue", system-ui, sans-serif'; g.textAlign = 'center'; g.textBaseline = 'middle';
    for (const fd of L.folds) {
      const hi = (hf && hf.path.startsWith(fd.path + '/')) || hd === fd, t = fd.name.toUpperCase().split('').join('  '), w = g.measureText(t).width, len = (fd.a1 - fd.a0) * (fd.r - 11);
      if (w > len - 6) continue;
      const mid = (fd.a0 + fd.a1) / 2; let rot = mid + Math.PI / 2; if (Math.sin(mid) > 0) rot += Math.PI;
      g.save(); g.translate(bx + Math.cos(mid) * (fd.r - 11), by + Math.sin(mid) * (fd.r - 11)); g.rotate(rot); g.fillStyle = hi ? '#fff' : 'rgba(138,163,174,.75)'; g.fillText(t, 0, 0); g.restore();
    }
    // threads from the beacon: a bundle to the numbered nine and the hovered one, a single thread to the rest
    const bundle = new Set(L.list.slice(0, 9)); if (hf) bundle.add(hf);
    g.lineWidth = .8; g.strokeStyle = 'rgba(210,224,255,.1)'; g.beginPath();
    for (const f of L.files) if (!bundle.has(f) && !dim(f)) { g.moveTo(bx, by); g.quadraticCurveTo((bx + f.x) / 2 + (f.y - by) * .08, (by + f.y) / 2 - (f.x - bx) * .08, f.x, f.y); }
    g.stroke();
    for (const f of bundle) {
      const on = f === hf || (hd && inside(f)), dm = dim(f), c = col(f), r = rdRng(rdHash(f.path)), dx = f.x - bx, dy = f.y - by, len = Math.hypot(dx, dy) || 1, nx = -dy / len, ny = dx / len, n = on ? 26 : 16;
      for (let i = 0; i < n; i++) {
        const s1 = (r() - .5) * len * .3, s2 = (r() - .5) * len * .16, e = (r() - .5) * 4;
        g.strokeStyle = `rgba(${i % 3 ? '210,224,255' : c},${(dm ? .03 : on ? .34 : .15) * (.5 + r())})`;
        g.beginPath(); g.moveTo(bx + (r() - .5) * 6, by + (r() - .5) * 6);
        g.bezierCurveTo(bx + dx * .3 + nx * s1, by + dy * .3 + ny * s1, bx + dx * .7 + nx * s2, by + dy * .7 + ny * s2, f.x + nx * e, f.y + ny * e); g.stroke();
      }
    }
    // lights at the files; a deleted one is a red dot; a folder on the last ring carries one light with its count
    for (const f of L.files) {
      const on = f === hf, R = on ? 26 : bundle.has(f) ? 18 : 11; g.globalAlpha = dim(f) ? .25 : 1;
      g.drawImage(rdSprite(col(f)), f.x - R, f.y - R, R * 2, R * 2);
    }
    g.globalAlpha = 1;
    for (const fd of L.folds) if (fd.deep) {
      const hi = hd === fd || (hf && hf.path.startsWith(fd.path + '/')); g.globalAlpha = hv && !hi ? .3 : 1; g.drawImage(rdSprite(M), fd.x - 16, fd.y - 16, 32, 32);
      g.globalCompositeOperation = 'source-over'; g.font = '500 9px ui-monospace, Menlo, monospace'; g.fillStyle = '#fff'; g.textAlign = 'left'; g.fillText(String(fd.n), fd.x + 8, fd.y - 8); g.globalCompositeOperation = 'lighter';
    }
    g.globalAlpha = 1; g.restore();
  }
  rdPathPaint(); rdLabels();
  rd.ms = performance.now() - t0;
}

// ---- the three-line labels: the hovered file first, then the numbered nine; one that would touch a caption, a button, the list or another label is dropped ----
const RD_BUSY = ['.ed', '#side', '.nav', '#tag', '#gitBtn', '#cmBtn', '#strip', '#term', '.ghost', '#pos', '#rdPath', '#peek', '.pal-in', '#df', '#rv', '#cm', '#wPop', '#ses', '#gitView'];
function rdBusy(noList) {
  const out = [];
  for (const s of RD_BUSY) for (const e of document.querySelectorAll(s)) {
    if (e.hidden || e.closest('[hidden]')) continue; const r = e.getBoundingClientRect(); if (r.width < 1 || r.height < 1 || getComputedStyle(e).visibility === 'hidden') continue;
    out.push(r);
  }
  if (!noList && rdListShown()) out.push(rdListEl.getBoundingClientRect());
  return out;
}
const rdHit = (a, b, m) => a.left < b.right + m && b.left < a.right + m && a.top < b.bottom + m && b.top < a.bottom + m;
function rdLabels() {
  const L = rd.lay; if (!L || !L.files.length) return;
  const want = L.list.slice(0, 9), hf = rd.hov && rd.hov.f; if (hf) { const i = want.indexOf(hf); if (i >= 0) want.splice(i, 1); want.unshift(hf); }
  const busy = rdBusy(), placed = [], hr = hero.getBoundingClientRect();
  for (const f of want) {
    const el = document.createElement('div'), dir = f.path.includes('/') ? f.path.slice(0, f.path.lastIndexOf('/')) : './', name = f.path.split('/').pop();
    const num = f.st === 'D' ? (f.del > 0 ? ' · −' + f.del : '') : (f.add > 0 ? ' · +' + f.add : '') + (f.del > 0 ? ' −' + f.del : '');
    el.className = 'rd-lab ' + f.st + (f === hf ? ' on' : '');
    const u = document.createElement('u'), b = document.createElement('b'), i = document.createElement('i');
    u.textContent = RD_WORD[f.st] + num + (f.st === 'D' && f === hf ? ' · Alt+G' : ''); b.textContent = name; i.textContent = dir; el.append(u, b, i); rdLabs.appendChild(el);
    const w = el.offsetWidth, h = el.offsetHeight, right = Math.cos(f.a) >= -.05;
    let ok = null;
    for (const side of [right, !right]) {                                             // outward first, then the other side; a few steps up and down on each
      for (const k of [0, -1, 1, -2, 2, -3, 3]) {
        const x0 = side ? f.x + 14 : f.x - 14 - w, top = f.y - h / 2 + k * h * .55;
        const r = { left: hr.left + x0, top: hr.top + top, right: hr.left + x0 + w, bottom: hr.top + top + h };
        if (r.left < hr.left + 4 || r.right > hr.right - 4 || r.top < hr.top + 4 || r.bottom > hr.bottom - 4) continue;
        if (busy.some(q => rdHit(r, q, 4)) || placed.some(q => rdHit(r, q, 3))) continue;
        ok = [x0, top, r]; break;
      }
      if (ok) break;
    }
    if (!ok) { el.remove(); continue; }
    el.style.left = ok[0] + 'px'; el.style.top = ok[1] + 'px'; placed.push(ok[2]);
  }
}

// ---- the quiet line under the beacon (not a git folder, no changes), and the list on the right ----
function rdPathPaint() { rdPathEl.textContent = rd.msg; rdPathEl.hidden = !rd.msg; rdPathEl.style.left = bx + 'px'; rdPathEl.style.top = by + 26 + 'px'; }
function rdListShown() { return !rdListEl.hidden && rdBox.classList.contains('list'); }
function rdListPaint() {
  const L = rd.lay; rdListEl.textContent = ''; if (!L) return;
  const h = document.createElement('h2'), n = document.createElement('b'); n.textContent = L.list.length; h.append('изменено · ', n); rdListEl.appendChild(h);
  L.list.forEach((f, i) => {
    const b = document.createElement('button'), num = document.createElement('i'), em = document.createElement('em'), sp = document.createElement('span'), nm = document.createElement('b'), sm = document.createElement('small');
    b.type = 'button'; b.className = 'rd-row' + (f.st === 'D' ? ' D' : ''); if (f.st === 'D') b.title = 'удалён · Alt+G';
    num.textContent = i < 9 ? i + 1 : ''; em.textContent = f.st; em.className = f.st;
    const slash = f.path.lastIndexOf('/'); sp.append(f.path.slice(0, slash + 1)); nm.textContent = f.path.slice(slash + 1); sp.appendChild(nm);
    sm.textContent = (f.add > 0 ? '+' + f.add : '') + (f.del > 0 ? ' −' + f.del : '');
    b.append(num, em, sp, sm); f.row = b;
    b.addEventListener('mouseenter', () => rdHover({ f })); b.addEventListener('mouseleave', () => rdHover(null)); b.addEventListener('click', () => rdPick(f));
    rdListEl.appendChild(b);
  });
  rdListPlace();
}
// the list stands on the right where it covers neither the code nor a caption; where it would, it shows only while the radar has the focus
function rdListPlace() {
  rdBox.classList.add('list'); rdListEl.hidden = false; const r = rdListEl.getBoundingClientRect(), busy = rdBusy(true);
  rdListEl.hidden = !rd.focus && (!rd.lay || busy.some(q => rdHit(r, q, 2)));
}

// ---- hover, click, keys ----
function rdHover(h) {
  const same = h === rd.hov || (h && rd.hov && h.f === rd.hov.f && h.fold === rd.hov.fold); if (same) return;
  rd.hov = h; for (const f of rd.lay ? rd.lay.files : []) if (f.row) f.row.classList.toggle('on', !!h && h.f === f);
  rdC.style.cursor = h ? 'var(--mcp)' : ''; rdPaint();
}
function rdAt(x, y) {                                                               // the file light nearest the point, else the folder arc under it
  const L = rd.lay; if (!L) return null; let best = null, bd = 13 * 13;
  for (const f of L.files) { const d = (f.x - x) ** 2 + (f.y - y) ** 2; if (d < bd) { bd = d; best = f; } }
  if (best) return { f: best };
  const dist = Math.hypot(x - bx, y - by); let a = Math.atan2(y - by, x - bx); if (a < -Math.PI / 2) a += Math.PI * 2;
  for (const fd of L.folds) if (Math.abs(dist - fd.r) < 8 && a >= fd.a0 - .01 && a <= fd.a1 + .01) return { fold: fd };
  return null;
}
function rdShow(path) { for (let d = path; d; d = dirOf(d)) expanded.add(d); }       // the folder becomes the open branch of the palette's tree (Cmd/Ctrl+P), as a walk down to it does
function rdPick(f) {                                                                // a file opens in the code; its folder is the palette's, without opening the palette
  if (f.st === 'D') { flash('удалён · Alt+G'); return; }
  rdFocus(false); rdShow(dirOf(f.path)); openFile(f.path);
}
function rdFolder(fd) {                                                             // a folder: the palette opens on it, its row selected, the search starting from there
  rdFocus(false); rdShow(fd.path); palette('tree');
  if ($('pal').hidden) return; const i = palHits.findIndex(r => r.t === 'dir' && r.path === fd.path); if (i >= 0) { palSel = i; palPaint(); }
}
function rdField() {                                                                // an input or a textarea other than the editor's own has the caret
  const a = document.activeElement; return !!a && a !== ta && (a.tagName === 'INPUT' || a.tagName === 'TEXTAREA' || a.isContentEditable);
}
function rdFocus(on) {
  if (on && rdField()) return;                                                      // Alt+R in the palette, the terminal or the commit message does nothing
  if (on && !rdOn()) { flash('радар · окно уже 860 px'); return; }
  rd.focus = on; rdBox.classList.toggle('focus', on); $('radarBtn').classList.toggle('on', on);
  if (on) ta.blur(); else if (cur && document.activeElement === document.body) ta.focus({ preventScroll: true });
  if (rd.lay) rdListPlace();
}
function rdKey(e) {                                                                 // keys while the radar has the focus: Esc and plain 1–9; false: the key goes on to the editor's own handling
  if (e.altKey && !e.metaKey && !e.ctrlKey && e.code === 'KeyR') { e.preventDefault(); rdFocus(false); return true; }
  if (e.metaKey || e.ctrlKey || e.altKey) { rdFocus(false); return false; }
  if (rdField()) { rdFocus(false); return false; }                                  // a field has the caret: its keys are its own
  if (e.shiftKey) return false;
  if (e.key === 'Escape') { e.preventDefault(); rdFocus(false); return true; }
  if (!/^Digit[1-9]$/.test(e.code)) return false;                                   // F-keys, Tab, arrows, space, letters go on untouched
  e.preventDefault(); const f = rd.lay && rd.lay.list[+e.code.slice(5) - 1]; if (f) rdPick(f);
  return true;
}
addEventListener('focusin', e => { if (rd.focus && rdField()) rdFocus(false); });   // the palette, a window or any field taking the caret ends the radar focus
rdC.addEventListener('mousemove', e => { rd.mx = e.offsetX; rd.my = e.offsetY; if (!rd.raf) rd.raf = requestAnimationFrame(() => { rd.raf = 0; rdHover(rdAt(rd.mx, rd.my)); }); });
rdC.addEventListener('mouseleave', () => rdHover(null));
rdC.addEventListener('click', e => { const h = rdAt(e.offsetX, e.offsetY); if (!h) { if (rd.focus) rdFocus(false); return; } if (h.f) rdPick(h.f); else rdFolder(h.fold); });
addEventListener('mousedown', e => { if (rd.focus && !rdBox.contains(e.target) && e.target !== rdC && e.target !== $('radarBtn')) rdFocus(false); }, true);
$('radarBtn').addEventListener('click', () => rdFocus(!rd.focus));
new MutationObserver(() => { if (rd.lay && rd.th !== themeI) { rd.th = themeI; rdPaint(); } }).observe(document.documentElement, { attributes: true, attributeFilter: ['style'] });   // a new theme sets --hot on <html>
