# D87: F12 on one of several same-named declarations lists them all and selects the one that was clicked, not the first by path.
#   python3 .claude/tests/d87.py
from beacon_test import *

FILES = {'a.ts': 'export function same() { return 1; }\n', 'b.ts': 'const x = 0;\nexport function same() { return 2; }\nsame();\n',
         'c.ts': 'export function same() { return 3; }\n'}
SEL = "(() => { const r = document.querySelector('#pkList .pr.on'); return r ? (h => h.path + ':' + h.line)(pk.hits[+r.dataset.i]) : ''; })()"
def f12_decl(pg, name):                                                        # the caret inside the declared name, then F12
    pg.evaluate("n => { const t = document.getElementById('ta'); t.focus(); const i = t.value.indexOf('function ' + n) + 10; t.setSelectionRange(i, i); }", name)
    key(pg, 'F12', .4)
BIN = build(REPO)
with browser() as br:
    srv = start(BIN, project(FILES), home=tempfile.mkdtemp(prefix='home-', dir=TMP)); pg = page(br, srv.url)
    up = waits(pg, lambda s: s['ses'] == '' and s['ws'] == 1, 'the page to connect'); time.sleep(.4)
    check('page connects', up, pg.errs)
    open_file(pg, 'b.ts'); f12_decl(pg, 'same')
    listed = waits(pg, "!$('peek').hidden && document.querySelectorAll('#pkList .pr.def').length === 3", 'three declarations listed')
    check('the window lists the three declarations', listed, ev(pg, "$('pkList').textContent"))
    check('the clicked declaration (b.ts:2) is the selected row', waits(pg, SEL + " === 'b.ts:2'", 'selected row'), ev(pg, SEL))
    key(pg, 'Escape', .3); open_file(pg, 'c.ts'); f12_decl(pg, 'same')
    check('in another file its own declaration is selected (c.ts:1)', waits(pg, SEL + " === 'c.ts:1'", 'selected row'), ev(pg, SEL))
    check('nothing in the console', not pg.errs, pg.errs)
    pg.context.close(); stop(srv)
done('d87')
