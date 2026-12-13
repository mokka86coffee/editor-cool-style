# D36: the search window shows a file as it is on disk now, after the file changes and after another folder is opened.
#   python3 .claude/tests/d36.py
import json
from beacon_test import *

FILES = {'app.ts': 'const a = 1;\n', 'x.ts': 'const old = "needle";\n'}
BIN = build(REPO)
HIT = "(document.querySelector('#pkPrev .hit') || {}).textContent || ''"
def look(pg, want):                                                          # search the project for needle; the preview line holds want
    key(pg, 'Meta+Shift+f'); pg.fill('#pkIn', 'needle')
    ok = waits(pg, "document.querySelectorAll('#pkList .pr[data-i]').length === 1 && (" + HIT + ").includes('" + want + "')", 'preview of ' + want)
    got = ev(pg, HIT); key(pg, 'Escape', .3); return ok, got
with browser() as br:
    srv = start(BIN, project(FILES), home=TMP); pg = page(br, srv.url)
    up = waits(pg, lambda s: s['ses'] == '' and s['ws'] == 1, 'the page to connect'); time.sleep(.4)
    check('page connects', up, pg.errs)
    open_file(pg, 'app.ts')
    check('the preview shows the file', *look(pg, 'old'))
    open(os.path.join(srv.dir, 'x.ts'), 'w').write('const fresh = "needle";\n'); time.sleep(.3)
    check('after a change on disk the preview shows the new text', *look(pg, 'fresh'))
    other = project({'app.ts': 'const b = 2;\n', 'x.ts': 'const there = "needle";\n'})
    ev(pg, "chroot(" + json.dumps(other) + ")"); time.sleep(1); key(pg, 'Escape', .3); open_file(pg, 'app.ts')
    check('the other folder is open', waits(pg, lambda s: s['root'].startswith(os.path.basename(other)), 'chroot'))
    check('in another folder the preview shows its own file', *look(pg, 'there'))
    check('nothing in the console', not pg.errs, pg.errs)
    pg.context.close()
done('d36')
