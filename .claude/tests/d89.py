# D89: in the search across the project the file is named by its first row, the next rows of it have the line and the found text only.
#   python3 .claude/tests/d89.py          D89_SHOT=<file.png> also saves a picture of the search window
from beacon_test import *

ENGINE = ''.join('const v%d = needle(%d);\n' % (i, i) for i in range(10))
FILES = {'app.ts': 'const a = 1;\n', 'src/tools/search/engine.ts': ENGINE, 'src/a.ts': 'needle();\n', 'lib/b.ts': 'export const n = needle;\n'}
COL = """[...document.querySelectorAll('#pkList .pr[data-i]')].map(r => { const c = q => { const e = r.querySelector(q); return e ? getComputedStyle(e).color : ''; };
  return { t: (h => h.path + ':' + h.line)(pk.hits[+r.dataset.i]), on: r.classList.contains('on'), f: (r.querySelector('.f') || {}).textContent || '', u: c('.w u'), c: c('.f'), b: c('.x b') }; })"""
lum = lambda c: sum(int(x) for x in re.findall(r'\d+', c)[:3])
BIN = build(REPO)
with browser() as br:
    srv = start(BIN, project(FILES), home=tempfile.mkdtemp(prefix='home-', dir=TMP)); pg = page(br, srv.url)
    pg.set_viewport_size({'width': 1280, 'height': 800})
    up = waits(pg, lambda s: s['ses'] == '' and s['ws'] == 1, 'the page to connect'); time.sleep(.4)
    check('page connects', up, pg.errs)
    open_file(pg, 'app.ts'); key(pg, 'Meta+Shift+f'); pg.fill('#pkIn', 'needle')
    waits(pg, "pk.hits.length === 12 && !!document.querySelector('#pkList .pr[data-i]')", 'twelve hits'); time.sleep(.5)
    if os.environ.get('D89_SHOT'): pg.locator('#peek').screenshot(path=os.environ['D89_SHOT'])
    r = ev(pg, COL); off = [x for x in r if not x['on']]; eng = [x for x in r if 'engine.ts' in x['t']]
    first = {}; [first.setdefault(x['t'].split(':')[0], x) for x in r]
    check('the first row of every file has its folder and name', len(first) == 3 and all(x['f'] == '/'.join(p.split('/')[-2:]) for p, x in first.items()), list(first.values()))
    check('the next rows of the same file do not repeat it', len(eng) > 2 and not any(x['f'] for x in eng[1:]), eng[:3])
    check('the file name is brighter than the line number, both are quieter than the found name', off and all(lum(x['u']) < lum(x['b']) and (not x['c'] or lum(x['u']) < lum(x['c']) < lum(x['b'])) for x in off), off[:2])
    check('nothing in the console', not pg.errs, pg.errs)
    pg.context.close(); stop(srv)
done('d89')
