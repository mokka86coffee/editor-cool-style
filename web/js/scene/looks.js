'use strict';
// ---- font try-out: click the caption in the top bar to walk through the candidates ----
// name, family, weight, size, spacing, case. The weight is one the font has a face for: with another the code would look the same, and its brackets (one step
// heavier, code.css) would jump to a bold ("SF Mono", where it is not installed, is Menlo in Chrome: 400 and 700 only).
// "JetBrains Code", "Martian Code" and "DM Code" are faces of the same fonts under names of the code's own: the page's text and the terminal stay on the light ones
const FONTS = [
  ['SF Mono', '"SF Mono", ui-monospace, Menlo, monospace', 400, 1, '.1em'],
  ['Martian Mono', '"Martian Code", "Martian Mono", monospace', 400, .9, '.06em'],
  ['Share Tech Mono', '"Share Tech Mono", monospace', 400, 1.12, '.14em'],
  ['IBM Plex Mono', '"IBM Plex Mono", monospace', 300, 1.02, '.09em'],
  ['Azeret Mono', '"Azeret Mono", monospace', 300, .98, '.08em'],
  ['DM Mono', '"DM Code", "DM Mono", monospace', 400, 1.04, '.1em'],
  ['Space Mono', '"Space Mono", monospace', 400, .98, '.07em'],
  ['JetBrains тонкий', '"JetBrains Code", "JetBrains Mono", monospace', 300, 1.02, '.12em'],
  ['JetBrains капитель', '"JetBrains Code", "JetBrains Mono", monospace', 400, .86, '.24em', 'uppercase'],
  ['Major Mono', '"Major Mono Display", monospace', 400, 1, '.12em'],
];
// on a light scene on a Mac the thin faces are brought near the second font, the measure, and stay a little under it: the letter's own colour aside and a stroke round it, px (own.css). The others: .15 and none
const EDGE = { 'IBM Plex Mono': [.3, .33], 'Azeret Mono': [.15, .22], 'DM Mono': [.15, .18], 'Space Mono': [.15, .32], 'JetBrains тонкий': [.15, .34], 'JetBrains капитель': [.15, .38], 'Major Mono': [.45, .25] };
let fi = 0; try { fi = slot(localStorage.getItem('beacon-font'), FONTS.length); } catch (e) {}
function setFont(i) {
  fi = wrap(i, FONTS.length); const [name, fam, w, sz, sp, tr] = FONTS[fi], st = $('ed').style;
  st.setProperty('--cf', fam); st.setProperty('--cw', w); st.setProperty('--cs', sz); st.setProperty('--cl', sp); st.setProperty('--ct', tr || 'none'); for (const k of ['--cf', '--cs', '--cl']) $('term').style.setProperty(k, st.getPropertyValue(k).replace(/"\w+ Code", /, ''));
  const [es, ew] = EDGE[name] || [.15, 0], rs = document.documentElement.style; rs.setProperty('--es', es + 'px'); rs.setProperty('--ew', ew + 'px');   // on <html>: the editor, the terminal and the windows with code take them from there
  $('fontBtn').innerHTML = `шрифт ${fi + 1}/${FONTS.length} · <b>${name}</b>`;
  lsSet('beacon-font', fi);
  relayout();
}
$('fontBtn').addEventListener('click', e => setFont(fi + (e.shiftKey ? -1 : 1)));
// ---- syntax palette and the size of the code, kept between visits (the palette by its number: new ones go to the end) ----
// from SYN_DEEP on the colours are in css/editor/syntax.css, before it in css/editor/code.css
const SYN = ['гравировка', 'гравировка+', 'янтарь и лёд', 'сирень', 'полярное сияние', 'медь и патина', 'полночь и роза', 'мох', 'раскалённый металл'], SYN_DEEP = 3, SIZES = [1, 1.2, 1.4];
let synI = 0, szI = 0; try { synI = slot(localStorage.getItem('beacon-syn'), SYN.length); szI = clampIx(localStorage.getItem('beacon-size'), SIZES.length); } catch (e) {}
function setSyn(i) {
  synI = wrap(i, SYN.length); synPut(); lsSet('beacon-syn', synI);
}
// the chosen palette on the page; also at a change of the theme (setTheme): «камин» has its own colours of the code, «огонь» (kamin.css), and the choice only waits there
function synPut() {
  const kam = !!SC().kamin, n = kam ? 0 : synI, root = document.documentElement; if (n) root.dataset.syn = n; else delete root.dataset.syn;
  hlDeep = n >= SYN_DEEP; root.classList.toggle('syn-deep', hlDeep);
  $('synBtn').innerHTML = kam ? 'синтаксис · <b>огонь</b>' : `синтаксис ${synI + 1}/${SYN.length} · <b>${SYN[synI]}</b>`;
}
function setSize(i, quiet) {
  szI = clampIx(i, SIZES.length); $('ed').style.setProperty('--cz', SIZES[szI]); $('szDn').disabled = szI === 0; $('szUp').disabled = szI === SIZES.length - 1;
  lsSet('beacon-size', szI); if (!quiet) relayout();
}
$('synBtn').addEventListener('click', e => SC().kamin || setSyn(synI + (e.shiftKey ? -1 : 1))); $('szDn').addEventListener('click', () => setSize(szI - 1)); $('szUp').addEventListener('click', () => setSize(szI + 1));
