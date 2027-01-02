'use strict';
// ---- «подсветка»: the block the caret is in stands out, the rest of the code dims ----
// One list of blocks for the document in focus (RAIL.list, built only by railParse, rail-parse.js) and one current block (RAIL.cur).
// draw() (view.js) asks railSync(ln) first: it notices a new text by a new `starts` array (made only by rescan), shifts the line numbers
// at once when lines were added or removed, and parses again after 300 ms without typing. Nothing here runs per frame or reads the layout.
function railMode(v) { return v === 2 ? 2 : v ? 1 : 0; }                                // beacon-hlfn: 1 and 0 as before the third state, 2 «тень»
const RAIL = { list: [], doc: null, starts: null, n: 0, ok: true, cur: -1, hd: new Set(), ln: -1, key: '', ver: 0, t: 0, parses: 0, on: railMode(lsGet('beacon-hlfn', 1)), mm: 0 };   // on: 1 the frame, 2 «тень» (no frame, the rest dims), 0 off; mm: the tree of functions is shown (rail-panel.js), changed only by railTreeToggle, rpSync and rpDown there
const rlBox = document.createElement('div'); rlBox.id = 'rlBox'; rlBox.hidden = true;
const rlN = document.createElement('b'); rlN.className = 'rl-n'; rlN.innerHTML = '<i></i><em></em>'; rlBox.appendChild(rlN);   // the lines of the block, top right in the frame
edIn.insertBefore(rlBox, hl);
function railRun() {                                                                       // parse the open document now; a failure keeps the last list
  if (!cur) { RAIL.list = []; return; }
  const v = ta.value;
  try { const r = railParse(v, railLangOf(cur.path)); RAIL.list = r.list; RAIL.ok = r.ok; cur.rail = { text: v, list: r.list }; RAIL.ver++; } catch (e) { RAIL.ok = false; }
  RAIL.parses++;
}
const railSame = (a, b) => a === b || a.length === b.length && a.every((o, i) => { const q = b[i]; return o.name === q.name && o.a === q.a && o.b === q.b && o.d === q.d && o.p === q.p && o.k === q.k; });
const railCurO = () => RAIL.on && RAIL.cur >= 0 ? RAIL.list[RAIL.cur] : null;            // the block to light
function railLate() {                                                                      // the parse after a pause: a frame of the code only for another list
  RAIL.t = 0; if (cur !== RAIL.doc) return;
  const was = RAIL.list; railRun();
  if (!railSame(was, RAIL.list) || RAIL.lk !== was) return queueDraw();
  RAIL.list = was; railPaint(railCurO());                                                  // the same blocks: only the frame, its place also depends on the text of the lines it stands at
}
function railSync(ln) {
  if (!(RAIL.on || RAIL.mm) || !cur) { railPaint(null); return null; }                   // the list is kept while «подсветка» is on or the tree of functions is shown (rail-panel.js)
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
    if (railLangOf(cur.path)) RAIL.t = setTimeout(railLate, 300);
  }
  if (ln !== RAIL.ln || RAIL.lk !== RAIL.list) {                                           // the deepest block holding the caret line: once per change of line or list
    RAIL.ln = ln; RAIL.lk = RAIL.list; RAIL.cur = -1;
    const L = RAIL.list; for (let i = 0; i < L.length; i++) if (L[i].a <= ln && ln <= L[i].b) RAIL.cur = i;
    let t = RAIL.cur >= 0 ? L[RAIL.cur].p : -1; while (t >= 0 && L[t] && L[t].p >= 0) t = L[t].p;   // only the outermost block around it keeps its header bright (view.js), as in the original
    RAIL.hd = new Set(t >= 0 && L[t] ? [L[t].a] : []);
  }
  const o = railCurO();
  let id = '';   // «the same block» across reparses and shifts: by name, depth, parent and the order among its namesakes, not by lines
  if (o) {
    const pn = o.p >= 0 && RAIL.list[o.p] ? RAIL.list[o.p].name : '', L = RAIL.list; let k = 0;
    for (let i = 0; i < RAIL.cur; i++) if (L[i].name === o.name && L[i].d === o.d && L[i].p >= 0 === o.p >= 0 && (L[i].p >= 0 && L[L[i].p] ? L[L[i].p].name : '') === pn) k++;
    id = o.name + '|' + o.d + '|' + pn + '|' + k;
  }
  if (id !== RAIL.bid) { RAIL.bid = id; if (id) railColor(); }
  railPaint(o); return o;   // «подсветка» off: the list and RAIL.cur only, nothing dimmed
}
// a block longer than this many lines is not framed: no frame, corners, label, glow or backing, its code as plain code; the rest still dims (view.js).
// In lines, not by the height of the window: the same block looks the same in the full-screen editor and the usual one (owner, 19.12)
const RAIL_BIG = 50;
// every entry into another block: a random colour of the frame, corners, glow and label, from a small calm palette (the first four are the original's: grey, blue, violet, amber); never the previous one
const RAIL_COLORS = ['#9aa4b2', '#4f86e0', '#7c6ad8', '#d98a3a', '#3fb3a0', '#d06a9a', '#5fae6a'];
function railColor() { let i; do i = Math.floor(Math.random() * RAIL_COLORS.length); while (i === RAIL.ci && RAIL_COLORS.length > 1); RAIL.ci = i; rlBox.style.setProperty('--c', RAIL_COLORS[i]); }
// the frame of the current block (closed on the right inside the visible code: the key holds the side scroll): one element in the scrolled layer, moved only when it changes
function railPaint(o) {
  const sx = edBody.scrollLeft, vw = edWidth(), key = o ? [RAIL.on, RAIL.ver, LH, CHW, o.a, o.b, FOLD.ver, sx, vw].join(',') : '';
  if (key === RAIL.key) return; RAIL.key = key;
  rlBox.hidden = !o || RAIL.on === 2 || o.b - o.a + 1 > RAIL_BIG;   // «тень» or a big block: only the dimming around it
  if (rlBox.hidden) return;
  const v = ta.value, x = i => { const l = lineText(i, v); return 16 + colX(l, l.length - l.trimStart().length); };
  const put = (e, b) => { const r = rowOf(b.a); e.style.top = r * LH + 'px'; e.style.height = (rowOf(b.b) - r + 1) * LH + 'px'; e.style.left = Math.max(19, x(b.a) - 8) + 'px'; };   // ≥ 19: the frame and its corner (rail.css) stay inside the code area at column 0
  put(rlBox, o);                                                                           // its right end: inside the visible code, whatever the scroll to the side
  const pad = i => i < 0 || i >= nLines || !lineText(i, v).trim() ? Math.round(LH * .5) : Math.round(LH * .3);   // air above and below: more over an empty line, never over the next code
  rlBox.style.setProperty('--pt', Math.min(pad(o.a - 1), rowOf(o.a) * LH) + 'px'); rlBox.style.setProperty('--pb', pad(o.b + 1) + 'px');
  rlBox.style.width = Math.max(60, sx + vw - 10 - parseFloat(rlBox.style.left)) + 'px';
  const w = parseFloat(rlBox.style.width), l0 = lineText(o.a, v), end = 16 + colX(l0, l0.length) - parseFloat(rlBox.style.left);
  rlN.firstChild.textContent = o.a + 1; rlN.lastChild.textContent = '–' + (o.b + 1); rlN.style.lineHeight = LH + 'px';
  rlN.hidden = end + 24 > w - 28 - (String(o.a + 1).length + String(o.b + 1).length + 2) * CHW * 1.3;   // hidden where the code of the first line reaches it
}
// the switch in the left menu, after «карта»
const hlBtn = document.createElement('button'); hlBtn.id = 'hlBtn'; hlBtn.type = 'button'; hlBtn.title = 'Подсветка функции, в которой каретка: остальной код приглушён';
$('mapBtn').after(hlBtn);
// three states by click, shown as the items «тема», «синтаксис»: рамка → тень (the block as plain code, the rest dimmed; owner, 19.12) → выкл
const RAIL_MODES = ['выкл', 'рамка', 'тень'];
function railPaintBtn() { hlBtn.innerHTML = `подсветка · <b>${RAIL_MODES[RAIL.on]}</b>`; hlBtn.classList.toggle('off', !RAIL.on); }
function railReset() { RAIL.doc = null; RAIL.ln = -1; draw(); }                          // a switch was turned: the list and the current block anew
function railSet(v) { RAIL.on = v; lsSet('beacon-hlfn', v); railPaintBtn(); railReset(); }   // also from the settings of «камин» (set.js)
function railToggle() { railSet([1, 2, 0][RAIL.on]); }
// Live works in every state (owner, 19.12: «в чем проблема лайф сделать во всех режимах?»); its values outside the block dim with their line
hlBtn.addEventListener('click', railToggle); railPaintBtn(); railHook = railSync;
