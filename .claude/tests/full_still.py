# D368: with the code over the whole window (html.edfull, an opaque ground) the CSS animations of the scene under it stand still (css/base.css): the two spins and
# the pulse of the ring, the beacons of the radar. Nothing endless runs outside the editor and what lies above it, so a new animation of the scene is caught here.
# In the usual sizes they run as ever; after the whole window they go on from where they stood, with no jump.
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
    wait(pg, "document.querySelectorAll('#rdBc .rd-bc').length === 3", 'three beacons')
    for size in (0, 1):
        ev(pg, f'setEdH({size})'); time.sleep(.1); a = scene(pg)
        check(f'size {size}: two spins, the pulse and three beacons of two parts run', len(a) == 9 and all(x[1] == 'running' for x in a), a)
    full(pg, True)
    check('the whole window: the ground is opaque', re.match(r'rgb\(', ev(pg, "getComputedStyle($('ed')).backgroundColor")))
    a = scene(pg); check('the whole window: the nine are there and none runs', len(a) == 9 and all(x[1] == 'paused' for x in a), [x[:2] for x in a])
    time.sleep(1); b = scene(pg); check('the whole window: their time stands', [x[2] for x in a] == [x[2] for x in b], [a, b])
    full(pg, False); c = scene(pg)
    check('back: all run again', len(c) == 9 and all(x[1] == 'running' for x in c), [x[:2] for x in c])
    check('back: on from where they stood, the second under the code is not caught up', all(0 <= y[2] - x[2] < 700 for x, y in zip(b, c)), [(x[0], y[2] - x[2]) for x, y in zip(b, c)])
    # a save under the whole window: its ring (a class for 760 ms) is not kept for later
    full(pg, True); type_text(pg, 'export const a = 2;\n'); save(pg); time.sleep(1); full(pg, False)
    check('a save under the whole window leaves no late ring', not ev(pg, "$('ring').classList.contains('ping')") and ev(pg, "getComputedStyle(document.querySelector('#ring .pulse')).animationName") == 'pulse' and set(states(pg)) == {'running'}, scene(pg))
    # what is seen in the whole window goes on
    full(pg, True); ev(pg, "(() => { const e = document.createElement('i'); e.className = 'wdots'; e.id = 'probe'; e.innerHTML = '<i></i>'; $('ed').appendChild(e); })()")
    check('an animation inside the editor runs in the whole window', ev(pg, "document.querySelector('#probe i').getAnimations().map(a => a.playState)") == ['running'])
    check('no page errors', not pg.errs, pg.errs); stop(srv)
done('full_still')
