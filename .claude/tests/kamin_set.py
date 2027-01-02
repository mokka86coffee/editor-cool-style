# The settings of «камин» (js/kamin/set.js, css/kamin/set.css): the list on the sheet in the place of the menu #side: places, every section with every choice, a click does what the menu does
# (the state and the key of the storage), the scroll, what closes it, the way to a theme of before and back, nothing at rest. The themes of before keep their menu.
#   python3 .claude/tests/kamin_set.py
import json
from beacon_test import *
L, D = 'светлая камин', 'тёмная камин'
ON = lambda n: f"setTheme(THEMES.findIndex(t => t[0] === '{n}'))"
COUNT = "window.__raf = 0; { const f = window.requestAnimationFrame; window.requestAnimationFrame = c => { __raf++; return f.call(window, c); }; } localStorage.setItem('beacon-sidepin', '0'); localStorage.setItem('beacon-sideseen', '1');"
SEEN = "(e => getComputedStyle(e).visibility === 'visible' && getComputedStyle(e).opacity === '1')($('kmSet'))"
SIDE = "document.documentElement.classList.contains('side-open')"
LIST = """() => [...document.querySelectorAll('#kmSet .sec')].map(s => ({ n: s.querySelector('.grp').textContent, o: [...s.querySelectorAll('button')].map(b => b.textContent), y: [...s.querySelectorAll('button')].findIndex(b => b.classList.contains('y')), ys: s.querySelectorAll('button.y[aria-pressed=true]').length, all: s.querySelectorAll('.y, [aria-pressed=true]').length, hid: s.hidden }))"""
BOX = "s => { const e = typeof s === 'string' ? document.querySelector(s) : s, r = e.getBoundingClientRect(); return [r.x, r.y, r.width, r.height].map(v => +v.toFixed(1)); }"
CSS = "([s, ...k]) => { const c = getComputedStyle(document.querySelector(s)); return k.map(p => c[p]); }"
B = lambda s, k: f"#kmSet button[data-s='{s}'][data-k='{k}']"
WANT = [('тема', None), ('шрифт', None), ('синтаксис', ['огонь', 'тушь', 'угли', 'огонь и дым', 'имена', 'акварель', 'лёд', 'лес', 'ягоды', 'гравировка', 'гравировка+', 'янтарь и лёд', 'сирень', 'полярное сияние', 'медь и патина', 'полночь и роза', 'мох', 'раскалённый металл']), ('размер кода', ['мелкий', 'средний', 'крупный']), ('подсветка функции', ['нет', 'рамка', 'тень']), ('миникарта', ['нет', 'есть']), ('карман', ['нет', 'есть']),
        ('эффекты', ['всё', 'только искры', 'нет']), ('заставка', ['1 минута', '8 минут', '15 минут']), ('звук кода', ['нет', 'есть']), ('формат при сохранении', ['нет', 'есть']), ('live', ['нет', 'есть']), ('фокус', ['нет', '25 минут'])]
COL = {L: ('rgb(29, 32, 34)', 'rgb(116, 121, 125)', 'rgb(136, 141, 145)', 'rgb(255, 106, 0)', ['rgb(184, 68, 0)', 'rgb(29, 32, 34)', 'rgb(115, 121, 126)']),
       D: ('rgb(228, 230, 232)', 'rgb(141, 146, 151)', 'rgb(123, 129, 134)', 'rgb(255, 122, 26)', ['rgb(255, 145, 71)', 'rgb(228, 230, 232)', 'rgb(150, 156, 161)'])}

with browser() as br:
    srv = start(build(), project({'a.js': ''.join(f'function name{i:03d}(x) {{\n  return x + {i};\n}}\n\n' for i in range(120)), 'b.txt': 'x\n'}), home=tempfile.mkdtemp(prefix='home-', dir=TMP)); pg = page(br, srv.url, COUNT); ready(pg); pg.set_viewport_size({'width': 1440, 'height': 900})
    if not ev(pg, "$('pal').hidden"): key(pg, 'Escape')
    ev(pg, 'tm.on && termToggle(false)'); open_file(pg, 'a.js'); pg.mouse.move(1000, 700)
    stored = lambda k: ev(pg, f"localStorage.getItem('beacon-{k}')")
    rest = lambda: waits(pg, "!drawQ && $('kmFly').getAnimations({ subtree: true }).every(a => a.playState !== 'running')", 'it stands')
    def opened(): ev(pg, "kmSt.on || kmGo('set')"); return waits(pg, SEEN, 'the list')
    def press(s, k): pg.locator(B(s, k)).scroll_into_view_if_needed(); pg.click(B(s, k))
    ev(pg, 'setTheme(0)'); check('a theme of before: no list, nothing is made', ev(pg, "getComputedStyle($('kmSet')).display === 'none' && !$('kmSet').firstChild"))

    for n in (L, D):
        ink, mid, low, dot, leaf = COL[n]
        ev(pg, ON(n)); rest(); check(f'«{n}»: closed until asked for', ev(pg, '!kmSt.on') and not ev(pg, SEEN)); ev(pg, "$('kmSet').scrollTop = 0")
        pg.click('#kmFly button[data-k=set]'); check('the fifth button: the butterfly in the corner, the button pressed in, the list 360 ms later', ev(pg, "kmSt.on && document.documentElement.classList.contains('km-cor') && kmBtn.set.classList.contains('on') && getComputedStyle($('kmSet')).transitionDelay.startsWith('0.36s')") and waits(pg, SEEN, 'the list')); pg.mouse.move(1000, 700)
        check('the menu #side is not opened, its rows are not there, the tabs are', not ev(pg, SIDE) and ev(pg, "[...document.querySelectorAll('#side > :not(#tabs)')].every(e => !e.getClientRects().length) && $('tabs').getClientRects().length > 0"))
        check('the place: from 34 to .254 W − 34, from 158, 110 below', pg.evaluate(BOX, '#kmSet') == [34, 158, 297.8, 632], pg.evaluate(BOX, '#kmSet'))
        check('«Настройки»: 21/26, 300', pg.evaluate(CSS, ['#kmSet h1', 'fontSize', 'lineHeight', 'fontWeight', 'color', 'letterSpacing']) == ['21px', '26px', '300', ink, '-0.21px'] and pg.evaluate(BOX, '#kmSet h1')[1] == 158)
        check('the name of a section: 11.5/21 at 197', pg.evaluate(CSS, ['#kmSet .grp', 'fontSize', 'lineHeight', 'color']) == ['11.5px', '21px', low] and pg.evaluate(BOX, '#kmSet .grp')[1] == 197)
        a, b = pg.evaluate(BOX, B(0, 0)), pg.evaluate(BOX, B(0, 1)); c = pg.evaluate(BOX, B(0, 2)); on, off = (0, 1) if n == L else (1, 0)
        check('the choices: 13/21 at 219, 13 apart; the old themes from a new line, 26 lower', a[:2] == [34, 219] and a[3] == 21 and abs(b[0] - a[0] - a[2] - 13) < .2 and c[:2] == [34, 245], [a, b, c])
        pg.mouse.move(1000, 700); time.sleep(.3); S_ = lambda q: pg.evaluate(CSS, [q, 'color', 'boxShadow', 'fontWeight', 'fontSize'])
        check('the chosen: ink and a line of 1.5; another: paler, no line', S_(B(0, on)) == [ink, f'{dot} 0px 1.5px 0px 0px', '400', '13px'] and S_(B(0, off)) == [mid, 'none', '400', '13px'], [S_(B(0, on)), S_(B(0, off))])
        check('the palette: a row of 25, bold, no line, three leaves by 15, the name 11 after them', S_(B(2, 0)) == [ink, 'none', '600', '13px'] and pg.evaluate(BOX, B(2, 0))[3] == 25 and ev(pg, "[...document.querySelectorAll('#kmSet path')].slice(0, 3).map(p => getComputedStyle(p).fill)") == leaf
              and ev(pg, "[...document.querySelectorAll('#kmSet path')].slice(0, 3).map(p => { const b = p.getBBox(); return [b.x, +b.width.toFixed(1), +b.height.toFixed(1)]; })") == [[0, 13, 5], [15, 13, 5], [30, 13, 5]] and pg.evaluate(BOX, '#kmSet svg')[2] == 44 and pg.evaluate(CSS, [B(2, 0), 'columnGap']) == ['11px'])
        check('no filter, no bar of the scroll', ev(pg, "getComputedStyle($('kmSet')).filter === 'none' && $('kmSet').offsetWidth === $('kmSet').clientWidth"))
        pg.hover(B(0, 4)); check('under the mouse: ink', waits(pg, f"getComputedStyle(document.querySelector(\"{B(0, 4)}\")).color === '{ink}'", 'ink')); pg.mouse.move(1000, 700)
        r = pg.evaluate(LIST); check('13 sections in their order', [x['n'] for x in r] == [w[0] for w in WANT], [x['n'] for x in r])
        th = ev(pg, 'THEMES.map(t => t[0])'); check('all the themes: «светлая», «тёмная», then the others by their names', r[0]['o'] == ['светлая', 'тёмная'] + [t for t in th if 'камин' not in t] and len(r[0]['o']) == len(th) == 17, r[0]['o'])
        check('all the fonts: the pairs of the mock-up, then those of before', r[1]['o'] == ev(pg, 'KFONTS.map(f => f[0])') and len(r[1]['o']) == 15); check('every choice of the others', [x['o'] for x in r[2:]] == [w[1] for w in WANT[2:]], [x['o'] for x in r[2:]])
        check('one is marked in each', all(x['ys'] == 1 and x['all'] == 1 for x in r), [(x['n'], x['y']) for x in r]); check('every name is whole, inside the list', ev(pg, "[...document.querySelectorAll('#kmSet button')].every(b => b.scrollWidth <= b.clientWidth && b.getBoundingClientRect().right <= 332)"))

        # ---- a click is the function of the menu: the state, the key, the row of #side; the list is not made anew and does not move ----
        ev(pg, "(window.__n = 0, window.__mo && __mo.disconnect(), window.__mo = new MutationObserver(l => __n += l.length), __mo.observe($('kmSet'), { childList: true, subtree: true }), ta.focus(), 1)")
        def each(s, ks, get, skey, row=None, val=lambda k: str(k), kept=None):
            bad = []
            for k in ks:
                press(s, k); at = ev(pg, "$('kmSet').scrollTop"); time.sleep(.05); v = pg.evaluate(LIST)[s]
                got = [ev(pg, get), stored(skey) if skey else None, v['y'], v['all']]; want = [ev(pg, f'({val(k)})') if get != 'x' else None, None, k, 1]
                if got[0] != want[0] or skey and json.loads(got[1]) != (ev(pg, kept.replace('K', str(k))) if kept else want[0]) or got[2:] != want[2:] or row and not ev(pg, row.replace('K', str(k))) or abs(ev(pg, "$('kmSet').scrollTop") - at) > 0: bad.append((k, got, want))
            check(f'«{WANT[s][0]}»: each click sets it, its key and its mark, the scroll stays', not bad, bad)
        nf = ev(pg, 'KFONTS.length'); each(1, [*range(1, nf), 0], 'kfi', 'kfont', "$('fontBtn').textContent.includes(fontList()[K][0]) && $('ed').style.getPropertyValue('--cs') === String(fontList()[K][3])", kept='fontList()[K][0]')
        each(2, [*range(1, 18), 0], 'ksi', 'ksyn', "$('synBtn').textContent.endsWith(synList()[K])", kept='synList()[K]')
        each(3, [1, 2, 0], 'szI', 'size', "$('szDn').disabled === (K === 0)"); each(4, [2, 0, 1], 'RAIL.on', 'hlfn', "$('hlBtn').textContent.endsWith(RAIL_MODES[K])")
        each(5, [0, 1], '+mmap.on', 'map', "$('mapBtn').classList.contains('off') === !K"); each(6, [0, 1], '+pocket.on', 'pocket')
        each(7, [1], 'fx.mode', 'fx'); check('the screensaver is asked about at «всё» alone', pg.evaluate(LIST)[8]['hid']); each(7, [2, 0], 'fx.mode', 'fx'); check('  and is back', not pg.evaluate(LIST)[8]['hid'])
        each(8, [0, 2, 1], 'fx.idle', 'fx-idle', None, lambda k: str([1, 8, 15][k])); each(9, [0, 1], '+sndOn', 'snd', "$('sndBtn').classList.contains('off') === !K"); each(10, [0, 1], '+fmtOn', 'fmt', "$('fmtBtn').classList.contains('off') === !K")
        each(11, [1, 0], '+!!(cur.lv && cur.lv.on)', None); press(12, 1); check('«фокус»: 25 minutes, what is left beside', ev(pg, "!!pomo && !pomo.rest && /^2[45]:\\d\\d$/.test(document.querySelector('#kmSet .mo').textContent)") and 'rest' in stored('pomo') and pg.evaluate(LIST)[12]['y'] == 1, ev(pg, "document.querySelector('#kmSet .mo').textContent"))
        press(12, 0); check('  and off', ev(pg, "pomo === null && document.querySelector('#kmSet .mo').textContent === ''") and stored('pomo') == 'null'); press(4, 1); m = stored('hlfn'); press(4, 1); check('the chosen one again: nothing changes', stored('hlfn') == m == '1')
        check('no element of the list was made anew but the time of the focus', ev(pg, "__mo.takeRecords().length === 0 && __n < 12"), ev(pg, '__n')); check('the caret stays in the code', ev(pg, 'document.activeElement === ta'))
        ev(pg, 'setSize(1)'); check('from outside (a key): the mark goes after', waits(pg, f"document.querySelector(\"{B(3, 1)}\").classList.contains('y')", 'the mark')); key(pg, 'Alt+Minus'); ev(pg, 'setSize(0)')
        ev(pg, '(edBody.scrollTop = codeTo(100 * LH), draw())'); t0 = ev(pg, 'Math.round(codeTop() / LH)'); press(1, 2); press(1, 0); check('a click on a font: the code stands at its line', abs(ev(pg, 'Math.round(codeTop() / LH)') - t0) <= 1, [t0, ev(pg, 'codeTop() / LH')])

        # ---- the scroll ----
        ev(pg, "$('kmSet').scrollTop = 0"); y = ev(pg, 'edBody.scrollTop'); pg.mouse.move(150, 400); pg.mouse.wheel(0, 300); ok = waits(pg, "$('kmSet').scrollTop === 300", 'the scroll'); check('the wheel scrolls it, the code stands', ok and ev(pg, 'edBody.scrollTop') == y, ev(pg, "$('kmSet').scrollTop"))
        pg.mouse.wheel(0, 3000); ok = waits(pg, "$('kmSet').scrollTop >= $('kmSet').scrollHeight - 633", 'the end'); r = pg.evaluate(BOX, B(12, 1)); check('to the end: the last one in sight', ok and r[1] + r[3] <= 790, r); ev(pg, "$('kmSet').scrollTop = 300")
        pg.mouse.move(1000, 700); key(pg, 'Escape'); check('Esc closes: the marks of it go', ev(pg, "!kmSt.on && !document.documentElement.classList.contains('km-cor') && !kmBtn.set.classList.contains('on')") and waits(pg, "getComputedStyle($('kmSet')).visibility === 'hidden'", 'gone'))
        opened(); check('opened again: where it was', ev(pg, "$('kmSet').scrollTop") == 300); o = D if n == L else L; ev(pg, "$('kmSet').scrollTop = 0"); press(0, off); rest()
        check('the other theme of «камин»: the list stays, its mark moves', ev(pg, "kmSt.on && SC().title") == o.split()[0] and ev(pg, SEEN) and pg.evaluate(LIST)[0]['y'] == off and json.loads(stored('theme')) == o); press(0, on); rest()

        # ---- at rest ----
        pg.mouse.move(1000, 700); ev(pg, 'document.activeElement.blur()'); time.sleep(1.2); f0 = ev(pg, '__raf'); time.sleep(2.5); f1 = ev(pg, '__raf')
        if f0 != f1: f0 = ev(pg, '__raf'); time.sleep(2.5); f1 = ev(pg, '__raf')
        check('open, at rest: no frame, no motion', f0 == f1 and ev(pg, "!$('kmSet').getAnimations({ subtree: true }).length"), [f0, f1]); pg.focus('#ta')

        # ---- what cannot stand beside it ----
        OPEN = {'files': ('ocToggle()', 'oc.on', 'ocClose(true)'), 'fun': ('railTreeToggle()', 'RP.shown', 'RAIL.mm && railTreeToggle()'), 'find': ("peekOpen('proj')", "!$('peek').hidden", 'peekClose()'), 'commit': ("$('cm').hidden = false", "!$('cm').hidden", 'cmClose()')}
        for k, (go, is_, no) in OPEN.items():
            opened(); ev(pg, go); ok = waits(pg, is_ + ' && !kmSt.on', k); check(f'«{k}», by its key, closes the list, the butterfly stays in the corner', ok and ev(pg, "document.documentElement.classList.contains('km-cor')"))
            ev(pg, "kmGo('set')"); ok = waits(pg, f'kmSt.on && !({is_})', 'the list'); check('  and the list closes it, 200 ms', ok and ev(pg, "getComputedStyle($('kmSet')).transitionDelay.startsWith('0.2s')") and waits(pg, SEEN, 'seen')); ev(pg, f'({is_}) && {no}'); time.sleep(.1); check('  the list is still there', ev(pg, 'kmSt.on'))
        opened(); key(pg, 'Meta+f'); check('the search in the file closes it', waits(pg, "pk.view === 'km' && !kmSt.on", 'the search')); ev(pg, "kmGo('set')"); check('  and the list closes the search', waits(pg, "kmSt.on && pk.view !== 'km'", 'the list') and waits(pg, SEEN, 'seen') and waits(pg, "getComputedStyle($('kmFind')).visibility === 'hidden'", 'the field is away'))
        ev(pg, "(cur.dg = { edit: -1, list: [{ line: 1, col: 9, end: 16, sev: 'error', text: 'x' }] }, 1)"); ev(pg, "kmGo('git')"); check('git closes it', ev(pg, 'gitOpen && !kmSt.on')); ev(pg, 'gitToggle(false)')
        opened(); ev(pg, 'termToggle(true)'); time.sleep(.3); check('the terminal stands beside it', ev(pg, 'tm.on && kmSt.on') and ev(pg, "$('term').getBoundingClientRect().left > 332")); ev(pg, 'termToggle(false)')
        key(pg, 'Alt+m'); key(pg, 'Escape'); check('Esc: the window over it first', ev(pg, "kmSt.on && $('wPop').hidden")); key(pg, 'Meta+e'); time.sleep(.3); check('the code over the whole window: it goes', not ev(pg, 'kmSt.on')); key(pg, 'Meta+e'); time.sleep(.3)
        opened(); pg.set_viewport_size({'width': 820, 'height': 900}); ok = waits(pg, '!kmSt.on', 'closed'); check('a narrow window: it goes', ok and ev(pg, "getComputedStyle($('kmSet')).display === 'none'")); pg.set_viewport_size({'width': 1440, 'height': 900}); waits(pg, 'kmOn()', 'wide'); rest()

        # ---- to a theme of before and back ----
        opened(); ev(pg, "$('kmSet').scrollTop = 0"); k = th.index('лёд'); j = pg.evaluate(LIST)[0]['o'].index('лёд'); press(0, j); pg.mouse.move(1000, 700)
        check('a theme of before: the list is gone, the menu is open', ev(pg, f"themeI === {k} && !kmSt.on && {SIDE} && getComputedStyle($('kmSet')).display === 'none' && !document.documentElement.classList.contains('km-cor')") and ev(pg, "$('themeBtn').getClientRects().length > 0") and json.loads(stored('theme')) == 'лёд')
        ev(pg, f"setTheme({th.index(L) - 1})"); time.sleep(.3); pg.click('#themeBtn'); check('through the themes of the menu into «камин»: the list is there, the menu folded', ev(pg, f"SC().kamin === 'light' && kmSt.on && !{SIDE}") and waits(pg, SEEN, 'the list'))
        ev(pg, "kmGo('set')"); ev(pg, 'setTheme(0)'); ev(pg, f"setTheme({th.index(L) - 1})"); tree_open(pg); ev(pg, "(sideOpen(), $('themeBtn').click())"); time.sleep(.3); check('under the tree of functions the menu was not seen: the functions stay, no list', ev(pg, f"RP.shown && !kmSt.on && !{SIDE}")); ev(pg, 'railTreeToggle()')
        ev(pg, 'setTheme(0)'); ev(pg, ON(n)); check('with the menu folded nothing opens', not ev(pg, 'kmSt.on'))
    ev(pg, "(kmGo('set'), setTheme(0))"); check('a theme changed elsewhere: closed, nothing left', ev(pg, "!kmSt.on && !document.documentElement.classList.contains('km-cor')")); ev(pg, ON(L)); pg.reload(); ready(pg); check('after a reload nothing is open or made', ev(pg, "SC().kamin === 'light' && !kmSt.on && !$('kmSet').firstChild"))
    check('no errors on the page', not pg.errs, pg.errs); stop(srv)
done('kamin_set')
