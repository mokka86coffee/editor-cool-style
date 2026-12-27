# D107: a name in the column of the changed files (js/scene/radar.js) stays off the buttons, the bottom row and, to the left of the ring, off the code, inside the
# window: one too long for its place gives way at its end (…), the letters keep their size (D487).
#   python3 .claude/tests/d107.py
from beacon_test import *

LONG, HUGE = 'WithGridSelectionContextProviderValue.tsx', 'WithGridSelectionContextProviderValue' * 3 + '.tsx'
fs = ('app/hoc/WithGridSelection/context/' + LONG, 'app/' + HUGE, 'short.ts')
d = project({f: 'export const a = 1;\n' for f in fs}, git=True)
for f in fs: open(os.path.join(d, f), 'a').write('// x\n')
ROWS = """[...rdRows.children].filter(g => !g.hidden).map(g => { const n = g.querySelector('.rd-n'), r = g.getBoundingClientRect(); return { p: g.rdF.name, fs: parseFloat(getComputedStyle(g).fontSize), sz: parseFloat(getComputedStyle(rdList).fontSize),
  whole: n.scrollWidth <= n.clientWidth, dots: getComputedStyle(n).textOverflow === 'ellipsis', max: parseFloat(g.style.maxWidth), w: g.offsetWidth, box: [r.left, r.top, r.right, r.bottom] }; })"""
BUSY = "['#tag', '#gitBtn', '#cmBtn', '#rqBtn', '#strip > *'].flatMap(s => [...document.querySelectorAll(s)]).map(e => e.getBoundingClientRect()).filter(r => r.width).map(r => [r.left, r.top, r.right, r.bottom]).concat('ownRow' in document.documentElement.dataset ? [] : [(r => [r.left, r.top, r.right, r.bottom])($('ed').getBoundingClientRect())])"
def cross(a, b): return a[0] < b[2] and b[0] < a[2] and a[1] < b[3] and b[1] < a[3]
BIN = build()
with browser() as br:
    for w in (1440, 1000):
        srv = start(BIN, d, home=tempfile.mkdtemp(prefix='home-', dir=TMP)); pg = page(br, srv.url); pg.set_viewport_size({'width': w, 'height': 900}); ready(pg)
        if not ev(pg, "$('pal').hidden"): key(pg, 'Escape')
        waits(pg, "rd.lay && rd.chg.length === 3", 'three changes', 15)
        for th in ('маяк', 'планета'):
            ev(pg, f"setTheme(THEMES.findIndex(t => t[0] === {th!r}))"); time.sleep(.6); R = {r['p']: r for r in ev(pg, ROWS)}; busy = ev(pg, BUSY); what = f'{w}, «{th}»'
            check(f'{what}: three rows, none wider than its place', len(R) == 3 and all(r['w'] <= r['max'] + 1 for r in R.values()), R)
            check(f'{what}: the huge name is cut at its end', not R[HUGE]['whole'] and R[HUGE]['dots'], R[HUGE])
            if w == 1440 and th == 'планета': check(f'{what}: the long name is whole', R[LONG]['whole'], R[LONG])
            check(f'{what}: the short name is whole; a long one does not change the size of the letters', R['short.ts']['whole'] and all(r['fs'] > r['sz'] * .95 for r in R.values()), R)
            check(f'{what}: inside the window, off the code, the caption, the buttons and the bottom row', not any(cross(r['box'], q) for r in R.values() for q in busy) and all(r['box'][0] >= 0 and r['box'][2] <= w for r in R.values()), R)
        check(f'{w}: a clean console', not pg.errs, pg.errs); pg.context.close(); stop(srv)
done('d107')
