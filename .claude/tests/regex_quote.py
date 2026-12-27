# D441: a quote or a backtick inside a regular expression (JS/TS) opens no string, and in a Go raw string a backslash escapes nothing: the lines below
# are painted as code, their brackets have pairs, the block folds, the tree has the functions, the names are suggested. And what must stay as it was:
# templates (nested too), division, comments, </div>. The rule is rxEnd (web/js/editor/languages.js).
#   python3 .claude/tests/regex_quote.py
from beacon_test import *

BELOW = 'function below(a: number) {\n  if (a) {\n    return [a];\n  }\n}\n'
GO = 'package main\n\nvar p = `C:\\`\n\nfunc below(a int) int {\n\tif a > 0 {\n\t\treturn a\n\t}\n\treturn 0\n}\n'
# the line put above the function: every one is whole on its line, so the function below is code
RX = ['const r = /[`\'"]/g;', 'const t = /`/.test(s);', 'const f = (s) => /`/.test(s);', 'if (!/`/.test(s)) { go(); }', 'const q = s.split(/"/)[0];', "const w = s.replace(/'/g, `x`);",
      'const c = /[/`]/.test(s);', 'const e = /\\/`/.test(s);', 'const u = /https?:\\/\\//.test(s) ? { a: 1 } : `b`;', '/`/.test(s);', 'const n = a || /`/.exec(s);', 'const o = { a: /`/ };', 'export default /["`]/g;']
KEEP = ['const d = a / b / c;', 'const d = (a) / 2 + "/" + b[0] / 3;', "const d = a / b + '`' + c / 2;", 'const d = i++ / 2 + `x` + a! / 2;', 'x(); // it`s / a comment `', 'const h = `a ${b ? `in ${c}` : ""} / d`;',
        'const h = `${b}?u=/x${q ? `&p=/y` : \'\'}/z`;', 'const h = `one\n / it\'s ${b}\n two`;', '/* a ` / b */ f();', 'const h = `a\\`b`;', 'const d = of / b(`x`) / 2;', 'const d = a\n  /b(`a/b`);']
# a slash in the text of JSX: no regular expression, the template after it is whole. The first three are the ones of the review
JSX = ['<p>: / {`/api`}</p>', '<p>and - /{`/${id}`}</p>', '<p>+ / {x} <a href={`/u`}>y</a></p>', '<p>: / {`/i.png`}</p>', '<p>(/ {t(`/s.x`)})</p>', '<p>: / <a title="/i.png">it</a></p>', '<p>: / {/* don`t */}</p>',
       '<p>: / [{`x[0]/y`}]</p>', '<p>, /{2} {`/g.x`}</p>', '/ {`/i.x`}', '/path {`/i.x`}', '<p>: / a // don`t</p>',
       '<p>- / `a / b`</p>', '<p>Path: / `src/ app`</p>', '<p>: /`usr / bin`</p>', '<p>: / "a / b" c</p>']
TREE = ['<p>: / {`/i.png`}</p>', '<p>(/ {t(`/s.x`)})</p>', '<p>, /{2} {`/g.x`}</p>', '/path {`/i.x`}', '<p>- / `a / b`</p>', '<p>Path: / `src/ app`</p>', '<p>: /`usr / bin`</p>']   # railParse takes these for regular expressions, as it did before D441
TSX = 'export function App() {\n  return (\n    <div title="a">\n      <b>a</b> / <i>{x}</i>\n      <Row\n        a={`x`}\n      />\n    </div>\n  );\n}\n' + BELOW
# what is wrong with the last n lines, the function `below`: start states, brackets, strings on the screen, the pair, the fold, the tree
LOOK = """n => { const L = ta.value.split('\\n'), from = nLines - 1 - n, bad = []; let d = 0;
  for (let i = from; i < nLines; i++) { if (states[i] !== 0) bad.push('state ' + (i + 1) + '=' + states[i]); if (bmLine(i).length !== (L[i].match(/[()[\\]{}]/g) || []).length) bad.push('brackets ' + (i + 1)); }
  const shown = [...hl.children].slice(from - hlTop, nLines - hlTop).map(x => x.textContent.trim() ? [...x.querySelectorAll('span.s')].length : 0); if (shown.some(x => x)) bad.push('a string on the screen');
  const at = starts[from] + L[from].lastIndexOf('{') + 1; ta.focus(); ta.setSelectionRange(at, at); draw(); if (!bmPair || bmPair[1][0] !== nLines - 2) bad.push('pair ' + JSON.stringify(bmPair));
  if (foldEnd(from) < from + 2) bad.push('fold ' + foldEnd(from));
  if (!railParse(ta.value, railLangOf(cur.path)).list.some(o => o.name === 'below' && o.a === from && o.b === nLines - 2)) bad.push('tree');
  return bad; }"""
PAINT = "([l, p]) => { const e = document.createElement('div'); e.innerHTML = paint(l, 0, langOf(p)); return [...e.children].filter(x => x.className === 's' || x.className === 'c').map(x => x.textContent).join('|'); }"

binary = build(); proj = project({'a.ts': '\n', 'j.js': '\n', 'b.tsx': TSX, 'c.go': GO}); srv = start(binary, proj, cwd=REPO, home=tempfile.mkdtemp(prefix='home-', dir=TMP))
with browser() as br:
    pg = page(br, srv.url); ready(pg)
    open_file(pg, 'c.go'); time.sleep(.3); bad = pg.evaluate(LOOK, 6); check('Go: below `C:\\` is code', not bad, bad)
    check('Go: the raw string is `C:\\`, no more', pg.evaluate(PAINT, ['var p = `C:\\` + "a"', 'x.go']) == '`|C:\\`|"a"', pg.evaluate(PAINT, ['var p = `C:\\` + "a"', 'x.go']))
    open_file(pg, 'b.tsx'); time.sleep(.3); bad = pg.evaluate(LOOK, 5); check('TSX: </div>, a line with />', not bad, bad)
    open_file(pg, 'a.ts'); time.sleep(.3)
    put = "t => { ta.value = t; rescan(); draw(); }"
    for l in RX + KEEP:
        pg.evaluate(put, l + '\n' + BELOW); bad = pg.evaluate(LOOK, 5); check(('below a regular expression: ' if l in RX else 'as before: ') + l.replace('\n', '⏎'), not bad, bad)
    for f in ('b.tsx', 'j.js'):
        open_file(pg, f); time.sleep(.3)
        for l in JSX:
            pg.evaluate(put, l + '\n' + BELOW); bad = [b for b in pg.evaluate(LOOK, 5) if b != 'tree' or l not in TREE]; check(f'{f}, a slash in the text of JSX: {l}', not bad, bad)
        for l in RX: pg.evaluate(put, l + '\n' + BELOW); bad = pg.evaluate(LOOK, 5); check(f'{f}, below a regular expression: {l}', not bad, bad)
    for l, want in [('<p>: / {`/i.png`}</p>', '`|/i.png`'), ('<p>: / <a title="/i.png">it</a></p>', '"/i.png"'), ('<p>: / [{`x[0]/y`}]</p>', '`|x[0]/y`'), ('<p>- / `a / b`</p>', '`|a / b`'), ('<p>: / "a / b" c</p>', '"a / b"')]:
        got = pg.evaluate(PAINT, [l, 'x.tsx']); check('strings of: ' + l, got == want, got)
    n = pg.evaluate("t => railParse(t, 'tsx').list.length", 'function f(s) {\n  s.replace(/<a href="/g, (m) => {\n    return m;\n  });\n}\n'); check('the tree: a quote in /<a href="/ hides no bracket', n == 2, n)
    open_file(pg, 'a.ts'); time.sleep(.3)
    for l, want in [(RX[0], ''), (RX[5], '`|x`'), (RX[8], '`|b`'), (KEEP[0], ''), (KEEP[1], '"/"'), (KEEP[2], "'`'"), (KEEP[3], '`|x`'), (KEEP[4], '// it`s / a comment `')]:
        got = pg.evaluate(PAINT, [l, 'x.ts']); check('strings and comments of: ' + l, got == want, got)
    for l, want in [('const r = /[`\'"]/g; na', True), ('const r = /`/; const s = `na', False), ('const s = `a ${b}` + na', True), ("const s = 'na", False), ('x(); // na', False), ('a / b + na', True)]:
        check('names are suggested ' + ('after: ' if want else 'not in: ') + l, pg.evaluate("l => cmpInCode(l, l.length, 0, lang)", l) == want)
    go = pg.evaluate("() => cmpInCode('p := `C:\\\\` + na', 15, 0, langOf('x.go'))"); check('names are suggested after a Go raw string', go is True, go)
    # no second reading of a long line: 40 000 slashes with no regular expression among them
    ms = pg.evaluate("() => { const t = '(/[ '.repeat(10000), a = performance.now(); scan(t, lang); return performance.now() - a; }"); check('a long line of lone slashes: under 300 ms', ms < 300, ms)
    check('nothing in the console', not pg.errs, pg.errs)
    pg.context.close(); stop(srv)
done('regex_quote')
