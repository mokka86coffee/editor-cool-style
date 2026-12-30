# The colours of JSON (web/js/editor/languages.js): a key, a text value, a number and true/false/null differ; in the section "scripts" of package.json also
# the variables, the flags, the signs between commands and the name of a command (state 5 of scan, shPaint). No other file has the section. A key or a
# word of a command is not a name for Cmd+click. The painted text is the text of the file, sign for sign.
#   python3 .claude/tests/json_paint.py
from beacon_test import *

PKG = r'''{
  "name": "garden-planner",
  "description": "seeds && water --all; $HOME | A=1",
  "private": true,
  "weight": 12.5,
  "none": null,
  "scripts": {
    "dev": "vite",
    "build": "NODE_ENV=production PORT=3000 vite build --mode prod -w && node a.js | tee b; echo $HOME",
    "or": "test -f a || cross-env A=1 B=\"x y\" jest",
    "vars": "run ${TAG} %OUT_DIR% ${PORT:-80} --port=$PORT",
    "quoted": "grep 'a|b --c' \"src/**/*.{a|b}\" \"$HOME\" 2>&1",
    "date": "date +%Y%m%d",
    "last": "a && b" }, "after": "a && b --c",
  "files": ["dist && x", 7, false],
  "tail": "A=1 vite --w"
}
'''
NEST = '{\n  "scripts": {\n    "in": {\n      "a": "vite --w"\n    },\n    "b": "x"\n  },\n  "c": "a && b"\n}\n'
DATA = '{\n  "scripts": {\n    "dev": "A=1 vite --w && x"\n  },\n  "n": -3\n}\n'
# line n of the text t of the file p as [class, text] of its spans
ROW = "([t, p, n]) => { const L = langOf(p), s = scan(t, L).states, e = document.createElement('div'); e.innerHTML = paint(t.split('\\n')[n], s[n], L); return [...e.children].map(x => [x.className, x.textContent]); }"
SAME = "([t, p]) => { const L = langOf(p), s = scan(t, L).states, e = document.createElement('div'); return t.split('\\n').every((l, i) => { e.innerHTML = paint(l, s[i], L); return e.textContent === l; }); }"

binary = build()
srv = start(binary, project({'package.json': PKG, 'data.json': DATA, 'package-lock.json': PKG}, git=True), cwd=REPO, home=tempfile.mkdtemp(prefix='home-', dir=TMP))
with browser() as br:
    pg = page(br, srv.url, OPS); ready(pg); open_file(pg, 'package.json'); time.sleep(.3)
    lines = PKG.split('\n')
    def row(n, t=PKG, p='package.json'): return pg.evaluate(ROW, [t, p, n])
    def at(key): return next(i for i, l in enumerate(lines) if f'"{key}":' in l)
    def of(r, c): return [x[1] for x in r if x[0] == c]
    def is_(name, got, want): check(name, got == want, f'{got} != {want}')
    def value(cmd):                                                            # the painted value of one script, without its key
        return pg.evaluate("([c, l]) => { const e = document.createElement('div'); e.innerHTML = paint('\"k\": ' + JSON.stringify(c), 5, l ? langOf(l) : lang); return [...e.children].slice(2).map(x => [x.className, x.textContent]); }", [cmd, 'package.json'])

    r = row(1); is_('a key and a text value', [r[0], r[2]], [['x', '"name"'], ['s', '"garden-planner"']])
    is_('a value out of scripts is one text', row(at('description'))[2], ['s', '"seeds && water --all; $HOME | A=1"'])
    is_('true', row(at('private'))[2], ['n', 'true']); is_('a number', row(at('weight'))[2], ['n', '12.5']); is_('null', row(at('none'))[2], ['n', 'null'])
    is_('the title of the section is a key', row(at('scripts'))[0], ['x', '"scripts"'])
    is_('one command', row(at('dev'))[2:4], [['s', '"'], ['f2', 'vite']])
    r = row(at('build'))
    is_('NAME=value', [of(r, 'k'), [x for x in r if x[1] == '=']], [['NODE_ENV', 'PORT', '$HOME'], [['o', '='], ['o', '=']]])
    is_('the commands: at the start, after the variables, after each sign', of(r, 'f2'), ['vite', 'node', 'tee', 'echo'])
    is_('the key and the flags', of(r, 'x'), ['"build"', '--mode', '-w'])
    is_('&& | ;', of(r, 'o'), ['=', '=', '&', '&', '|', ';'])
    r = row(at('or')); is_('||', of(r, 'o'), ['|', '|', '=', '=']); is_('cross-env A=1 jest: two commands', of(r, 'f2'), ['test', 'cross-env', 'jest'])
    check(r'\"x y\" stays in the text', any('\\"x y\\"' in x[1] and x[0] == 's' for x in r), r)
    r = row(at('vars')); is_('${NAME}, %NAME%, $NAME', of(r, 'k'), ['${TAG}', '%OUT_DIR%', '${PORT:-80}', '$PORT']); is_('--port=value: the flag without the value', of(r, 'x')[1:], ['--port'])
    r = row(at('quoted')); is_('inside quotes only a variable', [of(r, 'k'), of(r, 'o'), of(r, 'x')[1:], of(r, 'f2')], [['$HOME'], [], [], ['grep']])
    is_('date +%Y%m%d has no variable', of(row(at('date')), 'k'), [])
    r = row(at('last')); is_('the last script, and the line after its }', [of(r, 'f2'), of(r, 'o'), r[-2]], [['a', 'b'], ['&', '&'], ['s', '"a && b --c"']])
    is_('below the section', row(at('tail'))[2], ['s', '"A=1 vite --w"'])
    is_('an array: texts, a number, a literal', [of(row(at('files')), 's'), of(row(at('files')), 'n')], [['"dist && x"'], ['7', 'false']])
    is_('an object inside scripts', [of(row(3, NEST), 'f2'), row(7, NEST)[2]], [['vite'], ['s', '"a && b"']])
    is_('scripts of data.json: keys and texts', row(2, DATA, 'data.json')[:3], [['x', '"dev"'], ['p', ':'], ['s', '"A=1 vite --w && x"']])
    is_('scripts of package-lock.json: keys and texts', row(at('last'), PKG, 'package-lock.json')[2], ['s', '"a && b"'])

    is_('a signless & and a lone --', [of(value('a & b -- c'), c) for c in ('o', 'x')], [[], []])
    is_('( before a command', of(value('(cd a && b)'), 'f2'), ['cd', 'b'])
    is_('a path is a command', of(value('./node_modules/.bin/vite -c x'), 'f2'), ['./node_modules/.bin/vite'])
    is_('-e A=1 -p 3000: the number is no command', of(value('docker run -e A=1 -p 3000'), 'f2'), ['docker'])
    for c in ['', '"', "it's $", '\\', 'a \\; b', '$', '%', '${A', 'a "b \\"c|d\\" e" | f', '$(date +%s)', '<b>&amp;', 'Привет=1 мир', '\t\n x', 'A==b', '-', '|||', 'A=', "'"]:
        got = ''.join(x[1] for x in value(c)); want = pg.evaluate('c => JSON.stringify(c)', c); is_('sign for sign: ' + repr(c), got, want)
    for t, p in ((PKG, 'package.json'), (NEST, 'package.json'), (DATA, 'data.json'), ('{ "scripts": {}, "a": "b\n"scripts": {\n "a": "vite \\"\n "b": "x\\\n}', 'package.json')):
        check(f'the painted text is the text: {p} {len(t)}', pg.evaluate(SAME, [t, p]))
    long = '    "x": "' + 'A=1 vite && ' * 200 + '"'; is_('a line over 2000 is plain', pg.evaluate("l => paint(l, 5, lang).includes('<span')", long), False)
    ms = pg.evaluate("() => { const w = ['${A', '%AB', '$A', 'A', '-a', \"'\", '\\\\\"', ' (', 'A= '].map(x => '\"' + x.repeat(1990 / x.length | 0) + '\"'), a = performance.now(); for (const l of w) paint(l, 5, lang); return performance.now() - a; }")
    check('nine awkward long values: under 60 ms', ms < 60, ms)

    # the page
    is_('names are suggested in the section out of quotes, not in a value', pg.evaluate("[cmpInCode('  na', 4, 5, lang), cmpInCode('  \"a\": \"na', 9, 5, lang)]"), [True, False])
    word = "w => { const i = ta.value.indexOf(w); ta.focus(); ta.setSelectionRange(i + 1, i + 1); return [codeWord(i, i + w.length), nameAt()]; }"
    for w in ('description', 'PORT', 'vite', 'mode'): is_(f'no name for a declaration: {w}', pg.evaluate(word, w), [False, None])
    ev(pg, "(ta.setSelectionRange(0, 0), draw())"); n0 = ops(pg, 'def')
    b = ev(pg, "(r => [r.left + r.width / 2, r.top + r.height / 2])([...document.querySelectorAll('#hl span')].find(x => x.textContent === '\"build\"').getBoundingClientRect())")
    pg.keyboard.down('Meta'); pg.mouse.click(*b); pg.keyboard.up('Meta'); time.sleep(.4); key(pg, 'F12', .4)
    is_('Cmd+click and F12 on a key ask nothing', [ops(pg, 'def') - n0, ev(pg, "$('df').hidden")], [0, True])
    pair = pg.evaluate("() => { const i = ta.value.indexOf('{', 5) + 1; ta.setSelectionRange(i, i); draw(); return bmPair && bmPair.map(x => x[0]); }")
    is_('the brackets of the section are a pair', pair, [at('scripts'), at('last')])
    seen = "[...document.querySelectorAll('#hl .f2')].map(x => x.textContent)"
    check('the commands are on the screen', 'vite' in ev(pg, seen), ev(pg, seen))
    type_text(pg, PKG.replace('"scripts"', '"scriptz"')); is_('the section renamed: its colours go', ev(pg, seen), [])
    type_text(pg, PKG); check('and come back', 'vite' in ev(pg, seen))
    type_text(pg, PKG.replace('"dev": "vite"', '"dev": "A=1 vite"')); wait(pg, "typeof cur.head === 'string'", 'the committed text')
    k = at('dev'); pg.evaluate("k => rvOpen({ a: k, na: 1, b: k, nb: 1 })", k)
    is_('the revert card: «было» and «сейчас» are painted alike', [ev(pg, f"[...document.querySelectorAll('#rvCode .q.{c} .f2')].map(x => x.textContent)") for c in ('old', 'new')], [['vite'], ['vite']])
    ev(pg, 'rvClose(true)')
    # a key and a value have two colours: nine palettes in the dark, eight on the paper of a Mac (the ninth has no light set of its own)
    two = "['x', 's', 'k'].map(c => { const e = document.createElement('span'); e.className = c; document.getElementById('hl').appendChild(e); const r = getComputedStyle(e).color; e.remove(); return r; })"
    for light in (False, True):
        pg.evaluate("l => setTheme(l ? THEMES.findIndex(t => t[0] === 'пыль') : 0)", light); pg.evaluate("l => document.documentElement.toggleAttribute('data-light-mac', l)", light)
        bad = [i for i in range(8 if light else 9) if len(set(ev(pg, f'(setSyn({i}), {two})'))) < 3]; is_('a key, a value and a variable differ, ' + ('light' if light else 'dark'), bad, [])
    check('nothing in the console', not pg.errs, pg.errs)
    pg.context.close(); stop(srv)
done('json_paint')
