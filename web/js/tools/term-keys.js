'use strict';
// ---- the keys of a terminal whose line is drawn by zsh itself (the server runs with BEACON_TERM=zle, termzle.go) ----
// Which terminal it is, the server says: the answer to "termopen" has live: true. Until then, and with live: false, nothing here works and
// terminal.js does all as before (tm.zle is not true). In this mode the page has no line of its own: #tmIn is an empty textarea at the caret,
// what is typed goes to "termkeys" at once and the field is cleared, so a password is never kept anywhere on the page.
// Characters come from input and compositionend (any layout, IME, dead keys), the rest from keydown: tmKey, called first of all by typing.js.

// the shell for the panel on screen. Asked again (another folder, another socket), the server takes the live one there or opens a new one
function tmOpen() {
  if (!online || tm.zle === false && tm.asked === ws) return;             // this server has said no
  let g = tm.v && tm.v.size();
  if (!tm.v) { const v = termView(tmLog, termScreen(80, 24)); g = v.size(); v.stop(); }   // only to measure: zsh must begin with the right width
  tm.asked = ws; tm.hold = tm.hold || [];                                 // its first events may come before the answer
  call('termopen', { ...g }).then(r => {
    if (!r.live) { tm.zle = tm.zle || false; return; }
    if (!tm.zle) tmZle(g || { cols: 80, rows: 24 }); else if (g) { tm.grid = g; tm.v.resize(g.cols, g.rows); }
    if (r.fresh) { tmState(false); tm.dead = false; tm.v.over(); tm.v.line(null); tm.v.quiet(true); }
    tm.cwd = r.cwd || tm.cwd; tmPaint();
  }).catch(e => { tm.asked = null; if (tm.zle && online) { tm.dead = true; tmSay('оболочка не запустилась · Enter — ещё раз', 'err'); } })
    .then(() => { const w = tm.hold || []; tm.hold = null; for (const o of w) onTerm(o); });
}

// from the line of the page to the field at the caret. The old field goes away with its handlers; what was typed into it is not lost
function tmZle(g) {
  const old = tmIn, had = document.activeElement === old, draft = old.value, f = document.createElement('textarea');
  f.id = 'tmIn'; f.rows = 1; f.spellcheck = false; f.setAttribute('aria-label', 'Терминал');
  for (const a of ['autocomplete', 'autocapitalize', 'autocorrect']) f.setAttribute(a, 'off');
  if (tm.v) tmLive(false);
  tmMenu(null); old.remove(); tmIn = f; tmLog.textContent = ''; tm.line = null; tm.carry = '';
  tm.zle = true; tm.grid = g; tmEl.classList.add('zle');
  tm.v = termView(tmLog, termScreen(g.cols, g.rows, { limit: 1500 }), { cell: () => tmRefit(), parsed: tmTaken, answer: tmKeys, field: f });
  tm.v.root.appendChild(f); tm.v.show(tm.on);
  f.addEventListener('input', e => { if (!e.isComposing) tmTyped(); });
  f.addEventListener('compositionend', tmTyped);
  f.addEventListener('paste', e => { e.preventDefault(); tmPaste(e.clipboardData ? e.clipboardData.getData('text/plain') : ''); });
  f.addEventListener('focus', tmPaint); f.addEventListener('blur', tmPaint);
  f.addEventListener('keydown', e => { if (e.key === 'Escape' && !e.isComposing) { e.preventDefault(); if (cur) ta.focus({ preventScroll: true }); else f.blur(); } });   // only Esc at the prompt gets here
  if (had) f.focus({ preventScroll: true });
  if (draft) tmType(draft);
}

// ---- to the shell
function tmKeys(s) {
  call('termkeys', { s }).catch(e => { if (e && e.message === 'input full' && !tm.full) { tm.full = true; tmSay('не отправлено: программа не читает ввод', 'err'); } });   // said once per command
}
function tmType(s) { if (tm.dead) return; tmKeys(s); tmBottom(); }
function tmTyped() {
  const s = tmIn.value; if (!s) return; tmIn.value = '';
  if (/[\x00-\x1f]/.test(s)) return tmPaste(s);                           // lines put in by something other than the keyboard
  tmType(s); if (!tm.hide) { energy = Math.min(1, energy + .22); kick(); }
}
// a paste is text: control characters are dropped, so it can neither close its own brackets nor press the hidden keys of the server (^X^_, ^X^^)
function tmPaste(s) {
  s = s.replace(/\r?\n/g, '\r').replace(/[\x00-\x08\x0b\x0c\x0e-\x1f\x7f-\x9f]/g, ''); if (!s || tm.dead) return;
  if (tm.v.pasting()) s = '\x1b[200~' + s + '\x1b[201~';
  for (const part of s.match(/[^]{1,60000}/gu)) tmKeys(part);             // termkeys takes up to 256K bytes at a time
  tmBottom();
}

// ---- a key as the bytes a terminal sends for it; null: not a key of the terminal (a character, or Beacon's own)
const TM_LET = { ArrowUp: 'A', ArrowDown: 'B', ArrowRight: 'C', ArrowLeft: 'D', Home: 'H', End: 'F' }, TM_NUM = { Insert: 2, Delete: 3, PageUp: 5, PageDown: 6 };
const TM_CTRL = { Space: '\x00', BracketLeft: '\x1b', Backslash: '\x1c', BracketRight: '\x1d', Slash: '\x1f' };
function tmBytes(e) {
  const k = e.key, alt = e.altKey, ctrl = e.ctrlKey, shift = e.shiftKey, mod = 1 + (shift ? 1 : 0) + (alt ? 2 : 0) + (ctrl ? 4 : 0);
  if (e.metaKey) return null;
  if (k === 'Escape') return mod === 1 && (tm.busy || tm.fg) ? '\x1b' : null;   // at the prompt: back to the code
  if (k === 'Enter') return alt ? '\x1b\r' : '\r';
  if (k === 'Tab') return ctrl || alt ? null : shift ? '\x1b[Z' : '\t';
  if (k === 'Backspace') return (alt ? '\x1b' : '') + (ctrl ? '\x08' : '\x7f');
  if (TM_LET[k]) {
    if (alt && !ctrl && !shift && (k === 'ArrowLeft' || k === 'ArrowRight')) return k === 'ArrowLeft' ? '\x1bb' : '\x1bf';   // by words, as zsh has it from the start
    return mod > 1 ? '\x1b[1;' + mod + TM_LET[k] : (tm.v.app() ? '\x1bO' : '\x1b[') + TM_LET[k];
  }
  if (TM_NUM[k]) return '\x1b[' + TM_NUM[k] + (mod > 1 ? ';' + mod : '') + '~';
  if (!ctrl || alt || shift) return null;                                 // Ctrl+Shift+V off a Mac: the browser's paste
  const m = /^Key([A-Z])$/.exec(e.code); return m ? String.fromCharCode(m[1].charCodeAt(0) - 64) : TM_CTRL[e.code] || null;   // by the place of the key: a Russian layout too
}
function tmKey(e) {
  if (!tm.zle || e.target !== tmIn || e.isComposing || e.keyCode === 229) return false;
  const s = tmBytes(e); if (s === null) return false;
  e.preventDefault(); e.stopImmediatePropagation();
  if (!tm.dead) tmType(s); else if (s === '\r' && !e.repeat) tmOpen();
  return true;
}

// ---- from the shell: the events of termzle.go. "busy" is only for the look, the screensaver, the branch and Esc: keys go to the shell always
function tmState(busy) { tm.busy = busy; tm.fg = tm.hide = tm.full = false; }
function tmEvent(o) {
  if (o.k === 'out') return tm.v.feed(o.s);
  if (o.cwd) tm.cwd = o.cwd;
  if (o.k === 'begin') { tmState(true); tm.v.quiet(false); }
  else if (o.k === 'hide') tm.hide = !!o.on;
  else if (o.k === 'fg') tm.fg = !!o.on;
  else if (o.k === 'prompt') { tmState(false); tm.v.quiet(true); }
  else if (o.k === 'end') {                                               // the prompt is not drawn yet: here is the place for the code. 130: Ctrl+C, 146 and 148: Ctrl+Z
    tmState(false); tm.v.over(); if (o.code && ![130, 146, 148].includes(o.code)) tmSay('✘ ' + o.code, 'err');
    tm.v.quiet(true); readBranch(); headsRefresh(true);
  }
  else if (o.k === 'gone') { tmState(false); tm.dead = true; tm.v.over(); tmSay('оболочка завершилась · Enter откроет новую', 'note'); }
  tmPaint();
}
