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
  if (!tm.v) g = termSize(tmLog);                                         // zsh must begin with the right width
  if (tm.zle && g) { tm.grid = g; tm.v.resize(g.cols, g.rows); }          // before zsh draws for it
  const n = tm.asks = (tm.asks || 0) + 1;                                 // only the last question counts: another folder may be on its way
  tm.asked = ws; tm.hold = tm.hold || [];                                 // its first events may come before the answer
  if (tm.sh !== 'live') tmSet(tm.kind, 'opening');
  call('termopen', { ...g }).then(r => {
    if (r.fresh && tm.hold) { const i = tm.hold.findIndex(o => o.k === 'gone'); if (i >= 0) tm.hold.splice(i, 1); }   // the end of the shell before, told just ahead of this answer: the new one lives
    tm.fresh = tm.fresh || r.fresh; if (n !== tm.asks) return;            // the new shell may be the answer to the question before
    if (!r.live) return tmPlain();
    if (!tm.zle) tmZle(g || { cols: 80, rows: 24 });
    if (tm.fresh || tm.dead) { tm.fresh = false; tmState(false); tmSet('zle', 'live'); tm.vi = false; tm.v.over(); tm.v.line(null); tm.v.quiet(true); }
    tm.cwd = r.cwd || tm.cwd; const s = tm.ahead || []; tm.ahead = null; if (!tm.dead) for (const [k, end] of s) tmKeys(k, end); tmPaint(); tmRefit();
  }).catch(e => {
    if (n !== tm.asks) return; tm.asked = tm.ahead = null; if (online || tm.sh === 'opening') tmSet(tm.kind, tm.zle ? 'dead' : 'none'); if (!online) return;
    if (tm.zle) { tmSay('оболочка не запустилась · Enter — ещё раз', 'err'); } else tmFirst();
  }).then(() => { if (n !== tm.asks) return; const w = tm.hold || []; tm.hold = null; for (const o of w) onTerm(o); });
}
// no shell with a line of its own here: the line of the page, back in its place if it was put away
function tmPlain() {
  tm.ahead = null; tmFirst(); if (!tm.zle) { tmSet(tm.v ? 'shell' : 'line', 'none'); return tmPaint(); }
  const had = document.activeElement === tmIn; tmState(false); tmSet('line', 'none'); tm.pasting = tm.grid = null;
  tm.v.stop(); tmView(null); tm.m = null; tmMouse(false); tmWiden(); tmIn.remove(); tmIn = tm.field; $('tmRow').insertBefore(tmIn, tmMenuEl); tmEl.classList.remove('zle', 'hide');
  if (had) tmIn.focus({ preventScroll: true }); tm.cwd = ''; tmCwd();
}

// the command entered before the first answer was refused, and there is no zsh to type it into
function tmFirst() { if (tm.first && tm.first.refused && tm.busy) { tm.busy = tm.wait = false; tmSay('не запустилось: команда не принята', 'err'); tmPaint(); } tm.first = null; }

// from the line of the page to the field at the caret. The old field goes away with its handlers; what was typed into it is not lost
function tmZle(g) {
  const old = tmIn, had = document.activeElement === old, draft = old.value, f = document.createElement('textarea');
  f.id = 'tmIn'; f.rows = 1; f.spellcheck = false; f.setAttribute('aria-label', 'Терминал');
  for (const a of ['autocomplete', 'autocapitalize', 'autocorrect']) f.setAttribute(a, 'off');
  if (tm.v) tmLive(false); tm.field = old; old.value = ''; tm.busy = tm.wait = false;
  tmMenu(null); old.remove(); tmIn = f; tmLog.textContent = ''; tm.line = null; tm.carry = '';
  tmSet('zle', 'live'); tm.grid = g; tmEl.classList.add('zle');
  tm.m = termScreen(g.cols, g.rows, { limit: 1500 });
  tmView(termView(tmLog, tm.m, { cell: () => tmRefit(), parsed: tmTaken, answer: s => tmKeys(s), wide: tmWide, mouse: tmMouse, field: f }));
  tm.v.root.appendChild(f); tm.v.show(tm.on); tmEl.classList.remove('busy');
  f.addEventListener('input', e => { if (!e.isComposing) tmTyped(); });
  f.addEventListener('compositionend', tmTyped);
  f.addEventListener('paste', e => { e.preventDefault(); tmPaste(e.clipboardData ? e.clipboardData.getData('text/plain') : ''); });
  f.addEventListener('focus', () => { tmPaint(); tmLook('\x1b[I'); }); f.addEventListener('blur', () => { tmPaint(); tmLook('\x1b[O'); });
  f.addEventListener('keydown', e => { if (e.key === 'Escape' && !e.isComposing) { e.preventDefault(); if (cur) ta.focus({ preventScroll: true }); else f.blur(); } });   // only Esc at the prompt gets here
  if (had) f.focus({ preventScroll: true });
  if (tm.first) tmKeys(tm.first.cmd + '\r'); tm.first = null;               // entered before this answer came
  if (draft) tmKeys(draft);
}

// ---- to the shell
// while a paste goes in pieces, and while a new shell is on its way, what is typed waits for its turn. Ctrl+C does not wait: it ends the paste, and the
// closing bracket goes before it, on its own: a program that takes keys as they are (vim) would have the \x03 for text of the paste and wait on.
// end: the closing bracket of a paste, not to be lost when s is cut into pieces
function tmKeys(s, end = '') {
  if (tm.dead) { if (tm.sh === 'opening') (tm.ahead = tm.ahead || []).push([s, end]); return; }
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
  if (typeof pocketUnder === 'function' && pocketUnder(e)) return false;  // Backspace over a card of the pocket throws the card away
  const put = !ED_MAC && e.key === 'Insert' && e.shiftKey && !e.ctrlKey && !e.altKey && !e.metaKey || !e.altKey && (e.metaKey || e.ctrlKey ? e.code === 'KeyV' && (ED_MAC ? e.metaKey : e.shiftKey) : e.key.length === 1);
  if (!put && tmBytes(e) === null) return false;
  tmIn.focus({ preventScroll: true }); return true;
}
function tmKey(e) {
  if (!tm.zle || e.isComposing || e.keyCode === 229 || e.target !== tmIn && !tmBack(e)) return false;
  const s = tmBytes(e); if (s === null || tm.sh === 'dead' && TM_F[e.key]) return false;   // no shell to take it: F5 reloads the tab, F11 is the browser's
  e.preventDefault(); e.stopImmediatePropagation();
  if (tm.sh !== 'dead') tmType(s); else if (s === '\r' && !e.repeat) tmOpen(true);
  return true;
}

// ---- the mouse, for a program that asked for it (m.mouse): presses, releases, drags and the wheel go as bytes, in cells. With Option held (off a Mac
// Shift) it is not the program's: the browser selects as ever. What we take is cancelled at mousedown, so neither the browser nor grab() of
// term-view.js begins a selection. A program on the second screen that did not ask gets the wheel as arrows; on the main one the wheel is the browser's
let tmDown = 0, tmCell = '', tmRoll = 0;                                   // the buttons pressed for the program, as bits; the last cell told; lines of the wheel not sent yet
const tmTakes = e => tm.zle && !tm.dead && tm.m.mouse > 0 && !(ED_MAC ? e.altKey : e.shiftKey);
function tmMouse(on) { tmDown = tmRoll = 0; tmCell = ''; tmEl.removeEventListener('wheel', tmWheel); tmEl.addEventListener('wheel', tmWheel, { passive: !on }); }   // only while a program has the mouse is the wheel held: else the scene and the scrolling would wait for us
function tmReport(b, e, p, up) {                                          // b: 0 left, 1 middle, 2 right, 3 none; +32 a move, 64 65 the wheel. up: a release
  const x = p.x, y = Math.max(0, p.y), c = b + (e.shiftKey ? 4 : 0) + (e.altKey ? 8 : 0) + (e.ctrlKey ? 16 : 0); tmCell = x + ',' + y;
  if (tm.m.sgr) tmKeys('\x1b[<' + c + ';' + (x + 1) + ';' + (y + 1) + (up ? 'm' : 'M'));
  else tmKeys('\x1b[M' + String.fromCharCode(32 + (up ? c | 3 : c), 33 + Math.min(x, 94), 33 + Math.min(y, 94)));   // a number is one byte; from 128 on it would be two in UTF-8
}
const tmFar = p => !tm.m.sgr && (p.x > 94 || p.y > 94);                    // a cell those bytes cannot say: rather nothing than another cell
function tmPress(e) {
  if (e.button > 2) return;
  if (!tmTakes(e)) {                                                      // Shift+press extends a selection, and with the field in focus there is none to extend: it begins here
    if (tm.zle && !ED_MAC && e.shiftKey && !e.button && tm.m.mouse && !tm.v.picked()) { const r = document.caretRangeFromPoint && document.caretRangeFromPoint(e.clientX, e.clientY); if (r) { tmIn.blur(); getSelection().collapse(r.startContainer, r.startOffset); } }
    return;
  }
  const p = tm.v.point(e); if (p.y < 0) return;                           // the past above the main screen (fzf --height)
  e.preventDefault(); if (tm.v.picked()) getSelection().removeAllRanges();
  tmIn.focus({ preventScroll: true }); if (tmFar(p)) return;
  tmDown |= 1 << e.button; tmReport(e.button, e, p);
}
function tmLift(e, b) { if (!(tmDown & 1 << b)) return; tmDown &= ~(1 << b); if (!tm.dead && tm.m && tm.m.mouse) tmReport(b, e, tm.v.point(e), true); }
function tmLetGo() {                                                       // the panel closes with a button down: its mouseup will not be heard, the program is told now, in the last cell
  const [x, y] = tmCell.split(',').map(Number), held = tmDown; tmDown = 0;
  if (held && !tm.dead && tm.m && tm.m.mouse) for (const b of [0, 1, 2]) if (held & 1 << b) tmReport(b, {}, { x, y }, true);
}
function tmMove(e) {
  if (!tm.zle || !tm.m.mouse) return;
  if (tmDown && !e.buttons) for (const b of [0, 1, 2]) tmLift(e, b);      // mouseup was lost: eaten by a menu, or outside the window
  if (tm.m.mouse < (tmDown ? 1002 : 1003) || !tmDown && (e.buttons || !tmTakes(e) || !tmEl.contains(e.target))) return;
  const p = tm.v.point(e); if (tmCell === p.x + ',' + Math.max(0, p.y) || !tmDown && p.y < 0) return;
  tmReport(32 + (tmDown ? 31 - Math.clz32(tmDown & -tmDown) : 3), e, p);
}
// a click of a wheel is three lines, one report to a program that has the mouse. A trackpad gives pixels: they add up to the height of a row. Not more than a screen at a time
function tmWheel(e) {
  if (!tm.zle || tm.dead || !tm.m || !e.deltaY || e.ctrlKey || e.metaKey) return;   // Ctrl: a pinch
  const own = tm.m.mouse > 0; if (own ? !tmTakes(e) : !tm.m.alt) return;
  const p = tm.v.point(e), rows = tm.m.rows.length; if (own) { if (p.y < 0) return; e.preventDefault(); }
  const d = e.deltaMode === 1 ? e.deltaY : e.deltaMode === 2 ? e.deltaY * rows : e.wheelDeltaY && e.wheelDeltaY % 120 === 0 ? Math.sign(e.deltaY) * Math.abs(e.wheelDeltaY) / 40 : e.deltaY / p.row;
  if (tmRoll * d < 0) tmRoll = 0; tmRoll += Math.max(-rows, Math.min(rows, d));
  const step = own ? 3 : 1, n = Math.trunc((tmRoll + Math.sign(d) * 1e-6) / step); if (!n) return; tmRoll -= n * step;
  if (tm.v.picked()) getSelection().removeAllRanges();                    // nothing is drawn while something is selected: the program would scroll unseen
  if (own) { if (!tmFar(p)) for (let i = Math.abs(n); i; i--) tmReport(n < 0 ? 64 : 65, e, p); }
  else tmKeys(((tm.v.app() ? '\x1bO' : '\x1b[') + (n < 0 ? 'A' : 'B')).repeat(Math.abs(n)));
}
tmEl.addEventListener('mousedown', tmPress, true); tmEar(window, 'mouseup', e => tmLift(e, e.button), true); tmEar(window, 'mousemove', tmMove, { capture: true, passive: true }); tmMouse(false);
tmEl.addEventListener('contextmenu', e => { if (tmTakes(e) && tm.v.point(e).y >= 0) e.preventDefault(); });   // the right button is the program's too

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
    tm.v.quiet(true);
  }
  else if (o.k === 'gone') {                                              // no why: exit or Ctrl+D, the panel goes too and the next one opened has a new shell
    tmDead(); if (o.why) tmSay('оболочка завершилась · Enter откроет новую', 'note'); else if (tm.on) termToggle(false, document.activeElement !== tmIn);
  }
  tmPaint();
}
function tmDead() { tmState(false); tmSet('zle', 'dead'); tm.vi = false; tm.pasting = null; tm.v.over(); }
// the socket has closed, the session went to another tab or the folder is away (haltRuns in net.js): the shell of the tab has ended with it. Said once, a
// socket that cannot get through closes again and again. The next one opens a new shell, a panel out of sight does it when shown
function tmShellHalt(why) {
  clearTimeout(tm.fitT); tm.asks++; tm.hold = tm.ahead = tm.asked = null; tm.fresh = false; if (tm.dead) return tmSet('zle', 'dead');
  const busy = tm.busy; tmDead(); tmSay(why + (busy ? ' · команда остановлена' : ' · оболочка закрыта'), busy ? 'err' : 'note'); tmPaint(); tmBottom(true);
}
// tmHalt: what the terminal ran is over (haltRuns in net.js). The line of the page takes input again and its log says why the command stopped
function tmHalt(why) {
  if (tm.zle) tmShellHalt(why); else if (tm.busy) {
    if (online) call('termkill').catch(() => {});
    tm.busy = false; tm.line = null; tm.carry = ''; tmHideEnd();
    tmSay(why + ' · команда остановлена', 'err'); tmPaint(); tmBottom(true);
  }
  tm.run = 0; tm.first = null; tmLate();
}
