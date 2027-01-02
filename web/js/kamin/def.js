'use strict';
// ---- the declaration window of «камин»: a sheet of paper over the word it was asked for, that runs down to a point at the word; a stroke under the word. A view for tools/def.js (KM_DF): the name, the request, the keys,
// the lines of the code are there. Its nodes (the sheet, the name, the buttons) are put into #df when it opens and taken out when it closes: the old themes never see them.
// The sheet, the drop, the fire in its tip and the stroke are one SVG in #df, and the place of all is one transform. The places and the outline are those of the mock-up. At rest no frame and no timer. Loaded after tools/def.js and rim.js ----
const kmDfS = document.createElementNS('http://www.w3.org/2000/svg', 'svg'), kmDfN = document.createElement('b'), kmDfB = document.createElement('div'); kmDfS.id = 'kmDfS'; kmDfN.id = 'kmDfN'; kmDfB.id = 'kmDfB'; kmDfS.setAttribute('aria-hidden', 'true');
kmDfS.innerHTML = '<defs><linearGradient id="kmDfG" x1="1" y1="0" x2="0" y2="1"><stop/><stop offset="1"/></linearGradient><linearGradient id="kmDfO" gradientUnits="userSpaceOnUse" x1="0" x2="0"><stop/><stop offset="1"/></linearGradient>'
  + '<filter id="kmDfF" x="-20%" y="-30%" width="140%" height="180%"><feGaussianBlur stdDeviation="15"/></filter></defs><path class="sh"/><path class="pa"/><path class="fi"/><path class="ln"/>';
kmDfB.innerHTML = [['открыть', 'Enter'], ['в карман', ED_MAC ? '⌥A' : 'Alt+A'], ['закрыть', 'Esc']].map(([t, k]) => `<button type="button" tabindex="-1">${t} <i>${k}</i></button>`).join('');
kmDfB.addEventListener('mousedown', e => e.preventDefault());                                // the focus and what is selected in the code stay
[dfGo, dfTake, () => dfClose(true)].forEach((f, i) => kmDfB.children[i].addEventListener('click', f));
const kmDfP = [...kmDfS.querySelectorAll('path')], kmDfO = kmDfS.querySelector('#kmDfO');

const KM_DF = {
  ...DF_LOOK, on: () => kmOn(), whole: true,
  head(b, many) {
    const el = $('df');
    if (!kmDfS.parentNode) { el.classList.add('km-df'); el.style.left = el.style.top = $('dfCode').style.maxHeight = ''; el.prepend(kmDfS); $('dfPath').before(kmDfN); $('dfFoot').before(kmDfB); }
    const k = b ? b.path.lastIndexOf('/') + 1 : 0; kmDfN.textContent = df.name; $('dfPath').hidden = !b; $('dfCount').textContent = many ? dfNth() : '';
    $('dfPath').innerHTML = b ? `<bdi dir="ltr">${esc(b.path.slice(0, k))}<b>${esc(b.path.slice(k))}</b><i>${b.line}</i></bdi>` : '';   // the window cuts a long path from its beginning (rtl, peek.css); inside it goes from left to right
    kmDfB.children[0].hidden = kmDfB.children[1].hidden = !b; el.classList.toggle('no', !b);
  },
  none: () => df.pkg ? 'из пакета ' + esc(df.pkg) : 'объявления нет ни в одном файле',
  place(b) { if (b) kmDfDent(b); kmDfPut(); $('df').focus({ preventScroll: true }); },
  shut() {
    const el = $('df'); if (!kmDfS.parentNode) return;
    for (const e of [kmDfS, kmDfN, kmDfB]) e.remove(); el.classList.remove('km-df', 'no'); el.style.transform = ''; $('dfCode').style.removeProperty('--kdn'); $('dfPath').textContent = '';
  },
};
dfLooks.push(KM_DF);
drawAfter.push(() => { if (df.look === KM_DF && kmDfS.parentNode && !kmOn()) dfClose($('df').contains(document.activeElement)); });   // another theme, the code over the whole window

// the shared indent takes no room, yet stays in the text: pocketPane counts the characters of a line by it. Not by text-indent: the spaces would lie on the numbers, and a selection would paint those
function kmDfDent(b) {
  const ls = b.lines.filter(l => l.trim()), n = ls.length ? Math.min(...ls.map(l => /^[ \t]*/.exec(l)[0].length)) : 0;   // as in pocketCut
  $('dfCode').style.setProperty('--kdn', (String(b.from + b.lines.length - 1).length * CHW).toFixed(2) + 'px');            // the room of the numbers
  if (n) for (const q of $('dfCode').querySelectorAll('.q[data-n]')) {
    const it = document.createTreeWalker(q, NodeFilter.SHOW_TEXT); let left = b.lines[q.dataset.n - b.from] ? n : 0, t;
    while (left > 0 && (t = it.nextNode())) {
      if (t.length > left) t.splitText(left); left -= t.length;
      const s = document.createElement('span'); s.className = 'kdi'; t.replaceWith(s); s.append(t); it.currentNode = t;
    }
  }
}
// by the word: over it, or under it when the sheet does not go in between it and the top; the sheet is kept in the window, the tip of the drop is always at the middle of the word
function kmDfPut() {
  const el = $('df'), n = df.at, i = n.line - 1, row = rowOf(i) * LH, vh = edBody.clientHeight, sT = codeTop(); if (row < sT || row > sT + vh - LH) edBody.scrollTop = codeTo(row - vh * .38);   // out of sight: it comes into view, as in cardPlace
  $('dfCode').scrollTop = $('dfCode').scrollLeft = 0;
  const l = lineText(i, ta.value), c = n.s - starts[i], x = kmCodeX() - edBody.scrollLeft, x0 = x + colX(l, c), x1 = x + colX(l, c + n.name.length), top = ru.top + edPad - edBody.scrollTop + row, y = top + LH / 2 + 7;   // y: the stroke
  const w = el.offsetWidth, h = el.offsetHeight, up = top - 30 - h > 10, X = Math.round(Math.max(12, Math.min(innerWidth - w - 24, x0 - 44))), Y = Math.round(up ? top - 30 - h : Math.min(y + 30, innerHeight - h - 12));
  el.style.transform = `translate(${X}px,${Y}px)`; kmDfDraw(w, h, up, x0 - X, x1 - X, (up ? top - 1 : y + 3) - Y, y - Y);
}
function kmDfDraw(w, h, up, x0, x1, tip, y) {                                                  // from the corner of the sheet; x0, x1: the word, tip: the end of the drop, y: the stroke
  const R = 21, a = up ? 1 : -1, s = up ? 1 : 0, t = up ? 0 : h, b = h - t, xm = (x0 + x1) / 2, xt = Math.max(46, Math.min(w - 46, xm)), l = Math.max(R, xt - 74), r = Math.min(w - R, xt + 74), f = v => +v.toFixed(2), to = (p, q, k) => p + (q - p) * k;
  const arc = (px, py) => `A${R} ${R} 0 0 ${s} ${px} ${py}`, d = `M${R} ${t}H${w - R}${arc(w, t + a * R)}V${b - a * R}${arc(w - R, b)}H${f(r)}C${f(to(r, xm, .55))} ${b} ${f(xm + 7)} ${f(to(b, tip, .45))} ${f(xm)} ${f(tip)}`
    + `C${f(xm - 7)} ${f(to(b, tip, .45))} ${f(to(l, xm, .55))} ${b} ${f(l)} ${b}H${R}${arc(0, b - a * R)}V${t + a * R}${arc(R, t)}Z`;
  for (let i = 0; i < 3; i++) kmDfP[i].setAttribute('d', d); kmDfO.setAttribute('y1', f(to(b, tip, .05))); kmDfO.setAttribute('y2', f(tip));
  kmDfP[3].setAttribute('d', `M${f(x0 - 2)} ${f(y)}Q${f(xm)} ${f(y - 2.8)} ${f(x1 + 2)} ${f(y)}Q${f(xm)} ${f(y + 2.8)} ${f(x0 - 2)} ${f(y)}Z`);
}
