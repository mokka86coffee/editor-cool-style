'use strict';
/* ---------- the shared error place (Live-запуск, Ш0/Ш3): what marks an error on a painted line, the mouse over the lines ----------
   spotPaint(l, list): l — the line's text, list — [{col?, endCol?, endLine?, line?, sev}] (columns from 1, as diag has them).
   With a column — the range is marked; without — the whole line; sev 'error' red, 'warn' amber.
   SPOT_SRC — the sources by name ('dg' now, later 'live'), each {list?(n, l) → [...] for spotPaint, note?(n, l, ln, nt) → html of its own};
   spotsFor(n, l, ln, nt) joins them for line n (from 1); view.js `draw()` asks it once per painted line (ln: the caret's line from 0, nt: the Live note's html).
   spotHover.push(fn): one mousemove over the editor, once per frame: fn({line, x, y, left, colAt}) (line from 0, left: px from the left edge of the
   code, colAt() the column from 0 under the mouse),
   fn(null) when the mouse leaves. */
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
function spotsFor(n, l, ln, nt) {
  let list = null, html = '';
  for (const k in SPOT_SRC) {
    const s = SPOT_SRC[k];
    if (s.list) { const got = s.list(n, l); if (got && got.length) list = list ? list.concat(got) : got; }
    if (s.note) html += s.note(n, l, ln, nt);
  }
  return (list ? spotPaint(l, list) : '') + html;
}

const spotHover = [];
{
  let ev = null, q = 0;
  const run = () => {
    q = 0; const e = ev; if (!e) return;
    const r = hl.getBoundingClientRect(), line = lineOf(hlTop + Math.floor((e.clientY - r.top) / LH)), x = e.clientX - r.left;
    const colAt = () => {                                                                  // the text starts 16 px in (the padding of #hl, code.css)
      if (line < 0 || line >= nLines) return 0;
      const v = ta.value, l = v.slice(starts[line], line + 1 < nLines ? starts[line + 1] - 1 : v.length);
      let c = 0; while (c < l.length && colX(l, c + 1) <= x - 16) c++; return c;
    };
    const at = { line, x: e.clientX, y: e.clientY, left: x, colAt };
    for (const f of spotHover) f(at);
  };
  ta.addEventListener('mousemove', e => { ev = e; if (!q) q = requestAnimationFrame(run); }, { passive: true });
  ta.addEventListener('mouseleave', () => { ev = null; if (q) cancelAnimationFrame(q), q = 0; for (const f of spotHover) f(null); });
}
