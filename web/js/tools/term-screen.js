'use strict';
// ---- the screen of a terminal as data: what programs print goes in, rows of cells come out. No DOM here: term-view.js draws ----
//   const m = termScreen(cols, rows, { limit: 1500, fg: '#6f9272', bg: '#0b110d' });
//   const answer = m.feed(data);            // a string or bytes (UTF-8), cut anywhere; answer: what the program must get back ('' as a rule)
//   const { changed, moved } = m.take();    // the rows to draw again since the last take; moved: the list of rows itself is another one
// A row: { ch, st, cont, over, end }. ch[x]: the character of the cell with its combining marks, ' ' for an empty one, '' for the right half of a
// wide one. st[x]: the number of its style in m.styles. cont: it goes on the row above (a soft wrap). over: something in it was rewritten or
// erased. end: how many cells from the left were written (term-view.js reads it). A row is one object for life: on the screen, moved by others, gone up into m.hist. It may be longer than m.cols: the panel became
// narrower, and the end is kept until the row is written again.
// A style: { fg, bg, at }. fg, bg: -1 default, 0–255 the palette, 0x1000000 | rgb a colour of its own. at: the bits of termScreen.AT.
// What programs ask for and others read: m.app (?1, the arrows as ESC O A), m.keypad (ESC=), m.focus (?1004), m.shape (the cursor, 0–6 of ESC[n q:
// 0–2 a block, 3 4 an underline, 5 6 a bar; the odd ones blink, 0 is ours), m.mouse (0: not asked for, 1000 the buttons, 1002 and dragging, 1003 any
// move), m.sgr (?1006, how the mouse is written). m.held(): a program is half-way through a frame (?2026), take() gives nothing.
// Numbers of styles no longer on any row are given out again, so a cache must hang on the style object, not on its number.

// the width of a character in cells, as zsh counts it: 2 for East Asian and emoji, 0 for combining and invisible, 1 for the rest
const TERM_WIDE = [0x1100, 0x115f, 0x231a, 0x231b, 0x2329, 0x232a, 0x23e9, 0x23ec, 0x23f0, 0x23f0, 0x23f3, 0x23f3, 0x25fd, 0x25fe, 0x2614, 0x2615, 0x2648, 0x2653, 0x267f, 0x267f,
  0x2693, 0x2693, 0x26a1, 0x26a1, 0x26aa, 0x26ab, 0x26bd, 0x26be, 0x26c4, 0x26c5, 0x26ce, 0x26ce, 0x26d4, 0x26d4, 0x26ea, 0x26ea, 0x26f2, 0x26f3, 0x26f5, 0x26f5, 0x26fa, 0x26fa,
  0x26fd, 0x26fd, 0x2705, 0x2705, 0x270a, 0x270b, 0x2728, 0x2728, 0x274c, 0x274c, 0x274e, 0x274e, 0x2753, 0x2755, 0x2757, 0x2757, 0x2795, 0x2797, 0x27b0, 0x27b0, 0x27bf, 0x27bf,
  0x2b1b, 0x2b1c, 0x2b50, 0x2b50, 0x2b55, 0x2b55, 0x2e80, 0x303e, 0x3041, 0x4dbf, 0x4e00, 0xa4c6, 0xa960, 0xa97c, 0xac00, 0xd7a3, 0xf900, 0xfaff, 0xfe10, 0xfe19, 0xfe30, 0xfe6b,
  0xff01, 0xff60, 0xffe0, 0xffe6, 0x16fe0, 0x18dff, 0x1aff0, 0x1b2ff, 0x1f004, 0x1f004, 0x1f0cf, 0x1f0cf, 0x1f18e, 0x1f18e, 0x1f191, 0x1f19a, 0x1f200, 0x1f320, 0x1f32d, 0x1f335,
  0x1f337, 0x1f37c, 0x1f37e, 0x1f393, 0x1f3a0, 0x1f3ca, 0x1f3cf, 0x1f3d3, 0x1f3e0, 0x1f3f0, 0x1f3f4, 0x1f3f4, 0x1f3f8, 0x1f43e, 0x1f440, 0x1f440, 0x1f442, 0x1f4fc, 0x1f4ff, 0x1f53d,
  0x1f54b, 0x1f54e, 0x1f550, 0x1f567, 0x1f57a, 0x1f57a, 0x1f595, 0x1f596, 0x1f5a4, 0x1f5a4, 0x1f5fb, 0x1f64f, 0x1f680, 0x1f6c5, 0x1f6cc, 0x1f6cc, 0x1f6d0, 0x1f6d2, 0x1f6d5, 0x1f6d7,
  0x1f6dc, 0x1f6df, 0x1f6eb, 0x1f6ec, 0x1f6f4, 0x1f6fc, 0x1f7e0, 0x1f7eb, 0x1f7f0, 0x1f7f0, 0x1f90c, 0x1f93a, 0x1f93c, 0x1f945, 0x1f947, 0x1f9ff, 0x1fa70, 0x1faff, 0x20000, 0x3fffd];
const TERM_ZERO = /[\p{Mn}\p{Me}\u1160-\u11ff\u200b-\u200f\u2028-\u202e\u2060-\u2064\ufeff\u{e0000}-\u{e007f}]/u;
const termWidths = new Uint8Array(0x10000);   // width + 1 of the characters met so far, 0: not met
function termWidth(cp) {
  if (cp < 0x300) return 1;
  if (cp < 0x10000 && termWidths[cp]) return termWidths[cp] - 1;
  let a = 0, b = TERM_WIDE.length / 2 - 1, w = TERM_ZERO.test(String.fromCodePoint(cp)) ? 0 : 1;
  while (w && a <= b) { const i = a + b >> 1; if (cp < TERM_WIDE[2 * i]) b = i - 1; else if (cp > TERM_WIDE[2 * i + 1]) a = i + 1; else { w = 2; break; } }
  if (cp < 0x10000) termWidths[cp] = w + 1;
  return w;
}

const TERM_LINES = ' ◆▒␉␌␍␊°±␤␋┘┐┌└┼⎺⎻─⎼⎽├┤┴┬│≤≥π≠£·';   // the signs of DEC in place of _ ` a … ~
const TERM_HOLD = 150;                         // ms: a frame that has not ended by then is drawn as it is

function termScreen(cols, rows, opt) {
  const AT = termScreen.AT, limit = opt && opt.limit || 1500, colors = { 10: opt && opt.fg || '#6f9272', 11: opt && opt.bg || '#0b110d' };
  const m = { cols: Math.max(2, cols), rows: null, hist: [], base: 0, alt: false, full: false, wipes: 0, app: false, keypad: false, focus: false, shape: 0, mouse: 0, sgr: false, paste: false, styles: [{ fg: -1, bg: -1, at: 0 }] };   // base: how many rows were dropped from the top of hist; full: the screen was cleared by ESC[2J; wipes: how many times. Both until ESC[!p or ESC c
  let x = 0, y = 0, wrap = true, curOn = true;                  // x === cols: the row is full, the wrap waits for the next character
  let fg = -1, bg = -1, at = 0, cur = 0, bce = 0;               // the pen; cur: its style; bce: the style of what is erased (only the background)
  let top = 0, bot = Math.max(1, rows) - 1, origin = false;     // the region that scrolls (DECSTBM), its first and last row; origin: rows are counted from it (?6)
  let sets = [false, false], gl = 0, lines = false;             // G0 and G1: is it the lines of DEC; gl: which one is on; lines: sets[gl]
  let every = true, stops = new Map();                          // the tab stops: every 8 cells, and those set or cleared by a program
  let prev = '', prevW = 1;                                     // the last character printed, for REP
  let sync = false, since = 0;                                  // ?2026 is on; since: when the first frame not yet taken began
  let moved = true, seen = 0;                                   // seen: rows of hist below this number (counted with base) were taken

  // ---- styles
  const ids = new Map([['-1,-1,0', 0]]); let free = [], cap = 4096;
  function intern(f, b, a) {
    const k = f + ',' + b + ',' + a; let i = ids.get(k); if (i !== undefined) return i;
    if (!free.length && m.styles.length >= cap) sweep();
    if (free.length) i = free.pop(); else i = m.styles.length;
    m.styles[i] = { fg: f, bg: b, at: a }; ids.set(k, i); return i;
  }
  function sweep() {                                            // a program with endless new colours: the numbers no row has are free again
    const used = new Uint8Array(m.styles.length); used[0] = used[cur] = used[bce] = 1;
    for (const list of [m.hist, main.rows, second.rows]) for (const r of list) for (const i of r.st) used[i] = 1;
    for (const [k, i] of ids) if (!used[i]) { ids.delete(k); free.push(i); }
    if (free.length < cap / 2) cap *= 2;
  }
  function pen() { cur = intern(fg, bg, at); bce = bg < 0 ? 0 : intern(-1, bg, 0); }

  // ---- rows
  const fresh = () => ({ ch: new Array(m.cols).fill(' '), st: new Uint32Array(m.cols).fill(bce), cont: false, over: false, end: 0, d: true });   // end: the cells written so far; d: changed since the last take
  const page = n => Array.from({ length: n }, fresh);
  function length(r, n) {                                       // the row gets n cells
    const st = new Uint32Array(n), old = r.ch.length; st.set(r.st.subarray(0, n)); r.st = st;
    if (n < old) { if (r.ch[n] === '') r.ch[n - 1] = ' '; r.ch.length = n; r.end = Math.min(r.end, n); } else for (let i = old; i < n; i++) r.ch[i] = ' ';
  }
  function touch(r) { r.d = true; if (r.ch.length > m.cols) length(r, m.cols); return r; }
  function split(r, i) { if (i > 0 && i < r.ch.length && r.ch[i] === '') r.ch[i - 1] = r.ch[i] = ' '; }   // a cut through a wide character leaves two blanks
  function erase(r, a, b) {
    if (a >= b) return;
    touch(r); split(r, a); split(r, b); r.ch.fill(' ', a, b); r.st.fill(bce, a, b);
    if (r.end) r.over = true;
    if (b >= r.end) r.end = Math.min(r.end, a);
    if (!a) r.cont = false;
  }
  function apart(i) { const r = m.rows[i]; if (r && r.cont) { r.cont = false; r.d = true; } }   // row i no longer goes on the one above
  const text = r => r.ch.join('').trimEnd();
  function up(list) {                                           // the top row of the main screen goes into the past
    m.hist.push(list.shift()); moved = true;
    if (m.hist.length > limit) { m.hist.shift(); m.base++; }
  }
  function shift(t, n) {                                        // rows t … bot move up by n, or down by -n; what goes out is lost
    const c = Math.min(Math.abs(n), bot + 1 - t); moved = true;
    if (n > 0) { m.rows.splice(t, c); m.rows.splice(bot + 1 - c, 0, ...page(c)); apart(t); }
    else { apart(t); m.rows.splice(bot + 1 - c, c); m.rows.splice(t, 0, ...page(c)); }
    apart(bot + 1);
  }
  function scroll(n) {                                          // the region moves up; from the top of the main screen the rows go into the past
    if (m.alt || top) return shift(top, n);
    for (n = Math.min(n, bot + 1); n; n--) { up(m.rows); m.rows.splice(bot, 0, fresh()); }
    apart(bot + 1);
  }
  function down() { if (y === bot) scroll(1); else if (y < m.rows.length - 1) y++; }
  function region(a, b) { top = a; bot = b; }

  // ---- the two screens; save: the cursor kept by DECSC, each screen has its own
  const main = { rows: page(Math.max(1, rows)), save: null }, second = { rows: [], save: null };
  m.rows = main.rows;
  const here = () => m.alt ? second : main;
  function save() { here().save = { x, y, fg, bg, at, origin, sets: [...sets], gl }; }
  function restore() {
    const s = here().save || { x: 0, y: 0, fg: -1, bg: -1, at: 0, origin: false, sets: [false, false], gl: 0 };
    origin = s.origin; sets = [...s.sets]; gl = s.gl; lines = sets[gl];
    x = Math.min(s.x, m.cols); y = origin ? Math.max(top, Math.min(s.y, bot)) : Math.min(s.y, m.rows.length - 1); fg = s.fg; bg = s.bg; at = s.at; pen();
  }
  function swap(on, keep) {                                     // keep: ?1049, the cursor of the main screen waits for the way back
    if (on === m.alt) return;
    if (on && keep) save();
    m.alt = on; moved = true;
    second.save = null; if (on) second.rows = page(main.rows.length); else second.rows = [];   // a cursor kept there by the program before is not for this one
    m.rows = here().rows; region(0, m.rows.length - 1);
    if (!on && keep) restore();
  }
  function fit(list, cy, n, past) {                             // a screen of n rows; returns the row of the cursor
    while (list.length > n) {
      if (cy < list.length - 1 && !text(list[list.length - 1])) list.pop();
      else { if (past) up(list); else list.shift(); cy = Math.max(0, cy - 1); }
    }
    while (list.length < n) list.push(fresh());
    for (const r of list) if (r.ch.length < m.cols) { length(r, m.cols); r.d = true; } else if (!past) touch(r);
    return cy;
  }
  // the lines above row "keep" of the main screen, cut again for c columns: a soft wrap is one line, wide characters are not split. What is below
  // stays as it is: zsh goes up by the rows it has drawn there and draws them anew. Returns how far row "keep" has moved. s: a kept cursor (DECSC), it
  // stays on its text
  function refold(list, keep, c, s) {
    const out = []; let to = null;
    for (let i = 0; i < keep;) {
      let j = i + 1; while (j < keep && list[j].cont) j++;
      const part = list.slice(i, j); let at = -1;               // at: where the kept cursor is in this line
      if (s && s.y >= i && s.y < j) { at = s.x; for (let k = i; k < s.y; k++) at += list[k].end; }
      i = j;
      if (part.length === 1 && part[0].end <= c) { if (at >= 0) to = [at, out.length]; out.push(part[0]); continue; }   // it fits: the same row, nothing to draw
      const ch = [], st = [], one = part[0];
      for (const r of part) for (let k = 0; k < r.end; k++) { ch.push(r.ch[k]); st.push(r.st[k]); }
      let end = ch.length; while (end && ch[end - 1] === ' ' && !st[end - 1]) end--;
      let a = 0; do {
        let b = Math.min(end, a + c); if (b < end && ch[b] === '' && b - a > 1) b--;
        const r = { ch: ch.slice(a, b), st: Uint32Array.from(st.slice(a, b)), cont: a ? true : one.cont, over: one.over, own: one.own, plain: true, end: b - a, d: true };   // plain: seen already, no flash
        if (at >= a && (at < b || b >= end)) to = [at - a, out.length];
        length(r, c); out.push(r); a = b;
      } while (a < end);
    }
    list.splice(0, keep, ...out); if (to) [s.x, s.y] = to; else if (s) s.y += out.length - keep;
    return out.length - keep;
  }
  m.resize = (c, n, keep) => {                                    // keep: the row where the prompt of zsh begins; given (null: not known), old lines wrap again
    c = Math.max(2, c); n = Math.max(1, n); if (c === m.cols && n === m.rows.length) return;
    const again = keep !== undefined && c !== m.cols, kept = again && !m.alt ? main.save : null, keptX = kept && kept.x;
    if (c < m.cols) { x = Math.min(x, c - 1); for (const s of [main.save, second.save]) if (s) s.x = Math.min(s.x, c - 1); }   // in the last column, not waiting to wrap
    m.cols = c; moved = true; region(0, n - 1);                   // the program sets its region again when it is told of the size
    if (again) {
      const s = m.alt ? main.save || { y: 0 } : null; let cy = s ? s.y : y, k = main.rows.indexOf(keep); if (k < 0 || k > cy) k = cy;
      while (k && main.rows[k].cont) k--;
      if (kept) kept.x = keptX;
      cy += refold(main.rows, k, c, kept); if (kept) kept.x = Math.min(kept.x, c - 1); if (s) s.y = cy; else y = cy;
    }
    if (m.alt) { const s = main.save || { y: 0 }; s.y = fit(main.rows, s.y, n, true); y = fit(second.rows, y, n, false); }
    else { const was = y; y = fit(main.rows, y, n, true); if (kept) kept.y = Math.max(0, kept.y - (was - y)); }   // the rows that went up into the past
  };

  // ---- printing
  function put(ch, w) {
    let r = m.rows[y];
    if (x + w > m.cols) {
      if (wrap) { if (x < m.cols) { touch(r); split(r, x); r.ch[x] = ' '; r.st[x] = 0; } const was = r; down(); x = 0; r = m.rows[y]; r.cont = r !== was; }
      else if (w > 1) return;
      else x = m.cols - 1;
    } else if (!x) r.cont = false;
    if (!r.d || r.ch.length > m.cols) touch(r);
    if (r.ch[x] === '') split(r, x);
    if (x + w < m.cols && r.ch[x + w] === '') split(r, x + w);
    prev = ch; prevW = w; r.ch[x] = ch; r.st[x] = cur; if (w > 1) { r.ch[x + 1] = ''; r.st[x + 1] = cur; }
    if (x < r.end) r.over = true;
    x += w; if (x > r.end) r.end = x;
    if (!wrap && x >= m.cols) x = m.cols - 1;
  }
  function join(ch) {                                           // a combining mark lives in the cell before the cursor
    const r = m.rows[y]; let i = Math.min(x, m.cols) - 1; if (i > 0 && r.ch[i] === '') i--;
    if (i >= 0 && r.ch[i].length < 16) { touch(r); r.ch[i] += ch; }
  }
  function control(c) {
    if (c === 13) x = 0;
    else if (c === 10 || c === 11 || c === 12) { x = Math.min(x, m.cols - 1); down(); }
    else if (c === 8) x = Math.max(0, Math.min(x, m.cols - 1) - 1);
    else if (c === 9) tab(1, 1);
    else if (c === 14 || c === 15) { gl = 15 - c; lines = sets[gl]; }
  }
  const stop = i => stops.has(i) ? stops.get(i) : every && !(i & 7);
  function tab(n, d) {                                          // n stops to the right (d 1) or to the left (d -1)
    const edge = d > 0 ? m.cols - 1 : 0; x = Math.min(x, m.cols - 1);
    for (; n && x !== edge; n--) do x += d; while (x !== edge && !stop(x));
  }

  // ---- sequences
  let answer = '';
  function display(n) {                                         // ED
    const list = m.rows, last = list.length;
    if (n === 0) { erase(list[y], x, m.cols); for (let i = y + 1; i < last; i++) erase(list[i], 0, m.cols); }
    else if (n === 1) { for (let i = 0; i < y; i++) erase(list[i], 0, m.cols); erase(list[y], 0, Math.min(x + 1, m.cols)); apart(y + 1); }
    else if (n === 2) {
      if (!m.alt) { let k = last; while (k && !text(list[k - 1])) k--; while (k--) up(list); m.full = true; m.wipes++; }   // what was on the screen is not lost
      list.splice(0, list.length, ...page(last)); moved = true;
    } else if (n === 3 && !m.alt) { m.base += m.hist.length; m.hist.length = 0; moved = true; }
  }
  function color(p, i, set) {                                   // p[i] is 38, 48 or 58; returns the index of the last parameter it took
    const sub = p[i];
    if (sub.length > 1) {                                       // by colons: 38:5:n, 38:2:r:g:b, 38:2:space:r:g:b
      if (sub[1] === 5 && sub.length > 2) set(sub[2] & 255);
      else if (sub[1] === 2 && sub.length > 4) { const k = sub.length > 5 ? 3 : 2; set(0x1000000 | (sub[k] & 255) << 16 | (sub[k + 1] & 255) << 8 | sub[k + 2] & 255); }
      return i;
    }
    const kind = p[i + 1] && p[i + 1][0], v = k => p[i + k][0] & 255;
    if (kind === 5) { if (p[i + 2]) set(v(2)); return i + 2; }
    if (kind === 2) { if (p[i + 4]) set(0x1000000 | v(2) << 16 | v(3) << 8 | v(4)); return i + 4; }
    return i + 1;
  }
  const ON = { 1: AT.BOLD, 2: AT.DIM, 3: AT.ITALIC, 4: AT.UNDER, 5: AT.BLINK, 6: AT.BLINK, 7: AT.INVERSE, 8: AT.HIDDEN, 9: AT.STRIKE, 21: AT.UNDER };
  const OFF = { 22: AT.BOLD | AT.DIM, 23: AT.ITALIC, 24: AT.UNDER, 25: AT.BLINK, 27: AT.INVERSE, 28: AT.HIDDEN, 29: AT.STRIKE };
  function sgr(p) {
    for (let i = 0; i < p.length; i++) {
      const n = p[i][0];
      if (n === 0) { fg = bg = -1; at = 0; }
      else if (n === 4 && p[i][1] === 0) at &= ~AT.UNDER;
      else if (ON[n]) at |= ON[n];
      else if (OFF[n]) at &= ~OFF[n];
      else if (n >= 30 && n <= 37) fg = n - 30;
      else if (n >= 40 && n <= 47) bg = n - 40;
      else if (n >= 90 && n <= 97) fg = n - 82;
      else if (n >= 100 && n <= 107) bg = n - 92;
      else if (n === 39) fg = -1;
      else if (n === 49) bg = -1;
      else if (n === 38) i = color(p, i, v => { fg = v; });
      else if (n === 48) i = color(p, i, v => { bg = v; });
      else if (n === 58) i = color(p, i, () => {});             // the colour of the underline: not drawn, but its numbers are not styles
    }
    pen();
  }
  function mode(n, on) {
    if (n === 7) { wrap = on; if (!on) x = Math.min(x, m.cols - 1); }
    else if (n === 25) curOn = on;
    else if (n === 6) { origin = on; x = 0; y = on ? top : 0; }
    else if (n === 1000 || n === 1002 || n === 1003) m.mouse = on ? n : 0;   // one at a time, the last one; any of them off is off, as in xterm
    else if (n === 1006) m.sgr = on;
    else if (n === 1004) m.focus = on;
    else if (n === 2026) { sync = on; if (on && !since) since = performance.now(); }   // not moved by the next frame: a program that draws without a pause is seen too
    else if (n === 1) m.app = on;                               // the arrows of an application: ESC O A
    else if (n === 2004) m.paste = on;                          // a paste comes in brackets
    else if (n === 1049) swap(on, true);
    else if (n === 47 || n === 1047) swap(on, false);
  }
  function csi(s, fin) {                                        // s: all between ESC[ and the final character
    const pre = s && '<=>?'.includes(s[0]) ? s[0] : ''; if (pre) s = s.slice(1);
    if (s === '!' && fin === 'p' && !pre) return soft();
    if (fin === 'q' && !pre && /^[0-6]? $/.test(s)) { m.shape = +s; return; }
    if (fin === 'p' && pre === '?' && s === '2026$') { answer += '\x1b[?2026;' + (sync ? 1 : 2) + '$y'; return; }
    if (/[^0-9;:]/.test(s)) return;                             // intermediates (ESC[0%m, ESC[!p) make it another command
    const p = s.split(';').map(q => q.split(':').map(v => Math.min(+v, 65535))), n = p[0][0], k = n || 1;
    if (pre) {
      if (pre === '?' && (fin === 'h' || fin === 'l')) for (const q of p) mode(q[0], fin === 'h');
      else if (pre === '>' && fin === 'c' && !n) answer += '\x1b[>0;277;0c';   // the version of xterm: from 277 on vim writes the mouse by ?1006, the prior coding ends at column 95 here
      return;
    }
    const last = m.rows.length - 1, edge = m.cols - 1, cx = Math.min(x, edge), r = m.rows[y], inside = y >= top && y <= bot;
    const first = y >= top ? top : 0, low = y <= bot ? bot : last, row = v => origin ? Math.min(bot, top + v - 1) : Math.min(last, v - 1);
    switch (fin) {
      case 'A': y = Math.max(first, y - k); x = cx; break;
      case 'B': y = Math.min(low, y + k); x = cx; break;
      case 'C': x = Math.min(edge, cx + k); break;
      case 'D': x = Math.max(0, cx - k); break;
      case 'E': y = Math.min(low, y + k); x = 0; break;
      case 'F': y = Math.max(first, y - k); x = 0; break;
      case 'G': x = Math.min(edge, k - 1); break;
      case 'd': y = row(k); x = cx; break;
      case 'H': case 'f': y = row(k); x = Math.min(edge, (p[1] && p[1][0] || 1) - 1); break;
      case 'J': display(n); break;
      case 'K':                                                 // on a full row there is nothing to the right: the last character stays (grep --color)
        if (n === 0) { if (x < m.cols) { erase(r, x, m.cols); apart(y + 1); } } else if (n === 1) erase(r, 0, cx + 1); else if (n === 2) { erase(r, 0, m.cols); apart(y + 1); }
        break;
      case 'X': erase(r, cx, Math.min(m.cols, cx + k)); x = cx; break;
      case '@': case 'P': {
        const c = Math.min(k, m.cols - cx); touch(r); split(r, cx); x = cx;
        if (fin === '@') { split(r, m.cols - c); r.ch.copyWithin(cx + c, cx, m.cols - c); r.st.copyWithin(cx + c, cx, m.cols - c); if (r.end > cx) r.end = Math.min(m.cols, r.end + c); erase(r, cx, cx + c); }
        else { split(r, cx + c); r.ch.copyWithin(cx, cx + c, m.cols); r.st.copyWithin(cx, cx + c, m.cols);
          r.ch.fill(' ', m.cols - c); r.st.fill(bce, m.cols - c);   // not erase(): it would mend wide characters by the old tail
          if (r.end) r.over = true; if (r.end > cx) r.end = Math.max(cx, r.end - c); }
        break;
      }
      case 'L': case 'M': if (inside) { x = 0; shift(y, fin === 'M' ? k : -k); } break;
      case 'S': scroll(k); break;
      case 'T': if (p.length === 1) shift(top, -k); break;      // with five numbers it is about the mouse
      case 'r': { const b = Math.min(p[1] && p[1][0] || last + 1, last + 1); if (k < b) { region(k - 1, b - 1); x = 0; y = origin ? top : 0; } break; }
      case 'I': tab(k, 1); break;
      case 'Z': tab(k, -1); break;
      case 'g': if (n === 3) { every = false; stops.clear(); } else if (!n) stops.set(cx, false); break;
      case 'b': if (prev) for (let i = Math.min(k, m.cols * (last + 1)); i; i--) put(prev, prevW); break;
      case 'm': sgr(p); break;
      case 's': if (s === '') save(); break;
      case 'u': if (s === '') restore(); break;
      case 'n': if (n === 6) answer += '\x1b[' + (y + 1 - (origin ? top : 0)) + ';' + (cx + 1) + 'R'; else if (n === 5) answer += '\x1b[0n'; break;
      case 'c': if (!n) answer += '\x1b[?1;2c'; break;
    }
  }
  function osc(s, end) {                                        // only the questions about the colours: 10 the text, 11 the background
    const q = /^(1[01]);\?$/.exec(s); if (!q) return;
    const c = colors[q[1]]; answer += '\x1b]' + q[1] + ';rgb:' + [1, 3, 5].map(i => c.slice(i, i + 2) + c.slice(i, i + 2)).join('/') + end;
  }
  function soft() {                                             // DECSTR: the modes as at the start, the text stays
    fg = bg = -1; at = 0; pen(); wrap = curOn = true; here().save = second.save = null; m.full = m.app = m.keypad = m.focus = m.sgr = sync = origin = lines = false; m.wipes = m.shape = m.mouse = gl = 0;   // not m.paste: a line of the page may be put in while the shell waits for a paste
    sets = [false, false]; region(0, m.rows.length - 1);          // the tab stops stay: tabs(1) sets them for the commands after it
  }
  function reset() {                                            // ESC c
    if (m.alt) swap(false, false);
    soft(); display(2); x = y = 0; m.full = m.paste = false; m.wipes = 0; every = true; stops.clear(); prev = '';
  }

  // ---- the parser: the state lives between the pieces
  const TEXT = 0, ESC = 1, CHARSET = 2, CSI = 3, STR = 4, STREND = 5;
  let state = TEXT, buf = '', kind = '', half = '', utf = null;   // buf: the sequence so far; kind: which string it is (']' OSC); half: the first half of a pair
  const keep = s => { if (buf.length < 4096) buf += s; };         // a longer one is nothing we know: its rest is only skipped
  function escape(c) {
    state = TEXT;
    if (c === 0x5b) { state = CSI; buf = ''; }
    else if (c === 0x5d || c === 0x50 || c === 0x58 || c === 0x5e || c === 0x5f) { state = STR; buf = ''; kind = String.fromCharCode(c); }
    else if (c >= 0x20 && c < 0x30) { state = CHARSET; buf = String.fromCharCode(c); }
    else if (c === 0x37) save();
    else if (c === 0x38) restore();
    else if (c === 0x63) reset();
    else if (c === 0x3d || c === 0x3e) m.keypad = c === 0x3d;
    else if (c === 0x44) control(10);
    else if (c === 0x45) { x = 0; down(); }
    else if (c === 0x48) stops.set(Math.min(x, m.cols - 1), true);
    else if (c === 0x4d) { x = Math.min(x, m.cols - 1); if (y === top) shift(top, -1); else if (y) y--; }   // RI
  }
  function parse(s) {
    const n = s.length;
    for (let i = 0; i < n; i++) {
      const c = s.charCodeAt(i);
      if (state === TEXT && c >= 0x20) {
        if (c < 0x7f) put(lines && c > 0x5e ? TERM_LINES[c - 0x5f] : s[i], 1);
        else if (c >= 0xa0) {
          let ch = s[i], cp = c;
          if (c >= 0xd800 && c < 0xe000) {                        // a pair is one character, a half without the other is a mark of a broken one
            const d = c < 0xdc00 && i + 1 < n ? s.charCodeAt(i + 1) : 0;
            if (d >= 0xdc00 && d < 0xe000) { ch += s[++i]; cp = ch.codePointAt(0); } else { ch = '\ufffd'; cp = 0xfffd; }
          }
          const w = termWidth(cp); if (w) put(ch, w); else join(ch);
        }
        continue;
      }
      if (state === STR) {
        let e = i; while (e < n) { const d = s.charCodeAt(e); if (d === 0x1b || d === 0x18 || d === 0x1a || d === 7 && kind === ']') break; e++; }
        if (e > i) keep(s.slice(i, e));
        i = e; if (e === n) break;
        const d = s.charCodeAt(e); state = d === 0x1b ? STREND : TEXT;
        if (d === 7) osc(buf, '\x07');
        continue;
      }
      if (state === STREND) { if (c === 0x5c) { state = TEXT; if (kind === ']') osc(buf, '\x1b\\'); continue; } state = ESC; }   // not the end: ESC began something new
      if (c === 0x1b) state = ESC;
      else if (c === 0x18 || c === 0x1a) state = TEXT;
      else if (c < 0x20) control(c);
      else if (state === ESC) escape(c);
      else if (state === CHARSET) {
        if (c < 0x30) { keep(s[i]); continue; }
        const k = '()'.indexOf(buf[0]); state = TEXT; if (k >= 0) { sets[k] = buf.length === 1 && c === 0x30; lines = sets[gl]; }
      }
      else if (state === CSI) {
        if (c < 0x40) keep(s[i]);
        else if (c < 0x7f) { state = TEXT; csi(buf, s[i]); }
        else if (c > 0x9f) { state = TEXT; i--; }                 // text inside a sequence: the sequence was broken, the text is shown
      }
    }
  }
  m.feed = data => {
    if (typeof data !== 'string') data = (utf || (utf = new TextDecoder('utf-8', { ignoreBOM: true }))).decode(data, { stream: true });
    if (half) { data = half + data; half = ''; }
    const c = data.length ? data.charCodeAt(data.length - 1) : 0;
    if (c >= 0xd800 && c < 0xdc00) { half = data[data.length - 1]; data = data.slice(0, -1); }
    answer = ''; parse(data); return answer;
  };

  // ---- for the one who draws
  m.wipe = () => {                                                // the reader clears the terminal: the text goes, the modes and a sequence half-way stay; the second screen is not touched
    const b = bce; bce = 0; m.base += m.hist.length; m.hist.length = 0; main.rows.splice(0, main.rows.length, ...page(main.rows.length)); bce = b;
    if (m.alt) { if (main.save) main.save.x = main.save.y = 0; } else { x = y = 0; m.full = false; m.wipes = 0; }
    moved = true;
  };
  m.text = text;                                                  // the text of a row without the blanks at its end
  m.cursor = () => ({ x: Math.min(x, m.cols - 1), y, on: curOn });
  m.held = () => sync && since > 0 && performance.now() - since < TERM_HOLD;
  m.take = () => {
    if (m.held()) return { changed: [], moved: false };           // all of it waits for the end of the frame
    since = 0; const changed = [], t = { changed, moved };
    for (let i = Math.max(0, seen - m.base); i < m.hist.length; i++) if (m.hist[i].d) { m.hist[i].d = false; changed.push(m.hist[i]); }
    for (const r of m.rows) if (r.d) { r.d = false; changed.push(r); }
    seen = m.base + m.hist.length; moved = false; return t;
  };
  return m;
}
termScreen.AT = { BOLD: 1, DIM: 2, ITALIC: 4, UNDER: 8, BLINK: 16, INVERSE: 32, HIDDEN: 64, STRIKE: 128 };
