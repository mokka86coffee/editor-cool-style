'use strict';
/* ---------- editor: a transparent textarea over a painted copy; files come from the Go server over a socket ---------- */
const $ = id => document.getElementById(id), ta = $('ta'), hl = $('hl'), posEl = $('pos'), edBody = document.querySelector('.ed-body'), edIn = document.querySelector('.ed-in'), ringEl = $('ring');
const esc = s => s.replace(/&/g, '&amp;').replace(/</g, '&lt;').replace(/"/g, '&quot;');
const span = (c, s) => `<span class="${c}">${esc(s)}</span>`;
// Esc is never the browser's: Safari in full screen (the green button) leaves it on an uncancelled Esc. Only the default goes — every handler
// below still hears the key and does its own closing; Alt+Esc and IME composition are left as they were.
for (const t of ['keydown', 'keyup']) addEventListener(t, e => { if (e.key === 'Escape' && !e.altKey && !e.isComposing) e.preventDefault(); }, true);
