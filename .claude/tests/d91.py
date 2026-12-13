# D91: keywords and words inside strings and comments are not names: Cmd held over them underlines nothing,
# Cmd+click and F12 on them ask nothing. F12 on an empty line does nothing. The texts name the key per platform.
#   python3 .claude/tests/d91.py
from beacon_test import *

FILES = {'k.js': "const val = 'word inside';\n// note in comment\nfunction f() { return val; }\n\nf();\n"}
COUNT = "() => { window.defN = 0; const o = window.call; window.call = (op, a) => { if (op === 'def') window.defN++; return o(op, a); }; }"
AT = """n => { const t = document.getElementById('ta'), o = t.value.indexOf(n) + 1, ln = lineAt(o), r = t.getBoundingClientRect(), pl = parseFloat(getComputedStyle(t).paddingLeft) || 0;
  return [r.left + pl + (o - starts[ln] + .5) * CHW, r.top + (ln + .5) * LH]; }"""

def hover(pg, word):                                                             # Cmd held over word: is it underlined?
    x, y = pg.evaluate(AT, word); pg.mouse.move(x, y); pg.keyboard.down('Meta'); time.sleep(.15)
    v = ev(pg, "!$('jl').hidden"); pg.keyboard.up('Meta'); time.sleep(.1); return v

def cmd_click(pg, word):
    x, y = pg.evaluate(AT, word); pg.mouse.move(x, y); pg.keyboard.down('Meta'); pg.mouse.click(x, y); pg.keyboard.up('Meta'); time.sleep(.4)

BIN = build()
with browser() as br:
    srv = start(BIN, project(FILES), home=tempfile.mkdtemp(prefix='home-', dir=TMP))
    pg = page(br, srv.url)
    waits(pg, lambda s: s['ses'] == '' and s['ws'] == 1, 'the page to connect')
    open_file(pg, 'k.js'); pg.evaluate(COUNT)
    seen = [hover(pg, w) for w in ('const', 'return', 'word', 'note', 'val;')]
    check('Cmd held: keywords and words in strings and comments are not underlined, a name is', seen == [False, False, False, False, True], seen)
    for w in ('const', 'return', 'word', 'note'): cmd_click(pg, w)
    check('Cmd+click on a keyword, a string, a comment: no request, nothing opens', ev(pg, "window.defN === 0 && $('df').hidden && $('peek').hidden"), ev(pg, "[window.defN, $('df').hidden, $('peek').hidden]"))
    pg.evaluate("() => { const t = document.getElementById('ta'), i = t.value.indexOf('function f') + 9; t.focus(); t.setSelectionRange(i, i); }")
    key(pg, 'F12', .5); wait(pg, "!$('peek').hidden", 'the where-used window'); key(pg, 'Escape', .3)
    pg.evaluate("() => { const t = document.getElementById('ta'), i = t.value.indexOf('\\n\\n') + 1; t.focus(); t.setSelectionRange(i, i); }")
    n0 = ev(pg, "window.defN"); key(pg, 'F12', .6)
    check('F12 on an empty line: nothing opens, nothing is asked', ev(pg, "$('peek').hidden && $('df').hidden") and ev(pg, "window.defN") == n0, ev(pg, "[$('peek').hidden, window.defN]"))
    docs = open(os.path.join(REPO, 'README.md')).read() + open(os.path.join(REPO, 'HOTKEYS.md')).read()
    check('the docs name the key per platform, not «Cmd/Ctrl + клик»', 'Cmd/Ctrl + клик' not in docs and 'Ctrl + клик на Windows' in docs)
    check('no page errors', not pg.errs, pg.errs)
    pg.context.close(); stop(srv)
done('d91')
