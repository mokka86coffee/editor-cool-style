'use strict';
// ---- a file is cut into parts for the «плита» view (D513); no DOM, nothing is drawn here ----
// slabSplit(text, path) → [wing, wing]; a wing is { name, small, parts }. A part is { tag, name, sig, kind, a, b, ids, d, el, self, own, out, inn }:
// a, b — its first and last line (from 0, inclusive); ids — the names it declares; kind — 'im' imports, 'fl' fields, 'props', 'file' or ''; d — how deep it is in the markup;
// el — an element of the markup; self — its names are used through `this.` (Go: the receiver); own — the class or component it belongs to;
// out — [part, line counted from the first line of this part] for each part it uses, inn — the parts that use it.
// Every line that is not blank is in exactly one part, but for the closing lines after an element of the markup: they are in none. The order of the ways: slabClasses / slabComponent (TS, TSX) → slabRail (railParse) → slabWhole.
const SLAB_CLASS = /^(?:export )?(?:default )?(?:abstract )?class (\w+)/, SLAB_COMP = /^(?:export )?(?:default )?(?:const|function) ([A-Z]\w*)/;
const SLAB_MODS = '((?:(?:private|protected|public|static|readonly|async|get|set|override|abstract|declare)\\s+)*)';
const SLAB_DECO = /^@[\w.]+(?:\((?:[^()]|\((?:[^()]|\([^()]*\))*\))*\))?\s*/;
// strings, comments and regular expressions of a line. A `/` opens a regular expression only after `=`, `(`, `,`, `:` and the like, `return` or at the start of a line; `\//` is not a comment
const SLAB_SKIP = /'(?:[^'\\\n]|\\.)*'|"[^"\n]*"|`[^`]*`|\/\*[\s\S]*?(?:\*\/|(?![\s\S]))|\/(?<=(?:^|[=(,:;!&|?{[]|=>|\breturn|\bcase)\s*\/)(?![*\/>\s])(?:[^\/\\\n[]|\\.|\[(?:[^\]\\\n]|\\.)*\])+\/\w*|(?<!\\)\/\/[^\n]*/gm;
const slabBare = s => s.replace(SLAB_SKIP, m => m[0] === '/' && (m[1] === '/' || m[1] === '*') ? '' : "''");           // without their text
const slabOpen = l => l.includes('/*') && (l.match(SLAB_SKIP) || []).some(m => m.startsWith('/*') && !/^\/\*[\s\S]*\*\/$/.test(m));   // a comment after the code goes on below
const SLAB_LONG = 2000;                                                                                                // a line longer than this: generated code, the file is not cut
let slabSaid = false;
const slabOops = e => { if (!slabSaid) { slabSaid = true; console.warn('slabSplit:', e); } return null; };              // a mistake in this code: said once, the file goes the next way
const slabNote = l => /^\s*(\/\/|\/\*|\*(?!\w+\s*\())/.test(l);                                                      // a comment line; `*name(` is a generator
const slabDeco = l => /^\s*@/.test(l) && !l.trim().replace(SLAB_DECO, '');                                               // a line that is only a decorator
const slabNames = s => s.split(',').map(x => x.replace(/=.*/s, '').split(':').pop().replace(/[\s.{}\[\]]/g, '')).filter(x => /^[\w$]+$/.test(x));
const slabCode = (L, a, b) => L.slice(a, b + 1).filter(l => !slabNote(l)).join('\n').trim();
const slabDepth = t => { let d = 0; for (const c of t) d += '({['.includes(c) ? 1 : ')}]'.includes(c) ? -1 : 0; return d; };

// blocks of railParse with their indentation; cls — the block is a class (railParse itself does not say it)
const slabBlocks = (L, ext) => railParse(L.join('\n'), ext).list.map(r => ({ ...r, ind: railIndent(L[r.a]), cls: /^\s*(?:export\s+)?(?:default\s+)?(?:abstract\s+)?class\b/.test(L[r.a]) }));

function slabSplit(text, path) {
  const L = String(text || '').trimEnd().split('\n'), ext = railLangOf(path); path = String(path || ''); const long = L.some(l => l.length > SLAB_LONG);
  let r = null;
  if (L.some(l => l.trim())) {
    if (!long && (ext === 'ts' || ext === 'tsx')) try { r = slabClasses(L, ext) || (ext === 'tsx' ? slabComponent(L, ext) : null); } catch (e) { r = slabOops(e); }
    if (r) { const c = slabCover(L, r.parts); r = r.parts.length < 3 || c.share < .8 ? null : { ...r, parts: c.parts }; }
    if (!r && ext && !long) try { r = slabRail(L, ext); } catch (e) { r = slabOops(e); }
    if (!r) r = { parts: slabWhole(L), classes: [] };
  } else r = { parts: [], classes: [] };
  const wings = slabWings(L, r, path);
  if (!long) slabLinks(L, wings[0].parts.concat(wings[1].parts), ext);
  return wings;
}

// the two sides: a component — what it counts and what it draws; two classes — one on each side; anything else is cut at the part nearest to the middle line
function slabWings(L, r, path) {
  const full = p => ({ tag: p.tag || '', name: p.name, sig: p.sig || '', kind: p.kind || '', a: p.a, b: p.b, ids: p.ids || [], d: p.d || 0, el: !!p.el, self: !!p.self, own: p.own || '', out: [], inn: [] });
  if (r.comp) return [{ name: r.comp, small: 'логика', parts: r.parts.filter(p => !p.right).map(full) }, { name: 'Что рисует', small: path, parts: r.parts.filter(p => p.right).map(full) }];
  const P = r.parts, C = r.classes, name = C[0] || path.split('/').pop(); let k = C.length > 1 ? P.findIndex(p => p.own === C[1]) : -1;
  if (k > 0) return [{ name, small: path, parts: P.slice(0, k).map(full) }, { name: C.slice(1).join(', '), small: path, parts: P.slice(k).map(full) }];
  k = 1; for (let i = 2; i < P.length; i++) if (Math.abs(P[i].a - L.length / 2) < Math.abs(P[k].a - L.length / 2)) k = i;
  const n = Math.max(0, P.length - k), word = n % 10 === 1 && n % 100 !== 11 ? 'карточка' : n % 10 > 1 && n % 10 < 5 && (n % 100 < 12 || n % 100 > 14) ? 'карточки' : 'карточек';
  return [{ name, small: path, parts: P.slice(0, k).map(full) }, { name: n ? name : '', small: n ? `продолжение, ${n} ${word}` : '', parts: P.slice(k).map(full) }];
}

// who uses whom. One pass over the words of each part, then a lookup: names of a class (`self`) are found only through `this.` and only inside the same class (`own`)
function slabLinks(L, parts, ext) {
  const word = /(?<![\w$])this\.([\w$#]+)|(?<![.\w$])([\w$]+)(?![\w$])(?!\s*(?::|=(?![=>])))/g;
  for (const p of parts) {
    if (p.kind === 'im') continue;
    const seen = new Map(), code = slabCode(L, p.a, p.b), recv = ext === 'go' && code.match(/^func \((\w+) /), re = recv && new RegExp('(?<![.\\w$])' + recv[1] + '\\.', 'g');
    for (let i = p.a; i <= p.b; i++) {
      if (slabNote(L[i])) continue;
      let t = slabBare(L[i]).replace(/[\w-]+-[\w-]+/g, ''); if (i === p.a && !p.el && p.ids.length) t = t.replace(/^\s*(?:const|let|function)\s+\w+/, ''); if (re) t = t.replace(re, 'this.');
      for (const m of t.matchAll(word)) { const k = m[1] ? 'this.' + m[1] : m[2]; if (!seen.has(k)) seen.set(k, i - p.a); }
    }
    for (const q of parts) {
      if (q === p || q.kind === 'im' || (q.self && q.own !== p.own)) continue;
      let at = -1; for (const id of q.ids) { const n = seen.get(q.self ? 'this.' + id : id); if (n !== undefined && (at < 0 || n < at)) at = n; }
      if (at >= 0) { p.out.push([q, at]); q.inn.push(p); }
    }
  }
}

// ---- every line gets a part ----
// parts in the order of lines, without overlaps. Lines between them: closing brackets and tags go to the part above (after an element of the markup they close what is round it and are nobody's), comments and decorators to the part right below,
// up to 3 other lines to a neighbour (at the end of the file, under the closing lines of a component, they are nobody's too), more become a card of their own. share — how much of the file was in parts before that
function slabCover(L, list) {
  list = list.slice().sort((p, q) => p.a - q.a || q.b - p.b);
  const parts = [], out = []; let end = -1, lost = 0;
  for (const p of list) { if (p.b <= end) { parts[parts.length - 1].ids.push(...(p.ids || [])); continue; } p.a = Math.max(p.a, end + 1); end = p.b; parts.push(p); }
  for (let k = 0; k <= parts.length; k++) {
    const prev = parts[k - 1], next = parts[k]; let x = prev ? prev.b + 1 : 0, y = next ? next.a - 1 : L.length - 1;
    const trim = () => { while (x <= y && !L[x].trim()) x++; while (y >= x && !L[y].trim()) y--; };
    trim(); while (prev && x <= y && /^(?:<\/[\w.]*>|: null|[)}\]>;,\s])+$/.test(slabBare(L[x]).trim())) { if (!prev.el) prev.b = x; x++; trim(); }
    while (next && y >= x && y === next.a - 1 && (slabNote(L[y]) || slabDeco(L[y]))) next.a = y--;
    trim();
    if (x <= y) {
      const n = L.slice(x, y + 1).filter(l => l.trim()).length, ids = slabDecl(L, x, y); lost += n;
      const to = n > 3 ? null : next && y === next.a - 1 ? next : prev && x === prev.b + 1 ? prev : next || prev, tail = !next && prev && prev.el && x > prev.b + 1;   // tail: `export default …` below a component, the closing lines stand between
      if (to && !tail) { if (to === next) to.a = x; else to.b = y; if (!to.self && to.kind !== 'im') to.ids.push(...ids); }
      else if (n > 3 || !tail) { const l = (slabCode(L, x, y) || L[x].trim()).split('\n')[0].trim(); out.push({ tag: /^(export )?(const|let|var)\b/.test(l) ? 'значение' : '', name: l.slice(0, 40), a: x, b: y, ids, right: !!(prev && prev.right) }); }
    }
    if (next) out.push(next);
  }
  return { parts: out, share: 1 - lost / Math.max(1, L.filter(l => l.trim()).length) };
}
function slabDecl(L, a, b) {
  const ids = []; for (let i = a; i <= b; i++) { const m = L[i].match(/^(?:export )?(?:default )?(?:declare )?(?:abstract )?(?:async )?(?:const|let|var|function\*?|class|type|interface|enum|func)\s+([\w$]+)/); if (m) ids.push(m[1]); }
  return ids;
}
// declarations of types that no part holds yet, from two lines long
function slabTypes(L, parts, go) {
  const busy = new Uint8Array(L.length), re = go ? /^type\s+(\w+)/ : /^(?:export )?(?:default )?(?:declare )?(?:const )?(?:type|interface|enum)\s+(\w+)/; for (const p of parts) busy.fill(1, p.a, p.b + 1);
  for (let i = 0; i < L.length; i++) {
    const m = busy[i] ? null : L[i].match(re); if (!m) continue;
    let e = i, d = 0; for (; ; e++) { const t = slabBare(L[e]); d += slabDepth(t); if (e + 1 >= L.length || busy[e + 1] || (d <= 0 && (/[;}]\s*$/.test(t) || !L[e + 1].trim() || /^\S/.test(L[e + 1])))) break; }
    if (e > i) parts.push({ tag: 'тип', name: m[1], a: i, b: e, ids: [m[1]] }); i = e;
  }
}

// ---- way 1: classes and components of TS / TSX, from the mock-up ----
// statements of the lines from…to: { a, b, gap }; the notes before a statement go with it, gap — a blank line stood before
function slabStatements(L, from, to) {
  const out = []; let a = -1, d = 0, gap = false, note = false;
  for (let i = from; i <= to; i++) {
    const l = L[i]; if (a < 0) { if (!l.trim()) { gap = true; continue; } a = i; d = 0; }
    if (note || /^\s*\/\*/.test(l)) { note = !/\*\//.test(l); continue; }
    if (slabNote(l)) continue;
    const t = slabBare(l); note = slabOpen(l); d += slabDepth(t); if (d > 0 || !/[;}]\s*$/.test(t)) continue;
    while (note && i < to) note = !/\*\//.test(L[++i]);                                                              // the comment after the code goes on: it stays with its statement
    out.push({ a, b: i, gap }); a = -1; gap = false;
  }
  return out;
}
// code without semicolons: a statement took in the function that stands after it
function slabGlued(L, list, blocks) {
  return list.some(s => {
    let f = s.a;
    while (f < s.b) {                                                                                                  // to the first line after notes and decorators
      if (slabNote(L[f]) || !L[f].trim()) { f++; continue; }
      if (!/^\s*@/.test(L[f])) break;
      let e = f, d = slabDepth(slabBare(L[f])); while (d > 0 && e < s.b) d += slabDepth(slabBare(L[++e]));
      if (L.slice(f, e + 1).join('\n').trim().replace(SLAB_DECO, '')) break; f = e + 1;
    }
    return blocks.some(r => r.a > f && r.a <= s.b && r.ind === railIndent(L[f]));
  });
}
function slabImports(L, to) {
  let b = -1; for (let i = 0; i < to; i++) if (/^import\b|^(?:export\b.*|\}.*)\bfrom ['"]/.test(L[i])) b = i;
  if (b < 0) return [];
  let a = 0; while (!L[a].trim()) a++; while (!/(;|'')\s*$/.test(slabBare(L[b])) && b < to - 1 && L[b + 1].trim()) b++;
  const t = L.slice(a, b + 1).join('\n');
  return [{ name: 'импорты', kind: 'im', a, b, sig: [...t.matchAll(/from ['"].*?([\w-]+)['"]/g)].map(m => m[1]).join(', '),
    ids: [...t.matchAll(/import\s+(?:type\s+)?([\s\S]*?)\s+from/g)].flatMap(m => m[1].replace(/[{}]/g, ' ').split(',').map(x => x.trim().split(/\s+/).pop())).filter(Boolean) }];
}
const slabCtor = J => [...J.matchAll(/(?:private|public|protected|readonly)\s+(?:readonly\s+)?(\w+)\s*[:=?]/g)].map(x => x[1]);   // fields declared in the parameters of the constructor

// the first line of a class together with the decorators and notes that stand right above it
const slabTop = (L, i, from) => { while (i > from && L[i - 1].trim() && !/^\}(?!\))/.test(L[i - 1])) i--; return i; };

function slabClasses(L, ext) {
  const at = L.flatMap((l, i) => SLAB_CLASS.test(l) ? [i] : []); if (!at.length) return null;
  const parts = slabImports(L, at[0]), classes = [], blocks = slabBlocks(L, ext), top = parts.length ? parts[0].b + 1 : 0;
  for (const cl of at) {
    const own = L[cl].match(SLAB_CLASS)[1]; const h = slabTop(L, cl, top); let o = cl; classes.push(own);
    if (/\{.*\}\s*$/.test(slabBare(L[cl]))) { parts.push({ name: own, a: h, b: cl, ids: [own], own }); continue; }
    while (o < L.length && !/\{\s*$/.test(slabBare(L[o]))) o++;
    const e = L.findIndex((l, i) => i > o && /^\}/.test(l)); if (e < 0) return null;
    const list = slabStatements(L, o + 1, e - 1), first = parts.length; if (slabGlued(L, list, blocks)) return null;
    for (const s of list) {
      let J = slabCode(L, s.a, s.b); while (SLAB_DECO.test(J)) J = J.replace(SLAB_DECO, '');
      const m = J.match(new RegExp('^' + SLAB_MODS + '\\*?([\\w$#]+)([\\s\\S]*)$')), t = slabBare(J).replace(/\n/g, ' '), fn = /\(/.test(t.split('=')[0]) || /=>/.test(t), q = parts[parts.length - 1];
      if (!m) parts.push({ name: J.split('\n')[0].slice(0, 40), a: s.a, b: s.b, ids: [], self: true, own });
      else if (fn) parts.push({ name: m[2], sig: m[1] + m[3].split('\n')[0].replace(/\s*(=>)?\s*\{.*$/, ''), a: s.a, b: s.b, ids: m[2] === 'constructor' ? slabCtor(J) : [m[2]], self: true, own });
      else if (q && q.kind === 'fl' && q.own === own) { q.b = s.b; q.ids.push(m[2]); q.sig = q.ids.join(', '); }
      else parts.push({ name: 'поля', kind: 'fl', sig: m[2], a: s.a, b: s.b, ids: [m[2]], self: true, own });
    }
    if (parts.length === first) parts.push({ name: own, a: h, b: e, ids: [own], own }); else parts[first].a = h;
  }
  slabTypes(L, parts, false); return { parts, classes };
}

// what one statement of a component is
function slabWord(L, s) {
  const J = slabCode(L, s.a, s.b), t = slabBare(J).replace(/\s+/g, ' ').trim(), v = J.match(/^(?:export )?(?:const|let|function|type|interface|enum)\s+(\w+)/), de = J.match(/^const\s*([{\[])([\s\S]*?)[}\]]\s*=/);
  const ids = v ? [v[1]] : de ? slabNames(de[2].replace(/\/\/.*|\/\*[\s\S]*?\*\//g, '')) : [], hook = t.match(/^(?:const .*?= )?(use[A-Z]\w*)/) || t.match(/= (?:React\.)?(use[A-Z]\w*)/);
  const draws = /(^|[\s(])<([A-Za-z][\w.]*|>)/.test(t) && /\/>|<\//.test(t), one = s.b - s.a - L.slice(s.a, s.b + 1).filter(slabNote).length < 1, r = { a: s.a, b: s.b, ids, one, sig: '' };
  if (/^if\b/.test(t) && /\breturn\b/.test(t)) return { ...r, tag: 'выход', name: 'если ' + (t.match(/^if \(+(.*?)\)+ (?:\{|return)/) || [0, '…'])[1], draws: true };
  if (/^return\b/.test(t)) return { ...r, tag: 'return', name: 'return', ret: true, draws: true };
  if (draws && v) return { ...r, tag: 'блок', name: v[1], draws: true };
  if (/}\s*=\s*props\b/.test(t) || (v && v[1] === 'props')) return { ...r, tag: '', name: 'пропсы', kind: 'props' };
  const h = hook && hook[1], n = v ? v[1] : ids.join(', ');
  if (h === 'useEffect' || h === 'useLayoutEffect') { const fn = J.match(/function\s+(\w+)/), dp = t.match(/\[([^\]]*)\]\)?;?$/); return { ...r, tag: 'эффект', name: fn ? fn[1] : dp && dp[1].trim() ? 'на ' + dp[1].trim() : 'при запуске' }; }
  if (h === 'useRef') return { ...r, tag: 'ref', name: n };
  if (h === 'useState' || h === 'useReducer') return { ...r, tag: 'state', name: ids[0] || n };
  if (h === 'useMemo') return { ...r, tag: 'memo', name: n };
  if (h === 'useCallback' || /^(async )?function|= (async )?(\([^=]*\)|\w+)(: [^=]+)? =>/.test(t.replace(/^export |^const \w+/, ''))) return { ...r, tag: 'функция', name: n };
  if (h) return { ...r, tag: 'хук', name: v ? n : h, sig: v ? h : ids.join(', ') };
  if (/^(type|interface|enum)|^export (type|interface)/.test(t)) return { ...r, tag: 'тип', name: n };
  if (/^(is|has|show|can|use|should)[A-Z]/.test(n)) return { ...r, tag: 'флаг', name: n };
  return { ...r, tag: 'значение', name: n || t.slice(0, 40) };
}
// a component: on the left what it counts and does, on the right what it draws and when it leaves early
function slabComponent(L, ext) {
  const s0 = L.findIndex(l => SLAB_COMP.test(l) && !/^(export )?const [A-Z_\d]+\b/.test(l)); if (s0 < 0) return null;
  const left = slabImports(L, s0), right = [], im = left.length ? left[0].b + 1 : 0, own = L[s0].match(SLAB_COMP)[1];
  let o = s0; while (o < L.length - 1 && !/(=>|\)|>|\w)\s*\{\s*$/.test(slabBare(L[o]))) o++;
  let end = L.findIndex((l, i) => i > o && /^\}/.test(l)); if (end < 0) end = L.length;
  const body = slabStatements(L, o + 1, end - 1); if (slabGlued(L, body, slabBlocks(L, ext))) return null;
  const apart = () => { if (left.length) left[left.length - 1].one = false; };                                         // the next card does not join the one before
  const put = list => { for (const p of list) {
    const q = left[left.length - 1];
    if (p.draws) { if (p.ret) slabMarkup(L, p.a, p.b, right); else right.push(p); apart(); continue; }
    if (q && q.kind === 'props' && p.kind === 'props') { q.b = p.b; q.ids.push(...p.ids); continue; }
    if (q && q.one && p.one && !q.kind && p.a - q.b <= 2 && (q.tag === p.tag ? p.b - q.a < 12 : p.b - q.a < 7)) {      // one-line things that stand together are one card
      q.b = p.b; q.ids.push(...p.ids); if (q.tag !== p.tag || q.tags) q.tags = (q.tags || [q.tag]).concat(p.tag); q.name += ', ' + p.name; continue;
    }
    left.push(p);
  } };
  put(slabStatements(L, im, s0 - 1).map(s => slabWord(L, s))); apart(); put(body.map(s => slabWord(L, s)));
  if (!right.length) return null;                                                                                      // draws nothing: not a component
  for (const p of left) {
    if (p.tags) { const c = {}; for (const t of p.tags) c[t] = (c[t] || 0) + 1; p.tag = Object.entries(c).sort((a, b) => b[1] - a[1])[0][0]; }
    if (p.kind === 'props') p.sig = p.ids.slice(p.ids[0] === 'props' ? 1 : 0).join(', ');
  }
  for (const p of right) p.right = true;
  const parts = left.concat(right), first = parts.filter(p => p.a > o).sort((p, q) => p.a - q.a)[0]; if (first) first.a = s0;   // the header goes with the first statement
  for (const p of parts) if (p.a >= s0) p.own = own;
  return { parts, comp: own, classes: [] };
}
// the elements of a piece of markup as a tree; pre — the condition that stands before an element
function slabElements(L, a, b) {
  const T = L.slice(a, b + 1).join('\n'), at = i => { let n = a; for (let k = T.indexOf('\n'); k >= 0 && k < i; k = T.indexOf('\n', k + 1)) n++; return n; }, root = { k: [], end: 0 }, st = [root]; let i = 0;
  const skip = q => { const e = T.indexOf(q, i + 1), n = T.indexOf('\n', i); return e < 0 || (n >= 0 && e > n && q !== '`') ? i + 1 : e + 1; };
  while (i < T.length) {
    const c = T[i], top = st[st.length - 1];
    if (c === '/' && T[i + 1] === '/' && T[i - 1] !== ':') { const n = T.indexOf('\n', i); i = n < 0 ? T.length : n; continue; }
    if (c === "'" || c === '"' || c === '`') { i = skip(c); continue; }
    if (c !== '<') { i++; continue; }
    if (T[i + 1] === '/') { const e = T.indexOf('>', i); if (e < 0) break; if (st.length > 1) { top.e = at(e); st.pop(); st[st.length - 1].end = e + 1; } i = e + 1; continue; }   // e < 0: a tag being typed
    if (!/[A-Za-z>]/.test(T[i + 1]) || /[\w)]/.test(T[i - 1] || '')) { i++; continue; }
    const tag = T.slice(i + 1).match(/^[\w.]*/)[0], seg = T.slice(top.end, i), sh = seg.length - seg.replace(/^[\s)};]*/, '').length, flat = seg.replace(/\s+/g, ' '), cd = flat.match(/([!\w.]+(?: && [!\w.]+)*) (&&|\?) ?\(? ?$/);
    const n = { tag, k: [], s: at(top.end + (st.length > 1 ? sh : seg.length)), pre: cd ? cd[1] : /: ?\(?\s*$/.test(flat) ? 'иначе' : '' }; let j = i + 1 + tag.length, d = 0;
    for (; j < T.length; j++) { const x = T[j]; if (x === "'" || x === '"' || x === '`') { const e = T.indexOf(x, j + 1); if (e > 0) j = e; continue; } if (x === '{') d++; else if (x === '}') d--; else if (x === '>' && !d) break; }
    n.o = at(j); top.k.push(n); if (T[j - 1] === '/') { n.e = n.o; top.end = j + 1; } else { n.end = j + 1; st.push(n); } i = j + 1;
  }
  return root.k;
}
function slabMarkup(L, a, b, out) {
  const walk = (n, d) => {
    if (!n.tag) { n.k.forEach(k => walk(k, d)); return; }
    const e = n.e ?? b, whole = !n.k.length || e - n.s < 13; out.push({ name: n.tag, sig: n.pre, a: n.s, b: whole ? e : n.o, ids: [], d, el: true }); if (!whole) n.k.forEach(k => walk(k, d + 1));
  };
  slabElements(L, a, b).forEach(n => walk(n, 0));
}

// ---- way 2: the blocks of railParse — functions of the top level, methods of a class, types ----
function slabRail(L, ext) {
  const list = slabBlocks(L, ext), tops = list.filter(r => r.p < 0), go = ext === 'go', classes = [], to = tops.length ? tops[0].a : L.length;
  const parts = go ? slabHead(L) : slabImports(L, to), had = parts.length;
  const sig = (r, n) => { const l = L[r.a], k = l.indexOf(n); return k < 0 ? '' : l.slice(k + n.length).replace(/\s*(=>)?\s*\{.*$/, '').replace(/^\s*=\s*/, '').trim(); };
  for (const r of tops) {
    if (r.cls) {
      let kids = list.filter(x => list[x.p] === r); const ind = Math.min(...kids.map(x => x.ind)), own = r.name, h = slabTop(L, r.a, parts.length ? parts[parts.length - 1].b + 1 : 0); kids = kids.filter(x => x.ind === ind); classes.push(own);
      if (!kids.length) { parts.push({ name: own, a: h, b: r.b, ids: [own], own }); continue; }
      let e = kids[0].a - 1; while (e > r.a && (slabNote(L[e]) || slabDeco(L[e]) || !L[e].trim())) e--;
      const ids = []; for (let i = r.a + 1; i <= e; i++) { const m = railIndent(L[i]) === ind && !slabNote(L[i]) && L[i].trim().replace(SLAB_DECO, '').match(new RegExp('^' + SLAB_MODS + '\\*?([\\w$#]+)')); if (m) ids.push(m[2]); }
      if (ids.length) parts.push({ name: 'поля', kind: 'fl', sig: ids.join(', '), a: h, b: e, ids, self: true, own });
      for (const x of kids) parts.push({ name: x.name, sig: sig(x, x.name), a: x === kids[0] && !ids.length ? h : x.a, b: x.b, ids: x.name === 'constructor' ? slabCtor(L.slice(x.a, x.b + 1).join('\n')) : [x.name], self: true, own });
    } else {
      const dot = go ? r.name.split('.') : [r.name], n = dot[dot.length - 1], fn = r.k === 'f';
      parts.push({ tag: fn ? 'функция' : '', name: r.name, sig: fn ? sig(r, n) : '', a: r.a, b: r.b, ids: fn ? [n] : slabDecl(L, r.a, r.a), self: dot.length > 1, own: dot.length > 1 ? dot[0] : '' });
    }
  }
  slabTypes(L, parts, go); return parts.length > had ? { parts: slabCover(L, parts).parts, classes } : null;
}

// ---- way 3: «импорты» and «файл» ----
function slabHead(L) {
  let a = 0, b = -1, d = 0, note = false; while (a < L.length && !L[a].trim()) a++;
  for (let i = a; i < L.length; i++) {
    const l = L[i]; if (!l.trim()) continue; if (l.length > SLAB_LONG) break;
    if (d <= 0) { if (note || /^\s*\/\*/.test(l)) { note = !/\*\//.test(l); continue; } if (/^\s*(\/\/|#(?!include))/.test(l)) continue; if (!/^\s*(#include|(import|from|use|using|require|package)\b)/.test(l)) break; d = 0; }
    d += slabDepth(slabBare(l)); b = i;
  }
  return b < 0 ? [] : [{ name: 'импорты', kind: 'im', a, b, ids: [], sig: [...L.slice(a, b + 1).join('\n').matchAll(/['"<]([^'"<>\n]+)['">]/g)].map(m => m[1].split('/').pop()).join(', ') }];
}
function slabWhole(L) {
  const parts = slabHead(L); let a = parts.length ? parts[0].b + 1 : 0; while (a < L.length && !L[a].trim()) a++;
  if (a < L.length) parts.push({ name: 'файл', kind: 'file', a, b: L.length - 1, ids: [] });
  return parts;
}
