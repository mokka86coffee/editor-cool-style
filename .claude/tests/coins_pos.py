# Positions of the coins (js/scene/strip.js posSync, posCalc, posTotal; coins.go): the price of entry and the sum typed in the window of the coins, what it is
# worth now and the gain in the strip, the total, kept in HOME/.beacon/coins.json and not in the browser. The rates are played by the test.
#   python3 .claude/tests/coins_pos.py       COINS_SHOTS=<folder>: coins-win.png and coins-strip.png
import json, stat
from beacon_test import *

INIT_COINS = "localStorage.getItem('beacon-coins') || localStorage.setItem('beacon-coins', '[\"BTC\",\"ETH\",\"SOL\"]');"
rate = {'BTC': 66000, 'ETH': 1800, 'SOL': 150}; asked = []
def answer(r):
    u = r.request.url; asked.append(u); t = re.search(r'symbol=([A-Z]+)USDT', u)
    if not t or t.group(1) not in rate or 'data-api' not in u: return r.abort()
    r.fulfill(status=200, content_type='application/json', headers={'Access-Control-Allow-Origin': '*'}, body=json.dumps({'lastPrice': str(rate[t.group(1)]), 'priceChangePercent': '1.5'}))
def opened(br, url):
    ctx = page(br, url, INIT_COINS, keep=True).context; ctx.route(lambda u: 'binance' in u or 'bybit' in u, answer)
    pg = ctx.pages[0]; ready(pg); wait(pg, 'pf.loaded', 'the settings', 20); pg.reload(); ready(pg);   # the page may load itself again once, with the settings of the file (store.js prefLoad)
    waits(pg, "document.querySelectorAll('#coins .cs.live').length >= 3", 'rates'); return pg
flat = lambda s: re.sub(r'\s+', ' ', s).strip()
def slide(pg, t): return flat(pg.evaluate("t => { const e = document.querySelector(`#coins .cs[data-t=\"${t}\"] .cp`); return e ? [...e.childNodes].map(n => n.innerText || n.textContent).join(' ') : ''; }", t))
def sign(pg, t): return pg.evaluate("t => document.querySelector(`#coins .cs[data-t=\"${t}\"] em`).className", t)
def field(t, f): return f'#wPop input[data-coin="{t}"][data-pos="{f}"]'
def put(pg, t, f, v, end='Enter'): pg.fill(field(t, f), v); pg.press(field(t, f), end); time.sleep(.3)
def turn(pg, t): pg.evaluate("t => { for (let i = 0; i < 9 && !document.querySelector(`#coins .cs.is-on[data-t=\"${t}\"]`); i++) coinNext(); }", t); time.sleep(3.2)
def win(pg): return flat(pg.inner_text('#wPop'))
def color(pg, sel): return pg.evaluate("s => getComputedStyle(document.querySelector(s)).color", sel)

home = tempfile.mkdtemp(prefix='home-', dir=TMP); FILE = os.path.join(home, '.beacon', 'coins.json')
def kept():
    try: return {o['t']: o for o in json.load(open(FILE))}
    except FileNotFoundError: return {}
binary = build(); srv = start(binary, project(), cwd=REPO, home=home)
with browser() as br:
    pg = opened(br, srv.url)
    check('no position: the rate and the day, as before', slide(pg, 'BTC') == '$ 66 000 +1,5%', slide(pg, 'BTC'))
    pg.evaluate("wOpen('coin')")
    if not check('two empty fields for every coin', waits(pg, "document.querySelectorAll('#wPop input[data-pos]').length === 6", 'fields', 4)): done('coins_pos')
    check('no total without a position', 'итого' not in win(pg).lower() and not os.path.exists(FILE), win(pg))
    put(pg, 'BTC', 'in', '60 000', 'Tab')
    check('Tab goes on to the sum', pg.evaluate("document.activeElement.dataset.coin + document.activeElement.dataset.pos") == 'BTCsum')
    check('one field alone is no position, but it is kept', slide(pg, 'BTC') == '$ 66 000 +1,5%' and kept().get('BTC') == {'t': 'BTC', 'in': 60000}, (slide(pg, 'BTC'), kept()))
    put(pg, 'BTC', 'sum', '1000,50')
    check('the strip: what it is worth now, the gain in $ and %', slide(pg, 'BTC') == '$ 1 101 +100,05 $ +10,0%', slide(pg, 'BTC'))
    check('a gain is green', 'up' in sign(pg, 'BTC'), sign(pg, 'BTC'))
    check('the rate stays in the hint', '66 000' in pg.evaluate("() => document.querySelector('#coins .cs[data-t=BTC]').title.replace(/\\s/g, ' ')"))
    check('one position: no «ИТОГО» in the strip, the line is in the window', slide(pg, 'ИТОГО') == '' and 'итого' in win(pg).lower(), win(pg))
    put(pg, 'ETH', 'in', '2000.0'); put(pg, 'ETH', 'sum', '500')
    check('a loss: minus and red', slide(pg, 'ETH') == '$ 450,00 −50,00 $ −10,0%' and 'dn' in sign(pg, 'ETH'), slide(pg, 'ETH'))
    check('green and red are the colours of the day', color(pg, '#coins .cs[data-t=BTC] em') == 'rgb(95, 211, 138)' and color(pg, '#coins .cs[data-t=ETH] em') == 'rgb(255, 138, 92)')
    check('two positions: «ИТОГО» in the strip', slide(pg, 'ИТОГО') == '$ 1 551 +50,05 $ +3,3%', slide(pg, 'ИТОГО'))
    tot = flat(pg.inner_text('#wPop .tot')); check('the total in the window: put in, now, the gain', all(x in tot for x in ('1 501 $', '1 551 $', '+50,05 $', '+3,3%')), tot)
    check('a coin with empty fields is as before', slide(pg, 'SOL') == '$ 150,00 +1,5%', slide(pg, 'SOL'))
    check('the file: numbers, only for the owner', kept() == {'BTC': {'t': 'BTC', 'in': 60000, 'sum': 1000.5}, 'ETH': {'t': 'ETH', 'in': 2000, 'sum': 500}} and stat.S_IMODE(os.stat(FILE).st_mode) == 0o600, kept())
    check('nothing of it in the browser', '1000.5' not in pg.evaluate("JSON.stringify([localStorage, sessionStorage])") and not any('1000' in u or '60000' in u for u in asked))
    if os.environ.get('COINS_SHOTS'):
        key(pg, 'Escape'); pg.evaluate("setTheme(THEMES.findIndex(t => t[0] === 'планета')); $('pal').hidden = true; wOpen('coin')"); time.sleep(3); shot(pg, 'COINS_SHOTS', 'coins-win.png')
    put(pg, 'SOL', 'sum', 'abc'); check('not a number: a word about it, nothing kept', 'число' in win(pg) and 'SOL' not in kept(), win(pg))
    put(pg, 'SOL', 'sum', '0'); check('zero is no sum', 'SOL' not in kept(), kept()); put(pg, 'SOL', 'sum', ''); check('the field empty again: the word is gone', 'число' not in win(pg), win(pg))
    for v in ('60,000', '1,00.5', '1,234,567'):
        put(pg, 'SOL', 'sum', v); check(f'{v}: not taken, marked as wrong', 'SOL' not in kept() and 'no' in pg.get_attribute(field('SOL', 'sum'), 'class'), kept())
    why = lambda: pg.evaluate("() => { const i = document.querySelector('#wPop input[data-coin=SOL][data-pos=sum]'), w = i.closest('.pos').querySelector('.why'); return [w && w.offsetParent ? w.innerText : '', i.title]; }")
    for v, whole, frac in (('2,345', '2345', '2.345'), ('60,000', '60000', '60.000')):
        put(pg, 'SOL', 'sum', v); h = why(); check(f'{v}: the hint by the field says what to type', all(v in x and whole in x and frac in x for x in h) and 'например' not in win(pg), (h, win(pg)))
    pg.evaluate("updateCoins()"); time.sleep(.5); check('a new rate leaves the hint', '60000' in why()[0], why())
    for v, n in (('2345', 2345), ('2.345', 2.345)):
        put(pg, 'SOL', 'sum', '2,345'); put(pg, 'SOL', 'sum', v); check(f'{v}, as the hint says: kept, the hint is gone', kept().get('SOL', {}).get('sum') == n and why() == ['', ''], (kept(), why()))
    put(pg, 'SOL', 'sum', 'abc'); check('not a number: no hint about thousands', why() == ['', ''], why())
    put(pg, 'SOL', 'sum', '')
    for v, n in (('1,000.50', 1000.5), ('1.000,50', 1000.5), ('1,234,567.5', 1234567.5), ('60\u00a0000', 60000), ('0,125', .125), ('1000,5', 1000.5), ('1.000', 1), ('2.345', 2.345)):
        put(pg, 'SOL', 'sum', v); check(f'{v} is {n}', kept().get('SOL', {}).get('sum') == n and pg.evaluate("!document.querySelector('#wPop input.no')"), kept())
    put(pg, 'SOL', 'sum', '1,1250'); pg.focus(field('SOL', 'sum')); pg.evaluate("posTake(document.activeElement)")
    check('a kept 1,125 is not called wrong when the field is left as it is', kept()['SOL']['sum'] == 1.125 and pg.evaluate("!document.querySelector('#wPop input.no')"))
    put(pg, 'SOL', 'sum', '')
    rate['BTC'] = 54000; pg.fill(field('SOL', 'in'), '12'); pg.evaluate("updateCoins()")
    check('a new rate: counted again', waits(pg, "/−10,0%/.test(document.querySelector('#coins .cs[data-t=BTC] em').textContent)", 'rate', 4) and slide(pg, 'BTC') == '$ 900,45 −100,05 $ −10,0%', slide(pg, 'BTC'))
    time.sleep(.3); check('and the total with it', slide(pg, 'ИТОГО') == '$ 1 350 −150,05 $ −10,0%', slide(pg, 'ИТОГО'))
    check('a field being typed in is left alone', pg.input_value(field('SOL', 'in')) == '12' and pg.evaluate("document.activeElement.dataset.coin") == 'SOL')
    pg.keyboard.press('Escape'); time.sleep(.4); check('Esc closes the window and keeps what was typed', pg.evaluate("wp.hidden") and kept().get('SOL') == {'t': 'SOL', 'in': 12}, kept())
    if os.environ.get('COINS_SHOTS'):
        rate['BTC'] = 66000; pg.evaluate("updateCoins()"); time.sleep(.5); turn(pg, 'ИТОГО'); shot(pg, 'COINS_SHOTS', 'coins-strip-total.png')
        turn(pg, 'BTC'); shot(pg, 'COINS_SHOTS', 'coins-strip.png'); rate['BTC'] = 54000; pg.evaluate("updateCoins()"); time.sleep(.5)
    check('no errors', not pg.errs, pg.errs); pg.context.close()

    pg = opened(br, srv.url)
    check('after a reload, in another browser: the same', waits(pg, "/−10,0%/.test(document.querySelector('#coins .cs[data-t=BTC] em').textContent)", 'kept', 4) and slide(pg, 'ИТОГО') == '$ 1 350 −150,05 $ −10,0%', slide(pg, 'ИТОГО'))
    key(pg, 'Escape'); pg.click('#coins'); waits(pg, "document.querySelector('#wPop [data-pos]')", 'fields', 4); check('the fields hold it', flat(pg.input_value(field('BTC', 'sum'))) == '1 000,5' and flat(pg.input_value(field('BTC', 'in'))) == '60 000', pg.input_value(field('BTC', 'sum')))
    pg.evaluate("quotes.get('ETH').bad = true; posShow()")
    check('no rate of one coin: no half total', 'ETH' in flat(pg.inner_text('#wPop .tot')) and slide(pg, 'ИТОГО').endswith('не работает'), (flat(pg.inner_text('#wPop .tot')), slide(pg, 'ИТОГО')))
    pg.evaluate("quotes.get('ETH').bad = false; posShow()")
    put(pg, 'ETH', 'in', ''); put(pg, 'ETH', 'sum', '')
    check('emptied: the rate again, no «ИТОГО», gone from the file', slide(pg, 'ETH') == '$ 1 800 +1,5%' and slide(pg, 'ИТОГО') == '' and 'ETH' not in kept(), (slide(pg, 'ETH'), kept()))
    pg.click('#wPop [data-x=BTC]'); time.sleep(.5); check('a coin off the list is not in the total, its position stays in the file', 'итого' not in win(pg).lower() and 'BTC' in kept(), win(pg))
    # a server that does not answer the op: the fields are hidden, the rest works
    pg.evaluate("ps.loaded = false; ps.at.clear(); wClose(); { const k = keptCall; keptCall = (p, ...a) => p === '/coins' ? Promise.reject(new Error('unknown op')) : k(p, ...a); } 0")
    pg.evaluate("wOpen('coin')"); time.sleep(.3); check('no answer of the server: no fields, the list works', pg.locator('#wPop input').count() == 1 and '150,00 $' in win(pg), win(pg))
    check('no errors on the second page', not pg.errs, pg.errs)
    pg.context.close(); pg = opened(br, srv.url); pg.evaluate("wOpen('coin')"); waits(pg, "document.querySelector('#wPop [data-pos]')", 'fields', 4)
    # on a page of its own: Chromium driven by Playwright types nothing more after Alt+M pressed in a field of this window
    pg.fill(field('SOL', 'sum'), '77'); pg.keyboard.press('Alt+m'); time.sleep(.5)
    check('Alt+M opens the meetings and keeps what was typed', pg.evaluate("wp.dataset.m") == 'meet' and kept().get('SOL', {}).get('sum') == 77, kept())
    check('no errors on the third page', not pg.errs, pg.errs)
stop(srv); done('coins_pos')
