'use strict';
// ---- pkg-win: Cmd+click (Ctrl+click off a Mac) on a script of package.json opens its variables (#pv): the list of fields stands on an arc, a thread goes from the chosen one to the
// big field; what is typed there is in the line of the code at once. The fields and the new line come from pkg-vars.js. All the changes from the opening to the closing are one step of
// undo (pvWrite). Nothing runs by time: the canvas is drawn on a change and while the light goes to another field; closed, there is no listener on the window and no canvas ----
const pv = { on: false, doc: null, ln: 0, text: '', line0: '', script0: null, script: null, k: 0, sel: null, op: null, hook: null, ky: 0, raf: 0, last: 0, wheel: 0, box: null };
// doc, ln, text: the file, the line and what it holds now — another text there means somebody else changed it; line0, script0: as they were at the opening; k: the chosen field;
// sel: the selection of the code at the opening; op: our record in the history; ky: where the light is, px from the middle of the arc; box: the canvas, [left, top, width, height]
const PV_KIND = { env: 'переменная окружения', flag: 'параметр', sw: 'переключатель, пробел включает и выключает', pos: 'что запускаем' };
const pvName = f => f.name || 'файл', pvShown = f => f.kind === 'sw' ? (f.on ? 'включён' : 'выключен') : f.value, pvNew = f => f.value !== f.v0 || !f.on;
const pvCut = (s, n) => s.length > n ? s.slice(0, n - 1) + '…' : s;
// the places, px of the window: d is counted along the arc from its middle
const pvArc = d => [innerWidth * .325 - (1 - Math.cos(d / 250)) * 190, innerHeight * .44 + Math.sin(d / 250) * 250];
const pvStep = n => Math.min(36, 430 / Math.max(1, n)), pvOff = (i, n) => (i - (n - 1) / 2) * pvStep(n);
const pvTicks = n => Math.round((pvOff(n - 1, n) + 26) / 7.2);                             // the ticks of the arc on each side of its middle

// the script under the mouse: { ln, script, i }, i: the field there or -1; null when it is not a script
function pvAt(e) {
  if (!cur || !lang.pkg) return null;
  const r = ta.getBoundingClientRect(), x = e.clientX - r.left - (parseFloat(getComputedStyle(ta).paddingLeft) || 0), y = e.clientY - r.top; if (x < 0 || y < 0) return null;
  const ln = lineOf(Math.floor(y / LH)); if (ln >= nLines || states[ln] !== 5) return null;
  const l = lineText(ln, ta.value); if (l.length > LONG || x >= colX(l, l.length)) return null;
  let a = 0, b = l.length - 1; while (a < b) { const m = (a + b + 1) >> 1; if (colX(l, m) <= x) a = m; else b = m - 1; }
  let script = pkgScriptAt(l, a); if (!script) return null;
  if (pvSameScript(ln, script)) script = pv.script;                                        // the list of an open window stays the one it was opened with
  return { ln, script, i: script.vars.findIndex(f => f.on && a >= f.at && a < f.b) };
}
const pvSameScript = (ln, script) => pv.on && ln === pv.ln && script.a === pv.script.a;
const pvMod = e => !e.button && !e.altKey && !e.shiftKey && (ED_MAC ? e.metaKey && !e.ctrlKey : e.ctrlKey && !e.metaKey);

function pvOpen(ln, script, i) {
  if (toolStop(false, true)) return;
  cmpClose(); dfClose(); rvClose(); if (pkOn()) peekClose(); if (dgOn) dgOff(); pvClose(false);
  histRecord(); const was = cur.hist[cur.hist.length - 1]; if (was) was.lock = true;       // what was typed before is a step of its own
  const n = script.vars.length, el = $('pv');
  Object.assign(pv, { on: true, doc: cur, ln, text: lineText(ln, ta.value), script0: script, script, k: i, sel: [ta.selectionStart, ta.selectionEnd], op: null, hook: new Set([ln]), ky: pvOff(i, n), wheel: 0 }); pv.line0 = pv.text;
  el.innerHTML = '<div class="shade"></div><canvas aria-hidden="true"></canvas><div id="pvBig"><label for="pvVal"></label><textarea id="pvVal" rows="1" spellcheck="false" autocomplete="off" autocapitalize="off" autocorrect="off"></textarea></div>'
    + script.vars.map((f, k) => `<div class="pv-r" data-i="${k}"></div>`).join('') + '<div id="pvDo"><button type="button" tabindex="-1" data-do="back">Вернуть как было</button><button type="button" tabindex="-1" data-do="esc">Закрыть<b>esc</b></button></div>';
  el.classList.toggle('none', !n); el.hidden = false; pkHook = pv.hook; $('ed').classList.remove('pv-out'); $('ed').classList.add('pv-on');
  addEventListener('resize', pvLay); addEventListener('wheel', pvWheel, { passive: false }); document.addEventListener('mousedown', pvPress, true);
  pvShow(); pvLay(); if (n) pvPick(i, true); else { $('pvBig').firstChild.textContent = 'В этом скрипте менять нечего'; $('pvVal').readOnly = true; $('pvVal').focus({ preventScroll: true }); }
  draw();
}
// at the opening the code goes up till the foot of the line is 36 px over the highest thing of the window: the upper tick, the first word of the list, or the big field when there is no
// list. A line that is higher already does not move, and it never goes under the lines that stick to the top. At once, before the places are counted: one picture, no frame between
function pvShow() {
  const n = pv.script.vars.length, top = n ? Math.min(pvArc(-pvTicks(n) * 7.2)[1], pvArc(pvOff(0, n))[1] - 13) : innerHeight * .44 - 43;
  const y = ta.getBoundingClientRect().top + rowOf(pv.ln) * LH, over = Math.min(y + LH + 36 - top, y - edBody.getBoundingClientRect().top - 2 * LH); if (over > 0) edBody.scrollTop += over;
}
function pvClose(back) {                                                                   // back: the keyboard goes to the code
  if (!pv.on) return; pv.on = false; const el = $('pv'), mine = el.contains(document.activeElement);
  cancelAnimationFrame(pv.raf); pv.raf = 0; removeEventListener('resize', pvLay); removeEventListener('wheel', pvWheel, { passive: false }); document.removeEventListener('mousedown', pvPress, true);
  if (pkHook === pv.hook) pkHook = null; pvLit(false);
  $('ed').classList.remove('pv-on'); $('ed').classList.add('pv-out'); el.hidden = true; pv.doc = pv.script = pv.script0 = pv.op = pv.hook = null; if (still) pvGone();
  queueDraw(); if ((back || mine) && cur) ta.focus({ preventScroll: true });
}
function pvGone() { if (pv.on) return; $('pv').textContent = ''; $('ed').classList.remove('pv-out'); }   // it has faded out
$('pv').addEventListener('transitionend', e => { if (e.target === $('pv') && e.propertyName === 'visibility') pvGone(); });

function pvPick(i, sel) {
  const f = pv.script.vars[i], v = $('pvVal'); if (!f) return; pv.k = i;
  $('pvBig').firstChild.innerHTML = `${esc(pvName(f))}<i>${PV_KIND[f.kind]}</i><u id="pvWas"></u>`; $('pv').classList.toggle('sw', f.kind === 'sw');
  v.value = pvShown(f); v.readOnly = f.kind === 'sw' || f.fixed;
  if (sel) { v.focus({ preventScroll: true }); if (f.kind === 'sw') v.setSelectionRange(0, 0); else v.select(); }
  pvRows(); pvFit(); pvLit(true);
  if (still) { pv.ky = pvOff(i, pv.script.vars.length); pvInk(); } else if (!pv.raf) { pv.last = 0; pv.raf = requestAnimationFrame(pvGlide); }
}
function pvRows() {                                                                        // the words of the list and «было …»
  const vars = pv.script.vars, W = innerWidth;
  document.querySelectorAll('.pv-r').forEach((e, i) => {
    const f = vars[i], x = pvArc(pvOff(i, vars.length))[0], name = pvName(f), max = Math.max(8, Math.floor((W * .60 - 96 - x) / 7.6) - name.length - 3);
    const cls = `pv-r${i === pv.k ? ' cur' : ''}${pvNew(f) ? ' ch' : ''}${f.on ? '' : ' off'}`, html = `${esc(name)}<span>${esc(pvCut(pvShown(f), max)) || '<i>пусто</i>'}</span>`;
    if (e.className !== cls) e.className = cls; if (e.pvHtml !== html) e.innerHTML = e.pvHtml = html;
  });
  const f = vars[pv.k], was = $('pvWas'); if (was) was.textContent = pvNew(f) ? 'было ' + (f.kind === 'sw' ? 'включён' : pvCut(f.v0, 24) || 'пусто') : '';
}
// the line of the code becomes r.line, by the way histStep writes: the folded blocks stay folded, and the focus stays in the field. pv.text goes first: draw() inside «input» compares
// the line with it. The record the history has just made and ours are put together: one step, from the script at the opening to the script now; the same text again — no step at all
function pvWrite(r) {
  if (!r) return; if (r.line === pv.text) { pv.script = r.script; return; }
  const d = cur, h = d.hist, v = ta.value, at = starts[pv.ln], s = ta.selectionStart, top = edBody.scrollTop, left = edBody.scrollLeft, end = at + pv.text.length, was = h[h.length - 1];
  pv.text = r.line; pv.script = r.script;
  ta.value = v.slice(0, at) + r.line + v.slice(end); const p = Math.min(s, at + r.line.length); ta.setSelectionRange(p, p);
  ta.dispatchEvent(new Event('input'));
  const op = h[h.length - 1]; if (op && op !== was && (!pv.op || was === pv.op)) {
    h.pop(); if (pv.op) h.pop();
    const a = pv.script0.a, del = pv.line0.slice(a, pv.script0.b), ins = r.line.slice(a, r.script.b);
    pv.op = del === ins ? null : { p: at + a, del, ins, s0: pv.sel, s1: [p, p], t: op.t, lock: true }; if (pv.op) h.push(pv.op);
  }
  if (edBody.scrollTop !== top || edBody.scrollLeft !== left) { edBody.scrollTop = top; edBody.scrollLeft = left; draw(); }
}
function pvType() {
  const f = pv.script.vars[pv.k], v = $('pvVal'); if (!f || f.kind === 'sw') return;
  if (/[\r\n]/.test(v.value)) { const e = v.value.slice(0, v.selectionEnd).replace(/\s*[\r\n]+\s*/g, '').length; v.value = v.value.replace(/\s*[\r\n]+\s*/g, ''); v.setSelectionRange(e, e); }
  pvWrite(pkgVarSet(pv.text, pv.script, pv.k, v.value)); if (pv.on) { pvRows(); pvFit(); pvLit(true); }
}
function pvToggle() { const f = pv.script.vars[pv.k]; pvWrite(pkgVarOn(pv.text, pv.script, pv.k, !f.on)); if (pv.on) pvPick(pv.k, true); }
function pvBack(all) {                                                                     // as it was at the opening: the whole script, or the chosen field
  const f = pv.script.vars[pv.k]; if (!f) return;
  pvWrite(all ? { line: pv.line0, script: pv.script0 } : f.kind === 'sw' ? pkgVarOn(pv.text, pv.script, pv.k, true) : pkgVarSet(pv.text, pv.script, pv.k, f.v0)); if (pv.on) pvPick(pv.k, true);
}

// ---- the places ----
function pvLay() {
  const el = $('pv'), n = pv.script.vars.length, W = innerWidth, H = innerHeight, put = (e, x, y, w, h) => { e.style.left = x + 'px'; e.style.top = y + 'px'; if (w) e.style.width = w + 'px'; if (h) e.style.height = h + 'px'; };
  const h = Math.max(150, n * pvStep(n) + 20); put(el.querySelector('.shade'), W * .325 - 10, H * .44 - h / 2, W * .60, h);
  put($('pvBig'), W * .60, H * .44 - 43, W * .35); put($('pvDo'), W * .60, H * .44 + 52);
  document.querySelectorAll('.pv-r').forEach((e, i) => { const p = pvArc(pvOff(i, n)); put(e, p[0], p[1] - 13); });
  const c = el.querySelector('canvas'), D = Math.min(2, devicePixelRatio || 1), half = pvOff(n - 1, n) + 26, x = Math.floor(pvArc(half)[0]) - 38, y = Math.ceil(Math.sin(half / 250) * 250) + 26;
  pv.box = [x, Math.floor(H * .44 - y), Math.ceil(W * .60) + 3 - x, y * 2]; put(c, ...pv.box); c.width = n ? pv.box[2] * D : 0; c.height = n ? pv.box[3] * D : 0;   // only the arc and the thread, not the window
  if (!pv.raf) pv.ky = pvOff(pv.k, n); if (n) pvRows(); pvFit(); pvMask(); pvInk();
}
function pvFit() {                                                                         // a long value goes smaller and takes more lines; the field grows upwards, its underline stays
  const e = $('pvVal'), b = $('pvBig'), low = innerHeight * .44 + 31, face = getComputedStyle(b).getPropertyValue('--pv-mono'); let h = 44;
  e.style.font = ''; e.style.height = '44px';
  if (e.scrollHeight > 50) for (const f of [17, 15, 13]) { e.style.font = `400 ${f}px/${Math.round(f * 1.55)}px ${face}`; e.style.height = '10px'; h = e.scrollHeight + 8; if (h < f * 1.55 * 4 + 12) break; }
  h = Math.min(h, 230); e.style.height = h - (h > 44 ? 6 : 0) + 'px'; b.style.height = h + 30 + 'px'; b.style.top = low - h - 30 + 'px';
}
function pvMask() {                                                                        // where the lines of the code go out, in px of #hl
  const x = hl.getBoundingClientRect().left, to = Math.min(innerWidth * .56, 820), from = edBody.getBoundingClientRect().left + (parseFloat(getComputedStyle(hl).paddingLeft) || 0);
  const st = $('ed').style; st.setProperty('--pv-a', from + (to - from) * .93 - x + 'px'); st.setProperty('--pv-b', to - x + 'px');
}
// the chosen name and the changed fields in the line of the code. Ranges of the browser, not elements: the painted lines belong to hlPut (view.js), and the letters keep their face
function pvLit(on) {
  if (!window.Highlight || !CSS.highlights) return; CSS.highlights.delete('pvNew'); CSS.highlights.delete('pvCur'); if (!on || !pv.on) return;
  const row = hl.children[rowOf(pv.ln) - hlTop]; if (!row) return;
  const it = document.createTreeWalker(row, NodeFilter.SHOW_TEXT), marks = []; let o = 0, n;
  pv.script.vars.forEach((f, i) => { if (!f.on) return; const word = f.kind === 'pos' ? [f.a, f.b] : [f.at, f.at + f.name.length]; if (i === pv.k) marks.push(['pvCur', ...word]); else if (pvNew(f)) marks.push(['pvNew', ...word]); if (pvNew(f) && f.kind !== 'pos' && f.b > f.a) marks.push(['pvNew', f.a, f.b]); });
  const got = { pvCur: [], pvNew: [] };
  while ((n = it.nextNode())) { for (const [name, a, b] of marks) if (a < o + n.length && b > o) { const r = new StaticRange({ startContainer: n, startOffset: Math.max(0, a - o), endContainer: n, endOffset: Math.min(n.length, b - o) }); got[name].push(r); } o += n.length; }
  for (const k in got) if (got[k].length) CSS.highlights.set(k, new Highlight(...got[k]));
}
drawAfter.push(() => {                                                                     // after every draw of the code
  if (!pv.on) return;
  if (cur !== pv.doc || pv.ln >= nLines || lineText(pv.ln, ta.value) !== pv.text) return pvClose(false);   // another file, or the line was changed by somebody else
  pvMask(); pvLit(true);
});

// ---- the canvas: the ticks of the arc, the light at the chosen field, the thread to the big one ----
function pvGlide(now) {                                                                    // the words stand still, the light goes to the chosen one: .24 of the way in a frame of 1/60 s
  pv.raf = 0; if (!pv.on) return; const to = pvOff(pv.k, pv.script.vars.length), dt = pv.last ? Math.min(.1, (now - pv.last) / 1e3) : 1 / 60; pv.last = now;
  pv.ky += (to - pv.ky) * (1 - .76 ** (dt * 60)); if (Math.abs(to - pv.ky) < .4) pv.ky = to; else pv.raf = requestAnimationFrame(pvGlide);
  pvInk();
}
function pvInk() {
  const n = pv.script.vars.length; if (!n) return;
  const c = $('pv').querySelector('canvas'), g = c.getContext('2d'), D = Math.min(2, devicePixelRatio || 1), W = innerWidth, H = innerHeight, light = SC().light;
  const hot = light ? light.acc.join() : '', warm = hot || '255,190,120', cold = light ? [1, 3, 5].map(i => parseInt(light.css.note.slice(i, i + 2), 16)).join() : '180,200,205', line = hot || '255,190,124', dot = hot || '255,200,140';
  g.setTransform(1, 0, 0, 1, 0, 0); g.clearRect(0, 0, c.width, c.height); g.setTransform(D, 0, 0, D, -pv.box[0] * D, -pv.box[1] * D);
  g.globalCompositeOperation = light ? 'source-over' : 'lighter'; g.lineCap = 'round';      // light added to paper is not seen
  const N = pvTicks(n);
  for (let i = -N; i <= N; i++) {
    const d = i * 7.2, p = pvArc(d), near = Math.exp(-(((d - pv.ky) / 20) ** 2)), m = i % 5 === 0;
    g.strokeStyle = `rgba(${near > .15 || m ? warm : cold},${Math.min(1, (m ? .5 : .26) + near * .6)})`; g.lineWidth = 1 + near * .5;
    g.beginPath(); g.moveTo(p[0] - 16, p[1]); g.lineTo(p[0] - 23 - (m ? 5 : 0) - near * 6, p[1]); g.stroke();
  }
  const p = pvArc(pv.ky), y = p[1] + 12, x1 = W * .60, y1 = H * .44 + 23, xm = x1 - 90;
  for (const [w, a] of [[4, .10], [1.2, .85]]) {
    const q = g.createLinearGradient(p[0], 0, x1, 0); q.addColorStop(0, `rgba(${line},0)`); q.addColorStop(.25, `rgba(${line},${a * .5})`); q.addColorStop(1, `rgba(${line},${a})`);
    g.strokeStyle = q; g.lineWidth = w; g.beginPath(); g.moveTo(p[0], y); g.lineTo(xm, y); g.bezierCurveTo(xm + 50, y, xm + 40, y1, x1, y1); g.stroke();
  }
  const x = p[0] - 12, r = 11, q = g.createRadialGradient(x, p[1], 0, x, p[1], r); q.addColorStop(0, `rgba(${dot},.95)`); q.addColorStop(.3, `rgba(${dot},.38)`); q.addColorStop(1, `rgba(${dot},0)`); g.fillStyle = q; g.fillRect(x - r, p[1] - r, r * 2, r * 2);
}

// ---- the hands ----
ta.addEventListener('click', e => {
  if (!lang.pkg || !pvMod(e) || ta.selectionStart !== ta.selectionEnd) return; const at = pvAt(e); if (!at) return;
  if (!pvSameScript(at.ln, at.script)) pvOpen(at.ln, at.script, Math.max(0, at.i)); else if (at.i >= 0) pvPick(at.i, true);
});
function pvPress(e) {                                                                      // a press while it is open: on the same script and on the words of the window the field keeps the keyboard; anywhere else the window goes
  const t = e.target; if (e.button) return;
  if ($('pv').contains(t)) { if (t.id !== 'pvVal') e.preventDefault(); return; }
  if (t === ta) { const at = pvMod(e) && pvAt(e); if (at && pvSameScript(at.ln, at.script)) e.preventDefault(); return; }
  if (!t.closest('button, input, textarea, select, a, iframe, [tabindex]')) { e.preventDefault(); pvClose(true); }   // what takes the keyboard closes it by itself (focusout)
}
$('pv').addEventListener('focusout', e => { if (pv.on && !$('pv').contains(e.relatedTarget) && document.hasFocus()) pvClose(false); });
$('pv').addEventListener('input', pvType);
$('pv').addEventListener('click', e => {
  if (!pv.on) return; const t = e.target, r = t.closest('.pv-r'), b = t.closest('[data-do]');
  if (r) pvPick(+r.dataset.i, true); else if (b) { if (b.dataset.do === 'esc') pvClose(true); else pvBack(true); }
  else if (t.id === 'pvWas') pvBack(false); else if (t.id === 'pvVal' && pv.script.vars[pv.k] && pv.script.vars[pv.k].kind === 'sw') pvToggle();
});
function pvWheel(e) {                                                                      // through the fields, not round; the code under it does not move
  if (e.ctrlKey || e.metaKey) return; e.preventDefault(); const n = pv.script.vars.length; pv.wheel += e.deltaMode ? e.deltaY * 16 : e.deltaY; if (Math.abs(pv.wheel) <= 40) return;
  const i = Math.max(0, Math.min(n - 1, pv.k + Math.sign(pv.wheel))); pv.wheel = 0; if (n && i !== pv.k) pvPick(i, true);
}
function pvKey(e) {                                                                        // from the common handler (typing.js); true: the key was ours
  if (!pv.on || e.isComposing) return false; const mod = e.metaKey || e.ctrlKey, k = e.key, n = pv.script.vars.length;
  if (e.altKey && !mod && /^(Key|Digit)/.test(e.code) || mod && !e.altKey && e.code === 'KeyE') { pvClose(true); return false; }   // the other windows and the size of the code: they do their own
  if (mod || e.altKey) return false; const f = pv.script.vars[pv.k];
  if (k === 'Escape') pvClose(true);
  else if (k === 'ArrowDown' || k === 'ArrowUp' || k === 'Enter' || k === 'Tab') { if (n) pvPick((pv.k + (k === 'ArrowUp' || k === 'Tab' && e.shiftKey ? n - 1 : 1)) % n, true); }
  else if (k === ' ' && f && f.kind === 'sw') pvToggle();
  else return false;
  e.preventDefault(); return true;
}
