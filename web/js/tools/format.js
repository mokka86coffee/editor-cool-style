'use strict';
// ---- formatting on save: the buffer goes through the project's prettier or gofmt (server op fmt) before save writes it ----
// A JavaScript or TypeScript file is fixed first (op fix, F16): unused imports out, ESLint's fixes, then prettier, all in one answer.
const FIX_EXT = /\.(ts|tsx|js|jsx|mts|cts|mjs|cjs)$/i;
let fixGone = false;   // the server has no fix (an older one): such files are only formatted
let fmtOn = lsGet('beacon-fmt', 1) ? 1 : 0, fmtGone = false;   // fmtGone: the server has no fmt (an older one): saves go as typed
function fmtPaint() { const b = $('fmtBtn'); b.textContent = 'формат'; b.classList.toggle('off', !fmtOn); }
function fmtToggle() { fmtOn = fmtOn ? 0 : 1; lsSet('beacon-fmt', fmtOn); fmtPaint(); snd('tick'); flash(fmtOn ? 'формат при сохранении · вкл' : 'формат при сохранении · выкл'); }
$('fmtBtn').addEventListener('click', fmtToggle); fmtPaint();

// where a caret at c in v stands in w, p and q being the unchanged head and tail: the same offset in the head, the same distance
// from the end in the tail; inside the changed middle, the same line with the column cut to its length
function fmtCaret(v, w, p, q, c) {
  if (c <= p) return c;
  if (c >= v.length - q) return w.length - (v.length - c);
  const ln = v.slice(0, c).split('\n').length - 1, col = c - v.lastIndexOf('\n', c - 1) - 1, L = w.split('\n'), l = Math.min(ln, L.length - 1);
  let o = 0; for (let i = 0; i < l; i++) o += L[i].length + 1;
  return o + Math.min(col, L[l].length);
}

// fmtBuf asks the server to format (or fix and format) text, the buffer of d as save took it, and puts the answer into the buffer as one step of the
// history. It answers [what to save, why it is saved unformatted or '']: '' when formatted or when there is nothing to change
// (same); otherwise the buffer as it is (no fmt on the server, an error, a newer fmt, the text changed meanwhile, another file in
// front) with the reason, so a save is never lost to the formatter and the status line says it went unformatted.
async function fmtBuf(d, text) {
  const now = () => d === cur ? ta.value : d.text;
  if (fmtGone) return [now(), 'сервер без формата'];
  let r;
  const op = !fixGone && FIX_EXT.test(d.path) ? 'fix' : 'fmt';
  try { r = await call(op, { path: d.path, text }); }
  catch (e) {
    if (e.message === 'unknown command' && op === 'fix') { fixGone = true; return fmtBuf(d, text); }
    if (e.message === 'unknown command') { fmtGone = true; return [now(), 'сервер без формата']; }
    return [now(), e.message === 'cancelled' ? 'отменён более новым' : e.message];
  }
  if (r.same) return [now(), ''];
  if (typeof r.text !== 'string') return [now(), 'пустой ответ'];
  if (d !== cur || ta.value !== text) return [now(), 'текст изменился, пока шёл формат'];
  const v = ta.value, w = r.text, s0 = [ta.selectionStart, ta.selectionEnd];
  swapText(w, (p, q) => [fmtCaret(v, w, p, q, s0[0]), fmtCaret(v, w, p, q, s0[1])], s0);   // history.js
  reveal(); draw();
  return [ta.value, ''];
}
