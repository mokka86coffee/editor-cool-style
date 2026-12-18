'use strict';
/* ---------- the shared error window (Live-запуск, Ш0/Ш1): a light dim over the page, a small reddish plate in the middle ----------
   uiErr(text, opts) shows it (one per page: a second call replaces the text; the text goes in as text, never as html);
   a click beside the plate or Esc closes it (a click on the plate does not: its text can be selected and copied) and gives the focus back to the code. opts.title — the small caption above (default «live»).
   Not called anywhere yet. Markup is made here, on first use, so index.html carries none of it. */
let uiErrEl = null;
function uiErr(text, opts) {
  if (!uiErrEl) {
    uiErrEl = document.createElement('div'); uiErrEl.id = 'uiErr'; uiErrEl.hidden = true;
    uiErrEl.innerHTML = '<div class="ue-box" role="alertdialog" aria-live="assertive"><div class="ue-cap"><b></b><span></span></div><p class="ue-text"></p></div>';
    uiErrEl.addEventListener('mousedown', e => { if (e.target.closest('.ue-box')) return; e.preventDefault(); uiErrClose(); });   // the plate keeps its text selectable
    document.body.appendChild(uiErrEl);
  }
  uiErrEl.querySelector('.ue-cap span').textContent = (opts && opts.title) || 'live';
  uiErrEl.querySelector('.ue-text').textContent = String(text == null ? '' : text);
  if (uiErrEl.hidden) { uiErrEl.hidden = false; uiErrEl.offsetWidth; }                    // a fresh appearance each time it opens, none on a replaced text
}
function uiErrClose() {
  if (!uiErrEl || uiErrEl.hidden) return false;
  uiErrEl.hidden = true; ta.focus(); return true;
}
// Esc closes the window first and goes no further (no other window closes on the same press); no new key
addEventListener('keydown', e => { if (e.key === 'Escape' && !e.altKey && !e.isComposing && uiErrClose()) e.stopImmediatePropagation(); }, true);
