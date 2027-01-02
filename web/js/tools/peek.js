'use strict';
// ---- peek: find something and look at it without leaving the line you are on ----
const pk = { scope: 'file', hits: [], sel: 0, seq: 0, t: 0, q: '', cache: new Map(), how: {}, view: '', k: 0 };   // view: 'over' while it stands over the code (find-over.js), 'km' at the rim of the disc in «камин» (kamin/find.js); k: which place of the line is chosen, there and in the ring (find-ring.js)
// the switches in the field (#pkHow): aa the case counts, ab whole words, re a pattern. One set for both searches, kept with the settings; read when the window
// opens (store.js loads after this file). «определение» does not read them: there it is always the whole name with its case
const pkOn = () => !$('peek').hidden || pk.view !== '';                                                            // the search is open, whatever its look
function peekHow(k) {
  if (k) { pk.how[k] = !pk.how[k]; lsSet('beacon-find', ['aa', 'ab', 're'].filter(x => pk.how[x])); pk.def = false; pk.at = null; }
  else { const on = lsGet('beacon-find', []); pk.how = {}; if (Array.isArray(on)) for (const x of on) pk.how[x] = true; }
  for (const b of $('pkHow').children) { const on = !!pk.how[b.dataset.how]; b.classList.toggle('on', on); b.setAttribute('aria-pressed', on); }
  if (k) peekRun(true);
}
// the line under the switches: over one of them what a click does, with the number of places (over the code: of lines) now and after it; else the names of those that are on
function peekTip() {
  if (pk.view === 'km') return;                                                              // there is no such line there
  const name = b => b.getAttribute('aria-label'), bs = [...$('pkHow').children], b = bs.find(x => x.dataset.how === pk.over);
  $('pkTip').classList.toggle('over', !!b); $('peek').classList.toggle('tip', !!b && RG.on); if (!b) { $('pkTip').textContent = bs.filter(x => pk.how[x.dataset.how]).map(name).join(' · '); return; }
  const each = pk.view !== 'over', count = how => { try { return pk.q ? peekFile(pk.q, how).reduce((n, h) => n + (each ? h.m.length : 1), 0) : 0; } catch (e) { return 0; } }, k = pk.over;
  const nums = pk.scope === 'file' ? `: ${count(pk.how)} → ${count({ ...pk.how, [k]: !pk.how[k] })}` : peekAfter(k);
  $('pkTip').innerHTML = `${name(b)}<b>${pk.how[k] ? 'выключить' : 'включить'}${nums}</b>`;
}
// across the project the number after the click is the server's: asked once for a switch, only while the mouse is on it. pk.nums is there only while the
// list answers the query and the switches as they are (peekRun drops it), so a late answer goes to a dropped map
function peekAfter(k) {
  const nums = pk.nums; if (!nums) return '';
  if (!nums.has(k)) {
    const how = { ...pk.how, [k]: !pk.how[k] }; nums.set(k, '');
    call('search', { text: pk.q, def: false, case: !!how.aa, whole: !!how.ab, re: !!how.re })
      .then(r => { nums.set(k, `${(r.hits || []).length}${r.truncated ? '+' : ''}`); if (pk.nums === nums) peekTip(); }, () => {});   // no answer or a wrong pattern: no numbers
  }
  const after = nums.get(k); return after && `: ${pk.hits.length}${pk.more ? '+' : ''} → ${after}`;
}
// a pattern as the server reads it (RE2, search.go) written for the page's RegExp with the flag u, which refuses \- and a lone { or }. Look-around and
// back-references exist only here: across the project they are a wrong pattern
const PEEK_POSIX = { alnum: '0-9A-Za-z', alpha: 'A-Za-z', ascii: '\\x00-\\x7F', blank: '\\t ', cntrl: '\\x00-\\x1F\\x7F', digit: '0-9', graph: '!-~', lower: 'a-z', print: ' -~',
  punct: '!-\\/:-@\\[-`{-~', space: '\\t\\n\\v\\f\\r ', upper: 'A-Z', word: '0-9A-Za-z_', xdigit: '0-9A-Fa-f' };
function peekSrc(q) {
  let out = '', set = false;
  for (let i = 0; i < q.length; i++) {
    const c = q[i], n = q[i + 1], rest = q.slice(i); let m;
    if (c === '\\' && !set && (n === 'A' || n === 'z')) { out += n === 'A' ? '^' : '$'; i++; }   // a line is searched at a time
    else if (c === '\\') {
      if ((m = /^\\([pPxu])(\{[^}]*\})/.exec(rest))) { out += '\\' + (m[1] === 'x' ? 'u' : m[1]) + m[2]; i += m[0].length - 1; }
      else { out += n && /[!"#%&',:;<=>@_`~-]/.test(n) && !(set && n === '-') ? n : c + (n || ''); i++; }
    }
    else if (set && (m = /^\[:(\^?)([a-z]+):\]/.exec(rest))) {                              // [[:alpha:]]; [:^alpha:] cannot be written inside a class here
      if (m[1] || !Object.hasOwn(PEEK_POSIX, m[2])) throw new SyntaxError('bad pattern');
      out += PEEK_POSIX[m[2]]; i += m[0].length - 1;
    }
    else if (set) { out += c; if (c === ']') set = false; }
    else if (c === '[') { set = true; m = /^\[(\^?)(\]?)/.exec(rest); out += '[' + m[1] + (m[2] && '\\]'); i += m[0].length - 1; }   // []a]: a ] first is a letter of the class
    else if (c === '{' && (m = /^\{\d+(,\d*)?\}/.exec(rest))) { out += m[0]; i += m[0].length - 1; }
    else if (rest.startsWith('(?P<')) { out += '(?<'; i += 3; }
    else out += '{}]'.includes(c) ? '\\' + c : c;
  }
  return out;
}
// what a line is searched with when whole words or a pattern are asked for; throws on a wrong pattern. The edges as \b, for letters of any script
function peekRx(q, how) {
  const W = '[\\p{L}\\p{N}_]', head = how.re && /^\(\?([ims]+)\)/.exec(q);                  // (?i) at the start is a flag here
  const src = how.re ? peekSrc(head ? q.slice(head[0].length) : q) : q.replace(/[\\^$.*+?()[\]{}|/]/g, '\\$&');
  const flags = [...new Set('gu' + (how.aa ? '' : 'i') + (head ? head[1] : ''))].join(''); new RegExp(src, flags);        // alone first: "a)(b" is wrong, also between the edges
  return new RegExp(how.ab ? `(?:(?<!${W})|(?!${W}))(?:${src})(?:(?!${W})|(?<!${W}))` : src, flags);
}
function peekOpen(scope, def) {
  if (!cur && scope === 'file') scope = 'proj';
  if (scope !== 'file' && toolStop(false, true)) return;
  pk.def = !!def; pk.at = def && cur ? { path: cur.path, line: caret()[0] + 1 } : null;   // the declaration the window was opened from
  const was = pkOn(), v = ta.value, a = ta.selectionStart, b = ta.selectionEnd, inTa = document.activeElement === ta, one = a !== b && b - a <= 80 && !v.slice(a, b).includes('\n');
  const km = scope === 'file' && !def && kmOn(), over = !km && scope === 'file' && (inTa ? one : pk.view === 'over');   // «камин»: its own field; else a word selected in the code: over the code, else the window
  if ((over || km) && pk.view === (km ? 'km' : 'over') && !inTa) { palette(false); $('pkIn').focus(); return $('pkIn').select(); }
  pk.scope = scope; palette(false); if (over || km) rgShow(false); $('peek').hidden = over || km; if (!km) kmFsShow(false, true); ovShow(over); if (km) kmFsShow(true);
  if (!was || document.activeElement !== $('pkIn')) {                                      // start from the selection, or the word under the caret
    const n = def && nameAt(); let w = n ? n.name : a !== b ? v.slice(a, b) : '';          // «определение»: the whole name, also when only a part of it is selected
    if (!w && cur) { let i = a, j = a; while (i > 0 && /[\w$]/.test(v[i - 1])) i--; while (j < v.length && /[\w$]/.test(v[j])) j++; w = v.slice(i, j); }
    if (w && !w.includes('\n') && w.length <= 80) $('pkIn').value = w;
  }
  peekHow(); $('pkIn').focus(); $('pkIn').select(); peekRun(true);
  if (over && pk.hits.length) { const h = pk.hits[pk.sel]; pk.k = Math.max(0, h.m.findIndex(m => starts[h.line - 1] + m[0] === a)); }
}
function peekScope() {                                                                      // file / project; the project is always in the window, and back from it the ring
  pk.scope = pk.scope === 'file' && online ? 'proj' : cur ? 'file' : 'proj'; if (pk.view === 'over' && pk.scope === 'proj') { ovShow(false); $('peek').hidden = false; }
  const km = pk.scope === 'file' && !pk.def && kmOn(); if (km !== (pk.view === 'km')) { if (km) rgShow(false); $('peek').hidden = km; kmFsShow(km, true); }   // «камин»: the file is searched from its own field
  peekRun(true); $('pkIn').focus();
}
function peekClose() { if (pk.view === 'over') return ovLeave(false); if (pk.view === 'km') return kmFsLeave(); $('peek').hidden = true; rgShow(false); kmFsText(); pk.press = null; clearTimeout(pk.t); pk.seq++; if (cur) ta.focus({ preventScroll: true }); }
// the lines of the open buffer with q, saved or not: one entry for a line, m: its places, 200 of them at most (a pressed file); col, n: the first one. Throws on a wrong pattern
function peekFile(q, how) {
  const hits = [], v = ta.value, end = ln => ln + 1 < nLines ? starts[ln + 1] - 1 : v.length;
  const put = (ln, m) => hits.push({ path: cur.path, line: ln + 1, col: m[0][0], n: m[0][1] - m[0][0], m });
  if (how.ab || how.re) {                                                                  // line by line, as the server does: ^ and $ are the edges of a line
    const rx = peekRx(q, how);
    for (let ln = 0; ln < nLines; ln++) { const m = []; for (const x of v.slice(starts[ln], end(ln)).matchAll(rx)) { if (x[0]) m.push([x.index, x.index + x[0].length]); if (m.length === 200) break; } if (m.length) put(ln, m); }
    return hits;
  }
  const hay = how.aa ? v : v.toLowerCase(); if (!how.aa) q = q.toLowerCase(); let from = 0, at;
  while ((at = hay.indexOf(q, from)) >= 0) {
    const ln = lineAt(at), b = starts[ln], e = end(ln), m = [];
    for (; at >= 0 && at < e && m.length < 200; at = hay.indexOf(q, at + q.length)) m.push([at - b, at - b + q.length]);
    put(ln, m); from = e;
  }
  return hits;
}
const peekWhere = () => pk.scope === 'file' ? 'в файле' : pk.def ? 'определение' : 'в проекте';
function peekRun(now) {
  const q = $('pkIn').value, seq = ++pk.seq; pk.q = q; pk.k = 0; pk.nums = null; clearTimeout(pk.t);
  if (pk.view === 'over') $('pkScope').textContent = peekWhere();                        // in the window rgRows writes it, with the list
  const how = pk.how, wrong = on => { pk.bad = on; $('peek').classList.toggle('bad', on); $('pkIn').setAttribute('aria-invalid', on); }; wrong(false);
  if (q.length < (pk.scope === 'file' ? 1 : 2)) { pk.hits = []; pk.note = q ? 'ещё символ…' : 'что ищем?'; pk.sel = 0; return peekPaint(); }
  if (pk.scope === 'file') {                                                               // the open buffer, saved or not
    let hits; try { hits = peekFile(q, how); } catch (e) { wrong(true); pk.hits = []; pk.note = 'в выражении ошибка'; return peekPaint(); }
    pk.hits = hits; pk.note = hits.length ? '' : 'ничего не нашлось'; pk.sel = 0; pk.more = false;
    if (hits.length) { const c = caret()[0] + 1, i = hits.findIndex(h => h.line >= c); pk.sel = i < 0 ? 0 : i; if (pk.view === 'km') kmFsNear(); }       // start from the match nearest below the caret
    return peekPaint();
  }
  if (!RG.on || pk.hits.length && pk.hits[0].m) pk.hits = [];                              // the lines of the file, or of the window closed before, are no answer here
  pk.note = 'ищу…'; pk.cache.clear(); if (!pk.hits.length) peekPaint();                  // each search reads the files afresh: they may have changed on disk
  pk.t = setTimeout(async () => {
    try { const r = await call('search', { text: q, def: !!pk.def, case: !!how.aa, whole: !!how.ab, re: !!how.re }); if (seq !== pk.seq) return; pk.hits = (r.hits || []).map(peekUnits); pk.note = pk.hits.length ? '' : 'в проекте не найдено'; pk.more = r.truncated; pk.sel = 0; pk.nums = new Map();
      if (pk.def && pk.at) { const a = pk.at, i = pk.hits.findIndex(h => h.def && h.path === a.path && h.line === a.line); if (i >= 0) pk.sel = i; } }   // opened from a declaration: that declaration is the selected row
    catch (e) { if (seq !== pk.seq) return; pk.hits = []; wrong(e.message === 'bad pattern'); pk.note = pk.bad ? 'в выражении ошибка' : e.message === 'unknown command' ? 'сервер старой версии: перезапустите его' : ERR[e.message] || e.message; }
    peekPaint();
  }, now ? 0 : 200);
}
function peekPaint() {
  if (pk.view === 'over') return ovPaint(); if (pk.view === 'km') return kmFsPaint();
  rgShow(true); $('pkList').innerHTML = rgRows(); peekTip(); peekShow();
}
function peekStep(d) { if (!pk.hits.length) return; if (pk.view === 'km') return kmFsStep(d); if (RG.on) rgStep(d); else { pk.sel = (pk.sel + d + pk.hits.length) % pk.hits.length; pk.k = 0; } peekPaint(); }
// what the preview was built for (pk.made): an open file, its text, the line and the look, not the query. While a word is typed they mostly stay, so the same
// code is not painted and laid out again: it only goes back to the place it was given (made.top). Closing, a resize and the fonts' arrival forget it
// the found places lit in the lines of the code, without building them again: only the lines whose places changed. html is painted, so the letters are
// counted past its tags and a mark never crosses one; data-k: which place of the line it is of
function peekLit(html, m) {
  let out = '', at = 0, k = 0, on = -1;
  for (const t of html.match(/<[^>]*>|&[a-z]+;|[^]/g) || []) {
    if (t.length > 1 && t[0] === '<') { if (on >= 0) { out += '</mark>'; on = -1; } out += t; continue; }
    while (k < m.length && at >= m[k][1]) k++;
    const hit = k < m.length && at >= m[k][0] ? k : -1; if (hit !== on) { out += (on >= 0 ? '</mark>' : '') + (hit >= 0 ? `<mark data-k="${hit}">` : ''); on = hit; } out += t; at++;
  }
  return on >= 0 ? out + '</mark>' : out;
}
const peekLine = (l, L) => l.length > 600 ? esc(l.slice(0, 600)) + '…' : paint(l, 0, L) || ' ';
// the places of an entry in its line l: across the project the server gives one, in characters; none if the text has changed since the search
function peekPlaces(h, l) { if (h.m) return h.m; const a = u16At(l, h.rc), was = h.text.slice(h.at, h.at + h.n); return was && l.startsWith(was, a) ? [[a, a + u16At(l.slice(a), h.rn)]] : []; }
// the lines of the code (pk.lines) with places in them: the number of the line -> its places
function peekFound() {
  const now = new Map(), end = pk.from + pk.lines.length; for (const h of pk.hits) if (h.path === pk.path && h.line >= pk.from && h.line < end) now.set(h.line, peekPlaces(h, pk.lines[h.line - pk.from])); return now;
}
// the code stays, the places in it have changed
function peekMarks() {
  const now = peekFound(), el = $('pkPrev'), L = langOf(pk.path);
  for (const ln of new Set([...pk.lit.keys(), ...now.keys()])) {
    const m = now.get(ln), k = m ? m.join() : ''; if (k === (pk.lit.get(ln) || '')) continue;
    const html = peekLine(pk.lines[ln - pk.from], L); el.children[ln - pk.from].innerHTML = k ? peekLit(html, m) : html; if (k) pk.lit.set(ln, k); else pk.lit.delete(ln);
  }
}
// the place itself: the found line in the middle, the rest of the file within a scroll. Every way out ends in rgBuilt: true, the code on the page is of the chosen place
async function peekShow() {
  const h = pk.hits[pk.sel], el = $('pkPrev'), seq = pk.seq, cut = h ? h.path.lastIndexOf('/') + 1 : 0;
  $('pkPath').innerHTML = h ? '\u200e' + esc(h.path.slice(0, cut)) + `<b>${esc(h.path.slice(cut))}</b>` : ''; if (!h) { pk.made = null; el.innerHTML = ''; return rgBuilt(false); }
  const d = docs.get(h.path), text = d ? d === cur ? ta.value : d.text : seq, key = [h.path, themeI, synAt()].join('\n'), m = pk.made;     // a file that is not open is as it was read for this search
  if (m && m.key === key && m.text === text && (m.line === h.line || h.line >= m.a && h.line <= m.z)) {                                 // the code is here already: only the mark of the line and the places move
    if (m.line !== h.line) { const was = el.querySelector('.hit'); if (was) was.classList.remove('hit'); el.children[h.line - pk.from].classList.add('hit'); m.line = h.line; m.top = rgTop(h.line); }
    peekMarks(); el.scrollTop = m.top; el.scrollLeft = 0; return rgBuilt(true);
  }
  let from, lines, to, last;
  if (d) { const all = text.split('\n'); from = Math.max(1, h.line - 120); lines = all.slice(from - 1, h.line + 120); to = from + lines.length - 1; last = to === all.length; }
  else {
    const at = h.path + ':' + h.line; let r = pk.cache.get(at);
    if (!r) {
      rgBuilt(false);
      try { r = await call('peek', { path: h.path, line: h.line }); }
      catch (e) { if (seq === pk.seq && pk.hits[pk.sel] === h) { pk.made = null; el.innerHTML = '<span class="q" data-n="">не удалось прочитать файл</span>'; el.classList.add('t0', 'b0'); rgBuilt(false); } return; }
      if (seq !== pk.seq) return; if (pk.cache.size > 60) pk.cache.clear(); pk.cache.set(at, r); if (pk.hits[pk.sel] !== h) return;
    }
    from = r.from; lines = r.lines; to = from + lines.length - 1; last = to < h.line + 120;
  }
  const L = langOf(h.path), made = pk.made = { key, text, top: 0, line: h.line, a: from > 1 ? from + 60 : 1, z: last ? to : to - 60 };   // a…z: the lines that can be chosen with code enough round them
  pk.path = h.path; pk.from = from; pk.lines = lines;                                      // the text as read, for the pocket (tools/pocket.js): the preview cuts long lines
  const now = peekFound(); pk.lit = new Map();                                              // a line is painted once, with its places at once
  el.innerHTML = lines.map((l, i) => {
    const ln = from + i, m = now.get(ln), k = m ? m.join() : '', html = peekLine(l, L); if (k) pk.lit.set(ln, k);
    return `<span class="q${ln === h.line ? ' hit' : ''}" data-n="${ln}">${k ? peekLit(html, m) : html}</span>`;
  }).join('');
  const centre = () => { if (el.querySelector('.hit')) el.scrollTop = rgTop(h.line); made.top = el.scrollTop; };
  el.scrollLeft = 0; centre(); rgBuilt(true); requestAnimationFrame(() => { if (pk.made === made && made.line === h.line) centre(); });   // again once the layout has settled (fonts, a window that has just appeared)
}
// the server counts places in characters, the page in UTF-16 units, where an emoji takes two: k characters from the start of s, in units
const u16At = (s, k) => { let i = 0; while (k-- > 0 && i < s.length) i += s.codePointAt(i) > 0xffff ? 2 : 1; return i; };
function peekUnits(h) { const at = u16At(h.text, h.at); return { ...h, at, n: u16At(h.text.slice(at), h.n), rc: h.col, rn: h.n }; }   // rc, rn: the place in characters, for the line itself
async function peekGo() {
  const h = pk.hits[pk.sel], k = pk.k; if (!h) return; if (pk.view === 'over') return ovLeave(true); if (pk.view === 'km') return kmFsLeave(); peekClose(); await openFile(h.path);
  if (cur && cur.path === h.path) {
    gotoLine(h.line); const b = starts[h.line - 1], line = ta.value.slice(b, h.line < nLines ? starts[h.line] : ta.value.length);
    const at = peekPlaces(h, line), m = at[k] || at[0]; if (m) { ta.setSelectionRange(b + m[0], b + m[1]); draw(); }   // no place: the file has changed, the caret is at the line
  }
}
$('pkIn').addEventListener('input', () => { pk.def = false; pk.at = null; peekRun(false); });
// while Cmd/Ctrl is down, the name under the pointer shows that it can be followed; keywords and words in strings and comments are not names
const jl = document.createElement('div'); jl.id = 'jl'; jl.hidden = true; edIn.appendChild(jl); let jm = null;
function jumpHint(modDown) {
  let hit = null;
  if (modDown && jm && cur && document.elementFromPoint(jm[0], jm[1]) === ta) {
    const r = ta.getBoundingClientRect(), cs = getComputedStyle(ta), pl = parseFloat(cs.paddingLeft) || 0, tab = +cs.tabSize || 4, ln = lineOf(Math.floor((jm[1] - r.top) / LH)), vx = (jm[0] - r.left - pl) / CHW;
    if (ln >= 0 && ln < nLines && vx >= 0) {
      const a = starts[ln], line = ta.value.slice(a, ln + 1 < nLines ? starts[ln + 1] - 1 : ta.value.length); let col = 0, i = 0; const vcol = [];
      for (; i < line.length; i++) { vcol.push(col); col += line[i] === '\t' ? tab - col % tab : 1; } vcol.push(col);
      i = vcol.findIndex((c, k) => vx >= c && vx < (vcol[k + 1] === undefined ? c : vcol[k + 1]));
      if (i >= 0 && /[\w$]/.test(line[i] || '')) { let s0 = i, e0 = i + 1; while (s0 > 0 && /[\w$]/.test(line[s0 - 1])) s0--; while (e0 < line.length && /[\w$]/.test(line[e0])) e0++; if (!/^\d/.test(line.slice(s0, e0)) && codeWord(a + s0, a + e0)) hit = { ln, x: pl + vcol[s0] * CHW, w: (vcol[e0] - vcol[s0]) * CHW }; }
    }
  }
  hero.classList.toggle('jump', !!hit); jl.hidden = !hit;
  if (hit) { jl.style.left = hit.x + 'px'; jl.style.top = (rowOf(hit.ln) + 1) * LH - Math.max(2, Math.round(LH * .16)) + 'px'; jl.style.width = hit.w + 'px'; }
}
ta.addEventListener('mousemove', e => { jm = [e.clientX, e.clientY]; if (e.metaKey || e.ctrlKey || !jl.hidden) jumpHint((e.metaKey || e.ctrlKey) && !e.altKey); });
ta.addEventListener('mouseleave', () => { jm = null; jumpHint(false); });
addEventListener('keydown', e => { if (e.key === 'Meta' || e.key === 'Control') jumpHint(true); });
addEventListener('keyup', e => { if (e.key === 'Meta' || e.key === 'Control') jumpHint(false); });
addEventListener('blur', () => jumpHint(false));
edBody.addEventListener('scroll', () => { if (!jl.hidden) jumpHint(true); }, { passive: true });
ta.addEventListener('click', e => { if ((e.metaKey || e.ctrlKey) && !e.altKey && nameAt()) defOpen(); });   // Cmd+click (Ctrl+click off a Mac: there it is the context menu) on a name: what it is. The right half of the last letter leaves the caret just after it; nameAt still takes that name
$('pkIn').addEventListener('keydown', e => {
  const box = pk.view ? edBody : $('pkPrev'), lh = () => pk.view ? LH : RG.g.lh;
  if ((e.key === 'ArrowDown' || e.key === 'ArrowUp') && e.shiftKey) { e.preventDefault(); box.scrollTop += (e.key === 'ArrowDown' ? 3 : -3) * lh(); }
  else if (e.key === 'PageDown' || e.key === 'PageUp') { e.preventDefault(); box.scrollTop += (e.key === 'PageDown' ? 1 : -1) * box.clientHeight * .8; }
  else if (e.key === 'ArrowDown' || e.key === 'ArrowUp') { e.preventDefault(); peekStep(e.key === 'ArrowDown' ? 1 : -1); }
  else if (e.key === 'Enter') { e.preventDefault(); if (pk.view === 'km') peekStep(e.shiftKey ? -1 : 1); else peekGo(); }
  else if (e.key === 'Tab') { e.preventDefault(); peekScope(); }
  else if (e.key === 'Escape') { e.preventDefault(); peekClose(); }
});
// the first press chooses, and the list of the ring moves under the mouse: the second one goes to what the first pressed, not to what is there now
$('pkList').addEventListener('mousedown', e => {
  if (e.detail === 2 && pk.press) { e.preventDefault(); const i = pk.hits.indexOf(pk.press[0]); if (i >= 0) { pk.sel = i; pk.k = pk.press[1]; } return peekGo(); }
  const r = e.target.closest('.pr[data-i]'); pk.press = null; if (!r) return; e.preventDefault(); [pk.sel, pk.k] = RG.list[+r.dataset.i]; pk.press = [pk.hits[pk.sel], pk.k]; peekPaint(); $('pkIn').focus();
});
// twice on a line of the code, any line: the window is closed, the editor is at that line; on a line found, at its place. One click and a selection are the browser's own (the pocket takes it)
$('pkPrev').addEventListener('dblclick', async e => {
  const q = e.target.closest('.q'), line = q && +q.dataset.n, path = pk.path; if (!line) return; const i = pk.hits.findIndex(h => h.path === path && h.line === line), m = e.target.closest('mark');
  if (i >= 0) { pk.k = m ? +m.dataset.k : i === pk.sel ? pk.k : 0; pk.sel = i; return peekGo(); }
  peekClose(); await openFile(path); if (cur && cur.path === path) gotoLine(line);
});
$('pkScope').addEventListener('click', peekScope);
$('pkHow').addEventListener('mousedown', e => e.preventDefault());                         // the focus stays in the field
$('pkHow').addEventListener('pointerover', e => { const b = e.target.closest('[data-how]'); const k = b ? b.dataset.how : ''; if (k === pk.over) return; pk.over = k; peekTip(); });   // the same switch: from one part of its drawing to another
$('pkHow').addEventListener('pointerleave', () => { pk.over = ''; peekTip(); });
$('pkHow').addEventListener('click', e => { const b = e.target.closest('[data-how]'); if (b) { peekHow(b.dataset.how); $('pkIn').focus(); } });

$('pkX').addEventListener('click', peekClose);
