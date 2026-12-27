# Go to definition on the page: names in any script, a name imported from a package, an ordinary name.
#   python3 .claude/tests/def_page.py
from beacon_test import *

FILES = {'uni.js': 'const имя = 1;\nconsole.log(имя)\n',
         'pkg.js': "import { x } from 'left-pad';\nconsole.log(x);\n",
         'plain.js': 'function plain() { return 1; }\nplain();\n'}

def f12_at(pg, needle, nth=-1, shift=1):                                         # the caret inside the last (nth) occurrence of needle, then F12
    pg.evaluate("([n, k, s]) => { const t = document.getElementById('ta'); t.focus(); const i = k < 0 ? t.value.lastIndexOf(n) : t.value.indexOf(n); t.setSelectionRange(i + s, i + s); }", [needle, nth, shift])
    key(pg, 'F12', .4)

BIN = build()
with browser() as br:
    srv = start(BIN, project(FILES), home=tempfile.mkdtemp(prefix='home-', dir=TMP))
    pg = page(br, srv.url)
    waits(pg, lambda s: s['ses'] == '' and s['ws'] == 1, 'the page to connect')
    open_file(pg, 'uni.js'); f12_at(pg, 'имя)', -1, 1)
    check('a name with Cyrillic letters: the declaration is shown', waits(pg, "!$('df').hidden && /const имя/.test($('dfCode').textContent)", 'def card'), ev(pg, "$('dfCode').textContent"))
    key(pg, 'Escape')
    open_file(pg, 'pkg.js'); f12_at(pg, 'x);', -1, 0)
    check('a name from a package: the caption says «из пакета left-pad»', waits(pg, "!$('df').hidden && /из пакета left-pad/.test($('dfCode').textContent)", 'package caption'), ev(pg, "$('dfCode').textContent"))
    key(pg, 'Escape')
    open_file(pg, 'plain.js'); f12_at(pg, 'plain();', -1, 2)
    check('an ordinary name still finds its declaration', waits(pg, "!$('df').hidden && /function plain/.test($('dfCode').textContent)", 'def card'), ev(pg, "$('dfCode').textContent"))
    # D122: the window code in the editor's face (editor/view.js measure → --code-*), also after a change of font and size in the menu while it is open
    FACE = "(e => { const s = getComputedStyle(e); return [s.fontFamily, s.fontSize, s.lineHeight]; })"
    for step in ('', 'setFont(fi + 1); setSize(szI === 2 ? 1 : szI + 1)'):
        if step: ev(pg, step); time.sleep(.4)
        m = ev(pg, f"[{FACE}(document.getElementById('hl')), {FACE}($('dfCode').querySelector('.q'))]")
        check('D122: the window code as the editor code' + (' after another font and size' if step else ''), ev(pg, "!$('df').hidden") and m[0] == m[1], m)
    key(pg, 'Escape')
    # D483: Cmd+B on a name is what F12 and Cmd+click do; the tree is on Cmd+G
    pg.evaluate("() => { const t = document.getElementById('ta'); t.focus(); const i = t.value.indexOf('plain();') + 2; t.setSelectionRange(i, i); }"); key(pg, 'Meta+b', .4)
    check('D483: Cmd+B on a name opens the definition window, not the tree', waits(pg, "!$('df').hidden && /function plain/.test($('dfCode').textContent)", 'def card', 4) and ev(pg, '!oc.on'), ev(pg, "[$('df').hidden, oc.on]"))
    key(pg, 'Escape'); key(pg, 'Meta+g', .5)
    check('D483: Cmd+G opens the tree', ev(pg, 'oc.on'))
    key(pg, 'Meta+g', .4); check('D483: Cmd+G closes it, from its own box', ev(pg, '!oc.on'))
    check('no page errors', not pg.errs, pg.errs)
    pg.context.close(); stop(srv)
done('def_page')
