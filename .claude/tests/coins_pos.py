# Positions of the coins (js/scene/strip.js posSync, posCalc, posTotal; coins.go): the price of entry and the sum typed in the window of a coin (a click on it in the list), the gain
# in the strip, the total, kept in HOME/.beacon/coins.json and not in the browser. The rates are played by the test.
#   python3 .claude/tests/coins_pos.py       COINS_SHOTS=<folder>: coins-win.png (the window of a position), coins-list.png, coins-strip.png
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
    waits(pg, "document.querySelectorAll('#coins .cs.live').length >= 3", 'rates'); pg.evaluate("$('pal').hidden = true"); return pg   # no file is open: the list of files is, over the scene
flat = lambda s: re.sub(r'\s+', ' ', s).strip()
def slide(pg, t): return flat(pg.evaluate("t => { const e = document.querySelector(`#coins .cs[data-t=\"${t}\"] .cp`); return e ? [...e.children].filter(n => getComputedStyle(n).display !== 'none').map(n => n.innerText || n.textContent).join(' ') : ''; }", t))
def big(pg, t): return pg.evaluate("t => { const e = document.querySelector(`#coins .cs[data-t=\"${t}\"] .cg`); return e ? [e.classList.contains('up') ? 'up' : 'dn', e.textContent] : null; }", t)   # the number by the name
def field(f): return f'#wPos input[data-pos="{f}"]'
def shut(pg): return pg.evaluate("$('wPos').hidden")
def openp(pg, t):
    if not shut(pg): key(pg, 'Escape')
    if pg.evaluate("wp.hidden || wp.dataset.m !== 'coin'"): pg.evaluate("wOpen('coin')")
    waits(pg, 'ps.loaded && !ps.busy', 'the file', 4); pg.click(f'#wPop [data-coin-row={t}] .k')
def put(pg, t, end='Control+Enter', **v):
    openp(pg, t)
    for f, x in v.items(): pg.fill(field({'i': 'in', 's': 'sum'}[f]), x)
    pg.click('#wPos button') if end == 'click' else pg.keyboard.press(end); time.sleep(.3)
def why(pg): return pg.inner_text('#wPos .why') if not shut(pg) else ''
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
    check('no position: the rate and the day, as before', slide(pg, 'BTC') == '$ 66 000 +1,5%' and big(pg, 'BTC') is None, slide(pg, 'BTC'))
    pg.evaluate("wOpen('coin')"); waits(pg, 'ps.loaded && !ps.busy', 'the file', 4)
    check('the list: only the field of the ticker, no total', pg.locator('#wPop input').count() == 1 and 'итого' not in win(pg).lower() and not os.path.exists(FILE), win(pg))
    if not check('a click on a coin has its window', pg.locator('#wPos').count() == 1 and (openp(pg, 'BTC') or not shut(pg))): done('coins_pos')
    box = pg.evaluate("() => { const r = $('wPos').getBoundingClientRect(); return [r.left + r.width / 2 - innerWidth / 2, r.top + r.height / 2 - innerHeight / 2, r.width]; }")
    check('in the middle of the screen', abs(box[0]) < 3 and abs(box[1]) < 3 and 380 <= box[2] <= 440, box)
    check('large: the fields 20 px and more, the words 14', pg.evaluate("[...$('wPos').querySelectorAll('input')].every(i => parseFloat(getComputedStyle(i).fontSize) >= 20 && parseFloat(getComputedStyle(i.parentNode).fontSize) >= 14)"))
    check('the ticker, two empty fields, the button, nothing else', flat(pg.inner_text('#wPos')) == 'BTC точка входа сумма Сохранить' and pg.evaluate("[...$('wPos').querySelectorAll('input')].map(i => i.value).join()") == ',', pg.inner_text('#wPos'))
    act = lambda: pg.evaluate("document.activeElement.dataset.pos || document.activeElement.type"); seen = [act()]
    for _ in range(3): key(pg, 'Tab'); seen.append(act())
    check('the first field has the focus, Tab goes round', seen == ['in', 'sum', 'submit', 'in'], seen)
    pg.fill(field('in'), '777'); key(pg, 'Escape'); check('Esc closes it, not the list, and saves nothing', shut(pg) and not pg.evaluate('wp.hidden') and not os.path.exists(FILE) and not pg.evaluate('ps.mine.size'))
    openp(pg, 'BTC'); check('and it is not there the next time', pg.input_value(field('in')) == ''); pg.fill(field('in'), '777'); pg.mouse.click(5, 300); time.sleep(.3)
    check('a click past it: the same', shut(pg) and not pg.evaluate('wp.hidden') and not os.path.exists(FILE) and not pg.evaluate('ps.mine.size'))
    put(pg, 'BTC', 'click', i='60 000')
    check('one field alone is no position, but the button keeps it', shut(pg) and big(pg, 'BTC') is None and kept().get('BTC') == {'t': 'BTC', 'in': 60000}, (slide(pg, 'BTC'), kept()))
    put(pg, 'BTC', 'Control+Enter', s='1000,50'); check('Ctrl+Enter saves and closes', shut(pg) and kept().get('BTC', {}).get('sum') == 1000.5, kept())
    check('the strip: the gain in whole $ by the name, green; the rate and the day under it as before', big(pg, 'BTC') == ['up', '+100$'] and slide(pg, 'BTC') == '$ 66 000 +1,5%', (big(pg, 'BTC'), slide(pg, 'BTC')))
    hk = pg.evaluate("(() => { const h = q => parseFloat(getComputedStyle(document.querySelector('#coins .cs[data-t=BTC] ' + q)).fontSize); return h('.cg') / h('.cb:not(.cg)'); })()")
    check('the gain is much lower than the name of the coin', .30 <= hk <= .40, hk)
    gap = pg.evaluate("(() => { const s = document.createElement('div'); s.innerHTML = '<div class=\"cb cg up\" style=\"font-size:34px\"><span>1</span><span class=\"th\">2</span></div>'; document.body.append(s); const r = parseFloat(getComputedStyle(s.querySelector('.th')).marginLeft) / s.querySelector('span').getBoundingClientRect().width; s.remove(); return r; })()")
    check('thousands are apart by about half a digit', .4 <= gap <= .75, gap)
    check('no positions in the hint', 'вход' not in pg.evaluate("document.querySelector('#coins .cs[data-t=BTC]').title"))
    check('one position: no «ИТОГО» in the strip', slide(pg, 'ИТОГО') == '')
    put(pg, 'ETH', 'Meta+Enter', i='2000.0', s='500'); check('Cmd+Enter saves and closes', shut(pg) and 'ETH' in kept(), kept())
    check('a loss: minus and red', big(pg, 'ETH') == ['dn', '−50$'] and slide(pg, 'ETH') == '$ 1 800 +1,5%', (big(pg, 'ETH'), slide(pg, 'ETH')))
    check('two positions: «ИТОГО», the gain by the name and in white under it, no cents', big(pg, 'ИТОГО') == ['up', '+50$'] and slide(pg, 'ИТОГО') == '+$ 50' and color(pg, '#coins .cs[data-t=ИТОГО] .v') == 'rgb(242, 245, 247)', (big(pg, 'ИТОГО'), slide(pg, 'ИТОГО')))
    pg.evaluate("window.__cg = document.querySelector('#coins .cs[data-t=BTC] .cg').firstChild"); rate['BTC'] = 66001; pg.evaluate("updateCoins()"); waits(pg, "/66 001/.test($('coins').textContent)", 'rate', 4)
    check('the same whole number is not drawn again', pg.evaluate("__cg.isConnected") and slide(pg, 'BTC').startswith('$ 66 001'), slide(pg, 'BTC')); rate['BTC'] = 66000; pg.evaluate("updateCoins()")
    check('the list: the coins and their rates as before, nothing of the positions', win(pg).endswith('BTC 66 000 $ Binance × ETH 1 800 $ Binance × SOL 150,00 $ Binance ×') and pg.evaluate("wp.offsetWidth") <= 380, win(pg))
    check('a coin with empty fields is as before', slide(pg, 'SOL') == '$ 150,00 +1,5%', slide(pg, 'SOL'))
    check('the file: numbers, only for the owner', kept() == {'BTC': {'t': 'BTC', 'in': 60000, 'sum': 1000.5}, 'ETH': {'t': 'ETH', 'in': 2000, 'sum': 500}} and stat.S_IMODE(os.stat(FILE).st_mode) == 0o600, kept())
    check('nothing of it in the browser', '1000.5' not in pg.evaluate("JSON.stringify([localStorage, sessionStorage])") and not any('1000' in u or '60000' in u for u in asked))
    if os.environ.get('COINS_SHOTS'):
        key(pg, 'Escape'); pg.evaluate("setTheme(THEMES.findIndex(t => t[0] === 'планета')); $('pal').hidden = true; wOpen('coin')"); time.sleep(3); shot(pg, 'COINS_SHOTS', 'coins-list.png'); openp(pg, 'BTC'); shot(pg, 'COINS_SHOTS', 'coins-win.png')
    put(pg, 'SOL', s='abc'); check('not a number: a word about it, nothing kept, the window stays', 'число' in why(pg) and 'SOL' not in kept(), why(pg))
    put(pg, 'SOL', s='0'); check('zero is no sum', 'число' in why(pg) and 'SOL' not in kept(), kept())
    put(pg, 'SOL', i='12', s='abc'); check('one wrong field: the other is not saved either', 'SOL' not in kept(), kept())
    for v in ('60,000', '1,00.5', '1,234,567'):
        put(pg, 'SOL', s=v); check(f'{v}: not taken, marked as wrong', 'SOL' not in kept() and 'no' in pg.get_attribute(field('sum'), 'class') and why(pg), kept())
    for v, whole, frac in (('2,345', '2345', '2.345'), ('60,000', '60000', '60.000')):
        put(pg, 'SOL', 'click', s=v); h = why(pg); check(f'{v}: the hint says what to type', v in h and whole in h and frac in h and 'например' not in h, h)
    pg.evaluate("updateCoins()"); time.sleep(.5); check('a new rate leaves the hint and the field', '60000' in why(pg) and pg.input_value(field('sum')) == '60,000', why(pg))
    for v, n in (('2345', 2345), ('2.345', 2.345), ('1,000.50', 1000.5), ('1.000,50', 1000.5), ('1,234,567.5', 1234567.5), ('60\u00a0000', 60000), ('0,125', .125), ('1000,5', 1000.5), ('1.000', 1)):
        put(pg, 'SOL', s=v); check(f'{v} is {n}', shut(pg) and kept().get('SOL', {}).get('sum') == n, kept())
    put(pg, 'SOL', s='1,1250'); put(pg, 'SOL')
    check('a kept 1,125 is not called wrong when the field is left as it is', shut(pg) and kept()['SOL']['sum'] == 1.125, kept())
    put(pg, 'SOL', i='12', s='')
    rate['BTC'] = 54000; pg.evaluate("updateCoins()")
    check('a new rate: counted again', waits(pg, "/−100/.test(document.querySelector('#coins .cs[data-t=BTC] .cg').textContent)", 'rate', 4) and big(pg, 'BTC') == ['dn', '−100$'] and slide(pg, 'BTC') == '$ 54 000 +1,5%', slide(pg, 'BTC'))
    time.sleep(.3); check('and the total with it, a loss is red', slide(pg, 'ИТОГО') == '−$ 150' and big(pg, 'ИТОГО') == ['dn', '−150$'], slide(pg, 'ИТОГО'))
    key(pg, 'Escape'); check('Esc again closes the list', pg.evaluate('wp.hidden') and kept().get('SOL') == {'t': 'SOL', 'in': 12}, kept())
    if os.environ.get('COINS_SHOTS'):
        rate['BTC'] = 66000; pg.evaluate("updateCoins()"); time.sleep(.5); turn(pg, 'ИТОГО'); shot(pg, 'COINS_SHOTS', 'coins-strip-total.png')
        turn(pg, 'BTC'); shot(pg, 'COINS_SHOTS', 'coins-strip.png'); rate['BTC'] = 54000; pg.evaluate("updateCoins()"); time.sleep(.5)
    check('no errors', not pg.errs, pg.errs); pg.context.close()

    pg = opened(br, srv.url)
    check('after a reload, in another browser: the same', waits(pg, "/−100/.test(document.querySelector('#coins .cs[data-t=BTC] .cg').textContent)", 'kept', 4) and slide(pg, 'ИТОГО') == '−$ 150', slide(pg, 'ИТОГО'))
    key(pg, 'Escape'); pg.click('#coins'); openp(pg, 'BTC'); check('the fields hold it', flat(pg.input_value(field('sum'))) == '1 000,5' and flat(pg.input_value(field('in'))) == '60 000', pg.input_value(field('sum'))); key(pg, 'Escape')
    pg.evaluate("quotes.get('ETH').bad = true; posShow()")
    check('no rate of one coin: no half total', slide(pg, 'ИТОГО') == slide(pg, 'ETH') == 'не работает' and big(pg, 'ИТОГО') is None and big(pg, 'ETH') is None, slide(pg, 'ИТОГО'))
    pg.evaluate("quotes.get('ETH').bad = false; posShow()")
    put(pg, 'ETH', 'click', i='', s='')
    check('emptied: no number, no «ИТОГО», gone from the file', big(pg, 'ETH') is None and slide(pg, 'ETH') == '$ 1 800 +1,5%' and slide(pg, 'ИТОГО') == '' and 'ETH' not in kept(), (slide(pg, 'ETH'), kept()))
    pg.click('#wPop [data-x=BTC]'); time.sleep(.5); check('× takes the coin off and opens no window, its position stays in the file', shut(pg) and pg.locator('#wPop [data-coin-row=BTC]').count() == 0 and 'BTC' in kept(), win(pg))
    # a server that does not answer the op: no window (empty fields saved would erase a position not seen), the rest works
    pg.evaluate("ps.loaded = false; ps.at.clear(); wClose(); { const k = keptCall; keptCall = (p, ...a) => p === '/coins' ? Promise.reject(new Error('unknown op')) : k(p, ...a); } 0")
    pg.evaluate("wOpen('coin')"); time.sleep(.3); pg.click('#wPop [data-coin-row=SOL] .k'); time.sleep(.3)
    check('no answer of the server: no window, a word about it, the list works', shut(pg) and 'нет ответа' in win(pg) and '150,00 $' in win(pg), win(pg))
    check('no errors on the second page', not pg.errs, pg.errs)
    pg.context.close(); pg = opened(br, srv.url); openp(pg, 'SOL')
    pg.fill(field('sum'), '77'); key(pg, 'Meta+p'); check('no key of the editor fires in the window', pg.evaluate("$('pal').hidden") and not shut(pg))
    pg.keyboard.press('Alt+m'); time.sleep(.5)
    check('Alt+M opens the meetings, what was typed is not saved', pg.evaluate("wp.dataset.m") == 'meet' and shut(pg) and 'sum' not in kept().get('SOL', {}), kept())
    check('no errors on the third page', not pg.errs, pg.errs)
    # D500: ten coins in the list, the eleventh is refused
    pg.evaluate("wOpen('coin')"); waits(pg, 'ps.loaded && !ps.busy', 'the file', 4)
    more = ['AVAX', 'LINK', 'DOGE', 'PEPE', 'RIVER', 'STRK', 'TIAUS', 'WBTC', 'NEAR']; rate.update({t: 123456 for t in more})
    def add(t): pg.fill('#wPop form input', t); pg.press('#wPop form input', 'Enter'); time.sleep(.6)
    count = lambda: pg.evaluate("coins.length")
    for t in more:
        if count() >= 10: break
        add(t)
    check('the 9th and the 10th coin are added', count() == 10 and pg.locator('#wPop [data-coin-row]').count() == 10, (count(), win(pg)))
    over = next(t for t in more if not pg.evaluate("t => coins.includes(t)", t)); add(over)
    check('the 11th: refused with a word', count() == 10 and 'не больше десяти, строка не резиновая' in win(pg), (count(), win(pg)))
    check('the list of ten is inside the screen', pg.evaluate("wp.getBoundingClientRect().top >= 0"), pg.evaluate("wp.getBoundingClientRect().top"))
    time.sleep(1.5); pg.context.close(); pg = opened(br, srv.url)
    check('after a reload: ten', pg.evaluate("coins.length") == 10, pg.evaluate("coins.length"))
    # by the alphabet wherever they are shown; the kept list stays in the order of adding
    rate.update(BTC=66000, AT=1, STRK=1, RIVER=5); pg.evaluate("(coins = [], lsSet('beacon-coins', coins), paintCoins())"); waits(pg, '!pf.dirty.size', 'saved', 4)
    pg.evaluate("wOpen('coin')"); waits(pg, 'ps.loaded && !ps.busy', 'the file', 4)
    for t in ('BTC', 'AT', 'STRK', 'RIVER'): add(t)
    AZ = ['AT', 'BTC', 'RIVER', 'STRK']; rows = "[...wp.querySelectorAll('[data-coin-row]')].map(e => e.dataset.coinRow)"; slides = "[...document.querySelectorAll('#coins .cs')].map(e => e.dataset.t).filter(t => t !== TOTAL)"
    check('added as B, A, S, R: the window by the alphabet', pg.evaluate(rows) == AZ, pg.evaluate(rows)); check('the strip by the alphabet', pg.evaluate(slides) == AZ, pg.evaluate(slides))
    check('the kept list is not sorted anew', pg.evaluate("lsGet('beacon-coins', null)") == ['BTC', 'AT', 'STRK', 'RIVER'], pg.evaluate("lsGet('beacon-coins', null)"))
    pg.evaluate("(wClose(), setTheme(THEMES.findIndex(t => t[0] === 'светлая камин')))"); time.sleep(1); pg.evaluate("wOpen('coin')"); time.sleep(.3)
    check('«камин»: the window by the alphabet', pg.evaluate("wp.querySelectorAll('.kwr').length") == 4 and pg.evaluate(rows) == AZ, pg.evaluate(rows))
    face = lambda: pg.evaluate("document.querySelector('#kmGa [data-k=coin]').textContent"); rate['AT'] = 2; pg.evaluate('updateCoins()'); time.sleep(.5)
    check('the gauge: the first by the alphabet', 'AT' in face() and 'BTC' not in face(), face())
    check('no errors with ten', not pg.errs, pg.errs)
stop(srv); done('coins_pos')
