# Н6: the price of a coin and the weather on the strip (js/scene/strip.js updateCoins, js/scene/weather.js wxLoad) when the network fails: one failed
# attempt keeps the last value, a failed one two periods after the last success (10 minutes for a coin, 30 for the weather), or with no success at all,
# puts «не работает» in its place; the next success, or the browser's 'online', puts the fresh value back. The network is played by the test, the clock moved.
#   python3 .claude/tests/strip_net.py
import json
from beacon_test import *

INIT_NET = """;(() => { const R = Date; let off = 0; window.__plus = min => { off += min * 60e3; };
  class D extends R { constructor(...a) { if (a.length) super(...a); else super(R.now() + off); } static now() { return R.now() + off; } }
  window.Date = D; localStorage.setItem('beacon-coins', '["BTC"]'); localStorage.setItem('beacon-wx', '{"lat":55.75,"lon":37.62,"name":"Город"}'); })()"""
net = {'up': True, 'price': 64000, 't': 5, 'asked': 0}
def answer(r):
    u = r.request.url; net['asked'] += 1
    if not net['up']: return r.abort()
    if 'open-meteo' in u: b = {'current': {'temperature_2m': net['t'], 'apparent_temperature': 1, 'weather_code': 0, 'wind_speed_10m': 2, 'is_day': 1}}
    elif 'binance' in u: b = {'lastPrice': str(net['price']), 'priceChangePercent': '1.5'}
    else: return r.abort()
    r.fulfill(status=200, content_type='application/json', headers={'Access-Control-Allow-Origin': '*'}, body=json.dumps(b))
def opened(br, url):
    ctx = page(br, url, INIT_NET).context; ctx.route(lambda u: 'binance' in u or 'bybit' in u or 'open-meteo' in u, answer)
    pg = ctx.pages[0]; pg.reload(); ready(pg); return pg
def coin(pg): return pg.evaluate("$('coins').querySelector('.cp').innerText.replace(/\\s+/g, ' ').trim()")
def wx(pg): return pg.evaluate("$('wxBtn').textContent")
def tries(pg, plus): pg.evaluate("async m => { __plus(m); await Promise.all([updateCoins(), wxLoad()]); }", plus); time.sleep(.5)

binary = build(); srv = start(binary, project(), cwd=REPO)
with browser() as br:
    pg = opened(br, srv.url)
    check('the network is there: the price and the weather', waits(pg, "/64 000/.test($('coins').textContent) && /\\+5°/.test($('wxBtn').textContent)", 'values'), (coin(pg), wx(pg)))
    net['up'] = False
    tries(pg, 5); check('one failed attempt: the last price stays', '64 000' in coin(pg), coin(pg)); check('one failed attempt: the last weather stays', '+5°' in wx(pg), wx(pg))
    tries(pg, 5); check('10 minutes without a price: «не работает», no old price', coin(pg) == 'не работает', coin(pg)); check('10 minutes: the weather is still the last one', '+5°' in wx(pg), wx(pg))
    pg.evaluate("wOpen('coin')"); check('the list says it too', 'не работает' in pg.inner_text('#wPop') and '64 000' not in pg.inner_text('#wPop'), pg.inner_text('#wPop')); pg.evaluate("wOpen('wx')")
    tries(pg, 20); check('30 minutes without the weather: «погода не работает»', wx(pg) == 'погода не работает', wx(pg)); check('and the open window has no old weather', '+5°' not in pg.inner_text('#wPop'), pg.inner_text('#wPop')); pg.evaluate('wClose()')
    pg.evaluate('wxPaint()'); check('painted again: still the error', wx(pg) == 'погода не работает', wx(pg))
    net.update(up=True, price=65000, t=7); pg.evaluate("window.dispatchEvent(new Event('online'))")
    check('the network is back: fresh values at once', waits(pg, "/65 000/.test($('coins').textContent) && /\\+7°/.test($('wxBtn').textContent)", 'fresh', 4), (coin(pg), wx(pg)))
    check('and no word of the error is left', 'не работает' not in pg.inner_text('#strip') and pg.evaluate("$('coins').querySelector('.cs').classList.contains('live')"))
    check('no errors on the page', not pg.errs, pg.errs); pg.context.close()

    net['up'] = False; pg = opened(br, srv.url)
    check('no success at all: «не работает» after the first attempt', waits(pg, "/не работает/.test($('coins').textContent) && $('wxBtn').textContent === 'погода не работает'", 'errors', 6), (coin(pg), wx(pg)))
    net['up'] = True; pg.evaluate("Object.defineProperty(document, 'hidden', { get: () => true, configurable: true })"); net['asked'] = 0
    pg.evaluate("window.dispatchEvent(new Event('online'))"); time.sleep(1); check('a hidden tab asks for nothing', net['asked'] == 0, net['asked'])
    pg.evaluate("delete document.hidden; document.dispatchEvent(new Event('visibilitychange'))")
    check('seen again: fresh values', waits(pg, "/65 000/.test($('coins').textContent) && /\\+7°/.test($('wxBtn').textContent)", 'fresh', 4), (coin(pg), wx(pg)))
    check('no errors on the second page', not pg.errs, pg.errs)
stop(srv); done('strip_net')
