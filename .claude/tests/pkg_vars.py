# The variables of a script of package.json (web/js/editor/pkg-vars.js, and shWalk in languages.js, the one parser of a script): what is a variable, where
# its value stands in the line, and the line with a new value. Nothing on the screen uses it yet. The colours stay as they were: OLD is shPaint as it was
# before shWalk, word for word, and the new one gives the same markup, sign for sign.
#   python3 .claude/tests/pkg_vars.py
from beacon_test import *
import json

OLD = r"""
const shEsc = /\\\\(?:\\.|[$|;&'])|\\./y, shVar = /\$\{[A-Za-z_][^{}]*\}|\$[A-Za-z_]\w*|%[A-Za-z_]\w+%/y, shName = /[A-Za-z_]\w*(?==(?!=))/y, shFlag = /--?[A-Za-z\d][\w.:-]*/y,
  shCmd = /[^\s'"\\|;&<>(){}$%!=]+/y, shRun = /[^\s'"\\|;&$%]+/y, shQuoted = /[^'"\\$%]+/y;
function shPaint(raw) {
  let out = '', buf = '"', i = 1, q = '', cmd = true, at = true, m;
  const take = re => { re.lastIndex = i; return (m = re.exec(raw)) ? m[0] : ''; }, put = (c, w) => { if (buf) out += span('s', buf); buf = ''; out += span(c, w); i += w.length; };
  while (i < raw.length) {
    const ch = raw[i]; let w;
    if (ch === '\\' && (w = q === "'" ? raw.substr(i, 2) : take(shEsc))) {
      if (w === '\\"') { if (!q) { q = '"'; if (at) cmd = false; } else if (q === '"') q = ''; }
      at = !q && (w === '\\n' || w === '\\t'); buf += w; i += w.length;
    } else if ((ch === '$' || ch === '%') && (w = take(shVar))) { put('k', w); if (at && !q) cmd = false; at = false; }
    else if (ch === "'" && q !== '"') { if (q) q = ''; else { q = "'"; if (at) cmd = false; } at = false; buf += ch; i++; }
    else if (q) { w = take(shQuoted) || ch; buf += w; i += w.length; }
    else if (ch === ' ') { at = true; buf += ch; i++; }
    else if (ch === '|' || ch === ';' || ch === '&' && raw[i + 1] === '&') { put('o', ch); if (raw[i] === ch && ch !== ';') put('o', ch); cmd = at = true; }
    else if (at && (w = take(shName))) { put('k', w); put('o', '='); cmd = true; at = false; }
    else if (at && (w = take(shFlag))) { put('x', w); cmd = at = false; }
    else if (at && cmd && (ch === '(' || ch === '{' || ch === '!')) { buf += ch; i++; }
    else if (at && cmd && (w = take(shCmd))) { put('f2', w); cmd = at = false; }
    else { w = take(shRun) || ch; buf += w; i += w.length; at = false; }
  }
  return buf ? out + span('s', buf) : out;
}
"""
PKG = r"""{
  "name": "garden-planner",
  "config": "A=1 vite",
  "scripts": {
    "dev": "cross-env PORT=3000 API=http://localhost:8080/a?x=1 vite --mode=prod",
    "two": "A=1 x && A=\"2 3\" y",
    "none": "vite",
    "last": "Z=1 a" }, "after": "A=1 b",
  "tail": "A=1 vite"
}
"""
# the variables of the script c (as the shell sees it): [name, value, quote, fixed, part, command]; the place is checked by itself: the text there is the text in the file
READ = r"""c => { const l = '    "k": ' + JSON.stringify(c) + ',', s = pkgScriptAt(l, 8); return s && s.vars.map(v => [v.name, v.value, v.q, v.fixed, v.part, v.cmd]); }"""
RAW = r"""c => { const l = '    "k": ' + JSON.stringify(c) + ',', s = pkgScriptAt(l, 8); return s.vars.map(v => l.slice(v.a, v.b)); }"""
# variable i of the script c gets the value w: the new script as the shell sees it, null if refused; an error in words if the line is not whole any more
SET = r"""([c, i, w]) => {
  const pre = '{\n  "scripts": {\n', l = '    "k": ' + JSON.stringify(c) + ',', post = '\n    "z": "B=1 q"\n  }\n}', s = pkgScriptAt(l), r = pkgVarSet(l, s, i, w); if (!r) return r;
  const n = pkgScriptAt(r.line), raw = (x, y) => y.vars.map(v => x.slice(v.a, v.b)), names = y => y.vars.map(v => v.kind + v.name).join();
  if (names(n) !== names(s)) return 'other names';
  if (raw(l, s).some((x, k) => k !== i && x !== raw(r.line, n)[k])) return 'a neighbour changed';
  if (r.a !== s.vars[i].a || r.b !== n.vars[i].b || n.vars[i].a !== r.a) return 'a wrong place';
  if (r.line.slice(0, r.a) !== l.slice(0, s.vars[i].a) || r.line.slice(r.b) !== l.slice(s.vars[i].b)) return 'the rest changed';
  if (n.vars[i].fixed) return 'the new value is fixed';
  const f = JSON.parse(pre + r.line + post); if (f.scripts.z !== 'B=1 q') return 'the file changed'; return f.scripts.k;
}"""
AWKWARD = ['', '"', "it's $", '\\', 'a \\; b', '$', '%', '${A', 'a "b \\"c|d\\" e" | f', '$(date +%s)', '<b>&amp;', 'Привет=1 мир', '\t\n x', 'A==b', '-', '|||', 'A=', "'",
  'vite', 'A=1 B=2 vite --w -x --port=$PORT', 'A=$(date +%s) x', 'A=`id` x', 'A=(x) y', 'A=$B=c', 'A=x\\', 'A=C:\\ x', "a --define:X='\"prod\"' b", '${A:-${B} c} d', 'A=${B:-x y} z',
  'a>b<c(d)e', '(cd a && b)', '{ a; }', '! a', '( ( a', 'a 2>&1 & b', 'set "A=1" && x', 'A="x y"B \'p q\' z', 'a\\ b', '\\"x\\" \'\\\' "$A\\"%B1%"', 'a \\| b \\& c \\$D', '-- a - b --1 -1', 'a\r\fb c',
  '%A% %AB% %AB', "'${A}' '$B' '%CC%'", 'a||b|c;d&&e&f', 'a;;b', 'A=1;B=2', 'A=1&&B=2', '<(a) >(b)', 'a b', 'grep \'a|b\' "src/**/*.{a|b}" "$H" 2>&1', '((((', '<<<<', '>>>>', '=', 'A= =b', '--a==b',
  '--a=b,c=d', '$1 $$ $?', '!A=1', '(A=1 b)', '{A=1', 'a "', "a '", 'a "$(b "c d")" e', '\\', '\\\\', '\\\\\\', '\u2028 a', 'ESC\x1b[0m']

binary = build()
srv = start(binary, project({'package.json': PKG, 'data.json': PKG}, git=True), cwd=REPO, home=tempfile.mkdtemp(prefix='home-', dir=TMP))
with browser() as br:
    pg = page(br, srv.url, OPS); ready(pg); open_file(pg, 'package.json'); time.sleep(.3)
    def is_(name, got, want): check(name, got == want, f'{got} != {want}')
    have = pg.evaluate("[typeof shWalk, typeof pkgScriptAt, typeof pkgText, typeof pkgVarSet]"); is_('the functions are there', have, ['function'] * 4)
    if have != ['function'] * 4: pg.context.close(); stop(srv); done('pkg_vars'); raise SystemExit(1)

    # the colours: the old markup, sign for sign
    pg.evaluate("s => { window.oldPaint = (0, eval)('(() => {' + s + ' return shPaint; })()'); }", OLD)
    diff = "l => l.filter(r => shPaint(r) !== oldPaint(r)).map(r => [r, oldPaint(r), shPaint(r)]).slice(0, 2)"
    raws = [json.dumps(c, ensure_ascii=e) for c in AWKWARD for e in (False, True)] + [json.dumps(c, ensure_ascii=False)[:-1] for c in AWKWARD if c] + ['"' + (x * 1990)[:1990] + '"' for x in ('(', '<', '>', 'a b ', 'A=1 ', '\\\\', '\\"', "'", '${A', 'a&&')]
    check('more than 40 different scripts are compared', len(set(AWKWARD)) > 40, len(set(AWKWARD)))
    is_('the markup of the awkward scripts is the old one', pg.evaluate(diff, raws), [])
    rnd = r"""() => { const P = ['A=', 'B1=', ' ', ' ', '"', "'", '\\', '$', '$A', '${A', '}', '%AB%', '%', '&', '&&', '|', ';', '(', ')', '<', '>', '=', '--m', '-x', 'vite', '\n', '\t', '!', '{', 'ж', '`', ':', '/'];
      let s = 7; const r = n => (s = s * 48271 % 2147483647) % n, bad = []; for (let i = 0; i < 20000; i++) { let c = ''; for (let k = r(12) + 1; k--;) c += P[r(P.length)]; const w = JSON.stringify(c); if (shPaint(w) !== oldPaint(w)) bad.push(w); } return bad.slice(0, 3); }"""
    is_('and of 20000 made up ones', pg.evaluate(rnd), [])
    rows = r"""t => { const L = langOf('package.json'), s = scan(t, L).states, now = t.split('\n').map((l, i) => paint(l, s[i], L)), keep = shPaint; shPaint = oldPaint; const was = t.split('\n').map((l, i) => paint(l, s[i], L)); shPaint = keep; return now.join('\n') === was.join('\n') && now.some(x => x.includes('"f2"')); }"""
    check('the rows of package.json have the old markup', pg.evaluate(rows, PKG))
    big = r"""() => { const L = langOf('package.json'), S = ['NODE_ENV=production PORT=3000 vite build --mode prod -w && node a.js | tee b; echo $HOME', 'vite', 'cross-env A=1 B="x y" jest --port=$PORT', "grep 'a|b --c' \"src/**/*.ts\" 2>&1"];
      const t = '{\n"scripts": {\n' + Array.from({ length: 2000 }, (_, i) => `    "s${i}": ` + JSON.stringify(S[i % 4])).join(',\n') + '\n}\n}', l = t.split('\n'), s = scan(t, L).states, now = shPaint, T = [[], []];
      for (let k = 0; k < 60; k++) for (const j of k & 1 ? [0, 1] : [1, 0]) { shPaint = j ? now : oldPaint; const a = performance.now(); for (let i = 0; i < l.length; i++) paint(l[i], s[i], L); if (k > 9) T[j].push(performance.now() - a); }
      shPaint = now; return T.map(x => x.sort((a, b) => a - b)[25]); }"""
    was, now = pg.evaluate(big); print(f'   paint, 2000 scripts, the median of 50: {was:.2f} ms before, {now:.2f} ms now')
    check('painting is not slower', now < was * 1.25 + .3, [was, now])

    # reading
    def rd(name, c, want): is_('read: ' + name, pg.evaluate(READ, c), want)
    V = lambda n, v, q='', fixed=False, part=0, cmd='x': [n, v, q, fixed, part, cmd]
    rd('one', 'PORT=3000 x', [V('PORT', '3000')])
    rd('nothing: a key, a switch, a word, -p=3', 'x src/a --watch src -w --force -p=3 $A ${B} %CC%', [])
    rd('an empty value', 'A= x', [V('A', '')]); rd('an empty value at the end', 'x --a=', [V('--a', '')])
    rd('= : / in a value', 'A=b=c U=http://localhost:8080/a?x=1 x', [V('A', 'b=c'), V('U', 'http://localhost:8080/a?x=1')])
    rd('quotes', 'A="x y" B=\'p q\' x', [V('A', 'x y', '"'), V('B', 'p q', "'")])
    is_('the place takes the quotes in, as they are in the file', pg.evaluate(RAW, 'A="x y" B=\'p q\' C= D=1&& x --e=f'), ['\\"x y\\"', "'p q'", '', '1', 'f'])
    rd('quotes in quotes', 'x --define:X=\'"prod"\' --b="a \\"c\\""', [V('--define:X', '"prod"', "'"), V('--b', 'a "c"', '"')])
    rd('$B in a value', 'A=$B C=${B:-x y} x --port=$PORT', [V('A', '$B'), V('C', '${B:-x y}'), V('--port', '$PORT')])
    rd('A=$B=c is one', 'A=$B=c x', [V('A', '$B=c')])
    rd('one name in two commands', 'A=1 x && A=2 y', [V('A', '1'), V('A', '2', part=1, cmd='y')])
    rd('the commands after || | ;', 'A=1 x || A=2 y | A=3 z;A=4 w', [V('A', '1'), V('A', '2', part=1, cmd='y'), V('A', '3', part=2, cmd='z'), V('A', '4', part=3, cmd='w')])
    rd('a flag belongs to the command before it', 'cross-env A=1 jest --m=2', [V('A', '1', cmd='jest'), V('--m', '2', cmd='jest')])
    rd('export and set', 'export A=1 && set B=2&& x', [V('A', '1', cmd='export'), V('B', '2', part=1, cmd='set')])
    rd('no command', 'A=1', [V('A', '1', cmd='')])
    rd('in brackets', '(A=1 x)', [V('A', '1')]); rd('> ends a value', 'A=1>b x', [V('A', '1')]); rd('a tab and a new line end it', 'A=1\tB=2\nx', [V('A', '1'), V('B', '2')])
    rd('an option in a value is no flag', 'NODE_OPTIONS=--max-old-space-size=4096 x', [V('NODE_OPTIONS', '--max-old-space-size=4096')])
    rd('one flag', 'x --define:process.env.X=1 --a=b,c=d --e==f', [V('--define:process.env.X', '1'), V('--a', 'b,c=d'), V('--e', '=f')])
    rd('A==b is none', 'A==b x', []); rd('in quotes none', 'set "A=1" && x \'--b=2\'', [])
    rd('cyrillic', 'A=сад x', [V('A', 'сад')])
    fixed = lambda c: [v[3] for v in pg.evaluate(READ, c)]
    for c in ('A=$(date) x', 'A=$(date +%s) x', 'A=`id` x', 'A=(x) x', 'x --f=<(y)', 'A="$(id)" x', 'A="`id -u`" x', 'A=C:\\ x', 'A=a\\ b x', 'x --a=C:\\', 'A=${A:-${B} c} x', 'A=a"b c"d x', 'A=\\"x\\" x', 'A="x', "A='x y", "A=it\\'s x"):
        is_('only to read: ' + c, fixed(c), [True])
    is_("'$(id)' is a plain text", fixed("A='$(id) `a`' x"), [False])
    is_('a value written with \\u is only to read', pg.evaluate(r"""pkgScriptAt('"k": "A=a\\u0020b x"').vars.map(v => v.fixed)"""), [True])
    is_('C:\\users is not \\u', pg.evaluate(READ, 'A="C:\\users" x'), [V('A', 'C:\\users', '"')])

    # the pair under the column
    two = '    "a\\"1": "A=1 x", "b": "B=2 y" }, "c": "C=3 z"'
    at = lambda l, c=None: pg.evaluate("([l, c]) => { const s = pkgScriptAt(l, c === null ? undefined : c); return s && [s.name, l.slice(s.a, s.b), s.vars.map(v => v.name)]; }", [l, c])
    first, second = ['a"1', '"A=1 x"', ['A']], ['b', '"B=2 y"', ['B']]
    is_('the first pair: no column, its key, its end', [at(two), at(two, 4), at(two, two.index(', "b"'))], [first] * 3)
    is_('the second pair', [at(two, two.index('"b"')), at(two, two.index('=2'))], [second] * 2)
    is_('out of the pairs, and after }', [at(two, 0), at(two, two.index('}')), at(two, two.index('C=3'))], [None] * 3)
    is_('a script with no variables', at('  "k": "vite",'), ['k', '"vite"', []])
    is_('not a script', [at(l) for l in ('', '{', '  }', '  "scripts": {', '  "n": 5,', '  "l": ["A=1 x"]', '  "k": "A=1 x', '  "k": "A=1 \\q"', '  "just a text"', '  "k":')], [None] * 10)
    gate = r"""([t, p]) => { const L = langOf(p), s = scan(t, L).states; return t.split('\n').filter((l, i) => L.pkg && s[i] === 5 && pkgScriptAt(l)).map(l => pkgScriptAt(l).name); }"""
    is_('only the section scripts of package.json (state 5)', [pg.evaluate(gate, [PKG, p]) for p in ('package.json', 'data.json', 'package-lock.json')], [['dev', 'two', 'none', 'last'], [], []])

    # writing
    def wr(c, i, w, want): is_(f'write: {c} [{i}] <- {w!r}', pg.evaluate(SET, [c, i, w]), want)
    wr('A=1 B=2 x', 0, '5', 'A=5 B=2 x'); wr('A=1 B=2 x', 1, 'http://localhost:1/a?b=c', 'A=1 B=http://localhost:1/a?b=c x')
    wr('A=1 x && A=2 y', 1, '3', 'A=1 x && A=3 y'); wr('A=1 x && A=2 y', 0, '3', 'A=3 x && A=2 y'); wr('A=1&& x', 0, 'сад', 'A=сад&& x')
    wr('A= x', 0, '1', 'A=1 x'); wr('A=1 x', 0, '', 'A= x'); wr('A="x y" x', 0, '', 'A= x'); wr("x --a='b c'", 0, '  ', 'x --a='); wr('A=1 x', 0, '""', 'A= x')
    for w in ('a b', 'a && b', 'x;y', 'a|b', 'a&b', 'a<b>c', '(a)', '=b', "it's", 'C:\\dir', '${B:-x y}', '${A:-${B} c}', 'A=1 x'): wr('A=1 B=2 x', 0, w, f'A="{w}" B=2 x'); wr('x --a=1 --b=2', 0, w, f'x --a="{w}" --b=2')
    wr('A=1 x', 0, 'a "b"', 'A="a \\"b\\"" x'); wr('A=1 x', 0, '$B', 'A=$B x'); wr('A=1 x', 0, ' a\nb\t', 'A="a b" x')
    wr('A=1 x', 0, '"x y"', 'A="x y" x'); wr('A=1 x', 0, "'x'", 'A=x x'); wr('A="1" x', 0, '2', 'A="2" x')
    wr("A='1' x", 0, 'a "b" $C', "A='a \"b\" $C' x"); wr("A='1' x", 0, "it's", 'A="it\'s" x'); wr("A='1' x", 0, '$(id)', "A='$(id)' x")
    wr("x --define:X='\"prod\"' --y=1", 0, '"dev"', "x --define:X='\"dev\"' --y=1")
    for w in ('`id`', '$(id)', 'a $(id) b', 'C:\\', 'a\\"b', '${A', 'a}'): wr('A=1 B="2 3" x', 0, w, None)
    wr('A=$(id) B=2 x', 0, '1', None); wr('A=$(id) B=2 x', 1, '1', 'A=$(id) B=1 x'); wr('A=1 x', 5, '1', None)
    for c in ('A="1" x', "A='x' x", 'A=${B:-x y} x', 'A=a\\b x', 'A=" x " x'):
        is_('the same value, the same line: ' + c, pg.evaluate(r"""c => { const l = '"k": ' + JSON.stringify(c), s = pkgScriptAt(l), r = pkgVarSet(l, s, 0, s.vars[0].value); return r.line === l && r.a === s.vars[0].a && r.b === s.vars[0].b; }""", c), True)
    whole = pg.evaluate(r"""t => { const l = t.split('\n'), i = l.findIndex(x => x.includes('"last"')), s = pkgScriptAt(l[i]), r = pkgVarSet(l[i], s, 0, 'a "b" \\ c'); l[i] = r.line; const o = JSON.parse(l.join('\n')); return [o.scripts.last, o.after, o.scripts.two]; }""", PKG)
    is_('the whole file is JSON after a write in the last script', whole, ['Z="a \\"b\\" \\ c" a', 'A=1 b', 'A=1 x && A="2 3" y'])
    # any value: either refused, or written and read back as it is; the neighbours stand. SET says in words what went wrong
    fuzz = r"""set => { const go = eval(set), P = ['a', ' ', '"', "'", '\\', '$', '${B}', '&&', '|', ';', '(', ')', '=', '--c=', 'C=', '%', '<', 'ж', ':', '`', '}'], C = ['A=1 B=2 x --m=3 && A=4 y', 'A="1" B=\'2\' x --m="3" ; A= y'];
      let s = 11, done = 0; const r = n => (s = s * 48271 % 2147483647) % n, bad = []; for (let i = 0; i < 20000; i++) { let w = ''; for (let k = r(6) + 1; k--;) w += P[r(P.length)]; const c = C[i & 1], j = r(4), g = go([c, j, w]); if (g === null) continue; done++; if (!/^A=/.test(g) || !/ y$/.test(g)) bad.push([c, j, w, g]); } return [done > 5000, bad.slice(0, 3)]; }"""
    is_('20000 made up values', pg.evaluate(fuzz, SET), [True, []])
    check('nothing in the console', not pg.errs, pg.errs)
    pg.context.close(); stop(srv)
done('pkg_vars')
