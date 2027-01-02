# The gauges of «камин» (js/kamin/gauge.js, css/kamin/gauge.css): the weather, the meetings, the coin in place of the row: places, faces by the data, empty ones, the click, when they are drawn again,
# the one timer, what is left of the row; the other themes as they were. The network is played by the test, the clock is set to 10:08.
#   python3 .claude/tests/kamin_gauge.py
import json
from beacon_test import *
L, D = 'светлая камин', 'тёмная камин'
ON = lambda n: f"setTheme(THEMES.findIndex(t => t[0] === '{n}'))"
INIT = """;(() => { const R = Date, d0 = new R(); let off = new R(d0.getFullYear(), d0.getMonth(), d0.getDate(), 10, 8, 5) - d0; window.__plus = ms => { off += ms; };
  class D extends R { constructor(...a) { if (a.length) super(...a); else super(R.now() + off); } static now() { return R.now() + off; } } window.Date = D;
  localStorage.setItem('beacon-coins', '["BTC","ETH"]'); localStorage.setItem('beacon-wx', '{"lat":55.75,"lon":37.62,"name":"Город"}'); localStorage.setItem('beacon-sidepin', '0');
  window.__raf = 0; const f = window.requestAnimationFrame, t = window.setTimeout, c = window.clearTimeout, live = window.__live = new Set();
  window.requestAnimationFrame = g => { __raf++; return f.call(window, g); };
  window.setTimeout = (g, ms, ...a) => { const mine = /kmGaRun/.test(new Error().stack), id = t.call(window, (...b) => { live.delete(id); return g(...b); }, ms, ...a); if (mine) live.add(id); return id; };
  window.clearTimeout = id => { live.delete(id); c.call(window, id); }; })()"""
net = {'up': True, 'wx': (-7, 73), 'h': [-7, -7, -8, -9, -11, -10, -8, -6, -5], 'pct': 1.8, 'asked': []}
def answer(r):
    u = r.request.url; net['asked'].append(u)
    if not net['up']: return r.abort()
    if 'open-meteo' in u:
        b = {'current': {'temperature_2m': net['wx'][0], 'apparent_temperature': 1, 'weather_code': net['wx'][1], 'wind_speed_10m': 2, 'is_day': 1}}
        if net['h'] is not None: b['hourly'] = {'temperature_2m': net['h']}
    elif 'binance' in u: b = {'lastPrice': '64000', 'priceChangePercent': str(net['pct'])}
    else: return r.abort()
    r.fulfill(status=200, content_type='application/json', headers={'Access-Control-Allow-Origin': '*'}, body=json.dumps(b))
G_ = lambda k: f"document.querySelector('#kmGa [data-k={k}]')"
TXT = lambda pg, k: ev(pg, f"[...{G_(k)}.querySelectorAll('text')].map(t => t.textContent)")
LEN = lambda pg, k, c='path.pen, path.hot': ev(pg, f"[...{G_(k)}.querySelectorAll('{c}')].map(p => +p.getTotalLength().toFixed(1))")
SLIT = "[...document.querySelectorAll('#kmGa [data-k=%s] .slit')].map(p => { const b = p.getBBox(); return +((Math.atan2(b.x + b.width / 2, -b.y - b.height / 2) * 180 / Math.PI + 360) %% 360).toFixed(0); })"
HANDS = "[...document.querySelectorAll('#kmGa .hand path')].map(p => p.getAttribute('transform'))"
SEEN = lambda pg, s: ev(pg, f"(e => !!e && e.getClientRects().length > 0 && getComputedStyle(e).visibility === 'visible')(document.querySelector('{s}'))")
ROW = "['coins', 'wxBtn', 'meetBtn'].map(i => $(i).getClientRects().length > 0)"
WATCH = "(window.__dr = 0, window.__ob && __ob.disconnect(), window.__ob = new MutationObserver(l => __dr += l.length), __ob.observe($('kmGa'), { childList: true, subtree: true, attributes: true }))"
MEET = "l => { meets = l.map(([at, title]) => ({ at, title, day: dayKey() })); meetTick(); }"
WX = "wxLoad()"; COINS = "updateCoins()"
near = lambda a, b, d=1: len(a) == len(b) and all(abs(x - y) <= d for x, y in zip(a, b))
OLD = "[...document.querySelectorAll('#strip, #strip > *')].map(e => { const r = e.getBoundingClientRect(), c = getComputedStyle(e); return [e.id, r.x, r.y, r.width, r.height, c.display, c.color].join(); })"

with browser() as br:
    srv = start(build(), project({'a.ts': ''.join(f'const name{i:03d} = value{i:03d};\n' for i in range(1, 200))}), home=tempfile.mkdtemp(prefix='home-', dir=TMP))
    ctx = page(br, srv.url, INIT).context; ctx.route(lambda u: not u.startswith(origin(srv.url)), answer); pg = ctx.pages[0]; pg.reload(); ready(pg); pg.set_viewport_size({'width': 1440, 'height': 900})
    if not ev(pg, "$('pal').hidden"): key(pg, 'Escape')
    ev(pg, 'tm.on && termToggle(false)'); open_file(pg, 'a.ts'); ev(pg, 'setTheme(0)'); ev(pg, WX); ev(pg, COINS); pg.evaluate(MEET, [])
    check('the nine hours are asked with the weather', any('hourly=temperature_2m' in u and 'forecast_hours=9' in u for u in net['asked']), net['asked'][:1])
    old = ev(pg, 'tkBtn.hidden = true, ' + OLD); check('an old theme: the row, no gauges, no timer of theirs', ev(pg, ROW) == [True] * 3 and not SEEN(pg, '#kmGa') and ev(pg, '__live.size') == 0, old)
    TITLE = 'Секретная тема'
    for n in (L, D):
        ev(pg, ON(n)); pg.mouse.move(700, 870); time.sleep(.9); pg.evaluate(MEET, [['10:31', TITLE], ['12:45', 'Показ'], ['15:00', 'Разбор'], ['09:00', 'Прошла'], ['23:10', 'Поздняя']]); net.update(pct=1.8, wx=(-7, 73), h=[-7, -7, -8, -9, -11, -10, -8, -6, -5]); ev(pg, WX); ev(pg, COINS)
        r = ev(pg, "[...document.querySelectorAll('#kmGa button')].flatMap(b => { const r = b.getBoundingClientRect(); return [r.x + r.width / 2, r.y + r.height / 2, r.width - 1]; })")
        check(f'«{n}»: the places and the sizes', near(r, [1308, 630, 124, 1358, 766.8, 86, 1240, 761.4, 70], .6), r)
        check('the disc and the bowl .84 of it', ev(pg, f"[...{G_('wx')}.querySelectorAll('i')].map(i => i.offsetWidth)") == [125, 105])
        check('the weather: the number and the word', TXT(pg, 'wx') == ['−7°', 'снег'], TXT(pg, 'wx'))
        l = LEN(pg, 'wx'); check('nine hours, the warmer the longer; the first is hot', near(l, [62 * (.04 + .18 * (t + 11) / 6) for t in net['h']], .1) and LEN(pg, 'wx', 'path.hot') == l[:1], l)
        check('the coin: the change without «%», the name', TXT(pg, 'coin') == ['+1,8', 'BTC'] and 0 < ev(pg, SLIT % 'coin')[0] < 30, [TXT(pg, 'coin'), ev(pg, SLIT % 'coin')])
        s = ev(pg, SLIT % 'meet'); check('a slit for each meeting of the next 12 hours, at its hour', near(s, [315.5 + 5.2, 22.5 + 5.2, 90 + 5.2], 2), s)
        check('the hands: 10:08', ev(pg, HANDS) == ['rotate(304)', 'rotate(48)'], ev(pg, HANDS))
        html = ev(pg, "$('kmGa').outerHTML"); check('no title of a meeting, no money, no price in the gauges', TITLE not in html and 'Показ' not in html and '$' not in html and '64' not in re.sub(r'd="[^"]*"|style="[^"]*"|viewBox="[^"]*"', '', html))
        c = ev(pg, f"[...{G_('wx')}.querySelectorAll('text')].map(t => getComputedStyle(t)).flatMap(c => [c.fill, c.fontSize, c.fontWeight]).concat(getComputedStyle({G_('coin')}.querySelector('.slit')).fill, getComputedStyle($('kmGa')).filter)")
        check('the colours and the letters', c == (['rgb(29, 32, 34)', '23px', '300', 'rgb(116, 121, 125)', '10.5px', '400', 'rgb(255, 90, 0)', 'none'] if n == L else ['rgb(228, 230, 232)', '23px', '300', 'rgb(141, 146, 151)', '10.5px', '400', 'rgb(255, 122, 26)', 'none']), c)

        net.update(pct=-4.2, wx=(21, 2), h=[20] * 9); ev(pg, WX); ev(pg, COINS); check('a fall: red, to the left', TXT(pg, 'coin')[0] == '−4,2' and ev(pg, SLIT % 'coin')[0] > 300 and len(LEN(pg, 'coin', '.slit.dn')) == 1, [TXT(pg, 'coin'), ev(pg, SLIT % 'coin')])
        check('hours of one temperature: the middle length; «облачно»', near(LEN(pg, 'wx'), [62 * .13] * 9, .1) and TXT(pg, 'wx') == ['+21°', 'облачно'], [LEN(pg, 'wx'), TXT(pg, 'wx')])
        for h, what in ((None, 'no hours'), ([1, 2, 3], 'fewer than nine'), ([1, None] + [3] * 7, 'a hole among them')):
            net['h'] = h; ev(pg, WX); check(f'{what}: the middle length, the weather is there', near(LEN(pg, 'wx'), [62 * .13] * 9, .1) and TXT(pg, 'wx')[0] == '+21°', LEN(pg, 'wx'))
        net.update(pct=14, wx=(0.3, 1)); ev(pg, WX); ev(pg, COINS); check('+14: the number is the real one, the slit ends at the edge; 0°', TXT(pg, 'coin')[0] == '+14' and TXT(pg, 'wx') == ['0°', 'малооблачно'], [TXT(pg, 'coin'), TXT(pg, 'wx')])
        net['pct'] = -0.04; ev(pg, COINS); check('nothing: «0», a dot at the top', TXT(pg, 'coin')[0] == '0' and ev(pg, SLIT % 'coin')[0] in (0, 360), [TXT(pg, 'coin'), ev(pg, SLIT % 'coin')])

        # the empty ones
        E = lambda k: (TXT(pg, k), LEN(pg, k, '.slit, .hot'))
        ev(pg, "(window.__k = [wx, wxNow, coins, new Map(quotes)], wx = null, wxNow = null, wxPaint(), coins = [], paintCoins())"); pg.evaluate(MEET, [])
        check('no town, no coins', E('wx') == (['—', 'город'], []) and E('coin') == (['—', 'монет нет'], []), [E('wx'), E('coin')]); check('no meetings: the clock alone', LEN(pg, 'meet', '.slit') == [] and ev(pg, HANDS) == ['rotate(304)', 'rotate(48)'])
        ev(pg, "(wx = __k[0], wxPaint(), coins = __k[2], quotes.clear(), paintCoins())"); check('on the way', E('wx') == (['—', '…'], []) and E('coin') == (['—', 'BTC'], []), [E('wx'), E('coin')])
        net['up'] = False; ev(pg, WX); ev(pg, COINS); check('no network', E('wx') == (['—', 'нет связи'], []) and E('coin') == (['—', 'BTC'], []), [E('wx'), E('coin')]); net['up'] = True; net.update(pct=1.8, h=[1, 2, 3, 4, 5, 6, 7, 8, 9]); ev(pg, WX); ev(pg, COINS)

        # the click
        for k, word, hint in (('wx', 'погода', 'другой город'), ('coin', 'монеты', 'ETH'), ('meet', 'встречи', '15:30 название')):
            b = ev(pg, f"(r => [r.x + r.width / 2, r.y + r.height / 2])({G_(k)}.getBoundingClientRect())"); pg.mouse.click(*b); w = ev(pg, "[$('wPop').hidden, $('wPop').dataset.m, $('wPop').querySelector('input').placeholder]"); check(f'a click opens its window: {word}', w == [False, k, hint], w)
            ev(pg, "Promise.all(wp.getAnimations().map(a => a.finished)).then(() => 1)")          # it has come to its place
            r = ev(pg, "(r => [r.x, r.right, r.y, r.bottom])($('wPop').getBoundingClientRect())"); check('it is in the window, 21 px left of the gauges (its look: kamin_pop.py)', r[2] > 0 and r[3] < 900 and abs(r[1] - (1440 - 200 - 35 - 21)) < 1, r)
            pg.mouse.click(*b); check('once more: closed', ev(pg, "$('wPop').hidden"))
        q = ev(pg, "(r => [r.x + 6, r.y + 6])(document.querySelector('#kmGa [data-k=wx]').getBoundingClientRect())"); check('the corner of the box is not the disc', not pg.evaluate("q => !!document.elementFromPoint(...q).closest('#kmGa')", q)); check('only «монеты» in a tooltip', ev(pg, "[...document.querySelectorAll('#kmGa [title]')].map(e => e.title)") == ['монеты'])
        ev(pg, "(ps.loaded = true, ps.at = new Map([['BTC', { t: 'BTC', in: 32000, sum: 100 }], ['ETH', { t: 'ETH', in: 128000, sum: 400 }]]), wp.dataset.m = 'coin', wp.hidden = false, wPaint())")
        t = ev(pg, "[...wp.querySelectorAll('.kwr, .kwt')].map(r => r.innerText.replace(/\\s+/g, ' ').trim())"); check('the window of the coins: the gain and the total', t == ['BTC 64 000 вход 32 000, +100,0% +1,8% +100 $ ×', 'ETH 64 000 вход 128 000, −50,0% +1,8% −200 $ ×', 'ИТОГО −100 $'], t)
        ev(pg, "(wClose(), ps.at = new Map(), posShow())")

        # the row
        check('of the row nothing is left but the tasks', ev(pg, ROW) == [False] * 3); pg.evaluate(MEET, [['10:30', TITLE]]); r = ev(pg, ROW); check('a meeting in 22 minutes: the button reminds, with no title', r == [False, False, True] and TITLE not in ev(pg, "$('strip').innerHTML"), r); pg.evaluate(MEET, [])
        ev(pg, "tkBtn.hidden = false"); pg.evaluate("""() => { cur.dg = { text: ta.value, mtime: 0, ts: [3, 5, 90].map((line, i) => ({ line, col: 17, endLine: line, endCol: 25, sev: i ? 'error' : 'warn', code: '1', msg: 'x' })), lint: [], edit: -1, at: 0, by: null }; dgIndex(cur.dg); draw(); }"""); pg.evaluate(MEET, [['10:30', 'x']])
        r = ev(pg, "['kmErr', 'meetBtn', 'tkBtn', 'tag'].map(i => (r => [r.x, r.right])($(i).getBoundingClientRect()))"); check('the count of the errors, the reminder, the tasks, the state: one after another', all(a[1] <= b[0] + 1 for a, b in zip(r, r[1:])) and r[0][1] > r[0][0], r)
        pg.evaluate(MEET, []); hit = ev(pg, "(r => document.elementFromPoint(r.x + r.width / 2, r.y + r.height / 2).id)(tkBtn.getBoundingClientRect())"); check('the tasks take the mouse', hit == 'tkBtn', hit); ev(pg, "(tkBtn.hidden = true, cur.dg = null, draw())")

        # when it is drawn
        ev(pg, WATCH); ev(pg, WX); ev(pg, COINS); ev(pg, 'meetTick()'); ev(pg, 'draw()'); check('the same data: nothing is written', ev(pg, '__dr') == 0, ev(pg, '__dr'))
        net['pct'] = 2.5; ev(pg, COINS); r = ev(pg, '__dr'); check('another rate: one face', r == 1 and TXT(pg, 'coin')[0] == '+2,5', r)
        REST = "[__raf, __dr, document.getAnimations().filter(a => a.playState === 'running').length, __live.size]"
        for _ in range(4):                                                                     # the answers of the server to a page just opened may still be coming
            ev(pg, '(__raf = 0, __dr = 0)'); time.sleep(3); r = ev(pg, REST)
            if r == [0, 0, 0, 1]: break
        check('at rest: no frames, nothing written, one timer', r == [0, 0, 0, 1], r)
        ev(pg, "(__dr = 0, __plus(60e3 - Date.now() % 60e3 - 1500), coinRun(), __dr = 0)"); before = ev(pg, HANDS); time.sleep(.5); mid = ev(pg, HANDS); ok = waits(pg, f"{HANDS}.join() !== {','.join(before)!r}", 'the minute', 5); r = ev(pg, "new Promise(r => setTimeout(() => r(__dr), 100))")
        check('the minute: two turns and nothing else', ok and mid == before and r == 2, [before, mid, ev(pg, HANDS), r]); check('and it waits for the next one', ev(pg, 'gaTick && ga.on'))
        ev(pg, "coinRun()"); one = ev(pg, '__live.size'); gone = lambda: ev(pg, '__live.size') == 0
        ev(pg, "(Object.defineProperty(document, 'hidden', { get: () => true, configurable: true }), document.dispatchEvent(new Event('visibilitychange')))"); check('a hidden tab: no timer', one == 1 and gone()); ev(pg, '__plus(-%d * 60e3)' % 1)
        ev(pg, "(delete document.hidden, document.dispatchEvent(new Event('visibilitychange')))"); check('seen again: the time at once, the timer', ev(pg, HANDS) != before or ev(pg, '__live.size') == 1)
        ev(pg, "(d => __plus(new Date(d.getFullYear(), d.getMonth(), d.getDate(), 10, 8, 5) - d))(new Date())"); ev(pg, 'coinRun()')
        ev(pg, 'termToggle(true)'); time.sleep(.4); check('the terminal: no gauges, no timer, the row does not come back', not SEEN(pg, '#kmGa') and gone() and ev(pg, ROW) == [False] * 3); ev(pg, 'termToggle(false)'); time.sleep(.4); check('closed: they are back', SEEN(pg, '#kmGa') and ev(pg, '__live.size') == 1)
        ev(pg, 'ocToggle()'); time.sleep(.3); check('the tree of files: no gauges, no timer', not SEEN(pg, '#kmGa') and gone()); ev(pg, 'ocClose(true)'); time.sleep(.3); check('closed: they are back', SEEN(pg, '#kmGa') and ev(pg, '__live.size') == 1)
        was = ev(pg, 'edHi'); ev(pg, 'setEdH(EDH.length)'); time.sleep(.3); check('the code over the whole window: the row, no timer', not SEEN(pg, '#kmGa') and gone() and ev(pg, "!document.documentElement.classList.contains('km-ga')")); ev(pg, f'setEdH({was})'); time.sleep(.3)
        for w, h, yes in ((840, 800, False), (1440, 540, False), (1100, 800, True), (1920, 1080, True), (1440, 900, True)):
            pg.set_viewport_size({'width': w, 'height': h}); ok = waits(pg, f"W === {w} && innerHeight === {h} && document.documentElement.classList.contains('km-ga') === {str(yes).lower()}", 'the size', 4); time.sleep(.2); r = [SEEN(pg, '#kmGa'), ev(pg, '__live.size'), ev(pg, ROW)]; check(f'{w}×{h}: ' + ('the gauges' if yes else 'the whole row'), ok and r == [yes, int(yes), [not yes] * 3], r)
            if yes: u = min(1.1, h / 900); r = ev(pg, f"(r => [r.x + r.width / 2, r.y + r.height / 2, r.width - 1])({G_('coin')}.getBoundingClientRect())"); check('the place goes with the window', near(r, [w - 200, h * .846, 70 * u], .6), r)
    ev(pg, 'setTheme(0)'); net.update(pct=1.8, wx=(-7, 73)); ev(pg, WX); ev(pg, COINS); pg.evaluate(MEET, []); time.sleep(1); now = ev(pg, 'tkBtn.hidden = true, ' + OLD)
    check('back in an old theme: the row as it was, no timer, no mark', now == old and ev(pg, '__live.size') == 0 and not SEEN(pg, '#kmGa') and ev(pg, "!document.documentElement.classList.contains('km-ga')"), [p for p in zip(now, old) if p[0] != p[1]])
    ev(pg, "(ps.loaded = true, ps.at = new Map([['BTC', { t: 'BTC', in: 32000, sum: 100 }], ['ETH', { t: 'ETH', in: 128000, sum: 400 }]]), wp.dataset.m = 'coin', wp.hidden = false, wPaint())"); t = ev(pg, "wp.innerText"); check('its window of the coins: the source, no gain', 'Binance' in t and 'ИТОГО' not in t, t)
    check('no errors on the page', not pg.errs, pg.errs)
    stop(srv)
done('kamin_gauge')
