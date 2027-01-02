# Камин, часть 15, step 1: the window of requests is drawn through a list of looks (rqLooks; RQ_LOOK, the first look, is the window as it was).
#   L1 rqLooks and RQ_LOOK are there, RQ_LOOK is the look when no other one is on
#   L2 in every state of the window its markup, the values of its fields and the focus are those of requests_looks.json, taken from the code before the looks were split off;
#      a covered value is not in the markup (S, the made-up one, is looked for in every state but those where it was opened)
#   L3 a look put into rqLooks draws the window: no canvas and no frames of the light, the state by tell(), the words of a covered value by hid(), the cover; a switch in the open window
#      stops nothing and loses nothing
#   Only made-up requests to a made-up site on 127.0.0.1, in a temporary HOME.
#   python3 .claude/tests/requests_looks.py             compare
#   BEACON_RECORD=1 python3 .claude/tests/requests_looks.py   write requests_looks.json anew (only when the look of the window is changed on purpose)
import hashlib, http.server, json, select, socket, threading
from beacon_test import *

GOLD = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'requests_looks.json'); REC = bool(os.environ.get('BEACON_RECORD'))
S, S2 = 'demo-value-not-real', 'demo-fresh-not-real'
JS = json.dumps({'id': 7, 'name': 'Анна', 'ok': True, 'none': None, 'client': {'city': 'Тверь', 'tags': [1, 2, 3]}, 'empty': {}, 'list': [{'a': i} for i in range(3)]}, ensure_ascii=False)
HITS = []
class Site(http.server.BaseHTTPRequestHandler):
    protocol_version = 'HTTP/1.1'
    def log_message(self, *a): pass
    def out(self, code, body, kind='application/json; charset=utf-8', **h):
        b = body if isinstance(body, bytes) else body.encode(); self.send_response_only(code); self.send_header('Content-Type', kind); self.send_header('Content-Length', str(len(b)))   # no Date and no Server: they differ from run to run
        for k, v in h.items(): self.send_header(k.replace('_', '-'), v)
        self.end_headers(); self.wfile.write(b)
    def do(self):
        self.rfile.read(int(self.headers.get('Content-Length') or 0)); p = self.path; HITS.append(p)
        if p == '/slow':
            for _ in range(200):
                if select.select([self.connection], [], [], .05)[0] and not self.connection.recv(1, socket.MSG_PEEK): self.close_connection = True; return
            self.out(200, JS)
        elif p == '/login': self.out(200, JS) if S2 in self.headers.get('Cookie', '') else self.out(401, '{"error": "unauthorized"}')
        elif p == '/403': self.out(403, '')
        elif p == '/go': self.out(302, '', Location='/login')
        elif p == '/500': self.out(500, '{"error": "internal"}')
        elif p == '/422': self.out(422, '{"error": "validation"}')
        elif p == '/html': self.out(200, '<html><b>вход</b></html>', 'text/html; charset=utf-8')
        elif p == '/text': self.out(200, 'просто <b>текст</b> 12\nвторая строка', 'text/plain; charset=utf-8')
        elif p == '/bin': self.out(200, b'\x89PNG\xff\xfe' * 300, 'image/png')
        elif p == '/empty': self.out(200, '')
        elif p == '/big': self.out(200, json.dumps(['x' * 90] * 24000))               # over 2 MB: shown as text
        elif p == '/many': self.out(200, json.dumps([{'i': i} for i in range(700)]))
        elif p == '/cookies': self.out(200, JS, Set_Cookie='sid=' + S + '-set', X_Auth_Token=S + '-tok', X_Note='plain')
        else: self.out(200, JS)
    do_GET = do_POST = do_DELETE = do
class Quiet(http.server.ThreadingHTTPServer):
    daemon_threads = True
    def handle_error(self, *a): pass
web = Quiet(('127.0.0.1', 0), Site); threading.Thread(target=web.serve_forever, daemon=True).start(); SITE = f'http://127.0.0.1:{web.server_port}'
off = socket.socket(); off.bind(('127.0.0.1', 0)); DEAD = f'http://127.0.0.1:{off.getsockname()[1]}'                                            # bound and not listening: nobody answers there

def curl(path, sec=S, body='{"id": 1042, "name": "demo", "ok": true}', host=None):
    return f"curl '{(host or SITE) + path}' -H 'Accept: application/json' -H 'Content-Type: application/json' -H 'Origin: https://portal.example.test' -b 'sid={sec}' -H 'X-Session: {sec}'" + (f" --data-raw '{body}'" if body else '')
def paste(pg, box, text):
    pg.focus('#' + box)
    pg.evaluate("([id, t]) => { const d = new DataTransfer(); d.setData('text/plain', t); document.getElementById(id).dispatchEvent(new ClipboardEvent('paste', { clipboardData: d, bubbles: true, cancelable: true })); }", [box, text])
def add(pg, text, name):
    n = pg.locator('#rqList .row').count(); paste(pg, 'rqCurl1' if n and ev(pg, '!!RQ.cur') else 'rqCurl0', text); wait(pg, f"document.querySelectorAll('#rqList .row').length === {n + 1}", 'the request in the list'); pg.keyboard.type(name)
def opened(pg): ev(pg, 'void rqOpen()'); wait(pg, "!$('rq').hidden", 'the window')
def send(pg, path, cond="RQ.items.find(q => q.id === RQ.cur).ans"):
    ev(pg, "void (rqNow().ans = undefined, rqDraw())"); pg.fill('#rqUrl', path if path.startswith('http') else SITE + path); pg.click('#rqGo'); wait(pg, "!RQ.sending && " + cond, 'the answer of ' + path, 20)

SNAP = """(() => { const c = $('rq').cloneNode(true), out = id => { const e = c.querySelector('#' + id); if (!e) return null; const h = e.innerHTML; e.innerHTML = ''; return h; }; if (RQ.sending) c.querySelector('#rqSec').textContent = 'T'; else c.querySelector('#rqSec').textContent = '';
  const a = document.activeElement, v = {}; for (const e of $('rq').querySelectorAll('input, textarea, select')) v[e.id] = e.value;
  return { hidden: $('rq').hidden, ans: out('rqAnsBody'), paint: out('rqPaint'), html: c.outerHTML, values: v, focus: a.id || a.tagName + '.' + a.className + (a.dataset.i ? '#' + a.dataset.i : '') }; })()"""
def norm(s):
    if not isinstance(s, str): return s
    s = re.sub(r'<span>\d+ мс</span>', '<span>N мс</span>', s.replace(SITE, 'http://SITE').replace(DEAD, 'http://DEAD').replace(SITE[7:], 'SITE').replace(DEAD[7:], 'DEAD'))
    s = re.sub(r'port \d+ after \d+ ms', 'port N after N ms', s)
    return s if len(s) < 3000 or s.startswith('<div id="rq"') else f'{len(s)} {hashlib.sha256(s.encode()).hexdigest()}'
got, shown = {}, []
def snap(pg, name, cond='true', bare=False):
    """bare: a value was opened on purpose, so it is in the markup."""
    if not waits(pg, cond, name, 12): check('reached: ' + name, False, ev(pg, "[!!RQ.sending, $('rqAnsIn').textContent.slice(0, 200)]"))
    waits(pg, "$('rq').hidden || RQL.raf === 0 || RQ.sending && $('rqFx').width > 0", name + ': the light has drawn', 20); time.sleep(.3); s = ev(pg, SNAP)
    if not bare and any(x in (s[f] or '') for x in (S, S2) for f in ('html', 'ans')): shown.append(name)
    s = {k: norm(v) for k, v in s.items()}; s['values'] = {k: norm(v) for k, v in s['values'].items()}; got[name] = s

with browser() as br:
    srv = start(build(), project({'app.ts': 'const a = 1;\n'}), home=tempfile.mkdtemp(prefix='home-', dir=TMP))
    if not check('a temporary HOME, 127.0.0.1, not 4777', srv.home != os.path.expanduser('~') and srv.home.startswith(TMP) and '127.0.0.1' in srv.url and ':4777' not in srv.url): done('requests_looks')
    pg = page(br, srv.url, init=STILL); ready(pg); open_file(pg, 'app.ts'); ev(pg, "void (navigator.clipboard.writeText = async () => {})")
    snap(pg, 'closed, never opened'); opened(pg); snap(pg, 'the list is empty')
    paste(pg, 'rqCurl0', 'wget something'); snap(pg, 'empty, not a cURL', "$('rqBad0').textContent"); ev(pg, "$('rqCurl0').value = ''"); paste(pg, 'rqCurl0', curl('/ok')); wait(pg, 'RQ.items.length === 1', 'the first'); snap(pg, 'a pasted cURL, no answer yet'); pg.keyboard.type('first')
    # the request: its headers, its body
    pg.click('#rqFold'); snap(pg, 'headers unfolded, covered'); pg.click('#rqHeads .hid'); snap(pg, 'a covered value opened', bare=True); pg.click('#rqHeads .hid.open'); snap(pg, 'a value edited', "$('rqHeadIn')", bare=True); key(pg, 'Escape'); snap(pg, 'the edit left by Esc')
    pg.fill('#rqNewHead', 'no colon'); key(pg, 'Enter'); snap(pg, 'a wrong new header', "$('rqNewHead').nextSibling"); pg.fill('#rqNewHead', 'X-Token: ' + S); key(pg, 'Enter'); snap(pg, 'a header added', "rqNow().headers.some(h => h[0] === 'X-Token')"); pg.click('#rqFold')
    body = ev(pg, "$('rqBody').value"); pg.fill('#rqBody', '{"id": 1, '); snap(pg, 'broken JSON', "$('rqBodyBad').firstChild"); pg.fill('#rqBody', json.dumps({'rows': ['x' * 60] * 300}, indent=2)); snap(pg, 'a long body'); pg.fill('#rqBody', 'y' * 100100); snap(pg, 'a body over 100 thousand letters'); pg.fill('#rqBody', body)
    paste(pg, 'rqCurl1', 'wget more'); snap(pg, 'not a cURL over a request', "$('rqBad1').textContent"); ev(pg, 'rqClear()')
    # sending
    pg.fill('#rqUrl', SITE + '/slow'); pg.click('#rqGo'); snap(pg, 'waiting, no answer before', 'RQ.sending'); time.sleep(.4); pg.click('#rqGo'); snap(pg, 'stopped, no answer before', '!RQ.sending')
    send(pg, '/ok'); snap(pg, '200'); pg.click('#rqAnsBody .nh >> nth=1'); snap(pg, '200, a node unfolded'); pg.click('#rqAnsBody .nh >> nth=0'); snap(pg, '200, the whole folded'); pg.click('#rqCopy'); snap(pg, 'copied', "$('rqCopy').textContent === 'скопировано'"); pg.mouse.move(5, 5); snap(pg, 'copied, the mouse is gone')
    pg.fill('#rqUrl', SITE + '/slow'); pg.click('#rqGo'); snap(pg, 'waiting, an answer before', 'RQ.sending'); time.sleep(.4); pg.click('#rqGo'); snap(pg, 'stopped, an answer before', '!RQ.sending')
    pg.click('#rqRelog'); snap(pg, 'the field of a login in the request'); key(pg, 'Escape'); snap(pg, 'the field of a login left by Esc')
    send(pg, '/login'); snap(pg, '401'); pg.click('#rqRelogBig'); snap(pg, '401, the field of a login'); paste(pg, 'rqCurl2', curl('/x', S2, host='https://api.example.test')); snap(pg, '401, a cURL of another site', "RQ.login.bad")
    paste(pg, 'rqCurl2', curl('/x', S2)); snap(pg, '401, the login is fresh', "RQ.login.done"); pg.click('#rqGo'); snap(pg, '200 with the fresh login', "!RQ.sending && rqNow().ans.status === 200")
    for p, name in [('/403', '403, empty'), ('/go', '302'), ('/500', '500'), ('/422', '422'), ('/html', 'HTML in place of JSON'), ('/text', 'not JSON'), ('/bin', 'not a text'), ('/empty', '200, empty'), ('/big', 'over 2 MB'), ('/many', 'a long list in the answer')]: send(pg, p); snap(pg, name)
    pg.click('#rqAnsBody .nm'); snap(pg, 'the rest of a long list', "!document.querySelector('#rqAnsBody .nm')")
    send(pg, '/cookies'); pg.click('#rqAnsFold'); snap(pg, 'headers of the answer, covered'); pg.click('#rqAnsHeads .hid'); snap(pg, 'headers of the answer, one opened', bare=True); pg.click('#rqAnsFold')
    send(pg, DEAD + '/x'); snap(pg, 'the site does not answer', 'rqNow().ans.down'); ev(pg, "void (window.__c0 = call, call = (op, a) => op === 'reqsend' ? Promise.reject(Error('made up')) : __c0(op, a))"); send(pg, '/ok'); snap(pg, 'Beacon did not bring the answer', 'rqNow().ans.lost'); ev(pg, 'void (call = __c0)'); send(pg, '/ok')
    # the list
    add(pg, curl('/two', S2, body=''), 'second'); snap(pg, 'two requests'); add(pg, curl('/three', S, host='https://api.example.test'), 'third'); snap(pg, 'two sites'); ev(pg, "void ($('rqMethod').value = 'DELETE', $('rqMethod').dispatchEvent(new Event('change')))"); snap(pg, 'DELETE')
    pg.hover('#rqList .row.on'); pg.click('#rqList .row.on .del'); snap(pg, 'delete?', 'RQ.ask'); pg.mouse.move(700, 5); snap(pg, 'delete? the mouse is gone', '!RQ.ask'); pg.click('#rqList .row >> nth=-1 >> .go'); snap(pg, 'another request chosen, its answer kept')
    pg.click('#rqAdd'); snap(pg, 'add'); key(pg, 'Escape'); snap(pg, 'add, left by Esc'); ev(pg, "void (() => { for (let i = 0; i < 41; i++) RQ.items.push({ id: 'd' + i, name: 'demo ' + i, method: i % 3 ? 'GET' : 'POST', url: 'https://s' + (i % 4) + '.example.test/' + i, body: '', headers: [['X-Auth', 'demo-value-not-real']], insecure: false }); rqKeep(); rqDraw(); })()"); snap(pg, 'many requests', '!RQ.dirty && !RQ.saving')
    pg.click('#rqList .row >> nth=-1 >> .go'); snap(pg, 'many requests, the last one'); pg.hover('#rqList .row.on'); pg.click('#rqList .row.on .del'); pg.click('#rqList .row.on .del'); snap(pg, 'one deleted', 'RQ.items.length === 43')
    pg.focus('#rqBody'); key(pg, 'Escape'); snap(pg, 'closed', "$('rq').hidden"); time.sleep(.8); opened(pg); snap(pg, 'opened again', "document.activeElement !== ta")
    if REC:
        parts, at = [], {}                                                                  # every piece of markup is kept once: the window is nearly the same in all the states
        def cut(h): return [at.setdefault(p, (parts.append(p), len(parts) - 1)[1]) if p not in at else at[p] for p in re.split(r'(?=<(?:div|h2|button|textarea|dt|dl|input)\b)', h)]
        out = {k: dict(v, html=cut(v['html'])) for k, v in got.items()}
        open(GOLD, 'w', encoding='utf-8').write('{"parts": [\n' + ',\n'.join(json.dumps(p, ensure_ascii=False) for p in parts) + '],\n"states": {\n' + ',\n'.join(json.dumps(k, ensure_ascii=False) + ': ' + json.dumps(v, ensure_ascii=False) for k, v in out.items()) + '}}\n'); print('written', len(out), os.path.getsize(GOLD), 'values in the markup:', shown); done('recorded')
    g = json.load(open(GOLD, encoding='utf-8')); gold = {k: dict(v, html=''.join(g['parts'][i] for i in v['html'])) for k, v in g['states'].items()}
    check('L2 the same states as in the file', list(got) == list(gold), set(got) ^ set(gold)); check('L2 a covered value is not in the markup', not shown, shown)
    for k, v in got.items():
        w = gold.get(k); bad = ''
        if v != w and w: bad = next(((f, v[f], w[f]) for f in v if f != 'html' and v[f] != w[f]), None) or next((v['html'][max(0, i - 40):i + 60] + '  WAS  ' + w['html'][max(0, i - 40):i + 60] for i in range(len(v['html'])) if v['html'][:i + 1] != w['html'][:i + 1]), 'shorter')
        check('L2 ' + k, v == w, bad)

    if check('L1 rqLooks is there, RQ_LOOK is the look', ev(pg, "typeof rqLooks === 'object' && typeof RQ_LOOK === 'object' && RQ.look === RQ_LOOK"), 'no rqLooks'):
        ev(pg, """(() => { window.__on = true; window.__did = []; const log = (n, ...a) => { __did.push([n, ...a]); };
          rqLooks.push({ on: () => __on, lit: false, show: () => log('show'), shut: () => log('shut'), cover: on => log('cover', on, $('rq').hidden), tell: (st, code) => log('tell', st, code), hid: n => { log('hid', n); return { text: 'показать', label: 'значение, ' + n }; }, line: (e, x) => { log('line', x); e.style.setProperty('--x', x); } }); })()""")
        last = "(__did.filter(x => x[0] === 'tell').pop() || []).slice(1).join(' ')"
        send(pg, '/ok'); pg.focus('#rqBody'); ev(pg, "void (__did.length = 0, rqLookSet())"); time.sleep(.3); c = ev(pg, "({ did: __did.map(x => x.join(' ')), w: $('rqFx').width, raf: RQL.raf, focus: document.activeElement.id, x: [...document.querySelectorAll('#rqAnsBody .nh, #rqAnsBody .nr')].every(e => e.style.getPropertyValue('--x') === String(e.rqX)) })")
        check('L3a a switch in the open window: show, cover, no canvas, the state told, the lines of the tree handed over, the focus stays', c['did'][:2] == ['show', 'cover true false'] and c['did'][-1] == 'tell got ok' and c['w'] == 0 and c['raf'] == 0 and c['focus'] == 'rqBody' and c['x'], c)
        ev(pg, "void (__did.length = 0, rqLight(), dispatchEvent(new Event('resize')), $('rqHeads').hidden && $('rqFold').click())"); c = ev(pg, "({ raf: RQL.raf, hid: __did.filter(x => x[0] === 'hid').map(x => x[1]), b: [...document.querySelectorAll('#rqHeads .hid')].map(b => b.textContent + '|' + b.getAttribute('aria-label')), html: $('rq').outerHTML })")
        check('L3b no frame is asked for; hid() gets a number and no value', c['raf'] == 0 and c['hid'] and all(type(n) is int for n in c['hid']) and c['b'] == ['показать|значение, %d' % n for n in c['hid']] and S not in c['html'] and S2 not in c['html'], (c['raf'], c['hid'], c['b']))
        tells = []
        ev(pg, "void (rqNow().ans = undefined, rqDraw())"); tells.append(ev(pg, last)); pg.fill('#rqUrl', SITE + '/slow'); n = len(HITS); pg.click('#rqGo'); time.sleep(.5); tells.append(ev(pg, last)); frames = ev(pg, "[RQL.raf, $('rqFx').width]")
        ev(pg, "void (__on = false, rqLookSet())"); time.sleep(.3); c = ev(pg, "({ run: !!RQ.sending, w: $('rqFx').width, hid: document.querySelector('#rqHeads .hid').outerHTML, look: RQ.look === RQ_LOOK, shut: __did[__did.length - 1][0] })"); ev(pg, "void (__on = true, rqLookSet())")
        check('L3c there and back with a request on its way: the light runs again, the dots are back, the request goes on, one on the site', c['run'] and c['w'] > 0 and '••••••' in c['hid'] and 'aria-label' not in c['hid'] and c['look'] and c['shut'] == 'shut' and ev(pg, "!!RQ.sending && $('rqFx').width === 0 && !RQL.raf") and len(HITS) == n + 1 and frames == [0, 0], (c, frames, HITS[n:]))
        pg.click('#rqGo'); time.sleep(.2); tells.append(ev(pg, last))
        for p in ['/ok', '/html', '/422', '/403', '/go', DEAD + '/x']: send(pg, p); tells.append(ev(pg, last))
        pg.click('#rqAdd'); tells.append(ev(pg, last)); key(pg, 'Escape'); tells.append(ev(pg, last))
        want = ['idle ', 'run ', 'halt ', 'got ok', 'got ok', 'got err', 'got err', 'got err', 'got err', 'add ', 'got err']; check('L3d tell(): idle, run, halt, the answers by their code, add and back', tells == want, tells)
        pg.click('#rqHeads .hid'); pg.click('#rqHeads .hid.open'); pg.keyboard.type('typed'); ev(pg, "void (__on = false, rqLookSet(), __on = true, rqLookSet())"); check('L3e a value being edited stays through a switch', ev(pg, "RQ.edit >= 0 && document.activeElement === $('rqHeadIn') && $('rqHeadIn').value.endsWith('typed')")); key(pg, 'Escape')
        ev(pg, "void (window.__focus = -1, __did.length = 0, ta.addEventListener('focus', () => { __focus = __did.findIndex(x => x[0] === 'cover' && !x[1]); }))"); pg.focus('#rqBody'); key(pg, 'Escape'); c = ev(pg, "({ f: __focus, did: __did, ta: document.activeElement === ta })")
        check('L3f closing: hidden first, then the cover, then the caret goes to the code', c['f'] >= 0 and c['did'][c['f']] == ['cover', False, True] and c['ta'], c)
        ev(pg, "void (__did.length = 0)"); opened(pg); time.sleep(.3); c = ev(pg, "({ did: __did.map(x => x.join(' ')), w: $('rqFx').width, raf: RQL.raf })"); check('L3g opening: the cover before the window is seen, no show() anew, no canvas', c['did'][0] == 'cover true true' and 'show' not in c['did'] and c['w'] == 0 and c['raf'] == 0, c)
    check('no page errors', not pg.errs, pg.errs[:3])
done('requests_looks')
