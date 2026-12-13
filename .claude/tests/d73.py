# D73 (page half): an unsaved buffer goes with "def" marked as sent (buf), so the server searches it even
# when it is the empty string; a saved file goes without text and without the mark.
#   python3 .claude/tests/d73.py
from beacon_test import *

FILES = {'a.js': 'function plain() { return 1; }\nplain();\n'}
SPY = "() => { window.defArgs = []; const o = window.call; window.call = (op, a) => { if (op === 'def') window.defArgs.push(a); return o(op, a); }; }"
CARD = "!$('df').hidden && /function plain/.test($('dfCode').textContent)"

def f12_at(pg, needle):
    pg.evaluate("n => { const t = document.getElementById('ta'); t.focus(); const i = t.value.lastIndexOf(n) + 2; t.setSelectionRange(i, i); }", needle)
    key(pg, 'F12', .4)

BIN = build()
with browser() as br:
    srv = start(BIN, project(FILES), home=tempfile.mkdtemp(prefix='home-', dir=TMP))
    pg = page(br, srv.url)
    waits(pg, lambda s: s['ses'] == '' and s['ws'] == 1, 'the page to connect')
    open_file(pg, 'a.js'); pg.evaluate(SPY)
    f12_at(pg, 'plain();'); wait(pg, CARD, 'def card'); key(pg, 'Escape')
    check('a saved file: no text and no mark go with the request', ev(pg, "!('src' in defArgs[0]) && !defArgs[0].buf"), ev(pg, "JSON.stringify(defArgs[0])"))
    pg.evaluate("() => { const t = document.getElementById('ta'); t.focus(); t.setSelectionRange(t.value.length, t.value.length); }")
    pg.keyboard.type('// x'); time.sleep(.3)
    f12_at(pg, 'plain();')
    check('an unsaved buffer: its text goes with the mark buf', waits(pg, "defArgs.length > 1 && defArgs[1].buf === true && typeof defArgs[1].src === 'string'", 'the def request'), ev(pg, "JSON.stringify(defArgs[1] || null)"))
    check('the card still opens from the unsaved buffer', waits(pg, CARD, 'def card'), ev(pg, "$('dfCode').textContent"))
    key(pg, 'Escape')
    check('no page errors', not pg.errs, pg.errs)
    pg.context.close(); stop(srv)
done('d73')
