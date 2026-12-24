'use strict';
/* ---------- the shared error place (Live-запуск, Ш0/Ш3): what marks an error on a painted line, the bubble over it, the mouse over the lines ----------
   spotPaint(l, list): l — the line's text, list — [{col?, endCol?, endLine?, line?, sev}] (columns from 1, as diag has them).
   With a column — the range is marked; without — the whole line; sev 'error' red, 'warn' amber.
   SPOT_SRC — the sources by name ('dg' now, later 'live'), each {list?(n, l) → [...] for spotPaint, note?(n, l, ln, nt) → html of its own};
   spotsFor(n, l, ln, nt) joins them for line n (from 1); view.js `draw()` asks it once per painted line (ln: the caret's line from 0, nt: the Live note's html).
   spotTip.show(at, sev, html, place) / hide(): the speech bubble (#dgTip, css/editor/spots.css); at = {x, top, bottom} in the window (x: where the tail
   points, top/bottom: the line's box); place 'above' (the default) rises over the line and opens down only with no room above inside the field,
   'below' always opens down; html is put as it is: escape the text with esc() first.
   spotPins.show(items) / hide() / shown() / mark(line) / field(): the bubbles left after a save (#dgPins, one .dg-pin per line, the look of #dgTip);
   items = [{line, at, sev, html}] in line order; each rises over its line inside field() (the editor's box less the minimap), down only with no room
   above. An element stays with its line between shows (no second pop); mark(line) brightens that line's bubble, -1 none.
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

const spotTip = (() => {
  const el = document.createElement('div'); el.id = 'dgTip'; el.hidden = true; document.body.appendChild(el);
  let br = null;                                                                           // the field's box, kept until a scroll or resize
  const box = () => br || (br = edBody.getBoundingClientRect());
  edBody.addEventListener('scroll', () => { br = null; }, { passive: true });
  addEventListener('resize', () => { br = null; });
  const field = () => {                                                                    // the field's box, the minimap's strip taken off its right
    const b = box(), m = document.getElementById('map'); let right = b.right;
    if (m && !m.hidden) { const r = m.getBoundingClientRect(); if (r.width && r.left < right && r.right > b.left) right = r.left; }
    return { left: b.left + GUT, top: b.top, right, bottom: b.bottom };
  };
  return {
    el, box, field, reset: () => { br = null; },                                          // reset: the field moved or changed size (diag.js, a ResizeObserver)
    shown: () => !el.hidden,
    hide() { if (!el.hidden) el.hidden = true; },
    show(at, sev, html, place) {                                                           // a speech bubble above the line, its tail down to at.x
      const f = field(); el.className = sev; el.innerHTML = html;                           // шаг 3: kept inside the field, as wide as it allows
      el.style.setProperty('--tipw', Math.max(120, f.right - f.left - 12).toFixed(0) + 'px');
      el.style.left = '0px'; el.style.top = '0px'; el.hidden = false;
      const w = el.offsetWidth, h = el.offsetHeight;
      const left = Math.max(f.left + 6, Math.min(f.right - w - 6, at.x - w + 24)), up = place !== 'below' && at.top - h - 10 >= box().top + 4;
      el.classList.toggle('down', !up);
      el.style.left = left.toFixed(0) + 'px'; el.style.top = (up ? at.top - h - 10 : at.bottom + 10).toFixed(0) + 'px';
      el.style.setProperty('--tx', Math.max(12, Math.min(w - 12, at.x - left)).toFixed(0) + 'px');
    },
  };
})();

const PIN_GAP = 8;                                                                         // between the bubbles of a column, and the room kept around one
const pinCut = (a, b) => a.l < b.r + PIN_GAP && b.l < a.r + PIN_GAP && a.t < b.b + PIN_GAP && b.t < a.b + PIN_GAP;
function pinOne(p, f) {                                                                    // where a bubble alone goes: over its line, the tail at the place
  const l = Math.max(f.left + 6, Math.min(f.right - p.w - 6, p.at.x - p.w + 24)), ru = p.at.top - 10 - (f.top + 4), rd = f.bottom - 4 - (p.at.bottom + 10);
  const up = p.h <= ru || (p.h > rd && ru >= rd);                                          // no room on either side: the roomier one, pressed to the field's edge
  const t = Math.max(f.top + 4, Math.min(f.bottom - 4 - p.h, up ? p.at.top - p.h - 10 : p.at.bottom + 10));
  return { l, t, r: l + p.w, b: t + p.h, down: !up };
}
function pinLay(g, f) {                                                                    // a group (line order) → each p.l, p.t, p.down, p.stk, p.lx, p.off; its box
  for (const p of g) p.off = false, p.stk = false;
  g.more = null;
  if (g.length === 1) { const o = pinOne(g[0], f); Object.assign(g[0], { l: o.l, t: o.t, down: o.down }); return o; }
  const k = g.length, mw = Math.max(...g.map(p => p.w)), H = g.reduce((s, p) => s + p.h, 0) + PIN_GAP * (k - 1);
  const l = Math.max(f.left + 6, Math.min(f.right - 6 - mw, Math.min(...g.map(p => pinOne(p, f).l))));
  const roomUp = g[0].at.top - 10 - (f.top + 4), roomDn = f.bottom - 4 - (g[k - 1].at.bottom + 10);
  const up = H <= roomUp || (H > roomDn && roomUp >= roomDn), room = up ? roomUp : roomDn;
  const near = up ? g.slice().reverse() : g;                                               // the bubble next to the group first: it keeps the tail
  let used = 0, y = up ? g[0].at.top - 10 : g[k - 1].at.bottom + 10, n = 0;
  for (let i = 0; i < k; i++) {
    const p = near[i], rest = k - i - 1;
    if (H > room && used + p.h + (rest ? PIN_GAP + 22 : 0) > room) { for (let j = i; j < k; j++) near[j].off = true; n = k - i; break; }
    p.l = l; p.t = up ? y - p.h : y; p.down = !up; p.stk = i > 0;
    y = up ? p.t - PIN_GAP : p.t + p.h + PIN_GAP; used += p.h + PIN_GAP;
  }
  if (n) g.more = { n, l, t: y, up, w: mw, items: g };
  const st = g.filter(p => p.stk && !p.off), side = l - 5 * st.length - 3 >= f.left;    // the leads: left of the column, or right with no room there
  st.forEach((p, j) => { p.lx = side ? l - 5 * (j + 1) : l + mw + 5 * (j + 1); });
  const on = g.filter(p => !p.off);
  return { l, r: l + mw, t: Math.min(...on.map(p => p.t)), b: Math.max(...on.map(p => p.t + p.h)) };
}
const spotPins = (() => {
  const wrap = document.createElement('div'); wrap.id = 'dgPins'; document.body.appendChild(wrap);
  const moreEl = wrap.appendChild(document.createElement('div')); moreEl.className = 'dg-more'; moreEl.hidden = true;
  let full = null;                                                                         // the full column: {more (pinLay), f}; its note «ещё N» opens under the mouse
  const shut = () => {                                                                     // the note alone, at its place in the column
    const { n, l, t, up } = full.more; moreEl.textContent = `ещё ${n}`; moreEl.classList.remove('open'); moreEl.classList.toggle('up', up);
    moreEl.style.cssText = `left:${l.toFixed(0)}px;top:${t.toFixed(0)}px`;
  };
  moreEl.addEventListener('mouseenter', () => {                                            // the whole group's messages, from the field's edge the note stands at: the note's place stays inside
    const { more, f } = full;
    moreEl.innerHTML = more.items.map(p => `<div class="dg-item ${p.sev}" data-line="${p.line}">${p.html}</div>`).join(''); moreEl.classList.add('open');
    moreEl.style.cssText = `left:${more.l.toFixed(0)}px;width:${more.w}px;max-height:${(f.bottom - f.top - 8).toFixed(0)}px;` + (more.up ? `top:${f.top + 4}px` : `bottom:${innerHeight - f.bottom + 4}px`);
  });
  moreEl.addEventListener('mouseleave', shut);
  moreEl.addEventListener('mousedown', e => e.preventDefault());                           // the focus stays in the code
  let by = new Map(), on = -1; const free = [];                                            // by: line → its bubble now; free: hidden ones to reuse
  const hide = el => { el.hidden = true; el.classList.remove('on'); free.push(el); };
  return {
    field: spotTip.field,
    shown: () => by.size > 0,
    hide() { for (const el of by.values()) hide(el); by = new Map(); moreEl.hidden = true; moreEl.classList.remove('open'); },   // `on` stays: the mouse is still where it was
    mark(line) { if (line === on) return; on = line; for (const [n, el] of by) el.classList.toggle('on', n === line); },
    show(items) {
      const f = spotTip.field(), next = new Map(), els = [];
      wrap.style.setProperty('--tipw', Math.max(120, f.right - f.left - 12).toFixed(0) + 'px');
      for (const it of items) {                                                            // 1. write: the text and colour of all, at once
        let el = by.get(it.line);
        if (el) by.delete(it.line); else { el = free.pop() || wrap.appendChild(document.createElement('div')); el.hidden = false; }
        el.className = `dg-pin ${it.sev}${it.line === on ? ' on' : ''}`; el.hidden = false; el.dataset.line = it.line;
        if (el._h !== it.html) { el.innerHTML = it.html; el._h = it.html; }
        el.style.left = '0px'; el.style.top = '0px'; next.set(it.line, el); els.push(el);
      }
      for (const el of by.values()) hide(el);
      by = next;
      const sz = els.map(el => [el.offsetWidth, el.offsetHeight]);                         // 2. read: one layout for all
      const ps = items.map((it, i) => ({ line: it.line, at: it.at, sev: it.sev, html: it.html, el: els[i], w: sz[i][0], h: sz[i][1] }));
      const groups = [];                                                                   // 3. the bubbles that would overlap, top down, make a group
      for (const p of ps) { const g = groups[groups.length - 1], d = pinOne(p, f); if (g && g.some(q => pinCut(pinOne(q, f), d))) g.push(p); else groups.push([p]); }
      for (;;) {                                                                           // 4. a column that runs into another group: one group, till none does (each merge one group less)
        const rs = groups.map(g => pinLay(g, f)); let m = false;
        for (let i = 1; i < groups.length && !m; i++) for (let j = 0; j < i && !m; j++)
          if (pinCut(rs[i], rs[j])) { groups[j] = groups[j].concat(groups[i]).sort((x, y) => x.line - y.line); groups.splice(i, 1); m = true; }
        if (!m) break;
      }
      let more = null, shown = [];                                                         // 5. write the places
      for (const g of groups) for (const p of g) {
        const el = p.el; if (p.off) { el.hidden = true; continue; }
        el.hidden = false; shown.push(p.line);
        el.classList.toggle('down', p.down); el.classList.toggle('stk', p.stk);
        el.style.left = p.l.toFixed(0) + 'px'; el.style.top = p.t.toFixed(0) + 'px';
        el.style.setProperty('--tx', Math.max(12, Math.min(p.w - 12, p.at.x - p.l)).toFixed(0) + 'px');
        let ld = el.querySelector(':scope > .lead');
        if (!p.stk) { if (ld) ld.remove(); continue; }
        if (!ld) { ld = document.createElement('i'); ld.className = 'lead'; el.appendChild(ld); }
        const X = p.lx - p.l, px = p.at.x - p.l, y0 = p.h / 2, y1 = p.at.bottom - 1 - p.t;   // the lead: down (or up) beside the column, then along to the place
        ld.style.cssText = `left:${Math.min(X, px).toFixed(0)}px;width:${Math.abs(px - X).toFixed(0)}px;top:${Math.min(y0, y1).toFixed(0)}px;height:${Math.abs(y1 - y0).toFixed(0)}px;`
          + `border-${X <= px ? 'left' : 'right'}-width:1px;border-${y1 >= y0 ? 'bottom' : 'top'}-width:1px`;
      }
      for (const g of groups) if (g.more) more = g.more;
      if (more) { full = { more, f }; shut(); moreEl.hidden = false; }
      else moreEl.hidden = true;
      return shown;
    },
  };
})();

const spotHover = [];
{
  let ev = null, q = 0;
  const run = () => {
    q = 0; const e = ev; if (!e) return;
    const r = hl.getBoundingClientRect(), line = hlTop + Math.floor((e.clientY - r.top) / LH), x = e.clientX - r.left;
    const colAt = () => {
      if (line < 0 || line >= nLines) return 0;
      const v = ta.value, l = v.slice(starts[line], line + 1 < nLines ? starts[line + 1] - 1 : v.length);
      let c = 0; while (c < l.length && colX(l, c + 1) <= x) c++; return c;
    };
    const at = { line, x: e.clientX, y: e.clientY, left: x, colAt };
    for (const f of spotHover) f(at);
  };
  ta.addEventListener('mousemove', e => { ev = e; if (!q) q = requestAnimationFrame(run); }, { passive: true });
  ta.addEventListener('mouseleave', () => { ev = null; if (q) cancelAnimationFrame(q), q = 0; for (const f of spotHover) f(null); });
}
