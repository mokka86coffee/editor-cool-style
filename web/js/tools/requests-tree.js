'use strict';
// ---- the body of an answer that is JSON, as a tree (#rqAnsBody, requests.js) ----
// It is read from the text as rqPretty made it, one value a line, two spaces a level: a number or a string is shown as it came, and the end of an object is
// found by its indent, with no look inside. A folded node is one line with its first fields; its children are not in the page before the first click on it, and
// a long one comes by parts. Folding only hides them, so what was open inside stays so while this answer is shown. The colours are those of the code by the
// palette chosen now: the same classes (code.css, syntax.css). What an answer says gets into the page only as text (textContent, append), never as markup
const RQT_PART = 500, RQT_SHORT = 120, RQT_WORD = 40;                                      // children at once; the letters of a folded object; those of one string in it
const RQT_KEY = /"(?:\\.|[^"\\])*"/y, RQT_PLAIN = /^"[\p{L}_$][\p{L}\p{N}_$]*"$/u;
function rqtEl(tag, cls, text) { const e = document.createElement(tag); if (cls) e.className = cls; if (text) e.textContent = text; return e; }
function rqtX(e, x) { e.rqX = x; RQ.look.line(e, x); }                                      // the indent of a line, in letters
// the value on the line that begins at `at`, d levels deep: { key, kind: '{', '[' or '' for a plain or an empty one, d, from, to: its text without the comma or, of a node, the lines
// of its children; next: the line of the next value beside it, -1 none }
function rqtRead(T, at, d, named) {
  let s = at + 2 * d, end = T.indexOf('\n', s), key = ''; if (end < 0) end = T.length;
  if (named) { RQT_KEY.lastIndex = s; key = RQT_KEY.exec(T)[0]; s += key.length + 2; if (RQT_PLAIN.test(key)) key = key.slice(1, -1); }
  const kind = end - s === 1 && (T[s] === '{' || T[s] === '[') ? T[s] : '', n = { key, kind, d, from: s, to: T[end - 1] === ',' ? end - 1 : end, next: -1 };
  if (kind) { n.from = end + 1; n.to = T.indexOf('\n' + ' '.repeat(2 * d) + (kind === '{' ? '}' : ']'), end); end = T.indexOf('\n', n.to + 1); if (end < 0) end = T.length; }
  if (d && end < T.length && T[end + 1 + 2 * (d - 1)] === ' ') n.next = end + 1;
  return n;
}
function rqtCount(T, at, d) { let c = 0; while (at >= 0) { at = rqtRead(T, at, d, false).next; c++; } return c; }
function rqtPlain(T, n, max = Infinity) {
  const c = T[n.from], long = c === '"' && n.to - n.from > max; if (c === '{' || c === '[') return T.slice(n.from, n.to);
  return rqtEl('span', c === '"' ? 's' : 'n', long ? T.slice(n.from, n.from + max) + '…"' : T.slice(n.from, n.to));
}
function rqtShort(T, n) {                                                                   // what a folded node says of itself
  if (n.kind === '[') return [`[${rqtCount(T, n.from, n.d + 1)}]`];
  const out = ['{']; let len = 0;
  for (let at = n.from; at >= 0;) {
    if (at !== n.from) out.push(', '); if (len > RQT_SHORT) { out.push('…'); break; }
    const f = rqtRead(T, at, n.d + 1, true), v = f.kind ? (f.kind === '{' ? '{…}' : '[…]') : rqtPlain(T, f, RQT_WORD); out.push(rqtEl('span', 'v', f.key), ': ', v); len += f.key.length + (v.textContent || v).length + 4; at = f.next;
  }
  out.push('}'); return out;
}
function rqtHead(T, n) {
  n.head.replaceChildren('  '.repeat(n.d), rqtEl('i'), '  ', ...n.name, ...(n.open ? [n.kind] : rqtShort(T, n))); n.head.setAttribute('aria-expanded', n.open);
}
function rqtRow(T, n, name) {                                                               // name: what stands before the value
  if (!n.kind) { const e = rqtEl('div', 'nr'); e.append('  '.repeat(n.d + 1), ...name, rqtPlain(T, n)); rqtX(e, 2 * n.d + 2); return e; }
  const box = rqtEl('div', 'nd'); n.head = rqtEl('div', 'nh'); rqtX(n.head, 2 * n.d); n.head.rqN = n; n.name = name; n.open = false; rqtHead(T, n); box.append(n.head); return box;
}
function rqtPart(T, n) {                                                                    // the next RQT_PART children; at, i: where to go on from
  const all = document.createDocumentFragment(), named = n.kind === '{';
  for (let k = 0; k < RQT_PART && n.at >= 0; k++, n.i++) { const f = rqtRead(T, n.at, n.d + 1, named); all.append(rqtRow(T, f, named ? [rqtEl('span', 'v', f.key), ': '] : [n.i + ': '])); n.at = f.next; }
  if (n.at >= 0) { const m = rqtEl('div', 'nm', '  '.repeat(n.d + 2) + 'ещё ' + rqtCount(T, n.at, n.d + 1)); rqtX(m, 2 * n.d + 4); m.rqN = n; all.append(m); }
  n.kids.append(all);
}
function rqtFold(T, n) {
  n.open = !n.open; rqtHead(T, n);
  if (!n.kids) { n.at = n.from; n.i = 0; n.kids = rqtEl('div'); n.shut = rqtEl('div', 'nr', '  '.repeat(n.d + 1) + (n.kind === '{' ? '}' : ']')); rqtX(n.shut, 2 * n.d + 2); rqtPart(T, n); n.head.after(n.kids, n.shut); }
  n.kids.hidden = n.shut.hidden = !n.open;
}
function rqTree(el, T) { const n = rqtRead(T, 0, 0, false); el.classList.add('tree'); el.replaceChildren(rqtRow(T, n, [])); if (n.kind) rqtFold(T, n); }
function rqTreeClick(e, T) {                                                                // true: the click was on a line that does something
  const row = e.target.closest('.nh, .nm'); if (!row) return false; if (!getSelection().isCollapsed) return true;   // a text was being selected
  if (row.className === 'nm') { row.remove(); rqtPart(T, row.rqN); } else rqtFold(T, row.rqN);
  rqLight(); return true;
}
// the rows in sight, as rqLines gives them for a plain text (requests-light.js): of a long list only those near the edge are asked for their place
function rqTreeLines(el, box) {
  const css = getComputedStyle(el); RQL.cx.font = `${css.fontSize} ${css.fontFamily}`; const w = RQL.cx.measureText('0').width, top = el.getBoundingClientRect().top, out = [];
  const rows = up => {
    const C = up.children; let a = 0, b = C.length; while (a < b) { const m = a + b >> 1; if (C[m].getBoundingClientRect().bottom <= top) a = m + 1; else b = m; }
    for (; a < C.length; a++) if (!one(C[a])) return false; return true;
  };
  const one = e => {                                                                        // false: below the edge, no more
    if (e.className === 'nd') { const [head, kids, shut] = e.children; return one(head) && (!kids || kids.hidden || rows(kids) && one(shut)); }
    const r = e.getBoundingClientRect(), y = box.y + r.top - top + r.height / 2; if (y > box.y + box.h - 6) return false;
    if (y >= box.y + 4) out.push({ y, x0: box.x + e.rqX * w - el.scrollLeft }); return true;
  };
  rows(el); return out;
}
