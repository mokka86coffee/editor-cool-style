# The variables of a script of package.json (web/js/editor/pkg-vars.js, and shWalk in languages.js, the one parser of a script): what is a variable, where
# its value stands in the line, the line with a new value, a switch taken out and put back. Nothing on the screen uses it yet. The colours stay as they were: OLD is shPaint as it was
# before shWalk, word for word, and the new one gives the same markup, sign for sign.
#   python3 .claude/tests/pkg_vars.py
from beacon_test import *
import json, random, re, shlex, subprocess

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
# the fields: [kind, sep, name, value]; FROM: the text from the start of the word to the end of the value
KINDS = r"""c => { const l = '    "k": ' + JSON.stringify(c) + ',', s = pkgScriptAt(l, 8); return s.vars.map(v => [v.kind, v.sep, v.name, v.value]); }"""
FROM = r"""c => { const l = '    "k": ' + JSON.stringify(c) + ',', s = pkgScriptAt(l, 8); return s.vars.map(v => JSON.parse('"' + l.slice(v.at, v.b) + '"')); }"""
# steps on one list of fields, as an open window makes them: [i, 'text'] a value, [i, true | false] a switch. The script after every step (null: refused, the line stays);
# in words, what is wrong with the list that came back: every field must stand where the list says
STEPS = r"""([c, steps]) => {
  let l = '    "k": ' + JSON.stringify(c) + ',', s = pkgScriptAt(l, 8); const n = s.vars.length, out = [];
  for (const [i, w] of steps) {
    const r = typeof w === 'string' ? pkgVarSet(l, s, i, w) : pkgVarOn(l, s, i, w); if (!r) { out.push(null); continue; }
    const old = s; l = r.line; s = r.script;
    if (s.vars.length !== n || s.a !== old.a || l[s.a] !== '"' || l.slice(s.b) !== ',') return 'the list is broken';
    for (const v of s.vars) {
      if (!v.on) { if (v.a !== v.b || v.at !== v.a) return 'an absent switch has a length'; continue; }
      const t = l.slice(v.at, v.b), name = JSON.stringify(v.name).slice(1, -1); if (v.kind !== 'pos' && !t.startsWith(name + (v.kind === 'sw' ? '' : v.sep))) return 'a wrong place: ' + t;
      const x = { a: v.a, b: v.b }; if (v.kind !== 'sw') { pvRead(x, l); if (x.value !== v.value) return 'a wrong value: ' + x.value + ' for ' + v.value; }
    }
    out.push(JSON.parse(l.slice(s.a, s.b)));
  }
  return out; }"""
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
    have = pg.evaluate("[typeof shWalk, typeof pkgScriptAt, typeof pkgText, typeof pkgVarSet, typeof pvWords, typeof pkgVarOn]"); is_('the functions are there', have, ['function'] * 6)
    if have != ['function'] * 6: pg.context.close(); stop(srv); done('pkg_vars'); raise SystemExit(1)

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
    check('painting is not slower', now < was * 1.2 + .2, [was, now])

    # reading
    def rd(name, c, want): is_('read: ' + name, pg.evaluate(READ, c), want)
    V = lambda n, v, q='', fixed=False, part=0, cmd='x': [n, v, q, fixed, part, cmd]
    rd('one', 'PORT=3000 x', [V('PORT', '3000')])
    rd('nothing: a word, $NAME', 'x src $A ${B} %CC% -- a', [])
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

    # the fields of the window
    def kn(c, *want): is_('fields: ' + c, pg.evaluate(KINDS, c), [list(w) for w in want])
    flag, sw, env, pos = (lambda n, v: ('flag', ' ', n, v)), (lambda n: ('sw', '', n, '')), (lambda n, v: ('env', '=', n, v)), (lambda v: ('pos', '', '', v))
    eq = lambda n, v: ('flag', '=', n, v)
    kn('cross-env APP_ENV=shop NODE_OPTIONS=--max-old-space-size=4096 vite --port 8001 --mode prod --progress', env('APP_ENV', 'shop'), env('NODE_OPTIONS', '--max-old-space-size=4096'), flag('--port', '8001'), flag('--mode', 'prod'), sw('--progress'))
    kn('node --inspect-brk=9229 ./node_modules/.bin/jest -w', eq('--inspect-brk', '9229'), pos('./node_modules/.bin/jest'), sw('-w'))
    kn('eslint src --ext .ts,.tsx --max-warnings 0', flag('--ext', '.ts,.tsx'), flag('--max-warnings', '0')); kn('tsc --noEmit -p ./tsconfig.json', sw('--noEmit'), flag('-p', './tsconfig.json'))
    kn('x --f=v --f v -p=3', eq('--f', 'v'), flag('--f', 'v'), eq('-p', '3')); kn('x --a 1 --a 2 -w -w', flag('--a', '1'), flag('--a', '2'), sw('-w'), sw('-w'))
    kn('npm run test:ci && cross-env A="x y" node tools/deploy.js --b c', env('A', 'x y'), pos('tools/deploy.js'), flag('--b', 'c'))
    kn('npm run x -- --port 3', flag('--port', '3')); kn('npm ./a', ); kn('npm run ./a', pos('./a')); kn('./run.sh a', ); kn('"./my run.sh" $D/a.js', pos('$D/a.js')); kn('A=1 $D/x -w', env('A', '1'), sw('-w'))
    kn('grep "src/**/*.ts" $F ./$X/a.js', pos('src/**/*.ts'), pos('./$X/a.js')); kn("x --a 'b c' --d $E", flag('--a', 'b c'), flag('--d', '$E'))
    kn('x --a && b', sw('--a')); kn('x --a & node b', sw('--a')); kn('x --a 2>&1', sw('--a')); kn('x --a > b', sw('--a')); kn('(x --a)', sw('--a')); kn('x --a B=1 -1 -- c', flag('--a', 'B=1'), sw('-1'))
    kn('x --a ./b\\ c.js -w', flag('--a', './b\\ c.js'), sw('-w'))
    # NAME=value after a flag is the value of the flag, not a variable: a switch taken out would leave it behind
    kn('docker run -e A=1 img', flag('-e', 'A=1')); kn('docker run --env K=v --define K=1 img', flag('--env', 'K=v'), flag('--define', 'K=1'))
    kn('docker run -e A=1 ./img -w', flag('-e', 'A=1'), pos('./img'), sw('-w')); kn('cross-env A=1 node x.js', env('A', '1'), pos('x.js'))
    kn('node x.js -e A=1 && B=2 run', pos('x.js'), flag('-e', 'A=1'), env('B', '2')); kn('x --a=1 B=2 y', eq('--a', '1'), env('B', '2'))
    is_('the command after such a value is the one before it', [v[4:] for v in pg.evaluate(READ, 'docker run -e A=1 img -p 80')], [[0, 'docker'], [0, 'docker']])
    is_('from the start of the word', pg.evaluate(FROM, 'A="1 2" x --b=3 --c  4 ./d -w'), ['A="1 2"', '--b=3', '--c  4', './d', '-w'])
    is_('the number and the name of the command', [v[4:] for v in pg.evaluate(READ, 'x -a && y -b 1 ./c')], [[0, 'x'], [1, 'y'], [1, 'y']])
    is_('only to read, the new kinds', [fixed(c) for c in ('x --a $(date)', 'x --a `id`', 'x ./a\\ b', 'x ./$(id)', 'x --a$(id)', 'x --a "b', 'x -I"a b"')], [[True]] * 7)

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
    # the list of fields stays while the window is open
    def st(c, steps, *want): is_(f'steps: {c} {steps}', pg.evaluate(STEPS, [c, steps]), list(want))
    st('x --port 8001 -w', [[0, 'abc'], [0, ''], [0, '-5'], [0, '9'], [0, '8001']], 'x --port abc -w', 'x --port "" -w', 'x --port -5 -w', 'x --port 9 -w', 'x --port 8001 -w')
    st('x --mode prod && y', [[0, 'a b'], [0, 'dev']], 'x --mode "a b" && y', 'x --mode dev && y')
    st('x ./a.js --f=v --f v', [[0, 'b'], [0, ''], [0, 'c d'], [1, '1'], [2, '2'], [1, '']], 'x b --f=v --f v', 'x "" --f=v --f v', 'x "c d" --f=v --f v', 'x "c d" --f=1 --f v', 'x "c d" --f=1 --f 2', 'x "c d" --f= --f 2')
    st('x --a 1 --a 1 && y --b 2 ./c', [[1, '3'], [2, '#4'], [3, '#d']], 'x --a 1 --a 3 && y --b 2 ./c', 'x --a 1 --a 3 && y --b "#4" ./c', 'x --a 1 --a 3 && y --b "#4" "#d"')
    st('A=1 x --a=1 --b 1 --c ~/d', [[0, '#'], [1, '#'], [2, '~'], [3, '~/e'], [3, '/f'], [3, '~/d']], 'A=# x --a=1 --b 1 --c ~/d', 'A=# x --a=# --b 1 --c ~/d', 'A=# x --a=# --b "~" --c ~/d', 'A=# x --a=# --b "~" --c ~/e', 'A=# x --a=# --b "~" --c /f', 'A=# x --a=# --b "~" --c ~/d')
    st("x --a ' b ' --c=\"d\" --e f", [[0, 'g'], [0, ' b '], [1, 'h i'], [1, 'd'], [2, '"j k'], [2, '"j k"'], [2, 'f']], "x --a 'g' --c=\"d\" --e f", "x --a ' b ' --c=\"d\" --e f", "x --a ' b ' --c=\"h i\" --e f", "x --a ' b ' --c=\"d\" --e f",
       "x --a ' b ' --c=\"d\" --e \"\\\"j k\"", "x --a ' b ' --c=\"d\" --e \"j k\"", "x --a ' b ' --c=\"d\" --e f")
    st('x --a 1 --b="\\\\\\\\c"', [[0, '\\\\d\\e'], [1, '\\\\f']], 'x --a "\\\\\\\\d\\e" --b="\\\\\\\\c"', 'x --a "\\\\\\\\d\\e" --b="\\\\\\\\f"')   # two \ in a row are doubled: the shell makes one of them
    st('x --a b>c.log', [[0, '2']], 'x --a "2">c.log')
    st('x --a 1 -w', [[0, '$(id)'], [0, '`id`'], [0, 'a\\'], [1, 'z'], [0, False], [9, '1'], [9, True]], *[None] * 7); st('x --a $(id) --b$(id)', [[0, '1'], [1, False]], None, None)
    is_('a quoted one after a flag is only to read', fixed('docker run -e A="x y" img'), [True])
    wr('docker run -e A=1 img', 0, 'A=2', 'docker run -e A=2 img')
    st('docker run -e A=1 img', [[0, False]], None)
    # a switch: out, and back to its place
    st('x -w', [[0, False], [0, True], [0, False], [0, True]], 'x', 'x -w', 'x', 'x -w'); st('x -w', [[0, False], [0, False], [0, True], [0, True]], 'x', 'x', 'x -w', 'x -w')
    st('x -a -b -c 1', [[0, False], [1, False], [1, True], [0, True]], 'x -b -c 1', 'x -c 1', 'x -b -c 1', 'x -a -b -c 1')
    st('x -a -b -c 1', [[1, False], [0, False], [0, True], [2, '22'], [1, True]], 'x -a -c 1', 'x -c 1', 'x -a -c 1', 'x -a -c 22', 'x -a -b -c 22')
    st('A=1 x -w -w && y ./z', [[1, False], [0, 'long one'], [3, './q'], [1, True]], 'A=1 x -w && y ./z', 'A="long one" x -w && y ./z', 'A="long one" x -w && y ./q', 'A="long one" x -w -w && y ./q')
    st('x -a&& y -b', [[0, False], [1, False], [0, True], [1, True]], 'x && y -b', 'x && y', 'x -a&& y', 'x -a&& y -b'); st('-w', [[0, False], [0, True]], '', '-w'); st('x 2 -w>c', [[0, False], [0, True]], 'x 2 >c', 'x 2 -w>c')
    st('x\t-a\t-b', [[0, False], [1, False], [1, True], [0, True]], 'x\t-b', 'x', 'x\t-b', 'x\t-a\t-b')
    is_('an absent switch takes no value', pg.evaluate("""() => { const l = '"k": "x -w"', s = pkgScriptAt(l), r = pkgVarOn(l, s, 0, false); return [pkgVarSet(r.line, r.script, 0, 'a'), s.vars[0].on, r.script.vars[0].on]; }"""), [None, True, False])
    # made up steps on one list, then every field back to what it was: the very same script
    rng, mix = random.Random(5), 'A=1 B="2 3" x --m=3 --n 4 -v -w ./f.js --o \'5\' -u && C= y -v --n 4 -z>g.log'
    kinds = [v[0] for v in pg.evaluate(KINDS, mix)]; first_v = [v[3] for v in pg.evaluate(KINDS, mix)]; bad = []
    for _ in range(300):
        steps = [[i, rng.random() < .5 if kinds[i] == 'sw' else ''.join(rng.choice(['a', ' ', '"', "'", '\\', '$B', '&&', '|', '-', '#', '~', '=', '2', '>', '(']) for _ in range(rng.randint(0, 4)))] for i in (rng.randrange(len(kinds)) for _ in range(12))]
        back = [[i, True if kinds[i] == 'sw' else first_v[i]] for i in rng.sample(range(len(kinds)), len(kinds))]
        g = pg.evaluate(STEPS, [mix, steps + back])
        if isinstance(g, str) or g[-1] != mix: bad.append([steps, g if isinstance(g, str) else g[-1]])
    is_('300 made up rows of steps, and all back', bad[:2], [])

    # what is written, read by others: python's shlex and /bin/sh, never by the parser of the project. The words are only printed (printf is a part of sh; no PATH, an empty folder)
    tpl = 'x A=1 --m=3 --n 4 ./f.js B="5" -w --q "6" --r \'7\' --s=\'8\' z'; base = shlex.split(tpl); where = [(1, 'A='), (2, '--m='), (4, ''), (5, ''), (6, 'B='), (9, ''), (11, ''), (12, '--s=')]
    names = [v[0] for v in pg.evaluate(KINDS, tpl)]; vals = [i for i, k in enumerate(names) if k != 'sw']; is_('the template has these fields', len(vals), len(where))
    def typed(w):                                                                             # what a person means by the text in the field
        s = re.sub(r'[\x00-\x1f\x7f]', ' ', w).strip(' '); return s[1:-1] if len(s) > 1 and s[0] in '"\'' and s.find(s[0], 1) == len(s) - 1 else s
    P = ['a', 'b7', '2', ' ', ' ', '"', "'", '\\', '\\\\', '&&', '&', '|', ';', '(', ')', '<', '>', '=', '--c=', 'C=', '%', '#', '~', '*', '?', '!', ':', '/', '.', '-', 'ж', '\t', '\n', ',']
    ask = [[rng.randrange(len(vals)), ''.join(rng.choice(P) for _ in range(rng.randint(0, 6)))] for _ in range(2000)]
    lines = pg.evaluate("""([c, ask]) => { const l = '    "k": ' + JSON.stringify(c), s = pkgScriptAt(l, 8); return ask.map(([i, w]) => { const r = pkgVarSet(l, s, i, w); return r && r.line; }); }""", [tpl, [[vals[k], w] for k, w in ask]])
    cases = []
    for (k, w), l in zip(ask, lines):
        if l is not None: want = list(base); at_, pre = where[k]; want[at_] = pre + typed(w); cases.append((w, json.loads('{' + l + '}')['k'], want))
    check('most of the made up values are written', len(cases) > 1200, len(cases)); print(f'   {len(cases)} of 2000 written, the rest refused')
    refused = [w for (k, w), l in zip(ask, lines) if l is None and '\\' not in w]; is_('only a value with a \\ is refused here', refused[:3], [])
    def words(c):
        try: return shlex.split(c)                                                           # knows no comments: # is the business of sh
        except ValueError as e: return str(e)
    is_('shlex reads the value that was typed, and the same neighbours', [(w, c, words(c)) for w, c, want in cases if words(c) != want][:3], [])
    empty = tempfile.mkdtemp(prefix='sh-', dir=TMP)
    out = subprocess.run(['/bin/sh'], input='set -f\n' + ''.join("set -- " + c + "\nprintf '%s\\0' \"$@\" '<end>'\n" for _, c, _ in cases), capture_output=True, text=True, cwd=empty, env={'PATH': '', 'HOME': '/nobody', 'LC_ALL': 'en_US.UTF-8'}, timeout=60)
    got = [g.split('\0')[:-1] for g in out.stdout.split('<end>\0')][:-1]; is_('the shell has nothing to say', [out.stderr[:200], out.returncode, len(got), os.listdir(empty)], ['', 0, len(cases), []])
    is_('and /bin/sh reads the same', [(w, c, g) for (w, c, want), g in zip(cases, got) if g != want][:3], [])
    is_('a value that runs a command is refused in every field', pg.evaluate("""([c, I]) => { const l = '"k": ' + JSON.stringify(c), s = pkgScriptAt(l); return I.flatMap(i => ['$(id)', 'a`id`', '"$(id)"', 'b $(id) c'].filter(w => s.vars[i].q !== "'" && pkgVarSet(l, s, i, w))); }""", [tpl, vals]), [])

    # any value: either refused, or written and read back as it is; the neighbours stand. SET says in words what went wrong
    fuzz = r"""set => { const go = eval(set), P = ['a', ' ', '"', "'", '\\', '$', '${B}', '&&', '|', ';', '(', ')', '=', '--c=', 'C=', '%', '<', 'ж', ':', '`', '}'], C = ['A=1 B=2 x --m=3 && A=4 y', 'A="1" B=\'2\' x --m="3" ; A= y'];
      let s = 11, done = 0; const r = n => (s = s * 48271 % 2147483647) % n, bad = []; for (let i = 0; i < 20000; i++) { let w = ''; for (let k = r(6) + 1; k--;) w += P[r(P.length)]; const c = C[i & 1], j = r(4), g = go([c, j, w]); if (g === null) continue; done++; if (!/^A=/.test(g) || !/ y$/.test(g)) bad.push([c, j, w, g]); } return [done > 5000, bad.slice(0, 3)]; }"""
    is_('20000 made up values', pg.evaluate(fuzz, SET), [True, []])
    check('nothing in the console', not pg.errs, pg.errs)
    pg.context.close(); stop(srv)
done('pkg_vars')
