// The fields of a script of package.json: NAME=value, --name=value, --name value, a switch, the file it runs — where each stands in the line, the line with a new
// value, and the line with a switch taken out or put back.
// No page here: no ta, no cur, no DOM, only strings. The words of a script are told by shWalk (languages.js), the one parser it shares with the colours.
// Whoever calls must see to it that the line is in the section "scripts" of package.json: lang.pkg and state 5 of scan

const pvText = /"[^"\\]*(?:\\.[^"\\]*)*"/y, pvAfterKey = /\s*:\s*/y;
// the pair "key": "script" under the column (the first one if there is none), or null. a, b: the script in the line, with its quotes
function pkgScriptAt(line, col) {
  for (let i = 0; i < line.length; i++) {
    if (line[i] === '}') return null;                                                        // the section ends here
    if (line[i] !== '"') continue;
    pvText.lastIndex = i; if (!pvText.test(line)) return null;
    const k = i, ke = pvText.lastIndex; i = ke - 1;
    pvAfterKey.lastIndex = ke; if (!pvAfterKey.test(line)) continue;
    const a = pvText.lastIndex = pvAfterKey.lastIndex; if (!pvText.test(line)) { i = a - 1; continue; }
    const b = pvText.lastIndex; i = b - 1;
    if (col !== undefined && (col < k || col > b)) continue;
    try { JSON.parse(line.slice(a, b)); return { name: JSON.parse(line.slice(k, ke)), a, b, vars: pvVars(line.slice(a, b), a) }; } catch { return null; }
  }
  return null;
}
// the words of a script (raw, with its quotes), left to right, places in raw. kind: k (NAME=), x (a flag), f2 (a command), '' (any other); eq: the place of "=" after
// NAME or a flag, or -1; part: the number of the command in the script. A space after a \ does not end a word
function pvWords(raw) {
  const words = []; let a = 1, kind = '', eq = -1, part = 0, sign = -1;                      // sign: where the last sign between commands ends
  const end = (b, next) => {
    const p = words[words.length - 1], same = p && p.part === part;
    // NAME=value after a flag (-e A=1) is the value of the flag: a plain word, and the word after it is no command
    const val = same && kind === 'k' && p.kind === 'x' && p.eq < 0 && pvSpace.test(raw.slice(p.b, a));
    if (val || same && p.val && kind === 'f2') { kind = ''; eq = -1; }
    if (b > a) words.push({ a, b, val, kind: kind || (!same || p.kind === 'k' && pvSpace.test(raw.slice(p.b, a)) ? 'f2' : ''), eq, part });
    a = next; kind = ''; eq = -1;
  };
  shWalk(raw, (c, x, y) => {
    if (c === 'gap') { if (x === a || /\\*$/.exec(raw.slice(a, x))[0].length % 4 !== 2) end(x, y); }
    else if (c === 'o') { if (raw[x] === '=') return; end(x, y); if (x !== sign) part++; sign = y; }   // && is two signs, one after the other
    else if (x !== a) return;
    else if (c === 'k') { if (raw[x] !== '$' && raw[x] !== '%') { kind = c; eq = y; } }
    else { kind = c; if (c === 'x' && raw[y] === '=') eq = y; }
  });
  end(raw.length - 1, raw.length);
  return words;
}
const pvSpace = /^(?: |\\[nt])+$/, pvPlain = w => JSON.parse('"' + w + '"');
// The fields of a script, off: its place in the line. kind: env (NAME=value), flag (sep '=' or ' '), sw (a switch: a flag with no value), pos (a file or a path, no name).
// at: where the word starts; a, b: the value, up to the end of its word (of a switch the whole word); v0, raw0: the value and its text as they were when the script was read;
// on: false for a switch that is taken out; part: the number of the command; cmd: its name — for NAME= the one after it, or else before it (export A=1), for the rest before it.
// The word after a flag is its value (NAME=value too), unless it is a flag or the 2 of 2>&1: cut out alone, the flag would leave it behind
function pvVars(raw, off) {
  const words = pvWords(raw), vars = [];
  for (let i = 0; i < words.length; i++) {
    const w = words[i], next = words[i + 1], t = pvPlain(raw.slice(w.a, w.b)); let v;
    if (w.eq >= 0) v = { kind: w.kind === 'k' ? 'env' : 'flag', name: raw.slice(w.a, w.eq), sep: '=', a: w.eq + 1, b: w.b };
    else if (w.kind === 'x') {
      if (next && next.part === w.part && !next.kind && raw[next.a] !== '-' && pvSpace.test(raw.slice(w.b, next.a)) && !pvFd(raw.slice(next.a, next.b), raw[next.b])) { v = { kind: 'flag', name: t, sep: ' ', a: next.a, b: next.b }; i++; }
      else v = { kind: 'sw', name: t, sep: '', a: w.a, b: w.b };
    } else if (!w.kind && /[./]/.test(t) && t[0] !== '-' && raw.slice(words[i - 1].a, words[i - 1].b) !== 'npm') v = { kind: 'pos', name: '', sep: '', a: w.a, b: w.b };
    else continue;
    pvRead(v, raw); if (v.kind === 'sw') v.value = v.q = '';
    const own = words.filter(c => c.kind === 'f2' && c.part === w.part), before = own.filter(c => c.a < w.a).pop(), c = v.kind === 'env' && own.find(c => c.a > w.a) || before;
    vars.push({ ...v, at: w.a + off, a: v.a + off, b: v.b + off, v0: v.value, raw0: raw.slice(v.a, v.b), on: true, part: w.part, cmd: c ? pvPlain(raw.slice(c.a, c.b)) : '' });
  }
  return vars;
}
const pvFd = (text, next) => /^\d+$/.test(text) && (next === '<' || next === '>');          // 2>file: the number is a part of the sign
// the value as a person reads it: without the escapes of JSON and without its own pair of quotes, q. fixed: only to read, its end or its sense is not sure —
// it runs a command, its quotes are mixed or not closed, it has an escaped space, a ${ } in it is not whole, or it is written with \\u
function pvRead(v, raw) {
  const w = raw.slice(v.a, v.b), s = pvPlain(w), count = c => s.split(c).length;
  v.q = /^"(?:[^"\\]|\\[^])*"$/.test(s) ? '"' : /^'[^']*'$/.test(s) ? "'" : '';
  v.value = v.q ? s.slice(1, -1) : s; if (v.q === '"') v.value = v.value.replace(/\\(["\\])/g, '$1');
  v.fixed = v.q !== "'" && pvRuns(s) || !v.q && (/['"\x00-\x1f]|\\ /.test(s) || /\\*$/.exec(s)[0].length % 2 === 1) || /^[<>]?\(/.test(raw.slice(v.b, v.b + 2))
    || count('{') !== count('}') || /(?:^|[^\\])(?:\\\\)*\\u/.test(w);
}
const pvRuns = s => s.includes('`') || s.includes('$(');                                    // starts a command
// what was typed, as the value it means: one line, no spaces at the ends; a pair of quotes round it goes, unless the value began with a quote of its own when it was read
function pvTyped(value, v) {
  const s = value.replace(/[\x00-\x1f\x7f]/g, ' ').trim(), c = s[0];
  return s.length > 1 && (c === '"' || c === "'") && s.indexOf(c, 1) === s.length - 1 && !/^['"]/.test(v.v0) ? s.slice(1, -1) : s;
}
// the value as it is written in the file, in quotes if the shell needs them; null: it would run a command. A word of its own is never empty, and # and ~ at its start
// are plain signs (a path that was ~/ stays a path)
function pkgText(value, v) {
  const own = v.sep !== '='; let s = pvTyped(value, v); if (!s) return own ? '\\"\\"' : '';
  if (v.q === "'" && !s.includes("'")) s = "'" + s + "'";
  else {
    if (pvRuns(s)) return null;
    if (v.q === '"' || /^=|[\s|;&<>()'"\\]/.test(s) || own && (s[0] === '#' || s[0] === '~' && v.raw0[0] !== '~')) s = '"' + s.replace(/\\{2,}/g, '$&$&').replace(/"/g, '\\"') + '"';
  }
  return JSON.stringify(s).slice(1, -1);
}
// the list of fields after the line grew by d at field i: the fields after it move, the list itself stays as it was read. put: what is new in field i
const pvMoved = (script, i, d, put) => ({ ...script, b: script.b + d, vars: script.vars.map((v, k) => k < i ? v : k === i ? { ...v, ...put } : { ...v, at: v.at + d, a: v.a + d, b: v.b + d }) });
// the same words but for word k of the first and word m of the second (-1: none): the same text, in the same command
function pvSame(raw, words, k, raw2, words2, m) {
  const A = words.filter((w, i) => i !== k), B = words2.filter((w, i) => i !== m);
  return A.length === B.length && A.every((w, i) => w.part === B[i].part && raw.slice(w.a, w.b) === raw2.slice(B[i].a, B[i].b));
}
// the line with a new value of field i of the script (of this same line), the place of the value in it, and the script for the next write: the list of fields is the
// one that was read, whatever the new value looks like. null: it cannot be written so that it reads back as it was typed, with every other word as it was.
// The value the script was read with puts its text back, sign for sign
function pkgVarSet(line, script, i, value) {
  const v = script.vars[i]; if (!v || v.fixed || v.kind === 'sw') return null;
  const want = value === v.v0 || value === v.value ? value : pvTyped(value, v); if (want === v.value) return { line, a: v.a, b: v.b, script };
  let text = want === v.v0 ? v.raw0 : pkgText(value, v); if (text === null) return null;
  if (v.sep !== '=' && pvFd(text, line[v.b])) text = '\\"' + text + '\\"';
  const d = text.length - (v.b - v.a), b = v.b + d, out = line.slice(0, v.a) + text + line.slice(v.b), raw = line.slice(script.a, script.b), raw2 = out.slice(script.a, script.b + d);
  const words = pvWords(raw), words2 = pvWords(raw2), start = (v.sep === '=' ? v.at : v.a) - script.a, k = words.findIndex(w => w.a === start), w = words2[k], x = { a: v.a - script.a, b: b - script.a };
  if (k < 0 || !w || w.a !== start || w.b !== x.b || v.sep === '=' && w.eq !== x.a - 1 || !pvSame(raw, words, k, raw2, words2, k)) return null;
  pvRead(x, raw2); if (x.value !== want || x.fixed) return null;
  return { line: out, a: v.a, b, script: pvMoved(script, i, d, { b, value: want }) };
}
// the line with switch i taken out, or put back where it was. The space before it goes with it; if a sign stands right after it, the space stays
function pkgVarOn(line, script, i, on) {
  const v = script.vars[i]; if (!v || v.fixed || v.kind !== 'sw') return null;
  if (v.on === on) return { line, script };
  const raw = line.slice(script.a, script.b), words = pvWords(raw); let out, d, put;
  if (on) { d = v.cut.length; out = line.slice(0, v.a) + v.cut + line.slice(v.a); put = { on, at: v.a + d - v.raw0.length, a: v.a + d - v.raw0.length, b: v.a + d }; }
  else {
    const space = /(?: |\\[nt])$/.exec(line.slice(script.a + 1, v.a)), from = space && (v.b === script.b - 1 || /^(?: |\\[nt])/.test(line.slice(v.b, v.b + 2))) ? v.a - space[0].length : v.a;
    d = from - v.b; out = line.slice(0, from) + line.slice(v.b); put = { on, at: from, a: from, b: from, cut: line.slice(from, v.b) };
  }
  const raw2 = out.slice(script.a, script.b + d), words2 = pvWords(raw2), at = (list, a) => list.findIndex(w => w.a === a - script.a), k = on ? -1 : at(words, v.a), m = on ? at(words2, put.a) : -1;
  return (on ? m : k) >= 0 && pvSame(raw, words, k, raw2, words2, m) ? { line: out, script: pvMoved(script, i, d, put) } : null;
}
