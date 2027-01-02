'use strict';
// ---- «нет имени X» with places to import X from: the list of them in the window of the error (#dgPop, diag-show.js) ----
// The places come with the last save and, by themselves, after the errors of TypeScript (`FIX_ASK`, written by `diKeep` alone; tools/format.js, `dgPlaces` in editor/diag.js), each name once, so an error finds its own by the name alone: ESLint and prettier may have
// moved its line. A click on a row asks the server for the import (op importApply) and puts it into the buffer as one step of undo; nothing is saved.
// At rest there is nothing here: the rows are a part of the window's html, the click and the press come from the layer's own listeners.
const DI_ROWS = 6, DI_NAME = /^(?:Cannot find (?:name|namespace)|No value exists in scope for the shorthand property) '(.+?)'|^'(.+?)' is not defined/;
let diBusy = false;                                                                        // a picked import is on its way: one at a time
function diKeep(path, asks) {                                                              // the places of a file; true when they are others than it had
  const was = JSON.stringify(FIX_ASK.get(path) || []); if (asks && asks.length) FIX_ASK.set(path, asks); else FIX_ASK.delete(path);
  return JSON.stringify(asks || []) !== was;
}
function diAsk(list) {                                                                     // what the errors of one window can import: records of FIX_ASK, each once
  const all = cur && FIX_ASK.get(cur.path); if (!all || !all.length) return [];
  const names = new Set(list.map(m => DI_NAME.exec(dgText(m.from || m))).map(x => x && (x[1] || x[2])));
  return all.filter(a => names.has(a.name));
}
const diHigh = asks => asks.reduce((n, a) => n + 8 + 22 * Math.min(DI_ROWS + 1, a.sources.length), asks.length && 8);   // px the lists and their plate take: the window wants so much more room
const diHtml = (err, asks) => !asks.length ? err : `<div class="dg-er">${err}</div><div class="dg-im">${asks.map(a => `<div class="im">${a.sources.slice(0, DI_ROWS).map((s, i) => `<div class="im-i" data-n="${esc(a.name)}" data-s="${i}">импорт из <b>${esc(s.source)}</b></div>`).join('')}${a.sources.length > DI_ROWS ? `<u>ещё ${a.sources.length - DI_ROWS}</u>` : ''}</div>`).join('')}</div>`;   // the plate of the error and under it the plate of the places; no places: the error alone, as it is
async function diPick(row) {                                                               // a click on a row
  const d = cur, a = (FIX_ASK.get(d.path) || []).find(x => x.name === row.dataset.n), s = a && a.sources[row.dataset.s]; if (!s || diBusy) return;
  const v = ta.value; let r = null; diBusy = true;
  try { r = await call('importApply', { path: d.path, text: v, name: a.name, source: s.source }); } catch { /* said below */ } finally { diBusy = false; }
  if (cur !== d || ta.value !== v) return;                                                 // he has gone on: the answer is about another text
  if (!r || r.state !== 'ready' || !r.edits || !r.edits.length) {
    const no = 'не получилось, сохрани ещё раз'; if (!row.isConnected) return flash(no);
    row.parentNode.innerHTML = `<u>${no}</u>`; if (dgOn) dgOn.html = null; return;          // the phrase opened again has its rows again
  }
  diKeep(d.path, (FIX_ASK.get(d.path) || []).filter(x => x.name !== a.name)); if (d.dg) (d.dg.put = d.dg.put || new Set()).add(a.name);   // put: an answer still on its way does not bring the name back
  dgOff(); diPut(v, r.edits);
}
function diPut(v, edits) {                                                                 // the edits (places in v) as one step of undo; the caret and the lines in view stay where they were
  const at = (l, c) => Math.min(v.length, (l <= starts.length ? starts[l - 1] : v.length) + c - 1), raw = edBody.scrollTop, top = Math.max(0, codeTop(raw)), left = edBody.scrollLeft, l0 = lineOf(Math.floor(top / LH)), r0 = rowOf(l0), sel = [ta.selectionStart, ta.selectionEnd];
  const ch = edits.map(e => ({ p: at(e.line, e.col), q: at(e.endLine, e.endCol), t: e.text })).sort((a, b) => b.p - a.p);
  let w = v; for (const e of ch) w = w.slice(0, e.p) + e.t + w.slice(e.q);
  const up = ch.filter(e => rowOf(lineAt(e.p)) * LH < top), by = (up.length && !FOLD.list.length ? ch : up).reduce((k, e) => k + foldLf(e.t) - foldLf(v.slice(e.p, e.q)), 0);   // the lines put in above the view; nothing folded: all, when any is above
  CMP.busy = true; swapText(w, (p, q) => sel.map(c => fmtCaret(v, w, p, q, c)), sel); CMP.busy = false;   // busy: no list of completions for it
  edBody.scrollTop = raw + (rowOf(l0 + by) - r0) * LH; edBody.scrollLeft = left; draw();   // insert() has gone to the import; l0, the line at the top, stays there, whichever blocks it opened (fold.js)
}
