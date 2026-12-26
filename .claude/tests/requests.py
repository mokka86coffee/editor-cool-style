# З16, step 4: the window of requests (web/js/tools/requests.js): the list, a pasted cURL, edits kept by themselves, the headers with their values
# covered, nothing at rest. Only made-up data; no request leaves the page: only the ops reqs, reqssave and reqcurl (over SSH POST /reqs to the page's own address).
#   python3 .claude/tests/requests.py        REQ_SHOTS=<folder>: pictures of the states 1, 2, 7 and 8 of the owner's mock-up
import json, stat
from beacon_test import *

PROBE = open(os.path.join(os.path.dirname(os.path.abspath(__file__)), 'meter', 'probe.js'), encoding='utf-8').read()
# window.__own: listeners on window and document and timers and frames asked for from requests.js
MINE = """;(() => { window.__own = []; const mine = w => { if ((new Error().stack || '').includes('requests.js')) __own.push(w); };
  for (const t of [window, document]) { const a = t.addEventListener; t.addEventListener = function (n, ...r) { mine('listener ' + n); return a.call(t, n, ...r); }; }
  for (const n of ['setTimeout', 'setInterval', 'requestAnimationFrame']) { const f = window[n]; window[n] = function (...r) { mine(n); return f.apply(window, r); }; } })()"""
S = 'demo-value-not-real'
BODY = '{"clientId": 1042, "product": "demo-card", "amount": 15000, "currency": "RUB", "options": {"notify": false, "comment": "проверка"}}'
def curl(url, sec=S, body=BODY, extra=''):
    return (f"curl '{url}' -H 'Accept: application/json' -H 'Content-Type: application/json' -H 'Origin: https://portal.example.test' -H 'User-Agent: Mozilla/5.0' -b '{sec}'"
            f" -H 'X-Session: {sec}' {extra}" + (f" --data-raw '{body}'" if body else ''))
ORDERS = 'https://api.example.test/v1/orders'
def paste(pg, box, text):
    pg.focus('#' + box)
    pg.evaluate("([id, t]) => { const d = new DataTransfer(); d.setData('text/plain', t); document.getElementById(id).dispatchEvent(new ClipboardEvent('paste', { clipboardData: d, bubbles: true, cancelable: true })); }", [box, text])
def add(pg, text, name):
    n = pg.locator('#rqList .row').count(); paste(pg, 'rqCurl1' if n else 'rqCurl0', text)
    wait(pg, f"document.querySelectorAll('#rqList .row').length === {n + 1}", 'the request in the list'); pg.keyboard.type(name)
def rows(pg): return pg.evaluate("[...document.querySelectorAll('#rqList h2, #rqList .row')].map(e => e.tagName === 'H2' ? '# ' + e.textContent : e.querySelector('b').textContent + ' ' + e.querySelector('span').textContent)")
def heads(pg): return pg.evaluate("Object.fromEntries([...document.querySelectorAll('#rqHeads dt')].map(t => [t.textContent, t.nextElementSibling.textContent]))")
def opened(pg): pg.evaluate('rqOpen()'); wait(pg, "!$('rq').hidden", 'the window')
def kept(): return json.load(open(FILE, encoding='utf-8'))[0]
def saved(pg, cond):
    end = time.time() + 5
    while time.time() < end:
        try:
            if cond(kept()): return True
        except Exception: pass
        time.sleep(.05)
    return False

binary = build(); srv = start(binary, project(), home=tempfile.mkdtemp(prefix='home-', dir=TMP)); FILE = os.path.join(srv.home, '.beacon', 'requests.json')
with browser() as br:
    pg = page(br, srv.url, init=OPS + MINE); ready(pg); open_file(pg, 'app.ts')
    if not check('the window is in the page', pg.evaluate("typeof rqOpen === 'function' && !!document.getElementById('rq')")): done('requests')
    check('closed: nothing asked, no timers, no listeners on the window', ops(pg, 'reqs') == 0 and pg.evaluate('__own') == [], pg.evaluate('__own'))

    # 1: empty
    opened(pg); pg.wait_for_timeout(400); check('the size and the columns of the mock-up', pg.evaluate("['rqWin', 'rqTop', 'rqSide'].map(i => (r => [r.width, r.height].map(Math.round).join('x'))(document.getElementById(i).getBoundingClientRect())).join(' ')") == '1280x790 1278x44 230x744')
    check('empty: the big field has the focus, no columns', ev(pg, "document.activeElement === $('rqCurl0') && $('rqReq').hidden && $('rqAns').hidden && !$('rqZero').hidden")); check('one reading', ops(pg, 'reqs') == 1)
    pg.wait_for_timeout(400); shot(pg, 'REQ_SHOTS', '1.png')
    paste(pg, 'rqCurl0', 'wget something'); check('no cURL: said so, the text stays', waits(pg, "/это не похоже на cURL/.test($('rqBad0').textContent) && $('rqCurl0').value === 'wget something'", 'the message'))
    pg.keyboard.type('x'); check('typing takes the message away', ev(pg, "$('rqBad0').textContent === ''"))

    # 2: a cURL is pasted
    paste(pg, 'rqCurl0', curl(ORDERS)); check('pasted: in the list under its site', waits(pg, "!!document.querySelector('#rqList .row.on')", 'the row') and rows(pg) == ['# api.example.test', 'POST orders'], rows(pg))
    check('the field is empty, the name has the focus and is selected', ev(pg, "$('rqCurl0').value === '' && $('rqCurl1').value === '' && document.activeElement === $('rqName') && getSelection().toString() === 'orders'"))
    check('method, address, body by lines', ev(pg, "$('rqMethod').value === 'POST' && $('rqUrl').value") == ORDERS and ev(pg, "$('rqBody').value").startswith('{\n  "clientId": 1042,\n  "product"') and ev(pg, "$('rqPaint').textContent === $('rqBody').value + '\\n' && !!document.querySelector('#rqPaint .jn')"))
    check('no answer yet, headers folded', ev(pg, "$('rqAnsIn').textContent === 'ответа пока нет' && $('rqHeads').hidden && $('rqFold').textContent") == 'заголовки · 6', ev(pg, "$('rqFold').textContent"))
    pg.keyboard.type('Создать заявку'); check('the name goes to the list', rows(pg)[1] == 'POST Создать заявку', rows(pg)); pg.wait_for_timeout(300); pg.evaluate('document.activeElement.select()'); shot(pg, 'REQ_SHOTS', '2.png')
    check('on the disk, for the owner only', saved(pg, lambda k: k['items'][0]['name'] == 'Создать заявку') and stat.S_IMODE(os.stat(FILE).st_mode) == 0o600)
    k = kept(); check('own headers apart from the login of the site', [h[0] for h in k['items'][0]['headers']] == ['Accept', 'Content-Type'] and k['sites'][0]['origin'] == 'https://api.example.test' and ['Cookie', S] in k['sites'][0]['headers'], k)

    # edits
    was = pg.evaluate('RQ.items[0].body'); pg.fill('#rqBody', was.replace('15000', '777')); check('the edit of the body is painted and kept', '777' in ev(pg, "$('rqPaint').textContent") and saved(pg, lambda k: '777' in k['items'][0]['body']))
    n = ops(pg, 'reqssave'); pg.focus('#rqBody'); pg.keyboard.type('          ', delay=15); time.sleep(.9); check('ten keys: one saving', ops(pg, 'reqssave') == n + 1, ops(pg, 'reqssave') - n)
    pg.select_option('#rqMethod', 'PUT'); check('the method is kept', saved(pg, lambda k: k['items'][0]['method'] == 'PUT') and rows(pg)[1].startswith('PUT')); body = pg.evaluate('RQ.items[0].body')

    # a second cURL of the site: a new request, the login of the site is new for both, the first body whole
    add(pg, curl(ORDERS + '/7', S + '-2', ''), 'Карточка'); check('the second goes first', rows(pg) == ['# api.example.test', 'GET Карточка', 'PUT Создать заявку'], rows(pg))
    check('the login is of the site, the first request is as it was', saved(pg, lambda k: len(k['items']) == 2 and len(k['sites']) == 1 and ['Cookie', S + '-2'] in k['sites'][0]['headers'] and k['items'][1]['body'] == body), kept())
    pg.click('#rqList .row:nth-of-type(2) .go'); check('the other one is shown', ev(pg, "$('rqName').value === 'Создать заявку' && $('rqBody').value") == body)

    # 8: the headers
    pg.click('#rqFold'); h = heads(pg); check('unfolded: names and plain values', h.get('Accept') == 'application/json' and h.get('Origin') == 'https://portal.example.test', h)
    check('secrets are covered, also in the hints', h['Cookie'] == '•••••• 21 знак' and h['X-Session'] == '•••••• 21 знак' and S not in ev(pg, "$('rq').outerHTML"), h)
    pg.click('#rqHeads button >> nth=0'); h = heads(pg); check('a click opens one', h['Cookie'] == S + '-2' and h['X-Session'].startswith('••'), h)
    pg.click('#rqHeads button >> nth=1'); h = heads(pg); check('the next click opens the other and covers the first', h['X-Session'] == S + '-2' and h['Cookie'].startswith('••'), h); pg.wait_for_timeout(200); shot(pg, 'REQ_SHOTS', '8.png')
    pg.click('#rqHeads button >> nth=1'); check('a second click covers', S not in ev(pg, "$('rqHeads').innerHTML"))
    pg.click('#rqHeads button >> nth=0'); pg.click('#rqList .row:nth-of-type(1) .go'); pg.click('#rqList .row:nth-of-type(2) .go'); check('another request covers', S not in ev(pg, "$('rqHeads').innerHTML"))
    pg.click('#rqHeads button >> nth=0'); pg.click('#rqFold'); pg.click('#rqFold'); check('folding covers', S not in ev(pg, "$('rqHeads').innerHTML"))
    add(pg, curl(ORDERS + '/long', S + '-2', extra="-H 'X-Plain: " + 'a' * 45 + "'"), 'Длинный'); check('a long value is covered under any name', heads(pg)['X-Plain'] == '•••••• 45 знаков', heads(pg))
    pg.click('#rqList .row:nth-of-type(3) .go')

    # closing, reload
    pg.click('#rqHeads button >> nth=0'); pg.focus('#rqName'); pg.keyboard.press('End'); pg.keyboard.type('!'); n = ops(pg, 'reqssave'); pg.keyboard.press('Escape')
    check('Esc closes, the edit is saved at once, the focus is in the code', ev(pg, "$('rq').hidden && document.activeElement === $('ta')") and ops(pg, 'reqssave') == n + 1); check('closing covers', S not in ev(pg, "$('rq').innerHTML"))
    opened(pg); check('opened again: the same request, no second reading', ev(pg, "$('rqName').value") == 'Создать заявку!' and ops(pg, 'reqs') == 1); pg.click('#rqClose'); check('the cross closes', ev(pg, "$('rq').hidden && document.activeElement === $('ta')"))
    store = pg.evaluate("JSON.stringify([{...localStorage}, {...sessionStorage}])"); prefs = os.path.join(srv.home, '.beacon', 'prefs.json')
    check('no secret in the browser, the prefs, the log', S not in store and not (os.path.exists(prefs) and S in open(prefs).read()) and S not in open(srv.log).read())
    saved(pg, lambda k: k['items'][2]['name'].endswith('!')); pg.reload(); ready(pg); opened(pg)
    check('after a reload all is in place', ev(pg, "$('rqName').value === 'Создать заявку!' && $('rqBody').value") == body and len(rows(pg)) == 4, rows(pg))

    # «+ пустой», the address moves it to another site; a click on a row right after typing works at once
    pg.click('#rqAdd'); check('an empty one: the address has the focus', ev(pg, "document.activeElement === $('rqUrl')") and rows(pg)[-2:] == ['# без адреса', 'GET без названия'], rows(pg))
    pg.keyboard.type('https://portal.example.test/v1/x'); check('it goes under its site', rows(pg)[-2:] == ['# portal.example.test', 'GET без названия'], rows(pg))
    pg.click('#rqList .row >> nth=0'); check('one click on another row is enough', ev(pg, "$('rqName').value") == 'Длинный')

    # deleting
    r = pg.locator('#rqList .row').last; r.hover(); r.locator('.del').click(); check('the first click asks', r.locator('.del').text_content() == 'удалить?' and len(rows(pg)) == 6)
    pg.mouse.move(900, 500); check('the mouse is away: not asked any more', ev(pg, "!document.querySelector('#rqList .ask')")); r.hover(); r.locator('.del').click(); r.locator('.del').click()
    check('the second click deletes', len(rows(pg)) == 4 and saved(pg, lambda k: len(k['items']) == 3), rows(pg)); check('no answer and no sending in this step', ops(pg, 'reqsend') == 0)
    pg.click('#rqGo'); pg.click('#rqRelog'); check('«отправить» sends nothing yet', ops(pg, 'reqsend') == 0)
    for _ in range(3): r = pg.locator('#rqList .row').first; r.hover(); r.locator('.del').click(); r.locator('.del').click()
    check('the last one deleted: empty again, no login left on the disk', ev(pg, "!$('rqZero').hidden") and saved(pg, lambda k: k['items'] == [] and k['sites'] == []) and S not in open(FILE).read())

    # 7: a full list, both sites
    names = ['Создать заявку', 'Список заявок', 'Карточка клиента', 'Пересчитать лимит', 'Закрыть смену', 'Справочник городов с очень длинным названием']
    for site in ('portal', 'api'):
        for i, name in reversed(list(enumerate(names))): add(pg, curl(f'https://{site}.example.test/v1/{i}', body=BODY if i % 3 == 0 else ''), name)
    check('two groups', [x for x in rows(pg) if x[0] == '#'] == ['# api.example.test', '# portal.example.test'] and len(rows(pg)) == 14); r = pg.locator('#rqList .row').nth(3); r.hover(); r.locator('.del').click(); pg.wait_for_timeout(200); shot(pg, 'REQ_SHOTS', '7.png')
    if os.environ.get('REQ_SHOTS'): ev(pg, 'setTheme(11)'); pg.wait_for_timeout(1500); shot(pg, 'REQ_SHOTS', '7-light.png'); ev(pg, 'setTheme(0)')
    check('nothing went to an outside address, no errors', not pg.errs, pg.errs)
    time.sleep(.8); pg.keyboard.press('Escape'); pg.context.close()

    # at rest: open and closed
    pg = page(br, srv.url, init=PROBE + MINE + ';' + OPS); ready(pg); opened(pg); time.sleep(1); pg.evaluate('__own.length = 0'); n = len(pg.evaluate('__ops')); time.sleep(3)
    check('open and still: no timers, frames or listeners of its own, no commands', pg.evaluate('__own') == [] and len(pg.evaluate('__ops')) == n and ev(pg, "$('rq').getAnimations({ subtree: true }).length") == 0, pg.evaluate('__own'))
    pg.fill('#rqName', 'x'); pg.keyboard.press('Escape'); time.sleep(.6); pg.evaluate('__own.length = 0; __m.take()'); time.sleep(3); t = pg.evaluate('__m.take()')
    check('closed: nothing of it runs', pg.evaluate('__own') == [] and not [k for k in (*t['timer'], *t['raf']) if 'requests.js' in k], t['timer']); pg.context.close()

    # over SSH: the list only by POST /reqs to the page's own address, never by the socket; the cURL is read by the far server
    pg = page(br, srv.url, init=OPS); ready(pg); got = []; pg.route('**/reqs', lambda r: (got.append(r.request.post_data_json), r.fulfill(json={'ok': True, 'items': [], 'has': False})))
    pg.evaluate('tkFar = true'); opened(pg); paste(pg, 'rqCurl0', curl(ORDERS)); wait(pg, "!$('rqReq').hidden", 'the request'); pg.wait_for_timeout(900)
    check('SSH: read and saved by POST /reqs', [g['op'] for g in got] == ['reqs', 'reqssave'] and ['Cookie', S] in got[1]['items'][0]['sites'][0]['headers'], json.dumps(got)[:300])
    check('SSH: nothing of the list by the socket, reqcurl by it', ops(pg, 'reqs') == 0 and ops(pg, 'reqssave') == 0 and ops(pg, 'reqcurl') == 1); pg.context.close()

    # a list that cannot be read is not written over
    pg = page(br, srv.url, init=OPS); ready(pg); was = open(FILE).read(); pg.route('**/reqs', lambda r: r.abort()); pg.evaluate('tkFar = true; rqOpen()'); pg.wait_for_timeout(500)
    check('not read: the window does not open and nothing is saved', ev(pg, "$('rq').hidden") and open(FILE).read() == was); pg.context.close()
done('requests')
