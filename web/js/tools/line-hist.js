'use strict';
// ---- the history of the selected lines, Alt+H (#lh, css/tools/line-hist.css): over the whole page, on a dark ground with smoke (line-smoke.js), two windows with the
// whole file of one commit, every change of it marked: «стало» large and sharp, «было» small and out of focus till the pointer is on it. At the bottom the counter, the title, the author, the hash.
// ← older, → newer, Home the newest, End the oldest, ↑ ↓ and the wheel move the code, the wheel sideways or with Shift moves it sideways, − and + its size; Esc, Alt+H or a press on an empty place close.
// At the left edge the thread with every change of the file (line-map.js). The commits come from `linehist`, the two texts of one from `linehistat` (linehist.go). The scene under it sleeps: lhOn (stage.js), html.lh-open (base.css).
// Closed: no frame, no timer. Open and left alone: only the frames of the smoke ----
const lhs = { L: [], i: 0, n: 0, seq: 0, got: new Map(), want: 0, ly: null, gone: null, w: [], sy: 0, to: 0, sx: 0, tx: 0, roll: 0, at: 0, kz: .6, cw: 0, box: [], drawn: null, tHide: 0, tGone: 0, tCap: 0, tList: 0, tHash: 0, tSize: 0, px: -1, py: -1, eye: null, el: null, tEye: 0 };
// L: the commits, 0 the newest; i: the one asked for; n: how many; seq: the opening under way; got: i → the promise of its texts; want: the frame that will draw i; ly, gone: the layer on the screen and
// the one leaving; w: its windows (lhWin); sy → to: the scroll; sx → tx: the scroll sideways, px; roll, at: its frame and the time of the last one; kz: the size of the code; cw: the width of a sign, in sizes of the letter; drawn: what the layer was made of; t…: timers
// px, py: the pointer over the windows, −1: none; eye: the place shown sharp in the other window; el: its layer; tEye: the pause before that window moves
const LH_X = 104, LH_RIGHT = 96, LH_BLOCK = 40, LH_SPARE = 20, LH_STEP = 46, LH_LEAD = 80, LH_MAX = 2000, LH_PICK = 3000, LH_PAIR = 400, LH_LONG = 2000, LH_FLOW = 300000, LH_FLOW_ROW = 3000, LH_EYE = 120, LH_REDS = 12;   // the left edge of «стало», the right margin of «было»; rows in a block on the page, spare rows each way; ↑ ↓ in px; the px left before a changed word that is brought into the window; the most lines a commit may change in the file to be shown; the most lines selected (the server takes no more); the largest stretch (old × new lines) whose lines are matched by likeness; a line longer than this is not compared by words; the largest stretch (old × new words and signs) looked at as one text broken into other lines, and the most of them on one side; the pause of the pointer, ms, before the other window moves; the most removed lines shown at once in the other window
const LH_MON = 'января февраля марта апреля мая июня июля августа сентября октября ноября декабря'.split(' '), LH_MON3 = 'янв фев мар апр мая июн июл авг сен окт ноя дек'.split(' ');
const LH_NONE = 'эти строки ещё не в коммите', LH_MANY = 'слишком много строк: больше ' + LH_PICK, LH_CHANGED = `слишком много изменений: больше ${LH_MAX} строк`, LH_EMPTY = 'у этих строк нет истории', LH_BIG = 'файл слишком большой или не текст';
const LH_ERR = { 'no git in this folder': 'у этой папки нет git', 'too many lines': LH_MANY, 'no history': LH_EMPTY, 'the file has no history': LH_EMPTY, 'no such lines in the last commit': LH_NONE, 'file is too large': LH_BIG, 'not a text file': LH_BIG, 'the file is too large or not text': LH_BIG };
const lhDay = c => { const d = new Date(c.t * 1000); return `${d.getDate()} ${LH_MON[d.getMonth()]} ${d.getFullYear()}`; }, lhClamp = (a, b, x) => Math.max(a, Math.min(b, x));
const lhLines = t => { const L = t.split('\n'); if (L.length > 1 && !L[L.length - 1]) L.pop(); return L; };
const lhWide = s => { if (!s.includes('\t')) return s.length; let c = 0; for (const ch of s) c += ch === '\t' ? 4 - c % 4 : ch.length; return c; };   // the column after s, the tabs opened

// ---- opening: the selected lines → the lines of the last commit → its commits → the texts of the newest
function lhRange(v, a, b) {                                                                   // the lines of the selection, from 0; a selection that ends at the start of a line leaves it out; only empty ones: the nearest line below with text
  const B = v.split('\n'); let s = lineAt(a), e = lineAt(b > a && v[b - 1] === '\n' ? b - 1 : b);
  if (!B.slice(s, e + 1).some(x => x.trim())) { let k = e + 1; while (k < B.length && !B[k].trim()) k++; if (k < B.length) s = e = k; }
  return [s, e];
}
function lhToHead(hunks, s, e) {                                                              // lines s…e of the editor in the last commit, by the changed stretches {a, na, b, nb}; the end before the start: they are not there
  let from = s, to = e;
  for (const h of hunks) {
    if (s >= h.b + h.nb) from = s + h.a + h.na - h.b - h.nb; else if (s >= h.b) from = h.a;
    if (e >= h.b + h.nb) to = e + h.a + h.na - h.b - h.nb; else if (e >= h.b) to = h.a + h.na - 1;
  }
  return [from, to];
}
async function lhOpen() {
  if (lhOn || !cur || gitOpen || !$('cm').hidden || !$('rq').hidden || toolStop(false, true)) return;
  const d = cur, my = ++lhs.seq, [s, e] = lhRange(ta.value, ta.selectionStart, ta.selectionEnd); let a = s, b = e;
  if (e - s >= LH_PICK) return flash(LH_MANY, true);
  if (typeof d.head === 'string') {                                                          // no committed text: the server says why (no git here, a new file)
    marksNow(d); [a, b] = lhToHead([...d.hunks].sort((x, y) => x.b - y.b), s, e); b = Math.min(b, lhLines(d.head).length - 1);   // the marks are counted afresh: the last keystroke may not be in them yet
    if (b < a) return flash(LH_NONE, true); if (b - a >= LH_PICK) return flash(LH_MANY, true);
  }
  try {
    const r = await call('linehist', { path: d.path, line: a + 1, n: b - a + 1 }); if (my !== lhs.seq || cur !== d) return;
    if (!r.items || !r.items.length) return flash(LH_EMPTY, true);
    lhs.L = r.items; lhs.n = r.items.length; lhs.i = 0; lhs.got.clear();
    const t = await lhGet(0); if (my !== lhs.seq || cur !== d || gitOpen || sess) return;
    lhShowAll(t);
  } catch (x) { if (my === lhs.seq) flash(LH_ERR[x.message] || 'история недоступна', true); }
}
function lhGet(k) {                                                                          // the texts of commit k, asked for once; the neighbours are asked for ahead
  let p = lhs.got.get(k); if (p) return p; const c = lhs.L[k];
  p = call('linehistat', { hash: c.hash, path: c.path, from: c.from }).then(r => r.none ? { say: LH_BIG } : r); p.catch(() => { if (lhs.got.get(k) === p) lhs.got.delete(k); });
  lhs.got.set(k, p); return p;
}
function lhNear() { for (const k of lhs.got.keys()) if (Math.abs(k - lhs.i) > 2) lhs.got.delete(k); for (const k of [lhs.i + 1, lhs.i - 1]) if (k >= 0 && k < lhs.n) lhGet(k).catch(() => {}); }
function lhSleep() { wakeRun(); coinRun(); rnSpinRun(); rpTell(); rdWake(); kick(); }          // those under it with a frame, a timer or a picture of their own look at lhOn again: the one place, for opening and closing
const lhSmokeOn = () => typeof lhSmoke === 'object', lhState = () => ({ i: lhs.i, n: lhs.n, boxes: lhs.box });
function lhShowAll(t) {
  if (typeof dgOff === 'function') dgOff(); cmpClose(); if (!$('pal').hidden) palette(false); rvClose(); dfClose();
  const el = $('lh'), syn = document.documentElement.dataset.syn; clearTimeout(lhs.tHide);
  if (syn) el.dataset.syn = syn; else delete el.dataset.syn;                                  // its own mark of the palette: the dark set of colours on a light theme too (syntax.css)
  lhOn = true; el.hidden = false; el.focus({ preventScroll: true }); getSelection().removeAllRanges(); document.documentElement.classList.add('lh-open'); lhSleep();
  $('lhRows').innerHTML = lhs.L.map((c, k) => { const d = new Date(c.t * 1000); return `<div data-k="${k}"><small>${d.getDate()} ${LH_MON3[d.getMonth()]}</small>${esc(c.msg)}</div>`; }).join('');
  $('lhLst').style.visibility = lhs.n > 1 ? '' : 'hidden'; lhPlace(); lhCount(); lhCaption(); lhDraw(t, true);
  if (lhSmokeOn()) lhSmoke.open($('lhBg'), lhState());
  void el.offsetWidth; el.classList.add('on'); addEventListener('resize', lhSized); lhNear();
}
function lhClose() {
  lhs.seq++; if (!lhOn) return;
  lhOn = false; const el = $('lh'); el.classList.remove('on'); document.documentElement.classList.remove('lh-open'); removeEventListener('resize', lhSized);
  lhEyeOff(); lhs.px = -1; for (const t of ['tGone', 'tCap', 'tList', 'tHash', 'tSize']) { clearTimeout(lhs[t]); lhs[t] = 0; }
  cancelAnimationFrame(lhs.want); cancelAnimationFrame(lhs.roll); lhs.want = lhs.roll = 0; lhMapStop(); lhList(false); getSelection().removeAllRanges();
  if (lhSmokeOn()) lhSmoke.close();
  lhs.tHide = setTimeout(() => { lhs.tHide = 0; el.hidden = true; $('lhStage').textContent = ''; $('lhRows').textContent = ''; lhs.ly = lhs.gone = lhs.drawn = lhs.el = null; lhs.w = []; }, still ? 0 : 500);
  if (slabOn) $('sb').focus({ preventScroll: true }); else if (cur) ta.focus({ preventScroll: true });
  lhSleep();
}

// ---- another commit: the bottom at once, the windows with the next frame; of many asked for in a row only the last is drawn
function lhGo(k) {
  k = lhClamp(0, lhs.n - 1, k); if (k === lhs.i) return; lhs.i = k; lhCount(); getSelection().removeAllRanges();
  $('lhCap').classList.add('no'); clearTimeout(lhs.tCap); lhs.tCap = setTimeout(() => { lhs.tCap = 0; lhCaption(); }, 290);
  if (!lhs.want) lhs.want = requestAnimationFrame(lhWant);
}
function lhWant() {
  lhs.want = 0; const k = lhs.i, my = lhs.seq, put = t => { if (lhOn && my === lhs.seq && k === lhs.i) { lhDraw(t); lhNear(); if (lhSmokeOn()) lhSmoke.go(lhState()); } };
  lhGet(k).then(put, () => put({ say: 'история недоступна' }));
}
function lhCount() {
  $('lhNum').textContent = `${lhs.n - lhs.i} из ${lhs.n}`; $('lhOld').disabled = lhs.i >= lhs.n - 1; $('lhNew').disabled = lhs.i <= 0;
  [...$('lhRows').children].forEach((e, k) => e.classList.toggle('y', k === lhs.i));
}
function lhCaption() {
  const c = lhs.L[lhs.i]; $('lhMsg').textContent = c.msg; $('lhDes').textContent = (c.body || '').trim(); $('lhWho').textContent = c.a; lhHash(); $('lhCap').classList.remove('no');
}
function lhHash() { clearTimeout(lhs.tHash); lhs.tHash = 0; $('lhHash').textContent = lhs.L[lhs.i].hash.slice(0, 7); }

// ---- what the commit did to the file: the stretches from the server ([oStart, oCount, nStart, nCount], the numbers of `git diff -U0`), h: the real ones, hs: those of
// spaces alone too. Inside a stretch the old lines are matched with the new ones, inside a pair the words
const lhTok = (s, most = Infinity) => { const r = [], re = /[\p{L}\p{N}_$]+|=>|[^\s]/gu; let m; while (r.length < most && (m = re.exec(s))) r.push({ t: m[0], c: m.index, w: /[\p{L}\p{N}_$]/u.test(m[0]) ? 3 : 1 }); return r; };   // t: a word or a sign, the spaces are left out; c: its column; w: its weight; most: no more of them than this
function lhCommon(a, b) {                                                                    // the heaviest common run of words and signs: the table, from the end
  const n = b.length + 1, M = new Uint32Array((a.length + 1) * n);
  for (let x = a.length - 1; x >= 0; x--) for (let y = b.length - 1; y >= 0; y--) M[x * n + y] = a[x].t === b[y].t ? M[(x + 1) * n + y + 1] + a[x].w : Math.max(M[(x + 1) * n + y], M[x * n + y + 1]);
  return M;
}
function lhWords(A, B, second) {                                                             // [from, to] columns of what is only in A (second: only in B); neighbours are one; null: a line too long to compare
  if (A.length > LH_LONG || B.length > LH_LONG) return null;
  const a = lhTok(A), b = lhTok(B), n = b.length + 1, M = lhCommon(a, b), keep = new Set(), T = second ? b : a, s = second ? B : A, out = []; let x = 0, y = 0, open = null;
  while (x < a.length && y < b.length) if (a[x].t === b[y].t) { keep.add(second ? y : x); x++; y++; } else if (M[(x + 1) * n + y] >= M[x * n + y + 1]) x++; else y++;
  T.forEach((t, k) => { if (keep.has(k)) open = null; else if (open) open[1] = t.c + t.t.length; else out.push(open = [t.c, t.c + t.t.length]); });
  return out.map(r => r.map(c => lhWide(s.slice(0, c))));
}
function lhPairs(A, B, h) {                                                                  // the lines of a stretch in order: {o, n}, −1 for a line that only came or only went
  const out = [], { a, na, b, nb } = h;
  if (!na || !nb || na * nb > LH_PAIR) { for (let k = 0; k < Math.max(na, nb); k++) out.push({ o: k < na ? a + k : -1, n: k < nb ? b + k : -1 }); return out; }
  const TA = [], TB = [], n = nb + 1, S = new Float64Array(na * nb), M = new Float64Array((na + 1) * n), sum = T => T.reduce((q, t) => q + t.w, 0), cut = s => lhTok(s.slice(0, 300));
  for (let k = 0; k < na; k++) TA.push(cut(A[a + k])); for (let k = 0; k < nb; k++) TB.push(cut(B[b + k]));
  const WA = TA.map(sum), WB = TB.map(sum);
  for (let x = na - 1; x >= 0; x--) for (let y = nb - 1; y >= 0; y--) {
    const like = na === 1 && nb === 1 ? 1 : WA[x] + WB[y] ? 2 * lhCommon(TA[x], TB[y])[0] / (WA[x] + WB[y]) : 0, s = S[x * nb + y] = like >= .4 ? like : 0;
    M[x * n + y] = Math.max(M[(x + 1) * n + y], M[x * n + y + 1], s ? M[(x + 1) * n + y + 1] + s : 0);
  }
  let x = 0, y = 0;
  while (x < na || y < nb) {
    if (x < na && y < nb && S[x * nb + y] && M[x * n + y] === M[(x + 1) * n + y + 1] + S[x * nb + y]) out.push({ o: a + x++, n: b + y++ });
    else if (x < na && (y >= nb || M[(x + 1) * n + y] >= M[x * n + y + 1])) out.push({ o: a + x++, n: -1 }); else out.push({ o: -1, n: b + y++ });
  }
  return out;
}
// a stretch that is the same text broken into other lines (one line into nine, nine into one): the words are matched through the whole of it, not line by line. null: it is not one. Else its pairs in order, flow: true, a line may be
// in several of them; mo, mn: line → its mark as in lhMarks. It is one when .7 of the lighter side is in common, by words that have a common neighbour, and some line lies on two lines of the other side, each .7 in common.
// A gap is what stands between two common words: with words of both sides in it they are amber, else green or red. A comma of its own at the edge of a line comes from the breaking and is not marked
function lhFlow(S, h) {
  if (!h.na || !h.nb || h.na === 1 && h.nb === 1) return null; const ids = new Map();
  const take = (L, from, n) => {                                                             // T: the words and signs of a side, t: the number of the word, r: its line, m: the one it is matched with, g: how many matches stand before it; R: the lines, i…e: their part of T
    const T = [], R = [];
    for (let r = from; r < from + n; r++) { const i = T.length; for (const t of lhTok(L[r], LH_FLOW_ROW + 1 - i)) { let k = ids.get(t.t); if (k === undefined) ids.set(t.t, k = ids.size); T.push({ t: k, w: t.w, a: t.c, b: t.c + t.t.length, comma: t.t === ',', r: r - from, m: -1, g: 0 }); } if (T.length > LH_FLOW_ROW) return null; R.push({ r, i, e: T.length }); }
    return { T, R, W: T.reduce((q, t) => q + t.w, 0) };
  };
  const A = take(S.O, h.a, h.na), B = A && take(S.N, h.b, h.nb); if (!B || A.T.length * B.T.length > LH_FLOW) return null;
  const X = A.T, Y = B.T, need = Math.min(A.W, B.W) * .7, left = new Int32Array(ids.size); let sum = 0; if (!need) return null;
  for (const t of X) left[t.t]++; for (const t of Y) if (left[t.t] > 0) { left[t.t]--; sum += t.w; } if (sum < need) return null;   // not enough in common in any order: no table
  const M = lhCommon(X, Y), n = Y.length + 1, met = []; let x = 0, y = 0;
  while (x < X.length && y < Y.length) if (X[x].t === Y[y].t) met.push([x++, y++]); else if (M[(x + 1) * n + y] >= M[x * n + y + 1]) x++; else y++;
  for (let k = met.length - 2; k >= 0; k--) {                                                 // the first words of a line, matched with the same ones at the end of the line before its own (the walk takes the earliest), go to those beside their neighbour
    const c = met[k], [x, y] = c, [p, q] = met[k + 1], late = (T, a, b) => b > a + 1 && T[b - 1].t === T[a].t && T[b - 1].r === T[b].r && T[a].r !== T[b].r;
    if (p === x + 1 && X[x].r === X[p].r && late(Y, y, q)) c[1] = q - 1; else if (q === y + 1 && Y[y].r === Y[q].r && late(X, x, p)) c[0] = p - 1;
  }
  for (const [x, y] of met) { X[x].m = y; Y[y].m = x; }
  sum = 0; met.forEach(([x, y], k) => { const p = met[k - 1], q = met[k + 1]; if (p && p[0] === x - 1 && p[1] === y - 1 || q && q[0] === x + 1 && q[1] === y + 1) sum += X[x].w; }); if (sum < need) return null;
  for (const { T, R } of [A, B]) {
    let g = 0; for (const t of T) { t.g = g; if (t.m >= 0) g++; } g = 0;
    for (const q of R) {                                                                     // words: the weight of its words; word: it has them; own: none of its words (of its signs, if it has no words) is common; all: all is common; much: .7 is
      const L = T.slice(q.i, q.e), hit = L.filter(t => t.m >= 0), rest = new Set(L.filter((t, k) => t.m < 0 && !(t.comma && hit.length && (!k || k === L.length - 1)))), w = hit.reduce((v, t) => v + t.w, 0);
      q.g0 = g; q.g1 = g += hit.length; q.rest = rest; q.words = L.reduce((v, t) => t.w > 1 ? v + t.w : v, 0); q.word = q.words > 0; q.own = L.length > 0 && !hit.some(t => t.w > 1 || !q.word); q.all = hit.length > 0 && !rest.size; let v = w; for (const t of rest) v += t.w; q.much = w > 0 && w >= v * .7;
    }
  }
  const links = []; let c = null;                                                            // the lines that have something in common: a line of one side and a line of the other; k: the weight of the words; word: by a word with a common neighbour in the same two lines
  for (const [x, y] of met) {
    const o = A.R[X[x].r], n = B.R[Y[y].r], w = X[x].w; if (!c || c.o !== o || c.n !== n) links.push(c = { o, n, w: 0, k: 0, word: false, x: -2, y: -2, was: 0 });
    if (w > 1) c.k += w; if (c.x === x - 1 && c.y === y - 1 && Math.max(w, c.was) > 1) c.word = true; c.w += w; c.x = x; c.y = y; c.was = w;
  }
  const part = (l, q) => q.much && (l.word || q.all && l.k === q.words);                             // line q of the link l is a part of the other one
  const broken = (me, ot) => { const q = new Map(); for (const l of links) if (part(l, l[ot])) { const v = q.get(l[me]) || [0, false]; q.set(l[me], [v[0] + 1, v[1] || l[ot].word]); } return [...q.values()].some(v => v[0] > 1 && v[1]); };
  if (!broken('o', 'n') && !broken('n', 'o')) return null;
  const P = [], add = (o, n) => P.push({ o: o.r, n: n.r }), seen = new Set(), best = new Map();
  for (const l of links) { if (l.o.own || l.n.own) continue; if (part(l, l.n) || part(l, l.o)) { add(l.o, l.n); seen.add(l.o).add(l.n); } for (const q of [l.o, l.n]) if (!best.has(q) || best.get(q).w < l.w) best.set(q, l); }
  for (const [q, l] of best) if (!seen.has(q)) add(l.o, l.n);
  const gaps = [A, B].map(({ T, R }) => { const q = new Map(); for (const t of T) if (t.m < 0 && t.w > 1) { const v = q.get(t.g) || []; if (v[v.length - 1] !== R[t.r]) v.push(R[t.r]); q.set(t.g, v); } return q; }), both = g => gaps[0].has(g) && gaps[1].has(g);   // gap → the lines of a side with words of their own in it
  const bare = [A, B].map(({ R }) => { const q = new Map(); for (const v of R) if (v.i === v.e) q.set(v.g0, [...(q.get(v.g0) || []), v]); return q; });   // the empty lines, by gaps too
  [A, B].forEach(({ T, R }, s) => {                                                          // a line with nothing in common stands with the one that took its place, or with the line both its neighbours are in; else it has no pair
    const join = (q, v) => s ? add(v, q) : add(q, v), other = [A, B][1 - s].R;
    for (const q of R) {
      const empty = q.i === q.e; if (!q.own && !empty) continue; const t = empty ? null : T.slice(q.i, q.e).find(t => t.m < 0 && both(t.g)), mine = empty ? bare[s].get(q.g0) : t && gaps[s].get(t.g), its = empty ? bare[1 - s].get(q.g0) : t && gaps[1 - s].get(t.g);
      const k = mine ? mine.indexOf(q) : -1, v = k >= 0 && its && (empty ? its[k] : its[Math.min(k, its.length - 1)]), p = met[q.g0 - 1], e = met[q.g1], row = m => [X, Y][1 - s][m[1 - s]].r;
      if (v) join(q, v); else if (p && e && row(p) === row(e)) join(q, other[row(p)]);
    }
  });
  P.sort((p, q) => p.o - q.o || p.n - q.n); const out = [], go = new Set(), gn = new Set(); let ln = -1, lo = -1;
  const keep = P.filter(p => { if (p.n < ln || p.o === lo && p.n === ln) return false; lo = p.o; ln = p.n; go.add(lo); gn.add(ln); return true; }); let o = h.a, m = h.b;
  const alone = (a, b) => { for (; o < a; o++) if (!go.has(o)) out.push({ o, n: -1 }); for (; m < b; m++) if (!gn.has(m)) out.push({ o: -1, n: m }); };
  for (const p of keep) { alone(p.o, p.n); out.push(p); } alone(h.a + h.na, h.b + h.nb);
  const mark = ({ T, R }, L, met) => new Map(R.map(q => {                                    // the marks of a side: as in lhMarks, a run of words that only this side has is [from, to, 'all']
    if (q.i === q.e) return [q.r, met.has(q.r) ? 'soft' : true]; if (!q.rest.size) return [q.r, 'soft']; if (q.own) return [q.r, [...q.rest].some(t => both(t.g)) ? [] : true];
    const v = []; let open = null; for (let k = q.i; k < q.e; k++) { const t = T[k]; if (!q.rest.has(t)) open = null; else if (open) open[1] = t.b; else v.push(open = both(t.g) ? [t.a, t.b] : [t.a, t.b, 'all']); }
    for (const w of v) for (const k of [0, 1]) w[k] = lhWide(L[q.r].slice(0, w[k])); return [q.r, v];
  }));
  out.flow = true; out.mo = mark(A, S.O, go); out.mn = mark(B, S.N, gn); return out;
}
const lhHunks = L => (L || []).map(([a, na, b, nb]) => ({ a: na ? a - 1 : a, na, b: nb ? b - 1 : b, nb }));   // from 0; an empty side stands before its line
function lhSides(t, c) {                                                                     // both texts of the commit and the row each window stands at; null: too much is changed
  const N = lhLines(t.new || ''), born = typeof t.old !== 'string', O = born ? [] : lhLines(t.old), H = born ? [] : lhHunks(t.h), soft = born ? [] : lhHunks(t.hs), all = k => soft.reduce((q, h) => q + h[k], 0);   // the most is counted with the spaces: a file formatted anew is too much too
  if (Math.max(all('na'), all('nb'), born ? N.length : 0) > LH_MAX) return null;
  const n0 = c.n[0] - 1, n1 = n0 + c.n[1], o0 = c.o[0] - 1, o1 = o0 + c.o[1], S = { O, N, H, soft, n0, n1, o0, o1, map: null, pairs: new Map() }; let no = Math.max(0, n0), oo = Math.max(0, o0);   // n0…n1, o0…o1: the lines followed, on each side; map: the rows of the thread (line-map.js)
  find: for (const h of [...H, ...soft]) {                                                   // the first changed line of those followed; a side without it stands at the line above
    if (!(h.b < n1 && h.b + h.nb > n0 || h.a < o1 && h.a + h.na > o0)) continue; let po = h.a, pn = h.b;
    for (const p of lhPaired(S, h)) {
      if (p.n >= 0 && p.n >= n0 && p.n < n1 || p.o >= 0 && p.o >= o0 && p.o < o1) { no = p.n >= 0 ? p.n : Math.max(0, pn - 1); oo = p.o >= 0 ? p.o : Math.max(0, po - 1); break find; }
      if (p.o >= 0) po = p.o + 1; if (p.n >= 0) pn = p.n + 1;
    }
  }
  const side = (L, at, text, path) => {                                                      // wide: the longest line, in signs
    const lg = langOf(path); let wide = 0; for (const s of L) if (s.length * 4 > wide) wide = Math.max(wide, lhWide(s)); return { L, lg, st: scan(text, lg).states, at: lhClamp(0, L.length - 1, at), wide };
  };
  S.n = side(N, no, t.new || '', c.path); S.o = born ? null : side(O, oo, t.old, c.from || c.path); S.wide = Math.max(92, S.n.wide, S.o ? S.o.wide : 0); return S;
}
function lhPaired(S, h) {                                                                    // the pairs of a stretch, kept; cuts: the runs of lines that only went, {at: the new line they stood before, o: the first of them, n: how many}
  let p = S.pairs.get(h); if (p) return p; S.pairs.set(h, p = lhFlow(S, h) || lhPairs(S.O, S.N, h)); p.cuts = []; let at = h.b, c = null;
  for (const q of p) if (q.n >= 0) { at = q.n + 1; c = null; } else if (c) c.n++; else p.cuts.push(c = { at, o: q.o, n: 1 });
  return p;
}
function lhWord(S, p, old) { const k = old ? 'wo' : 'wn'; if (p[k] === undefined) p[k] = lhWords(S.O[p.o], S.N[p.n], !old); return p[k]; }   // the changed words of a pair on one side, counted once
function lhCuts(S, from, to) {                                                               // the removals that stand before the new lines from…to; after the last line: with the last ones
  const out = []; for (const h of S.H) if (h.b <= to && h.b + h.nb >= from) for (const c of lhPaired(S, h).cuts) if (c.at >= from && (c.at < to || to === S.N.length)) out.push(c);
  return out;
}
function lhMate(S, old, r) {                                                                 // line r of one side on the other: {row, n}, n lines from row on (more than one where a line is broken into several), or {at}: it has no pair, its place is before that line; cut: the removal it is of
  const A = old ? 'a' : 'b', K = old ? 'na' : 'nb', B = old ? 'b' : 'a', J = old ? 'nb' : 'na', me = old ? 'o' : 'n', ot = old ? 'n' : 'o'; let d = 0;
  for (const h of S.H) {
    if (r < h[A]) break; if (r >= h[A] + h[K]) { d = h[B] + h[J] - h[A] - h[K]; continue; }
    const P = lhPaired(S, h); let at = h[B]; for (let k = 0; k < P.length; k++) { const p = P[k]; if (p[me] === r) { let e = k; while (e + 1 < P.length && P[e + 1][me] === r) e++; return p[ot] >= 0 ? { row: p[ot], n: P[e][ot] - p[ot] + 1 } : { at, cut: old ? P.cuts.find(c => r >= c.o && r < c.o + c.n) : null }; } if (p[ot] >= 0) at = p[ot] + 1; }
  }
  return { row: r + d, n: 1 };
}
function lhFirst(S) {                                                                        // the column of the first changed word of «стало» in the lines followed; 0: none, or a whole new line comes before it
  for (const h of S.H) if (h.b < S.n1 && h.b + h.nb > S.n0) for (const p of lhPaired(S, h)) {
    if (p.n < S.n0 || p.n >= S.n1) continue; const f = S.pairs.get(h).mn, v = f && f.get(p.n); if (v === 'soft') continue; if (v) return v.length ? v[0][0] : 0; if (p.o < 0) return 0;
    const w = lhWord(S, p, false); if (w && w.length) return w[0][0];
  }
  return 0;
}
function lhMarks(S, old, from, to) {                                                         // rows from…to of one side: row → true (only came or went), the columns of its changed words ([from, to, 'all']: words that only came or only went), or 'soft' (only the spaces, or only the breaking into lines); flow: the rows of the stretches broken into other lines
  const m = new Map(), flow = m.flow = new Set(), A = old ? 'a' : 'b', K = old ? 'na' : 'nb', me = old ? 'o' : 'n', over = h => h[A] < to && h[A] + h[K] > from;
  for (const h of S.soft) if (over(h)) for (let r = Math.max(from, h[A]); r < Math.min(to, h[A] + h[K]); r++) if (h.na !== h.nb || S.O[r - h[A] + h.a] !== S.N[r - h[A] + h.b]) m.set(r, 'soft');   // the same text on both sides: only the end of the line is another
  for (const h of S.H) if (over(h)) {
    const P = lhPaired(S, h); if (P.flow) { for (let r = Math.max(from, h[A]); r < Math.min(to, h[A] + h[K]); r++) { m.set(r, P[old ? 'mo' : 'mn'].get(r)); flow.add(r); } continue; }
    for (const p of P) {
      const r = p[me]; if (r < from || r >= to) continue; if (p.o < 0 || p.n < 0) { m.set(r, true); continue; }
      const a = S.O[p.o], b = S.N[p.n], w = lhWord(S, p, old); if (!w || w.length || lhWord(S, p, !old).length) m.set(r, w || []); else if (a === b) m.delete(r); else m.set(r, 'soft');   // no word of its own but the other side has one more: the row is changed all the same
    }
  }
  return m;
}

// ---- the layer of one commit: two windows and their names; the sizes are those of the mock-up. The whole file is in a window, but only the rows that are seen, in blocks of LH_BLOCK, are on the page
function lhWin(e, cls, x, y, w, h, S, side, fz) {
  const el = document.createElement('div'), px = Math.round(fz * 1.68); el.className = 'lh-pn ' + cls; el.style.cssText = `left:${x}px;top:${y}px;width:${w}px;height:${h}px`;
  el.innerHTML = `<div class="lh-sc" style="font-size:${fz}px;line-height:${px}px"><div class="lh-bk" aria-hidden="true"></div><div class="lh-code"></div></div>`;
  const sc = el.firstChild; lhs.w.push({ S, side, old: cls === 'old', el, x, y, w, fz, d: 0, dt: 0, sc, bk: sc.firstChild, code: sc.lastChild, at: side.at, n: side.L.length, lh: px, cw: fz * lhs.cw, h, mx: Math.max(0, Math.ceil(side.wide * fz * lhs.cw) + 8 - w), a: 0, b: 0 }); e.append(el); return el;   // at: the row it stands at; n: rows; lh, cw: the height of a row, the width of a sign; mx: how far it goes sideways; a…b: the blocks on the page; x, y, w, h: its place; d → dt: how many rows it has gone by itself, to the place under the pointer
}
function lhRun(P, old, from, to, z = 0, marks = lhMarks(P.S, old, from, to), cuts = old ? [] : lhCuts(P.S, from, to)) {   // rows from…to of one side in the letters of window P: the text and the grounds under it, as HTML; z: the row the grounds are counted from
  const { L, st, lg } = old ? P.S.o : P.S.n; let text = '', bk = '';
  const put = (c, r, a, b) => { bk += `<i class="${c}" style="left:${(a * P.cw - 2).toFixed(1)}px;top:${(r - z) * P.lh + 1}px;width:${((b - a) * P.cw + 4).toFixed(1)}px;height:${P.lh - 2}px"></i>`; };
  const dot = (c, y) => { bk += `<b class="${c}" style="top:${y - 2.5}px"></b>`; };
  for (let r = from; r < to; r++) {
    const s = L[r], v = marks.get(r); text += paint(s, st[r], lg) + '\n'; if (v === undefined) continue; const end = lhWide(s.trimEnd());
    if (v !== 'soft') dot(v === true || marks.flow.has(r) && v.length && v.every(w => w[2]) ? (old ? 'del' : 'add') : 'chg', (r - z) * P.lh + P.lh / 2);   // one a line, of the kind its bead on the thread is of
    if (!end) { if (v !== 'soft') put(v === true ? 'all' : 'row', r, 0, 2); } else if (Array.isArray(v) && v.length) for (const [a, b, c] of v) put(c || 'word', r, a, b); else put(v === true ? 'all' : v === 'soft' ? 'soft' : 'row', r, lhWide(/^\s*/.exec(s)[0]), end);   // 'row': changed, with no words of its own on this side; an empty line: two signs wide
  }
  for (const c of cuts) dot('del', (c.at - z) * P.lh), bk += `<i class="cut" data-at="${c.at}" style="left:${(lhWide(/^\s*/.exec(P.S.O[c.o])[0]) * P.cw).toFixed(1)}px;top:${(c.at - z) * P.lh - 1}px;width:${(6 * P.cw).toFixed(1)}px"></i>`;   // where lines went: a short line between the rows
  return [text, bk];
}
function lhBlock(P, k) {                                                                     // block k: its text, one run of lines (what is copied is the lines themselves), and the grounds under it; both in parts that start at the removals, so that the code can be moved apart there
  const from = k * LH_BLOCK, to = Math.min(P.n, from + LH_BLOCK), marks = lhMarks(P.S, P.old, from, to), cuts = P.old ? [] : lhCuts(P.S, from, to), at = [from, ...cuts.map(c => c.at).filter(r => r > from && r < to), to], t = document.createElement('span'), g = document.createElement('div'); let text = '', bk = '';
  for (let i = 0; i + 1 < at.length; i++) { const a = at[i], b = at[i + 1], [x, y] = lhRun(P, P.old, a, b, 0, marks, cuts.filter(c => c.at >= a && (c.at < b || b === P.n))); text += `<span data-r="${a}">${x}</span>`; bk += `<div data-r="${a}">${y}</div>`; }
  t.innerHTML = text; g.innerHTML = bk; return [t, g];
}
function lhFill(P, y) {                                                                      // the blocks for the window at y: those far away go, the new ones come, the rest stay (and a selection in them)
  const top = -y / P.lh, last = Math.ceil(P.n / LH_BLOCK), a = lhClamp(0, last, Math.floor((top - LH_SPARE) / LH_BLOCK)), b = lhClamp(a, last, Math.ceil((top + P.h / P.lh + LH_SPARE) / LH_BLOCK)); if (a === P.a && b === P.b) return;
  const both = [P.code, P.bk], drop = side => both.forEach(q => q[side].remove());
  if (a >= P.b || b <= P.a) { both.forEach(q => { q.textContent = ''; }); P.a = P.b = a; }
  while (P.a < a) { drop('firstChild'); P.a++; } while (P.b > b) { drop('lastChild'); P.b--; }
  while (P.a > a) lhBlock(P, --P.a).forEach((q, k) => both[k].prepend(q)); while (P.b < b) lhBlock(P, P.b++).forEach((q, k) => both[k].append(q));
  P.code.style.top = P.a * LH_BLOCK * P.lh + 'px';
}
function lhTag(e, cls, name, c, x, y) { const q = document.createElement('div'); q.className = 'lh-tg ' + cls; q.innerHTML = name + (c ? `<i>${lhDay(c)}</i>` : ''); q.style.cssText = `left:${x}px;top:${y}px`; e.append(q); return q; }
function lhDraw(t, now) {                                                                    // now: nothing leaves, the layer stands at once (opening, another size)
  const W = innerWidth, H = innerHeight, e = document.createElement('div'), stage = $('lhStage'); lhs.drawn = t; lhEyeOff(); lhs.el = null; lhs.px = -1; clearTimeout(lhs.tGone); lhs.tGone = 0; getSelection().removeAllRanges();
  if (lhs.gone) { lhs.gone.remove(); lhs.gone = null; }                                         // one leaving layer at most, however long ← is held
  if (lhs.ly && now) lhs.ly.remove(); else if (lhs.ly) { lhs.gone = lhs.ly; lhs.gone.classList.add('lh-out'); lhs.tGone = setTimeout(() => { lhs.tGone = 0; lhs.gone.remove(); lhs.gone = null; }, 620); }
  if (!lhs.cw) { const q = document.createElement('div'); q.className = 'lh-code'; q.style.cssText = 'visibility:hidden;min-width:0;font-size:100px'; q.textContent = 'M'.repeat(10); stage.append(q); lhs.cw = q.offsetWidth / 1000 || .6; q.remove(); }
  if (!t.say && t.S === undefined) t.S = lhSides(t, lhs.L[lhs.i]);
  const S = t.say ? null : t.S, say = t.say || (S ? '' : LH_CHANGED), wide = S ? S.wide : 92, f2 = Math.max(10, lhClamp(12, 16.5, (W - LH_X * 2) / wide / .602) * lhs.kz), f1 = Math.max(8.5, f2 * .76);
  const pw = Math.min(W - 208, Math.ceil(wide * f2 * .602) + 8), qw = Math.min(W - 200, Math.ceil(wide * f1 * .602) + 8), ox = W - LH_RIGHT - qw, oy = Math.round(H * .06), oh = Math.round(H * .27), ny = Math.round(H * .355), nh = Math.round(H * .44);
  e.className = 'lh-ly' + (now ? '' : ' lh-in'); lhs.w = []; lhs.sy = lhs.to = lhs.sx = lhs.tx = 0; lhs.box = [...(S && S.o ? [ox, oy, ox + qw, oy + oh] : [0, -900, 1, -899]), LH_X, ny, LH_X + pw, ny + nh];   // for the smoke, dimmer under the windows; no «было»: a place off the page
  if (say) { const q = document.createElement('div'); q.className = 'lh-say'; q.textContent = say; q.style.cssText = `left:${LH_X}px;top:${ny + Math.round(nh * .44) - 10}px`; e.append(q); }
  else {
    if (S.o) { const P = lhWin(e, 'old', ox, oy, qw, oh, S, S.o, f1); P.onmouseenter = () => { e.classList.add('lh-f'); lhMapDraw(); }; P.onmouseleave = () => { e.classList.remove('lh-f'); lhMapDraw(); }; lhTag(e, 'was', 'было', lhs.L[lhs.i + 1], ox, oy - 14); }
    lhWin(e, 'new', LH_X, ny, pw, nh, S, S.n, f2); const P = lhs.w[lhs.w.length - 1], x = P.mx ? lhFirst(S) * P.cw : 0; if (x >= pw) lhs.sx = lhs.tx = Math.min(P.mx, x - LH_LEAD);   // a change past the right edge is brought into the window
  }
  lhTag(e, 'now', 'стало', lhs.L[lhs.i], LH_X, ny - 14).onclick = () => { for (const P of lhs.w) P.dt = 0; lhRoll(-lhs.to); };           // back to the lines followed
  lhSlide(); stage.append(e); lhs.ly = e; lhMapShow(S); if (!now) { void e.offsetWidth; e.classList.remove('lh-in'); }
}
// the row a window stands at is at .44 of its height; both go by the same number of lines: the scroll is counted in the px of «стало», the last of lhs.w; what a window has gone by itself (d) is added. Sideways both go by the same px, each no further than the end of its longest line
function lhTop(P) { return P.h * .44 - (P.at + .5 + P.d) * P.lh - lhs.sy / lhs.w[lhs.w.length - 1].lh * P.lh; }   // where row 0 of a window is, px from its top
function lhMove(P, y) { return `translate(${-Math.min(lhs.sx, P.mx).toFixed(2)}px, ${y.toFixed(2)}px)`; }
function lhSlide() { for (const P of lhs.w) { const y = lhTop(P); lhFill(P, y); P.sc.style.transform = lhMove(P, y); } }
function lhRoll(v, x = 0) {                                                                  // down and sideways, as far as the longer one goes; a window that has come may have left what is shown past an end: from there it only goes back
  if (!lhs.w.length) return; const px = lhs.w[lhs.w.length - 1].lh; let up = 0, dn = 0, mx = 0; for (const P of lhs.w) { mx = Math.max(mx, P.mx); up = Math.min(up, -P.at - P.dt); dn = Math.max(dn, P.n - 1 - P.at - P.dt); }
  lhs.to = lhClamp(Math.min(up * px, lhs.to), Math.max(dn * px, lhs.to), lhs.to + v); lhs.tx = lhClamp(0, mx, lhs.tx + x); lhRollGo();
}
function lhRollGo() {                                                                        // what is shown under the pointer goes at the start of a movement and comes back once, at its end
  if (lhs.roll || lhs.to === lhs.sy && lhs.tx === lhs.sx && lhs.w.every(P => P.d === P.dt)) return; lhEyeOff(true);
  if (still) { lhs.sy = lhs.to; lhs.sx = lhs.tx; for (const P of lhs.w) P.d = P.dt; lhSlide(); lhMapDraw(); return lhEye(true); }
  lhs.at = performance.now(); lhs.roll = requestAnimationFrame(lhRollOn);
}
function lhRollOn(now) {
  const dt = lhClamp(1, 60, now - lhs.at), k = 1 - Math.exp(-dt / 70); lhs.at = now; lhs.sy += (lhs.to - lhs.sy) * k; if (Math.abs(lhs.to - lhs.sy) < .2) lhs.sy = lhs.to; lhs.sx += (lhs.tx - lhs.sx) * k; if (Math.abs(lhs.tx - lhs.sx) < .2) lhs.sx = lhs.tx;
  for (const P of lhs.w) { P.d += (P.dt - P.d) * k; if (Math.abs(P.dt - P.d) * P.lh < .2) P.d = P.dt; }
  lhSlide(); lhMapDraw(); lhs.roll = lhs.sy !== lhs.to || lhs.sx !== lhs.tx || lhs.w.some(P => P.d !== P.dt) ? requestAnimationFrame(lhRollOn) : 0; if (!lhs.roll) lhEye(true);
}

// ---- the line under the pointer: the same place in the other window, its line with two above and two below, is shown sharp by a layer over that window (.lh-eye), and the same rows are cut out of the blurred code
// (.lh-hole). Nothing moves while the pointer goes over the lines; when it has stood for LH_EYE, the other window comes to a place out of its sight. The window under the pointer never moves
const lhMost = P => Math.min(LH_REDS, Math.max(4, Math.floor(P.h / P.lh * .66) - 4));         // how many removed lines go into a window at once
function lhAim() {                                                                           // the place in the other window, Q: its rows a…b (of a line broken into many, as many as go into a window), none for a line that has no pair there; cut: the removal the line under the pointer is of; null: no line under the pointer
  const { px, py, w } = lhs; if (px < 0 || w.length < 2) return null; const P = w.find(q => px >= q.x && px < q.x + q.w && py >= q.y && py < q.y + q.h); if (!P) return null;
  const S = P.S, Q = w[P.old ? 1 : 0], f = (py - P.y - lhTop(P)) / P.lh, r = Math.floor(f), e = Math.round(f);
  if (!P.old && Math.abs(f - e) <= .25) { const c = lhCuts(S, e, e + 1).find(q => q.at === e); if (c) return { Q, key: 'gone' + c.o, a: c.o, b: c.o + Math.min(c.n, lhMost(Q)), cut: null }; }   // on the mark of a removal: the lines that went
  if (r < 0 || r >= P.n) return null; const m = lhMate(S, P.old, r);
  return m.row >= 0 ? { Q, key: P.old + 'row' + m.row + '+' + m.n, a: m.row, b: m.row + Math.min(m.n, lhMost(Q)), cut: null } : { Q, key: P.old + 'at' + m.at, a: m.at, b: m.at, cut: m.cut };
}
function lhPart(Q, old, a, b, cls = '', at = a, more = '') { const [x, y] = lhRun(Q, old, a, b, a); return `<div class="lh-pt ${old ? 'old ' : ''}${cls}" style="top:${at * Q.lh}px"><div class="lh-bk">${y}</div><div class="lh-code">${x}${more}</div></div>`; }   // at: the row it stands at
function lhEye(now) {                                                                        // now: after a movement, the pause has been already: the code is moved apart at once
  const g = lhAim(); if (!g) return lhEyeOff(); if (lhs.eye && lhs.eye.key === g.key) return; lhEyeOff();
  const { Q, a, b } = g, up = g.up = Math.max(0, a - 2), dn = g.dn = Math.min(Q.n, b + 2), c = g.cut, most = c ? lhMost(Q) : 0; let el = lhs.el; lhs.eye = g; g.red = c ? c.n <= most ? c.n : most - 2 : 0; g.more = c ? g.red + (c.n > g.red) : 0;   // red: the removed lines shown; more: how many rows they take, «ещё N удалено» with them
  if (!el) { el = lhs.el = document.createElement('div'); el.setAttribute('aria-hidden', 'true'); lhs.ly.append(el); }
  el.className = 'lh-eye lh-on'; el.style.cssText = `left:${Q.x}px;top:${Q.y}px;width:${Q.w}px;height:${Q.h}px`;
  el.innerHTML = `<div class="lh-sc" style="font-size:${Q.fz}px;line-height:${Q.lh}px;transform:${lhMove(Q, lhTop(Q))}">${lhPart(Q, Q.old, up, a)}${b > a ? lhPart(Q, Q.old, a, b, 'lh-me') : ''}${lhPart(Q, Q.old, b, dn, 'lh-dn')}</div>`;
  lhHole(g, 0); const far = lhGoal(g) !== null; if (c && now && !far) lhSplit(g); else if (c || far) lhs.tEye = setTimeout(lhEyeGo, LH_EYE);
}
function lhHole(g, more) { const y = lhTop(g.Q), q = g.Q.el; q.style.setProperty('--e0', (y + g.up * g.Q.lh).toFixed(1) + 'px'); q.style.setProperty('--e1', (y + (g.dn + more) * g.Q.lh).toFixed(1) + 'px'); q.classList.add('lh-hole'); }
function lhGoal({ Q, up, dn: end, more }) {                                                             // how far window Q has to go for the place to be seen; null: it is seen, or Q stands as well as it can. Too high for it: its top at .17
  const H = Q.h / Q.lh, t = -lhTop(Q) / Q.lh, dn = end + more; if (up >= t - .01 && dn <= t + H + .01) return null;
  const to = Q.d + (up < t || dn - up > H * .66 ? up - H * .17 : dn - H * .83) - t; return Math.abs(to - Q.dt) < .02 ? null : to;
}
function lhEyeGo() {                                                                         // the pointer has stood: the window comes, or the code is moved apart; with a selection the window stays, the blocks that go would take it along
  lhs.tEye = 0; const g = lhs.eye; if (!g) return; const to = getSelection().isCollapsed ? lhGoal(g) : null;
  if (to !== null) { g.Q.dt = to; lhRollGo(); } else if (g.cut) lhSplit(g);
}
// a removed line is under the pointer in «было»: the code of «стало» moves apart at its place and the lines that went stand there, red. The rows of the blurred code are only shifted, no node and no text of them is changed: a selection lives, a copy has no removed line in it
function lhSpread(Q, at, n) { for (const side of [Q.code, Q.bk]) for (const b of side.children) for (const p of b.children) if (+p.dataset.r >= at) { p.style.position = n ? 'relative' : ''; p.style.top = n ? n * Q.lh + 'px' : ''; } }
function lhSplit(g) {
  const { Q, a, cut: c, red, more } = g, dn = lhs.el.querySelector('.lh-dn'), rest = c.n - red; g.open = true; lhSpread(Q, a, more); lhHole(g, more);
  for (const e of lhs.el.querySelectorAll('.cut')) if (+e.dataset.at === a) e.remove();
  dn.insertAdjacentHTML('beforebegin', lhPart(Q, true, c.o, c.o + red, 'lh-me lh-red', a, rest ? `<span class="lh-more">${/^\s*/.exec(Q.S.O[c.o])[0]}ещё ${rest} удалено\n</span>` : ''));
  dn.style.setProperty('--k', more * Q.lh + 'px'); dn.classList.add('lh-far');
}
function lhEyeOff(now) {                                                                     // now: at once, the code is about to move; so too where it was moved apart, its shifted rows must not fade over the code that is back; else it fades
  clearTimeout(lhs.tEye); lhs.tEye = 0; const g = lhs.eye; lhs.eye = null; if (g) { if (g.open) { lhSpread(g.Q, g.a, 0); now = true; } g.Q.el.classList.remove('lh-hole'); lhs.el.classList.remove('lh-on'); }
  if (now && lhs.el) { lhs.el.remove(); lhs.el = null; }
}
function lhPlace() { $('lhRows').style.setProperty('--mh', Math.min(innerHeight * .42, lhs.n * 27) + 'px'); }
function lhAgain() { if (!lhs.drawn) return; lhDraw(lhs.drawn, true); if (lhSmokeOn()) lhSmoke.go(lhState()); }
function lhSized() { if (lhSmokeOn()) lhSmoke.size(); clearTimeout(lhs.tSize); lhs.tSize = setTimeout(() => { lhs.tSize = 0; lhPlace(); if (!lhs.want) lhAgain(); }, 160); }

// ---- the keyboard: while the window is open every key comes here first (typing.js), so nothing acts on the code under it. The browser keeps its own with Cmd/Ctrl
// (copy, reload, tabs), but for those Beacon uses, «select all» and the undo of the field, which would reach the code
function lhKey(e) {
  const mod = e.metaKey || e.ctrlKey, k = e.key; if (/^(Shift|Meta|Control|Alt|F\d+)$/.test(k) && k !== 'F12') return;
  e.stopImmediatePropagation();
  if (mod) { if (/^(Key[ABDEFGKLPSVXYZ]|Slash|Enter|Backspace)$/.test(e.code)) e.preventDefault(); return; }
  e.preventDefault();
  if (e.altKey) { if (e.code === 'KeyH' && !e.repeat) lhClose(); return; }
  if (k === 'Escape') { if (!e.isComposing) lhClose(); }
  else if (k === 'ArrowLeft') lhGo(lhs.i + 1); else if (k === 'ArrowRight') lhGo(lhs.i - 1); else if (k === 'Home') lhGo(0); else if (k === 'End') lhGo(lhs.n - 1);
  else if (k === 'ArrowUp') lhRoll(-LH_STEP); else if (k === 'ArrowDown') lhRoll(LH_STEP);
  else if (/^[-=+]$/.test(k)) { const z = lhClamp(.6, 1, Math.round((lhs.kz + (k === '-' ? -.1 : .1)) * 10) / 10); if (z !== lhs.kz) { lhs.kz = z; lhAgain(); } }
}

// ---- the mouse
function lhList(on) { clearTimeout(lhs.tList); lhs.tList = 0; $('lhLst').classList.toggle('lh-open', on); $('lh').classList.toggle('lo', on); }
function lhListSoon() { clearTimeout(lhs.tList); lhs.tList = setTimeout(() => lhList(false), 260); }
$('lhNum').addEventListener('mouseenter', () => { if (lhOn) lhList(true); }); $('lhRows').addEventListener('mouseenter', () => { if (lhs.tList) lhList(true); });   // the list opens from the digits of the counter alone and stays while the pointer is on them or on it
for (const id of ['lhNum', 'lhRows']) $(id).addEventListener('mouseleave', () => { if (lhOn && $('lhLst').classList.contains('lh-open')) lhListSoon(); });
$('lhRows').addEventListener('click', e => { const r = e.target.closest('[data-k]'); if (r && lhOn) lhGo(+r.dataset.k); });
$('lhOld').addEventListener('click', () => { $('lh').focus({ preventScroll: true }); lhGo(lhs.i + 1); }); $('lhNew').addEventListener('click', () => { $('lh').focus({ preventScroll: true }); lhGo(lhs.i - 1); });
$('lhHash').addEventListener('click', () => {                                                // the whole hash, though seven signs are shown; a hash selected with the mouse is left to Cmd/Ctrl+C
  if (!lhOn || getSelection().toString() || !navigator.clipboard) return; const h = lhs.L[lhs.i].hash;
  navigator.clipboard.writeText(h).then(() => { if (!lhOn || lhs.L[lhs.i].hash !== h) return; $('lhHash').textContent = 'скопировано'; clearTimeout(lhs.tHash); lhs.tHash = setTimeout(lhHash, 900); }, () => {});
});
$('lh').addEventListener('mousedown', e => { if (!lhOn || e.target.closest('.lh-pn, .lh-tg, #lhLst, #lhCap')) return; e.preventDefault(); if (!e.target.closest('#lhMap')) lhClose(); });   // a press on an empty place, not on the thread (line-map.js); the focus goes to the code, the press must not take it away
$('lh').addEventListener('wheel', e => {                                                     // along the larger axis; Shift turns the wheel sideways, where the system has not done it
  if (!lhOn || e.ctrlKey || e.target.closest('#lhRows')) return; const u = e.deltaMode ? 30 : 1, turn = e.shiftKey && !e.deltaX, x = turn ? e.deltaY : e.deltaX, y = turn ? 0 : e.deltaY;
  if (Math.abs(x) > Math.abs(y)) { e.preventDefault(); lhRoll(0, x * u); } else lhRoll(y * u);   // held: a swipe sideways is «back» to the browser
}, { passive: false });
$('lhStage').addEventListener('mousemove', e => { if (!lhOn || e.buttons) return; lhs.px = e.target.closest('.lh-tg') ? -1 : e.clientX; lhs.py = e.clientY; if (!lhs.roll) lhEye(); }, { passive: true });   // while the code moves only the place of the pointer is kept
$('lhStage').addEventListener('mouseleave', () => { if (lhOn) { lhs.px = -1; lhEyeOff(); } });
