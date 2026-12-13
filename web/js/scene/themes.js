'use strict';
// ---- themes ----
function setTheme(i) {
  themeI = wrap(i, THEMES.length); const t = THEMES[themeI], st = document.documentElement.style;
  st.setProperty('--hot', t[1]); st.setProperty('--rh', t[4] + 'deg'); glTheme(); if (still) try { drawFrame(performance.now()); } catch (e) {} lsSet('beacon-theme', themeI);
  $('themeBtn').innerHTML = `тема ${themeI + 1}/${THEMES.length} · <b>${t[0]}</b>`; try { kick(); } catch (e) {}
}
$('themeBtn').addEventListener('click', e => setTheme(themeI + (e.shiftKey ? -1 : 1))); setTheme(themeI);
