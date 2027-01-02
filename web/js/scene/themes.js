'use strict';
// ---- themes ----
// a theme with an object of its own lays the stage out anew (the place of the buttons, the bundle, the radar); between the other themes there is nothing to lay out
function setTheme(i) {
  themeI = wrap(i, THEMES.length); const t = THEMES[themeI], st = document.documentElement.style, own = SC();
  st.setProperty('--hot', t[1]); st.setProperty('--rh', t[4] + 'deg'); t[6].forEach((c, k) => st.setProperty('--lv' + (k + 1), c)); [t[8][0], ...t[9]].forEach((c, k) => st.setProperty('--full' + k, `rgb(${c})`)); termPalette(t); glTheme(); if (SC() !== own) { synPut(); if (!SC().kamin === !own.kamin) build(); else rowsKeep(() => { fontPut(); build(); }); }   // the code of «камин» is of another size (kamin.css) and font (looks.js)
  if (still) try { drawFrame(performance.now()); } catch (e) {} lsSet('beacon-theme', t[0]);
  $('themeBtn').innerHTML = `тема ${themeI + 1}/${THEMES.length} · <b>${SC().title || t[0]}</b>`; if (SC().rest && typeof ocFresh === 'function') ocFresh(); try { kick(); } catch (e) {}
}
const themeTone = () => THEMES[themeI][document.documentElement.classList.contains('edfull') ? 8 : 7];   // the whole-window code has a ground of its own (code.css)
$('themeBtn').addEventListener('click', e => { const was = SC().kamin; setTheme(themeI + (e.shiftKey ? -1 : 1)); if (SC().kamin && !was) kmSetFrom(); });   // kmSetFrom: the settings of «камин» in the place of the menu (set.js)
setTheme(themeI);
