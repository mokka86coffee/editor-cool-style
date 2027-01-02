'use strict';
// ---- the commit window of «камин», the look «диск»: a look for tools/commit.js (cmLooks), where the phases, git, the journal, the ticks and the draft are. Here: what of it is seen. The same nodes of #cm are used, the old
// ones not needed are hidden by css/kamin/commit.css; the disc, the locks and the cover of the page are those of kamin/disc.js. The fire in the groove and a lit lock only while git works; waiting for the message, done,
// failed, stopped: no frame, no motion, no timer of this look. Loaded after fly.js ----
// KM_CM_S: the state by its kind, else by its class (kmCmKey) → [the words under the disc ('' — those of the call), the colour, the ring, the lock at the left, at the right, how far the sign is open, the button]
const KM_CM_S = {
  hook: ['идут проверки', 'hot', 'run', 'hot', '', '', 'стоп'], armed: ['запишу, как пройдут', 'hot', 'run', 'hot', '', '3', 'стоп'], fresh: ['сохраню файлы и начну заново', 'hot', 'run', 'hot', '', '3', 'стоп'],
  rdy: ['жду сообщение', 'ok', '', '', '', '5', 'закрыть'],                                  // «можно сохранять» with a message (kmCmWords)
  save: ['запись коммита', 'hot', 'run', '', 'hot', '', 'стоп'], wait: ['post-commit ещё работает', 'hot', 'run', '', 'hot', '', 'стоп'], push: ['отправка', 'hot', 'run', '', 'hot', '', 'стоп'],
  ok: ['готово', 'ok', 'ok', '', '', '', 'закрыть'],
  checks: ['проверки упали', 'err', 'dim', 'err', '', '', 'ещё раз'], commit: ['коммит не прошёл', 'err', 'dim', '', 'err', '', 'ещё раз'], pushfail: ['отправка не прошла', 'err', 'dim', '', 'err', '', 'ещё раз'],
  stop: ['остановлено', '', '', '', '', '', 'ещё раз'], lost: ['остановлено', '', '', '', '', '', 'ещё раз'], none: ['не выбрано ни одного файла', '', '', '', '', '', 'закрыть'], empty: ['изменений нет', '', '', '', '', '', 'закрыть'],
  conflict: ['есть конфликты', 'err', '', '', '', '', 'ещё раз'], start: ['', 'err', '', '', '', '', 'ещё раз'], post: ['post-commit упал', 'err', '', '', '', '', 'закрыть'],
  '': ['', '', '', '', '', '', 'закрыть'],                                                   // the window is closed
};
const kmCm = { k: '', full: false, hook: '', low: true, top: 0, raf: 0, fit: '', was: null };   // k: the state, hook: the one that runs, low: the journal is at its end and follows, fit: the size and the theme the disc is drawn for
const kmCmDk = document.createElement('span'), kmCmL = document.createElement('i'), kmCmR = document.createElement('i'), kmCmOp = document.createElement('div');
kmCmL.id = 'kmCmL'; kmCmR.id = 'kmCmR'; kmCmOp.id = 'kmCmOp'; for (const e of [kmCmDk, kmCmL, kmCmR]) e.setAttribute('aria-hidden', 'true');

// armed is asked of cm as well: a start over (cmRetry) arms after the state is told
function kmCmKey(st, kind) {
  if (kind) return kind; if (/hook/.test(st)) return cm.armed || /armed/.test(st) ? 'armed' : 'hook';
  if (st === 'save') return kmCm.k === 'wait' ? 'wait' : 'save';                             // the end of the step post-commit may come after the word that it has left something running
  return st === 'bad' ? 'start' : st === 'dead' ? 'post' : st;
}
function kmCmWords() {                                                                      // under the disc, and the head of the well: while the hooks run — the hook, else the same words
  const [words, , ring] = KM_CM_S[kmCm.k]; kmCm.full = !!cmMsg.value.trim();
  const t = kmCm.k === 'rdy' && kmCm.full ? 'можно сохранять' : words || cm.text, put = (e, s) => { if (e.textContent !== s) e.textContent = s; };
  put($('cmState'), t); put($('cmStep'), ring === 'run' && kmCm.hook && !/^(push|wait)$/.test(kmCm.k) ? 'хук ' + kmCm.hook : /^(armed|fresh)$/.test(kmCm.k) ? 'идут проверки' : t);
}
function kmCmFit() {                                                                        // the volume of the disc and the threads are counted in px: again for another size or theme
  const key = [innerWidth, innerHeight, SC().kamin].join(); if (kmCm.fit === key) return; kmCm.fit = key;
  const R = 92 * Math.min(innerHeight / 900, innerWidth / 1440), at = kmDkDisc(kmCmDk, R), len = 46 + .1 * R;
  if (!at.firstChild) {
    const r = 46, q = r / 1.618, half = s => `<path class="${s ? 'r' : 'l'}" d="M0 ${-r}A${r} ${r} 0 0 ${s} 0 ${r}V${q.toFixed(2)}A${q.toFixed(2)} ${q.toFixed(2)} 0 0 ${1 - s} 0 ${(-q).toFixed(2)}Z"/>`;
    at.innerHTML = `<svg viewBox="-100 -100 200 200"><circle class="kmo" r="${(r * .97).toFixed(2)}"/>${half(0)}${half(1)}<circle class="kmc" r="${(q * .62).toFixed(2)}"/></svg>`;
  }
  kmDkLock(kmCmL, { from: 120, to: 12, seed: 3, bend: .6, len }); kmDkLock(kmCmR, { from: 12, to: 90, seed: 9, bend: .4, len });
  if (!cmEl.hidden) cmGrow();
}
const KM_CM = {
  ...CM_LOOK, on: () => kmOn(), plain: true, tall: .22,
  show() {
    const [out, msg] = cmEl.querySelectorAll('.cm-box'), push = $('cmPush').closest('label'), head = out.querySelector('.cm-h span');
    kmCm.was = { head: head.textContent, hint: cmMsg.placeholder, rows: cmMsg.rows }; kmCm.k = kmCm.hook = ''; kmCm.low = true;
    cmEl.dataset.look = 'km'; out.classList.add('kmdk-well'); msg.classList.add('kmdk-sheet'); head.textContent = 'проверки'; cmMsg.placeholder = 'что сделано'; cmMsg.rows = 1;
    $('cmGo').append(kmCmDk); cmEl.querySelector('.cm-hub').prepend(kmCmL, kmCmR); push.before(kmCmOp); kmCmOp.append(push, $('cmNoHook').closest('label')); kmCmFit();
  },
  shut() {
    const [out, msg] = cmEl.querySelectorAll('.cm-box'); kmCover('cm', false); cancelAnimationFrame(kmCm.raf); kmCm.raf = 0;
    for (const k of ['look', 'kind', 'tone']) delete cmEl.dataset[k]; out.classList.remove('kmdk-well'); msg.classList.remove('kmdk-sheet');
    out.querySelector('.cm-h span').textContent = kmCm.was.head; cmMsg.placeholder = kmCm.was.hint; cmMsg.rows = kmCm.was.rows; $('cmStop').textContent = 'стоп';
    kmCmOp.replaceWith(...kmCmOp.childNodes); for (const e of [kmCmDk, kmCmL, kmCmR]) e.remove();
  },
  cover(on) { kmCover('cm', on); if (on) { kmCmFit(); this.tail(false); } },
  state(st, text, kind) {
    cmEl.classList.remove('hook', 'rdy', 'save', 'ok', 'bad', 'dead', 'armed'); if (st) for (const c of st.split(' ')) cmEl.classList.add(c);
    const was = kmCm.k, k = kmCm.k = kmCmKey(st, kind), [, tone, ring, l, r, sign, btn] = KM_CM_S[k];
    cmEl.dataset.kind = k; cmEl.dataset.tone = tone; kmCmDk.dataset.ring = ring; kmCmL.dataset.lit = l; kmCmR.dataset.lit = r; $('cmStop').textContent = btn;
    const m = kmCmDk.lastElementChild; if (sign) m.dataset.sign = sign; else delete m.dataset.sign;
    if (was && was !== k && (k === 'push' || k === 'save' && was !== 'wait')) cmAdd(k === 'push' ? '▸ отправка' : '▸ запись коммита', 'step');   // the steps that are not hooks: git does not name them
    if (/^(checks|commit|pushfail|post)$/.test(k)) { const e = [...cmOut.querySelectorAll('.step')].pop(); if (e) e.classList.add('x'); }   // the step that fell; by the end of git: the end of a hook may come after it, or not at all
    kmCmWords();
  },
  step(el, o) { kmCm.hook = o.on ? o.hook : ''; },
  say: text => text.replace(/^[✔✘] /, ''),                                                   // a leaf stands for the mark
  row(f, i, o) {
    const at = f.path.lastIndexOf('/') + 1, name = `<span><i>${esc(f.path.slice(0, at))}</i>${esc(f.path.slice(at))}</span>`;
    return o.again ? `<label class="again"><input type="checkbox" data-i="${i}" data-b="1">${name}<em>изменён ещё раз</em><b class="${o.st}">${o.st}</b></label>`
      : `<label><input type="checkbox"${o.on ? ' checked' : ''} data-i="${i}">${o.cf}${name}<b class="${o.st}">${o.st}</b></label>`;
  },
  count(on, n) { CM_LOOK.count(on, n); if (n && on !== n) $('cmAll').textContent = 'взять все'; },
  tail(fresh) {                                                                             // one scroll a frame, however many lines have come; scrolled up by hand, it stays there till the next run
    if (fresh) { kmCm.low = true; kmCm.top = 0; kmCm.hook = ''; }                           // the first line of a run; a hook cut off by a stop has not told its end
    if (kmCm.low && !kmCm.raf && !cmEl.hidden) kmCm.raf = requestAnimationFrame(() => { kmCm.raf = 0; cmOut.scrollTop = cmOut.scrollHeight; });
  },
  typed() { if (kmCm.k === 'rdy' && kmCm.full !== !!cmMsg.value.trim()) kmCmWords(); },
  empty() { if (!matchMedia('(prefers-reduced-motion: reduce)').matches) cmMsg.animate([{ transform: 'none' }, { transform: 'translateX(-5px)', offset: .25 }, { transform: 'translateX(5px)', offset: .75 }, { transform: 'none' }], 300); },
  press() { const b = KM_CM_S[kmCm.k][6]; if (b === 'стоп') CM_LOOK.press(); else if (b === 'закрыть') cmClose(); else cmDisk(); },
};
cmLooks.push(KM_CM);
kmDkLooks.push(() => { if (cmEl.hidden) return; cmLookSet(); if (cm.look === KM_CM) kmCmFit(); });   // another theme, another size, the code over the whole window, with the window open

cmOut.addEventListener('scroll', () => {                                                    // up by hand: the journal stops following; at the end (4 px) it follows again. Lines that come between a scroll and its event do not count as «up»
  if (cm.look !== KM_CM) return; const y = cmOut.scrollTop, end = cmOut.scrollHeight - y - cmOut.clientHeight < 4; if (end) kmCm.low = true; else if (y < kmCm.top) kmCm.low = false; kmCm.top = y;
}, { passive: true });
// the caret stays in the message, for Cmd/Ctrl+Enter is there: a press of a leaf or a button does not take it. A click on a label gives the focus to its input all the same: by the mouse it goes back; by Tab and Space it stays
cmEl.addEventListener('mousedown', e => { if (cm.look === KM_CM && (cmEl.hidden || e.target.closest('label, button'))) e.preventDefault(); });   // hidden: the click past the window has just closed it, and the code has the caret
cmEl.addEventListener('click', e => { if (cm.look === KM_CM && e.detail > 0 && e.target.closest('label')) setTimeout(() => { if (!cmEl.hidden) cmMsg.focus({ preventScroll: true }); }); });
