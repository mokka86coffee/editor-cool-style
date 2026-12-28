# D83: the usages of a name list the whole name only, not longer names that contain it.
#   python3 .claude/tests/d83.py
from beacon_test import *

FILES = {'a.js': 'function get() { return 1; }\nget();\n', 'b.js': 'getUser();\nconst target = 1;\n'}
# the rows of the list as they are seen on the screen: file:line text; the name of a file stands only in its first row
LIST = """(() => { const box = $('pkList').getBoundingClientRect(); let file = '';
  return [...document.querySelectorAll('#pkList .pr')].filter(r => { const b = r.getBoundingClientRect(); return b.width > 0 && b.height > 0 && b.bottom > box.top && b.top < box.bottom && b.top < innerHeight && r.checkVisibility({ opacityProperty: true, visibilityProperty: true }); })
    .map(r => { const t = c => (r.querySelector(c) || { textContent: '' }).textContent.trim(); file = t('.f') || file; return `${file}:${t('.w')} ${t('.x')}`; }).join(' | '); })()"""

BIN = build()
with browser() as br:
    srv = start(BIN, project(FILES), home=tempfile.mkdtemp(prefix='home-', dir=TMP))
    pg = page(br, srv.url)
    check('page connects', waits(pg, lambda s: s['ses'] == '' and s['ws'] == 1, 'the page to connect'), pg.errs)
    open_file(pg, 'a.js')
    pg.evaluate("() => { const t = document.getElementById('ta'); t.focus(); t.setSelectionRange(10, 10); }")   # the caret inside get on the declaration line
    key(pg, 'F12', .4)
    check('on the declaration the usages of get are listed', waits(pg, "/определение/.test($('pkScope').textContent) && /(^| )a\\.js:2 get\\(\\);/.test(" + LIST + ")", 'usages list'), ev(pg, LIST))
    check('a line with only getUser or target is not listed', not re.search(r'b\.js|getUser|target', ev(pg, LIST)), ev(pg, LIST))
    check('no page errors', not pg.errs, pg.errs)
    pg.context.close(); stop(srv)
done('d83')
