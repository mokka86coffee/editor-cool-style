'use strict';
// ---- the window of the gauge «задачи» of «камин»: a look for the tasks (scene/tasks.js, tkLooks) — the markup of the list, the card and the four steps by the mock-up, and nothing else. The draft, the change, the deletion, the saving, the keys
// are tasks.js, one for all the looks. It is on while the gauges are (html.km-ga) and the terminal is not; else the button of the row opens the former window. The card, its place and its showing are those of the other gauges (kamin/pop.css), what is in it is kamin/task.css.
// The numbers and the titles are here as text only: not in an attribute, not in a name for a reader. What the mock-up does not draw: the day of the task at the right of its number, «не сохранено» under the buttons, «загрузка» in place of «задач нет».
// A long list or card is scrolled inside (.tk-scroll), the buttons stay. Loaded after pop.js ----
const KT_STEPS = [null, ['body', 'что сделать, как повторить'], ['want', 'как должно быть'], ['got', 'как сейчас']], KT_MOD = (TK_MOD === 'Cmd' ? '⌘' : TK_MOD) + ' Enter';
const ktInput = (f, cap, max, hint) => `<label class="ktf"><span>${cap}</span><input data-f="${f}" type="text" maxlength="${max}" spellcheck="false" autocomplete="off" placeholder="${hint}"></label>`;
const ktPart = (cap, s) => s ? `<p class="ktp"><span>${cap}</span>${tkTxt(s)}</p>` : '';
tkLooks.push({
  on: () => ga.on && !tm.on,
  list(l) {
    return `<div class="tk-scroll">${l.map(t => `<div class="ktr" tabindex="0" role="button" data-tk-open="${esc(t.id)}"><b>${tkTxt(t.num)}</b><span>${tkTxt(t.title)}</span><button type="button" data-tk-del="${esc(t.id)}" aria-label="Удалить задачу">×</button></div>`).join('') || `<div class="kw0">${tk.loaded ? 'задач нет' : 'загрузка'}</div>`}</div>`
      + `<button type="button" class="kta" data-tk="new"><i><svg width="11" height="11" viewBox="0 0 11 11" aria-hidden="true"><path d="${KP_ADD}"/></svg></i>${tkDraft() ? 'продолжить черновик' : 'новая задача'}</button>` + tkUnsaved();
  },
  card(t) {
    return `<div class="tk-scroll ktc"><div class="kth"><b>${tkTxt(t.num)}</b><time>${new Date(t.t).toLocaleDateString('ru', { day: 'numeric', month: 'long' })}</time></div>${t.title ? `<div class="ktt">${tkTxt(t.title)}</div>` : ''}${ktPart('что сделать', t.body)}${ktPart('как должно быть', t.want)}${ktPart('как сейчас', t.got)}</div>`
      + '<div class="ktn"><button type="button" data-tk="list">к списку</button><button type="button" data-tk="edit">править</button><button type="button" data-tk="del" class="del">удалить</button></div>' + tkUnsaved();
  },
  slides(s) {
    return `<div class="kth"><b>${tk.edit ? 'правка задачи' : 'новая задача'}</b><span class="kts" aria-hidden="true">${KT_STEPS.map((_, i) => `<i class="${i === s ? 'y' : i < s ? 'd' : ''}"></i>`).join('')}</span></div><div class="tk-scroll">`
      + (s ? `<label class="ktf"><span>${KT_STEPS[s][1]}</span><textarea data-f="${KT_STEPS[s][0]}" rows="4" spellcheck="false" autocomplete="off" placeholder="можно пропустить"></textarea></label>` : ktInput('num', 'номер', 40, 'DEMO-19') + ktInput('title', 'заголовок', 200, 'коротко, о чём задача'))
      + `</div><div class="msg">${esc(tk.msg)}</div><div class="ktn"><button type="button" data-tk="back">${s ? 'назад' : 'к списку'}</button><button type="button" data-tk="next" class="go">${s === 3 ? 'сохранить' : 'дальше'}<i>${s ? KT_MOD : 'Enter'}</i></button></div>`;
  }
});
wp.addEventListener('input', () => { if (ga.on && !tm.on && wp.dataset.m === 'task' && tk.msg) { tk.msg = ''; wp.querySelector('.msg').textContent = ''; } });   // what was missing is being typed: the word about it goes
