# З16: the window of requests (web/js/tools/requests.js): the list, a pasted cURL, edits kept by themselves, the headers with their values covered,
# sending and stopping, the answers, a login gone old, nothing at rest. Only made-up data. A request is sent only by a click on «ОТПРАВИТЬ» and only to
# the made-up site below, on 127.0.0.1; the names at example.test are never asked for. All the states as pictures: requests_shots.py.
#   python3 .claude/tests/requests.py
import http.server, json, select, socket, stat, threading
from beacon_test import *

PROBE = open(os.path.join(os.path.dirname(os.path.abspath(__file__)), 'meter', 'probe.js'), encoding='utf-8').read()
# window.__own: listeners on window and document and timers and frames asked for from requests.js and requests-light.js
MINE = r""";(() => { window.__own = []; const mine = w => { if (/\/requests(-light|-tree)?\.js/.test(new Error().stack || '')) __own.push(w); };
  window.__live = {}; for (const t of [window, document]) for (const [k, d] of [['addEventListener', 1], ['removeEventListener', -1]]) { const f = t[k]; t[k] = function (n, ...r) { if (/\/requests(-light|-tree)?\.js/.test(new Error().stack || '')) __live[n] = (__live[n] || 0) + d; return f.call(t, n, ...r); }; }   // its listeners on window and document that are on now
  for (const t of [window, document]) { const a = t.addEventListener; t.addEventListener = function (n, ...r) { mine('listener ' + n); return a.call(t, n, ...r); }; }
  for (const n of ['setTimeout', 'setInterval', 'requestAnimationFrame']) { const f = window[n]; window[n] = function (...r) { mine(n); return f.apply(window, r); }; }
  window.__ph = 0; for (const [k, d] of [['addEventListener', 1], ['removeEventListener', -1]]) { const f = window[k]; window[k] = function (t, ...r) { if (t === 'pagehide' && (new Error().stack || '').includes('requests.js')) __ph += d; return f.call(window, t, ...r); }; }   // its listeners of leaving the page
  window.__iv = new Set(); const si = window.setInterval, ci = window.clearInterval;      // the intervals of requests.js that run now
  window.setInterval = function (...r) { const id = si.apply(window, r); if ((new Error().stack || '').includes('requests.js')) __iv.add(id); return id; }; window.clearInterval = function (id) { __iv.delete(id); return ci.call(window, id); }; })()"""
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
def own(srv, d): return os.path.join(srv.home, '.beacon', 'requests', re.sub(r'[^\w-]', '_', os.path.basename(d).lower()) + '.json')   # tasksKey in tasks.go
def kept():                                                                   # the requests of the project and the logins common to all, as the page gets them
    return dict(json.load(open(OWN, encoding='utf-8'))[0], sites=sorted((json.load(open(FILE, encoding='utf-8'))[0] if os.path.exists(FILE) else {}).get('sites', []), key=lambda s: s['origin'] != SITE))   # the test's own site first: logins of sites with no requests left are kept, too
def saved(pg, cond):
    end = time.time() + 5
    while time.time() < end:
        try:
            if cond(kept()): return True
        except Exception: pass
        time.sleep(.05)
    return False

# the made-up site: HITS has every request it got, GONE the slow ones whose curl went away before the answer
HITS, GONE = [], []
OK = '{"orderId": 77015000000000000001, "status": "created", "client": {"id": 1042, "name": "Тестовый Клиент"}, "steps": [{"code": "check", "ok": true}]}'
TREE = json.dumps({'id': 7, 'note': 'a "b" <img src=x onerror="window.__x = 1"> {', 'ok': True, 'none': None, 'content-type': 'x,', 'empty': {}, 'nil': [], 'client': {'name': 'Анна', 'home': {'city': 'Тверь', 'geo': {'lat': 1.5}}, 'tags': [1, 2, 3], **{f'field{i}': 'значение ' * 6 for i in range(30)}}, 'list': [{'n': i, 's': f'<{i}>'} for i in range(2000)], 'last': -2.5e-7}, ensure_ascii=False)
MANY = json.dumps([{'id': i, 'name': 'Имя ' + str(i), 'tags': ['a', 'b'], 'sub': {'x': i, 'y': [1, 2, {'z': None}]}} for i in range(14000)], ensure_ascii=False)
class Site(http.server.BaseHTTPRequestHandler):
    protocol_version = 'HTTP/1.1'
    def log_message(self, *a): pass
    def out(self, code, body, kind='application/json; charset=utf-8', **h):
        b = body if isinstance(body, bytes) else body.encode(); self.send_response(code); self.send_header('Content-Type', kind); self.send_header('Content-Length', str(len(b)))
        for k, v in h.items(): self.send_header(k, v)
        self.end_headers(); self.wfile.write(b)
    def do(self):
        body = self.rfile.read(int(self.headers.get('Content-Length') or 0)).decode(); HITS.append({'path': self.path, 'method': self.command, 'body': body, 'headers': dict(self.headers.items())}); p = self.path
        if p == '/slow':
            for _ in range(200):
                if select.select([self.connection], [], [], .05)[0] and not self.connection.recv(1, socket.MSG_PEEK): GONE.append(p); self.close_connection = True; return
            self.out(200, OK)
        elif p == '/cut': self.close_connection = True; self.connection.shutdown(socket.SHUT_RDWR)
        elif p == '/bad': self.out(422, '{"error": "validation", "message": "Сумма больше лимита"}')
        elif p == '/login': self.out(200, OK) if 'fresh' in self.headers.get('Cookie', '') else self.out(401, '{"error": "unauthorized"}')
        elif p == '/html': self.out(200, '<html><b onclick="x">вход</b></html>', 'text/html; charset=utf-8')
        elif p == '/go': self.out(302, '', Location='/login')
        elif p == '/cookies': self.out(200, OK, **{'Set-Cookie': 'sid=' + S + '-set', 'X-Auth-Token': S + '-tok', 'X-Note': 'plain'})
        elif p == '/wait': time.sleep(1.2); self.out(401, '{"error": "unauthorized"}')
        elif p == '/text': self.out(200, 'просто <b>текст</b> 12', 'text/plain; charset=utf-8')
        elif p == '/bin': self.out(200, b'\x89PNG\xff\xfe' * 300, 'image/png')
        elif p == '/large': self.out(200, json.dumps({'rows': ['x' * 90] * 4000}))
        elif p == '/tree': self.out(200, TREE)
        elif p == '/many': self.out(200, MANY)
        elif p == '/torn': self.out(200, TREE[:-1])
        else: self.out(200, OK)
    do_GET = do_POST = do_PUT = do_DELETE = do
class Quiet(http.server.ThreadingHTTPServer):
    daemon_threads = True
    def handle_error(self, *a): pass
web = Quiet(('127.0.0.1', 0), Site); threading.Thread(target=web.serve_forever, daemon=True).start(); SITE = f'http://127.0.0.1:{web.server_port}'
def until(f, t=5):
    end = time.time() + t
    while time.time() < end:
        if f(): return True
        time.sleep(.05)
    return False
def lit(pg, box, cond='true'):
    """How many points of the canvas of the light are not empty in box, [x, y, w, h] on the screen, and fit cond, of r, g, b."""
    return pg.evaluate("([box, cond]) => { const c = document.getElementById('rqFx'); if (!c || !c.width) return 0; const o = c.getBoundingClientRect(), k = c.width / o.width, [x, y, w, h] = eval(box), d = c.getContext('2d').getImageData((x - o.left) * k, (y - o.top) * k, w * k, h * k).data; let n = 0; for (let i = 3; i < d.length; i += 4) { const [r, g, b] = [d[i - 3], d[i - 2], d[i - 1]]; if (d[i] && eval(cond)) n++; } return n; }", [box, cond])
STAT = "(b => b ? b.textContent + ' ' + b.className : '')(document.querySelector('#rqAnsIn .stat b'))"
BIG = "((document.querySelector('#rqAnsIn .none') || {}).textContent || '')"
def go(pg, path, want, cond=None):
    """The address of the shown request becomes path on the made-up site, one click on «ОТПРАВИТЬ», then the answer is waited for."""
    pg.fill('#rqUrl', path if path.startswith('http') else SITE + path); pg.click('#rqGo'); return waits(pg, f"!RQ.sending && ({cond or STAT + ' === ' + json.dumps(want)})", want)

binary = build(); srv = start(binary, project(), home=tempfile.mkdtemp(prefix='home-', dir=TMP)); FILE = os.path.join(srv.home, '.beacon', 'requests.json'); OWN = own(srv, srv.dir)
with browser() as br:
    pg = page(br, srv.url, init=OPS + MINE); ready(pg); open_file(pg, 'app.ts')
    if not check('the window is in the page', pg.evaluate("typeof rqOpen === 'function' && !!document.getElementById('rq')")): done('requests')
    check('closed: nothing asked, no timers, no listeners on the window', ops(pg, 'reqs') == 0 and pg.evaluate('__own') == [], pg.evaluate('__own'))

    # 1: empty
    opened(pg); pg.wait_for_timeout(400); check('the size and the columns of the mock-up', pg.evaluate("['rqWin', 'rqTop', 'rqSide'].map(i => (r => [r.width, r.height].map(Math.round).join('x'))(document.getElementById(i).getBoundingClientRect())).join(' ')") == '1280x790 1278x46 252x742')
    check('four columns: 252, the request, 190, the answer', ev(pg, "getComputedStyle($('rqCols')).gridTemplateColumns") == '252px 418px 190px 418px', ev(pg, "getComputedStyle($('rqCols')).gridTemplateColumns"))
    waits(pg, "$('rqFx').width > 0", 'the first frame', 20); check('empty: the light is drawn over the field', lit(pg, "(r => [r.left + r.width / 2 - 80, r.top - 200, 160, 160])($('rqCurl0').getBoundingClientRect())") > 500)
    check('empty: the big field has the focus, no columns', ev(pg, "document.activeElement === $('rqCurl0') && $('rqReq').hidden && $('rqMid').hidden && $('rqAns').hidden && !$('rqZero').hidden")); check('one reading', ops(pg, 'reqs') == 1)
    pg.wait_for_timeout(400)
    paste(pg, 'rqCurl0', 'wget something'); check('no cURL: said so, the text stays', waits(pg, "/это не похоже на cURL/.test($('rqBad0').textContent) && $('rqCurl0').value === 'wget something'", 'the message'))
    pg.keyboard.type('x'); check('typing takes the message away', ev(pg, "$('rqBad0').textContent === ''"))

    # 2: a cURL is pasted
    paste(pg, 'rqCurl0', curl(ORDERS)); check('pasted: in the list under its site', waits(pg, "!!document.querySelector('#rqList .row.on')", 'the row') and rows(pg) == ['# api.example.test', 'POST orders'], rows(pg))
    check('the field is empty, the name has the focus and is selected', ev(pg, "$('rqCurl0').value === '' && $('rqCurl1').value === '' && document.activeElement === $('rqName') && getSelection().toString() === 'orders'"))
    check('method, address, body by lines', ev(pg, "$('rqMethod').value === 'POST' && $('rqUrl').value") == ORDERS and ev(pg, "$('rqBody').value").startswith('{\n  "clientId": 1042,\n  "product"') and ev(pg, "$('rqPaint').textContent === $('rqBody').value + '\\n' && !!document.querySelector('#rqPaint .jn')"))
    check('no answer yet, headers folded', ev(pg, "$('rqAnsIn').textContent === 'ответа пока нет' && $('rqHeads').hidden && $('rqFold').textContent") == 'заголовки · 6', ev(pg, "$('rqFold').textContent"))
    pg.keyboard.type('Создать заявку'); check('the name goes to the list', rows(pg)[1] == 'POST Создать заявку', rows(pg))
    check('on the disk, for the owner only', saved(pg, lambda k: k['items'][0]['name'] == 'Создать заявку') and [stat.S_IMODE(os.stat(f).st_mode) for f in (FILE, OWN)] == [0o600] * 2); check('the login is not in the file of the project', S not in open(OWN).read())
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
    pg.click('#rqHeads .hid >> nth=0'); h = heads(pg); check('a click opens one', h['Cookie'] == S + '-2' and h['X-Session'].startswith('••'), h)
    pg.click('#rqHeads .hid >> nth=1'); h = heads(pg); check('the next click opens the other and covers the first', h['X-Session'] == S + '-2' and h['Cookie'].startswith('••'), h); pg.wait_for_timeout(200)
    pg.click('#rqHeads .hid >> nth=1'); check('a click on the open one: a field with the value', ev(pg, "document.activeElement.id === 'rqHeadIn' && $('rqHeadIn').value") == S + '-2')
    pg.keyboard.press('Escape'); check('Esc covers it, the window stays', S not in ev(pg, "$('rqHeads').innerHTML") and ev(pg, "!$('rqHeadIn') && !$('rq').hidden"))
    pg.click('#rqHeads .hid >> nth=0'); pg.click('#rqList .row:nth-of-type(1) .go'); pg.click('#rqList .row:nth-of-type(2) .go'); check('another request covers', S not in ev(pg, "$('rqHeads').innerHTML"))
    pg.click('#rqHeads .hid >> nth=0'); pg.click('#rqFold'); pg.click('#rqFold'); check('folding covers', S not in ev(pg, "$('rqHeads').innerHTML"))
    add(pg, curl(ORDERS + '/long', S + '-2', extra="-H 'X-Plain: " + 'a' * 45 + "'"), 'Длинный'); check('a long value is covered under any name', heads(pg)['X-Plain'] == '•••••• 45 знаков', heads(pg))
    pg.click('#rqList .row:nth-of-type(3) .go')

    # closing, reload
    pg.click('#rqHeads .hid >> nth=0'); wait(pg, '!RQ.saving && !RQ.dirty', 'the saving before'); n = ops(pg, 'reqssave'); pg.focus('#rqName'); pg.keyboard.press('End'); pg.keyboard.type('!'); pg.keyboard.press('Escape')
    check('Esc closes, the edit is saved at once, the focus is in the code', ev(pg, "$('rq').hidden && document.activeElement === $('ta')") and ops(pg, 'reqssave') == n + 1, [ops(pg, 'reqssave') - n, ev(pg, "[$('rq').hidden, document.activeElement.id]")]); check('closing covers', S not in ev(pg, "$('rq').innerHTML"))
    wait(pg, '!RQ.saving && !RQ.dirty', 'the saving'); opened(pg); check('opened again: the same request, the list is read again', ev(pg, "$('rqName').value") == 'Создать заявку!' and ops(pg, 'reqs') == 2); pg.click('#rqClose'); check('the cross closes', ev(pg, "$('rq').hidden && document.activeElement === $('ta')"))
    store = pg.evaluate("JSON.stringify([{...localStorage}, {...sessionStorage}])"); prefs = os.path.join(srv.home, '.beacon', 'prefs.json')
    check('no secret in the browser, the prefs, the log', S not in store and not (os.path.exists(prefs) and S in open(prefs).read()) and S not in open(srv.log).read())
    saved(pg, lambda k: k['items'][2]['name'].endswith('!')); pg.reload(); ready(pg); opened(pg)
    check('after a reload all is in place', ev(pg, "$('rqName').value === 'Создать заявку!' && $('rqBody').value") == body and len(rows(pg)) == 4, rows(pg))

    # «+ добавить»: the screen of the empty window beside the list, nothing is chosen; Esc and a click on a row go back, a cURL makes a request
    big = "!$('rqZero').hidden && document.activeElement === $('rqCurl0') && $('rqCurl0').value === '' && $('rqReq').hidden && $('rqMid').hidden && $('rqAns').hidden && $('rqList').offsetHeight > 0 && !document.querySelector('#rqList .on, #rqList [aria-current]') && !$('rq').hidden"
    if not ev(pg, "RQ.heads"): pg.click('#rqFold')
    pg.click('#rqHeads .hid >> nth=0'); was = rows(pg); check('the button says «+ добавить»', ev(pg, "$('rqAdd').textContent") == '+ добавить')
    pg.click('#rqAdd'); check('«+ добавить»: the big field has the focus, the list is in place, nothing is chosen', ev(pg, big) and rows(pg) == was, rows(pg)); check('the open secret is out of the page', S not in ev(pg, "$('rq').outerHTML"))
    pg.click('#rqAdd'); check('a second click changes nothing', ev(pg, big) and rows(pg) == was)
    pg.keyboard.press('Escape'); check('Esc: the request before is back, the window stays', ev(pg, "!$('rq').hidden && $('rqZero').hidden && !$('rqReq').hidden && document.querySelector('#rqList .row.on span').textContent === 'Создать заявку!' && $('rqName').value") == 'Создать заявку!')
    pg.click('#rqAdd'); pg.click('#rqList .row >> nth=0'); check('a click on a row leads out', ev(pg, "$('rqZero').hidden && $('rqName').value") == 'Длинный')
    pg.click('#rqAdd'); pg.click('#rqClose'); opened(pg); check('closed on that screen and opened again: the request before', ev(pg, "$('rqZero').hidden && $('rqName').value") == 'Длинный')
    pg.click('#rqAdd'); paste(pg, 'rqCurl0', 'wget something'); waits(pg, "!!$('rqBad0').firstChild", 'the message'); pg.keyboard.press('Escape'); pg.click('#rqAdd'); check('a text that is no cURL is gone after Esc', ev(pg, big + " && !$('rqBad0').firstChild"))
    paste(pg, 'rqCurl0', curl('https://portal.example.test/v1/x', body='')); check('a cURL there: a new request, chosen, its name has the focus', waits(pg, "document.querySelectorAll('#rqList .row').length === 4", 'the row') and rows(pg)[:2] == ['# portal.example.test', 'GET x'] and ev(pg, "$('rqZero').hidden && document.activeElement === $('rqName') && document.querySelector('#rqList .row.on span').textContent") == 'x', rows(pg))
    check('it is kept', saved(pg, lambda k: len(k['items']) == 4 and k['last'] == k['items'][0]['id']))

    # the address moves a request to another site; a click on a row right after typing works at once
    pg.fill('#rqUrl', ''); check('with no address: a group of its own', rows(pg)[0] == '# без адреса', rows(pg)); pg.focus('#rqUrl')
    pg.keyboard.type('https://portal.example.test/v1/y'); check('it goes under its site', rows(pg)[:2] == ['# portal.example.test', 'GET x'], rows(pg))
    pg.click('#rqList .row >> nth=1'); check('one click on another row is enough', ev(pg, "$('rqName').value") == 'Длинный')

    # deleting
    r = pg.locator('#rqList .row').first; r.hover(); r.locator('.del').click(); check('the first click asks', r.locator('.del').text_content() == 'удалить?' and len(rows(pg)) == 6)
    pg.mouse.move(900, 500); check('the mouse is away: not asked any more', ev(pg, "!document.querySelector('#rqList .ask')")); r.hover(); r.locator('.del').click(); r.locator('.del').click()
    check('the second click deletes', len(rows(pg)) == 4 and saved(pg, lambda k: len(k['items']) == 3), rows(pg)); check('opening, pasting, choosing and editing sent nothing', ops(pg, 'reqsend') == 0 and HITS == [])
    pg.click('#rqAdd'); r = pg.locator('#rqList .row').first; r.hover(); r.locator('.del').click(); r.locator('.del').click(); check('deleting on the screen of adding leaves it there', ev(pg, big) and len(rows(pg)) == 3, rows(pg))
    pg.keyboard.press('Escape'); check('the one before is deleted: Esc leads to its neighbour', ev(pg, "!$('rq').hidden && $('rqReq').hidden === false && !!document.querySelector('#rqList .row.on')"))
    for _ in range(2): r = pg.locator('#rqList .row').first; r.hover(); r.locator('.del').click(); r.locator('.del').click()
    check('the last one deleted: empty again, the login stays for the other projects', ev(pg, "!$('rqZero').hidden") and saved(pg, lambda k: k['items'] == [] and 'https://api.example.test' in [s['origin'] for s in k['sites']])); os.remove(FILE)   # what follows has the disk to itself

    # 7: a full list, both sites
    names = ['Создать заявку', 'Список заявок', 'Карточка клиента', 'Пересчитать лимит', 'Закрыть смену', 'Справочник городов с очень длинным названием']
    for site in ('portal', 'api'):
        for i, name in reversed(list(enumerate(names))): add(pg, curl(f'https://{site}.example.test/v1/{i}', body=BODY if i % 3 == 0 else ''), name)
    check('two groups', [x for x in rows(pg) if x[0] == '#'] == ['# api.example.test', '# portal.example.test'] and len(rows(pg)) == 14); r = pg.locator('#rqList .row').nth(3); r.hover(); r.locator('.del').click(); pg.wait_for_timeout(200)
    check('nothing went to an outside address, no errors', not pg.errs, pg.errs)
    time.sleep(.8); pg.keyboard.press('Escape'); pg.context.close()

    # at rest: open and closed
    pg = page(br, srv.url, init=PROBE + MINE + ';' + OPS); ready(pg); opened(pg); time.sleep(1); pg.evaluate('__own.length = 0'); n = len(pg.evaluate('__ops')); time.sleep(3)
    check('open and still: no timers, frames or listeners of its own, no commands', pg.evaluate('__own') == [] and len(pg.evaluate('__ops')) == n and ev(pg, "$('rq').getAnimations({ subtree: true }).length") == 0, pg.evaluate('__own'))
    raf = lambda: pg.evaluate("__own.filter(w => w === 'requestAnimationFrame').length"); pg.mouse.move(700, 820); time.sleep(.3); pg.evaluate('__own.length = 0'); pg.evaluate("$('rqAdd').click()"); time.sleep(.5); check('«+ добавить»: one frame', raf() == 1, raf())
    check('the light is drawn over the field', lit(pg, "(r => [r.left + r.width / 2 - 80, r.top - 200, 160, 160])($('rqCurl0').getBoundingClientRect())") > 500); pg.evaluate('__own.length = 0'); time.sleep(1); check('there at rest: no frames, timers or listeners', pg.evaluate('__own') == [], pg.evaluate('__own'))
    pg.keyboard.press('Escape'); time.sleep(.5); check('Esc back: one frame', raf() == 1 and ev(pg, "!$('rq').hidden && !$('rqReq').hidden"), raf())
    pg.fill('#rqName', 'x'); pg.keyboard.press('Escape'); time.sleep(.6); pg.evaluate('__own.length = 0; __m.take()'); time.sleep(3); t = pg.evaluate('__m.take()')
    check('closed: nothing of it runs', pg.evaluate('__own') == [] and not [k for k in (*t['timer'], *t['raf']) if 'requests.js' in k], t['timer']); pg.context.close()

    # the light of the window: a canvas that is drawn once per event, and by frames only on the way and for 1.6 s after an answer (it comes from the page here)
    pg = page(br, srv.url, init=MINE); ready(pg); live = lambda: {k: v for k, v in pg.evaluate('__live').items() if v}; raf = lambda: pg.evaluate("__own.filter(w => w === 'requestAnimationFrame').length")
    pg.evaluate("(() => { const c = call; call = (op, a) => op === 'reqsend' ? new Promise(f => setTimeout(() => f({ ok: true, status: 200, ms: 5, size: 9, headers: [], body: '{\"a\": 1,\"b\": 2}' }), 1500)) : op === 'reqstop' ? Promise.resolve({ ok: true }) : c(op, a); })()")
    was = live(); check('closed: nothing listens on the window or the document', was == {}, was); opened(pg); pg.wait_for_timeout(500); check('open: they are there', {'resize', 'selectionchange', 'pagehide'} <= set(live()), live())
    b = ev(pg, "(r => [r.width, r.height, getComputedStyle($('rqGo')).borderRadius])($('rqGo').getBoundingClientRect())"); check('the button is a circle of 136 between the request and the answer', abs(b[0] - 136) < .01 and abs(b[1] - 136) < .01 and b[2] == '50%' and ev(pg, "$('rqMid').contains($('rqGo')) && $('rqGoT').textContent") == 'Отправить', b)
    c = ev(pg, "(c => [c.width, c.height, $('rqCols').clientWidth, $('rqCols').clientHeight, getComputedStyle(c).pointerEvents])($('rqFx'))"); check('the canvas is of the size of the columns and takes no clicks', c[:2] == c[2:4] and c[4] == 'none', c)
    mid = "(r => [r.left - 60, r.top, 50, r.height])($('rqGo').getBoundingClientRect())"; ans = "(r => [r.right + 4, r.top - 200, 90, 400])($('rqGo').getBoundingClientRect())"
    check('threads go from the lines of the body to the button', lit(pg, mid) > 100); check('the row shown has a branch', lit(pg, "(r => [r.left + 20, r.top, 34, r.height])(document.querySelector('#rqList .row.on').getBoundingClientRect())") > 50)
    pg.mouse.move(1300, 760); pg.wait_for_timeout(300); pg.evaluate('__own.length = 0'); pg.wait_for_timeout(1000); check('at rest: not one frame', raf() == 0, raf())
    pg.evaluate("$('rqBody').dispatchEvent(new Event('scroll'))"); pg.wait_for_timeout(400); check('a scroll: one frame', raf() == 1, raf()); pg.evaluate('__own.length = 0'); pg.hover('#rqGo'); pg.wait_for_timeout(500); check('the mouse over the button: one frame', raf() == 1, raf())
    bead = ev(pg, 'typeof RQL_BEAD === "number" && RQL_BEAD'); check('the beads that run on the way are of radius 2.7', bead == 2.7, bead)
    was = lit(pg, ans, 'g > r + 20'); pg.evaluate('__own.length = 0'); pg.click('#rqGo'); pg.wait_for_timeout(1100); n = raf(); check('on the way frames go', n > 3, n); wait(pg, '!RQ.sending', 'the answer'); pg.evaluate('__own.length = 0'); pg.wait_for_timeout(1000); check('and after the answer', raf() > 2, raf())
    pg.wait_for_timeout(1000); pg.evaluate('__own.length = 0'); pg.wait_for_timeout(1000); check('two seconds after the answer: not one', raf() == 0, raf()); check('threads go from the button to the answer', lit(pg, ans, 'g > r + 20') > was + 100, [was, lit(pg, ans, 'g > r + 20')])
    pg.click('#rqGo'); pg.wait_for_timeout(200); pg.click('#rqGo'); pg.wait_for_timeout(200); pg.evaluate('__own.length = 0'); pg.wait_for_timeout(500); check('«СТОП»: they end at once', raf() == 0 and pg.evaluate('!RQ.sending'), raf())
    pg.click('#rqGo'); pg.wait_for_timeout(200); pg.keyboard.press('Escape'); pg.wait_for_timeout(100); pg.evaluate('__own.length = 0'); pg.wait_for_timeout(1500); check('closed on the way: no frames, no listeners, no memory of the canvas', pg.evaluate('__own') == [] and live() == {} and ev(pg, "$('rqFx').width") == 0, [pg.evaluate('__own'), live()])
    pg.evaluate("dispatchEvent(new Event('resize'))"); check('closed: a resize asks for nothing', raf() == 0); check('no errors of the light', not pg.errs, pg.errs); pg.context.close()

    # ---- sending, to the made-up site ----
    pg = page(br, srv.url, init=OPS + MINE); ready(pg); pg.context.grant_permissions(['clipboard-read', 'clipboard-write']); open_file(pg, 'app.ts'); opened(pg)
    for r in range(pg.locator('#rqList .row').count()): x = pg.locator('#rqList .row').first; x.hover(); x.locator('.del').click(); x.locator('.del').click()
    paste(pg, 'rqCurl0', curl(SITE + '/v1/orders')); wait(pg, "!$('rqReq').hidden", 'the request'); add(pg, curl(SITE + '/login', body='{"n": 2}'), 'Второй'); pg.click('#rqList .row >> nth=1'); time.sleep(.5)
    check('two requests pasted: the site got nothing', HITS == [] and ops(pg, 'reqsend') == 0, HITS)

    # 4: 200
    pg.fill('#rqBody', '{"clientId": 7, "comment": "Правка"}'); pg.dblclick('#rqGo'); check('200, in the colour of the accent', waits(pg, STAT + " === '200 '", '200'), ev(pg, STAT)); time.sleep(.5)
    check('a double click sent one request, the edited body whole', len(HITS) == 1 and HITS[0]['body'] == '{"clientId": 7, "comment": "Правка"}' and HITS[0]['method'] == 'POST', HITS)
    check('with its own headers and the login of the site', HITS[0]['headers'].get('Cookie') == S and HITS[0]['headers'].get('Accept') == 'application/json' and HITS[0]['headers'].get('X-Session') == S, HITS[0]['headers'])
    b = ev(pg, "$('rqAnsBody').innerText"); check('JSON as a tree: the top is open, what is inside is one line each, a long number as it came', b == '  {\n    orderId: 77015000000000000001\n    status: "created"\n    client: {id: 1042, name: "Тестовый Клиент"}\n    steps: [1]\n  }', b)
    t = ev(pg, "[...document.querySelectorAll('#rqAnsIn .stat span')].map(e => e.textContent)"); check('time and size', len(t) == 2 and re.match(r'^\d+ мс$', t[0]) and t[1] == f'{len(OK.encode())} Б', t)
    pg.click('#rqCopy'); check('«копировать» copies the body', waits(pg, "$('rqCopy').textContent === 'скопировано'", 'copied') and (lambda c: c.startswith('{\n  "orderId": 77015000000000000001,\n') and json.loads(c) == json.loads(OK))(pg.evaluate('navigator.clipboard.readText()')))
    pg.mouse.move(700, 80); check('the mouse is away: «копировать» again', ev(pg, "$('rqCopy').textContent") == 'копировать')
    check('the headers of the answer are folded', ev(pg, "$('rqAnsHeads').hidden && $('rqAnsFold').textContent") == 'заголовки ответа · ' + str(ev(pg, "RQ.items[1].ans.headers.length")))
    pg.click('#rqAnsFold'); check('a click unfolds them', ev(pg, "!$('rqAnsHeads').hidden && $('rqAnsFold').getAttribute('aria-expanded') === 'true' && $('rqAnsHeads').textContent.includes('application/json; charset=utf-8')")); pg.click('#rqAnsFold')
    check('the counter is gone with the answer', pg.evaluate('__iv.size') == 0 and ev(pg, "$('rqSec').hidden"))

    # D461: a line about a body that looks like JSON and is not; it stands over the headers and moves nothing
    NOTE = "(e => e ? e.textContent : '')($('rqBodyBad'))"; AT = "['rqName', 'rqUrl', 'rqBody', 'rqFold'].map(i => $(i).getBoundingClientRect().top).join()"
    was = ev(pg, "$('rqBody').value"); tops = ev(pg, AT); check('a good JSON: no line about it', ev(pg, NOTE) == ''); pg.fill('#rqBody', '{"a": 1,}')
    check('a broken JSON: «в JSON ошибка» right over the headers, as the line about a cURL', ev(pg, NOTE) == 'в JSON ошибка' and ev(pg, "(e => { const c = getComputedStyle(e), f = $('rqFold').getBoundingClientRect(), r = e.getBoundingClientRect(), g = f.top - r.bottom; return e.className === 'bad' && c.color === 'rgb(255, 122, 108)' && r.left === $('rqBody').getBoundingClientRect().left && g >= 0 && g < 12; })($('rqBodyBad').firstChild)"))
    check('nothing around it moved', ev(pg, AT) == tops, [tops, ev(pg, AT)]); n = len(HITS)
    check('it is sent as typed, the line stays', go(pg, '/ok', '200 ') and [h['body'] for h in HITS[n:]] == ['{"a": 1,}'] and ev(pg, NOTE) == 'в JSON ошибка')
    got = []
    for t in ('{"a": 1}', '[1, 2', '', ' \n{"a"', 'a=1&b=2', '{'): pg.fill('#rqBody', t); got.append(ev(pg, NOTE) != '')
    check('mended, emptied or a form: no line; broken again: there', got == [False, True, False, True, False, True], got)
    pg.click('#rqList .row >> nth=0'); check('another request, its body is good: no line', ev(pg, NOTE) == ''); pg.click('#rqList .row >> nth=1'); check('back to the broken one: the line', ev(pg, NOTE) == 'в JSON ошибка')
    pg.fill('#rqBody', '[' + '1,' * 60000 + ']'); pg.locator('#rqBody').blur(); check('a long body is looked at when it is left', ev(pg, NOTE) == 'в JSON ошибка'); pg.fill('#rqBody', was); check('as before: no line', ev(pg, NOTE) == '')

    # 3: on its way, «СТОП»
    pg.fill('#rqUrl', SITE + '/slow'); pg.click('#rqGo'); check('sent: the button is «Стоп», the seconds run, the answer before is dimmed', waits(pg, "$('rqGoT').textContent === 'Стоп' && !$('rqSec').hidden && $('rqGo').contains($('rqSec')) && /^0,[3-9]$/.test($('rqSec').textContent)", 'the seconds') and until(lambda: ev(pg, "getComputedStyle($('rqAnsIn')).opacity") == '0.3') and ev(pg, "$('rqAnsBody').innerText") == b)
    check('one interval while it runs', pg.evaluate('__iv.size') == 1); until(lambda: HITS[-1]['path'] == '/slow'); n = len(HITS); pg.click('#rqGo')
    check('«СТОП»: at once as before, the old answer is bright', ev(pg, "$('rqGoT').textContent === 'Отправить' && $('rqSec').hidden && !$('rqWin').classList.contains('sending') && $('rqAnsBody').innerText") == b and pg.evaluate('__iv.size') == 0)
    HALT = "(e => e ? e.textContent : '')($('rqHalt'))"; SAID = 'остановлено; сайт мог успеть его выполнить'
    check('«СТОП»: said over the answer, amber, no button', ev(pg, HALT) == SAID and ev(pg, "getComputedStyle($('rqHalt').querySelector('span')).color === 'rgb(255, 154, 46)' && !$('rqHalt').querySelector('button') && $('rqHalt').getBoundingClientRect().bottom <= $('rqAnsIn').getBoundingClientRect().top"))
    check('curl is gone', until(lambda: len(GONE) == 1) and ops(pg, 'reqstop') == 1, GONE); time.sleep(.6); check('and nothing went again', len(HITS) == n and ev(pg, STAT) == '200 ')
    pg.click('#rqGo'); check('sent again: the line is gone', ev(pg, HALT) == ''); until(lambda: len(HITS) == n + 1); pg.click('#rqList .row >> nth=0'); check('stopped by choosing another request: no line', ev(pg, HALT) == ''); check('another request chosen: stopped', until(lambda: len(GONE) == 2) and pg.evaluate('__iv.size') == 0 and ev(pg, "$('rqAnsIn').textContent") == 'ответа пока нет')
    pg.click('#rqList .row >> nth=1'); check('back: its last answer is there', ev(pg, STAT) == '200 '); pg.click('#rqGo'); until(lambda: len(HITS) == n + 2); pg.keyboard.press('Escape')
    check('the window closed: stopped', ev(pg, "$('rq').hidden") and until(lambda: len(GONE) == 3) and pg.evaluate('__iv.size') == 0); opened(pg); check('stopped by closing: no line', ev(pg, HALT) == '')
    halted = lambda: (pg.fill('#rqUrl', SITE + '/slow'), pg.click('#rqGo'), pg.wait_for_timeout(300), pg.click('#rqGo'), ev(pg, HALT) == SAID)[-1]
    a = halted(); pg.click('#rqList .row >> nth=0'); b1 = ev(pg, HALT); pg.click('#rqList .row >> nth=1'); check('another request takes the line away, and it does not come back', a and b1 == '' and ev(pg, HALT) == '')
    a = halted(); pg.keyboard.press('Escape'); opened(pg); check('so does closing', a and ev(pg, HALT) == '')
    go(pg, '/bad', '422 err'); pg.evaluate("rqNow().ans.old = true; rqDrawLogin()"); a = halted(); check('the login gone old: both lines, one under the other', a and ev(pg, "$('rqLoginAns').querySelector('.top').getBoundingClientRect().bottom <= $('rqHalt').querySelector('.top').getBoundingClientRect().top && $('rqHalt').getBoundingClientRect().bottom <= $('rqAnsIn').getBoundingClientRect().top"))

    # 5: an error, no answer
    check('422: red, its body is shown', go(pg, '/bad', '422 err') and 'Сумма больше лимита' in ev(pg, "$('rqAnsBody').textContent") and ev(pg, "!document.querySelector('#rqLoginAns .login')"))
    with socket.socket() as k: k.bind(('127.0.0.1', 0)); shut = k.getsockname()[1]
    body = ev(pg, "$('rqBody').value"); check('a closed port: «сайт не отвечает» and the reason', go(pg, f'http://127.0.0.1:{shut}/x', 'down', BIG + ".startsWith('сайт не отвечаетcurl: (7)')"), ev(pg, BIG))
    check('the heading is red, the request is in place', ev(pg, "getComputedStyle(document.querySelector('#rqAnsIn .none strong')).color") == 'rgb(255, 122, 108)' and ev(pg, "$('rqBody').value") == body)
    check('a connection cut off: the same', go(pg, '/cut', 'down', BIG + ".startsWith('сайт не отвечаетcurl: (')"), ev(pg, BIG))

    # what is not JSON
    check('a text is shown as it is', go(pg, '/text', '200 ') and ev(pg, "$('rqAnsBody').innerHTML") == 'просто &lt;b&gt;текст&lt;/b&gt; 12', ev(pg, "$('rqAnsBody') && $('rqAnsBody').innerHTML"))
    check('no text: a line about it', go(pg, '/bin', '200 ') and ev(pg, BIG) == 'не текст · image/png · 1,8 КБ' and ev(pg, "!$('rqCopy') && !$('rqAnsBody')"), ev(pg, BIG))
    check('over 300 KB: a tree too', go(pg, '/large', '200 ') and ev(pg, "$('rqAnsBody').innerText") == '  {\n    rows: [4000]\n  }', ev(pg, "$('rqAnsBody').innerText.slice(0, 80)"))
    check('a torn JSON is shown as it is', go(pg, '/torn', '200 ') and ev(pg, "$('rqAnsBody').textContent") == TREE[:-1] and ev(pg, "!$('rqAnsBody').children.length"))

    # the tree of the answer
    check('the tree is there', go(pg, '/tree', '200 ')); T = lambda: ev(pg, "$('rqAnsBody').innerText").split('\n'); L = T()
    row = lambda t: pg.locator('#rqAnsBody .nh').filter(has_text=re.compile(r'^\s*' + t)).first
    sign = lambda t: row(t).evaluate("e => getComputedStyle(e.querySelector('i'), '::before').content")
    check('plain values, a name with a dash in its quotes, empty ones without a sign', L[1:8] == ['    id: 7', '    note: "a \\"b\\" <img src=x onerror=\\"window.__x = 1\\"> {"', '    ok: true', '    none: null', '    "content-type": "x,"', '    empty: {}', '    nil: []'] and L[-2:] == ['    last: -2.5e-07', '  }'], L[:8] + L[-2:])
    check('a folded object: its first fields, inner ones as {…}; an array: its length', L[8].startswith('    client: {name: "Анна", home: {…}, tags: […], field0: "') and L[8].endswith(', …}') and len(L[8]) < 260 and L[9] == '    list: [2000]' and len(L) == 12, L[8:])
    check('the text of a value is text: no element of it, nothing ran', ev(pg, "!$('rqAnsBody').querySelector('img') && !window.__x && [...$('rqAnsBody').querySelectorAll('*')].every(e => /^(DIV|SPAN|I)$/.test(e.tagName))"))
    check('no children of a folded node in the page', ev(pg, "!$('rqAnsBody').textContent.includes('Тверь') && $('rqAnsBody').querySelectorAll('*').length < 120"), ev(pg, "$('rqAnsBody').querySelectorAll('*').length"))
    check('«−» at the open one, «+» at the folded', sign(r'\{') == '"−"' and sign('client') == '"+"' and sign('list') == '"+"' and '+' not in ''.join(L) and '−' not in ''.join(L), [sign(r'\{'), sign('client')])
    check('a folded line is cut by the width', row('client').evaluate("e => e.scrollWidth > e.clientWidth && getComputedStyle(e).textOverflow === 'ellipsis'") and ev(pg, "$('rqAnsBody').scrollWidth") < 900)
    x = row('client').locator('.v').first.bounding_box()['x']; pg.wait_for_timeout(1800); pg.evaluate('__own.length = 0'); row('client').click(position={'x': 60, 'y': 8}); pg.wait_for_timeout(500)
    L = T(); check('a click unfolds it, one level', L[8:12] == ['    client: {', '      name: "Анна"', '      home: {city: "Тверь", geo: {…}}', '      tags: [3]'] and sign('client') == '"−"' and row('client').get_attribute('aria-expanded') == 'true' and row('client').locator('.v').first.bounding_box()['x'] == x, L[8:12])
    check('one frame for a click, no timers', pg.evaluate('__own') == ['requestAnimationFrame'], pg.evaluate('__own'))
    row('home').click(position={'x': 60, 'y': 8}); row('tags').click(position={'x': 60, 'y': 8}); L = T(); check('deeper; the numbers of an array', L[10:19] == ['      home: {', '        city: "Тверь"', '        geo: {lat: 1.5}', '      }', '      tags: [', '        0: 1', '        1: 2', '        2: 3', '      ]'], L[10:19])
    # the threads end at the rows in sight: just left of each there is light, as many as rows
    ENDS = "(() => { const b = $('rqAnsBody'), B = b.getBoundingClientRect(), O = $('rqCols').getBoundingClientRect(), rows = [...b.querySelectorAll('.nh, .nr')].map(e => e.getBoundingClientRect()).filter(r => r.height && r.top + r.height / 2 >= B.top + 4 && r.top + r.height / 2 <= B.bottom - 6).map(r => Math.round(r.top + r.height / 2 - O.top)); const box = { x: B.left - O.left, y: B.top - O.top, h: B.height }; return JSON.stringify([rows, rqTreeLines(b, box).map(l => Math.round(l.y))]); })()"
    a, c = json.loads(ev(pg, ENDS)); check('a thread to every row in sight', len(a) > 8 and a == c, [a, c])
    ev(pg, "$('rqAnsBody').scrollTop = 200"); pg.wait_for_timeout(200); a, c = json.loads(ev(pg, ENDS)); check('scrolled: the same', len(a) > 8 and a == c, [a, c]); ev(pg, "$('rqAnsBody').scrollTop = 0")
    row('client').click(position={'x': 60, 'y': 8}); pg.wait_for_timeout(200); a, c = json.loads(ev(pg, ENDS)); check('folded back: one line, and the threads', len(T()) == 12 and sign('client') == '"+"' and a == c and len(a) == 12, [a, c])
    row('client').click(position={'x': 60, 'y': 8}); check('unfolded again: what was open inside is open', '        geo: {lat: 1.5}' in T()); row('client').click(position={'x': 60, 'y': 8})
    # selecting is not a click
    w = row('client').bounding_box(); pg.mouse.move(w['x'] + 40, w['y'] + 10); pg.mouse.down(); pg.mouse.move(w['x'] + 200, w['y'] + 10, steps=4); pg.mouse.up(); check('a selection by the mouse does not unfold', len(T()) == 12 and len(ev(pg, 'getSelection().toString()')) > 4); pg.mouse.click(w['x'] + 40, w['y'] - 40); ev(pg, 'getSelection().removeAllRanges()')
    # a long array comes by parts
    row('list').click(position={'x': 40, 'y': 8}); L = T(); check('2000 elements: the first 500 and how many are left', L[10] == '      0: {n: 0, s: "<0>"}' and L[509] == '      499: {n: 499, s: "<499>"}' and L[510].strip() == 'ещё 1500' and len(L) == 514, L[508:])
    pg.locator('#rqAnsBody .nm').click(); L = T(); check('a click brings the next ones', L[510] == '      500: {n: 500, s: "<500>"}' and L[1010].strip() == 'ещё 1000', L[1008:]); check('no errors in the tree', not pg.errs, pg.errs)
    # the colours are those of the code, by the palette chosen now, with no drawing anew
    HUES = "(() => { const c = e => getComputedStyle(e).color, q = s => c(document.querySelector('#rqAnsBody ' + s)), hl = k => { const e = document.createElement('span'); e.className = k; $('hl').appendChild(e); const v = c(e); e.remove(); return v; }; return ['v', 's', 'n'].map(k => [q('.' + k), hl(k)]); })()"
    pg.evaluate("document.querySelector('#rqAnsBody').__same = 1"); seen = [];
    for i in range(9): pg.evaluate('i => setSyn(i)', i); seen.append(ev(pg, HUES))
    check('nine palettes: a key, a string, a number as in the code', all(a == b for h in seen for a, b in h) and all(len({a for a, _ in h}) == 3 for h in seen) and len({str(h) for h in seen}) == 9 and ev(pg, "$('rqAnsBody').__same") == 1, seen); pg.evaluate('setSyn(0)')
    was = pg.evaluate('themeI'); pg.evaluate('setTheme(11)'); pg.wait_for_timeout(400); bad = []   # «пыль»: as the filter of the editor makes them
    for i in range(9):
        pg.evaluate('i => setSyn(i)', i); num = lambda c: [float(x) for x in re.findall(r'[\d.]+', c)][:3]
        for a, b in json.loads(ev(pg, 'JSON.stringify(' + HUES + ')')):
            if max(abs(x - y) for x, y in zip(num(a), pg.evaluate('c => ltTurn(c, 1.3)', num(b)))) > 2 or max(num(a)) > 150: bad.append([i, a, b])
    check('«пыль», nine palettes: the colours of the code there, dark on the paper', not bad, bad); pg.evaluate('i => { setSyn(0); setTheme(i); }', was)
    check('true and null are as a number', ev(pg, "[...document.querySelectorAll('#rqAnsBody .n')].slice(0, 3).map(e => e.textContent).join()") == '7,true,null')
    # over 1 MB
    check('over 1 MB: shown by parts', len(MANY.encode()) > 1e6 and go(pg, '/many', '200 ') and T()[501].strip() == 'ещё 13500' and T()[1] == '    0: {id: 0, name: "Имя 0", tags: […], sub: {…}}', T()[:2] + T()[500:])
    print('  1 MB:', ev(pg, "(() => { const body = JSON.stringify(JSON.parse(rqNow().ans.text)), t = performance.now(); rqTake({ status: 200, headers: [], body }, []); const t1 = performance.now(); rqDrawAns(); $('rqAnsBody').offsetHeight; return [Math.round(t1 - t) + ' ms to take', Math.round(performance.now() - t1) + ' ms to show', $('rqAnsBody').querySelectorAll('*').length + ' elements', rqNow().ans.size + ' B'].join(', '); })()"))

    # 6: the login is old
    for path, code in (('/html', '200'), ('/go', '302'), ('/login', '401')):
        check(f'{path}: amber, «похоже, вход устарел»', go(pg, path, code + ' warn') and ev(pg, "$('rqLoginAns').textContent") == 'похоже, вход устарелобновить вход' and ev(pg, "$('rqRelog').hidden"), ev(pg, "$('rqLoginAns').textContent"))
    check('a redirect was not followed', [h['path'] for h in HITS[-2:]] == ['/go', '/login'] and HITS[-1]['method'] == 'POST'); check('the answer is under the line', 'unauthorized' in ev(pg, "$('rqAnsBody').textContent"))
    pg.click('#rqRelogBig'); check('the button opens the field', ev(pg, "document.activeElement === $('rqCurl2') && $('rqCurl2').placeholder") == 'вставь свежий cURL любого запроса этого сайта')
    n = len(HITS); was = pg.evaluate('JSON.stringify([RQ.sites, RQ.items.map(q => [q.method, q.url, q.body, q.name, q.headers])])'); same = lambda: pg.evaluate('JSON.stringify([RQ.sites, RQ.items.map(q => [q.method, q.url, q.body, q.name, q.headers])])') == was
    for text, why in (('wget x', 'это не похоже на cURL: он начинается со слова curl и содержит адрес'), (curl(ORDERS, 'fresh'), f'это другой сайт, api.example.test. Нужен запрос с {SITE[7:]}'), (f"curl '{SITE}/x' -H 'Accept: a/b'", 'в этом cURL нет данных входа, возьми запрос после входа на сайт')):
        paste(pg, 'rqCurl2', text); check(f'«{why[:22]}…», nothing changed', waits(pg, f"(document.querySelector('#rqLoginAns .bad') || {{}}).textContent === {json.dumps(why)}", why[:22]) and same(), ev(pg, "$('rqLoginAns').textContent"))
    pg.keyboard.press('Escape'); check('Esc closes the field, not the window', ev(pg, "!$('rqCurl2') && !$('rq').hidden && !!$('rqRelogBig')")); pg.click('#rqRelogBig')
    paste(pg, 'rqCurl2', curl(SITE + '/any', S + '-fresh', '{"other": 1}')); check('a fresh one: said so', waits(pg, "$('rqLoginAns').textContent === 'вход обновлён для всех запросов сайта'", 'the login') and ev(pg, "!$('rqRelog').hidden"))
    now = json.loads(pg.evaluate('JSON.stringify([RQ.sites, RQ.items.map(q => [q.method, q.url, q.body, q.name, q.headers])])')); check('only the login of the site is new', now[1] == json.loads(was)[1] and ['Cookie', S + '-fresh'] in now[0][-1]['headers'], now[0])
    check('it is kept, nothing was sent by itself', saved(pg, lambda k: ['Cookie', S + '-fresh'] in k['sites'][0]['headers']) and len(HITS) == n)
    pg.click('#rqList .row >> nth=0'); pg.click('#rqGo'); check('the other request of the site goes with the new login, its address and body as they were', waits(pg, STAT + " === '200 '", '200') and HITS[-1]['headers']['Cookie'] == S + '-fresh' and HITS[-1]['path'] == '/login' and json.loads(HITS[-1]['body']) == {'n': 2}, HITS[-1])
    pg.click('#rqRelog'); check('«обновить вход» under the body, with no refusal', ev(pg, "document.activeElement === $('rqCurl2') && !!$('rqLoginReq').firstChild && !$('rqLoginAns').firstChild")); pg.click('#rqRelog'); check('the second click closes it', ev(pg, "!$('rqCurl2')"))

    # the headers by hand
    pg.click('#rqFold'); pg.click('#rqNewHead'); pg.keyboard.type('X-Trace: one'); pg.keyboard.press('Enter'); check('a header added by hand', heads(pg).get('X-Trace') == 'one' and ev(pg, "document.activeElement === $('rqNewHead') && $('rqNewHead').value === ''"), heads(pg))
    paste(pg, 'rqNewHead', 'X-A: 1\r\nX-Trace: two\r\n:path: /x\r\nUser-Agent: mine'); h = heads(pg); check('several lines at once, the same name is replaced', h['X-A'] == '1' and h['X-Trace'] == 'two' and h['User-Agent'] == 'mine' and ':path' not in h, h)
    pg.click('#rqNewHead'); pg.keyboard.type('nonsense'); pg.keyboard.press('Enter'); check('not a header: said so, the text stays', ev(pg, "document.querySelector('#rqHeads .bad').textContent") == 'нужно так: «Имя: значение»' and ev(pg, "$('rqNewHead').value") == 'nonsense'); pg.fill('#rqNewHead', '')
    pg.click('#rqHeads button:text-is("1")'); pg.keyboard.press('Meta+a'); pg.keyboard.type('changed'); ev(pg, "$('rqHeadIn').dispatchEvent(new FocusEvent('focusout', { bubbles: true }))"); check('the browser window lost the focus: the field stays', ev(pg, "!!$('rqHeadIn')")); pg.click('#rqGo')
    check('an edited value and the added ones reach the site', waits(pg, "!RQ.sending", 'sent') and until(lambda: HITS[-1]['headers'].get('X-A') == 'changed') and HITS[-1]['headers'].get('X-Trace') == 'two' and HITS[-1]['headers'].get('User-Agent') == 'mine', HITS[-1]['headers'])
    pg.click('#rqHeads button:text-is("changed")'); pg.keyboard.press('Meta+a'); pg.keyboard.press('Delete'); pg.keyboard.press('Enter'); check('an emptied value takes the header away', 'X-A' not in heads(pg) and saved(pg, lambda k: 'X-A' not in [h[0] for h in k['items'][0]['headers']]))
    pg.click('#rqHeads .hid >> nth=0'); pg.click('#rqHeads .hid >> nth=0'); pg.keyboard.press('Meta+a'); pg.keyboard.type(S + '-hand'); pg.keyboard.press('Enter'); check('the login edited by hand is of the site, and covered again', saved(pg, lambda k: ['Cookie', S + '-hand'] in k['sites'][0]['headers']) and S not in ev(pg, "$('rqHeads').innerHTML"))

    pg.click('#rqNewHead'); pg.keyboard.type('X-Last: 5'); pg.keyboard.press('Escape'); check('a header typed and not entered is kept when the window closes', ev(pg, "$('rq').hidden") and saved(pg, lambda k: ['X-Last', '5'] in k['items'][0]['headers'])); opened(pg)
    pg.click('#rqHeads button:text-is("5")'); pg.keyboard.type('6'); pg.click('#rqHeads .hid >> nth=0'); check('one click from a field to a covered value: kept, and that one opens', heads(pg)['X-Last'] == '56' and ev(pg, "!!document.querySelector('#rqHeads .hid.open')"), heads(pg)); pg.click('#rqFold'); pg.click('#rqFold')

    # the headers of the answer: secrets covered as in the request, none in the page of a closed window
    check('an answer with Set-Cookie', go(pg, '/cookies', '200 ')); ah = lambda: ev(pg, "Object.fromEntries([...document.querySelectorAll('#rqAnsHeads dt')].map(t => [t.textContent, t.nextElementSibling.textContent]))")
    check('folded: no value of it in the page', S not in ev(pg, "$('rqAns').innerHTML")); pg.click('#rqAnsFold'); h = ah()
    check('unfolded: covered by the name, others plain, nothing in the hints', h.get('Set-Cookie') == '•••••• 27 знаков' and h.get('X-Auth-Token') == '•••••• 23 знака' and h.get('X-Note') == 'plain' and S not in ev(pg, "$('rqAns').innerHTML") and ev(pg, "!document.querySelector('#rqAns [title]')"), h)
    pg.click('#rqAnsHeads .hid >> nth=0'); h = ah(); check('a click opens one', h.get('Set-Cookie') == 'sid=' + S + '-set' and h.get('X-Auth-Token', '').startswith('••'), h); pg.click('#rqAnsHeads .hid >> nth=0'); check('the second covers it', S not in ev(pg, "$('rqAns').innerHTML"))
    pg.click('#rqAnsHeads .hid >> nth=0'); pg.click('#rqClose'); check('closed: no answer and no value of it in the page', ev(pg, "$('rqAnsIn').innerHTML") == '' and S not in ev(pg, "$('rq').innerHTML"))
    opened(pg); check('opened again: the answer is there, covered', ev(pg, STAT) == '200 ' and ah().get('Set-Cookie', '').startswith('••') and S not in ev(pg, "$('rqAns').innerHTML")); pg.click('#rqAnsFold')

    # an answer that comes while a fresh login is put in: the field stays, with what is in it
    pg.fill('#rqUrl', SITE + '/wait'); pg.click('#rqGo'); pg.click('#rqRelog'); pg.keyboard.type('cur'); wait(pg, '!RQ.sending', 'the answer'); check('the field for a login stays through an answer', ev(pg, STAT) == '401 warn' and ev(pg, "!!$('rqCurl2') && $('rqCurl2').value === 'cur' && document.activeElement === $('rqCurl2')"))
    pg.focus('#rqBody'); pg.click('#rqGo'); pg.focus('#rqBody'); wait(pg, '!RQ.sending', 'the answer'); check('and takes no focus from the body', ev(pg, "!!$('rqCurl2') && document.activeElement === $('rqBody')"))
    ev(pg, "(() => { const c = call; window.__call = c; call = async (op, a) => { const r = await c(op, a); if (op === 'reqcurl') await new Promise(f => setTimeout(f, 2000)); return r; }; })()"); pg.click('#rqGo')
    if ev(pg, "!!$('rqCurl2')"): paste(pg, 'rqCurl2', curl(SITE + '/any', S + '-midway'))
    wait(pg, '!RQ.sending', 'the answer'); check('a cURL pasted before the answer is not thrown away', waits(pg, "!!document.querySelector('#rq .login.done')", 'the login') and saved(pg, lambda k: ['Cookie', S + '-midway'] in k['sites'][0]['headers'])); ev(pg, 'call = __call; 0')

    # what stays behind
    store = pg.evaluate("JSON.stringify([{...localStorage}, {...sessionStorage}])"); disk = open(FILE, encoding='utf-8').read() + open(OWN, encoding='utf-8').read()
    check('no answer on the disk, no secret or answer in the browser and the log', '77015' not in disk and 'unauthorized' not in disk and not [w for w in (S, '77015') if w in store or w in open(srv.log).read()]); check('no errors', not pg.errs, pg.errs)
    time.sleep(2); n = len(HITS); pg.evaluate('__own.length = 0'); time.sleep(2); check('at rest with an answer shown: no timers, no frames, nothing sent', pg.evaluate('__own') == [] and pg.evaluate('__iv.size') == 0 and len(HITS) == n, pg.evaluate('__own')); time.sleep(.3)
    pg.focus('#rqGo'); pg.keyboard.down('Enter'); [pg.keyboard.down('Enter') for _ in range(4)]; pg.keyboard.up('Enter'); wait(pg, '!RQ.sending', 'sent'); time.sleep(.3); check('Enter held on the button sends once', len(HITS) == n + 1, len(HITS) - n)
    pg.fill('#rqUrl', SITE + '/slow'); pg.click('#rqGo'); until(lambda: HITS[-1]['path'] == '/slow'); n = len(GONE); pg.context.close(); check('the tab closed: curl is gone', until(lambda: len(GONE) == n + 1), GONE)

    # the page is left right after an edit: nothing is lost
    pg = page(br, srv.url, init=OPS + MINE); ready(pg); check('closed: no listener of leaving', pg.evaluate('__ph') == 0); opened(pg); check('open: one', pg.evaluate('__ph') == 1); pg.keyboard.press('Escape'); check('closed again: none', pg.evaluate('__ph') == 0); opened(pg)
    pg.fill('#rqBody', '{"left": 1}'); pg.reload(); check('an edit and a reload at once: kept', saved(pg, lambda k: k['items'][0]['body'] == '{"left": 1}')); ready(pg); opened(pg); check('and shown', ev(pg, "$('rqBody').value") == '{"left": 1}')
    pg.click('#rqFold'); pg.click('#rqNewHead'); pg.keyboard.type('X-Left: 1'); pg.reload(); check('a header typed and not entered: kept', saved(pg, lambda k: ['X-Left', '1'] in k['items'][0]['headers'])); ready(pg); opened(pg)
    pg.click('#rqFold'); pg.click('#rqHeads .hid >> nth=0'); pg.click('#rqHeads .hid >> nth=0'); pg.keyboard.press('Meta+a'); pg.keyboard.type(S + '-left'); pg.reload(); check('a login typed into its field: kept', saved(pg, lambda k: ['Cookie', S + '-left'] in k['sites'][0]['headers'])); ready(pg); opened(pg)
    pg.click('#rqFold'); pg.click('#rqHeads .hid >> nth=0'); pg.click('#rqHeads .hid >> nth=0'); pg.keyboard.press('Meta+a'); pg.keyboard.press('Delete'); pg.reload(); time.sleep(.6); check('an emptied field does not take the login away', ['Cookie', S + '-left'] in kept()['sites'][0]['headers']); ready(pg); opened(pg)

    # the list was changed elsewhere while the window was closed
    pg.fill('#rqUrl', SITE + '/v1/orders'); pg.click('#rqGo'); wait(pg, STAT + " === '200 '", '200'); pg.keyboard.press('Escape'); saved(pg, lambda k: k['items'][0]['url'].endswith('/v1/orders')); time.sleep(.3); k = kept()
    k['items'][0]['name'] = 'Снаружи'; k['items'].append(dict(k['items'][0], id='other', name='Второй Beacon')); k['last'] = 'other'; k['sites'][0]['headers'] = [['Cookie', S + '-outside']]; sites = k.pop('sites'); [json.dump([o], open(f, 'w', encoding='utf-8'), ensure_ascii=False) for f, o in ((OWN, k), (FILE, {'v': 1, 'sites': sites}))]
    opened(pg); r = rows(pg); check('changed outside: the new list is shown, the same request and its answer stay', any(x.endswith(' Снаружи') for x in r) and any(x.endswith(' Второй Beacon') for x in r) and ev(pg, "$('rqName').value") == 'Снаружи' and ev(pg, STAT) == '200 ', r)
    pg.fill('#rqName', 'Мой'); pg.keyboard.press('Escape'); check('the next edit writes nothing over', saved(pg, lambda k: k['items'][0]['name'] == 'Мой') and kept()['items'][-1]['id'] == 'other' and ['Cookie', S + '-outside'] in kept()['sites'][0]['headers']); check('no errors on leaving', not pg.errs, pg.errs); pg.context.close()

    # over SSH: the list only by POST /reqs to the page's own address, never by the socket; the cURL is read by the far server
    pg = page(br, srv.url, init=OPS); ready(pg); got = []; pg.route('**/reqs', lambda r: (got.append(r.request.post_data_json), r.fulfill(json={'ok': True, 'items': [], 'has': False})))
    pg.evaluate('tkFar = true'); opened(pg); paste(pg, 'rqCurl0', curl(ORDERS)); wait(pg, "!$('rqReq').hidden", 'the request'); wait(pg, '!RQ.dirty && !RQ.saving', 'the saving'); pg.wait_for_timeout(300)
    check('SSH: read and saved by POST /reqs', [g['op'] for g in got] == ['reqs', 'reqssave'] and ['Cookie', S] in got[1]['items'][0]['sites'][0]['headers'] and all(g['root'] == pg.evaluate('myDir') for g in got), json.dumps(got)[:300])
    check('SSH: nothing of the list by the socket, reqcurl by it', ops(pg, 'reqs') == 0 and ops(pg, 'reqssave') == 0 and ops(pg, 'reqcurl') == 1)
    pg.fill('#rqUrl', SITE + '/v1/orders'); pg.click('#rqGo'); check('SSH: the request itself goes by the socket', waits(pg, STAT + " === '200 '", '200') and ops(pg, 'reqsend') == 1 and [g['op'] for g in got][0] == 'reqs' and set(g['op'] for g in got[1:]) == {'reqssave'}); pg.context.close()

    # over SSH the page is left right after an edit: a POST that outlives it
    pg = page(br, srv.url); ready(pg); far = []; pg.context.route('**/reqs', lambda r: (far.append(r.request.post_data_json), r.fulfill(json={'ok': True, 'items': [{'items': [{'id': 'a', 'name': 'n', 'url': ORDERS}]}], 'has': True})))
    pg.evaluate("tkFar = true; { const f = fetch; fetch = (u, o) => { if (String(u) === '/reqs') sessionStorage.setItem('test-ka', String(!!o.keepalive)); return f(u, o); }; }"); opened(pg); pg.fill('#rqBody', 'left'); pg.reload(); ready(pg)
    check('SSH: an edit and a reload at once: sent by a keepalive POST', pg.evaluate("sessionStorage.getItem('test-ka')") == 'true', [far[-1:], pg.evaluate("sessionStorage.getItem('test-ka')")]); pg.context.close()

    # a list that cannot be read is not written over
    pg = page(br, srv.url, init=OPS); ready(pg); was = open(FILE).read() + open(OWN).read(); pg.route('**/reqs', lambda r: r.abort()); pg.evaluate('tkFar = true; rqOpen()'); pg.wait_for_timeout(500)
    check('not read: the window does not open and nothing is saved', ev(pg, "$('rq').hidden") and open(FILE).read() + open(OWN).read() == was); pg.context.close()

    # two projects: a list for each, the logins for both; what was kept as one list before is where both start
    H = tempfile.mkdtemp(prefix='home-', dir=TMP); FILE = os.path.join(H, '.beacon', 'requests.json'); [os.makedirs(os.path.join(H, d)) for d in ('one', 'two', '.beacon')]; [open(os.path.join(H, d, 'app.ts'), 'w').write('const a = 1;\n') for d in ('one', 'two')]
    old = {'v': 1, 'sites': [{'origin': 'https://api.example.test', 'headers': [['Cookie', S]]}], 'items': [{'id': 'old', 'name': 'Прежний', 'method': 'GET', 'url': ORDERS, 'body': '', 'headers': [], 'insecure': False}], 'last': 'old'}; json.dump([old], open(FILE, 'w', encoding='utf-8'), ensure_ascii=False)
    srv = start(binary, os.path.join(H, 'one'), home=H); pg = page(br, srv.url, init=OPS); ready(pg); names = "RQ.items.map(q => q.name).join()"
    def go(d): pg.evaluate("d => chroot(d)", '~/' + d); wait(pg, f"myDir === '~/{d}'", d); pg.keyboard.press('Escape')
    opened(pg); check('the first project starts with the list from before', ev(pg, names) == 'Прежний'); pg.fill('#rqName', 'Первый'); pg.keyboard.press('Escape'); OWN = own(srv, 'one'); check('saved as its own', saved(pg, lambda k: k['items'][0]['name'] == 'Первый'))
    go('two'); opened(pg); check('the second one starts with the list from before, too', ev(pg, names) == 'Прежний'); pg.click('#rqAdd'); paste(pg, 'rqCurl0', curl('https://two.example.test/x', S + '-two')); wait(pg, 'RQ.items.length === 2', 'the request'); pg.keyboard.type('Второй'); pg.keyboard.press('Escape'); OWN = own(srv, 'two')
    check('its list is saved, the logins are common', saved(pg, lambda k: k['items'][0]['name'] == 'Второй' and [s['origin'] for s in k['sites']] == ['https://api.example.test', 'https://two.example.test']))
    go('one'); opened(pg); check('back in the first: its own list', ev(pg, names) == 'Первый'); pg.fill('#rqUrl', 'https://two.example.test/y'); check('and the login given in the second serves it', ev(pg, f"rqMerge(rqNow()).some(h => h[1] === '{S}-two')")); pg.keyboard.press('Escape'); wait(pg, '!RQ.dirty && !RQ.saving', 'the saving')
    # an edit that could not be saved is not written into the project opened next
    opened(pg); ev(pg, "(() => { const c = call; window.__call = c; call = (op, a) => op === 'reqssave' ? Promise.reject(new Error('offline')) : c(op, a); })()"); pg.fill('#rqName', 'Чужой'); pg.keyboard.press('Escape'); wait(pg, 'RQ.dirty && !RQ.saving', 'the failure'); ev(pg, 'call = __call; 0')
    was = open(OWN).read(); go('two'); opened(pg); check('a list not saved does not go to another project', 'Чужой' not in ev(pg, names) and 'Второй' in ev(pg, names)); pg.keyboard.press('Escape'); time.sleep(.6); check('nor to its file', open(OWN).read() == was)
    go('one'); opened(pg); pg.fill('#rqUrl', ORDERS); pg.keyboard.press('Tab'); ev(pg, "RQ.heads || $('rqFold').click(); 0"); pg.click('#rqHeads .hid >> nth=0'); pg.click('#rqHeads .hid >> nth=0'); pg.keyboard.press('Meta+a'); pg.keyboard.press('Delete'); pg.keyboard.press('Enter'); OWN = own(srv, 'one')
    check('a login cleared by hand is gone from the disk, the other one stays', saved(pg, lambda k: [s['origin'] for s in k['sites']] == ['https://two.example.test'])); pg.keyboard.press('Escape')
    common = json.load(open(FILE, encoding='utf-8'))[0]; check('the list from before is as it was', common['items'] == old['items'] and common['last'] == 'old'); check('two projects: no errors', not pg.errs, pg.errs); pg.context.close()
done('requests')
