'use strict';
// ---- themes ----
// a theme with an object of its own lays the stage out anew (the place of the buttons, the bundle, the radar); between the other themes there is nothing to lay out
function setTheme(i) {
  themeI = wrap(i, THEMES.length); const t = THEMES[themeI], st = document.documentElement.style, own = SC();
  st.setProperty('--hot', t[1]); st.setProperty('--rh', t[4] + 'deg'); t[6].forEach((c, k) => st.setProperty('--lv' + (k + 1), c)); termPalette(t); glTheme(); if (SC() !== own) build(); if (still) try { drawFrame(performance.now()); } catch (e) {} lsSet('beacon-theme', themeI);
  $('themeBtn').innerHTML = `тема ${themeI + 1}/${THEMES.length} · <b>${t[0]}</b>`; try { kick(); } catch (e) {}
}
const TONE_FULL = [[5, 8, 13], [8, 15, 24], [5, 8, 13]], themeTone = () => document.documentElement.classList.contains('edfull') ? TONE_FULL : THEMES[themeI][7];   // the whole-window code has a ground of its own (code.css)
$('themeBtn').addEventListener('click', e => setTheme(themeI + (e.shiftKey ? -1 : 1))); setTheme(themeI);
