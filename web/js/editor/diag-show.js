// The errors of the file (owner, 2026-12-25): #dgDot — a small still ring with the count under the lower left corner of the code; the window of one
// error (#dgPop) while the mouse is on its place: the full text right of it, over the code, and an oval round the word; it stays for DG_T.linger after the mouse
// has left; the show of all of them («all»), after a save with errors and on a click on the small ring: the code goes dim, up to six ovals and phrases left of the code
// on a dark ground, threads to a ring with the count, a phrase under the mouse has its full text in the same window right of the list, which stays whole; it goes by itself after DG_T.hold, by a click in the code or a key; a scroll leaves it. A click on a phrase
// goes to its line and leaves the window of that error there (dgPin) with no time of its own: it goes when he does something in the code.
// The messages come from diag.js only (`dgList`, `dgHit`); the short phrase is m.short (diag-short.js), the ring and the threads dgRingArt, dgWiresArt (diag-ring.js).
// Cheap by construction: a few reads, then one write of the layer and one class; nothing is measured after the write and nothing asks for
// frames. What moves is opacity / transform / rotate of ready nodes (css/editor/diag-show.css): the ring's two halves, the arc of the oval, the spark.
// A scroll: what stands in the code (#dgMove, cut by the code window) rides by one transform per event; one thread of each error is given its new end by one scale
// (dgBend, diag-ring.js) and catches up by a css transition, the other threads and the sparks are out till DG_T.still after the last event. Nothing is drawn anew.
// One timer, dgTm: the end of a scroll, how long the picture stays, then the fade. The layer lies over everything of the editor and takes the mouse by its texts only; at rest it is empty.
const DG_WIRES = 3, DG_R = 52, DG_MAX = 6, DG_STEP = 40, DG_POP = [460, 280, 190];                                  // threads of one error; the ring's radius; phrases of the show and the px from one to the next; the window of one error: its widest, the least room right of the error and below it
const DG_T = { hold: 60000, linger: 2000, still: 150, late: 15000 };                         // ms: the show with nobody touching it; after the mouse has left an error or a text; no scroll for so long: it is over; answers later than that bring no show, nor do any after he has gone on (dgStay)
const dgEl = (tag, id) => { const e = document.createElement(tag); e.id = id; return e; };
let dgLayer = null, dgDot = null, dgDotWas = '', dgTm = 0, dgFresh = null, dgGreen = null;   // dgFresh: the answers whose show waits for the next draw; dgGreen: the answers «no errors any more» while the ring flashes about them
let dgPick = false;                                                                        // the mouse is held down on the text of the window: it selects, nothing else opens
let dgOn = null, dgIn = null, dgHeld = null, dgPin = null;                                  // dgOn: what is shown, {m, list: the errors in its window} or {items, i: the open phrase, ty, till}, with {doc, by, edit}; dgIn: the error the mouse is on, in the code or by its text; dgHeld: put away by a key or a click, quiet till the mouse leaves its place; dgPin: the error chosen by a click on its phrase, its window stays till he goes on

function dgDotSync() {                                                                     // after each draw(): the count; one comparison when nothing changed
  const dg = cur && cur.dg, list = dgList(dg), f = dgFresh, now = f && f === dg && dg.edit < 0 && !cur.dirty && !gitOpen && $('pal').hidden && $('peek').hidden; dgFresh = null;
  if (cur !== dgDoc) { dgDoc = cur; dgActs++; }
  if (dgGreen !== dg) dgGreen = null;                                                        // another file, another save
  if (now && !dg.by && !matchMedia('(prefers-reduced-motion: reduce)').matches) dgGreen = dg;
  const key = list.length ? (list.some(m => m.sev === 'error') ? 'error ' : 'warn ') + list.length : dg && dg === dgGreen ? 'ok ' : '';
  if (dgOn && (dgOn.doc !== cur || !dg || dgOn.by !== dg.by || dgOn.edit !== dg.edit)) {
    const p = dgPin && dgOn.doc === cur && dg && dg.edit < 0 && list.find(m => dgSame(m, dgPin));   // new answers with the chosen error still among them: its window stays
    if (p) { dgPin = p; dgPop(p); } else dgOff();
  }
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
function dgLay(list) {                                                                     // the show: {html, items, live: the places and their threads, for the sparks and a scroll, ty: top of the texts}; reads first, the rest is arithmetic
  const h = hl.firstElementChild.getBoundingClientRect(), f = edBody.getBoundingClientRect(), dot = dgDot && dgDot.getBoundingClientRect(), d = dot || { left: f.left, top: f.bottom };
  const free = f.left + GUT, over = free < 330, col = over ? 372 : free;                   // the column ends where the code begins; no room there: it lies over the code on a dark ground of its own
  const x = (col - 40) / 2 + 14, y = Math.max(104, innerHeight * .17), ty = y + DG_R + 42;
  const lineY = m => h.top + (m.line - 1 - hlTop + .5) * LH, seen = m => { const Y = lineY(m); return Y > f.top && Y < f.bottom; };
  const items = [...list.filter(seen), ...list.filter(m => !seen(m))].slice(0, DG_MAX), st = Math.min(50, 250 / items.length);   // the lines in view first
  let ovals = '', texts = '';
  const spots = items.map((m, k) => {
    const l = dgLine(m.line - 1), Y = lineY(m), sev = dgSev(m), o = { x: -99, y: -99, sev, out: true, p: { x: 34, y: ty + 11 + k * DG_STEP } };
    const place = dgPlace(m, l), [a, b] = place || [0, 0];
    const wx = h.left + colX(l, a), x1 = Math.max(wx + CHW, h.left + colX(l, b));
    if (place && !(over && wx < col)) {                                         // the place has a text and is not under the column; out of view it waits outside of #dgClip for a scroll
      Object.assign(o, dgEnd({ x: wx - CHW * 2.2, r: x1, y: Y }, f), { out: false, place: { x: wx - CHW * 2.2, r: x1, y: Y } });
      ovals += dgOval(wx, x1, Y, sev, k, `<s style="left:${(CHW * 2.2 - 1).toFixed(1)}px;width:${(x1 - wx).toFixed(1)}px;line-height:${(dgOvalH() - 2).toFixed(1)}px">${esc(l.slice(a, b))}</s>`);   // the word once more, bright: the code under it is dim
    }
    texts += `<div class="dg-ph ${sev}${seen(m) ? '' : ' far'}" data-i="${k}" style="top:${ty - 9 + k * DG_STEP}px;--i:${k}"><span>${dgPhrase(m)}</span><small>стр. ${m.line}</small></div>`;
    return o;
  });
  const sev = list.some(m => dgSev(m) === 'error') ? 'error' : 'warn', art = typeof dgRingArt === 'function' ? dgRingArt(sev) : {};
  const ring = { x, y, r: DG_R, h: innerHeight }, got = typeof dgWiresArt === 'function' ? dgWiresArt(spots, ring, col - 62, DG_WIRES) : { html: '', t: [] };
  if (list.length > items.length) texts += `<div class="dg-rest" style="top:${ty + items.length * DG_STEP}px">ещё ${list.length - items.length}</div>`;
  const html = `<div style="--st:${st}ms;--dgw:${col - 116}px">` + (over ? '<div id="dgBack"></div>' : `<div id="dgShade" style="top:${y - DG_R - 40}px;width:${col - 30}px;height:${ty + (items.length + (list.length > items.length ? 1 : 0)) * DG_STEP - y + DG_R + 71}px"></div>`) + `<div id="dgWay" style="transform-origin:${x}px ${y}px">${got.html}<div id="dgSp">${spots.map(() => '<div class="dg-sp"></div>').join('')}</div></div>` + dgFrame(f, ovals)
    + `<div id="dgRing" style="left:${x - DG_R}px;top:${y - DG_R}px;--fx:${(d.left + 11 - x).toFixed(0)}px;--fy:${(d.top + 11 - y).toFixed(0)}px"><em style="background:${art.glow || 'none'}"></em>${dgRingHtml(sev)}<b>${list.length}</b></div>` + texts
    + `<div id="dgPop"></div></div>`;
  return { html, live: { f, places: spots.map(o => o.place), t: got.t, left: col - (over ? 40 : 0) }, sev, items, ty };
}
const dgFrame = (f, inn) => `<div id="dgClip" style="left:${f.left}px;top:${f.top}px;width:${f.width}px;height:${f.height}px"><div id="dgMove" style="left:${-f.left}px;top:${-f.top}px">${inn}</div></div>`;   // the code window; inside it the px of the page
function dgEnd(q, f, dx = 0, dy = 0) {                                                       // where the thread to place q ends when the code has gone by dx, dy: at its left edge, never out of the code window f; gone: the place is out of view
  const x = q.x + dx, y = q.y + dy, X = Math.min(f.right, Math.max(f.left, x)), Y = Math.min(f.bottom, Math.max(f.top, y));
  return { x: X, y: Y, gone: Y !== y || x > f.right || q.r + dx < f.left };
}
const dgOvalH = () => Math.max(26, LH * 1.7);
const dgOval = (x0, x1, Y, sev, k, inn = '') => { const w = x1 - x0 + CHW * 4.4, H = dgOvalH();   // round the place x0…x1 of the line whose middle is Y
  return `<div class="dg-ov ${sev}" data-i="${k}" style="left:${(x0 - CHW * 2.2).toFixed(1)}px;top:${(Y - H / 2).toFixed(1)}px;width:${w.toFixed(1)}px;height:${H.toFixed(1)}px;--i:${k}"><u><i style="--s:${Math.ceil(w)}px"></i></u>${inn}</div>`; };
const dgSame = (a, b) => a.line === b.line && a.col === b.col && a.short === b.short;
function dgBeside(m, l) {                                                                  // m and the other errors whose place on this line meets its own: one window for all of them
  const p = dgPlace(m, l);
  return [m, ...(cur.dg.by.get(m.line) || []).filter(o => { if (o === m || !m.col && o.col) return false; const q = dgPlace(o, l); return p && q ? q[0] < p[1] && p[0] < q[1] : !p && !q; })];
}
let dgFrom = null;                                                                         // where the keys were before a press on the text of the window took the focus away
const dgBack = () => { if (dgFrom && document.activeElement === document.body) dgFrom.focus({ preventScroll: true }); };
const dgTypes = e => e.metaKey || e.ctrlKey ? e.getModifierState('AltGraph') || /^Key[VX]$/.test(e.code) : e.key.length === 1 || /^(Enter|Backspace|Delete|Tab|Dead)$/.test(e.key);
function dgType(e) {                                                                       // a key of typing while the window holds the focus off: the picture goes, the key goes where the keys were — to its own handlers, then as the browser types it
  if (e.defaultPrevented) return;                                                          // a shortcut of the editor has had it already
  const to = dgFrom; if (!to || to === document.body || document.activeElement !== document.body || !dgTypes(e)) return;
  dgHush(); to.focus({ preventScroll: true }); if (document.activeElement !== to) return;
  if ((e.altKey || e.ctrlKey || e.metaKey) && !e.getModifierState('AltGraph')) return;     // a combination is never sent twice: the browser does the rest (paste, a character by Option)
  e.stopImmediatePropagation(); if (!to.dispatchEvent(new KeyboardEvent('keydown', e))) e.preventDefault();
}
function dgPop(m) {                                                                        // the window of one error: right of it, level with its line; no room there — under the line, at the right edge of the code; low in the code it grows up. Never out of the code window, never on the error. The line is out of view: nothing
  const h = hl.firstElementChild.getBoundingClientRect(), f = edBody.getBoundingClientRect(), l = dgLine(m.line - 1), list = dgBeside(m, l), place = dgPlace(m, l), c = Math.min(Math.max(0, m.col - 1), l.length), [a, b] = place || [c, c];
  const L = Math.max(0, f.left + GUT), R = Math.min(f.right, innerWidth) - 6, T = Math.max(0, f.top) + 4, B = Math.min(f.bottom, innerHeight) - 4, Y = h.top + (m.line - 1 - hlTop + .5) * LH, wx = h.left + colX(l, a);
  const x0 = Math.min(R, Math.max(f.left, wx)), x1 = Math.max(x0, Math.min(R, Math.max(wx + CHW, h.left + colX(l, b)))), left = x1 + CHW * 2.2 + 6, side = R - left >= DG_POP[1];
  const off = side ? -LH / 2 - 5 : dgOvalH() / 2 + 3, top = Math.max(T, Y + off), end = Math.min(B, Y - off), down = B - top >= DG_POP[2] || B - top >= end - T;   // off: from the middle of the line to the window's edge
  const seen = Y > f.top && Y < f.bottom && wx < R && h.left + colX(l, b) + CHW > f.left;
  const one = list.filter((o, i) => list.findIndex(q => q.short === o.short) === i).map(o => `<div class="one ${dgSev(o)}">${dgFullHtml(o.from || o)}</div>`).join('');
  const html = !seen ? '' : (place ? dgOval(x0, x1, Y, dgSev(m), 0) : '') + `<div id="dgPop" style="${side ? `left:${left.toFixed(1)}px` : `right:${(innerWidth - R).toFixed(1)}px`};${down ? `top:${top.toFixed(1)}px` : `bottom:${(innerHeight - end).toFixed(1)}px`};max-width:${Math.min(DG_POP[0], side ? R - left : R - L).toFixed(1)}px;max-height:${(down ? B - top : end - T).toFixed(1)}px">${one}</div>`;
  clearTimeout(dgTm); dgPut({ html: dgFrame(f, html), sev: dgSev(m), live: { f, y: Y } }, { m, list });
}
const dgAt = () => [edBody.scrollTop, edBody.scrollLeft], dgSize = () => edBody.clientWidth + ' ' + edBody.clientHeight;
const dgSized = () => { if (dgOn && dgOn.size !== dgSize()) dgOff(); };                    // the notice of a scroll or a size may come late, about what was there before the picture: then it stays
function dgMoved() {                                                                       // a scroll of the code, once per frame: no layout is read but the scroll itself
  const o = dgOn; if (!o) return; const at = dgAt(); if (at.join() === o.now.join()) return;
  if (!o.items && !dgPin) return dgOff();                                                  // the window of the error under the mouse goes at once
  const dx = o.at[1] - at[1], dy = o.at[0] - at[0], w = o.live; o.now = at; dgWait(DG_T.still, dgStill);
  if (!o.ride) { o.ride = true; dgLayer.classList.add('ride'); }
  $('dgMove').style.transform = `translate(${dx}px,${dy}px)`;
  if (o.items) return dgThreads(o, '.lv');
  const Y = w.y + dy, out = Y < w.f.top || Y > w.f.bottom; if (out !== !!w.out) $('dgClip').classList.toggle('out', w.out = out);   // its line has left the view: the window waits, unseen, for it to come back
}
function dgThreads(o, sel) {                                                               // the threads sel of each error: to where its place is now; no layout is read
  o.live.places.forEach((q, k) => {
    const g = q && dgLayer.querySelector(`.ths[data-k="${k}"]`); if (!g) return;
    const e = dgEnd(q, o.live.f, o.at[1] - o.now[1], o.at[0] - o.now[0]); if (e.gone !== g.classList.contains('gone')) g.classList.toggle('gone', e.gone);
    for (const p of g.querySelectorAll(sel)) { const v = dgBend(o.live.t[k][p.dataset.t], e.x, e.y); if (p.dataset.v !== v) p.style.transform = p.dataset.v = v; }
  });
}
function dgStill() {                                                                       // the scroll is over: the other threads and the sparks are back at the new places
  const o = dgOn; o.ride = false;
  if (o.items) {
    dgThreads(o, '.th'); dgSparks(o); const { f, places } = o.live, dy = o.at[0] - o.now[0], h = hl.firstElementChild.getBoundingClientRect().top;
    dgLayer.querySelectorAll('.dg-ph').forEach((e, k) => { const Y = places[k] ? places[k].y + dy : h + (o.items[k].line - 1 - hlTop + .5) * LH; e.classList.toggle('far', Y < f.top || Y > f.bottom); });
    dgLayer.classList.remove('ride'); o.till = performance.now() + DG_T.hold; if (!dgIn) dgOn.i < 0 ? dgWait(DG_T.hold) : dgWait(DG_T.linger, dgShut); return;
  }
  dgLayer.classList.remove('ride'); if (o.m !== dgPin) return dgPop(dgPin);                  // the window of another error rode over the chosen one: here the layout may be read
  if (o.live.out) return;
  const p = $('dgPop'), r = p && p.getBoundingClientRect(), f = o.live.f;                  // the chosen window is cut by the edge of the code now: it takes its place anew
  if (!r || r.top < f.top || r.bottom > f.bottom || r.left < f.left || r.right > f.right) dgPop(dgPin);
}
function dgSparks(o) {                                                                     // a spark goes along the first thread of each error in view
  if (!o.items || matchMedia('(prefers-reduced-motion: reduce)').matches) return;
  dgLayer.querySelectorAll('.dg-sp').forEach((s, k) => {
    s.getAnimations().forEach(a => a.cancel()); const q = o.live.places[k], t = q && o.live.t[k] && o.live.t[k][0], e = q && dgEnd(q, o.live.f, o.at[1] - o.now[1], o.at[0] - o.now[0]); if (!t || e.gone) return;
    const [a, b, c, z] = t.p, [sx, sy] = dgScale(t, e.x, e.y), keys = Array.from({ length: 13 }, (_, i) => {
      const u = i / 12, v = 1 - u, at = n => v * v * v * a[n] + 3 * v * v * u * b[n] + 3 * v * u * u * c[n] + u * u * u * z[n];
      return { transform: `translate(${(z[0] + (at(0) - z[0]) * sx).toFixed(1)}px,${(z[1] + (at(1) - z[1]) * sy).toFixed(1)}px)`, opacity: i && i < 12 ? .9 : 0 };
    });
    s.animate(keys, { duration: 3200 + k * 260, delay: k * 420, iterations: Infinity });
  });
}
function dgPut(lay, on) {                                                                  // the picture is written, on: what it is
  if (!dgLayer) {
    dgLayer = dgEl('div', 'dgShow'); $('peek').before(dgLayer);
    dgLayer.addEventListener('mouseover', e => { if (!dgOn || dgPick) return; const p = e.target.closest('.dg-ph'); if (p) dgEnter(dgOn.items[p.dataset.i]); else if (e.target.closest('#dgPop')) dgEnter(dgOn.m || dgOn.items[dgOn.i]); });
    dgLayer.addEventListener('mouseleave', dgLeave);
    dgLayer.addEventListener('mousedown', e => {                                           // the text of the window can be selected; elsewhere the focus stays where it is
      if (!e.target.closest('#dgPop')) return e.preventDefault();
      dgPick = true; const a = document.activeElement; if (a !== document.body || !dgLayer.contains(getSelection().anchorNode)) dgFrom = a;
    });
    addEventListener('mouseup', e => { if (!dgPick) return; dgPick = false; if (dgOn && !dgLayer.contains(e.target)) dgLeave(); if (getSelection().isCollapsed) dgBack(); });
    dgLayer.addEventListener('wheel', e => { if (e.ctrlKey) return; const p = e.target.closest('#dgPop'); if (p && p.scrollHeight > p.clientHeight) return; const u = e.deltaMode === 1 ? LH : 1; edBody.scrollTop += e.deltaY * u; edBody.scrollLeft += e.deltaX * u; }, { passive: true });   // over the texts the wheel is the code's; the picture hears of it by the scroll (dgMoved); a text longer than its window scrolls by itself
    dgLayer.addEventListener('click', e => { const p = dgOn && e.target.closest('.dg-ph'); if (p) dgGo(dgOn.items[p.dataset.i]); });
  }
  const root = document.documentElement.classList, at = dgAt(), size = dgSize();                          // read before the writes
  if (!dgOn) addEventListener('keydown', dgEsc, true);
  dgLayer.className = lay.sev + (on.items ? ' all' : ' pop'); dgLayer.innerHTML = lay.html;
  if (on.items) root.add('dg-show');
  dgOn = Object.assign(on, { doc: cur, by: cur.dg.by, edit: cur.dg.edit, at, now: at, size, ride: false, live: lay.live });
  dgSparks(dgOn);
}
function dgOff() {                                                                         // one class; the empty layer follows when the fade is over
  dgIn = dgPin = null; dgPick = false; if (!dgOn) return; dgOn = null;
  if (dgLayer.contains(getSelection().anchorNode)) { getSelection().removeAllRanges(); dgBack(); }   // the keys are back where they were
  dgFrom = null;
  document.documentElement.classList.remove('dg-show'); dgLayer.classList.remove('pop'); removeEventListener('keydown', dgEsc, true);
  dgWait(140, () => { dgLayer.textContent = ''; });
}
const dgWait = (ms, f = dgOff) => { clearTimeout(dgTm); dgTm = setTimeout(f, ms); };
const dgHush = () => { dgActs++; if (dgOn) { dgHeld = dgLayer.matches(':hover') ? null : dgIn; dgOff(); } };                             // a key or a click: he is at the code now
const dgEsc = e => {                                                                       // on the window while a picture stands; the show and the chosen window take the key, but never from a program in the terminal or a field
  if (e.key !== 'Escape') return dgType(e); const own = dgOn && (dgOn.items || dgPin) && [ta, document.body].includes(document.activeElement);
  dgHush(); if (own) { e.preventDefault(); e.stopImmediatePropagation(); }
};
/* the mouse is on an error, in the code or by its text: the picture stays; it has left: a while more */
function dgEnter(m) { dgIn = m; if (!dgOn.ride) clearTimeout(dgTm); if (dgOn.items) dgOpen(dgOn.items.indexOf(m)); }
function dgLeave() {
  if (!dgIn || dgPick) return; dgIn = null; if (!dgOn) return;
  if (dgOn.items) { if (!dgOn.ride) dgWait(DG_T.linger, dgShut); }
  else if (dgOn.m !== dgPin) dgWait(DG_T.linger, () => dgPin ? dgPop(dgPin) : dgOff());    // the window of another error over the chosen one: that one comes back
}
const dgShut = () => { dgOpen(-1); dgWait(Math.max(0, dgOn.till - performance.now())); };   // the window of a phrase goes, then the rest of the show's time
function dgPeek(at) {                                                                      // from spotHover, once per frame: the mouse came to an error, went to another, left
  if (dgPick) return;
  const m = dgHit(at), src = m && (m.from || m);
  if (!m) { dgHeld = null; dgLeave(); return; }
  if (dgOn && dgOn.items) {                                                                // the show stands: the phrase of this error, if it has one
    const it = dgOn.items.find(o => dgSame(o, src));
    if (!it) dgLeave(); else if (it !== dgIn) dgEnter(it); return;
  }
  if (m === dgHeld) return; dgHeld = null;
  if (dgOn && dgOn.list.includes(m)) { if (!dgIn) dgEnter(m); return; }
  dgPop(m); dgIn = m;                                                                      // over several lines: at the line under the mouse
}
function dgShowAll(list = dgList(cur && cur.dg)) {                                         // the whole show; list: after a save, the fresh answers
  if (!list.length) return;
  const lay = dgLay(list); dgPut(lay, { items: lay.items, i: -1, ty: lay.ty, till: performance.now() + DG_T.hold });
  dgIn = dgHeld = dgPin = null; dgWait(DG_T.hold);
}
/* has he stayed where he was at the save: no key or click in the code, no other file, no scroll; by what he does, the services may take seconds */
let dgActs = 0, dgDoc = null;                                                              // dgActs: keys and clicks in the code, changes of the file
const dgMark = dg => { dg.at0 = [dgActs, edBody.scrollTop, edBody.scrollLeft].join(); };
const dgStay = dg => dg.at0 === [dgActs, edBody.scrollTop, edBody.scrollLeft].join();
function dgShowFresh(d, dg) {                                                              // diag.js: both sources have said their last word about a save; the show, or the green flash when the last error is gone, comes with the draw of these answers
  if (d === cur && dg.show && (dg.by ? dgStay(dg) && performance.now() - dg.t0 <= DG_T.late : dg.had && dg.got.length === DG_SRC.length)) { dgFresh = dg; queueDraw(); }
}
function dgOpen(i) {                                                                       // the window of phrase i, -1: none: right of the list, level with the phrase, over the code; the list never moves and stays whole
  if (dgOn.i === i) return;
  for (const k of [dgOn.i, i]) if (k >= 0) for (const e of dgLayer.querySelectorAll(`[data-i="${k}"]`)) e.classList.toggle('on', k === i);
  dgOn.i = i; dgLayer.classList.toggle('has', i >= 0); if (i < 0) return;
  const m = dgOn.items[i], p = $('dgPop'), { f, left } = dgOn.live, low = innerHeight - 12, o = dgLayer.querySelector(`.dg-ov[data-i="${i}"]`);
  p.innerHTML = `<div class="one ${dgSev(m)}">${dgFullHtml(m)}</div>`;
  p.style.cssText = `left:${left}px;top:0;max-width:${Math.min(DG_POP[0], Math.min(f.right, innerWidth) - 6 - left)}px;max-height:${low - 12}px`;
  const w = p.offsetWidth, h = p.offsetHeight, q = o && o.getBoundingClientRect(); let y = Math.min(dgOn.ty + i * DG_STEP - 6, low - h);   // the one measure, when a phrase opens: it must not lie on the oval of its own error
  if (q && q.bottom > f.top && q.top < f.bottom && q.left < left + w && q.right > left && q.bottom > y && q.top < y + h) y = q.bottom + 6 + h <= low ? q.bottom + 6 : Math.max(4, q.top - 6 - h);
  p.style.top = y + 'px';
}
function dgGo(m) {                                                                         // a click on a phrase: to its line, the caret on the error, its window there till he goes on
  dgOff(); gotoLine(m.line);
  if (m.col > 1 && m.line <= nLines) { const p = starts[m.line - 1] + Math.min(m.col - 1, dgLine(m.line - 1).length); ta.setSelectionRange(p, p); reveal(); draw(); }
  if (m.line <= nLines) { dgPin = m; dgPop(m); }
}
drawAfter.push(dgDotSync);
spotHover.push(dgPeek);
ta.addEventListener('keydown', e => { if (!DG_MOD.has(e.key) && !((e.metaKey || e.ctrlKey) && /^[sы]$/i.test(e.key))) dgHush(); });
ta.addEventListener('mousedown', dgHush);
edBody.addEventListener('scroll', dgMoved, { passive: true, capture: true });               // before the others write their styles: the scroll is read with nothing to lay out
addEventListener('resize', dgOff);
new ResizeObserver(dgSized).observe(edBody);                                                 // the field's height, the whole-window code: without the window's event
