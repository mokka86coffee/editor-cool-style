'use strict';
// ---- open files ----
const docs = new Map(); let order = [], cur = null, fileList = [], rootName = '', online = false, flashT = 0, flashMsg = null;
let sess = '';   // one tab per server: '' this tab holds the session · 'ask' another tab does and the question is on screen · 'out' the session was taken from this tab · 'idle' this tab chose to stay out · 'gone' this tab is from an earlier run of the server (oldRun in net.js)
// away: the tab's folder (myDir) could not be opened again on entering the session (renamed, deleted, or never this server's), so the server stays in
// another folder. The tab keeps its text; call refuses everything but what leads out, and the tools that would show the server's folder say
// ERR['folder away'] instead (toolStop). The next entry (window focus, reconnect) tries the folder again; Alt+O may pick another one
let away = false;
// toolStop: may a tool OPEN (palette, project search, definition, terminal, Live, commit, git)? true = no, and the caption says why: the session is
// in another tab · the tab is away (awayOk: the tool is a way out, like the folder picker) · no server (draftOk: the tool works on a page with no
// server at all). Only the opening path asks it: closing or switching off always works
function toolStop(awayOk, draftOk) {
  const why = sess ? ERR['not in session'] : away && !awayOk ? ERR['folder away'] : !online && !(demo && draftOk) ? offMsg() : '';
  if (why) flash(why, true); return !!why;
}
function offMsg() { return sess === 'gone' ? 'сервер перезапущен · откройте новую ссылку' : sess ? ERR['not in session'] : demo ? 'черновик · сервера нет' : ERR.offline; }   // why the server does not answer this tab
const base = p => p.split('/').pop(), dirOf = p => p.includes('/') ? p.slice(0, p.lastIndexOf('/')) : '';
function unitOf(text) { if (/^\t/m.test(text)) return '\t'; const m = /^( +)\S/m.exec(text); return m && m[1].length < 4 ? ' '.repeat(m[1].length) : '    '; }
function stash() { if (cur) { cur.text = ta.value; cur.sel = [ta.selectionStart, ta.selectionEnd]; cur.scroll = [Math.max(0, edBody.scrollTop - pkPad), edBody.scrollLeft]; } }
function show(d) {
  if (slabOn) slab.off();                                                                   // «плита» is a view of the file that was open
  const find = pk.view === 'km' && !!d && document.activeElement === $('pkIn'); if (pk.view === 'km' && !d) kmFsShow(false); if (pk.view === 'over') ovShow(false);                                                    // any show() ends the search over the code, the same file too: its room is gone before stash(). That of «камин» goes on in the other file, and the focus stays in its field
  stash(); cur = d; lang = langOf(d ? d.path : 'x.txt'); ta.value = d ? d.text : ''; ta.readOnly = !d;
  if (d) ta.setSelectionRange(d.sel[0], d.sel[1]);
  rescan(); edBody.scrollTop = d ? d.scroll[0] : 0; edBody.scrollLeft = d ? d.scroll[1] : 0; draw(); paintTabs(); paintTag(); paintLive(); if (d && !find && $('pal').hidden) ta.focus({ preventScroll: true });
  if (d && d.headStale) headFetch(d);                                                       // HEAD moved while the tab was out of sight (history.js)
}
function addDoc(path, text, mtime, crlf) { const d = { path, text, saved: text, mtime, crlf, sel: [0, 0], scroll: [0, 0], dirty: false, conflict: false, unit: unitOf(text), last: text, hist: [], redo: [], folds: [], marks: null, head: undefined }; docs.set(path, d); order.push(d); return d; }
const opening = new Set();                                                                  // a second open of the same path before the first answer must not add a second tab
// quiet: a status line for a file that cannot be opened, in place of the error. The answer: whether the file is now the current one.
async function openFile(path, quiet) {
  if (docs.has(path)) { show(docs.get(path)); return true; }
  if (opening.has(path)) return false;
  opening.add(path);
  try { const r = await call('open', { path }); if (!docs.has(path)) { const d = addDoc(path, r.text, r.mtime, r.crlf); show(d); headFetch(d); } else show(docs.get(path)); return true; }
  catch (e) { if (quiet) flash(quiet); else flash(ERR[e.message] || e.message, true); return false; }
  finally { opening.delete(path); }
}
// commit: the commit window saves (cmSaveDirty). A file changed on disk is not written then, and the leave to overwrite it, d.force, is neither used nor given: it belongs to the second Cmd+S; the window says why (cmUnsaved)
async function save(commit) {
  const d = cur; if (!d) return;
  if (!online) return flash(offMsg(), true);
  let text = ta.value; const warn = () => { d.conflict = true; if (commit) return; d.force = true; setTimeout(() => { d.force = false; }, 5000); flash('изменён на диске · ещё раз, чтобы перезаписать', true); };
  if (d.conflict && (commit || !d.force)) return warn();                                  // the first press only warns, the second one overwrites
  if (d.fmting) return;                                                                   // the formatter is still on it: that save is coming
  let fmtErr = '', fmtNote = '';
  if (fmtOn) { d.fmting = true; try { [text, fmtErr, fmtNote] = await fmtBuf(d, text); } finally { d.fmting = false; } }   // format.js; never stands in the way of the save
  try {
    const r = await call('save', { path: d.path, text, mtime: d.mtime, crlf: d.crlf, force: !commit && !!d.force });
    d.saved = text; d.mtime = r.mtime; d.crlf = r.crlf; d.conflict = d.force = false; d.dirty = (d === cur ? ta.value : d.text) !== text;
    ringEl.classList.remove('ping'); void ringEl.offsetWidth; ringEl.classList.add('ping'); clearTimeout(save.t); save.t = setTimeout(() => ringEl.classList.remove('ping'), 760); if (fmtErr) flash('записан без форматирования · ' + fmtErr, true); else { flash(fmtNote ? 'записан · ' + fmtNote : 'записан на диск'); snd('save'); }
    typeof dgSaved === 'function' && dgSaved(d, text);                                     // TypeScript and ESLint look at what was saved (editor/diag.js)
    typeof fxSaved === 'function' && fxSaved();                                           // one wave from the caret (scene/fx.js)
    typeof ownSaved === 'function' && ownSaved();                                         // the object of the theme answers (scene/own.js)
    if (d.lv && d.lv.on && !d.dirty) runLive(d);
  } catch (e) {
    if (e.message === 'conflict') warn();
    else flash(ERR[e.message] || e.message, true);
  }
  paintTabs();
}
function closeDoc(d) {
  if (!d) return;
  if (d.fmting) { d.fmtStay = true; return flash(FMT_STAY, true); }                       // its save is still coming; not counted as the first press of the two below (format.js)
  if (d.dirty && !d.closing) { d.closing = true; setTimeout(() => { d.closing = false; }, 3000); return flash('не сохранён · ещё раз, чтобы закрыть', true); }
  if (d.lv && d.lv.on) liveStop(d);                                                      // its run stops with the tab, as by the Live button
  if (online) call('close', { path: d.path }).catch(() => {});
  const i = order.indexOf(d); order.splice(i, 1); docs.delete(d.path);
  if (d === cur) { cur = null; show(order[Math.min(i, order.length - 1)] || null); } else paintTabs();
}
const ERR = { 'bad pattern': 'ошибка в выражении', 'cancelled': 'отменено', 'no folder': 'папка вкладки ещё не открыта', 'not a text file': 'это не текстовый файл', 'file is too large': 'файл слишком большой', 'outside the opened folder': 'вне открытой папки', 'not a file': 'файл не найден', 'write failed': 'ошибка записи', 'cannot write here': 'сюда нельзя писать', 'bad path': 'плохой путь', 'read only': 'файл только для чтения', 'not a regular file': 'на этом месте ссылка или папка, а не файл', 'not a folder': 'на пути файл, а не папка', 'cannot read': 'не удалось прочитать файл', 'offline': 'нет связи с сервером', 'folder not found': 'папка не найдена', 'outside the home folder': 'можно только внутри домашней папки', 'not in session': 'сессия в другой вкладке', 'folder changed': 'на сервере открыта другая папка · здесь ничего не изменено', get 'folder away'() { return 'папка ' + myDir + ' недоступна · Alt+O — открыть другую'; }, 'no home folder': 'домашняя папка не определена', 'cannot read folder': 'нет доступа к папке (macOS мог не дать разрешение терминалу)', 'unknown command': 'сервер старой версии: остановите его и запустите заново (go run . или go build)' };
