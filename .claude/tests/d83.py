# D83: the usages of a name list the whole name only, not longer names that contain it.
#   python3 .claude/tests/d83.py
from beacon_test import *

FILES = {'a.js': 'function get() { return 1; }\nget();\n', 'b.js': 'getUser();\nconst target = 1;\n'}
LIST = "pk.hits.slice(...((r = document.querySelectorAll('#pkList .pr[data-i]')) => [0, r.length])()).map(h => h.path + ':' + h.line).join(' ')"

BIN = build()
with browser() as br:
    srv = start(BIN, project(FILES), home=tempfile.mkdtemp(prefix='home-', dir=TMP))
    pg = page(br, srv.url)
    check('page connects', waits(pg, lambda s: s['ses'] == '' and s['ws'] == 1, 'the page to connect'), pg.errs)
    open_file(pg, 'a.js')
    pg.evaluate("() => { const t = document.getElementById('ta'); t.focus(); t.setSelectionRange(10, 10); }")   # the caret inside get on the declaration line
    key(pg, 'F12', .4)
    check('on the declaration the usages of get are listed', waits(pg, "/определение/.test($('pkScope').textContent) && /a\\.js:2/.test(" + LIST + ")", 'usages list'), ev(pg, LIST))
    check('a line with only getUser or target is not listed', 'b.js' not in ev(pg, LIST), ev(pg, LIST))
    check('no page errors', not pg.errs, pg.errs)
    pg.context.close(); stop(srv)
done('d83')
