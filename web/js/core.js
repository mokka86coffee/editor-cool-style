'use strict';
/* ---------- editor: a transparent textarea over a painted copy; files come from the Go server over a socket ---------- */
const $ = id => document.getElementById(id), ta = $('ta'), hl = $('hl'), posEl = $('pos'), edBody = document.querySelector('.ed-body'), edIn = document.querySelector('.ed-in'), ringEl = $('ring');
const esc = s => s.replace(/&/g, '&amp;').replace(/</g, '&lt;').replace(/"/g, '&quot;');
const span = (c, s) => `<span class="${c}">${esc(s)}</span>`;
