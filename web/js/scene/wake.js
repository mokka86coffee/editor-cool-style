'use strict';
// ---- wake: one long line of green glyphs that never stops changing; now and then it settles into a phrase, holds it, and goes back to noise ----
const WAKE = ['wake up', 'you are here', 'you are now'];
const WAKE_EVERY = [12, 18];                                                               // seconds between phrases. A test pace for now; [600, 900] is once in 10–15 minutes
const WAKE_LEN = 26, WAKE_G = 'ｱｲｳｴｵｶｷｸｹｺｻｼｽｾｿﾀﾁﾂﾃﾄ0123456789:=*+<>';
const wakeEl = $('wake'); let wakeI = 0, wakeSt = null, wakeLast = 0, wakeNextAt = performance.now() + 5000;
wakeEl.innerHTML = '<span> </span>'.repeat(WAKE_LEN); const wakeCells = [...wakeEl.children].map(s => ({ s, cls: '', ch: ' ' }));
const wakeGlyph = () => WAKE_G[Math.random() * WAKE_G.length | 0];
function wakeSet(c, ch, cls) { if (c.ch !== ch) { c.s.textContent = c.ch = ch; } if (c.cls !== cls) c.s.className = c.cls = cls; }
const wakeOver = () => performance.now() - wakeSt.t0 > wakeSt.hold + 2000;                  // a phrase whose time passed while the line was not seen
function wakeShow(force) {                                                                  // settle into the next phrase now (or into the one given: the focus timer asks for "wake up")
  if (wakeSt && !wakeOver()) return;
  const text = (typeof force === 'string' && force ? force : WAKE[wakeI++ % WAKE.length]).toUpperCase(), at = Math.floor(Math.random() * (WAKE_LEN - text.length + 1)), now = performance.now();
  wakeSt = { text, at, t0: now, lock: [...text].map(() => 700 + Math.random() * 1500), out: [...text].map(() => Math.random() * 1100), hold: 2300 + 2600 + text.length * 60 };
}
function wakeStep() {
  const now = performance.now(); if (wakeSt && now - wakeLast > 2000 && wakeOver()) wakeSt = null; wakeLast = now;   // back after a while unseen: the old phrase is dropped
  if (!wakeSt && now >= wakeNextAt) wakeShow();
  const st = wakeSt, t = st ? now - st.t0 : 0;
  for (let i = 0; i < WAKE_LEN; i++) {
    const c = wakeCells[i], k = st ? i - st.at : -1, inP = st && k >= 0 && k < st.text.length;
    if (!st) { if (c.cls !== 'g' || Math.random() < .22) wakeSet(c, wakeGlyph(), 'g'); continue; }     // the idle line: a fifth of it changes every tick
    if (!inP) { wakeSet(c, t < 500 ? wakeGlyph() : ' ', t < 500 || t > st.hold + 600 ? 'g' : ''); if (t > st.hold + 600 && Math.random() < .5) wakeSet(c, wakeGlyph(), 'g'); continue; }   // the rest of the line steps back while the phrase stands
    const ch = st.text[k];
    if (ch === ' ') { wakeSet(c, ' ', ''); continue; }
    if (t < st.lock[k]) wakeSet(c, wakeGlyph(), 'h'); else if (t < st.hold + st.out[k]) wakeSet(c, ch, 'on'); else wakeSet(c, wakeGlyph(), 'g');
  }
  if (st && t > st.hold + 1700) { wakeSt = null; wakeNextAt = now + (WAKE_EVERY[0] + Math.random() * (WAKE_EVERY[1] - WAKE_EVERY[0])) * 1000; }
}
// nothing to see: git covers the scene, the code has been made tall and lies over the line, the window is narrow, or the scene is at rest (the hidden tab is every's own)
function wakeSeen() { const off = gitOpen || lhOn || slabOn || edHi > 0 || narrow || !!SC().rest; if (wakeEl.hidden !== off) wakeEl.hidden = off; return !off; }
let wakeRun = () => {};                                                                     // look again whether it is seen: also from slab.js, whose closing draws nothing
if (still) wakeEl.hidden = true;
else addEventListener('DOMContentLoaded', () => {                                            // after every script: edHi and the scene's size are made later
  const run = wakeRun = every(85, wakeStep, wakeSeen); let t = 0;
  new ResizeObserver(run).observe($('gitView')); drawAfter.push(run);                         // back at once: the git screen closed; the code's height changed (setEdH draws)
  addEventListener('resize', () => { clearTimeout(t); t = setTimeout(run, 250); });           // `narrow` is counted 180 ms after the last resize (boot.js)
});
