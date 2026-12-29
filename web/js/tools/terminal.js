'use strict';
// ---- terminal: one command at a time through the shell, the output engraved on the right ----
// kind: which terminal it is. 'ask': the server has not said yet, or could not (the line of the page works meanwhile); 'line': the line of the page, a
// shell for each command (Windows, bash); 'shell': the same line over one live shell (BEACON_TERM=shell); 'zle': the line of zsh itself (term-keys.js)
// sh: the answer to termopen, that is the shell of 'zle'. 'none': there is none (the shell of 'shell' starts with a command by itself, tm.had); 'opening':
// asked for, what is typed waits; 'live': also while asked again for another folder; 'dead': Enter opens a new one. Only tmSet changes the two
const tm = { on: false, busy: false, run: 0, cwd: '', line: null, carry: '', hist: [], hi: -1, draft: '', fx: new Map(), fxT: 0, kind: 'ask', sh: 'none', v: null, out: null,
  get zle() { return this.kind === 'ask' ? undefined : this.kind === 'zle'; }, get dead() { return this.kind === 'zle' && this.sh !== 'live'; } };   // the same, as the rest of the page asks it
function tmSet(kind, sh) { tm.kind = kind; tm.sh = sh; }
// what the terminal hears on window and document, it hears only while the panel is open: [target, event, handler, options], put on and taken off by termToggle
const tmEars = [];
const tmHear = (ears, on) => { for (const [t, name, f, o] of ears) if (on) t.addEventListener(name, f, o); else t.removeEventListener(name, f, o); };   // twice the same is once
function tmEar(...ear) { tmEars.push(ear); if (tm.on) tmHear([ear], true); }
const tmEl = $('term'), tmLog = $('tmLog'); let tmIn = $('tmIn');   // another field when the line is that of zsh itself (term-keys.js, tm.zle)
const tmGh = document.createElement('span'), tmMenuEl = document.createElement('div');
tmGh.id = 'tmGh'; $('tmB').after(tmGh); tmMenuEl.id = 'tmMenu'; tmMenuEl.hidden = true; $('tmRow').appendChild(tmMenuEl);
try { tm.hist = JSON.parse(localStorage.getItem('beacon-term-h') || '[]').filter(x => typeof x === 'string').slice(-200); } catch (e) {}
const tmPrompt = () => (tm.cwd.replace(/[\\/]+$/, '').split(/[\\/]/).pop() || tm.cwd || '~') + ' ❯ ';
function tmPaint() {
  if (tm.zle) { for (const [c, on] of [['busy', tm.busy], ['hide', tm.hide], ['focus', document.activeElement === tmIn]]) tmEl.classList.toggle(c, !!on); return; }
  const v = tmIn.value, p = Math.min(tmIn.selectionStart == null ? v.length : tmIn.selectionStart, v.length);
  const gh = tm.ghost = tm.busy || p < v.length ? '' : tmGhostOf(v);       // the grey rest of a command: it starts under the caret
  $('tmPs').textContent = tm.busy ? '' : tmPrompt(); $('tmA').textContent = v.slice(0, p); $('tmCur').textContent = v[p] || gh[0] || ' '; $('tmB').textContent = v.slice(p + 1);   // while a command runs: what is typed on, dimmed, no prompt (terminal.css)
  tmGh.textContent = gh.slice(1); $('tmCur').classList.toggle('gh', !!gh);
  if (tm.hide) { $('tmPs').textContent = 'скрытый ввод '; $('tmA').textContent = $('tmB').textContent = ''; $('tmCur').textContent = ' '; }   // a password: not even its length
  tmEl.classList.toggle('busy', tm.busy); tmEl.classList.toggle('focus', document.activeElement === tmIn);
}
// where the output goes, tm.out: lines of the page (each command in a shell of its own), or the screen of a live shell (term-view.js, tm.v). tmView changes both
// put: what a program printed; say: a line of the page itself, a note or an error; echo: the command as given; cut: a line given up by Ctrl+C; end: a command is over
const TM_LINES = {
  put: s => tmWrite(s), say: (text, cls) => { tmAdd(text, cls); }, cut: text => { tmAdd(text, 'cmd note'); }, wipe() { tmLog.textContent = ''; }, end() {},
  echo(ps, cmd) { const row = tmAdd('', 'cmd'); row.appendChild(document.createElement('b')).textContent = ps; row.appendChild(document.createTextNode(cmd)); },
  bottom() { tmEl.scrollTop = tmEl.scrollHeight; tmFade(tmEl, tmEl.scrollTop > 2); },
};
const TM_SCREEN = {
  put: s => tm.v.feed(s), cut: text => tmSay(text, 'note'), wipe: () => tm.v.clear(), end: () => tm.v.line(null, true), bottom: soft => tm.v.bottom(soft),   // end: what comes next, a note or the background, begins a row of its own
  say: (text, cls) => tm.v.line((cls === 'err' ? '\x1b[38;2;255;138;92m' : cls ? '\x1b[90m' : '') + tmClean(text), !tm.busy && !tm.zle),   // the modes of zsh itself are not touched: v.over() is for that
  echo: (ps, cmd) => tm.v.line('\x1b[38;2;79;209;160m' + tmClean(ps) + '\x1b[37m' + tmClean(cmd), !tm.busy),
};
function tmView(v) { tm.v = v; tm.out = v ? TM_SCREEN : TM_LINES; }
tmView(null);
const tmClean = s => s.replace(/[\x00-\x1f\x7f-\x9f]/g, ' ');
function tmOut(s) { tm.out.put(s); }
function tmSay(text, cls) { tm.line = null; tm.out.say(text, cls); }
function tmEcho(ps, cmd) { tm.out.echo(ps, cmd); }
function tmWipe() { tm.out.wipe(); tm.line = null; }
function tmBottom(soft) { tm.out.bottom(soft); }
function tmFade(box, on) { if (box.classList.contains('fade') !== on) box.classList.toggle('fade', on); }   // the top edge fades (terminal.css) only while there is something above it. With a live screen term-view.js alone says when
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
// the one writer of a journal made of lines: this terminal and the window of the commit (commit.js). at: { line, carry }, the line that is open and
// what waits for its rest. o: add() → a new line, put(el) after its text has changed, end(el) → true: the line is over and gone; cr: see below
function tmLines(at, text, o) {
  text = at.carry + text; at.carry = '';
  const cut = text.match(/\x1b[^a-zA-Z\x07]{0,40}$/); if (cut) { at.carry = cut[0]; text = text.slice(0, cut.index); }
  text = text.replace(/\x1b\[[0-9;?]*[ -\/]*[@-~]|\x1b\][^\x07\x1b]*(?:\x07|\x1b\\)|\x1b[@-Z\\-_]|[\x00-\x08\x0b\x0c\x0e-\x1f]/g, '');
  if (o.cr && text.endsWith('\r')) { at.carry = '\r' + at.carry; text = text.slice(0, -1); }   // "50%\r": the line stays until what rewrites it comes
  const parts = text.split('\n'), many = parts.length > 30;
  for (let i = 0; i < parts.length; i++) {
    let s = parts[i]; const last = i === parts.length - 1;
    if (!last && s.endsWith('\r')) s = s.slice(0, -1);
    const r = s.lastIndexOf('\r'); let over = false; if (r >= 0) { s = s.slice(r + 1); over = true; }      // a progress line rewrites itself
    if (last && s === '' && !over) break;
    if (!at.line) { at.line = o.add(); at.line._t = ''; }
    const el = at.line; el._t = (over ? '' : el._t) + s; tm.fx.delete(el); el.textContent = el._t; if (o.put) o.put(el);
    if (!last) { if (!(o.end && o.end(el)) && !many && !over) tmFx(el, el._t); at.line = null; }
  }
}
function tmWrite(text) { tmLines(tm, text, { cr: true, add: () => tmAdd('', '') }); tmBottom(); }
// ---- a live shell: its output is drawn by a terminal of our own (term-view.js)
function tmLive(on) {
  if (!!tm.v === !!on) return;
  if (tm.kind !== 'ask') tmSet(on ? 'shell' : 'line', tm.sh);
  if (!on) { tm.v.stop(); tmView(null); tm.grid = null; return; }
  const was = [...tmLog.children].map(e => [e.textContent, e.className, e.querySelector('b')]); tmLog.textContent = ''; tm.line = null; tm.carry = '';
  tmView(termView(tmLog, termScreen(80, 24, { limit: 1500 }), { cell: () => tmRefit(), parsed: tmTaken, answer: s => { if (tm.busy && tm.run) call('termkeys', { run: tm.run, s }).catch(() => {}); } }));
  tm.v.caret(false); tm.v.show(tm.on); tmFit();                          // the caret is in the line below
  for (const [text, cls, b] of was) if (b) tmEcho(b.textContent, text.slice(b.textContent.length)); else tmSay(text, /err/.test(cls) ? 'err' : /note/.test(cls) ? 'note' : '');
}
// the server stops sending at 256K not confirmed (shellUnread in termshell.go), so whatever came is confirmed, drawn or dropped; in big portions, a short command asks for none
function tmTaken(n) { tm.got = (tm.got || 0) + n; tmAck(); }
// a confirmation that did not get through is not lost: it goes again a little later, or once the tab is back in the session (enter in net.js). It must
// not wait for more output: the shell may be silent for the very lack of it
function tmAck() {
  const n = tm.got || 0; if (!tm.v || n < 32768 || tm.ackT || !online) return; tm.got = 0;
  call('termack', { n }).catch(() => { tm.got += n; if (!tm.ackT) tm.ackT = setTimeout(() => { tm.ackT = 0; tmAck(); }, 500); });
}
function tmLate() { for (const o of tm.early || []) if (o.k === 'out') tmTaken(o.s.length); tm.early = null; }
// the size of the panel in characters goes to the program. One row less than fits: the line below takes it
function tmFit() {
  clearTimeout(tm.fitT); if (tm.v && tm.on && tmEl.classList.contains('alt')) hero.style.setProperty('--tm100', Math.ceil(tm.v.cell() * 100) + 20 + 'px');   // and the padding of #term
  const g = tm.v && tm.on && tm.v.size(); if (!g) return;
  if (!tm.zle) g.rows = Math.max(4, g.rows - 1); if (tm.grid && tm.grid.cols === g.cols && tm.grid.rows === g.rows) return;
  tm.grid = g; tm.v.resize(g.cols, g.rows); if ((tm.busy || tm.zle) && online) call('termsize', { ...g }).catch(() => {});
}
// a full-screen program (vim) is on the second screen or has left it: the panel grows to 100 characters and comes back, the code steps aside once. 120 ms
// later: a flash of the second screen does not jerk the code, and what zsh draws right after vim is still for the width it knew
function tmWide() { clearTimeout(tm.wideT); tm.wideT = setTimeout(tmWiden, 120); }
function tmWiden() {
  const on = !!(tm.zle && tm.m && tm.m.alt); clearTimeout(tm.wideT); if (tmEl.classList.contains('alt') === on) return;
  tmEl.classList.toggle('alt', on); hero.classList.toggle('term-alt', on); tmFit(); if (!on && tm.v) tm.v.back(); draw();
}
function tmRefit() { clearTimeout(tm.fitT); tm.fitT = setTimeout(tmFit, 120); }
new ResizeObserver(tmRefit).observe($('tmRow')); tmEar(window, 'resize', tmRefit);
function tmAdopt(run) { tm.run = run; const early = tm.early || []; tm.early = null; for (const o of early) if (o.run === run) onTerm(o); else if (o.k === 'out') tmTaken(o.s.length); }   // what the run printed before its number reached the page is not lost
// the program asks for a password (event hide): the line goes blind. tm.secret: it has asked during this command, so whatever was typed into the
// line meanwhile, before the question too, may be a part of the password: it is dropped, not kept as a draft one Enter away from the history
function tmHide(on) { if (!!tm.hide === on) return; tm.hide = on; tmIn.value = ''; if (on) tm.secret = true; }
function tmHideEnd() { tm.hide = false; if (tm.secret) tmIn.value = ''; tm.secret = false; }   // the command is over
// a live shell (termlink.go) lives as long as the socket; tm.had, kept over a reload: there was one, so a fresh one has lost its cd and export
function tmHad(on) { tm.had = on; try { if (on) sessionStorage.setItem('beacon-term-had', '1'); else sessionStorage.removeItem('beacon-term-had'); } catch (e) {} }
try { tm.had = sessionStorage.getItem('beacon-term-had') === '1'; } catch (e) {}
function tmGone(o) { tmHad(false); tmSay((o.why === 'timeout' ? 'оболочка не ответила' : 'оболочка завершилась') + ' · следующая команда откроет новую', 'note'); }
function tmSend(m) {   // a line or the end of input for the running program; the line may be a password: it goes nowhere else
  const v = m.text;
  if (v && new TextEncoder().encode(v).length > 1000) { tmSay('слишком длинная строка (до 1000 байт)', 'err'); return tmBottom(); }   // the limit of terminput (termshell.go); the line stays as it is
  if (v != null) tmIn.value = '';
  tmPaint(); tmBottom();
  call('terminput', { run: tm.run, ...m }).catch(e => {
    if (!tm.busy || !e || e.message === 'no run') return;                  // the program has just ended: the line was for it, not a command
    if (v && !tm.secret && !tmIn.value) tmIn.value = v;
    tmSay('не отправлено: ' + (e.message === 'input full' ? 'программа не читает ввод' : ERR[e.message] || e.message), 'err'); tmPaint(); tmBottom();
  });
}
function onTerm(o) {
  if (tm.hold && o.run === undefined && o.k !== 'bg') return tm.hold.push(o);   // the answer to termopen is on its way (term-keys.js)
  if (tm.zle) return tmEvent(o);
  if (o.k === 'bg') return tmOut(o.s);                                   // these two have no run
  if (o.k === 'gone') { tm.line = null; tm.carry = ''; if (o.code) tmSay('✘ ' + o.code, 'err'); tmGone(o); return tmBottom(true); }
  if (o.run > tm.run && !tm.wait) { if (o.k === 'out') tmTaken(o.s.length); return; }   // no number is on its way: a command cut off by haltRuns whose stop did not reach the server
  if (o.run > tm.run) { (tm.early = tm.early || []).push(o); if (tm.early.length > 400) { const x = tm.early.shift(); if (x.k === 'out') tmTaken(x.s.length); } return; }
  if (o.run !== tm.run) { if (o.k === 'out') tmTaken(o.s.length); return; }
  if (o.k === 'out') return tmOut(o.s);
  if (o.k === 'hide') { tmHide(!!o.on); return tmPaint(); }
  tm.line = null; tm.carry = ''; tm.busy = false; tmHideEnd(); tm.cwd = o.cwd || tm.cwd;
  if (tm.recwd) { tm.recwd = false; tmCwd(); }   // the folder changed while the command ran: its end names the old folder
  tm.out.end();
  if (o.killed) tmSay('^C', 'note'); else if (o.code) tmSay('✘ ' + o.code, 'err');
  if (o.gone) tmGone(o);
  tmPaint(); tmBottom(true);
}
const tmCols = () => { const w = $('tmCur').getBoundingClientRect().width, all = tmLog.getBoundingClientRect().width; return w > 1 && all > 0 ? Math.max(20, Math.min(400, Math.floor(all / w))) : 80; };   // the width for programs that lay out columns
async function tmRun(cmd) {
  tmEcho(tmPrompt(), cmd);
  tmIn.value = ''; tm.hi = -1; tm.draft = '';
  if (!cmd) { tmPaint(); return tmBottom(); }
  if (tm.hist[tm.hist.length - 1] !== cmd) { tm.hist.push(cmd); tm.hist = tm.hist.slice(-200); try { localStorage.setItem('beacon-term-h', JSON.stringify(tm.hist)); } catch (e) {} }
  if (cmd === 'clear' || cmd === 'cls') { tmWipe(); tmPaint(); return tmBottom(); }
  if (cmd === 'exit') { tmPaint(); return termToggle(false); }
  if (tm.kind === 'ask') tm.first = { cmd, refused: false };                              // zsh with its own line may answer yet: the command is typed into it (tmZle in term-keys.js)
  tm.busy = tm.wait = true; tm.line = null; tm.carry = '';   // the line stays open: typing on waits in it for the end; with a live shell Enter gives it to the program
  tmFit(); tmPaint(); tmBottom();
  try { const r = await call('term', { text: cmd, cols: tmCols(), ...tm.grid }); tm.wait = false; tm.first = null; tmLive(r.live);
    if (r.fresh && tm.had && tm.busy) tmSay('новая оболочка: переменные сброшены', 'note');
    if (r.live) tmHad(true);
    tmAdopt(r.run); }
  catch (e) { if (tm.zle) return; if (tm.first && tm.hold && e && e.message === 'bad command') { tm.first.refused = true; return; } tm.first = null; tm.wait = false; tmLate(); if (!tm.busy) return; tm.busy = false; tmSay(online ? 'не запустилось: ' + (e && (ERR[e.message] || e.message) || 'ошибка') : offMsg(), 'err'); tmPaint(); tmBottom(); }
}
function tmCwd(force) { if (online) tmOpen(force); if (online && !tm.busy && !tm.zle) call('term', { text: '' }).then(r => { if (tm.zle) return; tm.cwd = r.cwd || ''; if (!tm.busy) tmLive(r.live); tmPaint(); return tmAsk('root', ''); }).catch(() => {}); }   // and the opened folder's full path, for cd
// ---- Tab and the grey rest: the history here, names from the server only on Tab (op tcomplete, termcomplete.go) ----
const TM_CMDS = ['git', 'npm', 'npx', 'node', 'go', 'ls', 'cd', 'cat', 'mkdir', 'rm', 'mv', 'cp', 'code', 'pwd', 'echo', 'touch', 'grep', 'find', 'open', 'make', 'python3', 'yarn', 'pnpm', 'curl', 'clear', 'exit'];
const TM_GIT = ['status', 'add', 'commit', 'push', 'pull', 'fetch', 'checkout', 'switch', 'branch', 'merge', 'rebase', 'stash', 'log', 'diff', 'reset', 'restore', 'tag'], TM_GIT2 = ['cherry-pick'];   // the second only when the first give nothing: git ch → checkout
// D141: the usual flags of each git subcommand, offered by Tab on a word starting with "-"; stash's own subcommands too
const TM_GITF = {
  commit: '--amend --no-edit --no-verify --all --message --fixup --allow-empty', push: '--force-with-lease --force --set-upstream --tags --no-verify --delete',
  pull: '--rebase --no-rebase --ff-only', fetch: '--all --prune --tags', checkout: '-b --track --detach', switch: '-c --track --detach',
  branch: '-d -D --all --move', merge: '--no-ff --squash --abort --continue', rebase: '--continue --abort --skip --interactive', reset: '--hard --soft --mixed',
  restore: '--staged', log: '--oneline --graph --all', diff: '--staged --cached --stat', add: '--all --patch', stash: '--include-untracked', tag: '-a -d',
  'cherry-pick': '--continue --abort --skip'
}, TM_STASH = ['pop', 'apply', 'list', 'drop', 'show'];
const tmWin = () => /^[A-Za-z]:[\\/]/.test(tm.root || '') || !tm.root && /^Win/.test(navigator.platform);
// the words before the caret: {at, v (unquoted), q (its opening quote)}; cur is the one being typed ('' after a space)
function tmWords(s) {
  const out = []; let w = null, q = '';
  for (let i = 0; i < s.length; i++) {
    const ch = s[i];
    if (q) { if (ch === q) q = ''; else if (ch === '\\' && q === '"' && /["\\$`]/.test(s[i + 1] || '')) w.v += s[++i]; else w.v += ch; continue; }
    if (/\s/.test(ch)) { if (w) out.push(w); w = null; continue; }
    if (!w) w = { at: i, v: '', q: '' };
    if (ch === '"' || ch === "'") { q = ch; if (i === w.at) w.q = ch; continue; }
    if (ch === '\\' && !tmWin() && i + 1 < s.length) { w.v += s[++i]; continue; }
    w.v += ch;
  }
  return { prev: out, cur: w || { at: s.length, v: '', q: '' } };
}
function tmKind(prev, cur) {
  const a = prev.map(w => w.v), n = a.length;
  if (!n) return 'cmd';
  if (a[0] === 'git' && n === 1) return 'git';
  if (a[0] === 'git' && cur.v.startsWith('-')) return 'gitflag';
  if (a[0] === 'git' && a[1] === 'stash' && n === 2) return 'stash';
  if (a[0] === 'git' && !cur.v.startsWith('-')) {
    if (['checkout', 'switch', 'merge', 'rebase'].includes(a[1]) || a[1] === 'branch' && a.some(x => /^(-[dDm]|--delete)$/.test(x))) return 'branch';
    if ((a[1] === 'push' || a[1] === 'pull') && n >= 3) return 'rbranch';
  }
  if (a[0] === 'npm' && a[1] === 'run' && n === 2) return 'npm';
  return a[0] === 'cd' && n === 1 ? 'dir' : 'path';
}
const tmQuote = (v, q, open) => !q && !/[\s"'`$&|;<>()*?!#]/.test(v) ? v : (q = q || '"') + (q === '"' ? v.replace(/["$`]/g, '\\$&') : v) + (open ? '' : q);
// cd with nothing typed: the opened folder (when the terminal is elsewhere), then the folders of recent cd commands
function tmCdList() {
  if (tm.rootOf !== myDir && tm.rootAsk !== myDir && online) { tm.rootAsk = myDir; tmAsk('root', '').then(tmPaint, () => {}); }   // once per opened folder
  const out = [], root = tm.root && tm.rootOf === myDir ? tm.root : myDir;
  if (root && tm.cwd && tm.cwd !== myDir) out.push(root);
  for (let i = tm.hist.length - 1; i >= 0 && out.length < 12; i--) {
    const m = tm.hist[i].match(/^cd\s+(\S.*?)\s*$/); if (!m) continue;
    const d = tmWords(m[1]).cur.v; if (d && d !== '-' && d !== tm.cwd && !(d === root && tm.cwd === myDir) && !out.includes(d)) out.push(d);
  }
  return out;
}
function tmGhostOf(v) {
  if (!v) return '';
  if (/^cd\s+$/.test(v)) { const d = tmCdList()[0]; return d ? tmQuote(d, '', false) : ''; }
  for (let i = tm.hist.length - 1; i >= 0; i--) { const h = tm.hist[i]; if (h.length > v.length && h.startsWith(v)) return h.slice(v.length); }
  return '';
}
async function tmAsk(kind, word) {
  const r = await call('tcomplete', { cwd: tm.cwd, word, kind });
  if (r && r.root) { tm.root = r.root; tm.rootOf = myDir; }
  return r && Array.isArray(r.items) ? r.items : [];
}
function tmMenu(m) {
  tm.menu = m; tmMenuEl.hidden = !m; if (!m) return;
  tmMenuEl.textContent = '';
  m.items.forEach((x, i) => { const e = document.createElement('span'); e.textContent = x.endsWith('/') ? x.replace(/^.*\/(?=[^/]+\/$)/, '') : x.replace(/^.*\//, ''); if (i === m.i) e.className = 'on'; tmMenuEl.appendChild(e); });
}
function tmPut(at, end, text) { const v = tmIn.value; tmIn.value = v.slice(0, at) + text + v.slice(end); tmIn.setSelectionRange(at + text.length, at + text.length); tm.hi = -1; tmPaint(); return at + text.length; }
async function tmTab(back) {
  const m = tm.menu;
  if (m) {                                                            // the list is up: Tab walks it
    m.i = (m.i + (back ? -1 : 1) + m.items.length) % m.items.length; const x = m.items[m.i];
    m.end = tmPut(m.at, m.end, tmQuote(x, m.q, x.endsWith('/'))); return tmMenu(m);
  }
  if (tm.ghost) return tmPut(tmIn.value.length, tmIn.value.length, tm.ghost);
  const v = tmIn.value, p = tmIn.selectionStart == null ? v.length : tmIn.selectionStart, { prev, cur } = tmWords(v.slice(0, p)), kind = tmKind(prev, cur);
  let items;
  if (kind === 'cmd') items = [...new Set([...TM_CMDS, ...tm.hist.map(h => h.split(/\s+/)[0])])].filter(x => x && x.startsWith(cur.v)).sort();
  else if (kind === 'git') { items = TM_GIT.filter(x => x.startsWith(cur.v)); if (!items.length) items = TM_GIT2.filter(x => x.startsWith(cur.v)); }
  else if (kind === 'gitflag') { const had = prev.map(w => w.v); items = (TM_GITF[had[1]] || '').split(' ').filter(x => x && x.startsWith(cur.v) && !had.includes(x)); }
  else if (kind === 'stash') items = TM_STASH.filter(x => x.startsWith(cur.v));
  else {
    try { items = await tmAsk(kind, cur.v); } catch (e) { items = []; }
    if (kind === 'dir') items = [...new Set([...tmCdList().filter(d => d.startsWith(cur.v)), ...items])];
    if (tmIn.value !== v || tm.busy) return;                           // typed on meanwhile: the answer is old
  }
  if (items.length === 1) { const x = items[0], dir = x.endsWith('/'); return tmPut(cur.at, p, tmQuote(x, cur.q, dir) + (dir ? '' : ' ')); }
  if (!items.length) return;
  let pre = items[0]; for (const x of items) while (!x.startsWith(pre)) pre = pre.slice(0, -1);
  const end = pre.length > cur.v.length ? tmPut(cur.at, p, tmQuote(pre, cur.q, true)) : p;
  tmMenu({ items, i: -1, at: cur.at, end, q: cur.q || (pre !== tmQuote(pre, '', true) ? '"' : '') });
}
function termToggle(on, quiet) {
  if (on === undefined) on = !(tm.on && document.activeElement === tmIn);      // open → focus → close
  if (on && !quiet && toolStop(false, true)) return;   // quiet: the terminal of the last visit, opened while the page loads, before the socket
  if (on && !quiet && slabOn) slab.off();                              // it lies under «плита», the keys would go to a field that is not seen
  if (on && edFull) setEdH(0);                                         // the code area over the whole window steps back to its first height
  tm.on = on; tmHear(tmEars, on); if (!on) tmLetGo(); tmEl.hidden = !on; if (on && (!tm.cwd || tm.zle !== false && (tm.dead || tm.asked !== ws))) tmCwd(true);   // the shell with its own line starts when the panel is shown
  if (tm.v) { tm.v.show(on); tmFit(); } hero.classList.toggle('term-on', on); $('termBtn').classList.toggle('on', on);
  try { localStorage.setItem('beacon-term', on ? '1' : '0'); } catch (e) {}
  if (on) { if (!quiet) tmIn.focus({ preventScroll: true }); tmPaint(); tmBottom(); } else if (cur && !quiet) ta.focus({ preventScroll: true });   // quiet: the shell ended while the keyboard was elsewhere
  draw();
}
$('termBtn').addEventListener('click', () => termToggle(!tm.on));
{ let was = '1'; try { was = localStorage.getItem('beacon-term') || '1'; } catch (e) {} if (was !== '0' && innerWidth > 860) termToggle(true, true); }      // it is there from the start, unless it was closed last time
{ const back = () => { if (String(getSelection()) === '') tmIn.focus({ preventScroll: true }); }; tmEl.addEventListener('mouseup', back); tmEl.addEventListener('click', () => setTimeout(back)); }   // after a click inside a selection the browser drops it later than both events
tmEl.addEventListener('scroll', () => { if (!tm.v) tmFade(tmEl, tmEl.scrollTop > 2); }, { passive: true });
for (const ev of ['input', 'keyup', 'click', 'select', 'focus', 'blur']) tmIn.addEventListener(ev, tmPaint);
tmEar(document, 'selectionchange', () => { if (document.activeElement === tmIn) tmPaint(); });
tmIn.addEventListener('input', () => { if (tm.hide) return; energy = Math.min(1, energy + .22); kick(); });
// what is selected in the output of a live shell is copied from its model, not from the page (copied in term-view.js). Off a Mac the chord is Ctrl+Shift+C,
// which the browser has for something else
tmEar(document, 'copy', e => { const s = tm.v && e.clipboardData && tm.v.copied(); if (s) { e.preventDefault(); e.clipboardData.setData('text/plain', s); } });
tmEar(window, 'keydown', e => { if (!ED_MAC && e.code === 'KeyC' && e.ctrlKey && e.shiftKey && !e.altKey && !e.metaKey && tm.v && tm.v.picked()) { e.preventDefault(); e.stopImmediatePropagation(); document.execCommand('copy'); } }, true);
// Ctrl+C stops the running command also with the focus out of the line: output text selected with the mouse, after Esc, in the code.
// Only while the terminal is on screen; off a Mac a selection keeps Ctrl+C for copying. The line itself has its own handler below.
tmEar(window, 'keydown', e => {
  if (!tm.busy || e.target === tmIn || e.isComposing || e.code !== 'KeyC' || !e.ctrlKey || e.metaKey || e.altKey || e.shiftKey) return;
  const a = document.activeElement, picked = String(getSelection()) !== '' || !!(a && a.value != null && a.selectionStart !== a.selectionEnd);
  if (picked && !ED_MAC) return;
  e.preventDefault(); if (tm.zle) tmType('\x03'); else call('termkill').catch(() => {});
}, true);
tmIn.addEventListener('keydown', e => {
  if (e.isComposing) return;
  const ctrl = e.ctrlKey && !e.metaKey && !e.altKey;
  if (tm.menu && !['Tab', 'Shift', 'Escape'].includes(e.key)) tmMenu(null);   // any other key puts the list away and does its own work
  if (ctrl && e.code === 'KeyC' && (tm.busy || tmIn.selectionStart === tmIn.selectionEnd)) { e.preventDefault(); if (tm.busy) call('termkill').catch(() => {}); else if (tmIn.value) { tm.out.cut(tmPrompt() + tmIn.value + '^C'); tmIn.value = ''; tm.hi = -1; tmPaint(); tmBottom(); } }
  else if (ctrl && e.code === 'KeyL') { e.preventDefault(); tmWipe(); tmBottom(); }
  else if (e.key === 'Escape') { e.preventDefault(); if (tm.menu) tmMenu(null); else if (cur) ta.focus({ preventScroll: true }); else tmIn.blur(); }
  else if (e.key === 'Tab') { e.preventDefault(); if (!tm.busy) tmTab(e.shiftKey); }
  else if (tm.busy) {
    const eof = ctrl && !e.shiftKey && e.code === 'KeyD'; if (eof && (tm.v || tm.wait)) e.preventDefault();   // never the browser's bookmark
    if (!tm.v || tm.wait) return;                                       // only a live shell takes a line while it runs
    if (e.key === 'Enter') { e.preventDefault(); if (!e.repeat) tmSend({ text: tmIn.value }); }
    else if (eof && !tmIn.value) tmSend({ eof: true });
  }
  else if (e.key === 'ArrowRight' && tm.ghost && tmIn.selectionStart === tmIn.value.length && tmIn.selectionEnd === tmIn.value.length) { e.preventDefault(); tmPut(tmIn.value.length, tmIn.value.length, tm.ghost); }
  else if (e.key === 'Enter') { e.preventDefault(); tmRun(tmIn.value.trim()); }
  else if (e.key === 'ArrowUp' || e.key === 'ArrowDown') {
    e.preventDefault(); if (!tm.hist.length) return;
    if (tm.hi < 0) { if (e.key === 'ArrowDown') return; tm.draft = tmIn.value; tm.hi = tm.hist.length; }
    tm.hi += e.key === 'ArrowUp' ? -1 : 1;
    if (tm.hi >= tm.hist.length) { tm.hi = -1; tmIn.value = tm.draft; } else { tm.hi = Math.max(0, tm.hi); tmIn.value = tm.hist[tm.hi]; }
    tmIn.setSelectionRange(tmIn.value.length, tmIn.value.length); tmPaint();
  }
});
