'use strict';
// ---- coins and meetings: the strip at the bottom ----
const COIN_EVERY = 5 * 60e3, DIG = '0123456789', COIN_MAX = 10;
const coinList = l => (Array.isArray(l) ? l : ['BTC', 'AT', 'STRK', 'RIVER']).filter(t => typeof t === 'string' && /^[A-Z0-9]{1,10}$/.test(t)).slice(0, COIN_MAX);
let coins = coinList(lsGet('beacon-coins', null)); const coinsAz = () => [...coins].sort();   // coins: kept in the order of adding; coinsAz: the order they are shown in, everywhere
// one coin added or removed in the list of the file (store.js): a page left open for long does not put its old list over the coins of another address
async function coinEdit(t, on) {
  if (!pf.dirty.has('beacon-coins')) try { const l = JSON.parse((await keptCall('/prefs', 'prefs')).items[0]['beacon-coins']); if (Array.isArray(l)) coins = coinList(l); } catch (e) {}
  coins = coins.filter(x => x !== t); if (on) coins = [...coins, t].slice(0, COIN_MAX);
  lsSet('beacon-coins', coins); paintCoins(); if (coins.some(x => !quotes.get(x))) updateCoins();
}
const quotes = new Map();                                                                  // ticker -> { v, pct, i, src, at, bad }; at: the last success (0: none), bad: «не работает» is shown
const bn = j => ({ v: +j.lastPrice, pct: +j.priceChangePercent }), bb = j => { const o = j.result && j.result.list && j.result.list[0]; return o ? { v: +o.lastPrice, pct: +o.price24hPcnt * 100 } : {}; };
const bnK = j => j.map(k => +k[4]), bbK = j => j.result.list.map(k => +k[4]).reverse();      // hourly closes, oldest first
const SRC = [                                                                              // public market data, no key; tried in this order. Each: name, price and day change, the last 24 hours
  ['Binance', t => `https://data-api.binance.vision/api/v3/ticker/24hr?symbol=${t}USDT`, bn, t => `https://data-api.binance.vision/api/v3/klines?symbol=${t}USDT&interval=1h&limit=24`, bnK],
  ['Binance', t => `https://api.binance.com/api/v3/ticker/24hr?symbol=${t}USDT`, bn, t => `https://api.binance.com/api/v3/klines?symbol=${t}USDT&interval=1h&limit=24`, bnK],
  ['Binance Futures', t => `https://fapi.binance.com/fapi/v1/ticker/24hr?symbol=${t}USDT`, bn, t => `https://fapi.binance.com/fapi/v1/klines?symbol=${t}USDT&interval=1h&limit=24`, bnK],
  ['Bybit', t => `https://api.bybit.com/v5/market/tickers?category=spot&symbol=${t}USDT`, bb, t => `https://api.bybit.com/v5/market/kline?category=spot&symbol=${t}USDT&interval=60&limit=24`, bbK],
  ['Bybit Futures', t => `https://api.bybit.com/v5/market/tickers?category=linear&symbol=${t}USDT`, bb, t => `https://api.bybit.com/v5/market/kline?category=linear&symbol=${t}USDT&interval=60&limit=24`, bbK]];
// a failed attempt this long after the last success is shown as «не работает»: the second in a row, two periods (a minute less: the success came a moment after its tick)
const netStale = (at, every) => Date.now() - at > 2 * every - 60e3;
const netOpt = () => ({ cache: 'no-store', signal: AbortSignal.timeout ? AbortSignal.timeout(8000) : undefined });
async function quote(t) {
  const q0 = quotes.get(t), first = q0 ? q0.i : 0;
  for (let k = 0; k < SRC.length; k++) {
    const i = (first + k) % SRC.length;
    try {
      const r = await fetch(SRC[i][1](t), netOpt()); if (!r.ok) continue;
      const o = SRC[i][2](await r.json()); if (!(o.v > 0 && isFinite(o.v))) continue;
      const q = { v: o.v, pct: isFinite(o.pct) ? o.pct : null, i, src: SRC[i][0], at: Date.now(), line: q0 && q0.i === i ? q0.line : null, lineAt: q0 && q0.i === i ? q0.lineAt : 0 };
      return q;
    } catch (e) {}
  }
  return null;
}
// the last 24 hours of the coins, for their lines in the window of «камин» (kamin/pop.js): asked only from there, of the exchange that gave the rate and of no other, once an hour, after a refusal not before five minutes.
// fresh: only the coins not asked about yet (a rate has come, a coin is added). Kept with the rate (quote): line, null if there is none; lineAt, the time it was asked
function coinLines(fresh) {
  for (const t of coins) {
    const q = quotes.get(t); if (!q || q.bad || (fresh ? q.lineAt : Date.now() - (q.lineAt || 0) < (q.line ? 60 * 60e3 : COIN_EVERY))) continue;
    const i = q.i; q.lineAt = Date.now();
    fetch(SRC[i][3](t), netOpt()).then(r => { if (!r.ok) throw 0; return r.json(); }).then(j => SRC[i][4](j).filter(v => v > 0 && isFinite(v))).catch(() => [])
      .then(l => { const n = quotes.get(t); if (!n || n.i !== i) return; n.line = l.length > 1 ? l : null; if (!wp.hidden) coinRows(); });
  }
}
function fmtPrice(v) { const dec = v >= 1000 ? 0 : v >= 1 ? 2 : v >= 0.01 ? 4 : 6, p = v.toFixed(dec).split('.'); return p[0].replace(/\B(?=(\d{3})+(?!\d))/g, ' ') + (p[1] ? ',' + p[1] : ''); }
const fmtPct = p => (p > 0 ? '+' : p < 0 ? '−' : '') + Math.abs(p).toFixed(1).replace('.', ',') + '%';
// positions: the price of entry and the sum put in, both in $, typed in the window of a coin (posOpen). Personal: kept only in ~/.beacon/coins.json (coins.go; over SSH
// behind POST /coins, keptCall in tasks.js), never in the browser. posSync reads the file, puts the changes made here in and saves: at every connection (net.js enter),
// when the window opens and after a change; a failed save goes again with the next of these. Counted only when a rate or a position has changed
const ps = { at: new Map(), mine: new Map(), loaded: false, busy: false, again: false, err: false };   // at: ticker -> { t, in, sum } of the file; mine: changes it has not taken yet (null: emptied); loaded: the file has answered, a position can be opened
const TOTAL = 'ИТОГО', posNumOk = n => n === undefined || typeof n === 'number' && n > 0 && isFinite(n), posOk = o => o && typeof o.t === 'string' && posNumOk(o.in) && posNumOk(o.sum);
async function posSync() {
  if (ps.busy) { ps.again = true; return; }
  ps.busy = true; ps.again = false; const mine = new Map(ps.mine);
  try {
    let list = (await keptCall('/coins', 'coins')).items;
    if (mine.size) {
      list = list.filter(o => !mine.has(o.t)).concat([...mine.values()].filter(Boolean)); await keptCall('/coins', 'coinssave', { items: list });
      for (const [t, o] of mine) if (ps.mine.get(t) === o) ps.mine.delete(t);
    }
    ps.at = new Map(list.filter(posOk).map(o => [o.t, o])); ps.loaded = true; ps.err = false;
  } catch (e) { ps.err = ps.mine.size > 0; }
  ps.busy = false; posShow(); if (ps.again) posSync();
}
const posOf = t => (ps.mine.has(t) ? ps.mine.get(t) : ps.at.get(t)) || {};
// a position of coin t: what was put in, what it is worth now, the gain in $; null: no position; now is null while there is no rate
function posCalc(t) {
  const p = posOf(t), q = quotes.get(t); if (!p.in || !p.sum) return null;
  return posGain(p.sum, q && !q.bad ? p.sum * q.v / p.in : null);
}
const posGain = (sum, now) => ({ sum, now, gain: now === null ? null : now - sum });
// all the positions of the coins in the list; no: the coins without a rate, with any of them nothing is summed up but the money put in
function posTotal() {
  const l = coinsAz().map(t => [t, posCalc(t)]).filter(o => o[1]), no = l.filter(o => o[1].now === null).map(o => o[0]), add = k => l.reduce((n, o) => n + o[1][k], 0);
  return { n: l.length, no, ...posGain(add('sum'), no.length ? null : add('now')) };
}
// the gain or the loss in whole dollars: ['up' | 'dn', '+' | '−' | '', '12 480']; null: nothing to show
const gainOf = p => { if (!p || p.gain === null) return null; const n = Math.round(p.gain); return [n < 0 ? 'dn' : 'up', n > 0 ? '+' : n < 0 ? '−' : '', String(Math.abs(n)).replace(/\B(?=(\d{3})+$)/g, ' ')]; };
// it stands by the big name, in the same metal with a bar of its own (strip.css .cg); drawn again only when the whole number has changed
function gainPaint(el, p) {
  const g = gainOf(p), key = g ? g.join('') : ''; let box = el.querySelector('.cg'); if ((box ? box.dataset.n : '') === key) return key;
  if (!g) { box.remove(); return key; }
  if (!box) { box = document.createElement('div'); box.setAttribute('aria-hidden', 'true'); el.querySelector('.cb').after(box); }
  const d = g[2].replace(/ /g, '').length, name = parseFloat(getComputedStyle(el.querySelector('.cb')).fontSize);
  box.className = 'cb cg ' + g[0]; box.dataset.n = key; box.style.fontSize = Math.round(Math.min(33.5, 157.5 / d)) + 'px'; box.style.setProperty('--name', name + 'px');
  box.innerHTML = [g[1], ...g[2].split(/(?=\d)/)].filter(Boolean).map((c, i, l) => `<span${/ $/.test(l[i - 1] || '') ? ' class="th"' : ''}>${c.trim()}</span>`).join('') + '<span class="us">$</span><i class="bar"></i>';
  return key;
}
const posTurn = () => ps.loaded && posTotal().n > 1;                                       // «ИТОГО» takes its turn after the coins
function posShow() {                                                                       // a position has changed: the strip and the open window
  if (posTurn() !== !!$('coins').querySelector(`[data-t="${TOTAL}"]`)) paintCoins(); else { for (const t of coins) paintCoin(t, false); paintTotal(false); }
  if (!wp.hidden) coinRows();
}
const COIN_NAMES = { BTC: 'Bitcoin', ETH: 'Ethereum', SOL: 'Solana', TON: 'Toncoin', BNB: 'BNB', XRP: 'XRP', DOGE: 'Dogecoin', ADA: 'Cardano', TRX: 'TRON', AVAX: 'Avalanche', LINK: 'Chainlink', LTC: 'Litecoin', SUI: 'Sui', STRK: 'Starknet' };
// the next coin has its moment, waited for only while the strip can be seen (not in a hidden tab, not under the git screen): back in view, a moment that has passed is now
const COIN_TURN = 5600, coinTurn = alarm(coinNext); let coinI = 0, coinAt = 0;
function coinRun() { coinTurn(coins.length > 1 && !document.hidden && !gitOpen && !lhOn && !slabOn && !document.documentElement.classList.contains('km-ga') && !(SC().kamin && hero.classList.contains('term-on')) ? coinAt : 0); emit('covers'); }   // km-ga: the gauges of «камин» stand for the row (kamin/gauge.js); 'covers': what hides the row or the gauges may have changed; the minute of the gauges goes by it
document.addEventListener('visibilitychange', coinRun); new ResizeObserver(coinRun).observe($('gitView'));
function paintCoins() {                                                                    // one slide per coin; they take turns
  const box = $('coins');
  box.innerHTML = coins.length ? (posTurn() ? [...coinsAz(), TOTAL] : coinsAz()).map(t => `<div class="cs" data-t="${t}"><div class="cb" aria-hidden="true"${t.length > 3 ? ` style="font-size:${Math.round(100 * 3.15 / t.length)}px"` : ''}>${[...t].map(c => `<span>${c}</span>`).join('')}<i class="bar"></i></div><div class="cr"><span class="cnm"><i></i>${t === TOTAL ? 'позиции' : COIN_NAMES[t] || t + ' / USDT'}</span><span class="cp"><small>$</small><span class="v">—</span><em></em></span></div></div>`).join('') : '<button type="button" class="add">+ монеты</button>';
  for (const t of coins) paintCoin(t, false); paintTotal(false);
  coinI = Math.min(coinI, Math.max(0, box.children.length - 1)); const sl = box.children[coinI];
  requestAnimationFrame(() => requestAnimationFrame(() => { if (sl && sl === box.children[coinI] && sl.classList.contains('cs')) sl.classList.add('is-on'); }));   // a page loaded in a hidden tab: its first frame may come after the next coin's turn
  coinAt = Date.now() + COIN_TURN; coinRun(); emit('coins');
}
function coinNext() {
  const sl = $('coins').querySelectorAll('.cs'); if (sl.length < 2) return;
  const prev = sl[coinI % sl.length]; prev.classList.remove('is-on'); prev.classList.add('is-out'); setTimeout(() => prev.classList.remove('is-out'), 800);
  coinI = (coinI + 1) % sl.length; sl[coinI].classList.add('is-on'); coinAt = Date.now() + COIN_TURN; coinRun();
}
function paintCoin(t, fx) {
  if (t === coinsAz()[0]) emit('coins');
  const el = $('coins').querySelector(`.cs[data-t="${t}"]`), q = quotes.get(t); if (!el || !q) return; gainPaint(el, posCalc(t));
  const v = el.querySelector('.v'), em = el.querySelector('em'), txt = q.bad ? '' : fmtPrice(q.v), same = v.textContent === txt;
  el.classList.toggle('bad', !!q.bad); if (q.bad) { v.textContent = 'не работает'; em.textContent = ''; el.classList.remove('live'); el.title = `${t}/USDT · цена не обновляется · нажмите, чтобы изменить список`; return; }
  v.textContent = txt; if (fx && !same && el.classList.contains('is-on')) tmFx(v, txt, DIG);
  em.textContent = q.pct == null ? '' : fmtPct(q.pct); em.className = q.pct > 0 ? 'up' : q.pct < 0 ? 'dn' : ''; el.classList.add('live');
  el.title = `${t}/USDT · ${q.src} · ${new Date(q.at).toLocaleTimeString('ru', { hour: '2-digit', minute: '2-digit' })} · процент за сутки · нажмите, чтобы изменить список`;
}
function paintTotal(fx) {                                                                  // the gain or the loss of all the positions, by the name and in the place of a price
  const el = $('coins').querySelector(`.cs[data-t="${TOTAL}"]`); if (!el) return;
  const p = posTotal(), g = gainOf(p), bad = p.no.some(t => (quotes.get(t) || {}).bad), v = el.querySelector('.v'), txt = g ? g[2] : bad ? 'не работает' : '—', same = v.textContent === txt; gainPaint(el, p);
  el.classList.toggle('bad', bad); el.classList.toggle('live', !!g); v.textContent = txt; el.querySelector('small').textContent = (g ? g[1] : '') + '$'; if (fx && g && !same && el.classList.contains('is-on')) tmFx(v, txt, DIG);
  el.title = `прибыль или убыток по всем позициям${g ? '' : ' · нет цены: ' + p.no.join(', ')} · нажмите, чтобы изменить список`;
}
let coinsBusy = false;
async function updateCoins() {
  if (coinsBusy || document.hidden) return; coinsBusy = true;
  await Promise.all(coins.map(async t => { const q0 = quotes.get(t), q = await quote(t) || (netStale(q0 ? q0.at : 0, COIN_EVERY) ? { i: 0, at: 0, ...q0, bad: true } : null); if (q) { quotes.set(t, q); paintCoin(t, true); if ($('wPop').dataset.m === 'coin' && !$('wPop').hidden) coinRows(); } })); paintTotal(true);
  coinsBusy = false;
}
setInterval(updateCoins, COIN_EVERY);
document.addEventListener('visibilitychange', () => { if (!document.hidden && coins.some(t => !quotes.get(t) || Date.now() - quotes.get(t).at > COIN_EVERY)) updateCoins(); });

// meetings: only for today; nothing but a time is ever shown outside the list. One list for the machine beacon was
// started on, the same for every project and port, kept in ~/.beacon/meets.json (meets.go), never in the browser; over SSH the far server keeps
// none and the page asks the local beacon ssh process at its own address (POST /meets, keptCall in tasks.js). Read when the tab enters its
// folder (net.js enter: every connection, meetSync) and when the window gets the focus back (another project's tab may have changed it); every
// change sends the whole list (meetssave), one save at a time, the newest list wins; a failed save keeps the list as typed, says «не сохранено»
// in the window and goes again with the next change or connection. A list from before in localStorage `beacon-meets` is sent once, when the
// server has no file yet; after the server took it localStorage is not read (the key stays).
const dayKey = () => { const d = new Date(); return d.getFullYear() + '-' + (d.getMonth() + 1) + '-' + d.getDate(); };
let meets = [], meetKey = 0;                                                               // meetKey: the minute the call was last made in, 0: no call
const mt = { loaded: false, seq: 0, dirty: false, saving: false, err: false };
// loaded: the list came from the server; seq: the last load asked, an older answer is dropped; dirty: a change not yet taken by the server;
// saving: a save is on its way; err: the last save failed
const meetOk = m => m && typeof m === 'object' && /^\d\d:\d\d$/.test(m.at) && typeof m.title === 'string';
const meetFresh = list => list.filter(m => meetOk(m) && m.day === dayKey());                   // yesterday's are gone, and the weekday ones (`wd`) of the versions before
function meetSync() { if (!mt.loaded) meetLoad(); else meetFlush(); }
// the list from the server; before the first answer, meetings added here and a list from before (when the server has no file) are added to it
function meetLoad() {
  const my = ++mt.seq;
  return keptCall('/meets', 'meets').then(r => {
    if (my !== mt.seq || mt.loaded && (mt.dirty || mt.saving)) return;                   // a newer load or a change on its way: not this list
    let list = Array.isArray(r.items) ? r.items.filter(meetOk) : [], more = list.some(m => m.wd);   // weekday ones leave the file too
    if (!mt.loaded) {
      const was = r.has ? null : lsGet('beacon-meets', null);
      if (Array.isArray(was) && was.some(meetOk)) { list = list.concat(was.filter(meetOk)); more = true; }
      if (meets.length) { list = list.concat(meets); more = true; }
    }
    meets = meetFresh(list); mt.loaded = true; meetTick();
    if (more) meetSave(); else meetTell();
  }).catch(() => {});                                                                          // stays as it is: the next connection asks again
}
function meetSave() { mt.dirty = true; meetTell(); meetFlush(); }
// the other tabs of this address have no connection (the server works with one tab): they get the list from the one that has it
const meetTabs = window.BroadcastChannel ? new BroadcastChannel('beacon-meets') : null;
function meetTell() { if (meetTabs) meetTabs.postMessage(meets); }
if (meetTabs) meetTabs.onmessage = e => { if (mt.loaded && !mt.dirty && !mt.saving) { meets = meetFresh(e.data); meetTick(); } };
// sends the whole list, one save at a time; nothing before the list is loaded: it would wipe the stored one
function meetFlush() {
  if (!mt.loaded || !mt.dirty || mt.saving) return;
  mt.saving = true; mt.dirty = false; mt.seq++;
  keptCall('/meets', 'meetssave', { items: meets }).then(() => { mt.err = false; })
    .catch(() => { mt.dirty = mt.err = true; })
    .finally(() => { mt.saving = false; if (wp.dataset.m === 'meet' && !wp.hidden) wPaint(true); if (!mt.err) meetFlush(); });
}
addEventListener('focus', () => { if (mt.loaded && !mt.dirty && !mt.saving) meetLoad(); });
function meetToday() {
  const d = new Date(), now = d.getHours() * 60 + d.getMinutes();
  return meets.map((m, i) => ({ m, i })).filter(o => o.m.day === dayKey()).sort((a, b) => a.m.at < b.m.at ? -1 : a.m.at > b.m.at ? 1 : 0)
    .map(o => { const st = +o.m.at.slice(0, 2) * 60 + +o.m.at.slice(3); return { ...o, in: st - now, state: now >= st + 30 ? 'done' : now >= st ? 'now' : 'next' }; });
}
// the call: from 5 minutes before the start, every minute, until the meeting is removed from the list (or the day ends); «встреча сейчас» for 10 minutes
function meetTick() {
  const list = meetToday(), ring = list.some(o => o.in <= 5), soon = list.find(o => o.state === 'next' && o.in <= 5), now = list.find(o => o.state === 'now' && o.in > -10), b = $('meetBtn');
  b.classList.toggle('now', !!now); b.classList.toggle('soon', !now && ring); meetRemind(list, b); b.textContent = now ? 'встреча сейчас' : soon ? `встреча через ${soon.in} мин` : list.length ? `встречи · ${list.length}` : 'встречи';
  const key = ring ? Math.floor(Date.now() / 60e3) : 0;
  if (key && key !== meetKey) { ringEl.classList.remove('call'); void ringEl.offsetWidth; ringEl.classList.add('call'); setTimeout(() => ringEl.classList.remove('call'), 2900); energy = 1; kick(); meetCall(key); }   // the beacon calls: three rings, no words
  meetKey = key; document.title = (key ? '◉ ' : '') + document.title.replace(/^◉ /, '');
  if ($('wPop').dataset.m === 'meet' && !$('wPop').hidden) wPaint(true);
  emit('meets'); meetArm();
}
// the alarm's look: while something rings the list is read again first, once a minute (it may have been removed on another port); no answer in 3 s: the list as it is
function meetLook() {
  if (!mt.loaded || mt.dirty || mt.saving || !meetToday().some(o => o.in <= 5)) return meetTick();
  Promise.race([meetLoad(), new Promise(r => setTimeout(r, 3000))]).then(meetTick);
}
// one sound a minute for all tabs of the address: the first one writes the minute down. The tabs come here in the same millisecond and see each other's
// localStorage a little later, so they go one by one (Web Locks), the first one holding the lock until its write has reached the others.
// A tab that cannot sound leaves the minute to another one.
async function meetCall(min) {
  if (!await sndReady()) return;
  const one = () => { const rung = meetRung(), k = dayKey() + ' call'; if (rung[k] === min) return; rung[k] = min; lsSet('beacon-meets-rung', rung); snd('meet'); return new Promise(r => setTimeout(r, 200)); };
  if (navigator.locks) navigator.locks.request('beacon-meets-rung', one).catch(() => {}); else one();
}
// the next look: the nearest minute at which a reminder or the call begins, not a tick. MEET_AT: minutes from a meeting's start.
// During a call (`meetKey`) and with the window open: the next minute (the title, written anew by others, gets its ◉ back then too).
const MEET_AT = [-90, -60, -30, -5], meetNext = alarm(meetLook);
function meetArm() {
  const d = new Date(), now = d.getTime(), min = n => new Date(d.getFullYear(), d.getMonth(), d.getDate(), 0, n).getTime(), at = [];
  if (meetKey || wp.dataset.m === 'meet' && !wp.hidden) at.push(min(d.getHours() * 60 + d.getMinutes() + 1));
  const today = meetToday(); if (today.length) { at.push(min(1440)); for (const { m } of today) for (const k of MEET_AT) at.push(min(+m.at.slice(0, 2) * 60 + +m.at.slice(3) + k)); }   // 1440: the day changes
  const next = at.filter(t => t > now); meetNext(next.length ? Math.min(...next) : 0);
}
// reminders, in the same look: at 90 and at 60 minutes before the next meeting a quiet sound (two different ones) and ~20 s of a soft blink
// of the button; from 30 minutes to the start it breathes like a beacon. Only the strip's button moves; the list just marks the next one.
// A threshold rings once per meeting: only a crossing seen by this page rings (a page opened inside it is silent), and what has rung is
// kept in localStorage `beacon-meets-rung` (two tabs, a reload), only today's. The blink and the beacon are CSS classes; «звук» does not silence the sound.
let meetSeen = { id: '', st: -1 }, meetPingT = 0, meetPingK = '';
function meetRung() { let r = lsGet('beacon-meets-rung', {}); if (!r || typeof r !== 'object') r = {}; for (const k in r) if (!k.startsWith(dayKey() + ' ')) delete r[k]; return r; }
function meetPingOff(b) { clearTimeout(meetPingT); meetPingT = 0; meetPingK = ''; b.classList.remove('ping'); }
function meetRemind(list, b) {
  const nx = list.find(o => o.state === 'next' && o.in > 0), id = nx ? dayKey() + ' ' + nx.m.at + ' ' + nx.m.title : '';
  const st = !nx ? 0 : nx.in <= 30 ? 30 : nx.in <= 60 ? 60 : nx.in <= 90 ? 90 : 0, was = meetSeen.id === id ? meetSeen.st : -1;
  meetSeen = { id, st }; b.classList.toggle('beacon', st === 30);
  if (meetPingK !== id + st) meetPingOff(b);                                                        // passed, gone, edited or one threshold nearer: the blink stops
  if (!id || st === was || was === -1) return;                                                     // nothing new, or the first look: no missed sound is played
  if (st === 90 || st === 60) {
    const rung = meetRung(); if (rung[id] && rung[id] <= st) return;
    rung[id] = st; lsSet('beacon-meets-rung', rung); snd(st === 90 ? 'meet90' : 'meet60');
    meetPingOff(b); void b.offsetWidth; b.classList.add('ping'); meetPingK = id + st; meetPingT = setTimeout(() => meetPingOff(b), 20000);
  }
}

// the time by mouse, under the meetings field: half-hour buttons from the next half-hour mark to 20:00 today (the started one dimmed for
// orientation, earlier ones not drawn, a time some meeting of today already has dimmed; none left from 20:00 → «на сегодня поздно»), and
// «+15 мин», «+30», «+1 ч» from now rounded up to 5 minutes (dimmed past midnight). Painted again with every wPaint (each minute while open: meetArm);
// a click puts «ЧЧ:ММ » before the typed title (wp click handler), the typed «10:30 название» stays as it was.
const hhmm = t => String(t / 60 | 0).padStart(2, '0') + ':' + String(t % 60).padStart(2, '0');
function meetSlots(list) {
  const d = new Date(), now = d.getHours() * 60 + d.getMinutes(), busy = new Set(list.map(o => o.m.at)), b = (t, txt, off) => `<button type="button" data-at="${hhmm(t)}"${off ? ' disabled' : ''}>${txt}</button>`;
  let g = '';
  if (now < 20 * 60) for (let t = Math.floor(now / 30) * 30; t <= 20 * 60; t += 30) g += b(t, hhmm(t), t <= now || busy.has(hhmm(t)));
  const q = [[15, '+15 мин'], [30, '+30'], [60, '+1 ч']].map(([n, txt]) => { const t = Math.ceil((now + n) / 5) * 5; return b(t % 1440, txt, t >= 1440); }).join('');
  return `<div class="slots">${g || '<span class="late">на сегодня поздно</span>'}</div><div class="quick">${q}</div>`;
}

// the small list above the strip: coins or meetings, add and remove
const wp = $('wPop'); let wMsg = '';
function wOpen(mode) { if (!mode) return wClose(); wPos.hidden = true; wp.dataset.m = mode; wMsg = ''; wp.hidden = false; wPaint(); const i = wp.querySelector('input'); if (i) i.focus(); if (mode === 'coin') posSync(); }
function wClose() { if (wp.hidden) return; wPos.hidden = true; wp.hidden = true; if (cur) ta.focus({ preventScroll: true }); }
// the window of the coins: the numbers are put into the rows that are there, so a rate that comes does not touch the ticker being typed in
const posShown = n => n ? n.toLocaleString('ru', { maximumFractionDigits: 12 }) : '';
// a typed number: undefined for nothing, NaN for a wrong one. With both a point and a comma the last is the decimal one, the other parts the thousands; one point alone is
// always decimal. One comma before exactly three digits («60,000») may be either, so it is wrong; not so after a zero: «0,125» is a price
const POS_EITHER = /^[1-9]\d{0,2},\d{3}$/;
// what to type instead of such a number, in forms that posRead takes; '' for any other
const posHint = s => { s = s.replace(/[\s$]/g, ''); return POS_EITHER.test(s) ? `непонятно: «${s}» — пиши ${s.replace(',', '')} или ${s.replace(',', '.')}` : ''; };
const posRead = s => {
  s = s.replace(/[\s$]/g, ''); const d = s[Math.max(s.lastIndexOf(','), s.lastIndexOf('.'))], k = d === ',' ? '.' : ',';
  if (s.includes(k)) { const [a, b, ...more] = s.split(d); if (more.length || !(k === ',' ? /^\d{1,3}(,\d{3})+$/ : /^\d{1,3}(\.\d{3})+$/).test(a)) return NaN; s = a.split(k).join('') + '.' + b; }
  else if (POS_EITHER.test(s)) return NaN; else s = s.replace(',', '.');
  return !s ? undefined : /^(\d+\.?\d*|\.\d+)$/.test(s) && +s > 0 && +s < 1e15 ? +s : NaN;
};
function coinRows() { if (wp.dataset.m === 'coin') { wLook().rows(); wSayPut(); } }
// the line under the field, in every look of the window: [what it says, is it pale]
function wSay() { const m = wp.dataset.m, t = wMsg || ((m === 'coin' ? ps.err : m === 'meet' && mt.err) ? 'не сохранено' : ''); return [t, t[0] === '·' || !wMsg]; }
function wSayPut() { const [t, dim] = wSay(), e = wp.querySelector('.msg'); e.textContent = t; e.classList.toggle('dim', dim); }
// the position of one coin: a window of its own in the middle, over the list, opened by a click on the coin there. Saved only by the button or Cmd/Ctrl+Enter;
// Esc and a click past it drop what was typed. Not opened until the file has answered: empty fields saved over an unseen position would erase it
const wPos = $('wPos');
function posOpen(t) {
  wMsg = ps.loaded ? '' : 'позиции не загружены: нет ответа сервера'; coinRows(); if (!ps.loaded) return posSync();
  wPos.dataset.t = t; wPos.setAttribute('aria-label', 'Позиция ' + t);
  wPos.innerHTML = `<form><h3>${t}</h3>${[['in', 'точка входа'], ['sum', 'сумма']].map(([f, s]) => `<label>${s}<input type="text" inputmode="decimal" maxlength="20" spellcheck="false" autocomplete="off" placeholder="$" data-pos="${f}"></label>`).join('')}<div class="why" aria-live="polite"></div><button type="submit" title="Cmd/Ctrl + Enter">Сохранить</button></form>`;
  for (const i of wPos.querySelectorAll('input')) i.value = posShown(posOf(t)[i.dataset.pos]);
  wPos.hidden = false; wPos.querySelector('input').focus();
}
function posClose() { if (wPos.hidden) return; wPos.hidden = true; const i = wp.querySelector('input'); if (i && !wp.hidden) i.focus(); }
// both fields are taken together; with a wrong one nothing is saved, the window stays and says why
function posTake() {
  const t = wPos.dataset.t, was = posOf(t), o = { t }, why = []; let wrong = null;
  for (const i of wPos.querySelectorAll('input')) {
    const f = i.dataset.pos, n = i.value === posShown(was[f]) ? was[f] : posRead(i.value), bad = n !== n; i.classList.toggle('no', bad); o[f] = n;
    if (bad) { why.push(posHint(i.value) || 'нужно число больше нуля, например 1234,56'); wrong = wrong || i; }
  }
  wPos.querySelector('.why').textContent = [...new Set(why)].join(' · '); if (wrong) return wrong.focus();
  if (o.in !== was.in || o.sum !== was.sum) { ps.mine.set(t, o.in || o.sum ? o : null); posShow(); posSync(); }
  posClose();
}
wPos.addEventListener('submit', e => { e.preventDefault(); posTake(); });
// a key while the window is open, handed over by the first listener in line (tasks.js): as inside #wPop no editor key fires, but Alt+M still goes to the meetings
function posKey(e) {
  if (e.isComposing) return e.stopImmediatePropagation(); const inside = wPos.contains(e.target), mod = e.metaKey || e.ctrlKey;
  if (e.key === 'Escape') { e.preventDefault(); e.stopImmediatePropagation(); return posClose(); }
  if (!inside || e.altKey && !mod && e.code === 'KeyM') return;
  e.stopImmediatePropagation();
  if (mod && e.key === 'Enter') { e.preventDefault(); if (!e.repeat) posTake(); }
  else if (mod && e.code === 'KeyS') e.preventDefault();                                   // not the browser's «save page»
  else if (e.key === 'Tab') {                                                              // round the fields and the button
    const l = [...wPos.querySelectorAll('input, button')], k = l.indexOf(document.activeElement); e.preventDefault(); l[(k < 0 ? 0 : k + (e.shiftKey ? l.length - 1 : 1)) % l.length].focus();
  }
}
// the looks of this window for the weather, the coins and the meetings: the first of wLooks that is on, else W_LOOK. A look gives the markup alone: wx(), coin(), meet(the list of today) and rows(), which puts the
// numbers of the coins into the markup that is there; hold: the caret is kept in the field by every painting (else only by one that keeps what is typed). All the rest is one for all of them and finds its way by these: one form with one input, .msg (wSay), [data-coin-row], button[data-x] (a coin),
// button[data-i] (a meeting, its number in meets), button[data-at] (a time), #wxGeo. The tasks paint themselves and have a list of looks of their own: the former one and that of «камин» (tkLooks, scene/tasks.js)
const wLooks = [], wLook = () => wLooks.find(l => l.on()) || W_LOOK;
const W_LOOK = {
  wx() {
    const [say, dim] = wSay(), n = wxNow, k = n ? WXT(n.code) : null;
    return `<h3><span>погода</span><span>${wx ? esc(wx.name || 'здесь') : ''}</span></h3><form><input type="text" maxlength="60" spellcheck="false" autocomplete="off" placeholder="другой город" aria-label="Город"><button type="submit">найти</button></form>`
      + (n ? `<div class="row"><span class="k">${wxT(n.t)}</span><span class="t">${k[0]}</span><span class="st">ощущается ${wxT(n.feel)}</span></div><div class="row"><span class="k">ветер</span><span class="t">${Math.round(n.wind)} м/с</span><span class="st">Open-Meteo · ${new Date(n.at).toLocaleTimeString('ru', { hour: '2-digit', minute: '2-digit' })}</span></div>` : '')
      + `<button type="button" class="geo" id="wxGeo">${wx && wx.auto ? 'обновить по геопозиции' : 'определить по геопозиции'}</button><div class="msg${dim && say ? ' dim' : ''}">${esc(say)}</div>`;
  },
  coin() {
    return `<h3><span>монеты</span><span>обновление раз в 5 минут</span></h3><form><input type="text" maxlength="10" spellcheck="false" autocomplete="off" placeholder="тикер, например ETH" aria-label="Тикер"><button type="submit">добавить</button></form>`
      + coinsAz().map(t => `<div class="row" data-coin-row="${t}"><span class="k">${t}</span><span class="t"></span><span class="st"></span><button type="button" data-x="${t}" aria-label="Убрать ${t}">×</button></div>`).join('') + '<div class="msg"></div>';
  },
  meet(list) {
    const d = new Date(), [say, dim] = wSay();
    return `<h3><span>встречи</span><span>${d.toLocaleDateString('ru', { day: 'numeric', month: 'long' })}</span></h3><form><input type="text" maxlength="80" spellcheck="false" autocomplete="off" placeholder="10:30 название" aria-label="Время и название"></form>`
      + meetSlots(list)
      + (list.length ? list.map(o => `<div class="row ${o.state}${o === list.find(n => n.state === 'next' && n.in > 0) ? ' near' : ''}"><time>${o.m.at}</time><span class="t">${esc(o.m.title)}</span><span class="st">${o.state === 'now' ? 'сейчас' : o.state === 'done' ? '' : 'сегодня'}</span><button type="button" data-i="${o.i}" aria-label="Убрать">×</button></div>`).join('') : `<div class="row"><span class="st">${d.getDay() % 6 ? 'на сегодня ничего' : 'выходной, встреч нет'}</span></div>`)
      + `<div class="msg${dim && say ? ' dim' : ''}">${esc(say)}</div>`;
  },
  rows() {                                                                                 // «камин» without its gauges (a low or a narrow window, the code over all of it) has no row with the gain: it is here, in place of the source
    const km = !!SC().kamin;
    for (const el of wp.querySelectorAll('[data-coin-row]')) {
      const q = quotes.get(el.dataset.coinRow), g = km && gainOf(posCalc(el.dataset.coinRow));
      el.querySelector('.t').textContent = !q ? 'нет цены' : q.bad ? 'не работает' : fmtPrice(q.v) + ' $'; el.querySelector('.st').textContent = !q || q.bad ? '' : km ? [q.pct == null ? '' : fmtPct(q.pct), g && `${g[1]}${g[2]} $`].filter(Boolean).join(' · ') : q.src;
    }
    let tot = wp.querySelector('.tot'); if (!km || !posTurn()) { if (tot) tot.remove(); return; }
    if (!tot) { tot = document.createElement('div'); tot.className = 'row tot'; tot.innerHTML = `<span class="k">${TOTAL}</span><span class="t"></span>`; wp.querySelector('.msg').before(tot); }
    const p = posTotal(), g = gainOf(p); tot.lastChild.textContent = g ? `${g[1]}${g[2]} $` : 'нет цены: ' + p.no.join(', ');
  }
};
function wPaint(keep) {
  const m = wp.dataset.m; if (m === 'task') return tkPaint();
  const inp = wp.querySelector('input'), val = keep && inp ? inp.value : '', look = wLook(), foc = (keep || look.hold) && document.activeElement === inp; if (m === 'meet') meetArm();
  wp.innerHTML = m === 'wx' ? look.wx() : m === 'coin' ? look.coin() : look.meet(meetToday()); coinRows();
  const n = wp.querySelector('input'); if (n && keep) n.value = val; if (n && foc) n.focus();
}
wp.addEventListener('submit', async e => {
  e.preventDefault(); const inp = wp.querySelector('input'), raw = inp.value.trim(); if (!raw) return;
  if (wp.dataset.m === 'wx') {
    wMsg = '· ищу…'; wPaint(true);
    try {
      const r = await fetch('https://geocoding-api.open-meteo.com/v1/search?count=1&language=ru&name=' + encodeURIComponent(raw), netOpt()), g = ((await r.json()).results || [])[0];
      if (!g) { wMsg = 'такого места не нашёл'; return wPaint(true); }
      wx = { lat: +g.latitude.toFixed(2), lon: +g.longitude.toFixed(2), name: g.name }; lsSet('beacon-wx', wx); wxNow = null; wMsg = ''; await wxLoad(); wPaint();
    } catch (err) { wMsg = 'нет связи с сервисом погоды'; wPaint(true); }
  } else if (wp.dataset.m === 'coin') {
    const t = raw.toUpperCase().replace(/[\s/-]?USDT$/, '');
    if (!/^[A-Z0-9]{1,10}$/.test(t)) { wMsg = 'тикер: латинские буквы и цифры'; return wPaint(true); }
    if (coins.includes(t)) { wMsg = t + ' уже в списке'; return wPaint(true); }
    if (coins.length >= COIN_MAX) { wMsg = 'не больше десяти, строка не резиновая'; return wPaint(true); }
    wMsg = '· ищу ' + t + '…'; wPaint(true); const q = await quote(t);
    if (!q) { wMsg = `не нашёл ${t}/USDT на Binance и Bybit`; return wPaint(true); }
    quotes.set(t, q); await coinEdit(t, true); wMsg = ''; wPaint(); wp.querySelector('input').focus();
  } else {
    const m = /^(\d{1,2})[:.\s](\d{2})\s+(.+)$/.exec(raw);
    if (!m || +m[1] > 23 || +m[2] > 59) { wMsg = 'формат: 10:30 название'; return wPaint(true); }
    meets.push({ at: m[1].padStart(2, '0') + ':' + m[2], title: m[3], day: dayKey() });
    meetSave(); wMsg = ''; wPaint(); wp.querySelector('input').focus(); meetTick();
  }
});
wp.addEventListener('click', e => {
  const b = e.target.closest('button'), c = e.target.closest('[data-coin-row]'); if (!b) return c && posOpen(c.dataset.coinRow);
  if (b.dataset.at) { const i = wp.querySelector('input'); i.value = b.dataset.at + ' ' + i.value.replace(/^\s*\d{1,2}[:.\s]\d{2}(\s+|$)/, '').trimStart(); i.focus(); i.setSelectionRange(i.value.length, i.value.length); return; }
  if (b.id === 'wxGeo') { wMsg = '· спрашиваю у браузера, где вы…'; wPaint(true); return wxLocate(true); }
  if (b.dataset.x) coinEdit(b.dataset.x, false).then(() => wPaint(true));
  else if (b.dataset.i) { meets.splice(+b.dataset.i, 1); meetSave(); wPaint(true); meetTick(); }
});
$('coins').addEventListener('click', () => wOpen(wp.dataset.m === 'coin' && !wp.hidden ? '' : 'coin'));
$('meetBtn').addEventListener('click', () => wOpen(wp.dataset.m === 'meet' && !wp.hidden ? '' : 'meet'));
$('wxBtn').addEventListener('click', () => wOpen(wp.dataset.m === 'wx' && !wp.hidden ? '' : 'wx'));
