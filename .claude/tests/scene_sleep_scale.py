# The governor of the scene (scene/stage.js, drawFrame) makes the matter coarser (glScale) on a machine that cannot hold its frames. The time the scene slept — under «плита»,
# under the git screen, in a hidden tab — is not a slow frame: however often it falls asleep and wakes, glScale stays. Truly slow frames lower it as before.
#   python3 .claude/tests/scene_sleep_scale.py        (TRACE=1: every window the governor closed, and the frames around each wake)
from beacon_test import *

# what the governor saw: the length of each window it closed, the frames in it, its counter and glScale after; __gaps: the gaps between frames over 200 ms
SPY = """(() => { const d = drawFrame; window.__w = []; window.__gaps = []; let was = 0;
  drawFrame = ms => { const n = fpsN, a = fpsT; if (was && ms - was > 200) __gaps.push(Math.round(ms - was)); was = ms; d(ms);
    if (fpsT !== a && fpsN === 0) __w.push({ sec: +(ms / 1000 - a).toFixed(2), frames: n + 1, slow, glScale: +glScale.toFixed(2) }); }; return 0; })()"""
FRESH = "(glScale = 1, slow = 0, sizeGL(), sessionStorage.removeItem('beacon-q'), __w.length = __gaps.length = 0, 0)"
SCALE = "[+glScale.toFixed(2), sessionStorage.getItem('beacon-q')]"
# a hidden tab gets no frames while the loop stays «running»: the frames asked for are held, and given back with the tab
HIDE = """on => { if (on) { window.__held = []; window.__raf0 = requestAnimationFrame; window.requestAnimationFrame = f => __held.push(f); Object.defineProperty(document, 'hidden', { get: () => true, configurable: true }); }
  else { delete document.hidden; window.requestAnimationFrame = __raf0; __held.forEach(f => __raf0(f)); } document.dispatchEvent(new Event('visibilitychange')); }"""

BIN = build()
with browser() as br:
    srv = start(BIN, project({'a.ts': 'export const a = 1;\nexport function b() {\n  return a;\n}\n'}, git=True)); pg = page(br, srv.url); ready(pg); open_file(pg, 'a.ts'); pg.focus('#ta')
    check('the theme is one the governor works in', ev(pg, 'SC().gov !== false && !still && glScale > .5'), ev(pg, 'scene')); ev(pg, SPY)
    ways = {'«плита»': (lambda: pg.keyboard.press('Alt+e'), lambda: pg.keyboard.press('Escape'), 'slabOn && !running'),
            'the git screen': (lambda: ev(pg, 'gitToggle(true)'), lambda: ev(pg, 'gitToggle(false)'), 'gitOpen && !running'),
            'a hidden tab': (lambda: pg.evaluate(HIDE, True), lambda: pg.evaluate(HIDE, False), 'document.hidden && __held.length > 0')}
    for name, (off, on, asleep) in ways.items():
        ev(pg, FRESH); slept = 0
        for _ in range(3):
            off(); slept += waits(pg, asleep, 'the sleep', 15); time.sleep(3); on(); waits(pg, 'running && !document.hidden', 'the wake', 15); time.sleep(1)
        if os.environ.get('TRACE'): print('  ', name, ev(pg, '__w'), 'gaps', ev(pg, '__gaps'))
        q = ev(pg, SCALE); check(f'{name}: it did sleep three times', slept == 3 and len([g for g in ev(pg, '__gaps') if g > 2500]) >= 3, ev(pg, '__gaps'))
        check(f'{name}, three times 3 s: the matter is as sharp as before', q == [1, None], (q, ev(pg, '__w')))
    # truly slow frames: the loop is stopped, drawFrame gets times of our own
    ev(pg, '(vis = false, 0)'); wait(pg, '!running', 'the loop to stop')
    ev(pg, "(window.__ms = performance.now() + 1000, window.__go = (hz, sec) => { for (let i = 0; i < hz * sec; i++) drawFrame(__ms += 1000 / hz); }, 0)")
    ev(pg, f"(__go(60, 6), {FRESH}, __go(60, 11), 0)"); check('60 frames a second: nothing is lowered', ev(pg, SCALE) == [1, None], ev(pg, '__w'))
    ev(pg, '(() => { while (fpsN) __go(60, 1 / 60); __go(30, 2.7); return 0; })()'); check('30 frames a second, one window: not yet', ev(pg, SCALE) == [1, None], ev(pg, '__w'))
    ev(pg, '(__go(30, 2.7), 0)'); check('30 frames a second, two windows on end: a step down, and it is kept', ev(pg, SCALE) == [.87, '0.87'], (ev(pg, SCALE), ev(pg, '__w')))
    check('no errors', not pg.errs, pg.errs[:3]); stop(srv)
done('scene_sleep_scale')
