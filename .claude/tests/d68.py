# D68: the definition card answers late (the answer is held back 1.5 s here). Whatever the owner does
# meanwhile (types, presses Esc, opens the search window) cancels it; with nothing done, it still opens.
#   python3 .claude/tests/d68.py
from beacon_test import *

FILES = {'a.js': 'function plain() { return 1; }\nplain();\n',
         'b.js': 'function other() { return 1; }\nother();\n',
         'c.js': 'function third() { return 1; }\nthird();\n',
         'd.js': 'function fourth() { return 1; }\nfourth();\n'}
SLOW = "() => { const o = window.call; window.call = (op, a) => op === 'def' ? new Promise(r => setTimeout(r, 1500)).then(() => o(op, a)) : o(op, a); }"
CARD = "!$('df').hidden"

def f12_at(pg, needle):                                                          # the caret inside the last occurrence of needle, then F12
    pg.evaluate("n => { const t = document.getElementById('ta'); t.focus(); const i = t.value.lastIndexOf(n) + 2; t.setSelectionRange(i, i); }", needle)
    key(pg, 'F12', .2)

BIN = build()
with browser() as br:
    srv = start(BIN, project(FILES), home=tempfile.mkdtemp(prefix='home-', dir=TMP))
    pg = page(br, srv.url)
    waits(pg, lambda s: s['ses'] == '' and s['ws'] == 1, 'the page to connect')
    pg.evaluate(SLOW)

    open_file(pg, 'a.js'); f12_at(pg, 'plain();')
    pg.keyboard.type('x'); time.sleep(2); pg.keyboard.type('y'); time.sleep(.3)
    check('typing while the answer is on its way: the card stays shut, every letter lands in the text',
          ev(pg, "$('df').hidden && /plxyain\\(\\);/.test($('ta').value) && document.activeElement === $('ta')"), ev(pg, "[$('df').hidden, $('ta').value, document.activeElement.id]"))

    open_file(pg, 'b.js'); f12_at(pg, 'other();')
    key(pg, 'Escape'); time.sleep(2)
    check('Esc while the answer is on its way: the card does not open', ev(pg, "$('df').hidden && document.activeElement === $('ta')"), ev(pg, "[$('df').hidden, document.activeElement.id]"))

    open_file(pg, 'c.js'); f12_at(pg, 'third();')
    key(pg, 'Meta+Shift+f'); time.sleep(2)
    check('the search window opened meanwhile stays open, the card does not open', ev(pg, "$('df').hidden && !$('peek').hidden"), ev(pg, "[$('df').hidden, $('peek').hidden]"))
    key(pg, 'Escape')

    open_file(pg, 'd.js'); f12_at(pg, 'fourth();')
    check('with nothing done meanwhile the card still opens with the declaration', waits(pg, CARD + " && /function fourth/.test($('dfCode').textContent)", 'def card', 5), ev(pg, "$('dfCode').textContent"))
    key(pg, 'Escape')
    check('no page errors', not pg.errs, pg.errs)
    pg.context.close(); stop(srv)
done('d68')
