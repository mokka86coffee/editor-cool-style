# D107: a radar label (js/scene/radar.js, css/scene/radar.css) shows the file name whole: no clipping, no ellipsis, inside the window, off the
# git capsule and the other busy boxes; only the folder path may lose its start; a short name keeps its size.
#   python3 .claude/tests/d107.py        (D107_SHOT=<file.png>: also a screenshot)
from beacon_test import *

def cross(a, b): return a[0] < b[2] and b[0] < a[2] and a[1] < b[3] and b[1] < a[3]
LONG = 'WithGridSelectionContextProviderValue.tsx'
d = project({'app/hoc/WithGridSelection/context/' + LONG: 'export const a = 1;\n', 'short.ts': 'export const s = 1;\n'}, git=True)
for f in ('app/hoc/WithGridSelection/context/' + LONG, 'short.ts'): open(os.path.join(d, f), 'a').write('// x\n')
LABS = """[...document.querySelectorAll('.rd-lab')].map(e => { const b = e.querySelector('b'), i = e.querySelector('i'), r = e.getBoundingClientRect(), br = b.getBoundingClientRect();
  return { name: b.textContent, path: i.textContent, sw: b.scrollWidth, cw: b.clientWidth, bright: br.right, left: br.left, fs: parseFloat(getComputedStyle(b).fontSize), ov: getComputedStyle(b).textOverflow,
           ipath: i.scrollWidth <= i.clientWidth, box: [r.left, r.top, r.right, r.bottom] }; })"""
BIN = build()
with browser() as br:
    for w in (1440, 700):
        srv = start(BIN, d, home=tempfile.mkdtemp(prefix='home-', dir=TMP)); pg = page(br, srv.url); pg.set_viewport_size({'width': w, 'height': 900}); ready(pg)
        if not ev(pg, "$('pal').hidden"): key(pg, 'Escape')
        waits(pg, "rd.lay && rd.chg.length === 2", 'two changes', 15); time.sleep(.6)
        labs = ev(pg, LABS); busy = ev(pg, "rdBusy().map(r => [r.left, r.top, r.right, r.bottom])")
        L = [x for x in labs if x['name'].startswith('WithGrid') or x['name'].lower().startswith('withgrid')]
        S = [x for x in labs if x['name'].lower().startswith('short')]
        check(f'{w}: the long name has a label (or is dropped whole in a narrow window)', len(L) == 1 or (w < 1000 and not L), [x['name'] for x in labs])
        for x in L:
            check(f'{w}: the name is not clipped, no ellipsis, whole text', x['sw'] <= x['cw'] + 1 and x['ov'] != 'ellipsis' and x['name'] == LONG, x)
            check(f'{w}: the name stays inside the window', x['left'] >= 0 and x['bright'] <= w, x)
            check(f'{w}: the path is not clipped', x['ipath'] and x['path'].endswith('context'), x['path'])
            check(f'{w}: no crossing with the git capsule or other busy boxes', not any(cross(x['box'], q) for q in busy), x['box'])
        for x in S: check(f'{w}: the short name keeps its size', abs(x['fs'] - 10) < .01 and x['sw'] <= x['cw'] + 1, x)
        if w == 1440 and os.environ.get('D107_SHOT'): pg.screenshot(path=os.environ['D107_SHOT'])
        check(f'{w}: a clean console', not pg.errs, pg.errs); pg.context.close(); stop(srv)
done('d107')
