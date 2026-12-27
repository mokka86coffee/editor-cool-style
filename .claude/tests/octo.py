# The file tree «осьминог» (js/tools/octo.js), Cmd/Ctrl+G: one folder in the centre, its contents as tentacles around it.
# Step 1 (static picture): Cmd+P and Alt+O as they were; Cmd+G opens on the folder of the open file, again closes, no file = the root;
# arrows go round, Enter goes into a folder, Backspace up to the root, no «..» in the root; letters filter (the code stays as it was),
# Enter opens the match, no match = the best file of the project; Esc clears, the second closes; the open file is marked;
# Cmd+F, Alt+G, Alt+T close it; folders of 80 files: labels do not cross (1440×900 and 1024×700); not a git folder: no colours.
# Step 2: closed = no pictures and a 0×0 canvas; open ≈ 15 pictures a second, not 60; < 1.5 ms a picture on 80 tentacles at CPU×4;
# a new level grows; edFull and reduced motion: one still picture per event; 9 themes: the octopus takes the radar colour;
# 120 files of one extension: a group, inside it groups by alphabet; no labels cross anywhere; a space first is ignored.
# 19.12 «монограммы»: folders on the left half-circle, files on the right, a ring with two letters at each tip, the name's first two
# letters in the ring's colour, a dot at a changed file (no counts), Tab does nothing, names escaped, labels in the window.
#   python3 .claude/tests/octo.py        (OCTO_SHOTS=<folder>: also the screenshots for the owner)
from beacon_test import *
import subprocess

EXT = ['ts', 'js', 'css', 'md', 'json', 'go']
def tree_files():
    f = {'README.md': '# r\n', 'package.json': '{}\n'}
    for d in ('app', 'server', 'tests', 'scripts', 'styles'): f[f'src/{d}/index.ts'] = 'export {};\n'
    for n in ('main.ts', 'routes.ts', 'theme.ts'): f[f'src/{n}'] = 'export const x = 1;\n'
    for n in ('Button.tsx', 'Card.tsx', 'Modal.tsx', 'deep.ts'): f[f'src/app/components/ui/{n}'] = 'export {};\n'
    for i in range(80): f[f'big/f{i:02d}.{EXT[i % len(EXT)]}'] = 'x\n'
    for i in range(80): f[f'many/m{i:02d}.ts'] = 'x\n'
    for i in range(120): f[f'huge/h{i:03d}.ts'] = 'x\n'
    for d in ('api', 'assets', 'components', 'hooks', 'utils'): f[f'pic/{d}/x.ts'] = 'x\n'
    for i in range(21): f[f'pkgs/service-{i:02d}/x.ts'] = 'x\n'
    f['pkgs/service-with-a-name-far-too-long-for-the-left-half-of-the-window-so-it-is-cut-with-dots-before-its-edge/x.ts'] = 'x\n'
    for n in ('actions.js', 'api.ts', 'bootstrap.js', 'config.json', 'constants.ts', 'dispatcher.js', 'events.js', 'helpers.ts', 'index.js', 'logger.js', 'README.md', 'router.ts', 'store.js', 'styles.css'): f[f'pic/{n}'] = 'x\n'
    for i in range(int(os.environ.get('OCTO_MIX', '30'))): f[f'mix/a.e{i:02d}'] = f[f'mix/b.e{i:02d}'] = 'x\n'
    return f
def changed_repo():
    d = project(tree_files(), git=True)
    open(os.path.join(d, 'src/main.ts'), 'a').write('// changed\n')
    open(os.path.join(d, 'src/app/components/ui/Card.tsx'), 'a').write('// changed\n')
    open(os.path.join(d, 'pic/store.js'), 'a').write('// changed\n')
    open(os.path.join(d, 'src/app/new.ts'), 'w').write('export const n = 1;\n')
    return d

LABS = "[...document.querySelectorAll('#ocLabs .oc-lab')].map(e => { const r = e.getBoundingClientRect(); return [r.left, r.top, r.right, r.bottom, e.textContent]; })"
def cross(a, b): return a[0] < b[2] and b[0] < a[2] and a[1] < b[3] and b[1] < a[3]
def crossing(pg):
    l = ev(pg, LABS); return [(a[4], b[4]) for i, a in enumerate(l) for b in l[i + 1:] if cross(a, b)], len(l)
def is_open(pg): return ev(pg, "!$('oc').hidden && oc.on")
def names(pg): return ev(pg, "oc.items.map(it => it.name)")
def go(pg, name):   # select an item by its name with the arrows' state and press Enter
    ev(pg, f"oc.sel = oc.items.findIndex(it => it.name === {name!r})"); key(pg, 'Enter', .3)
SHOTS = os.environ.get('OCTO_SHOTS')
REF = os.environ.get('OCTO_REF', '')                                         # the owner's picture: cmp.png = it on the left, ours on the right
def shot(pg, name, clip=None):
    if SHOTS: os.makedirs(SHOTS, exist_ok=True); pg.screenshot(path=os.path.join(SHOTS, name), clip=clip)
def compare(br):   # glued by a page (no PIL): both at 2× pixels, the body at the same place
    if not (SHOTS and REF and os.path.exists(REF)): return
    import base64
    b64 = lambda f, t: f'data:{t};base64,' + base64.b64encode(open(f, 'rb').read()).decode()
    pg = br.new_page(viewport={'width': 1286 * 2 + 20, 'height': 1132}, device_scale_factor=1)
    pg.set_content(f'<body style="margin:0;background:#000;display:flex;gap:20px"><img src="{b64(REF, "image/webp")}" width=1286 height=1132><img src="{b64(os.path.join(SHOTS, "cmp-ours.png"), "image/png")}" width=1286 height=1132></body>')
    time.sleep(.5); pg.screenshot(path=os.path.join(SHOTS, 'cmp.png')); pg.close()
def glue(br, files, out, cols, w, h):   # several screenshots in one picture, by a page
    if not SHOTS: return
    import base64
    imgs = ''.join(f'<img src="data:image/png;base64,{base64.b64encode(open(os.path.join(SHOTS, f), "rb").read()).decode()}" width={w} height={h}>' for f in files)
    pg = br.new_page(viewport={'width': cols * w + (cols - 1) * 6, 'height': -(-len(files) // cols) * (h + 6)}, device_scale_factor=1)
    pg.set_content(f'<body style="margin:0;background:#000;display:grid;grid-template-columns:repeat({cols},{w}px);gap:6px">{imgs}</body>')
    time.sleep(.5); pg.screenshot(path=os.path.join(SHOTS, out)); pg.close()
def draws(pg, sec, frames=False):   # pictures a second (and the scene's frames a second)
    d0, f0 = ev(pg, '[oc.draws, oc.ticks]'); time.sleep(sec); d1, f1 = ev(pg, '[oc.draws, oc.ticks]')
    return ((d1 - d0) / sec, (f1 - f0) / sec) if frames else (d1 - d0) / sec
LIT = "[...document.querySelectorAll('#ocLabs .oc-lab')].filter(e => !e.classList.contains('dim')).map(e => [e.textContent, +getComputedStyle($('ocLabs')).opacity * +getComputedStyle(e).opacity]).filter(x => x[1] < .85)"
def lit(pg):   # waits for events, not for seconds (a loaded machine gives few frames): grown, a picture after it, no dim label
    if not waits(pg, 'oc.gr0 === -1', 'the growth to end', 20): return False
    d = ev(pg, 'oc.draws'); return waits(pg, f'oc.draws > {d} && !{LIT}.length', 'the labels to be lit', 20)
CENTRE = "(() => { const r = $('oc').getBoundingClientRect(); return [r.left + oc.cx, r.top + oc.cy]; })()"

BIN = build()
with browser() as br:
    if SHOTS: _nc = br.new_context; br.new_context = lambda **kw: _nc(device_scale_factor=2, **kw)   # the owner's pictures at 2×
    srv = start(BIN, changed_repo(), home=tempfile.mkdtemp(prefix='home-', dir=TMP)); pg = page(br, srv.url); ready(pg)
    if not ev(pg, "$('pal').hidden"): key(pg, 'Escape')
    # ---- no file open: the root; Cmd+P and Alt+O as they were ----
    key(pg, 'Meta+g', .4)
    check('Cmd+G with no file: the octopus on the root', is_open(pg) and ev(pg, "oc.dir === ''"), ev(pg, "[oc.on, oc.dir]"))
    check('the root has no «..»', '..' not in names(pg) and names(pg)[:4] == ['big', 'huge', 'many', 'mix'], names(pg))
    check('the root: folders first, then files', names(pg)[-2:] == ['package.json', 'README.md'] or names(pg)[-2:] == ['README.md', 'package.json'], names(pg))
    shot(pg, 'root.png')
    key(pg, 'Meta+g', .3); check('Cmd+G again closes it, the canvas is freed', not is_open(pg) and ev(pg, "$('ocC').width === 0"))
    key(pg, 'Meta+p', .3); check('Cmd+P: the palette tree, as it was', ev(pg, "!$('pal').hidden && palMode === 'tree' && $('oc').hidden")); key(pg, 'Escape')
    key(pg, 'Alt+o', .3); check('Alt+O: the folder picker', ev(pg, "!$('pal').hidden && palMode === 'dirs'")); key(pg, 'Escape')
    key(pg, 'Meta+g', .3); key(pg, 'Meta+p', .3)
    check('Cmd+P over the octopus: the palette, the octopus closed', ev(pg, "!$('pal').hidden && $('oc').hidden")); key(pg, 'Escape')

    # ---- a file open: its folder, the mark ----
    open_file(pg, 'src/main.ts'); key(pg, 'Meta+g', .4)
    check('Cmd+G with a file: the folder of the file', is_open(pg) and ev(pg, "oc.dir === 'src'"), ev(pg, "oc.dir"))
    check('src: «..», 5 folders, 3 files', sorted(names(pg)) == sorted(['..', 'app', 'scripts', 'server', 'styles', 'tests', 'main.ts', 'routes.ts', 'theme.ts']), names(pg))
    check('the open file is marked and selected', ev(pg, "oc.items[oc.sel] && oc.items[oc.sel].path === 'src/main.ts' && !!document.querySelector('.oc-lab.now')"))
    check('git: main.ts is changed (M)', waits(pg, "oc.st.get('src/main.ts') === 'M'", 'statuses'), ev(pg, "[...oc.st]"))
    check('the centre: name, path, the number of items, no «изменено»', 'изменено' not in ev(pg, "$('ocMid').textContent").lower() and '8' in ev(pg, "document.querySelector('#ocMid u').textContent"), ev(pg, "$('ocMid').textContent"))
    check('after opening, grown and drawn: every label is lit (≥ 0.85)', lit(pg), ev(pg, LIT))
    c = ev(pg, "(() => { const r = $('oc').getBoundingClientRect(); return [r.left + oc.cx, r.top + oc.cy]; })()")
    shot(pg, 'cmp-ours.png', {'x': c[0] - 322.5, 'y': c[1] - 295, 'width': 643, 'height': 566})
    SN = "oc.items[oc.sel] ? oc.items[oc.sel].name : ''"
    ev(pg, "oc.sel = oc.items.findIndex(it => it.name === 'app'); ocMark()"); key(pg, 'ArrowDown'); a1 = ev(pg, SN); key(pg, 'ArrowUp'); a2 = ev(pg, SN)
    key(pg, 'ArrowRight'); a3 = ev(pg, "oc.items[oc.sel].t"); key(pg, 'ArrowLeft'); a4 = ev(pg, "oc.items[oc.sel].t")
    check('arrows: up/down along a side, right to the files, left back to the folders', [a1, a2, a3, a4] == ['scripts', 'app', 'file', 'dir'], [a1, a2, a3, a4])
    key(pg, 'Tab', .2); key(pg, 'Shift+Tab', .2)
    check('Tab and Shift+Tab do nothing: the octopus stays open, the focus in it', is_open(pg) and ev(pg, "document.activeElement === $('ocIn')"))
    go(pg, 'app'); check('Enter on a folder goes into it', ev(pg, "oc.dir === 'src/app'"), ev(pg, 'oc.dir'))
    go(pg, 'components'); go(pg, 'ui'); check('4th level', ev(pg, "oc.dir === 'src/app/components/ui'"), ev(pg, 'oc.dir'))
    check('a changed file glows: Card.tsx is M', ev(pg, "oc.items.some(it => it.name === 'Card.tsx' && it.st === 'M')"))
    shot(pg, 'deep.png')
    for _ in range(5): key(pg, 'Backspace', .1)
    check('Backspace goes up to the root and stops', ev(pg, "oc.dir === ''"), ev(pg, 'oc.dir'))

    # ---- letters ----
    go(pg, 'src'); t0 = text(pg); pg.keyboard.type('rou'); time.sleep(.2)
    check('letters: the code is untouched', text(pg) == t0)
    check('letters: the rest is dimmed, the match not', ev(pg, "[...document.querySelectorAll('.oc-lab')].filter(e => !e.classList.contains('dim')).map(e => e.textContent).join()") in ('routes.ts,..', '..,routes.ts'),
          ev(pg, "[...document.querySelectorAll('.oc-lab')].filter(e => !e.classList.contains('dim')).map(e => e.textContent)"))
    check('letters shown under the octopus', 'rou' in ev(pg, "$('ocQ').textContent").lower())
    shot(pg, 'filter.png')
    key(pg, 'Enter', .5); check('Enter opens the match', waits(pg, "cur && cur.path === 'src/routes.ts' && $('oc').hidden", 'routes.ts'))
    key(pg, 'Meta+g', .4); pg.keyboard.type('m40'); time.sleep(.3)
    check('no match in the folder: the best file of the project', ev(pg, "oc.best") == 'many/m40.ts' and 'many/m40.ts' in ev(pg, "$('ocQ').textContent"), ev(pg, "oc.best"))
    shot(pg, 'nomatch.png')
    key(pg, 'Enter', .5); check('Enter opens the best file', waits(pg, "cur && cur.path === 'many/m40.ts'", 'm40'))
    key(pg, 'Meta+g', .4); pg.keyboard.type('x'); key(pg, 'Escape')
    check('Esc clears the letters first', is_open(pg) and ev(pg, "oc.q === ''")); key(pg, 'Escape'); check('the second Esc closes', not is_open(pg))
    key(pg, 'Meta+g', .4); pg.keyboard.type('m4'); key(pg, 'Backspace'); check('Backspace with letters erases one', ev(pg, "oc.q === 'm' && oc.dir === 'many'"))
    key(pg, 'Escape'); key(pg, 'Escape')
    key(pg, 'Meta+g', .4); pg.keyboard.type(' m4'); time.sleep(.2)
    check('a space first is ignored, the letters still filter', ev(pg, "oc.q === 'm4' && oc.items.some(ocHit)"), ev(pg, 'oc.q'))
    key(pg, 'Escape'); key(pg, 'Escape')

    # ---- the others close it ----
    for k, what in (('Meta+f', 'Cmd+F'), ('Alt+g', 'Alt+G'), ('Alt+t', 'Alt+T')):
        key(pg, 'Meta+g', .4); ok = is_open(pg); key(pg, k, .5)
        check(f'{what} closes the octopus', ok and waits(pg, "$('oc').hidden", 'closed', 3))
        key(pg, 'Escape', .3)
        if k == 'Alt+g': ev(pg, "gitToggle(false)")
        if k == 'Alt+t': key(pg, 'Alt+t', .3)

    # ---- folders of 80: labels do not cross ----
    for w, h in ((1440, 900), (1024, 700)):
        pg.set_viewport_size({'width': w, 'height': h}); time.sleep(.3)
        for d in ('big', 'many'):
            key(pg, 'Meta+g', .4); ev(pg, f"ocGo({d!r})"); time.sleep(.2)
            bad, n = crossing(pg)
            check(f'{d} at {w}×{h}: {n} labels, none cross', n >= 2 and not bad, bad[:3])
            if d == 'big' and w == 1440: shot(pg, 'big80.png')
            if d == 'many': check('many: one group «*.ts · 80»', any('80' in x for x in names(pg)), names(pg))
            key(pg, 'Escape'); key(pg, 'Escape')
    pg.set_viewport_size({'width': 1440, 'height': 900}); time.sleep(.3)

    # ---- step 2: big folders ----
    key(pg, 'Meta+g', .4); ev(pg, "ocGo('mix')"); time.sleep(.7); bad, n = crossing(pg)
    check(f'mix (60 files, 30 extensions): folded into groups, {n} labels, none cross', ev(pg, 'oc.mode') in ('ext', 'alpha') and ev(pg, "oc.items.some(it => it.t === 'grp')") and not bad, [ev(pg, 'oc.mode'), n, bad[:3]])
    ev(pg, "ocGo('huge')"); time.sleep(.3)
    check('huge: one group «*.ts · 120»', '*.ts · 120' in names(pg), names(pg))
    go(pg, '*.ts · 120'); time.sleep(.7); bad, n = crossing(pg)
    check(f'inside the group of 120: by alphabet, {n} labels, none cross', ev(pg, 'oc.mode').startswith('alpha') and n >= 4 and not bad, [ev(pg, 'oc.mode'), bad[:3]])
    shot(pg, 'group120.png')
    ev(pg, "oc.sel = oc.items.findIndex(it => it.t === 'grp')"); key(pg, 'Enter', .7); bad, n = crossing(pg)
    check(f'inside an alphabet group: {n} labels, none cross', n >= 4 and not bad and '..' in names(pg), [ev(pg, 'oc.mode'), bad[:3]])
    key(pg, 'Backspace', .3); check('Backspace: back to the alphabet groups', ev(pg, "oc.mode").startswith('alpha') and ev(pg, "oc.gs.length === 1"))

    # ---- step 2: motion ----
    check('a new level grows', ev(pg, "ocGo('src'), oc.gr0 !== -1")); time.sleep(.15)   # one call: the growth takes 0.5 s; shot(pg, 'grow.png')
    time.sleep(.8); r, fps = draws(pg, 3, True)   # a slow headless page may give fewer frames than 15: then a picture on every 2nd–4th
    check(f'open: {r:.1f} pictures a second at {fps:.0f} frames (≈15, not 60)', r <= 16.5 and (r >= 11 if fps >= 28 else r >= fps / 4.5), [r, fps])
    check('grown: the labels are shown', ev(pg, "oc.gr0 === -1 && getComputedStyle($('ocLabs')).opacity === '1'"))
    ev(pg, "ocGo('src/app')"); check('after a folder change, grown and drawn: every label is lit (≥ 0.85)', lit(pg), ev(pg, LIT)); ev(pg, "ocGo('src')"); time.sleep(.6)
    cdp = pg.context.new_cdp_session(pg); cdp.send('Emulation.setCPUThrottlingRate', {'rate': 4})
    # every picture is timed by itself; the median: a picture the loaded machine pushed aside does not count
    ev(pg, """oc.items = ocItems(ocNode('big'), 'plain').slice(0, 40); ocPlace(oc.items, true); window.__ms = []; window.__ocDraw = ocDraw;
      ocDraw = () => { const d = oc.draws, t = performance.now(); __ocDraw(); if (oc.draws > d) __ms.push(performance.now() - t); }; 0""")
    waits(pg, '__ms.length > 10', 'pictures of 40 tentacles', 60)
    ms, nn, ni = ev(pg, "ocDraw = __ocDraw, [[...__ms].sort((a, b) => a - b)[__ms.length >> 1] ?? -1, __ms.length, oc.items.length]"); cdp.send('Emulation.setCPUThrottlingRate', {'rate': 1})
    check(f'{ni} tentacles at CPU×4: {ms:.2f} ms a picture, the median ({nn} pictures)', ni == 40 and 0 <= ms < 1.5 and nn > 10, [ms, nn]); print(f'  ms/picture at CPU×4 on 40: {ms:.2f}')
    ev(pg, "ocGo('src')"); time.sleep(.8)
    ev(pg, "edFull = true"); time.sleep(.3); r = draws(pg, 1.5)
    check('edFull: a still picture, no more drawing', r == 0 and not ev(pg, 'running'), r)
    d = ev(pg, "edFull = false, kick(), oc.draws"); check('edFull off: the sway goes on', waits(pg, f'oc.draws > {d} + 5', 'the sway', 20), ev(pg, 'oc.draws') - d)
    th = ev(pg, 'THEMES.length'); tf = []; cols = []
    for i in range(th):
        ev(pg, f"setTheme({i})"); time.sleep(.3); ev(pg, "ocFresh()")
        ok = ev(pg, """(() => { const L = SC().light, C = L ? { M: SC().lamps.M } : rdColors(), r = L ? L.acc.join() : rdRGB(C.M); return oc.cols.dir === r && $('oc').style.getPropertyValue('--ocA') === r && $('oc').style.getPropertyValue('--ocM') === C.M; })()""")
        check(f'theme {i + 1}: the octopus takes the radar colour of the theme (the light one: the accent)', ok, ev(pg, "[oc.cols.dir, rdColors().M]"))
        cols.append(ev(pg, "oc.cols.dir"))
        c = ev(pg, CENTRE); shot(pg, f'theme{i}.png', {'x': c[0] - 330, 'y': c[1] - 300, 'width': 660, 'height': 600}); tf.append(f'theme{i}.png')
    check('the octopus colour changes with the theme (лёд ≠ маяк)', len(set(cols)) > 1, cols)
    glue(br, tf, 'themes.png', 3, 440, 400); ev(pg, "setTheme(0)")
    key(pg, 'Escape'); key(pg, 'Escape'); time.sleep(.3)
    r = draws(pg, 2); check(f'closed: no pictures ({r}), the canvas 0×0', r == 0 and ev(pg, "$('ocC').width === 0 && $('ocC').height === 0"), r)

    # ---- step 2: reduced motion ----
    pg.emulate_media(reduced_motion='reduce'); pg.reload(); ready(pg)
    if not ev(pg, "$('pal').hidden"): key(pg, 'Escape')
    key(pg, 'Meta+g', .4); time.sleep(.5); d0 = ev(pg, 'oc.draws')
    check('reduced motion: the loop stands, a picture is there', is_open(pg) and not ev(pg, 'running') and d0 >= 1, [ev(pg, 'running'), d0])
    ev(pg, "ocGo('src')"); time.sleep(.6); d1 = ev(pg, 'oc.draws')
    check('reduced motion: a new level = exactly one picture, no growth', d1 == d0 + 1 and ev(pg, 'oc.gr0 === -1'), [d0, d1])
    key(pg, 'Escape'); key(pg, 'Escape')
    check('git project: no page errors', not pg.errs, pg.errs); pg.context.close(); stop(srv)

    # ---- not a git folder ----
    srv = start(BIN, project(tree_files()), home=tempfile.mkdtemp(prefix='home-', dir=TMP)); pg = page(br, srv.url); ready(pg)
    if not ev(pg, "$('pal').hidden"): key(pg, 'Escape')
    time.sleep(.8); key(pg, 'Meta+g', .4)
    check('not git: opens, no statuses', is_open(pg) and ev(pg, "oc.st.size === 0 && oc.items.length > 3"))
    go(pg, 'src'); check('not git: Enter works', ev(pg, "oc.dir === 'src'"))
    check('not git: no page errors', not pg.errs, pg.errs); pg.context.close(); stop(srv)
    compare(br)
    # ---- 19.12: clean tentacles; «монограммы»: two half-circles, rings, letters, the dot, Tab, escaping, the window ----
    srv = start(BIN, changed_repo(), home=tempfile.mkdtemp(prefix='home-', dir=TMP)); pg = page(br, srv.url); ready(pg)
    if not ev(pg, "$('pal').hidden"): key(pg, 'Escape')
    time.sleep(.8); key(pg, 'Meta+g', .4); go(pg, 'src'); time.sleep(.8)
    arcs = ev(pg, """(() => { const n = {ctx: 0, path: 0}, A = CanvasRenderingContext2D.prototype.arc, P = Path2D.prototype.arc;
      CanvasRenderingContext2D.prototype.arc = function (...a) { n.ctx++; return A.apply(this, a); };
      Path2D.prototype.arc = function (...a) { n.path++; return P.apply(this, a); };
      try { ocDraw(); } finally { CanvasRenderingContext2D.prototype.arc = A; Path2D.prototype.arc = P; }
      return [n.ctx, n.path, oc.items.filter(it => it.t === 'dir').length]; })()""")
    check('clean tentacles: no sucker rings on folders, only the body ring arcs', arcs[2] >= 3 and arcs[1] == 0 and arcs[0] <= 4, arcs)
    RINGS = """[...document.querySelectorAll('#ocLabs .oc-lab')].map(e => { const it = oc.items[+e.dataset.i], g = e.querySelector('.oc-ring'), h = e.querySelector('.oc-hd'), r = (g || e).getBoundingClientRect();
      return { t: it.t, name: it.name, x: r.left + r.width / 2, y: r.top + r.height / 2, m: g ? g.dataset.m : '', shown: g ? getComputedStyle(g, '::before').content : '',
        rc: g ? getComputedStyle(g).color : '', hd: h ? h.textContent : '', hc: h ? getComputedStyle(h).color : '', dot: !!e.querySelector('.oc-dot') }; })"""
    cx = ev(pg, CENTRE); R = ev(pg, RINGS); D = [r for r in R if r['t'] == 'dir']; F = [r for r in R if r['t'] == 'file']; U = [r for r in R if r['t'] == 'up']
    check('folders on the left half, files on the right half', len(D) == 5 and len(F) == 3 and all(r['x'] < cx[0] for r in D) and all(r['x'] > cx[0] for r in F), [(r['name'], round(r['x'] - cx[0])) for r in R])
    srt = lambda L: [r['name'] for r in sorted(L, key=lambda r: r['y'])] == sorted([r['name'] for r in L], key=str.lower)
    check('each side by alphabet from the top down', srt(D) and srt(F), [(r['name'], round(r['y'])) for r in R])
    spread = lambda L: max(r['x'] for r in L) - min(r['x'] for r in L)
    check('the tips lie on arcs, not on one vertical', spread(D) > 8 and spread(F) > 4, [spread(D), spread(F)])
    check('«..» above the body', U and U[0]['y'] < cx[1] - 40 and abs(U[0]['x'] - cx[0]) < 80, U)
    want = {'app': 'ap', 'scripts': 'sc', 'server': 'se', 'styles': 'st', 'tests': 'te', 'main.ts': 'ma', 'routes.ts': 'ro', 'theme.ts': 'th'}
    check('each ring shows the two first letters', all(r['m'] == want[r['name']] and r['shown'] == f'"{want[r["name"]]}"' for r in D + F), [(r['name'], r['m'], r['shown']) for r in D + F])
    check('the name\'s first two letters: own element, the ring\'s colour', all(r['hd'].lower() == want[r['name']] and r['hc'] == r['rc'] for r in D + F), [(r['name'], r['hd'], r['hc'], r['rc']) for r in D + F])
    check('ring colours: folder in the radar colour (маяк: orange), .ts blue', all(r['rc'] == 'rgb(255, 154, 60)' for r in D) and all(r['rc'] == 'rgb(111, 182, 255)' for r in F), [(r['name'], r['rc']) for r in D + F])
    check('a dot at the changed main.ts only; no counts in the labels', [r['name'] for r in R if r['dot']] == ['main.ts'] and 'изменено' not in ev(pg, "$('ocLabs').textContent").lower(), [(r['name'], r['dot']) for r in R])
    ev(pg, "ocGo('pic')"); time.sleep(.7); P = ev(pg, RINGS); pf = {r['name']: r for r in P if r['t'] == 'file'}
    check('pic: .js yellow, .ts blue, others neutral; the dot at store.js', pf['store.js']['rc'] == 'rgb(240, 208, 110)' and pf['router.ts']['rc'] == 'rgb(111, 182, 255)' and pf['config.json']['rc'] not in ('rgb(240, 208, 110)', 'rgb(111, 182, 255)') and pf['store.js']['dot'] and pf['store.js']['hc'] == pf['store.js']['rc'], {k: (v['rc'], v['dot']) for k, v in pf.items()})
    INWIN = "[...document.querySelectorAll('#ocLabs .oc-lab')].map(e => e.getBoundingClientRect()).filter(r => r.left < 0 || r.top < 0 || r.right > innerWidth || r.bottom > innerHeight).length"
    for vw, vh in [(1280, 800), (1440, 900)]:
        pg.set_viewport_size({'width': vw, 'height': vh}); time.sleep(.3)
        for d in ['src', '', 'pic', 'mix', 'big']:
            ev(pg, f"ocGo({d!r})"); time.sleep(.7)
            check(f'{vw}×{vh} {d or "root"}: every label inside the window, none cross', ev(pg, INWIN) == 0 and not crossing(pg)[0], [ev(pg, INWIN), ev(pg, 'oc.mode'), crossing(pg)[0][:2]])
    check('mix (60 files) at 1440×900 folds into groups', ev(pg, "ocGo('mix'), oc.items.some(it => it.t === 'grp')"))
    ev(pg, "setFiles([...fileList, 'pic/<b>x&y.md']); ocGo('pic')"); time.sleep(.5)
    check('folder name: only a left border in the folder colour, no fill', ev(pg, "(() => { const e = document.querySelector('#ocLabs .oc-lab.dir .oc-nm'), c = getComputedStyle(e); return !!e && c.borderTopWidth === '0px' && c.borderRightWidth === '0px' && c.borderBottomWidth === '0px' && c.borderLeftWidth === '1px' && c.borderLeftColor.startsWith('rgba') && c.backgroundColor === 'rgba(0, 0, 0, 0)'; })()"))
    fw = ev(pg, "(() => { const e = document.querySelector('#ocLabs .oc-lab.dir .oc-nm'); if (!e) return null; const c = getComputedStyle(e), sm = e.querySelector('small'), g = document.createRange(); g.selectNodeContents(e); if (sm) g.setEndBefore(sm); const s = g.toString(); return [s, ocMeasure('dir', s.toUpperCase()) - 6, g.getBoundingClientRect().width, c.fontSize]; })()")   # [text, measured, real, font size]; the count is measured apart
    OLD_PX = 9.35                                                                # the owner, 26.12: the folders' names 1 px bigger than this
    check('folder name: 1 px bigger than 9.35, and the measured width matches the real one', bool(fw) and abs(float(fw[3][:-2]) - OLD_PX - 1) < .01 and abs(fw[1] - fw[2]) < 2, fw)
    NAMES = """(() => { const L = [...document.querySelectorAll('#ocLabs .oc-lab.dir')].map(e => ({ s: e.textContent, n: e.querySelector('.oc-nm').getBoundingClientRect(), r: e.querySelector('.oc-ring').getBoundingClientRect(), c: e.querySelector('small').getBoundingClientRect() }));
      const x = (a, b) => a.left < b.right && b.left < a.right && a.top < b.bottom && b.top < a.bottom, bad = [];
      L.forEach((a, i) => { if (a.n.left < 0 || a.c.right > a.n.right + .5) bad.push('cut ' + a.s); L.forEach((b, j) => { if (x(a.n, b.r) || i < j && x(a.n, b.n)) bad.push(a.s + ' × ' + b.s); }); });
      return [L.length, bad, L.filter(a => a.s.includes('…')).length]; })()"""
    for d, least in (('', 6), ('src', 5), ('pkgs', 22)):
        ev(pg, f"ocGo({d!r})"); time.sleep(.7); nb = ev(pg, NAMES)
        check(f'{nb[0]} folders in {d or "root"}: no name on another name or a ring, none cut by the window', nb[0] >= least and not nb[1] and (d != 'pkgs' or nb[2] == 1), nb)
    ev(pg, "ocGo('pic')"); time.sleep(.5)
    check('a name with < and & is shown as text', ev(pg, "!document.querySelector('#ocLabs .oc-nm b') && [...document.querySelectorAll('#ocLabs .oc-lab')].some(e => e.textContent === '<b>x&y.md')"), ev(pg, "$('ocLabs').textContent"))
    ev(pg, "setFiles(fileList.filter(p => p !== 'pic/<b>x&y.md')); ocGo('pic')"); time.sleep(.7)
    if os.environ.get('OCTO_CLEAN'): ev(pg, "oc.sel = -1; ocMark(); ocDraw()"); time.sleep(.3); pg.screenshot(path=os.environ['OCTO_CLEAN'])
    check('19.12: no page errors', not pg.errs, pg.errs); pg.context.close(); stop(srv)
done('octo')
