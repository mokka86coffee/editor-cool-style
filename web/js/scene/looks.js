'use strict';
// ---- font try-out: click the caption in the top bar (or Alt+F) to walk through the candidates ----
const FONTS = [
  ['SF Mono', '"SF Mono", ui-monospace, Menlo, monospace', 400, 1, '.1em'],
  ['Martian Mono', '"Martian Mono", monospace', 300, .9, '.06em'],
  ['Share Tech Mono', '"Share Tech Mono", monospace', 400, 1.12, '.14em'],
  ['IBM Plex Mono', '"IBM Plex Mono", monospace', 300, 1.02, '.09em'],
  ['Azeret Mono', '"Azeret Mono", monospace', 300, .98, '.08em'],
  ['DM Mono', '"DM Mono", monospace', 300, 1.04, '.1em'],
  ['Space Mono', '"Space Mono", monospace', 400, .98, '.07em'],
  ['JetBrains тонкий', '"JetBrains Mono", monospace', 200, 1.02, '.12em'],
  ['JetBrains капитель', '"JetBrains Mono", monospace', 300, .86, '.24em', 'uppercase'],
  ['Major Mono', '"Major Mono Display", monospace', 400, 1, '.12em'],
];
let fi = 0; try { fi = slot(localStorage.getItem('beacon-font'), FONTS.length); } catch (e) {}
function setFont(i) {
  fi = wrap(i, FONTS.length); const [name, fam, w, sz, sp, tr] = FONTS[fi], st = $('ed').style;
  st.setProperty('--cf', fam); st.setProperty('--cw', w); st.setProperty('--cs', sz); st.setProperty('--cl', sp); st.setProperty('--ct', tr || 'none'); for (const k of ['--cf', '--cs', '--cl']) $('term').style.setProperty(k, st.getPropertyValue(k));
  $('fontBtn').innerHTML = `шрифт ${fi + 1}/${FONTS.length} · <b>${name}</b>`;
  try { localStorage.setItem('beacon-font', fi); } catch (e) {}
  relayout();
}
$('fontBtn').addEventListener('click', e => setFont(fi + (e.shiftKey ? -1 : 1)));
// ---- syntax palette and the size of the code: three of each, kept between visits ----
const SYN = ['гравировка', 'гравировка+', 'янтарь и лёд'], SIZES = [1, 1.2, 1.4];
let synI = 0, szI = 0; try { synI = slot(localStorage.getItem('beacon-syn'), SYN.length); szI = clampIx(localStorage.getItem('beacon-size'), SIZES.length); } catch (e) {}
function setSyn(i) {
  synI = wrap(i, SYN.length); if (synI) document.documentElement.dataset.syn = synI; else delete document.documentElement.dataset.syn;
  $('synBtn').innerHTML = `синтаксис ${synI + 1}/${SYN.length} · <b>${SYN[synI]}</b>`; try { localStorage.setItem('beacon-syn', synI); } catch (e) {}
}
function setSize(i, quiet) {
  szI = clampIx(i, SIZES.length); $('ed').style.setProperty('--cz', SIZES[szI]); $('szDn').disabled = szI === 0; $('szUp').disabled = szI === SIZES.length - 1;
  try { localStorage.setItem('beacon-size', szI); } catch (e) {} if (!quiet) relayout();
}
$('synBtn').addEventListener('click', e => setSyn(synI + (e.shiftKey ? -1 : 1))); $('szDn').addEventListener('click', () => setSize(szI - 1)); $('szUp').addEventListener('click', () => setSize(szI + 1));
