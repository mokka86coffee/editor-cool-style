"""web/js/editor/diag-ring.js (dgInkArt): the dark spot of the errors and that of the tree of functions are kept apart:
showing them by turns does not count either of them anew (О8 of the plan of 26.12). The counter: spots counted (createImageData)."""
from beacon_test import *

SRC = ''.join(f'export function f{i}(a: number) {{\n  return a + {i};\n}}\n' for i in range(5))
TURNS = """() => { window.__n = 0; const f = CanvasRenderingContext2D.prototype.createImageData;
  CanvasRenderingContext2D.prototype.createImageData = function (...a) { __n++; return f.apply(this, a); };
  const err = () => dgShade([[-300, 100, 500, 300], [-300, 310, 700, 420]]), url = h => h.slice(h.indexOf('url('));
  const tree = () => { const was = $('rpShade'); if (was) was.remove(); rpPlace(); return $('rpShade').style.backgroundImage; };
  const t = [], e = []; for (let i = 0; i < 3; i++) { t.push(tree()); e.push(url(err())); }
  const n = __n; DG_INK.kept = {};
  return { n, same: new Set(t).size === 1 && new Set(e).size === 1, two: t[0] !== e[0], fresh: url(err()) === e[0] && tree() === t[0] }; }"""

srv = start(build(), project({'a.ts': SRC}), cwd=REPO)
try:
    with browser() as br:
        pg = page(br, srv.url); ready(pg)
        open_file(pg, 'a.ts'); time.sleep(.4)
        key(pg, 'Alt+e', .8)
        check('the tree is open', pg.evaluate("() => !!$('rpShade')"))
        pg.evaluate("() => { DG_INK.kept = {}; }")
        r = pg.evaluate(TURNS)
        check('tree / errors by turns, 3 times each: 2 spots counted', r['n'] == 2, r['n'])
        check('every turn gives the same picture, the two differ', r['same'] and r['two'], r)
        check('the kept pictures are those counted anew', r['fresh'], r)
        check('no errors on the page', not pg.errs, pg.errs)
finally: stop(srv)
done('ink_cache')
