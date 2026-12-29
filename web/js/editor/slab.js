'use strict';
// ---- «плита» (D513): the open file as cards of its parts round a glowing slab with its code, Alt+E (typing.js); Esc or Alt+E closes it. A view of its own over
// the page (#sb): the editor under it does not change, and all it covers sleeps — slabOn (stage.js) stops the loops, html.sb-open (slab.css) hides and
// pauses the layers. Closed, it has no frame, timer, listener or canvas. The parts come from slab-split.js, the drawing is slab-draw.js ----
const slab = (() => {
  const box = $('sb'), OVER = ', #oc, #wPos, #uiErr';                                        // with FX_WINDOWS (fx.js): what may lie over it, the keys are theirs then
  const TAG = { 'эффект': '#ff9d8a', 'state': '#a9d99c', 'ref': '#8fd0c8', 'memo': '#9cc3ff', 'функция': '#ffcf8a', 'хук': '#c9a2ff', 'флаг': '#c3cfd6', 'значение': '#c3cfd6', 'выход': '#ff9d8a', 'блок': '#9cc3ff' };
  const me = { raf: 0, rz: 0, builds: 0, text: '', face: null, code: null, parts: [], cards: [], heads: [] };
  const cardsWord = n => n + ' ' + (n % 10 === 1 && n % 100 !== 11 ? 'карточка' : n % 10 > 1 && n % 10 < 5 && (n % 100 < 10 || n % 100 > 20) ? 'карточки' : 'карточек');
  const covered = () => [...document.querySelectorAll(FX_WINDOWS + OVER)].some(e => !e.hidden);
  const faceNow = () => { const s = getComputedStyle(document.documentElement); return { ff: s.getPropertyValue('--code-ff').trim() || 'monospace', fw: s.getPropertyValue('--code-fw').trim() || 400 }; };   // the font of the code from the settings
  const live = () => slabOn && !still && vis && !gitOpen && !document.hidden;
  function slabFrame(now) { me.raf = 0; if (!live()) return; me.raf = requestAnimationFrame(slabFrame); slabDraw.dust(now); }
  function wake() { if (!me.raf && live()) me.raf = requestAnimationFrame(slabFrame); }      // also kick() (stage.js): git closed, back on the screen

  function build() {                                                                         // the file into cards and the slab
    me.builds++; slabDraw.free(); const text = me.text = ta.value, lang = langOf(cur.path), wings = slabSplit(text, base(cur.path)); me.face = faceNow(); me.code = [scan(text, lang).states, lang];
    box.innerHTML = '<canvas class="sb-all"></canvas><canvas class="sb-slab"></canvas><canvas class="sb-all"></canvas>'
      + wings.map((w, c) => w.parts.length ? `<div class="sb-wing" data-c="${c}">${esc(w.name)}<small>${esc(w.small)}${/^продолжение/.test(w.small) ? '' : ', ' + cardsWord(w.parts.length)}</small></div>` : '').join('')
      + wings.flatMap(w => w.parts).map(p => `<div class="sb-card">${p.tag && p.tag !== 'return' ? `<s style="--sb-kc:${TAG[p.tag] || ''}">${esc(p.tag)}</s>` : ''}<b>${esc(p.name)}</b><i>${esc(p.sig)}</i><u>${p.b - p.a + 1}</u></div>`).join('')
      + '<canvas class="sb-all"></canvas>';
    const [bk, sl, idle, lv] = box.querySelectorAll('canvas'); me.cards = [...box.querySelectorAll('.sb-card')]; me.heads = [...box.querySelectorAll('.sb-wing')];
    me.parts = slabDraw.set(wings, text.split('\n'), { bk, slab: sl, idle, live: lv }); place();
  }
  function place() { slabDraw.lay(box.clientWidth, box.clientHeight, me.cards); slabDraw.heads(me.heads); slabDraw.base(me.face, ...me.code); }
  function sized() { clearTimeout(me.rz); me.rz = setTimeout(() => { me.rz = 0; if (slabOn) place(); }, 120); }   // while the window is dragged CSS stretches the canvases
  function around() { wakeRun(); coinRun(); rnSpinRun(); rpTell(); }                         // those under it with a timer or a picture of their own look at slabOn again: the one place, for every way to open and close it

  function on() {
    if (slabOn || !cur || gitOpen || !$('cm').hidden) return;                                // git and the commit lie over it: nothing would be seen
    if (dgOn) dgOff(); cmpClose(); if (pk.view === 'over') peekClose();                      // the search over the code is a part of the editor, not a window over it
    slabOn = true; box.hidden = false; box.focus({ preventScroll: true }); document.documentElement.classList.add('sb-open');   // the focus first: a hidden field would drop it on the page
    build(); around(); addEventListener('resize', sized); document.addEventListener('visibilitychange', wake); wake();
    document.fonts.load('600 20px Manrope', 'aя').then(() => { if (slabOn) slabDraw.heads(me.heads); }).catch(() => {});   // the first time: the right name is moved by its width
  }
  function off() {
    if (!slabOn) return;
    slabOn = false; if (me.raf) cancelAnimationFrame(me.raf); clearTimeout(me.rz); me.raf = me.rz = 0; removeEventListener('resize', sized); document.removeEventListener('visibilitychange', wake);
    const mine = document.activeElement === box || document.activeElement === document.body;
    slabDraw.free(); box.textContent = ''; box.hidden = true; me.text = ''; me.code = null; me.parts = []; me.cards = []; me.heads = [];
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
    if (e.altKey && !e.metaKey && !e.ctrlKey && !e.shiftKey && e.code === 'KeyA') { e.preventDefault(); return true; }   // the pocket would take the line of the caret, which is not seen
    return false;
  }
  drawAfter.push(() => { if (!slabOn || !cur) return; const f = faceNow(); if (ta.value !== me.text || f.ff !== me.face.ff || f.fw !== me.face.fw) build(); });   // the file came anew from the disk, another font
  return { on, off, key, wake, toggle: () => slabOn ? off() : on(), me };
})();
