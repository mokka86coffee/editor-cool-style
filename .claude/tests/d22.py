# D22: an emoji before the found word does not shift the selection after a search across the project.
#   python3 .claude/tests/d22.py
from beacon_test import *

FILES = {'app.ts': 'const a = 1;\n', 'e.ts': 'const s = "😀😀 needle here";\nconst t = "😀 needle";\n'}
BIN = build(REPO)
with browser() as br:
    srv = start(BIN, project(FILES), home=tempfile.mkdtemp(prefix='home-', dir=TMP)); pg = page(br, srv.url)
    up = waits(pg, lambda s: s['ses'] == '' and s['ws'] == 1, 'the page to connect'); time.sleep(.4)
    check('page connects', up, pg.errs)
    open_file(pg, 'app.ts')
    key(pg, 'Meta+Shift+f'); pg.fill('#pkIn', 'needle')
    check('search across the project finds both lines', waits(pg, "document.querySelectorAll('#pkList .pr[data-i]').length === 2", 'project search'))
    key(pg, 'Enter', .8)
    sel = "(() => { const t = $('ta'); return t.value.slice(t.selectionStart, t.selectionEnd); })()"
    check('Enter selects the found word after two emoji', waits(pg, sel + " === 'needle'", 'selection'), ev(pg, 'JSON.stringify(' + sel + ')'))
    key(pg, 'Meta+Shift+f'); pg.fill('#pkIn', 'needle'); waits(pg, "document.querySelectorAll('#pkList .pr[data-i]').length === 2", 'project search')
    key(pg, 'ArrowDown'); key(pg, 'Enter', .8)
    check('the second line selects the word too', waits(pg, sel + " === 'needle'", 'selection'), ev(pg, 'JSON.stringify(' + sel + ')'))
    check('nothing in the console', not pg.errs, pg.errs)
    pg.context.close()
done('d22')
