'use strict';
// ---- typing ----
function insert(text) { ta.focus({ preventScroll: true }); foldTouch(); if (!document.execCommand('insertText', false, text)) { ta.setRangeText(text, ta.selectionStart, ta.selectionEnd, 'end'); ta.dispatchEvent(new Event('input')); } }
const PAIR = { '(': ')', '[': ']', '{': '}' };
const CLOSE = { ...PAIR, '"': '"', "'": "'", '`': '`' };   // what each opener pairs with: a quote closes with itself
const single = (c, before) => CLOSE[c] === c && (/[\p{L}\p{N}_\\]/u.test(before || '') || before === c);   // a quote after a letter (don't), a backslash or the same quote is not an opening one
ta.addEventListener('input', () => { energy = Math.min(1, energy + .22); let tabs = false; if (cur) { const was = cur.dirty; cur.dirty = ta.value !== cur.saved; tabs = was !== cur.dirty || !!cur.closing; cur.closing = false; if (cur.lv && (cur.lv.items.size || cur.lv.busy)) cur.lv.stale = cur.dirty || cur.saved !== cur.lv.src; if (cur.lv && cur.lv.on && was !== cur.dirty) paintLive(); } rescan(); reveal(); draw(); if (tabs) paintTabs(); if (!flashMsg) paintTagIf(); });   // a tab's conflict mark: cfPaint, in draw()
ta.addEventListener('keyup', e => { if (/^(Arrow|Page|Home|End)/.test(e.key)) reveal(); });
document.addEventListener('selectionchange', () => { if (document.activeElement === ta && !drawnNow()) queueDraw(); });
edBody.addEventListener('scroll', () => { edBody.style.setProperty('--top', Math.min(48, edBody.scrollTop) + 'px'); if (!drawnNow()) queueDraw(); }, { passive: true });
// A word is letters, digits, _ and $ only: a dot ends it, so in a.b each name is its own word. The browser on a Mac takes a.b for one word
// (double click, Alt+Backspace, Alt+arrows), so these go through here. One step (Alt+arrows; Alt+Backspace and Alt+Delete take the same) skips
// spaces and tabs, then takes one piece: a word, one bracket, or a run of other marks (=> ++; ,). A line break is a stop of its own: spaces up to
// the start or the end of a line stop there, and the next step crosses the line break alone, as in VS Code.
const wordCh = c => c !== undefined && /[\p{L}\p{N}_$]/u.test(c);
const blankCh = c => c === ' ' || c === '\t';
const BRACKET = '()[]{}', markCh = c => c !== undefined && c !== '\n' && !blankCh(c) && !wordCh(c) && !BRACKET.includes(c);
const piece = (v, i, d) => {   // d = -1 back, 0 forward: the far end of the piece next to i
  const at = j => v[j + d], go = j => j + (d ? -1 : 1), end = j => d ? j <= 0 : j >= v.length;
  const from = i; while (!end(i) && blankCh(at(i))) i = go(i);
  if (end(i) || at(i) === '\n') return i !== from ? i : end(i) ? i : go(i);
  const c = at(i); if (BRACKET.includes(c)) return go(i);
  const same = wordCh(c) ? wordCh : markCh; while (!end(i) && same(at(i))) i = go(i); return i;
};
const wordBack = (v, i) => piece(v, i, -1), wordFwd = (v, i) => piece(v, i, 0);
ta.addEventListener('mousedown', e => {   // a double click selects the word under it, not the whole a.b
  if (e.detail !== 2 || e.button || e.shiftKey || e.metaKey || e.ctrlKey || e.altKey) return;
  const v = ta.value, i = ta.selectionStart; if (ta.selectionEnd !== i || !(wordCh(v[i]) || (wordCh(v[i - 1]) && v[i] !== undefined && !/\s/.test(v[i])))) return;   // a blank or the line end after a word: the browser's own
  let a = i, b = i; while (wordCh(v[a - 1])) a--; while (wordCh(v[b])) b++;
  e.preventDefault(); ta.setSelectionRange(a, b);
});
ta.addEventListener('keydown', e => {
  const altBk = e.altKey && !e.shiftKey && !e.metaKey && !e.ctrlKey && e.key === 'Backspace';   // the Alt keys this handler takes: Backspace, Delete, Left, Right
  const altW = e.altKey && !e.metaKey && !e.ctrlKey && ((e.key === 'Delete' && !e.shiftKey) || e.key === 'ArrowLeft' || e.key === 'ArrowRight');
  if (!cur || e.metaKey || e.ctrlKey || (e.altKey && !altBk && !altW) || e.isComposing) return;
  const v = ta.value, s = ta.selectionStart, en = ta.selectionEnd, unit = cur.unit, k = e.key;
  const cut = (a, b) => {   // one step of undo, apart from the keys before it
    e.preventDefault(); const was = cur.hist[cur.hist.length - 1]; if (was) was.lock = true;
    ta.setSelectionRange(a, b); insert(''); ta.setSelectionRange(a, a);                     // at the end of the file the browser leaves the caret before the last line break
    const h = cur.hist[cur.hist.length - 1]; if (h) { h.s0 = [s, s]; h.s1 = [a, a]; h.lock = true; }
  };
  if (altW && (k === 'ArrowLeft' || k === 'ArrowRight')) {
    e.preventDefault(); const back = ta.selectionDirection === 'backward', anc = back ? en : s, f = k === 'ArrowLeft' ? wordBack(v, back ? s : en) : wordFwd(v, back ? s : en);
    if (e.shiftKey) ta.setSelectionRange(Math.min(anc, f), Math.max(anc, f), f < anc ? 'backward' : 'forward'); else ta.setSelectionRange(f, f);
    return;
  }
  if (altW && k === 'Delete') { const b = s === en ? wordFwd(v, s) : s; if (b > s) cut(s, b); return; }   // a selection: the browser's own delete
  if (altBk && !(s === en && (v[s - 1] === ' ' || v[s - 1] === '\t'))) { const a = s === en ? wordBack(v, s) : s; if (a < s) cut(a, s); return; }
  if (k === 'Tab') {
    e.preventDefault();
    if (s === en && !e.shiftKey) return insert(unit);
    const a = v.lastIndexOf('\n', s - 1) + 1; let b = v.indexOf('\n', en > s && v[en - 1] === '\n' ? en - 1 : en); if (b < 0) b = v.length;
    const out = v.slice(a, b).split('\n').map(l => e.shiftKey ? (l.startsWith(unit) ? l.slice(unit.length) : l.replace(/^[ \t]{1,4}/, m => m[0] === '\t' ? m.slice(1) : '')) : (l ? unit + l : l)).join('\n');
    ta.setSelectionRange(a, b); insert(out); ta.setSelectionRange(s === en ? Math.max(a, s + out.length - (b - a)) : a, a + out.length); if (s === en) ta.setSelectionRange(ta.selectionStart, ta.selectionStart);
    const h = cur.hist[cur.hist.length - 1]; if (h) { h.s0 = [s, en]; h.s1 = [ta.selectionStart, ta.selectionEnd]; h.lock = true; }   // the caret is moved after the input is recorded
  } else if (k === 'Enter') {
    e.preventDefault();
    const before = v.slice(v.lastIndexOf('\n', s - 1) + 1, s), ind = /^[ \t]*/.exec(before)[0], prev = before.trimEnd().slice(-1), next = v[en];
    const deeper = PAIR[prev] || (prev === ':' && lang.kw === KWS.py);
    if (deeper && PAIR[prev] && PAIR[prev] === next) { insert('\n' + ind + unit + '\n' + ind); const p = ta.selectionStart - ind.length - 1; ta.setSelectionRange(p, p); const h = cur.hist[cur.hist.length - 1]; if (h) { h.s0 = [s, en]; h.s1 = [p, p]; h.lock = true; } }
    else insert('\n' + ind + (deeper ? unit : ''));
  } else if (CLOSE[k] === k && s === en && v[s] === k && !/[\s\\([{,=:]/.test(v[s - 1] || ' ')) { e.preventDefault(); ta.setSelectionRange(s + 1, s + 1); }   // a quote before the same quote steps over it, unless it is escaped (\") or the right one opens a string (after a space, a bracket, , = :)
  else if (CLOSE[k]) {
    if (s !== en) { e.preventDefault(); insert(k + v.slice(s, en) + CLOSE[k]); ta.setSelectionRange(s + 1, en + 1); const h = cur.hist[cur.hist.length - 1]; if (h) { h.s0 = [s, en]; h.s1 = [s + 1, en + 1]; h.lock = true; } }
    else if ((v[s] === undefined || /[\s)\]},;]/.test(v[s])) && !single(k, v[s - 1])) { e.preventDefault(); insert(k + CLOSE[k]); ta.setSelectionRange(s + 1, s + 1); }
  } else if ((k === ')' || k === ']' || k === '}') && s === en && v[s] === k) { e.preventDefault(); ta.setSelectionRange(s + 1, s + 1); }
  else if (altBk) {   // Alt+Backspace takes the spaces and tabs left of the caret, up to the code or the start of the line; the line itself stays. One step of undo, apart from the backspaces before it
    let a = s; while (a > 0 && (v[a - 1] === ' ' || v[a - 1] === '\t')) a--; cut(a, s);
  }
  else if (k === 'Backspace' && s === en && s > 0 && CLOSE[v[s - 1]] && CLOSE[v[s - 1]] === v[s] && !single(v[s - 1], v[s - 2])) { e.preventDefault(); ta.setSelectionRange(s - 1, s + 1); insert(''); }   // at the end of the file both sides are missing, and undefined === undefined must not count as a pair; two quotes are a pair only where the left one could open ("a"|"b" loses one)
});
const ED_MAC = /Mac|iP/.test(navigator.platform);   // the code-area size key: Cmd+E on a Mac, Ctrl+E elsewhere (Option+E is the dead key of ´)
addEventListener('keydown', e => {
  if (typeof fxKey === 'function' && fxKey(e)) return;   // the key that wakes the screensaver goes nowhere (scene/fx.js)
  if (sess) return sessKey(e);   // the session card is on screen: only its own keys and the browser's plain ones (net.js)
  if (lhOn) return lhKey(e);   // the history of the lines is over everything: its own keys and the browser's plain ones (line-hist.js)
  if (typeof pvKey === 'function' && pvKey(e)) return;   // the variables of a script are open: Esc, the arrows, Enter, Tab, the space on a switch (pkg-win.js)
  if (slabOn ? slab.key(e) : typeof tmKey === 'function' && tmKey(e)) return;   // «плита» is open: its Esc, unless a window lies over it, and the keys that would act on the hidden file (slab.js); the terminal is not seen under it and gets nothing. Else   // a key of the terminal, Ctrl+S, F, P, L too (term-keys.js); Cmd+… and the Alt chords below stay here
  const mod = e.metaKey || e.ctrlKey;
  if (mod && !e.altKey && (e.code === 'KeyZ' || (e.code === 'KeyY' && e.ctrlKey)) && document.activeElement === ta) { e.preventDefault(); histStep(e.code === 'KeyY' || e.shiftKey ? 1 : -1); }
  else if (mod && !e.altKey && !e.shiftKey && e.code === 'KeyX' && document.activeElement === ta && cur && ta.selectionStart === ta.selectionEnd) {   // nothing selected: the whole line goes to the clipboard
    e.preventDefault(); const v = ta.value, ln = lineAt(ta.selectionStart), a = starts[ln], last = ln + 1 >= nLines, b = last ? v.length : starts[ln + 1], text = v.slice(a, b) + (last ? '\n' : '');
    selWas = [ta.selectionStart, ta.selectionStart]; ta.setSelectionRange(last && a > 0 ? a - 1 : a, b);
    if (navigator.clipboard && navigator.clipboard.writeText) navigator.clipboard.writeText(text).catch(() => {});
    const keep = selWas; insert(''); const at = Math.min(last && a > 0 ? starts[Math.max(0, ln - 1)] : a, ta.value.length); ta.setSelectionRange(at, at); const h = cur.hist[cur.hist.length - 1]; if (h) { h.s0 = keep; h.s1 = [at, at]; h.lock = true; } reveal(); draw();
  }
  else if (mod && !e.altKey && !e.shiftKey && e.code === 'KeyD' && document.activeElement === ta && cur) {                                            // a copy of the line, or of every line the selection touches, right below
    e.preventDefault(); const v = ta.value, s0 = ta.selectionStart, e0 = ta.selectionEnd, l1 = lineAt(s0), l2 = lineAt(e0 > s0 && v[e0 - 1] === '\n' ? e0 - 1 : e0), a = starts[l1], b = l2 + 1 < nLines ? starts[l2 + 1] - 1 : v.length, text = v.slice(a, b);
    ta.setSelectionRange(b, b); insert('\n' + text); ta.setSelectionRange(s0 + text.length + 1, e0 + text.length + 1); const h = cur.hist[cur.hist.length - 1]; if (h) { h.s0 = [s0, e0]; h.s1 = [s0 + text.length + 1, e0 + text.length + 1]; h.lock = true; } reveal(); draw();
  }
  else if (mod && !e.altKey && !e.shiftKey && e.code === 'KeyK' && document.activeElement === ta && cur) {                                            // a log line: the selection goes into console.log on a new line below; nothing selected: an empty one at the caret
    e.preventDefault(); if (!/\.(js|ts|jsx|tsx)$/i.test(cur.path)) return;                         // only where console.log means something
    const v = ta.value, s0 = ta.selectionStart, e0 = ta.selectionEnd, sel = v.slice(s0, e0).trim(), fn = 'console.log';
    if (!sel) { insert(fn + '()'); const at = ta.selectionStart - 1; ta.setSelectionRange(at, at); }
    else {
      const ln = lineAt(e0 > s0 && v[e0 - 1] === '\n' ? e0 - 1 : e0), a = starts[ln], b = ln + 1 < nLines ? starts[ln + 1] - 1 : v.length, line = v.slice(a, b), ind = /^[ \t]*/.exec(line)[0] + (/[{(\[]\s*$/.test(line) ? cur.unit : '');
      ta.setSelectionRange(b, b); insert('\n' + ind + fn + '(' + sel.replace(/\s*\n\s*/g, ' ') + ')'); const h = cur.hist[cur.hist.length - 1]; if (h) { h.s0 = [s0, e0]; h.lock = true; }
    }
    reveal(); draw();
  }
  else if (mod && !e.altKey && !e.shiftKey && e.code === 'Slash' && document.activeElement === ta && cur) {                                          // comment the lines out, or back in if they all are
    e.preventDefault(); const LC = lang.line, BL = !LC && lang.block; if (!LC && !BL) return;
    const v = ta.value, s0 = ta.selectionStart, e0 = ta.selectionEnd, l1 = lineAt(s0), l2 = lineAt(e0 > s0 && v[e0 - 1] === '\n' ? e0 - 1 : e0), a = starts[l1], b = l2 + 1 < nLines ? starts[l2 + 1] - 1 : v.length, L = v.slice(a, b).split('\n');
    const full = L.filter(x => x.trim()), ind = x => /^[ \t]*/.exec(x)[0], open = LC || BL[0], close = LC ? '' : BL[1];
    const isOn = x => { const t = x.trim(); return t.startsWith(open) && (!close || t.endsWith(close)); }, on = full.length > 0 && full.every(isOn), min = full.reduce((m, x) => Math.min(m, ind(x).length), 1e9);
    const out = L.map(x => { if (!x.trim()) return x;
      if (on) { const i = ind(x); let t = x.slice(i.length + open.length); if (t[0] === ' ') t = t.slice(1); if (close) { t = t.replace(/\s+$/, ''); t = t.slice(0, t.length - close.length).replace(/ $/, ''); } return i + t; }
      return x.slice(0, min) + open + ' ' + x.slice(min) + (close ? ' ' + close : ''); }).join('\n');
    const d1 = out.split('\n')[0].length - L[0].length, dAll = out.length - (b - a);
    ta.setSelectionRange(a, b); insert(out);
    if (s0 === e0) { const at = Math.max(a, s0 + (s0 - a >= Math.min(min, ind(L[0]).length) ? d1 : 0)); ta.setSelectionRange(at, at); } else ta.setSelectionRange(Math.max(a, s0 + (s0 - a >= min ? d1 : 0)), e0 + dAll);
    const h = cur.hist[cur.hist.length - 1]; if (h) { h.s0 = [s0, e0]; h.s1 = [ta.selectionStart, ta.selectionEnd]; h.lock = true; } draw();
  }
  else if (e.altKey && !mod && !e.shiftKey && (e.key === 'ArrowUp' || e.key === 'ArrowDown') && document.activeElement === ta && cur) {               // carry the line, or the selected lines, up or down
    e.preventDefault(); const v = ta.value, s0 = ta.selectionStart, e0 = ta.selectionEnd, l1 = lineAt(s0), l2 = lineAt(e0 > s0 && v[e0 - 1] === '\n' ? e0 - 1 : e0), up = e.key === 'ArrowUp';
    if (up ? l1 === 0 : l2 + 1 >= nLines) return;
    const end = l => l + 1 < nLines ? starts[l + 1] - 1 : v.length, a = starts[l1], b = end(l2), block = v.slice(a, b);
    if (up) { const na = starts[l1 - 1], nb = v.slice(na, a - 1); ta.setSelectionRange(na, b); insert(block + '\n' + nb); ta.setSelectionRange(s0 - nb.length - 1, e0 - nb.length - 1); }
    else { const nb = v.slice(b + 1, end(l2 + 1)); ta.setSelectionRange(a, end(l2 + 1)); insert(nb + '\n' + block); ta.setSelectionRange(s0 + nb.length + 1, e0 + nb.length + 1); }
    const h = cur.hist[cur.hist.length - 1]; if (h) { h.s0 = [s0, e0]; h.s1 = [ta.selectionStart, ta.selectionEnd]; h.lock = true; } reveal(); draw();
  }
  else if (e.key === 'Escape' && !$('wPop').hidden) { e.preventDefault(); wClose(); }
  else if (cur && (e.key === 'F12' || e.code === 'KeyB' && !e.altKey && !e.shiftKey && (ED_MAC ? e.metaKey && !e.ctrlKey : e.ctrlKey && !e.metaKey) && (document.activeElement === ta || !/^(INPUT|TEXTAREA|SELECT|IFRAME)$/.test((document.activeElement || document.body).tagName) && !(document.activeElement || document.body).isContentEditable))) { e.preventDefault(); if (online) defOpen(); }   // the definition, as Cmd/Ctrl+click (a draft has no server: nothing). In another field (the terminal's Ctrl+B) B is not ours
  else if (e.code === 'KeyE' && !e.altKey && !e.shiftKey && (ED_MAC ? e.metaKey && !e.ctrlKey : e.ctrlKey && !e.metaKey && document.activeElement !== $('tmIn'))) { e.preventDefault(); setEdH(edHi + 1); }   // the size key, round the three; cancelled: Cmd+E is the browser's find-the-selection, Ctrl+E its search bar. Ctrl+E on a Mac, and in the terminal on Windows, stays end of line
  else if (e.code === 'KeyG' && !e.altKey && !e.shiftKey && (ED_MAC ? e.metaKey && !e.ctrlKey : e.ctrlKey && !e.metaKey) && (document.activeElement === ta || document.activeElement === $('ocIn') || document.activeElement === $('ocNewIn') || !/^(INPUT|TEXTAREA|SELECT|IFRAME)$/.test((document.activeElement || document.body).tagName) && !(document.activeElement || document.body).isContentEditable)) { e.preventDefault(); ocToggle(); }   // the folder tree (tools/octo.js); again closes it, also from its own box. Cmd/Ctrl+O is not ours: the browser keeps its file dialog
  else if (e.altKey && !mod && !e.shiftKey && (e.code === 'KeyS' || e.code === 'KeyE')) { e.preventDefault(); altClean(); if (e.code === 'KeyS') railTreeToggle(); else slab.toggle(); }   // Alt+S: the show of the tree of functions (rail-panel.js); Alt+E: «плита» (slab.js), on a Mac a dead key, so its accent is taken back first
  else if (e.altKey && !mod && e.code === 'KeyK') { e.preventDefault(); cmOpen(); }
  else if (e.key === 'Escape' && !$('cm').hidden) { e.preventDefault(); cmClose(); }
  else if (e.key === 'Escape' && !$('rq').hidden && !gitOpen && !e.isComposing) { e.preventDefault(); rqEsc(); }
  else if (e.altKey && !mod && e.code === 'KeyM') { e.preventDefault(); wOpen($('wPop').dataset.m === 'meet' && !$('wPop').hidden ? '' : 'meet'); }
  else if (mod && !e.altKey && e.code === 'KeyS') { e.preventDefault(); save(); }
  else if (mod && !e.altKey && e.code === 'KeyF') { e.preventDefault(); peekOpen(e.shiftKey ? 'proj' : 'file'); }
  else if (e.key === 'Escape' && pkOn() && !gitOpen && $('pal').hidden) { e.preventDefault(); peekClose(); }
  else if (mod && !e.altKey && e.code === 'KeyP') { e.preventDefault(); palette(!$('pal').hidden && palMode === 'tree' ? false : 'tree'); }
  else if (e.altKey && !mod && e.code === 'KeyO') { e.preventDefault(); palette(!$('pal').hidden && palMode === 'dirs' ? false : 'dirs'); }   // the folder picker
  else if (e.altKey && !mod && e.code === 'KeyW') { e.preventDefault(); closeDoc(cur); }
  else if (e.altKey && !mod && !e.shiftKey && e.code === 'KeyA') { e.preventDefault(); pocketPut(); }   // the pocket (tools/pocket.js)
  else if (e.altKey && !mod && /^Digit[1-9]$/.test(e.code)) { const d = order[+e.code.slice(5) - 1]; if (d) { e.preventDefault(); show(d); } }
  else if ((e.altKey && !mod && e.code === 'KeyT') || (e.ctrlKey && !e.metaKey && !e.altKey && e.code === 'Backquote')) { e.preventDefault(); termToggle(); }
  else if (e.code === 'KeyL' && !e.shiftKey && ((e.altKey && !mod) || (!e.altKey && (e.metaKey || (e.ctrlKey && document.activeElement !== $('tmIn')))))) { e.preventDefault(); liveToggle(); }   // Alt+L or Cmd/Ctrl+L; in the terminal Ctrl+L stays "clear"
  else if (e.altKey && !mod && !e.shiftKey && e.code === 'KeyH') { e.preventDefault(); altClean(); lhOpen(); }   // the history of the selected lines
  else if (e.altKey && !mod && e.code === 'KeyG') { e.preventDefault(); gitToggle(!gitOpen); }
  else if (e.key === 'Escape' && gitOpen) { e.preventDefault(); gitToggle(false); }
  else if (e.key === 'Escape' && oc.on && document.activeElement !== $('ocIn') && !e.isComposing) { e.preventDefault(); ocEsc(); }   // the focus is in the box of a new file (octo-new.js), or left the folder tree's box
  else if (e.key === 'Escape' && !$('pal').hidden) { e.preventDefault(); palette(false); }   // the focus left the palette's box
  else if (e.key === 'Escape' && kmSt.on && !dgPin && !$('term').contains(document.activeElement) && !e.isComposing) { e.preventDefault(); kmSetShut(); }   // the settings of «камин» (kamin/set.js), under every window
  else if (e.altKey && !mod && (e.code === 'Equal' || e.code === 'NumpadAdd')) { e.preventDefault(); setSize(szI + 1); }
  else if (e.altKey && !mod && (e.code === 'Minus' || e.code === 'NumpadSubtract')) { e.preventDefault(); setSize(szI - 1); }
}, true);
// ---- an Alt chord Beacon takes types nothing. On a Mac Option+letter is a character (Option+K ˚, Option+A å), and some are dead keys:
// they begin a composition with the accent even when the keydown above is cancelled. A chord taken (its keydown cancelled) arms this; the insertion
// that follows in any text field is cancelled, or undone right after it (a composition cannot be cancelled), and a composition begun is ended at
// once so the next key types plainly. Safari sends a dead key the other way round: the composition and its accent first, the keydown (229) after
// them. So a composition begun with Alt down and no keydown yet is held: Beacon does not hear its input until the keydown tells whose the key is.
// Taken: the field goes back to what it was; not taken (Option+U, I, N): the accent stays and the input is passed on.
// It never outlives its key: a second at most, 50 ms once the composition is over or the field is left, and the next key that is not a taken chord drops it ----
const altEat = { on: false, comp: false, snap: null, t: 0, alt: false, down: false, held: null, over: false, ht: 0 };   // alt: Alt is down; down: a key pressed with it has had its keydown; held: the field before the composition, as snap; over: that composition has ended already
const altField = el => !!el && (el.tagName === 'TEXTAREA' || el.tagName === 'INPUT');
const altSnap = el => [el, el.value, el.selectionStart, el.selectionEnd, edBody.scrollTop, edBody.scrollLeft];
function altBack(s) {
  if (s[0].value === s[1]) return; s[0].value = s[1]; s[0].setSelectionRange(s[2], s[3]);
  edBody.scrollTop = s[4]; edBody.scrollLeft = s[5];                                       // WebKit scrolls the code to its top at a new value of the field
}
function altClean() { if (altEat.held) altBack(altEat.held); }                              // before a command that reads the text: the accent Safari has already put at the caret is no part of it
function altEnd(el) { altEat.comp = true; setTimeout(() => { if (altEat.comp && document.activeElement === el) { el.blur(); el.focus({ preventScroll: true }); } }); }   // leaving the field ends the composition
function altOffIn(ms) { clearTimeout(altEat.t); altEat.t = setTimeout(altEatOff, ms); }
function altEatOff() { clearTimeout(altEat.t); altEat.on = altEat.comp = false; altEat.snap = null; }
function altPass() { const h = altEat.held; clearTimeout(altEat.ht); altEat.held = null; if (h && h[0].value !== h[1]) h[0].dispatchEvent(new Event('input', { bubbles: true })); }   // the held input, after all
addEventListener('keydown', e => {   // after the central handler (both on window, capture): it has cancelled the keys it took
  const mark = /^(Alt|Shift|Meta|Control)/.test(e.key), h = altEat.held; altEat.alt = e.altKey; altEat.down = !mark;   // Alt pressed anew: a lost keyup is forgotten
  if (e.altKey && !e.metaKey && !e.ctrlKey && e.defaultPrevented) {
    altEatOff(); altEat.on = true; altOffIn(1000);
    if (h) { clearTimeout(altEat.ht); altEat.held = null; altEat.snap = h; altBack(h); if (altEat.over) altEatOff(); else altEnd(h[0]); }
  } else if (h && !mark) altPass();
  else if (altEat.on && !mark) altEatOff();   // the next key: what it types is the person's
}, true);
addEventListener('keyup', e => { altEat.alt = e.altKey; altEat.down = false; }, true);
addEventListener('compositionstart', e => {
  if (!altField(e.target)) return;
  if (altEat.alt && !altEat.down) { altEatOff(); clearTimeout(altEat.ht); altEat.held = altSnap(e.target); altEat.over = false; altEat.ht = setTimeout(altPass, 300); }   // 300 ms: no keydown came at all
  else if (altEat.on) altEnd(e.target);
}, true);
addEventListener('compositionend', () => { altEat.over = true; if (altEat.on) altOffIn(50); }, true);   // its commit may come right after
addEventListener('blur', e => { if (altEat.on && altEat.snap && e.target === altEat.snap[0]) altOffIn(50); }, true);
addEventListener('beforeinput', e => {
  if (!altEat.on || !altField(e.target)) return; e.stopImmediatePropagation();   // nothing of Beacon (undo, marks, the screensaver) sees it
  if (e.cancelable && !altEat.snap) return e.preventDefault();
  if (!altEat.snap) altEat.snap = altSnap(e.target);
}, true);
addEventListener('input', e => {
  if (altEat.held && e.target === altEat.held[0]) return e.stopImmediatePropagation();
  const s = altEat.snap; if (!altEat.on || !s || e.target !== s[0]) return; e.stopImmediatePropagation(); altBack(s);
}, true);
addEventListener('beforeunload', e => { stash(); if (order.some(d => d.dirty)) { e.preventDefault(); e.returnValue = ''; } });
