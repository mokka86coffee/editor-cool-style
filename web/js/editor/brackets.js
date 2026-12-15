'use strict';
// F20: the caret at a bracket lights it and its pair in one colour. With brackets on both sides of the caret the left one is taken, as in VS Code.
// A bracket of the code is what the painter (paint, languages.js) marks "br": brackets in strings and comments never are, and a line starts in the
// state `scan` left for it, so no second parser. The pair is searched only when the caret or the text changes (`starts` is a new array after each
// rescan); a scroll reuses the answer. It is shown after each draw() by a class on the two bracket spans just painted: no layer is redrawn, nothing
// is placed by hand, so a scroll, a font or a size keeps it on its glyph; a bracket out of the painted lines is simply not seen.
// A bracket without a pair within BM_MAX characters lights nothing: while typing, a lone bracket is the usual case and would only flicker.
const BM_MAX = 20000, BM_MATE = { '(': ')', '[': ']', '{': '}', ')': '(', ']': '[', '}': '{' };
let bmStarts = null, bmAt = -1, bmLang = null, bmPair = null;                               // the text, caret and language of the last search, and its answer: [[line, col], [line, col]] or null
function bmCols(i) {                                                                       // [col, bracket] of the code in line i, left to right
  const v = ta.value, l = v.slice(starts[i], i + 1 < nLines ? starts[i + 1] - 1 : v.length), h = paint(l, states[i], lang), out = [], re = /<[^>]*>|&[a-z#\d]+;/g;
  let col = 0, last = 0, m;
  while ((m = re.exec(h))) {
    col += m.index - last; last = re.lastIndex;
    if (m[0][0] === '&') col++; else if (/^<span class="[^"]*\bbr\b/.test(m[0]) && BM_MATE[l[col]]) out.push([col, l[col]]);
  }
  return out;
}
function bmFind() {
  if (!cur || ta.selectionStart !== ta.selectionEnd) return null;
  const at = ta.selectionStart, v = ta.value; if (!BM_MATE[v[at - 1]] && !BM_MATE[v[at]]) return null;           // no bracket at the caret: no line painted
  const ln = lineAt(at), col = at - starts[ln], here = bmCols(ln);
  const b = here.find(x => x[0] === col - 1) || here.find(x => x[0] === col);
  if (!b) return null;
  const o = b[1], fwd = '([{'.includes(o), step = fwd ? 1 : -1, mate = BM_MATE[o];
  let d = 0;
  for (let i = ln, cols = here; i >= 0 && i < nLines && Math.abs(starts[i] - at) <= BM_MAX; i += step, cols = i >= 0 && i < nLines ? bmCols(i) : []) {
    if (!fwd) cols = cols.slice().reverse();
    for (const [c, ch] of cols) {
      if (i === ln && (fwd ? c < b[0] : c > b[0])) continue;
      if (ch === o) d++; else if (ch === mate && !--d) return fwd ? [[ln, b[0]], [i, c]] : [[i, c], [ln, b[0]]];
    }
  }
  return null;
}
function bmMark() {                                                                         // after each draw(): the class on the two painted bracket spans
  if (bmStarts !== starts || bmAt !== ta.selectionStart + ':' + ta.selectionEnd || bmLang !== lang) { bmStarts = starts; bmAt = ta.selectionStart + ':' + ta.selectionEnd; bmLang = lang; bmPair = bmFind(); }
  if (!bmPair) return;
  for (const [i, c] of bmPair) {
    const le = hl.children[i - hlTop]; if (!le || i < hlTop) continue;
    const w = document.createTreeWalker(le, NodeFilter.SHOW_TEXT); let n, k = 0;
    while ((n = w.nextNode()) && k + n.data.length <= c) k += n.data.length;
    const e = n && n.parentElement;
    if (e && e.classList.contains('br') && n.data.length === 1) e.classList.add('bm');
  }
}
drawAfter.push(bmMark);
