# The file tree «осьминог» (js/tools/octo.js), Cmd/Ctrl+B: one folder in the centre, its contents as tentacles around it.
# Step 1 (static picture): Cmd+P and Alt+O as they were; Cmd+B opens on the folder of the open file, again closes, no file = the root;
# arrows go round, Enter goes into a folder, Backspace up to the root, no «..» in the root; letters filter (the code stays as it was),
# Enter opens the match, no match = the best file of the project; Esc clears, the second closes; the open file is marked;
# Cmd+F, Alt+G, Alt+T close it; folders of 80 files: labels do not cross (1440×900 and 1024×700); not a git folder: no colours.
# Step 2: closed = no pictures and a 0×0 canvas; open ≈ 15 pictures a second, not 60; < 1.5 ms a picture on 80 tentacles at CPU×4;
# a new level grows; edFull and reduced motion: one still picture per event; 9 themes take --lv1 and the radar's colours;
# 120 files of one extension: a group, inside it groups by alphabet, two rings; no labels cross anywhere; a space first is ignored.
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
    for i in range(int(os.environ.get('OCTO_MIX', '30'))): f[f'mix/a.e{i:02d}'] = f[f'mix/b.e{i:02d}'] = 'x\n'
    return f
def changed_repo():
    d = project(tree_files(), git=True)
    open(os.path.join(d, 'src/main.ts'), 'a').write('// changed\n')
    open(os.path.join(d, 'src/app/components/ui/Card.tsx'), 'a').write('// changed\n')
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
CENTRE = "(() => { const r = $('oc').getBoundingClientRect(); return [r.left + oc.cx, r.top + oc.cy]; })()"

BIN = build()
with browser() as br:
    if SHOTS: _nc = br.new_context; br.new_context = lambda **kw: _nc(device_scale_factor=2, **kw)   # the owner's pictures at 2×
    srv = start(BIN, changed_repo(), home=tempfile.mkdtemp(prefix='home-', dir=TMP)); pg = page(br, srv.url); ready(pg)
    if not ev(pg, "$('pal').hidden"): key(pg, 'Escape')
    # ---- no file open: the root; Cmd+P and Alt+O as they were ----
    key(pg, 'Meta+b', .4)
    check('Cmd+B with no file: the octopus on the root', is_open(pg) and ev(pg, "oc.dir === ''"), ev(pg, "[oc.on, oc.dir]"))
    check('the root has no «..»', '..' not in names(pg) and names(pg)[:4] == ['big', 'huge', 'many', 'mix'], names(pg))
    check('the root: folders first, then files', names(pg)[-2:] == ['package.json', 'README.md'] or names(pg)[-2:] == ['README.md', 'package.json'], names(pg))
    shot(pg, 'root.png')
    key(pg, 'Meta+b', .3); check('Cmd+B again closes it, the canvas is freed', not is_open(pg) and ev(pg, "$('ocC').width === 0"))
    key(pg, 'Meta+p', .3); check('Cmd+P: the palette tree, as it was', ev(pg, "!$('pal').hidden && palMode === 'tree' && $('oc').hidden")); key(pg, 'Escape')
    key(pg, 'Alt+o', .3); check('Alt+O: the folder picker', ev(pg, "!$('pal').hidden && palMode === 'dirs'")); key(pg, 'Escape')
    key(pg, 'Meta+b', .3); key(pg, 'Meta+p', .3)
    check('Cmd+P over the octopus: the palette, the octopus closed', ev(pg, "!$('pal').hidden && $('oc').hidden")); key(pg, 'Escape')

    # ---- a file open: its folder, the mark ----
    open_file(pg, 'src/main.ts'); key(pg, 'Meta+b', .4)
    check('Cmd+B with a file: the folder of the file', is_open(pg) and ev(pg, "oc.dir === 'src'"), ev(pg, "oc.dir"))
    check('src: «..», 5 folders, 3 files', sorted(names(pg)) == sorted(['..', 'app', 'scripts', 'server', 'styles', 'tests', 'main.ts', 'routes.ts', 'theme.ts']), names(pg))
    check('the open file is marked and selected', ev(pg, "oc.items[oc.sel] && oc.items[oc.sel].path === 'src/main.ts' && !!document.querySelector('.oc-lab.now')"))
    check('git: main.ts is changed (M), app has changes inside', waits(pg, "oc.st.get('src/main.ts') === 'M' && (oc.dirN.get('src/app') || 0) >= 2", 'statuses'), ev(pg, "[...oc.st]"))
    check('the centre: name, path, «изменено»', 'изменено' in ev(pg, "$('ocMid').textContent").lower() or 'ИЗМЕНЕНО' in ev(pg, "$('ocMid').textContent"), ev(pg, "$('ocMid').textContent"))
    time.sleep(1); check('1 s after opening: every label is lit (≥ 0.85)', not ev(pg, LIT), ev(pg, LIT))
    c = ev(pg, "(() => { const r = $('oc').getBoundingClientRect(); return [r.left + oc.cx, r.top + oc.cy]; })()")
    shot(pg, 'cmp-ours.png', {'x': c[0] - 322.5, 'y': c[1] - 295, 'width': 643, 'height': 566})
    s0 = ev(pg, 'oc.sel'); key(pg, 'ArrowRight'); s1 = ev(pg, 'oc.sel'); key(pg, 'ArrowLeft'); key(pg, 'ArrowLeft'); s2 = ev(pg, 'oc.sel'); n = len(names(pg))
    check('arrows go round (the index runs counter-clockwise, right = clockwise on screen)', s1 == (s0 - 1) % n and s2 == (s0 + 1) % n, [s0, s1, s2, n])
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
    key(pg, 'Meta+b', .4); pg.keyboard.type('m40'); time.sleep(.3)
    check('no match in the folder: the best file of the project', ev(pg, "oc.best") == 'many/m40.ts' and 'many/m40.ts' in ev(pg, "$('ocQ').textContent"), ev(pg, "oc.best"))
    shot(pg, 'nomatch.png')
    key(pg, 'Enter', .5); check('Enter opens the best file', waits(pg, "cur && cur.path === 'many/m40.ts'", 'm40'))
    key(pg, 'Meta+b', .4); pg.keyboard.type('x'); key(pg, 'Escape')
    check('Esc clears the letters first', is_open(pg) and ev(pg, "oc.q === ''")); key(pg, 'Escape'); check('the second Esc closes', not is_open(pg))
    key(pg, 'Meta+b', .4); pg.keyboard.type('m4'); key(pg, 'Backspace'); check('Backspace with letters erases one', ev(pg, "oc.q === 'm' && oc.dir === 'many'"))
    key(pg, 'Escape'); key(pg, 'Escape')
    key(pg, 'Meta+b', .4); pg.keyboard.type(' m4'); time.sleep(.2)
    check('a space first is ignored, the letters still filter', ev(pg, "oc.q === 'm4' && oc.items.some(ocHit)"), ev(pg, 'oc.q'))
    key(pg, 'Escape'); key(pg, 'Escape')

    # ---- the others close it ----
    for k, what in (('Meta+f', 'Cmd+F'), ('Alt+g', 'Alt+G'), ('Alt+t', 'Alt+T')):
        key(pg, 'Meta+b', .4); ok = is_open(pg); key(pg, k, .5)
        check(f'{what} closes the octopus', ok and waits(pg, "$('oc').hidden", 'closed', 3))
        key(pg, 'Escape', .3)
        if k == 'Alt+g': ev(pg, "gitToggle(false)")
        if k == 'Alt+t': key(pg, 'Alt+t', .3)

    # ---- folders of 80: labels do not cross ----
    for w, h in ((1440, 900), (1024, 700)):
        pg.set_viewport_size({'width': w, 'height': h}); time.sleep(.3)
        for d in ('big', 'many'):
            key(pg, 'Meta+b', .4); ev(pg, f"ocGo({d!r})"); time.sleep(.2)
            bad, n = crossing(pg)
            check(f'{d} at {w}×{h}: {n} labels, none cross', n >= 2 and not bad, bad[:3])
            if d == 'big' and w == 1440: shot(pg, 'big80.png')
            if d == 'many': check('many: one group «*.ts · 80»', any('80' in x for x in names(pg)), names(pg))
            key(pg, 'Escape'); key(pg, 'Escape')
    pg.set_viewport_size({'width': 1440, 'height': 900}); time.sleep(.3)

    # ---- step 2: big folders ----
    key(pg, 'Meta+b', .4); ev(pg, "ocGo('mix')"); time.sleep(.7); bad, n = crossing(pg)
    check(f'mix (60 files, 30 extensions): extension groups, {n} labels, none cross', ev(pg, 'oc.mode') == 'ext1' and n <= 31 and not bad, [ev(pg, 'oc.mode'), n, bad[:3]])
    pg.set_viewport_size({'width': 1024, 'height': 700}); time.sleep(.5); bad, n = crossing(pg)
    check(f'mix at 1024×700: two rings, {n} labels, none cross', ev(pg, 'oc.mode').endswith('2') and not bad, [ev(pg, 'oc.mode'), n, bad[:3]]); shot(pg, 'ring2.png')
    pg.set_viewport_size({'width': 1440, 'height': 900}); time.sleep(.4)
    ev(pg, "ocGo('huge')"); time.sleep(.3)
    check('huge: one group «*.ts · 120»', '*.ts · 120' in names(pg), names(pg))
    go(pg, '*.ts · 120'); time.sleep(.7); bad, n = crossing(pg)
    check(f'inside the group of 120: by alphabet, {n} labels, none cross', ev(pg, 'oc.mode').startswith('alpha') and n >= 4 and not bad, [ev(pg, 'oc.mode'), bad[:3]])
    shot(pg, 'group120.png')
    ev(pg, "oc.sel = oc.items.findIndex(it => it.t === 'grp')"); key(pg, 'Enter', .7); bad, n = crossing(pg)
    check(f'inside an alphabet group: {n} labels, none cross', n >= 4 and not bad and '..' in names(pg), [ev(pg, 'oc.mode'), bad[:3]])
    key(pg, 'Backspace', .3); check('Backspace: back to the alphabet groups', ev(pg, "oc.mode").startswith('alpha') and ev(pg, "oc.gs.length === 1"))

    # ---- step 2: motion ----
    ev(pg, "ocGo('src')"); check('a new level grows', ev(pg, "oc.gr0 !== -1")); time.sleep(.15); shot(pg, 'grow.png')
    time.sleep(.8); r, fps = draws(pg, 3, True)   # a slow headless page may give fewer frames than 15: then a picture on every 2nd–4th
    check(f'open: {r:.1f} pictures a second at {fps:.0f} frames (≈15, not 60)', r <= 16.5 and (r >= 11 if fps >= 28 else r >= fps / 4.5), [r, fps])
    check('grown: the labels are shown', ev(pg, "oc.gr0 === -1 && getComputedStyle($('ocLabs')).opacity === '1'"))
    ev(pg, "ocGo('src/app')"); time.sleep(1); check('1 s after a folder change: every label is lit (≥ 0.85)', not ev(pg, LIT), ev(pg, LIT)); ev(pg, "ocGo('src')"); time.sleep(.6)
    cdp = pg.context.new_cdp_session(pg); cdp.send('Emulation.setCPUThrottlingRate', {'rate': 4})
    ev(pg, "oc.items = ocItems(ocNode('big'), 'plain'); oc.items.forEach(it => it.lab = it.name); ocPlace(oc.items, 2); oc.msS = 0; oc.msN = 0; 0"); time.sleep(3)
    ms, nn = ev(pg, "[oc.msS / oc.msN, oc.msN, oc.items.length]")[:2]; cdp.send('Emulation.setCPUThrottlingRate', {'rate': 1})
    check(f'80 tentacles at CPU×4: {ms:.2f} ms a picture ({nn} pictures)', ms < 1.5 and nn > 10, ms); print(f'  ms/picture at CPU×4 on 80: {ms:.2f}')
    ev(pg, "ocGo('src')"); time.sleep(.8)
    ev(pg, "edFull = true"); time.sleep(.3); r = draws(pg, 1.5)
    check('edFull: a still picture, no more drawing', r == 0 and not ev(pg, 'running'), r)
    ev(pg, "edFull = false; kick()"); time.sleep(.3); check('edFull off: the sway goes on', draws(pg, 1) > 5)
    th = ev(pg, 'THEMES.length'); tf = []
    for i in range(th):
        ev(pg, f"setTheme({i})"); time.sleep(.3); ev(pg, "ocFresh()")
        ok = ev(pg, """(() => { const v = getComputedStyle(document.documentElement).getPropertyValue('--lv1').trim(), C = rdColors();
          const r = /^#/.test(v) ? rdRGB(v) : v.match(/[\\d.]+/g).slice(0, 3).join(','); return oc.cols.dir === r && oc.cols.M === rdRGB(C.M) && oc.cols.A === rdRGB(C.A); })()""")
        check(f'theme {i + 1}: the octopus takes --lv1 and the radar colours', ok)
        c = ev(pg, CENTRE); shot(pg, f'theme{i}.png', {'x': c[0] - 330, 'y': c[1] - 300, 'width': 660, 'height': 600}); tf.append(f'theme{i}.png')
    glue(br, tf, 'themes.png', 3, 440, 400); ev(pg, "setTheme(0)")
    key(pg, 'Escape'); key(pg, 'Escape'); time.sleep(.3)
    r = draws(pg, 2); check(f'closed: no pictures ({r}), the canvas 0×0', r == 0 and ev(pg, "$('ocC').width === 0 && $('ocC').height === 0"), r)

    # ---- step 2: reduced motion ----
    pg.emulate_media(reduced_motion='reduce'); pg.reload(); ready(pg)
    if not ev(pg, "$('pal').hidden"): key(pg, 'Escape')
    key(pg, 'Meta+b', .4); time.sleep(.5); d0 = ev(pg, 'oc.draws')
    check('reduced motion: the loop stands, a picture is there', is_open(pg) and not ev(pg, 'running') and d0 >= 1, [ev(pg, 'running'), d0])
    ev(pg, "ocGo('src')"); time.sleep(.6); d1 = ev(pg, 'oc.draws')
    check('reduced motion: a new level = exactly one picture, no growth', d1 == d0 + 1 and ev(pg, 'oc.gr0 === -1'), [d0, d1])
    key(pg, 'Escape'); key(pg, 'Escape')
    check('git project: no page errors', not pg.errs, pg.errs); pg.context.close(); stop(srv)

    # ---- not a git folder ----
    srv = start(BIN, project(tree_files()), home=tempfile.mkdtemp(prefix='home-', dir=TMP)); pg = page(br, srv.url); ready(pg)
    if not ev(pg, "$('pal').hidden"): key(pg, 'Escape')
    time.sleep(.8); key(pg, 'Meta+b', .4)
    check('not git: opens, no statuses', is_open(pg) and ev(pg, "oc.st.size === 0 && oc.items.length > 3"))
    go(pg, 'src'); check('not git: Enter works', ev(pg, "oc.dir === 'src'"))
    check('not git: no page errors', not pg.errs, pg.errs); pg.context.close(); stop(srv)
    compare(br)
    # ---- 19.12: clean tentacles (no suckers), folder labels a light tint of the folder colour, the alphabet counter-clockwise ----
    srv = start(BIN, project(tree_files()), home=tempfile.mkdtemp(prefix='home-', dir=TMP)); pg = page(br, srv.url); ready(pg)
    if not ev(pg, "$('pal').hidden"): key(pg, 'Escape')
    time.sleep(.8); key(pg, 'Meta+b', .4); go(pg, 'src'); time.sleep(.8)
    arcs = ev(pg, """(() => { const n = {ctx: 0, path: 0}, A = CanvasRenderingContext2D.prototype.arc, P = Path2D.prototype.arc;
      CanvasRenderingContext2D.prototype.arc = function (...a) { n.ctx++; return A.apply(this, a); };
      Path2D.prototype.arc = function (...a) { n.path++; return P.apply(this, a); };
      try { ocDraw(); } finally { CanvasRenderingContext2D.prototype.arc = A; Path2D.prototype.arc = P; }
      return [n.ctx, n.path, oc.items.filter(it => it.t === 'dir').length]; })()""")
    check('clean tentacles: no sucker rings on folders, only the body ring arcs', arcs[2] >= 3 and arcs[1] == 0 and arcs[0] <= 4, arcs)
    lc = ev(pg, """(() => { const L = [...document.querySelectorAll('#ocLabs .oc-lab')].filter(e => !e.classList.contains('sel') && !e.classList.contains('now'));
      const d = L.find(e => e.classList.contains('dir')), f = L.find(e => !e.classList.contains('dir') && !e.classList.contains('up') && !e.classList.contains('M') && !e.classList.contains('A'));
      return [d && getComputedStyle(d).color, f && getComputedStyle(f).color, oc.cols.dir]; })()""")
    def nums(v): return [round(float(x)) for x in re.findall(r'[\d.]+', v or '')][:3]
    dc, fc, base = nums(lc[0]), nums(lc[1]), [int(x) for x in lc[2].split(',')]
    want = [round(255 * .7 + b * .3) for b in base]
    check('folder labels: not white, not the file colour, ≈ 70 % white + 30 % folder colour', len(dc) == 3 and dc != [255, 255, 255] and dc != fc and all(abs(a - b) <= 3 for a, b in zip(dc, want)), [lc, want])
    LB = "(i => { const r = document.querySelector(`.oc-lab[data-i='${i}']`).getBoundingClientRect(); return [r.left + r.width / 2, r.top + r.height / 2]; })"
    cx = ev(pg, CENTRE); a0, a1 = ev(pg, LB + '(0)'), ev(pg, LB + '(1)')
    check('alphabet counter-clockwise: the 1st label left of the centre, the 2nd under it', ev(pg, "oc.items[0].name") == 'app' and a0[0] < cx[0] and a1[1] > a0[1], [ev(pg, "oc.items[0].name"), a0, a1, cx])
    check('«..» still in the upper left', ev(pg, "(() => { const u = oc.items.find(it => it.t === 'up'); return Math.cos(u.a) < 0 && Math.sin(u.a) < 0; })()"))
    def turn(k):   # the on-screen turn of the selection after a key: > 0 clockwise
        ev(pg, "oc.sel = 0; ocMark()"); a = ev(pg, "oc.items[oc.sel].a"); key(pg, k); b = ev(pg, "oc.items[oc.sel].a")
        return ev(pg, f"Math.atan2(Math.sin({b} - {a}), Math.cos({b} - {a}))")
    tr, tl = turn('ArrowRight'), turn('ArrowLeft')
    check('arrows on screen as before: right/down clockwise, left/up counter-clockwise', tr > 0 and tl < 0, [tr, tl])
    ln = ev(pg, """(() => { const L = Math.min(oc.R, OC_BODY * 3.3), d = oc.items.find(it => it.t === 'dir');
      return [oc.mode, Math.hypot(d.tip[0], d.tip[1]), OC_BODY + (L * .92 - OC_BODY) * 1.2, OC_BODY + (L * .92 - OC_BODY)]; })()""")
    check('tentacles 20 % longer from the body edge', ln[0] == 'plain0' and abs(ln[1] - ln[2]) < 5 and ln[1] > ln[3] + 10, ln)
    INWIN = "[...document.querySelectorAll('#ocLabs .oc-lab')].map(e => e.getBoundingClientRect()).filter(r => r.left < 0 || r.top < 0 || r.right > innerWidth || r.bottom > innerHeight).length"
    for vw, vh in [(1280, 800), (1440, 900)]:
        pg.set_viewport_size({'width': vw, 'height': vh}); time.sleep(.3)
        for d in ['src', '']:
            ev(pg, f"ocGo({d!r})"); time.sleep(.7)
            check(f'{vw}×{vh} {d or "root"}: every label inside the window, none cross', ev(pg, INWIN) == 0 and not crossing(pg)[0], [ev(pg, INWIN), ev(pg, 'oc.mode')])
    ev(pg, "ocGo('src')"); time.sleep(.7)
    if os.environ.get('OCTO_CLEAN'): ev(pg, "oc.sel = -1; ocMark(); ocDraw()"); time.sleep(.3); pg.screenshot(path=os.environ['OCTO_CLEAN'])
    check('19.12: no page errors', not pg.errs, pg.errs); pg.context.close(); stop(srv)
done('octo')
