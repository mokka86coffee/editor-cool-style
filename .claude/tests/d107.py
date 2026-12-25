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
        for x in S: check(f'{w}: the short name keeps its size', abs(x['fs'] - 15) < .01 and x['sw'] <= x['cw'] + 1, x)
        if w == 1440 and os.environ.get('D107_SHOT'): pg.screenshot(path=os.environ['D107_SHOT'])
        check(f'{w}: a clean console', not pg.errs, pg.errs); pg.context.close(); stop(srv)
    # ---- Р61: the plates read over the moving scene: the name 15 px, the folder path and the count 11 px, six of them apart ----
    six = [f'{t}/components/CanvasGrid{i}/CanvasGrid{i}.tsx' for i, t in enumerate(['app', 'core', 'docs', 'infra', 'tools', 'web'])]
    d6 = project({f: 'a\nb\n' for f in six} | {f'lib/f{i}.ts': 'x\n' for i in range(20)}, git=True)
    for f in six: open(os.path.join(d6, f), 'w').write('a\nc\nd\n')
    srv = start(BIN, d6, home=tempfile.mkdtemp(prefix='home-', dir=TMP)); pg = page(br, srv.url); pg.set_viewport_size({'width': 1440, 'height': 900}); ready(pg)
    if not ev(pg, "$('pal').hidden"): key(pg, 'Escape')
    waits(pg, "rd.lay && rd.chg.length === 6", 'six changes', 15); time.sleep(.8)
    R = ev(pg, """[...document.querySelectorAll('.rd-lab')].map(e => { const r = e.getBoundingClientRect(), fs = s => parseFloat(getComputedStyle(e.querySelector(s)).fontSize), i = e.querySelector('i');
      return { box: [r.left, r.top, r.right, r.bottom], b: fs('b'), i: i ? fs('i') : 11, u: fs('u') }; })""")
    busy = ev(pg, "rdBusy().map(r => [r.left, r.top, r.right, r.bottom])"); B = [x['box'] for x in R]
    check('R61: all RD_LAB (3) plates shown, as before', len(R) == ev(pg, 'RD_LAB'), len(R))
    check('R61: name >= 15 px, path and count >= 11 px', R and all(x['b'] >= 15 and x['i'] >= 11 and x['u'] >= 11 for x in R), R[:1])
    check('R61: plates apart from each other and the captions, inside the window', not any(cross(a, b) for n, a in enumerate(B) for b in B[n + 1:])
          and not any(cross(a, q) for a in B for q in busy) and all(a[0] >= 0 and a[1] >= 0 and a[2] <= 1440 and a[3] <= 900 for a in B), B)
    if os.environ.get('R61_SHOT'): pg.screenshot(path=os.environ['R61_SHOT'])
    pg.context.close(); stop(srv)
done('d107')
