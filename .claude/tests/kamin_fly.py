# «камин»: the butterfly and the five buttons (js/kamin/fly.js, css/kamin/fly.css): their places, what a click on each does, how far the wings are open, the names, nothing at rest;
# in the other themes the layer is hidden and the old buttons stand.
#   python3 .claude/tests/kamin_fly.py
from beacon_test import *
COUNT = """(() => { const c = window.__c = { raf: 0, t: 0 }, r = requestAnimationFrame.bind(window); window.requestAnimationFrame = f => r(ms => { c.raf++; f(ms); });
  for (const k of ['setTimeout', 'setInterval']) { const real = window[k].bind(window); window[k] = (f, ms, ...a) => real(typeof f !== 'function' ? f : (...x) => { if (/fly/.test(new Error().stack)) c.t++; return f(...x); }, ms, ...a); }
  localStorage.setItem('beacon-sidepin', '0'); })()"""
ON = lambda n: f"setTheme(THEMES.findIndex(t => t[0] === '{n}'))"
L, D = 'светлая камин', 'тёмная камин'
BOX = lambda s: f"(r => [r.x + r.width / 2, r.y + r.height / 2, r.width].map(v => Math.round(v * 10) / 10))(document.querySelector('{s}').getBoundingClientRect())"
WINGS, PUCKS = ('files', 'git', 'find', 'commit'), ('run', 'agent', 'db', 'set', 'fun')
OPEN = {'files': "!$('oc').hidden", 'git': 'gitOpen', 'find': "!$('peek').hidden && pk.scope === 'proj'", 'commit': "!$('cm').hidden", 'run': 'tm.on', 'fun': "document.documentElement.classList.contains('rp-show')",
        'db': "!$('rq').hidden", 'set': "document.documentElement.classList.contains('side-open')"}
near = lambda a, b, d=1: all(abs(x - y) <= d for x, y in zip(a, b))
Q = lambda k: f"+getComputedStyle(document.querySelector('#kmFly [data-k={k}]')).getPropertyValue('--q')"
SCALE = lambda k: f"(m => Math.round((1 - Math.abs(new DOMMatrix(m).a)) * 1000) / 1000)(getComputedStyle(document.querySelector('#kmFly button[data-k={k}] .fl')).transform)"
SEEN = "[...document.querySelectorAll('#kmFly .nm')].filter(e => getComputedStyle(e).opacity > .9).map(e => [e.textContent, Math.round(e.getBoundingClientRect().x), Math.round(e.getBoundingClientRect().y), Math.round(e.getBoundingClientRect().x + e.getBoundingClientRect().width / 2), getComputedStyle(e).fontSize])"
# five points of a wing, the middle of a button: each has to answer itself
HIT = """(() => { const bad = []; for (const b of document.querySelectorAll('#kmFly button')) { const r = b.getBoundingClientRect(), P = b.classList.contains('kw') ? [[.5, .5], [.2, .5], [.8, .5], [.5, .15], [.5, .85]] : [[.5, .5]];
  for (const [x, y] of P) { const e = document.elementFromPoint(r.x + r.width * x, r.y + r.height * y); if (!e || e.closest('button') !== b) bad.push(b.dataset.k + ' ' + x + ' ' + y + ': ' + (e ? e.id || e.className || e.tagName : '-')); } } return bad; })()"""
def click(pg, k):
    x, y, _ = ev(pg, BOX(f'#kmFly button[data-k={k}]')); pg.mouse.click(x, y)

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
        ev(pg, ON(n)); pg.mouse.move(700, 450); time.sleep(1.6)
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
            x, y, _ = ev(pg, BOX(f'#kmFly button[data-k={k}]')); pg.mouse.move(x, y); time.sleep(.95); s = ev(pg, SEEN); check(f'«{nm}» over the disc, the wing is open to .235', len(s) == 1 and s[0][0] == nm and abs(s[0][3] - 288) <= 1 and s[0][2] == 392 and s[0][4] == '14px' and ev(pg, SCALE(k)) == .235, [s, ev(pg, SCALE(k))])
        for k, nm in zip(PUCKS, ('терминал', 'агент', 'запросы', 'настройки', 'функции')):
            x, y, _ = ev(pg, BOX(f'#kmFly button[data-k={k}]')); pg.mouse.move(x, y); time.sleep(.8); s = ev(pg, SEEN); check(f'«{nm}» at the right of the buttons', len(s) == 1 and s[0][0] == nm and near(s[0][1:3], [240, 806]), s)
        pg.mouse.move(700, 450); time.sleep(.5); check('no name without the mouse', ev(pg, SEEN) == [])

    # ---- something to commit and to send: known to the page already ----
    n0 = ev(pg, "document.querySelectorAll('*').length"); ev(pg, "paintBranch({ branch: 'main', flags: '!', ahead: 2 })"); time.sleep(1.5)
    check('changes and commits not sent: .15 and .19', ev(pg, SCALE('git')) == .15 and ev(pg, SCALE('commit')) == .19, [ev(pg, SCALE(k)) for k in WINGS]); check('the branch is in the title of the wing', 'main' in ev(pg, 'kmBtn.git.title') and '⇡2' in ev(pg, 'kmBtn.git.title'), ev(pg, 'kmBtn.git.title'))
    ev(pg, f"(setTheme(0), {ON(L)})"); time.sleep(.9); check('a theme that comes later knows it', ev(pg, SCALE('git')) == .15)
    ev(pg, 'readBranch()'); time.sleep(.5)

    # ---- a click on each does what the key does, the caret stays in the code ----
    open(os.path.join(d, 'c.ts'), 'a').write('// changed\n'); wait(pg, "$('cmBtn').classList.contains('has')", 'the change to be seen')
    for k in ('run', 'set', 'fun', 'files', 'find', 'commit', 'git', 'db'):
        ev(pg, 'ta.focus()'); pg.mouse.move(700, 450); click(pg, k); ok = waits(pg, OPEN[k], k, 6); time.sleep(.9)
        q = ev(pg, Q(k)); check(f'a click on «{k}» opens it, it is shown open', ok and q == (.3 if k in WINGS else .28), [ok, q])
        ev(pg, f"kmGo('{k}')"); time.sleep(.5); check('and the same again shuts it', not ev(pg, OPEN[k]))
    pg.mouse.move(700, 450); ev(pg, 'ta.focus()'); click(pg, 'agent'); time.sleep(.2); check('the agent: only words, the caret stays in the code', ev(pg, "$('tagS').textContent") == 'агента пока нет' and ev(pg, 'document.activeElement === ta') and not ev(pg, "kmBtn.agent.classList.contains('on')"), ev(pg, "$('tagS').textContent"))
    ev(pg, "(window.SIDE0 = SIDE_HOLD, SIDE_HOLD = 300)"); click(pg, 'set'); time.sleep(.9); check('the settings fold by themselves, though the mouse has not been in them', not ev(pg, OPEN['set'])); ev(pg, 'SIDE_HOLD = SIDE0')
    # the functions: a state asked for, not a switch
    ev(pg, "kmGo('fun')"); wait(pg, OPEN['fun'], 'the tree'); ev(pg, 'cmOpen()'); wait(pg, OPEN['commit'], 'the commit'); time.sleep(.3); ev(pg, "kmGo('fun')"); time.sleep(.4); check('the functions from the commit that hid them: the commit goes, they come', ev(pg, OPEN['fun']) and not ev(pg, OPEN['commit'])); ev(pg, "kmGo('fun')")
    open_file(pg, 'none.txt'); ev(pg, "kmGo('fun')"); time.sleep(.3); check('a file without functions: words, and they are not asked for', ev(pg, 'RAIL.mm') == 0 and ev(pg, "$('tagS').textContent") == 'в файле нет функций', ev(pg, "$('tagS').textContent")); open_file(pg, 'a.ts')
    check('an open window has no name under the mouse', ev(pg, "kmGo('set')") is None and (pg.mouse.move(*ev(pg, BOX('#kmFly button[data-k=set]'))[:2]), time.sleep(.5), ev(pg, SEEN))[2] == [], ev(pg, SEEN)); ev(pg, "kmGo('set')")

    # ---- what stood round the ring ----
    ev(pg, 'termToggle(false)'); pg.mouse.move(700, 450); time.sleep(.4)
    r = ev(pg, "['tag', 'coins', 'strip'].map(i => $(i).getBoundingClientRect()).map(r => [r.left, r.top, r.right, r.bottom].map(Math.round))"); check('the state is in the lower right corner, the coins over it, the row begins at the edge of the code', r[0][0] > 900 and r[0][1] > 860 and near([r[1][0], r[1][2]], [1123, 1385], 2) and abs(r[2][0] - 512.6) < 2, r)
    r = ev(pg, "(r => [r.left, r.top, r.bottom])($('rdList').getBoundingClientRect())"); check('the changed files at the upper left', r[0] == 34 and r[1] == 100 and r[2] <= 346, r)
    x = ev(pg, "(r => [r.x + 20, r.y + r.height / 2])(document.querySelector('.rd-row').getBoundingClientRect())"); pg.mouse.click(*x); check('a click on one opens it', waits(pg, "cur && cur.path === 'c.ts'", 'the file', 5))
    ev(pg, 'setEdH(2)'); time.sleep(.4); check('the code over the whole window: no butterfly', ev(pg, "getComputedStyle($('kmFly')).visibility") == 'hidden'); ev(pg, 'setEdH(0)')
    resize(pg, 1100, 700); time.sleep(.6); check('1100 × 700: everything answers the mouse', ev(pg, HIT) == [], ev(pg, HIT)); resize(pg, 800, 700); time.sleep(.4); check('a narrow window: as in the other themes', ev(pg, "getComputedStyle($('kmFly')).display === 'none' && getComputedStyle($('gitBtn')).display !== 'none'"))
    resize(pg, 1440, 900); ev(pg, 'setTheme(0)'); time.sleep(.4); check('an old theme again: no observer is left', ev(pg, 'kmEye === null') and ev(pg, "getComputedStyle($('kmFly')).display") == 'none')
    check('no errors on the page', not pg.errs, pg.errs); stop(srv)
done('kamin_fly')
