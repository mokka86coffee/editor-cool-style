// The errors of the file (owner, 2026-12-25): #dgDot — a small still ring with the count under the lower left corner of the code; the picture of one
// error while the mouse is on its place («peek»: an oval round the word, threads to a ring with the count, the full text left of the code) and for DG_T.linger
// after it has left; the show of all of them («all»), after a save with errors and on a click on the small ring: the code goes dim, up to six ovals and phrases,
// a phrase under the mouse opens in full over the others, a click on it goes to its line; it goes by itself after DG_T.hold.
// The messages come from diag.js only (`dgList`, `dgHit`); the short phrase is m.short (diag-short.js), the ring and the threads dgRingArt, dgWiresArt (diag-ring.js).
// Cheap by construction: a few reads, then one write of the layer and one class on <html>; nothing is measured after the write and nothing asks for
// frames. What moves is opacity / transform / rotate of ready nodes (css/editor/diag-show.css): the ring's two halves, the arc of the oval, the spark.
// One timer, dgTm: how long the picture stays, then the fade. The layer lies over everything of the editor and takes the mouse by its texts only; at rest it is empty.
const DG_WIRES = 3, DG_R = 52, DG_MAX = 6, DG_STEP = 40;                                   // threads of one error; the ring's radius; phrases of the show and the px from one to the next
const DG_T = { hold: 6000, linger: 2000, late: 15000 };                                     // ms: the show with nobody touching it; after the mouse has left an error or a text; answers later than that bring no show, nor do any after he has gone on (dgStay)
const dgEl = (tag, id) => { const e = document.createElement(tag); e.id = id; return e; };
let dgLayer = null, dgDot = null, dgDotWas = '', dgTm = 0, dgFresh = null, dgGreen = null;   // dgFresh: the answers whose show waits for the next draw; dgGreen: the answers «no errors any more» while the ring flashes about them
let dgOn = null, dgIn = null, dgHeld = null;                                               // dgOn: what is shown, {m} or {items, i: the open phrase, ty, till}, with {doc, by, edit}; dgIn: the error the mouse is on, in the code or by its text; dgHeld: put away by a key or a click, quiet till the mouse leaves its place

function dgDotSync() {                                                                     // after each draw(): the count; one comparison when nothing changed
  const dg = cur && cur.dg, list = dgList(dg), f = dgFresh, now = f && f === dg && dg.edit < 0 && !cur.dirty && !gitOpen && $('pal').hidden && $('peek').hidden; dgFresh = null;
  if (cur !== dgDoc) { dgDoc = cur; dgActs++; }
  if (dgGreen !== dg) dgGreen = null;                                                        // another file, another save
  if (now && !dg.by && !matchMedia('(prefers-reduced-motion: reduce)').matches) dgGreen = dg;
  const key = list.length ? (list.some(m => m.sev === 'error') ? 'error ' : 'warn ') + list.length : dg && dg === dgGreen ? 'ok ' : '';
  if (dgOn && (dgOn.doc !== cur || !dg || dgOn.by !== dg.by || dgOn.edit !== dg.edit)) dgOff();
  if (key !== dgDotWas) {
    dgDotWas = key;
    if (!key) { dgDot.remove(); dgDot = null; }
    else {
      if (!dgDot) { dgDot = dgEl('div', 'dgDot'); dgDot.addEventListener('mousedown', e => e.preventDefault()); dgDot.addEventListener('click', () => dgShowAll()); for (const t of ['animationend', 'animationcancel']) dgDot.addEventListener(t, dgGreenEnd); $('ed').appendChild(dgDot); }   // the focus stays in the code
      const [sev, n] = key.split(' '); dgDot.className = sev; dgDot.innerHTML = dgRingHtml(sev) + `<b>${n}</b>`;
    }
  }
  if (now && dg.by && dgStay(dg)) dgShowAll(dgFreshList(dg));
}
const dgGreenEnd = () => { if (dgGreen) { dgGreen = null; dgDotSync(); } };                  // the flash is over, or its ring was hidden: the ring goes
function dgRingHtml(sev) {                                                                 // the two halves of the ring; without diag-ring.js — two plain circles
  const a = typeof dgRingArt === 'function' ? dgRingArt(sev) : null;
  return a ? `<i style="background-image:url(${a.a})"></i><i style="background-image:url(${a.b})"></i>` : '<i class="plain"></i><i class="plain"></i>';
}
function dgPhrase(m) {                                                                     // the short phrase; when it does not name the place, the word of the code goes first
  const l = dgLine(m.line - 1), word = m.col > 0 && m.endLine === m.line ? l.slice(...dgSpan(m, l)) : '';
  return (/^[\w$.]{1,40}$/.test(word) && !m.short.includes(word) && m.short !== esc(dgText(m)) ? `<b>${word}</b>: ` : '') + m.short;
}
function dgFullHtml(m) {                                                                   // the short phrase, the names it lacks, the message as it came
  const text = dgText(m), mis = /missing the following properties from type .*?: ([\w$]+(?:, (?!and \d)[\w$]+)*)(?:, and (\d+) more)?/.exec(text);
  const names = mis ? `<div class="nm">${mis[1].split(', ').map(n => `<span>${esc(n)}</span>`).join('')}${mis[2] ? `<u>ещё ${mis[2]}</u>` : ''}</div>` : '';
  const raw = text.split(/(?<![\p{L}\p{N}])'(.+?)'(?![\p{L}\p{N}])/u).map((t, i) => i % 2 ? `<q>${esc(t)}</q>` : esc(t)).join('');   // code inside the message keeps the face of code
  return m.short === esc(text) ? `<div class="hd">${raw}</div>${names}` : `<div class="hd">${dgPhrase(m)}</div>${names}<div class="raw">${raw}</div>`;
}
const dgSev = m => m.sev === 'warn' ? 'warn' : 'error';
function dgLay(list, all) {                                                                // the layer: {html, items, ways: of the sparks, ty: top of the texts}; list: the one error, or all of them; reads first, the rest is arithmetic
  const h = hl.firstElementChild.getBoundingClientRect(), f = edBody.getBoundingClientRect(), dot = dgDot && dgDot.getBoundingClientRect(), d = dot || { left: f.left, top: f.bottom };
  const free = f.left + GUT, over = free < 330, col = over ? 372 : free;                   // the column ends where the code begins; no room there: it lies over the code on a dark ground of its own
  const x = (col - 40) / 2 + 14, y = Math.max(104, innerHeight * .17), ty = y + DG_R + 42;
  const lineY = m => h.top + (m.line - 1 - hlTop + .5) * LH, seen = m => { const i = m.line - 1 - hlTop, Y = lineY(m); return i >= 0 && i < hl.children.length && Y > f.top && Y < f.bottom; };
  const items = all ? [...list.filter(seen), ...list.filter(m => !seen(m))].slice(0, DG_MAX) : list, st = Math.min(50, 250 / items.length);   // the lines in view first
  let ovals = '', texts = '';
  const spots = items.map((m, k) => {
    const l = dgLine(m.line - 1), Y = lineY(m), sev = dgSev(m), o = { x: -99, y: -99, sev, hot: !all, out: true, p: { x: 34, y: ty + 11 + k * DG_STEP } };
    const place = dgPlace(m, l), [a, b] = place || [0, 0];
    const wx = h.left + colX(l, a), x0 = Math.max(f.left, wx), x1 = Math.min(f.right, Math.max(wx + CHW, h.left + colX(l, b)));
    if (place && seen(m) && x1 > x0 && !(over && x0 < col)) {                              // the place has a text, is in view and not under the column
      const w = x1 - x0 + CHW * 4.4, H = Math.max(26, LH * 1.7); o.out = false; o.x = x0 - CHW * 2.2; o.y = Y;
      ovals += `<div class="dg-ov ${sev}" data-i="${k}" style="left:${o.x.toFixed(1)}px;top:${(Y - H / 2).toFixed(1)}px;width:${w.toFixed(1)}px;height:${H.toFixed(1)}px;--i:${k}"><u><i style="--s:${Math.ceil(w)}px"></i></u>`
        + (all ? `<s style="left:${(CHW * 2.2 - 1).toFixed(1)}px;width:${(x1 - x0).toFixed(1)}px;text-indent:${(wx - x0).toFixed(1)}px;line-height:${(H - 2).toFixed(1)}px">${esc(l.slice(a, b))}</s>` : '') + '</div>';   // the word once more, bright: the code under it is dim
    }
    if (all) texts += `<div class="dg-ph ${sev}${seen(m) ? '' : ' far'}" data-i="${k}" style="top:${ty - 9 + k * DG_STEP}px;--i:${k}"><span>${dgPhrase(m)}</span>${seen(m) ? '' : `<small>стр. ${m.line}</small>`}</div>`;
    return o;
  });
  const sev = list.some(m => dgSev(m) === 'error') ? 'error' : 'warn', art = typeof dgRingArt === 'function' ? dgRingArt(sev) : {};
  const got = typeof dgWiresArt === 'function' ? dgWiresArt(spots, { x, y, r: DG_R }, col - 62, DG_WIRES) : { html: '', d: [] };
  const ways = got.d.filter(w => w.length).map(w => { const q = w[0].match(/-?[\d.]+/g).map(Number); return Array.from({ length: 13 }, (_, s) => { const t = s / 12, v = 1 - t; return [0, 1].map(o => v * v * v * q[o] + 3 * v * v * t * q[o + 2] + 3 * v * t * t * q[o + 4] + t * t * t * q[o + 6]); }); });   // a spark goes along a thread of each error
  if (all && list.length > items.length) texts += `<div class="dg-rest" style="top:${ty + items.length * DG_STEP}px">ещё ${list.length - items.length}</div>`;
  const html = `<div style="--st:${st}ms;--dgw:${col - 116}px">` + (over ? '<div id="dgBack"></div>' : '') + `<div id="dgWay" style="transform-origin:${x}px ${y}px">${got.html}</div>` + ovals
    + `<div id="dgRing" style="left:${x - DG_R}px;top:${y - DG_R}px;--fx:${(d.left + 11 - x).toFixed(0)}px;--fy:${(d.top + 11 - y).toFixed(0)}px"><em style="background:${art.glow || 'none'}"></em>${dgRingHtml(sev)}<b>${all ? list.length : dgList(cur.dg).length}</b></div>` + texts
    + (all ? '' : `<div class="dg-end" style="left:34px;top:${ty + 11}px"></div>`) + `<div id="dgFull" style="top:${ty}px;max-height:${Math.max(60, innerHeight - ty - 16)}px">${all ? '' : dgFullHtml(list[0])}</div>` + ways.map(() => '<div class="dg-sp"></div>').join('') + '</div>';
  return { html, sev, items, ways, ty };
}
const dgBox = () => [edBody.scrollTop, edBody.scrollLeft, edBody.clientWidth, edBody.clientHeight].join();
const dgMoved = () => { if (dgOn && dgOn.box !== dgBox()) dgOff(); };                       // the notice of a scroll or a size may come late, about what was there before the picture: then it stays
function dgPut(lay, on) {                                                                  // the picture is written, on: what it is
  if (!dgLayer) {
    dgLayer = dgEl('div', 'dgShow'); $('peek').before(dgLayer);
    dgLayer.addEventListener('mouseover', e => { if (!dgOn) return; const p = e.target.closest('.dg-ph'); if (p) dgEnter(dgOn.items[p.dataset.i]); else if (dgOn.m && e.target.closest('#dgFull')) dgEnter(dgOn.m); });
    dgLayer.addEventListener('mouseleave', dgLeave);
    dgLayer.addEventListener('mousedown', e => e.preventDefault());                        // the focus stays in the code
    dgLayer.addEventListener('wheel', e => { if (e.ctrlKey) return; const u = e.deltaMode === 1 ? LH : 1; edBody.scrollTop += e.deltaY * u; edBody.scrollLeft += e.deltaX * u; }, { passive: true });   // over the texts the wheel is the code's; the scroll takes the picture away (dgMoved)
    dgLayer.addEventListener('click', e => { const p = dgOn && e.target.closest('.dg-ph'); if (p) dgGo(dgOn.items[p.dataset.i]); });
  }
  const root = document.documentElement.classList, box = dgBox();                          // read before the writes
  if (!dgOn) addEventListener('keydown', dgEsc, true); else if (dgOn.m && on.items) root.remove('dg-peek');
  dgLayer.className = lay.sev + (on.items ? ' all' : ''); dgLayer.innerHTML = lay.html;
  root.add(on.items ? 'dg-show' : 'dg-peek');
  dgOn = Object.assign(on, { doc: cur, by: cur.dg.by, edit: cur.dg.edit, box });
  if (!matchMedia('(prefers-reduced-motion: reduce)').matches) dgLayer.querySelectorAll('.dg-sp').forEach((e, k) => e.animate(lay.ways[k].map((p, i) => ({ transform: `translate(${p[0].toFixed(1)}px,${p[1].toFixed(1)}px)`, opacity: i && i < 12 ? .9 : 0 })), { duration: 3200 + k * 260, delay: k * 420, iterations: Infinity }));
}
function dgOff() {                                                                         // one class; the empty layer follows when the fade is over
  dgIn = null; if (!dgOn) return; dgOn = null;
  document.documentElement.classList.remove('dg-peek', 'dg-show'); removeEventListener('keydown', dgEsc, true);
  dgWait(140, () => { dgLayer.textContent = ''; });
}
const dgWait = (ms, f = dgOff) => { clearTimeout(dgTm); dgTm = setTimeout(f, ms); };
const dgHush = () => { dgActs++; if (dgOn) { dgHeld = dgIn; dgOff(); } };                             // a key or a click: he is at the code now
const dgEsc = e => {                                                                       // on the window while a picture stands; the show takes the key, but never from a program in the terminal or a field
  if (e.key !== 'Escape') return; const own = dgOn && dgOn.items && [ta, document.body].includes(document.activeElement);
  dgHush(); if (own) { e.preventDefault(); e.stopImmediatePropagation(); }
};
/* the mouse is on an error, in the code or by its text: the picture stays; it has left: a while more */
function dgEnter(m) { dgIn = m; clearTimeout(dgTm); if (dgOn.items) dgOpen(dgOn.items.indexOf(m)); }
function dgLeave() {
  if (!dgIn) return; dgIn = null; if (!dgOn) return;
  if (dgOn.items) dgOpen(-1); dgWait(Math.max(DG_T.linger, (dgOn.till || 0) - performance.now()));
}
function dgPeek(at) {                                                                      // from spotHover, once per frame: the mouse came to an error, went to another, left
  const m = dgHit(at), src = m && (m.from || m);
  if (!m) { dgHeld = null; dgLeave(); return; }
  if (dgOn && dgOn.items) {                                                                // the show stands: the phrase of this error, if it has one
    const it = dgOn.items.find(o => o === src || o.line === src.line && o.col === src.col && o.short === src.short);
    if (!it) dgLeave(); else if (it !== dgIn) dgEnter(it); return;
  }
  if (m === dgHeld) return; dgHeld = null;
  if (dgOn && dgOn.m === m) { if (!dgIn) dgEnter(m); return; }
  clearTimeout(dgTm); dgPut(dgLay([src.line - 1 >= hlTop ? src : Object.assign({}, m, { short: src.short })]), { m }); dgIn = m;   // over several lines and its first is out of view: the oval is on the line under the mouse
}
function dgShowAll(list = dgList(cur && cur.dg)) {                                         // the whole show; list: after a save, the fresh answers
  if (!list.length) return;
  const lay = dgLay(list, true); dgPut(lay, { items: lay.items, i: -1, ty: lay.ty, till: performance.now() + DG_T.hold });
  dgIn = dgHeld = null; dgWait(DG_T.hold);
}
/* has he stayed where he was at the save: no key or click in the code, no other file, no scroll; by what he does, the services may take seconds */
let dgActs = 0, dgDoc = null;                                                              // dgActs: keys and clicks in the code, changes of the file
const dgMark = dg => { dg.at0 = [dgActs, edBody.scrollTop, edBody.scrollLeft].join(); };
const dgStay = dg => dg.at0 === [dgActs, edBody.scrollTop, edBody.scrollLeft].join();
function dgShowFresh(d, dg) {                                                              // diag.js: both sources have said their last word about a save; the show, or the green flash when the last error is gone, comes with the draw of these answers
  if (d === cur && dg.show && (dg.by ? dgStay(dg) && performance.now() - dg.t0 <= DG_T.late : dg.had && dg.got.length === DG_SRC.length)) { dgFresh = dg; queueDraw(); }
}
function dgOpen(i) {                                                                       // phrase i in full over the list, -1: none; the list itself never moves
  if (dgOn.i === i) return;
  for (const k of [dgOn.i, i]) if (k >= 0) for (const e of dgLayer.querySelectorAll(`[data-i="${k}"]`)) e.classList.toggle('on', k === i);
  dgOn.i = i; dgLayer.classList.toggle('has', i >= 0); if (i < 0) return;
  const m = dgOn.items[i], t = dgOn.ty + i * DG_STEP, up = i > 2 && innerHeight - t < 240, f = $('dgFull');   // little room below: it grows up
  f.className = dgSev(m); f.innerHTML = dgFullHtml(m);
  f.style.cssText = up ? `bottom:${innerHeight - t - 22}px;max-height:${t}px` : `top:${t}px;max-height:${Math.max(60, innerHeight - t - 16)}px`;
}
function dgGo(m) {                                                                         // a click on a phrase: to its line, the caret on the error
  dgOff(); gotoLine(m.line);
  if (m.col > 1 && m.line <= nLines) { const p = starts[m.line - 1] + Math.min(m.col - 1, dgLine(m.line - 1).length); ta.setSelectionRange(p, p); reveal(); draw(); }
}
drawAfter.push(dgDotSync);
spotHover.push(dgPeek);
ta.addEventListener('keydown', e => { if (!DG_MOD.has(e.key) && !((e.metaKey || e.ctrlKey) && /^[sы]$/i.test(e.key))) dgHush(); });
ta.addEventListener('mousedown', dgHush);
edBody.addEventListener('scroll', dgMoved, { passive: true });
addEventListener('resize', dgOff);
new ResizeObserver(dgMoved).observe(edBody);                                                 // the field's height, the whole-window code: without the window's event
