'use strict';
// ---- the pictures of a scene (web/img/<theme>/<name>.webp, served at /img/): loaded when its theme is on, let go when it is left. «закат» asks for its own, by the field pics of its description (ownFit, own.js); «штукатурка» will ----
// The answers of /img/ are kept by the browser for a year: a changed picture gets another name.
// zakat/soft is what is behind the frosted glass, already blurred: the scene of the mock-up from -3 to 2.5 radii of the ring across and from 2.5 above its middle to 2.5 below
const PICS = { zakat: ['in1', 'in2', 'out', 'town', 'soft'], shtukaturka: ['ground', 'wall', 'lamp'] };
let picsOf = '', picsGot = null;
// the pictures of the theme by name, or null while they are not here (or did not come: then the scene stays plain paper till the theme is chosen again); '' lets them go
function picsFor(theme) { if (theme !== picsOf) picsLoad(theme); return picsGot; }
async function picsLoad(theme) {
  picsOf = theme; picsGot = null; if (!theme) return;
  try {
    const got = await Promise.all(PICS[theme].map(async n => { const i = new Image(); i.src = 'img/' + theme + '/' + n + '.webp'; await i.decode(); return [n, i]; }));
    if (picsOf !== theme) return;                                              // another theme meanwhile
    picsGot = Object.fromEntries(got);
  } catch { return; }
  build(); if (still) drawFrame(performance.now()); else kick();
}
