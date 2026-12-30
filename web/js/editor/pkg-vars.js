// The variables of a script of package.json: which NAME=value and --name=value a line holds, where each value stands, and the line with a new value.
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
// raw: a script with its quotes, off: its place in the line. A value goes up to the end of its word. part: the number of the command in the script; cmd: its name —
// for NAME= the one after it, or else before it (export A=1), for a flag the one before it
function pvVars(raw, off) {
  const vars = [], cmds = []; let v = null, name = -1, part = 0, sign = -1;                  // v: its value is open; name: where the last NAME starts; sign: where the last sign between commands ends
  const start = (kind, a, e) => { v = { kind, name: raw.slice(a, e), value: '', a: e + 1, b: 0, q: '', fixed: false, part, cmd: '' }; vars.push(v); };
  const close = b => { if (v) { v.b = b; pvRead(v, raw); v = null; } };
  shWalk(raw, (c, a, b) => {
    if (c === 'gap') close(a);
    else if (c === 'k') name = raw[a] === '$' || raw[a] === '%' ? -1 : a;
    else if (c === 'x') { if (raw[b] === '=' && raw.startsWith('--', a)) start('flag', a, b); }
    else if (c === 'f2') cmds.push([a, part, raw.slice(a, b)]);
    else if (raw[a] === '=') start('env', name, a);
    else { close(a); if (a !== sign) part++; sign = b; }                                     // && is two signs, one after the other
  });
  close(raw.length - 1);
  for (const x of vars) {
    const own = cmds.filter(c => c[1] === x.part), before = own.filter(c => c[0] < x.a).pop(), c = x.kind === 'env' && own.find(c => c[0] > x.a) || before;
    if (c) x.cmd = c[2]; x.a += off; x.b += off;
  }
  return vars;
}
// the value as a person reads it: without the escapes of JSON and without its own pair of quotes, q. fixed: only to read, its end or its sense is not sure —
// it runs a command, its quotes are mixed or not closed, it was cut at an escaped space, a ${ } in it is not whole, or it is written with \\u
function pvRead(v, raw) {
  const w = raw.slice(v.a, v.b), s = JSON.parse('"' + w + '"'), count = c => s.split(c).length;
  v.q = /^"(?:[^"\\]|\\[^])*"$/.test(s) ? '"' : /^'[^']*'$/.test(s) ? "'" : '';
  v.value = v.q ? s.slice(1, -1) : s; if (v.q === '"') v.value = v.value.replace(/\\"/g, '"');
  v.fixed = v.q !== "'" && pvRuns(s) || !v.q && (/['"\x00-\x1f]/.test(s) || /\\*$/.exec(s)[0].length % 2 === 1) || /^[<>]?\(/.test(raw.slice(v.b, v.b + 2))
    || count('{') !== count('}') || /(?:^|[^\\])(?:\\\\)*\\u/.test(w);
}
const pvRuns = s => s.includes('`') || s.includes('$(');                                    // starts a command
// what was typed, as the value it means: one line, no spaces at the ends; a pair of quotes round it goes, unless the old value began with a quote of its own
function pvTyped(value, v) {
  const s = value.replace(/[\x00-\x1f\x7f]/g, ' ').trim(), c = s[0];
  return s.length > 1 && (c === '"' || c === "'") && s.indexOf(c, 1) === s.length - 1 && !/^['"]/.test(v.value) ? s.slice(1, -1) : s;
}
// the value as it is written in the file, in quotes if the shell needs them; null: it would run a command
function pkgText(value, v) {
  let s = pvTyped(value, v); if (!s) return '';
  if (v.q === "'" && !s.includes("'")) s = "'" + s + "'";
  else { if (pvRuns(s)) return null; if (v.q === '"' || /^=|[\s|;&<>()'"\\]/.test(s)) s = '"' + s.replace(/"/g, '\\"') + '"'; }
  return JSON.stringify(s).slice(1, -1);
}
// the line with a new value of variable i of the script (of this same line), and the place of the value in it. null: it cannot be written so that it reads back
// as it was typed, with every other variable as it was
function pkgVarSet(line, script, i, value) {
  const v = script.vars[i]; if (!v || v.fixed) return null;
  const want = value === v.value ? value : pvTyped(value, v); if (want === v.value) return { line, a: v.a, b: v.b };
  const text = pkgText(value, v); if (text === null) return null;
  const out = line.slice(0, v.a) + text + line.slice(v.b), now = pkgScriptAt(out, script.a), vars = now ? now.vars : [];
  const same = vars.length === script.vars.length && vars.every((x, k) => x.name === script.vars[k].name
    && (k === i ? x.value === want && !x.fixed : out.slice(x.a, x.b) === line.slice(script.vars[k].a, script.vars[k].b)));
  return same ? { line: out, a: v.a, b: v.a + text.length } : null;
}
