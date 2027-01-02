'use strict';
// ---- effects: sparks from typing and the idle screensaver; one switch «эффекты» in the left menu, `beacon-fx`: 0 all, 1 sparks only, 2 off ----
// Both are painted on #fx: a canvas inside the editor (#ed, above the code, pointer-events: none) stretched over the scene's area, so the sparks
// may fly out of the code and the characters of the screensaver reach the column of digits at the left edge. The canvas exists only while the
// effects are on; it is painted from the scene's frame (`drawFrame` in stage.js calls `fxTick`), and while the scene's loop is stopped (the code
// over the whole window) from frames of its own (`fxPump`), only while something is alive on it: with nothing there the call returns at once.
// The edit path only counts what is due (`fx.pend`); the particles are made in the next frame. Where no frame can come (a hidden tab, the git
// window, the scene switched off, reduced motion) nothing is counted, the screensaver does not start, and one under way ends at once.
// Every place "at the caret" is read from the painted layer (#hl): a Range at the caret's column in the current line, so it follows the font,
// its size, its loading, tabs, wide characters and scrolling the way the text itself does; the screensaver takes each character the same way.
// Sparks: typing throws small particles up and right from the caret, denser the faster the keys come (FX_CAP in all); Backspace and Delete drop
// a little pale dust; paste, undo, redo and programmatic edits give one soft puff; a save sends one wave from the caret and brightens the code.
// Screensaver: after FX_IDLE without keys, mouse, wheel or scrolling, every visible character turns into glyphs, lets go and drifts into the
// digits, which flare in the theme colour as it arrives. The painted layer of the code is hidden meanwhile (class `fx-away` on #ed); the text
// box, its text, caret, selection, scroll and history are not touched. Any key, mouse move, click, wheel, scroll or server event brings the
// code back: the glyphs fly home in FX_BACK seconds, a plain key typed meanwhile lands them at once, without frames they are back at once. The
// key, click or wheel that wakes it is swallowed before any other handler; keys held from the wake are swallowed for at most 3 s.
const FX_IDLE = 8 * 60e3, FX_IDLES = [1, 8, 15];                                         // ms without input before the screensaver by default; the choices in minutes (`beacon-fx-idle`); a test may set window.__fxIdle
const FX_CAP = 180, FX_GL = '01<>/\\[]{}=+*#%$:;01', FX_BACK = .7, FX_MAX_CH = 5000;       // particles at most, glyphs, seconds to assemble, characters taken at most
const FX_MOVE = 500;                                                                        // ms: the mouse is looked at once in so long, not on every move
const FX_WINDOWS = '#peek, #pkOver, #cm, #rq, #pal, #gitView, #lh, #df, #rv, #ses, #wPop, #pv';                    // any of them open: no screensaver
const fx = { mode: [0, 1, 2].includes(+lsGet('beacon-fx', 0)) ? +lsGet('beacon-fx', 0) : 0, cv: null, cx: null, k: 1, geo: null, P: [], wave: null, away: null, flares: [],
  pend: { n: 0, dust: 0, puff: false, wave: false }, live: false, drawn: false, last: 0, kd: null, act: performance.now(), timer: 0,
  idle: FX_IDLES.includes(+lsGet('beacon-fx-idle', 8)) ? +lsGet('beacon-fx-idle', 8) : FX_IDLE / 60e3, eatK: new Set(), eatT: 0, eatM: 0, mx: -1, my: -1, rgb: new Map(), draws: 0, waves: 0, puffs: 0, sparks: 0, dusts: 0, max: 0, leaves: 0 };
const fxOn = () => !still && fx.mode < 2, fxSaverOn = () => !still && fx.mode === 0, fxIdleMs = () => { const w = window.__fxIdle; return typeof w === 'number' && w > 0 ? w : fx.idle * 60e3; };
const fxFrames = () => !document.hidden && vis && !gitOpen && !lhOn && !slabOn && !still;                    // whether any frame can come: the scene's or our own
function fxCss(n) { return document.documentElement.style.getPropertyValue(n).trim() || getComputedStyle(document.documentElement).getPropertyValue(n).trim(); }
function fxRGB(v) {                                                                         // any CSS colour as "r,g,b" for rgba(): the canvas normalises it
  let c = fx.rgb.get(v); if (c) return c;
  const x = fx.cx; x.fillStyle = '#000'; x.fillStyle = v || '#fff'; const s = x.fillStyle;
  c = s[0] === '#' ? [1, 3, 5].map(i => parseInt(s.slice(i, i + 2), 16)).join(',') : (s.match(/[\d.]+/g) || [255, 255, 255]).slice(0, 3).join(',');
  if (fx.rgb.size > 64) fx.rgb.clear(); fx.rgb.set(v, c); return c;
}
// ---- the canvas: created on first use, gone when the effects are switched off ----
function fxCanvas() {
  if (!fx.cv) { const c = fx.cv = document.createElement('canvas'); c.id = 'fx'; c.setAttribute('aria-hidden', 'true'); fx.cx = c.getContext('2d'); $('ed').appendChild(c); fx.geo = null; }
  if (!fx.geo) fxPlace();
  return fx.cx;
}
function fxPlace() {                                                                        // the canvas covers the scene; its coordinates are the scene's
  const ed = $('ed'), e = ed.getBoundingClientRect(), h = hero.getBoundingClientRect(), b = edBody.getBoundingClientRect(), k = Math.min(devicePixelRatio || 1, 2), c = fx.cv;
  const w = Math.round(h.width), ht = Math.round(h.height);
  c.style.left = (h.left - e.left - ed.clientLeft) + 'px'; c.style.top = (h.top - e.top - ed.clientTop) + 'px';
  if (c.width !== Math.round(w * k) || c.height !== Math.round(ht * k)) { c.width = Math.round(w * k); c.height = Math.round(ht * k); c.style.width = w + 'px'; c.style.height = ht + 'px'; }
  fx.k = k; fx.geo = { W: w, H: ht, bx: b.left - h.left, by: b.top - h.top, bw: b.width, bh: b.height };
}
const fxR = document.createRange();
function fxColX(row, col) {                                                                 // the screen x where column col of a painted line (#hl) starts, from a Range in its text; null when not painted
  const tw = document.createTreeWalker(row, NodeFilter.SHOW_TEXT); let n, c = 0, last = null;
  while ((n = tw.nextNode())) {
    const el = n.parentElement; if (el.closest('.lv, s, i')) continue;                     // Live notes and marks are not code
    const p = el.closest('[data-c0]'); if (p && n === p.firstChild) { c = +p.dataset.c0; if (col < c) return null; }   // the painted piece of a long line
    if (col <= c + n.data.length) { fxR.setStart(n, col - c); fxR.setEnd(n, col - c); return (fxR.getClientRects()[0] || fxR.getBoundingClientRect()).left; }
    c += n.data.length; last = n;
  }
  return last ? null : row.getBoundingClientRect().left;                                    // an empty line: where its text would start
}
function fxCaret() {                                                                        // the caret in the canvas's coordinates, from the painted layer; null when it is out of the code's view
  if (drawQ) { cancelAnimationFrame(drawQ); draw(); }                                       // a layer still a keystroke behind would put it a character back
  const row = hl.querySelector('.l.cur'), x = row && fxColX(row, caret()[1]); if (x == null) return null;
  const r = row.getBoundingClientRect(), b = edBody.getBoundingClientRect(), h = hero.getBoundingClientRect();
  if (r.bottom < b.top || r.top > b.bottom || x < b.left || x > b.right) return null;
  return [x - h.left, (r.top + r.bottom) / 2 - h.top];
}
function fxWant() { if (!fx.live) { fx.live = true; kick(); } fxPump(); }
function fxPump() {                                                                         // frames of our own while the scene's loop is stopped and something is alive; none while the loop runs
  if (fx.raf || running || !fx.live || !fxFrames()) return;
  fx.raf = requestAnimationFrame(ms => { fx.raf = 0; if (running) return; const t = ms / 1e3, dt = Math.min(.05, Math.max(0, t - (fx.lt || t - .016))); fx.lt = t; fxTick(t, dt); fxPump(); });
}
// ---- sparks ----
ta.addEventListener('input', e => {
  if (pv.on || !fxOn() || !fxFrames()) return;                                              // pv: the text comes from the field of a script (editor/pkg-win.js), not from the caret
  const now = performance.now(), it = e.inputType || '', kd = fx.kd, key = kd && now - kd.t < 80 && !kd.mod, p = fx.pend;
  if (key && (it === 'insertText' || it === 'insertLineBreak')) { const dt = now - fx.last; fx.last = now; p.n = Math.min(FX_CAP, p.n + (dt < 75 ? 5 : dt < 140 ? 3 : dt < 260 ? 1 : Math.random() < .55 ? 1 : 0)); }
  else if (it.startsWith('delete') && it !== 'deleteByCut') { const dt = now - fx.last; fx.last = now; p.dust = Math.min(FX_CAP, p.dust + (dt < 90 ? 2 : Math.random() < .5 ? 1 : 0)); }
  else p.puff = true;                                                                         // paste, undo, redo, Cmd+D and the like: one cloud per frame
  if (p.n || p.dust || p.puff) fxWant();
});
function fxSaved() { if (fxOn() && fxFrames() && !fx.wave && !fx.pend.wave) { fx.pend.wave = true; fxWant(); } }   // docs.js after a save: one wave at a time
// the accent of the sparks and the wave. In a light scene #ed is brightened by 1.3 and inverted (own.css): this much darker it comes out as the accent, not brown
function fxAcc() { if (SC().light && !edInv()) return LT.acc.join(); const c = fxRGB(fxCss('--hot')); return edInv() ? c.split(',').map(v => Math.round(v / 1.3)).join() : c; }
function fxSpawn() {
  const p = fx.pend, P = fx.P; fxCanvas(); const at = fxCaret();
  fx.at = at;                                                                                 // where the last ones started (read by the test)
  if (at) {
    const [x, y] = at, A = fxAcc(), ink = SC().light && !edInv() && fxRGB(getComputedStyle(hl).color), D = ink || fxRGB(fxCss('--ink') || '#aac3cd');   // ink: on paper without the filter, in place of white
    for (let i = 0; i < p.n && P.length < FX_CAP; i++, fx.sparks++)
      P.push({ x: x + (Math.random() - .5) * 3, y: y - 4, vx: 14 + Math.random() * 70, vy: -(22 + Math.random() * 82), life: 0, max: .4 + Math.random() * .5, r: .9 + Math.random() * 1.1, c: Math.random() < .25 ? ink || '255,255,255' : A, a: 1 });
    for (let i = 0; i < p.dust && P.length < FX_CAP; i++, fx.dusts++)
      P.push({ x, y, vx: (Math.random() - .5) * 26, vy: 18 + Math.random() * 40, life: 0, max: .5 + Math.random() * .4, r: 1, c: D, a: .4 });
    if (p.puff) { fx.puffs++; for (let i = 0; i < 14 && P.length < FX_CAP; i++) { const an = Math.random() * 6.283, sp = 20 + Math.random() * 60; P.push({ x, y, vx: Math.cos(an) * sp, vy: Math.sin(an) * sp, life: 0, max: .5 + Math.random() * .3, r: 1.1, c: A, a: .55 }); } }
    if (p.wave && !fx.wave) { fx.waves++; fx.wave = { x, y, t: 0, c: A }; hl.classList.add('fx-saved'); }
    if (P.length > fx.max) fx.max = P.length;
  }
  p.n = p.dust = 0; p.puff = p.wave = false;
}
// ---- the frame: called by the scene's loop (stage.js) every frame, or by fxPump; returns at once while nothing is alive ----
function fxTick(t, dt) {                                                                    // an error ends the effects of the moment, never the scene's loop: the code comes back
  try { fxFrame(t, dt); }
  catch (e) { fx.P.length = 0; fx.wave = null; fx.flares.length = 0; Object.assign(fx.pend, { n: 0, dust: 0, puff: false, wave: false }); hl.classList.remove('fx-saved'); fx.live = false; fxGone(); }
}
function fxFrame(t, dt) {
  if (!fx.live) return;
  if (!fxOn()) { fx.live = false; return; }
  const p = fx.pend; if (p.n || p.dust || p.puff || p.wave) fxSpawn();
  const a = fx.away, P = fx.P;
  if (!P.length && !fx.wave && !fx.flares.length && (!a || a.empty)) {                     // nothing left: one last clear, then the frames cost nothing
    if (fx.drawn && fx.cx) fx.cx.clearRect(0, 0, fx.cv.width, fx.cv.height); fx.drawn = false; fx.live = false; return;
  }
  const g = fx.cx, k = fx.k; fx.draws++; fx.drawn = true;
  g.setTransform(1, 0, 0, 1, 0, 0); g.clearRect(0, 0, fx.cv.width, fx.cv.height); g.setTransform(k, 0, 0, k, 0, 0);
  if (P.length) {
    g.globalCompositeOperation = 'lighter';
    for (let i = P.length - 1; i >= 0; i--) {
      const q = P[i]; q.life += dt; if (q.life >= q.max) { P.splice(i, 1); continue; }
      q.x += q.vx * dt; q.y += q.vy * dt; q.vx *= .985; q.vy *= .985; const f = 1 - q.life / q.max;
      g.strokeStyle = `rgba(${q.c},${f * q.a})`; g.lineWidth = q.r; g.beginPath(); g.moveTo(q.x, q.y); g.lineTo(q.x - q.vx * .035, q.y - q.vy * .035); g.stroke();
      g.fillStyle = `rgba(${q.c},${f * q.a * .22})`; g.beginPath(); g.arc(q.x, q.y, q.r * 3.2, 0, 6.283); g.fill();
    }
    g.globalCompositeOperation = 'source-over';
  }
  const w = fx.wave;
  if (w) {
    w.t += dt; const f = w.t / .6;
    if (f >= 1) { fx.wave = null; hl.classList.remove('fx-saved'); }
    else { g.globalCompositeOperation = 'lighter'; g.strokeStyle = `rgba(${w.c},${(1 - f) * .45})`; g.lineWidth = SC().light ? 1.4 : 2 + f * 10; g.beginPath(); g.ellipse(w.x, w.y, 30 + f * 700, 8 + f * 150, 0, 0, 6.283); g.stroke(); g.globalCompositeOperation = 'source-over'; }
  }
  if (a) fxAwayDraw(g, t, dt);
  for (let i = fx.flares.length - 1; i >= 0; i--) {                                         // a word of the digits flares where a character arrived
    const fl = fx.flares[i]; fl.t += dt; const f = fl.t / .7; if (f >= 1) { fx.flares.splice(i, 1); continue; }
    const r = Math.max(10, fl.w * .6), gr = g.createRadialGradient(fl.x, fl.y, 0, fl.x, fl.y, r);
    gr.addColorStop(0, `rgba(${fl.c},${.55 * (1 - f)})`); gr.addColorStop(1, `rgba(${fl.c},0)`);
    g.globalCompositeOperation = 'lighter'; g.fillStyle = gr; g.fillRect(fl.x - r, fl.y - r, r * 2, r * 2); g.globalCompositeOperation = 'source-over';
  }
}
// ---- the screensaver ----
function fxBlocked() {
  return document.hidden || !cur || !vis || gitOpen || lhOn || slabOn || pk.view === 'km' || tm.busy || cmBusy || [...docs.values()].some(d => d.lv && d.lv.busy) || [...document.querySelectorAll(FX_WINDOWS)].some(el => !el.hidden);
}
function fxArm(ms) { fxMoveSync(); clearTimeout(fx.timer); fx.timer = fxSaverOn() ? setTimeout(fxIdleCheck, Math.max(20, ms == null ? fxIdleMs() : ms)) : 0; }
function fxIdleCheck() {
  fx.timer = 0; if (!fxSaverOn() || fx.away) return;
  const left = fx.act + fxIdleMs() - performance.now();
  if (left > 20) return fxArm(left);
  if (fxBlocked()) { fx.act = performance.now(); return fxArm(); }                          // a window, a command, Live, a hidden tab: wait a full period again
  fxLeave();
}
function fxMask(y, h, top) {
  if (SC().kamin && !edFull) return Math.max(0, Math.min(1, y / 34, (h - y) / 55));        // the mask of kamin.css                                                               // the code area's fading mask (code.css), so the glyphs start as dim as the text
  const u = y / h; let m = u < .52 ? 1 : u < .78 ? 1 - (u - .52) / .26 * .55 : Math.max(0, .45 * (1 - (u - .78) / .22));
  if (top > 0 && y < top) m *= Math.max(0, y / top); return m;
}
function fxLeave() {
  fxCanvas(); fxPlace();
  const gm = fx.geo, cs = getComputedStyle(hl), v = ta.value, top = codeTop(), h = gm.bh, cols = new Map(), ch = [];
  const a0 = Math.round((parseFloat((hl.style.transform.match(/-?[\d.]+/) || [0])[0]) || 0) / LH), mtop = parseFloat(getComputedStyle(edBody).getPropertyValue('--top')) || 0;
  const pick = y => { if (!words.length) return null; let best = null; for (let i = 0; i < 6; i++) { const w = words[Math.random() * words.length | 0]; if (!best || Math.abs(w.y - y) < Math.abs(best.y - y)) best = w; } return best; };
  const rows = hl.children, hr = hero.getBoundingClientRect();
  for (let r = 0; r < rows.length && ch.length < FX_MAX_CH; r++) {
    const ln = lineOf(a0 + r), yy = (a0 + r) * LH - top; if (ln >= nLines || yy + LH <= 0 || yy >= h) continue;
    const L = lineText(ln, v); if (!L.trim()) continue;
    const tw = document.createTreeWalker(rows[r], NodeFilter.SHOW_TEXT); let n, col = 0;
    while ((n = tw.nextNode()) && ch.length < FX_MAX_CH) {
      const el = n.parentElement; if (el.closest('.lv, s, i')) continue;                   // Live notes and marks are not code
      const c0 = el.closest('[data-c0]'); if (c0 && n === c0.firstChild) col = +c0.dataset.c0;
      const key = el.className || '-'; let color = cols.get(key); if (!color) cols.set(key, color = getComputedStyle(el).color);
      let o = 0;
      for (const c of n.data) {
        const at = col, o0 = o; col += c.length; o += c.length; if (c === ' ' || c === '\t') continue;
        fxR.setStart(n, o0); fxR.setEnd(n, o); const q = fxR.getClientRects()[0]; if (!q) continue;   // where the character stands on screen
        const hx = q.left - hr.left, x = hx - gm.bx; if (x < 0 || x > gm.bw) continue;
        const hy = gm.by + yy + LH / 2, w = pick(hy), al = fxMask(yy + LH / 2, h, mtop); if (al <= .02) continue;
        ch.push({ c, ln, at, col: color, al, hx, hy, x: hx, y: hy, d: Math.random() * 7 + (1 - hx / gm.W) * 2.5 + (yy / h) * 1.5, w,
          tx: w ? w.x + Math.random() * w.w : 16 + Math.random() * 120, ty: w ? w.y : hy + (Math.random() - .5) * 160, sp: .55 + Math.random() * .5, gl: c, sw: Math.random() * 6.283 });
      }
    }
  }
  fx.away = { ch, t: 0, back: -1, font: `${cs.fontStyle} ${cs.fontWeight} ${cs.fontSize} ${cs.fontFamily}`, empty: false, hot: SC().light && !edInv() ? fxAcc() : fxRGB(fxCss('--hot')) };
  fx.leaves++; $('ed').classList.add('fx-away');
  fx.wh = e => { fxEat(e); fxWake(); }; addEventListener('wheel', fx.wh, { capture: true, passive: false });   // the wheel is held only while the screensaver is on
  fx.watch = setInterval(() => { if (fx.away && !fxFrames()) fxGone(); }, 250);           // the git window, the scene switched off: no frame will come
  fxWant();
}
function fxAwayDraw(g, t, dt) {
  const a = fx.away, back = a.back >= 0; a.t += dt; if (back) a.back += dt;
  const bk = Math.min(1, Math.max(0, a.back) / FX_BACK), eb = 1 - Math.pow(1 - bk, 3); let live = 0;
  g.font = a.font; g.textBaseline = 'middle'; g.textAlign = 'left';
  for (const c of a.ch) {
    const lt = a.t - c.d; let al = c.al, chr = c.c;
    if (!back) {
      if (c.done) continue;
      live++;
      if (lt > 0) {
        if (lt < .7) { if (Math.random() < .25) c.gl = FX_GL[Math.random() * FX_GL.length | 0]; chr = c.gl; }
        else {
          const u = Math.min(1, (lt - .7) * c.sp / 5.5), e = u * u * (3 - 2 * u);
          c.x = c.hx + (c.tx - c.hx) * e; c.y = c.hy + (c.ty - c.hy) * e + Math.sin(c.sw + lt * 1.3) * 40 * e * (1 - e);
          if (Math.random() < .08) c.gl = FX_GL[Math.random() * FX_GL.length | 0]; chr = c.gl; al = c.al + (.8 - c.al) * e; al *= 1 - Math.max(0, (u - .78) / .22);
          if (u >= 1) { c.done = 1; fxArrive(c, t); continue; }
        }
      }
    } else {
      c.bx ??= c.x; c.by ??= c.y; c.x = c.bx + (c.hx - c.bx) * eb; c.y = c.by + (c.hy - c.by) * eb; al = c.al * (.25 + .75 * eb);
      if (bk < .75) chr = Math.random() < .3 ? FX_GL[Math.random() * FX_GL.length | 0] : c.gl;
    }
    if (al <= 0) continue; g.globalAlpha = al; g.fillStyle = c.col; g.fillText(chr, c.x, c.y);
  }
  g.globalAlpha = 1;
  if (back && bk >= 1) fxBack(); else if (!back && !live) a.empty = true;                 // all gone into the digits: nothing more to paint until a wake
}
function fxArrive(c, t) {
  const w = c.w;
  if (w && !w.busy && flick.length < 40) { w.busy = true; flick.push({ w, until: t + .6, next: 0, hot: false }); }   // the word's bits flip (stage.js)
  if (fx.flares.length < 40) fx.flares.push({ x: w ? w.x + w.w / 2 : c.tx, y: w ? w.y : c.ty, w: w ? w.w : 12, t: 0, c: fx.away.hot });
}
function fxBack() {                                                                         // the code is back: the painted layer shows again
  if (fx.away) { fx.away = null; $('ed').classList.remove('fx-away'); fxWant(); }
  clearInterval(fx.watch); fx.watch = 0; if (fx.wh) { removeEventListener('wheel', fx.wh, { capture: true }); fx.wh = null; }
  fx.act = performance.now(); fxArm();
}
function fxGone() { fxBack(); fx.eatK.clear(); fx.eatM = 0; }                               // back at once, nothing more swallowed: no frames, or an error
function fxWake() { if (fx.away && !fxFrames()) return fxGone(); fx.act = performance.now(); const a = fx.away; if (a && a.back < 0) { a.back = 0; a.empty = false; fxWant(); } }   // also net.js on every server event
// ---- input: activity resets the idle clock; while the screensaver is on, the key, click or wheel that wakes it reaches nothing else ----
const fxEat = e => { e.preventDefault(); e.stopImmediatePropagation(); };
// fxKey runs first in the central key handler (typing.js, window, capture): true when the key was swallowed
function fxKey(e) {
  if (e.isComposing) return false;                                                         // an input method composing: its keys are its own
  const now = performance.now(); if (fx.live && !fx.raf) setTimeout(fxPump);              // the key may stop the scene's loop (the code over the whole window)
  fx.kd = { t: now, mod: e.metaKey || e.ctrlKey || e.altKey }; fx.act = now;
  if (fx.eatK.size && now - fx.eatT < 3000) { fx.eatK.add(e.code); fxEat(e); return true; }     // a chord or a held key that began as the wake key
  fx.eatK.clear();
  if (fx.away) {
    if (fx.away.back < 0 || !fx.away.key) { fx.away.key = true; fx.eatK.add(e.code); fx.eatT = now; fxEat(e); fxWake(); return true; }   // the first key, also after a wake by mouse or scrolling
    if (e.metaKey || e.ctrlKey || e.altKey || now - fx.eatT < 300) { fxEat(e); return true; }   // a shortcut waits until the code is back
    fxBack();                                                                               // a plain key while the code assembles: it lands at once, the key goes on
  }
  return false;
}
addEventListener('keyup', e => { if (!fx.eatK.size) return; if (performance.now() - fx.eatT >= 3000) return fx.eatK.clear(); fxEat(e); if (/^(Meta|Control|Alt|Shift)/.test(e.code)) fx.eatK.clear(); else fx.eatK.delete(e.code); }, true);
addEventListener('blur', () => fx.eatK.clear());
ta.addEventListener('beforeinput', e => { if (fx.away || (fx.eatK.size && performance.now() - fx.eatT < 3000)) fxEat(e); }, true);           // an editing command sent with the wake key (undo, redo) is dropped too
// Mouse movement is looked at once in FX_MOVE ms: the listener handles one move, removes itself, and one timer puts it back; between, no per-move work.
// Only with the screensaver switched on (no listener and no timer with the effects off, sparks only, or reduced motion).
function fxMoveStop() { clearTimeout(fx.mt); fx.mt = 0; fx.ml = false; removeEventListener('pointermove', fxMove, true); }
function fxMoveSync() { if (!fxSaverOn()) fxMoveStop(); else if (!fx.ml && !fx.mt) { fx.ml = true; addEventListener('pointermove', fxMove, true); } }
function fxMove(e) {
  removeEventListener('pointermove', fxMove, true); fx.ml = false; fx.mt = setTimeout(() => { fx.mt = 0; fxMoveSync(); }, FX_MOVE);
  const moved = Math.abs(e.clientX - fx.mx) + Math.abs(e.clientY - fx.my) > 3; fx.mx = e.clientX; fx.my = e.clientY;   // against the last handled move
  if (!moved) return;                                                                       // a layout change under a resting mouse is no movement
  if (fx.away) { if (fx.away.t > .4) fxWake(); } else fx.act = performance.now();
}
for (const t of ['pointerdown', 'mousedown', 'mouseup', 'click', 'dblclick', 'auxclick', 'contextmenu']) addEventListener(t, e => {
  if (t === 'pointerdown') { if (fx.away) { fx.eatM = performance.now(); fxWake(); } else fx.eatM = 0; }   // eatM: when the press that woke the screensaver began, 0 for none
  if (fx.away || (fx.eatM && performance.now() - fx.eatM < 800)) { fxEat(e); if (t === 'click') fx.eatM = 0; return; }   // the waking press moves no caret and selects nothing; any other reaches the page untouched
  fx.act = performance.now();
}, true);
addEventListener('wheel', () => { fx.act = performance.now(); }, { capture: true, passive: true });   // only the time; the screensaver adds its own (fxLeave)
const fxScrolled = new WeakMap();                                                           // per element the last position: a scroll event that moved nothing is no scrolling
document.addEventListener('scroll', e => {                                                  // any scrolling: the code, the terminal, the windows
  const el = e.target.nodeType === 9 ? document.scrollingElement : e.target; if (!el) return;
  const p = el.scrollTop + ':' + el.scrollLeft; if (fxScrolled.get(el) === p) return; fxScrolled.set(el, p);
  fx.act = performance.now(); if (fx.away && fx.away.t > .4) fxWake();
}, true);
document.addEventListener('visibilitychange', () => { fx.act = performance.now(); if (document.hidden && fx.away) fxGone(); });
addEventListener('resize', () => { fx.geo = null; if (fx.away) fxBack(); });
if (window.ResizeObserver) { const ro = new ResizeObserver(() => { fx.geo = null; }); ro.observe($('ed')); ro.observe(edBody); }
// ---- the switch in the left menu, after «карта» ----
const FX_NAMES = ['всё', 'только искры', 'выключены'];
const fxBtn = document.createElement('button'); fxBtn.id = 'fxBtn'; fxBtn.type = 'button'; fxBtn.dataset.n = '·*˙.';
const fxIdleBtn = document.createElement('button'); fxIdleBtn.id = 'fxIdleBtn'; fxIdleBtn.type = 'button'; fxIdleBtn.dataset.n = '_.·.'; fxIdleBtn.title = 'Через сколько минут без клавиш и мыши код уходит в цифры';
$('mapBtn').after(fxBtn); fxBtn.after(fxIdleBtn);
function fxPaintBtn() {
  const m = still ? 2 : fx.mode; fxBtn.textContent = m === 1 ? 'искры' : 'эффекты'; fxBtn.classList.toggle('off', m === 2); document.documentElement.classList.toggle('fx-off', m === 2);   // fx-off: for the endless animations of the css (rail-fan.css)
  fxIdleBtn.textContent = m === 0 ? `заставка ${fx.idle} мин` : '';                        // shown only with «всё»: an empty button is hidden by side.css
  fxBtn.title = still ? 'Эффекты выключены: система просит меньше движения' : `Эффекты: ${FX_NAMES[fx.mode]}`;
}
function fxSet(m) {
  fx.mode = (m % 3 + 3) % 3; lsSet('beacon-fx', fx.mode); fxPaintBtn();
  if (fx.away && !fxSaverOn()) fxBack();
  if (!fxOn()) { fx.P.length = 0; fx.wave = null; fx.flares.length = 0; Object.assign(fx.pend, { n: 0, dust: 0, puff: false, wave: false }); fx.live = fx.drawn = false; hl.classList.remove('fx-saved');
    if (fx.cv) { fx.cv.remove(); fx.cv = fx.cx = null; fx.geo = null; } }
  fx.act = performance.now(); fxArm();
}
fxBtn.addEventListener('click', () => fxSet(fx.mode + 1));
function fxIdleSet(min) { fx.idle = min; lsSet('beacon-fx-idle', min); fxPaintBtn(); fx.act = performance.now(); fxArm(); }   // a new value starts the count again
fxIdleBtn.addEventListener('click', () => fxIdleSet(FX_IDLES[(FX_IDLES.indexOf(fx.idle) + 1) % FX_IDLES.length]));
fxPaintBtn(); fxArm();
