# The tree of folders and files (js/tools/octo.js), Cmd/Ctrl+G, the view «корень» (octo-root.js): the owner's mockup of 30.12.
# Opening on the open file and without one; every cell of the table of keys (arrows, Enter, Backspace that closes nothing, letters, Esc), clicks, the wheel;
# marks of changed and new files and of the folders over them; no «..» anywhere; the places and sizes are the mockup's numbers (±1 px);
# 300 files in a folder and a path of 10 levels: the chosen one is in the window, names do not cross, the trunk keeps its width;
# the variables of a script, the other windows, the code over the whole window, reduced motion, not a git folder, every light theme.
#   python3 .claude/tests/octo.py        (OCTO_SRC=<folder>: another copy of the sources)
from beacon_test import *

def tree_files():
    f = {'README.md': '# r\n', 'package.json': '{"scripts": {"a": "go run .", "b": "x"}}\n'}
    for d in ('app', 'server', 'tests'): f[f'src/{d}/index.ts'] = 'export {};\n'
    for n in ('main.ts', 'routes.ts', 'theme.ts'): f[f'src/{n}'] = 'export const x = 1;\n'
    for n in ('Button.tsx', 'Card.tsx', 'deepest.ts'): f[f'src/app/components/ui/{n}'] = 'export {};\n'
    for i in range(300): f[f'huge/h{i:03d}.ts'] = 'x\n'
    f['/'.join(f'l{i}' for i in range(10)) + '/bottom.js'] = 'x\n'
    f['zoo/<b>x&y.md'] = 'x\n'
    return f
def changed_repo():
    d = project(tree_files(), git=True)
    for p in ('src/main.ts', 'src/app/components/ui/Card.tsx'): open(os.path.join(d, p), 'a').write('// changed\n')
    open(os.path.join(d, 'src/app/new.ts'), 'w').write('export const n = 1;\n')
    return d
def is_open(pg): return ev(pg, "!$('oc').hidden && oc.on")
def sel(pg): return ev(pg, 'oc.sel.path')
def opened(pg): return ev(pg, "[...oc.open].filter(Boolean).sort()")
def rows(pg): return ev(pg, "OC_ROOT.rows.map(n => n.path)")
def rest(pg): return waits(pg, '!oc.on || !oc.raf', 'the end of the motion', 10)
def put(pg, path): ev(pg, f"(ocSeek(oc.by.get({path!r})), ocShow('now'))"); rest(pg)      # choose a name, the way to it opens
def press(pg, *ks):
    for k in ks: key(pg, k, .05)
    rest(pg); return sel(pg)
def el(path): return f"[...document.querySelectorAll('.oc-it')].find(e => e.ocN.path === {path!r})"
def click(pg, path): r = ev(pg, f"(() => {{ const r = {el(path)}.getBoundingClientRect(); return [r.left + 8, r.top + 11]; }})()"); pg.mouse.click(*r); time.sleep(.1); rest(pg)
LABS = "[...document.querySelectorAll('.oc-it')].map(e => { const r = e.getBoundingClientRect(); return [r.left, r.top, r.right, r.bottom, e.textContent]; })"
def crossing(pg):
    l = ev(pg, LABS); return [(a[4], b[4]) for i, a in enumerate(l) for b in l[i + 1:] if a[0] < b[2] and b[0] < a[2] and a[1] < b[3] - .5 and b[1] < a[3] - .5 and 'ttl' not in (a[4], b[4]) and min(a[1], b[1]) > 78]
def start_page(br, d):
    srv = start(BIN, d, home=tempfile.mkdtemp(prefix='home-', dir=TMP)); pg = page(br, srv.url); ready(pg)
    if not ev(pg, "$('pal').hidden"): key(pg, 'Escape')
    return srv, pg

BIN = build(os.environ.get('OCTO_SRC') or REPO)
with browser() as br:
    srv, pg = start_page(br, changed_repo())
    # ---- opening: no file, again, Cmd+P and Alt+O as they were ----
    key(pg, 'Meta+g', .4)
    check('no file: opens on the project, only the first level is shown', is_open(pg) and ev(pg, 'typeof OC_ROOT') == 'object' and sel(pg) == '' and rows(pg) == ['huge', 'l0', 'src', 'zoo', 'package.json', 'README.md'], ev(pg, 'oc.sel'))
    check('down gives the first row; up on it stays', [press(pg, 'ArrowDown'), press(pg, 'ArrowUp')] == ['huge', 'huge'], sel(pg))
    ev(pg, '(oc.sel = oc.root, ocShow())'); check('up on the project gives the first row too', press(pg, 'ArrowUp') == 'huge')
    ev(pg, '(oc.sel = oc.root, ocShow())'); check('left, right, Backspace on the project do nothing, Enter chooses the first row', [press(pg, 'ArrowLeft'), press(pg, 'ArrowRight'), press(pg, 'Backspace'), press(pg, 'Enter')] == ['', '', '', 'huge'] and not opened(pg), [sel(pg), opened(pg)])
    key(pg, 'Meta+g', .3); check('Cmd+G again closes it: no names, the canvas is freed', not is_open(pg) and ev(pg, "$('ocC').width === 0 && !$('ocLabs').childNodes.length && !document.documentElement.classList.contains('oc-open')"))
    key(pg, 'Meta+p', .3); check('Cmd+P: the palette tree, as it was', ev(pg, "!$('pal').hidden && palMode === 'tree' && $('oc').hidden")); key(pg, 'Escape')
    key(pg, 'Alt+o', .3); check('Alt+O: the folder picker', ev(pg, "!$('pal').hidden && palMode === 'dirs'")); key(pg, 'Escape')
    key(pg, 'Meta+g', .3); key(pg, 'Meta+p', .3); check('Cmd+P over the tree: the palette, the tree closed', ev(pg, "!$('pal').hidden && $('oc').hidden")); key(pg, 'Escape')

    # ---- a file open; the marks ----
    open_file(pg, 'src/main.ts'); key(pg, 'Meta+g', .4); rest(pg)
    check('with a file: its folder is open, the file is chosen', is_open(pg) and sel(pg) == 'src/main.ts' and opened(pg) == ['src'], [sel(pg), opened(pg)])
    check('the open file is marked', ev(pg, "[...document.querySelectorAll('.oc-it.now')].map(e => e.textContent)") == ['main.ts'])
    check('folders first, then files, by alphabet', [p for p in rows(pg) if p.startswith('src')] == ['src', 'src/app', 'src/server', 'src/tests', 'src/main.ts', 'src/routes.ts', 'src/theme.ts'], rows(pg))
    check('the marks have come', waits(pg, 'oc.st.size === 3', 'statuses'), ev(pg, '[...oc.st]')); put(pg, 'src/app/components/ui/Card.tsx')
    U = lambda p: ev(pg, f"(() => {{ const u = {el(p)}.querySelector('u'); return u && [u.className, u.title]; }})()")
    m = {p: U(p) for p in ('src/main.ts', 'src/app/new.ts', 'src/app/components/ui/Card.tsx', 'src', 'src/app', 'src/app/components/ui', 'src/routes.ts', 'src/server', 'huge')}
    check('dots: changed, new, the folders over them, no others', list(m.values()) == [['', 'изменён'], ['new', 'новый'], ['', 'изменён']] + [['', 'внутри есть изменения']] * 3 + [None] * 3, m)
    ONS = "[...document.querySelectorAll('.oc-it.on')].map(e => e.ocN.path)"
    check('the folders above the chosen one are gold', ev(pg, ONS) == ['', 'src', 'src/app', 'src/app/components', 'src/app/components/ui'], ev(pg, ONS))
    check('there is no «..» anywhere', not ev(pg, "[...document.querySelectorAll('.oc-it')].some(e => e.textContent.trim() === '..') || oc.all.some(n => n.name === '..')"))
    check('a name with < and & is shown as text', ev(pg, "(ocSeek(oc.by.get('zoo/<b>x&y.md')), ocShow('now'), !document.querySelector('.oc-it b') && document.querySelector('.oc-it.sel').textContent)") == '<b>x&y.md')

    # ---- the numbers of the mockup ----
    put(pg, 'src/main.ts'); G = ev(pg, """(() => { const f = p => { const e = [...document.querySelectorAll('.oc-it')].find(e => e.ocN.path === p), r = e.getBoundingClientRect(), s = getComputedStyle(e), h = $('oc').getBoundingClientRect(); return [r.left - h.left, r.top - h.top, r.height, s.fontSize, s.fontWeight, s.lineHeight, e.ocN.lv, OC_ROOT.ix.get(e.ocN), s.letterSpacing]; };
      return { W: oc.w, H: oc.h, root: f(''), dir: f('src/app'), file: f('src/routes.ts'), top: f('huge') }; })()""")
    X = round(G['W'] / 2 - 250); near = lambda a, b: abs(a - b) <= 1
    check('the project: x = W/2 − 264, y = 52, 15px/24px 500', near(G['root'][0], X - 14) and near(G['root'][1], 52) and G['root'][3:6] == ['15px', '500', '24px'], G['root'])
    check('a row: x = X + 40 + 62·level, y = 96 + 22·i, height 22', all(near(G[k][0], X + 40 + 62 * G[k][6]) and near(G[k][1], 96 + 22 * G[k][7]) and near(G[k][2], 22) for k in ('dir', 'file', 'top')), G)
    check('a folder 11px 500 spaced .17em, a file 12.5px', G['dir'][3:5] == ['11px', '500'] and near(float(G['dir'][8][:-2]), 1.87) and G['file'][3] == '12.5px', [G['dir'], G['file']])
    check('the code, the bottom strip and the terminal are dimmed to .13', waits(pg, "['ed', 'strip', 'term'].every(i => Math.abs(getComputedStyle($(i)).opacity - .13) < .01)", 'dimmed', 3), ev(pg, "['ed', 'strip', 'term'].map(i => getComputedStyle($(i)).opacity)"))

    # ---- the keys, each cell of the table ----
    put(pg, 'src/app'); ev(pg, "(oc.open.delete('src/app'), ocShow('now'))")
    check('down and up: the next and the previous row that is seen', [press(pg, 'ArrowDown'), press(pg, 'ArrowUp')] == ['src/server', 'src/app'], sel(pg))
    check('right on a closed folder opens it, the pointer stays on it', press(pg, 'ArrowRight') == 'src/app' and 'src/app' in opened(pg), [sel(pg), opened(pg)]); o = opened(pg)
    check('right on an open one: nothing', press(pg, 'ArrowRight') == 'src/app' and opened(pg) == o)
    check('down goes into the open folder', press(pg, 'ArrowDown') == 'src/app/components')
    put(pg, 'src/app/index.ts'); o = opened(pg)
    check('right on a file: nothing', press(pg, 'ArrowRight') == 'src/app/index.ts' and opened(pg) == o and is_open(pg))
    check('left on a file: its folder, nothing closes', press(pg, 'ArrowLeft') == 'src/app' and opened(pg) == o, [sel(pg), opened(pg)])
    check('left on an open folder closes it', press(pg, 'ArrowLeft') == 'src/app' and 'src/app' not in opened(pg)); o = opened(pg)
    check('left on a closed one: its folder, nothing closes', press(pg, 'ArrowLeft') == 'src' and opened(pg) == o)
    press(pg, 'ArrowLeft'); check('left on a closed folder of the first level: stays', press(pg, 'ArrowLeft') == 'src' and 'src' not in opened(pg), [sel(pg), opened(pg)])
    put(pg, 'package.json'); check('left on a file of the first level: stays', press(pg, 'ArrowLeft') == 'package.json')
    check('down on the last row stays', press(pg, 'ArrowDown', 'ArrowDown', 'ArrowDown') == 'README.md')
    put(pg, 'src'); ev(pg, "(oc.open.delete('src'), ocShow('now'))"); check('Enter on a folder opens it, again closes it', press(pg, 'Enter') == 'src' and 'src' in opened(pg) and press(pg, 'Enter') == 'src' and 'src' not in opened(pg), opened(pg))
    put(pg, 'src/app/components/ui/Card.tsx'); o = opened(pg)
    check('Backspace: the folder above, up to the project; the open folders stay open, the tree too', [press(pg, 'Backspace') for _ in range(6)] == ['src/app/components/ui', 'src/app/components', 'src/app', 'src', '', ''] and opened(pg) == o and is_open(pg), [sel(pg), opened(pg)])
    ev(pg, "(oc.open.delete('src/server'), ocSeek(oc.by.get('src/server')), ocShow('now'))"); press(pg, 'ArrowRight'); check('Backspace right after a folder was opened goes up at once', press(pg, 'Backspace') == 'src' and 'src/server' in opened(pg), sel(pg))
    key(pg, 'Tab', .1); key(pg, 'Shift+Tab', .1); check('Tab does nothing', is_open(pg) and ev(pg, "document.activeElement === $('ocIn')"))

    # ---- letters ----
    ev(pg, "(oc.open = new Set(['']), ocSeek(oc.by.get('src')), ocShow('now'))"); t0 = text(pg); pg.keyboard.type('deepest'); rest(pg)
    check('letters open the way to a file deep in closed folders, the code is untouched', sel(pg) == 'src/app/components/ui/deepest.ts' and ev(pg, "+document.querySelector('.oc-it.sel').style.opacity") == 1 and text(pg) == t0 and opened(pg) == ['src', 'src/app', 'src/app/components', 'src/app/components/ui'], [sel(pg), opened(pg)])
    check('the letters and the path at the top, the same letters gold in the name', ev(pg, "$('ocQ').textContent") == 'deepestsrc/app/components/ui/deepest.ts' and ev(pg, "document.querySelector('.oc-it.sel em').textContent") == 'deepest', ev(pg, "$('ocQ').textContent"))
    key(pg, 'Backspace', .05); check('Backspace erases a letter', ev(pg, "oc.q") == 'deepes' and is_open(pg))
    key(pg, 'Escape', .1); check('Esc clears the letters first', is_open(pg) and ev(pg, "oc.q === '' && !$('ocQ').textContent")); key(pg, 'Escape', .1); check('the second Esc closes', not is_open(pg))
    key(pg, 'Meta+g', .3); pg.keyboard.type('zzqq'); s = sel(pg); key(pg, 'Enter', .3)
    check('no such name: «ничего не найдено», Enter opens nothing', is_open(pg) and 'ничего не найдено' in ev(pg, "$('ocQ').textContent") and s == 'zoo' and ev(pg, "cur.path") == 'src/main.ts', [s, ev(pg, "$('ocQ').textContent")])
    check('an arrow clears the letters', press(pg, 'ArrowDown') == 'package.json' and ev(pg, "oc.q === '' && !oc.miss"))
    pg.keyboard.type(' ui/card'); rest(pg); check('a space first is dropped; no such name: the best path, as in Cmd+P', ev(pg, 'oc.q') == 'ui/card' and sel(pg) == 'src/app/components/ui/Card.tsx', [ev(pg, 'oc.q'), sel(pg)])
    key(pg, 'Escape'); pg.keyboard.type('ma'); check('the start of a name wins over its middle', sel(pg) == 'src/main.ts', sel(pg))
    key(pg, 'Escape'); pg.keyboard.type('4'); check('a digit is a letter', ev(pg, 'oc.q') == '4'); key(pg, 'Escape')
    pg.keyboard.type('rout'); key(pg, 'Enter', .5); check('Enter opens the file found', waits(pg, "cur && cur.path === 'src/routes.ts' && $('oc').hidden", 'routes.ts'))
    key(pg, 'Meta+g', .3); ev(pg, "(() => { const i = $('ocIn'); i.value = 'ma'; i.dispatchEvent(new InputEvent('input', { isComposing: true })); })()"); a = ev(pg, 'oc.q'); ev(pg, "$('ocIn').dispatchEvent(new CompositionEvent('compositionend'))")
    check('an IME composition is taken at its end', a == '' and ev(pg, 'oc.q') == 'ma', [a, ev(pg, 'oc.q')]); key(pg, 'Escape')

    # ---- clicks and the wheel ----
    put(pg, 'src'); ev(pg, "(oc.open = new Set(['']), ocShow('now'))"); click(pg, 'src'); a = opened(pg); click(pg, 'src'); check('a click on a folder opens it, again closes it', a == ['src'] and opened(pg) == [] and is_open(pg), [a, opened(pg)])
    click(pg, ''); check('a click on the project: nothing', is_open(pg) and opened(pg) == [])
    put(pg, 'src/app/index.ts'); click(pg, 'src'); check('a click on the folder above closes it: the parents are reached by the mouse', sel(pg) == 'src' and 'src' not in opened(pg))
    click(pg, 'src'); click(pg, 'src/theme.ts'); check('a click on a file opens it', waits(pg, "cur && cur.path === 'src/theme.ts' && !oc.on", 'theme.ts'))
    key(pg, 'Meta+g', .3); pg.mouse.click(1300, 500); time.sleep(.1); check('a click on the empty ground closes', not is_open(pg))

    # ---- 300 files, 10 levels ----
    THICK = """(() => { const f = OC_ROOT.trunk, o = {}; OC_ROOT.trunk = (g, y0, last, yb, dy, lv, t, wx) => { if (lv) o[lv] = [t, last - y0]; }; try { ocPaint(performance.now()); } finally { OC_ROOT.trunk = f; } return o; })()"""
    for w, h in ((1440, 900), (1024, 700)):
        pg.set_viewport_size({'width': w, 'height': h}); time.sleep(.3); key(pg, 'Meta+g', .4); ev(pg, "oc.open = new Set([''])"); put(pg, 'huge/h000.ts'); a = ev(pg, THICK)
        IN = "(() => { const r = document.querySelector('.oc-it.sel').getBoundingClientRect(), h = $('oc').getBoundingClientRect(); return r.top >= h.top + 96 && r.bottom <= h.bottom - 56; })()"
        ok = []
        for _ in range(6): press(pg, *['ArrowDown'] * 12); ok.append(ev(pg, IN))
        check(f'{w}×{h}: 72 steps down 300 files: the chosen one is always in the window', all(ok) and sel(pg) == 'huge/h072.ts', [ok, sel(pg)])
        b = ev(pg, THICK); check(f'{w}×{h}: the trunk keeps its width (≤ 16) and its length while it scrolls', a == b and a['1'][0] == 16, [a, b])
        check(f'{w}×{h}: names only for what is seen, none cross', ev(pg, "document.querySelectorAll('.oc-it').length") <= 45 and not crossing(pg), [ev(pg, "document.querySelectorAll('.oc-it').length"), crossing(pg)[:3]])
        s0 = ev(pg, 'oc.scr'); pg.mouse.move(700, 400); pg.mouse.wheel(0, 440); waits(pg, f'oc.scr === {s0} + 440', 'the wheel', 3); rest(pg)
        check(f'{w}×{h}: the wheel scrolls, the choice stays', ev(pg, 'oc.scr') == s0 + 440 and sel(pg) == 'huge/h072.ts', [s0, ev(pg, 'oc.scr')])
        pg.mouse.wheel(0, 99999); waits(pg, 'oc.scr === OC_ROOT.max', 'the end', 3); rest(pg); check(f'{w}×{h}: to the last row, in the window', ev(pg, f"(() => {{ const r = {el('README.md')}.getBoundingClientRect(); return r.bottom <= innerHeight - 30; }})()"))
        put(pg, 'huge'); ev(pg, "window.__o = []"); key(pg, 'ArrowLeft', .02)
        check(f'{w}×{h}: the folder of 300 is closed: the rows under it come from below, not out of nothing', ev(pg, "oc.T.get(oc.by.get('src')).y0 > oc.h"), ev(pg, "oc.T.get(oc.by.get('src'))")); rest(pg)
        put(pg, '/'.join(f'l{i}' for i in range(10)) + '/bottom.js'); r = ev(pg, "(() => { const r = document.querySelector('.oc-it.sel').getBoundingClientRect(), h = $('oc').getBoundingClientRect(); return [r.left - h.left, r.right - h.left, h.width]; })()")
        check(f'{w}×{h}: 10 levels deep the name is in the window, none cross', r[0] >= 80 and r[1] <= r[2] and not crossing(pg), [r, crossing(pg)[:3]])
        key(pg, 'Escape'); check(f'{w}×{h}: closed', not is_open(pg))
    pg.set_viewport_size({'width': 1440, 'height': 900}); time.sleep(.3)

    # ---- the other windows ----
    for k, what in (('Meta+f', 'Cmd+F'), ('Alt+g', 'Alt+G'), ('Alt+t', 'Alt+T')):
        key(pg, 'Meta+g', .4); ok = is_open(pg); key(pg, k, .5); check(f'{what} closes the tree', ok and waits(pg, "$('oc').hidden", 'closed', 3)); key(pg, 'Escape', .3)
        if k == 'Alt+g': ev(pg, "gitToggle(false)")
        if k == 'Alt+t': key(pg, 'Alt+t', .3)
    open_file(pg, 'package.json'); ev(pg, "pvOpen(...Array(pvOpen.length).fill(0))") if os.environ.get('OCTO_PV') else None
    ev(pg, "(() => { pv.on = true; pv.doc = cur; $('pv').hidden = false; window.__pc = 0; const f = pvClose; pvClose = b => { window.__pc++; pv.on = false; $('pv').hidden = true; }; ocOpen(); pvClose = f; })()"); time.sleep(.3)
    check('the variables of a script were open: they are closed, the arrows walk the tree', ev(pg, '__pc') == 1 and is_open(pg) and press(pg, 'ArrowDown') == 'README.md', [ev(pg, '__pc'), sel(pg)]); key(pg, 'Escape')

    # ---- the code over the whole window: no motion, but a picture ----
    ev(pg, "edFull = true"); key(pg, 'Meta+g', .1); put(pg, 'src/app'); key(pg, 'ArrowDown', 0)
    check('the code over the whole window: at once in its place, no frames', ev(pg, "!oc.raf && oc.draws > 0 && [...oc.T].every(([n, t]) => oc.pos.get(n).y === t.y) && $('ocC').width > 0")); key(pg, 'Escape'); ev(pg, "(edFull = false, kick())")

    # ---- themes: the gold in every dark one, the accent in the light ones; the letters are ink there ----
    key(pg, 'Meta+g', .3)
    for i in range(ev(pg, 'THEMES.length')):
        ev(pg, f"(setTheme({i}), ocFresh(), $('ocIn').focus())"); time.sleep(.25)
        r = ev(pg, "(() => { const L = SC().light, y = q => { const e = document.querySelector(q); if (!e) return null; const c = getComputedStyle(e).color.match(/[\\d.]+/g); return .213 * c[0] + .715 * c[1] + .072 * c[2]; }; return { light: !!L, gold: $('oc').style.getPropertyValue('--ocA') === (L ? L.acc.join() : '236,182,112'), ink: [y('.oc-it.sel .oc-nm'), y('.oc-it.dir:not(.on, .sel) .oc-nm'), y('.oc-it:not(.dir, .sel) .oc-nm')], bg: $('oc').style.background.slice(0, 60) }; })()")
        check(f'theme {i + 1}: the gold or the accent, the letters are read on their ground', r['gold'] and all(v is None or (v < 135 if r['light'] else v > 135) for v in r['ink']), r)
    ev(pg, "setTheme(0)"); ev(pg, 'ocClose(true)')

    # ---- reduced motion ----
    pg.emulate_media(reduced_motion='reduce'); pg.reload(); ready(pg)
    if not ev(pg, "$('pal').hidden"): key(pg, 'Escape')
    key(pg, 'Meta+g', .5); d0 = ev(pg, 'oc.draws'); key(pg, 'ArrowDown', .4); check('reduced motion: one picture a step, no frames', is_open(pg) and ev(pg, 'oc.draws') == d0 + 1 and ev(pg, '!oc.raf'), [d0, ev(pg, 'oc.draws')])
    check('git project: no page errors', not pg.errs, pg.errs); pg.context.close(); stop(srv)

    # ---- not a git folder ----
    srv, pg = start_page(br, project(tree_files())); time.sleep(.6); key(pg, 'Meta+g', .4)
    check('not git: opens, no marks', is_open(pg) and ev(pg, "oc.st.size === 0 && !document.querySelector('.oc-it u')")); put(pg, 'src'); check('not git: the keys work', press(pg, 'ArrowRight', 'ArrowDown') == 'src/app')
    check('not git: no page errors', not pg.errs, pg.errs); pg.context.close(); stop(srv)
done('octo')
