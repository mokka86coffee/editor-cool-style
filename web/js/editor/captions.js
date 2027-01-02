'use strict';
// ---- captions: tabs in the top bar, state next to the beacon ----
// a tab: the file name, and its folder small underneath
function tabDir(d) {                                                                    // the whole folder, cut from the left when long: the end of a path says more than its start
  const dir = dirOf(d.path); if (!dir) return './'; if (dir.length <= 36) return dir + '/';
  const tail = dir.slice(-34), cut = tail.indexOf('/'); return '…' + (cut >= 0 && cut < 16 ? tail.slice(cut) : tail) + '/';
}
const tabEls = new Map(); let tabCur = null;
function sideShown() { return document.documentElement.matches('.side-open, .side-pin'); }   // the menu is unfolded (scene/sidemenu.js)
function sideClip() { const hr = hero.getBoundingClientRect(), nb = document.querySelector('.nav').getBoundingClientRect().bottom - hr.top; hero.style.setProperty('--sidetop', Math.round(nb - 8) + 'px'); const star = $('sideStar'), low = !sideShown() && star.offsetParent ? star.firstElementChild : $('side'), b = low.getBoundingClientRect().bottom - hr.top; const cy = Math.round(b + 14); dgC.dataset.clip = narrow ? '' : cy; dgC.style.clipPath = narrow ? '' : `inset(${Math.max(0, cy - (parseFloat(dgC.style.top) || 0))}px 0 0 0)`; }   // #dg is only the column (stage.js): the line is moved into its box   // the running text starts under the tabs and the menu, or its star
if (window.ResizeObserver) { const ro = new ResizeObserver(sideClip); ro.observe($('side')); ro.observe(document.querySelector('.nav')); } addEventListener('resize', sideClip);
function paintTabs() {
  const box = $('tabs');
  for (const [d, el] of tabEls) if (!docs.has(d.path) || docs.get(d.path) !== d) { tabEls.delete(d); el.classList.add('out'); el.removeAttribute('data-i'); setTimeout(() => el.remove(), 230); }
  order.forEach((d, i) => {
    let el = tabEls.get(d);
    if (!el) { el = document.createElement('button'); el.type = 'button'; el.className = 'tab in'; el.innerHTML = '<i></i><span></span>'; tabEls.set(d, el); box.appendChild(el); setTimeout(() => el.classList.remove('in'), 600); }
    const dir = tabDir(d), name = base(d.path);
    if (el.firstChild.textContent !== dir) el.firstChild.textContent = dir; if (el.lastChild.textContent !== name) el.lastChild.textContent = name;
    el.dataset.i = i; el.classList.toggle('on', d === cur); el.classList.toggle('dirty', !!d.dirty); el.classList.toggle('cf', cfCount(d) > 0);
    if (d === cur && tabCur !== d) { el.classList.remove('sw'); void el.offsetWidth; el.classList.add('sw'); el.scrollIntoView({ block: 'nearest', inline: 'nearest' }); }
  });
  tabCur = cur; emit('tabs');                                                             // the heading and the row of «камин» (kamin/head.js)
}
$('tabs').addEventListener('mousedown', e => { const b = e.target.closest('.tab[data-i]'); if (!b) return; e.preventDefault(); const d = order[+b.dataset.i]; if (e.altKey || e.button === 1) closeDoc(d); else show(d); });
const tagOf = () => typeof rd === 'object' && rd.hov;                                       // the changed file under the pointer (scene/radar.js): the caption tells of it, not of the open one
let tagWas = '';                                                                           // the caption as last painted
function tagNow() {                                                                        // what the caption by the beacon says now: [text, colour]
  let txt, col = 'var(--hot)';
  if (flashMsg) { txt = flashMsg[0]; col = flashMsg[1] ? 'var(--red)' : 'var(--teal)'; }
  else if (tagOf()) { txt = RD_ST[rd.hov.st]; col = rdColors()[rd.hov.st]; }                // the row of the changed files under the pointer
  else if (sess) { txt = sess === 'ask' ? 'сервер занят другой вкладкой' : sess === 'gone' ? 'сервер перезапущен · несохранённый текст скопируйте · откройте новую ссылку' : 'сессия в другой вкладке'; if (sess === 'gone') col = 'var(--red)'; }
  else if (!online && !demo) { txt = offWhy || 'нет связи'; col = 'var(--red)'; }
  else if (away) { txt = ERR['folder away']; col = 'var(--red)'; }
  else if (!cur) txt = 'файл не выбран';
  else if (cur.conflict) { txt = 'изменён на диске'; col = 'var(--red)'; }
  else if ((txt = cfNote())) col = cur.cfDone ? 'var(--teal)' : 'var(--hot)';             // merge conflicts in the text (tools/conflict.js)
  else if (cur.dirty) txt = 'не сохранён';
  else { txt = demo ? 'черновик' : 'сохранён'; col = 'var(--teal)'; }
  return [txt, col];
}
function paintTagIf() { if (tagNow().join() !== tagWas) paintTag(); }                      // for every key: the caption changes with saved / unsaved, the conflicts in the text, a file changed on disk
function tagText() {                                                                       // the three lines alone: a hover on the radar changes nothing else
  const s = $('tagS'), c = $('coords'), h = tagOf(), t = tagNow(); tagWas = t.join(); s.textContent = t[0]; s.style.color = t[1];
  $('tagM').textContent = h ? base(h.path) : cur ? base(cur.path) : (rootName || 'Beacon'); c.classList.toggle('of', !!h);
  c.textContent = h ? '' : cur ? (dirOf(cur.path) || rootName || '·') : (online ? 'Ctrl+P файлы · Alt+O папка' : '');
  if (h) { const C = rdColors(); c.innerHTML = `<span>${esc(dirOf(h.path) || rootName || '·')}</span>` + (h.add > 0 ? `<em style="color:${C.A}">+${h.add}</em>` : '') + (h.del > 0 ? `<em style="color:${C.D}">−${h.del}</em>` : ''); }
}
function paintTag() {
  tagText(); typeof rdCur === 'function' && rdCur();
  $('rootBtn').innerHTML = (sshLabel ? `<span class="ssh">SSH · ${esc(sshLabel)}</span>` : '') + esc(rootName ? rootName + ' ▾' : (online ? 'папка ▾' : ''));
  typeof ringName === 'function' && ringName();                                           // the same name along the beacon ring (scene/ringname.js)
}
function flash(msg, isErr) {
  if (sess && sess !== 'gone' && msg === ERR.offline) msg = 'сессия в другой вкладке · отсюда это не работает';   // not a lost connection: this tab gave the session away
  flashMsg = [msg, !!isErr]; clearTimeout(flashT); flashT = setTimeout(() => { flashMsg = null; paintTag(); }, isErr ? 3200 : 1500); paintTag();
  if (isErr) { ringEl.classList.add('err'); setTimeout(() => ringEl.classList.remove('err'), 1200); snd('err'); }
}
