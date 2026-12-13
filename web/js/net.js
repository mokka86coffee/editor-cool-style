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
const AWAY_OPS = new Set(['hello', 'dirs', 'chroot', 'termkill', 'commitkill', 'livestop', 'close']);   // the commands with no folder in them, the same list as freeOps in ops.go: the way out, and stopping this socket's own processes
window.beaconDir = () => myDir;
function call(op, args) {
  return new Promise((res, rej) => { if (!myDir && op !== 'hello') return rej(new Error('no folder')); if (away && !AWAY_OPS.has(op)) return rej(new Error('folder away')); if (!online) return rej(new Error('offline')); const id = ++seq; pend.set(id, [res, rej]); ws.send(JSON.stringify(Object.assign({ id, op }, op === 'hello' ? { sid: SID } : { root: myDir }, args))); });
}
async function onDiskChange(path, mtime, gone) {
  const d = docs.get(path); if (!d || (!gone && mtime === d.mtime)) return;
  if (gone) { d.conflict = true; if (d === cur) flash('файл удалён на диске', true); return; }
  if (d.dirty) { d.conflict = true; if (d === cur) paintTag(); return; }
  try {
    const r = await call('open', { path }); d.text = d.saved = d.last = r.text; d.hist = []; d.redo = []; d.mtime = r.mtime; d.crlf = r.crlf; marksNow(d);
    if (d === cur) { const s = ta.selectionStart, top = edBody.scrollTop; ta.value = r.text; ta.setSelectionRange(Math.min(s, r.text.length), Math.min(s, r.text.length)); rescan(); edBody.scrollTop = top; draw(); flash('обновлён с диска'); }
  } catch (e) {}
}
// the page and the server have to be the same build: an old tab on a new server (or the other way round) is the usual reason for "it stopped working"
const PAGE = '__BEACON_PAGE__', NEED_SERVER = 25;
if (PAGE === '__BEACON_PAGE__') $('buildTag').hidden = true;                                 // opened as a file: the stamp was never written, so the placeholder stays hidden
function stale(h) {
  if ((h.v || 0) < NEED_SERVER) { online = false; flashMsg = ['сервер старой версии · остановите его и запустите заново', true]; clearTimeout(flashT); paintTag(); return true; }
  setTimeout(() => { if (tm.on) tmCwd(); }, 0);
  if (h.page && PAGE.length === 8 && h.page !== PAGE) {
    stash(); if (!order.some(d => d.dirty)) { location.reload(); return true; }
    flashMsg = ['страница обновилась · сохраните файлы и обновите вкладку', true]; clearTimeout(flashT); paintTag();
  }
  return false;
}
addEventListener('focus', () => { if (online) { if (away) enter(false); else call('hello').then(stale).catch(() => {}); } readBranch(); });   // away: is the folder back
const SES = {   // caption, headline, what it means, the action, the way out
  ask: ['сервер занят', 'Этот сервер уже открыт в другой вкладке', 'Если продолжить здесь, та вкладка отключится, а всё, что в ней запущено, остановится: команда в терминале, Live, начатый коммит. Несохранённый текст останется в ней на экране, но сохранить его оттуда будет нельзя, пока она не вернёт сессию себе.', 'продолжить здесь <i>Enter</i>', 'не открывать <i>Esc</i>'],
  out: ['сессия перенесена', 'Редактор теперь открыт в другой вкладке', 'Текст здесь остался как был: его можно читать и копировать. Сохранение, терминал, Live и git отсюда не работают. Если вернуть сессию сюда, отключится уже та вкладка.', 'вернуть сессию сюда'],
  idle: ['вкладка не подключена', 'Сервер остался за другой вкладкой', 'Там ничего не тронуто. Если открыть редактор здесь, та вкладка отключится, а всё запущенное в ней остановится.', 'открыть здесь'],
};
let wantTake = false, entering = false;
function sessShow(k) {
  const was = sess, el = $('ses'); sess = k; el.hidden = !k; el.className = k;
  if (k) { const t = SES[k]; $('sesC').textContent = t[0]; $('sesT').textContent = t[1]; $('sesD').textContent = t[2]; $('sesGo').innerHTML = t[3]; $('sesNo').innerHTML = t[4] || ''; $('sesNo').hidden = !t[4]; if (k === 'ask') $('sesGo').focus(); }
  else if (was && cur) ta.focus({ preventScroll: true });
  paintTag();
}
function sessTake() {   // "continue here" and "take it back": the tab that holds the session is disconnected
  if (!sess || entering) return;
  if (ws && ws.readyState === 1) enter(true); else { wantTake = true; if (!ws || ws.readyState > 1) connect(); }
}
function sessStay() { if (sess !== 'ask') return; sessShow('idle'); try { ws.close(); } catch (e) {} }
function sessLost() {   // the server says another tab took the session: whatever ran here was stopped there, the text stays on screen
  online = false; sessShow('out');
  if (tm.busy) onTerm({ run: tm.run, k: 'end', killed: true });
  for (const d of order) if (d.lv) { d.lv.busy = false; d.lv.jestBusy = false; } paintLive();
  cmClose(); if (gitOpen) gitToggle(false);
}
$('sesGo').addEventListener('click', sessTake); $('sesNo').addEventListener('click', sessStay);
addEventListener('keydown', e => {   // while the question is open nothing else on the page hears the keyboard
  if (sess !== 'ask') return; e.stopImmediatePropagation();
  if (e.key === 'Enter') { e.preventDefault(); sessTake(); } else if (e.key === 'Escape') { e.preventDefault(); sessStay(); }
}, true);
// enter says hello and, when the session is this tab's, loads the folder. take: take the session from the tab that holds it.
// Each time the session becomes this tab's (first load, reconnect, taking it over) the server is put back into the tab's own folder;
// when that fails the tab is away
function goAway() { const was = away; away = true; paintBranch(null); cmClose(); if (gitOpen) gitToggle(false); if (was) paintTag(); else flash(ERR['folder away'], true); }   // the caption keeps the message: it flashes once
async function enter(take) {
  if (entering) return; entering = true; online = true;
  try {
    const h = await call('hello', take ? { take: true } : null); sshLabel = h.label || ''; if (stale(h)) return;
    if (!myDir) rootName = h.root;   // a tab without a folder of its own shows the server's
    if (h.busy) { online = false; if (sess) paintTag(); else sessShow('ask'); return; }   // another tab is at work: the server refuses everything but hello until this one takes over
    if (sess) sessShow('');
    if (!myDir) myDir = h.dir;
    else if (h.dir !== myDir) {   // another tab moved the server to another folder while this one was away; this tab's files belong to its own
      try { const r = await call('chroot', { path: myDir }); rootName = r.root; myDir = r.dir; }
      catch (e) { if (e.message !== 'offline' && e.message !== 'not in session') goAway(); return; }   // the server stays in another folder: nothing of it is loaded
    }
    away = false;
    setFiles((await call('tree')).files); document.title = rootName + ' · Beacon';
    for (const d of order) call('open', { path: d.path }).then(r => { if (r.mtime !== d.mtime) { if (d.dirty) d.conflict = true; else onDiskChange(d.path, r.mtime); } }).catch(() => {});   // after a reconnect: watch the open files again
  } catch (e) {} finally { entering = false; }
  paintTag(); readBranch(); if (!order.length) palette('tree');
}
function connect() {
  const w = ws = new WebSocket(`ws://${location.host}/ws`);
  ws.onopen = () => { const take = wantTake; wantTake = false; enter(take); };
  ws.onmessage = m => {
    let o; try { o = JSON.parse(m.data); } catch (e) { return; }
    if (o.ev === 'session') return sessLost();
    if (o.ev === 'live') return onLive(o);
    if (o.ev === 'term') return onTerm(o);
    if (o.ev === 'commit') return onCommit(o);
    if (o.ev) return onDiskChange(o.path, o.mtime, o.ev === 'gone');
    const p = pend.get(o.id); if (!p) return; pend.delete(o.id); o.ok ? p[0](o) : p[1](new Error(o.err || 'error'));
  };
  ws.onclose = () => {
    if (w !== ws) return;                                                                     // an older socket: a newer one is already at work
    online = false; paintBranch(null); for (const p of pend.values()) p[1](new Error('offline')); pend.clear(); paintTag();
    if (sess !== 'out' && sess !== 'idle') setTimeout(connect, 1500);                         // a tab that gave the session away does not creep back for it
  };
}
