# П2: the column of words (#dg) is a canvas only as big as the words it draws, not the whole scene.
#   python3 .claude/tests/dg_box.py
import pathlib
from beacon_test import *

# the canvas box relative to the scene, and whether every word (with the strip runDigits clears) lies inside it
BOX = """(() => { const c = document.getElementById('dg'), hr = hero.getBoundingClientRect(), r = c.getBoundingClientRect();
  const x0 = r.left - hr.left, y0 = r.top - hr.top, x1 = x0 + r.width, y1 = y0 + r.height;
  const out = words.filter(w => w.x - 1 < x0 || w.y - tlh / 2 < y0 || w.x + w.w + 1 > x1 || w.y + tlh / 2 > y1).length;
  return { shown: getComputedStyle(c).display !== 'none', x0, y0, w: r.width, h: r.height, W, H, bw: c.width, bh: c.height, dpr: DPR, n: words.length, out }; })()"""
def box_ok(b):
    return (b['shown'] and b['n'] > 0 and b['out'] == 0 and b['w'] < b['W'] * .45 and b['w'] % 4 == 0 and b['h'] % 4 == 0
            and b['x0'] % 4 == 0 and b['y0'] % 4 == 0 and b['bw'] == round(b['w'] * b['dpr']) and b['bh'] == round(b['h'] * b['dpr']))
with browser() as br:
    pg = page(br, pathlib.Path(REPO, 'web', 'index.html').as_uri())
    wait(pg, "/Vela Sahar/.test($('ta').value) && words.length > 0", 'the draft')
    b = ev(pg, BOX)
    check('at 1440: #dg is a narrow box on a 4 px grid that holds every word', box_ok(b), b)
    pg.set_viewport_size({'width': 1200, 'height': 800}); wait(pg, 'W === hero.clientWidth', 'the rebuild after the resize'); time.sleep(.3)
    b2 = ev(pg, BOX)
    check('after a resize to 1200: the box is laid out again', box_ok(b2) and b2['W'] != b['W'] and (b2['h'], b2['y0']) != (b['h'], b['y0']), b2)
    pg.set_viewport_size({'width': 820, 'height': 800}); wait(pg, 'W === hero.clientWidth', 'the rebuild after the resize'); time.sleep(.3)
    b3 = ev(pg, BOX)
    check('narrow window: no words and the canvas is hidden', not b3['shown'] and b3['n'] == 0, b3)
    pg.set_viewport_size({'width': 1440, 'height': 900}); wait(pg, 'W === hero.clientWidth', 'the rebuild after the resize'); time.sleep(.3)
    b4 = ev(pg, BOX)
    check('back to wide: the box is shown again', box_ok(b4), b4)
    check('nothing in the console', not pg.errs, pg.errs)
    pg.context.close()
done('dg_box')
