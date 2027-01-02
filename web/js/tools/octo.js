'use strict';
// ---- the tree of folders and files: Cmd/Ctrl+G, over the dimmed code; Cmd/Ctrl+P (palette.js) stays as it is ----
// Data: `tree`/`fileList` of palette.js (asked again on every opening, by treeLoad), statuses from the radar's rd.chg (scene/radar.js).
// Here: the state, the keys, the letters, the names on the screen and the motion. How it looks and where the keys lead is a view: OC_ROOT (octo-root.js), OC_SHEETS (octo-sheets.js);
// #ocNav changes it (ocPick), the choice is kept in beacon-tree.
// A view may also have: plates() after every lay(), slide(k) in every frame of a motion (true: one more frame), free() at the closing and when the other view comes,
// paper(x, y): the point is on something of the view, a click there does not close.
// «камин» has one view of its own, OC_SLIT (js/kamin/tree.js), whatever is kept (ocViewNow); the fields that only it has are told there: gone, filter, keys, row, held, wheel, glide.
// What a view reads and moves: oc.w, oc.h the size; oc.sel the chosen node, oc.dir its folder; oc.open the paths of the open folders ('' the project);
// oc.scr the scroll; oc.keep bring the chosen into the window; oc.pos node → { x, y, o } now. A node: { name, path, dir, kids, up, lv, low }, the project has lv -1 and up null.
// One canvas (the root and its branches) and a name in DOM only for what is seen. At rest there are no frames: ocShow starts the motion, ocPaint stops it by itself.
// Closed = no work: #oc hidden, no names, the canvas 0×0, ocTick returns at once, no frame, no timer.
const OC_GOLD = '236,182,112';                                                              // the gold of the mockup: here for the canvas, --ocA for css, nowhere else; the bark and the lights are made of it (ocTone)
const OC_VIEWS = { root: OC_ROOT, sheets: OC_SHEETS };
const oc = { on: false, view: OC_ROOT, root: null, by: new Map(), all: [], list: null, dir: null, sel: null, open: new Set(['']), scr: 0, keep: false, pos: new Map(), w: 0, h: 0,
  q: '', miss: false, hit: '', via: null, gk: '', mv: false, want: '', st: new Map(), inn: new Set(), chgRef: null, th: -1, sig: '', cols: null,
  // hit: the letters the name was found by (oc.q or the same keys in Latin), via: the file found by its path; gk: the deleted files the index has; mv: the motion goes on
  // els: node → its element and what is written in it; T: node → from where to where it goes; spot: the light of the chosen one, it catches up; shows, draws: counts for the tests
  els: new Map(), T: new Map(), t0: 0, raf: 0, whl: false, spot: null, shows: 0, draws: 0 };
const ocCv = $('ocC'), ocLabs = $('ocLabs');
const ocViewNow = () => SC().kamin ? OC_SLIT : OC_VIEWS[lsGet('beacon-tree', 'root')] || OC_ROOT;   // read at every opening: store.js is loaded later than this file
const ocCalm = () => still || edFull;                                                       // no motion: the last place at once
const ocVeil = a => SC().light ? `color-mix(in srgb, var(--lt-paper) ${Math.min(90, a * 100)}%, transparent)` : `rgba(8,13,15,${a})`;   // the ground under a view

// ---- the index: nodes from `tree`, made again only when the list is another one ----
function ocIndex() {
  const a = oc.list, b = fileList, name = rootName || 'папка', gone = oc.view.gone ? rd.chg.filter(f => f.st === 'D').map(f => f.path) : [], gk = gone.join('\n');
  if (oc.root && oc.gk === gk && (a === b || a.length === b.length && b.every((p, i) => p === a[i]))) { oc.list = b; const same = oc.root.name === name; oc.root.name = name; return !same; }
  const root = { name, path: '', dir: true, kids: [], up: null, lv: -1, low: '' }, by = new Map([['', root]]), all = [], ord = (x, y) => x.low < y.low ? -1 : x.low > y.low ? 1 : 0;
  const walk = (t, up) => {
    const mk = (nm, path, dir) => ({ name: nm, path, dir, kids: [], up, lv: up.lv + 1, low: nm.toLowerCase() }), ds = [...t.dirs].map(([nm, d]) => [mk(nm, d.path, true), d]).sort((x, y) => ord(x[0], y[0]));
    up.kids = [...ds.map(x => x[0]), ...t.files.map(p => mk(base(p), p, false)).sort(ord)]; let i = 0;
    for (const n of up.kids) { by.set(n.path, n); all.push(n); if (n.dir) walk(ds[i++][1], n); }
  };
  if (tree) walk(tree, root);
  const more = new Set();                                                                   // the deleted ones, in their folders; a folder that is gone with them is a node again
  for (const p of gone) {
    if (by.has(p)) continue; let up = root;
    for (let i = 0; up.dir && i <= p.length; i++) {
      if (i < p.length && p[i] !== '/') continue; const path = p.slice(0, i); let n = by.get(path);
      if (!n) { const nm = base(path); n = { name: nm, path, dir: i < p.length, kids: [], up, lv: up.lv + 1, low: nm.toLowerCase(), gone: i === p.length }; up.kids.push(n); by.set(path, n); more.add(up); } up = n;
    }
  }
  if (more.size) { for (const d of more) d.kids.sort((x, y) => y.dir - x.dir || ord(x, y)); all.length = 0; const go = d => { for (const n of d.kids) { all.push(n); go(n); } }; go(root); }
  // what was on the screen and chosen goes over to the new nodes by the path; a folder that is gone gives its place to the nearest one above
  const near = n => { let p = n ? n.path : ''; while (!by.has(p)) p = dirOf(p); return by.get(p); }, over = m => new Map([...m].filter(([n]) => by.has(n.path)).map(([n, v]) => [by.get(n.path), v]));
  for (const [n, e] of oc.els) if (!by.has(n.path)) e.el.remove();
  oc.els = over(oc.els); for (const [n, e] of oc.els) e.el.ocN = n;
  oc.pos = over(oc.pos); oc.T = over(oc.T); oc.sel = near(oc.sel); oc.dir = near(oc.dir); if (!oc.dir.dir) oc.dir = oc.dir.up;
  Object.assign(oc, { list: b, root, by, all, gk }); return true;
}
function ocSeek(n) { oc.sel = n; oc.dir = n.up || oc.root; for (let q = n.up; q; q = q.up) oc.open.add(q.path); oc.keep = true; }   // choose it and open the way to it

// ---- statuses and colours: read again only when the radar's list or the theme is another one (an O(1) check) ----
const ocTone = (c, m, w) => c.split(',').map(v => Math.min(255, Math.round(v * m + 255 * w))).join();   // a colour darker by m, w of white added
function ocMarks() {
  oc.chgRef = rd.chg; oc.th = themeI; oc.st = new Map(); oc.inn = new Set();
  for (const f of rd.chg) if (oc.by.has(f.path) && (f.st === 'M' || f.st === 'A' || oc.by.get(f.path).gone)) { oc.st.set(f.path, f.st); for (let q = oc.by.get(f.path).up; q.up; q = q.up) oc.inn.add(q.path); }   // deleted files are in the tree of «камин» only
  // on the light ground: the accent for the gold, ink for the rest; an added light is not seen there, so it is a plain one, weaker
  const L = SC().light, ink = c => L ? ltText(c.split(',').map(Number)).join() : c, gold = L ? L.acc.join() : OC_GOLD, tone = (m, w) => L ? gold : ocTone(gold, m, w);
  oc.cols = { gold, lit: tone(.926, .084), core: tone(.35, .676), wire: L ? L.oc.file : tone(.333, .217),
    bark: tone(.745, 0), hair: tone(.78, .086), trunk: [tone(.89, .086), tone(.675, 0), tone(.525, 0), tone(.47, 0)], shine: L ? ocTone(gold, .5, .5) : tone(.537, .503), now: L ? L.oc.up : '255,255,255',
    js: ink('240,208,110'), ts: ink('111,182,255'), file: L ? L.oc.file : '190,204,212', glow: L ? .35 : 1, mix: L ? 'source-over' : 'lighter' };
  $('oc').style.setProperty('--ocA', gold); $('oc').style.background = oc.view.dim();
}
const ocSig = () => [oc.th, cur ? cur.path : '', ...[...oc.st].map(x => x.join('\t'))].join('\n');
function ocRenew() {
  const want = oc.want, other = ocIndex(); ocMarks(); if (!other && ocSig() === oc.sig) return;
  if (want && oc.by.has(want)) ocSeek(oc.by.get(want)); else if (oc.q) ocFind(); ocShow();
}
function ocFresh() { if (!oc.on || rd.chg === oc.chgRef && themeI === oc.th) return; if (!SC().kamin !== (oc.view !== OC_SLIT)) ocClose(true); else ocRenew(); }   // into «камин» or out of it: another tree
function ocTick() { if (oc.on) ocFresh(); }                                                 // from the scene's frame (stage.js): two comparisons

// ---- the letters: the best name of the whole project, the tree opens to it; no such name: the best path, as Cmd+P would rank it ----
function ocFind() {
  oc.miss = false; oc.hit = ''; oc.via = null; if (!oc.q) return;
  const S = oc.view.keys ? [...new Set([oc.q, ktKeys(oc.q)])] : [oc.q]; let b = null, m = 1e9;
  for (const s of S) {
    for (const n of oc.all) { const i = n.low.indexOf(s); if (i < 0) continue; const w = (i ? 20 + i : 0) + (n.dir ? 3 : 0) + n.lv + n.low.length / 50 + (n.up === oc.dir ? -2 : 0); if (w < m) { m = w; b = n; } }
    if (b) { oc.hit = s; break; }
  }
  if (!b) for (const s of S) {
    const q = s.replace(/\s+/g, ''); let r = -1; for (const p of q ? fileList : []) { const k = rank(q, p); if (k > r) { r = k; b = oc.by.get(p); } }
    if (b) { oc.hit = s; oc.via = b; break; }
  }
  if (!b) oc.miss = true; else if (oc.view.filter) { oc.sel = b; oc.dir = b.up; oc.keep = true; } else ocSeek(b);   // filter: letters open no folder, the way is opened when they are gone
}
function ocWipe() { oc.q = oc.hit = ''; oc.via = null; oc.miss = false; }
function ocLetters(q) { const was = oc.q; oc.q = q; ocFind(); if (oc.view.filter && was && !q) ocSeek(oc.sel); ocShow(); }

// ---- the names: an element lives as long as its name is on the screen, only what is another one is written ----
const ocLet = (s, m) => { const i = m ? s.toLowerCase().indexOf(m) : -1; return i < 0 ? esc(s) : esc(s.slice(0, i)) + '<em>' + esc(s.slice(i, i + m.length)) + '</em>' + esc(s.slice(i + m.length)); };
function ocFace(n, s) {                                                                     // s: the name, or a shortened one of the view (lab)
  const d = n.dir ? -1 : s.lastIndexOf('.'), a = d > 0 ? s.slice(0, d) : s, x = d > 0 ? s.slice(d) : '', m = n === oc.sel ? oc.q : '', st = oc.st.get(n.path);
  return `<span class="oc-nm"${s !== n.name ? ` title="${esc(n.name)}"` : ''}>${ocLet(a, m)}</span>${x ? `<span class="oc-ex">${ocLet(x, m)}</span>` : ''}${n.dir ? `<small>${n.kids.length}</small>` : ''}` +
    (st || oc.inn.has(n.path) ? `<u${st === 'A' ? ' class="new"' : ''} title="${st === 'A' ? 'новый' : st ? 'изменён' : 'внутри есть изменения'}"></u>` : '');
}
// how: '' the names go to their places; 'first' they appear on them; 'now' no motion (the wheel, a new size)
function ocShow(how) {
  const L = oc.view.lay(), T = new Map(), path = new Set(), add = [], held = oc.view.held && how !== 'now'; if (oc.view.plates) oc.view.plates(); for (let q = oc.sel.up; q; q = q.up) path.add(q);
  for (const o of L) {
    const n = o.n, f = (oc.view.row ? oc.view.row(o) : ocFace(n, o.lab || n.name)) + ocPlus(o), c = 'oc-it' + (n.dir ? ' dir' : '') + (o.ttl ? ' ttl' : '') + (n === oc.sel ? ' sel' : path.has(n) ? ' on' : '') + (cur && !n.dir && n.path === cur.path ? ' now' : '') + (n.gone ? ' gone' : '');
    let e = oc.els.get(n); if (!e) { e = { el: document.createElement('div'), f: '', c: '', tf: '', o: -1 }; e.el.ocN = n; oc.els.set(n, e); add.push(e.el); }
    if (e.f !== f) e.el.innerHTML = e.f = f; if (e.c !== c) e.el.className = e.c = c;
    const p = oc.pos.get(n) || { x: o.x0 ?? o.x - (how === 'first' ? 0 : 14), y: o.y0 ?? o.y, o: o.o0 ?? 0 }, t = held && oc.T.get(n); T.set(n, t ? { ...t, x: o.x, y: o.y, o: o.o, off: o.off } : { x0: p.x, y0: p.y, o0: p.o, x: o.x, y: o.y, o: o.o, off: o.off });
  }
  for (const n of [...oc.els.keys()]) if (!T.has(n)) ocDrop(n);
  if (add.length) ocLabs.append(...add);
  oc.T = T; oc.sig = ocSig(); oc.want = ''; oc.whl = false; oc.shows++;
  const q = oc.q ? esc(oc.q) + `<s>${oc.miss ? 'ничего не найдено' : esc(oc.sel.path)}</s>` : ''; if (oc.qh !== q) $('ocQ').innerHTML = oc.qh = q;
  const now = performance.now(); if (!held) oc.t0 = how === 'now' || ocCalm() ? -1e9 : now;   // held: nothing moves, a motion that goes on is not begun again
  ocLabs.classList.toggle('mv', oc.t0 > 0); ocPaint(now);
}
function ocDrop(n) { const e = oc.els.get(n); if (e) e.el.remove(); oc.els.delete(n); oc.pos.delete(n); }

// ---- the motion and the picture: frames of our own, 420 ms and until the light has come; the scene's loop may stand ----
function ocFrame(now) { oc.raf = 0; if (!oc.on) return; if (oc.view.glide) oc.view.glide(now); else if (oc.whl) ocShow('now'); else ocPaint(now); }
function ocPaint(now) {
  const e = ocCl(0, 1, (now - oc.t0) / 420), k = 1 - (1 - e) ** 3;
  for (const [n, t] of oc.T) {
    if (e === 1 && (t.o <= 0 || t.off)) { oc.T.delete(n); ocDrop(n); continue; }                       // it has left the window
    const p = { x: ocLerp(t.x0, t.x, k), y: ocLerp(t.y0, t.y, k), o: ocLerp(t.o0, t.o, k) }, l = oc.els.get(n), s = `translate(${p.x.toFixed(1)}px,${p.y.toFixed(1)}px)`; oc.pos.set(n, p);
    if (l.tf !== s) l.el.style.transform = l.tf = s; if (l.o !== p.o) { l.el.style.opacity = l.o = p.o; l.el.style.pointerEvents = p.o < .15 ? 'none' : ''; }
  }
  if (e === 1) ocLabs.classList.remove('mv');
  const [x, y, w, h] = oc.view.box || [0, 0, oc.w, oc.h], q = Math.min(2, devicePixelRatio || 1), W = Math.round(w * q), H = Math.round(h * q), C = oc.cols;
  if (ocCv.width !== W || ocCv.height !== H) { ocCv.width = W; ocCv.height = H; ocCv.style.width = w + 'px'; ocCv.style.height = h + 'px'; }
  if (oc.cvL !== x) ocCv.style.left = (oc.cvL = x) + 'px'; if (oc.cvT !== y) ocCv.style.top = (oc.cvT = y) + 'px';
  const g = ocCv.getContext('2d'); g.setTransform(q, 0, 0, q, -x * q, -y * q); g.clearRect(x, y, w, h); oc.view.draw(g, k);
  const a = oc.view.at(oc.sel), f = ocCalm() ? 1 : .28; let mv = oc.view.slide ? !!oc.view.slide(k) : false;
  if (!a) oc.spot = null;
  else {
    const s = oc.spot || (oc.spot = [...a]); s[0] += (a[0] - s[0]) * f; s[1] += (a[1] - s[1]) * f; mv = Math.hypot(a[0] - s[0], a[1] - s[1]) > .3 || mv;
    g.globalCompositeOperation = C.mix; ocOrb(g, s[0], s[1], 26, C.glow, C.gold, C.core); g.globalCompositeOperation = 'source-over';
  }
  oc.draws++; oc.mv = e < 1 || mv; if (oc.mv && !oc.raf) oc.raf = requestAnimationFrame(ocFrame);
}
// the knot of a name; the open file has a ring round it
function ocDot(g, n, x, y, o) {
  const C = oc.cols, c = n.dir ? C.gold : /\.[mc]?jsx?$/.test(n.low) ? C.js : /\.tsx?$/.test(n.low) ? C.ts : C.file;
  g.fillStyle = `rgba(${c},${o * (n === oc.sel ? 1 : .8)})`; g.beginPath(); g.arc(x, y, n.dir ? 3.2 : 2.3, 0, 7); g.fill();
  if (cur && !n.dir && n.path === cur.path) { g.strokeStyle = `rgba(${C.now},${.8 * o})`; g.lineWidth = 1; g.beginPath(); g.arc(x, y, 6, 0, 7); g.stroke(); }
}

// ---- open, close, keys ----
// the other view: what is chosen stays, its folder is the sheet on top, the way to it is open in «корень»; the names appear in their places
function ocNavOn() { for (const b of $('ocNav').children) b.classList.toggle('on', b.dataset.v === oc.view.id); }
function ocPick(id) {
  if (!OC_VIEWS[id] || oc.view.id === id) return;
  if (oc.view.free) oc.view.free(); oc.view = OC_VIEWS[id]; lsSet('beacon-tree', id); ocNavOn(); if (!oc.on) return;
  for (const n of [...oc.els.keys()]) ocDrop(n); oc.T.clear(); oc.spot = null; oc.scr = 0; $('oc').style.background = oc.view.dim(); ocSeek(oc.sel); ocShow('first');
}
function ocSize() { const r = $('oc').getBoundingClientRect(); oc.w = r.width; oc.h = r.height; }
function ocOpen() {
  if (toolStop(false, true)) return;                                                       // offline, away, under the session card
  palette(false); if (pkOn()) peekClose(); pvClose(false);                                  // the variables of a script would take the arrows, Enter and Esc
  oc.view = ocViewNow(); ocNavOn(); if (oc.view === OC_SLIT) { kmClear('files'); if (dgOn) dgOff(); }   // the sheet goes aside there: what lies on it or on the place of the tree goes first
  oc.on = true; ocWipe(); $('oc').hidden = false; document.documentElement.classList.add('oc-open');
  ocSize(); ocIndex(); ocMarks(); ocSeek(cur && oc.by.get(cur.path) || oc.root); ocShow('first');
  if (cur && !oc.by.has(cur.path)) oc.want = cur.path;                                      // the list has not come yet
  $('ocIn').value = ''; $('ocIn').focus({ preventScroll: true });
  if (online && !away) treeLoad().then(() => { if (oc.on) ocRenew(); }).catch(() => {});
}
function ocClose(refocus) {
  if (!oc.on) return; oc.on = false; ocNewClose(); $('oc').hidden = true; document.documentElement.classList.remove('oc-open'); cancelAnimationFrame(oc.raf); oc.raf = 0; ocWipe(); oc.spot = null;
  if (oc.view.free) oc.view.free();
  oc.els.clear(); oc.pos.clear(); oc.T.clear(); ocLabs.innerHTML = ''; ocCv.width = ocCv.height = 0;                                                            // the buffer is freed
  if (refocus && cur) ta.focus({ preventScroll: true });
}
function ocToggle() { if (oc.on) ocClose(true); else ocOpen(); }
function ocEsc() { if (ocNw) ocNewClose(); else if (oc.q) ocLetters(''); else ocClose(true); }
function ocAct(n) {
  if (n.gone) { if (n === oc.sel) return; oc.sel = n; oc.dir = n.up; return ocShow(); }     // a deleted file is chosen, not opened
  if (!n.dir) { ocClose(true); return openFile(n.path); }
  const was = oc.view.filter && oc.q; ocWipe(); if (was) ocSeek(n); else oc.view.enter(n); ocShow();   // a folder found by the letters: the tree opens to it
}
function ocEnter() { if (oc.miss) return; oc.keep = true; ocAct(oc.sel); }
function ocStep(dx, dy) { if (!oc.view.filter) ocWipe(); oc.keep = true; oc.view.step(dx, dy); ocShow(); }
function ocBack() { oc.keep = true; oc.view.back(); ocShow(); }
let ocDown = null;                                                                          // where the button went down: a name selected in #ocNewIn and released on the ground is not a click on the ground
$('oc').addEventListener('mousedown', e => { ocDown = e.target; if (e.target !== $('ocIn') && e.target !== $('ocNewIn')) e.preventDefault(); });   // the focus stays in the box: letters keep coming
$('oc').addEventListener('click', e => {
  if (e.target.closest('#ocNew')) { if (e.target.closest('#ocNewGo')) ocNewGo(); else if (e.target === $('ocNew') && ocDown === e.target) ocNewClose(); return; }   // octo-new.js
  if (e.target.closest('#ocNav')) { const b = e.target.closest('button'); if (b) ocPick(b.dataset.v); return; }
  const l = e.target.closest('.oc-it'), r = $('oc').getBoundingClientRect(); if (l && e.target.closest('.oc-add')) ocNewOpen(l.ocN.path); else if (!l) { if (!oc.view.paper || !oc.view.paper(e.clientX - r.left, e.clientY - r.top)) ocClose(true); } else if (l.ocN.up || oc.view.plates) ocAct(l.ocN);
});   // the empty ground closes; the project's name does nothing in «корень»
$('oc').addEventListener('wheel', e => {                                                    // once a frame at most, without a motion
  if (ocNw) return; if (oc.view.wheel) return oc.view.wheel(e);
  oc.scr = ocCl(0, oc.view.max || 0, oc.scr + e.deltaY); oc.whl = true; if (!oc.raf) oc.raf = requestAnimationFrame(ocFrame);
}, { passive: true });
// letters go to oc.q; spaces before the first letter are dropped; an IME composition is left alone until it ends
function ocType(el) { let v = el.value.toLowerCase(); el.value = ''; if (!oc.q) v = v.replace(/^\s+/, ''); if (v) ocLetters(oc.q + v); }
$('ocIn').addEventListener('input', e => { if (!e.isComposing) ocType(e.target); });
$('ocIn').addEventListener('compositionend', e => ocType(e.target));
const OC_KEYS = { ArrowUp: [0, -1], ArrowDown: [0, 1], ArrowLeft: [-1, 0], ArrowRight: [1, 0] };
$('ocIn').addEventListener('keydown', e => {
  if (e.isComposing || e.keyCode === 229) return;
  if (e.key === 'Tab') { e.preventDefault(); return; }                                    // Tab would take the focus away and close it
  ocFresh();
  if (e.metaKey || e.ctrlKey || e.altKey) return;                                          // the editor's chords (typing.js) close or keep it
  if (OC_KEYS[e.key]) ocStep(...OC_KEYS[e.key]);
  else if (e.key === 'Enter') ocEnter();
  else if (e.key === 'Backspace') { if (oc.q) ocLetters(oc.q.slice(0, -1)); else ocBack(); }
  else if (e.key === 'Escape') ocEsc();
  else return;
  e.preventDefault();
});
// another window took the focus (the palette, Cmd+F, the terminal, git, the theme button): the tree closes, without touching their files
function ocBlur() { setTimeout(() => { const a = document.activeElement; if (oc.on && document.hasFocus() && a !== $('ocIn') && a !== $('ocNewIn')) ocClose(false); }, 0); }
$('ocIn').addEventListener('blur', ocBlur);
new ResizeObserver(([e]) => { if (oc.on && (Math.abs(e.contentRect.width - oc.w) > .1 || Math.abs(e.contentRect.height - oc.h) > .1)) { ocSize(); oc.keep = true; ocShow('now'); } }).observe($('oc'));
