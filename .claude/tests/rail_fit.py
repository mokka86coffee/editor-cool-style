# The tree of functions is on the screen whole while it can be: the rows are even, 32 px, lower alike down to 21 where the window has no room; with more functions than that (37 at 900 px) the tree is
# scrolled, by the wheel anywhere over its column, not only over a name; the names and the fan go in one frame.
#   python3 .claude/tests/rail_fit.py [shots-folder]
from beacon_test import *

SHOTS = sys.argv[1] if len(sys.argv) > 1 else ''
LENS = [25, 6, 16, 41, 11, 3, 20, 72, 9, 30, 5, 14, 55, 8, 18]
def fn(i, n, inner): return f'function func{i}(a) {{\n' + ('  const deep%d = (b) => {\n    return b;\n  };\n' % i if inner else '') + '  a.x();\n' * max(1, n - 2 - (3 if inner else 0)) + '}\n\n'
def src(n, inner=False): return ''.join(fn(i, LENS[i % 15] + i // 15, inner and i % 3 == 0) for i in range(n))
FILES = {f'f{n}{"in" if k else ""}.ts': src(n, k) for n in (1, 4, 23, 24, 37, 38, 60) for k in (False, True)}
# row, tall: the height of a row and of the tree; more: how much of it is out of the list; names: free room under the last name; steps: from each name to the next one
FIT = """(() => { const R = rpList.getBoundingClientRect(), nm = RP.rows.map(r => r.firstChild.getBoundingClientRect());
  return { n: RP.rows.length, row: RP.row, tall: RP.tall, more: rpList.scrollHeight - rpList.clientHeight, names: Math.min(innerHeight, R.bottom) - Math.max(...nm.map(r => r.bottom)), steps: [...new Set(nm.slice(1).map((r, i) => Math.round(r.top - nm[i].top)))] }; })()"""
def rect(pg, e): return ev(pg, f"(r => [r.left, r.top, r.right, r.bottom])(({e}).getBoundingClientRect())")
BIN = build()
with browser() as br:
    srv = start(BIN, project(FILES), cwd=REPO, home=tempfile.mkdtemp(prefix='home-', dir=TMP))
    pg = page(br, srv.url); ready(pg)
    def show(f):
        open_file(pg, f)
        if not ev(pg, "RAIL.mm === 1"): tree_open(pg)
        wait(pg, TREE_ON + f" && RP.doc === cur && RP.ih === innerHeight && RC.builds === RP.builds && RC.H > 0 && cur.path.endsWith('{f}')", 'the tree of ' + f); time.sleep(.15)
    for H in (900, 1400):
        pg.set_viewport_size({'width': 1440, 'height': H}); time.sleep(.4)
        for full in (False, True):
            ev(pg, "setEdH(EDH.length)" if full else "setEdH(0)"); time.sleep(.4)
            for n in (1, 4, 23, 24, 37, 38, 60):
                for k in ('', 'in'):
                    show(f'f{n}{k}.ts'); r = ev(pg, FIT); w = f'{n} functions{", some with one inside" if k else ""}, {H} px{", the whole window" if full else ""}'
                    N, room = r['n'], H - 104; want = max(21, min(32, room // N))
                    check(w + ': even rows, 32 px, lower where there is no room, 21 at least', r['row'] == want and r['steps'] in ([], [want]), r)
                    if N * 21 > room: check(w + ': scrolled', r['more'] > 0 and r['tall'] > H, r)
                    else: check(w + ': all of it is on the screen', r['more'] <= 1 and r['names'] >= 10 and r['tall'] <= H, r)
                    if SHOTS and H == 900 and not full and not k: pg.screenshot(path=f'{SHOTS}/fit-{n}.png')
    pg.set_viewport_size({'width': 1440, 'height': 900}); time.sleep(.4)
    # the wheel over the column of a long tree: on a name, on a sphere, between them; the small steps of a touchpad too
    ST = "[rpList.scrollTop, edBody.scrollTop]"; ev(pg, "setEdH(0)"); time.sleep(.4)
    def turns(label, x, y, steps=(2, 4, 40, 120, 120, 120)):
        ev(pg, "(rpList.scrollTop = 0, 0)"); pg.mouse.move(x, y); out = [ev(pg, ST)]
        for d in steps: pg.mouse.wheel(0, d); time.sleep(.35); out.append(ev(pg, ST))
        check(label, all(b[0] - a[0] >= d - 1 for d, a, b in zip(steps, out, out[1:])) and out[-1][1] == out[0][1], out)
    for full in (False, True):
        ev(pg, "setEdH(EDH.length)" if full else "setEdH(0)"); time.sleep(.4); w = 'the whole window: ' if full else ''
        show('f60.ts'); ev(pg, "(rpList.scrollTop = 0, edBody.scrollTop = 0, 0)"); q = rect(pg, "RP.rows[4].firstChild"); g = ev(pg, "RP.rows[3].getBoundingClientRect().bottom"); ax = ev(pg, "rcFan.getBoundingClientRect().left + 100")
        print('      under the column:', ev(pg, "[20, 60, 100, 300, 500, 700, 850, 890].map(y => document.elementsFromPoint(150, y).slice(0, 5).map(e => e.id || e.className).join('<'))"))
        turns(w + 'the wheel on a name', q[0] + 6, q[1] + 8); turns(w + 'the wheel on the fan', ax, q[1] + 8); turns(w + 'the wheel between the names', q[0] + 6, g); turns(w + 'the wheel right of a name', q[0] + 150, g)
        ev(pg, "(rpList.scrollTop = 0, 0)"); pg.mouse.click(q[0] + 6, q[1] + 8); time.sleep(.5); check(w + 'a click on a name: to the function, the tree has not jumped', ev(pg, "[RC.sel, rpList.scrollTop]") == [4, 0], ev(pg, "[RC.sel, rpList.scrollTop]"))
        turns(w + 'after the click the wheel scrolls the tree', q[0] + 6, q[1] + 8)
        ev(pg, "(edBody.scrollTop = 0, 0)"); time.sleep(.1); s = ev(pg, ST); c = rect(pg, 'edBody'); pg.mouse.move(c[2] - 200, (c[1] + c[3]) / 2); pg.mouse.wheel(0, 300); check(w + "beside the tree the wheel is the code's", waits(pg, f"edBody.scrollTop > {s[1]} + 100", 'code') and ev(pg, "rpList.scrollTop") == s[0], [s, ev(pg, ST)])
        ev(pg, "(rpList.scrollTop = 0, 0)")
        for label, at, keys in (("Shift + wheel over the column is not the tree's", f"document.elementFromPoint({ax}, {g})", "shiftKey: true"), ("the wheel over the terminal in the column is not the tree's", "$('tmLog')", "")):
            r = ev(pg, f"(e => [{at}.dispatchEvent(e), e.defaultPrevented, rpList.scrollTop, rpLayer.contains({at})])(new WheelEvent('wheel', {{ bubbles: true, cancelable: true, clientX: {ax}, clientY: {g}, deltaY: 120, {keys} }}))")
            check(w + label, r == [True, False, 0, False], r)
        if not full: continue                                                              # in the usual view the scene is under the column, not the code
        show('f23.ts'); ev(pg, "(edBody.scrollTop = 0, 0)"); pg.mouse.move(ax, 500); pg.mouse.wheel(0, 200); check(w + "over a tree that fits the wheel is the code's", waits(pg, "edBody.scrollTop > 100", 'code'), ev(pg, ST))
    show('f60.ts'); pg.keyboard.press('Alt+e'); time.sleep(.4); s = ev(pg, "edBody.scrollTop"); pg.mouse.move(ax, 500); pg.mouse.wheel(0, 200); check("closed: the wheel there is the code's", waits(pg, f"edBody.scrollTop > {s} + 100", 'code'))
    check('no errors in the console', not pg.errs, pg.errs)
done('rail_fit')
