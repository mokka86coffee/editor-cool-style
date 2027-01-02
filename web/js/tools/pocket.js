'use strict';
// ---- the pocket: pieces of code kept on screen as cards, so they can be seen without switching tabs ----
// Alt+A makes a card of the selection (nothing selected: the current line; begun inside the indent of a line: with the whole of that indent), without the indent its lines share; the same piece twice is two
// cards. A card shows the path of its file (from the project's root, the file name brighter, cut from the left when
// long), its number, a title (pocketTitle), its line count and the whole piece highlighted as it is, by the language of its file: the card is as
// wide as its longest line up to a cap, the code scrolls inside it beyond that or beyond 60% of the window's height. Cards lie over everything on the page but the session card (css/tools/pocket.css).
// A new card stands at the right edge, under the cards already there; a card dragged by the mouse (more than 4 px) stays where it is dropped, partly past an edge if so (80×24 px of its head stay on screen),
// also after a reload: its place is kept in fractions of the window (pos: x and y in 1/10000) and held inside the window when it shrinks.
// The card's head (path, number, title, line count) is its handle: dragged, it carries the card; a double click on it goes to where the piece
// came from, if that place is still there (pocketGo). The pin in the head pins the card or unpins it (a dot by the number). The code in a
// card is plain text: it can be selected and copied, presses on it start nothing. Backspace or Delete throws away the card under the mouse (pocketKey), so does Alt+click on it. Nine cards at most: a new
// one pushes out the oldest unpinned. The server keeps them in ~/.beacon/pocket (pocket.go): pinned cards for every project, the others per project. The
// menu item «карман» shows and hides them (`beacon-pocket`); a new card shows them too. A card is never updated from the code. Nothing runs on its own: the blinking is
// CSS, the cards are placed when they change and when the window changes size, pointer moves are listened to only while a card is pressed.
// What is in the pocket, the keys, the mouse, the saving, the dragged place (pos) and its limits (pocketClamp) are here for every look. How a card is built and where the column goes is a look: POCKET_LOOK
// below, this one; another one adds itself to pocketLooks with on() — whether it is the one now (js/kamin/pocket.js).
const POCKET_KEEP = [80, 24];   // px of a card's head that stay in the window when it is dragged past an edge (pocketClamp)
const POCKET_MAX = 9, POCKET_CODE = 32 << 10, POCKET_DRAG = 4, POCKET_POS = 1e4;   // cards at most; bytes of code in a card at most (pocketCode in pocket.go); px a press moves before it is a drag; pos units in a window
const pocket = { on: lsGet('beacon-pocket', 1) ? 1 : 0, cards: [], hov: null, seq: 0, ver: 0, loaded: false, fresh: null };   // a card: { code, path, line, first, pin, root, pos? }; line: 1-based, first: its first line, trimmed; root: the project's folder as the page names it (myDir); pos: [x, y] once dragged
// seq: the number of the last load of this folder's cards (a newer load or a change of folder makes an older answer stale); ver: counts changes made here;
// loaded: this folder's cards have come from the server. Until then nothing is changed or saved: a save writes the whole pocket and would wipe what is stored
const pocketEl = document.createElement('div'); pocketEl.id = 'pocket'; pocketEl.hidden = true; hero.appendChild(pocketEl);

// the piece without the blank lines around it, trailing spaces and the indent all its lines share
function pocketCut(raw) {
  const ls = raw.replace(/\r/g, '').split('\n');
  while (ls.length && !ls[0].trim()) ls.shift();
  while (ls.length && !ls[ls.length - 1].trim()) ls.pop();
  if (!ls.length) return '';
  const ind = Math.min(...ls.filter(l => l.trim()).map(l => /^[ \t]*/.exec(l)[0].length));
  return ls.map(l => l.trim() ? l.slice(ind).replace(/\s+$/, '') : '').join('\n');
}
// the title: the name the first line declares or calls, else its first word that is not a keyword, else its first 24 characters
const POCKET_KW = new Set('import export from as default return const let var if else for while do switch case break continue new await async yield typeof instanceof in of package use pub fn mut static public private protected readonly'.split(' '));
function pocketTitle(c) {
  const f = c.code.split('\n')[0], m = /(?:function|func|const|let|var|type|class|interface|def)\s+([\w$]+)/.exec(f) || /([\w$.]+)\s*\(/.exec(f);
  if (m) return m[1].slice(0, 24);
  const w = (f.match(/[A-Za-z_$][\w$]*/g) || []).find(x => x.length > 1 && !POCKET_KW.has(x));
  return w ? w.slice(0, 24) : f.trim().slice(0, 24);
}
function pocketSave() {
  if (!pocket.loaded) return;
  const text = JSON.stringify(pocket.cards.map(c => Object.assign({ code: c.code, path: c.path, line: c.line, first: c.first, pin: !!c.pin }, c.root ? { root: c.root } : {}, c.pos ? { pos: c.pos } : {})));
  call('pocketsave', { text }).catch(e => { if (online) flash('карман не сохранён · ' + (ERR[e.message] || e.message), true); });
}
function pocketWait() { if (pocket.loaded) return false; flash('карман ещё не загружен'); return true; }
function pocketSet(cards) { if (pocketWait()) return pocketPaint(); pocket.ver++; pocket.cards = cards; pocketSave(); pocketPaint(); }

// the cards of this folder from the server: pinned first; more than nine (pinned in other projects) drops the oldest unpinned. Asked on every
// connection (net.js) and after a change of folder: a failed load leaves loaded unset and the next connection asks again. An answer to a load
// that is no longer the last is dropped; so is one that comes after a change made here once the cards were loaded (that change is newer and saved)
function pocketLoad() {
  const my = ++pocket.seq, v = pocket.ver;
  call('pocket').then(r => {
    if (my !== pocket.seq || (pocket.loaded && v !== pocket.ver)) return;
    const all = (r.cards || []).filter(c => c && typeof c.code === 'string' && c.code && typeof c.path === 'string');
    for (const c of all) { c.line = Math.max(1, c.line | 0); if (typeof c.first !== 'string') c.first = c.code.split('\n')[0].trim(); if (!(Array.isArray(c.pos) && c.pos.length === 2)) delete c.pos; }
    const pins = all.filter(c => c.pin).slice(0, POCKET_MAX), rest = all.filter(c => !c.pin), n = POCKET_MAX - pins.length;
    pocket.cards = pins.concat(rest.slice(Math.max(0, rest.length - n))); pocket.loaded = true; pocketPaint();
  }).catch(() => {});
}
// another folder is about to open: its cards are not known yet, the pinned ones stay; nothing is saved until pocketLoad answers
function pocketRoot() { pocket.seq++; pocket.loaded = false; pocket.cards = pocket.cards.filter(c => c.pin); pocketPaint(); }

// Alt+A: with the definition window open (tools/def.js) the code selected in it, with the peek window open (tools/peek.js) the code selected in its
// preview, with «плита» open (editor/slab.js) the code selected in its open part (nothing selected: nothing), else the editor's selection (nothing selected: the current line)
function pocketPut() {
  if (!$('df').hidden) return dfTake();
  if (pkOn() && !pk.view && document.activeElement !== ta) { const h = pk.hits[pk.sel]; return h && pocketPane($('pkPrev'), pk.lines, pk.from, h.path); }
  if (slabOn) return slab.pocket();
  if (pocketWait()) return;
  if (!cur) return flash('карман: нет открытого файла');
  const v = ta.value; let a = ta.selectionStart, b = ta.selectionEnd;
  if (a === b) { a = v.lastIndexOf('\n', a - 1) + 1; b = v.indexOf('\n', b); if (b < 0) b = v.length; }
  else { const s = a ? v.lastIndexOf('\n', a - 1) + 1 : 0; if (!v.slice(s, a).trim()) a = s; }   // begun inside the indent: the whole indent of the line, else its first line slips to the left
  pocketAdd(v.slice(a, b), cur.path, lineAt(a) + 1);
}
// the definition shown now (df.defs[df.i]) into the pocket: the code selected in the window, or with all every line it shows (the paperclip). True: a card was made
function pocketDef(all) { const b = df.defs[df.i]; return !!b && pocketPane($('dfCode'), b.lines, b.from, b.path, all) === true; }
// the lines of a code window (box: the peek preview, the definition window or the open part of «плита») the selection touches, as the text of the file at path: each line from
// its own element (.q, data-n its number), so the numbers (drawn by CSS) and the blank padding lines (data-n empty) stay out; a line is taken from
// where the selection starts in it to where it ends; all: every line, no selection needed.
// The text comes from the lines as read (lines, the first of them line from), not from the page: a line over 600 characters is shown cut with '…'
// and a blank one as ' '. Nothing selected in the window: no card (the editor's line under the window is not what is meant)
function pocketPane(box, lines, from, path, all) {
  const s = getSelection(), r = all || !s.rangeCount || s.isCollapsed ? null : s.getRangeAt(0);
  if (!all && (!r || !box.contains(r.commonAncestorContainer))) return;
  const at = (q, node, off) => { const x = document.createRange(); x.setStart(q, 0); x.setEnd(node, off); return x.toString().length; };   // characters shown before a point of q
  const raw = (l, o) => !l.length ? 0 : l.length > 600 && o > 600 ? l.length : o;   // a shown offset in the line as read: past the cut ('…' included) is its real end
  const out = []; let line = 0;
  for (const q of box.querySelectorAll('.q[data-n]')) {
    if (!q.dataset.n || r && !r.intersectsNode(q)) continue;
    const l = lines && lines[q.dataset.n - from]; if (l === undefined) continue;
    const a = r && q.contains(r.startContainer) ? raw(l, at(q, r.startContainer, r.startOffset)) : 0;
    const b = r && q.contains(r.endContainer) ? raw(l, at(q, r.endContainer, r.endOffset)) : l.length;
    if (!line) line = +q.dataset.n; out.push(l.slice(l.slice(0, a).trim() ? a : 0, b));   // begun inside the indent: the whole indent, as in pocketPut
  }
  if (line) return pocketAdd(out.join('\n'), path, line);
}
// a card of raw (a piece of the file at path, starting on its 1-based line), the way Alt+A makes one: blank lines around and the shared indent cut; true when made
function pocketAdd(raw, path, line) {
  if (pocketWait()) return;
  const code = pocketCut(raw);
  if (!code) return flash('карман: здесь пусто');
  if (new TextEncoder().encode(code).length > POCKET_CODE) return flash('карман: кусок слишком большой');
  const skip = /^\s*/.exec(raw)[0]; line += skip.split('\n').length - 1;   // the line the piece starts at, after the blank lines cut off
  const cards = pocket.cards.slice(), c = { code, path, line, first: code.split('\n')[0].trim(), pin: false, root: myDir };
  if (cards.length >= POCKET_MAX) { const old = cards.findIndex(x => !x.pin); if (old < 0) return flash('карман полон: все девять закреплены'); cards.splice(old, 1); }
  if (!pocket.on) pocketToggle();   // a card put away must be seen: the hidden pocket shows
  cards.push(c); pocket.fresh = c; pocketSet(cards); flash('в кармане · ' + cards.length); return true;
}
// pocketFind: the 0-based line of text where the piece starts now: its saved line when that line (trimmed) is still its first line, else the
// line with the same text nearest to the saved one; -1 when there is none
function pocketFind(text, c) {
  const ls = text.split('\n'), want = c.line - 1; if (ls[want] !== undefined && ls[want].trim() === c.first) return want;
  let best = -1; ls.forEach((l, i) => { if (l.trim() === c.first && (best < 0 || Math.abs(i - want) < Math.abs(best - want))) best = i; });
  return best;
}
// go to where the piece came from: the file opens, the caret goes to the start of that line, and the line stands first under the pinned ones
// (stickOver, editor/view.js); a file at its top with the line in sight does not move. No such place: nothing moves, a status line.
// A card made in another project (a pinned one) goes nowhere: its path would name a file of this one. A file opened here only to look is
// closed again (its watch dropped) unless meanwhile it got a tab or is being opened (docs.js: docs, opening)
async function pocketGo(c) {
  if (c.root !== myDir) return flash('карточка из другого проекта');
  let text; const d = docs.get(c.path);
  if (d) text = d === cur ? ta.value : d.text;
  else { const r = await call('open', { path: c.path }).catch(() => null); if (!r) return flash('карман: файла больше нет · ' + c.path); text = r.text; }
  const n = pocketFind(text, c);
  if (n < 0) { if (!d && !docs.has(c.path) && !opening.has(c.path)) call('close', { path: c.path }).catch(() => {}); return flash('карман: место не найдено · ' + c.path); }
  if (!await openFile(c.path, 'карман: файла больше нет · ' + c.path)) return;
  const m = Math.min(n, nLines - 1), off = starts[m] + /^[ \t]*/.exec(ta.value.slice(starts[m], m + 1 < nLines ? starts[m + 1] : ta.value.length))[0].length;
  ta.focus({ preventScroll: true }); ta.setSelectionRange(off, off);
  const r = rowOf(m); if (codeTop() > 0 || (r + 1) * LH > edBody.clientHeight * .62) edBody.scrollTop = codeTo((r - stickOver(r, ta.value)) * LH, r);
  reveal(); draw();
}
function pocketDrop(c) {
  pocket.hov = null; pocketLook.drop(c, () => pocketSet(pocket.cards.filter(x => x !== c)));
}

// ---- the looks ----
// A look has: on() — it is the one now; keep — the elements live from change to change, and mark(c, i) brings one up to date (its number, its pin); false: every change builds them all anew;
// make(c, i) — the element of a card, { el, top, pin }: top the handle, pin the button; the events are hung on them here; seat() — the column: right, top, bottom — the lines it stands between, gap — px between
// two cards, side — between two columns, left — no card of it further left; put(el, x, y) — the place of a card, the only one who writes it; show() — the layer by pocket.on, answers whether the cards are
// to be placed; seated(now) — all are placed, now: at once; tear — the others close up as soon as a card is torn off; drop(c, done) — the card goes off the page, done() takes it out of the pocket;
// clear() — another look comes: what this one has put on #pocket goes.
const POCKET_LOOK = {
  on: () => true, keep: false, tear: false, make: pocketMake, mark() {}, seated() {}, clear() {},
  seat: () => ({ right: innerWidth - 24, top: 64, bottom: innerHeight - 24, gap: 10, side: 16, left: -Infinity }),
  put(el, x, y) { el.style.left = x + 'px'; el.style.top = y + 'px'; },
  show() { pocketEl.hidden = !pocket.on || !pocket.cards.length; return !pocketEl.hidden; },
  drop(c, done) { if (still || !c.el) return done(); c.el.classList.add('gone'); setTimeout(done, 220); },
};
const pocketLooks = [], pocketLookNow = () => pocketLooks.find(v => v.on()) || POCKET_LOOK; let pocketLook = POCKET_LOOK;
// the code of a card in the colours of the code area, by the language of its file
function pocketHl(c) { const lang = langOf(c.path), sc = scan(c.code, lang); return c.code.split('\n').map((l, k) => paint(l, sc.states[k] || 0, lang)).join('\n'); }
// a card as elements; all text goes in as text nodes or through the highlighter of the code area
function pocketMake(c, i) {
  let h = 2166136261; for (let k = 0; k < c.code.length; k += 7) h = Math.imul(h ^ c.code.charCodeAt(k), 16777619) >>> 0;
  const el = document.createElement('div'), top = document.createElement('div'), pa = document.createElement('span'), hd = document.createElement('span'), pre = document.createElement('pre');
  el.className = 'pk-card' + (c.pin ? ' pin' : '') + (c === pocket.fresh ? ' in' : '');
  el.style.setProperty('--pk-d', -(h % 4200) + 'ms'); el.style.setProperty('--pk-t', 3600 + (h >>> 12) % 1400 + 'ms');   // each card blinks in its own time
  const cut = c.path.lastIndexOf('/') + 1, b = document.createElement('b'); b.textContent = c.path.slice(cut);
  pa.className = 'pk-path'; pa.title = 'Перейти к месту, откуда кусок'; pa.append(c.path.slice(0, cut), b);
  hd.className = 'pk-hd'; const n = c.code.split('\n').length;
  for (const [cls, t] of [['pk-num', String(i + 1)], ['pk-ttl', pocketTitle(c)], ['pk-meta', n + ' стр']]) { const s = document.createElement('span'); s.className = cls; s.textContent = t; if (cls === 'pk-num') s.dataset.n = t; hd.appendChild(s); }   // data-n: the glow layer of the number (pocket.css)
  pre.innerHTML = pocketHl(c);
  const pin = document.createElement('button'); pin.type = 'button'; pin.className = 'pk-pin'; pin.title = c.pin ? 'Открепить' : 'Закрепить: карточка будет во всех проектах';
  pin.innerHTML = '<svg viewBox="0 0 12 12" aria-hidden="true"><path d="M4 1.5h4M5 1.5v3.2L3 7h6L7 4.7V1.5M6 7v3.5"/></svg>'; hd.appendChild(pin);   // fixed markup, no text from the card
  top.className = 'pk-top'; top.title = '2×клик к месту · Alt+клик выбросить';
  const gl = document.createElement('i'); gl.className = 'pk-gl'; gl.setAttribute('aria-hidden', 'true');   // the breathing glow of the two corners (pocket.css)
  top.append(pa, hd); el.append(top, pre, gl); return { el, top, pin };
}
// what the mouse does on a card, the same in every look
function pocketWire(c, el, top, pin) {
  top.addEventListener('pointerdown', e => { if (e.button === 0 && !pin.contains(e.target)) pocketDrag(c, e); });
  top.addEventListener('dblclick', e => { if (!pin.contains(e.target)) pocketGo(c); });
  pin.addEventListener('click', () => { if (pocketWait()) return; c.pin = !c.pin; pocketSet(pocket.cards); });
  // Alt+click anywhere on the card throws it away: the press starts no selection, no drag, no pin, no jump (capture on the card, before the head and the pin)
  el.addEventListener('pointerdown', e => { if (e.button !== 0 || !e.altKey) return; e.preventDefault(); e.stopPropagation(); if (!el.classList.contains('gone')) pocketDrop(c); }, true);
  for (const t of ['mousedown', 'click', 'dblclick']) el.addEventListener(t, e => { if (e.altKey) { e.preventDefault(); e.stopPropagation(); } }, true);
  el.addEventListener('mouseenter', () => { pocket.hov = c; });
  el.addEventListener('mouseleave', () => { if (pocket.hov === c) pocket.hov = null; });
}
// The cards on the page as the pocket has them now, in its order. A look that keeps its elements gets only the missing ones built; anew: all of them, as after a change of the look. The card under the mouse
// stays the one (pocket.hov) while its element does: a living element gets no second mouseenter
let pocketMade = [];                                                                       // the cards that have an element on the page
function pocketPaint(anew) {
  const look = pocketLookNow();
  if (look !== pocketLook) { pocketLook.clear(); pocketLook = look; anew = true; }
  if (anew || !look.keep) { pocketEl.textContent = ''; pocketMade = []; }
  for (const c of pocketMade) if (c.el && !pocket.cards.includes(c)) c.el.remove();
  pocket.cards.forEach((c, i) => {
    if (c.el && pocketMade.includes(c)) return look.mark(c, i);
    const { el, top, pin } = look.make(c, i); pocketEl.appendChild(c.el = el); pocketWire(c, el, top, pin); if (pocket.hov === c) pocket.hov = null;
  });
  pocketMade = pocket.cards.slice(); if (!pocketMade.includes(pocket.hov)) pocket.hov = null;
  pocket.fresh = null; pocketLayout();
}
// A press on a card's head that moves more than POCKET_DRAG px carries the card. The move and up listeners live on the window
// only while the head is pressed; the pointer is captured once the drag starts (capturing at the press would take the double click from the head).
// The drag ends on release, on pointercancel, on a lost capture and on a move with no button down (released outside the window); every listener goes
// with it. A repaint during the drag (a pin, a load) replaces the element: the drag goes on with the card's new one. Dropped: the card keeps the
// place the mouse left it at and the pocket is saved; if the card has no element on the page then, it keeps its old place.
function pocketDrag(c, e) {
  const id = e.pointerId, x0 = e.clientX, y0 = e.clientY; let r0 = null, at = null, w = 0;   // w: the width of the card, read once
  const move = m => {
    if (m.pointerId !== id) return;
    if (!m.buttons) return end();
    const el = c.el; if (!el || !el.isConnected) return;
    const torn = !r0;
    if (torn) { if (Math.hypot(m.clientX - x0, m.clientY - y0) <= POCKET_DRAG) return; r0 = el.getBoundingClientRect(); w = el.offsetWidth; try { el.setPointerCapture(id); } catch (err) {} }
    el.classList.add('drag'); at = [r0.left + m.clientX - x0, r0.top + m.clientY - y0];
    pocketLook.put(el, ...pocketClamp(at[0], at[1], w)); if (torn && pocketLook.tear) pocketLayout();
  };
  const end = m => {
    if (m && m.pointerId !== undefined && m.pointerId !== id) return;
    for (const t of ['pointermove', 'pointerup', 'pointercancel', 'lostpointercapture']) removeEventListener(t, t === 'pointermove' ? move : end, true);
    const el = c.el; if (el) el.classList.remove('drag');
    if (!r0 || !at) return;
    if (pocketWait()) return pocketLayout();   // not loaded yet: the card goes back
    if (el && el.isConnected) { const [x, y] = pocketClamp(at[0], at[1], w); c.pos = [Math.round(x / innerWidth * POCKET_POS), Math.round(y / innerHeight * POCKET_POS)]; }
    pocketSet(pocket.cards);
  };
  addEventListener('pointermove', move, true); for (const t of ['pointerup', 'pointercancel', 'lostpointercapture']) addEventListener(t, end, true);
}
// a card's top left corner: the card may go partly past the left, right and bottom edges, never above the top (its head is there); a piece
// of the head POCKET_KEEP px wide and tall always stays in the window, to be taken and brought back
function pocketClamp(x, y, width) { const [kw, kh] = POCKET_KEEP, w = Math.min(kw, width); return [Math.max(w - width, Math.min(x, innerWidth - w)), Math.max(0, Math.min(y, innerHeight - kh))]; }
// where the cards stand: a dragged one at its pos, the others one under another at the right edge of the column (seat of the look) by their real heights (a column that reaches
// the bottom goes on in a column to the left of its widest card); every card keeps a piece of its head in the window. The sizes are read first, the places written after: one layout. now: with no movement
function pocketLayout(now) {
  if (!pocketLook.show()) return;
  const s = pocketLook.seat(), box = pocket.cards.map(c => c.el && !c.el.classList.contains('drag') ? [c.el, c.el.offsetWidth, c.el.offsetHeight] : null);
  let x = s.right, y = s.top, col = 0;   // col: the widest card of the column so far
  pocket.cards.forEach((c, i) => {
    if (!box[i]) return; const [el, w, h] = box[i]; let px, py;
    if (c.pos) { px = c.pos[0] / POCKET_POS * innerWidth; py = c.pos[1] / POCKET_POS * innerHeight; }
    else { if (y + h > s.bottom && y > s.top) { x -= col + s.side; y = s.top; col = 0; } px = Math.max(s.left, x - w); py = y; y += h + s.gap; col = Math.max(col, w); }
    pocketLook.put(el, ...pocketClamp(px, py, w));
  });
  pocketLook.seated(now);
}
addEventListener('resize', () => pocketLayout(true));
// Backspace or Delete with the mouse over a card throws the card away and goes nowhere else: not with text selected in it, not while an input field has the focus
function pocketUnder(e) {   // the card this key is for; term-keys.js asks too
  const c = pocket.hov; if (!c || e.metaKey || e.ctrlKey || e.altKey || e.shiftKey || (e.key !== 'Backspace' && e.key !== 'Delete')) return;
  if (!c.el || !c.el.isConnected || !c.el.matches(':hover')) return;
  const f = document.activeElement, sel = getSelection(); if (f && (f.isContentEditable || /^(INPUT|TEXTAREA|SELECT)$/.test(f.tagName))) return;
  if (sel && !sel.isCollapsed && c.el.contains(sel.anchorNode)) return;
  return c;
}
function pocketKey(e) { const c = pocketUnder(e); if (c) { e.preventDefault(); e.stopImmediatePropagation(); pocketDrop(c); } }
addEventListener('keydown', pocketKey, true);

const pocketBtn = document.createElement('button'); pocketBtn.id = 'pocketBtn'; pocketBtn.type = 'button';
pocketBtn.title = 'Карман: Alt+A — выделенное в карточку';
$('mapBtn').after(pocketBtn);
function pocketPaintBtn() { pocketBtn.textContent = 'карман'; pocketBtn.classList.toggle('off', !pocket.on); }
function pocketToggle() { pocket.on = pocket.on ? 0 : 1; lsSet('beacon-pocket', pocket.on); pocketPaintBtn(); pocketLayout(); }
pocketBtn.addEventListener('click', pocketToggle); pocketPaintBtn();
