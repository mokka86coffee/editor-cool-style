'use strict';
// ---- the window of requests (#rq): a layer over the editor. On the left the saved requests by site, then the request, the round button that sends it, its answer; the drawn light of the window is requests-light.js ----
// The list is the project's, the logins of the sites (cookies, tokens) are common to all projects; the server keeps them in ~/.beacon (reqs.go), this page in its memory, nowhere else: this file
// writes nothing to localStorage, the settings or the console. Read at every opening (another tab or Beacon may have changed it); saved 400 ms after the last
// edit, at closing and when the page is left. Both by
// keptCall (tasks.js): over SSH POST /reqs to the local beacon ssh process, so the kept values never go to the far machine.
// A pasted cURL is taken apart by the server (reqcurl). Its login (all headers but Accept and Content-Type) belongs to the site: the newest one
// serves all the requests of that origin. The window never goes to a site by itself: only a click on «ОТПРАВИТЬ» sends (rqSend, op reqsend). An answer is
// kept in memory only, and is out of the page while the window is closed. Closed: no timers, no frames, no listeners but those on its own elements; the one interval counts the seconds while a request is on its way.
const rqEl = $('rq'), RQ_SECRET = /cookie|session|token|csrf|xsrf|auth|secret|api-?key/i, RQ_NOT = 'это не похоже на cURL: он начинается со слова curl и содержит адрес', RQ_PRETTY = 2e6, RQ_LONG = 100e3;   // RQ_LONG: a longer body is neither coloured nor taken apart at every key
const RQ_X = '<svg viewBox="0 0 12 12"><path d="M1 1l10 10M11 1L1 11"/></svg>';
// items: { id, name, method, url, body, headers (its own), insecure }; sites: { origin, headers }; cur: the id of the one shown, '' on the screen with the one big field; back: the one to go back to from that screen (rqAdding); ask: the id of the row that
// asks «удалить?»; root: the folder the list is of (myDir when it was read), every save names it, so a list never goes to another project; heads: the headers are unfolded; shown: the number of the one covered value that is open, -1 none; raw: a paste that failed, as it was
// (the field shows it in one line); dirty: an edit not saved yet; saving: a save is on its way, one at a time; edit: the number of the header whose value
// is in a field, -1 none; ansHeads: the headers of the answer are unfolded; ansShown: as shown, for them; sending: { id, t0, tick } of the request on its way; login: the place for a
// fresh login { at: 'ans' | 'req', open, bad, done }; halt: «СТОП» was clicked and nothing was sent since; look: how the window is drawn. An item has ans, its last answer (see rqTake)
const RQ = { opening: false, root: '', items: [], sites: [], cur: '', back: '', ask: '', heads: false, shown: -1, raw: null, dirty: false, saving: false, t: 0, edit: -1, ansHeads: false, ansShown: -1, sending: null, login: null, halt: false, look: null };
const rqNow = () => RQ.items.find(r => r.id === RQ.cur) || null;
function rqAt(u, part) { try { const a = new URL(u); return /^https?:$/.test(a.protocol) ? a[part] : ''; } catch (e) { return ''; } }
const rqId = () => Date.now().toString(36) + Math.random().toString(36).slice(2, 6);
const rqSigns = n => n % 10 === 1 && n % 100 !== 11 ? 'знак' : n % 10 > 1 && n % 10 < 5 && (n % 100 < 11 || n % 100 > 14) ? 'знака' : 'знаков';

// ---- the look ----
// The requests, the sending, the logins, what is covered and the markup are here for every look. What the window looks like is a look: RQ_LOOK, this one; another one adds itself to rqLooks with
// an on() of its own (kamin). It is chosen when the window opens (rqShow), and when somebody says the theme or the size is another one (rqLookSet).
// lit — the canvas #rqFx is drawn (requests-light.js); false: it has no size, there are no frames and no listeners of it.
// show(), shut() — its nodes come and go, only when the look changes; shut() takes its cover off as well. cover(on) — the page under the window, at each opening and closing.
// tell(st, code) — st: add (no request is shown), run (on its way), halt (stopped), got (there is an answer), idle; code, only with got: ok for 2xx, else err. Often called with the same words.
// hid(n) — the words on a covered value of n letters: { text, label }, label: its aria-label, '' none. The value itself is never given to a look.
// line(el, x) — a line of the tree of the answer, x: its indent in letters
const RQ_LOOK = RQ.look = { lit: true, show() {}, shut() {}, cover() {}, tell() {}, line() {}, hid: n => ({ text: `•••••• ${n} ${rqSigns(n)}`, label: '' }) };
const rqLooks = [];
function rqLookSet() {                                                                      // another look comes into the window as it is: what was typed, the focus and a request on its way stay
  const look = rqLooks.find(v => v.on()) || RQ_LOOK; if (look === RQ.look) return;
  RQ.look.shut(); RQ.look = look; look.show(); if (!rqEl.hidden) { look.cover(true); rqLightOn(true); } const q = rqNow(), a = q && q.ans;
  for (const [id, H] of [['rqHeads', q ? rqMerge(q) : []], ['rqAnsHeads', a && a.headers || []]]) for (const b of rqEl.querySelectorAll(`#${id} .hid:not(.open)`)) {
    const w = look.hid(H[+b.dataset.i][1].length); b.textContent = w.text; if (w.label) b.setAttribute('aria-label', w.label); else b.removeAttribute('aria-label');
  }
  for (const e of rqEl.querySelectorAll('#rqAnsBody :is(.nh, .nr, .nm)')) look.line(e, e.rqX);
  rqTell();
}
function rqTell() {
  const q = rqNow(), a = q && q.ans, st = !q ? 'add' : RQ.sending ? 'run' : RQ.halt ? 'halt' : a ? 'got' : 'idle';
  RQ.look.tell(st, st !== 'got' ? '' : !a.down && a.status >= 200 && a.status < 300 ? 'ok' : 'err');   // not by tone: a page of HTML with 200 is a warning there
}

// ---- JSON: indents and colour. The text of numbers and strings is not computed anew, so long numbers stay as they are ----
function rqPretty(src) {
  try { JSON.parse(src); } catch (e) { return src; }
  const T = src.match(/"(?:\\.|[^"\\])*"|[{}\[\],:]|[^\s{}\[\],:]+/g) || []; let out = '', d = 0; const nl = () => '\n' + '  '.repeat(d);
  T.forEach((t, i) => {
    if (t === '{' || t === '[') { out += t; if (T[i + 1] !== '}' && T[i + 1] !== ']') { d++; out += nl(); } }
    else if (t === '}' || t === ']') { if (T[i - 1] !== '{' && T[i - 1] !== '[') { d--; out += nl(); } out += t; }
    else out += t === ',' ? ',' + nl() : t === ':' ? ': ' : t;
  });
  return out;
}
function rqColor(s) {
  let out = '', at = 0;
  s.replace(/("(?:\\.|[^"\\\n])*")(\s*:)?|\b(true|false|null)\b|(-?\b\d+(?:\.\d+)?(?:[eE][+-]?\d+)?)|([{}\[\],:])/g, (m, str, colon, lit, num, pun, i) => {
    out += esc(s.slice(at, i)); at = i + m.length;
    out += str ? `<span class="${colon ? 'jk' : 'js'}">${esc(str)}</span>` + (colon ? `<span class="jp">${colon}</span>` : '') : `<span class="${lit ? 'jl' : num ? 'jn' : 'jp'}">${m}</span>`; return m;
  });
  return out + esc(s.slice(at));
}

// ---- kept on the disk ----
async function rqLoad() {
  const root = myDir, other = RQ.root !== root;                                             // other: another project was opened since, its list has nothing of the one here
  if (!other && (RQ.dirty || RQ.saving)) return;                                            // what is here is newer
  const r = await keptCall('/reqs', 'reqs', { root }); if (!other && (RQ.dirty || RQ.saving)) return;
  if (other) { clearTimeout(RQ.t); RQ.root = root; RQ.items = []; RQ.cur = RQ.back = ''; RQ.dirty = RQ.saving = false; }
  const was = new Map(RQ.items.map(q => [q.id, q.ans])), o = (Array.isArray(r.items) && r.items[0]) || {}, str = v => typeof v === 'string' ? v : '';
  const pairs = l => (Array.isArray(l) ? l : []).filter(h => Array.isArray(h) && h[0] && typeof h[0] === 'string').map(h => [h[0], str(h[1])]);
  RQ.sites = (Array.isArray(o.sites) ? o.sites : []).filter(s => s && s.origin).map(s => ({ origin: s.origin, headers: pairs(s.headers) }));
  RQ.items = (Array.isArray(o.items) ? o.items : []).filter(q => q && q.id).map(q => ({ id: String(q.id), name: str(q.name), method: str(q.method) || 'GET', url: str(q.url), body: str(q.body), headers: pairs(q.headers), insecure: !!q.insecure, ans: was.get(String(q.id)) }));
  const has = id => RQ.items.some(q => q.id === id); RQ.cur = has(RQ.cur) ? RQ.cur : has(o.last) ? o.last : RQ.items.length ? RQ.items[0].id : '';
}
function rqKeep() { RQ.dirty = true; clearTimeout(RQ.t); RQ.t = setTimeout(rqFlush, 400); }
async function rqFlush(leave) {                                                             // leave: the page goes away, so a save on its way is not waited for
  clearTimeout(RQ.t); if (!RQ.dirty || RQ.saving && !leave) return;
  RQ.dirty = false; RQ.saving = true; let ok = true; const root = RQ.root;
  const live = new Set(RQ.items.map(q => rqAt(q.url, 'origin')));                           // only the logins of these sites are sent; the server keeps the others as they are and drops a login only when it comes with no headers (cleared in rqHeadDone)
  const items = RQ.items.map(q => ({ id: q.id, name: q.name, method: q.method, url: q.url, body: q.body, headers: q.headers, insecure: q.insecure }));
  const all = { root, items: [{ v: 1, sites: RQ.sites.filter(s => live.has(s.origin)), items, last: RQ.cur || RQ.back }] };
  try { await (leave && tkFar ? rqLast(all) : keptCall('/reqs', 'reqssave', all)); }
  catch (e) { ok = false; if (RQ.root === root) RQ.dirty = true; flash('запросы не сохранены: ' + (ERR[e.message] || e.message), true); }   // goes again with the next edit, closing or opening
  if (RQ.root !== root) return; RQ.saving = false; if (ok && RQ.dirty) rqFlush();
}
function rqLast(all) {                                                                      // over SSH: a POST the browser finishes after the page is gone; it takes no more than 64 KB so, a longer one goes as usual
  const body = JSON.stringify(Object.assign({ op: 'reqssave' }, all)); return fetch('/reqs', { method: 'POST', cache: 'no-store', headers: { 'Content-Type': 'application/json' }, body, keepalive: new Blob([body]).size < 60e3 });
}
function rqLeave() {                                                                        // a reload or the end of the tab (pagehide), only while the window is open
  if ($('rqHeadIn')) rqHeadDone(!!$('rqHeadIn').value.trim()); if ($('rqNewHead')) rqHeadAdd($('rqNewHead').value); rqFlush(true);   // a field left empty may be waiting for a new value: not a deletion
}

// ---- drawing ----
// the headers a request goes with: its own, then the login of its site; of two with one name its own stays
function rqMerge(q) {
  const own = new Set(q.headers.map(h => h[0].toLowerCase())), at = rqAt(q.url, 'origin'), s = RQ.sites.find(s => s.origin === at);
  return q.headers.concat(s ? s.headers.filter(h => !own.has(h[0].toLowerCase())) : []);
}
function rqDrawList() { rqLight();
  const G = new Map(); RQ.items.forEach((q, i) => { const at = rqAt(q.url, 'origin'); if (!G.has(at)) G.set(at, []); G.get(at).push(i); });
  $('rqList').innerHTML = [...G].map(([at, is]) => { const h = esc(at ? rqAt(at, 'host') : 'без адреса'); return `<h2 title="${h}">${h}</h2>` + is.map(i => {
    const q = RQ.items[i], n = esc(q.name || 'без названия'), on = q.id === RQ.cur, ask = q.id === RQ.ask;
    return `<div class="row${on ? ' on' : ''}" data-i="${i}"><button class="go" type="button" title="${n}"${on ? ' aria-current="true"' : ''}><b>${esc(q.method === 'DELETE' ? 'DEL' : q.method)}</b><span>${n}</span></button><button class="del${ask ? ' ask' : ''}" type="button" aria-label="${ask ? 'Удалить?' : 'Удалить ' + n}">${ask ? 'удалить?' : RQ_X}</button></div>`;
  }).join(''); }).join('');
}
function rqDrawReq() {                                                                      // the fields whole: only when another request is shown
  const q = rqNow(); $('rqZero').hidden = !!q; $('rqReq').hidden = $('rqMid').hidden = $('rqAns').hidden = !q; if (!q) { rqDrawHeads(); return rqTell(); }   // no value stays in the page
  const m = $('rqMethod'); for (const o of [...m.options]) if (o.dataset.x) o.remove();
  if (![...m.options].some(o => o.value === q.method)) { const o = new Option(q.method); o.dataset.x = 1; m.add(o); }   // HEAD, OPTIONS: only for the request that has it
  $('rqName').value = q.name; m.value = q.method; $('rqUrl').value = q.url; $('rqBody').value = q.body; $('rqBody').scrollTop = $('rqBody').scrollLeft = 0; rqBadBody(); rqPaintBody(); rqDrawHeads(); rqTell();
}
function rqPaintBody() { const s = $('rqBody').value; if (s.length > RQ_LONG) $('rqPaint').textContent = s + '\n'; else $('rqPaint').innerHTML = rqColor(s) + '\n'; rqSlide(); }
function rqBadBody() {                                                                      // a body that begins as JSON and is not: said, and sent all the same; a form or an empty one is not looked at
  const s = $('rqBody').value; let bad = false; if (/^\s*[{[]/.test(s)) try { JSON.parse(s); } catch (e) { bad = true; }
  const el = $('rqBodyBad'); if (bad === !!el.firstChild) return; el.innerHTML = bad ? '<div class="bad">в JSON ошибка</div>' : ''; rqLight();
}
function rqSlide() { $('rqPaint').style.transform = `translate(${-$('rqBody').scrollLeft}px,${-$('rqBody').scrollTop}px)`; rqLight(); }
function rqDrawHeads() { rqLight();
  const q = rqNow(); if (!q) { $('rqHeads').innerHTML = ''; return; } const H = rqMerge(q), f = $('rqFold'); f.textContent = `заголовки · ${H.length}`; f.setAttribute('aria-expanded', RQ.heads); $('rqHeads').hidden = !RQ.heads; RQ.edit = -1;
  $('rqHeads').innerHTML = !RQ.heads ? '' : H.map((h, i) => `<dt>${esc(h[0])}</dt><dd>${rqHeadCell(h, i)}</dd>`).join('') + '<dd class="new"><input class="curl" id="rqNewHead" type="text" spellcheck="false" autocomplete="off" placeholder="Имя: значение" aria-label="Добавить заголовок, «Имя: значение»"></dd>';
}
function rqHeadCell([n, v], i) {
  return rqCovers(n, v) ? rqCover(v, i, RQ.shown === i) : `<button type="button" data-i="${i}" class="plain" title="${esc(v)}">${esc(v)}</button>`;
}
function rqCovers(n, v) { return RQ_SECRET.test(n) || v.length > 40; }
function rqCover(v, i, open) {
  const w = open ? { text: v, label: '' } : RQ.look.hid(v.length);
  return `<button type="button" data-i="${i}" class="hid${open ? ' open' : ''}" aria-expanded="${open}"${w.label ? ` aria-label="${esc(w.label)}"` : ''}>${esc(w.text)}</button>`;
}
function rqDrawAns() { rqLight();
  RQ.ansShown = -1; const q = rqNow(), a = q && q.ans, el = $('rqAnsIn'); if (!a) { el.innerHTML = '<div class="none">ответа пока нет</div>'; return rqTell(); }
  if (a.down) { el.innerHTML = `<div class="none"><strong>${a.lost ? 'ответ не получен' : 'сайт не отвечает'}</strong><span>${esc(a.down)}<br>Проверь сеть и отправь ещё раз.</span></div>`; return rqTell(); }
  const none = a.bin ? `не текст · ${esc(a.type || 'тип не указан')} · ${rqSize(a.size)}` : a.text ? '' : 'тело ответа пустое';
  el.innerHTML = `<div class="stat"><b class="${a.tone}">${a.status}</b><span>${a.ms} мс</span><span>${rqSize(a.size)}${a.cut ? ' · обрезано' : ''}</span>${none ? '' : '<button type="button" id="rqCopy">копировать</button>'}</div>`
    + (none ? `<div class="none">${none}</div>` : '<div class="pit"><pre id="rqAnsBody" tabindex="0" aria-label="Тело ответа"></pre></div>')
    + `<div class="foot"><button class="fold" id="rqAnsFold" type="button" aria-expanded="${RQ.ansHeads}">заголовки ответа · ${a.headers.length}</button></div><dl class="heads" id="rqAnsHeads"></dl>`;
  rqDrawAnsHeads(); if (!none) { if (a.json) rqTree($('rqAnsBody'), a.text); else $('rqAnsBody').textContent = a.text; } rqTell();
}
function rqDrawAnsHeads() { rqLight();                                                         // folded: no values in the page
  $('rqAnsFold').setAttribute('aria-expanded', RQ.ansHeads); $('rqAnsHeads').hidden = !RQ.ansHeads;
  $('rqAnsHeads').innerHTML = !RQ.ansHeads ? '' : rqNow().ans.headers.map(([n, v], i) => `<dt>${esc(n)}</dt><dd>${rqCovers(n, v) ? rqCover(v, i, RQ.ansShown === i) : esc(v)}</dd>`).join('');
}
function rqSize(n) { const f = x => x.toFixed(1).replace('.0', '').replace('.', ','); return n < 1024 ? n + ' Б' : n < 1048576 ? f(n / 1024) + ' КБ' : f(n / 1048576) + ' МБ'; }
function rqDrawLogin(keep) { rqLight();                                                        // over the answer when it is a refusal, else under the body of the request; keep: the field stays as it is, with its text and focus
  const f = keep && $('rqCurl2'), text = f ? f.value : '', on = !f || document.activeElement === f, q = rqNow(), old = !!(q && q.ans && q.ans.old), L = RQ.login; $('rqLoginAns').innerHTML = $('rqLoginReq').innerHTML = ''; $('rqRelog').hidden = old; if (!q || !old && !L) return;
  const box = $(old || L.at === 'ans' ? 'rqLoginAns' : 'rqLoginReq');
  if (L && L.done) { box.innerHTML = '<div class="login done" role="status" tabindex="-1">вход обновлён для всех запросов сайта</div>'; return; }
  box.innerHTML = '<div class="login">' + (old ? `<div class="top"><span>похоже, вход устарел</span>${L ? '' : '<button type="button" id="rqRelogBig">обновить вход</button>'}</div>` : '')
    + (L ? `<input class="curl" id="rqCurl2" type="text" spellcheck="false" autocomplete="off" placeholder="вставь свежий cURL любого запроса этого сайта" aria-label="Вставь свежий cURL любого запроса этого сайта">${L.bad ? `<div class="bad">${esc(L.bad)}</div>` : ''}<p>заработают все запросы этого сайта, адреса и тела не изменятся</p>` : '') + '</div>';
  if (L) { $('rqCurl2').value = text; if (on) $('rqCurl2').focus(); }
}
function rqDrawSend() { const on = !!RQ.sending, b = $('rqGo'); $('rqWin').classList.toggle('sending', on); $('rqGoT').textContent = on ? 'Стоп' : 'Отправить'; b.classList.toggle('stop', on); $('rqSec').hidden = !on; if (on) rqSecs(); rqLight(); rqTell(); }
function rqHalt(on) { RQ.halt = on; $('rqHalt').innerHTML = on ? '<div class="login"><div class="top"><span>остановлено; сайт мог успеть его выполнить</span></div></div>' : ''; rqLight(); rqTell(); }   // only after a click on «СТОП», till the next sending, another request or the closing
function rqSecs() { $('rqSec').textContent = ((performance.now() - RQ.sending.t0) / 1000).toFixed(1).replace('.', ','); }
function rqClear() { RQ.raw = null; for (const i of [0, 1]) { $('rqCurl' + i).value = ''; $('rqBad' + i).innerHTML = ''; } rqLight(); }   // a cURL that was not understood goes from the screen too
function rqDraw() {                                                                         // another request is shown, or the window opens
  if (RQ.sending && RQ.sending.id !== RQ.cur) rqStop();
  RQ.ask = ''; RQ.shown = -1; RQ.login = null; RQL.born = -1e4; rqClear(); rqHalt(false); rqDrawList(); rqDrawReq(); rqDrawAns(); rqDrawLogin(); const on = $('rqList').querySelector('.row.on'); if (on) on.scrollIntoView({ block: 'nearest' });
}

// ---- opening and closing ----
async function rqOpen() {
  if (toolStop() || RQ.opening) return;
  if (!rqEl.hidden) return rqFocus();
  RQ.opening = true;                                                                        // a list that was not read is not shown: an edit of the old one would be saved over it
  try { await rqLoad(); } catch (e) { return flash('список запросов не прочитан: ' + (ERR[e.message] || e.message), true); } finally { RQ.opening = false; }
  addEventListener('pagehide', rqLeave); rqShow(); rqLightOn(true); rqFocus(); rqFlush();
}
function rqShow() { rqLookSet(); RQ.look.cover(true); rqEl.hidden = false; rqDraw(); }
function rqFocus() { $(rqNow() ? 'rqBody' : 'rqCurl0').focus({ preventScroll: true }); }
function rqAdding(on) {                                                                      // «+ добавить»: the screen of an empty window beside the list; off: back to the request before
  if (on && RQ.cur) { RQ.back = RQ.cur; RQ.cur = ''; rqDraw(); } else if (!on) { RQ.cur = RQ.back; RQ.back = ''; rqDraw(); }
  rqFocus();
}
function rqClose() {
  if (rqEl.hidden) return;
  if (RQ.back) { RQ.cur = RQ.back; RQ.back = ''; }
  rqStop(); if ($('rqNewHead')) rqHeadAdd($('rqNewHead').value); rqHide();
}
function rqHide() {                                                                         // in this order: a code area still covered may be hidden, and would not take the caret
  removeEventListener('pagehide', rqLeave); rqEl.hidden = true; RQ.look.cover(false); rqLightOn(false); RQ.ask = ''; RQ.shown = RQ.ansShown = -1; RQ.login = null; rqClear(); rqHalt(false); $('rqAnsIn').innerHTML = ''; rqDrawHeads(); rqDrawLogin(); rqFlush();
  if (cur) ta.focus({ preventScroll: true }); else if (document.activeElement) document.activeElement.blur();
}
function rqEsc() {                                                                          // from the inside out: the field of a value, the field for a login, the screen of «+ добавить», the window
  if (RQ.edit >= 0) return rqHeadDone(false, true);
  if (RQ.login && RQ.login.open) { RQ.login = null; rqDrawLogin(); $($('rqRelog').hidden ? 'rqRelogBig' : 'rqRelog').focus(); return; }
  if (RQ.back) return rqAdding(false);
  rqClose();
}

// ---- sending: one request at a time, only by the button ----
async function rqSend() {
  const q = rqNow(); if (!q || RQ.sending || toolStop()) return;
  const headers = rqMerge(q), S = RQ.sending = { id: q.id, t0: performance.now(), tick: setInterval(rqSecs, 100) }; let a; rqHalt(false); rqDrawSend();
  try { a = await call('reqsend', { data: { method: q.method, url: q.url, headers, body: q.body, insecure: q.insecure } }); } catch (e) { a = { down: ERR[e.message] || e.message, lost: true }; }   // lost: Beacon itself did not bring the answer
  if (RQ.sending !== S) return;                                                             // stopped meanwhile: the answer before stays
  rqSent(); if (a.stopped) return;
  q.ans = a.down ? { down: a.down, lost: a.lost } : rqTake(a, headers); if (!RQ.login || !RQ.login.open) RQ.login = null; RQL.born = performance.now(); rqDrawAns(); rqDrawLogin(true);
}
function rqSent() { clearInterval(RQ.sending.tick); RQ.sending = null; rqDrawSend(); }
function rqStop() { if (!RQ.sending) return; rqSent(); call('reqstop').catch(() => {}); }
// what of an answer is kept: text, as it is copied; json: shown as a tree (requests-tree.js); old: it looks like a refusal of the login; tone: the colour of the status
function rqTake(a, sent) {
  const type = ((a.headers.find(h => /^content-type$/i.test(h[0])) || [])[1] || '').split(';')[0].trim(), n = a.body.length, old = rqStale(a.status, type, sent); let json = false;
  if (n <= RQ_PRETTY) try { JSON.parse(a.body); json = true; } catch (e) {}
  return { status: a.status, ms: a.ms, size: a.size, headers: a.headers, bin: a.bin, cut: a.cut, type, text: json ? rqPretty(a.body) : a.body, json, old, tone: old ? 'warn' : a.status >= 200 && a.status < 300 ? '' : 'err' };
}
function rqStale(status, type, sent) { return status === 401 || status === 403 || status >= 300 && status < 400 || /^text\/html$/i.test(type) && sent.some(h => /^(accept|content-type)$/i.test(h[0]) && /json/i.test(h[1])); }

// ---- a pasted cURL: a new request, first in the list; its login replaces that of the site ----
async function rqRead(text) {
  try { const q = await call('reqcurl', { text }); return rqAt(q.url, 'origin') ? { q } : { why: RQ_NOT }; } catch (e) { return { why: e.message === 'nocurl' ? RQ_NOT : ERR[e.message] || e.message }; }
}
function rqLogin(at, headers) {                                                             // whole, for all the requests of the site: nothing else of them changes; their refusals so far are of the login before
  const s = RQ.sites.find(s => s.origin === at); if (s) s.headers = headers; else RQ.sites.push({ origin: at, headers });
  for (const q of RQ.items) if (q.ans && rqAt(q.url, 'origin') === at) q.ans.old = false;
}
async function rqPaste(text, el) {
  const bad = $(el.id.replace('Curl', 'Bad')), { q, why } = await rqRead(text);
  if (why) { if (rqEl.hidden) return; el.value = text; RQ.raw = { text, line: el.value }; bad.innerHTML = `<div class="bad">${esc(why)}</div>`; rqLight(); return; }
  const at = rqAt(q.url, 'origin');
  if (q.login && q.login.length) rqLogin(at, q.login);
  const r = { id: rqId(), name: rqAt(q.url, 'pathname').split('/').filter(Boolean).pop() || rqAt(q.url, 'host'), method: q.method, url: q.url, body: rqPretty(q.body || ''), headers: q.own || [], insecure: !!q.insecure };
  RQ.items.unshift(r); RQ.cur = r.id; RQ.back = ''; rqKeep(); if (rqEl.hidden) return;
  rqDraw(); $('rqName').focus(); $('rqName').select();
}
for (const i of [0, 1]) { const el = $('rqCurl' + i);
  el.addEventListener('paste', e => { e.preventDefault(); const t = e.clipboardData.getData('text'); if (t.trim()) rqPaste(t, el); });
  el.addEventListener('keydown', e => { if (e.key === 'Enter' && !e.isComposing && el.value.trim()) rqPaste(RQ.raw && RQ.raw.line === el.value ? RQ.raw.text : el.value, el); });
  el.addEventListener('input', () => { RQ.raw = null; if ($('rqBad' + i).firstChild) { $('rqBad' + i).innerHTML = ''; rqLight(); } });
}
// «обновить вход»: of the pasted cURL only the login is taken
async function rqFresh(text) {
  const L = RQ.login, { q, why } = await rqRead(text); if (!L || RQ.login !== L) return;
  const at = rqAt(rqNow().url, 'origin'), its = q ? rqAt(q.url, 'origin') : '', part = rqAt(at, 'host') === rqAt(its, 'host') ? 'origin' : 'host';   // http and https of one host: the difference is said, too
  L.bad = why || (!at ? 'у запроса нет адреса: сначала впиши его' : its !== at ? `это другой сайт, ${rqAt(its, part)}. Нужен запрос с ${rqAt(at, part)}` : q.login && q.login.length ? '' : 'в этом cURL нет данных входа, возьми запрос после входа на сайт');
  if (L.bad) return rqDrawLogin();
  rqLogin(at, q.login); RQ.login = { at: $('rqLoginAns').firstChild ? 'ans' : 'req', done: true }; RQ.shown = -1; rqKeep(); rqDrawHeads(); rqDrawLogin(); $('rqWin').querySelector('.login.done').focus({ preventScroll: true });
}
$('rqWin').addEventListener('paste', e => { if (e.target.id !== 'rqCurl2') return; e.preventDefault(); const t = e.clipboardData.getData('text'); if (t.trim()) rqFresh(t); });
$('rqWin').addEventListener('keydown', e => { if (e.target.id === 'rqCurl2' && e.key === 'Enter' && !e.isComposing && e.target.value.trim()) rqFresh(e.target.value); });

// ---- the list ----
function rqAskOff() { RQ.ask = ''; const b = $('rqList').querySelector('.del.ask'); if (!b) return; b.classList.remove('ask'); b.innerHTML = RQ_X; b.setAttribute('aria-label', 'Удалить'); }   // in place: the rows stay, so a click or the focus on its way to another one is not lost
$('rqList').addEventListener('click', e => {
  const row = e.target.closest('.row'); if (!row) return; const i = +row.dataset.i, q = RQ.items[i], on = () => $('rqList').querySelector('.row.on .go');
  if (!e.target.closest('.del')) { rqAskOff(); if (q.id !== RQ.cur) { RQ.cur = q.id; RQ.back = ''; rqKeep(); rqDraw(); } on().focus({ preventScroll: true }); return; }
  if (RQ.ask !== q.id) { rqAskOff(); RQ.ask = q.id; const b = row.querySelector('.del'); b.classList.add('ask'); b.textContent = 'удалить?'; b.setAttribute('aria-label', 'Удалить?'); return; }
  RQ.items.splice(i, 1); for (const k of ['cur', 'back']) if (q.id === RQ[k]) RQ[k] = RQ.items.length ? RQ.items[Math.min(i, RQ.items.length - 1)].id : '';
  rqKeep(); rqDraw(); if (on()) on().focus({ preventScroll: true }); else rqFocus();
});
$('rqList').addEventListener('mouseout', e => { const b = RQ.ask && $('rqList').querySelector('.del.ask'); if (b && b.parentNode.contains(e.target) && !b.parentNode.contains(e.relatedTarget)) rqAskOff(); });
$('rqList').addEventListener('focusout', e => { if (RQ.ask && e.relatedTarget && e.target.classList.contains('ask')) rqAskOff(); });
$('rqAdd').addEventListener('click', () => rqAdding(true));

// ---- edits ----
$('rqName').addEventListener('input', e => { rqNow().name = e.target.value; rqDrawList(); rqKeep(); });
$('rqMethod').addEventListener('change', e => { rqNow().method = e.target.value; rqDrawList(); rqKeep(); });
$('rqUrl').addEventListener('input', e => { rqNow().url = e.target.value; RQ.shown = -1; rqDrawList(); rqDrawHeads(); rqKeep(); });   // another site: another group and another login
$('rqBody').addEventListener('input', e => { rqNow().body = e.target.value; if (e.target.value.length <= RQ_LONG) rqBadBody(); rqPaintBody(); rqKeep(); });
$('rqBody').addEventListener('change', rqBadBody);                                         // a long one: when the field is left
$('rqBody').addEventListener('scroll', rqSlide);
$('rqFold').addEventListener('click', () => { RQ.heads = !RQ.heads; RQ.shown = -1; rqDrawHeads(); });

// ---- the headers: a covered value opens by a click, an open one becomes a field; a value of the login is changed for the whole site ----
$('rqHeads').addEventListener('click', e => {
  const b = e.target.closest('button'); if (!b) return; const i = +b.dataset.i, edit = !b.classList.contains('hid') || RQ.shown === i; RQ.shown = edit ? -1 : i; rqDrawHeads();
  const n = $('rqHeads').querySelector(`[data-i="${i}"]`); if (!edit) return n.focus();
  RQ.edit = i; n.outerHTML = '<input id="rqHeadIn" type="text" spellcheck="false" autocomplete="off" aria-label="Значение заголовка, пустое — удалить">'; $('rqHeadIn').value = rqMerge(rqNow())[i][1]; $('rqHeadIn').focus();
});
function rqHeadDone(keep, focus) {                                                          // in place: a click on its way to another row is not lost
  const i = RQ.edit, el = $('rqHeadIn'); if (i < 0 || !el) return; const q = rqNow(), h = rqMerge(q)[i], v = el.value.trim(), dd = el.parentNode; RQ.edit = -1;
  if (keep && !v) { for (const o of [q, ...RQ.sites]) o.headers = o.headers.filter(x => x !== h); rqKeep(); rqDrawHeads(); return; }
  if (keep && v !== h[1]) { h[1] = v; rqKeep(); }
  dd.innerHTML = rqHeadCell(h, i); if (focus) dd.firstChild.focus();
}
function rqHeadAdd(text, focus) {                                                           // one line or several, «Имя: значение»; lines of HTTP/2 like «:path: /» are passed over
  const L = text.split(/\r?\n/).map(s => s.trim()).filter(s => s && s[0] !== ':'); if (!L.length) return;
  const H = L.map(l => /^([\w!#$%&'*+.^`|~-]+):\s*(.+)$/.exec(l)), el = $('rqNewHead'), q = rqNow();
  if (H.includes(null)) { if (!el.nextSibling) el.insertAdjacentHTML('afterend', '<div class="bad">нужно так: «Имя: значение»</div>'); return; }
  for (const [, n, v] of H) { const h = q.headers.find(h => h[0].toLowerCase() === n.toLowerCase()); if (h) h[1] = v; else q.headers.push([n, v]); }
  rqKeep(); RQ.shown = -1; rqDrawHeads(); if (focus) $('rqNewHead').focus();
}
$('rqHeads').addEventListener('focusout', e => {
  if (document.activeElement === e.target) return;                                          // the browser window lost the focus, not the field: a value is being copied elsewhere
  if (e.target.id === 'rqHeadIn') rqHeadDone(true); else if (e.target.id === 'rqNewHead') rqHeadAdd(e.target.value);
});
$('rqHeads').addEventListener('keydown', e => { if (e.key !== 'Enter' || e.isComposing) return; if (e.target.id === 'rqHeadIn') { e.preventDefault(); rqHeadDone(true, true); } else if (e.target.id === 'rqNewHead') rqHeadAdd(e.target.value, true); });
$('rqHeads').addEventListener('input', e => { if (e.target.id === 'rqNewHead' && e.target.nextSibling) e.target.nextSibling.remove(); });
$('rqHeads').addEventListener('paste', e => { const t = e.clipboardData.getData('text'); if (e.target.id === 'rqNewHead' && /\n/.test(t.trim())) { e.preventDefault(); rqHeadAdd(t, true); } });

// ---- the buttons of sending, of the login and of the answer ----
$('rqGo').addEventListener('click', e => { if (e.detail > 1) return; if (RQ.sending) { rqStop(); rqHalt(true); } else rqSend(); });   // the second click of a double one neither stops nor sends again
$('rqGo').addEventListener('keydown', e => { if (e.repeat) e.preventDefault(); });
$('rqRelog').addEventListener('click', () => { RQ.login = RQ.login && RQ.login.open ? null : { at: 'req', open: true }; rqDrawLogin(); });
$('rqAns').addEventListener('click', e => {
  if (e.target.closest('.tree')) return void rqTreeClick(e, rqNow().ans.text);
  const b = e.target.closest('button'); if (!b) return;
  if (b.id === 'rqRelogBig') { RQ.login = { at: 'ans', open: true }; rqDrawLogin(); }
  else if (b.id === 'rqAnsFold') { RQ.ansHeads = !RQ.ansHeads; RQ.ansShown = -1; rqDrawAnsHeads(); }
  else if (b.dataset.i) { const i = +b.dataset.i; RQ.ansShown = RQ.ansShown === i ? -1 : i; rqDrawAnsHeads(); $('rqAnsHeads').querySelector(`[data-i="${i}"]`).focus(); }
  else if (b.id === 'rqCopy') navigator.clipboard.writeText(rqNow().ans.text).then(() => { b.textContent = 'скопировано'; }, () => { b.textContent = 'не вышло'; });
});
for (const t of ['mouseout', 'focusout']) $('rqAns').addEventListener(t, e => { if (e.target.id === 'rqCopy') e.target.textContent = 'копировать'; });   // no timer: back when the mouse or the focus goes
$('rqBtn').addEventListener('click', rqOpen); $('rqClose').addEventListener('click', rqClose);
