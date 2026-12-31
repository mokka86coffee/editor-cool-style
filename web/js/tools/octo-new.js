'use strict';
// ---- a new file from the tree of folders (octo.js): the plus at a folder's name (ocPlus) opens #ocNew, a big box with one field; Enter or the disk makes an empty file and opens it ----
// The server's `save` does it: it makes the folders of the way too, and with mtime -1 and no force it never writes over a file that is there ('conflict').
// The box lies in #oc, so its clicks and the wheel come to the listeners of octo.js, and Esc to ocEsc: the box closes first, then the tree. Hidden = nothing runs.
let ocNw = null;                                                                           // the open box: { dir, busy }, dir is a path: nodes are made again with every new list
// the plus in the markup of a name: at every folder of «корень», seen under the pointer; at the open folder of «листы», always seen. The sign is css: the text of a name stays as it was
const ocPlus = o => !o.n.dir || oc.view === OC_SHEETS && !o.ttl ? '' : `<i class="oc-add${oc.view === OC_SHEETS ? ' on' : ''}" title="создать файл"></i>`;
function ocNewSay(s) { $('ocNewErr').textContent = s; }
function ocNewOpen(dir) {
  ocNw = { dir, busy: false }; const w = oc.root.name + (dir ? '/' + dir : ''); $('ocNewDir').textContent = $('ocNewDir').title = w;
  ocNewSay(''); $('ocNewIn').value = ''; $('ocNew').hidden = false; $('ocNewIn').focus({ preventScroll: true });
}
function ocNewClose() { if (!ocNw) return; ocNw = null; if (oc.on) $('ocIn').focus({ preventScroll: true }); $('ocNew').hidden = true; }   // the focus first: the field losing it would close the tree
// what `save` would take but put elsewhere, or under another name; the rest is the server's answer
const ocNewBad = s => /^~\/|\\/.test(s) || s.split('/').some(p => !p || p === '.' || p === '..');
const OC_NEW_ERR = { 'conflict': 'такой файл уже есть · он не изменён', 'read only': 'такой файл уже есть · он не изменён', 'not a regular file': 'здесь уже есть папка или ссылка с таким именем', 'bad path': 'такое имя не подходит' };
async function ocNewGo() {
  const w = ocNw, s = $('ocNewIn').value.trim(); if (!w || w.busy || !s) return;
  if (ocNewBad(s)) return ocNewSay('такое имя не подходит: без «..», «\\» и лишних «/»');
  const path = (w.dir ? w.dir + '/' : '') + s; if (docs.has(path)) return ocNewSay('такой файл уже есть · он открыт во вкладке');
  w.busy = true;
  try { await call('save', { path, text: '', mtime: -1, crlf: false, force: false }); }
  catch (e) { if (ocNw === w) ocNewSay(OC_NEW_ERR[e.message] || ERR[e.message] || e.message); return; }
  finally { w.busy = false; }
  if (ocNw === w) { ocClose(true); openFile(path); }                                       // closed before the answer: the file is made, but not opened
  treeLoad().then(() => { if (oc.on) ocRenew(); }).catch(() => {});
}
$('ocNewIn').addEventListener('input', () => ocNewSay(''));
$('ocNewIn').addEventListener('keydown', e => {
  if (e.isComposing || e.keyCode === 229) return;
  if (e.key === 'Tab') e.preventDefault(); else if (e.key === 'Enter') { e.preventDefault(); ocNewGo(); }
});
$('ocNewIn').addEventListener('blur', ocBlur);
