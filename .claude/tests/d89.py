# D89: in the list of paths the line number is as bright as the file name; the repeated path of the next rows of the same file is dimmed.
#   python3 .claude/tests/d89.py          D89_SHOT=<file.png> also saves a picture of the search window
from beacon_test import *

ENGINE = ''.join('const v%d = needle(%d);\n' % (i, i) for i in range(10))
FILES = {'app.ts': 'const a = 1;\n', 'src/tools/search/engine.ts': ENGINE, 'src/a.ts': 'needle();\n', 'lib/b.ts': 'export const n = needle;\n'}
COL = """[...document.querySelectorAll('#pkList .pr.po')].map(r => { const c = s => { const e = r.querySelector('.pl:last-child ' + s); return e ? getComputedStyle(e).color : ''; };
  return { t: (h => h.path + ':' + h.line)(pk.hits[+r.dataset.i]), on: r.classList.contains('on'), b: c('b'), u: c('u'), i: getComputedStyle(r.querySelector('.pl i') || r).color }; })"""
lum = lambda c: sum(int(x) for x in re.findall(r'\d+', c)[:3])
BIN = build(REPO)
with browser() as br:
    srv = start(BIN, project(FILES), home=tempfile.mkdtemp(prefix='home-', dir=TMP)); pg = page(br, srv.url)
    pg.set_viewport_size({'width': 1280, 'height': 800})
    up = waits(pg, lambda s: s['ses'] == '' and s['ws'] == 1, 'the page to connect'); time.sleep(.4)
    check('page connects', up, pg.errs)
    open_file(pg, 'app.ts'); key(pg, 'Meta+Shift+f'); pg.fill('#pkIn', 'needle')
    waits(pg, "document.querySelectorAll('#pkList .pr.po').length === 12", 'twelve hits'); time.sleep(.5)
    if os.environ.get('D89_SHOT'): pg.locator('#peek').screenshot(path=os.environ['D89_SHOT'])
    r = ev(pg, COL); off = [x for x in r if not x['on']]; eng = [x for x in r if 'engine.ts' in x['t']]
    first = {}; [first.setdefault(x['t'].split(':')[0], x) for x in r]
    bright = {x['b'] for x in first.values() if not x['on']}
    check('the line number is as bright as the file name (on every row)', off and len(bright) == 1 and all(x['u'] in bright for x in off), off[:2])
    rest = [x for x in eng[1:] if not x['on']]
    check('the repeated path of the same file is dimmed', rest and all(lum(x['b']) < lum(eng[0]['b'] if not eng[0]['on'] else first['lib/b.ts']['b']) for x in rest), rest[:2])
    check('the first row of every file keeps full brightness', len({x['b'] for x in first.values() if not x['on']}) == 1 and len(first) == 3, list(first.values()))
    check('nothing in the console', not pg.errs, pg.errs)
    pg.context.close(); stop(srv)
done('d89')
