'use strict';
// ---- peek: find something and look at it without leaving the line you are on ----
const pk = { scope: 'file', hits: [], sel: 0, seq: 0, t: 0, q: '', cache: new Map(), how: {}, view: '', k: 0 };   // view: 'over' while it stands over the code (find-over.js); k: which place of the line is chosen, there and in the ring (find-ring.js)
// the switches in the field (#pkHow): aa the case counts, ab whole words, re a pattern. One set for both searches, kept with the settings; read when the window
// opens (store.js loads after this file). «определение» does not read them: there it is always the whole name with its case
const pkOn = () => !$('peek').hidden || pk.view === 'over';                                                       // the search is open, whatever its look
function peekHow(k) {
  if (k) { pk.how[k] = !pk.how[k]; lsSet('beacon-find', ['aa', 'ab', 're'].filter(x => pk.how[x])); pk.def = false; pk.at = null; }
  else { const on = lsGet('beacon-find', []); pk.how = {}; if (Array.isArray(on)) for (const x of on) pk.how[x] = true; }
  for (const b of $('pkHow').children) { const on = !!pk.how[b.dataset.how]; b.classList.toggle('on', on); b.setAttribute('aria-pressed', on); }
  if (k) peekRun(true);
}
// the line under the switches: over one of them what a click does, with the number of places (over the code: of lines) now and after it; else the names of those that are on
function peekTip() {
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
  const over = scope === 'file' && (inTa ? one : pk.view === 'over');                      // a word selected in the code: over the code, else the window
  if (over && pk.view === 'over' && !inTa) { palette(false); $('pkIn').focus(); return $('pkIn').select(); }
  pk.scope = scope; palette(false); if (over) rgShow(false); $('peek').hidden = over; ovShow(over);
  if (!was || document.activeElement !== $('pkIn')) {                                      // start from the selection, or the word under the caret
    let w = a !== b ? v.slice(a, b) : '';
    if (!w && cur) { let i = a, j = a; while (i > 0 && /[\w$]/.test(v[i - 1])) i--; while (j < v.length && /[\w$]/.test(v[j])) j++; w = v.slice(i, j); }
    if (w && !w.includes('\n') && w.length <= 80) $('pkIn').value = w;
  }
  peekHow(); $('pkIn').focus(); $('pkIn').select(); peekRun(true);
  if (over && pk.hits.length) { const h = pk.hits[pk.sel]; pk.k = Math.max(0, h.m.findIndex(m => starts[h.line - 1] + m[0] === a)); }
}
function peekScope() {                                                                      // file / project; the project is always in the window, and back from it the ring
  pk.scope = pk.scope === 'file' && online ? 'proj' : cur ? 'file' : 'proj'; if (pk.view === 'over' && pk.scope === 'proj') { ovShow(false); $('peek').hidden = false; }
  peekRun(true); $('pkIn').focus();
}
function peekClose() { if (pk.view === 'over') return ovLeave(false); $('peek').hidden = true; rgShow(false); pk.press = null; clearTimeout(pk.t); pk.seq++; pk.made = null; if (cur) ta.focus({ preventScroll: true }); }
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
function peekRun(now) {
  const q = $('pkIn').value, seq = ++pk.seq; pk.q = q; pk.k = 0; pk.nums = null; clearTimeout(pk.t);
  $('pkScope').textContent = pk.scope === 'file' ? 'в файле' : pk.def ? 'определение' : 'в проекте';
  const how = pk.how, wrong = on => { pk.bad = on; $('peek').classList.toggle('bad', on); $('pkIn').setAttribute('aria-invalid', on); }; wrong(false);
  if (q.length < (pk.scope === 'file' ? 1 : 2)) { pk.hits = []; pk.note = q ? 'ещё символ…' : 'что ищем?'; pk.sel = 0; return peekPaint(); }
  if (pk.scope === 'file') {                                                               // the open buffer, saved or not
    let hits; try { hits = peekFile(q, how); } catch (e) { wrong(true); pk.hits = []; pk.note = 'в выражении ошибка'; return peekPaint(); }
    pk.hits = hits; pk.note = hits.length ? '' : 'ничего не нашлось'; pk.sel = 0; pk.more = false;
    if (hits.length) { const c = caret()[0] + 1, i = hits.findIndex(h => h.line >= c); pk.sel = i < 0 ? 0 : i; }       // start from the match nearest below the caret
    return peekPaint();
  }
  if (pk.hits.length && pk.hits[0].m) pk.hits = [];                                        // the lines of the file are no answer here
  pk.note = 'ищу…'; pk.cache.clear(); if (!pk.hits.length) peekPaint();                  // each search reads the files afresh: they may have changed on disk
  pk.t = setTimeout(async () => {
    try { const r = await call('search', { text: q, def: !!pk.def, case: !!how.aa, whole: !!how.ab, re: !!how.re }); if (seq !== pk.seq) return; pk.hits = (r.hits || []).map(peekUnits); pk.note = pk.hits.length ? '' : 'в проекте не найдено'; pk.more = r.truncated; pk.sel = 0; pk.nums = new Map();
      if (pk.def && pk.at) { const a = pk.at, i = pk.hits.findIndex(h => h.def && h.path === a.path && h.line === a.line); if (i >= 0) pk.sel = i; } }   // opened from a declaration: that declaration is the selected row
    catch (e) { if (seq !== pk.seq) return; pk.hits = []; wrong(e.message === 'bad pattern'); pk.note = pk.bad ? '' : e.message === 'unknown command' ? 'сервер старой версии: перезапустите его' : ERR[e.message] || e.message; }
    peekPaint();
  }, now ? 0 : 200);
}
function peekPaint() {
  if (pk.view === 'over') return ovPaint();
  const po = pk.scope === 'proj', many = po ? new Set(pk.hits.map(h => h.path)).size : 0; $('peek').classList.toggle('po', po); rgShow(!po);   // across the project: paths only, the code is on the right; in the file: the ring, the number in it is written by rgRows
  if (po) $('pkCount').textContent = pk.bad ? ERR['bad pattern'] : pk.hits.length ? `${pk.sel + 1} из ${pk.hits.length}${pk.more ? '+' : ''} · файлов ${many}` : '';
  $('pkList').innerHTML = !po ? rgRows() : !pk.hits.length ? `<div class="pr none">${esc(pk.note || '')}</div>` : peekPaths();
  const on = po && $('pkList').querySelector('.on'); if (on) on.scrollIntoView({ block: 'nearest' });
  peekTip(); peekShow(); if (!po) rgBuilt();
}
function peekStep(d) { if (!pk.hits.length) return; if (RG.on) rgStep(d); else { pk.sel = (pk.sel + d + pk.hits.length) % pk.hits.length; pk.k = 0; } peekPaint(); }
// the rows of a search across the project: the whole path and the line, nothing else. A path that does not fit goes on to the next line after a slash;
// past five lines it loses folders from the left, at a slash, so the file name and the line stay in sight
function peekPaths() {
  const box = $('pkList'), cs = getComputedStyle(box), font = `${cs.fontWeight} ${cs.fontSize} ${cs.fontFamily}`, room = box.clientWidth - 23, key = font + '|' + room;
  if (pk.lay !== key) { pk.lay = key; pk.rows = new Map(); pk.tw = new Map(); }
  const cx = peekPaths.cx || (peekPaths.cx = document.createElement('canvas').getContext('2d')); cx.font = font; const ls = parseFloat(cs.letterSpacing) || 0;
  const tw = t => { let w = pk.tw.get(t); if (w === undefined) { w = cx.measureText(t).width + ls * [...t].length; pk.tw.set(t, w); } return w; };
  const fold = units => { const out = [[]]; let w = 0; for (const u of units) { const uw = tw(u); if (w && w + uw > room) { out.push([]); w = 0; } out[out.length - 1].push(u); w += uw; } return out; };
  const row = h => {
    const k = h.path + ':' + h.line + (h.def ? '!' : ''); let html = pk.rows.get(k); if (html) return html;
    const segs = h.path.split('/'), tail = ':' + h.line, units = segs.map((s, i) => i < segs.length - 1 ? s + '/' : s + tail + (h.def ? ' ◆' : '')); let lines = fold(units);
    const tall = ls => ls.reduce((n, l) => { const t = l.join(''), k = [...t].length, per = Math.max(1, Math.floor(room / (tw(t) / k))); return n + (l.length === 1 && tw(t) > room ? Math.ceil(k / per) : 1); }, 0);   // a name wider than the column breaks between letters: as many lines as it takes
    for (let cut = 1; tall(lines) > 5 && cut < units.length; cut++) lines = fold(['…/'].concat(units.slice(cut)));
    html = lines.map((l, n) => { const last = n === lines.length - 1, dir = (last ? l.slice(0, -1) : l).join(''), wide = l.length === 1 && tw(l[0]) > room;
      return `<span class="pl${wide ? ' brk' : ''}">${dir ? `<i>${esc(dir)}</i>` : ''}${last ? `<b>${esc(segs[segs.length - 1])}</b><u>${tail}</u>` : ''}</span>`; }).join('');
    pk.rows.set(k, html); return html;
  };
  return pk.hits.map((h, i) => `<div class="pr po${i === pk.sel ? ' on' : ''}${h.def ? ' def' : ''}${i && pk.hits[i - 1].path === h.path ? ' same' : ''}" data-i="${i}"><span class="w">${row(h)}</span></div>`).join('');
}
addEventListener('resize', () => { pk.made = null; if (!pkOn()) return; if (RG.on) rgResize(); peekPaint(); });
if (document.fonts && document.fonts.ready) document.fonts.ready.then(() => { pk.lay = ''; pk.made = null; if (RG.on) rgGeo(); if (pkOn()) peekPaint(); });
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
function peekMarks() {
  const now = new Map(), el = $('pkPrev'), end = pk.from + pk.lines.length, L = langOf(cur.path); for (const h of pk.hits) if (h.line >= pk.from && h.line < end) now.set(h.line, h.m);
  for (const ln of new Set([...pk.lit.keys(), ...now.keys()])) {
    const m = now.get(ln), k = m ? m.join() : ''; if (k === (pk.lit.get(ln) || '')) continue;
    const html = peekLine(pk.lines[ln - pk.from], L); el.children[ln - pk.from].innerHTML = m ? peekLit(html, m) : html; if (m) pk.lit.set(ln, k); else pk.lit.delete(ln);
  }
}
async function peekShow() {                                                                // the place itself: the found line in the middle, the rest of the file within a scroll
  const h = pk.hits[pk.sel], el = $('pkPrev'), seq = pk.seq; const cut = h ? h.path.lastIndexOf('/') + 1 : 0;
  if (h && RG.on) $('pkPath').innerHTML = '\u200e' + esc(h.path.slice(0, cut)) + `<b>${esc(h.path.slice(cut))}</b>`; else $('pkPath').textContent = h ? '\u200e' + h.path : ''; if (!h) { pk.made = null; el.innerHTML = ''; return; }
  let from, lines, made = null; const d = docs.get(h.path);
  if (d) {
    const text = d === cur ? ta.value : d.text, key = [h.path, themeI, synI, RG.on].join('\n'), m = pk.made, same = m && m.key === key && m.text === text;
    if (same && RG.on && m.line !== h.line && h.line >= m.a && h.line <= m.z) {             // another line of the code that is here already: only the mark of the line and the place move
      el.querySelector('.hit').classList.remove('hit'); const hit = el.children[h.line - pk.from]; hit.classList.add('hit'); peekMarks(); m.line = h.line; m.top = rgTop(h.line);
    }
    if (same && m.line === h.line) { if (RG.on) peekMarks(); el.scrollTop = m.top; el.scrollLeft = 0; return; }
    const all = text.split('\n'); from = Math.max(1, h.line - 120); lines = all.slice(from - 1, h.line + 120);
    const to = from + lines.length - 1; made = { key, text, top: 0, line: h.line, a: from > 1 ? from + 60 : 1, z: to < all.length ? to - 60 : to };   // a…z: the lines that can be chosen with code enough round them
  }
  else {
    const key = h.path + ':' + h.line; let r = pk.cache.get(key);
    if (!r) { try { r = await call('peek', { path: h.path, line: h.line }); pk.cache.set(key, r); if (pk.cache.size > 60) pk.cache.clear(); } catch (e) { if (seq === pk.seq && pk.hits[pk.sel] === h) pk.made = null, el.innerHTML = `<span class="q" data-n="">не удалось прочитать файл</span>`; return; } }
    if (seq !== pk.seq || pk.hits[pk.sel] !== h) return; from = r.from; lines = r.lines;
  }
  const L = langOf(h.path), pad = RG.on ? '' : '<span class="q" data-n=""> </span>'.repeat(11);   // across the project blank lines at both ends, so the first and the last line can reach the middle too; in the file they stand at the edge
  pk.made = made; pk.from = from; pk.lines = lines;                                        // the text as read, for the pocket (tools/pocket.js): the preview cuts long lines
  el.innerHTML = pad + lines.map((l, i) => `<span class="q${from + i === h.line ? ' hit' : ''}" data-n="${from + i}">${peekLine(l, L)}</span>`).join('') + pad; pk.lit = new Map(); if (RG.on) peekMarks();
  const centre = () => { const hit = el.querySelector('.hit'); if (!hit) return; if (RG.on) { el.scrollTop = rgTop(h.line); return; } const a = el.getBoundingClientRect(), b = hit.getBoundingClientRect(); el.scrollTop += b.top - a.top - (a.height - b.height) / 2; };
  el.scrollLeft = 0; centre(); if (made) made.top = el.scrollTop;
  requestAnimationFrame(() => { if (made && pk.made === made || seq === pk.seq && pk.hits[pk.sel] === h) { centre(); if (made) made.top = el.scrollTop; } });   // again once the layout has settled (fonts, a window that has just appeared)
}
// the server counts places in characters, the page in UTF-16 units, where an emoji takes two: k characters from the start of s, in units
const u16At = (s, k) => { let i = 0; while (k-- > 0 && i < s.length) i += s.codePointAt(i) > 0xffff ? 2 : 1; return i; };
function peekUnits(h) { const at = u16At(h.text, h.at); return { ...h, at, n: u16At(h.text.slice(at), h.n), rc: h.col, rn: h.n }; }   // rc, rn: the place in characters, for the line itself
async function peekGo() {
  const h = pk.hits[pk.sel], k = pk.k; if (!h) return; if (pk.view === 'over') return ovLeave(true); peekClose(); await openFile(h.path);
  if (cur && cur.path === h.path) {
    gotoLine(h.line); const b = starts[h.line - 1], line = ta.value.slice(b, h.line < nLines ? starts[h.line] : ta.value.length);
    const m = h.m && (h.m[k] || h.m[0]), c = m ? m[0] : u16At(line, h.rc), n = m ? m[1] - m[0] : u16At(line.slice(c), h.rn);
    ta.setSelectionRange(b + c, b + c + n); draw();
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
  const box = pk.view === 'over' ? edBody : $('pkPrev'), lh = pk.view === 'over' ? LH : RG.on ? RG.g.lh : 19;
  if ((e.key === 'ArrowDown' || e.key === 'ArrowUp') && e.shiftKey) { e.preventDefault(); box.scrollTop += (e.key === 'ArrowDown' ? 3 : -3) * lh; }
  else if (e.key === 'PageDown' || e.key === 'PageUp') { e.preventDefault(); box.scrollTop += (e.key === 'PageDown' ? 1 : -1) * box.clientHeight * .8; }
  else if (e.key === 'ArrowDown' || e.key === 'ArrowUp') { e.preventDefault(); peekStep(e.key === 'ArrowDown' ? 1 : -1); }
  else if (e.key === 'Enter') { e.preventDefault(); peekGo(); }
  else if (e.key === 'Tab') { e.preventDefault(); peekScope(); }
  else if (e.key === 'Escape') { e.preventDefault(); peekClose(); }
});
// the first press chooses, and the list of the ring moves under the mouse: the second one goes to what the first pressed, not to what is there now
$('pkList').addEventListener('mousedown', e => {
  if (e.detail === 2 && pk.press) { e.preventDefault(); const i = pk.hits.indexOf(pk.press[0]); if (i >= 0) { pk.sel = i; pk.k = pk.press[1]; } return peekGo(); }
  const r = e.target.closest('.pr[data-i]'); pk.press = null; if (!r) return; e.preventDefault(); [pk.sel, pk.k] = RG.on ? RG.list[+r.dataset.i] : [+r.dataset.i, 0]; pk.press = [pk.hits[pk.sel], pk.k]; peekPaint(); $('pkIn').focus();
});
$('pkScope').addEventListener('click', peekScope);
$('pkHow').addEventListener('mousedown', e => e.preventDefault());                         // the focus stays in the field
$('pkHow').addEventListener('pointerover', e => { const b = e.target.closest('[data-how]'); const k = b ? b.dataset.how : ''; if (k === pk.over) return; pk.over = k; peekTip(); });   // the same switch: from one part of its drawing to another
$('pkHow').addEventListener('pointerleave', () => { pk.over = ''; peekTip(); });
$('pkHow').addEventListener('click', e => { const b = e.target.closest('[data-how]'); if (b) { peekHow(b.dataset.how); $('pkIn').focus(); } });

$('pkX').addEventListener('click', peekClose);
