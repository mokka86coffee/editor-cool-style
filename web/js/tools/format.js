'use strict';
// ---- formatting on save: the buffer goes through the project's prettier or gofmt (server op fmt) before save writes it ----
// A JavaScript or TypeScript file is fixed first (op fix, F16): unused imports out, ESLint's fixes, then prettier, all in one answer; a Go file too: its imports by gopls, then gofmt.
const FIX_EXT = /\.(ts|tsx|js|jsx|mts|cts|mjs|cjs|go)$/i;
let fixGone = false;   // the server has no fix (an older one): such files are only formatted
let fmtOn = lsGet('beacon-fmt', 1) ? 1 : 0, fmtGone = false;   // fmtGone: the server has no fmt (an older one): saves go as typed
function fmtPaint() { const b = $('fmtBtn'); b.textContent = 'формат'; b.classList.toggle('off', !fmtOn); }
function fmtToggle() { fmtOn = fmtOn ? 0 : 1; lsSet('beacon-fmt', fmtOn); fmtPaint(); snd('tick'); flash(fmtOn ? 'формат при сохранении · вкл' : 'формат при сохранении · выкл'); }
$('fmtBtn').addEventListener('click', fmtToggle); fmtPaint();

// where a caret at c in v stands in w, p and q being the unchanged head and tail: the same offset in the head, the same distance
// from the end in the tail. Inside the changed middle the caret keeps its place among the characters that are not whitespace (D134):
// a formatter mostly moves indents and line breaks, so the caret stays before the same letter, whatever line it is on now. Those
// characters are matched from both ends of the middle (an import taken out above the caret does not move it); whitespace in
// front of the caret is kept as far as w has it on that line.
function fmtCaret(v, w, p, q, c) {
  if (c <= p) return c;
  if (c >= v.length - q) return w.length - (v.length - c);
  const ve = v.length - q, we = w.length - q, sp = ch => ch === ' ' || ch === '\t' || ch === '\n' || ch === '\r';
  const nv = [], nw = [];
  for (let i = p; i < ve; i++) if (!sp(v[i])) nv.push(i);
  for (let i = p; i < we; i++) if (!sp(w[i])) nw.push(i);
  let a = 0, b = 0; const m = Math.min(nv.length, nw.length);
  while (a < m && v[nv[a]] === w[nw[a]]) a++;
  while (b < m - a && v[nv[nv.length - 1 - b]] === w[nw[nw.length - 1 - b]]) b++;
  let k = 0; while (k < nv.length && nv[k] < c) k++;                     // the caret stands before the k-th of them
  const j = k <= a ? k : k >= nv.length - b ? nw.length - (nv.length - k) : fmtNear(nv.map(i => v[i]).join(''), nw.map(i => w[i]).join(''), k);
  const at = j < nw.length ? nw[j] : we, prevW = j > 0 ? nw[j - 1] + 1 : p, next = k < nv.length ? nv[k] : ve, prevV = k > 0 ? nv[k - 1] + 1 : p;
  if (c === next) return at;
  if (!v.slice(c, next).includes('\n')) return Math.max(at - (next - c), prevW, w.lastIndexOf('\n', at - 1) + 1);   // in the indent or between words
  const nl = w.indexOf('\n', prevW), lim = v.slice(prevV, c).includes('\n') ? at : nl < 0 || nl > at ? at : nl;     // at a line's end, or on a blank line
  return Math.min(prevW + (c - prevV), lim);
}

// where the k-th of V's characters stands in W, when the formatter changed characters both before and after it: the stretch just after
// (or just before) the caret found in W, the nearest one to where it would stand pro rata; pro rata when it is nowhere
function fmtNear(V, W, k) {
  const want = V.length ? k * W.length / V.length : 0, near = (n, add) => {
    let best = -1; for (let i = W.indexOf(n); i >= 0; i = W.indexOf(n, i + 1)) if (best < 0 || Math.abs(i + add - want) < Math.abs(best - want)) best = i + add;
    return best;
  };
  for (let L = 24; L >= 3; L = L >> 1) if (k + L <= V.length) { const j = near(V.slice(k, k + L), 0); if (j >= 0) return j; }
  for (let L = 24; L >= 3; L = L >> 1) if (k - L >= 0) { const j = near(V.slice(k - L, k), L); if (j >= 0) return j; }
  return Math.min(W.length, Math.round(want));
}

// fmtBuf asks the server to format (or fix and format) text, the buffer of d as save took it, and puts the answer into the buffer as one step of the
// history. It answers [what to save, why it is saved unformatted or '']: '' when formatted or when there is nothing to change
// (same); otherwise the buffer as it is (no fmt on the server, an error, a newer fmt, the text changed meanwhile, another file in
// front) with the reason, so a save is never lost to the formatter and the status line says it went unformatted.
// While it waits the status line counts the seconds, and after a refused close of the tab (d.fmtStay, closeDoc) it says why the tab stays; a fix slower than a second answers, third, which step took the time (D134).
const FMT_STAY = 'ещё идёт форматирование · вкладка не закрыта';
async function fmtBuf(d, text) {
  const t0 = performance.now(), sec = () => ((performance.now() - t0) / 1000).toFixed(1) + ' с';
  const tk = setInterval(() => { if (d === cur) flash((d.fmtStay ? FMT_STAY + ' · ' : 'форматирую… ') + sec()); }, 300);
  try { return await fmtAsk(d, text); } finally { clearInterval(tk); d.fmtStay = false; }
}
const FMT_STEP = { imports: 'импорты', missing: 'недостающие импорты', eslint: 'eslint', format: 'prettier' };
function fmtSlow(steps, path) {
  if (!Array.isArray(steps)) return '';
  const all = steps.reduce((n, s) => n + (+s.ms || 0), 0); if (all < 1000) return '';
  const top = steps.reduce((x, s) => (+s.ms || 0) > (+x.ms || 0) ? s : x, steps[0]);
  return 'формат ' + (all / 1000).toFixed(1) + ' с, дольше всех ' + (top.step === 'format' && /\.go$/i.test(path) ? 'gofmt' : FMT_STEP[top.step] || top.step) + ' ' + (top.ms / 1000).toFixed(1) + ' с' + (top.state === 'changed' || top.state === 'same' ? '' : ' (' + top.state + ')');
}
const FIX_ASK = new Map();   // path → ask of its last fix, [{name, line, col, sources: [{source, label}]}]: missing names with the places to import from (then ask of the last diag), for the box of the error (importApply)
async function fmtAsk(d, text) {
  const now = () => d === cur ? ta.value : d.text;
  if (fmtGone) return [now(), 'сервер без формата'];
  let r;
  const op = !fixGone && FIX_EXT.test(d.path) ? 'fix' : 'fmt';
  try { r = await call(op, { path: d.path, text }); }
  catch (e) {
    if (e.message === 'unknown command' && op === 'fix') { fixGone = true; return fmtAsk(d, text); }
    if (e.message === 'unknown command') { fmtGone = true; return [now(), 'сервер без формата']; }
    return [now(), e.message === 'cancelled' ? 'отменён более новым' : e.message];
  }
  if (op === 'fix') { diKeep(d.path, r.ask); if (d.dg) d.dg.past = true; }                 // past: what is still on its way about the save before is old now (diag.js)
  const slow = fmtSlow(r.steps, d.path);
  if (r.same) return [now(), '', slow];
  if (typeof r.text !== 'string') return [now(), 'пустой ответ'];
  if (d !== cur || ta.value !== text) return [now(), 'текст изменился, пока шёл формат'];
  const v = ta.value, w = r.text, s0 = [ta.selectionStart, ta.selectionEnd];
  swapText(w, (p, q) => [fmtCaret(v, w, p, q, s0[0]), fmtCaret(v, w, p, q, s0[1])], s0, true);   // history.js; true: what is folded stays folded
  reveal(); draw();
  return [ta.value, '', slow];
}
