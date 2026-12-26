'use strict';
// F20: the caret at a bracket lights it and its pair in one colour. With brackets on both sides of the caret the left one is taken, as in VS Code.
// A bracket of the code is what the painter (paint, languages.js) marks "br": brackets in strings and comments never are, and a line starts in the
// state `scan` left for it, so no second parser. The pair is searched only when the caret or the text changes (`starts` is a new array after each
// rescan); a scroll reuses the answer. It is shown after each draw() by a class on the two bracket spans just painted: no layer is redrawn, nothing
// is placed by hand, so a scroll, a font or a size keeps it on its glyph; a bracket out of the painted lines is simply not seen.
// A bracket without a pair within BM_MAX characters lights nothing: while typing, a lone bracket is the usual case and would only flicker.
// The caret not at a bracket (or at one in a string or a comment) lights the nearest pair enclosing it, of any kind, also the multi-line { } of an
// if or a function (owner 19.12: "in what block of code all this is"): one walk back from the caret and one forward, each counting depth and
// stopped at BM_MAX characters; an opener and a closer of different kinds (broken code) light nothing, as does the caret outside all brackets.
// Walking a long block reads the same lines on every caret step and on every typed key, so the brackets of a line are kept (bmLine) by the line's
// text and the state it starts in, which is all bmCols reads: a key typed costs one line painted again, not the whole block; dropped with the language.
const BM_MAX = 20000, BM_MATE = { '(': ')', '[': ']', '{': '}', ')': '(', ']': '[', '}': '{' };
let bmStarts = null, bmAt = -1, bmLang = null, bmPair = null;                               // the text, caret and language of the last search, and its answer: [[line, col], [line, col]] or null
let bmLines = new Map(), bmLinesLang = null;                                                // state + line text → bmCols, for the language it was read in
function bmLine(i) {
  if (bmLinesLang !== lang || bmLines.size > 50000) { bmLines = new Map(); bmLinesLang = lang; }
  const v = ta.value, k = states[i] + ':' + v.slice(starts[i], i + 1 < nLines ? starts[i + 1] - 1 : v.length);
  let r = bmLines.get(k); if (!r) bmLines.set(k, r = bmCols(i));
  return r;
}
function bmCols(i) {                                                                       // [col, bracket] of the code in line i, left to right
  const v = ta.value, l = v.slice(starts[i], i + 1 < nLines ? starts[i + 1] - 1 : v.length), h = paint(l, states[i], lang), out = [], re = /<[^>]*>|&[a-z#\d]+;/g;
  let col = 0, last = 0, m;
  while ((m = re.exec(h))) {
    col += m.index - last; last = re.lastIndex;
    if (m[0][0] === '&') col++; else if (/^<span class="[^"]*\bbr\b/.test(m[0]) && BM_MATE[l[col]]) out.push([col, l[col]]);
  }
  return out;
}
function bmAround(ln, col, at) {                                                            // the nearest pair enclosing the caret, or null
  const ends = [];
  for (const fwd of [false, true]) {
    let d = 0, hit = null;
    for (let i = ln; !hit && i >= 0 && i < nLines && Math.abs(starts[i] - at) <= BM_MAX; i += fwd ? 1 : -1) {
      const cols = bmLine(i);
      for (let k = fwd ? 0 : cols.length - 1; k >= 0 && k < cols.length; k += fwd ? 1 : -1) {
        const [c, ch] = cols[k]; if (i === ln && (fwd ? c < col : c >= col)) continue;
        if ('([{'.includes(ch) === fwd) d++; else if (!d--) { hit = [i, c, ch]; break; }
      }
    }
    if (!hit) return null;
    ends.push(hit);
  }
  return BM_MATE[ends[0][2]] === ends[1][2] ? [ends[0].slice(0, 2), ends[1].slice(0, 2)] : null;
}
function bmFind() {
  if (!cur || ta.selectionStart !== ta.selectionEnd) return null;
  const at = ta.selectionStart, v = ta.value, ln = lineAt(at), col = at - starts[ln];
  const here = BM_MATE[v[at - 1]] || BM_MATE[v[at]] ? bmLine(ln) : [];
  const b = here.find(x => x[0] === col - 1) || here.find(x => x[0] === col);
  if (!b) return bmAround(ln, col, at);
  const o = b[1], fwd = '([{'.includes(o), step = fwd ? 1 : -1, mate = BM_MATE[o];
  let d = 0;
  for (let i = ln, cols = here; i >= 0 && i < nLines && Math.abs(starts[i] - at) <= BM_MAX; i += step, cols = i >= 0 && i < nLines ? bmLine(i) : []) {
    if (!fwd) cols = cols.slice().reverse();
    for (const [c, ch] of cols) {
      if (i === ln && (fwd ? c < b[0] : c > b[0])) continue;
      if (ch === o) d++; else if (ch === mate && !--d) return fwd ? [[ln, b[0]], [i, c]] : [[i, c], [ln, b[0]]];
    }
  }
  return null;
}
let bmOn = [];                                                                              // the lit spans: a line that did not change keeps its element, so the class is taken back here
function bmMark() {                                                                         // after each draw(): the class on the two painted bracket spans
  if (bmStarts !== starts || bmAt !== ta.selectionStart + ':' + ta.selectionEnd || bmLang !== lang) { bmStarts = starts; bmAt = ta.selectionStart + ':' + ta.selectionEnd; bmLang = lang; bmPair = bmFind(); }
  const was = bmOn; bmOn = [];
  for (const [i, c] of bmPair || []) {
    const r = rowOf(i), le = hl.children[r - hlTop]; if (!le || lineOf(r) !== i) continue;       // a bracket in a folded block is not seen (fold.js)
    const w = document.createTreeWalker(le, NodeFilter.SHOW_TEXT); let n, k = 0;
    while ((n = w.nextNode()) && k + n.data.length <= c) k += n.data.length;
    const e = n && n.parentElement;
    if (e && e.classList.contains('br') && n.data.length === 1) { e.classList.add('bm'); bmOn.push(e); }
  }
  for (const e of was) if (!bmOn.includes(e)) e.classList.remove('bm');
}
drawAfter.push(bmMark);
