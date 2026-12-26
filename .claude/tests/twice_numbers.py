"""Guards on numbers written twice (О9 of the plan of 26.12), no code of the page is changed by it:
the box of the code field that sceneHold() (scene/stage.js) counts against the .ed on the page (css/editor/code.css),
and the height of the list of the tree of functions, kept both in RP.h and in RC.vh."""
from beacon_test import *

SRC = ''.join(f'export function f{i}(a: number) {{\n  return a + {i};\n}}\n' for i in range(60))
def size(pg, w, h):   # not beacon_test.resize: a change of height under 120 px does not build the scene anew (boot.js), sceneHold reads the live box
    pg.set_viewport_size({'width': w, 'height': h}); pg.screenshot(); wait(pg, f'innerWidth === {w} && innerHeight === {h} && W === hero.clientWidth', 'the new size'); time.sleep(.6)

BOX = """() => { const s = sceneHold()['.ed'], e = document.querySelector('.ed'), r = e.getBoundingClientRect(), h = hero.getBoundingClientRect(), css = getComputedStyle(e);
  const gsh = parseFloat(css.left) - hero.clientWidth * .19, b = e.querySelector('.ed-body');
  const want = GUT - 22, body = b.getBoundingClientRect().height, top = r.top - h.top;
  return { left: [s.left, r.left - want], top: [s.bottom - h.top - innerHeight * EDH[edHi] / 100, top], height: [s.bottom - h.top - top, body],
    hold: s.bottom, real: r.bottom, gsh: [gsh, want] }; }"""

srv = start(build(), project({'a.ts': SRC}), cwd=REPO)
try:
    with browser() as br:
        pg = page(br, srv.url); ready(pg)
        open_file(pg, 'a.ts'); time.sleep(.4)
        for w, h in ((1100, 640), (1440, 900), (1920, 1200)):
            size(pg, w, h)
            for i in (0, 1):
                pg.evaluate('i => setEdH(i, true)', i)
                pg.evaluate('() => { mapLayout(); draw(); }'); time.sleep(.4)
                r = pg.evaluate(BOX); at = f'{w}×{h}, {(52, 70)[i]} %'
                for k, name in (('left', 'left edge'), ('top', 'top margin'), ('height', 'height of the lines')):
                    check(f'{at}: {name} of sceneHold is that of .ed', abs(r[k][0] - r[k][1]) <= 1, r[k])
        pg.evaluate('() => setEdH(0, true)')
        key(pg, 'Alt+e', .8)
        for w, h in ((1440, 900), (1100, 640), (1920, 1200)):
            size(pg, w, h)
            r = pg.evaluate("() => [RP.h, RC.vh, rpList.clientHeight]")
            check(f'{w}×{h}: the height of the list, RP.h and RC.vh', r[0] > 0 and r[1] > 0 and abs(r[0] - r[1]) <= 1, r)
        check('no errors on the page', not pg.errs, pg.errs)
finally: stop(srv)
done('twice_numbers')
