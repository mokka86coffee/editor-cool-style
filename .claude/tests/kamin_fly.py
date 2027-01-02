# «камин»: the butterfly and the five buttons (js/kamin/fly.js, css/kamin/fly.css): their places, what a click on each does, how far the wings are open, the names, nothing at rest;
# in the other themes the layer is hidden and the old buttons stand.
#   python3 .claude/tests/kamin_fly.py
import json
from beacon_test import *
COUNT = """(() => { const c = window.__c = { raf: 0, t: 0 }, r = requestAnimationFrame.bind(window); window.requestAnimationFrame = f => r(ms => { c.raf++; f(ms); });
  for (const k of ['setTimeout', 'setInterval']) { const real = window[k].bind(window); window[k] = (f, ms, ...a) => real(typeof f !== 'function' ? f : (...x) => { if (/fly/.test(new Error().stack)) c.t++; return f(...x); }, ms, ...a); }
  localStorage.setItem('beacon-sidepin', '0'); })()"""
ON = lambda n: f"setTheme(THEMES.findIndex(t => t[0] === '{n}'))"
L, D = 'светлая камин', 'тёмная камин'
BOX = lambda s: f"(r => [r.x + r.width / 2, r.y + r.height / 2, r.width].map(v => Math.round(v * 10) / 10))(document.querySelector('{s}').getBoundingClientRect())"
WINGS, PUCKS = ('files', 'git', 'find', 'commit'), ('run', 'agent', 'db', 'set', 'fun')
OPEN = {'files': "!$('oc').hidden", 'git': 'gitOpen', 'find': "!$('peek').hidden && pk.scope === 'proj'", 'commit': "!$('cm').hidden", 'run': 'tm.on', 'fun': "document.documentElement.classList.contains('rp-show')",
        'db': "!$('rq').hidden", 'set': 'kmSt.on'}
near = lambda a, b, d=1: all(abs(x - y) <= d for x, y in zip(a, b))
Q = lambda k: f"+getComputedStyle(document.querySelector('#kmFly [data-k={k}]')).getPropertyValue('--q')"
SCALE = lambda k: f"(m => Math.round((1 - Math.abs(new DOMMatrix(m).a)) * 1000) / 1000)(getComputedStyle(document.querySelector('#kmFly button[data-k={k}] .fl')).transform)"
SEEN = "[...document.querySelectorAll('#kmFly .nm')].filter(e => getComputedStyle(e).opacity > .9).map(e => [e.textContent, Math.round(e.getBoundingClientRect().x), Math.round(e.getBoundingClientRect().y), Math.round(e.getBoundingClientRect().x + e.getBoundingClientRect().width / 2), getComputedStyle(e).fontSize])"
# five points of a wing, the middle of a button: each has to answer itself
HIT = """(() => { const bad = []; for (const b of document.querySelectorAll('#kmFly button')) { const r = b.getBoundingClientRect(), P = b.classList.contains('kw') ? [[.5, .5], [.2, .5], [.8, .5], [.5, .15], [.5, .85]] : [[.5, .5]];
  for (const [x, y] of P) { const e = document.elementFromPoint(r.x + r.width * x, r.y + r.height * y); if (!e || e.closest('button') !== b) bad.push(b.dataset.k + ' ' + x + ' ' + y + ': ' + (e ? e.id || e.className || e.tagName : '-')); } } return bad; })()"""
# the end of every motion of the layer, by the page itself and not by a pause: two frames with nothing running and nothing waiting to start, and what runs by kmSync is done
STILL = """new Promise(r => { let n = 0; const t = performance.now(), f = () => { n = document.getAnimations().some(a => a.effect.target.closest('#kmFly') && (a.pending || a.playState === 'running')) ? 0 : n + 1; n > 2 || performance.now() - t > 20000 ? r(n > 2) : requestAnimationFrame(f); }; requestAnimationFrame(f); })"""
def still(pg): time.sleep(.1); return ev(pg, STILL)
def click(pg, k): still(pg); x, y, _ = ev(pg, BOX(f'#kmFly button[data-k={k}]')); pg.mouse.click(x, y)

d = project({'a.ts': ''.join(f'export function part{i}(a: number) {{\n  return a + {i};\n}}\n' for i in range(60)), 'none.txt': 'plain\n' * 9, 'c.ts': 'const c = 1;\n'}, git=True)
subprocess.run('git push -q -u ../' + os.path.basename(bare_remote(d)) + ' main; git branch -q -u origin/main 2>/dev/null; git fetch -q origin; git branch -q -u origin/main', shell=True, cwd=d)
BIN = build()
with browser() as br:
    srv = start(BIN, d, cwd=REPO); pg = page(br, srv.url, COUNT); ready(pg); open_file(pg, 'a.ts'); ev(pg, 'tm.on && termToggle(false)'); ev(pg, 'sideShut()')
    # ---- the other themes ----
    bad = []
    for i in range(15):
        ev(pg, f'setTheme({i})'); time.sleep(.05)
        if ev(pg, "getComputedStyle($('kmFly')).display !== 'none' || ['gitBtn', 'cmBtn', 'rqBtn', 'sideStar'].some(i => getComputedStyle($(i)).display === 'none') || $('kmFly').childElementCount > 0"): bad.append(i)
    check('the other themes: no butterfly, the old buttons and the star are there', not bad, bad)
    check('the light twins know nothing of it', ev(pg, "(setTheme(11), !/km-?fly|\\.kw|\\.kb/i.test($('lightCss').textContent))"))
    for n in (L, D):
        ev(pg, ON(n)); pg.mouse.move(700, 450); time.sleep(1); still(pg)
        check(f'«{n}»: the disc', near(ev(pg, BOX('#kmPk')), [288, 531, 204.5]), ev(pg, BOX('#kmPk')))
        want = {'run': [85, 733.5, 64.6], 'agent': [161.3, 720, 55.1], 'fun': [230.4, 702.9, 51.3], 'db': [211.7, 786.6, 43.7], 'set': [129.6, 815.4, 72.2]}
        got = {k: ev(pg, BOX(f'#kmFly button[data-k={k}]')) for k in want}; check('the five buttons', all(near(got[k], [*want[k][:2], want[k][2] * .92 + 1]) for k in want), got)
        w = [ev(pg, BOX(f'#kmFly button[data-k={k}]')) for k in WINGS]; check('the wings', near(w[0], [245.7, 507.7, 79.9]) and near(w[1], [330.3, 507.7, 79.9]) and near(w[2], [260.9, 577.1, 49.4]) and near(w[3], [315.1, 577.1, 49.4]), w)
        check('the old buttons and the star are hidden, the layer is not inverted', ev(pg, "['gitBtn', 'cmBtn', 'rqBtn', 'sideStar'].every(i => getComputedStyle($(i)).display === 'none') && getComputedStyle($('kmFly')).filter === 'none'"))
        check('every wing and button answers the mouse itself', ev(pg, HIT) == [], ev(pg, HIT))
        # ---- the rest ----
        r = ev(pg, "new Promise(r => { __c.raf = __c.t = 0; setTimeout(() => r([__c.raf, __c.t, document.getAnimations().filter(a => a.playState === 'running' && a.effect.target.closest('#kmFly')).length]), 2000); })"); check('at rest: no frame, no timer, no animation', r == [0, 0, 0], r)
        n = []
        for hide in ('none', ''): ev(pg, f"($('kmFly').style.display = '{hide}', __c.raf = 0)"); [pg.mouse.move(700 + i * 9, 300 + i * 3) for i in range(20)]; time.sleep(.6); n.append(ev(pg, '__c.raf'))
        check('the mouse over the window starts no frame of its own: as many as without the layer', n[1] <= n[0] + 1, n)
        # ---- how far they are open ----
        check('nothing to send, nothing to commit: git and the commit are shut', ev(pg, SCALE('git')) == .02 and ev(pg, SCALE('commit')) == .02, [ev(pg, SCALE(k)) for k in WINGS])
        check('the files and the search at rest', ev(pg, SCALE('files')) == .125 == ev(pg, SCALE('find')))
        # ---- the names ----
        for k, nm in zip(WINGS, ('файлы', 'git', 'поиск', 'коммит')):
            x, y, _ = ev(pg, BOX(f'#kmFly button[data-k={k}]')); pg.mouse.move(x, y); still(pg); s = ev(pg, SEEN); check(f'«{nm}» over the disc, the wing is open to .235', len(s) == 1 and s[0][0] == nm and abs(s[0][3] - 288) <= 1 and s[0][2] == 392 and s[0][4] == '14px' and ev(pg, SCALE(k)) == .235, [s, ev(pg, SCALE(k))])
        for k, nm in zip(PUCKS, ('терминал', 'агент', 'запросы', 'настройки', 'функции')):
            x, y, _ = ev(pg, BOX(f'#kmFly button[data-k={k}]')); pg.mouse.move(x, y); still(pg); s = ev(pg, SEEN); check(f'«{nm}» at the right of the buttons', len(s) == 1 and s[0][0] == nm and near(s[0][1:3], [240, 806]), s)
        pg.mouse.move(700, 450); still(pg); check('no name without the mouse', ev(pg, SEEN) == [])

    # ---- something to commit and to send: known to the page already ----
    n0 = ev(pg, "document.querySelectorAll('*').length"); ev(pg, "paintBranch({ branch: 'main', flags: '!', ahead: 2 })"); still(pg)
    check('changes and commits not sent: .15 and .19', ev(pg, SCALE('git')) == .15 and ev(pg, SCALE('commit')) == .19, [ev(pg, SCALE(k)) for k in WINGS]); check('no tooltip on the wing', ev(pg, 'kmBtn.git.title') == '', ev(pg, 'kmBtn.git.title'))
    ev(pg, f"(setTheme(0), {ON(L)})"); still(pg); check('a theme that comes later knows it', ev(pg, SCALE('git')) == .15)
    ev(pg, 'readBranch()'); time.sleep(.5)

    # ---- a click on each does what the key does, the caret stays in the code ----
    open(os.path.join(d, 'c.ts'), 'a').write('// changed\n'); wait(pg, "$('cmBtn').classList.contains('has')", 'the change to be seen')
    for k in ('run', 'set', 'fun', 'files', 'find', 'commit', 'git', 'db'):
        ev(pg, 'ta.focus()'); pg.mouse.move(700, 450); click(pg, k); ok = waits(pg, OPEN[k], k, 15); still(pg)
        q = ev(pg, Q(k)); check(f'a click on «{k}» opens it, it is shown open', ok and q == (.3 if k in WINGS else .28), [ok, q])
        ev(pg, f"kmGo('{k}')"); still(pg); check('and the same again shuts it', not ev(pg, OPEN[k]))
    pg.mouse.move(700, 450); ev(pg, 'ta.focus()'); click(pg, 'agent'); time.sleep(.2); check('the agent: only words, the caret stays in the code', ev(pg, "$('tagS').textContent") == 'агента пока нет' and ev(pg, 'document.activeElement === ta') and not ev(pg, "kmBtn.agent.classList.contains('on')"), ev(pg, "$('tagS').textContent"))
    ev(pg, "(window.SIDE0 = SIDE_HOLD, SIDE_HOLD = 300)"); click(pg, 'set'); time.sleep(.9); check('the settings do not fold by themselves: the list of set.js, not the menu', ev(pg, OPEN['set']) and not ev(pg, "document.documentElement.classList.contains('side-open')")); click(pg, 'set'); ev(pg, 'SIDE_HOLD = SIDE0')
    # the functions: a state asked for, not a switch
    ev(pg, "kmGo('fun')"); wait(pg, OPEN['fun'], 'the tree'); ev(pg, 'cmOpen()'); wait(pg, OPEN['commit'], 'the commit'); time.sleep(.3); ev(pg, "kmGo('fun')"); time.sleep(.4); check('the functions from the commit that hid them: the commit goes, they come', ev(pg, OPEN['fun']) and not ev(pg, OPEN['commit'])); ev(pg, "kmGo('fun')")
    open_file(pg, 'none.txt'); ev(pg, "kmGo('fun')"); time.sleep(.3); check('a file without functions: words, and they are not asked for', ev(pg, 'RAIL.mm') == 0 and ev(pg, "$('tagS').textContent") == 'в файле нет функций', ev(pg, "$('tagS').textContent")); open_file(pg, 'a.ts')
    pg.mouse.move(700, 450); time.sleep(.4); ev(pg, "kmGo('set')"); wait(pg, OPEN['set'], 'the menu'); still(pg); pg.mouse.move(*ev(pg, BOX('#kmFly button[data-k=set]'))[:2]); time.sleep(.6)
    check('an open window has no name under the mouse', ev(pg, SEEN) == [] and ev(pg, OPEN['set']), [ev(pg, SEEN), ev(pg, 'document.documentElement.className')]); ev(pg, "kmGo('set')"); wait(pg, "getComputedStyle($('kmSet')).visibility === 'hidden'", 'the settings to fade: till then they lie over the fan')

    # ---- what stood round the ring ----
    ev(pg, 'termToggle(false)'); pg.mouse.move(700, 450); time.sleep(.4)
    r = ev(pg, "[$('tag'), document.querySelector('#kmGa [data-k=coin]'), $('strip')].map(e => e.getBoundingClientRect()).map(r => [r.left, r.top, r.right, r.bottom].map(Math.round))"); check('the state is in the lower right corner, the gauge of the coins over it, the row begins at the edge of the code', r[0][0] > 900 and r[0][1] > 860 and near([r[1][0], r[1][2]], [1205, 1276], 2) and abs(r[2][0] - 512.6) < 2, r)
    r = ev(pg, "[$('rdList').hidden, KN.list.length, ...(r => [r.left, r.top, r.bottom])(document.querySelector('#kmFan .fv').getBoundingClientRect())]"); check('the changed files at the upper left: the fan, not the column', r[0] and r[1] > 0 and r[2] < 200 and r[3] > 0 and r[4] < 346, r)
    x = ev(pg, "(r => [r.x + 20, r.y + r.height / 2])(document.querySelector('#kmFan .fv').getBoundingClientRect())"); pg.mouse.click(*x); check('a click on one opens it', waits(pg, "cur && cur.path === 'c.ts'", 'the file', 5))
    ev(pg, 'setEdH(2)'); time.sleep(.4); check('the code over the whole window: no butterfly', ev(pg, "getComputedStyle($('kmFly')).visibility") == 'hidden'); ev(pg, 'setEdH(0)')

    # ---- a window on the place of the butterfly: the corner and the row, over the windows ----
    open_file(pg, 'a.ts')
    COR = lambda: near(ev(pg, BOX('#kmPk')), [89, 76, 106.1], 1.5)
    AT = {'files': (ev, 'ocToggle()', 'ocClose(true)'), 'find': (ev, "peekOpen('proj')", 'peekClose()'), 'fun': (ev, 'railTreeToggle()', 'railTreeToggle()'), 'commit': (ev, 'cmOpen()', 'cmClose()')}
    for w, h in ((1440, 900), (1200, 900), (1100, 700), (1920, 1080)):
        resize(pg, w, h); pg.mouse.move(w - 300, h - 200); time.sleep(.5); still(pg)
        for k, (_, op, cl) in AT.items():
            ev(pg, f'void {op}'); ok = waits(pg, OPEN[k], k, 15); still(pg); r = ev(pg, HIT); row = [ev(pg, BOX(f'#kmFly button[data-k={b}]')) for b in PUCKS]
            if k == 'commit':                                                  # part 14: under this window the five buttons are hidden, the wings answer
                gone = ev(pg, "[...document.querySelectorAll('#kmFly .kb')].every(b => getComputedStyle(b).visibility === 'hidden')"); r = [x for x in r if x.split()[0] not in PUCKS] + ([] if gone else ['the buttons are seen'])
            check(f'{w} × {h}, «{k}»: the corner, the row, everything answers the mouse', ok and COR() and all(near(b, [55 + 62 * i, h - 62, 41.8], 1.5) for i, b in enumerate(row)) and r == [], [ok, ev(pg, BOX('#kmPk')), row, r])
            ev(pg, f'void {cl}'); still(pg); u = min(h / 900, w / 1300); check('and back', near(ev(pg, BOX('#kmPk')), [w * .2, h * .59, 212 * u * .96 + 1], 1.5) and ev(pg, OPEN[k]) is False, ev(pg, BOX('#kmPk')))
    resize(pg, 1440, 900); pg.mouse.move(700, 450); time.sleep(.5)
    for a, b in (('files', 'commit'), ('commit', 'files'), ('files', 'find'), ('find', 'fun'), ('fun', 'files'), ('files', 'set'), ('set', 'commit'), ('commit', 'git')):
        if not ev(pg, OPEN[a]): click(pg, a); wait(pg, OPEN[a], a, 15)
        click(pg, b); ok = waits(pg, OPEN[b], b, 15); still(pg); check(f'from «{a}» a click on «{b}»: one goes, the other comes', ok and not ev(pg, OPEN[a]))
    ev(pg, 'gitToggle(false)'); time.sleep(.4); ev(pg, "peekOpen('file')"); still(pg); check('the search in the file, at the rim: the butterfly stands, the wing is not open', not COR() and ev(pg, "pk.view === 'km'") and not ev(pg, "kmBtn.find.classList.contains('on')")); click(pg, 'find'); ok = waits(pg, OPEN['find'], 'the window', 5); still(pg); check('the wing makes it the one of the project, in the corner', ok and COR(), [ok, COR()])
    x, y, _ = ev(pg, BOX('#kmFly button[data-k=git]')); pg.mouse.move(x, y); still(pg); s = ev(pg, SEEN); check('the name of a wing under the small disc', len(s) == 1 and s[0][0] == 'git' and near([s[0][3], s[0][2]], [89, 140], 1.5), s)
    x, y, _ = ev(pg, BOX('#kmFly button[data-k=db]')); pg.mouse.move(x, y); still(pg); s = ev(pg, SEEN); check('that of a button under it', len(s) == 1 and s[0][0] == 'запросы' and near([s[0][3], s[0][2]], [179, 871], 1.5), s)
    pg.mouse.move(700, 870); time.sleep(.5); still(pg); r = ev(pg, "new Promise(r => { __c.t = 0; setTimeout(() => r([__c.t, document.getAnimations().filter(a => a.playState === 'running' && a.effect.target.closest('#kmFly')).length]), 1500); })"); check('at rest in the corner', r == [0, 0], r); ev(pg, 'peekClose()')
    ev(pg, 'rqOpen()'); wait(pg, OPEN['db'], 'the requests'); time.sleep(.5); still(pg); check('under the requests the layer is not seen', ev(pg, "getComputedStyle($('kmFly')).visibility") == 'hidden'); ev(pg, 'rqClose()')
    time.sleep(.5); ev(pg, 'railTreeToggle()'); time.sleep(1); r = ev(pg, "(() => { const b = [...document.querySelectorAll('#kmDial button')].map(e => e.querySelector('b').getBoundingClientRect()).filter(r => (e => e && e.closest('#kmDial'))(document.elementFromPoint(r.x + r.width / 2, r.y + r.height / 2))); return [b.length, Math.min(...b.map(r => r.top)), Math.max(...b.map(r => r.bottom)), !!document.querySelector('#rpLayer *')]; })()"); check('the functions between the disc and the row: the dial (kamin_dial.py), nothing of the tree', r[0] > 0 and r[1] > 76 and r[2] <= 900 - 84 and not r[3], r)
    ev(pg, 'setTheme(0)'); time.sleep(.6); r = ev(pg, "[$('railList').getBoundingClientRect().top, document.documentElement.classList.contains('km-cor'), RP.ih]"); check('an old theme with the tree open: from the top of the window again', r == [61, False, 900], r); ev(pg, 'railTreeToggle()'); ev(pg, ON(D)); time.sleep(.4)

    # ---- the code down to the bottom of the window, two places of Cmd+E, the scale goes round the disc ----
    FIELD = "(r => [r.top, r.bottom].map(Math.round))(edBody.getBoundingClientRect())"
    ev(pg, ON(L)); open_file(pg, 'c.ts'); r = [ev(pg, FIELD)]; open_file(pg, 'a.ts'); r.append(ev(pg, FIELD)); check('the field ends 34 over the bottom of the window, in a short file too', r == [[37, 866]] * 2, r)
    for step in (0, 1):
        ev(pg, f"(setTheme(0), edFull && setEdH(0), setEdH({step}))"); old = ev(pg, FIELD); ev(pg, ON(D)); time.sleep(.3); pg.focus('#ta'); r = []
        for _ in range(2): pg.keyboard.press('Meta+e'); time.sleep(.2); r.append([ev(pg, 'edFull'), ev(pg, "$('tagS').textContent"), ev(pg, 'edHi')])
        check(f'Cmd+E: the whole window and back, two places; the step of the other themes ({step}) stays', r == [[True, 'поле кода · всё окно', 2], [False, 'поле кода · до низа окна', step]] and ev(pg, FIELD) == [37, 866], r)
        ev(pg, 'setTheme(0)'); time.sleep(.2); check('and the field there is what it was', ev(pg, FIELD) == old and ev(pg, "localStorage.getItem('beacon-edh')") == str(step), [old, ev(pg, FIELD)]); ev(pg, ON(D))
    pg.focus('#ta'); pg.keyboard.press('Meta+e'); pg.reload(); ready(pg); open_file(pg, 'a.ts'); a = ev(pg, 'edFull'); pg.focus('#ta'); pg.keyboard.press('Meta+e'); time.sleep(.2); check('over the whole window, the page loaded again: the step is not lost', a and ev(pg, 'edHi') == 1, [a, ev(pg, 'edHi')])
    ev(pg, '(setTheme(0), setEdH(0))'); ev(pg, ON(D)); ev(pg, 'tm.on && termToggle(false)'); pg.mouse.move(700, 450); time.sleep(.5)
    AWAY = """(() => { const out = [], f = kmRuG.fillText; kmRuG.fillText = (n, x, y) => { const [cx, cy, R] = kmRim(), Y = cy + (y - 3.8 - cy) * R / (R - 28); out.push([Math.round(Y), x + ru.x0 - (cx - Math.sqrt(1 - ((cy - Y) / R) ** 2) * (R - 28))]); f.call(kmRuG, n, x, y); }; ru.seen = []; kmRuSync(); delete kmRuG.fillText; return out; })()"""
    import math
    def bent(top): r = [v for v in ev(pg, AWAY)]; return r and all(abs(x - top * math.exp(-((y - 531) / (106 * .74)) ** 2)) < 1.2 for y, x in r), [v for v in r if 400 < v[0] < 660]
    DONE = 'ru.bow === kmRuBend() && !ru.raf'
    wait(pg, DONE, 'the scale'); b = bent(32.2); check('the scale goes round the disc: 32,2 at its middle', abs(ev(pg, 'ru.bow') - 32.2) < .2 and b[0], [ev(pg, 'ru.bow'), b[1]])
    ev(pg, 'void ocToggle()'); wait(pg, OPEN['files'], 'files', 15); ok = waits(pg, DONE + ' && ru.bow === 0', 'the scale straight', 20); b = bent(0); check('the disc in the corner: the scale is straight', ok and ev(pg, 'ru.bow') == 0 and b[0], [ev(pg, 'ru.bow'), b[1]])
    ev(pg, 'void ocClose(true)'); ok = waits(pg, DONE + ' && ru.bow > 30', 'the scale bent', 20); check('and back, by frames that stop', ok); n = ev(pg, 'ru.paints'); time.sleep(.6); check('at rest it is not painted', ev(pg, 'ru.paints') == n)
    r = ev(pg, "(edBody.scrollTop = 900, draw(), ['tag', 'strip'].map(i => $(i).getBoundingClientRect()).map(r => [r.left, r.right, r.top]))"); check('the state and the row under the code do not meet', r[1][0] > 500 and r[0][2] > 866, r); ev(pg, '(edBody.scrollTop = 0)')

    # ---- the terminal at the bottom ----
    ev(pg, 'setTheme(0)'); ev(pg, 'termToggle(true)'); term_ready(pg); time.sleep(.5); OLD = "[...['.ed', '#term', '#map', '#strip'].map(s => (r => [r.left, r.top, r.width].map(Math.round).join())(document.querySelector(s).getBoundingClientRect())), tm.v && tm.v.size() ? [tm.v.size().cols, tm.v.size().rows].join() : '', tm.m ? [tm.m.cols, tm.m.rows.length].join() : '']"; old = ev(pg, OLD)
    BOXES = "[edBody, $('term'), $('kmGrip')].map(e => (r => [r.left, r.top, r.right, r.bottom].map(Math.round))(e.getBoundingClientRect()))"
    for n in (L, D):
        ev(pg, ON(n)); time.sleep(.4); r = ev(pg, BOXES); check(f'«{n}»: the code ends at 548, the terminal stands under it from the edge of the code to W − 55', r[0][1:] == [37, 1397, 548] and r[1] == [513, 577, 1385, 845] and r[2] == [513, 548, 1385, 564], r)
        r = ev(pg, "[getComputedStyle($('kmWire')).display, getComputedStyle($('coins')).visibility, getComputedStyle($('term')).borderLeftWidth, pl.on]"); check('the line is there, the coins are not, the plate stays', r == ['block', 'hidden', '0px', True], r)
    FITS = "(g => g && g.cols === tm.m.cols && g.rows === tm.m.rows.length)(tm.v.size())"
    check('the grid of the shell is that of the new place', waits(pg, FITS, 'the grid', 5) and ev(pg, 'tm.m.cols') > 100, ev(pg, '[tm.m.cols, tm.m.rows.length]'))
    ev(pg, "void (window.__re = [0, 0], new MutationObserver(m => { __re[0] += m.length; }).observe($('hl'), { subtree: true, attributes: true }), window.__kb = kmBuild, kmBuild = () => { __re[1]++; __kb(); })")
    rows = ev(pg, 'tm.m.rows.length'); pg.mouse.move(900, 556); pg.mouse.down(); pg.mouse.move(900, 450, steps=8); time.sleep(.3); r = ev(pg, BOXES); check('the line is pulled: the code and the terminal go with it', r[0][3] == 442 and r[1][1] == 471 and ev(pg, "Math.round(new DOMMatrix(getComputedStyle($('kmWire')).transform).f)") == 450, r)
    pg.mouse.move(900, 60, steps=4); time.sleep(.3); a = ev(pg, BOXES)[0][3]; pg.mouse.move(900, 890, steps=4); time.sleep(.3); b = ev(pg, BOXES)[0][3]; check('from 25 to 70 % of the window', [a, b] == [262, 667], [a, b])
    pg.mouse.move(900, 450, steps=4); pg.mouse.up(); check('more rows for the shell after it', waits(pg, FITS, 'the grid', 5) and ev(pg, 'tm.m.rows.length') > rows, ev(pg, 'tm.m.rows.length')); check('the scene is not built anew meanwhile', ev(pg, '__re[1]') == 0); ev(pg, 'kmBuild = __kb')
    check('the height is kept', ev(pg, "localStorage.getItem('beacon-kmth')") == '0.5' and ev(pg, "PREFS.includes('beacon-kmth')"))
    pg.mouse.move(900, 450); pg.mouse.down(); pg.mouse.move(901, 450); ev(pg, "kmGrip.releasePointerCapture(1)"); pg.mouse.move(902, 450); time.sleep(.2); check('the capture of the line is lost: the drag is over', not ev(pg, "kmGrip.classList.contains('on')")); pg.mouse.up()
    ev(pg, 'setEdH(0)'); time.sleep(.3); check('Cmd+E: the whole window, no terminal', ev(pg, "edFull && getComputedStyle($('term')).display === 'none'")); ev(pg, 'setEdH(0)'); time.sleep(.3); check('and back', ev(pg, BOXES)[0][3] == 442)
    ev(pg, 'setTheme(0)'); ok = waits(pg, f"JSON.stringify({OLD}) === {json.dumps(json.dumps(old, separators=(',', ':')))}", 'the old place', 5); check('an old theme after it: every box and the grid of the shell as they were', ok, [old, ev(pg, OLD)]); ev(pg, ON(D))
    ev(pg, "(window.__c = coins, coins = ['BTC', 'ETH'], paintCoins())"); time.sleep(.3); i = ev(pg, 'coinI'); ev(pg, 'setTheme(0)'); ok = waits(pg, f'coinI !== {i}', 'the next coin', 8); check('an old theme with the terminal open: the coins take turns again', ok, [i, ev(pg, 'coinI')]); ev(pg, '(coins = __c, paintCoins())'); ev(pg, ON(D)); time.sleep(.3)
    ev(pg, "(ta.setSelectionRange(starts[100], starts[100]), termToggle(false))"); time.sleep(.2); ev(pg, '(edBody.scrollTop = codeTo(100 * LH - 600), draw())'); ev(pg, 'termToggle(true)'); time.sleep(.3); r = ev(pg, "(100 + .5) * LH - codeTop()"); check('the line of the caret is not left under the terminal', 0 < r < ev(pg, 'edBody.clientHeight') - 55, r)
    ev(pg, 'termToggle(false)'); time.sleep(.3); r = ev(pg, FIELD); check('closed: the code down to the bottom again, no line, no grip', r == [37, 866] and ev(pg, "getComputedStyle($('kmWire')).display === 'none' && getComputedStyle($('kmGrip')).display === 'none'"), r)
    ev(pg, 'termToggle(true)'); pg.reload(); ready(pg); open_file(pg, 'a.ts'); time.sleep(.5); check('the page loaded again: the terminal at the height that was left', ev(pg, 'tm.on') and ev(pg, FIELD) == [37, 442], ev(pg, FIELD)); ev(pg, 'termToggle(false)'); ev(pg, "localStorage.removeItem('beacon-kmth')")

    # ---- the sickles: drawn once, turned by a scroll ----
    TURN = "(m => Math.round(-Math.atan2(m.b, m.a) * 1800 / Math.PI) / 10)(new DOMMatrix(getComputedStyle(%s).transform))"
    for n in (L, D):
        ev(pg, ON(n)); open_file(pg, 'a.ts'); ev(pg, '(edBody.scrollTop = 0, draw())'); time.sleep(.8)
        r = ev(pg, "[document.querySelectorAll('#kmSe canvas').length, getComputedStyle($('kmSe')).opacity, getComputedStyle($('kmSe')).pointerEvents]"); check(f'«{n}»: two sickles, they do not take the mouse', r == [6, '1', 'none'], r)
        ev(pg, "void (window.__sc = 0, window.__cv = kmSeBuild, kmSeBuild = () => { __sc++; __cv(); })")
        W = [ev(pg, TURN % f'se.parts[{k}][{j}]') for k in (0, 1) for j in (0, 1)]; check('the top of the file', W == [0, 0, 0, 0], W)
        ev(pg, '(edBody.scrollTop = 1e6, draw())'); ok = waits(pg, TURN % 'se.parts[1][0]' + ' === 68.4 && ' + TURN % 'se.parts[0][0]' + ' === 73', 'the turn', 15); W = [ev(pg, TURN % f'se.parts[{k}][{j}]') for k in (0, 1) for j in (0, 1)]; check('its end: the window has turned by 76 % of the length, the picture in it stands', ok and W == [73, -73, 68.4, -68.4], W)
        check('nothing is drawn by it', ev(pg, '__sc') == 0); ev(pg, 'kmSeBuild = __cv, 0'); ev(pg, '(edBody.scrollTop = 0, draw())'); time.sleep(.8)
        REST = "new Promise(r => { __c.raf = 0; setTimeout(() => r([__c.raf, document.getAnimations().filter(a => a.playState === 'running' && a.effect.target.closest('#km')).length]), 1500); })"
        for _ in range(6):                                                         # on a busy machine the cuts of the scale are still on their way from the end of the file
            r = ev(pg, REST)
            if r == [0, 0]: break
        check('at rest: no frame, no animation', r == [0, 0], r)
    ev(pg, "peekOpen('proj')"); check('the butterfly in the corner: they fade away', waits(pg, "getComputedStyle($('kmSe')).opacity === '0'", 'the fade', 15)); ev(pg, 'peekClose()'); check('and come back', waits(pg, "getComputedStyle($('kmSe')).opacity === '1'", 'them', 15))
    ev(pg, 'setTheme(0)'); check('an old theme: no canvas is left', ev(pg, "$('kmSe').childElementCount") == 0); ev(pg, ON(D))

    resize(pg, 1100, 700); time.sleep(.6); check('1100 × 700: everything answers the mouse', ev(pg, HIT) == [], ev(pg, HIT)); resize(pg, 800, 700); time.sleep(.4); check('a narrow window: as in the other themes', ev(pg, "getComputedStyle($('kmFly')).display === 'none' && getComputedStyle($('gitBtn')).display !== 'none'"))
    resize(pg, 1440, 900); ev(pg, 'setTheme(0)'); time.sleep(.4); check('an old theme again: no observer is left', ev(pg, 'kmEye === null') and ev(pg, "getComputedStyle($('kmFly')).display") == 'none')
    check('no errors on the page', not pg.errs, pg.errs); stop(srv)
done('kamin_fly')
