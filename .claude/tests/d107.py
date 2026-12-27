# D107: a name in the column of the changed files (js/scene/radar.js) is whole, off the code, the buttons and the bottom row, inside the window: a long one gets smaller
# letters where its place is narrow, and only below 9 px gives way at its end; a short one keeps its size.
#   python3 .claude/tests/d107.py
from beacon_test import *

LONG, HUGE = 'WithGridSelectionContextProviderValue.tsx', 'WithGridSelectionContextProviderValue' * 3 + '.tsx'
fs = ('app/hoc/WithGridSelection/context/' + LONG, 'app/' + HUGE, 'short.ts')
d = project({f: 'export const a = 1;\n' for f in fs}, git=True)
for f in fs: open(os.path.join(d, f), 'a').write('// x\n')
ROWS = """[...rdRows.children].filter(g => g.style.display !== 'none').map(g => { const t = g.querySelector('text'), r = t.getBoundingClientRect(); return { p: g.rdF.name, t: t.textContent, fs: parseFloat(t.getAttribute('font-size')), box: [r.left, r.top, r.right, r.bottom],
  need: t.getComputedTextLength(), path: g.querySelector('.ln').getTotalLength() - 20 }; })"""
BUSY = "['.ed', '#tag', '#gitBtn', '#cmBtn', '#rqBtn', '#strip > *'].flatMap(s => [...document.querySelectorAll(s)]).map(e => e.getBoundingClientRect()).filter(r => r.width).map(r => [r.left, r.top, r.right, r.bottom])"
def cross(a, b): return a[0] < b[2] and b[0] < a[2] and a[1] < b[3] and b[1] < a[3]
BIN = build()
with browser() as br:
    for w in (1440, 1000):
        srv = start(BIN, d, home=tempfile.mkdtemp(prefix='home-', dir=TMP)); pg = page(br, srv.url); pg.set_viewport_size({'width': w, 'height': 900}); ready(pg)
        if not ev(pg, "$('pal').hidden"): key(pg, 'Escape')
        waits(pg, "rd.lay && rd.chg.length === 3", 'three changes', 15)
        for th in ('маяк', 'планета'):
            ev(pg, f"setTheme(THEMES.findIndex(t => t[0] === {th!r}))"); time.sleep(.6); R = {r['p']: r for r in ev(pg, ROWS)}; busy = ev(pg, BUSY); what = f'{w}, «{th}»'
            check(f'{what}: three rows, every name fits on its line', len(R) == 3 and all(r['need'] <= r['path'] for r in R.values()), R)
            check(f'{what}: the long name is whole, or 9 px and cut at its end only', R[LONG]['t'] == LONG or R[LONG]['fs'] == 9 and R[LONG]['t'].endswith('…') and LONG.startswith(R[LONG]['t'][:-1]), R[LONG])
            if w == 1440: check(f'{what}: the long name is whole', R[LONG]['t'] == LONG, R[LONG])
            check(f'{what}: the short name keeps its size', R['short.ts']['t'] == 'short.ts' and R['short.ts']['fs'] > 11, R['short.ts'])
            check(f'{what}: inside the window, off the code, the caption, the buttons and the bottom row', not any(cross(r['box'], q) for r in R.values() for q in busy) and all(r['box'][0] >= 0 and r['box'][2] <= w for r in R.values()), R)
        check(f'{w}: a clean console', not pg.errs, pg.errs); pg.context.close(); stop(srv)
done('d107')
