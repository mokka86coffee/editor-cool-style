'use strict';
// ---- terminal: one command at a time through the shell, the output engraved on the right ----
const tm = { on: false, busy: false, run: 0, cwd: '', line: null, carry: '', hist: [], hi: -1, draft: '', fx: new Map(), fxT: 0 };
const tmEl = $('term'), tmLog = $('tmLog'), tmIn = $('tmIn');
try { tm.hist = JSON.parse(localStorage.getItem('beacon-term-h') || '[]').filter(x => typeof x === 'string').slice(-200); } catch (e) {}
const tmPrompt = () => (tm.cwd.replace(/[\\/]+$/, '').split(/[\\/]/).pop() || tm.cwd || '~') + ' ❯ ';
function tmPaint() {
  const v = tmIn.value, p = Math.min(tmIn.selectionStart == null ? v.length : tmIn.selectionStart, v.length);
  $('tmPs').textContent = tm.busy ? '' : tmPrompt(); $('tmA').textContent = tm.busy ? '' : v.slice(0, p); $('tmCur').textContent = tm.busy ? ' ' : (v[p] || ' '); $('tmB').textContent = tm.busy ? '' : v.slice(p + 1);
  tmEl.classList.toggle('busy', tm.busy); tmEl.classList.toggle('focus', document.activeElement === tmIn);
}
function tmBottom() { tmEl.scrollTop = tmEl.scrollHeight; tmEl.style.setProperty('--top', tmEl.scrollTop > 2 ? '34px' : '0px'); }
function tmAdd(text, cls) { const d = document.createElement('div'); d.className = 'tl new' + (cls ? ' ' + cls : ''); d.textContent = text; tmLog.appendChild(d); while (tmLog.childElementCount > 1500) tmLog.firstChild.remove(); return d; }
// a finished line is "decoded": the tail is noise for a few frames, then the real text
const TMG = 'ｱｲｳｴｵｶｷｸｹｺ0123456789<>=+*/#$%&';
function tmFx(el, text, glyphs) { if (still || text.length < 2 || text.length > 160 || tm.fx.size > 40) return; tm.fx.set(el, [text, 0, glyphs || TMG]); if (!tm.fxT) tm.fxT = setInterval(tmFxStep, 34); }
function tmFxStep() {
  for (const [el, st] of tm.fx) {
    const t = st[0]; st[1] += Math.max(2, Math.ceil(t.length / 7));
    if (st[1] >= t.length || !el.isConnected) { el.textContent = t; tm.fx.delete(el); continue; }
    let tail = ''; for (let i = st[1]; i < t.length; i++) tail += t[i] === ' ' || t[i] === '\t' ? t[i] : st[2][Math.random() * st[2].length | 0];
    el.textContent = t.slice(0, st[1]) + tail;
  }
  if (!tm.fx.size) { clearInterval(tm.fxT); tm.fxT = 0; }
}
function tmWrite(text) {
  text = tm.carry + text; tm.carry = '';
  const cut = text.match(/\x1b[^a-zA-Z\x07]{0,40}$/); if (cut) { tm.carry = cut[0]; text = text.slice(0, cut.index); }
  text = text.replace(/\x1b\[[0-9;?]*[ -\/]*[@-~]|\x1b\][^\x07\x1b]*(?:\x07|\x1b\\)|\x1b[@-Z\\-_]|[\x00-\x08\x0b\x0c\x0e-\x1f]/g, '');
  const parts = text.split('\n'), many = parts.length > 30;
  for (let i = 0; i < parts.length; i++) {
    let s = parts[i]; const last = i === parts.length - 1;
    if (!last && s.endsWith('\r')) s = s.slice(0, -1);
    const r = s.lastIndexOf('\r'); let over = false; if (r >= 0) { s = s.slice(r + 1); over = true; }      // a progress line rewrites itself
    if (last && s === '' && !over) break;
    if (!tm.line) { tm.line = tmAdd('', ''); tm.line._t = ''; }
    tm.line._t = (over ? '' : tm.line._t) + s; tm.fx.delete(tm.line); tm.line.textContent = tm.line._t;
    if (!last) { if (!many && !over) tmFx(tm.line, tm.line._t); tm.line = null; }
  }
  tmBottom();
}
function tmAdopt(run) { tm.run = run; const early = tm.early || []; tm.early = null; for (const o of early) if (o.run === run) onTerm(o); }   // what the run printed before its number reached the page is not lost
function onTerm(o) {
  if (o.run > tm.run) { (tm.early = tm.early || []).push(o); if (tm.early.length > 400) tm.early.shift(); return; }
  if (o.run !== tm.run) return;
  if (o.k === 'out') return tmWrite(o.s);
  tm.line = null; tm.carry = ''; tm.busy = false; tm.cwd = o.cwd || tm.cwd; tmIn.readOnly = false;
  if (tm.recwd) { tm.recwd = false; tmCwd(); }   // the folder changed while the command ran: its end names the old folder
  if (o.killed) tmAdd('^C', 'note'); else if (o.code) tmAdd('✘ ' + o.code, 'err');
  tmPaint(); tmBottom(); readBranch(); headsRefresh(true);
}
async function tmRun(cmd) {
  tmAdd('', 'cmd').innerHTML = '<b></b>'; const row = tmLog.lastChild; row.firstChild.textContent = tmPrompt(); row.appendChild(document.createTextNode(cmd));
  tmIn.value = ''; tm.hi = -1; tm.draft = '';
  if (!cmd) { tmPaint(); return tmBottom(); }
  if (tm.hist[tm.hist.length - 1] !== cmd) { tm.hist.push(cmd); tm.hist = tm.hist.slice(-200); try { localStorage.setItem('beacon-term-h', JSON.stringify(tm.hist)); } catch (e) {} }
  if (cmd === 'clear' || cmd === 'cls') { tmLog.textContent = ''; tm.line = null; tmPaint(); return tmBottom(); }
  if (cmd === 'exit') { tmPaint(); return termToggle(false); }
  tm.busy = true; tmIn.readOnly = true; tm.line = null; tmPaint(); tmBottom();
  try { const r = await call('term', { text: cmd }); tmAdopt(r.run); }
  catch (e) { if (!tm.busy) return; tm.busy = false; tmIn.readOnly = false; tmAdd(online ? 'не запустилось: ' + (e && (ERR[e.message] || e.message) || 'ошибка') : offMsg(), 'err'); tmPaint(); tmBottom(); }
}
function tmCwd() { if (online && !tm.busy) call('term', { text: '' }).then(r => { tm.cwd = r.cwd || ''; tmPaint(); }).catch(() => {}); }
function termToggle(on, quiet) {
  if (on === undefined) on = !(tm.on && document.activeElement === tmIn);      // open → focus → close
  if (on && !quiet && toolStop(false, true)) return;   // quiet: the terminal of the last visit, opened while the page loads, before the socket
  if (on && edFull) setEdH(0);                                         // the code area over the whole window steps back to its first height
  if (on && !tm.cwd) tmCwd();
  tm.on = on; tmEl.hidden = !on; hero.classList.toggle('term-on', on); $('termBtn').classList.toggle('on', on);
  try { localStorage.setItem('beacon-term', on ? '1' : '0'); } catch (e) {}
  if (on) { if (!quiet) tmIn.focus({ preventScroll: true }); tmPaint(); tmBottom(); } else if (cur) ta.focus({ preventScroll: true });
  draw();
}
$('termBtn').addEventListener('click', () => termToggle(!tm.on));
{ let was = '1'; try { was = localStorage.getItem('beacon-term') || '1'; } catch (e) {} if (was !== '0' && innerWidth > 860) termToggle(true, true); }      // it is there from the start, unless it was closed last time
tmEl.addEventListener('mouseup', () => { if (String(getSelection()) === '') tmIn.focus({ preventScroll: true }); });
tmEl.addEventListener('scroll', () => tmEl.style.setProperty('--top', tmEl.scrollTop > 2 ? '34px' : '0px'), { passive: true });
for (const ev of ['input', 'keyup', 'click', 'select', 'focus', 'blur']) tmIn.addEventListener(ev, tmPaint);
document.addEventListener('selectionchange', () => { if (document.activeElement === tmIn) tmPaint(); });
tmIn.addEventListener('input', () => { energy = Math.min(1, energy + .22); kick(); });
tmIn.addEventListener('keydown', e => {
  if (e.isComposing) return;
  const ctrl = e.ctrlKey && !e.metaKey && !e.altKey;
  if (ctrl && e.code === 'KeyC' && (tm.busy || tmIn.selectionStart === tmIn.selectionEnd)) { e.preventDefault(); if (tm.busy) call('termkill').catch(() => {}); else if (tmIn.value) { tmAdd('', 'cmd note').textContent = tmPrompt() + tmIn.value + '^C'; tmIn.value = ''; tm.hi = -1; tmPaint(); tmBottom(); } }
  else if (ctrl && e.code === 'KeyL') { e.preventDefault(); tmLog.textContent = ''; tm.line = null; tmBottom(); }
  else if (e.key === 'Escape') { e.preventDefault(); if (cur) ta.focus({ preventScroll: true }); else tmIn.blur(); }
  else if (e.key === 'Tab') e.preventDefault();
  else if (tm.busy) return;
  else if (e.key === 'Enter') { e.preventDefault(); tmRun(tmIn.value.trim()); }
  else if (e.key === 'ArrowUp' || e.key === 'ArrowDown') {
    e.preventDefault(); if (!tm.hist.length) return;
    if (tm.hi < 0) { if (e.key === 'ArrowDown') return; tm.draft = tmIn.value; tm.hi = tm.hist.length; }
    tm.hi += e.key === 'ArrowUp' ? -1 : 1;
    if (tm.hi >= tm.hist.length) { tm.hi = -1; tmIn.value = tm.draft; } else { tm.hi = Math.max(0, tm.hi); tmIn.value = tm.hist[tm.hi]; }
    tmIn.setSelectionRange(tmIn.value.length, tmIn.value.length); tmPaint();
  }
});
