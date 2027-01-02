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
// the pairs of the mock-up of «камин», only there: the same six, then the family of the headings and of the big numbers, the weight and the spacing of the headings. -.4px takes back the constant .4px of code.css; the step of a line is the same for all
// (--kmhf, --kmhb, --kmhl: css/kamin/*; the captions are Avenir with any pair). "Kamin JetBrains", "Kamin Martian": the same fonts with all the weights, under names of their own, for the themes of before to keep their faces
const AVENIR = '"Avenir Next", Manrope, system-ui, sans-serif';
const PAIRS = [
  ['Avenir', '"Kamin JetBrains", "JetBrains Mono", Menlo, monospace', 300, 1, '-.4px', '', AVENIR, 300, '-.01em'],
  ['Geist', '"Geist Mono", Menlo, monospace', 300, 1, '-.4px', '', 'Geist, system-ui, sans-serif', 200, '-.03em'],
  ['Raleway', '"Fira Code", Menlo, monospace', 300, 1, '-.4px', '', 'Raleway, system-ui, sans-serif', 200, '0'],
  ['Cormorant', '"IBM Plex Mono", Menlo, monospace', 300, 1, '-.4px', '', 'Cormorant, system-ui, sans-serif', 300, '-.01em'],
  ['Unbounded', '"Kamin Martian", "Martian Mono", Menlo, monospace', 300, 9.5 / 11, '-.4px', '', 'Unbounded, system-ui, sans-serif', 200, '-.03em'],
];
// «камин» has a choice of its own, kept by the name: the pairs, then the fonts above (those change the code alone). The themes of before do not see it, and their choice waits for them
const KFONTS = [...PAIRS, ...FONTS];
let fi = 0, kfi = Math.max(0, KFONTS.findIndex(f => f[0] === lsGet('beacon-kfont', ''))); try { fi = slot(localStorage.getItem('beacon-font'), FONTS.length); } catch (e) {}
const fontList = () => SC().kamin ? KFONTS : FONTS, fontAt = () => SC().kamin ? kfi : fi;
function setFont(i) {
  const l = fontList(), k = wrap(i, l.length); if (l === KFONTS) { kfi = k; lsSet('beacon-kfont', l[k][0]); } else { fi = k; lsSet('beacon-font', k); }
  fontPut(); relayout();
}
// the font of this theme on the page, without laying out; also at the way into «камин» and out of it (setTheme)
function fontPut() {
  const l = fontList(), k = fontAt(), pair = !!l[k][6], [name, fam, w, sz, sp, tr] = l[k], st = $('ed').style, rt = document.documentElement.style;
  lineK = pair ? 1.85 / sz : 1.85; document.documentElement.toggleAttribute('data-kpair', pair);   // the faces of the pairs alone have the weights a palette asks for
  ['--kmhf', '--kmhb', '--kmhl'].forEach((p, j) => l === KFONTS ? rt.setProperty(p, (pair ? l[k] : PAIRS[0])[6 + j]) : rt.removeProperty(p));
  st.setProperty('--cf', fam); st.setProperty('--cw', w); st.setProperty('--cs', sz); st.setProperty('--cl', sp); st.setProperty('--ct', tr || 'none'); for (const k of ['--cf', '--cs', '--cl']) $('term').style.setProperty(k, st.getPropertyValue(k).replace(/"\w+ Code", /, ''));
  if (pair) { $('term').style.setProperty('--cf', fam); $('term').style.setProperty('--cl', '0px'); }   // no .4px there
  const [es, ew] = EDGE[name] || [.15, 0], rs = document.documentElement.style; rs.setProperty('--es', es + 'px'); rs.setProperty('--ew', ew + 'px');   // on <html>: the editor, the terminal and the windows with code take them from there
  $('fontBtn').innerHTML = `шрифт ${k + 1}/${l.length} · <b>${name}</b>`;
}
$('fontBtn').addEventListener('click', e => setFont(fontAt() + (e.shiftKey ? -1 : 1)));
// ---- syntax palette and the size of the code, kept between visits (the palette by its number: new ones go to the end) ----
// from SYN_DEEP on the colours are in css/editor/syntax.css, before it in css/editor/code.css
const SYN = ['гравировка', 'гравировка+', 'янтарь и лёд', 'сирень', 'полярное сияние', 'медь и патина', 'полночь и роза', 'мох', 'раскалённый металл'], SYN_DEEP = 3, SIZES = [1, 1.2, 1.4];
// «камин»: the palettes of the mock-up (css/kamin/syntax.css), then the nine above; its choice is kept by the name under a key of its own, as with the fonts
const KSYN = ['огонь', 'тушь', 'угли', 'огонь и дым', 'имена', 'акварель', 'лёд', 'лес', 'ягоды'], KSYNS = [...KSYN, ...SYN];
let synI = 0, szI = 0, ksi = Math.max(0, KSYNS.indexOf(lsGet('beacon-ksyn', ''))); try { synI = slot(localStorage.getItem('beacon-syn'), SYN.length); szI = clampIx(localStorage.getItem('beacon-size'), SIZES.length); } catch (e) {}
const synList = () => SC().kamin ? KSYNS : SYN, synAt = () => SC().kamin ? ksi : synI;
const synOwn = () => SC().kamin && ksi >= KSYN.length ? ksi - KSYN.length : synI;            // the number of the palette of SYN: that of the page; under a palette of the mock-up the one of the themes of before, for the history of the lines
function setSyn(i) {
  const l = synList(), k = wrap(i, l.length); if (l === KSYNS) ksi = k; else synI = k;
  synPut(); if (l === KSYNS) lsSet('beacon-ksyn', l[k]); else lsSet('beacon-syn', k);
}
// the palette of this theme on the page, attributes alone; also at the way into «камин» and out of it (setTheme). data-ksyn: one of the mock-up; data-syn: one of SYN but the first
function synPut() {
  const l = synList(), k = synAt(), mock = l === KSYNS && k < KSYN.length, n = mock ? 0 : synOwn(), root = document.documentElement; if (n) root.dataset.syn = n; else delete root.dataset.syn;
  if (mock) root.dataset.ksyn = l[k]; else delete root.dataset.ksyn;
  synMarks = l === KSYNS; root.classList.toggle('syn-deep', n >= SYN_DEEP);
  $('synBtn').innerHTML = `синтаксис ${k + 1}/${l.length} · <b>${l[k]}</b>`;
}
function setSize(i, quiet) {
  szI = clampIx(i, SIZES.length); $('ed').style.setProperty('--cz', SIZES[szI]); $('szDn').disabled = szI === 0; $('szUp').disabled = szI === SIZES.length - 1;
  lsSet('beacon-size', szI); if (!quiet) relayout();
}
$('synBtn').addEventListener('click', e => setSyn(synAt() + (e.shiftKey ? -1 : 1))); $('szDn').addEventListener('click', () => setSize(szI - 1)); $('szUp').addEventListener('click', () => setSize(szI + 1));
