# A jump to a line inside blocks (D521): the lines that open its blocks are pinned over the code (#stick, web/js/editor/view.js), and the line gone to must stand under them, not behind.
# From a card of the pocket it is the first whole line under them: a real double click on the head and on the way, from below and from above, at 0, 1 and 3 blocks deep, in three themes, at the three
# sizes of the code; then the other ways: gotoLine() (the search, the definition, an error, the list of functions …), reveal() and the arrow up, in a low window too.
#   python3 .claude/tests/pocket_jump.py        (PJ_SHOT=<file.png>: the page after a jump 3 deep, dark «камин»)
from beacon_test import *
fill = lambda s, n, t: [s + t % i for i in range(n)]
T = (fill('', 120, 'const a%d = 1;') + ['export const buildList = (list, ready) => {'] + fill('  ', 30, 'const b%d = list[1];') + ['  if (ready) {'] + fill('    ', 30, 'note(list, %d);')
     + ['    const view = {'] + fill('      ', 30, 'size%d: 12,') + ['      deepOne: pick(list, 1),', '      deepTwo: pick(list, 2),'] + fill('      ', 30, 'room%d: 21,') + ['    };'] + fill('    ', 20, 'send(view, %d);')
     + ['  }'] + fill('  ', 20, 'const c%d = list[2];') + ['  const flatOne = list.length;', '  const flatTwo = list.at(0);'] + fill('  ', 20, 'const d%d = list[3];') + ['};']
     + fill('', 80, 'const e%d = 2;') + ['const loneOne = 5;', 'const loneTwo = 6;'] + fill('', 90, 'const f%d = 3;'))
PY = fill('', 60, 'a%d = 1') + ['def run(x):', '    for y in x:', '        if y:', '            for z in y:'] + fill('                ', 30, 'step(%d)') + ['    after = 1'] + fill('    ', 60, 'b%d = 2')
at = lambda w, t=T: next(i for i, l in enumerate(t) if w in l)
DEEP, FLAT, LONE, AFTER = at('deepOne'), at('flatOne'), at('loneOne'), at('after', PY)
# how far the top of line n is under the pinned lines (the top of the code, when there are none), in lines; how many are pinned; the height of the field in lines
GAP = lambda n: f"(() => {{ const r = hl.children[rowOf({n}) - hlTop]; if (!r) return [null, 0, 0]; const s = $('stick'), b = s.hidden ? edBody.getBoundingClientRect().top : s.getBoundingClientRect().bottom; return [+((r.getBoundingClientRect().top - b) / LH).toFixed(2), s.hidden ? 0 : s.children.length, +(edBody.clientHeight / LH).toFixed(1)]; }})()"
frame = lambda pg: pg.evaluate("new Promise(r => requestAnimationFrame(() => requestAnimationFrame(() => r())))")
def bad(rs, top): return [r for r in rs if r[-1][0] is None or r[-1][0] < -.03 or top and r[-1][0] > 1.03]
with browser() as br:
    srv = start(build(), project({'long.ts': '\n'.join(T) + '\n', 'long.py': '\n'.join(PY) + '\n'}), home=tempfile.mkdtemp(prefix='home-', dir=TMP)); pg = page(br, srv.url); ready(pg)
    pg.set_viewport_size({'width': 1440, 'height': 900}); ev(pg, "lsSet('beacon-sidepin', 0)"); ev(pg, 'tm.on && termToggle(false)'); wait(pg, 'pocket.loaded', 'the pocket'); open_file(pg, 'long.ts')
    for n in (DEEP, FLAT, LONE): ev(pg, f"(ta.focus(), ta.setSelectionRange(starts[{n}], starts[{n + 2}] - 1), 0)"); key(pg, 'Alt+a', .1)
    wait(pg, 'pocket.cards.length === 3', 'three cards'); res = []
    def jump(i, n, where, sel):
        ev(pg, f"(ta.setSelectionRange({where} ? ta.value.length : 0, {where} ? ta.value.length : 0), edBody.scrollTop = {where} ? 1e9 : 0, draw(), 0)"); frame(pg)
        pg.locator(sel).nth(i).dblclick(timeout=5000); wait(pg, f'caret()[0] === {n}', f'the caret on line {n + 1}', 4); frame(pg); return ev(pg, GAP(n))
    for theme in ('тёмная камин', 'светлая камин', ''):
        ev(pg, f"setTheme(Math.max(0, THEMES.findIndex(t => t[0] === '{theme}')))"); time.sleep(.8)
        head, way = ('.kpc .kph b', '.kpc .kpw') if theme else ('.pk-card .pk-hd', '.pk-card .pk-ttl')            # a short card of the old look has no room for the way
        for size in (0, 1, 2):
            ev(pg, f'setSize({size})'); time.sleep(.5)
            for i, (n, deep) in enumerate(((DEEP, 3), (FLAT, 1), (LONE, 0))):
                for where in (1, 0): res.append([theme or 'прежняя', size, deep, 'снизу' if where else 'сверху', jump(i, n, where, way if where else head)])
    for deep in (3, 1, 0):
        rs = [r for r in res if r[2] == deep]; b = bad(rs, True); check(f'from the pocket, {deep} deep: the first line under the pinned ones ({len(rs)} jumps)', len(rs) == 18 and not b and all(r[-1][1] == deep for r in rs), b[:4] or rs[:2])
    ev(pg, "(setTheme(THEMES.findIndex(t => t[0] === 'тёмная камин')), setSize(1))"); time.sleep(.8); jump(0, DEEP, 1, '.kpc .kpw')
    if os.environ.get('PJ_SHOT'): pg.mouse.move(600, 895); time.sleep(1); pg.screenshot(path=os.environ['PJ_SHOT'])
    ev(pg, f"(pocketSet([]), ta.focus(), ta.setSelectionRange(starts[4], starts[6] - 1), 0)"); key(pg, 'Alt+a', .6)
    ev(pg, "(ta.setSelectionRange(0, 0), edBody.scrollTop = 0, draw(), 0)"); frame(pg); pg.locator('.kpc .kph b').dblclick(); wait(pg, 'caret()[0] === 4', 'line 5', 4); frame(pg)
    check('a file at its top, the line in sight: the code does not move', ev(pg, 'edBody.scrollTop') == 0, ev(pg, 'edBody.scrollTop'))
    # ---- the other ways ----
    go, rv, up = [], [], []
    for theme in ('тёмная камин', ''):
        ev(pg, f"setTheme(Math.max(0, THEMES.findIndex(t => t[0] === '{theme}')))"); time.sleep(.6)
        for h in (900, 640, 480):
            pg.set_viewport_size({'width': 1440, 'height': h}); wait(pg, f'innerHeight === {h}', 'the size'); time.sleep(.3)
            for size in (0, 2):
                ev(pg, f'setSize({size})'); time.sleep(.4)
                for n, deep in ((DEEP, 3), (FLAT, 1), (LONE, 0)):
                    tag = [theme or 'прежняя', h, size, deep]; ev(pg, f'gotoLine({n + 1})'); frame(pg); go.append([*tag, ev(pg, GAP(n))])
                    for end in (1, 0): ev(pg, f"(edBody.scrollTop = {end} ? 1e9 : 0, draw(), ta.setSelectionRange(starts[{n}], starts[{n}]), reveal(), draw(), 0)"); frame(pg); rv.append([*tag, end, ev(pg, GAP(n))])
                ev(pg, f"(ta.focus(), gotoLine({DEEP + 1}), 0)")
                for k in range(14): pg.keyboard.press('ArrowUp'); frame(pg); up.append([theme or 'прежняя', h, size, k, ev(pg, GAP(DEEP - 1 - k))])
    for name, rs in (('gotoLine()', go), ('reveal()', rv), ('the arrow up', up)): b = bad(rs, False); check(f'{name}: the line is never behind the pinned ones ({len(rs)})', not b, [len(b), b[:5]])
    pg.set_viewport_size({'width': 1440, 'height': 900}); open_file(pg, 'long.py'); ev(pg, f"(edBody.scrollTop = 1e9, draw(), ta.setSelectionRange(starts[{AFTER}], starts[{AFTER}]), reveal(), draw(), 0)"); frame(pg)
    g = ev(pg, GAP(AFTER)); check('a line right after a deeper block (Python)', not bad([[g]], False), g)
    check('no page errors', not pg.errs, pg.errs)
done('pocket_jump')
