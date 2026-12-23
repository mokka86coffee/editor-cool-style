# П4: the canvas of the light running along the bundle (#fl) is only as big as flBox, not the whole scene.
#   python3 .claude/tests/fl_box.py
import pathlib
from beacon_test import *

# the canvas box relative to the scene, and whether every dot drawn along the strands (radius 1.4) lies inside it
# (a strand may start a little left of the scene; that part was never visible)
BOX = """(() => { const c = document.getElementById('fl'), hr = hero.getBoundingClientRect(), r = c.getBoundingClientRect();
  const x0 = r.left - hr.left, y0 = r.top - hr.top, x1 = x0 + r.width, y1 = y0 + r.height; let out = 0, top = Infinity;
  for (const st of strands) for (let i = 0; i <= 500; i++) { const q = strandPt(st, i / 500); top = Math.min(top, q[1] - 1.4);
    if ((q[0] - 1.4 < x0 && x0 > 0) || q[1] - 1.4 < y0 || q[0] + 1.4 > x1 || (q[1] + 1.4 > y1 && y1 < H)) out++; }   // past the scene's own edge nothing shows anyway
  return { shown: getComputedStyle(c).display !== 'none', x0, y0, w: r.width, h: r.height, W, H, bw: c.width, bh: c.height, n: strands.length, out, top }; })()"""
# left ends of the strands, the top of the coin's name, and how far (px) the strands reach into the code area
# at its full first height (a short draft leaves it lower), all in the scene's coordinates
FAN = """(() => { const top = hero.getBoundingClientRect().top, ys = strands.map(s => s.a[1]), ed = document.querySelector('.ed').getBoundingClientRect(); let y = Infinity;
  for (const st of strands) for (let i = 0; i <= 500; i++) { const q = strandPt(st, i / 500); if (q[0] >= ed.left && q[0] <= ed.right) y = Math.min(y, q[1] + top); }
  return { high: Math.min(...ys), low: Math.max(...ys), coin: $('coins').getBoundingClientRect().top - top, over: Math.max(0, ed.top + innerHeight * EDH[0] / 100 - y), H, by }; })()"""
def box_ok(b):
    return (b['shown'] and b['n'] > 0 and b['out'] == 0 and b['w'] * b['h'] < b['W'] * b['H'] * .6 and b['w'] % 4 == 0
            and b['x0'] == 0 and b['y0'] % 4 == 0 and b['y0'] + b['h'] == b['H'] and b['bw'] == b['w'] and b['bh'] == b['h'])
with browser() as br:
    pg = page(br, pathlib.Path(REPO, 'web', 'index.html').as_uri())
    wait(pg, "/Vela Sahar/.test($('ta').value) && strands.length > 0", 'the draft')
    b = ev(pg, BOX)
    check('at 1440: #fl is a box from the left edge to the bottom, on a 4 px grid, holding every strand', box_ok(b), b)
    pg.set_viewport_size({'width': 1200, 'height': 800}); wait(pg, 'W === hero.clientWidth', 'the rebuild after the resize'); time.sleep(.3)
    b2 = ev(pg, BOX)
    check('after a resize to 1200: the box is laid out again', box_ok(b2) and (b2['w'], b2['h']) != (b['w'], b['h']), b2)
    pg.set_viewport_size({'width': 820, 'height': 800}); wait(pg, 'W === hero.clientWidth', 'the rebuild after the resize'); time.sleep(.3)
    b3 = ev(pg, BOX)
    check('narrow window: no strands and the canvas is hidden', not b3['shown'] and b3['n'] == 0, b3)
    # other window shapes: the highest dot (radius included) stays at least 4 px below the canvas top
    for w, h in [(1200, 1600), (2000, 700), (1000, 1400), (2560, 1000)]:
        pg.set_viewport_size({'width': w, 'height': h}); wait(pg, f'W === hero.clientWidth && H === hero.clientHeight && W === {w}', 'the rebuild after the resize'); time.sleep(.3)
        bb = ev(pg, BOX); bb['margin'] = round(bb['top'] - bb['y0'], 1)
        print(f'  {w}x{h}: canvas top {bb["y0"]}, highest dot {round(bb["top"], 1)}, margin {bb["margin"]}')
        check(f'{w}x{h}: every strand is inside, 4 px below the canvas top', box_ok(bb) and bb['margin'] >= 4, bb)
    # the fan of strands hangs from under the first height of the code area down to the coin's name
    for w, h in [(1600, 1200), (1280, 720)]:
        pg.set_viewport_size({'width': w, 'height': h}); wait(pg, f'W === {w} && H === hero.clientHeight', 'the rebuild after the resize'); time.sleep(.3)
        f = ev(pg, FAN); print(f'  {w}x{h}: {f}')
        check(f'{w}x{h}: the lowest strand starts at the top of the coin\'s name', abs(f['low'] - f['coin']) <= 30, f)
        check(f'{w}x{h}: no strand runs over the code area at its first height', f['over'] == 0, f)
    pg.set_viewport_size({'width': 1440, 'height': 900}); wait(pg, 'W === hero.clientWidth', 'the rebuild after the resize'); time.sleep(.3)
    b4 = ev(pg, BOX)
    check('back to wide: the box is shown again', box_ok(b4), b4)
    check('nothing in the console', not pg.errs, pg.errs)
    pg.context.close()
done('fl_box')
