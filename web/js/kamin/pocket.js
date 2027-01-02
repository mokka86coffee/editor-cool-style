'use strict';
// ---- the pocket in «камин»: a look for js/tools/pocket.js (KM_POCKET), «прорезь»: a card lies in a hollow of the sheet, with a thin orange slit at its left edge. What is in the pocket, the keys, the mouse, the saving,
// the dragged place are pocket.js. Here: how a card is built, where the column stands (left of the plate and of the gauges) and how the cards move.
// The elements live from change to change (keep), so that the pin grows, the column closes up and a new card comes in by css transitions alone (css/kamin/pocket.css); a place is a translate in whole px, else the
// letters are blurred. A card thrown away is out of the pocket at once: the others go up while it fades. At rest there is no frame, no timer, no animation. Loaded after err.js (kmPl) ----
const KM_POCKET = {
  on: () => kmOn(), keep: true, tear: true, make: kmPocketMake, mark: kmPocketMark,
  seat: () => ({ right: innerWidth - 262, top: 130, bottom: innerHeight - 60, gap: 21, side: 21, left: 12 }),
  put(el, x, y) { const at = `translate(${Math.round(x)}px, ${Math.round(y)}px)`; if (el.kmAt !== at) el.style.transform = el.kmAt = at; },
  show() { pocketEl.hidden = false; pocketEl.classList.add('kpk'); pocketEl.classList.toggle('off', !pocket.on); return true; },   // put away it fades, so it is not hidden; the column is kept in order there too
  seated(now) {                                                                            // a new card (.now from make), or all of them, are at their places with no way to them: the styles are counted before the transitions come back
    if (now) pocketEl.classList.add('now'); const l = [...pocketEl.querySelectorAll('.now')]; if (!now && !l.length) return;
    void pocketEl.offsetWidth; pocketEl.classList.remove('now'); for (const e of l) e.classList.remove('now');
  },
  drop(c, done) { const el = c.el; c.el = null; if (el) { if (still) el.remove(); else { el.classList.add('gone'); setTimeout(() => el.remove(), 250); } } done(); },
  clear() { pocketEl.classList.remove('kpk', 'off'); },
};
function kmPocketMake(c, i) {
  const el = document.createElement('div'), cut = c.path.lastIndexOf('/') + 1, n = c.code.split('\n').length, q = s => el.querySelector(s);
  el.className = 'kpc now' + (c === pocket.fresh ? ' in' : '');                            // fixed markup; the text of the card goes in as text or through the highlighter
  el.innerHTML = '<svg class="kps" viewBox="0 0 12 100" preserveAspectRatio="none" aria-hidden="true"><path class="d" d="M0 0Q13 50 0 100Z"/><path d="M0 2Q10 50 0 98Z"/></svg>'
    + '<div class="kpt" title="2×клик к месту · Alt+клик выбросить"><div class="kph"><em></em><b></b><u></u><button type="button"><svg viewBox="0 0 20 20" aria-hidden="true"><circle class="kp0" cx="10" cy="10" r="4.6"/><circle class="kp1" cx="10" cy="10" r="4.8"/></svg></button></div>'
    + '<div class="kpw"><bdi dir="ltr"><span></span><b></b><i></i></bdi></div></div><pre></pre>';
  q('.kph b').textContent = pocketTitle(c); q('u').textContent = n + ' ' + kmPl(n, ['строка', 'строки', 'строк']);
  q('.kpw span').textContent = c.path.slice(0, cut); q('.kpw b').textContent = c.path.slice(cut); q('.kpw i').textContent = c.line; q('.kpw').title = 'Перейти к месту, откуда кусок';
  q('pre').innerHTML = pocketHl(c); c.el = el; kmPocketMark(c, i); return { el, top: q('.kpt'), pin: q('button') };
}
function kmPocketMark(c, i) {                                                                  // the number and the pin; nothing is written when it is the same
  const el = c.el, em = el.querySelector('em'), b = el.querySelector('button'), on = String(!!c.pin); if (em.textContent !== String(i + 1)) em.textContent = i + 1;
  if (b.getAttribute('aria-pressed') === on) return; b.setAttribute('aria-pressed', on); el.classList.toggle('pin', !!c.pin); b.title = c.pin ? 'Открепить' : 'Закрепить: карточка будет во всех проектах';
}
// after each draw(): into «камин» or out of it, over the whole window, a narrow one — the other look; another face or size of the code — the cards are of other sizes
let kmPocketFace = 0;
drawAfter.push(() => { if (pocketLookNow() !== pocketLook) pocketPaint(); const f = CHW * 1e3 + LH; if (f !== kmPocketFace) { kmPocketFace = f; if (pocketLook === KM_POCKET) pocketLayout(true); } });
pocketLooks.push(KM_POCKET);
