# The ruler left of the code (#nums, view.js): what it writes. A key inside a line writes nothing there, a step of the caret a fixed number of records, whatever
# the length of the file; nothing runs at rest. A jump of 15 rows or more: only the arc flies, the numbers and the ticks stand at once (no node keeps its line, so their motion would show nothing). And the bend: only the caret's line and the fives have numbers there, that of the caret white; without motion no transitions.
#   python3 .claude/tests/ruler.py
import os, sys; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from beacon_test import *

binary = build(); proj = project({'a.ts': 'const v = 1;\n' * 1500, 'big.ts': 'let z = 1;\n' * 12000}, git=True); srv = start(binary, proj, cwd=REPO)
WATCH = "() => { window.__n = 0; new MutationObserver(r => { __n += r.length; }).observe(document.getElementById('nums'), { childList: true, characterData: true, attributes: true, subtree: true }); }"
MOVES = "document.getAnimations().filter(a => a.effect && a.effect.target && nums.contains(a.effect.target)).length"
# the numbers of the bend at lines that are no fives, the colour of the caret's one, how far the nodes and the arc are from their lines
BEND = """() => { const ln = caret()[0], T = ta.getBoundingClientRect().top, mid = r => T + (r + .5) * LH, all = [...document.querySelectorAll('#nums .n')].filter(e => e.style.display !== 'none');
  const odd = all.map(e => e.textContent).filter(t => t && t % 5), c = document.querySelectorAll('#nums .cur'), q = document.getElementById('rim').getBoundingClientRect();
  return { cur: [...c].map(e => e.textContent), odd, ln: ln + 1, color: getComputedStyle(c[0]).color, n: all.length, arc: Math.abs(q.top + q.height / 2 - mid(ln)),
    off: Math.max(...[...document.querySelectorAll('#nums .n b')].filter(b => b.textContent).map(b => { const r = b.getBoundingClientRect(); return Math.abs(r.top + r.height / 2 - mid(b.textContent - 1)); })),
    left: c[0].firstChild.getBoundingClientRect().left - edBody.getBoundingClientRect().left }; }"""
FRAMES = "async () => { for (let i = 0; i < 3; i++) await new Promise(requestAnimationFrame); }"   # frames, not pauses: a loaded machine gives few of them
# carets one after another in one frame, each with its draw(): how many numbers and ticks move then, and does the arc
JUMP = """L => { for (const f of L) { if (f === 'fold') FOLD.ver++; else { const p = starts[f - 1]; ta.setSelectionRange(p, p); reveal(); } draw(); }
  const m = document.getAnimations().filter(a => a.effect && nums.contains(a.effect.target)); return { bend: m.filter(a => a.effect.target.id !== 'rim').length, arc: m.some(a => a.effect.target.id === 'rim') }; }"""
with browser() as br:
    pg = page(br, srv.url); ready(pg); open_file(pg, 'a.ts'); time.sleep(.6)
    def still(): pg.evaluate(FRAMES); wait(pg, MOVES + ' === 0', 'the bend to stop', 30)
    def put(n, c=0): pg.evaluate("([n, c]) => { ta.focus(); const p = starts[n - 1] + c; ta.setSelectionRange(p, p); reveal(); draw(); }", [n, c]); still()
    def wrote(f, pause=0): ev(pg, "__n = 0"); f(); time.sleep(pause); pg.evaluate(FRAMES); return ev(pg, "__n")
    def bend(name):
        q = pg.evaluate(BEND); own = [str(q['ln'])]
        check(f'{name}: one large number, at the line of the caret, white; the other ones are fives', q['cur'] == own and q['odd'] == ([] if q['ln'] % 5 == 0 else own) and q['color'] == 'rgb(255, 255, 255)', q)
        check(f'{name}: the arc and the numbers stand at their lines, the number is whole', q['arc'] < 1.5 and q['off'] < 1.5 and q['left'] >= -.5, q)
    put(150, 3); pg.evaluate(WATCH)
    n = [wrote(lambda: key(pg, k)) for k in ('x', 'Backspace', 'ArrowRight')]; check('a key inside the line writes nothing', n == [0, 0, 0], n)
    for f, at in (('a.ts', 150), ('big.ts', 11000)):
        open_file(pg, f); put(at); s = [wrote(lambda: key(pg, 'ArrowDown', 0)) for _ in range(30)]; print(f, 'records for each step of the caret:', s)
        check(f'{f}: a step of the caret writes 1–30 records, 4 more with a new block of lines', all(0 < x <= 34 for x in s) and sum(x > 30 for x in s) <= 2, s)
    j = [wrote(lambda: put(n)) for n in (3, 11990, 40)]; print('a jump:', j); check('a jump to the other end of the file: at most 64', max(j) <= 64, j)
    j = []
    for k in range(8): j.append(wrote(lambda: ev(pg, "(edBody.scrollTop += 32 * LH, 0)")))
    print('a scroll by a block:', j); check('a scroll by a block of lines: at most 4', 0 < max(j) <= 4, j)
    put(500); check('two seconds at rest: no records', wrote(lambda: None, 2) == 0); check('and nothing moves', ev(pg, MOVES) == 0)
    def jump(at, *to): put(at); return pg.evaluate(JUMP, list(to))
    for name, at, to in (('150 to 1000', 150, [1000]), ('1000 to 150', 1000, [150]), ('15 rows down', 500, [515]), ('15 rows up', 515, [500]), ('a far jump and a second draw of the same row in one frame', 150, [1000, 'fold'])):
        q = jump(at, *to); check(f'{name}: only the arc moves', q == {'bend': 0, 'arc': True}, q); still(); bend(name)
    for name, at, to in (('a step of one row', 500, [501]), ('a jump of 14 rows', 500, [514]), ('a step right after a far jump', 150, [1000, 1001])):
        q = jump(at, *to); print(name, q); check(f'{name}: the numbers and the ticks move as they did', q['bend'] >= 30 and q['arc'], q)
    put(150); pg.evaluate(JUMP, [1000]); pg.evaluate(FRAMES); q = pg.evaluate(JUMP, [1001]); print('a step some frames after a far jump', q); check('a step some frames after a far jump: they move again', q['bend'] >= 30 and q['arc'], q)
    for n in (1, 9, 11, 25, 11998, 12000): put(n); bend(f'line {n}')
    put(12000); q = pg.evaluate(BEND); check('no ticks past the end of the file', q['n'] <= 9, q)
    ev(pg, "(setTheme(0), 0)"); put(48); [key(pg, 'ArrowDown', .05) for _ in range(3)]; ev(pg, '(draw(), 0)'); q = pg.evaluate(BEND); check('while it still moves: the number is white at once, none is left behind', q['cur'] == ['51'] and q['odd'] == ['51'] and q['color'] == 'rgb(255, 255, 255)', q)
    pg.emulate_media(reduced_motion='reduce'); put(60); key(pg, 'ArrowDown', 0); pg.evaluate(FRAMES); check('without motion: no transitions', ev(pg, MOVES) == 0); q = pg.evaluate(BEND); check('but the bend is there', q['arc'] < 1.5, q)
    check('nothing in the console', not pg.errs, pg.errs)
stop(srv); done('ruler')
