# The tree of folders and files (js/tools/octo.js), Cmd/Ctrl+G, the views «корень» (octo-root.js) and «листы» (octo-sheets.js) and the switch between them: the owner's mockup of 30.12.
# Opening on the open file and without one; every cell of the table of keys (arrows, Enter, Backspace that closes nothing, letters, Esc), clicks, the wheel;
# marks of changed and new files and of the folders over them; no «..» anywhere; the places and sizes are the mockup's numbers (±1 px);
# 300 files in a folder and a path of 10 levels: the chosen one is in the window, names do not cross, the trunk keeps its width;
# the variables of a script, the other windows, the code over the whole window, reduced motion, not a git folder, every light theme.
#   python3 .claude/tests/octo.py        (OCTO_SRC=<folder>: another copy of the sources)
from beacon_test import *
import base64

def tree_files():
    f = {'README.md': '# r\n', 'package.json': '{"scripts": {"a": "go run .", "b": "x"}}\n'}
    for d in ('app', 'server', 'tests'): f[f'src/{d}/index.ts'] = 'export {};\n'
    for n in ('main.ts', 'routes.ts', 'theme.ts'): f[f'src/{n}'] = 'export const x = 1;\n'
    for n in ('Button.tsx', 'Card.tsx', 'deepest.ts'): f[f'src/app/components/ui/{n}'] = 'export {};\n'
    for i in range(300): f[f'huge/h{i:03d}.ts'] = 'x\n'
    f['/'.join(f'l{i}' for i in range(10)) + '/bottom.js'] = 'x\n'
    f['zoo/<b>x&y.md'] = 'x\n'; f['src/tests/component-with-a-very-long-name-indeed.controller.tsx'] = 'x\n'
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
def screen_y(pg, boxes):                                                                  # the mean lightness of boxes [x, y, w, h] of the window, read off a screenshot: what is seen, not what a canvas holds
    b = base64.b64encode(pg.screenshot()).decode(); q = pg.context.browser.new_page()
    try: return q.evaluate("""async ([b, B]) => { const m = new Image(); m.src = 'data:image/png;base64,' + b; await m.decode(); const c = document.createElement('canvas'); c.width = m.width; c.height = m.height; const g = c.getContext('2d'); g.drawImage(m, 0, 0);
      return B.map(r => { const D = g.getImageData(...r).data; let s = 0; for (let i = 0; i < D.length; i += 4) s += .213 * D[i] + .715 * D[i + 1] + .072 * D[i + 2]; return Math.round(s / D.length * 40) / 10; }); }""", [b, boxes])
    finally: q.close()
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
    C = "['.oc-it.ttl span', '.oc-it.dir.on:not(.ttl) span', '.oc-it.dir:not(.on, .sel, .ttl) span'].map(q => getComputedStyle(document.querySelector(q)).color)"
    check('folder letters are white, the open way brighter: no gold, no cream', waits(pg, f"String({C}) === 'rgb(255, 255, 255),rgb(255, 255, 255),rgb(222, 222, 222)'", 'white', 3), ev(pg, C))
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
    check('the folders opened by the letters stay open, as in the mockup: another word, then Esc', (key(pg, 'Escape', .1), ev(pg, "(oc.open = new Set(['']), ocSeek(oc.root), ocShow('now'))"), pg.keyboard.type('h299'), key(pg, 'Escape', .1), pg.keyboard.type('bottom'), rest(pg), key(pg, 'Escape', .1), set(opened(pg)))[-1] >= set(['huge'] + ['/'.join(f'l{i}' for i in range(n + 1)) for n in range(10)]), opened(pg))
    ev(pg, "(oc.open = new Set(['']), ocSeek(oc.by.get('src')), ocShow('now'))"); pg.keyboard.type('deepest'); rest(pg)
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
        NOISE = "(() => { const f = OC_ROOT.trunk, o = {}; OC_ROOT.trunk = (g, y0, last, yb, dy, lv, t, wx) => { if (lv) o[lv] = [40, 41, 97, 230, 1001].map(d => +wx(y0 + d).toFixed(3)).concat(+(y0 + dy).toFixed(3)); }; try { ocPaint(performance.now()); } finally { OC_ROOT.trunk = f; } return o; })()"; n0 = ev(pg, NOISE)
        s0 = ev(pg, 'oc.scr'); pg.mouse.move(700, 400); pg.mouse.wheel(0, 440); waits(pg, f'oc.scr === {s0} + 440', 'the wheel', 3); rest(pg)
        check(f'{w}×{h}: the wheel scrolls, the choice stays', ev(pg, 'oc.scr') == s0 + 440 and sel(pg) == 'huge/h072.ts', [s0, ev(pg, 'oc.scr')])
        n1 = ev(pg, NOISE); check(f'{w}×{h}: the bends of the trunk and its rootlets are the same after the wheel', n0 == n1 and len(n0['1']) == 6, [n0, n1])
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
    for i in ev(pg, "THEMES.map((t, i) => [t[0], i]).filter(t => !/камин/.test(t[0])).map(t => t[1])"):
        ev(pg, f"(setTheme({i}), ocFresh(), $('ocIn').focus())"); time.sleep(.25); waits(pg, "!$('ocLabs').getAnimations({ subtree: true }).length", 'the colours have changed', 10)
        r = ev(pg, "(() => { const L = SC().light, y = q => { const e = document.querySelector(q); if (!e) return null; const c = getComputedStyle(e).color.match(/[\\d.]+/g); return .213 * c[0] + .715 * c[1] + .072 * c[2]; }; return { light: !!L, gold: $('oc').style.getPropertyValue('--ocA') === (L ? L.acc.join() : '236,182,112'), ink: [y('.oc-it.sel .oc-nm'), y('.oc-it.dir:not(.on, .sel) .oc-nm'), y('.oc-it:not(.dir, .sel) .oc-nm')], on: getComputedStyle(document.querySelector('.oc-it.on span')).color === (L ? `rgb(${L.acc.join(', ')})` : 'rgb(255, 255, 255)'), bg: $('oc').style.background.slice(0, 60) }; })()")
        check(f'theme {i + 1}: the gold or the accent, the letters are read on their ground, the open way white or the accent', r['gold'] and r['on'] and all(v is None or (v < 135 if r['light'] else v > 135) for v in r['ink']), r)
    ev(pg, "setTheme(0)"); ev(pg, 'ocClose(true)')

    # ==== «листы» and the switch ====
    VIEW = "[oc.view.id, lsGet('beacon-tree', ''), [...document.querySelectorAll('#ocNav .on')].map(e => e.textContent).join()]"
    nav = lambda v: (pg.click(f'#ocNav [data-v={v}]'), rest(pg))
    both = lambda: ev(pg, '[oc.dir.path, oc.sel.path]')
    go = lambda *ks: (press(pg, *ks), both())[1]
    NP = "OC_SHEETS.pl.size === $('ocPl').children.length ? OC_SHEETS.pl.size : -1"
    key(pg, 'Meta+g', .4); put(pg, 'src/app/components/ui/Card.tsx')
    check('the switch: two views, «корень» is on, no digits', ev(pg, "[...document.querySelectorAll('#ocNav button')].map(e => e.textContent)") == ['корень', 'листы'] and ev(pg, VIEW) == ['root', '', 'корень'], ev(pg, VIEW))
    N = ev(pg, "(() => { const h = $('oc').getBoundingClientRect(), r = $('ocNav').getBoundingClientRect(), b = document.querySelector('#ocNav .on'), s = getComputedStyle(b), t = $('ocSay').getBoundingClientRect(); return [(r.left + r.right) / 2 - h.left - h.width / 2, h.bottom - r.bottom, s.fontSize, s.fontWeight, s.lineHeight, s.borderBottomWidth, s.borderBottomColor, s.padding, b.getBoundingClientRect().height, h.right - t.right, h.bottom - t.bottom]; })()")
    check('the switch stands where the mockup has it, the hint too', abs(N[0]) <= 1 and N[1] == 10 and N[2:8] == ['12.5px', '500', '18px', '2px', 'rgb(236, 182, 112)', '6px 11px'] and N[8] == 32 and N[9:] == [24, 17], N)
    nav('sheets'); check('a click: «листы», the chosen one stays, its folder is on top; the focus is kept, the choice is written', ev(pg, VIEW) == ['sheets', 'sheets', 'листы'] and both() == ['src/app/components/ui', 'src/app/components/ui/Card.tsx'] and ev(pg, "document.activeElement === $('ocIn')") and ev(pg, NP) == 5, [ev(pg, VIEW), both(), ev(pg, NP)])
    ev(pg, "(oc.open = new Set(['']))"); nav('root'); check('back to «корень»: the way to the chosen one is open, no paper is left', sel(pg) == 'src/app/components/ui/Card.tsx' and opened(pg) == ['src', 'src/app', 'src/app/components', 'src/app/components/ui'] and ev(pg, "!$('ocPl').childNodes.length && !OC_SHEETS.pl.size && !!document.querySelector('.oc-it.sel')"), [sel(pg), opened(pg)])
    nav('sheets'); key(pg, '4', .1); check('a digit is a letter here too', ev(pg, "oc.q === '4' && oc.view.id === 'sheets'")); key(pg, 'Escape', .1)
    check('Esc clears the letters first', is_open(pg)); key(pg, 'Escape', .1); check('the second Esc closes: the sheets are freed', not is_open(pg) and ev(pg, "!$('ocPl').childNodes.length && !OC_SHEETS.pl.size && $('ocC').width === 0"))
    pg.reload(); ready(pg)
    if not ev(pg, "$('pal').hidden"): key(pg, 'Escape')
    open_file(pg, 'src/main.ts'); key(pg, 'Meta+g', .4); rest(pg); check('the choice is kept over a reload', ev(pg, VIEW) == ['sheets', 'sheets', 'листы'] and both() == ['src', 'src/main.ts'], [ev(pg, VIEW), both()])
    check('«листы»: no «..»', not ev(pg, "[...document.querySelectorAll('.oc-it')].some(e => e.textContent.trim().startsWith('..'))"))

    pg.set_viewport_size({'width': 1728, 'height': 1000}); time.sleep(.3); put(pg, 'src/app/components'); rest(pg)
    P = ev(pg, "({ W: oc.w, H: oc.h, p: Object.fromEntries([...oc.pos].map(([n, p]) => [n.path, [p.x, p.y, p.o]])), pl: [...OC_SHEETS.pl.values()].map(s => [...s.at, s.h, +s.c.style.zIndex, +s.dark.toFixed(2)]) })")
    X = round(P['W'] / 2 - 440); Y = round(max(190, min(300, P['H'] * .31)))
    want = {'': [X + 162, Y - 74, .75], 'src': [X + 104, Y - 24, .75], 'src/app': [X + 46, Y + 26, 1], 'src/app/components': [X + 62, Y + 82, 1], 'src/app/index.ts': [X + 62 + 740 / 3, Y + 82, 1], 'src/app/new.ts': [X + 62 + 740 / 3, Y + 110, 1]}
    check('names stand by the numbers of the mockup', set(P['p']) == set(want) and all(abs(P['p'][k][i] - v[i]) <= 1 for k, v in want.items() for i in range(3)), P['p'])
    check('three sheets by the numbers of the mockup, those behind darker', [[round(v, 2) for v in s] for s in P['pl']] == [[X + 76, Y - 130, 260, 0, .26], [X + 18, Y - 80, 260, 1, .13], [X - 40, Y - 30, 260, 2, 0]], P['pl'])

    # the keys
    put(pg, 'src/server')
    check('↓ ↑ the next and the one above', [go('ArrowDown'), go('ArrowUp', 'ArrowUp'), go('ArrowUp')] == [['src', 'src/tests'], ['src', 'src/app'], ['src', 'src/app']], both())
    check('← in the first column does not go up; → goes to the next column, not into the folder', [go('ArrowLeft'), go('ArrowRight'), go('ArrowRight')] == [['src', 'src/app'], ['src', 'src/main.ts'], ['src', 'src/main.ts']], both())
    check('← back to the folders', go('ArrowDown', 'ArrowLeft') == ['src', 'src/server'], both()); go('ArrowUp')
    check('Enter: a new sheet on top, its first name', go('Enter') == ['src/app', 'src/app/components'] and ev(pg, NP) == 3, [both(), ev(pg, NP)])
    check('Backspace takes the sheet away, the folder left is chosen', go('Backspace') == ['src', 'src/app'] and ev(pg, NP) == 2, [both(), ev(pg, NP)])
    check('Backspace at the project: nothing', [go('Backspace'), go('Backspace')] == [['', 'src'], ['', 'src']] and ev(pg, NP) == 1 and is_open(pg), both())
    t0 = text(pg); pg.keyboard.type('deepest'); rest(pg); check('letters: the sheet of the file found, the code is untouched', both() == ['src/app/components/ui', 'src/app/components/ui/deepest.ts'] and text(pg) == t0 and ev(pg, NP) == 5, both())
    key(pg, 'Backspace', .1); check('Backspace with letters takes a letter', ev(pg, 'oc.q') == 'deepes' and both()[0] == 'src/app/components/ui'); key(pg, 'Escape', .1)
    a = both(); pg.keyboard.type('zzqq'); key(pg, 'Enter', .2); check('no such name: Enter opens nothing', is_open(pg) and 'ничего не найдено' in ev(pg, "$('ocQ').textContent") and ev(pg, 'cur.path') == 'src/main.ts'); key(pg, 'Escape', .1)

    # clicks
    put(pg, 'src/app/components/ui/Card.tsx'); click(pg, 'src'); check('a click on a level behind: its sheet is on top', both()[0] == 'src' and ev(pg, NP) == 2, both())
    click(pg, 'src/app'); check('a click on a folder goes in', both() == ['src/app', 'src/app/components'], both())
    a = both(); h = ev(pg, "(() => { const r = $('oc').getBoundingClientRect(); return [r.left, r.top]; })()"); pg.mouse.click(h[0] + X + 600, h[1] + Y + 200); time.sleep(.1)
    check('a click on the paper: nothing', is_open(pg) and both() == a); pg.mouse.click(h[0] + X + 300, h[1] + Y + 500); time.sleep(.1); check('a click on the ground round it closes', not is_open(pg))
    key(pg, 'Meta+g', .4); rest(pg); click(pg, 'src/theme.ts'); check('a click on a file opens it', waits(pg, "cur && cur.path === 'src/theme.ts' && !oc.on", 'theme.ts'))
    key(pg, 'Meta+g', .4); go('ArrowUp'); key(pg, 'Enter', .3); check('Enter opens a file', waits(pg, "cur && cur.path === 'src/routes.ts' && !oc.on", 'routes.ts'))
    key(pg, 'Meta+g', .4); check('the open file and the changed one are marked', ev(pg, "document.querySelector('.oc-it.now').ocN.path") == 'src/routes.ts' and waits(pg, "!!document.querySelector('.oc-it.dir u')", 'marks'))

    # a long way, many files, a long name
    CL = """(() => { const h = $('oc').getBoundingClientRect(), B = [...document.querySelectorAll('.oc-it')].filter(e => +e.style.opacity > .05).map(e => [e.ocN.path, e.getBoundingClientRect()]), r = [];
      for (const [p, b] of B) { if (b.left < h.left || b.top < h.top || b.right > h.right || b.bottom > h.bottom) r.push('out ' + p); for (const [q, c] of B) if (p < q && b.left < c.right && c.left < b.right && b.top + 1 < c.bottom && c.top + 1 < b.bottom) r.push(p + ' x ' + q); } return r.slice(0, 4); })()"""
    SEEN = "(() => { const p = oc.pos.get(oc.sel), V = OC_SHEETS; return !!p && p.o > .9 && p.y >= V.Y + 80 && p.y + 22 <= V.Y + 82 + V.Rmax * 28; })()"
    for w, h in ((1440, 900), (1024, 700)):
        pg.set_viewport_size({'width': w, 'height': h}); time.sleep(.3); T = f' {w}×{h}'
        put(pg, '/'.join(f'l{i}' for i in range(10)) + '/bottom.js'); check('«листы», ten folders deep: all the sheets, nothing crosses or leaves the window' + T, ev(pg, NP) == 11 and not ev(pg, CL) and ev(pg, SEEN), [ev(pg, NP), ev(pg, CL)])
        put(pg, 'huge/h299.ts'); check('«листы», 300 files: the last one is seen, names only for the rows of the sheet' + T, ev(pg, SEEN) and not ev(pg, CL) and ev(pg, "document.querySelectorAll('.oc-it').length <= 3 * OC_SHEETS.Rmax + 8"), ev(pg, CL))
        ok = [(press(pg, *['ArrowUp'] * 12), ev(pg, SEEN))[1] for _ in range(4)]; check('«листы»: 48 steps up, the chosen one is always seen' + T, all(ok) and sel(pg) == 'huge/h251.ts', [ok, sel(pg)])
        s0 = ev(pg, 'oc.scr'); pg.mouse.move(w / 2, h / 2); pg.mouse.wheel(0, -300); waits(pg, f'oc.scr === {s0} - 300', 'the wheel', 3); rest(pg); check('«листы»: the wheel scrolls the sheet, the choice stays' + T, ev(pg, 'oc.scr') == s0 - 300 and sel(pg) == 'huge/h251.ts')
    LONG = 'src/tests/component-with-a-very-long-name-indeed.controller.tsx'; put(pg, LONG); r = ev(pg, f"(() => {{ const e = {el(LONG)}; return [e.textContent, e.querySelector('.oc-nm').title, e.getBoundingClientRect().width, OC_SHEETS.col]; }})()")
    check('a long name is cut to its column, the extension is whole, all of it in the title', r[0].endswith('….tsx') and r[1] == LONG.split('/')[-1] and r[2] <= r[3] - 28, r)
    pg.set_viewport_size({'width': 1440, 'height': 900}); time.sleep(.3)
    for n in ('пыль', 'закат', 'штукатурка', 'оригами'):
        ev(pg, f"(setTheme(THEMES.findIndex(t => t[0] === '{n}')), ocFresh(), $('ocIn').focus())"); rest(pg)
        px = ev(pg, "(() => { const s = [...OC_SHEETS.pl.values()].find(s => !s.b), D = s.c.getContext('2d').getImageData(500, 200, 1, 1).data; return [OC_SHEETS.pl.size === $('ocPl').children.length, ...D]; })()")
        check(f'«{n}»: light paper, the trunk and the branches in the colour of the theme', px[0] and min(px[1:4]) > 175 and px[4] == 255 and ev(pg, "[oc.cols.bark, oc.cols.hair, ...oc.cols.trunk].every(c => c === SC().light.acc.join())"), px)
        waits(pg, "[...$('ocPl').children].every(c => c.getAnimations().every(a => a.playState === 'finished'))", 'the sheets have come', 10)
        x, y, w, h = ev(pg, "(() => { const s = [...OC_SHEETS.pl.values()].find(s => !s.b); return [s.at[0] + 40, s.at[1] + 30, OC_SHEETS.w, s.h].map(Math.round); })()")
        top, r1, r2, ground, under = Y = screen_y(pg, [[x + 60, y + h - 40, 120, 20], [x + w + 15, y + 60, 25, 60], [x + w + 72, y, 25, 60], [x - 90, y + h - 60, 40, 40], [x + 100, y + h + 5, 200, 3]])
        check(f'«{n}»: on the screen the sheet is lighter than the ground, a shadow at its edge, those behind darker', top - ground > 2 and ground - under > 12 and top - r1 > 10 and r1 - r2 > 8, Y)
    ev(pg, 'setTheme(0)'); ev(pg, 'ocClose(true)')
    ev(pg, "edFull = true"); key(pg, 'Meta+g', .3); rest(pg); key(pg, 'Enter', 0); check('«листы», the code over the whole window: at once in its place', ev(pg, "[...OC_SHEETS.pl.values()].every(s => s.at[0] === s.to[0] && s.at[1] === s.to[1])")); ev(pg, "(ocClose(true), edFull = false, kick())")
    ev(pg, "lsSet('beacon-tree', 'root')")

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
