'use strict';
// ---- commit: as in a terminal, git runs the hooks first and then wants the message. The console of the hooks is on the left,
// the message on the right, the disk between them saves. Opening the window starts git at once. ----
const cmEl = $('cm'), cmMsg = $('cmMsg'), cmOut = $('cmOut'); let cmList = [], cmBusy = false, cmT0 = 0, cmTick = 0;
const cmLog = { line: null, carry: '' };                                                    // the open line of the journal: tmLines in terminal.js
let cmChgSeq = 0;                                                                           // only the latest gitchanges request paints the ticks (answers can come out of order)
const cm = { phase: '', run: 0, early: [], armed: false, restart: false, closing: false, shut: 0, opening: false, all: false, took: null, st: '', text: '', kind: '', step: '', stepEl: null, look: null };   // phase: hook → ready → save → (push) → done, or bad. opening: Alt+K is already fetching the file list. pushDir: the folder whose push runs or failed
$('cmPush').closest('label').insertAdjacentHTML('afterend', '<label class="cm-push cap" title="git commit --no-verify: хуки pre-commit и commit-msg не запускаются. Проверка конфликтов остаётся"><input type="checkbox" id="cmNoHook">без проверок</label>');
// The phases, the questions to git, the journal, the ticks and the draft are here for every look. What the window looks like is a look: CM_LOOK, this one; another one adds itself to cmLooks with
// an on() of its own (kamin). It is chosen when the window opens (cmShow), and when somebody says the theme or the size is another one (cmLookSet); closed, the window keeps the look it has: a push goes on and writes into it.
// show(), shut() — its nodes come and go, only when the look changes; shut() takes its cover off as well. cover(on) — the page under the window, at each opening and closing.
// state(st, text, kind) — st: the classes of the state, text: its words, kind: why, by a word of its own ('' — the usual one): fresh, wait, push, checks, commit, pushfail, stop, lost, none, conflict, start, empty, post.
//   It is called before cm.phase moves on, so it goes by st and kind; cm.step — the step of git in words ('' — git does not work); called again with the same state when only the step is another one
// step(el, o) — a hook started or ended (o: hook, on, code), el: its line in the journal. say(text, cls) — the words of a line of the window itself. tail(fresh) — the journal has grown, fresh: by its first line.
// row(f, i, o) — a file as markup, o: st — its letter, on — ticked, cf — the mark of a conflict, again — the second row of a file, "изменён ещё раз"; the input with data-i (and data-b in the second row) is what the ticks go by.
// count(on, n) — how many are ticked. typed() — the message is another one (also put in by the code). empty() — Enter without a message. press() — the button under the disk.
// plain: the lines of git come without the play of letters; tall: how much of the height of the page the message may take
const CM_LOOK = cm.look = {
  plain: false, tall: .26, show() {}, shut() {}, cover() {}, step() {}, typed() {}, empty() {}, say: text => text,
  state(st, text) { cmEl.classList.remove('hook', 'rdy', 'save', 'ok', 'bad', 'dead', 'armed'); if (st) for (const c of st.split(' ')) cmEl.classList.add(c); $('cmState').textContent = text; $('cmStep').textContent = cm.step ? cm.step + '…' : ''; },   // D133d: while git works its step is shown big; nothing once it is over
  row: (f, i, o) => o.again ? `<label class="again"><input type="checkbox" data-i="${i}" data-b="1"><b class="${o.st}">${o.st}</b><span>${esc(f.path)}</span><em>изменён ещё раз</em></label>`
    : `<label><input type="checkbox"${o.on ? ' checked' : ''} data-i="${i}"><b class="${o.st}">${o.st}</b>${o.cf}<span>${esc(f.path)}</span></label>`,
  count(on, n) { $('cmCount').textContent = n ? `в коммит: ${on} из ${n}` : 'изменений нет'; $('cmAll').textContent = !n ? '' : on === n ? 'снять все' : 'выбрать все'; },
  tail() { cmOut.scrollTop = cmOut.scrollHeight; },
  press() { call('commitkill').catch(() => {}); },
};
const cmLooks = [], cmBoxes = () => [...$('cmFiles').querySelectorAll('input')];
function cmLookSet() {                                                                      // another look comes: the state, the list with its ticks and the message go over to it, git does not notice
  const look = cmLooks.find(v => v.on()) || CM_LOOK; if (look === cm.look) return;
  cm.look.shut(); cm.look = look; look.show(); if (!cmEl.hidden) look.cover(true);
  look.state(cm.st, cm.text, cm.kind); const on = cmBoxes().map(b => b.checked); cmRows(); cmBoxes().forEach((b, i) => { b.checked = on[i]; }); cmPaint(); if (!cmEl.hidden) cmGrow();
}
function cmShow() { cmLookSet(); cmEl.hidden = false; cm.look.cover(true); cmGrow(); }
function cmHide() { cmEl.hidden = true; cm.look.cover(false); if (cur) ta.focus({ preventScroll: true }); }   // in this order: a code area still covered may be hidden, and would not take the caret
function cmState(st, text, kind = '') { cm.st = st; cm.text = text; cm.kind = kind; if (!/armed/.test(st)) cm.step = /\b(hook|save)\b/.test(st) ? text : ''; cm.look.state(st, text, kind); cmWake(); }   // arming keeps the step
function cmStep(o) {                                                                        // D133d: a hook of git commit started or ended (trace2, commit.go traceSteps)
  if (cm.phase !== 'hook' && cm.phase !== 'save') return;                                   // late, after "ready" or the end
  const t = o.on ? 'хук ' + o.hook : o.hook === 'post-commit' ? 'коммит записан · git завершает' : cm.phase === 'save' ? 'запись коммита' : 'идут проверки';
  if (o.on) cm.stepEl = cmAdd('▸ хук ' + o.hook, 'step'); cm.look.step(cm.stepEl, o); if (!o.on) cm.stepEl = null;
  if (cm.armed) { cm.step = t; cm.look.state(cm.st, cm.text, cm.kind); } else cmState(cm.phase, t);   // armed: the small label keeps "сохраню после проверок"
}
function cmPaint() {
  const boxes = cmBoxes(), on = boxes.filter(b => b.checked).length, dirty = order.filter(d => d.dirty).length;
  cm.look.count(on, boxes.length);
  if (!$('cmNote').dataset.keep) $('cmNote').textContent = dirty ? `сохраню ${dirty} ${dirty % 10 === 1 && dirty % 100 !== 11 ? 'файл' : dirty % 10 >= 2 && dirty % 10 <= 4 && (dirty % 100 < 12 || dirty % 100 > 14) ? 'файла' : 'файлов'} перед коммитом` : '';   // cmSaveDirty
}
function cmNote(text) { const n = $('cmNote'); n.textContent = text; if (text) n.dataset.keep = '1'; else delete n.dataset.keep; }
const cmSig = (r, all) => JSON.stringify([!!all, r.branch, !!r.upstream, r.prefix, (r.files || []).map(f => [f.path, f.from, f.x, f.y, f.staged, f.partly])]);
function cmFilesPaint(r, all) {                                                             // a tick = the file is staged, so the commit takes it
  cmList = r.files || []; cm.prefix = r.prefix || ''; cm.sig = cmSig(r, all); cm.paintAll = !!all; $('cmBranch').textContent = (r.branch || 'HEAD не на ветке') + (r.upstream ? '' : ' · ещё не на сервере');
  cmRows();
}
function cmRows() {
  const box = $('cmFiles'), top = box.scrollTop, all = cm.paintAll;                         // C1: a repaint while the window is open keeps the scroll
  box.innerHTML = cmList.map((f, i) => {                                                    // C1: a file staged and changed again is two rows: the part taken (ticked) and "изменён ещё раз" (its tick stages the new edits)
    const cf = docs.has(f.path) && cfCount(docs.get(f.path)) ? '<i class="cf" title="в файле конфликты слияния"></i>' : '';
    return cm.look.row(f, i, { st: f.x === '?' ? 'N' : f.x !== ' ' ? f.x : f.y, on: all || f.staged, cf, again: false }) + (f.partly && !all ? cm.look.row(f, i, { st: f.y, on: false, cf: '', again: true }) : '');
  }).join('');
  box.scrollTop = top;
}
// C1: while the window is open the list follows the repository, by the topics of net.js and with no timer of its own. cm.old: the list may be
// another one. It is not asked for while git runs hooks, saves or pushes, while ticks go to the index (cm.staging: every "git add" of ours is
// an event too), nor while a start over or another request of the window for the list is on its way (cmAsk): cm.old stays, and cmWake tries again at the next step of git (cmState), at the end of
// the ticks and at the next 'repo', which every focus of the window tells as well. An answer is dropped, and asked for again, if any other
// list request or a tick came meanwhile. It repaints only when the set changed, so ticks taken by hand (they are the index) and the scroll stay.
function cmWake() { clearTimeout(cm.wakeT); if (!cmEl.hidden) cm.wakeT = setTimeout(cmPeek, 0); }   // after the code that called it: the phase is set by then, and one event of several topics asks once
// every other request for the list. The server answers in any order, so cmPeek never goes out beside one of these, and one of these sent after
// cmPeek moves cmChgSeq and drops its answer: what is painted always answers the latest request, and a change told meanwhile is asked for after it.
async function cmAsk() {
  cm.old = false; cm.asking = (cm.asking || 0) + 1;
  try { return await repoList(true); } catch (e) { cm.old = true; throw e; } finally { cm.asking--; cmWake(); }
}
async function cmPeek() {
  const can = () => !cmEl.hidden && !document.hidden && !cm.opening && !cm.asking && !cm.staging && !cm.restart && /^(ready|bad|done|pushfail)$/.test(cm.phase);
  if (cm.peeking) return;
  cm.peeking = true;
  try {
    while (cm.old && can()) {
      const my = cmChgSeq; cm.old = false; const r = await repoList();
      if (r.none) return;
      if (my !== cmChgSeq || !can()) { cm.old = true; continue; }
      const all = cm.paintAll && cm.phase === 'bad' && cmAgain(r).all;                      // a list painted "all ticked" (a failed try that took everything) stays so while that holds
      if (cmSig(r, all) !== cm.sig) { cmFilesPaint(r, all); cmPaint(); }
    }
  } catch (e) { cm.old = true; } finally { cm.peeking = false; }
}
on('repo:files', () => { cm.old = true; cmWake(); });
on('repo', b => {                                                                           // the name of the branch stands over the list, and it may change with the files the same
  const line = b ? JSON.stringify([b.branch, b.detached, b.ahead, b.behind, b.upstream]) : ''; if (line !== cm.line) { cm.line = line; cm.old = true; }
  cmWake();
});
function cmAdd(text, cls) { const d = document.createElement('div'); d.className = 'tl new' + (cls ? ' ' + cls : ''); d.textContent = cls ? cm.look.say(text, cls) : text; cmOut.appendChild(d); while (cmOut.childElementCount > 1500) cmOut.firstChild.remove(); cm.look.tail(cmOut.childElementCount === 1); return d; }
function cmWrite(text) {                                                                   // the same care as the terminal (tmLines)
  tmLines(cmLog, text, {
    add: () => cmAdd('', ''), put: d => { if (d._t.startsWith('$ ')) d.classList.add('cmd'); },
    end: d => { const own = /There was a problem with the editor|Please supply the message using/.test(d._t); if (own) d.remove(); return own || cm.look.plain; },   // git's complaint about a cancelled editor is ours to word
  });
  cm.look.tail(false);
}
// a failed commit: the files named in the log, and in the note under the list ("есть конфликты — a.ts, b.ts"), become links (path, path:line[:col], path(line,col), or ESLint's path with "line:col" rows
// under it); a click opens the file there and closes the window. Paths come from the repo root, the hook's own folder or the disk;
// one that is not a file of the project stays text.
const CM_PATH = /((?:[A-Za-z]:)?[^\s'"`()\[\]{}<>,;:|*?]+)(?::(\d+)(?::(\d+))?|\((\d+),(\d+)\))?/g;
function cmResolve(t, set, byName) {
  t = t.replace(/\\/g, '/').replace(/^\.\//, '').replace(/[.]+$/, ''); if (!/[./]/.test(t) || /^\.*$/.test(t)) return '';
  if (/^(\/|[A-Za-z]:\/)/.test(t)) { const ps = t.split('/'); for (let i = 1; i < ps.length; i++) { const p = ps.slice(i).join('/'); if (ps[i - 1] === rootName && set.has(p)) return p; } return ''; }   // absolute: under the project's own folder
  if (set.has(t)) return t;
  const pre = cm.prefix || ''; if (pre && t.startsWith(pre) && set.has(t.slice(pre.length))) return t.slice(pre.length);   // from the repo root, the project being a folder in it
  const end = '/' + t, hits = (byName.get(t.slice(t.lastIndexOf('/') + 1)) || []).filter(p => p.endsWith(end)); return hits.length === 1 ? hits[0] : '';   // from the folder the hook ran in: only if one file fits
}
function cmLinkEl(text, path, line, col) { const a = document.createElement('span'); a.className = 'cmLink'; a.textContent = text; a.dataset.path = path; if (line) a.dataset.line = line; if (col) a.dataset.col = col; a.title = path + (line ? ':' + line + (col ? ':' + col : '') : ''); return a; }
function cmLinkText(text, set, byName) {                                                    // text → [text, link, text, …] (empty: no file in it); head: the line is one path alone
  const out = []; let at = 0, m, head = ''; CM_PATH.lastIndex = 0;
  while ((m = CM_PATH.exec(text))) {
    const path = cmResolve(m[1], set, byName); if (!path) continue;
    const tok = m[1].replace(/[.]+$/, ''), line = m[2] || m[4], col = m[3] || m[5], whole = tok.length < m[1].length ? tok : m[0];
    out.push(text.slice(at, m.index), cmLinkEl(whole, path, tok.length < m[1].length ? '' : line, tok.length < m[1].length ? '' : col)); at = m.index + whole.length;
    if (text.trim() === m[0]) head = path;
  }
  if (out.length) out.push(text.slice(at));
  return { out, head };
}
async function cmLinks() {
  const prep = cm.prep; let list = fileList;
  try { list = await treeLoad(); } catch (e) {}                                             // files the hook names may be newer than the list the page has
  if (cm.prep !== prep || cm.phase !== 'bad' || cmEl.hidden) return;
  const set = new Set(list), byName = new Map(); let head = '';                             // head: the file of an ESLint block ("path", then "  3:5  error …")
  for (const p of list) { const b = p.slice(p.lastIndexOf('/') + 1), l = byName.get(b); if (l) l.push(p); else byName.set(b, [p]); }
  for (const el of cmOut.children) {
    if (el.dataset.linked) { continue; } el.dataset.linked = '1';
    const text = el._t !== undefined ? el._t : el.textContent, rc = head && /^(\s+)(\d+):(\d+)(?=\s)/.exec(text);
    if (rc) { tm.fx.delete(el); el.textContent = rc[1]; el.append(cmLinkEl(rc[2] + ':' + rc[3], head, rc[2], rc[3]), text.slice(rc[0].length)); continue; }
    const l = cmLinkText(text, set, byName); head = l.head;
    if (l.out.length) { tm.fx.delete(el); el.textContent = ''; el.append(...l.out); }
  }
  const note = $('cmNote');                                                                 // the note under the list: kept (cmNote) and not linked yet
  if (note.dataset.keep && !note.querySelector('.cmLink')) { const l = cmLinkText(note.textContent, set, byName); if (l.out.length) { note.textContent = ''; note.append(...l.out); } }
}
async function cmLinkClick(e) {
  const a = e.target.closest && e.target.closest('.cmLink'); if (!a) return;
  const { path } = a.dataset, line = +a.dataset.line || 0, col = +a.dataset.col || 0;
  cmClose(); if (!await openFile(path) || !cur || cur.path !== path || !line) return;
  gotoLine(line); const ln = Math.max(0, Math.min(nLines - 1, line - 1)), b = starts[ln], e2 = ln + 1 < nLines ? starts[ln + 1] - 1 : ta.value.length;
  if (col) { const c = Math.min(b + col - 1, e2); ta.setSelectionRange(c, c); draw(); }
}
cmOut.addEventListener('click', cmLinkClick); $('cmNote').addEventListener('click', cmLinkClick);
function cmClock(on) { clearInterval(cmTick); if (on) { cmT0 = performance.now(); cmTick = setInterval(() => { $('cmRun').textContent = ((performance.now() - cmT0) / 1000).toFixed(1).replace('.', ',') + ' с'; }, 100); } }
function cmAdopt(run) { cm.run = run; const early = cm.early; cm.early = []; for (const o of early) if (o.run === run) onCommit(o); }
function onCommit(o) {
  if (o.run > cm.run) { cm.early.push(o); if (cm.early.length > 400) cm.early.shift(); return; }
  if (o.run !== cm.run) return;
  if (o.k === 'out') return cmWrite(o.s);
  if (o.k === 'ready') return cmReady(o);
  if (o.k === 'step') return cmStep(o);
  if (o.k === 'wait') { cmAdd('… хук post-commit оставил работать свои процессы · жду их конца' + ($('cmPush').checked ? ', push после' : '')); return cmState('save', 'хук post-commit ещё работает', 'wait'); }   // D133: the commit is not over yet, nor is it pushed
  cmEnd(o);
}
function cmFail(text) { cmBusy = false; cm.armed = false; cm.phase = 'bad'; cmClock(false); if (cmOut.querySelector('.idle')) cmOut.textContent = ''; cmAdd('✘ ' + text, 'err'); cmState('bad', 'не запустилось', 'start'); cmNote(text); }
// cmHalt: the run of git is over (haltRuns in net.js). The window stops its clock, says what became of the commit and stays open with the message
// as typed; cut off while git was saving, the commit may have been made, so the phase is 'lost' and the next press of the disk looks at HEAD
// first (cmDisk)
function cmHalt(why) {
  if ((!cmEl.hidden || cm.phase === 'push') && (cmBusy || cm.phase === 'ready')) {   // push goes on with the window closed
    if (online) call('commitkill').catch(() => {});
    const was = cm.phase;
    cmClock(false); cmBusy = false; cm.armed = false; cm.restart = false; cmLog.line = null; cmLog.carry = '';
    if (cmOut.querySelector('.idle')) cmOut.textContent = '';
    const what = was === 'push' ? 'коммит сделан, push остановлен' : was === 'save' ? 'коммит мог состояться · диск проверит' : 'git остановлен, коммита нет';
    cm.phase = was === 'push' ? 'pushfail' : was === 'save' ? 'lost' : 'bad'; cmAdd('✘ ' + why + ' · ' + what, 'err'); cmState('bad', 'остановлено', was === 'save' ? 'lost' : 'stop'); cmNote(why + ' · ' + what);
    if (cmEl.hidden) flash(why + ' · ' + what, true);                                         // push went on with the window closed: say it here
  }
  cm.run = 0; cm.early = [];
}
// D138: a new try takes the working tree as it is now. A try that took everything ("git add -A": every opening of the window, D144) and failed
// is followed by one that takes everything again: what the hook or the user changed since, new files included; unless the index was
// changed meanwhile (a file that try took is no longer staged). Files picked by hand: those the try took whole are staged again as they
// are now; a file staged in part on purpose stays as it is, and new files stay out, as at the first try.
function cmAgain(r) {
  const took = cm.took || new Set(), here = new Map(r.files.map(f => [f.path, f]));
  if (!r.anyStaged) return { all: true, again: [] };
  if (cm.all && [...took].some(p => here.has(p)) && [...took].every(p => !here.has(p) || here.get(p).staged)) return { all: true, again: [] };
  return { all: false, again: r.files.filter(f => took.has(f.path) && f.partly) };
}
async function cmRestage(files) {                                                           // repo.list goes even with no files: the disk pressed again (cmRetry) stands on it, or the list from before "git add -A" would put the ticks out
  cm.staging = (cm.staging || 0) + 1;
  try { for (const f of files) { await call('gitstage', { path: f.path, push: true }); f.partly = false; } } finally { repo.list = null; cm.staging--; cmWake(); }
}
async function cmSaveDirty() {                                                              // D138: unsaved buffers go to disk first, the way Cmd+S saves them (formatter included), but for a file changed on disk: it stays unsaved (docs.js)
  const ds = order.filter(d => d.dirty), back = cur; if (!ds.length) return true;
  for (const d of ds) { if (!docs.has(d.path)) continue; if (d !== cur) show(d); await save(true); }
  if (back && cur !== back && docs.has(back.path)) show(back);
  if (!cmEl.hidden) cmMsg.focus();
  return !ds.some(d => d.dirty && docs.has(d.path));
}
function cmUnsaved() {                                                                      // why cmSaveDirty failed. A file changed on disk is told here alone, by name; any other reason save() has said itself
  const cf = order.filter(d => d.dirty && d.conflict).map(d => base(d.path));
  return cf.length ? cf.join(', ') + (cf.length > 1 ? ' изменены' : ' изменён') + ' на диске · коммит не запускаю' : 'не все файлы сохранены: коммит не запускаю';
}
function cmNone() { const boxes = [...$('cmFiles').querySelectorAll('input')]; return boxes.length > 0 && boxes.every(b => !b.checked); }
async function cmOpen() {
  if (toolStop()) return;
  if (!cmEl.hidden) return cmMsg.focus(); if (pk.view === 'km') peekClose();               // one thing at a time at the left of «камин»
  if (cm.phase === 'push') { cmShow(); cm.old = true; cmWake(); return cmMsg.focus(); }   // closed during push: shown as it is
  if (cm.opening) return;                                                                   // a second Alt+K while the list is still loading must not start a second git and call the first one busy
  cm.opening = true;
  try {
    if (!await cmSaveDirty()) return flash(cmUnsaved(), true);   // a save still formatting returns without a word (docs.js)
    let r; cm.old = false; try { r = await repoList(true, true); } catch (e) { return flash(ERR[e.message] || 'git не ответил', true); }   // D144: opening takes everything ("git add -A" on the server, a merge conflict fixed on disk included); a tick taken off lives only while the window is open
    if (r.none) return flash('здесь нет репозитория', true);
    if (!r.files.length && cm.phase === 'pushfail' && cm.pushDir === myDir) { cmFilesPaint(r, false); cmPaint(); cmShow(); return cmMsg.focus(); }   // the last push failed here and there is nothing newer: its window as it was, the disk pushes again. With new edits it is a usual opening: the push of the new commit takes the old one along
    if (!r.files.length) return flash('нечего коммитить: изменений нет');
    cmFilesPaint(r, false); cmMsg.value = lsGet('beacon-commit-msg', '') || ''; $('cmPush').checked = !!lsGet('beacon-commit-push', 1); $('cmNoHook').checked = false; cm.closing = false; cmNote('');
    cmShow(); cmPaint(); cmMsg.focus(); cmMsg.setSelectionRange(cmMsg.value.length, cmMsg.value.length);
    cmPrep(true, r);
  } finally { cm.opening = false; }
}
async function cmPrep(all, taken, armed) {                                                  // start git: the hooks run now, while the message is being written. taken: the answer of the opening, which has taken everything already and names the conflicts. armed: a start over for a changed tick (cm.restart) keeps the Enter pressed before it; any other start begins without
  if (!all && cmNone()) { cmBusy = false; cm.armed = false; cm.restart = false; cm.phase = 'bad'; cmClock(false); cmOut.textContent = ''; cmLog.line = null; cmLog.carry = ''; $('cmRun').textContent = ''; cmAdd('✘ не выбрано ни одного файла', 'err'); cmState('bad', 'не выбрано', 'none'); cmNote('не выбрано ни одного файла'); return; }   // the log of the last run no longer applies
  cm.all = !!all; cm.took = new Set([...$('cmFiles').querySelectorAll('input')].filter(b => b.checked).map(b => cmList[+b.dataset.i]).filter(f => f && (all || !f.partly)).map(f => f.path));   // what this try takes (cmAgain)
  cm.phase = 'hook'; cm.armed = !!armed; cm.restart = false; cmBusy = true; cmOut.textContent = ''; cmLog.line = null; cmLog.carry = ''; $('cmRun').textContent = '';
  cmAdd('запускаю git…', 'idle'); cmState('hook', 'идут проверки'); if (armed) cmState('hook armed', 'сохраню после проверок'); cmClock(true);
  cm.head = null; const prep = cm.prep = (cm.prep || 0) + 1; if (repo.watch && repo.head) cm.head = repo.head.slice(repo.head.lastIndexOf('\n') + 1); else call('gitlog').then(r => { if (cm.prep === prep) cm.head = r.head || ''; }).catch(() => {});   // HEAD before this commit: a save cut off half-way is checked against it (cmDisk)
  cm.nohook = $('cmNoHook').checked; let r; try { r = await (taken && (taken.markers || taken.markErr) ? taken : call('gitprep', { def: !!all && !taken, noHook: cm.nohook })); }
  catch (e) { const why = e && e.message || 'ошибка'; if (cm.phase !== 'hook') return; if (why === 'cancelled' && cm.restart === true) return cmPrep(false, null, cm.armed); return cmFail(why === 'busy' ? 'прошлый запуск git ещё не закончился: попробуйте через пару секунд' : why === 'offline' ? offMsg() : 'сервер ответил: ' + (ERR[why] || why)); }   // not hook: haltRuns already said why
  if (r.markers || r.markErr) {                                                             // D144: a file is still in conflict (unresolved, or a conflict block in it), or git could not tell: git is not started
    if (cm.phase !== 'hook') return; const t = r.markers ? 'нельзя закоммитить: есть конфликты — ' + r.markers.join(', ') : 'не удалось проверить маркеры конфликта: ' + r.markErr;
    cmBusy = false; cm.armed = false; cm.restart = false; cm.phase = 'bad'; cmClock(false); cmOut.textContent = ''; cmLog.line = null;
    cmAdd('✘ ' + t + (r.markers ? ' · исправьте конфликт, сохраните и нажмите на диск' : ''), 'err'); cmState('bad', r.markers ? 'есть конфликты' : 'не запустилось', r.markers ? 'conflict' : 'start'); cmNote(t); if (r.markers) cmLinks(); return flash(r.markers ? 'нельзя закоммитить: есть конфликты' : 'не удалось проверить маркеры конфликта', true);
  }
  cmOut.textContent = ''; if (cm.nohook) cmAdd('▸ без проверок: хуки pre-commit и commit-msg не запускаются', 'step'); cmAdopt(r.run);
}
function cmReady(o) {                                                                       // the hooks are through and git is waiting for the message
  cm.phase = 'ready'; cmClock(false); cmAdd(cm.nohook ? '✔ проверки пропущены · git ждёт сообщение' : '✔ проверки пройдены · git ждёт сообщение', 'ok'); cmState('rdy', 'жду сообщение');
  if (o.msg && !cmMsg.value.trim()) { cmMsg.value = o.msg; cmGrow(); }                      // what a prepare-commit-msg hook put there, e.g. a ticket number
  // asked anew, never from memory: a hook that wrote into a file in place (prettier --write) is not heard by the watching of the folders
  const my = ++cmChgSeq; cmAsk().then(r2 => { if (my === cmChgSeq && !r2.none && cm.phase === 'ready') { cmFilesPaint(r2, false); cmPaint(); } else cm.old = true; }).catch(() => {});
  if (cm.armed) cmSubmit(); else snd('tick');
}
async function cmSubmit() {
  const msg = cmMsg.value.trim().replace(/^([^\n]+)\n(?!\n)/, '$1\n\n');                     // git wants an empty line between the subject and the body
  if (cmNone()) { cm.armed = false; cmNote('не выбрано ни одного файла'); cmState('bad', 'не выбрано', 'none'); return cmMsg.focus(); }
  if (cm.restart === 'fresh') return;                                                     // already starting over: a second Enter must not kill again
  if (order.some(d => d.dirty)) { cm.armed = true; cm.restart = 'fresh'; cmState('hook armed', 'сохраню файлы и начну заново', 'fresh'); return call('commitkill').catch(() => {}); }   // D138: git has the files as they were on disk
  if (!msg) { cm.armed = false; cmNote('напишите сообщение коммита'); cmState(cm.phase === 'ready' ? 'rdy' : 'hook', cm.phase === 'ready' ? 'сохранить' : 'идут проверки'); cm.look.empty(); return cmMsg.focus(); }
  cmNote(''); lsSet('beacon-commit-msg', cmMsg.value); lsSet('beacon-commit-push', $('cmPush').checked ? 1 : 0);
  if (cm.phase === 'hook') { cm.armed = true; return cmState('hook armed', 'сохраню после проверок'); }
  cm.subj = msg.split('\n')[0]; cm.phase = 'save'; cmState('save', 'запись коммита'); cmClock(true);
  try { await call('gitmsg', { text: msg }); } catch (e) { if (cm.phase !== 'save') return; cm.phase = 'ready'; if (!cm.restart) cm.armed = false; cmClock(false); cmState('rdy', 'жду сообщение'); cmNote('не удалось передать сообщение: ' + (e && e.message || 'ошибка')); }
}
async function cmEnd(o) {
  const was = cm.phase; cmClock(false); cmBusy = false; cmLog.line = null;
  if (cm.closing) return;
  if (cm.restart === 'fresh') { cm.phase = 'hook'; cmBusy = true; cmState('hook armed', 'сохраняю файлы', 'fresh'); return cmRetry(true); }   // busy till git runs again: Enter must not go to the git just killed
  if (cm.restart) return cmPrep(false, null, cm.armed);
  if (was === 'push') {
    if (o.code === 0 && !o.killed) { cmAdd('✔ закоммичено и запушено', 'ok'); cmState('ok', 'готово'); cm.phase = 'done'; flash('закоммичено и запушено'); snd('save'); }
    else { cmAdd('✘ коммит сделан, но push не прошёл' + (o.killed ? ' (остановлен)' : ', код ' + o.code), 'err'); cmState('bad', 'push не прошёл', o.killed ? 'stop' : 'pushfail'); cm.phase = 'pushfail'; flash('push не прошёл', true); }
  } else if (o.code === 0 && !o.killed) {                                                    // committed
    cm.all = false; cm.took = null; lsSet('beacon-commit-msg', ''); cmMsg.value = ''; cmGrow(); ringEl.classList.add('ping'); setTimeout(() => ringEl.classList.remove('ping'), 760);
    if (o.hookCode) { cmAdd('✘ коммит сделан, но хук post-commit упал, код ' + o.hookCode + ($('cmPush').checked ? ' · push не делаю' : ''), 'err'); cmState('dead', 'post-commit упал', 'post'); cm.phase = 'done'; flash('хук post-commit упал', true); return; }   // D133: git ignores it, the window does not; the disk is dead: it neither pushes nor commits again (cmDisk)
    if ($('cmPush').checked) { cm.phase = 'push'; cm.pushDir = myDir; cmBusy = true; cmState('save', 'отправка (push)', 'push'); cmClock(true); try { const r = await call('gitpush'); cmAdopt(r.run); } catch (e) { if (cm.phase !== 'push') return; cmBusy = false; cmClock(false); cm.phase = 'pushfail'; cmAdd('✘ push не запустился: ' + (e && (ERR[e.message] || e.message) || 'ошибка'), 'err'); cmState('bad', 'push не прошёл', 'pushfail'); } }
    else { cmAdd('✔ закоммичено', 'ok'); cmState('ok', 'готово'); cm.phase = 'done'; flash('закоммичено'); snd('save'); }
  } else {
    cm.phase = 'bad';
    if (o.killed) { cmAdd('✘ остановлено', 'err'); cmState('bad', 'остановлено', 'stop'); }
    else if (was === 'save') { cmAdd('✘ коммит не прошёл, код ' + o.code, 'err'); cmState('bad', 'не прошёл', 'commit'); flash('коммит не прошёл', true); }
    else if (cmNone()) { cmAdd('✘ не выбрано ни одного файла', 'err'); cmState('bad', 'не выбрано', 'none'); cmNote('не выбрано ни одного файла'); }
    else { cmAdd('✘ проверки не прошли, код ' + o.code + ' · поправьте и нажмите на диск', 'err'); cmState('bad', 'повторить', 'checks'); flash('проверки не прошли', true); }   // the message stays
    if (!o.killed) cmLinks();
  }
  const my = ++cmChgSeq; cmAsk().then(r2 => { if (my === cmChgSeq && !r2.none) { cmFilesPaint(r2, cm.phase === 'bad' && cm.all && cmAgain(r2).all); cmPaint(); } }).catch(() => {});   // failed: ticks show what the next try takes
}
function cmDisk() {                                                                         // the disk, or Enter in the message
  if (cmEl.classList.contains('dead')) return;                                              // post-commit failed: nothing to start from here
  if (cm.phase === 'lost') return call('gitlog').then(r => {                                // the save was cut off (haltRuns): HEAD moved to a commit with this subject = it was made
    const c = r.head && r.head !== cm.head && (r.commits || []).find(x => x.h === r.head);
    if (c && c.s === cm.subj) {
      lsSet('beacon-commit-msg', ''); cmMsg.value = ''; cmGrow(); cm.phase = 'done'; cmNote(''); cmAdd('✔ коммит сделан', 'ok'); cmState('ok', 'готово'); flash('коммит сделан'); snd('save');
      const my = ++cmChgSeq; return cmAsk().then(r2 => { if (my === cmChgSeq && !r2.none) { cmFilesPaint(r2, false); cmPaint(); } }).catch(() => {});
    }
    cm.phase = 'bad'; cmDisk();
  }).catch(e => cmNote(ERR[e.message] || 'git не ответил'));
  if (cm.phase === 'hook' || cm.phase === 'ready') return cmSubmit();
  if (cm.phase === 'save' || cm.phase === 'push') return;
  if (cm.phase === 'pushfail' && cm.pushDir !== myDir) return cmNote('этот push — в другой папке: ' + cm.pushDir);   // the project was changed while it ran behind the closed window: never push another repository
  if (cm.phase === 'pushfail') { cm.phase = 'push'; cmBusy = true; cmState('save', 'отправка (push)', 'push'); cmClock(true); return call('gitpush').then(r => cmAdopt(r.run)).catch(e => { if (cm.phase !== 'push') return; cmBusy = false; cmClock(false); cm.phase = 'pushfail'; cmState('bad', 'push не прошёл', 'pushfail'); cmNote('push не запустился: ' + (e && (ERR[e.message] || e.message) || 'ошибка')); }); }
  if (cm.phase === 'bad' && cmNone()) return cmPrep(false);                                 // all ticks taken off: say so, do not tick everything and "git add -A"
  cmRetry(false);
}
async function cmRetry(arm) {                                                               // done or failed: once more, from the files as they are now (D138); a list asked for earlier no longer paints
  const shut = cm.shut, gone = () => shut !== cm.shut || cmEl.hidden;                       // closed while saving or asking git: start nothing behind the closed window
  const stop = (note, state, kind) => { if (arm) { cm.armed = false; cm.restart = false; cmBusy = false; cm.phase = 'bad'; cmState('bad', state, kind); } cmNote(note); cm.old = true; cmWake(); };
  try {
    if (!await cmSaveDirty()) { if (gone()) return; cm.armed = false; cm.restart = false; cmBusy = false; cm.phase = 'bad'; cmState('bad', 'не сохранено', 'start'); if (order.some(d => d.dirty && d.conflict)) snd('err'); return cmNote(cmUnsaved()); }
    if (gone()) return;
    let my, r; do { my = ++cmChgSeq; r = await cmAsk(); if (gone()) return; } while (arm && my !== cmChgSeq);   // ticks changed meanwhile: ask again, the start over must go on
    if (my !== cmChgSeq) return;
    if (r.none || !r.files.length) return stop('изменений нет: коммитить нечего', 'нечего', 'empty');
    const a = cmAgain(r); await cmRestage(a.again); if (gone()) return;
    cmFilesPaint(r, a.all); cmPaint(); cmNote(''); cmPrep(a.all); if (arm) cm.armed = true;
  } catch (e) { if (!gone()) stop(ERR[e.message] || 'git не ответил', 'ошибка', 'start'); }
}
function cmClose() {
  if (cmEl.hidden) return; lsSet('beacon-commit-msg', cmMsg.value); cm.shut++; cm.restart = false; cm.armed = false;   // a start over on its way (cmRetry) stops here
  if (cm.phase === 'push' || cm.phase === 'pushfail') return cmHide();   // the commit is made: push goes on, its result comes as a flash (cmEnd); a failed one waits for the next opening (cmOpen)
  if (cmBusy || cm.phase === 'ready') { cm.closing = true; call('commitkill').catch(() => {}); }   // git is still waiting: let it go, nothing is committed
  cmClock(false); cmBusy = false; cm.phase = ''; cmState('', ''); cmHide();
}
function cmGrow() { cmMsg.style.height = 'auto'; cmMsg.style.height = Math.min(cmMsg.scrollHeight + 2, innerHeight * cm.look.tall) + 'px'; cm.look.typed(); }
function cmHeld(boxes) {                                                                    // a merge goes on: a file left out would end it with our version alone, so ticks taken off come back
  if (gitOp !== 'merge' || !boxes.some(b => !b.checked)) return false;
  for (const b of boxes) b.checked = true; cmNote('идёт слияние: файлы снять нельзя'); return true;
}
async function cmToggle(boxes) {                                                            // ticks changed: the index follows, and the hooks start over on the new set
  cmNote('');
  ++cmChgSeq;                                                                               // a file list asked for before these ticks changed must not paint the old ones back
  cm.staging = (cm.staging || 0) + 1;
  try { for (const b of boxes) if (b.checked || !b.dataset.b) await call('gitstage', { path: cmList[+b.dataset.i].path, push: b.checked }); } catch (e) { cmNote('git не смог изменить набор файлов'); }   // "изменён ещё раз" unticked: nothing to take back
  if (boxes.some(b => (cmList[+b.dataset.i] || {}).partly)) { const my = ++cmChgSeq; try { const r = await cmAsk(); if (my === cmChgSeq && !r.none) cmFilesPaint(r, false); } catch (e) {} } else repo.list = null;   // C1: the two rows of a file become one. A list asked for before these ticks is no answer any more
  cm.staging--; cmWake();
  cmPaint();
  if (cm.restart === 'fresh') return;                                                     // starting over already (cmRetry): it reads the new ticks
  if (cmBusy || cm.phase === 'ready') { if (cm.phase === 'save' || cm.phase === 'push') return; cm.restart = true; call('commitkill').catch(() => {}); } else cmPrep(false);
}
$('cmBtn').addEventListener('click', cmOpen);
$('cmForm').addEventListener('submit', e => { e.preventDefault(); cmDisk(); });
$('cmStop').addEventListener('click', () => cm.look.press());
cmMsg.addEventListener('input', () => { cmGrow(); cmNote(''); cmPaint(); });
cmMsg.addEventListener('keydown', e => { if (e.key === 'Enter' && (e.metaKey || e.ctrlKey) && !e.isComposing) { e.preventDefault(); cmDisk(); } });   // Enter is a new line, as in any text; Cmd/Ctrl+Enter saves
$('cmFiles').addEventListener('change', e => { if (!cmHeld([e.target])) cmToggle([e.target]); });
$('cmNoHook').addEventListener('change', () => {                                            // "без проверок": git already running starts over with or without the hooks; after the end the next try reads the tick
  if (cm.restart === 'fresh' || cm.phase === 'save' || cm.phase === 'push') return;
  if (cmBusy || cm.phase === 'ready') { cm.restart = true; call('commitkill').catch(() => {}); }
});
$('cmAll').addEventListener('click', () => { const boxes = [...$('cmFiles').querySelectorAll('input')], all = boxes.every(b => b.checked), ch = boxes.filter(b => b.checked === all); for (const b of ch) b.checked = !all; if (!cmHeld(ch)) cmToggle(ch); });
cmEl.addEventListener('mousedown', e => { if (e.target === cmEl || e.target === $('cmForm')) cmClose(); });
