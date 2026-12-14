'use strict';
// ---- completion: after two typed characters of a name, up to 8 names that start so, from the open file (nearest the caret first) and the
// other tabs. A keystroke costs the word before the caret, a look at the line up to it (comment or string?) and a binary search in the file's
// ready index; the index is built once per text, after 350 ms of quiet or at the first look. More sources (names from the project) go into
// `cmpCandidates`, the one place that gathers them.
const CMP = { el: null, open: false, items: [], i: 0, a: 0, pre: '', shut: -1, idx: new WeakMap(), t: 0, raf: 0, busy: false, off: false, fkey: '' };
const CMP_MAX = 8, CMP_BIG = 20000, CMP_WIN = 2000;
const cmpW = /[\w$Ѐ-ӿ]/, cmpHead = /[A-Za-z_$Ѐ-ӿ]/, cmpRe = /[A-Za-z_$Ѐ-ӿ][\w$Ѐ-ӿ]*/g;
const CMP_BLOCK = ['pal', 'peek', 'df', 'rv', 'cm', 'gitView', 'ses', 'wPop'];   // a window over the code: no box

function cmpBuild(text, at) {                                                             // names of 3+ characters → the lines they stand on, sorted by lower case
  let a = 0, b = text.length, ln = 0;
  if (text.length > CMP_BIG * 8) {                                                        // a long file: only the window of ±2000 lines around the caret
    let n = 0, p = -1; while (n < CMP_BIG && (p = text.indexOf('\n', p + 1)) >= 0) n++;
    if (n >= CMP_BIG) {
      a = at; for (let k = 0; k <= CMP_WIN && a > 0; k++) a = text.lastIndexOf('\n', a - 1); a = Math.max(0, a + 1);
      b = at; for (let k = 0; k < CMP_WIN && b >= 0 && b < text.length; k++) b = text.indexOf('\n', b + 1); if (b < 0) b = text.length;
      for (let q = text.indexOf('\n'); q >= 0 && q < a; q = text.indexOf('\n', q + 1)) ln++;
    }
  }
  const map = new Map(); let m, p = a; cmpRe.lastIndex = a;
  while ((m = cmpRe.exec(text)) && m.index < b) {
    const w = m[0]; if (w.length < 3 || (m.index <= at && at <= m.index + w.length)) continue;   // the word being typed is not a name yet
    for (let q = text.indexOf('\n', p); q >= 0 && q < m.index; q = text.indexOf('\n', p)) { ln++; p = q + 1; }
    const e = map.get(w); if (!e) map.set(w, { w, lw: w.toLowerCase(), lines: [ln] }); else if (e.lines[e.lines.length - 1] !== ln) e.lines.push(ln);
  }
  return [...map.values()].sort((x, y) => x.lw < y.lw ? -1 : x.lw > y.lw ? 1 : 0);
}
function cmpIndex(d) {                                                                    // the index of a tab: the open file's is rebuilt when the typing rests, another tab's when its text changed
  const live = d === cur, text = live ? ta.value : d.text; let e = CMP.idx.get(d);
  if (!e || (!live && e.text !== text)) { e = { text, list: cmpBuild(text, live ? ta.selectionStart : (d.sel ? d.sel[0] : 0)) }; CMP.idx.set(d, e); }
  return e.list;
}
function cmpRange(list, lp, f) {                                                          // every entry that starts with lp: a binary search, then a walk
  let lo = 0, hi = list.length; while (lo < hi) { const m = (lo + hi) >> 1; if (list[m].lw < lp) lo = m + 1; else hi = m; }
  for (let k = lo, n = 0; k < list.length && n < 3000 && list[k].lw.startsWith(lp); k++, n++) f(list[k]);
}
function cmpNear(lines, ln) { let lo = 0, hi = lines.length; while (lo < hi) { const m = (lo + hi) >> 1; if (lines[m] < ln) lo = m + 1; else hi = m; }
  return Math.min(lo < lines.length ? lines[lo] - ln : 1e9, lo > 0 ? ln - lines[lo - 1] : 1e9); }
function cmpCandidates(pre, ln, skip) {                                                   // the sources in order: this file, then the other tabs
  const lp = pre.toLowerCase(), seen = new Set([pre, skip]), out = [];
  const take = (arr, src) => { for (const c of arr) { if (out.length >= CMP_MAX) return; if (!seen.has(c.w)) { seen.add(c.w); out.push({ w: c.w, src }); } } };
  const mine = []; cmpRange(cmpIndex(cur), lp, e => mine.push({ w: e.w, k: (e.w.startsWith(pre) ? 0 : 1e9) + cmpNear(e.lines, ln) }));
  take(mine.sort((x, y) => x.k - y.k || (x.w < y.w ? -1 : 1)), '');
  for (const d of order) {
    if (out.length >= CMP_MAX) break; if (d === cur) continue;
    const got = []; cmpRange(cmpIndex(d), lp, e => got.push({ w: e.w, k: e.w.startsWith(pre) ? 0 : 1 })); take(got.sort((x, y) => x.k - y.k), base(d.path));
  }
  return out;
}
function cmpInCode(l, col, st, lg) {                                                      // the line up to the caret, read as `scan` reads it: false inside a comment or a string
  const B0 = lg.block && lg.block[0], B1 = lg.block && lg.block[1], LC = lg.line;
  for (let i = 0; i < col;) {
    const ch = l.charCodeAt(i);
    if (st === 1) { if (l.startsWith(B1, i)) { st = 0; i += B1.length; } else i++; continue; }
    if (st === 2) { if (ch === 92) i += 2; else { if (ch === 96) st = 0; i++; } continue; }
    if (B0 && l.startsWith(B0, i)) { st = 1; i += B0.length; continue; }
    if (LC && l.startsWith(LC, i)) return false;
    if (lg.str && (ch === 39 || ch === 34)) { let j = i + 1, closed = false; while (j < col) { const c = l.charCodeAt(j); if (c === 92) { j += 2; continue; } j++; if (c === ch) { closed = true; break; } } if (!closed) return false; i = j; continue; }
    if (lg.tpl && ch === 96) { st = 2; i++; continue; }
    i++;
  }
  return st === 0;
}
function cmpClose() { if (CMP.raf) { cancelAnimationFrame(CMP.raf); CMP.raf = 0; } if (!CMP.open) return; CMP.open = false; CMP.items = []; if (CMP.el) CMP.el.classList.remove('on'); }
function cmpBlocked() { if (CMP.off || !cur || sess || document.activeElement !== ta) return true; for (const id of CMP_BLOCK) { const e = $(id); if (e && !e.hidden) return true; } return false; }
function cmpUpdate() {                                                                    // after an input: the word before the caret, and the box for it or none
  const s = ta.selectionStart; if (ta.selectionEnd !== s || cmpBlocked()) return cmpClose();
  const v = ta.value; let a = s; while (a > 0 && s - a < 64 && cmpW.test(v[a - 1])) a--;
  if (a === s) { CMP.shut = -1; return cmpClose(); }
  if (!cmpHead.test(v[a]) || s - a < 2 || CMP.shut === a) return cmpClose();
  const ln = lineAt(s), col = s - starts[ln]; if (col > LONG || !cmpInCode(v.slice(starts[ln], s), col, states[ln], lang)) return cmpClose();
  let z = s; while (z < v.length && z - s < 64 && cmpW.test(v[z])) z++;
  const pre = v.slice(a, s), items = cmpCandidates(pre, ln, v.slice(a, z)); if (!items.length) return cmpClose();
  const again = CMP.open && CMP.a === a; CMP.items = items; CMP.a = a; CMP.pre = pre; CMP.i = again ? Math.min(CMP.i, items.length - 1) : 0; CMP.open = true; CMP.ln = ln;
  if (!CMP.raf) CMP.raf = requestAnimationFrame(cmpPaint);
}
function cmpPaint() {                                                                     // in the frame: the rows, and the place under the word (above it at the bottom)
  CMP.raf = 0; if (!CMP.open) return;
  let el = CMP.el; if (!el) { el = CMP.el = document.createElement('div'); el.id = 'cmp'; el.setAttribute('role', 'listbox'); document.body.appendChild(el);
    el.addEventListener('mousedown', e => { e.preventDefault(); const r = e.target.closest('.cp-i'); if (r) { CMP.i = +r.dataset.i; cmpAccept(); } }); }
  const fk = CHW + ':' + LH; if (CMP.fkey !== fk) { CMP.fkey = fk; const cs = getComputedStyle(hl); for (const p of ['fontFamily', 'fontSize', 'fontWeight', 'letterSpacing', 'textTransform']) el.style[p] = cs[p]; el.style.setProperty('--ch', Math.round(LH * .92) + 'px'); }
  const n = CMP.pre.length;
  el.innerHTML = CMP.items.map((c, i) => `<div class="cp-i${i === CMP.i ? ' on' : ''}" data-i="${i}"><span><b>${esc(c.w.slice(0, n))}</b>${esc(c.w.slice(n))}</span>${c.src ? `<em>${esc(c.src)}</em>` : ''}</div>`).join('');
  const v = ta.value, ln = CMP.ln, r = edBody.getBoundingClientRect(), x0 = r.left + 16 + colX(lineText(ln, v), CMP.a - starts[ln]) - edBody.scrollLeft - 14, y0 = r.top + ln * LH - edBody.scrollTop;
  if (y0 + LH < r.top || y0 > r.bottom) return cmpClose();
  const h = el.offsetHeight, w = el.offsetWidth, y = y0 + LH + 4 + h > innerHeight - 6 ? y0 - h - 4 : y0 + LH + 4, x = Math.max(6, Math.min(x0, innerWidth - w - 6));
  el.style.transform = `translate(${Math.round(x)}px, ${Math.round(y)}px)`; el.classList.toggle('up', y < y0); el.classList.add('on');
}
function cmpAccept() {                                                                    // the picked name instead of the typed part: one step of undo
  const c = CMP.items[CMP.i], s = ta.selectionStart, a = CMP.a; cmpClose(); if (!c || !cur) return;
  const was = cur.hist[cur.hist.length - 1]; if (was) was.lock = true;
  CMP.busy = true; ta.setSelectionRange(a, s); insert(c.w); CMP.busy = false;
  const h = cur.hist[cur.hist.length - 1], at = a + c.w.length; ta.setSelectionRange(at, at); if (h) { h.s0 = [s, s]; h.s1 = [at, at]; h.lock = true; }
}
function cmpKey(e) {                                                                      // before every other handler, and only while the box is open
  if (!CMP.open || e.isComposing) return;
  const k = e.key, plain = !e.metaKey && !e.ctrlKey && !e.altKey && !e.shiftKey;
  if (plain && (k === 'ArrowDown' || k === 'ArrowUp')) { const n = CMP.items.length; CMP.i = (CMP.i + (k === 'ArrowDown' ? 1 : n - 1)) % n; if (!CMP.raf) CMP.raf = requestAnimationFrame(cmpPaint); }
  else if (plain && (k === 'Tab' || k === 'Enter')) cmpAccept();
  else if (plain && k === 'Escape') { CMP.shut = CMP.a; cmpClose(); }
  else { if (!(k.length === 1 && !e.metaKey && !e.ctrlKey && !e.altKey) && !/^(Shift|Alt|Meta|Control|CapsLock|Backspace|Process|Dead)$/.test(k)) cmpClose(); return; }   // a character or Backspace: the input that follows decides
  e.preventDefault(); e.stopImmediatePropagation();
}
addEventListener('keydown', cmpKey, true);
ta.addEventListener('input', e => {
  clearTimeout(CMP.t); CMP.t = setTimeout(() => { const d = cur, x = d && CMP.idx.get(d); if (x && x.text !== ta.value) CMP.idx.set(d, { text: ta.value, list: cmpBuild(ta.value, ta.selectionStart) }); }, 350);   // 350 ms of quiet: the open file's index again, if it has one
  if (CMP.busy || e.isComposing || (e.inputType !== 'insertText' && e.inputType !== 'deleteContentBackward')) return cmpClose();
  cmpUpdate();
});
ta.addEventListener('blur', () => { if (!CMP.busy) cmpClose(); });
ta.addEventListener('mousedown', cmpClose);
edBody.addEventListener('scroll', () => { if (CMP.open && !CMP.raf) CMP.raf = requestAnimationFrame(cmpPaint); }, { passive: true });
addEventListener('resize', cmpClose);
