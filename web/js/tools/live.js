'use strict';
// ---- live: on every save the file is executed (JS, TS, Go, tests) and what it printed is shown next to the lines ----
const LIVE_EXT = /\.(jsx?|tsx?|mjs|cjs|mts|cts|go)$/i, LIVE_MAX = 5;
function liveNote(lv, line) {
  const items = lv.items.get(line), kinds = items.map(i => i.kind === 'fail' || i.kind === 'error' ? 'error' : i.kind === 'warn' ? 'warn' : i.kind === 'pass' ? 'pass' : 'value');
  const group = kinds.includes('error') ? 'error' : kinds.includes('warn') ? 'warn' : kinds.every(k => k === 'pass') ? 'pass' : 'value';
  let text = (items.length > LIVE_MAX ? `… (+${items.length - LIVE_MAX}) ` : '') + items.slice(-LIVE_MAX).map(i => i.text).join('  ·  ');
  if (text.length > 240) text = text.slice(0, 240) + '…';
  return `<span class="lv ${group}${lv.stale ? ' stale' : ''}">${esc(text.replace(/\s*\n\s*/g, ' ⏎ '))}</span>`;
}
function paintLive() {
  const b = $('liveBtn'), d = cur, lv = d && d.lv;
  if (!d || !LIVE_EXT.test(d.path) || demo) { b.textContent = ''; return; }
  if (lv && lv.fault) { const t = lv.fault; lv.fault = null; uiErr(t); }                  // a start that failed: the window, shown once the file is in front
  const t = lv && lv.tests;
  // waiting (the connection, the save) or working (the run, Jest): three dots and no words; the label is its own text node, so the
  // dots' element stays and their motion does not start over on each event of the run
  const wait = !!(lv && lv.on && (lv.busy || lv.jestBusy || lv.halted || d.dirty));
  const label = 'live' + (lv && lv.on && !wait && t ? ` ✓${t.pass}${t.fail ? ` ✗${t.fail}` : ''}` : '');
  if (!b.firstChild || b.firstChild.nodeType !== 3) { b.textContent = ''; b.appendChild(document.createTextNode('')); }
  if (b.firstChild.data !== label) b.firstChild.data = label;
  waitDots(b, wait);
  b.className = 'cap' + (lv && lv.on ? ' on' : '') + (lv && lv.busy ? ' run' : '') + (lv && lv.on && !lv.busy && t && t.fail ? ' bad' : '');
}
// Until the server answers with the new run's number, lv.run is 0 (the server counts from 1) and every Live event is kept in
// lv.early: the runner starts before the answer is written, so the new run's first values, even its end, may come first. The
// answer to the latest request (two saves in a row) sets the number, then the kept events go through onLive, which drops what
// belongs to other runs. Past LIVE_EARLY kept events the oldest go and the run gets a warning on line 1 saying how many.
// A request cut off by the lost connection leaves Live on, marked halted: it runs again when the socket is back.
// A refused start (no node, old server…) switches Live off and opens the error window (uiErr), not a line or the tag; no word «прервано»;
// if Live was switched off meanwhile, nothing is shown.
const LIVE_EARLY = 5000;
// lv.src: the text of this run. While the field shows another one, the values stand at rows that may have moved: lv.stale, they are dim
// (set by the input handler in typing.js and by onDiskChange in net.js, also before the first value).
async function runLive(d) {
  const lv = d.lv; lv.src = d.saved; lv.items = new Map(); lv.tests = null; lv.stale = false; lv.halted = false; lv.busy = true; lv.jestBusy = false; lv.run = 0; lv.early = []; lv.lost = 0; if (d === cur) { queueDraw(); paintLive(); }
  const ask = lv.ask = (lv.ask || 0) + 1;
  let run;
  try { run = (await call('live', { path: d.path })).run; }
  catch (e) {
    if (lv.ask !== ask) return; lv.early = null; lv.busy = false; lv.jestBusy = false;
    if (e.message === 'offline' || e.message === 'not in session') { lv.halted = true; if (d === cur) paintLive(); return; }
    if (!lv.on) return;                                                                   // switched off by hand meanwhile: nothing to say
    lv.on = false; lv.fault = ({ 'node not found': 'для live нужен node, а его нет в PATH', 'unknown command': 'сервер старой версии: перезапустите его' })[e.message] || ERR[e.message] || e.message;
    if (d === cur) paintLive(); return;
  }
  if (lv.ask !== ask || !lv.early) return;                                                // a later request, or Live off / cut off meanwhile
  const early = lv.early, lost = lv.lost; lv.early = null; lv.run = run;
  if (lost && early.some(m => m.run === run)) onLive({ path: d.path, run, type: 'value', line: 1, text: `live: ${lost} ранних событий не показано`, kind: 'warn' });
  for (const m of early) onLive(m);
}
// Live is on in one file only: switching it on in a file switches it off in the former one, as its button would.
function liveOff(d) { d.lv.on = false; d.lv.busy = false; d.lv.early = null; d.lv.fault = null; d.lv.items = new Map(); d.lv.tests = null; }
function liveStop(d) { liveOff(d); call('livestop').catch(() => {}); }                     // and its run on the server is cut off: the Live button, a closed tab
// lvHalt: the runs are over (haltRuns in net.js). Live stays on: a cut-off run is marked halted and its values stale, and enter (net.js) runs it
// again once the tab is back at work
function lvHalt() {
  let lvRan = false;
  for (const d of order) if (d.lv) {
    d.lv.run = 0; d.lv.early = null;
    if (d.lv.on && d.lv.busy) { d.lv.busy = false; d.lv.jestBusy = false; d.lv.halted = true; if (d.lv.items.size) d.lv.stale = true; lvRan = true; }
  }
  if (lvRan) { if (online) call('livestop').catch(() => {}); queueDraw(); paintLive(); }
}
function liveToggle() {
  const d = cur;
  if (d && d.lv && d.lv.on) {   // switching off always works: away, offline or without the session (livestop is one of AWAY_OPS)
    liveStop(d); queueDraw(); paintLive(); return flash('live выключен'); }
  if (!d || !LIVE_EXT.test(d.path)) return flash('live работает с JS, TS и Go', true);
  if (toolStop()) return;
  for (const o of order) if (o !== d && o.lv && o.lv.on) (o.lv.busy && d.dirty ? liveStop : liveOff)(o);   // a dirty file has no run now to cut the former one off (op live does that itself)
  d.lv = d.lv || { on: false, items: new Map(), run: 0 };
  d.lv.on = true; paintLive();
  if (d.dirty) flash('live включён · запустится при сохранении'); else runLive(d);
}
// Errors of the start itself (driver.js fault, the server's limit as end why:"timeout") in the owner's words; the run is over, Live stays on,
// the next save runs again. Switched off meanwhile — onLive drops the event, nothing is shown.
function liveFault(m) {
  if (m.code === 'timeout') return `запуск Live занял больше ${m.sec || 15} с`;
  if (m.code === 'nomain' || m.code === 'nofunc') return 'Live для Go: только package main с func main()';
  if (m.code === 'nogo') return 'для Live в Go нужен go, а его не удалось запустить';
  if (m.code === 'notsc') return 'для Live в TypeScript нужен typescript: npm i -D typescript';
  return m.text || 'запуск Live не удался';
}
function onLive(m) {
  const d = docs.get(m.path), lv = d && d.lv; if (!lv || !lv.on) return;
  if (lv.run === 0 && lv.early) { lv.early.push(m); if (lv.early.length > LIVE_EARLY) { lv.early.shift(); lv.lost++; } return; }   // the answer with the run's number is not here yet
  if (m.run !== lv.run) return;
  const add = (line, it) => { if (!lv.items.has(line)) lv.items.set(line, []); lv.items.get(line).push(it); };
  if (m.type === 'value') add(m.line, { text: m.text, kind: m.kind });
  else if (m.type === 'tests') lv.tests = { pass: m.pass, fail: m.fail };
  else if (m.type === 'jest-start') lv.jestBusy = true;
  else if (m.type === 'jest') {                                                           // the real Jest: its ✓/✗ replace the built-in ones, values and logs stay
    for (const [line, items] of lv.items) { const keep = items.filter(i => i.kind === 'value' || i.kind === 'log'); if (keep.length) lv.items.set(line, keep); else lv.items.delete(line); }
    for (const it of m.items || []) add(it.line, { text: it.text, kind: it.kind });
    if (m.summary) lv.tests = m.summary; lv.jestBusy = false;
  }
  else if (m.type === 'fault') lv.fault = liveFault(m);                                  // the start itself failed: the window, not a line (paintLive shows it)
  else if (m.type === 'done' || m.type === 'end') { lv.busy = false; lv.jestBusy = false; if (m.why === 'timeout') lv.fault = liveFault({ code: 'timeout', sec: 150 }); }
  if (d === cur) { queueDraw(); paintLive(); }
}
$('liveBtn').addEventListener('click', liveToggle);
