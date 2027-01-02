'use strict';
// ---- tasks: the strip's second quiet button, «задачи · N»; numbers and titles only inside the window (#wPop, mode 'task') ----
// Each project has its own list, kept in ~/.beacon/tasks (tasks.go) on the machine beacon was started on, never in the project's files: the same
// list on any port. Over SSH (tkFar) the far server keeps none: the page asks the local beacon ssh process at its own address (POST /tasks,
// tkCall, keptCall). Read (op tasks) when the tab enters a folder (every connection, net.js enter) and after a change of folder (chroot); until it answers the
// button has no number and the window says «загрузка», not «пусто». Every change sends the whole list (taskssave), one save at a time, the
// newest list wins; a failed save keeps the list on screen as typed, shows a quiet «не сохранено» and is sent again with the next change or
// connection. localStorage keeps only what the server never had: a list from before (`beacon-tasks:<machine:>folder`) is moved to the server
// once, added to its list without repeating ids, and removed after the server took it. Another folder switches the list and the count at once
// and drops a half-typed task. Adding goes by slides on one spot: number and title, body,
// expected, actual; the card shows them apart, the two results side by side. Loaded before typing.js: its key listener comes first, so keys
// typed in a task field reach no editor shortcut (they still count as activity for the screensaver, fxKey).
const TK_STEPS = [['номер и заголовок'], ['тело', 'body', 'что сделать, как воспроизвести'], ['ожидаемый результат', 'want', 'как должно быть'], ['фактический результат', 'got', 'как есть сейчас']];
const TK_MOD = /Mac|iP/.test(navigator.platform) ? 'Cmd' : 'Ctrl';   // a word, not ⌘: not every scene font has the sign
const tk = { key: '', list: [], view: 'list', step: 0, dir: 0, d: null, edit: '', open: '', msg: '', loaded: false, seq: 0, dirty: false, saving: false, err: false, old: '' };
// loaded: this folder's list came from the server; seq: the last load asked, an older answer is dropped; dirty: a change not yet taken by the server;
// saving: a save is on its way (one at a time); err: the last save failed, «не сохранено» shows until one succeeds; old: the localStorage key to remove after the next good save
const tkBtn = document.getElementById('tkBtn'), tkPop = document.getElementById('wPop'), tkPos = document.getElementById('wPos');
tkPop.tabIndex = -1;   // the list and the card keep the focus inside the window, so Esc there goes back step by step

let tkFar = false;   // hello's far: this page talks to the far end of beacon ssh (net.js sets it)
// an op on a list the server keeps in ~/.beacon (tasks here, meetings in strip.js): over the socket, or over SSH as POST path to the local
// beacon ssh process (kept.go keptHTTP), with far's fields added (what the socket's session knows by itself); fails the same way when it is not there
function keptCall(path, op, a, far) {
  if (!tkFar) return call(op, a);
  return fetch(path, { method: 'POST', cache: 'no-store', headers: { 'Content-Type': 'application/json' }, body: JSON.stringify(Object.assign({ op }, far, a)) })
    .then(r => r.json()).then(o => { if (!o.ok) throw new Error(o.err || 'error'); return o; });
}
function tkCall(op, a) { return keptCall('/tasks', op, a, { root: myDir }); }   // ops tasks and taskssave
function tkKeyName() { return typeof myDir === 'string' && myDir ? 'beacon-tasks:' + (typeof sshLabel === 'string' && sshLabel ? sshLabel + ':' : '') + myDir : ''; }
function tkValid(t) { return t && typeof t.id === 'string' && ['num', 'title', 'body', 'want', 'got'].every(k => typeof t[k] === 'string'); }
// called when the tab enters its folder (net.js enter: each connection) or opens another (palette.js chroot). Another folder: its list is
// unknown until the server answers. The same folder: a list not loaded yet is asked again, a change the server has not taken is sent again
function tkRoot(force) {
  const key = tkKeyName();
  if (key !== tk.key) {
    tk.d = null; tk.edit = ''; tk.msg = ''; tk.key = key; tk.list = []; tk.loaded = tk.dirty = tk.err = false; tk.old = ''; tk.seq++; tk.view = 'list'; tkCount();
    if (!tkPop.hidden && tkPop.dataset.m === 'task') { if (key) tkPaint(); else wClose(); }
  }
  if (!key) return;
  if (!tk.loaded || (force && !tk.dirty)) tkLoad(); else tkFlush();
}
// the list from the server, with anything typed here before it answered and a list from before in localStorage added, ids not repeated
function tkLoad() {
  const my = ++tk.seq, key = tk.key;
  tkCall('tasks').then(r => {
    if (my !== tk.seq || key !== tk.key) return;                                            // another folder or a newer load: not this list
    const list = (Array.isArray(r.items) ? r.items : []).filter(tkValid), ids = new Set(list.map(t => t.id));
    const add = t => { if (tkValid(t) && !ids.has(t.id)) { ids.add(t.id); list.push(t); return true; } return false; };
    let more = false; for (const t of tk.list) more = add(t) || more;
    const was = lsGet(key, null);
    if (was !== null) { tk.old = key; if (Array.isArray(was)) for (const t of was) more = add(t) || more; }
    tk.list = list; tk.loaded = true; tkCount();
    if (more) tkSave(); else tkGone();
    if (!tkPop.hidden && tkPop.dataset.m === 'task' && tk.view !== 'slides') tkPaint();
  }).catch(() => {});                                                                          // stays unloaded: the next connection asks again
}
function tkGone() { if (tk.old) { try { localStorage.removeItem(tk.old); } catch (e) {} tk.old = ''; } }
function tkCount() { const n = tk.list.length; tkBtn.hidden = !tk.key; tkBtn.textContent = n && tk.loaded ? 'задачи · ' + n : 'задачи'; emit('tasks'); }   // the topic: how many, loaded or not, a folder or none (kamin/gauge.js)
function tkSave() { tk.dirty = true; tkCount(); tkFlush(); }
// sends the whole list; one save at a time, a change made meanwhile goes right after it. Nothing is sent before the list is loaded: it
// would wipe the stored one (what was typed is added to it on load)
function tkFlush() {
  if (!tk.loaded || !tk.dirty || tk.saving || !tk.key) return;
  const key = tk.key; tk.saving = true; tk.dirty = false;
  tkCall('taskssave', { items: tk.list }).then(() => { if (key === tk.key) { tk.err = false; tkGone(); } })
    .catch(() => { if (key === tk.key) { tk.dirty = tk.err = true; } })
    .finally(() => { tk.saving = false; tkMark(); if (!tk.err) tkFlush(); });
}
function tkMark() { const m = tkPop.dataset.m === 'task' && tkPop.querySelector('.tk-unsaved'); if (m) m.hidden = !tk.err; }
function tkFind(id) { return tk.list.find(t => t.id === id); }
const tkTxt = s => esc(s).replace(/>/g, '&gt;');

// the looks of the window: the first of tkLooks that is on, else TK_LOOK. A look gives the markup alone: list(the tasks, newest first), card(the task), slides(the step); which of them, the values of the fields, the focus and all that is
// done are here, one for all the looks, and find their way by these: [data-f] (num, title, body, want, got), [data-tk] (new, next, back, list, edit, del), [data-tk-open], [data-tk-del], .tk-unsaved, .msg
const tkLooks = [], tkLook = () => tkLooks.find(l => l.on()) || TK_LOOK;
const tkDraft = () => !!tk.d && !tk.edit && ['num', 'title', 'body', 'want', 'got'].some(k => tk.d[k].trim());   // a new task half typed: the button under the list goes on with it
const tkUnsaved = () => `<div class="msg dim tk-unsaved"${tk.err ? '' : ' hidden'}>не сохранено</div>`;
const TK_LOOK = {
  slides(s) {
    const st = TK_STEPS[s];
    return `<h3><span>${tk.edit ? 'правка задачи' : 'новая задача'}</span><span></span></h3>`
      + `<div class="tk-steps">${TK_STEPS.map((_, i) => `<i class="${i === s ? 'on' : i < s ? 'done' : ''}"></i>`).join('')}<b>${s + 1} · 4</b></div>`
      + `<div class="tk-scroll"><div class="tk-slide${tk.dir > 0 ? ' tk-go-f' : tk.dir < 0 ? ' tk-go-b' : ''}"><em class="tk-ghost" aria-hidden="true">0${s + 1}</em>`
      + (s === 0 ? `<div class="tk-pair"><label class="tk-f tk-f-num"><span>номер</span><input data-f="num" type="text" maxlength="40" spellcheck="false" autocomplete="off" placeholder="DEMO-1"></label>`
          + `<label class="tk-f"><span>заголовок</span><input data-f="title" type="text" maxlength="200" spellcheck="false" autocomplete="off" placeholder="коротко, о чём задача"></label></div>`
        : `<label class="tk-f"><span>${st[0]}</span><textarea data-f="${st[1]}" rows="3" spellcheck="false" autocomplete="off" placeholder="${st[2]} · можно пропустить"></textarea></label>`)
      + `</div></div><div class="tk-nav"><button type="button" data-tk="back" aria-label="Назад" title="${s ? 'Предыдущая карточка' : 'К списку · Esc'}">←</button>`
      + `<span class="tk-hint">${s ? TK_MOD + ' Enter — дальше' : 'Enter — дальше'}</span><button type="button" data-tk="next" class="tk-go">${s === 3 ? 'сохранить' : 'дальше'} →</button></div>`
      + `<div class="msg">${esc(tk.msg)}</div>`;
  },
  card(t) {
    const blk = (cls, cap, s) => s ? `<section class="${cls}"><span class="tk-cap">${cap}</span><div class="tk-txt">${tkTxt(s)}</div></section>` : '';
    return `<h3><span>задача</span><span>${new Date(t.t).toLocaleDateString('ru', { day: 'numeric', month: 'long' })}</span></h3><div class="tk-scroll"><div class="tk-card">`
      + (t.num ? `<div class="tk-num">${tkTxt(t.num)}</div>` : '') + (t.title ? `<div class="tk-title">${tkTxt(t.title)}</div>` : '')
      + (t.body ? `<span class="tk-cap">тело</span><div class="tk-body">${tkTxt(t.body)}</div>` : '')
      + (t.want || t.got ? `<div class="tk-res">${blk('tk-want', 'ожидаемый', t.want)}${blk('tk-got', 'фактический', t.got)}</div>` : '')
      + `</div></div><div class="tk-act"><button type="button" data-tk="list">← список</button><button type="button" data-tk="edit">править</button><button type="button" data-tk="del" class="del">удалить</button></div>` + tkUnsaved();
  },
  list(l) {
    return `<h3><span>задачи</span><span>${l.length || ''}</span></h3><div class="tk-scroll">`
      + (l.length ? l.map(t => `<div class="row tk-row" tabindex="0" role="button" data-tk-open="${t.id}"><span class="k">${tkTxt(t.num)}</span><span class="t">${tkTxt(t.title)}</span>`
          + `<button type="button" data-tk-del="${t.id}" aria-label="Удалить задачу" title="Удалить">×</button></div>`).join('')
        : tk.loaded ? `<div class="row tk-empty"><span class="st">задач нет · первая — по знаку ниже</span></div>` : `<div class="row tk-wait"><span class="st">загрузка</span></div>`)
      + `</div><button type="button" class="tk-add" data-tk="new"><i></i>${tkDraft() ? 'продолжить черновик' : 'новая задача'}</button>` + tkUnsaved();
  }
};
function tkPaint() {
  const v = tk.view, look = tkLook(), t = v === 'card' && tkFind(tk.open); tkPop.dataset.v = v;
  if (v === 'slides') {
    const s = tk.step; tkPop.innerHTML = look.slides(s);
    for (const el of tkPop.querySelectorAll('[data-f]')) { el.value = tk.d[el.dataset.f] || ''; if (el.tagName === 'TEXTAREA') tkGrow(el); }
    tk.dir = 0;
    const f = tkPop.querySelector(s ? 'textarea' : tk.d.focus === 'title' ? '[data-f=title]' : '[data-f=num]');
    f.focus({ preventScroll: true }); f.setSelectionRange(f.value.length, f.value.length);
    return;
  }
  if (t) tkPop.innerHTML = look.card(t);
  else { tk.view = tkPop.dataset.v = 'list'; tkPop.innerHTML = look.list(tk.list.slice().sort((a, b) => b.t - a.t)); }
  if (!tkPop.contains(document.activeElement)) tkPop.focus({ preventScroll: true });
}
function tkGrow(el) { el.style.height = 'auto'; el.style.height = el.scrollHeight + 2 + 'px'; }   // up to the CSS max-height; past it the field scrolls

function tkGo(view, id) {
  tk.msg = '';
  if (view === 'slides') {
    const t = id && tkFind(id);
    if (t) { tk.d = { num: t.num, title: t.title, body: t.body, want: t.want, got: t.got }; tk.edit = id; tk.step = 0; }
    else if (!tk.d || tk.edit) { tk.d = { num: '', title: '', body: '', want: '', got: '' }; tk.edit = ''; tk.step = 0; }
  }
  if (id) tk.open = id;
  tk.view = view; tkPaint();
}
function tkNext() {
  const d = tk.d;
  if (tk.step === 0 && !d.num.trim() && !d.title.trim()) { tk.msg = 'нужен номер или заголовок'; d.focus = 'num'; return tkPaint(); }
  tk.msg = '';
  if (tk.step < 3) { tk.step++; tk.dir = 1; return tkPaint(); }
  const v = { num: d.num.trim(), title: d.title.trim(), body: d.body.replace(/\s+$/, ''), want: d.want.replace(/\s+$/, ''), got: d.got.replace(/\s+$/, '') };
  const old = tk.edit && tkFind(tk.edit);
  if (old) { Object.assign(old, v); tk.open = old.id; tk.view = 'card'; }
  else { tk.list.push(Object.assign({ id: Date.now().toString(36) + Math.random().toString(36).slice(2, 6) }, v, { t: Date.now() })); tk.view = 'list'; }
  tk.d = null; tk.edit = ''; tkSave(); tkPaint();
}
function tkBack() { if (tk.step > 0) { tk.step--; tk.dir = -1; tk.msg = ''; tkPaint(); } else tkGo('list'); }
function tkDel(id) {
  tk.list = tk.list.filter(t => t.id !== id); if (tk.edit === id) { tk.d = null; tk.edit = ''; }
  tkSave(); if (tk.view === 'card') tk.view = 'list'; tkPaint();
}

tkPop.addEventListener('input', e => {
  const f = e.target.dataset && e.target.dataset.f; if (tkPop.dataset.m !== 'task' || !f || !tk.d) return;
  tk.d[f] = e.target.value; if (e.target.tagName === 'TEXTAREA') tkGrow(e.target);
});
tkPop.addEventListener('focusin', e => { const f = e.target.dataset && e.target.dataset.f; if (tk.d && f) tk.d.focus = f; });
tkPop.addEventListener('click', e => {
  if (tkPop.dataset.m !== 'task') return;
  const b = e.target.closest('button, [data-tk-open]'); if (!b) return;
  e.stopImmediatePropagation();                                                            // the meetings' and coins' handler (strip.js) has nothing to do here
  if (b.dataset.tkDel) return tkDel(b.dataset.tkDel);                                      // the × in a row: gone at once, the card does not open
  if (b.dataset.tkOpen) return tkGo('card', b.dataset.tkOpen);
  const a = b.dataset.tk;
  if (a === 'new') tkGo('slides'); else if (a === 'next') tkNext(); else if (a === 'back') tkBack();
  else if (a === 'list') tkGo('list'); else if (a === 'edit') tkGo('slides', tk.open); else if (a === 'del') tkDel(tk.open);
});
// first in line (window, capture, before typing.js and pocket.js): inside #wPop (tasks, meetings, coins, weather) no editor key fires
addEventListener('keydown', e => {
  if (!tkPos.hidden) return posKey(e);                                                     // the position of a coin, over the list (strip.js)
  if (tkPop.hidden || !tkPop.contains(e.target)) return;
  if (typeof fxKey === 'function' && fxKey(e)) return;                                     // the key that wakes the screensaver goes nowhere, as everywhere
  const other = tkPop.dataset.m !== 'task';
  if (other && e.altKey && !e.metaKey && !e.ctrlKey && e.code === 'KeyM') return;          // Alt+M still opens and closes the meetings, as from anywhere
  e.stopImmediatePropagation();
  if (other) {                                                                             // the other lists: Esc closes, Enter submits their form
    if ((e.metaKey || e.ctrlKey) && !e.altKey && e.code === 'KeyS') e.preventDefault();    // not the browser's «save page»
    else if (e.key === 'Escape' && !e.isComposing) { e.preventDefault(); wClose(); }
    return;
  }
  const t = e.target, f = t.dataset.f, mod = e.metaKey || e.ctrlKey;
  if (e.isComposing) return;
  if (mod && !e.altKey && e.code === 'KeyS') return e.preventDefault();                   // not the browser's «save page»
  if (e.key === 'Escape') { e.preventDefault(); return tk.view === 'list' ? wClose() : tkGo('list'); }   // the slides close, the draft stays
  if (e.key !== 'Enter') { if (tk.view === 'list' && t.dataset.tkOpen && (e.key === 'Delete' || e.key === 'Backspace')) { e.preventDefault(); tkDel(t.dataset.tkOpen); } return; }
  if (tk.view === 'slides' && f) {
    if (mod || f === 'title') { e.preventDefault(); return tkNext(); }
    if (f === 'num') { e.preventDefault(); tkPop.querySelector('[data-f=title]').focus(); }
  } else if (tk.view === 'list' && t.dataset.tkOpen) { e.preventDefault(); tkGo('card', t.dataset.tkOpen); }
}, true);
// the button of the strip and the gauge of «камин»: the list, whatever was open; once more: closed
function tkOpen() { if (tkPop.dataset.m === 'task' && !tkPop.hidden) return wClose(); tk.view = 'list'; wOpen('task'); if (tk.key && !tk.loaded) tkLoad(); }
tkBtn.addEventListener('click', tkOpen);
