'use strict';
/* ---------- the shared error place (Live-запуск, Ш0/Ш3): the html that marks where an error is on one painted line ----------
   spotPaint(l, list): l — the line's text, list — [{col?, endCol?, endLine?, line?, sev}] (columns from 1, as diag has them).
   With a column — the range is marked; without — the whole line; sev 'error' red, 'warn' amber.
   SPOT_SRC — the sources by name (later 'dg', 'live'), each a function (line from 1, text) → list; spotsFor(n, l) joins them.
   Nothing calls these yet: view.js still asks diag.js directly. */
const SPOT_SRC = {};
function spotPaint(l, list) {
  if (!list || !list.length) return '';
  let html = '';
  for (const m of list) {
    const sev = m.sev === 'warn' ? 'warn' : 'error';
    if (!(m.col > 0)) { html += `<s class="sp-line ${sev}"></s>`; continue; }
    const a = m.col - 1, b = m.endLine > m.line ? l.length : Math.max(a + 1, (m.endCol || m.col + 1) - 1);
    const x = colX(l, Math.min(a, l.length)), w = Math.max(CHW, colX(l, Math.min(b, l.length)) - x);
    html += `<s class="sp-u ${sev}" style="left:${x.toFixed(1)}px;width:${w.toFixed(1)}px"></s>`;
  }
  return html;
}
function spotsFor(n, l) {
  let list = [];
  for (const k in SPOT_SRC) { const got = SPOT_SRC[k](n, l); if (got && got.length) list = list.concat(got); }
  return spotPaint(l, list);
}
