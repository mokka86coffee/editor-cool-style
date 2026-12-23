# The ocean scene: the light of the lighthouse swings from the left edge to the right one and back, always towards the viewer,
# as a soft glow: no phase is a flash, around the beacon or under the code.
#   python3 .claude/tests/beam_swing.py
import pathlib
from beacon_test import *

# the scene's own program drawn at 24 phases of one swing (T * .5 is the phase) without waiting; brightness 0..255:
# [phase, the frame, around the beacon, under the code, % of burnt pixels, where the light is: right half minus left half of the sky by the horizon]
SWING = """(e => { const w = glC.width, h = glC.height, px = new Uint8Array(w * h * 4), cx = bx / W * w, cy = (1 - by / H) * h, out = [];
  const hr = hero.getBoundingClientRect(), er = document.querySelector('.ed').getBoundingClientRect(), k = w / W;
  const x0 = (er.left - hr.left) * k, x1 = (er.right - hr.left) * k, y1 = h - (er.top - hr.top) * k, y0 = h - (er.bottom - hr.top) * k;
  gl.uniform1f(uE, e);
  for (let i = 0; i < 24; i++) {
    gl.uniform1f(uT, 4 * Math.PI * (1 + i / 24)); gl.drawArrays(gl.TRIANGLE_STRIP, 0, 4); gl.readPixels(0, 0, w, h, gl.RGBA, gl.UNSIGNED_BYTE, px);
    let s = 0, n = 0, cs = 0, cn = 0, es = 0, en = 0, b = 0, L = 0, ln = 0, Rr = 0, rn = 0;
    for (let y = 0; y < h; y += 2) for (let x = 0; x < w; x += 2) { const j = (y * w + x) * 4, l = .2126 * px[j] + .7152 * px[j + 1] + .0722 * px[j + 2];
      s += l; n++; if (l > 230) b++; if (Math.hypot(x - cx, y - cy) < h * .25) { cs += l; cn++; }
      if (x >= x0 && x <= x1 && y >= y0 && y <= y1) { es += l; en++; }
      const dx = (x - cx) / h, dy = (y - cy) / h; if (dy > .01 && dy < .3 && Math.abs(dx) > .1 && Math.abs(dx) < .5) { if (dx < 0) { L += l; ln++; } else { Rr += l; rn++; } } }
    out.push([i * 15, ...[s / n, cs / cn, es / en, b / n * 100, Rr / rn - L / ln].map(v => +v.toFixed(2))]); }
  return out; })"""
# the quiet part of the old full turn was: frame 18, around the beacon 43 (typing: brighter, see energy 1); the caps leave a small margin
CAPS = {0: (22, 50, .3), 1: (28, 66, 1.8)}
with browser() as br:
    pg = page(br, pathlib.Path(REPO, 'web', 'index.html').as_uri())
    wait(pg, "/Vela Sahar/.test($('ta').value) && strands.length > 0", 'the draft')
    ev(pg, "setTheme(THEMES.findIndex(t => t[5] === 'ocean'))"); wait(pg, "scene === 'ocean'", 'the ocean scene')
    for e in (0, 1):
        rows = ev(pg, f'{SWING}({e})'); print(f'  energy {e}, [phase, frame, centre, code, burnt %, right - left]:', *rows, sep='\n    ')
        col = lambda i: [r[i] for r in rows]; med = lambda i: sorted(col(i))[12]
        for i, name, cap in ((1, 'the frame', CAPS[e][0]), (2, 'the light around the beacon', CAPS[e][1]), (4, 'the burnt area', CAPS[e][2])):
            check(f'energy {e}: {name} never goes over the quiet level', max(col(i)) <= cap, f'{max(col(i))} against {cap}')
        check(f'energy {e}: under the code there is no flash: the brightest phase is within 1.35 of the usual one', max(col(3)) <= med(3) * 1.35, (max(col(3)), med(3)))
        side = col(5); jump = max(abs(side[i] - side[i - 1]) for i in range(24)); span = max(side) - min(side)
        check(f'energy {e}: the light goes right in one half of the period and left in the other', min(side[3:10]) > 1 and max(side[15:22]) < -1, side)
        check(f'energy {e}: it moves without a jump', jump < span * .4, (jump, span))
    check('nothing in the console', not pg.errs, pg.errs)
    pg.context.close()
done('beam_swing')
