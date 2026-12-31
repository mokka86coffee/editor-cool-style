'use strict';
// ---- «плита» (D513): the open file as cards of its parts round a glowing slab with its code, Alt+E (typing.js); Esc or Alt+E closes it. A view of its own over
// the page (#sb): the editor under it does not change, and all it covers sleeps — slabOn (stage.js) stops the loops, html.sb-open (slab.css) hides and
// pauses the layers. Closed, it has no frame, timer, canvas or listener on the page (those on #sb itself hear nothing then). A part opens where the mouse has come to rest, on its
// card or on its place on the slab, or by the arrows; two clicks on a line of it go to that line in the editor, Alt+A puts its selected code into the pocket. The parts come from slab-split.js, the drawing is slab-draw.js ----
const slab = (() => {
  const box = $('sb'), OVER = ', #oc, #wPos, #uiErr';                                        // with FX_WINDOWS (fx.js): what may lie over it, the keys are theirs then
  const TAG = { 'эффект': '#ff9d8a', 'state': '#a9d99c', 'ref': '#8fd0c8', 'memo': '#9cc3ff', 'функция': '#ffcf8a', 'хук': '#c9a2ff', 'флаг': '#c3cfd6', 'значение': '#c3cfd6', 'выход': '#ff9d8a', 'блок': '#9cc3ff' };
  const me = { raf: 0, rz: 0, builds: 0, text: '', face: null, code: null, parts: [], cards: [], heads: [], pans: [], cur: -1, tm: 0, sc: 0, fl: 0, ink: 0 };
  const words = (n, a, b, c) => n + ' ' + (n % 10 === 1 && n % 100 !== 11 ? a : n % 10 > 1 && n % 10 < 5 && (n % 100 < 10 || n % 100 > 20) ? b : c);
  const covered = () => [...document.querySelectorAll(FX_WINDOWS + OVER)].some(e => !e.hidden);
  const faceNow = () => { const s = getComputedStyle(document.documentElement); return { ff: s.getPropertyValue('--code-ff').trim() || 'monospace', fw: s.getPropertyValue('--code-fw').trim() || 400, size: ['--code-fs', '--code-lh', '--code-ls'].map(k => s.getPropertyValue(k)).join() }; };   // the font of the code from the settings
  const live = () => slabOn && !still && vis && !gitOpen && !lhOn && !document.hidden;
  function slabFrame(now) { me.raf = 0; if (!live()) return; me.raf = requestAnimationFrame(slabFrame); slabDraw.dust(now); }
  function wake() { if (!me.raf && live()) me.raf = requestAnimationFrame(slabFrame); }      // also kick() (stage.js): git closed, back on the screen

  function build(first) {                                                                    // the file into cards and the slab
    const open = me.text === ta.value ? me.cur : -1; hush(); me.cur = -1; me.pans = []; box.classList.remove('open', 'over');
    me.builds++; slabDraw.free(); const text = me.text = ta.value, lang = langOf(cur.path), wings = slabSplit(text, base(cur.path)); me.face = faceNow(); me.code = [scan(text, lang).states, lang];
    box.innerHTML = '<canvas class="sb-all sb-bk"></canvas><canvas class="sb-slab"></canvas><canvas class="sb-all sb-idle"></canvas><canvas class="sb-all sb-hot"></canvas><canvas class="sb-all sb-hot"></canvas>'
      + wings.map((w, c) => w.parts.length ? `<div class="sb-wing" data-c="${c}">${esc(w.name)}<small>${esc(w.small)}${/^продолжение/.test(w.small) ? '' : ', ' + words(w.parts.length, 'карточка', 'карточки', 'карточек')}</small></div>` : '').join('')
      + wings.flatMap(w => w.parts).map((p, i) => `<div class="sb-card" data-m="${i}"><em></em>${p.tag && p.tag !== 'return' ? `<s style="--sb-kc:${TAG[p.tag] || ''}">${esc(p.tag)}</s>` : ''}<b>${esc(p.name)}</b><i>${esc(p.sig)}</i><u>${p.b - p.a + 1}</u></div>`).join('')
      + '<canvas class="sb-all sb-live"></canvas>';
    const [bk, sl, idle, hot0, hot1, lv] = box.querySelectorAll('canvas'); me.cards = [...box.querySelectorAll('.sb-card')]; me.heads = [...box.querySelectorAll('.sb-wing')];
    me.parts = slabDraw.set(wings, text.split('\n'), { bk, slab: sl, idle, hot0, hot1, live: lv }); place(first); if (open >= 0) show(open);                    // the same text in another font: the part stays open
  }
  function place(first) {                                                                    // first: just opened — the cards come at once, the letters of the slab in the frame after; later it is on the screen and never stands empty
    cancelAnimationFrame(me.ink); me.ink = first ? requestAnimationFrame(() => { me.ink = requestAnimationFrame(() => { me.ink = 0; slabDraw.ink(); }); }) : 0;
    slabDraw.lay(box.clientWidth, box.clientHeight, me.cards); slabDraw.heads(me.heads); slabDraw.base(me.face, ...me.code, first); if (me.cur >= 0) fit('size');
  }
  function sized() { clearTimeout(me.rz); me.rz = setTimeout(() => { me.rz = 0; if (slabOn) place(); }, 120); }   // while the window is dragged CSS stretches the canvases

  // ---- the open part ----
  function pane(i) {                                                                         // its name and an empty place for its code, made when it opens for the first time
    if (me.pans[i]) return me.pans[i];
    const p = me.parts[i], el = document.createElement('div'), kind = p.tag && p.tag !== 'return' ? p.tag + ', ' : p.el && p.sig ? (p.sig === 'иначе' ? 'иначе, ' : 'если ' + p.sig + ', ') : '';
    el.className = 'sb-pan'; el.dataset.m = i; el.innerHTML = `<h2>${esc(p.name)}<small>${esc(kind)}${words(p.b - p.a + 1, 'строка', 'строки', 'строк')}: ${p.a + 1}–${p.b + 1}</small></h2><pre></pre>`;
    box.append(el); return me.pans[i] = el;
  }
  function rows(i, to) {                                                                     // the lines of its code up to line `to`; those already there stay
    const p = me.parts[i], pre = me.pans[i].lastChild, from = pre.children.length; if (from >= to) return;
    const row = (l, j) => { const k = from + j; return `<div class="sb-row q" data-n="${p.a + k + 1}"><span style="--sb-in:${/^\s*/.exec(l)[0].replace(/\t/g, '    ').length + 2}">${slabDraw.toks(slabDraw.cut(l), me.code[0][p.a + k] || 0, me.code[1]).map(([t, c]) => c && t.trim() ? `<q class="sb-${c}">${esc(t)}</q>` : esc(t)).join('') || '<br>'}</span></div>`; };
    pre.insertAdjacentHTML('beforeend', p.L.slice(from, to).map(row).join(''));
  }
  // the lines that are not seen yet: a few in every frame, while the part is open; left half made, it goes on from there when it opens again
  const more = () => { if (!me.fl && me.cur >= 0 && me.pans[me.cur].lastChild.children.length < me.parts[me.cur].L.length) me.fl = requestAnimationFrame(slabFill); };
  function slabFill() {
    me.fl = 0; if (me.cur < 0) return; const pre = me.pans[me.cur].lastChild, t = performance.now();
    do rows(me.cur, pre.children.length + 8); while (performance.now() - t < 4 && pre.children.length < me.parts[me.cur].L.length); more();
  }
  function fit(how) {                                                                        // its place: the name and the first line are always on one height
    const p = me.parts[me.cur], el = pane(me.cur), pre = el.lastChild, r = slabDraw.room(), y = 52, w = Math.round(Math.max(160, Math.min(900, r.x1 - r.x0))), x = Math.round((r.x0 + r.x1 - w) / 2), most = r.y1 - y;
    el.style.cssText = `width:${w}px;height:${Math.round(most)}px;transform:translate(${x}px,${y}px);--sb-ch:${CHW}px`; rows(me.cur, Math.ceil(most / LH) + 2);   // as many as fill the place even if none is carried over: with more of them it is `most` high anyway
    const end = pre.lastChild, all = 106 + end.offsetTop + end.offsetHeight, h = Math.round(Math.min(all, most)), over = y + h > r.top - 4; el.style.height = h + 'px'; el.classList.toggle('long', all > most); box.classList.toggle('over', over); if (!how) pre.scrollTop = 0; more();
    me.b = { x, y, w, h, over, wide: Math.max(Math.min(w - 14, 92 + p.wide * CHW), 60 + p.name.length * 9) }; heat(how);
  }
  function heat(how) {
    const pre = me.pans[me.cur].lastChild, b = me.b, top = pre.scrollTop;
    slabDraw.heat(me.parts[me.cur], b, k => { const r = pre.children[k]; if (!r) return 0; const y = b.y + 70 + r.offsetTop - top + LH / 2; return y < b.y + 66 || y > b.y + b.h - 20 ? 0 : y; }, how);
  }
  function show(i) {                                                                         // the part i, -1 — none
    if (i === me.cur) return; if (held()) getSelection().removeAllRanges(); if (me.cur >= 0) me.pans[me.cur].classList.remove('in');
    me.cur = i; const o = me.parts[i]; box.classList.toggle('open', !!o); if (!o) box.classList.remove('over');
    me.parts.forEach((q, k) => { const how = k === i ? 'on' : o && o.out.some(x => x[0] === q) ? 'rel' : o && o.inn.includes(q) ? 'by' : '', c = me.cards[k]; c.classList.toggle('lit', !!how); if (how) c.dataset.k = how; });   // the colour stays while it goes out
    if (o) { fit(''); me.pans[i].classList.add('in'); } else slabDraw.cool();                // fit has measured it: the browser knows it at zero, so it comes up from there
  }

  // ---- the mouse: a part opens where it has come to rest, not on every card it passes. A move of more than 5 px starts the wait again; a slow walk inside one card is a rest too ----
  const m = { x: -1, y: -1, ax: 0, ay: 0, since: 0, want: -1, hand: false };
  const held = () => { const s = getSelection(); return !!s && !s.isCollapsed && box.contains(s.anchorNode); };   // some of the code is selected
  const hush = () => { clearTimeout(me.tm); me.tm = 0; };
  const soon = ms => { hush(); me.tm = setTimeout(() => { me.tm = 0; if (slabOn && !held()) show(m.want); }, ms); };
  const inside = (q, x, y) => { let r = false; for (let i = 0, j = 3; i < 4; j = i++) if ((q[i][1] > y) !== (q[j][1] > y) && x < (q[j][0] - q[i][0]) * (y - q[i][1]) / (q[j][1] - q[i][1]) + q[i][0]) r = !r; return r; };
  box.addEventListener('mousemove', e => {
    if (e.clientX === m.x && e.clientY === m.y) return; m.x = e.clientX; m.y = e.clientY;    // the browser tells of a mouse that stands still too, when what lies under it changes
    if (e.buttons || held()) return hush();
    const el = e.target.closest('[data-m]'), i = el ? +el.dataset.m : me.parts.findIndex(p => inside(p.q, m.x, m.y)), now = performance.now(), far = Math.hypot(m.x - m.ax, m.y - m.ay) > 5;
    if (m.hand !== i >= 0) { m.hand = i >= 0; box.style.cursor = m.hand ? 'pointer' : ''; }
    if (i !== m.want) { m.want = i; m.since = now; } else if (!far && me.tm) return;
    if (far) { m.ax = m.x; m.ay = m.y; } hush(); if (i !== me.cur) soon(i < 0 ? 650 : Math.max(0, Math.min(150, 420 - (now - m.since))));
  });
  box.addEventListener('mouseleave', e => { if (!slabOn || e.buttons) return; m.want = -1; soon(420); });
  box.addEventListener('mousedown', e => { if (e.target.closest('pre')) hush(); else if (held()) getSelection().removeAllRanges(); });   // a click beside the code takes the selection off; the wait on a card goes on
  box.addEventListener('dblclick', e => { const r = e.target.closest('.sb-row'); if (r) gotoLine(+r.dataset.n); });   // it closes the slab itself
  box.addEventListener('wheel', e => { if (me.cur >= 0 && !e.target.closest('pre')) me.pans[me.cur].lastChild.scrollTop += e.deltaY; }, { passive: true });
  box.addEventListener('scroll', e => { if (me.cur < 0 || me.sc || e.target.parentNode !== me.pans[me.cur]) return; me.sc = requestAnimationFrame(() => { me.sc = 0; if (me.cur >= 0) heat('scroll'); }); }, true);
  box.addEventListener('transitionend', e => { if (e.target.matches('.sb-hot')) slabDraw.drop(e.target); });
  const pocket = () => me.cur >= 0 && pocketPane(me.pans[me.cur], me.parts[me.cur].L, me.parts[me.cur].a + 1, cur.path);   // Alt+A (tools/pocket.js): the code selected in the open part; nothing selected — nothing
  function arrow(k) {                                                                        // up and down along the cards, left and right to the other column, the card on the same height
    const n = me.parts.length, c = +(k === 'ArrowRight'), top = p => p.Q[0][1], y = me.cur >= 0 ? top(me.parts[me.cur]) : 0, col = me.parts.filter(p => p.c === c); hush(); if (!n) return;
    if (k === 'ArrowDown') show((me.cur + 1) % n); else if (k === 'ArrowUp') show(me.cur < 0 ? n - 1 : (me.cur - 1 + n) % n); else if (col.length) show(col.reduce((a, p) => Math.abs(top(p) - y) < Math.abs(top(a) - y) ? p : a).i);
  }

  function around() { wakeRun(); coinRun(); rnSpinRun(); rpTell(); }                         // those under it with a timer or a picture of their own look at slabOn again: the one place, for every way to open and close it

  function on() {
    if (slabOn || !cur || gitOpen || lhOn || !$('cm').hidden) return;                                // git and the commit lie over it: nothing would be seen
    if (dgOn) dgOff(); cmpClose(); if (pk.view === 'over') peekClose();                      // the search over the code is a part of the editor, not a window over it
    slabOn = true; box.hidden = false; box.focus({ preventScroll: true }); document.documentElement.classList.add('sb-open');   // the focus first: a hidden field would drop it on the page
    getSelection().removeAllRanges();                                                        // the page still has its selection in the hidden field: with every change of a style (each frame of a transition) the browser goes through the whole file for a place of it that is seen. The field remembers its own, focus() gives it back
    build(true); around(); addEventListener('resize', sized); document.addEventListener('visibilitychange', wake); wake();
    document.fonts.load('600 20px Manrope', 'aя').then(() => { if (slabOn) slabDraw.heads(me.heads); }).catch(() => {});   // the first time: the right name is moved by its width
  }
  function off() {
    if (!slabOn) return;
    slabOn = false; if (me.raf) cancelAnimationFrame(me.raf); for (const f of [me.sc, me.fl, me.ink]) cancelAnimationFrame(f); clearTimeout(me.rz); hush(); me.raf = me.rz = me.sc = me.fl = me.ink = 0; removeEventListener('resize', sized); document.removeEventListener('visibilitychange', wake);
    const mine = document.activeElement === box || document.activeElement === document.body;
    slabDraw.free(); box.textContent = ''; box.hidden = true; me.text = ''; me.code = null; me.parts = []; me.cards = []; me.heads = []; me.pans = []; me.cur = -1; m.want = -1; m.hand = false; box.style.cursor = ''; box.classList.remove('open', 'over');
    document.documentElement.classList.remove('sb-open'); if (mine && cur) ta.focus({ preventScroll: true });   // after the class: a hidden field takes no focus
    kick(); around();
  }
  // the keys that would act on the hidden file, at a caret nobody sees: taken, and nothing is done. The definition and Live — always; an edit — unless the focus is in
  // a field of a window over it (the browser's own undo reaches the code with the focus on the page too); Tab, Enter, Backspace — while no window lies over it
  function deaf(e, over) {
    const mod = e.metaKey || e.ctrlKey, el = document.activeElement, field = !!el && el !== ta && (/^(INPUT|TEXTAREA|SELECT|IFRAME)$/.test(el.tagName) || el.isContentEditable);
    if (e.key === 'F12' || e.code === 'KeyL' && !e.shiftKey && mod !== e.altKey) return true;
    if (field) return false;
    if (mod && !e.altKey && /^(Key[BDKVXYZ]|Slash)$/.test(e.code)) return true;
    return !over && (/^(Enter|Backspace|Delete)$/.test(e.key) || e.key === 'Tab' && !mod && !e.altKey);
  }
  function key(e) {                                                                          // before the terminal's keys (typing.js); true: taken
    const over = covered(); if (deaf(e, over)) { e.preventDefault(); return true; }
    if (over) return false;
    if (e.key === 'Escape' && !e.isComposing) { e.preventDefault(); off(); return true; }
    if (/^Arrow/.test(e.key) && !e.altKey && !e.metaKey && !e.ctrlKey && !e.shiftKey) { e.preventDefault(); arrow(e.key); return true; }
    return false;
  }
  drawAfter.push(() => { if (!slabOn || !cur) return; const f = faceNow(); if (ta.value !== me.text || f.ff !== me.face.ff || f.fw !== me.face.fw) build(); else if (f.size !== me.face.size) { me.face = f; if (me.cur >= 0) fit('size'); } });   // the file came anew from the disk, another font
  return { on, off, key, wake, pocket, toggle: () => slabOn ? off() : on(), me };
})();
