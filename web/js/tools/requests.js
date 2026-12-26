'use strict';
// ---- the window of requests (#rq): a layer over the editor. On the left the saved requests by site, in the middle the request, on the right its answer ----
// The list and the logins of the sites (cookies, tokens) are kept in ~/.beacon/requests.json (reqs.go) and in this page's memory, nowhere else: this file
// writes nothing to localStorage, the settings or the console. Read once, at the first opening; saved 400 ms after the last edit and at closing. Both by
// keptCall (tasks.js): over SSH POST /reqs to the local beacon ssh process, so the kept values never go to the far machine.
// A pasted cURL is taken apart by the server (reqcurl). Its login (all headers but Accept and Content-Type) belongs to the site: the newest one
// serves all the requests of that origin. The window never goes to a site by itself. Closed: no timers, no listeners but those on its own elements.
const rqEl = $('rq'), RQ_SECRET = /cookie|session|token|csrf|xsrf|auth|secret|api-?key/i, RQ_NOT = 'это не похоже на cURL: он начинается со слова curl и содержит адрес';
const RQ_X = '<svg viewBox="0 0 12 12"><path d="M1 1l10 10M11 1L1 11"/></svg>';
// items: { id, name, method, url, body, headers (its own), insecure }; sites: { origin, headers }; cur: the id of the one shown; ask: the id of the row that
// asks «удалить?»; heads: the headers are unfolded; shown: the number of the one covered value that is open, -1 none; raw: a paste that failed, as it was
// (the field shows it in one line); dirty: an edit not saved yet; saving: a save is on its way, one at a time
const RQ = { loaded: false, opening: false, items: [], sites: [], cur: '', ask: '', heads: false, shown: -1, raw: null, dirty: false, saving: false, t: 0 };
const rqNow = () => RQ.items.find(r => r.id === RQ.cur) || null;
function rqAt(u, part) { try { const a = new URL(u); return /^https?:$/.test(a.protocol) ? a[part] : ''; } catch (e) { return ''; } }
const rqId = () => Date.now().toString(36) + Math.random().toString(36).slice(2, 6);
const rqSigns = n => n % 10 === 1 && n % 100 !== 11 ? 'знак' : n % 10 > 1 && n % 10 < 5 && (n % 100 < 11 || n % 100 > 14) ? 'знака' : 'знаков';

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
  const r = await keptCall('/reqs', 'reqs'), o = (Array.isArray(r.items) && r.items[0]) || {}, str = v => typeof v === 'string' ? v : '';
  const pairs = l => (Array.isArray(l) ? l : []).filter(h => Array.isArray(h) && h[0] && typeof h[0] === 'string').map(h => [h[0], str(h[1])]);
  RQ.sites = (Array.isArray(o.sites) ? o.sites : []).filter(s => s && s.origin).map(s => ({ origin: s.origin, headers: pairs(s.headers) }));
  RQ.items = (Array.isArray(o.items) ? o.items : []).filter(q => q && q.id).map(q => ({ id: String(q.id), name: str(q.name), method: str(q.method) || 'GET', url: str(q.url), body: str(q.body), headers: pairs(q.headers), insecure: !!q.insecure }));
  RQ.cur = RQ.items.some(q => q.id === o.last) ? o.last : RQ.items.length ? RQ.items[0].id : ''; RQ.loaded = true;
}
function rqKeep() { RQ.dirty = true; clearTimeout(RQ.t); RQ.t = setTimeout(rqFlush, 400); }
async function rqFlush() {
  clearTimeout(RQ.t); if (!RQ.dirty || RQ.saving) return;
  RQ.dirty = false; RQ.saving = true; let ok = true;
  const live = new Set(RQ.items.map(q => rqAt(q.url, 'origin')));                           // a site with no requests is not written: no login of a deleted site stays on the disk. In memory it stays, or typing in the address would lose it
  const items = RQ.items.map(q => ({ id: q.id, name: q.name, method: q.method, url: q.url, body: q.body, headers: q.headers, insecure: q.insecure }));
  try { await keptCall('/reqs', 'reqssave', { items: [{ v: 1, sites: RQ.sites.filter(s => live.has(s.origin)), items, last: RQ.cur }] }); }
  catch (e) { ok = false; RQ.dirty = true; flash('запросы не сохранены: ' + (ERR[e.message] || e.message), true); }   // goes again with the next edit, closing or opening
  RQ.saving = false; if (ok && RQ.dirty) rqFlush();
}

// ---- drawing ----
// the headers a request goes with: its own, then the login of its site; of two with one name its own stays
function rqMerge(q) {
  const own = new Set(q.headers.map(h => h[0].toLowerCase())), at = rqAt(q.url, 'origin'), s = RQ.sites.find(s => s.origin === at);
  return q.headers.concat(s ? s.headers.filter(h => !own.has(h[0].toLowerCase())) : []);
}
function rqDrawList() {
  const G = new Map(); RQ.items.forEach((q, i) => { const at = rqAt(q.url, 'origin'); if (!G.has(at)) G.set(at, []); G.get(at).push(i); });
  $('rqList').innerHTML = [...G].map(([at, is]) => { const h = esc(at ? rqAt(at, 'host') : 'без адреса'); return `<h2 title="${h}">${h}</h2>` + is.map(i => {
    const q = RQ.items[i], n = esc(q.name || 'без названия'), on = q.id === RQ.cur, ask = q.id === RQ.ask;
    return `<div class="row${on ? ' on' : ''}" data-i="${i}"><button class="go" type="button" title="${n}"${on ? ' aria-current="true"' : ''}><b>${esc(q.method === 'DELETE' ? 'DEL' : q.method)}</b><span>${n}</span></button><button class="del${ask ? ' ask' : ''}" type="button" aria-label="${ask ? 'Удалить?' : 'Удалить ' + n}">${ask ? 'удалить?' : RQ_X}</button></div>`;
  }).join(''); }).join('');
}
function rqDrawReq() {                                                                      // the fields whole: only when another request is shown
  const q = rqNow(); $('rqZero').hidden = !!q; $('rqReq').hidden = $('rqAns').hidden = !q; if (!q) return;
  const m = $('rqMethod'); for (const o of [...m.options]) if (o.dataset.x) o.remove();
  if (![...m.options].some(o => o.value === q.method)) { const o = new Option(q.method); o.dataset.x = 1; m.add(o); }   // HEAD, OPTIONS: only for the request that has it
  $('rqName').value = q.name; m.value = q.method; $('rqUrl').value = q.url; $('rqBody').value = q.body; $('rqBody').scrollTop = $('rqBody').scrollLeft = 0; rqPaintBody(); rqDrawHeads();
}
function rqPaintBody() { const s = $('rqBody').value; if (s.length > 100e3) $('rqPaint').textContent = s + '\n'; else $('rqPaint').innerHTML = rqColor(s) + '\n'; rqSlide(); }
function rqSlide() { $('rqPaint').style.transform = `translate(${-$('rqBody').scrollLeft}px,${-$('rqBody').scrollTop}px)`; }
function rqDrawHeads() {
  const q = rqNow(); if (!q) return; const H = rqMerge(q), f = $('rqFold'); f.textContent = `заголовки · ${H.length}`; f.setAttribute('aria-expanded', RQ.heads); $('rqHeads').hidden = !RQ.heads;
  $('rqHeads').innerHTML = !RQ.heads ? '' : H.map(([n, v], i) => { const open = RQ.shown === i;
    return `<dt>${esc(n)}</dt><dd>${RQ_SECRET.test(n) || v.length > 40 ? `<button type="button" data-i="${i}" class="${open ? 'open' : ''}" aria-expanded="${open}">${open ? esc(v) : `•••••• ${v.length} ${rqSigns(v.length)}`}</button>` : `<span title="${esc(v)}">${esc(v)}</span>`}</dd>`; }).join('');
}
function rqDrawAns() { $('rqAnsIn').innerHTML = '<div class="none">ответа пока нет</div>'; }
function rqClear() { RQ.raw = null; for (const i of [0, 1]) { $('rqCurl' + i).value = ''; $('rqBad' + i).innerHTML = ''; } }   // a cURL that was not understood goes from the screen too
function rqDraw() { RQ.ask = ''; RQ.shown = -1; rqClear(); rqDrawList(); rqDrawReq(); rqDrawAns(); const on = $('rqList').querySelector('.row.on'); if (on) on.scrollIntoView({ block: 'nearest' }); }

// ---- opening and closing ----
async function rqOpen() {
  if (toolStop() || RQ.opening) return;
  if (!rqEl.hidden) return rqFocus();
  if (!RQ.loaded) {                                                                         // a list that was not read is not shown: an edit of the empty one would be saved over it
    RQ.opening = true;
    try { await rqLoad(); } catch (e) { return flash('список запросов не прочитан: ' + (ERR[e.message] || e.message), true); } finally { RQ.opening = false; }
  }
  rqEl.hidden = false; rqDraw(); rqFocus(); rqFlush();
}
function rqFocus() { $(rqNow() ? 'rqBody' : 'rqCurl0').focus({ preventScroll: true }); }
function rqClose() {
  if (rqEl.hidden) return;
  rqEl.hidden = true; RQ.ask = ''; RQ.shown = -1; rqClear(); rqDrawHeads(); rqFlush();
  if (cur) ta.focus({ preventScroll: true }); else if (document.activeElement) document.activeElement.blur();
}

// ---- a pasted cURL: a new request, first in the list; its login replaces that of the site ----
async function rqPaste(text, el) {
  const bad = $(el.id.replace('Curl', 'Bad')); let q, why = '';
  try { q = await call('reqcurl', { text }); if (!rqAt(q.url, 'origin')) why = RQ_NOT; } catch (e) { why = e.message === 'nocurl' ? RQ_NOT : ERR[e.message] || e.message; }
  if (why) { if (rqEl.hidden) return; el.value = text; RQ.raw = { text, line: el.value }; bad.innerHTML = `<div class="bad">${esc(why)}</div>`; return; }
  const at = rqAt(q.url, 'origin');
  if (q.login && q.login.length) { const s = RQ.sites.find(s => s.origin === at); if (s) s.headers = q.login; else RQ.sites.push({ origin: at, headers: q.login }); }
  const r = { id: rqId(), name: rqAt(q.url, 'pathname').split('/').filter(Boolean).pop() || rqAt(q.url, 'host'), method: q.method, url: q.url, body: rqPretty(q.body || ''), headers: q.own || [], insecure: !!q.insecure };
  RQ.items.unshift(r); RQ.cur = r.id; rqKeep(); if (rqEl.hidden) return;
  rqDraw(); $('rqName').focus(); $('rqName').select();
}
for (const i of [0, 1]) { const el = $('rqCurl' + i);
  el.addEventListener('paste', e => { e.preventDefault(); const t = e.clipboardData.getData('text'); if (t.trim()) rqPaste(t, el); });
  el.addEventListener('keydown', e => { if (e.key === 'Enter' && !e.isComposing && el.value.trim()) rqPaste(RQ.raw && RQ.raw.line === el.value ? RQ.raw.text : el.value, el); });
  el.addEventListener('input', () => { RQ.raw = null; $('rqBad' + i).innerHTML = ''; });
}

// ---- the list ----
function rqAskOff() { RQ.ask = ''; const b = $('rqList').querySelector('.del.ask'); if (!b) return; b.classList.remove('ask'); b.innerHTML = RQ_X; b.setAttribute('aria-label', 'Удалить'); }   // in place: the rows stay, so a click or the focus on its way to another one is not lost
$('rqList').addEventListener('click', e => {
  const row = e.target.closest('.row'); if (!row) return; const i = +row.dataset.i, q = RQ.items[i], on = () => $('rqList').querySelector('.row.on .go');
  if (!e.target.closest('.del')) { rqAskOff(); if (q.id !== RQ.cur) { RQ.cur = q.id; rqKeep(); rqDraw(); } on().focus({ preventScroll: true }); return; }
  if (RQ.ask !== q.id) { rqAskOff(); RQ.ask = q.id; const b = row.querySelector('.del'); b.classList.add('ask'); b.textContent = 'удалить?'; b.setAttribute('aria-label', 'Удалить?'); return; }
  RQ.items.splice(i, 1); if (q.id === RQ.cur) RQ.cur = RQ.items.length ? RQ.items[Math.min(i, RQ.items.length - 1)].id : '';
  rqKeep(); rqDraw(); if (on()) on().focus({ preventScroll: true }); else rqFocus();
});
$('rqList').addEventListener('mouseout', e => { const b = RQ.ask && $('rqList').querySelector('.del.ask'); if (b && b.parentNode.contains(e.target) && !b.parentNode.contains(e.relatedTarget)) rqAskOff(); });
$('rqList').addEventListener('focusout', e => { if (RQ.ask && e.relatedTarget && e.target.classList.contains('ask')) rqAskOff(); });
$('rqAdd').addEventListener('click', () => { const q = { id: rqId(), name: '', method: 'GET', url: '', body: '', headers: [], insecure: false }; RQ.items.push(q); RQ.cur = q.id; rqKeep(); rqDraw(); $('rqUrl').focus(); });

// ---- edits ----
$('rqName').addEventListener('input', e => { rqNow().name = e.target.value; rqDrawList(); rqKeep(); });
$('rqMethod').addEventListener('change', e => { rqNow().method = e.target.value; rqDrawList(); rqKeep(); });
$('rqUrl').addEventListener('input', e => { rqNow().url = e.target.value; RQ.shown = -1; rqDrawList(); rqDrawHeads(); rqKeep(); });   // another site: another group and another login
$('rqBody').addEventListener('input', e => { rqNow().body = e.target.value; rqPaintBody(); rqKeep(); });
$('rqBody').addEventListener('scroll', rqSlide);
$('rqFold').addEventListener('click', () => { RQ.heads = !RQ.heads; RQ.shown = -1; rqDrawHeads(); });
$('rqHeads').addEventListener('click', e => { const b = e.target.closest('button'); if (!b) return; const i = +b.dataset.i; RQ.shown = RQ.shown === i ? -1 : i; rqDrawHeads(); $('rqHeads').querySelector(`[data-i="${i}"]`).focus(); });
$('rqClose').addEventListener('click', rqClose);
