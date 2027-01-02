'use strict';
// ---- the four gauges of «камин» (#kmGa), at the lower right, in place of the bottom row: the weather, the meetings, the first coin, the tasks. What they show is asked for and
// kept by strip.js, weather.js and tasks.js; here it is only drawn. The discs are drawn once for a theme and a size (kmGaBuild, from buildRest, stage.js), the face of a gauge when its data is another (the topics 'wx',
// 'coins', 'meets', 'tasks'), the hands once a minute. That minute is the only timer, held while the gauges are seen (kmGaRun, the topic 'covers' of coinRun, strip.js, which knows all that covers the window); no frames.
// html.km-ga: the gauges stand for the row (kmGaSync): the layout of «камин» (kmOn) in a window not lower than 560. The css and coinRun go by this one mark. Under the terminal and beside the tree of files they are
// hidden, the row does not come back. No title of a meeting, no number or title of a task and no money is here, in a tooltip or in a name for a reader either: the screen is shown to others. The numbers are those of the mock-up. Loaded after fly.js, before pop.js, the look of their windows ----
const kmGa = $('kmGa'), KM_GAUGE = { wx: [132, .7, 62, 'погода'], meet: [82, .852, 43, 'встречи'], coin: [200, .846, 35, 'монеты'], task: [238, .752, 33, 'задачи'] };   // from the right edge, the height in the window, the radius in u
const ga = { on: false, off: false, tm: false, u: 1, face: {}, key: {}, h: null, m: null }, gaTick = alarm(() => kmGaRun());   // face: the svg of each; key: what it shows; h, m: the hands; off: they are covered; tm: by the terminal
const gaTall = matchMedia('(min-height: 560px)'); gaTall.addEventListener('change', () => { if (kmGaEye) kmGaSync(); });   // .hero is never lower than 560, and a change of less than 120 is not built anew (boot.js)
const gaP = (q, a) => `${km2(Math.sin(a) * q)} ${km2(-Math.cos(a) * q)}`;                   // from the middle of the gauge, a from the top, clockwise
const gaLine = (a, q0, q1, w, c) => `<path class="${c || 'pen'}" d="M${gaP(q0, a)}L${gaP(q1, a)}" stroke-width="${w}"/>`;
const gaText = (y, size, s, c) => `<text class="${c || 'sm'}" y="${km2(y * ga.u)}" font-size="${km2(size * ga.u)}">${esc(s)}</text>`;
function gaSlit(q, a0, a1, w, c) {                                                          // a lens bent along the rim
  const at = s => Array.from({ length: 19 }, (_, i) => gaP(q + s * w * Math.sin(Math.PI * i / 18) ** .6, a0 + (a1 - a0) * i / 18));
  return `<path class="slit${c || ''}" d="M${at(1).join('L')}L${at(-1).reverse().join('L')}Z"/>`;
}
const gaHand = (q, w) => `M${gaP(-q * .18, 0)}L${km2(w)} 0L${gaP(q, 0)}L${km2(-w)} 0Z`;
function gaPut(k, key, draw) { if (!ga.on || ga.key[k] === key) return; ga.key[k] = key; ga.face[k].innerHTML = draw(KM_GAUGE[k][2] * ga.u); }   // the same data: nothing to do

// nine hours from now on, −130…130°, the longer the warmer; all the same or not nine of them: of one length
function kmGaWx() {
  const n = wxNow, h = n && n.h, lo = h ? Math.min(...h) : 0, hi = h ? Math.max(...h) : 0, word = !n ? !wx ? 'город' : wxBad ? 'нет связи' : '…' : n.code === 2 ? 'облачно' : WXT(n.code)[0], t = n ? wxT(n.t) : '—';
  gaPut('wx', [t, word, h].join(), q => Array.from({ length: 9 }, (_, j) => gaLine((-.72 + j * .18) * Math.PI, q * .52, q * (hi > lo ? .56 + .18 * (h[j] - lo) / (hi - lo) : .65), n && !j ? 2.2 : 1.2, n && !j && 'hot')).join('')
    + gaText(8, 23, t, 'big') + gaText(24, word.length > 9 ? 8.5 : 10.5, word));
}
// the first coin by the alphabet: the change of the day, ±10 % at the ends of the scale
function kmGaCoin() {
  const t = coinsAz()[0], q0 = t && quotes.get(t), p = q0 && !q0.bad && q0.pct != null ? Math.round(q0.pct * 10) / 10 : null, a = Math.max(-1, Math.min(1, p / 10)) * 2.1, num = p === null ? '—' : fmtPct(p).replace(/(,0)?%$/, '');
  gaPut('coin', [t, num].join(), q => [-2, -1, 0, 1, 2].map(j => gaLine(j * 1.05, q * .66, q * .74, j ? .8 : 1.5)).join('') + (p === null ? '' : gaSlit(q * .58, Math.min(0, a) - .1, Math.max(0, a) + .1, q * .08, p < 0 && ' dn'))
    + gaText(4, 12, num, 'big') + gaText(15, 8.5, t || 'монет нет'));
}
// ten places, −108…108°: a petal for each task, a mark for each place left. How many they are and nothing else; not loaded yet: no number. No folder: no gauge, as the button of the row
const tkW = n => { const a = n % 10, b = n % 100; return a === 1 && b !== 11 ? 'задача' : a > 1 && a < 5 && (b < 12 || b > 14) ? 'задачи' : 'задач'; };
function kmGaTask() {
  if (!ga.on) return; const n = tk.loaded ? tk.list.length : 0; ga.face.task.parentNode.hidden = !tk.key;
  gaPut('task', tk.loaded ? String(n) : '', q => Array.from({ length: 10 }, (_, j) => { const a = (j / 7.5 - .6) * Math.PI; return j < n ? `<path class="pet" d="M${gaP(q * .47, a)}Q${gaP(q * .65, a - .27)} ${gaP(q * .81, a)}Q${gaP(q * .65, a + .27)} ${gaP(q * .47, a)}Z"/>` : gaLine(a, q * .66, q * .74, .8); }).join('')
    + (tk.loaded ? gaText(5, 13, String(n), 'big') : '') + gaText(16, 8, tk.loaded ? tkW(n) : 'задачи'));
}
// the clock: a slit for each start within twelve hours, in the place of the hour hand at that time. The hands are two turns in one group; their shadow is a copy of it, 2 to the left and 3 down
function kmGaMeet() {
  if (!ga.on) return; const at = [...new Set(meetToday().filter(o => o.state === 'next' && o.in < 720).map(o => o.m.at))].map(s => +s.slice(0, 2) * 60 + +s.slice(3)), was = ga.key.meet;
  gaPut('meet', at.join(), q => Array.from({ length: 12 }, (_, j) => gaLine(j / 6 * Math.PI, q * .68, q * (j % 3 ? .74 : .76), j % 3 ? .8 : 1.5)).join('') + at.map(m => gaSlit(q * .66, m % 720 / 360 * Math.PI - .12, m % 720 / 360 * Math.PI + .3, q * .075)).join('')
    + `<use class="sh" href="#kmGaH" x="-2" y="3"/><g class="hand"><g id="kmGaH"><path d="${gaHand(q * .4, 2.2 * ga.u)}"/><path d="${gaHand(q * .58, 1.6 * ga.u)}"/></g></g>`);
  if (was !== ga.key.meet) { [ga.h, ga.m] = ga.face.meet.querySelectorAll('.hand path'); kmGaHands(); }
}
function kmGaHands() {
  const d = new Date(), n = d.getHours() * 60 + d.getMinutes(), put = (e, a) => { const s = `rotate(${a})`; if (e.getAttribute('transform') !== s) e.setAttribute('transform', s); };
  put(ga.h, n % 720 / 2); put(ga.m, n % 60 * 6);
}
// seen: the time is put right at once and again when the next minute begins; not seen: no timer
function kmGaRun() {
  const off = tm.on || oc.on || gitOpen || lhOn || slabOn; if (ga.on && off && !ga.off && !wp.hidden) kpShut(); ga.off = off;   // they have just gone under another window: theirs goes too (pop.js)
  if (ga.tm !== tm.on) { ga.tm = tm.on; if (ga.on && !tm.on && !wp.hidden && wp.dataset.m === 'task') tkPaint(); }   // under the terminal the tasks have the former window (task.js)
  if (!ga.on || document.hidden || off) return gaTick(0);
  kmGaMeet(); kmGaHands(); gaTick((Math.floor(Date.now() / 60e3) + 1) * 60e3);
}
function kmGaSync() {
  const on = kmOn() && gaTall.matches; if (on === ga.on) return kmGaRun();
  ga.on = on; kmHtml.classList.toggle('km-ga', on); if (on) { kmGaWx(); kmGaCoin(); kmGaTask(); } coinRun(); if (!wp.hidden) wPaint(true);   // coinRun: kmGaRun too. The open window has another look by the gauges (pop.js, task.js)
}
let kmGaEye = null;
function kmGaMake() {
  kmGa.innerHTML = Object.keys(KM_GAUGE).map(k => `<button type="button" data-k="${k}" aria-label="${KM_GAUGE[k][3]}"><i></i><i></i><svg aria-hidden="true"></svg></button>`).join('');
  for (const b of kmGa.children) ga.face[b.dataset.k] = b.lastChild; ga.face.coin.parentNode.title = 'монеты';
  kmGa.addEventListener('mousedown', e => e.preventDefault());                              // the caret stays in the code
  kmGa.addEventListener('click', e => { const b = e.target.closest('button'), k = b && b.dataset.k; if (k === 'task') tkOpen(); else if (k) wOpen(wp.dataset.m === k && !wp.hidden ? '' : k); });
}
function kmGaBuild() {
  const T = KM_MAT[SC().kamin]; if (!T) return; if (!kmGa.firstChild) kmGaMake();
  const u = ga.u = Math.min(1.1, H / 900), D = { ...T, hi: T.hi * .85, lo: T.lo * .85, ed: T.ed * .85 }; ga.key = {};
  for (const b of kmGa.children) {
    const [x, y, r] = KM_GAUGE[b.dataset.k], q = r * u, c = q + .5, box = (e, l, t, d) => Object.assign(e.style, { left: km2(l) + 'px', top: km2(t) + 'px', width: km2(d) + 'px', height: km2(d) + 'px' });
    box(b, W - x - c, H * y - c, c * 2); kmVol(b.children[0], q, 11 * u, T);
    box(b.children[1], q * .16, q * .16, q * 1.68 + 1); kmVol(b.children[1], q * .84, 6 * u, D, true); b.lastChild.setAttribute('viewBox', [-c, -c, c * 2, c * 2].map(km2).join(' '));
  }
  if (!kmGaEye) { kmGaEye = new MutationObserver(kmGaSync); kmGaEye.observe(kmHtml, { attributes: true, attributeFilter: ['class'] }); }   // the code over the whole window, the tree of files
  if (ga.on) { kmGaWx(); kmGaCoin(); kmGaTask(); } kmGaSync();
}
function kmGaDrop() { if (kmGaEye) kmGaEye.disconnect(); kmGaEye = null; kmGaSync(); }        // the mark of the theme is gone by now: kmOn() is false
on('wx', kmGaWx); on('coins', kmGaCoin); on('meets', kmGaMeet); on('tasks', kmGaTask); on('covers', kmGaRun);
if (W && SC().kamin) kmGaBuild();                                                           // the page was built before this file came
