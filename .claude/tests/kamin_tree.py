# «камин»: the tree of files «прорезь» (js/kamin/tree.js over tools/octo.js): Cmd+G opens it there and the old one in the other themes; the places of the rows, the keys, the letters in two layouts,
# a deleted file, a new file, the clicks, one picture for an arrow, the scroll by a layer, the sheet that goes aside, a project of thousands of files, nothing at rest.
#   python3 .claude/tests/kamin_tree.py      (TREE_SRC=<folder>: another copy of the sources)
from beacon_test import *
L, D = 'светлая камин', 'тёмная камин'
ON = lambda n: f"setTheme(THEMES.findIndex(t => t[0] === '{n}'))"
CODE = ''.join(f'export function part{i}(a: number) {{\n  return a + {i};\n}}\n' for i in range(60))
FILES = {p: 'x\n' for p in ('.config/build.json', '.config/lint.json', 'assets/a.svg', 'docs/keys.md', 'src/api/notes.ts', 'src/api/request.ts', 'src/lib/date.ts', 'src/ui/button/Button.tsx', 'src/ui/card/card.css', 'src/ui/card/OldCard.tsx',
  'src/ui/card/parts/CardTitle.tsx', 'src/ui/index.ts', 'src/main.tsx', 'src/старый.ts', 'tests/card.test.ts', 'index.html', 'README.md', 'tools/octo.js')}; FILES['src/ui/card/NoteCard.tsx'] = CODE
for i in range(100): FILES[f'many/f{i:03d}.ts'] = 'x\n'
COUNT = "window.__raf = 0; { const f = window.requestAnimationFrame; window.requestAnimationFrame = c => { if (c.name === 'ocFrame') __raf++; return f.call(window, c); }; } localStorage.setItem('beacon-sidepin', '0');"
def rest(pg): waits(pg, '!oc.raf', 'the end of the motion', 10)
NAMES = "[...document.querySelectorAll('#ocLabs .oc-it')].filter(e => +e.style.opacity > .5).sort((a, b) => a.getBoundingClientRect().y - b.getBoundingClientRect().y).map(e => (e.querySelector('b') || e).textContent)"
def el(p): return f"[...document.querySelectorAll('.oc-it')].find(e => e.ocN.path === {p!r})"
def at(pg, p): return ev(pg, f"(r => [r.x, r.y + r.height / 2, r.right])({el(p)}.getBoundingClientRect())")
def sel(pg): return ev(pg, 'oc.sel.path')
def tree(pg): key(pg, 'Meta+g', .1); waits(pg, 'oc.on', 'the tree'); rest(pg)
def wheel(pg, dy): t = ev(pg, 'oc.view.to'); pg.mouse.wheel(0, dy); waits(pg, f'oc.view.to !== {t}', 'the wheel'); rest(pg)
def still(pg): waits(pg, "!document.getAnimations().some(a => a.transitionProperty && a.playState === 'running')", 'the end of the transitions', 10); time.sleep(.05)
def boxes(pg): return ev(pg, "Object.fromEntries(['.ed-body', '#kmHead', '#hl', '#kmDisc', '#kmDot', '#kmRib', '#kmRu', '#kmMap', '#kmPk', '#tabs', '#term', '#kmWire', '#strip'].map(s => [s, (r => r ? [r.x, r.y, r.width, r.height].map(v => +v.toFixed(1)) : [])((document.querySelector(s) || { getBoundingClientRect() {} }).getBoundingClientRect())]))")
def near(b, a, dx): return len(a) == 4 and len(b) == 4 and abs(b[0] - a[0] - dx) <= 1 and all(abs(b[i] - a[i]) <= 1 for i in (1, 2, 3))
SEEN = "Object.fromEntries(['#ed', '.ed-body', '#kmRu', '#term', '#tabs', '#kmSe', '#kmPen', '#kmFire', '#kmRib', '#strip', '#pos'].map(s => [s, +(+getComputedStyle(document.querySelector(s)).opacity).toFixed(2)]))"
FULL = dict.fromkeys(['#ed', '.ed-body', '#kmRu', '#term', '#tabs', '#kmSe', '#kmPen', '#kmFire', '#kmRib', '#strip', '#pos'], 1)
def draws(pg): return ev(pg, 'oc.draws')

BIN = build(os.environ.get('TREE_SRC') or REPO)
with browser() as br:
    d = project(FILES, git=True); open(d + '/src/ui/card/card.css', 'a').write('y\n'); os.remove(d + '/src/ui/card/OldCard.tsx'); open(d + '/src/ui/card/New.tsx', 'w').write('n\n')
    srv = start(BIN, d, home=tempfile.mkdtemp(prefix='home-', dir=TMP)); pg = page(br, srv.url, COUNT); ready(pg); pg.set_viewport_size({'width': 1440, 'height': 900})
    if not ev(pg, "$('pal').hidden"): key(pg, 'Escape')
    open_file(pg, 'NoteCard.tsx'); waits(pg, 'rd.chg.length === 3', 'the radar'); ev(pg, 'tm.on && termToggle(false)')

    # ---- which tree ----
    ev(pg, 'setTheme(0)'); tree(pg); check('another theme: its own view, no deleted file, #ocRoll is no box', ev(pg, "oc.view === OC_ROOT && !oc.all.some(n => n.gone) && getComputedStyle($('ocRoll')).display === 'contents' && !document.querySelector('#kmRoot')")); key(pg, 'Escape')
    ev(pg, ON(L)); time.sleep(.5); tree(pg); check('«камин»: «прорезь»; the kept view is not touched', ev(pg, "oc.view.id === 'slit' && localStorage.getItem('beacon-tree') === null && !!document.querySelector('#kmRoot')"), ev(pg, 'oc.view.id'))
    check('the light twins know nothing of it', ev(pg, "!/kmTree|kmRoot|ocRoll/.test($('lightCss').textContent)"))
    ev(pg, 'setTheme(0)'); waits(pg, '!oc.on', 'closed'); check('another theme under the open tree closes it', not ev(pg, 'oc.on'))
    COL = {L: ['rgb(29, 32, 34)', 'rgb(184, 68, 0)', 'rgb(116, 121, 125)', 'rgb(136, 141, 145)', 'rgb(255, 96, 0)', 'rgb(42, 154, 85)', 'rgb(207, 17, 56)', 'rgb(255, 106, 0)'], D: ['rgb(228, 230, 232)', 'rgb(255, 145, 71)', 'rgb(141, 146, 151)', 'rgb(123, 129, 134)', 'rgb(255, 129, 36)', 'rgb(85, 207, 134)', 'rgb(255, 74, 102)', 'rgb(255, 122, 26)']}
    for n in (L, D):
        ev(pg, ON(n)); time.sleep(.5); tree(pg); pg.mouse.move(1300, 880); time.sleep(.6); C = lambda p, q='b', k='color': ev(pg, f"getComputedStyle({el(p)}.querySelector('{q}')).{k}")
        card = 'src/ui/card/'; got = [C('docs'), C('src'), C(card + 'card.css'), C(card + 'card.css', 's'), C(card + 'card.css', 'u', 'backgroundColor'), C(card + 'New.tsx', 'u', 'backgroundColor'), C(card + 'OldCard.tsx', 'u', 'backgroundColor'), C(card + 'NoteCard.tsx', 'svg path', 'fill')]
        check(f'«{n}»: the colours', got == COL[n], got); check('the fonts', [C('docs', 'b', 'fontSize'), C(card + 'card.css', 'b', 'fontSize'), C(card + 'NoteCard.tsx', 'b', 'fontWeight'), C('docs', 'small', 'fontSize')] == ['14px', '12.5px', '600', '11px'] and 'Avenir' in C('docs', 'b', 'fontFamily'))
        key(pg, 'Meta+g'); check('Cmd+G again closes it', not ev(pg, 'oc.on'))

    tree(pg); time.sleep(1.5); bad = ev(pg, "[...document.querySelectorAll('#kmFly button')].filter(b => { const r = b.getBoundingClientRect(), e = document.elementFromPoint(r.x + r.width / 2, r.y + r.height / 2); return !e || e.closest('button') !== b; }).map(b => b.dataset.k)"); check('the nine wings and buttons answer over the tree', bad == [], bad)
    x, y = ev(pg, "(r => [r.x + r.width / 2, r.y + r.height / 2])(document.querySelector('#kmFly [data-k=files]').getBoundingClientRect())"); pg.mouse.click(x, y); time.sleep(.2); check('the wing of the files closes it', not ev(pg, 'oc.on'))

    tree(pg); time.sleep(.5); check('the column of the changed files is away, its rows stay the same', ev(pg, "getComputedStyle($('rdList')).visibility") == 'hidden' and ev(pg, "(window.kmRow0 = $('rdRows').firstElementChild, !!kmRow0)")); key(pg, 'Meta+g'); time.sleep(.5); check('and is back', ev(pg, "[getComputedStyle($('rdList')).visibility, $('rdRows').firstElementChild === kmRow0]") == ['visible', True], ev(pg, "[getComputedStyle($('rdList')).visibility, $('rdRows').firstElementChild === kmRow0, oc.on, $('rdList').childElementCount]"))

    # ---- the places ----
    tree(pg); R = ev(pg, 'OC_SLIT.rows.map(n => [n.path, n.lv])'); bad = []
    for i, (p, lv) in enumerate(R[:28]):
        x, y, _ = at(pg, p)
        if abs(x - (260 + 52 * lv)) > 1 or abs(y - (104 + 23 * i)) > 1: bad.append([p, x, y])
    check('the rows: the first at 104, 23 px each, 52 px a level', not bad, bad); r = ev(pg, "(r => [r.x, r.y + r.height / 2])($('kmRoot').getBoundingClientRect())"); check('the project: 217, 66', max(abs(r[0] - 217), abs(r[1] - 66)) <= 1, r)
    check('the way to the open file is open, it is chosen', sel(pg) == 'src/ui/card/NoteCard.tsx' and ev(pg, "[...oc.open].sort().join()") == ',src,src/ui,src/ui/card', ev(pg, '[...oc.open]'))

    # ---- the keys; one picture for an arrow ----
    k0 = draws(pg); out = []
    for k in ('ArrowDown', 'ArrowUp', 'ArrowUp', 'Backspace'): key(pg, k, .6); out.append([sel(pg).split('/')[-1], draws(pg) - k0]); k0 = draws(pg)
    check('down, up, up, Backspace: a row each, one picture each', out == [['OldCard.tsx', 1], ['NoteCard.tsx', 1], ['New.tsx', 1], ['card', 1]], out)
    out = []
    for k in ('ArrowRight', 'ArrowLeft', 'ArrowLeft', 'ArrowLeft', 'ArrowRight', 'ArrowRight'): key(pg, k, .05); rest(pg); out.append([sel(pg), ev(pg, "oc.open.has('src/ui/card')")])
    check('→ goes in, ← to the folder, folds it, to the one above; → goes in', out == [['src/ui/card/parts', True], ['src/ui/card', True], ['src/ui/card', False], ['src/ui', False], ['src/ui/button', False], ['src/ui/button', False]], out)
    ev(pg, "(ocSeek(oc.by.get('src/ui/card')), ocShow())"); rest(pg); k0 = draws(pg); key(pg, 'Enter', .6); rest(pg); check('Enter on a folder opens it, with a motion', ev(pg, "oc.open.has('src/ui/card')") and 1 < draws(pg) - k0 < 80, draws(pg) - k0)
    x, y, _ = at(pg, 'src/ui/card'); pg.mouse.click(x + 5, y); rest(pg); a = ev(pg, "oc.open.has('src/ui/card')"); pg.mouse.click(x + 5, y); rest(pg); check('a click on a folder folds it, another opens', [a, ev(pg, "oc.open.has('src/ui/card')")] == [False, True])
    ev(pg, "(ocSeek(oc.by.get('src/ui/card/OldCard.tsx')), ocShow())"); rest(pg); key(pg, 'Enter'); a = [ev(pg, 'oc.on'), sel(pg)]; key(pg, 'ArrowUp'); x, y, _ = at(pg, 'src/ui/card/OldCard.tsx'); pg.mouse.click(x + 5, y); time.sleep(.1)
    check('a deleted file: struck out, chosen by a click, not opened', a == [True, 'src/ui/card/OldCard.tsx'] and ev(pg, 'oc.on') and sel(pg) == a[1] and ev(pg, f"getComputedStyle({el(a[1])}.querySelector('b')).textDecorationLine === 'line-through' && {el(a[1])}.querySelector('u').title === 'удалён'"), a)

    # ---- the letters ----
    o = ev(pg, '[...oc.open].sort().join()'); pg.keyboard.type('ca'); rest(pg); nm = ev(pg, NAMES)
    check('«ca»: the names that have it and the folders over them', sorted(nm) == sorted(['src', 'ui', 'card', 'parts', 'CardTitle.tsx', 'card.css', 'NoteCard.tsx', 'OldCard.tsx', 'tests', 'card.test.ts']), nm)
    check('the letters stand by the project, no folder is opened for them', ev(pg, "$('kmRoot').querySelector('span').textContent") == 'ca' and ev(pg, '[...oc.open].sort().join()') == o and ev(pg, "document.querySelectorAll('#ocLabs em').length") == 6, ev(pg, "document.querySelectorAll('#ocLabs em').length"))
    key(pg, 'ArrowDown'); check('an arrow keeps the letters', ev(pg, 'oc.q') == 'ca'); pg.keyboard.type('zz'); rest(pg); check('nothing found: no rows, it is said, Enter does nothing', ev(pg, NAMES) == [] and 'ничего не найдено' in ev(pg, "$('kmRoot').textContent")); key(pg, 'Enter'); check('still open', ev(pg, 'oc.on'))
    key(pg, 'Escape'); rest(pg); check('Esc wipes the letters', ev(pg, "oc.on && !oc.q"))
    for q, p in (('щсещюоы', 'tools/octo.js'), ('старый', 'src/старый.ts'), ('apinotes', 'src/api/notes.ts')):
        o = ev(pg, 'oc.open.size'); pg.keyboard.type(q); rest(pg); check(f'«{q}»: {p}', sel(pg) == p and p.split('/')[-1] in ev(pg, NAMES) and ev(pg, 'oc.open.size') == o, [sel(pg), ev(pg, NAMES)]); key(pg, 'Escape'); rest(pg)
    ev(pg, "oc.open.delete('src/ui/button')"); pg.keyboard.type('button'); ev(pg, "(oc.sel = oc.by.get('src/ui/button'), ocShow())"); rest(pg); key(pg, 'Enter'); rest(pg); check('a folder found: the letters go, the tree opens to it, it is not turned over', ev(pg, "!oc.q && oc.sel.path === 'src/ui/button' && oc.open.has('src/ui') && !oc.open.has('src/ui/button')"))

    # ---- the clicks ----
    ev(pg, "(ocSeek(oc.by.get('src/ui/card/NoteCard.tsx')), ocShow())"); rest(pg); x, y, r = at(pg, 'docs'); hit = lambda a, b: ev(pg, f"(e => e && e.ocN ? e.ocN.path : '')((document.elementFromPoint({a}, {b}) || document.body).closest('.oc-it'))")
    check('a row is from its name to 9 px after its end', [hit(x - 4, y), hit(x + 2, y), hit(r - 2, y), hit(r + 4, y)] == ['', 'docs', 'docs', ''])
    pg.mouse.move(x + 3, y); pg.mouse.move(r + 10, y, steps=8); check('the plus is seen on the way to it', ev(pg, f"getComputedStyle({el('docs')}.querySelector('.oc-add')).visibility") == 'visible'); pg.mouse.click(r + 10, y); pg.keyboard.type('made.md'); key(pg, 'Enter')
    check('the plus makes a file and opens it', waits(pg, "cur && cur.path === 'docs/made.md' && !oc.on", 'the new file') and os.path.exists(d + '/docs/made.md'))
    tree(pg); ev(pg, "(ocSeek(oc.by.get('src/main.tsx')), ocShow())"); rest(pg); x, y, _ = at(pg, 'src/main.tsx'); pg.mouse.click(x + 5, y); check('a click on a file opens it and closes the tree', waits(pg, "!oc.on && cur.path === 'src/main.tsx'", 'the file'))
    tree(pg); check('the open folders are remembered', ev(pg, "oc.open.has('src/ui/card')")); pg.mouse.click(1000, 300); time.sleep(.1); check('a click on the pale code closes it', not ev(pg, 'oc.on'))
    check('closed: no name, no canvas, no project', ev(pg, "!$('ocLabs').childNodes.length && !$('ocC').width && !document.querySelector('#kmRoot') && !oc.raf"))

    # ---- at rest ----
    tree(pg); pg.mouse.move(1300, 500); time.sleep(1.2); r = ev(pg, "new Promise(r => { __raf = 0; const d = oc.draws; setTimeout(() => r([__raf, oc.draws - d, document.getAnimations().filter(a => a.playState === 'running' && a.effect.target.closest('#oc')).length, getComputedStyle($('ocRoll')).willChange]), 2000); })"); check('open and at rest: no frame, no picture, no animation, no layer', r == [0, 0, 0, 'auto'], r)
    k0 = draws(pg); x, y, _ = at(pg, 'docs'); pg.mouse.move(x + 5, y); pg.mouse.move(x + 5, y + 46, steps=5); time.sleep(.4); check('the mouse over the rows draws nothing', draws(pg) == k0)

    # ---- the sheet goes aside: the code, the discs, the scale, the strand; nothing is drawn again ----
    ev(pg, ON(L)); open_file(pg, 'NoteCard.tsx'); pg.mouse.move(1300, 500); ev(pg, "(window.__n = { draw: 0, build: 0, grid: 0, map: 0 }, drawAfter.push(() => __n.draw++), (f => { kmBuild = () => { __n.build++; f(); }; })(kmBuild), (f => { tmRefit = (...a) => { __n.grid++; return f(...a); }; })(tmRefit), (f => { kmMapBuild = () => { __n.map++; f(); }; })(kmMapBuild))"); still(pg)
    a = boxes(pg); n0 = ev(pg, '({ ...__n })'); key(pg, 'Meta+g', 0); mid = ev(pg, "new Promise(r => requestAnimationFrame(() => r([getComputedStyle($('kmMap')).visibility, getComputedStyle($('dgDot') || $('kmMap')).visibility])))"); still(pg); b = boxes(pg); o = ev(pg, SEEN); rest(pg)
    check('the sheet stands 432 to the right: the code, the heading, the disc, the scale', all(near(b[k], a[k], 432) for k in ('.ed-body', '#kmHead', '#hl', '#kmDisc', '#kmRu')), [a, b]); check('the small disc stands, the field keeps its size', near(b['#kmDot'], a['#kmDot'], 0) and b['#kmDot'][2] < 400, b['#kmDot'])
    check('the line of the state stands: no words of the tree under it', ev(pg, "getComputedStyle($('tag')).bottom === '12px' && getComputedStyle($('ocSay')).display === 'none'")); check('the butterfly is in the corner', ev(pg, "(r => Math.abs(r.x + r.width / 2 - 89) < 1.5 && Math.abs(r.y + r.height / 2 - 76) < 1.5)($('kmPk').getBoundingClientRect())"))
    check('the code is pale (.38), the scale .5, the field itself is not', [o['.ed-body'], o['#kmRu'], o['#ed']] == [.38, .5, 1], o); check('the tabs, the sickles, the strand, the rib and the row under the code are gone', [o[k] for k in ('#tabs', '#kmSe', '#kmPen', '#kmFire', '#kmRib', '#strip', '#pos')] == [0] * 7, o)
    check('the plate and the ring of the errors go in the first frame', mid == ['hidden', 'hidden'], mid); r = ev(pg, "new Promise(r => { const d = { ...__n }; __raf = 0; setTimeout(() => r([__n.draw - d.draw, __raf, document.getAnimations().filter(a => a.playState === 'running' && !a.effect.target.closest('#tag, #strip')).length]), 1500); })"); check('the tree open: nothing runs', r == [0, 0, 0], r)
    key(pg, 'Meta+g', 0); first = ev(pg, "new Promise(r => requestAnimationFrame(() => r([$('oc').hidden, getComputedStyle($('kmMap')).visibility])))"); still(pg); c = boxes(pg); check('closed: the tree is away at once, all stands where it stood', first == [True, 'visible'] and c == a and ev(pg, SEEN) == FULL, [first, {k: [a[k], c[k]] for k in a if a[k] != c[k]}, ev(pg, SEEN)])
    n1 = ev(pg, '({ ...__n })'); check('no draw(), no kmBuild, no new grid for the opening and the closing', n1 == n0, [n0, n1])
    tree(pg); still(pg); ev(pg, 'draw()'); check('a draw() under the open tree leaves the scale in its place', near(boxes(pg)['#kmRu'], a['#kmRu'], 432)); fx0 = ev(pg, "(fx.geo = { bx: 1 }, 0)"); key(pg, 'Meta+g'); still(pg); check('the sparks measure the code anew when it has come back', ev(pg, 'fx.geo') is None)
    ev(pg, "edBody.scrollTop = 20 * LH"); time.sleep(.4); check('the pinned header is there', ev(pg, '!stick.hidden')); q = ev(pg, "stick.getBoundingClientRect().x"); tree(pg); still(pg); check('it is pale too and goes along', ev(pg, "[+getComputedStyle(stick).opacity, Math.round(stick.getBoundingClientRect().x)]") == [.38, round(q + 432)]); key(pg, 'Meta+g'); ev(pg, 'edBody.scrollTop = 0'); still(pg)
    for w, h, S in ((1920, 1080, 576), (1100, 700, 280), (900, 700, 150)):
        pg.set_viewport_size({'width': 1440, 'height': 900}); time.sleep(.3); tree(pg); pg.set_viewport_size({'width': w, 'height': h}); time.sleep(.4); still(pg); b = boxes(pg); key(pg, 'Meta+g'); still(pg); c = boxes(pg); check(f'another size under the open tree, {w}×{h}: {S}', near(b['.ed-body'], c['.ed-body'], S) and near(b['#kmDisc'], c['#kmDisc'], S) and near(b['#kmRu'], c['#kmRu'], S), [b['.ed-body'], c['.ed-body']])
        ev(pg, 'kmBuild()'); still(pg); check('closed, it is as a fresh one', boxes(pg) == c)
    pg.set_viewport_size({'width': 860, 'height': 700}); time.sleep(.4); still(pg); a = boxes(pg); tree(pg); still(pg); check('a narrow window: the tree lies over, the code stands', boxes(pg)['.ed-body'] == a['.ed-body']); key(pg, 'Meta+g'); pg.set_viewport_size({'width': 1440, 'height': 900}); time.sleep(.4); still(pg)

    # ---- the joints: the terminal, the code over the window, the themes, the other windows ----
    a0 = boxes(pg); ev(pg, 'termToggle(true)'); waits(pg, 'tm.on', 'the terminal'); time.sleep(.8); still(pg); a = boxes(pg); ev(pg, 'ta.focus()'); n0 = ev(pg, '({ ...__n })'); tree(pg); still(pg); b = boxes(pg); o = ev(pg, SEEN)
    check('the terminal goes with the sheet, pale, its line too', near(b['#term'], a['#term'], 432) and near(b['#kmWire'], a['#kmWire'], 432) and o['#term'] == .38 and ev(pg, "getComputedStyle($('kmGrip')).display") == 'none', [a['#term'], b['#term'], o]); key(pg, 'Meta+g'); still(pg)
    check('and comes back, its grid is the same', boxes(pg) == a and ev(pg, '__n.grid') == n0['grid'] and ev(pg, "getComputedStyle($('kmGrip')).display") == 'block'); ev(pg, 'termToggle(false)'); time.sleep(.6); still(pg); check('without the terminal all is as before', boxes(pg) == a0, [a0, boxes(pg)])
    tree(pg); still(pg); key(pg, 'Meta+e'); time.sleep(.4); still(pg); check('Cmd+E under the open tree: the code over the window, not aside', ev(pg, "!oc.on || getComputedStyle(edBody).translate === 'none'") and ev(pg, 'edFull')); ev(pg, 'oc.on && ocClose(true)'); key(pg, 'Meta+e'); time.sleep(.4); still(pg); check('and back: all in its place', not ev(pg, 'edFull') and boxes(pg) == a0, [ev(pg, 'edFull'), {k: [v, boxes(pg)[k]] for k, v in a0.items()}])
    tree(pg); ev(pg, ON(D)); time.sleep(.3); still(pg); check('dark for light under the open tree: open, the sheet aside', ev(pg, 'oc.on') and near(boxes(pg)['.ed-body'], a0['.ed-body'], 432) and near(boxes(pg)['#kmDisc'], a0['#kmDisc'], 432)); ev(pg, 'setTheme(0)'); time.sleep(.3); still(pg); check('another theme closes it, its field is not aside', ev(pg, "!oc.on && getComputedStyle(edBody).translate === 'none' && +getComputedStyle($('ed')).opacity === 1"))
    ev(pg, ON(L)); time.sleep(.5); still(pg); check('back in «камин»: all in its place', boxes(pg) == a0, {k: [v, boxes(pg)[k]] for k, v in a0.items()})
    OPEN = {'find': "!$('peek').hidden", 'commit': "!$('cm').hidden", 'fun': 'RP.shown', 'set': "document.documentElement.classList.contains('side-open')", 'db': "!$('rq').hidden", 'git': 'gitOpen', 'run': 'tm.on'}
    for k, is_ in OPEN.items():
        tree(pg); still(pg); x, y = ev(pg, f"(r => [r.x + r.width / 2, r.y + r.height / 2])(document.querySelector('#kmFly [data-k={k}]').getBoundingClientRect())"); pg.mouse.click(x, y); ok = waits(pg, f"!oc.on && {is_}", k, 6); time.sleep(.3); still(pg); b = boxes(pg); pale = ev(pg, "+getComputedStyle($('tabs')).opacity"); check(f'«{k}» over the open tree: the tree goes, the sheet is back, the window is open', ok and b['#kmDisc'] == a0['#kmDisc'] and b['#kmRu'][0] == a0['#kmRu'][0] and pale == 1, [ok, b['#kmDisc'], pale])
        ev(pg, f"KMF['{k}'][0]() && KMF['{k}'][2]()"); pg.mouse.move(1300, 880); time.sleep(.5); still(pg)
    check('after them all: all in its place', boxes(pg) == a0, {k: [v, boxes(pg)[k]] for k, v in a0.items() if v != boxes(pg)[k]})
    for k, go in (('fun', "kmGo('fun')"), ('set', "kmGo('set')")):
        ev(pg, go); waits(pg, OPEN[k], k); time.sleep(.3); tree(pg); still(pg); check(f'Cmd+G over «{k}»: nothing of it lies on the tree', not ev(pg, OPEN[k]) and ev(pg, "[...document.querySelectorAll('#side > :not(#tabs)')].every(e => +getComputedStyle(e).opacity === 0 || getComputedStyle(e).display === 'none')")); key(pg, 'Meta+g'); ev(pg, f"KMF['{k}'][0]() && KMF['{k}'][2]()"); time.sleep(.4); still(pg)
    tree(pg)

    # ---- a long tree ----
    ev(pg, "(ocSeek(oc.by.get('many/f050.ts')), ocShow())"); rest(pg); n = ev(pg, "document.querySelectorAll('#ocLabs .oc-it').length"); y = at(pg, 'many/f050.ts')[1]; check('a folder of a hundred files: names for what is seen, the chosen in the window', n <= 50 and 104 <= y <= 766, [n, y])
    ev(pg, "(() => { window.kids = 0; new MutationObserver(l => { for (const m of l) kids += m.addedNodes.length + m.removedNodes.length; }).observe($('ocLabs'), { childList: true }); })()")
    pg.mouse.move(300, 500); ev(pg, 'ocShow()'); s = ev(pg, '[oc.draws, oc.view.y, kids]'); wheel(pg, 60); e = ev(pg, '[oc.draws, oc.view.y, kids]'); check('the wheel inside the spare: the layer moves, no picture, no name made', e[0] == s[0] and abs(e[1] - s[1]) == 60 and e[2] == s[2], [s, e])
    out = []
    for _ in range(8): a = draws(pg); wheel(pg, 100); out.append(draws(pg) - a)
    check('a turn of the wheel: 0 or 1 picture', max(out) <= 1 and sum(out) >= 2, out); bad = []
    for k in ['ArrowDown'] * 45 + ['ArrowUp'] * 70:
        pg.keyboard.press(k)
        rest(pg); y = at(pg, sel(pg))[1]; (100 <= y <= 768) or bad.append([sel(pg), y])
    check('the chosen row is always in the window', not bad, bad[:5]); a = draws(pg); [pg.keyboard.press('ArrowDown') for _ in range(40)]; rest(pg); check('forty arrows: a picture each, and the ends of the spare', 40 <= draws(pg) - a <= 52, draws(pg) - a)
    ev(pg, "(OC_SLIT.to = OC_SLIT.max, OC_SLIT.more(performance.now()))"); rest(pg); y = at(pg, ev(pg, 'OC_SLIT.rows.at(-1).path'))[1]; check('the end: the last row over the buttons', 700 <= y <= 766, y)
    c = ev(pg, 'edBody.scrollTop'); s = ev(pg, 'oc.view.to'); ev(pg, "$('oc').dispatchEvent(new WheelEvent('wheel', { deltaY: 40, clientX: 1200, bubbles: true }))"); check('the wheel over the code does not turn the tree', ev(pg, 'oc.view.to') == s); key(pg, 'Escape')
    for w, x0 in ((1100, 196), (1099, 168)): pg.set_viewport_size({'width': w, 'height': 700}); time.sleep(.3); tree(pg); check(f'{w} wide: the trunk at {x0}', ev(pg, 'OC_SLIT.bx') == x0 and abs(ev(pg, "$('kmRoot').getBoundingClientRect().x") - x0 - 21) <= 1); key(pg, 'Escape')
    pg.set_viewport_size({'width': 1440, 'height': 900}); check('no page errors', not pg.errs, pg.errs); pg.context.close(); stop(srv)

    # ---- thousands of files ----
    f = {'src/main.ts': CODE}
    for a in range(8):
        for b in range(10):
            for c in range(50): f[f'big/d{a}/e{b}/file{c:02d}.ts'] = 'x\n'
    f.update({f'flat/one{i:03d}.ts': 'x\n' for i in range(100)}); d = project(f, git=True); srv = start(BIN, d, home=tempfile.mkdtemp(prefix='home-', dir=TMP)); pg = page(br, srv.url, COUNT); ready(pg); pg.set_viewport_size({'width': 1440, 'height': 900})
    open_file(pg, 'src/main.ts'); ev(pg, ON(L)); time.sleep(1); MED = "(f => { const t = []; for (let i = 0; i < 30; i++) { const a = performance.now(); f(i); t.push(performance.now() - a); } return +t.sort((a, b) => a - b)[15].toFixed(2); })"
    t = ev(pg, "(() => { const a = performance.now(); ocOpen(); return +(performance.now() - a).toFixed(1); })()"); waits(pg, 'oc.all.length > 4000', 'the list', 20); rest(pg); ev(pg, "(oc.open.add('flat'), ocSeek(oc.by.get('flat')), ocShow())"); rest(pg)
    print(f'  4100 files: the opening {t} ms, the index', ev(pg, MED + "(() => { oc.list = []; ocIndex(); })"), 'ms, a folder of 100 files', ev(pg, MED + "(i => { i % 2 ? oc.open.add('flat') : oc.open.delete('flat'); ocShow('now'); })"), 'ms, an arrow', ev(pg, MED + "(i => ocStep(0, i % 2 ? 1 : -1))"), 'ms')
    ev(pg, "(() => { for (const n of oc.all) if (n.dir) oc.open.add(n.path); ocSeek(oc.by.get('big/d4/e5/file20.ts')); ocShow('now'); })()"); rest(pg); n = ev(pg, "[OC_SLIT.rows.length, document.querySelectorAll('#ocLabs .oc-it').length]"); check('all open: names only for what is seen', n[0] > 4100 and n[1] <= 50, n)
    print('  all open: an arrow', ev(pg, MED + "(i => ocStep(0, i % 2 ? 1 : -1))"), 'ms, a letter', ev(pg, MED + "(i => ocLetters(i % 2 ? 'file2' : 'e5'))"), 'ms'); rest(pg); key(pg, 'Escape'); rest(pg)
    ev(pg, "(() => { window.R0 = OC_SLIT.rows; })()"); key(pg, 'ArrowDown'); check('an arrow does not build the list again', ev(pg, 'OC_SLIT.rows === R0')); check('no page errors, big', not pg.errs, pg.errs); pg.context.close(); stop(srv)
done('kamin_tree')
