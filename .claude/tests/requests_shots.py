# З16: pictures of the window of requests in the states of the owner's mock-up («Запросы — макет владельца.html»), 1440×900, with the mock-up's own made-up
# data, to lay beside it. The answers are given by the page itself (call is replaced here): nothing is sent anywhere. What works is checked by requests.py.
#   REQ_SHOTS=<folder> python3 .claude/tests/requests_shots.py
import json
from beacon_test import *

if not os.environ.get('REQ_SHOTS'): print('requests_shots: 0 passed, 0 failed (skipped: REQ_SHOTS is not set)'); sys.exit(0)
os.makedirs(os.environ['REQ_SHOTS'], exist_ok=True)
D = 'demo-value-not-real'; API, PORTAL = 'https://api.example.test', 'https://portal.example.test'
BODY = json.dumps({'clientId': 1042, 'product': 'demo-card', 'amount': 15000, 'currency': 'RUB', 'options': {'notify': False, 'comment': 'проверка'}}, ensure_ascii=False, indent=2)
NAMES = [('POST', 'Создать заявку'), ('GET', 'Список заявок'), ('GET', 'Карточка клиента'), ('POST', 'Пересчитать лимит'), ('POST', 'Закрыть смену'), ('GET', 'Справочник городов')]
LOGIN = [['Origin', PORTAL], ['Referer', PORTAL + '/'], ['User-Agent', 'Mozilla/5.0'], ['Cookie', (D + '; ') * 59 + D], ['X-Session', D], ['X-Csrf-Token', D], ['X-Request-Id', 'demo-request-1']]
def item(i, site): return {'id': f'{site[8:11]}{i}', 'name': NAMES[i][1], 'method': NAMES[i][0], 'url': site + '/v1/orders', 'body': '' if NAMES[i][0] == 'GET' else '{\n  "clientId": 1042\n}' if i else BODY, 'headers': [['Accept', 'application/json'], ['Content-Type', 'application/json']], 'insecure': False}
some = [item(i, API) for i in range(4)] + [item(i, PORTAL) for i in (4, 5)]; full = [item(i, s) for s in (API, PORTAL) for i in range(6)]
HEADS = [['Content-Type', 'application/json; charset=utf-8'], ['Content-Length', '1228'], ['Date', 'Tue, 15 Jan 2030 10:24:00 GMT'], ['Cache-Control', 'no-store'], ['Vary', 'Origin'], ['X-Request-Id', 'demo-request-1']]
def ans(status, ms, size, body): return {'ok': True, 'status': status, 'proto': 'HTTP/2', 'ms': ms, 'size': size, 'headers': HEADS, 'body': body, 'bin': False, 'cut': False}
OK = ans(200, 184, 1228, '{"orderId": 77015, "status": "created", "client": {"id": 1042, "name": "Тестовый Клиент"}, "steps": [{"code": "check", "ok": true}, {"code": "limit", "ok": true}], "createdAt": "2030-01-15T10:24:00Z"}')
BAD = ans(422, 97, 88, '{"error": "validation", "field": "amount", "message": "Сумма больше лимита"}'); OLD = ans(401, 41, 25, '{"error": "unauthorized"}'); DOWN = {'ok': True, 'down': 'curl: (28) Connection timed out after 10001 milliseconds'}
# __ans: what reqsend answers, null: nothing yet
STUB = "(() => { const c = call; call = (op, a) => op === 'reqsend' ? (__ans ? Promise.resolve(__ans) : new Promise(() => {})) : op === 'reqstop' ? Promise.resolve({ ok: true }) : c(op, a); })()"

binary = build(); srv = start(binary, project(), home=tempfile.mkdtemp(prefix='home-', dir=TMP)); FILE = os.path.join(srv.home, '.beacon', 'requests.json')
with browser() as br:
    def state(items):
        shutil.rmtree(FILE[:-5], ignore_errors=True); os.makedirs(os.path.dirname(FILE), exist_ok=True); json.dump([{'v': 1, 'sites': [{'origin': s, 'headers': LOGIN} for s in (API, PORTAL)], 'items': items, 'last': items[0]['id'] if items else ''}], open(FILE, 'w', encoding='utf-8'), ensure_ascii=False)
        pg = page(br, srv.url); ready(pg); open_file(pg, 'app.ts'); pg.evaluate(STUB); pg.evaluate('rqOpen()'); wait(pg, "!$('rq').hidden", 'the window'); wait(pg, "$('rqFx').width > 0 && getComputedStyle($('rq')).opacity === '1'", 'the first frames', 30); pg.wait_for_timeout(300); return pg
    def send(pg, a): pg.evaluate('a => { window.__ans = a; }', a); pg.click('#rqGo'); a and wait(pg, '!RQ.sending', 'the answer'); pg.mouse.move(1430, 890)
    def snap(pg, name, close=True):
        pg.wait_for_timeout(1900); shot(pg, 'REQ_SHOTS', name + '.png'); check(name, not pg.errs, pg.errs); close and pg.context.close()
    snap(state([]), '1'); pg = state(some); pg.click('#rqAdd'); pg.mouse.move(1430, 890); snap(pg, 'add')
    pg = state([]); pg.focus('#rqCurl0'); pg.evaluate("t => { const d = new DataTransfer(); d.setData('text/plain', t); document.activeElement.dispatchEvent(new ClipboardEvent('paste', { clipboardData: d, bubbles: true, cancelable: true })); }", f"curl '{API}/v1/orders' " + ' '.join(f"-H '{n}: {v}'" for n, v in some[0]['headers'] + LOGIN) + f" --data-raw '{BODY}'")
    wait(pg, "!$('rqReq').hidden", 'the request'); snap(pg, '2')
    pg = state(some); send(pg, OK); snap(pg, '4', False); pg.wait_for_timeout(600); send(pg, None); pg.wait_for_timeout(1200); snap(pg, '3')
    pg = state(some); send(pg, OK); pg.fill('#rqBody', '{"a": 1,}'); snap(pg, 'json', False); send(pg, None); pg.click('#rqGo'); pg.mouse.move(1430, 890); snap(pg, 'stop')   # not in the mock-up: the two lines of the requirements (D461)
    for name, a in (('5-422', BAD), ('5-down', DOWN)): pg = state(some); send(pg, a); snap(pg, name)
    pg = state(some); send(pg, OLD); snap(pg, '6', False); pg.click('#rqRelogBig'); snap(pg, '6-field', False)
    pg.evaluate("t => { const d = new DataTransfer(); d.setData('text/plain', t); $('rqCurl2').dispatchEvent(new ClipboardEvent('paste', { clipboardData: d, bubbles: true, cancelable: true })); }", f"curl '{API}/v1/x' -b '{D}'"); wait(pg, "!!document.querySelector('.login.done')", 'the login'); snap(pg, '6-done')
    pg = state(full); send(pg, OK); r = pg.locator('#rqList .row').nth(3); r.hover(); r.locator('.del').click(); snap(pg, '7')
    pg = state(some); send(pg, OK); pg.click('#rqFold'); pg.click('#rqHeads .hid >> nth=1'); snap(pg, '8')
done('requests_shots')
