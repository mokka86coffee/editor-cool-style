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
  const t = lv && lv.tests;
  b.textContent = !lv || !lv.on ? 'live' : lv.busy ? (lv.jestBusy ? 'live · jest…' : 'live…') : 'live' + (t ? ` ✓${t.pass}${t.fail ? ` ✗${t.fail}` : ''}` : '');
  b.className = 'cap' + (lv && lv.on ? ' on' : '') + (lv && lv.busy ? ' run' : '') + (lv && lv.on && !lv.busy && t && t.fail ? ' bad' : '');
}
async function runLive(d) {
  const lv = d.lv; lv.items = new Map(); lv.tests = null; lv.stale = false; lv.halted = false; lv.busy = true; lv.jestBusy = false; if (d === cur) { queueDraw(); paintLive(); }
  try { lv.run = (await call('live', { path: d.path })).run; }
  catch (e) { lv.busy = false; lv.on = false; paintLive(); flash(({ 'node not found': 'для live нужен node, а его нет в PATH', 'unknown command': 'сервер старой версии: перезапустите его' })[e.message] || ERR[e.message] || e.message, true); }
}
function liveToggle() {
  const d = cur;
  if (d && d.lv && d.lv.on) {   // switching off always works: away, offline or without the session (livestop is one of AWAY_OPS)
    d.lv.on = false; d.lv.busy = false; d.lv.items = new Map(); d.lv.tests = null; call('livestop').catch(() => {}); queueDraw(); paintLive(); return flash('live выключен'); }
  if (!d || !LIVE_EXT.test(d.path)) return flash('live работает с JS, TS и Go', true);
  if (toolStop()) return;
  d.lv = d.lv || { on: false, items: new Map(), run: 0 };
  d.lv.on = true; paintLive();
  if (d.dirty) flash('live включён · запустится при сохранении'); else runLive(d);
}
function onLive(m) {
  const d = docs.get(m.path), lv = d && d.lv; if (!lv || !lv.on || m.run !== lv.run) return;
  const add = (line, it) => { if (!lv.items.has(line)) lv.items.set(line, []); lv.items.get(line).push(it); };
  if (m.type === 'value') add(m.line, { text: m.text, kind: m.kind });
  else if (m.type === 'tests') lv.tests = { pass: m.pass, fail: m.fail };
  else if (m.type === 'jest-start') lv.jestBusy = true;
  else if (m.type === 'jest') {                                                           // the real Jest: its ✓/✗ replace the built-in ones, values and logs stay
    for (const [line, items] of lv.items) { const keep = items.filter(i => i.kind === 'value' || i.kind === 'log'); if (keep.length) lv.items.set(line, keep); else lv.items.delete(line); }
    for (const it of m.items || []) add(it.line, { text: it.text, kind: it.kind });
    if (m.summary) lv.tests = m.summary; lv.jestBusy = false;
  }
  else if (m.type === 'done' || m.type === 'end') { lv.busy = false; lv.jestBusy = false; }
  if (d === cur) { queueDraw(); paintLive(); }
}
$('liveBtn').addEventListener('click', liveToggle);
