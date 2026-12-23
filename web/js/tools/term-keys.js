'use strict';
// ---- the keys of a terminal whose line is drawn by zsh itself (zsh on a Mac or Linux, termzle.go) ----
// Which terminal it is, the server says: the answer to "termopen" has live: true. Until then, and with live: false, nothing here works and
// terminal.js does all as before (tm.zle is not true). In this mode the page has no line of its own: #tmIn is an empty textarea at the caret,
// what is typed goes to "termkeys" at once and the field is cleared, so a password is never kept anywhere on the page.
// Characters come from input and compositionend (any layout, IME, dead keys), the rest from keydown: tmKey, called first of all by typing.js.

// the shell for the panel on screen; a panel never shown has none. Asked again (another folder, the window in front again), the server takes the
// live one there. A new one: with a new socket by itself, on the same one only with force (Enter, the panel opened)
function tmOpen(force) {
  if (!online || tm.zle === false && tm.asked === ws) return;             // this server has said no
  if (tm.dead && tm.asked === ws && !force || !tm.on && (!tm.zle || tm.dead)) return;
  let g = tm.v && tm.v.size() || tm.zle && tm.grid;
  if (!tm.v) { const v = termView(tmLog, termScreen(80, 24)); g = v.size(); v.stop(); }   // only to measure: zsh must begin with the right width
  if (tm.zle && g) { tm.grid = g; tm.v.resize(g.cols, g.rows); }          // before zsh draws for it
  const n = tm.asks = (tm.asks || 0) + 1;                                 // only the last question counts: another folder may be on its way
  tm.asked = ws; tm.hold = tm.hold || [];                                 // its first events may come before the answer
  call('termopen', { ...g }).then(r => {
    if (r.fresh && tm.hold) { const i = tm.hold.findIndex(o => o.k === 'gone'); if (i >= 0) tm.hold.splice(i, 1); }   // the end of the shell before, told just ahead of this answer: the new one lives
    tm.fresh = tm.fresh || r.fresh; if (n !== tm.asks) return;            // the new shell may be the answer to the question before
    if (!r.live) return tmPlain();
    if (!tm.zle) tmZle(g || { cols: 80, rows: 24 });
    if (tm.fresh || tm.dead) { tm.fresh = false; tmState(false); tm.vi = tm.dead = false; tm.v.over(); tm.v.line(null); tm.v.quiet(true); }
    tm.cwd = r.cwd || tm.cwd; const s = tm.ahead || []; tm.ahead = null; if (!tm.dead) for (const [k, end] of s) tmKeys(k, end); tmPaint(); tmRefit();
  }).catch(e => {
    if (n !== tm.asks) return; tm.asked = tm.ahead = null; if (!online) return;
    if (tm.zle) { tm.dead = true; tmSay('оболочка не запустилась · Enter — ещё раз', 'err'); } else tmFirst();
  }).then(() => { if (n !== tm.asks) return; const w = tm.hold || []; tm.hold = null; for (const o of w) onTerm(o); });
}
// no shell with a line of its own here: the line of the page, back in its place if it was put away
function tmPlain() {
  tm.ahead = null; tmFirst(); if (!tm.zle) { tm.zle = false; return tmPaint(); }
  const had = document.activeElement === tmIn; tmState(false); tm.zle = tm.dead = false; tm.pasting = tm.grid = null;
  tm.v.stop(); tm.v = tm.m = null; tmWiden(); tmIn.remove(); tmIn = tm.field; $('tmRow').insertBefore(tmIn, tmMenuEl); tmEl.classList.remove('zle', 'hide');
  if (had) tmIn.focus({ preventScroll: true }); tm.cwd = ''; tmCwd();
}

// the command entered before the first answer was refused, and there is no zsh to type it into
function tmFirst() { if (tm.first && tm.refused && tm.busy) { tm.busy = tm.wait = false; tmSay('не запустилось: команда не принята', 'err'); tmPaint(); } tm.first = null; tm.refused = false; }

// from the line of the page to the field at the caret. The old field goes away with its handlers; what was typed into it is not lost
function tmZle(g) {
  const old = tmIn, had = document.activeElement === old, draft = old.value, f = document.createElement('textarea');
  f.id = 'tmIn'; f.rows = 1; f.spellcheck = false; f.setAttribute('aria-label', 'Терминал');
  for (const a of ['autocomplete', 'autocapitalize', 'autocorrect']) f.setAttribute(a, 'off');
  if (tm.v) tmLive(false); tm.field = old; old.value = ''; tm.busy = tm.wait = false;
  tmMenu(null); old.remove(); tmIn = f; tmLog.textContent = ''; tm.line = null; tm.carry = '';
  tm.zle = true; tm.grid = g; tmEl.classList.add('zle');
  tm.m = termScreen(g.cols, g.rows, { limit: 1500 });
  tm.v = termView(tmLog, tm.m, { cell: () => tmRefit(), parsed: tmTaken, answer: s => tmKeys(s), wide: tmWide, field: f });
  tm.v.root.appendChild(f); tm.v.show(tm.on); tmEl.classList.remove('busy');
  f.addEventListener('input', e => { if (!e.isComposing) tmTyped(); });
  f.addEventListener('compositionend', tmTyped);
  f.addEventListener('paste', e => { e.preventDefault(); tmPaste(e.clipboardData ? e.clipboardData.getData('text/plain') : ''); });
  f.addEventListener('focus', () => { tmPaint(); tmLook('\x1b[I'); }); f.addEventListener('blur', () => { tmPaint(); tmLook('\x1b[O'); });
  f.addEventListener('keydown', e => { if (e.key === 'Escape' && !e.isComposing) { e.preventDefault(); if (cur) ta.focus({ preventScroll: true }); else f.blur(); } });   // only Esc at the prompt gets here
  if (had) f.focus({ preventScroll: true });
  if (tm.first) tmKeys(tm.first + '\r'); tm.first = null;               // entered before this answer came
  if (draft) tmKeys(draft);
}

// ---- to the shell
// while a paste goes in pieces, and while a new shell is on its way, what is typed waits for its turn. Ctrl+C does not wait: it ends the paste, and the
// closing bracket goes before it, on its own: a program that takes keys as they are (vim) would have the \x03 for text of the paste and wait on.
// end: the closing bracket of a paste, not to be lost when s is cut into pieces
function tmKeys(s, end = '') {
  if (tm.dead) { if (tm.hold) (tm.ahead = tm.ahead || []).push([s, end]); return; }
  if (tm.pasting) { if (s !== '\x03') return void tm.pasting.push([s, end]); const e = tm.pasting.end; tm.pasting = null; if (e) tmKeys(e); }
  if (s.length > 60000) return void tmPieces(s, end);                     // termkeys takes up to 256K bytes at a time
  call('termkeys', { s: s + end }).catch(e => { if (e && e.message === 'input full') tmFull(); });
}
function tmFull() { if (!tm.full) { tm.full = true; tmSay('не отправлено: программа не читает ввод', 'err'); } }   // said once per command
// a paste too big for one message: a piece goes when the one before is taken in. A full shell ends it, but the closing bracket is sent till it gets
// in: without it zsh would take all that is typed later for the paste
async function tmPieces(s, end) {
  const wait = tm.pasting = Object.assign([], { end }), sent = async p => { try { await call('termkeys', { s: p }); return true; } catch (e) { if (e.message !== 'input full') throw e; tmFull(); return false; } };
  try {
    let some = false;
    for (const p of s.match(/[^]{1,60000}/gu)) { if (tm.pasting !== wait) return; if (!await sent(p)) break; some = true; }
    while (end && some && tm.pasting === wait && !await sent(end)) await new Promise(r => setTimeout(r, 200));
  } catch (e) {}                                                          // the shell or the socket is gone
  if (tm.pasting === wait) { tm.pasting = null; for (const [k, e] of wait) tmKeys(k, e); }
}
function tmLook(s) { if (tm.m && tm.m.focus && !tm.dead && (tm.busy || tm.fg)) tmKeys(s); }   // the focus came or went, for a program that asked (?1004); at the prompt nobody waits for it
function tmType(s) { tmKeys(s); tmBottom(); }
function tmTyped() {
  const s = tmIn.value; if (!s) return; tmIn.value = '';
  if (/[\x00-\x1f]/.test(s)) return tmPaste(s);                           // lines put in by something other than the keyboard
  tmType(s); if (!tm.hide) { energy = Math.min(1, energy + .22); kick(); }
}
// a paste is text: control characters are dropped, so it can neither close its own brackets nor press the hidden keys of the server (^X^_, ^X^^)
function tmPaste(s) {
  s = s.replace(/\x1b\[20[01]~/g, '').replace(/\r?\n/g, '\r').replace(/[\x00-\x08\x0b\x0c\x0e-\x1f\x7f-\x9f]/g, ''); if (!s) return;
  const open = tm.dead || tm.v.pasting() ? '\x1b[200~' : '', end = open && '\x1b[201~';
  tmKeys(open + s, end); tmBottom();
}

// ---- a key as the bytes a terminal sends for it; null: not a key of the terminal (a character, or Beacon's own)
const TM_LET = { ArrowUp: 'A', ArrowDown: 'B', ArrowRight: 'C', ArrowLeft: 'D', Home: 'H', End: 'F' }, TM_NUM = { Insert: 2, Delete: 3, PageUp: 5, PageDown: 6 };
const TM_F = { F1: '\x1bOP', F2: '\x1bOQ', F3: '\x1bOR', F4: '\x1bOS', F5: '\x1b[15~', F6: '\x1b[17~', F7: '\x1b[18~', F8: '\x1b[19~', F9: '\x1b[20~', F10: '\x1b[21~', F11: '\x1b[23~' };   // F12 is Beacon's: the declaration of a name (typing.js)
const TM_CTRL = { Space: '\x00', BracketLeft: '\x1b', Backslash: '\x1c', BracketRight: '\x1d', Slash: '\x1f' };
function tmBytes(e) {
  const k = e.key, alt = e.altKey, ctrl = e.ctrlKey, shift = e.shiftKey, mod = 1 + (shift ? 1 : 0) + (alt ? 2 : 0) + (ctrl ? 4 : 0);
  if (e.metaKey) return null;
  if (k === 'Escape') return mod === 1 && !tm.dead && (tm.busy || tm.fg || tm.vi) ? '\x1b' : null;   // at the prompt: back to the code, unless zsh has the vi keys
  if (k === 'Enter') return alt ? '\x1b\r' : '\r';
  if (k === 'Tab') return ctrl || alt ? null : shift ? '\x1b[Z' : '\t';
  if (k === 'Backspace') return (alt ? '\x1b' : '') + (ctrl ? '\x08' : '\x7f');
  if (TM_F[k]) return mod === 1 ? TM_F[k] : !tm.m.alt ? null : TM_F[k].length === 3 ? '\x1b[1;' + mod + TM_F[k][2] : TM_F[k].slice(0, -1) + ';' + mod + '~';   // with modifiers only for a full-screen program, else the browser's
  if (TM_LET[k]) {
    if (alt && !ctrl && !shift && !tm.m.alt && (k === 'ArrowLeft' || k === 'ArrowRight')) return k === 'ArrowLeft' ? '\x1bb' : '\x1bf';   // by words, as zsh has it from the start; a full-screen program gets the arrow with its modifier
    return mod > 1 ? '\x1b[1;' + mod + TM_LET[k] : (tm.v.app() ? '\x1bO' : '\x1b[') + TM_LET[k];
  }
  if (k === 'Insert' && !ED_MAC && !alt && ctrl !== shift) return null;   // there it is copy and paste of the browser
  if (TM_NUM[k]) return '\x1b[' + TM_NUM[k] + (mod > 1 ? ';' + mod : '') + '~';
  if (ctrl && shift && !alt && (e.code === 'Digit6' || e.code === 'Minus')) return e.code === 'Minus' ? '\x1f' : '\x1e';   // ^_ and ^^
  if (!ctrl || alt || shift) return null;                                 // Ctrl+Shift+V off a Mac: the browser's paste
  const m = /^Key([A-Z])$/.exec(e.code); return m ? String.fromCharCode(m[1].charCodeAt(0) - 64) : TM_CTRL[e.code] || null;   // by the place of the key: a Russian layout too
}
// output selected with the mouse leaves the focus on the page: a key for the shell, a character or Cmd+V takes it back to the field, and the selection is over
function tmBack(e) {
  if (e.defaultPrevented || tm.dead || !tm.on || document.activeElement !== document.body || !tm.v.picked()) return false;
  if (e.ctrlKey && !ED_MAC && e.code === 'KeyC') return false;            // off a Mac it copies
  const put = !e.altKey && (e.metaKey || e.ctrlKey ? e.code === 'KeyV' && (ED_MAC ? e.metaKey : e.shiftKey) : e.key.length === 1);
  if (!put && tmBytes(e) === null) return false;
  tmIn.focus({ preventScroll: true }); return true;
}
function tmKey(e) {
  if (!tm.zle || e.isComposing || e.keyCode === 229 || e.target !== tmIn && !tmBack(e)) return false;
  const s = tmBytes(e); if (s === null || tm.dead && !tm.hold && TM_F[e.key]) return false;   // no shell to take it: F5 reloads the tab, F11 is the browser's
  e.preventDefault(); e.stopImmediatePropagation();
  if (!tm.dead || tm.hold) tmType(s); else if (s === '\r' && !e.repeat) tmOpen(true);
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
  else if (o.k === 'cwd' && o.bad) flash('терминал остался в своей папке', true);   // exec zsh: Beacon cannot lead that shell
  else if (o.k === 'prompt') { tmState(false); tm.vi = !!o.vi; tm.v.quiet(true); }
  else if (o.k === 'end') {                                               // the prompt is not drawn yet: here is the place for the code. 130: Ctrl+C, 146 and 148: Ctrl+Z
    tmState(false); tm.vi = !!o.vi; tm.v.over(); if (o.code && ![130, 146, 148].includes(o.code)) tmSay('✘ ' + o.code, 'err');
    tm.v.quiet(true); readBranch(); headsRefresh(true);
  }
  else if (o.k === 'gone') {                                              // no why: exit or Ctrl+D, the panel goes too and the next one opened has a new shell
    tmDead(); if (o.why) tmSay('оболочка завершилась · Enter откроет новую', 'note'); else if (tm.on) termToggle(false, document.activeElement !== tmIn);
  }
  tmPaint();
}
function tmDead() { tmState(false); tm.dead = true; tm.vi = false; tm.pasting = null; tm.v.over(); }
// the socket has closed, the session went to another tab or the folder is away (haltRuns in net.js): the shell of the tab has ended with it. Said once, a
// socket that cannot get through closes again and again. The next one opens a new shell, a panel out of sight does it when shown
function tmHalt(why) {
  clearTimeout(tm.fitT); tm.asks++; tm.hold = tm.ahead = tm.asked = null; tm.fresh = false; if (tm.dead) return;
  const busy = tm.busy; tmDead(); tmSay(why + (busy ? ' · команда остановлена' : ' · оболочка закрыта'), busy ? 'err' : 'note'); tmPaint(); tmBottom(true);
}
