# The tabs of the open files (paintTabs, web/js/editor/captions.js): the name with its folder, so two files of one name are told apart; one tab
# is current; typing marks it unsaved and keeps the same elements; Alt+1 and a click switch.
#   python3 .claude/tests/tabs.py
from beacon_test import *

FILES = ['src/a/grid/index.js', 'src/b/grid/index.js', 'top.js']
TABS = "[...document.querySelectorAll('#tabs .tab[data-i]')].map(t => [t.firstChild.textContent, t.lastChild.textContent, t.classList.contains('on'), t.classList.contains('dirty')])"
with browser() as br:
    srv = start(build(), project({f: f'const n = {i};\n' for i, f in enumerate(FILES)})); pg = page(br, srv.url); ready(pg)
    for i, f in enumerate(FILES): open_file(pg, f); wait(pg, f"cur.path === '{f}' && order.length === {i + 1}", 'the tab of ' + f)
    t = ev(pg, TABS); want = [['src/a/grid/', 'index.js'], ['src/b/grid/', 'index.js'], ['./', 'top.js']]
    check('a tab per file, in the order of opening, each with its folder', [x[:2] for x in t] == want, t)
    check('the last opened is the current one, nothing is unsaved', [x[2:] for x in t] == [[False, False], [False, False], [True, False]], t)
    ev(pg, "(window.__t = [...document.querySelectorAll('#tabs .tab')], 0)"); pg.focus('#ta'); pg.keyboard.type('x')
    ok = waits(pg, TABS + "[2][3]", 'the unsaved mark'); check('typing: the tab is marked unsaved, the elements stay the same', ok and ev(pg, "[...document.querySelectorAll('#tabs .tab')].every((e, i) => e === __t[i])"), ev(pg, TABS))
    key(pg, 'Alt+1'); check('Alt+1: the first tab', waits(pg, f"cur.path === '{FILES[0]}' && {TABS}[0][2]", 'the first tab'), ev(pg, TABS))
    pg.click('#tabs .tab[data-i="1"]'); check('a click: that tab, only one is current', waits(pg, f"cur.path === '{FILES[1]}' && {TABS}.map(x => x[2]).join() === 'false,true,false'", 'the second tab'), ev(pg, TABS))
    check('the unsaved mark stays on its tab', [x[3] for x in ev(pg, TABS)] == [False, False, True], ev(pg, TABS)); check('no page errors', not pg.errs, pg.errs)
done('tabs')
