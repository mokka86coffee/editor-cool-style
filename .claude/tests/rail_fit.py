# The tree of functions is on the screen whole (D361): the functions stand close, each as tall as it is long, 240 px at most; with no room for all, up to 15 of
# the top level get lower alike; from the 16th on they get no lower and the tree is scrolled, by the wheel anywhere over its column, not only over a name.
#   python3 .claude/tests/rail_fit.py [shots-folder]
from beacon_test import *

SHOTS = sys.argv[1] if len(sys.argv) > 1 else ''
LENS = [25, 6, 16, 41, 11, 3, 20, 72, 9, 30, 5, 14, 55, 8, 18]
def fn(i, n, inner): return f'function func{i}(a) {{\n' + ('  const deep%d = (b) => {\n    return b;\n  };\n' % i if inner else '') + '  a.x();\n' * max(1, n - 2 - (3 if inner else 0)) + '}\n\n'
def src(n, inner=False): return ''.join(fn(i, LENS[i % 15] + i // 15, inner and i % 3 == 0) for i in range(n))
FILES = {f'f{n}{"in" if k else ""}.ts': src(n, k) for n in (1, 4, 8, 15, 16, 30) for k in (False, True)}
# top, bottom: free room over the first sphere and under the last one, on the screen; names: that under the last name; near: the least step between two names; q: [lines, height, all rows inside it] of the top level
FIT = """(() => { const R = rpList.getBoundingClientRect(), t = R.top - rpList.scrollTop, T = RC.T, nm = RP.rows.map(r => { const g = document.createRange(); g.selectNodeContents(r.firstChild); return g.getBoundingClientRect(); });
  return { top: t + Math.min(...T.map(o => o.a0)) - Math.max(0, R.top), bottom: Math.min(innerHeight, R.bottom) - t - Math.max(...T.map(o => o.a1)), names: Math.min(innerHeight, R.bottom) - Math.max(...nm.map(r => r.bottom)), near: nm.length > 1 ? Math.min(...nm.slice(1).map((r, i) => r.top - nm[i].top)) : 99,
    tall: RP.tall, more: rpList.scrollHeight - rpList.clientHeight, w: [...new Set(T.filter((o, i) => !RP.list[i].d).map(o => o.w))], q: RP.list.map((o, i) => [o.b - o.a + 1, T[i].h, RC.end[i] - i, o.d]).filter(r => !r[3]) }; })()"""
def fits(r): return r['top'] >= 0 and r['bottom'] >= 0 and r['names'] >= 0 and r['more'] <= 1 and r['w'] == [33]
def differ(r):                                                                         # of the functions with nothing inside: the longer the taller
    z = sorted((n, h) for n, h, k, _ in r['q'] if not k); return all(y[1] >= x[1] for x, y in zip(z, z[1:])) and z[-1][1] >= 1.25 * z[0][1]
def rect(pg, e): return ev(pg, f"(r => [r.left, r.top, r.right, r.bottom])({e}.getBoundingClientRect())")

BIN = build()
with browser() as br:
    srv = start(BIN, project(FILES), cwd=REPO, home=tempfile.mkdtemp(prefix='home-', dir=TMP))
    pg = page(br, srv.url); ready(pg)
    def show(f):
        open_file(pg, f)
        if not ev(pg, "RAIL.mm === 1"): tree_open(pg)
        wait(pg, TREE_ON + f" && RP.doc === cur && RP.ih === innerHeight && RC.builds === RP.builds && cur.path.endsWith('{f}')", 'the tree of ' + f); time.sleep(.15)
    for H in (900, 1400):
        pg.set_viewport_size({'width': 1440, 'height': H}); time.sleep(.4)
        for full in (False, True):
            ev(pg, "setEdH(EDH.length)" if full else "setEdH(0)"); time.sleep(.4)
            for n in (1, 4, 8, 15, 16, 30):
                for k in ('', 'in'):
                    show(f'f{n}{k}.ts'); r = ev(pg, FIT); w = f'{n} functions{", some with one inside" if k else ""}, {H} px{", the whole window" if full else ""}'
                    if n > 15: check(w + ': scrolled, the spheres get no lower than of 15', r['more'] > 0 and r['near'] >= 19 and r['w'] == [33] and sum(h for _, h, _, _ in r['q']) / n > (H - 200) / 15 - 16, r)
                    else: check(w + ': all of it is on the screen, no name on another', fits(r) and r['near'] >= 19, r)
                    if n == 4 or n == 1: check(w + ': close together, of their usual height, not stretched over the window', all(90 <= h <= 240 or k for _, h, k, _ in r['q']) and H - r['tall'] >= 60, [r['tall'], r['q']])
                    check(w + ': none is taller than 240 px but for the names in it', all(h <= 240 for _, h, k, _ in r['q'] if not k), r['q'])
                    if n > 1: check(w + ': the longer the taller', differ(r), r['q'])
                    if SHOTS and H == 900 and not full and not k and n in (4, 8, 15, 30): ev(pg, "gotoLine(RAIL.list[1].a + 1)"); time.sleep(1); pg.screenshot(path=f'{SHOTS}/fit-{n}.png')
    pg.set_viewport_size({'width': 1440, 'height': 900}); time.sleep(.4)
    # the wheel over the column of a long tree: on a name, on a sphere, between them; the small steps of a touchpad too
    ST = "[rpList.scrollTop, edBody.scrollTop]"; ev(pg, "setEdH(0)"); time.sleep(.4)
    def turns(label, x, y, steps=(2, 4, 40, 120, 120, 120)):
        ev(pg, "(rpList.scrollTop = 0, 0)"); pg.mouse.move(x, y); out = [ev(pg, ST)]
        for d in steps: pg.mouse.wheel(0, d); time.sleep(.35); out.append(ev(pg, ST))
        check(label, all(b[0] - a[0] >= d - 1 for d, a, b in zip(steps, out, out[1:])) and out[-1][1] == out[0][1], out)
    for full in (False, True):
        ev(pg, "setEdH(EDH.length)" if full else "setEdH(0)"); time.sleep(.4); w = 'the whole window: ' if full else ''
        show('f30.ts'); ev(pg, "(rpList.scrollTop = 0, edBody.scrollTop = 0, 0)"); q = rect(pg, "RP.rows[4].firstChild"); g = ev(pg, "RP.rows[3].firstChild.getBoundingClientRect().top + 50"); ax = ev(pg, "rpList.getBoundingClientRect().left + RC.M + RC.AX")
        print('      under the column:', ev(pg, "[20, 60, 100, 300, 500, 700, 850, 890].map(y => document.elementsFromPoint(150, y).slice(0, 5).map(e => e.id || e.className).join('<'))"))
        turns(w + 'the wheel on a name', q[0] + 6, q[1] + 8); turns(w + 'the wheel on a sphere', ax, q[1] + 8); turns(w + 'the wheel between the names', q[0] + 6, g); turns(w + 'the wheel right of a name', q[0] + 150, g)
        ev(pg, "(rpList.scrollTop = 0, 0)"); pg.mouse.click(q[0] + 6, q[1] + 8); time.sleep(.5); check(w + 'a click on a name: to the function, the tree has not jumped', ev(pg, "[RC.sel, rpList.scrollTop]") == [4, 0], ev(pg, "[RC.sel, rpList.scrollTop]"))
        turns(w + 'after the click the wheel scrolls the tree', q[0] + 6, q[1] + 8)
        ev(pg, "(edBody.scrollTop = 0, 0)"); time.sleep(.1); s = ev(pg, ST); c = rect(pg, 'edBody'); pg.mouse.move(c[2] - 200, (c[1] + c[3]) / 2); pg.mouse.wheel(0, 300); check(w + "beside the tree the wheel is the code's", waits(pg, f"edBody.scrollTop > {s[1]} + 100", 'code') and ev(pg, "rpList.scrollTop") == s[0], [s, ev(pg, ST)])
        ev(pg, "(rpList.scrollTop = 0, 0)")
        for label, at, keys in (("Shift + wheel over the column is not the tree's", f"document.elementFromPoint({ax}, {g})", "shiftKey: true"), ("the wheel over the terminal in the column is not the tree's", "$('tmLog')", "")):
            r = ev(pg, f"(e => [{at}.dispatchEvent(e), e.defaultPrevented, rpList.scrollTop, rpLayer.contains({at})])(new WheelEvent('wheel', {{ bubbles: true, cancelable: true, clientX: {ax}, clientY: {g}, deltaY: 120, {keys} }}))")
            check(w + label, r == [True, False, 0, False], r)
        if not full: continue                                                              # in the usual view the scene is under the column, not the code
        show('f15.ts'); ev(pg, "(edBody.scrollTop = 0, 0)"); pg.mouse.move(ax, 500); pg.mouse.wheel(0, 200); check(w + "over a tree that fits the wheel is the code's", waits(pg, "edBody.scrollTop > 100", 'code'), ev(pg, ST))
    show('f30.ts'); pg.keyboard.press('Alt+e'); time.sleep(.4); s = ev(pg, "edBody.scrollTop"); pg.mouse.move(ax, 500); pg.mouse.wheel(0, 200); check("closed: the wheel there is the code's", waits(pg, f"edBody.scrollTop > {s} + 100", 'code'))
    check('no errors in the console', not pg.errs, pg.errs)
done('rail_fit')
