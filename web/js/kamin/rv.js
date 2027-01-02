'use strict';
// ---- what differs from the last commit, in «камин»: a teal bar left of every changed stretch and a thin teal leaf between the lines where some were removed (#kmChg, a layer of the scrolled field under the code, so a scroll
// moves it by itself), in place of the marks of css/editor/marks.css. A node for a stretch, made anew only for other marks, folds, file or height of a line.
// The places are those of the mock-up. At rest no frame and no timer. Loaded after tools/revert.js and rim.js ----
const kmChg = document.createElement('div'); kmChg.id = 'kmChg'; kmChg.setAttribute('aria-hidden', 'true');
const kmCh = { seen: [], els: [], builds: 0 };                                                // seen: what the nodes were made of; els: {el, key} for a stretch
function kmChRows(h) {                                                                      // the rows of a stretch: the first and the one after the last, the same one twice for removed lines (they were over it); null: all of it is in a folded block
  if (!h.nb) { const r = h.b < nLines ? rowOf(h.b) : nRows(); return h.b < nLines && lineOf(r) !== h.b ? null : [r, r]; }
  const r = rowOf(h.b + h.nb - 1); return lineOf(r) < h.b ? null : [rowOf(h.b), r + 1];
}
function kmChSync() {                                                                       // after every draw(): five values are compared, a scroll writes nothing
  const on = kmOn(), s = kmCh.seen, mk = cur && cur.marks; if (s[0] === on && s[1] === cur && s[2] === mk && s[3] === LH && s[4] === FOLD.ver) return kmRvRide(false);
  kmCh.seen = [on, cur, mk, LH, FOLD.ver]; if (!on && !kmChg.parentNode) return; kmRvD.remove(); if (on && !kmChg.parentNode) edIn.insertBefore(kmChg, hl);
  let n = 0; kmCh.builds++;
  if (on && mk) for (const h of cur.hunks) {
    const r = kmChRows(h); if (!r) continue; const key = r.join() + ',' + LH; let o = kmCh.els[n++]; if (!o) { o = { el: document.createElement('i'), key: '' }; kmCh.els.push(o); kmChg.append(o.el); }
    if (key === o.key) continue; o.key = key; o.el.className = h.nb ? '' : 'z'; o.el.style.cssText = h.nb ? `top:${r[0] * LH + 2}px;height:${(r[1] - r[0]) * LH - 4}px` : `top:${r[0] * LH - 6}px`;
  }
  for (const o of kmCh.els.splice(n)) o.el.remove(); if (!on) kmChg.remove(); kmRvRide(true);
}

// ---- the window of a changed stretch (#rv) in «камин»: a sheet of paper over the changed lines that runs down to a point at their bar; the lines they had in the last commit, what differs in them underlined. A look for
// tools/revert.js (KM_RV): the stretch, the revert, the keys are there. Its nodes are put into #rv when it opens and taken out when it closes: the old themes never see them. The sheet, its shadow and the drop are one SVG,
// the place of all is one transform; #rv has a layer of its own meanwhile, so a scroll does not paint the shadow anew. While it is open the changed lines lie on a soft teal (#kmRvA, in #kmChg), after a revert those put back flash once (#kmRvD) ----
const KM_RVI = '<svg width="13" height="13" viewBox="0 0 13 13" fill="none" stroke="currentColor" stroke-width="1.6" stroke-linecap="round" stroke-linejoin="round"><path d="M2 4.4h5.8a3.3 3.3 0 0 1 0 6.6H4.2M4.6 1.6 1.8 4.4l2.8 2.8"/></svg>';
const kmRvS = document.createElementNS('http://www.w3.org/2000/svg', 'svg'), [kmRvH, kmRvB, kmRvA, kmRvD] = ['div', 'div', 'b', 'b'].map(t => document.createElement(t));
[[kmRvS, 'kmRvS'], [kmRvH, 'kmRvH'], [kmRvB, 'kmRvB'], [kmRvA, 'kmRvA'], [kmRvD, 'kmRvD']].forEach(([e, id]) => { e.id = id; }); kmRvS.setAttribute('aria-hidden', 'true');
kmRvS.innerHTML = '<defs><linearGradient id="kmRvG" x1="1" y1="0" x2="0" y2="1"><stop/><stop offset="1"/></linearGradient><linearGradient id="kmRvO" gradientUnits="userSpaceOnUse" x1="0" x2="0"><stop/><stop offset="1"/></linearGradient>'
  + '<filter id="kmRvF" x="-20%" y="-30%" width="140%" height="180%"><feGaussianBlur stdDeviation="15"/></filter></defs><path class="sh"/><path class="pa"/><path class="fi"/>';
kmRvH.innerHTML = '<b></b><span><span></span><i></i></span>';
kmRvB.innerHTML = `<button type="button" tabindex="-1" class="go"><span>${KM_RVI}</span><u></u><i>Enter</i></button><button type="button" tabindex="-1">закрыть<i>Esc</i></button>`;
kmRvB.addEventListener('mousedown', e => e.preventDefault()); [rvGo, () => rvClose(true)].forEach((f, i) => kmRvB.children[i].addEventListener('click', f));
kmRvD.addEventListener('animationend', () => kmRvD.remove());
const kmRvP = [...kmRvS.querySelectorAll('path')], kmRvO = kmRvS.querySelector('#kmRvO');
// w, h: the size of the sheet, x: its left edge, y: the rows of the stretch in the file, px; lh, cov: the height of a line and what covered the page when it opened; d: the outline it has now, at: its place
const kmRv = { w: 0, h: 0, x: 0, y: null, lh: 0, cov: '', d: '', at: '' };
const kmRvOn = () => rv.look === KM_RV && !$('rv').hidden, kmRvCov = () => [tm.on, oc.on, gitOpen, lhOn, slabOn].join();

function kmRvDf(a, b) {                                                                      // where two lines differ: [from, to] in a, from the first unlike letter to the last, to the ends of their words; null: nowhere, or one of them is blank
  if (!a.trim() || !b.trim()) return null; const W = /[\p{L}\p{N}_$]/u; let i = 0, j = 0;
  while (i < a.length && i < b.length && a[i] === b[i]) i++; while (j < a.length - i && j < b.length - i && a[a.length - 1 - j] === b[b.length - 1 - j]) j++;
  while (i > 0 && W.test(a[i - 1]) && (W.test(a[i] || '') || W.test(b[i] || ''))) i--; while (j > 0 && W.test(a[a.length - j])) j--;
  return a.length - j > i ? [i, a.length - j] : null;
}
function kmRvHit(e) {                                                                        // from the scale to the code, 112 to 3 px left of it: the line there, or the joint of the lines within 9 px where some were removed
  const hs = cur && cur.marks && cur.hunks; if (!hs || !hs.length) return null;
  const b = ta.getBoundingClientRect(), x = e.clientX - b.left - 16, y = e.clientY - b.top; if (x < -112 || x > -3 || y < -9 || e.clientY < ru.top || e.clientY > ru.bot) return null;
  const z = hs.find(h => { const r = !h.nb && kmChRows(h); return r && Math.abs(y - r[0] * LH) < 9; }); if (z) return z;
  const r = Math.floor(y / LH); if (r < 0 || r >= nRows()) return null; const i = lineOf(r); return hs.find(h => h.nb && i >= h.b && i < h.b + h.nb) || null;
}
const KM_RV = {
  on: () => kmOn(), hit: kmRvHit, over: at => !!kmRvHit({ clientX: at.x, clientY: at.y }), keep: true, twice: true,
  fill(h, A, B) {
    const el = $('rv'), del = !h.nb, gone = '<em>пустая строка</em>', of = new Map();
    if (h.na && h.nb) { if (h.na === h.nb) for (let k = 0; k < h.na; k++) of.set(h.a + k, h.b + k); else for (const p of lhPairs(A, B, h)) if (p.o >= 0 && p.n >= 0) of.set(p.o, p.n); }   // which line of now an old one is beside
    const line = (t, k) => { const a = A[h.a + k], n = of.get(h.a + k), d = n === undefined ? null : kmRvDf(a, B[n]); let u = '';
      if (d && d[0] < 600) { const x = colX(a, d[0]); u = `<u style="left:${(52 + x).toFixed(1)}px;width:${(colX(a, Math.min(601, d[1])) - x).toFixed(1)}px"></u>`; }
      return `<span class="q" data-n="${h.a + k + 1}">${a.trim() ? t : gone}${u}</span>`; };
    $('rvCode').innerHTML = h.na ? rvWas(h, A).map(line).join('') + (h.na > RV_MAX ? rvNote(h.na - RV_MAX) : '') : '<span class="q"><em>этих строк не было</em></span>';
    kmRvH.firstChild.textContent = del ? 'здесь было, удалено' : h.na ? 'было в последнем коммите' : 'новые строки'; const p = kmRvH.lastChild; p.firstChild.textContent = cur.path.slice(cur.path.lastIndexOf('/') + 1); p.lastChild.textContent = Math.min(h.b, nLines - 1) + 1; p.title = cur.path;
    kmRvB.firstChild.children[1].textContent = del ? 'вернуть' : h.na ? 'откатить' : 'убрать';
    if (!kmRvS.parentNode) { el.classList.remove('go-in'); el.classList.add('km-rv'); el.style.left = el.style.top = ''; el.prepend(kmRvS); $('rvCode').before(kmRvH); $('rvCode').after(kmRvB); }
  },
  place(h) {
    const el = $('rv'), code = $('rvCode'), r = kmChRows(h) || [rowOf(h.b), rowOf(h.b) + 1], y0 = r[0] * LH, sT = codeTop(), vh = edBody.clientHeight; kmRvD.remove(); kmRv.y = null;
    if (y0 < sT || y0 > sT + vh - LH) { edBody.scrollTop = codeTo(y0 - vh * .38); edBody.scrollLeft = 0; draw(); }   // out of sight: it comes into view, as in cardPlace
    const X = kmCodeX(); Object.assign(kmRv, { x: Math.round(X - 52), y: [y0, r[1] * LH], lh: LH, cov: kmRvCov(), d: '', at: '' });
    code.style.maxHeight = ''; el.style.maxWidth = Math.max(430, innerWidth - 24 - kmRv.x) + 'px'; code.scrollTop = code.scrollLeft = 0;
    const n = Math.max(1, h.na), all = el.offsetHeight, chrome = all - code.offsetHeight, [up, dn] = kmRvRoom(), room = all <= up ? up : all <= dn ? dn : Math.max(up, dn), show = Math.max(3, Math.min(32, Math.floor((room - chrome) / LH)));
    if (n > show) code.style.maxHeight = show * LH + 'px';                                   // once: a scroll does not change it
    kmRv.w = el.offsetWidth; kmRv.h = el.offsetHeight; el.focus({ preventScroll: true });
    if (h.nb) { kmRvRow(kmRvA); kmRvA.style.width = Math.round((edBody.getBoundingClientRect().right - X + 28) * .78 - 14) + 'px'; kmChg.append(kmRvA); } else kmRvA.remove();
    kmRvPut();
  },
  done(h) {
    rvClose(false); const r = h.na && kmChRows({ b: h.b, nb: h.na }); if (!r || kmCalm.matches) return;
    kmRv.y = [r[0] * LH, r[1] * LH]; kmRvD.style.width = kmRvA.style.width || Math.round((edBody.getBoundingClientRect().right - kmCodeX() + 28) * .78 - 14) + 'px'; kmRvRow(kmRvD); kmChg.append(kmRvD);
  },
  shut() {
    for (const e of [kmRvS, kmRvH, kmRvB, kmRvA]) e.remove(); const el = $('rv'); el.classList.remove('km-rv'); el.style.transform = el.style.maxWidth = $('rvCode').style.maxHeight = ''; kmRv.y = null;
  },
};
rvLooks.push(KM_RV);
const kmRvRow = e => { e.style.top = kmRv.y[0] + 'px'; e.style.height = kmRv.y[1] - kmRv.y[0] + 'px'; };
const kmRvY = () => { const t = ru.top + edPad - drawRaw; return [t + kmRv.y[0], t + kmRv.y[1]]; };   // the stretch on the page, by what draw() has read
const kmRvRoom = () => { const [a, b] = kmRvY(); return [a - 35, innerHeight - 12 - b - 25]; };    // how high a sheet may be over the stretch and under it
// over the stretch, or under it when that does not go in between it and the top; with no room on either side where there is more of it, kept in the window, and then the drop is shorter or none
function kmRvPut() {
  const [y0, y1] = kmRvY(), [up, dn] = kmRvRoom(), h = kmRv.h, over = h < up || h > dn && up > dn;
  const Y = Math.round(over ? Math.max(10, y0 - 25 - h) : Math.min(y1 + 25, innerHeight - 12 - h)), tail = Math.max(0, Math.min(25, over ? y0 - 1 - Y - h : Y - y1 - 1)), at = `translate(${kmRv.x}px,${Y}px)`, d = over + ',' + tail.toFixed(1);
  if (at !== kmRv.at) $('rv').style.transform = kmRv.at = at; if (d !== kmRv.d) { kmRv.d = d; kmRvDraw(kmRv.w, h, over, tail); }
}
function kmRvDraw(w, h, up, tail) {                                                          // from the corner of the sheet; the drop ends at 37, over the bar
  const R = 21, a = up ? 1 : -1, s = up ? 1 : 0, t = up ? 0 : h, b = h - t, xm = 37, l = R, r = xm + 96, tip = b + a * tail, f = v => +v.toFixed(2), to = (p, q, k) => p + (q - p) * k, arc = (x, y) => `A${R} ${R} 0 0 ${s} ${x} ${y}`;
  const drop = tail ? `H${r}C${f(to(r, xm, .6))} ${b} ${xm + 8} ${f(to(b, tip, .4))} ${xm} ${f(tip)}C${xm - 5} ${f(to(b, tip, .5))} ${l + 3} ${b} ${l} ${b}` : `H${l}`;
  const d = `M${R} ${t}H${w - R}${arc(w, t + a * R)}V${b - a * R}${arc(w - R, b)}${drop}${arc(0, b - a * R)}V${t + a * R}${arc(R, t)}Z`;
  for (const p of kmRvP) p.setAttribute('d', d); kmRvP[2].style.display = tail ? '' : 'none'; kmRvO.setAttribute('y1', f(to(b, tip, .05))); kmRvO.setAttribute('y2', f(tip));
}
// after every draw(): it goes with its lines, and closes when they are off the screen, with another file, another height of a line, another theme, the code over the whole window
function kmRvRide(moved) {
  if (!kmRvOn() || !kmRv.y) return; const back = $('rv').contains(document.activeElement);
  if (!kmOn() || cur !== rv.d || LH !== kmRv.lh) return rvClose(back);
  if (moved) { const r = kmChRows(rv.h); if (!r) return rvClose(back); kmRv.y = [r[0] * LH, r[1] * LH]; if (rv.h.nb) kmRvRow(kmRvA); }
  const [y0, y1] = kmRvY(); if (y1 < ru.top - 6 || y0 > ru.bot - 6) return rvClose(back); kmRvPut();
}
on('covers', () => { if (kmRvOn() && kmRvCov() !== kmRv.cov) rvClose(); });                  // the terminal, the tree of files, git, the history, the slab; the rest takes the keyboard, and that closes it (focusout, tools/revert.js)
foldCol.addEventListener('mousedown', e => { if (!e.target.closest('.fs') && kmOn()) rvPress(e); });   // the scale and the bar lie under this strip; the sign of folding goes first
{ let ev = null, q = 0; const run = () => { q = 0; foldCol.classList.toggle('on-mark', !!ev && kmOn() && !ev.target.closest('.fs') && !!kmRvHit(ev)); };   // the hand there, once per frame
  foldCol.addEventListener('mousemove', e => { ev = e; if (!q && kmOn()) q = requestAnimationFrame(run); }, { passive: true }); foldCol.addEventListener('mouseleave', () => { ev = null; if (q) cancelAnimationFrame(q); run(); }); }
drawAfter.push(kmChSync);
