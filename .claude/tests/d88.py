# D88: a file name wider than the column of the list is cut with an ellipsis: the row is one line, the line number and the found name in sight, the whole path over the code.
#   python3 .claude/tests/d88.py
from beacon_test import *

DEEP = '/'.join(['some-folder-name-%d' % i for i in range(6)]) + '/'
LONG = 'a_very_long_file_name_that_does_not_fit_into_the_path_column_at_all_' + 'x' * 30 + '.ts'
FILES = {'app.ts': 'const a = 1;\n', DEEP + LONG: 'const needle = 1;\n', 'short.ts': 'needle;\n'}
ROWS = """[...document.querySelectorAll('#pkList .pr[data-i]')].map(r => { const b = r.getBoundingClientRect(), f = r.querySelector('.f'), x = r.querySelector('.x').getBoundingClientRect(), w = r.querySelector('.w');
  return { t: (h => h.path + ':' + h.line)(pk.hits[+r.dataset.i]), h: b.height, inside: b.right <= $('peek').getBoundingClientRect().left + RG.g.list, name: x.width, cut: [...f.children].some(e => e.scrollWidth > e.clientWidth), n: w.textContent, seen: w.getBoundingClientRect().width > 20 }; })"""
def look(pg, w):
    pg.set_viewport_size({'width': w, 'height': 800}); time.sleep(.3)
    key(pg, 'Meta+Shift+f'); pg.fill('#pkIn', 'needle')
    waits(pg, "document.querySelectorAll('#pkList .pr[data-i]').length === 2", 'two hits'); time.sleep(.3)
    r = ev(pg, ROWS); key(pg, 'Escape', .3); return r
BIN = build(REPO)
with browser() as br:
    srv = start(BIN, project(FILES), home=tempfile.mkdtemp(prefix='home-', dir=TMP)); pg = page(br, srv.url)
    up = waits(pg, lambda s: s['ses'] == '' and s['ws'] == 1, 'the page to connect'); time.sleep(.4)
    check('page connects', up, pg.errs)
    open_file(pg, 'app.ts')
    for w in (900, 1280):
        r = look(pg, w)
        check('at %dpx a row is one line inside the column, the found name in sight' % w, r and all(x['h'] == 30 and x['inside'] and x['name'] > 30 for x in r), r)
    check('the line number stays in sight on the long item', r and any(x['t'].endswith(LONG + ':1') and x['n'] == '1' and x['seen'] and x['cut'] for x in r), r)
    check('nothing in the console', not pg.errs, pg.errs)
    pg.context.close(); stop(srv)
done('d88')
