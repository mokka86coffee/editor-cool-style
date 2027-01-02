'use strict';
// ---- the errors in «камин»: a view for diag-show.js (KM_ERR) and the count of them, #kmErr, in the place of the ring #dgDot. What is an error, when its window opens and goes is diag.js and diag-show.js; the lens under the word is css alone (err.css) ----
// Of the view the window of one error is its own: the card of the mock-up, 8 px under the row, its text begins where the word does, no oval, the code of the error at the end. The show of all of them is the disc with the list (err-disc.js).
// html.km-view is the one mark of the new view for the css: «камин», not over the whole window, not a narrow one (kmOn). #dgDot is hidden under it, yet alive: the show flies out of its place.
// html.km-ern: there is something to count, #strip stands further to the right (err.css).
// #kmErr: a button for each kind and how many are off the screen, by dgList, so what an edit has taken away is not counted. Written only when it is another text. No layout is read, no frame, no timer. Loaded after diag-show.js ----
const KM_ERR = { ...DG_LOOK, on: () => kmOn(), gap: () => LH / 2 + 8, side: 21, wide: 440, code: true, cls: ' kmc', round: false, green: false };
dgViews.push(KM_ERR);
const kmEr = { on: false, by: null, edit: 0, n: 0, far: '', only: '', lit: '' };            // by, edit: the answers counted; n: how many there are; far: the text written; only: the kind whose show is open by its button; lit: the kinds whose button is lit
const KM_ERN = { error: ['ошибка', 'ошибки', 'ошибок'], warn: ['предупреждение', 'предупреждения', 'предупреждений'] };
const kmErr = document.createElement('div'); kmErr.id = 'kmErr'; kmErr.hidden = true;
kmErr.innerHTML = Object.keys(KM_ERN).map(v => `<button type="button" tabindex="-1" data-v="${v}"><b></b> <span></span></button>`).join('') + '<u></u>'; $('ed').appendChild(kmErr);
new ResizeObserver(([e]) => $('strip').style.setProperty('--kew', e.contentRect.width + 'px')).observe(kmErr);   // how wide it is now, for the button after it under the terminal (task.css); before that of path.js, which reads the place of that button
const kmPl = (n, w) => w[n % 10 === 1 && n % 100 !== 11 ? 0 : n % 10 > 1 && n % 10 < 5 && (n % 100 < 12 || n % 100 > 14) ? 1 : 2];   // 1 ошибка, 2 ошибки, 5 ошибок
function kmErrSync() {                                                                     // after each draw(), after dgDotSync, which has chosen the view
  const on = dgView === KM_ERR; if (on !== kmEr.on) { const c = document.documentElement.classList; c.toggle('km-view', kmEr.on = on); if (!on) { kmEr.by = null; kmEr.edit = 0; kmEr.n = 0; kmErr.hidden = true; c.remove('km-ern'); } } if (!on) return;
  const dg = cur && cur.dg, by = dg ? dg.by : null, edit = dg ? dg.edit : -1, list = by ? dgList(dg) : [];
  if (by !== kmEr.by || edit !== kmEr.edit) {
    kmEr.by = by; kmEr.edit = edit; kmEr.n = list.length; kmErr.hidden = !list.length; document.documentElement.classList.toggle('km-ern', !!list.length);
    for (const b of kmErr.querySelectorAll('button')) { const v = b.dataset.v, n = list.filter(m => dgSev(m) === v).length; b.hidden = !n; if (n) { b.firstChild.textContent = n; b.lastChild.textContent = kmPl(n, KM_ERN[v]); } }
  }
  if (kmEr.n) kmErFar(list);
}
const kmErFind = (list, no) => { let a = 0, b = list.length; while (a < b) { const k = (a + b) >> 1; if (no(rowOf(list[k].line - 1))) b = k; else a = k + 1; } return a; };   // the first of a list by lines whose row answers no
function kmErFar(list) {                                                                   // the middle of the row less than 20 px under the top of the field is above, less than 50 over its bottom — below; the list goes by lines
  let far = '';
  if (!(dgOn && dgOn.items)) {
    const row = y => (drawRaw - edPad + y) / LH - .5;
    const r0 = row(20), r1 = row(drawView - 50), up = kmErFind(list, r => r >= r0), down = list.length - kmErFind(list, r => r > r1);
    far = [up && `${up} выше`, down && `${down} ниже`].filter(Boolean).join(', ');
  }
  if (far !== kmEr.far) kmErr.lastChild.textContent = kmEr.far = far;
}
function kmErTell() {                                                                      // a picture of the errors has come or gone: the button of an open show is lit
  const open = !!(dgOn && dgOn.items); if (!open) kmEr.only = ''; const lit = open ? kmEr.only || 'all' : ''; if (lit === kmEr.lit) return; kmEr.lit = lit;
  for (const b of kmErr.querySelectorAll('button')) b.classList.toggle('y', lit === 'all' || lit === b.dataset.v);
  if (kmEr.on && kmEr.n) kmErFar(dgList(cur && cur.dg));
}
kmErr.addEventListener('mousedown', e => e.preventDefault());                              // the focus stays in the code
kmErr.addEventListener('click', e => {                                                     // the show of this kind alone; the same button again closes it
  const b = e.target.closest('button'), v = b && b.dataset.v; if (!v) return; if (kmEr.lit === v) return dgOff();
  kmEdRoom(); kmEr.only = v; dgShowAll(dgList(cur && cur.dg).filter(m => dgSev(m) === v));
});
dgAfter.push(kmErTell); drawAfter.push(kmErrSync);
