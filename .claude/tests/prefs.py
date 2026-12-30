# Н7: the settings of the menu, the coins, the city and the focus are one set for the machine: HOME/.beacon/prefs.json (prefs.go, js/store.js).
# Two servers on different ports with one temporary HOME: the first sends its whole localStorage set once; the second takes the file's set with
# one reload, no loop; a change of one key on a stale page leaves the others of the file alone; an answer with an error changes nothing on either
# side; idle: no requests. Over SSH (tkFar) the same through POST /prefs.   python3 .claude/tests/prefs.py
from beacon_test import *
import json, beacon_test
_w = beacon_test.wait
def wait(pg, cond, what, t=30): return _w(pg, cond, what, t)                    # a page that loads twice is slow on a busy machine
beacon_test.wait = wait
HOME = tempfile.mkdtemp(prefix='home-', dir=TMP); PF = os.path.join(HOME, '.beacon', 'prefs.json')
def kept():
    try: return json.load(open(PF))[0]
    except Exception: return {}
def until(f, t=20):
    end = time.time() + t
    while time.time() < end:
        if f(): return True
        time.sleep(.05)
    return False
# loads of the page, and every prefs op sent, kept over a reload
CNT = """;if (top === self) sessionStorage.setItem('t-loads', +(sessionStorage.getItem('t-loads') || 0) + 1);
(() => { const send = WebSocket.prototype.send; WebSocket.prototype.send = function (s) { window.__sent = (window.__sent || 0) + 1;
  try { const o = JSON.parse(s); if (/^prefs/.test(o.op)) { const l = JSON.parse(sessionStorage.getItem('t-ops') || '[]'); l.push(o.op); sessionStorage.setItem('t-ops', JSON.stringify(l)); if (window.__bad) s = JSON.stringify({ ...o, op: 'no such op' }); } } catch (e) {}
  return send.call(this, s); }; })();"""
loads = lambda pg: int(ev(pg, "sessionStorage.getItem('t-loads')"))
ops = lambda pg: json.loads(ev(pg, "sessionStorage.getItem('t-ops') || '[]'"))
IDLE = "pf.loaded && !pf.saving && !pf.dirty.size"
binary = build()
A = start(binary, project(), cwd=REPO, home=HOME); B = start(binary, project(), cwd=REPO, home=HOME)
C = start(binary, project(), cwd=REPO, home=HOME)          # one page at a time works with a server: the short pages go here
OLD = ";if (!localStorage.getItem('beacon-coins')) { localStorage.setItem('beacon-coins', '[\"BTC\"]'); localStorage.setItem('beacon-theme', '2'); localStorage.setItem('beacon-commit-msg', '\"черновик\"'); }"
with browser() as br:
    a = page(br, A.url, OLD + CNT); ready(a)
    check('the first transfer: the whole set goes to the file', until(lambda: kept().get('beacon-coins') == '["BTC"]' and kept().get('beacon-theme') == '"кислота"'), kept())
    check('what belongs to the address stays there', 'beacon-commit-msg' not in kept(), kept())
    check('the transfer: one save, no reload', ops(a).count('prefssave') == 1 and loads(a) == 1, (ops(a), loads(a)))
    a.reload(); ready(a); time.sleep(.5)
    check('the transfer happens once', ops(a).count('prefssave') == 1 and loads(a) == 2, (ops(a), loads(a)))
    ev(a, 'setTheme(3)'); check('a change goes to the file', until(lambda: kept().get('beacon-theme') == '"янтарь"'), kept())

    b = page(br, B.url, CNT, keep=True); check('another port: the theme and the coins of the first', waits(b, "themeI === 3 && coins.join() === 'BTC' && " + IDLE, 'the settings', 30), ev(b, '[themeI, coins]'))
    ready(b); time.sleep(1); check('one reload, no loop', loads(b) == 2, loads(b))
    n = loads(b); b.reload(); ready(b); time.sleep(.5); check('the next opening: no reload of its own', loads(b) == n + 1, loads(b))

    ev(a, 'setTheme(5)'); until(lambda: kept().get('beacon-theme') == '"уголь"')
    ev(b, 'setFont(4)'); check('the font from a stale page does not take the theme back', until(lambda: kept().get('beacon-font') == '4') and kept().get('beacon-theme') == '"уголь"', kept())
    ev(b, '(setSyn(1), setSize(2), sndToggle())'); check('quick changes all arrive', until(lambda: (kept().get('beacon-syn'), kept().get('beacon-size'), kept().get('beacon-snd')) == ('1', '2', '0')), kept())
    ev(b, "ocPick('sheets')"); check('the view of the tree of folders too', until(lambda: kept().get('beacon-tree') == '"sheets"'), kept())
    ev(b, 'pomoToggle()'); check('the focus too', until(lambda: 't0' in kept().get('beacon-pomo', '')), kept())
    a.reload(); check('back on the first port: all of it', waits(a, "lsGet('beacon-tree', '') === 'sheets' && themeI === 5 && fi === 4 && synI === 1 && szI === 2 && !sndOn && !!pomo && " + IDLE, 'the settings', 30), ev(a, '[themeI, fi, synI, szI, sndOn, pomo]'))

    # the page is loaded again before the change has left it: the change is kept, not taken back by the file
    ev(a, "(WebSocket.prototype.send = () => {}, setTheme(7), location.reload())"); check('a change and a reload at once: the change stays', waits(a, "themeI === 7 && " + IDLE, 'the change', 30) and until(lambda: kept().get('beacon-theme') == '"океан"'), (ev(a, 'themeI'), kept().get('beacon-theme')))
    ready(a); ev(a, 'setTheme(5)'); until(lambda: kept().get('beacon-theme') == '"уголь"')

    # the end of an old focus on a page left open is nobody's click: the new focus of the other address stays in the file
    b.reload(); ready(b); wait(b, IDLE, 'the settings'); OLDF = '{ t0: Date.now() - 25 * 60e3 - 1000, rest: 0 }'
    ev(a, "(pomo = null, pomoToggle())"); new = ev(a, 'JSON.stringify(pomo)'); until(lambda: kept().get('beacon-pomo') == new)
    ev(b, f"(pomo = {OLDF}, pomoTick())"); time.sleep(1.5); check('an old focus ends on B: its break there, the new focus of A stays in the file', ev(b, '!!pomo.rest') and kept().get('beacon-pomo') == new, (new, kept().get('beacon-pomo')))
    ev(a, 'pomoToggle()'); until(lambda: kept().get('beacon-pomo') == 'null'); ev(b, f"(pomo = {OLDF}, pomoTick())"); time.sleep(1.5)
    check('and a stopped one does not come back', kept().get('beacon-pomo') == 'null', kept().get('beacon-pomo'))
    # a focus that ended with every page closed: the file keeps it as it was, and it is no reason to load the page again
    ev(a, "lsSet('beacon-pomo', { t0: 1000, rest: 0 })"); until(lambda: kept().get('beacon-pomo') == '{"t0":1000,"rest":0}'); wait(a, IDLE, 'the save')
    n = loads(a)
    for _ in range(2): a.reload(); ready(a); wait(a, IDLE, 'the settings'); time.sleep(.5)
    check('an ended focus: no reload at any opening, no write', loads(a) == n + 2 and ev(a, 'pomo') is None and kept().get('beacon-pomo') == '{"t0":1000,"rest":0}', (loads(a) - n, kept().get('beacon-pomo')))

    # coins from two pages left open: each changes one coin of the list in the file
    def coin(pg, t):
        ev(pg, "(quote = async () => ({ v: 1, src: 'x', at: Date.now(), i: 0 }), wOpen('coin'))"); pg.fill('#wPop input', t); pg.press('#wPop input', 'Enter')
    coin(a, 'ETH'); until(lambda: 'ETH' in kept().get('beacon-coins')); coin(b, 'SOL')
    check('a coin added on B: the one added on A stays', until(lambda: 'SOL' in kept().get('beacon-coins')) and json.loads(kept()['beacon-coins']) == ['BTC', 'ETH', 'SOL'], kept().get('beacon-coins'))
    ev(a, "document.querySelector('#wPop button[data-x=BTC]').click()"); check('a coin removed on A: the one added on B stays', until(lambda: 'BTC' not in kept().get('beacon-coins')) and json.loads(kept()['beacon-coins']) == ['ETH', 'SOL'], kept().get('beacon-coins'))
    ev(a, "wOpen('')"); ev(b, "wOpen('')")

    # an answer with an error: nothing sent, nothing taken, no reload
    was = kept(); c = page(br, C.url, ";localStorage.setItem('beacon-theme', '1'); window.__bad = true;" + CNT, keep=True)
    wait(c, "typeof pf === 'object' && /prefs/.test(sessionStorage.getItem('t-ops'))", 'the question'); time.sleep(.6)
    ev(c, 'setSyn(2)'); time.sleep(.5); check('/prefs fails: both sides stay as they are', kept() == was and loads(c) == 1 and ev(c, '[themeI, synI].join()') == '1,2' and 'prefssave' not in ops(c), (loads(c), ops(c)))
    c.context.close()
    open(PF, 'w').write('{broken'); d = page(br, C.url, ";localStorage.setItem('beacon-theme', '1');" + CNT, keep=True); ready(d); ev(d, 'setSyn(2)'); time.sleep(.5)
    check('a file that cannot be read is not written over', open(PF).read() == '{broken' and loads(d) == 1, open(PF).read()[:80]); d.context.close(); json.dump([was], open(PF, 'w'))

    # an open file: the page is not reloaded under it; storage takes the set for the next opening
    e = page(br, C.url, CNT + ";window.__bad = true;", keep=True); wait(e, "typeof pf === 'object' && sess === ''" , 'the page'); wait(e, "/prefs/.test(sessionStorage.getItem('t-ops'))", 'the question')
    e.keyboard.press('Escape'); open_file(e, 'app.ts'); ev(e, '(window.__bad = false, prefSync())'); check('with a file open: taken without a reload', waits(e, "pf.loaded && localStorage.getItem('beacon-theme') === '" + was['beacon-theme'] + "'", 'the set', 30) and loads(e) == 1, loads(e)); e.context.close()

    # over SSH: POST /prefs to the page's own address
    s = page(br, C.url, CNT, keep=True); ready(s); wait(s, IDLE, 'the set'); got = []
    s.route('**/prefs', lambda r: (got.append(r.request.post_data_json), r.fulfill(json={'ok': True, 'items': [was], 'has': True})))
    ev(s, '(tkFar = true, setTheme(1))'); check('SSH: read, one key changed, saved', waits(s, IDLE, 'the save', 30) and len(got) == 2 and got[0] == {'op': 'prefs'} and got[1]['items'] == [{**was, 'beacon-theme': '"лёд"'}], json.dumps(got)[:900])

    wait(a, IDLE, 'quiet'); a.bring_to_front(); time.sleep(.5); ev(a, '(window.__sent = 0)'); n = len(ops(a)); time.sleep(5)
    check('idle: no requests', len(ops(a)) == n and ev(a, '__sent') == 0, (ops(a)[n:], ev(a, '__sent')))
    check('no errors', not a.errs and not b.errs, a.errs + b.errs)
done('prefs')
