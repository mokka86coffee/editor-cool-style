# The object of a theme catches up after a lost frame (scene/stage.js, drawFrame): it is drawn in every second frame, and a frame lost on the way must not make the gap longer than it has to be.
# The loop of the scene is stopped and drawFrame is called with times of our own, so neither the machine nor its screen matters.
#   python3 .claude/tests/scene_catchup.py
from beacon_test import *

# run(hz, seconds, lost): frames at hz, the ones numbered in `lost` left out; the answer is the gaps between the draws of the object, ms, and how many frames there were.
# Before it a whole window of the governor at `warm` frames a second, and the count starts at a frame that draws
RUN = """(() => { let ms = performance.now() + 1000; const D = []; window.__gl = 0; const own = ownTick, da = gl.drawArrays; ownTick = t => { D.push(t * 1000); }; gl.drawArrays = function () { __gl++; return da.apply(this, arguments); };
  const step = hz => { ms += 1000 / hz; drawFrame(ms); };
  window.__run = (warm, hz, sec, lost = []) => { for (let i = 0; i < warm * 5.4; i++) step(warm); while (Math.abs(D[D.length - 1] - ms) > .01) step(warm);
    const p = { c: strands[0], t: 0, v: .1 }; flow = [p]; energy = 0; D.length = 0; D.push(ms); __gl = 0; let n = 0; const a = ms;
    for (let i = 1; i <= hz * sec; i++) { if (lost.includes(i)) ms += 1000 / hz; else { step(hz); n++; } }
    return { gaps: D.slice(1).map((v, i) => Math.round((v - D[i]) * 10) / 10), n, draws: D.length - 1, gl: __gl, way: p.t / p.v * 1000, time: D[D.length - 1] - a }; };
  window.__end = () => { ownTick = own; gl.drawArrays = da; }; return 0; })()"""

BIN = build()
with browser() as br:
    srv = start(BIN, project({'a.ts': 'export const a = 1;\n'})); pg = page(br, srv.url); ready(pg)
    for theme in ('оригами', 'пыль'):
        ev(pg, f"(setTheme(THEMES.findIndex(t => t[0] === '{theme}')), 0)"); time.sleep(.8)
        ev(pg, '(vis = false, 0)'); wait(pg, '!running', 'the loop to stop'); q = ev(pg, 'glScale'); ev(pg, RUN)
        run = lambda *a: ev(pg, '__run(' + ', '.join(map(str, a)) + ')')
        near = lambda r, v: all(abs(g - v) < .2 for g in r['gaps'])
        way = lambda r: abs(r['way'] - r['time']) < 1
        r = run(60, 60, 2); check(f'«{theme}», 60 Hz, nothing lost: every second frame, not one draw more', r['draws'] == r['n'] / 2 and near(r, 33.3), r)
        check(f'«{theme}», 60 Hz: the light on the bundle goes by the time', way(r), (r['way'], r['time']))
        r = run(120, 120, 2); check(f'«{theme}», 120 Hz, nothing lost: every 16.7 ms as before, not one draw more', r['draws'] == r['n'] / 2 and near(r, 16.7), r)
        r = run(60, 60, 1, [21]); check(f'«{theme}», 60 Hz, a frame lost between two draws: the gap stays 33 ms', near(r, 33.3), r)
        check(f'«{theme}», after it the light has gone as far as the time says', way(r), (r['way'], r['time']))
        r = run(60, 60, 1, [22]); check(f'«{theme}», 60 Hz, the frame of the draw itself lost: the very next one draws, then every second', max(r['gaps']) < 50.2 and len([g for g in r['gaps'] if g > 34]) == 1, r)
        check(f'«{theme}», and the light has gone as far as the time says', way(r), (r['way'], r['time']))
        r = run(120, 120, 1, [21, 22, 23]); check(f'«{theme}», 120 Hz, three frames lost: drawn at once, one draw more', max(r['gaps']) < 33.5 and near({'gaps': [g for g in r['gaps'] if g < 33]}, 16.7), r)
        r = run(30, 30, 2); check(f'«{theme}», a machine that holds 30 frames: every second frame, no more work for the card', r['draws'] == r['n'] / 2 and near(r, 66.7), r)
        r = run(60, 60, 1, [21]); check(f'«{theme}», it holds 60 again: it catches up again', near(r, 33.3), r)
        if theme == 'пыль': check('«пыль»: the paper is drawn with the object, as many times', r['gl'] == r['draws'], r)
        ev(pg, f"(__end(), flow = [], slow = 0, glScale = {q}, sizeGL(), sessionStorage.removeItem('beacon-q'), fpsN = 0, fpsT = lastT = 0, vis = true, kick(), 0)")
    check('no errors', not pg.errs, pg.errs[:3]); stop(srv)
done('scene_catchup')
