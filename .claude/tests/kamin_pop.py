# The windows of the gauges of «камин» (js/kamin/pop.js, css/kamin/pop.css: a look for #wPop, strip.js wLooks): places and sizes by the mock-up, the weather (a town, the place by the browser), the coins (a ticker, the cross,
# a position, the gain, the total, the line of the day), the meetings (added, the cross, the half-hours), how they close, privacy, rest; an old theme and «камин» without the gauges: the former markup.
# The network and the place are played by the test, the clock is set to 11:45, HOME is a temporary one.
#   python3 .claude/tests/kamin_pop.py       KMPOP_SHOTS=<folder>: lt-wx.png … dk-coin.png (the page, 1440×900)
import json
from beacon_test import *
L, D = 'светлая камин', 'тёмная камин'; SHOTS = os.environ.get('KMPOP_SHOTS')
ON = lambda n: f"setTheme(THEMES.findIndex(t => t[0] === '{n}'))"
INIT = """;(() => { const R = Date, d0 = new R(); let off = new R(d0.getFullYear(), d0.getMonth(), d0.getDate(), 11, 45, 5) - d0; window.__plus = ms => { off += ms; };
  class D extends R { constructor(...a) { if (a.length) super(...a); else super(R.now() + off); } static now() { return R.now() + off; } } window.Date = D;
  if (!localStorage.getItem('beacon-coins')) { localStorage.setItem('beacon-coins', '["BTC","ETH","SOL"]'); localStorage.setItem('beacon-wx', '{"lat":55.75,"lon":37.62,"name":"Город"}'); } localStorage.setItem('beacon-sidepin', '0');
  window.__geo = null; Object.defineProperty(navigator, 'geolocation', { value: { getCurrentPosition: (ok, no) => setTimeout(() => __geo ? ok({ coords: { latitude: __geo[0], longitude: __geo[1] } }) : no({}), 30) } });
  window.__raf = 0; const f = window.requestAnimationFrame; window.requestAnimationFrame = g => { __raf++; return f.call(window, g); };
  window.__shown = []; addEventListener('animationstart', e => { if (e.target.id === 'wPop') __shown.push(e.animationName); }, true);
  window.__log = []; for (const k of ['log', 'info', 'warn', 'error']) { const o = console[k]; console[k] = (...a) => { __log.push(a.join(' ')); o.apply(console, a); }; } })()"""
COIN = {'BTC': (94120, 1.8, [3, 4, 3.4, 5, 4.6, 6, 5.5, 7, 6.6, 8]), 'ETH': (3348, -.9, [7, 7.4, 6.8, 6, 6.6, 5.4, 5.8, 5, 5.3, 4.7]), 'SOL': (191, 3.1, [2, 2.6, 2.2, 3.6, 4, 3.5, 5, 6, 6.4, 7.6]), 'ADA': (.52, 2, [1, 2, 3])}
net = {'line': True, 'temp': -7, 'town': True, 'up': True}; asked = []
def answer(r):
    u = r.request.url; asked.append(u); t = re.search(r'symbol=([A-Z0-9]+)USDT', u)
    if not net['up']: return r.abort()
    if 'geocoding' in u: b = {'results': [{'latitude': 59.94, 'longitude': 30.31, 'name': 'Другой'}]} if net['town'] else {}
    elif 'open-meteo' in u: b = {'current': {'temperature_2m': net['temp'], 'apparent_temperature': -12, 'weather_code': 73, 'wind_speed_10m': 4, 'is_day': 1}, 'hourly': {'temperature_2m': [-7, -7, -8, -9, -11, -10, -8, -6, -5]}}
    elif 'bigdatacloud' in u: b = {'city': 'Здешний'}
    elif t and t.group(1) in COIN and 'data-api' in u:
        v, p, l = COIN[t.group(1)]
        if 'klines' in u:
            if not net['line']: return r.fulfill(status=500, headers={'Access-Control-Allow-Origin': '*'}, body='')
            b = [[0, 0, 0, 0, str(x)] for x in l]
        else: b = {'lastPrice': str(v), 'priceChangePercent': str(p)}
    else: return r.abort()
    r.fulfill(status=200, content_type='application/json', headers={'Access-Control-Allow-Origin': '*'}, body=json.dumps(b))
lines = lambda: [re.search(r'symbol=([A-Z0-9]+)USDT', u).group(1) for u in asked if 'kline' in u]
MEET = "l => { meets = l.map(([at, title]) => ({ at, title, day: dayKey() })); meetTick(); }"; THREE = [['14:25', 'Тайный показ'], ['12:10', 'Тайный созвон'], ['16:40', 'Тайный разбор']]
POS = "async l => { for (const t of ['BTC', 'ETH', 'SOL']) ps.mine.set(t, l.find(o => o.t === t) || null); while (ps.busy || ps.mine.size) { await posSync(); await new Promise(r => setTimeout(r, 50)); } }"
near = lambda a, b, d=1.5: len(a) == len(b) and all(abs(x - y) <= d for x, y in zip(a, b))
BOX = "(r => [r.x, r.right, r.y, r.bottom])(wp.getBoundingClientRect())"; CARET = "document.activeElement === wp.querySelector('input')"; SHUT = 'wp.hidden'
TX = lambda pg, s: ev(pg, f"[...wp.querySelectorAll('{s}')].map(e => e.textContent.replace(/\\s+/g, ' ').trim())")
CSS = lambda pg, s, *p: ev(pg, f"(c => [{','.join(f'c.{x}' for x in p)}])(getComputedStyle({'wp' if s == ':scope' else f'wp.querySelector({s!r})'}))")
def gauge(pg, k): r = ev(pg, f"(r => [r.x + r.width / 2, r.y + r.height / 2])(document.querySelector('#kmGa [data-k={k}]').getBoundingClientRect())"); pg.mouse.click(*r); time.sleep(.1); ev(pg, "Promise.all(wp.getAnimations().map(a => a.finished)).then(() => 1)")
def enter(pg, s, how='Enter'):
    pg.fill('#wPop input', s); key(pg, 'Enter', .25) if how == 'Enter' else (pg.click('#wPop form button'), time.sleep(.25))

with browser() as br:
    srv = start(build(), project({'a.ts': ''.join(f'const name{i:03d} = value{i:03d};\n' for i in range(1, 200))}), home=tempfile.mkdtemp(prefix='home-', dir=TMP))
    ctx = page(br, srv.url, INIT).context; ctx.route(lambda u: not u.startswith(origin(srv.url)), answer); pg = ctx.pages[0]; pg.reload(); ready(pg); pg.set_default_timeout(4000)
    if not ev(pg, "$('pal').hidden"): key(pg, 'Escape')
    ev(pg, 'tm.on && termToggle(false)'); open_file(pg, 'a.ts'); ev(pg, 'tkBtn.hidden = true')
    for n in (L, D):
        dark = n == D; ev(pg, ON(n)); time.sleep(1); pg.evaluate("async l => { wx = { lat: 55.75, lon: 37.62, name: 'Город' }; coins = l; paintCoins(); await wxLoad(); await updateCoins(); }", ['BTC', 'ETH', 'SOL']); pg.evaluate(MEET, THREE)
        pg.evaluate(POS, [{'t': 'BTC', 'in': 88400}, {'t': 'ETH', 'in': 3120}, {'t': 'SOL', 'in': 204}]); ev(pg, "(quotes.forEach(q => { q.line = null; q.lineAt = 0; }), __shown.length = 0)"); asked.clear()
        if not check(f'«{n}»: the look is there', ev(pg, "typeof KM_POP !== 'undefined' && wLook() === KM_POP")): break

        # the places and the sizes
        gauge(pg, 'wx'); r = ev(pg, BOX); card = CSS(pg, ':scope', 'width', 'borderRadius', 'paddingTop', 'paddingLeft', 'paddingBottom', 'zIndex', 'fontSize', 'lineHeight', 'color'); check('the weather: 290 px, 858…1148, its middle at the middle of the gauge', near([r[0], r[1], (r[2] + r[3]) / 2], [858, 1148, 630]), r)
        check('the card', card == ['290px', '23px', '19px', '23px', '20px', '26', '13px', '21px', 'rgb(228, 230, 232)' if dark else 'rgb(29, 32, 34)'], card); s = CSS(pg, ':scope', 'boxShadow', 'backgroundImage', 'borderTopWidth'); check('the orange edge at the left and below', ('rgb(232, 92, 8) -3px 5px' if dark else 'rgb(255, 106, 10) -3px 5px') in s[0] and '215deg' in s[1] and s[2] == '0px', s)
        check('the town, the degrees, the words', TX(pg, '.kwc') == ['Город'] and TX(pg, '.kwn') == ['−7°'] and TX(pg, 'p') == ['снег, ощущается −12°, ветер 4 м/с'] and CSS(pg, '.kwn', 'fontSize', 'fontWeight') == ['55px', '200'])
        check('the hours: 8 forward, the numbers of every second one', TX(pg, 'svg text') == ['11', '−8°', '13', '−11°', '15', '−8°', '17', '−5°', '19'], TX(pg, 'svg text')); check('the line of 244×74 is drawn by the width', ev(pg, "(b => [b.width, wp.querySelector('svg').clientWidth, wp.querySelector('svg').clientHeight])(wp.querySelector('path').getBBox())") == [240, 244, 74])
        b = CSS(pg, 'form button', 'width', 'height', 'borderRadius', 'backgroundImage'); check('the round button, the field with no frame, the caret in it', b[:3] == ['25px', '25px', '50%'] and 'rgb(255, 138, 16)' in b[3] and CSS(pg, 'form', 'borderBottomWidth', 'marginTop') == ['0px', '9px'] and ev(pg, CARET), b); check('the place by the browser is in one line', ev(pg, "wp.querySelector('.kwg').offsetHeight") == 15 and 'Open-Meteo · 11:4' in TX(pg, '.kwg')[0], TX(pg, '.kwg'))
        if SHOTS: pg.screenshot(path=f"{SHOTS}/{'dk' if dark else 'lt'}-wx.png", timeout=30000)
        gauge(pg, 'meet'); r = ev(pg, BOX); check('another gauge: its window, the same column, not lower than 838', near([r[0], r[1], r[3]], [858, 1148, 838]) and ev(pg, 'wp.dataset.m') == 'meet' and ev(pg, CARET), r); print('       the meetings with the half-hours:', round(r[3] - r[2]), 'px, of them the words', ev(pg, "wp.querySelector('.kws').offsetHeight"))
        t = TX(pg, '.kwr'); check('the nearest first, in how long; no «сегодня»', t == ['12:10Тайный созвончерез 25 мин×', '14:25Тайный показ×', '16:40Тайный разбор×'], t); check('its time is strong, a row of 31 px', CSS(pg, '.nx time', 'fontWeight', 'color') == ['600', 'rgb(255, 145, 71)' if dark else 'rgb(184, 68, 0)'] and ev(pg, "[...wp.querySelectorAll('.kwr')].map(e => e.offsetHeight)") == [31] * 3)
        if SHOTS: pg.screenshot(path=f"{SHOTS}/{'dk' if dark else 'lt'}-meet.png", timeout=30000)
        was = len(lines()); gauge(pg, 'coin'); waits(pg, "wp.querySelectorAll('.kwr path:not(.no)').length === 3", 'the lines'); r = ev(pg, BOX); check('the coins: the same column, not lower than 838', near([r[0], r[1], r[3]], [858, 1148, 838]), r)
        t = TX(pg, '.kwr'); check('a coin: the rate, the entry, the day', t == ['BTC94 120вход 88 400, +6,5%+1,8%×', 'ETH3 348вход 3 120, +7,3%−0,9%×', 'SOL191,00вход 204,00, −6,4%+3,1%×'], t); check('a row of 49 px; a fall is red', ev(pg, "[...wp.querySelectorAll('.kwr')].map(e => e.offsetHeight)") == [49] * 3 and ev(pg, "[...wp.querySelectorAll('.dn')].map(e => e.tagName + e.textContent)") == ['path', 'SPAN−0,9%', 'SPAN−6,4%'], ev(pg, "[...wp.querySelectorAll('.dn')].map(e => e.tagName + e.textContent)"))
        if SHOTS: pg.screenshot(path=f"{SHOTS}/{'dk' if dark else 'lt'}-coin.png", timeout=30000)
        check('each of them shows itself once', ev(pg, '__shown') == ['kpWx', 'kpMeet', 'kpCoin'], ev(pg, '__shown')); a = CSS(pg, ':scope', 'animationDuration', 'animationTimingFunction', 'transformOrigin'); check('.32 s', a[:2] == ['0.32s', 'cubic-bezier(0.2, 0.9, 0.25, 1)'] and a[2].startswith('290px'), a)

        # the line of the day
        check('the lines: one question for each coin, to the exchange of its rate', was == 0 and sorted(lines()) == ['BTC', 'ETH', 'SOL'] and all('data-api.binance' in u for u in asked if 'kline' in u), lines())
        gauge(pg, 'coin'); check('the same gauge again: closed', ev(pg, SHUT)); gauge(pg, 'coin'); ev(pg, 'updateCoins()'); time.sleep(.3); ev(pg, '__plus(50 * 60e3)'); gauge(pg, 'coin'); gauge(pg, 'coin'); check('opened again within the hour, after new rates too: nothing is asked', len(lines()) == 3 and ev(pg, "wp.querySelectorAll('.kwr path:not(.no)').length") == 3, lines())
        ev(pg, '(wClose(), __plus(11 * 60e3))'); time.sleep(.3); net['line'] = False; check('closed: nothing is asked', len(lines()) == 3); gauge(pg, 'coin'); time.sleep(.3); d = ev(pg, "[...wp.querySelectorAll('.kwr path')].map(p => [p.getAttribute('class'), p.getBBox().height])"); check('in an hour once more; no answer: a pale straight line', len(lines()) == 6 and d == [['no', 0]] * 3, [lines(), d])
        net['line'] = True; gauge(pg, 'coin'); gauge(pg, 'coin'); check('a refusal is not asked about again at once', len(lines()) == 6, lines()); ev(pg, '__plus(6 * 60e3)'); gauge(pg, 'coin'); gauge(pg, 'coin'); time.sleep(.3); check('but it is after five minutes', len(lines()) == 9 and ev(pg, "wp.querySelectorAll('.kwr path:not(.no)').length") == 3, lines())
        ev(pg, '__plus(-67 * 60e3)')

        # the coins
        asked.clear(); ev(pg, '__shown.length = 0'); enter(pg, 'ada', 'click'); waits(pg, "coins.includes('ADA') && !!wp.querySelector('[data-coin-row=ADA] path:not(.no)')", 'the coin'); t = TX(pg, '.kwr'); check('a new coin by the round button: in its place by the alphabet, one line asked; the caret in the empty field, no showing anew', t[0] == 'ADA0,5200вход не указан+2,0%×' and lines() == ['ADA'] and ev(pg, CARET) and ev(pg, "wp.querySelector('input').value") == '' and ev(pg, '__shown') == [], [t, lines(), ev(pg, '__shown')])
        enter(pg, 'zzz'); waits(pg, "/не нашёл/.test(wp.querySelector('.msg').textContent)", 'the answer'); check('a ticker that is not there: the word in red, what is typed stays', TX(pg, '.msg') == ['не нашёл ZZZ/USDT на Binance и Bybit'] and ev(pg, "wp.querySelector('input').value") == 'zzz' and CSS(pg, '.msg', 'color') == ['rgb(255, 114, 136)' if dark else 'rgb(184, 15, 46)'] and ev(pg, CARET), TX(pg, '.msg')); pg.keyboard.type('q'); check('mended: the word is gone', TX(pg, '.msg') == [''] and CSS(pg, '.msg', 'display') == ['none'])
        enter(pg, 'btc'); check('there already', TX(pg, '.msg') == ['BTC уже в списке']); pg.click('#wPop [data-x=ADA]'); check('the cross: the row is gone', waits(pg, "!coins.includes('ADA') && !wp.querySelector('[data-coin-row=ADA]')", 'the cross') and ev(pg, CARET) and waits(pg, "!pf.dirty.size", 'saved'))
        pg.fill('#wPop input', ''); pg.evaluate(POS, []); ev(pg, 'posSync()'); waits(pg, 'ps.loaded && !ps.busy', 'the file'); pg.click('#wPop [data-coin-row=BTC] b'); z = ev(pg, "(r => [wPos.hidden, document.elementFromPoint(r.right - 6, r.y + r.height / 2).closest('#wPos') === wPos, getComputedStyle(wPos).zIndex])(wPos.getBoundingClientRect())"); check('a click on a coin: its position, over the card', z == [False, True, '27'], z)
        pg.fill('#wPos [data-pos=in]', '88400'); pg.fill('#wPos [data-pos=sum]', '1200'); key(pg, 'Control+Enter', .3); check('the entry and the gain in the third line, not the sum', TX(pg, '[data-coin-row=BTC]') == ['BTC94 120вход 88 400, +6,5%+1,8%+78 $×'] and ev(pg, "wp.querySelector('.kwt').hidden"), TX(pg, '.kwr')); pg.click('#wPop [data-coin-row=SOL] b'); pg.fill('#wPos [data-pos=in]', '204'); pg.fill('#wPos [data-pos=sum]', '2000'); key(pg, 'Control+Enter', .4)
        check('two positions: «ИТОГО»', TX(pg, '.kwt') == ['ИТОГО−50 $'] and not ev(pg, "wp.querySelector('.kwt').hidden") and '1 200' not in ev(pg, 'wp.innerText'), TX(pg, '.kwt')); check('the exchange and the time', re.fullmatch(r'Binance · \d\d:\d\d', TX(pg, '.kwf')[0]), TX(pg, '.kwf')); print('       the coins with two gains, the total, the time:', ev(pg, 'wp.offsetHeight'), 'px')
        if SHOTS: pg.screenshot(path=f"{SHOTS}/{'dk' if dark else 'lt'}-coin-pos.png", timeout=30000)
        ev(pg, "(ps.mine.set('BTC', null), ps.mine.set('SOL', null), posSync())"); waits(pg, '!ps.busy && !ps.mine.size', 'the file')

        # the weather
        gauge(pg, 'wx'); ev(pg, '__shown.length = 0'); net['temp'] = 3; enter(pg, 'другой', 'click'); waits(pg, "wx.name === 'Другой' && !!wxNow && !wMsg", 'the town'); time.sleep(.2); r = [TX(pg, '.kwc'), TX(pg, '.kwn'), ev(pg, "document.querySelector('#kmGa [data-k=wx] text').textContent"), ev(pg, CARET), ev(pg, "wp.querySelector('input').value"), ev(pg, '__shown')]; check('another town: the window and the gauge, the caret in the empty field', r == [['Другой'], ['+3°'], '+3°', True, '', []], r)
        net['town'] = False; enter(pg, 'нигде'); waits(pg, "/не нашёл/.test(wp.querySelector('.msg').textContent)", 'the answer'); check('no such place: the town stays', TX(pg, '.msg') == ['такого места не нашёл'] and ev(pg, 'wx.name') == 'Другой'); net['town'] = True; pg.fill('#wPop input', '')
        pg.click('#wxGeo'); check('the browser refuses: the word', waits(pg, "/не дал геопозицию/.test(wp.querySelector('.msg').textContent)", 'the refusal')); ev(pg, '__geo = [55.1, 37.2]'); pg.click('#wxGeo'); check('the place by the browser', waits(pg, "wx.auto && wx.name === 'Здешний' && /Здешний/.test(wp.textContent)", 'the place') and TX(pg, '#wxGeo') == ['обновить место'] and ev(pg, CARET), TX(pg, '.kwg')); ev(pg, '__geo = null'); net['temp'] = -7
        ev(pg, "(window.__k = [wx, wxNow], wx = null, wxNow = null, wPaint())"); a = TX(pg, 'p'); ev(pg, "(wx = __k[0], wxBad = true, wPaint())"); b = TX(pg, 'p'); ev(pg, "(wxNow = __k[1], wxBad = false, wPaint())"); check('no town; no weather', [a, b] == [['город не указан'], ['погода недоступна']] , [a, b])

        # the meetings
        gauge(pg, 'meet'); ev(pg, '__shown.length = 0'); enter(pg, '15:30 Тайное название', 'click'); t = TX(pg, '.kwr'); check('a new meeting by the round button: in its place, the caret in the empty field', t[2] == '15:30Тайное название×' and len(t) == 4 and ev(pg, CARET) and ev(pg, "wp.querySelector('input').value") == '' and ev(pg, '__shown') == [], t); enter(pg, 'чушь'); check('not a meeting', TX(pg, '.msg') == ['формат: 10:30 название'])
        pg.fill('#wPop input', 'обед'); pg.click('#wPop .kws button >> text=17:00'); check('a half-hour: into the field', ev(pg, "wp.querySelector('input').value") == '17:00 обед' and ev(pg, CARET)); s = ev(pg, "[...wp.querySelectorAll('.kws button')].map(b => (b.disabled ? '-' : '') + b.textContent)"); check('the half-hours and the three from now, the taken ones dim', s[0] == '-11:30' and '-15:30' in s and '15:00' in s and s[-4:] == ['20:00', '+15 мин', '+30', '+1 ч'], s)
        attrs = "[...document.querySelectorAll('*')].flatMap(e => [...e.attributes].map(a => a.value)).concat(document.title, __log).filter(s => /Тайн/.test(s))"; check('a title is in no attribute and not in the console', ev(pg, attrs) == [], ev(pg, attrs)); pg.click('#wPop .kwr:nth-of-type(3) button'); check('the cross', [x[:5] for x in TX(pg, '.kwr')] == ['12:10', '14:25', '16:40'] and ev(pg, CARET), TX(pg, '.kwr'))
        pg.evaluate(MEET, [['10:00', 'Тайна 1'], ['11:30', 'Тайна 2'], ['13:45', 'Тайна 3'], ['14:00', 'Тайна 4']]); t = TX(pg, '.kwr'); check('now, to come, past', t == ['11:30Тайна 2сейчас×', '13:45Тайна 3через 2 ч×', '14:00Тайна 4×', '10:00Тайна 1прошла×'] and 'line-through' in CSS(pg, '.done time', 'textDecorationLine')[0], t); pg.evaluate(MEET, []); check('none', TX(pg, '.kw0') == ['на сегодня ничего']); pg.evaluate(MEET, THREE)
        ev(pg, '(wClose(), __shown.length = 0, wOpen("meet"))'); time.sleep(.5); pg.keyboard.type('12:00 на'); ev(pg, 'meetTick()'); check('a minute: what is typed stays, no showing anew', ev(pg, "wp.querySelector('input').value") == '12:00 на' and ev(pg, CARET) and ev(pg, '__shown') == ['kpMeet'], ev(pg, '__shown'))

        # how they close
        key(pg, 'Escape'); check('Esc: closed, the caret in the code', ev(pg, SHUT) and ev(pg, 'document.activeElement === ta')); gauge(pg, 'meet'); pg.mouse.click(600, 500); check('a click past it', ev(pg, SHUT))
        for what, a, z in (('the tree of files', 'ocToggle()', 'ocClose(true)'), ('the terminal', 'termToggle(true)', 'termToggle(false)'), ('git', 'gitToggle(true)', 'gitToggle(false)')):
            gauge(pg, 'coin'); pg.click('#wPop [data-coin-row=BTC] b'); up = not ev(pg, 'wPos.hidden'); ev(pg, a); ok = waits(pg, 'wp.hidden && wPos.hidden', what, 4); ev(pg, "wOpen('meet')"); time.sleep(.2); m = ev(pg, "!wp.hidden && wp.dataset.m === 'meet'"); ev(pg, 'wClose()'); ev(pg, z); time.sleep(.5); check(f'{what}: closed, the position too; the meetings open after it as before', up and ok and m, [up, ok, m])
        pg.evaluate(MEET, []); gauge(pg, 'coin'); pg.mouse.move(700, 870)   # no meeting near: its button blinks, as ever
        for _ in range(4):
            ev(pg, '__raf = 0'); time.sleep(2); r = ev(pg, "[__raf, document.getAnimations().filter(a => a.playState === 'running').length]")
            if r == [0, 0]: break
        check('open, at rest: no frames', r == [0, 0], r)

        # without the gauges, and the card of the tasks
        pg.evaluate(MEET, THREE); ev(pg, "wOpen('meet')"); pg.set_viewport_size({'width': 1440, 'height': 540}); ok = waits(pg, "!document.documentElement.classList.contains('km-ga')", 'a low window', 4); time.sleep(.3); r = [TX(pg, 'h3 span')[:1], ev(pg, 'wLook() === W_LOOK')]; check('a low window: the former look, at once', ok and r == [['встречи'], True], r); pg.set_viewport_size({'width': 1440, 'height': 900}); waits(pg, "document.documentElement.classList.contains('km-ga')", 'the gauges', 4); time.sleep(.3); check('high again: the new one', TX(pg, 'h3') == [] and len(TX(pg, '.kwr')) == 3)
        pg.set_viewport_size({'width': 1100, 'height': 700}); time.sleep(.6); r = ev(pg, BOX); check('1100×700: not lower than 62 px from the bottom, 290 px', near([r[3], r[1] - r[0], r[1]], [638, 290, 1100 - 259 - 700 * .03667]), r); pg.evaluate(MEET, [[f'{h}:{m:02d}', 'Тайна ' * 5] for h in range(12, 20) for m in (0, 20, 40)]); r = ev(pg, BOX + '.concat(wp.scrollHeight > wp.clientHeight)'); check('a long list: within the window, it scrolls inside', near(r[2:4], [62, 638]) and r[4], r); pg.evaluate(MEET, THREE); pg.set_viewport_size({'width': 1440, 'height': 900}); time.sleep(.6)
        ev(pg, "wOpen('task')"); r = ev(pg, "(c => [c.borderRadius, c.zIndex, c.width])(getComputedStyle(wp))"); check('the tasks: the same card (kamin_task.py)', r == ['23px', '26', '290px'], r); ev(pg, 'wClose()')
    ev(pg, 'setTheme(0)'); time.sleep(.6); ev(pg, "wOpen('meet')"); r = [TX(pg, 'h3 span')[:1], len(TX(pg, '.row')), TX(pg, '.kwr')]; check('an old theme: the former markup', r == [['встречи'], 3, []], r); asked.clear(); ev(pg, "(quotes.forEach(q => { q.lineAt = 0; }), wOpen('coin'))"); time.sleep(.3); check('and no lines are asked', lines() == [] and len(TX(pg, '.row')) == 3 and ev(pg, "getComputedStyle(wPos).zIndex") == '9', lines())
    check('no errors on the page', not pg.errs, pg.errs)
    stop(srv)
done('kamin_pop')
