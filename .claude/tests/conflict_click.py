# Conflict captions by a real mouse (js/tools/conflict.js, css/tools/conflict.css): the owner's «через раз, надо попадать аккуратно».
# The whole row of an «ours»/«theirs» caption (the marker line, hairline included) chooses its side; the side is the one under the PRESS,
# and the choice is made on the release. The captions are drawn a little larger (font .9 of the base, was .74; checked by eye only).
# The checks, after a hit in the middle of the words (shows the harness works):
#   1. a click on the hairline right of the words chooses, and the caption does not give way to the raw `<<<<<<<` for the next click;
#   2. a press on the words released a few px lower (hand drift) still chooses;
#   3. a quick second click (click count 2) on a caption whose block is not chosen yet chooses
#      (a double click in the code text outside the captions selects a word as before).
# A clean console at the end.
#   python3 .claude/tests/conflict_click.py
import time
from beacon_test import *

def blk(n): return f"<<<<<<< HEAD\nours{n} line\n=======\ntheirs{n} line\n>>>>>>> feature\n"
ORIG = "// top\n" + "".join(f"const x{i} = {i};\n" for i in range(4)) + blk(1) + "const mid = 1;\n" + blk(2) + "const m2 = 2;\n" + blk(3) + "const end = 1;\n"
CAPS = """[...document.querySelectorAll('#cfLayer .who[data-k]')].map(e => { const r = e.getBoundingClientRect();
  return {j: +e.dataset.j, k: e.dataset.k, x: r.left, y: r.top, w: r.width, h: r.height}; })"""

srv = start(build(), project({'c.ts': ORIG}, git=True), cwd=REPO)
with browser() as br:
    pg = page(br, srv.url); ready(pg); open_file(pg, 'c.ts'); time.sleep(.4)
    cdp = pg.context.new_cdp_session(pg)
    def blocks(): return text(pg).count('<<<<<<<')
    def cap(k, j=0): return next((c for c in ev(pg, CAPS) if c['j'] == j and c['k'] == k), None)
    def reset():
        for _ in range(4):
            if text(pg) == ORIG: break
            pg.focus('#ta'); key(pg, 'Meta+z', .3)
        pg.mouse.move(5, 5); ev(pg, "(ta.focus(), ta.setSelectionRange(0, 0), edBody.scrollTop = 0, draw())"); time.sleep(.3)
    def kept(k): return blocks() == 2 and ('ours1' in text(pg)) == (k == 'u') and ('theirs1' in text(pg)) == (k == 'n')
    def press(x, y, n):                                                          # one press and release with the click count the OS reports
        for t in ('mousePressed', 'mouseReleased'): cdp.send('Input.dispatchMouseEvent', {'type': t, 'x': x, 'y': y, 'button': 'left', 'clickCount': n})

    reset(); c = cap('u'); pg.mouse.click(c['x'] + c['w'] / 2, c['y'] + c['h'] / 2); time.sleep(.35)
    check('the middle of «ours» words keeps ours', kept('u'), repr(text(pg)[:90]))

    reset(); c = cap('u'); y = c['y'] + c['h'] / 2
    pg.mouse.click(c['x'] + c['w'] + 60, y); time.sleep(.35)
    hidden = cap('u') is None
    pg.mouse.click(c['x'] + c['w'] / 2, y); time.sleep(.35)
    check('1. a click on the hairline of «ours» keeps ours (and does not hide the caption for the next click)', kept('u'),
          f'after the hairline click the caption is {"gone (raw marker under the caret)" if hidden else "there"}; the second click on the words: {blocks()} blocks left')

    reset(); c = cap('n'); x, y = c['x'] + c['w'] / 2, c['y'] + c['h'] - 3
    pg.mouse.move(x, y); pg.mouse.down(); pg.mouse.move(x + 1, y + 4); pg.mouse.up(); time.sleep(.35)
    check('2. a press on «theirs» released 4 px lower keeps theirs', kept('n'), f'{blocks()} blocks left')

    reset(); c = cap('n'); x, y = c['x'] + c['w'] / 2, c['y'] + c['h'] / 2
    pg.mouse.move(x, y + 18); press(x, y + 18, 1); time.sleep(.1); pg.mouse.move(x, y); press(x, y, 2); time.sleep(.35)
    check('3. a quick second click on «theirs» (click count 2) after a miss just below keeps theirs', kept('n'), f'{blocks()} blocks left')
    check('a clean console', not pg.errs, pg.errs[:3])
done('conflict_click')
