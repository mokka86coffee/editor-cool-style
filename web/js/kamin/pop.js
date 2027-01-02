'use strict';
// ---- the windows of three gauges of «камин» (that of the tasks: task.js): a look for #wPop (strip.js, wLooks) — the markup of the weather, the meetings and the coins by the mock-up, and nothing else. The search of a town, the place by the browser, the check of a ticker,
// the positions, the meetings, the saving, the line of the rate (coinLines) are strip.js and weather.js, one for all the looks. It is on while the gauges are (html.km-ga); without them the window is the former one. The place and the showing are
// css alone (kamin/pop.css), no layout is read, no frame, no timer. The titles of the meetings are here as text only: not in an attribute, not in a name for a reader. What the mock-up does not draw stands between the list and the field: the place by
// the browser, the half-hours; the gain is the third line of a coin, «ИТОГО» and the time of the rates are under the coins. The sum put in is not shown: it is in the window of the position. Loaded after gauge.js ----
function kpCurve(V, w, h, pad) {                                                           // [the path, its points]
  const a = Math.min(...V), b = Math.max(...V), P = V.map((v, k) => [km2(k / (V.length - 1) * w), km2(pad + (h - pad * 2) * (1 - (v - a) / (b - a || 1)))]);
  return [P.slice(1).reduce((d, p, k) => { const m = km2((P[k][0] + p[0]) / 2); return d + `C${m} ${P[k][1]} ${m} ${p[1]} ${p}`; }, 'M' + P[0]), P];
}
const kpForm = (max, hint, name, go, d) => `<form><input type="text" maxlength="${max}" spellcheck="false" autocomplete="off" placeholder="${hint}" aria-label="${name}"><button type="submit" aria-label="${go}"><svg width="11" height="11" viewBox="0 0 11 11"><path d="${d}"/></svg></button></form>`;
const KP_GO = 'M1 5.5h9M6.3 1.8 10 5.5 6.3 9.2', KP_ADD = 'M5.5 1v9M1 5.5h9';
const kpMsg = () => { const [t, dim] = wSay(); return `<div class="msg${dim ? ' dim' : ''}">${esc(t)}</div>`; };
const kpIn = m => 'через ' + (m < 60 ? `${m} мин` : `${m / 60 | 0} ч${m % 60 ? ` ${m % 60} мин` : ''}`), kpAt = t => new Date(t).toLocaleTimeString('ru', { hour: '2-digit', minute: '2-digit' });
const kpPut = (e, s) => { if (e.innerHTML !== s) e.innerHTML = s; }, kpPct = p => `<span${p < 0 ? ' class="dn"' : ''}>${fmtPct(p)}</span>`, kpGain = g => `<span class="${g[0]}">${g[1]}${g[2]} $</span>`;
function kpHours(n) {                                                                      // nine hours from the one the weather was asked in; a number over every second one, but not over the first: it is the large one
  const [d, P] = kpCurve(n.h, 240, 44, 5), h0 = new Date(n.at).getHours();                 // the colour runs by the width, not by the box of the path: with one temperature for all the hours the box has no height
  return `<svg width="244" height="74" viewBox="0 0 244 74" aria-hidden="true"><defs><linearGradient id="kpG" gradientUnits="userSpaceOnUse" x1="0" y1="0" x2="240" y2="0"><stop offset="0" stop-color="#ff5400"/><stop offset=".6" stop-color="#ff8a10"/><stop offset="1" stop-color="#ff8a10" stop-opacity="0"/></linearGradient></defs>`
    + `<path d="${d}" stroke="url(#kpG)" stroke-width="1.8"/><circle cx="0" cy="${P[0][1]}" r="4"/>` + P.map(([x, y], j) => j % 2 ? '' : (j ? `<text class="t" x="${x}" y="${km2(y - 8)}">${wxT(n.h[j])}</text>` : '') + `<text x="${x}" y="70">${(h0 + j) % 24}</text>`).join('') + '</svg>';
}
const KM_POP = {
  on: () => ga.on, hold: true,                                                             // hold: the caret stays in the field whatever has been added
  wx() {
    const n = wxNow;
    return (wx ? `<div class="kwc">${esc(wx.name || 'здесь')}</div>` : '') + (n ? `<div class="kwn">${wxT(n.t)}</div><p>${WXT(n.code)[0]}, ощущается ${wxT(n.feel)}, ветер ${Math.round(n.wind)} м/с</p>${n.h ? kpHours(n) : ''}` : `<p>${!wx ? 'город не указан' : wxBad ? 'погода недоступна' : '…'}</p>`)
      + `<div class="kwg"><button type="button" id="wxGeo">${wx && wx.auto ? 'обновить место' : 'определить место'}</button>${n ? `<span>Open-Meteo · ${kpAt(n.at)}</span>` : ''}</div>` + kpForm(60, 'другой город', 'Город', 'Показать погоду в этом городе', KP_GO) + kpMsg();
  },
  meet(list) {                                                                             // going on now, then those to come, then the past ones
    const of = s => list.filter(o => o.state === s), near = of('next')[0], word = o => o.state === 'now' ? 'сейчас' : o.state === 'done' ? 'прошла' : o === near ? kpIn(o.in) : '';
    return ([...of('now'), ...of('next'), ...of('done')].map(o => `<div class="kwr ${o === near ? 'nx' : o.state}"><time>${o.m.at}</time><span>${esc(o.m.title)}</span><u>${word(o)}</u><button type="button" data-i="${o.i}" aria-label="Убрать">×</button></div>`).join('') || '<div class="kw0">на сегодня ничего</div>')
      + `<div class="kws">${meetSlots(list)}</div>` + kpForm(80, '15:30 название', 'Время и название', 'Добавить встречу', KP_ADD) + kpMsg();
  },
  coin() {
    coinLines();
    return (coinsAz().map(t => `<div class="kwr" data-coin-row="${t}"><b>${t}</b><svg width="90" height="24" viewBox="0 0 90 24" aria-hidden="true"><path/></svg><div class="r"></div><u class="in"></u><u class="r day"></u><u class="sum"></u><button type="button" data-x="${t}" aria-label="Убрать ${t}">×</button></div>`).join('') || '<div class="kw0">монет пока нет</div>')
      + `<div class="kwt" hidden><b>${TOTAL}</b><span></span></div><div class="kwf"></div>` + kpForm(10, 'ETH', 'Тикер монеты', 'Добавить монету', KP_ADD) + '<div class="msg"></div>';
  },
  rows() {
    coinLines(true);
    for (const el of wp.querySelectorAll('[data-coin-row]')) {
      const t = el.dataset.coinRow, q = quotes.get(t), ok = q && !q.bad, at = posOf(t).in, g = gainOf(posCalc(t)), p = el.querySelector('path'), line = ok && q.line, put = (s, h) => kpPut(el.querySelector(s), h);
      p.setAttribute('d', kpCurve(line || [1, 1], 90, 24, 3)[0]); p.setAttribute('class', !line ? 'no' : q.pct < 0 ? 'dn' : '');
      put('div.r', ok ? fmtPrice(q.v) : q ? 'не работает' : '…'); put('.day', ok && q.pct != null ? kpPct(q.pct) : ''); put('.in', at ? `вход ${fmtPrice(at)}` + (ok ? ', ' + kpPct((q.v / at - 1) * 100) : '') : 'вход не указан'); put('.sum', g ? kpGain(g) : '');
    }
    const tot = wp.querySelector('.kwt'), p = posTotal(), g = gainOf(p), l = coins.map(t => quotes.get(t)).filter(q => q && !q.bad); tot.hidden = !posTurn();
    if (!tot.hidden) kpPut(tot.lastChild, g ? kpGain(g) : 'нет цены: ' + p.no.join(', '));
    kpPut(wp.querySelector('.kwf'), l.length ? `${[...new Set(l.map(q => q.src))].join(', ')} · ${kpAt(Math.max(...l.map(q => q.at)))}` : '');
  }
};
wLooks.push(KM_POP);
const kpMine = () => ga.on && wp.dataset.m !== 'task';
wp.addEventListener('mousedown', e => { if (kpMine() && e.target.closest('button, .kws')) e.preventDefault(); });   // the caret stays in the field
wp.addEventListener('input', () => { if (kpMine() && wMsg && wMsg[0] !== '·') { wMsg = ''; wSayPut(); } });         // what was typed is being mended: the word about it goes, «не сохранено» stays
// the gauges have gone under git, a tree, the terminal, the history of a line, the slab (kmGaRun): money, meetings and tasks do not stay over another window. The focus is its own already
function kpShut() { if (!ga.on) return; wPos.hidden = wp.hidden = true; }
