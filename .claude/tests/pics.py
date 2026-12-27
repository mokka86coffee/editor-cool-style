# The pictures of the scenes (scene/pics.js, /img/): no theme but «закат» and «штукатурка» asks for any (their own tests: theme_zakat.py, theme_shtukaturka.py); picsFor brings them all and builds the scene once, a missing one leaves null and no error, '' lets go.
#   python3 .claude/tests/pics.py
from beacon_test import *

d = project({'src/a.ts': 'export const a = 1;\n'}); BIN = build()
with browser() as br:
    srv = start(BIN, d); pg = page(br, srv.url); asked, errs = [], []
    pg.on('request', lambda r: '/img/' in r.url and asked.append(r.url)); pg.on('pageerror', lambda e: errs.append(str(e)))
    pg.reload(); ready(pg); n = ev(pg, 'THEMES.length') - 2
    for t in ev(pg, 'THEMES.map(t => t[0])'):
        if t not in ('закат', 'штукатурка'): ev(pg, f"setTheme(THEMES.findIndex(t => t[0] === '{t}'))"); time.sleep(.2)
    ev(pg, 'setTheme(0)'); time.sleep(.2)
    check(f'the page and its {n} themes without pictures: no request to /img/', not asked, asked)
    ev(pg, "void (window.__b = 0, build = (f => () => { __b++; f(); })(build))")
    check('not here at once', ev(pg, "picsFor('zakat') === null"))
    check('then all five, the scene built once', waits(pg, "picsFor('zakat')", 'the pictures') and ev(pg, "[Object.values(picsFor('zakat')).map(i => i.naturalWidth), __b]") == [[796, 863, 1394, 1361, 66], 1] and len(asked) == 5, asked)
    ev(pg, "void picsFor('shtukaturka')"); check('the other theme: its three', waits(pg, "picsFor('shtukaturka')", 'the pictures') and ev(pg, "Object.values(picsFor('shtukaturka')).map(i => i.naturalWidth)") == [2340, 2058, 1029])
    check('let go', ev(pg, "picsFor('') === null && picsGot === null"))
    ev(pg, "void (PICS.zakat.push('nope'), picsFor('zakat'))"); time.sleep(1)
    check('one did not come: null, no error, no build', ev(pg, "picsFor('zakat') === null && __b === 2") and not errs, errs)
done('pics')
