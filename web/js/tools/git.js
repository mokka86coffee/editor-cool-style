'use strict';
// ---- the git screen lives in a frame over the editor; the scene sleeps while it is open ----
let gitOpen = false;
function gitToggle(open) {
  if (open && toolStop(false, true)) return;
  if (open && typeof dgOff === 'function') dgOff();   // the picture of the errors goes: the screen covers the editor (diag-show.js)
  if (open && !$('pal').hidden) palette(false);   // the git screen covers the page: the tree or the folder picker closes
  const v = $('gitView'), f = v.querySelector('iframe'); gitOpen = open; v.hidden = !open; document.documentElement.classList.toggle('git-open', open);   // CSS animations of the scene under the opaque screen are paused (base.css)
  if (open) { if (!f.getAttribute('src')) f.src = demo ? 'git.html' : '/git?s=' + SID; else f.contentWindow.postMessage('beacon-git-open', demo ? '*' : location.origin); f.focus(); }   // every opening re-reads the repository
  else { if (cur) ta.focus({ preventScroll: true }); kick(); rdWake(); }
}
$('gitBtn').addEventListener('click', () => gitToggle(true));
function gotoLine(n) { if (slabOn) slab.off(); const ln = Math.max(0, Math.min(nLines - 1, n - 1)); ta.setSelectionRange(starts[ln], starts[ln]); edBody.scrollTop = codeTo(rowOf(ln) * LH - Math.max(edBody.clientHeight * .25, STICK_MAX * LH), rowOf(ln)); edBody.scrollLeft = 0; draw(); ta.focus({ preventScroll: true }); }
addEventListener('message', async e => {
  if (e.source !== $('gitView').querySelector('iframe').contentWindow) return;
  if (e.data === 'beacon-close-git') return gitToggle(false);
  if (e.data && e.data.t === 'beacon-open-file' && typeof e.data.path === 'string') {      // the git screen asks to open a changed file
    gitToggle(false); palette(false); await openFile(e.data.path);
    if (cur && cur.path === e.data.path && e.data.line > 0) gotoLine(e.data.line);
  }
});

// ---- current branch under the GIT mark: from the event "repo"; the question every few seconds is only for a server that does not hear of changes made outside the editor (repo.watch: Windows, a network volume, a very large project) ----
const GITMARK = { '=': 'есть конфликты слияния', '$': 'есть спрятанное в stash', '✘': 'есть удалённые файлы', '»': 'есть переименованные файлы', '!': 'есть изменённые файлы', '+': 'есть подготовленное к коммиту (stage)', '?': 'есть новые неотслеживаемые файлы' };
let gitOp = '', gitOpDir = null;                                                          // the operation the repository is in: merge, rebase, cherry or '' (tools/conflict.js names the sides by it), and the folder it was read for
let branchNow = null;                                                                       // the last answer: the theme «камин» reads it when it comes (kamin/fly.js); each new one is told by the event «branch»
function paintBranch(r) { branchNow = r; branchMark(r); emit('branch', r); }
function branchMark(r) {                                                                   // the same marks as in a shell prompt: [$+] ⇡2 ⇣1
  const e = $('gitBranch'), tips = [];
  let op = gitOp;                                                                           // no answer or no field: the last known one; a new folder forgets it
  if (r) { if (myDir !== gitOpDir) { gitOpDir = myDir; op = ''; } if ('gitop' in r) op = r.gitop || ''; }
  if (op !== gitOp) { gitOp = op; if (cur) queueDraw(); }
  if (!r || !r.branch) { e.textContent = online ? 'нет репозитория' : '—'; e.className = 'none'; e.title = ''; $('cmBtn').classList.remove('has'); return; }
  let html = esc(r.branch);
  if (r.detached) tips.push('HEAD не на ветке');
  if (r.flags) { html += ` <b>[${esc(r.flags)}]</b>`; for (const c of r.flags) tips.push(c + ' — ' + GITMARK[c]); }
  if (r.ahead && r.behind) { html += ` <u>⇕${r.ahead}/${r.behind}</u>`; tips.push(`⇕ — разошлись: ${r.ahead} не запушено, ${r.behind} надо спулить`); }
  else if (r.ahead) { html += ` <u>⇡${r.ahead}</u>`; tips.push(`⇡ — не запушено коммитов: ${r.ahead}`); }
  else if (r.behind) { html += ` <u>⇣${r.behind}</u>`; tips.push(`⇣ — надо спулить коммитов: ${r.behind} (по последнему fetch)`); }
  e.innerHTML = html; e.className = r.detached ? 'det' : ''; e.title = tips.join('\n');
  $('cmBtn').classList.toggle('has', /[!+?✘»]/.test(r.flags || ''));                           // something to commit
}
let branchSeq = 0;                                                                          // only the latest branch request paints (answers can come out of order)
function readBranch() { if (online && !document.hidden) { const my = ++branchSeq; call('branch').then(r => { if (my === branchSeq) paintBranch(r); }).catch(() => {}); } }
let branchT = 0;
function pollBranch(on) { clearInterval(branchT); branchT = on ? setInterval(readBranch, 4000) : 0; }
pollBranch(true); on('repo:watch', w => pollBranch(!w)); paintBranch(null);
on('repo', r => { branchSeq++; paintBranch(r); });                                         // newer than any answer still on its way

$('rootBtn').addEventListener('click', () => palette('dirs'));
