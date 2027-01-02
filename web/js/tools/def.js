'use strict';
// ---- def: Cmd+click (Ctrl+click on Windows; on a Mac Ctrl+click is the context menu) or Cmd/Ctrl+B or F12 on a name. Where the name is only used, its declaration alone opens in a small window by the name;
// on the line that declares it, the search window opens with every place it is used. The caret stays where it is ----
const df = { defs: [], i: 0, seq: 0, wait: 0, t: 0, name: '', at: null, more: false, pkg: '', look: null };   // wait: the seq of the request still on its way (0 when none), t: when it was sent; look: the view it was opened in
function nameAt() {                                                                        // the name at the caret and what stands before its dot. A caret just after the name (the right half of its last letter) still belongs to it
  if (!cur) return null;                                                                   // a selection counts while it stays inside one name: a double click, or the place found that the search leaves selected
  const v = ta.value, W = /[\p{L}\p{N}_$]/u; let at = ta.selectionStart;
  if (at > 0 && !W.test(v[at] || '') && W.test(v[at - 1])) at--;
  let i = at, j = at; while (i > 0 && W.test(v[i - 1])) i--; while (j < v.length && W.test(v[j])) j++;
  const name = v.slice(i, j); if (!name || ta.selectionEnd > j || /^\d/.test(name) || name.length > 80 || !codeWord(i, j)) return null;
  let qual = ''; if (v[i - 1] === '.' && v[i - 2] !== '.') { let e = v[i - 2] === '?' ? i - 2 : i - 1, k = e; while (k > 0 && W.test(v[k - 1])) k--; qual = v.slice(k, e) || '?'; }   // "?": a field of something that has no name
  return { name, qual, s: i, line: lineAt(i) + 1 };
}
// whether the word at [s, e) of the text can be a name: not a keyword of the language (the soft ones often name things and stay names),
// not inside a string or a comment as the highlighter paints that line
const DF_SOFT = new Set('from as async await type namespace declare readonly public private protected static get set of implements interface enum match use mod final auto override union impl signed'.split(' '));
let dfLine = null;                                                                         // the last line looked at: [number, text, start state, its string and comment stretches]
function codeWord(s, e) {
  if (lang.json) return false;                                                             // JSON declares nothing: its keys and the words of the scripts are painted, but they are not names
  const w = ta.value.slice(s, e); if (lang.kw.has(w) && !DF_SOFT.has(w)) return false;
  const ln = lineAt(s), l = lineText(ln, ta.value); if (l.length > 2000) return true;      // the highlighter leaves such lines plain: all code
  if (!dfLine || dfLine[0] !== ln || dfLine[1] !== l || dfLine[2] !== states[ln]) {
    const t = document.createElement('template'), cut = []; t.innerHTML = paint(l, states[ln], lang);
    const it = document.createTreeWalker(t.content, NodeFilter.SHOW_TEXT); let o = 0, n;
    while ((n = it.nextNode())) { const c = n.parentElement && n.parentElement.className.split(' ')[0]; if (c === 's' || c === 'c') cut.push([o, o + n.length]); o += n.length; }
    dfLine = [ln, l, states[ln], cut];
  }
  const x = s - starts[ln]; return !dfLine[3].some(([a, b]) => x >= a && x < b);
}
async function defOpen() {
  if (toolStop(false, true)) return;
  const n = nameAt(), d = cur; if (!online) return peekOpen('proj', true);                 // no server (a draft): the project search window instead
  if (!n) return;                                                                          // no name at the caret (an empty line, a keyword, a string): nothing to ask
  const seq = df.wait = ++df.seq; df.t = performance.now(); let r;
  try { r = await call('def', Object.assign({ path: d.path, text: n.name, line: n.line, qual: n.qual }, d.dirty ? { src: ta.value, buf: true } : null)); }
  catch (e) { if (seq === df.seq && cur === d) { df.wait = 0; peekOpen('proj', true); } return; }
  if (seq !== df.seq || cur !== d) return;
  df.wait = 0;
  if (r.decl) return peekOpen('proj', true);                                               // the declaration itself was clicked: where it is used
  df.name = n.name; df.at = n; df.defs = r.defs || []; df.more = !!r.more; df.pkg = r.pkg || ''; df.i = 0; if (pkOn()) peekClose();
  const look = dfLooks.find(v => v.on()) || DF_LOOK; if (look !== df.look) { df.look.shut(); df.look = look; } dfPaint();
}
// The name, the request, the keys, the lines of the code are here for every view. What stands round the code and where the window goes is a view: DF_LOOK, this one; another one adds itself to dfLooks with an on() of its own.
// It is chosen when the window opens and kept till it closes (df.look). head(b, many): what stands over the code (b: the declaration, none: not found); none(): the line instead of the code;
// place(b, many): what stands under it, the place and the keyboard; sized(): the page has another size; shut(): takes off all it put on; whole: Alt+A with nothing selected takes the whole declaration
const DF_LOOK = df.look = {
  whole: false, sized: () => dfClose(), shut() {},
  head(b, many) { $('dfPath').textContent = b ? '\u200e' + b.path + ':' + b.line : ''; $('dfPath').hidden = $('dfClip').hidden = !b; $('dfCount').textContent = many ? dfNth() : ''; },
  none: () => df.pkg ? 'из пакета ' + esc(df.pkg) : 'объявление «' + esc(df.name) + '» не найдено',
  place(b, many) {
    const n = df.at, tab = +getComputedStyle(ta).tabSize || 4; let col = 0;
    for (const ch of ta.value.slice(starts[n.line - 1], n.s)) col += ch === '\t' ? tab - col % tab : 1;
    cardPlace($('df'), $('dfCode'), n.line, col, long => { $('dfFoot').textContent = (b ? 'Enter открыть' : 'Cmd/Ctrl+Shift+F — где используется') + (long ? ' · ↑ ↓ листать' : '') + (many ? ' · ← → другие объявления' : '') + ' · Esc закрыть'; });
  },
};
const dfLooks = [], dfNth = () => `${df.i + 1}/${df.defs.length}${df.more ? '+' : ''}`;
function dfPaint() {
  const code = $('dfCode'), b = df.defs[df.i], many = df.defs.length > 1; $('df').hidden = false; df.look.head(b, many);
  if (!b) code.innerHTML = `<span class="q note">${df.look.none()}</span>`;
  else { const L = langOf(b.path), st = scan(b.lines.join('\n'), L).states;
    code.innerHTML = b.lines.map((l, i) => `<span class="q${b.from + i === b.line ? ' at' : ''}" data-n="${b.from + i}">${l.length > 600 ? esc(l.slice(0, 600)) + '…' : paint(l, st[i], L) || ' '}</span>`).join('') + (b.cut ? `<span class="q note">… ещё ${b.all - b.lines.length} строк: блок длинный, показано начало</span>` : ''); }
  df.look.place(b, many);
}
// a card window (the declaration #df, the revert #rv) by a line of the code (from 1) at a column: under the line when its body fits there, over it otherwise;
// as tall as the body, up to the room there is. A line scrolled out of sight is brought into view first, so the card never stands off screen; a line in sight
// stays put. foot(long) writes the hint line once it is known whether the body scrolls (long); the card takes the keyboard
function cardPlace(el, code, line, col, foot) {
  const ly = rowOf(line - 1) * LH, sT = codeTop(), vh = edBody.clientHeight;
  if (ly < sT || ly > sT + vh - LH) edBody.scrollTop = codeTo(ly - vh * .38);
  const hr = hero.getBoundingClientRect(), r = ta.getBoundingClientRect(), cs = getComputedStyle(ta);
  const x = r.left - hr.left + (parseFloat(cs.paddingLeft) || 0) + col * CHW, y0 = r.top - hr.top + ly, y1 = y0 + LH, rows = code.children.length, row = code.firstElementChild.offsetHeight || 19;
  code.style.maxHeight = ''; code.scrollTop = code.scrollLeft = 0; const chrome = el.offsetHeight - code.offsetHeight, fit = s => Math.floor((s - chrome - 14) / row);
  const below = fit(hr.height - y1 - 84), above = fit(y0 - 60), down = below >= Math.min(rows, 14) || below >= above, show = Math.max(3, Math.min(rows, 32, down ? below : above));
  if (rows > show) code.style.maxHeight = show * row + 'px';
  foot(rows > show);
  el.style.left = Math.max(12, Math.min(x - 50, hr.width - el.offsetWidth - 16)) + 'px'; el.style.top = Math.max(8, down ? y1 + 8 : y0 - 8 - el.offsetHeight) + 'px';
  el.focus({ preventScroll: true });
}
// a key in a card window: Esc closes it, Enter does its job (go), the arrows and PageUp/PageDown scroll the code, ← → and Tab turn to the next one (turn).
// Without go or turn those keys are not the card's: they go on to the page
function cardKey(e, code, close, go, turn) {
  const k = e.key;
  if (k === 'Escape') close(true);
  else if (go && k === 'Enter') go();
  else if (k === 'ArrowDown' || k === 'ArrowUp') code.scrollTop += (k === 'ArrowDown' ? 3 : -3) * 19;
  else if (k === 'PageDown' || k === 'PageUp') code.scrollTop += (k === 'PageDown' ? 1 : -1) * code.clientHeight * .8;
  else if (turn && (k === 'ArrowRight' || k === 'ArrowLeft' || k === 'Tab')) turn(k === 'ArrowLeft' || (k === 'Tab' && e.shiftKey) ? -1 : 1);
  else return;
  e.preventDefault(); e.stopPropagation();
}
function dfClose(back) { if ($('df').hidden) return; $('df').hidden = true; df.look.shut(); df.seq++; if (back && cur) ta.focus({ preventScroll: true }); }
// Alt+A in the window (pocketPut, tools/pocket.js): what is selected in the code, the window stays; nothing selected and the view is `whole`: all the declaration, and the window goes. Not «this or that»: a refusal
// (the pocket is full, an empty piece) must not turn into the whole declaration
function dfTake() {
  const s = getSelection(), part = s.rangeCount && !s.isCollapsed && s.getRangeAt(0).intersectsNode($('dfCode'));
  if (part || !df.look.whole) pocketDef(); else if (pocketDef(true)) dfClose(true);
}
async function dfGo() {
  const b = df.defs[df.i]; if (!b) return; dfClose(); await openFile(b.path);
  if (cur && cur.path === b.path) { gotoLine(b.line); const c = lineText(Math.min(b.line, nLines) - 1, ta.value).search(new RegExp('(?<![\\p{L}\\p{N}_$])' + df.name.replace(/\$/g, '\\$') + '(?![\\p{L}\\p{N}_$])', 'u')); if (c >= 0) { const s = starts[Math.min(b.line, nLines) - 1] + c; ta.setSelectionRange(s, s + df.name.length); draw(); } }
}
$('df').addEventListener('keydown', e => cardKey(e, $('dfCode'), dfClose, dfGo, df.defs.length > 1 && (by => { df.i = (df.i + by + df.defs.length) % df.defs.length; dfPaint(); })));
$('df').addEventListener('focusout', e => { if (!$('df').contains(e.relatedTarget) && document.hasFocus()) dfClose(); });   // anything else taking the keyboard closes it
// a key or a press anywhere while the answer is on its way (typing, Esc, a click in the tree, the search window) cancels it:
// the card opens only on a page left as it was at the click. A modifier alone does not count, nor the key or click that asked
['keydown', 'pointerdown'].forEach(t => addEventListener(t, e => { if (df.wait && df.wait === df.seq && e.timeStamp > df.t && !/^(Meta|Control|Shift|Alt)$/.test(e.key || '')) df.seq++; }, true));
$('dfX').addEventListener('click', () => dfClose(true)); $('dfPath').addEventListener('click', dfGo);
$('dfClip').addEventListener('click', () => { if (pocketDef(true)) dfClose(true); });   // the paperclip: all the shown code into the pocket (tools/pocket.js), the window goes
addEventListener('resize', () => { if (!$('df').hidden) df.look.sized(); });
