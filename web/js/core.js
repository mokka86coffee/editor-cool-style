'use strict';
/* ---------- editor: a transparent textarea over a painted copy; files come from the Go server over a socket ---------- */
const $ = id => document.getElementById(id), ta = $('ta'), hl = $('hl'), posEl = $('pos'), edBody = document.querySelector('.ed-body'), edIn = document.querySelector('.ed-in'), ringEl = $('ring');
const esc = s => s.replace(/&/g, '&amp;').replace(/</g, '&lt;').replace(/"/g, '&quot;');
const span = (c, s) => `<span class="${c}">${esc(s)}</span>`;
// Esc is never the browser's: Safari in full screen (the green button) leaves it on an uncancelled Esc. Only the default goes — every handler
// below still hears the key and does its own closing; Alt+Esc and IME composition are left as they were.
for (const t of ['keydown', 'keyup']) addEventListener(t, e => { if (e.key === 'Escape' && !e.altKey && !e.isComposing) e.preventDefault(); }, true);

// ---- timers: nothing ticks for a page that shows nothing ----
// every(ms, fn, alive): a repeating timer that runs only while the tab is seen and alive() holds: it takes itself off, and the call it returns
// puts it back (by itself when the tab is seen again), with fn() at once. Call it from whatever makes alive() true. No fn() at the making itself.
function every(ms, fn, alive) {
  let t = 0; const ok = () => !document.hidden && (!alive || !!alive());
  const wake = () => { const on = ok(); if (!on) { clearInterval(t); t = 0; } else if (!t) { set(); fn(); } return on; };
  const set = () => { t = setInterval(() => { if (wake()) fn(); }, ms); };
  document.addEventListener('visibilitychange', wake); if (ok()) set(); return wake;
}
// alarm(fn): one call of fn at a moment of the clock, in a hidden tab too; the call it returns sets the moment (0: none). The browser's timers stand
// while the machine sleeps, so a far moment is waited for in steps of a minute: after a sleep fn is late by a minute at most.
function alarm(fn) {
  let t = 0, at = 0;
  const step = () => { clearTimeout(t); t = at ? setTimeout(() => { if (Date.now() < at) return step(); at = 0; fn(); }, Math.min(60e3, Math.max(0, at - Date.now()))) : 0; };
  return when => { at = when || 0; step(); };
}

// ---- topics: who wants to know subscribes, who knows tells ----
// 'ws:<ev>': an event of the socket (net.js), one with no subscriber is passed over. The repository (repoTake in net.js): 'repo' the branch line,
// 'repo:files' the set of changed files is another one, 'repo:head' HEAD is another commit. A subscriber that fails does not stop the others.
const topics = new Map();
function on(topic, fn) { if (!topics.has(topic)) topics.set(topic, []); topics.get(topic).push(fn); }
function emit(topic, data) { for (const fn of topics.get(topic) || []) try { fn(data); } catch (e) { setTimeout(() => { throw e; }, 0); } }
