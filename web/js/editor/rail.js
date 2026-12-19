'use strict';
// ---- «подсветка»: the block the caret is in stands out, the rest of the code dims ----
// One list of blocks for the document in focus (RAIL.list, built only by railParse, rail-parse.js) and one current block (RAIL.cur).
// draw() (view.js) asks railSync(ln) first: it notices a new text by a new `starts` array (made only by rescan), shifts the line numbers
// at once when lines were added or removed, and parses again after 300 ms without typing. Nothing here runs per frame or reads the layout.
const RAIL = { list: [], doc: null, starts: null, n: 0, ok: true, cur: -1, hd: new Set(), ln: -1, key: '', ver: 0, t: 0, parses: 0, on: lsGet('beacon-hlfn', 1) ? 1 : 0, mm: 0 };   // mm: the item «минимап» is on (rail-panel.js)
const rlBox = document.createElement('div'); rlBox.id = 'rlBox'; rlBox.hidden = true;
const rlN = document.createElement('b'); rlN.className = 'rl-n'; rlN.innerHTML = '<i></i><em></em>'; rlBox.appendChild(rlN);   // the lines of the block, top right in the frame
const rlPars = [0, 1, 2, 3].map(() => { const e = document.createElement('div'); e.className = 'rl-par'; e.hidden = true; return e; });
edIn.insertBefore(rlBox, hl); for (const e of rlPars) edIn.insertBefore(e, rlBox);
function railRun() {                                                                       // parse the open document now; a failure keeps the last list
  if (!cur) { RAIL.list = []; return; }
  const v = ta.value;
  try { const r = railParse(v, railLangOf(cur.path)); RAIL.list = r.list; RAIL.ok = r.ok; cur.rail = { text: v, list: r.list }; RAIL.ver++; } catch (e) { RAIL.ok = false; }
  RAIL.parses++;
}
function railSync(ln) {
  if (!(RAIL.on || RAIL.mm) || !cur) { railPaint(null); return null; }                   // the list is kept while «подсветка» or «минимап» (rail-panel.js) is on
  if (cur !== RAIL.doc) {                                                                  // another document: its own list at once (kept by its text)
    RAIL.doc = cur; RAIL.starts = starts; RAIL.n = nLines; clearTimeout(RAIL.t);
    if (!railLangOf(cur.path)) RAIL.list = [];
    else if (cur.rail && cur.rail.text === ta.value) { RAIL.list = cur.rail.list; RAIL.ver++; }
    else railRun();
  } else if (starts !== RAIL.starts) {                                                      // the text changed: shift by the lines added or removed, parse after a pause
    const dn = nLines - RAIL.n; RAIL.starts = starts; RAIL.n = nLines;
    if (dn && RAIL.list.length) {
      const e = ln - Math.max(dn, 0), moved = dn > 0 && !lineText(e, ta.value).trim();   // Enter at the start of a header leaves its line empty: the header moved down
      RAIL.ver++; RAIL.list = RAIL.list.map(o => { const a = o.a > e || o.a === e && moved ? o.a + dn : o.a; let b = o.b >= e ? o.b + dn : o.b; if (b < a) b = a; return { name: o.name, a, b, d: o.d, p: o.p, k: o.k }; });
    }
    clearTimeout(RAIL.t);
    if (railLangOf(cur.path)) RAIL.t = setTimeout(() => { RAIL.t = 0; if (cur === RAIL.doc) { railRun(); queueDraw(); } }, 300);
  }
  if (ln !== RAIL.ln || RAIL.lk !== RAIL.list) {                                           // the deepest block holding the caret line: once per change of line or list
    RAIL.ln = ln; RAIL.lk = RAIL.list; RAIL.cur = -1;
    const L = RAIL.list; for (let i = 0; i < L.length; i++) if (L[i].a <= ln && ln <= L[i].b) RAIL.cur = i;
    RAIL.hd = new Set(); for (let p = RAIL.cur >= 0 ? L[RAIL.cur].p : -1; p >= 0 && L[p]; p = L[p].p) RAIL.hd.add(L[p].a);   // their header lines are not dimmed (view.js)
  }
  const o = RAIL.on && RAIL.cur >= 0 ? RAIL.list[RAIL.cur] : null; railPaint(o); return o;   // «подсветка» off: the list and RAIL.cur only, nothing dimmed
}
// the frame of the current block (closed on the right inside the visible code: the key holds the side scroll) and the brackets of the blocks around it: elements in the scrolled layer, moved only when they change
function railPaint(o) {
  const L = RAIL.list, sx = edBody.scrollLeft, vw = edBody.clientWidth, key = o ? [RAIL.ver, LH, CHW, o.a, o.b, sx, vw].concat((() => { const k = []; for (let p = RAIL.cur; p >= 0; p = L[p].p) k.push(L[p].a, L[p].b); return k; })()).join(',') : '';
  if (key === RAIL.key) return; RAIL.key = key;
  rlBox.hidden = !o; for (const e of rlPars) e.hidden = true;
  if (!o) return;
  const v = ta.value, x = i => { const l = lineText(i, v); return 16 + colX(l, l.length - l.trimStart().length); };
  const put = (e, b) => { e.style.top = b.a * LH + 'px'; e.style.height = (b.b - b.a + 1) * LH + 'px'; e.style.left = Math.max(0, x(b.a) - 8) + 'px'; e.style.setProperty('--c', 'var(--lv' + Math.min(4, b.d + 1) + ')'); };
  put(rlBox, o);                                                                           // its right end: inside the visible code, whatever the scroll to the side
  rlBox.style.width = Math.max(60, sx + vw - 10 - parseFloat(rlBox.style.left)) + 'px';
  const w = parseFloat(rlBox.style.width), l0 = lineText(o.a, v), end = 16 + colX(l0, l0.length) - parseFloat(rlBox.style.left);
  rlN.firstChild.textContent = o.a + 1; rlN.lastChild.textContent = '–' + (o.b + 1); rlN.style.lineHeight = LH + 'px';
  rlN.hidden = end + 24 > w - 28 - (String(o.a + 1).length + String(o.b + 1).length + 2) * CHW * 1.3;   // hidden where the code of the first line reaches it
  for (let p = o.p, n = 0; p >= 0 && n < rlPars.length; p = L[p].p, n++) { rlPars[n].hidden = false; put(rlPars[n], L[p]); }
}
// the switch in the left menu, after «карта»
const hlBtn = document.createElement('button'); hlBtn.id = 'hlBtn'; hlBtn.type = 'button'; hlBtn.title = 'Подсветка функции, в которой каретка: остальной код приглушён';
$('mapBtn').after(hlBtn);
function railPaintBtn() { hlBtn.textContent = 'подсветка'; hlBtn.classList.toggle('off', !RAIL.on); }
function railToggle() { RAIL.on = RAIL.on ? 0 : 1; lsSet('beacon-hlfn', RAIL.on); RAIL.doc = null; RAIL.ln = -1; railPaintBtn(); railLive(); draw(); }
// «Лайва не будет в этом режиме»: while it is on the live button is greyed and does nothing (live.js), and a running Live is switched off the usual way
function railLive() {
  liveBlocked = !!RAIL.on; $('liveBtn').classList.toggle('dis', liveBlocked); paintLive(); if (!liveBlocked) return;
  let any = false; for (const o of order) if (o.lv && o.lv.on) { liveOff(o); any = true; }
  if (any) { call('livestop').catch(() => {}); queueDraw(); paintLive(); }
}
hlBtn.addEventListener('click', railToggle); railPaintBtn(); railLive(); railHook = railSync;
