'use strict';
// ---- the search in the file in «камин» («ободок» of the mock-up): the field stands at the rim of the big disc, always seen; Cmd+F opens a lens through the rim, the code goes pale but the words found, a stroke
// under each, a thread from the lens to the chosen one. A third look of peek.js (pk.view === 'km'): what is found, the switches, the counter and the keys are there; the field, the switches and the counter are its
// own nodes, moved here while it is open (kmFsNodes) and taken back when the window or the search over the code wants them. Closed, a button with the last query stands there.
// The words are bright through the mask of dim.js (kmDimFind), the strokes are #kmMarks in .ed-in: both are made for the painted rows alone and ride with the code; another chosen place is two classes. The scale
// and the plate read pk.hits themselves (kmFs, kmLn in head.js). Nothing here reads the layout in a scroll. At rest no frame and no timer, open too. Loaded after dial.js (kmGlideTo) and rim.js (kmRimP, kmCodeX), before fly.js ----
const KF = { hits: null, pre: [], n: 0, lines: null, doc: null, s: null, at: [], now: -1, shown: [], rows: new Map(), saw: [], long: false, sl: 0, x1: 0 };   // pre: how many places are before each line of pk.hits, n: all of them; lines: their numbers; doc, s: the file and the text they are of; at: what the strokes were made of; now: the chosen place among all; shown: the places with a stroke, [its number among all, x, width, y, the stroke]; rows: the same by rows of the screen; saw: the place the code was brought to; long: a minified line is painted; sl: the scroll sideways; x1: the left edge of the code
const kmFind = document.createElement('div'); kmFind.id = 'kmFind';
kmFind.innerHTML = '<svg aria-hidden="true"><defs><linearGradient id="kmFsG" gradientUnits="userSpaceOnUse" y1="0" y2="0"><stop/><stop offset=".55"/><stop offset="1"/></linearGradient><linearGradient id="kmFsH"><stop/><stop offset=".55"/><stop offset="1"/></linearGradient><filter id="kmFsN" x="-30%" y="-60%" width="160%" height="220%"><feGaussianBlur stdDeviation="1.6"/></filter></defs>'
  + '<g><path class="o0" d="M-13 0Q0 -3 13 0Q0 3 -13 0Z"/><g class="o1"><path class="sh" d="M-27 0Q2 -19 41 0Q2 19 -27 0Z"/><path class="fl" d="M-27 0Q2 -19 41 0Q2 19 -27 0Z"/><path class="in" d="M-27 0Q2 -19 41 0Q2 -2 -27 0Z"/></g><circle r="21"/></g><path class="th"/><path class="th"/><path class="th"/></svg>'
  + '<div id="kmFsF"><button type="button" id="kmFsB" aria-label="Найти в файле"></button><div id="kmFsO"></div></div>';
$('kmFly').after(kmFind);
const kmFsLens = kmFind.querySelector('svg > g'), kmFsP = [...kmFind.querySelectorAll('.th')], kmFsG = $('kmFsG'), kmFsF = $('kmFsF'), kmFsB = $('kmFsB'), KM_FS0 = `найти ${ED_MAC ? '⌘F' : 'Ctrl+F'}`;
const kmMarks = document.createElement('div'); kmMarks.id = 'kmMarks'; kmMarks.setAttribute('aria-hidden', 'true'); edIn.appendChild(kmMarks);

// ---- the place: a size of the window or the theme (kmFlyBuild). The row lies along the radius of the height y, its right end 54 px outside the rim ----
function kmFsFit() {
  const [cx, cy, R] = kmRim(), U = Math.min(1, H / 900, W / 1300), y = Math.max(60, Math.min(76, H * .085)), x0 = 34 + 166 * U, w = Math.max(92, Math.min(260, cx - Math.sqrt(R * R - (y - cy) ** 2) - 50 - x0)), t = kmRimT(y), deg = (t * 180 / Math.PI).toFixed(2), [lx, ly] = kmRimP(t, R + 16);
  Object.assign(kmFsF.style, { left: (kmRimP(t, R + 54)[0] - w).toFixed(2) + 'px', top: (y - 19).toFixed(2) + 'px', width: w.toFixed(2) + 'px', transform: `rotate(${deg}deg)` });
  kmFsLens.setAttribute('transform', `translate(${lx.toFixed(2)} ${ly.toFixed(2)}) rotate(${deg})`); KF.tip = kmRimP(t, R - 24); KF.x1 = kmCodeX(); kmFsText(); kmFsTh.on = false;
}
function kmFsText() { const q = $('pkIn').value; kmFsB.textContent = q || KM_FS0; kmFsB.classList.toggle('q', !!q); }

// ---- open and closed ----
function kmFsNodes(here) {
  const q = $('pkIn'); if (here === kmFsF.contains(q)) return;
  if (here) { kmFsB.after(q); $('kmFsO').append($('pkHow'), $('pkCount')); q.placeholder = KM_FS0; }
  else { $('pkScope').after(q, $('pkHow')); $('pkPath').after($('pkCount')); q.removeAttribute('placeholder'); }
}
function kmFsShow(on, home) {                                                               // home: the nodes go back to the window (closed, they stay till then: the switches fade)
  if (on !== kmFs()) {
    if (on) { if (dgOn) dgOff(); for (const k of ['commit', 'files', 'set']) if (KMF[k][0]()) KMF[k][2](); kmFsNodes(true); KF.x1 = kmCodeX(); KF.sl = edBody.scrollLeft; }   // one thing at a time at the left; the functions only step aside (away, dial.js)
    pk.view = on ? 'km' : ''; KF.hits = KF.doc = KF.s = KF.lines = null; KF.at = []; KF.saw = []; KF.now = -1; KF.long = false;
    const say = on ? 'addEventListener' : 'removeEventListener'; edBody[say]('mousedown', kmFsPress); edBody[say]('scroll', kmFsSide, { passive: true });
    if (!on) { clearTimeout(pk.t); pk.seq++; pk.press = null; kmMarks.textContent = ''; KF.shown = []; KF.rows.clear(); kmDimFind(null); kmFsThread(); kmFsText(); }
    document.documentElement.classList.toggle('km-find', on); if (on && kmEye) kmSync();      // at once: under the functions the field is out of sight and would not take the focus
  }
  if (home && !on) kmFsNodes(false);
}
function kmFsLeave() {                                                                       // Esc: the caret on the chosen place, the code stands. Typing in the code already: the caret stays
  const h = pk.hits[pk.sel], m = h && (h.m[pk.k] || h.m[0]), go = m && cur && h.path === cur.path && document.activeElement !== ta, b = go && starts[h.line - 1];
  kmFsShow(false); if (!cur) return; if (go) ta.setSelectionRange(b + m[0], b + m[1]); ta.focus({ preventScroll: true }); draw();
}
function kmFsPress(e) { if (!e.button) { kmFsShow(false); queueDraw(); } }                   // a click in the code: closed, the caret where the click puts it
function kmFsSide() { const x = edBody.scrollLeft; if (x !== KF.sl) { KF.sl = x; queueDraw(); } }

// ---- what is found ----
function kmFsCount() {                                                                       // once for an answer
  if (KF.hits === pk.hits) return; KF.hits = pk.hits; KF.doc = cur; KF.s = starts; KF.lines = null; let n = 0; KF.pre = pk.hits.map(h => (n += h.m.length) - h.m.length); KF.n = n;
}
const kmFsLines = hits => KF.lines && KF.hits === hits ? KF.lines : KF.hits === hits ? KF.lines = new Set(hits.map(h => h.line - 1)) : new Set(hits.map(h => h.line - 1));   // for the scale
const kmFsNow = () => KF.n ? KF.pre[pk.sel] + pk.k : -1;
function kmFsNear() {                                                                        // from peekRun, which has taken the first line from the caret on: the place at the caret or after it
  const h = pk.hits[pk.sel], a = ta.selectionStart, i = lineAt(a), c = a - starts[i]; if (h.line - 1 !== i) return;
  let k = h.m.findIndex(m => m[0] === c); if (k < 0) k = h.m.findIndex(m => m[1] >= c); if (k < 0) { pk.sel = (pk.sel + 1) % pk.hits.length; k = 0; } pk.k = k;
}
function kmFsStep(d) {                                                                       // by places, round
  const k = pk.k + d; if (k >= 0 && k < pk.hits[pk.sel].m.length) pk.k = k; else { pk.sel = (pk.sel + d + pk.hits.length) % pk.hits.length; pk.k = d > 0 ? 0 : pk.hits[pk.sel].m.length - 1; } peekPaint();
}
function kmFsAgain() {                                                                       // another file, or another text in it: the code does not move
  const was = KF.doc === cur && pk.hits[pk.sel], ln = was ? was.line : caret()[0] + 1; let hits = []; try { if (pk.q) hits = peekFile(pk.q, pk.how); } catch (e) {}
  const i = hits.findIndex(h => h.line >= ln); pk.hits = hits; pk.sel = Math.max(0, i); pk.k = was && hits[pk.sel] && hits[pk.sel].line === ln ? Math.min(pk.k, hits[pk.sel].m.length - 1) : 0;
  kmFsCount(); KF.saw = [hits, pk.sel, pk.k]; kmFsSay();
}
function kmFsSay() { const t = pk.bad ? 'не читается' : !pk.q ? '' : KF.n ? `<b>${kmFsNow() + 1}</b> из ${KF.n}` : 'нет', e = $('pkCount'); if (e.innerHTML !== t) e.innerHTML = t; }
function kmFsPaint() {                                                                       // from peekPaint: another query or another place
  if (!kmOn()) return kmFsShow(false); kmFsCount(); kmFsSay(); const now = [pk.hits, pk.sel, pk.k], go = pk.hits.length && !ovSame(now, KF.saw); KF.saw = now; if (!go || !kmFsSee()) queueDraw();
}
function kmFsSee() {                                                                         // a word out of clear sight is brought to 46 % of the field; true: the code is drawn by that
  const h = pk.hits[pk.sel], i = h.line - 1, [x, w] = kmFsPlace(); if (FOLD.list.some(b => i > b.a && i <= b.a + b.n)) foldOpen(starts[i], starts[i]);
  const f = edBody.clientHeight, y = edPad + (rowOf(i) + .5) * LH - edBody.scrollTop, W0 = edWidth(), s = edBody.scrollLeft, right = pl.on ? KM_PL.room : 110;   // right: the plate lies over the end of the field
  if (x < s + 30) edBody.scrollLeft = Math.max(0, x - 90); else if (x + w > s + W0 - right) edBody.scrollLeft = Math.min(x - 30, x + w - W0 + right + 20); KF.sl = edBody.scrollLeft;
  if (y >= 60 && y <= f - 110) return false; kmGlideTo(i, .46 - LH / 2 / f); return true;
}
function kmFsPlace() { const h = pk.hits[pk.sel], m = h.m[pk.k] || h.m[0], l = lineText(h.line - 1, ta.value), x = colX(l, m[0]); return [16 + x, colX(l, m[1]) - x]; }   // from the left of the lines: where it begins, how wide it is

// ---- in each draw(), the first of all that follows it: the scale, the plate and the mask take what is found here ----
function kmFsSync() {
  if (!kmFs()) return; if (!kmOn() || !cur) return kmFsShow(false); if (KF.doc !== cur || KF.s !== starts) kmFsAgain(); kmFsDraw(); kmFsThread();
}
function kmFsDraw() {                                                                        // the strokes: those of a row live as long as it is painted, so another block of 16 rows makes only its own
  const now = kmFsNow(), at = [pk.hits, LH, CHW, FOLD.ver, nLines, KF.long ? KF.sl >> 9 : '', hlTop, hlRows.length], on = n => { for (const q of KF.shown) if (q[0] === n) return q[4]; };
  if (ovSame(at, KF.at)) { if (now === KF.now) return; const a = on(KF.now), b = on(now); if (a) a.className = ''; if (b) b.className = 'on'; KF.now = now; if (KF.shown.length > 90) kmFsMask(); return; }
  if (!ovSame(at.slice(0, 6), KF.at.slice(0, 6))) { kmMarks.textContent = ''; KF.rows.clear(); } const end = hlTop + hlRows.length; for (const [r, list] of KF.rows) if (r < hlTop || r >= end) { for (const q of list) q[4].remove(); KF.rows.delete(r); }
  const v = ta.value, L = pk.hits, fresh = []; let p = 0, q = L.length; const i0 = lineOf(hlTop); while (p < q) { const c = (p + q) >> 1; if (L[c].line - 1 < i0) p = c + 1; else q = c; }
  KF.long = false; KF.shown = [];
  for (let r = hlTop; r < end && p < L.length; r++) {
    const i = lineOf(r); while (p < L.length && L[p].line - 1 < i) p++; if (p === L.length || L[p].line - 1 !== i) continue;
    const l = lineText(i, v), wide = l.length > LONG, from = wide ? ((KF.sl >> 9) - 1) * 512 : -Infinity, to = wide ? from + W + 1536 : Infinity; if (wide) KF.long = true;   // of a minified line only the part in sight, as it is painted
    let list = KF.rows.get(r); if (!list) { KF.rows.set(r, list = []); L[p].m.forEach(([a, b], k) => { const x = 16 + colX(l, a), w = 16 + colX(l, b) - x; if (x + w >= from && x <= to) { const o = [KF.pre[p] + k, x, w, r * LH, null]; list.push(o); fresh.push(o); } }); }
    KF.shown.push(...list);
  }
  at[5] = KF.long ? KF.sl >> 9 : ''; KF.at = at; KF.now = now;
  if (fresh.length) { hlTpl.innerHTML = fresh.map(([, x, w, y]) => `<i style="left:${(x - 3).toFixed(1)}px;top:${y + LH / 2 + 4.5}px;width:${(w + 6).toFixed(1)}px"></i>`).join(''); [...hlTpl.content.children].forEach((e, k) => { fresh[k][4] = e; }); kmMarks.append(hlTpl.content); }
  for (const q of KF.shown) { const c = q[0] === now ? 'on' : ''; if (q[4].className !== c) q[4].className = c; } kmFsMask();
}
function kmFsMask() {                                                                        // the words stay bright: 90 of them at most, those nearest to the chosen one
  if (!pk.q) return kmDimFind(null); if (!KF.n) return kmDimFind(.5, 'none'); let L = KF.shown;
  if (L.length > 90) { let c = L.findIndex(p => p[0] >= KF.now); if (c < 0) c = L.length; c = Math.max(0, Math.min(L.length - 90, c - 45)); L = L.slice(c, c + 90); }
  kmDimFind(.27, L.map(([, x, w, y]) => `linear-gradient(#000, #000) ${(x - 1).toFixed(1)}px calc(${y}px - var(--kdt)) / ${(w + 2).toFixed(1)}px ${LH}px no-repeat`).join(', ') || 'none');
}

// ---- the thread: from the lens, 24 px inside the rim, to the chosen word. It holds on to the word in a scroll; to another word it flows in frames of its own, which stop ----
const kmFsTh = { x: 0, d: 0, to: [0, 0], on: false, raf: 0, t: 0, key: '' };                 // x: its end from the left of the lines, d: from the top of them; to: where they go
function kmFsThread() {
  const T = kmFsTh; if (!kmFs() || !KF.n) { T.on = false; cancelAnimationFrame(T.raf); T.raf = 0; if (T.key) { T.key = ''; kmFsP.forEach(p => p.removeAttribute('d')); } return; }
  T.to = [kmFsPlace()[0] - 18, (rowOf(pk.hits[pk.sel].line - 1) + .5) * LH + 9.5]; const far = Math.abs(T.to[0] - T.x) + Math.abs(T.to[1] - T.d) > .02;
  if (!T.on || kmCalm.matches) [T.x, T.d] = T.to; else if (far && !T.raf) { T.t = performance.now(); T.raf = requestAnimationFrame(kmFsTick); } T.on = true; kmFsLine();
}
function kmFsTick() {
  const T = kmFsTh, t = performance.now(), k = 1 - Math.exp(-Math.min(50, t - T.t) / 1000 * 13); T.raf = 0; if (!T.on) return; T.t = t; let live = false;
  for (const [f, to] of [['x', T.to[0]], ['d', T.to[1]]]) { const d = to - T[f]; if (Math.abs(d) < .3) T[f] = to; else { T[f] += d * k; live = true; } } if (live) T.raf = requestAnimationFrame(kmFsTick); kmFsLine();
}
function kmFsLine() {
  const T = kmFsTh, n = v => +v.toFixed(1), [xs, ys] = KF.tip.map(n), x = n(KF.x1 + T.x - KF.sl), y = ru.top + edPad - drawRaw + T.d, one = v => Math.max(0, Math.min(1, v)), o = one((y - ru.top - 12) / 26) * one((ru.bot - 20 - y) / 40), Y = n(Math.max(-99, Math.min(H + 99, y)));
  const key = [xs, ys, x, o ? Y : '', o.toFixed(2)].join(); if (key === T.key) return; T.key = key; const m = (x - xs) / 2;
  kmFsP.forEach((p, i) => { const u = [0, -6, 6][i]; p.style.opacity = (i ? .5 : 1) * o; if (o) p.setAttribute('d', `M${xs} ${ys}C${n(xs + m)} ${n(ys + u)} ${n(x - m)} ${n(Y + u)} ${x} ${Y + .01}`); }); kmFsG.setAttribute('x1', xs); kmFsG.setAttribute('x2', x + 1);
}
drawAfter.unshift(kmFsSync);
dgAfter.push(() => { if (kmFs() && dgOn && dgOn.items) { kmFsShow(false); queueDraw(); } });   // the show of all the errors: it or the search

// ---- the mouse ----
kmFsB.addEventListener('mousedown', e => e.preventDefault()); kmFsB.addEventListener('click', () => peekOpen('file'));
{ const c = kmFsLens.lastChild; c.addEventListener('mousedown', e => e.preventDefault()); c.addEventListener('click', e => { if (kmFs()) { peekStep(e.shiftKey ? -1 : 1); $('pkIn').focus(); } else peekOpen('file'); }); }
$('pkCount').addEventListener('mousedown', e => { if (kmFs()) e.preventDefault(); }); $('pkCount').addEventListener('click', e => { if (kmFs()) peekStep(e.shiftKey ? -1 : 1); });
$('pkIn').addEventListener('focusout', e => { if (kmFs() && !$('pkIn').value && document.activeElement !== $('pkIn') && !kmFsF.contains(e.relatedTarget)) { kmFsShow(false); queueDraw(); } });   // the empty field is left. Another window in front of the page leaves it the active one
