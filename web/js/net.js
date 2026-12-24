'use strict';
// ---- the socket ----
const demo = location.protocol === 'file:' || !/^(127\.0\.0\.1|localhost)$/.test(location.hostname);
let ws = null, seq = 0; const pend = new Map();
// one tab per server (the opened folder is shared, so a second tab could save into another project). Every load of the page has its own id,
// kept in memory only: a duplicated tab gets a new one. hello carries it, and the git frame shows the same one
const SID = Array.from(crypto.getRandomValues(new Uint8Array(8)), b => b.toString(16).padStart(2, '0')).join('');
// myDir is the folder this tab works in, '' until it has one: the server's when the tab first enters the session, afterwards only what the tab itself
// opened (Alt+O). hello never changes it. Every command but hello carries it as root, and the server refuses everything but AWAY_OPS when the root
// is not its own folder. Until the tab has a folder it sends nothing but hello; while the tab is away (see docs.js) only AWAY_OPS.
// The git frame (git.html) asks beaconDir for the same folder before each of its commands
let myDir = '';
const AWAY_OPS = new Set(['hello', 'dirs', 'chroot', 'termkill', 'commitkill', 'livestop', 'close', 'termack', 'seen']);   // the commands with no folder in them, the same list as the rows marked anywhere in ops.go: the way out, stopping this socket's own processes, and confirming what they print
window.beaconDir = () => myDir;
window.beaconBoot = () => boot;   // the git frame sends it in its hello too, so a frame of a tab from an earlier run stays out as well
// boot: the server's run stamp from this tab's first hello, '' before it. Every hello carries it back; a server started again has another
// stamp and keeps a tab that shows the old one out of the session (see oldRun)
let boot = '';
// offWhy: why the socket gets no connection, said by the status line instead of a bare «нет связи»; '' while connected or not yet known
let offWhy = '';
function call(op, args) {
  return new Promise((res, rej) => { if (!myDir && op !== 'hello') return rej(new Error('no folder')); if (away && !AWAY_OPS.has(op)) return rej(new Error('folder away')); if (!online || ws.readyState !== 1) return rej(new Error('offline')); const id = ++seq; pend.set(id, [res, rej]); ws.send(JSON.stringify(Object.assign({ id, op }, op === 'hello' ? { sid: SID, boot } : { root: myDir }, args))); });
}
async function onDiskChange(path, mtime, gone) {
  const d = docs.get(path); if (!d || (!gone && !d.gone && mtime === d.mtime)) return;   // a file back after 'gone' is read again even with the old mtime (restored with its time)
  if (gone) { d.conflict = d.gone = true; if (d === cur) flash('файл удалён на диске', true); return; }
  if (d.dirty) { d.conflict = true; d.gone = false; if (d === cur) paintTag(); return; }   // the edits stay; saving asks on the first press
  try {
    const r = await call('open', { path }); d.text = d.saved = d.last = r.text; d.hist = []; d.redo = []; d.mtime = r.mtime; d.crlf = r.crlf; d.conflict = d.gone = false;
    if (d === cur) { const s = ta.selectionStart, top = edBody.scrollTop; ta.value = r.text; ta.setSelectionRange(Math.min(s, r.text.length), Math.min(s, r.text.length)); rescan(); edBody.scrollTop = top; draw(); flash('обновлён с диска'); }
    marksNow(d);   // after the field has the new text: the marks of the open tab are made from it
  } catch (e) {}
}
// the page and the server have to be the same build: an old tab on a new server (or the other way round) is the usual reason for "it stopped working"
const PAGE = '__BEACON_PAGE__', NEED_SERVER = 53;
if (PAGE === '__BEACON_PAGE__') $('buildTag').hidden = true;                                 // opened as a file: the stamp was never written, so the placeholder stays hidden
function stale(h) {
  if ((h.v || 0) < NEED_SERVER) { online = false; flashMsg = ['сервер старой версии · остановите его и запустите заново', true]; clearTimeout(flashT); paintTag(); return true; }
  setTimeout(() => { if (tm.on && !(tm.zle && !tm.dead && tm.asked === ws)) tmCwd(); }, 0);   // a live shell of this connection stays as it is; another folder asks by itself (enter, chroot in palette.js)
  if (h.page && PAGE.length === 8 && h.page !== PAGE) {
    stash(); if (!order.some(d => d.dirty)) { location.reload(); return true; }
    flashMsg = ['страница обновилась · сохраните файлы и обновите вкладку', true]; clearTimeout(flashT); paintTag();
  }
  return false;
}
// the window in front again: hello alone. The server looks at the repository once and tells a change as the event "repo". away: is the folder back
addEventListener('focus', () => { if (online) { if (away) enter(false); else call('hello').then(h => { if (!stale(h) && h.rev) repoTake(h); }).catch(() => {}); } });
// ---- the repository: the server says when it is another one (repo.go), the page never asks after its own actions ----
// rev and frev: the last state taken and the last one with other changed files; head: the folder and the commit of HEAD; watch: the server hears of every change from the system
// list: the answer (a promise) with the changed files of this state, asked for once however many want it: repoList
// listRev: the state that answer has seen (its rev; the list may be newer), -1 while it is on its way; askRev: rev when it was asked for
const repo = { rev: 0, frev: 0, head: '', watch: false, list: null, listDir: '', listRev: 0, askRev: 0 };
function repoTake(o) {   // the event "repo", or the answer of hello, which carries the same fields
  if (away || (myDir && o.dir !== myDir) || o.rev < repo.rev) return;                       // the state of another tab's folder, or an answer older than an event
  const files = o.frev !== repo.frev, head = o.dir + '\n' + o.oid, moved = head !== repo.head;
  if (repo.listRev >= 0 && o.rev > repo.listRev) repo.list = null;                         // the event of a state the list has seen (one's own "git add") leaves it; one on its way is judged by its answer
  repo.rev = o.rev; repo.frev = o.frev; repo.head = head;
  if (!!o.watch !== repo.watch) { repo.watch = !!o.watch; emit('repo:watch', repo.watch); }
  emit('repo', o.branch); if (files) emit('repo:files'); if (moved) emit('repo:head');
}
// the changed files (gitchanges) for the radar and the commit window: one request after a change, the later askers get the same answer. fresh: ask
// git now, after an action of one's own whose event is still on its way. add: the server takes everything into the index first (the window opens)
function repoList(fresh, add) {
  if (!fresh && repo.list && repo.listDir === myDir) {
    if (repo.listRev >= 0 || repo.askRev === repo.rev) return repo.list;
    return repo.list.then(r => (r.rev || 0) >= repo.rev ? r : repoList(), () => repoList());   // told of a change since it was asked for: good only if it has seen that one
  }
  const p = repo.list = add ? call('gitchanges', { def: true }) : call('gitchanges'); repo.listDir = myDir; repo.listRev = -1; repo.askRev = repo.rev;
  p.then(r => { if (repo.list === p && (repo.listRev = r.rev || 0) < repo.rev) repo.list = null; }, () => { if (repo.list === p) repo.list = null; });
  return p;
}
on('ws:session', () => sessLost()); on('ws:live', o => onLive(o)); on('ws:term', o => onTerm(o)); on('ws:commit', o => onCommit(o)); on('ws:repo', repoTake);
on('ws:changed', o => onDiskChange(o.path, o.mtime, false)); on('ws:gone', o => onDiskChange(o.path, o.mtime, true));
document.addEventListener('visibilitychange', () => { if (online) call('seen', { on: !document.hidden }).catch(() => {}); });   // out of sight the server only remembers that something changed
const SES = {   // caption, headline, what it means, the action, the way out
  ask: ['сервер занят', 'Этот сервер уже открыт в другой вкладке', 'Если продолжить здесь, та вкладка отключится, а всё, что в ней запущено, остановится: команда в терминале, Live, начатый коммит. Несохранённый текст останется в ней на экране, но сохранить его оттуда будет нельзя, пока она не вернёт сессию себе.', 'продолжить здесь <i>Enter</i>', 'не открывать <i>Esc</i>'],
  out: ['сессия перенесена', 'Редактор теперь открыт в другой вкладке', 'Текст здесь остался как был: его можно читать и копировать. Сохранение, терминал, Live и git отсюда не работают. Если вернуть сессию сюда, отключится уже та вкладка.', 'вернуть сессию сюда'],
  idle: ['вкладка не подключена', 'Сервер остался за другой вкладкой', 'Там ничего не тронуто. Если открыть редактор здесь, та вкладка отключится, а всё запущенное в ней остановится.', 'открыть здесь'],
  gone: ['сервер перезапущен', 'Сервер запущен заново, возможно в другой папке', 'Несохранённый текст остался здесь: его можно выделить и скопировать, но сохранить отсюда нельзя. Затем откройте новую ссылку из окна сервера.', ''],
};
let wantTake = false, entering = false;
function sessShow(k) {
  const was = sess, el = $('ses'); sess = k; el.hidden = !k; el.className = k;
  ta.readOnly = !!k || !cur;   // under the card the text is read and copied only: no paste from the menu, no dropped text
  if (k) { const t = SES[k]; $('sesC').textContent = t[0]; $('sesT').textContent = t[1]; $('sesD').textContent = t[2]; $('sesGo').innerHTML = t[3]; $('sesGo').hidden = !t[3]; $('sesNo').innerHTML = t[4] || ''; $('sesNo').hidden = !t[4]; if (k === 'ask') $('sesGo').focus(); }
  else if (was && cur) ta.focus({ preventScroll: true });
  paintTag();
}
function sessTake() {   // "continue here" and "take it back": the tab that holds the session is disconnected
  if (!sess || entering) return;
  if (ws && ws.readyState === 1) enter(true); else { wantTake = true; if (!ws || ws.readyState > 1) connect(); }
}
// refusal: why a socket got no connection, one of REFUSED. The page address answers 403 — 'new': the server was started again and has a new
// link (the cookie of this tab is the old one); another answer — 'deny': the server is there but lets the socket of this tab in no more;
// no answer — 'none': nothing listens on the port
const REFUSED = { new: 'сервер перезапущен · откройте новую ссылку из его окна', deny: 'сервер отвечает, но эту вкладку не пускает · откройте ссылку из его окна заново', none: 'сервер не отвечает' };
function refusal(then) { fetch('/', { method: 'HEAD', cache: 'no-store' }).then(r => then(r.status === 403 ? 'new' : 'deny'), () => then('none')); }
function takeRefused() {   // taking the session got no socket: the card and the caption say why
  refusal(k => { const t = k === 'none' ? REFUSED.none + ' · запустите его и откройте новую ссылку' : REFUSED[k]; $('sesD').textContent = t; flash(t, true); });
}
// oldRun: hello came from another run of the server than this tab's first one (it was started again, maybe in another folder). The server
// kept the tab out of the session, and the tab sends nothing more: no chroot back into its folder, no tree. Without unsaved text the page
// reloads and enters the new run as a fresh tab; with unsaved text the 'gone' card stays over it (the text is read and copied only, the
// socket is closed and not opened again) until the owner copies it and opens the new link
function oldRun() {
  online = false; haltRuns('сервер перезапущен', true); stash();
  if (!order.some(d => d.dirty)) { location.reload(); return; }
  sessShow('gone'); try { ws.close(); } catch (e) {}
}
function sessStay() { if (sess !== 'ask') return; sessShow('idle'); try { ws.close(); } catch (e) {} }
// haltRuns: what this tab ran on the server is over (the socket closed, the session went to another tab, the folder is away), so nothing on the
// page waits for it any longer. The terminal takes input again and its log says why the command stopped. The commit window stops its clock,
// says what became of the commit and stays open with the message as typed; cut off while git was saving, the commit may have been made, so the
// phase is 'lost' and the next press of the disk looks at HEAD first (cmDisk). Live stays on: a cut-off run is marked halted and its values
// stale, and enter runs it again once the tab is back at work. While the socket still holds the session (away) the server is told to stop them.
// The run numbers of all three always go to 0 and what waited for a number is dropped: the server counts runs per socket from 1, so a new run
// numbered below an old one is still taken; an event of an old run that comes late waits for its number and is dropped when the next run starts.
// shut: the git screen closes too
function haltRuns(why, shut) {
  if (tm.zle) tmHalt(why); else if (tm.busy) {
    if (online) call('termkill').catch(() => {});
    tm.busy = false; tm.line = null; tm.carry = ''; tmHideEnd();
    tmSay(why + ' · команда остановлена', 'err'); tmPaint(); tmBottom(true);
  }
  tm.run = 0; tm.first = null; tmLate();
  if ((!cmEl.hidden || cm.phase === 'push') && (cmBusy || cm.phase === 'ready')) {   // push goes on with the window closed
    if (online) call('commitkill').catch(() => {});
    const was = cm.phase;
    cmClock(false); cmBusy = false; cm.armed = false; cm.restart = false; cmLog.line = null; cmLog.carry = '';
    if (cmOut.querySelector('.idle')) cmOut.textContent = '';
    const what = was === 'push' ? 'коммит сделан, push остановлен' : was === 'save' ? 'коммит мог состояться · диск проверит' : 'git остановлен, коммита нет';
    cm.phase = was === 'push' ? 'pushfail' : was === 'save' ? 'lost' : 'bad'; cmAdd('✘ ' + why + ' · ' + what, 'err'); cmState('bad', 'остановлено'); cmNote(why + ' · ' + what);
    if (cmEl.hidden) flash(why + ' · ' + what, true);                                         // push went on with the window closed: say it here
  }
  cm.run = 0; cm.early = [];
  let lvRan = false;
  for (const d of order) if (d.lv) {
    d.lv.run = 0; d.lv.early = null;
    if (d.lv.on && d.lv.busy) { d.lv.busy = false; d.lv.jestBusy = false; d.lv.halted = true; if (d.lv.items.size) d.lv.stale = true; lvRan = true; }
  }
  if (lvRan) { if (online) call('livestop').catch(() => {}); queueDraw(); paintLive(); }
  if (shut && gitOpen) gitToggle(false);
}
function sessLost() {   // the server says another tab took the session: whatever ran here was stopped there, the text stays on screen
  online = false; sessShow('out'); haltRuns(ERR['not in session'], true);
}
$('sesGo').addEventListener('click', sessTake); $('sesNo').addEventListener('click', sessStay);
// sessKey: while the card is on screen (sess non-empty) nothing else on the page hears the keyboard (typing.js hands every key here first).
// The card's own keys: Enter (the question: take the session; elsewhere a focused card button presses itself), Esc (the question: stay out),
// Tab and Space for its buttons. Esc also takes the focus off the card, so a later Enter takes nothing. The browser keeps its plain keys that
// change nothing here: copy, select all, moving the caret and the selection (with any modifier), reload, zoom, tabs and windows. Everything else
// (typing, every editor and tool hotkey, and the browser keys the editor uses for itself, like Cmd+P and Cmd+F) is swallowed
const SESS_PASS = new Set(['KeyC', 'KeyA', 'KeyR', 'KeyW', 'KeyT', 'KeyN', 'KeyQ', 'KeyL', 'Equal', 'Minus', 'Digit0']);
function sessKey(e) {
  e.stopImmediatePropagation();
  const mod = e.metaKey || e.ctrlKey, onCard = $('ses').contains(document.activeElement);
  if (e.key === 'Escape') { e.preventDefault(); sessStay(); if ($('ses').contains(document.activeElement)) document.activeElement.blur(); return; }
  if (e.key === 'Enter' && !mod && !e.altKey) { if (!onCard) { e.preventDefault(); if (sess === 'ask') sessTake(); } return; }
  if ((e.key === 'Tab' || e.key === ' ') && !mod && !e.altKey && (onCard || e.key === 'Tab')) return;
  if (mod && !e.altKey && SESS_PASS.has(e.code)) return;
  if (/^(Arrow|Home$|End$|Page|F5$)/.test(e.key) || (!mod && !e.altKey && /^(Shift|Meta|Control|Alt)$/.test(e.key))) return;
  e.preventDefault();
}
// enter says hello and, when the session is this tab's, loads the folder. take: take the session from the tab that holds it.
// Each time the session becomes this tab's (first load, reconnect, taking it over) on the same run of the server, the server is put back
// into the tab's own folder; when that fails the tab is away. Order: stale page, busy, run stamp (oldRun), folder, tree
function goAway() { const was = away; away = true; paintBranch(null); haltRuns(ERR['folder away'], true); if (was) paintTag(); else flash(ERR['folder away'], true); }   // the caption keeps the message: it flashes once
async function enter(take) {
  if (entering) return; entering = true; online = true; let first = false;
  try {
    const h = await call('hello', take ? { take: true } : null); if (!h.old) { sshLabel = h.label || ''; tkFar = !!h.far; } if (stale(h)) return;
    if (!myDir) rootName = h.root;   // a tab without a folder of its own shows the server's
    if (h.busy) { online = false; if (sess) paintTag(); else sessShow('ask'); return; }   // another tab is at work: the server refuses everything but hello until this one takes over
    if (boot && h.boot !== boot) return oldRun();                                            // the server was started again: this tab is from the run before
    first = !boot; boot = h.boot;
    if (sess) sessShow('');
    if (!myDir) myDir = h.dir;
    else if (h.dir !== myDir) {   // another tab moved the server to another folder while this one was away; this tab's files belong to its own
      try { const r = await call('chroot', { path: myDir }); rootName = r.root; myDir = r.dir; if (tm.on) tmCwd(); }
      catch (e) { if (e.message !== 'offline' && e.message !== 'not in session') goAway(); return; }   // the server stays in another folder: nothing of it is loaded
    }
    away = false; tmAck(); if (h.rev && h.dir === myDir) repoTake(h); if (document.hidden) call('seen', { on: false }).catch(() => {});
    const my = ++treeSeq, t = await call('tree'); if (my === treeSeq) setFiles(t.files); document.title = rootName + ' · Beacon'; pocketLoad(); tkRoot(); meetSync(); prefSync();
    const lvd = order.find(x => x.lv && x.lv.on && x.lv.halted);   // Live is on in one file only: its run cut off by haltRuns runs again, open in front or not
    if (lvd && !lvd.lv.busy && !lvd.dirty) runLive(lvd);
    for (const d of order) call('open', { path: d.path }).then(r => { if (r.mtime !== d.mtime) { if (d.dirty) d.conflict = true; else onDiskChange(d.path, r.mtime); } }).catch(() => {});   // after a reconnect: watch the open files again
  } catch (e) {} finally { entering = false; }
  paintTag(); if (first && !order.length) palette('tree');   // the tree offers itself once, on the tab's first connection
}
function connect() {
  const w = ws = new WebSocket(`ws://${location.host}/ws`);
  ws.onopen = () => { w.opened = true; offWhy = ''; const take = wantTake; wantTake = false; enter(take); };
  ws.onmessage = m => {
    let o; try { o = JSON.parse(m.data); } catch (e) { return; }
    if (o.ev && o.ev !== 'repo' && typeof fxWake === 'function') fxWake();                    // a server event wakes the screensaver (scene/fx.js), somebody else's change of the repository does not
    if (o.ev) return emit('ws:' + o.ev, o);
    const p = pend.get(o.id); if (!p) return; pend.delete(o.id); o.ok ? p[0](o) : p[1](new Error(o.err || 'error'));
  };
  ws.onclose = () => {
    if (w !== ws) return;                                                                     // an older socket: a newer one is already at work
    online = false; paintBranch(null); for (const p of pend.values()) p[1](new Error('offline')); pend.clear(); haltRuns('связь оборвалась'); paintTag();
    if (wantTake && !w.opened) { wantTake = false; takeRefused(); }                           // Enter or the button asked for the session and the socket was never let in: no retries, the card says why
    else if (sess === 'out' || sess === 'idle' || sess === 'gone') {}                         // a tab that gave the session away (or is from the run before) does not creep back for it
    else if (w.opened) setTimeout(connect, 1500);                                             // the connection broke: try again at once
    else refusal(k => { offWhy = k === 'deny' ? '' : REFUSED[k]; paintTag(); setTimeout(connect, k === 'new' ? 10000 : 1500); });   // no way in: the caption says why (a refused socket of a server that is there stays «нет связи»); a new run is asked rarely, until its link is opened here
  };
}
