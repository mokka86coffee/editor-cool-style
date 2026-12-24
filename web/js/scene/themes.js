'use strict';
// ---- themes ----
// a theme with an object of its own lays the stage out anew (the place of the buttons, the bundle, the radar); between the other themes there is nothing to lay out
function setTheme(i) {
  themeI = wrap(i, THEMES.length); const t = THEMES[themeI], st = document.documentElement.style, own = SC().own;
  st.setProperty('--hot', t[1]); st.setProperty('--rh', t[4] + 'deg'); t[6].forEach((c, k) => st.setProperty('--lv' + (k + 1), c)); termPalette(t); glTheme(); if (SC().own !== own) build(); if (still) try { drawFrame(performance.now()); } catch (e) {} lsSet('beacon-theme', themeI);
  $('themeBtn').innerHTML = `тема ${themeI + 1}/${THEMES.length} · <b>${t[0]}</b>`; try { kick(); } catch (e) {}
}
$('themeBtn').addEventListener('click', e => setTheme(themeI + (e.shiftKey ? -1 : 1))); setTheme(themeI);
