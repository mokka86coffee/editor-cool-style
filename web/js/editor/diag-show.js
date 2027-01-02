// The errors of the file (owner, 2026-12-25): #dgDot — a small still ring with the count under the lower left corner of the code; the window of one
// error (#dgPop) while the mouse is on its place: an oval round the word and the full text under it, over the code; it stays for DG_T.linger after the mouse
// has left; the show of all of them («all»), after a save that found an error (warnings alone do not open it) and on a click on the small ring: the code goes dim, up to six ovals and phrases left of the code
// on a dark ground, threads to a ring with the count, a phrase under the mouse opens the same window under its error; the error is out of view — 20 px right of the phrase; it goes by itself after DG_T.hold, by a click in the code or a key; a scroll leaves it. A click on a phrase
// goes to its line and leaves the window of that error there (dgPin) with no time of its own: it goes when he does something in the code.
// The messages come from diag.js only (`dgList`, `dgHit`); the short phrase is m.short (diag-short.js), the ring and the threads dgRingArt, dgWiresArt (diag-ring.js).
// Cheap by construction: a few reads, then one write of the layer and one class; nothing is measured after the write and nothing asks for
// frames. What moves is opacity / transform / rotate of ready nodes (css/editor/diag-show.css): the ring's two halves, the arc of the oval, the spark.
// A scroll: what stands in the code (#dgMove, cut by the code window) rides by one transform per event; the threads and the sparks go out at the first one
// (one class, .ride) and never move in sight: DG_T.back after the last event they are given their new ends by a scale (dgBend, diag-ring.js) and come back by opacity. Nothing is drawn anew.
// What is shown and when, the keys, the mouse, the times are here for every view. How it looks and where it goes is a view: DG_LOOK below, this one; another one adds itself to dgViews with an on() of its own
// and is taken while that says so (dgViewNow, asked after each draw). A view takes the rest from DG_LOOK: { ...DG_LOOK, … }.
// One timer, dgTm: the end of a scroll, how long the picture stays, then the fade. The layer lies over everything of the editor and takes the mouse by its texts only; at rest it is empty.
const DG_WIRES = 3, DG_R = 52, DG_MAX = 6, DG_STEP = 40, DG_POP = [460, 130], DG_GAP = [20, 9, 10];                                  // threads of one error; the ring's radius; phrases of the show and the px from one to the next; the window of one error: its widest, the least height under the line; its px from a phrase, from an oval, and to the left of the error: its text begins where the error does
const DG_LOOK = {                                                                          // a view
  lay: l => dgLay(l), ride: (o, dx, dy) => dgRide(o, dx, dy), still: o => dgBent(o), seat: o => dgSeat(o), sparks: o => dgSparks(o), go: m => dgGoTo(m),   // the show, a scroll under it, its end, the window of a phrase, the sparks; the way to an error
  gap: () => dgOvalH() / 2 + DG_GAP[1], side: DG_GAP[2], wide: DG_POP[0], code: false, cls: '', round: true, green: true,   // the window of one error: px from the middle of the line, px left of the word, the widest, the code of the error in it, a class of the layer, the oval; green: the flash «no errors any more»
  free() {},
};
const dgViews = [], dgViewNow = () => dgViews.find(v => v.on()) || DG_LOOK; let dgView = DG_LOOK;
const DG_T = { hold: 60000, linger: 2000, still: 150, back: 100, late: 15000 };                         // ms: the show with nobody touching it; after the mouse has left an error or a text; no scroll for so long: it is over (back: the same for the show, its threads are drawn again); answers later than that bring no show, nor do any after he has gone on (dgStay)
const dgEl = (tag, id) => { const e = document.createElement(tag); e.id = id; return e; };
let dgLayer = null, dgDot = null, dgDotWas = '', dgTm = 0, dgFresh = null, dgGreen = null;   // dgFresh: the answers whose show waits for the next draw; dgGreen: the answers «no errors any more» while the ring flashes about them
let dgPick = false;                                                                        // the mouse is held down on the text of the window: it selects, nothing else opens
let dgOn = null, dgIn = null, dgHeld = null, dgPin = null;                                  // dgOn: what is shown, {m, list: the errors in its window} or {items, i: the open phrase, ty, till}, with {doc, by, edit}; dgIn: the error the mouse is on, in the code or by its text; dgHeld: put away by a key or a click, quiet till the mouse leaves its place; dgPin: the error chosen by a click on its phrase, its window stays till he goes on

function dgDotSync() {                                                                     // after each draw(): the count; one comparison when nothing changed
  const v = dgViewNow(); if (v !== dgView) { dgOff(); dgView.free(); dgView = v; }
  const dg = cur && cur.dg, list = dgList(dg), f = dgFresh, now = f && f === dg && dg.edit < 0 && !cur.dirty && !gitOpen && !lhOn && $('pal').hidden && !pkOn(); dgFresh = null;
  if (cur !== dgDoc) { dgDoc = cur; dgActs++; }
  if (dgGreen !== dg) dgGreen = null;                                                        // another file, another save
  if (now && !dg.by && dgView.green && !matchMedia('(prefers-reduced-motion: reduce)').matches) dgGreen = dg;
  const key = list.length ? (list.some(m => m.sev === 'error') ? 'error ' : 'warn ') + list.length : dg && dg === dgGreen ? 'ok ' : '';
  if (dgOn && (dgOn.doc !== cur || !dg || dgOn.by !== dg.by || dgOn.edit !== dg.edit || dgOn.fold !== FOLD.ver)) {
    const p = dgPin && dgOn.doc === cur && dg && dg.edit < 0 && list.find(m => dgSame(m, dgPin));   // new answers with the chosen error still among them, or a block folded: its window stays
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
  if (now && dg.by && dgStay(dg)) {                                                         // the show opens by itself only for an error among the fresh answers (owner, 31.12); warnings come along with it
    const fresh = dgFreshList(dg);
    if (fresh.some(m => m.sev === 'error')) dgShowAll(fresh);
  }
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
function dgFullHtml(m, head = true, code = false) {                                        // the short phrase (no head: it is read beside the window), the names it lacks, the message as it came, the code of the error
  const text = dgText(m), mis = /missing the following properties from type .*?: ([\w$]+(?:, (?!and \d)[\w$]+)*)(?:, and (\d+) more)?/.exec(text);
  const names = mis ? `<div class="nm">${mis[1].split(', ').map(n => `<span>${esc(n)}</span>`).join('')}${mis[2] ? `<u>ещё ${mis[2]}</u>` : ''}</div>` : '';
  const raw = text.split(/(?<![\p{L}\p{N}])'(.+?)'(?![\p{L}\p{N}])/u).map((t, i) => i % 2 ? `<q>${esc(t)}</q>` : esc(t)).join('');   // code inside the message keeps the face of code
  if (!head) return `${names}<div class="raw">${raw}</div>`;
  return (m.short === esc(text) ? `<div class="hd">${raw}</div>${names}` : `<div class="hd">${dgPhrase(m)}</div>${names}<div class="raw">${raw}</div>`) + (code && m.code ? `<div class="cd">${/^\d+$/.test(m.code) ? 'TS' : ''}${esc(String(m.code))}</div>` : '');
}
function dgShade(boxes, id = 'dgShade', tone) {                                                                  // the dark under what stands in boxes (window px): one still node with a picture, a spot of ink torn on every side. It is drawn round the boxes and stretched 1.5 times about its own middle — by the height as far as the window lets it, never above the window, so that its torn upper edge is seen; tone: its colours (dgInkArt), without it black
  const a = typeof dgInkArt === 'function' ? dgInkArt(boxes, { x: 100, y: 140, up: 40 }, innerWidth, innerHeight * 1.5, tone) : null; if (!a) return '';
  const k = Math.min(1.5, Math.max(1, (innerHeight - 8) / a.h)), h = a.h * k;
  return `<div id="${id}" style="left:${a.left}px;top:${Math.max(0, a.top + (a.h - h) / 2)}px;width:${a.w * 1.5}px;height:${h}px;background-image:url(${a.src})"></div>`;
}
const dgSev = m => m.sev === 'warn' ? 'warn' : 'error';
function dgSpot(m) {                                                                       // the text of the row m is shown in and its place there; in a folded block (fold.js) — the end of the header, its bracket
  const i = lineOf(rowOf(m.line - 1)), l = dgLine(i); if (i === m.line - 1) return [l, dgPlace(m, l)];
  const z = l.trimEnd().length; return [l, [Math.max(0, z - 1), z]];
}
const dgRowY = (m, top) => top + (rowOf(m.line - 1) - hlTop + .5) * LH;                      // the middle of that row; top: of the first painted one
function dgLay(list) {                                                                     // the show: {html, items, live: the places and their threads, for the sparks and a scroll, ty: top of the texts}; reads first, the rest is arithmetic
  const h = hl.firstElementChild.getBoundingClientRect(), f = edBody.getBoundingClientRect(), dot = dgDot && dgDot.getBoundingClientRect(), d = dot || { left: f.left, top: f.bottom };
  const free = f.left + GUT, over = free < 330, col = over ? 372 : free;                   // the column ends where the code begins; no room there: it lies over the code
  const x = (col - 40) / 2 + 14, y = Math.max(104, innerHeight * .17), ty = y + DG_R + 42;
  const lineY = m => dgRowY(m, h.top), seen = m => { const Y = lineY(m); return Y > f.top && Y < f.bottom; };
  const items = [...list.filter(seen), ...list.filter(m => !seen(m))].slice(0, DG_MAX), st = Math.min(50, 250 / items.length);   // the lines in view first
  let ovals = '', texts = '';
  const spots = items.map((m, k) => {
    const [l, place] = dgSpot(m), Y = lineY(m), sev = dgSev(m), o = { x: -99, y: -99, sev, out: true, p: { x: 34, y: ty + 11 + k * DG_STEP } };
    const [a, b] = place || [0, 0];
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
  const html = `<div style="--st:${st}ms;--dgw:${col - 116}px">` + dgShade([[-300, y - DG_R - 16, x + DG_R + 34, ty], [-300, ty - 14, col - 66, ty + (items.length + (list.length > items.length ? 1 : 0)) * DG_STEP + 20]]) + `<div id="dgWay" style="transform-origin:${x}px ${y}px">${got.html}<div id="dgSp">${spots.map(() => '<div class="dg-sp"></div>').join('')}</div></div>` + dgFrame(f, ovals)
    + `<div id="dgRing" style="left:${x - DG_R}px;top:${y - DG_R}px;--fx:${(d.left + 11 - x).toFixed(0)}px;--fy:${(d.top + 11 - y).toFixed(0)}px"><em style="background:${art.glow || 'none'}"></em>${dgRingHtml(sev)}<b>${list.length}</b></div>` + texts
    + `<div id="dgPop"></div></div>`;
  return { html, live: { f, places: spots.map(o => o.place), t: got.t, right: col - 66 }, sev, items, ty };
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
function dgUnder(x0, x1, Y, L, R, T, B, more = 0, off = DG_LOOK.gap(), wide = DG_POP[0]) {             // the one place of the window: off — DG_GAP[1] under the oval — under the middle of the line Y, from x0, by the start of the error; it would pass R — its right edge at x1, the end of the error, but never left of L; low in the code — over the oval; more: px of the list of imports in it. Its size is not measured: `translate` knows its width (100%), × 999 makes a yes or no of «it passes R»
  const low = B - Y - off, high = Y - off - T, down = low >= DG_POP[1] + more || low >= high;
  return `left:${x0.toFixed(1)}px;translate:max(${(L - x0).toFixed(1)}px, min(0px, max(${(x1 - x0).toFixed(1)}px - 100%, (${(R - x0).toFixed(1)}px - 100%) * 999)));${down ? `top:${(Y + off).toFixed(1)}px` : `bottom:${(innerHeight - Y + off).toFixed(1)}px`};width:max-content;max-width:${Math.min(wide, R - L).toFixed(1)}px;max-height:${(down ? low : high).toFixed(1)}px`;
}
function dgWhere(m) {                                                                      // the place of m on the screen, for its window: reads the layout
  const h = hl.firstElementChild.getBoundingClientRect(), f = edBody.getBoundingClientRect(), [l, place] = dgSpot(m), c = Math.min(Math.max(0, m.col - 1), l.length), [a, b] = place || [c, c];
  const L = Math.max(0, f.left + GUT), R = Math.min(f.right, innerWidth) - 6, T = Math.max(0, f.top) + 4, B = Math.min(f.bottom, innerHeight) - 4, Y = dgRowY(m, h.top), wx = h.left + colX(l, a);
  const x0 = Math.min(R, Math.max(f.left, wx)), x1 = Math.max(x0, Math.min(R, Math.max(wx + CHW, h.left + colX(l, b))));
  return { f, place, L, R, T, B, Y, x0, x1, seen: Y > f.top && Y < f.bottom && wx < R && h.left + colX(l, b) + CHW > f.left };
}
function dgPop(m) {                                                                        // the window of one error and the oval round its place, never out of the code window
  const { f, place, L, R, T, B, Y, x0, x1, seen } = dgWhere(m), list = dgBeside(m, dgLine(m.line - 1));
  const one = list.filter((o, i) => list.findIndex(q => q.short === o.short) === i).map(o => `<div class="one ${dgSev(o)}">${dgFullHtml(o.from || o, true, dgView.code)}</div>`).join('');
  const asks = dgAsks(list), html = !seen ? '' : (place && dgView.round ? dgOval(x0, x1, Y, dgSev(m), 0) : '') + `<div id="dgPop" style="${dgUnder(Math.max(L, x0 - dgView.side), x1, Y, L, R, T, B, diHigh(asks), dgView.gap(), dgView.wide)}">${diHtml(one, asks)}</div>`;
  clearTimeout(dgTm); dgPut({ html: dgFrame(f, html), sev: dgSev(m), live: { f, y: Y } }, { m, list });
}
let dgBare = false, dgMouse = [-1, -1];                                                      // dgBare: the plate would have come up under the mouse, the window stays without it till it opens anew; dgMouse: where the mouse is, kept for this alone
addEventListener('mousemove', e => { dgMouse = [e.clientX, e.clientY]; }, { passive: true, capture: true });
const dgAsks = list => dgBare ? [] : diAsk(list);
function dgOnPlate() {                                                                     // the mouse is on the plate of imports; 6: it comes in by a shift (dgIn, diag-show.css)
  const e = $('dgPop') && $('dgPop').querySelector('.dg-im'), r = e && e.getBoundingClientRect(), [x, y] = dgMouse;
  return !!r && x >= r.left - 6 && x <= r.right + 6 && y >= r.top && y <= r.bottom;
}
function dgGrow() {                                                                        // the places to import from have come after the errors (dgPlaces, diag.js): their plate goes under the error in the open window
  const o = dgOn, p = o && o.doc === cur && $('dgPop'), one = p && p.querySelector('.one'); if (!one || o.items && o.i < 0 || dgPick || p.contains(getSelection().anchorNode)) return;   // a text being selected is not written anew: the plate is there when the window opens again
  const on = dgOnPlate(), html = (p.querySelector('.dg-er') || p).innerHTML, css = p.style.cssText, top = p.scrollTop; dgBare = false; dgPlate(o, p, one);
  if (on || !dgOnPlate()) return;                                                          // on: he was at the list already
  dgBare = true;                                                                           // he points at the code or at the error there: a click must not put an import in
  if (dgOn !== o) return dgAgain(o.m);
  p.innerHTML = html; p.style.cssText = css; p.scrollTop = top; o.html = null;
}
const dgAgain = m => { dgPop(m); if (!dgIn && m !== dgPin) dgWait(DG_T.linger, () => dgPin ? dgPop(dgPin) : dgOff()); };   // the window of m written anew, with the time it had
function dgPlate(o, p, one) {                                                              // the plate is written into the window p
  o.html = null; if (o.items && !o.under) return dgView.seat(o);                                // beside the phrase
  const er = p.querySelector('.dg-er'), f = edBody.getBoundingClientRect(), a = one.getBoundingClientRect(), w = p.getBoundingClientRect(), s = p.style, over = !!s.bottom, B = Math.min(f.bottom, innerHeight) - 4;
  p.innerHTML = diHtml((er || p).innerHTML, dgAsks(o.items ? [o.items[o.i]] : o.list));     // under its place the error stays where it is; a window over its place (low in the code) keeps its lower edge and grows up: the plate never lies on the word under the mouse
  s.translate = 'none'; s.left = '0'; s.maxWidth = Math.min(o.items ? DG_POP[0] : dgView.wide, Math.min(f.right, innerWidth) - 6 - w.left) + 'px'; s.left = a.left - p.querySelector('.one').getBoundingClientRect().left + 'px';
  if (over || p.scrollHeight <= p.clientHeight && p.getBoundingClientRect().bottom <= B) return;
  if (o.items) return dgView.seat(o);                                                           // no room under it: over it, as when it opens
  dgAgain(o.m);
}
const dgAt = () => [edBody.scrollTop, edBody.scrollLeft], dgSize = () => edBody.clientWidth + ' ' + edBody.clientHeight;
const dgSized = () => { if (dgOn && dgOn.size !== dgSize()) dgOff(); };                    // the notice of a scroll or a size may come late, about what was there before the picture: then it stays
function dgMoved() {                                                                       // a scroll of the code, once per frame: no layout is read but the scroll itself
  const o = dgOn; if (!o) return; const at = dgAt(); if (at.join() === o.now.join()) return;
  if (!o.items && !dgPin) return dgOff();                                                  // the window of the error under the mouse goes at once
  const dx = o.at[1] - at[1], dy = o.at[0] - at[0], w = o.live; o.now = at; dgWait(o.items ? DG_T.back : DG_T.still, dgStill);
  if (!o.ride) { o.ride = true; dgLayer.classList.add('ride'); }
  $('dgMove').style.transform = `translate(${dx}px,${dy}px)`;
  if (o.items) return dgView.ride(o, dx, dy);
  const Y = w.y + dy, out = Y < w.f.top || Y > w.f.bottom; if (out !== !!w.out) $('dgClip').classList.toggle('out', w.out = out);   // its line has left the view: the window waits, unseen, for it to come back
}
function dgRide(o, dx, dy) {                                                               // the open window rides with its error, unseen while the error is out of view
  if (o.i < 0 || !o.under) return; const s = $('dgPop').style, out = dgEnd(o.live.places[o.i], o.live.f, dx, dy).gone ? 'hidden' : '';
  s.transform = `translate(${o.seat[1] - o.now[1]}px,${o.seat[0] - o.now[0]}px)`; if (s.visibility !== out) s.visibility = out;
}
function dgThreads(o) {                                                                    // the threads of each error, out of sight: to where its place is now; no layout is read
  o.live.places.forEach((q, k) => {
    const g = q && dgLayer.querySelector(`.ths[data-k="${k}"]`); if (!g) return;
    const e = dgEnd(q, o.live.f, o.at[1] - o.now[1], o.at[0] - o.now[0]); if (e.gone !== g.classList.contains('gone')) g.classList.toggle('gone', e.gone);
    for (const p of g.querySelectorAll('.th')) p.style.transform = dgBend(o.live.t[k][p.dataset.t], e.x, e.y);
  });
}
function dgBent(o) {                                                                       // the threads and the sparks at the new places, the phrases by what is in view
  dgThreads(o); dgSparks(o); const { f, places } = o.live, dy = o.at[0] - o.now[0], h = hl.firstElementChild.getBoundingClientRect().top;
  dgLayer.querySelectorAll('.dg-ph').forEach((e, k) => { const Y = places[k] ? places[k].y + dy : dgRowY(o.items[k], h); e.classList.toggle('far', Y < f.top || Y > f.bottom); });
}
function dgStill() {                                                                       // the scroll is over: the threads and the sparks are back at the new places
  const o = dgOn; o.ride = false;
  if (o.items) {
    dgView.still(o); if (o.i >= 0) dgView.seat(o);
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
      if (!e.target.closest('#dgPop') || e.target.closest('.dg-im')) return e.preventDefault();
      dgPick = true; const a = document.activeElement; if (a !== document.body || !dgLayer.contains(getSelection().anchorNode)) dgFrom = a;
    });
    addEventListener('mouseup', e => { if (!dgPick) return; dgPick = false; if (dgOn && !dgLayer.contains(e.target)) dgLeave(); if (getSelection().isCollapsed) dgBack(); });
    dgLayer.addEventListener('wheel', e => { if (e.ctrlKey) return; const p = e.target.closest('#dgPop'); if (p && p.scrollHeight > p.clientHeight) return; const u = e.deltaMode === 1 ? LH : 1; edBody.scrollTop += e.deltaY * u; edBody.scrollLeft += e.deltaX * u; }, { passive: true });   // over the texts the wheel is the code's; the picture hears of it by the scroll (dgMoved); a text longer than its window scrolls by itself
    dgLayer.addEventListener('click', e => { const p = dgOn && e.target.closest('.dg-ph'); if (p) return dgGo(dgOn.items[p.dataset.i]); const im = dgOn && e.target.closest('.im-i'); if (im) diPick(im); });   // im: a place to import from (diag-import.js)
  }
  const root = document.documentElement.classList, at = dgAt(), size = dgSize();                          // read before the writes
  if (!dgOn) addEventListener('keydown', dgEsc, true);
  dgLayer.className = lay.sev + (on.items ? ' all' : ' pop') + dgView.cls; dgLayer.innerHTML = lay.html;
  if (on.items) root.add('dg-show');
  dgOn = Object.assign(on, { doc: cur, by: cur.dg && cur.dg.by, edit: cur.dg && cur.dg.edit, fold: FOLD.ver, at, now: at, size, ride: false, live: lay.live });
  dgView.sparks(dgOn); dgTell();
}
function dgOff() {                                                                         // one class; the empty layer follows when the fade is over
  dgIn = dgPin = null; dgPick = dgBare = false; if (!dgOn) return; dgOn = null;
  if (dgLayer.contains(getSelection().anchorNode)) { getSelection().removeAllRanges(); dgBack(); }   // the keys are back where they were
  dgFrom = null;
  document.documentElement.classList.remove('dg-show'); dgLayer.classList.remove('pop'); removeEventListener('keydown', dgEsc, true);
  dgWait(140, () => { dgLayer.textContent = ''; }); dgTell();
}
const dgAfter = [], dgTell = () => { for (const f of dgAfter) f(); };                       // called when a picture has come or gone (rail-panel.js: the tree of functions gives its place to the show)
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
  dgBare = false; dgPop(m); dgIn = m;                                                                      // over several lines: at the line under the mouse
}
function dgShowAll(list = dgList(cur && cur.dg)) {                                         // the whole show; list: after a save, the fresh answers
  if (!list.length) return;
  const lay = dgView.lay(list); dgPut(lay, { items: lay.items, i: -1, ty: lay.ty, till: performance.now() + DG_T.hold });
  dgIn = dgHeld = dgPin = null; dgWait(DG_T.hold);
}
/* has he stayed where he was at the save: no key or click in the code, no other file, no scroll; by what he does, the services may take seconds */
let dgActs = 0, dgDoc = null;                                                              // dgActs: keys and clicks in the code, changes of the file
const dgMark = dg => { dg.at0 = [dgActs, edBody.scrollTop, edBody.scrollLeft].join(); };
const dgStay = dg => dg.at0 === [dgActs, edBody.scrollTop, edBody.scrollLeft].join();
function dgShowFresh(d, dg) {                                                              // diag.js: both sources have said their last word about a save; the show (dgDotSync opens it for errors only), or the green flash when the last mark is gone, comes with the draw of these answers
  if (d === cur && dg.show && (dg.by ? dgStay(dg) && performance.now() - dg.t0 <= DG_T.late : dg.had && dg.got.length === DG_SRC.length)) { dgFresh = dg; queueDraw(); }
}
function dgOpen(i) {                                                                       // the window of phrase i, -1: none
  if (dgOn.i === i) return;
  for (const k of [dgOn.i, i]) if (k >= 0) for (const e of dgLayer.querySelectorAll(`[data-i="${k}"]`)) e.classList.toggle('on', k === i);
  dgOn.i = i; dgBare = false; dgLayer.classList.toggle('has', i >= 0); if (i >= 0) dgView.seat(dgOn);
}
function dgSeat(o) {                                                                       // where the window of the open phrase stands: under its error; the error is out of view — DG_GAP[0] right of the end of the phrase, level with it, on no other phrase
  const m = o.items[o.i], p = $('dgPop'), { f, places, right } = o.live, q = places[o.i], dx = o.at[1] - o.now[1], dy = o.at[0] - o.now[0], R = Math.min(f.right, innerWidth) - 6;
  o.under = !!q && !dgEnd(q, f, dx, dy).gone; o.seat = o.now;
  const asks = dgAsks([m]), html = diHtml(`<div class="one ${dgSev(m)}">${dgFullHtml(m, o.under)}</div>`, asks); if (o.html !== html) p.innerHTML = o.html = html;
  if (o.under) { const L = Math.max(0, f.left + GUT, right), at = x => Math.min(R, Math.max(L, x + dx)); p.style.cssText = dgUnder(at(q.x + CHW * 2.2 - DG_GAP[2]), at(q.r), q.y + dy, L, R, Math.max(0, f.top) + 4, Math.min(f.bottom, innerHeight) - 4, diHigh(asks)); return; }
  p.style.cssText = `left:0;top:0;max-width:${Math.min(DG_POP[0], R - right - DG_GAP[0])}px;max-height:${innerHeight - 24}px`;   // it has room even beside the longest phrase
  const h = p.offsetHeight, row = k => o.ty + k * DG_STEP, y = Math.min(row(o.i) - 6, innerHeight - 12 - h);   // the one measure, when a phrase opens
  const ends = [...dgLayer.querySelectorAll('.dg-ph')].map(e => Math.max(...[...e.children].map(c => c.getBoundingClientRect().right)));   // where the text of each phrase ends, the number of its line too
  p.style.left = DG_GAP[0] + Math.max(...ends.filter((_, k) => k === o.i || y < row(k) + 18 && y + h > row(k) + 3)) + 'px'; p.style.top = y + 'px';   // a tall window goes past the texts of the phrases it would cover
}
function dgGo(m) {                                                                         // a click on a phrase: to its line, the caret on the error, its window there till he goes on
  dgOff(); dgView.go(m); if (m.line <= nLines) { dgPin = m; dgPop(m); }
}
function dgGoTo(m) {
  gotoLine(m.line);
  if (m.col > 1 && m.line <= nLines) { const p = starts[m.line - 1] + Math.min(m.col - 1, dgLine(m.line - 1).length); ta.setSelectionRange(p, p); reveal(); draw(); }
}
drawAfter.push(dgDotSync);
spotHover.push(dgPeek);
ta.addEventListener('keydown', e => { if (!DG_MOD.has(e.key) && !(e.altKey && e.code === 'KeyS') && !((e.metaKey || e.ctrlKey) && /^[sы]$/i.test(e.key))) dgHush(); });   // Alt+S is the tree of functions, not a key for the code
ta.addEventListener('mousedown', dgHush);
edBody.addEventListener('scroll', dgMoved, { passive: true, capture: true });               // before the others write their styles: the scroll is read with nothing to lay out
addEventListener('resize', dgOff);
new ResizeObserver(dgSized).observe(edBody);                                                 // the field's height, the whole-window code: without the window's event
