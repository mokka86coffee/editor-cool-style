# D368: with the code over the whole window (html.edfull, an opaque ground) the CSS animations of the scene under it stand still (css/base.css): the two spins and
# the pulse of the ring. Nothing endless runs outside the editor and what lies above it, so a new animation of the scene is caught here.
# In the usual sizes they run as ever; after the whole window they go on from where they stood, with no jump.
# D449: nor does a strike of «гроза» leave the code bright under it.
#   python3 .claude/tests/full_still.py
from beacon_test import *

# the endless animations of the page: [name, state, time, in the editor or above it]
ABOVE = '.ed, #side, #tag, #dgShow, #dgDot, #rpLayer'
ANIM = """document.getAnimations().filter(a => a.effect.getComputedTiming().iterations === Infinity).map(a => { const e = a.effect.target;
  return [(e.id || e.className || e.parentNode.id + ' ' + e.localName) + (a.effect.pseudoElement || '') + ' ' + (a.animationName || ''), a.playState, a.currentTime, !!e.closest('%s')]; })""" % ABOVE
def scene(pg):                                                                 # after two frames: the clock of the animations moves with the frames of the page
    ev(pg, 'new Promise(r => requestAnimationFrame(() => requestAnimationFrame(() => r(1))))'); return sorted(a for a in ev(pg, ANIM) if not a[3])
def states(pg): return [a[1] for a in scene(pg)]
def full(pg, on):
    ev(pg, f"setEdH({'EDH.length' if on else 0})"); wait(pg, f"document.documentElement.classList.contains('edfull') === {'true' if on else 'false'}", 'the size'); time.sleep(.1)

names = [f'src/f{i}.ts' for i in range(6)]
d = project({**{n: f'export const v{i} = {i};\n' for i, n in enumerate(names)}, 'a.ts': 'export const a = 1;\n'}, git=True)
for n in names[:3]: open(os.path.join(d, n), 'a').write('// one\n')
BIN = build()
with browser() as br:
    srv = start(BIN, d); pg = page(br, srv.url); ready(pg); open_file(pg, 'a.ts')
    wait(pg, "rd.lay && rd.lay.n === 3", 'three changed files')
    for size in (0, 1):
        ev(pg, f'setEdH({size})'); time.sleep(.1); a = scene(pg)
        check(f'size {size}: two spins and the pulse run, nothing of the radar', len(a) == 3 and all(x[1] == 'running' for x in a), a)
    full(pg, True)
    check('the whole window: the ground is opaque', re.match(r'rgb\(', ev(pg, "getComputedStyle($('ed')).backgroundColor")))
    a = scene(pg); check('the whole window: the three are there and none runs', len(a) == 3 and all(x[1] == 'paused' for x in a), [x[:2] for x in a])
    time.sleep(1); b = scene(pg); check('the whole window: their time stands', [x[2] for x in a] == [x[2] for x in b], [a, b])
    full(pg, False); c = scene(pg)
    check('back: all run again', len(c) == 3 and all(x[1] == 'running' for x in c), [x[:2] for x in c])
    check('back: on from where they stood, the second under the code is not caught up', all(0 <= y[2] - x[2] < 700 for x, y in zip(b, c)), [(x[0], y[2] - x[2]) for x, y in zip(b, c)])
    # a save under the whole window: its ring (a class for 760 ms) is not kept for later
    full(pg, True); type_text(pg, 'export const a = 2;\n'); save(pg); time.sleep(1); full(pg, False)
    check('a save under the whole window leaves no late ring', not ev(pg, "$('ring').classList.contains('ping')") and ev(pg, "getComputedStyle(document.querySelector('#ring .pulse')).animationName") == 'pulse' and set(states(pg)) == {'running'}, scene(pg))
    # what is seen in the whole window goes on
    full(pg, True); ev(pg, "(() => { const e = document.createElement('i'); e.className = 'wdots'; e.id = 'probe'; e.innerHTML = '<i></i>'; $('ed').appendChild(e); })()")
    check('an animation inside the editor runs in the whole window', ev(pg, "document.querySelector('#probe i').getAnimations().map(a => a.playState)") == ['running'])
    # D449: «гроза» brightens the code with its strike; put over the whole window in the middle of one, the code is not left bright
    LIT = "getComputedStyle($('hl')).filter"
    STRIKE = "new Promise((ok, no) => { bolt.at = performance.now() / 1000 + .05; const end = performance.now() + 3000, see = () => $('hl').style.filter ? (%s, ok($('hl').style.filter)) : performance.now() > end ? ok('') : requestAnimationFrame(see); see(); })"
    ev(pg, "$('probe').remove()"); full(pg, False); ev(pg, "(setTheme(THEMES.findIndex(t => t[5] === 'storm')), 0)"); wait(pg, "scene === 'storm' && running", 'the storm')
    lit = ev(pg, STRIKE % 'setEdH(EDH.length)'); wait(pg, 'edFull && !running', 'the sleep'); time.sleep(.3)
    check('a strike, and the whole window in the middle of it: the code is not left bright', 'brightness' in lit and ev(pg, LIT) == 'none', [lit, ev(pg, LIT)])
    ev(pg, "(() => { const d = drawFrame; window.__f = 0; drawFrame = ms => { __f++; d(ms); }; return 0; })()"); time.sleep(1); check('… and the scene sleeps: no frame in a second', ev(pg, '__f') == 0, ev(pg, '__f'))
    full(pg, False); lit = ev(pg, STRIKE % '0'); check('back: the next strike brightens the code', 'brightness' in lit, lit)
    check('… and it fades by itself', waits(pg, LIT + " === 'none'", 'the fade', 5) and ev(pg, 'running'), ev(pg, LIT))
    check('no page errors', not pg.errs, pg.errs); stop(srv)
done('full_still')
