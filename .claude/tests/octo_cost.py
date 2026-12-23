# The price of the octopus (js/tools/octo.js), in counts, not in time: what is built and drawn for one action of the owner.
# Р36: one opening = one level built, no gitchanges; a new list or new marks rebuild only a level they change; a resize builds once.
# Р39: 25 moves of the mouse in one frame = one search and one picture at most, the geometry is not read; the keys go on from the hovered item.
# Р40: the letters are compared with the names once per letter, not per picture; the points of the rays go to one buffer.
#   python3 .claude/tests/octo_cost.py
from beacon_test import *

def files():
    f = {'README.md': '# r\n', 'src/main.ts': 'x\n', 'src/routes.ts': 'x\n', 'src/theme.ts': 'x\n', 'src/app/a.ts': 'x\n', 'src/server/b.ts': 'x\n', 'lib/z.ts': 'x\n'}
    for i in range(120): f[f'huge/h{i:03d}.ts'] = 'x\n'
    return f
def wrap(pg, name):   # counts the calls of a global function of the page: window.n_<name>
    ev(pg, f"(() => {{ const f = window.{name}; window.n_{name} = 0; window.{name} = function (...a) {{ window.n_{name}++; return f.apply(this, a); }}; }})()")
def zero(pg, *names): ev(pg, ';'.join(f'window.n_{n} = 0' for n in names))
def n(pg, name): return ev(pg, f'window.n_{name}')
def frames(pg, k=4): ev(pg, f"(async () => {{ for (let i = 0; i < {k}; i++) await new Promise(requestAnimationFrame); }})()")   # a headless page may stand for seconds: wait for frames, not for time
def fresh(pg, d): ev(pg, f"ocGo({d!r})"); time.sleep(.6); frames(pg)          # a level, grown

BIN = build(os.environ.get('OCTO_SRC') or REPO)                              # OCTO_SRC: another copy of the sources, to see the counts «before»
with browser() as br:
    d = project(files(), git=True); open(os.path.join(d, 'src/main.ts'), 'a').write('// changed\n')
    srv = start(BIN, d, home=tempfile.mkdtemp(prefix='home-', dir=TMP)); pg = page(br, srv.url); ready(pg)
    if not ev(pg, "$('pal').hidden"): key(pg, 'Escape')
    open_file(pg, 'src/main.ts'); waits(pg, "rd.chg.length === 1", 'radar'); time.sleep(1)

    # ---- Р36: one level per opening ----
    wrap(pg, 'ocLevel'); ev(pg, "(() => { const f = window.call; window.asked = []; window.call = function (op, ...a) { window.asked.push(op); return f.call(this, op, ...a); }; })()")
    key(pg, 'Meta+b', 1.5); frames(pg); a = ev(pg, 'window.asked')
    check('an opening on an unchanged folder builds the level once', n(pg, 'ocLevel') == 1, [n(pg, 'ocLevel')])
    check('an opening asks the tree and no gitchanges', 'tree' in a and 'gitchanges' not in a, a)
    zero(pg, 'ocLevel'); ev(pg, "rd.chg = rd.chg.map(f => ({ ...f }))"); frames(pg)
    check('the same marks in a new array: no build', n(pg, 'ocLevel') == 0, [n(pg, 'ocLevel')])
    ev(pg, "rd.chg = [...rd.chg, { path: 'lib/z.ts', st: 'M' }]"); frames(pg)
    check('a mark in another folder: no build, but it is known', n(pg, 'ocLevel') == 0 and ev(pg, "oc.st.get('lib/z.ts') === 'M'"), [n(pg, 'ocLevel')])
    ev(pg, "rd.chg = [...rd.chg, { path: 'src/routes.ts', st: 'M' }]"); frames(pg)
    check('a mark on this level: one build, the dot is there', n(pg, 'ocLevel') == 1 and ev(pg, "document.querySelectorAll('#ocLabs .oc-dot').length") == 2, [n(pg, 'ocLevel')])
    key(pg, 'Escape', .3); open(os.path.join(d, 'src/zeta.ts'), 'w').write('x\n'); key(pg, 'Meta+b', 1.5)
    check('a new file on the disk is on the level after an opening', ev(pg, "oc.items.some(it => it.name === 'zeta.ts')"), ev(pg, 'oc.items.map(it => it.name)'))
    frames(pg); zero(pg, 'ocLevel'); pg.set_viewport_size({'width': 1300, 'height': 820}); time.sleep(.3); frames(pg)
    check('a new window size: built again, at the new size', 1 <= n(pg, 'ocLevel') <= 2 and ev(pg, "oc.w === $('oc').clientWidth && oc.h === $('oc').clientHeight"), [n(pg, 'ocLevel')])
    print('  #oc in', ev(pg, "(() => { const p = $('oc').offsetParent, r = $('oc').getBoundingClientRect(); return [p.id || p.tagName, r.left, r.top, r.width, r.height, innerWidth, innerHeight]; })()"))

    # ---- Р39: the mouse, once a frame ----
    fresh(pg, 'src'); ev(pg, "(() => { window.rects = 0; $('oc').getBoundingClientRect = function () { window.rects++; return Element.prototype.getBoundingClientRect.call(this); }; })()")
    MOVES = """(() => { const w = innerWidth, h = innerHeight, at = [...document.querySelectorAll('#ocLabs .oc-lab')].map(l => [l, l.getBoundingClientRect()]), d0 = oc.draws; window.rects = 0;
      for (let i = 0; i < 5; i++) $('oc').dispatchEvent(new MouseEvent('mousemove', { bubbles: true, clientX: 5 + i, clientY: 5 }));
      for (let i = 0; i < 20; i++) { const [l, r] = at[i % at.length]; l.dispatchEvent(new MouseEvent('mousemove', { bubbles: true, clientX: r.left + 3, clientY: r.top + 3 })); }
      return [oc.draws - d0, window.rects, 19 % at.length]; })()"""
    r = ev(pg, MOVES); check('25 moves in one frame: no picture outside the frame, #oc is not measured', r[:2] == [0, 0], r)
    frames(pg, 2); check('the frame takes the last of them', ev(pg, 'oc.sel') == r[2] and ev(pg, "[...document.querySelectorAll('#ocLabs .oc-lab')].map((l, i) => l.classList.contains('sel') ? i : -1).filter(i => i >= 0)") == [r[2]], [ev(pg, 'oc.sel'), r[2]])
    e = ev(pg, "(() => { const it = oc.items[0], g = it.g, k = 8, P = Array.isArray(g[0]) ? g[k] : [g[2 * k], g[2 * k + 1]]; $('oc').dispatchEvent(new MouseEvent('mousemove', { bubbles: true, clientX: oc.cx + P[0], clientY: oc.cy + P[1] })); return $('oc').dispatchEvent(new MouseEvent('mousemove', { bubbles: true, clientX: oc.cx + P[0] + 1, clientY: oc.cy + P[1] })); })()")
    frames(pg, 2); check('near a ray, off the label: its item', ev(pg, 'oc.sel') == 0, ev(pg, 'oc.sel'))
    s = ev(pg, "(() => { const i = oc.items.findIndex(it => it.name === 'routes.ts'), l = document.querySelectorAll('#ocLabs .oc-lab')[i]; l.dispatchEvent(new MouseEvent('mousemove', { bubbles: true })); $('ocIn').dispatchEvent(new KeyboardEvent('keydown', { key: 'ArrowDown', bubbles: true })); return oc.items[oc.sel].name; })()")
    frames(pg, 2); check('a move and an arrow in one frame: the arrow goes on from the hovered item and stays', s == 'theme.ts' and ev(pg, 'oc.items[oc.sel].name') == s, [s, ev(pg, 'oc.items[oc.sel].name')])
    wrap(pg, 'ocMark'); wrap(pg, 'ocDraw'); r = ev(pg, "(() => { window.n_ocMark = window.n_ocDraw = 0; ocUp(); return [n_ocMark, n_ocDraw, oc.dir, oc.items[oc.sel].name]; })()")
    check('going up marks and draws once, the folder we came from is selected', r == [1, 1, '', 'src'], r)
    ev(pg, "edFull = true"); frames(pg, 3); fr = ev(pg, "(() => { const l = document.querySelectorAll('#ocLabs .oc-lab')[0]; window.n_ocDraw = 0; for (let i = 0; i < 5; i++) l.dispatchEvent(new MouseEvent('mousemove', { bubbles: true })); return [running, oc.sel]; })()")
    frames(pg, 3); check('the scene stands: the mouse still selects, one picture', fr[0] is False and ev(pg, 'oc.sel') == 0 and n(pg, 'ocDraw') == 1, [fr, ev(pg, 'oc.sel'), n(pg, 'ocDraw')])
    ev(pg, "edFull = false; kick()"); frames(pg)

    # ---- Р40: the picture ----
    fresh(pg, 'huge'); ev(pg, "(() => { const f = String.prototype.includes; window.cmps = 0; String.prototype.includes = function (q, ...a) { if (q === '7' && oc.q === q) window.cmps++; return f.call(this, q, ...a); }; })()")
    pg.keyboard.type('7'); c0 = ev(pg, 'window.cmps'); d0 = ev(pg, 'oc.draws'); waits(pg, f'oc.draws >= {d0} + 8', 'pictures', 20); c1 = ev(pg, 'window.cmps')
    check('a letter over a group of 120: compared once, then 8 pictures without a comparison', 0 < c0 <= 121 and c1 == c0, [c0, c1])
    check('the group is lit, «7» is shown', ev(pg, "oc.items.filter(ocHit).length") == 1 and '7' in ev(pg, "$('ocQ').textContent"))
    key(pg, 'Enter', .5); check('Enter opens the match in the group, not its first file', waits(pg, "cur && cur.path === 'huge/h007.ts' && !oc.on", 'h007'), ev(pg, 'cur && cur.path'))
    key(pg, 'Meta+b', .5); fresh(pg, 'src'); frames(pg)
    check('the points of a ray: one shared buffer', ev(pg, "!Array.isArray(ocGeom(oc.items[0], 0, 0, 1)) && oc.items.every(it => it.g instanceof Float64Array)"))

    # ---- the hint under the letters comes from the whole project: a new list renews it on an unchanged level ----
    ev(pg, "(() => { const f = window.call; window.gate = null; window.call = function (op, ...a) { const r = f.call(this, op, ...a); return op === 'tree' ? new Promise(ok => window.gate = ok).then(() => r) : r; }; })()")
    if ev(pg, 'oc.on'): ev(pg, 'ocClose(true)')
    open_file(pg, 'src/main.ts'); GATE = "(() => { const g = window.gate; window.gate = null; if (g) g(); })()"
    if ev(pg, '!!window.gate'): ev(pg, GATE); time.sleep(.5)                 # the palette asked the tree too
    os.rename(os.path.join(d, 'lib/z.ts'), os.path.join(d, 'lib/qqw.ts'))
    ev(pg, 'ocOpen()'); pg.keyboard.type('qqw'); b0 = [ev(pg, 'oc.best'), ev(pg, "$('ocQ').textContent")]
    zero(pg, 'ocLevel'); ev(pg, GATE); waits(pg, "fileList.includes('lib/qqw.ts')", 'the new list'); time.sleep(.2)
    check('letters typed before the tree answer: the new file is found, the level not rebuilt', b0[0] == '' and 'ничего не найдено' in b0[1] and ev(pg, 'oc.best') == 'lib/qqw.ts' and 'lib/qqw.ts' in ev(pg, "$('ocQ').textContent") and n(pg, 'ocLevel') == 0, [b0, ev(pg, 'oc.best'), n(pg, 'ocLevel')])
    ev(pg, 'ocClose(true)'); ev(pg, "setFiles([...new Set([...fileList, 'lib/qqw.ts'])])"); os.remove(os.path.join(d, 'lib/qqw.ts'))
    ev(pg, 'ocOpen()'); pg.keyboard.type('qqw'); b0 = ev(pg, 'oc.best')
    ev(pg, GATE); waits(pg, "!fileList.includes('lib/qqw.ts')", 'the new list'); time.sleep(.2)
    check('a deleted file is no longer offered to Enter', b0 == 'lib/qqw.ts' and ev(pg, 'oc.best') == '' and 'ничего не найдено' in ev(pg, "$('ocQ').textContent"), [b0, ev(pg, 'oc.best')])
    ev(pg, 'ocClose(true)')
    check('no page errors', not pg.errs, pg.errs); pg.context.close(); stop(srv)
done('octo_cost')
