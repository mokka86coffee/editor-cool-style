'use strict';
// ---- palette: Ctrl+P shows the folder as a tree and finds a file by name, Alt+O (or "~/" or "/" in the box) picks another folder; Ctrl+G is the folder tree (tools/octo.js) ----
// treeLoad: the one place that asks the server for the file list. Only the latest request sets it (treeSeq: the server answers tree off its read loop,
// out of order); an earlier one waits for the latest (treeAsk), so whoever asked goes on with the list that is set
let sshLabel = '', palSel = 0, palHits = [], palMode = 'tree', palFound = 0, palSeq = 0, treeSeq = 0, treeAsk = null, tree = null; const expanded = new Set(['']), dirCache = new Map();
function rank(q, p) {
  const lp = p.toLowerCase(), b = lp.slice(lp.lastIndexOf('/') + 1); let i = b.indexOf(q);
  if (i >= 0) return 3000 - i * 10 - p.length; i = lp.indexOf(q); if (i >= 0) return 2000 - i - p.length;
  let j = 0, first = -1, last = 0; for (let k = 0; k < lp.length && j < q.length; k++) if (lp[k] === q[j]) { if (first < 0) first = k; last = k; j++; }
  return j < q.length ? -1 : 1000 - (last - first) - p.length;
}
function setFiles(list) {                                                                   // the flat list from the server, also folded into a tree
  rdWake();                                                                                 // the folder tree in a narrow window needs the marks the radar did not load
  fileList = list; tree = { dirs: new Map(), files: [] };
  for (const p of list) { const parts = p.split('/'); let n = tree, at = ''; for (let i = 0; i < parts.length - 1; i++) { at += (at ? '/' : '') + parts[i]; if (!n.dirs.has(parts[i])) n.dirs.set(parts[i], { path: at, dirs: new Map(), files: [] }); n = n.dirs.get(parts[i]); } n.files.push(p); }
}
function treeLoad() { const my = ++treeSeq; return treeAsk = call('tree').then(t => { if (my !== treeSeq) return treeAsk; setFiles(t.files); return t.files; }); }
function treeRows() {
  const rows = [], walk = (n, depth) => {
    for (const [name, d] of [...n.dirs].sort((a, b) => a[0].toLowerCase() < b[0].toLowerCase() ? -1 : 1)) { const open = expanded.has(d.path); rows.push({ t: 'dir', path: d.path, name, depth, open }); if (open) walk(d, depth + 1); }
    for (const p of n.files) rows.push({ t: 'file', path: p, depth });
  };
  if (tree) walk(tree, 0); return rows;
}
// ---- the look ----
// The list, the search, the choice, the keys and the change of folder are here for every look. What the window looks like is a look: PAL_LOOK, this one; another one adds itself to palLooks with
// an on() of its own (kamin). It is chosen when the window opens, and when somebody says the theme or the size is another one while it is open (palLookSet).
// show(), shut() — its nodes come and go, at each opening and closing and when the look changes. cover(on) — the page under the window: after show(), and before shut().
// paint({ hits, sel, found, kind, q }) — the lines are others, or the chosen one is. hits — the lines (palHits), sel — the number of the chosen one; a look only reads them. kind: dirs (~ or / in the box),
//   find (words in it), tree. q — the words as they are searched. found — how many files fit them, hits has 40 at most; 0 when it is not find. A line { t: 'note' } is words: hint — about the keys, err — a refusal.
//   While the folders are on their way (kind is dirs already) hits are the lines from before. An answer that is late may paint a window that is closed.
const PAL_LOOK = {
  show() {}, shut() {}, cover() {},
  row(r, i, sel, kind) {
    const on = i === sel ? ' on' : '';
    if (r.t === 'dir') return `<div class="pi${on}" data-i="${i}" style="padding-left:${14 + r.depth * 16}px"><i class="tw">${r.open ? '▾' : '▸'}</i><b class="d">${esc(r.name)}</b></div>`;
    if (r.t === 'file') return kind === 'tree'
      ? `<div class="pi${on}${cur && cur.path === r.path ? ' now' : ''}" data-i="${i}" style="padding-left:${14 + r.depth * 16}px"><i class="tw"></i><b>${esc(base(r.path))}</b></div>`
      : `<div class="pi${on}" data-i="${i}"><b>${esc(base(r.path))}</b><span>${esc(dirOf(r.path))}</span></div>`;
    if (r.t === 'root') return `<div class="pi${on}" data-i="${i}"><b>открыть папку</b><span>${esc(r.path)}</span></div>`;
    if (r.t === 'fs') return `<div class="pi${on}" data-i="${i}"><i class="tw">▸</i><b class="d">${esc(r.name)}</b></div>`;
    return `<div class="pi none${r.err ? ' err' : ''}">${esc(r.text)}</div>`;
  },
  paint({ hits, sel, kind }) {
    $('palList').innerHTML = hits.map((r, i) => this.row(r, i, sel, kind)).join('');
    const on = $('palList').querySelector('.on'); if (on) on.scrollIntoView({ block: 'nearest' });
  },
};
const palLooks = []; let palLook = PAL_LOOK;
const palLookNow = () => palLooks.find(v => v.on()) || PAL_LOOK;
function palLookSet() {                                                                     // another look comes into the open window as it is: what was typed, the choice and the focus stay
  const look = palLookNow(); if ($('pal').hidden || look === palLook) return;
  palLook.cover(false); palLook.shut(); palLook = look; look.show(); look.cover(true); palPaint();
}
const palWords = raw => raw.trim().toLowerCase().replace(/\s+/g, '');
function palError(msg) { palHits = palHits.filter(r => !r.err); palHits.unshift({ t: 'note', err: true, text: msg }); if (palSel < palHits.length - 1) palSel++; palPaint(); flash(msg, true); }
function palPaint() {
  palSel = Math.max(0, Math.min(palSel, palHits.length - 1));
  const raw = $('palIn').value, q = palWords(raw), kind = palMode === 'dirs' || raw[0] === '~' || raw[0] === '/' ? 'dirs' : q ? 'find' : 'tree';
  palLook.paint({ hits: palHits, sel: palSel, found: palFound, kind, q });
}
const palKey = r => r && r.t !== 'note' ? r.t + ' ' + (r.path || r.dir + r.name) : '';        // a line by what it is; the words are not looked for
function palSet(hits, keepSel) {                                                            // keepSel: the same file stays chosen in the fresh list; it is gone — the same number
  const k = keepSel && palKey(palHits[palSel]), i = k ? hits.findIndex(r => palKey(r) === k) : -1; palHits = hits; if (i >= 0) palSel = i; palPaint();
}
async function palRender(keepSel) {
  let raw = $('palIn').value, hits; const q = palWords(raw), seq = ++palSeq;
  palFound = 0; if (!keepSel) palSel = 0;
  if (palMode === 'dirs' && raw[0] !== '~' && raw[0] !== '/') raw = '~/' + raw;
  if (raw[0] === '~' || raw[0] === '/') {                                                  // picking another folder
    const cut = raw.lastIndexOf('/'), dir = cut < 0 ? '~/' : raw.slice(0, cut + 1), pre = raw.slice(cut + 1).toLowerCase();
    let r = dirCache.get(dir);
    if (!r) { try { r = await call('dirs', { path: dir }); dirCache.set(dir, r); } catch (e) { if (seq === palSeq) palSet([{ t: 'note', text: ERR[e.message] || e.message }], keepSel); return; } }
    if (seq !== palSeq) return;
    const subs = r.dirs.filter(n => n.toLowerCase().includes(pre)).sort((a, b) => (b.toLowerCase().startsWith(pre) - a.toLowerCase().startsWith(pre))).map(name => ({ t: 'fs', name, dir }));
    hits = pre ? [...subs, { t: 'root', path: r.path }] : [{ t: 'root', path: r.path }, ...subs];
    hits.push({ t: 'note', hint: true, text: 'Enter — войти или открыть · Tab — дополнить · ← на уровень вверх' });
    return palSet(hits, keepSel);
  }
  if (q) { const all = fileList.map(p => [rank(q, p), p]).filter(x => x[0] >= 0); palFound = all.length; hits = all.sort((a, b) => b[0] - a[0]).slice(0, 40).map(x => ({ t: 'file', path: x[1] })); }
  else if (palMode === 'tree') { hits = treeRows(); if (!keepSel && cur) { const i = hits.findIndex(r => r.path === cur.path && r.t === 'file'); if (i >= 0) palSel = i; } }
  else hits = [...order.map(d => d.path), ...fileList.filter(p => !docs.has(p))].slice(0, 40).map(path => ({ t: 'file', path }));
  if (!hits.length) hits = [{ t: 'note', text: fileList.length ? 'ничего не найдено' : online ? 'в папке нет файлов' : offMsg() }];
  if (!q && online) hits.push({ t: 'note', hint: true, text: '→ ← раскрыть и свернуть · печатайте для поиска · Alt+O — другая папка' });
  palSet(hits, keepSel);
}
async function chroot(path) {
  stash(); const dirty = order.filter(d => d.dirty).map(d => base(d.path));   // away: saving is not possible, so the text is to be copied first
  if (dirty.length) return palError('не сохранён: ' + dirty.join(', ') + (away ? ' · скопируйте текст и закройте файл (Alt+W дважды)' : ' · сохраните или закройте (Alt+W дважды)'));
  pocketRoot();   // the cards of this folder must not be saved into the next one (tools/pocket.js)
  try {
    const r = await call('chroot', { path }); rootName = r.root; myDir = r.dir; away = false; document.title = rootName + ' · Beacon';
    if (order.some(d => d.lv && d.lv.on)) call('livestop').catch(() => {});   // the files close with the folder: their Live run stops on the server too
    tm.cwd = ''; tmCwd(); if (tm.busy && !tm.zle) tm.recwd = true;                       // the terminal starts in the new folder (termDir in term.go): the prompt names it, after a running command ends
    docs.clear(); order = []; cur = null; show(null); expanded.clear(); expanded.add(''); dirCache.clear();
    await treeLoad(); flash('открыта папка ' + r.dir); readBranch(); palette('tree'); pocketLoad(); tkRoot();
  } catch (e) { palError(ERR[e.message] || e.message); pocketLoad(); }   // the folder stays: its cards again
}
function palAct(r, how) {                                                                   // how: 'enter' | 'right' | 'left'
  if (!r || r.t === 'note') return;
  if (r.t === 'file') { if (how !== 'enter') return; palette(false); return openFile(r.path); }
  if (r.t === 'dir') {
    if (how === 'left' ? !r.open : how === 'right' && r.open) { const i = how === 'left' ? palHits.findIndex(x => x.t === 'dir' && x.path === dirOf(r.path)) : palSel + 1; if (i >= 0 && i < palHits.length) { palSel = i; palPaint(); } return; }
    if (r.open) expanded.delete(r.path); else expanded.add(r.path); return palRender(true);
  }
  if (how !== 'enter') return;
  if (r.t === 'fs') { $('palIn').value = r.dir + r.name + '/'; return palRender(); }
  if (r.t === 'root') return chroot(r.path);
}
function palette(mode) {
  if (mode && toolStop(mode === 'dirs', true)) return;   // away: the server's folder is not this tab's, only the folder picker is open
  const el = $('pal'), was = !el.hidden;
  if (!mode) { el.hidden = true; if (was) { palLook.cover(false); palLook.shut(); } if (cur) ta.focus({ preventScroll: true }); return; }   // in this order: a code area still covered may be hidden, and would not take the caret
  if (!was) { palLook = palLookNow(); el.hidden = false; palLook.show(); palLook.cover(true); }
  palMode = mode; $('palIn').placeholder = mode === 'tree' ? (rootName || 'папка') + ' · файл…' : 'папка…';
  $('palIn').value = mode === 'dirs' ? (myDir.startsWith('~/') ? myDir.slice(0, myDir.lastIndexOf('/') + 1) : '~/') : '';                      // the picker starts next to the folder that is open now
  if (cur) for (let d = dirOf(cur.path); d; d = dirOf(d)) expanded.add(d);
  palRender(); $('palIn').focus();
  if (online && !away) treeLoad().then(() => { if (!el.hidden) palRender(true); }).catch(() => {});
}
$('palIn').addEventListener('input', () => palRender());
$('palIn').addEventListener('keydown', e => {
  const r = palHits[palSel], treeNav = (r && (r.t === 'dir' || (r.t === 'file' && palMode === 'tree'))) && !$('palIn').value;
  if (e.key === 'ArrowDown' || e.key === 'ArrowUp') { e.preventDefault(); const n = palHits.length; let i = palSel; do { i = (i + (e.key === 'ArrowDown' ? 1 : -1) + n) % n; } while (palHits[i].t === 'note' && i !== palSel); palSel = i; palPaint(); }
  else if (e.key === 'Enter') { e.preventDefault(); palAct(r, 'enter'); }
  else if (e.key === 'Tab') { e.preventDefault(); if (r && r.t === 'fs') palAct(r, 'enter'); }
  else if (e.key === 'ArrowLeft' && r && (r.t === 'fs' || r.t === 'root') && e.target.selectionStart === e.target.value.length) { e.preventDefault(); const v = e.target.value.replace(/[^/]*\/?$/, ''); e.target.value = v.length > 1 ? v : '~/'; palRender(); }
  else if (e.key === 'ArrowRight' && r && r.t === 'fs' && e.target.selectionStart === e.target.value.length) { e.preventDefault(); palAct(r, 'enter'); }
  else if ((e.key === 'ArrowRight' || e.key === 'ArrowLeft') && treeNav) { e.preventDefault(); palAct(r, e.key === 'ArrowRight' ? 'right' : 'left'); }
  else if (e.key === 'Escape') { e.preventDefault(); palette(false); }
});
$('palList').addEventListener('mousedown', e => { const it = e.target.closest('.pi[data-i]'); if (it) { e.preventDefault(); palSel = +it.dataset.i; palAct(palHits[palSel], 'enter'); $('palIn').focus(); } });
$('pal').addEventListener('mousedown', e => { if (e.target === $('pal')) { e.preventDefault(); palette(false); } });   // not prevented, the press would take the caret out of the code again
