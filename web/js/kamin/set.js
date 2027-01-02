'use strict';
// ---- the settings of «камин» (#kmSet): a list on the sheet at the left in the place of the menu #side. Every setting of the editor with all its choices at once; a click turns one on at once ----
// KM_SETS describes the sections: n the name; o the choices, in groups, each from a new line; at() the number of the one that is on, through all the groups; go(k) turns one on; see() is the section there; more() a word after the choices.
// The state, the keys of the storage and what is done are those of the menu: go calls its functions. The list is made once, at the first opening; a click changes the marks alone, so the scroll stays.
// Changed from outside (a key, the end of the focus, another file for live): the function repaints its row of #side, which is watched while the list is open. Closed: no observer, nothing runs.
// Opened and closed by KMF.set (fly.js); kmSetAside, from kmSync: a window came to its place. Loaded before fly.js, for kmSync is called as soon as that file is read ----
const kmList = $('kmSet'), kmSt = { on: false, eye: null };
const KM_THEMES = [true, false].flatMap(own => THEMES.map((t, i) => i).filter(i => !!(SCENES[THEMES[i][5]] || SC_NONE).kamin === own));   // the numbers of the themes in the order of the list: the two of «камин» first
const KM_LEAF = { 'огонь': [['#b84400', '#1d2022', '#73797e'], ['#ff9147', '#e4e6e8', '#969ca1']] };   // the leaves of a palette, light and dark: a keyword, the name of a function, a string
const kmFlip = (n, is, go) => ({ n, o: [['нет', 'есть']], at: () => is() ? 1 : 0, go });
const KM_SETS = [
  { n: 'тема', o: [KM_THEMES.filter(i => SCENES[THEMES[i][5]]?.kamin).map(i => SCENES[THEMES[i][5]].title), KM_THEMES.filter(i => !SCENES[THEMES[i][5]]?.kamin).map(i => THEMES[i][0])], at: () => KM_THEMES.indexOf(themeI), go: kmSetTheme },
  { n: 'шрифт', o: [[/* the pairs of the mock-up: the next step */], FONTS.map(f => f[0])], at: () => fi, go: i => rowsKeep(() => setFont(i)) },
  { n: 'синтаксис', o: [['огонь']], leaf: true, at: () => 0, go() {} },                        // the only one «камин» can show by now (synPut, looks.js)
  { n: 'размер кода', o: [['мелкий', 'средний', 'крупный']], at: () => szI, go: i => setSize(i) },
  { n: 'подсветка функции', o: [['нет', 'рамка', 'тень']], at: () => RAIL.on, go: i => railSet(i) },
  kmFlip('миникарта', () => mmap.on, () => mapToggle()),
  kmFlip('карман', () => pocket.on, () => pocketToggle()),
  { n: 'эффекты', o: [['всё', 'только искры', 'нет']], at: () => still ? 2 : fx.mode, go: i => fxSet(i) },
  { n: 'заставка', o: [['1 минута', '8 минут', '15 минут']], at: () => FX_IDLES.indexOf(fx.idle), go: i => fxIdleSet(FX_IDLES[i]), see: () => !!fxIdleBtn.textContent },
  kmFlip('звук кода', () => sndOn, () => sndToggle()),
  kmFlip('формат при сохранении', () => fmtOn, () => fmtToggle()),
  kmFlip('live', () => cur && cur.lv && cur.lv.on, () => liveToggle()),
  { n: 'фокус', o: [['нет', '25 минут']], at: () => pomo ? 1 : 0, go: () => pomoToggle(), more: () => pomo ? $('pomoBtn').textContent.replace('фокус ', '') : '' },
];
// a theme of before takes the list away with «камин» (kmSetDrop); the menu opens in its place, to go on through the themes
function kmSetTheme(k) { setTheme(KM_THEMES[k]); if (!SC().kamin) { sideOpen(); sideLeave(); } }
// the other way, from the row «тема» of the menu: «камин» has come by a click in it, whose rows are not there any more. Under a window of this place the menu was not seen: it stays
function kmSetFrom() { if (!kmOn() || !kmHtml.classList.contains('side-open')) return; clearTimeout(sideT); sideShut(); if (!kmSetTaken() && !kmHtml.classList.contains('dg-show')) kmGo('set'); }
const kmSetTaken = () => oc.on || !$('cm').hidden || !$('peek').hidden || RP.shown || !!kmEd.o;

function kmSetMake() {
  const el = (t, c, s) => { const e = document.createElement(t); if (c) e.className = c; if (s) e.textContent = s; return e; };
  kmList.append(el('h1', '', 'Настройки')); kmList.setAttribute('aria-label', 'Настройки');
  KM_SETS.forEach((s, j) => {
    s.box = el('div', 'sec'); s.box.append(el('div', 'grp', s.n)); s.b = []; s.was = -1;
    for (const g of s.o.filter(g => g.length)) {
      if (s.b.length && !s.leaf) s.box.append(el('br'));
      for (const t of g) {
        const b = el('button', s.leaf ? 'ck sx' : 'ck', t); b.type = 'button'; b.dataset.s = j; b.dataset.k = s.b.length; b.setAttribute('aria-pressed', 'false'); s.b.push(b); s.box.append(b);
        if (s.leaf) b.insertAdjacentHTML('afterbegin', '<svg width="44" height="10" viewBox="0 -5 44 10" aria-hidden="true">' + [0, 1, 2].map(n => `<path style="--l:${KM_LEAF[t][0][n]};--d:${KM_LEAF[t][1][n]}" d="M${n * 15} 0q6.5 -5 13 0q-6.5 5 -13 0Z"/>`).join('') + '</svg>');
      }
    }
    if (s.more) s.box.append(s.m = el('span', 'mo'));
    kmList.append(s.box);
  });
  kmList.addEventListener('mousedown', e => e.preventDefault());                              // the caret stays in the code
  kmList.addEventListener('click', e => { const b = e.target.closest('button'); if (!b) return; const s = KM_SETS[b.dataset.s], k = +b.dataset.k; if (s.at() !== k) s.go(k); if (kmSt.on) kmSetMark(); });
  kmSt.eye = new MutationObserver(kmSetMark); kmList.hidden = false; void kmList.offsetWidth;   // laid out once, for the first opening to have its transition
}
function kmSetMark() {
  for (const s of KM_SETS) {
    const k = s.at(); if (k !== s.was) { s.b.forEach((b, i) => { b.classList.toggle('y', i === k); b.setAttribute('aria-pressed', i === k); }); s.was = k; }
    if (s.see) s.box.hidden = !s.see(); if (s.more && s.m.textContent !== s.more()) s.m.textContent = s.more();
  }
}
// 360 ms: the butterfly goes to the corner first; 200: it is there already, for another window of this place
function kmSetOpen() {
  if (kmSt.on || !kmOn()) return; if (!kmSt.eye) kmSetMake();
  kmList.style.setProperty('--wait', kmHtml.classList.contains('km-cor') ? '200ms' : '360ms'); kmSt.on = true; kmSetMark(); kmList.classList.add('on');
  for (const e of $('side').children) if (e.id !== 'tabs') kmSt.eye.observe(e, { attributes: true, attributeFilter: ['class', 'disabled'], childList: true, characterData: true, subtree: true });
  kmSync();
}
function kmSetDrop() { if (!kmSt.on) return; kmSt.on = false; kmSt.eye.disconnect(); kmList.classList.remove('on'); if (kmList.contains(document.activeElement)) ta.focus({ preventScroll: true }); }
function kmSetShut() { kmSetDrop(); kmSync(); }
function kmSetAside() { if (kmSt.on && (!kmOn() || kmSetTaken())) kmSetDrop(); }
