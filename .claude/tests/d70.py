# D70: F12 while the name's line is scrolled out of sight: the editor first scrolls to it, then the definition
# card opens by the name, inside the visible part of the editor. A name already in sight does not move the text.
#   python3 .claude/tests/d70.py
from beacon_test import *

FILES = {'far.js': 'function far() { return 1; }\n' + '// filler\n' * 200 + 'far();\n' + '// tail\n' * 80}
CARD = "!$('df').hidden && /function far/.test($('dfCode').textContent)"
INSIDE = "(() => { const c = $('df').getBoundingClientRect(), b = edBody.getBoundingClientRect(); return c.top >= b.top - 2 && c.bottom <= b.bottom + 2; })()"
SEEN = "(() => { const y = (lineAt(ta.selectionStart)) * LH; return y >= edBody.scrollTop && y + LH <= edBody.scrollTop + edBody.clientHeight; })()"

BIN = build()
with browser() as br:
    srv = start(BIN, project(FILES), home=tempfile.mkdtemp(prefix='home-', dir=TMP))
    pg = page(br, srv.url)
    waits(pg, lambda s: s['ses'] == '' and s['ws'] == 1, 'the page to connect')
    open_file(pg, 'far.js')
    pg.evaluate("() => { const t = document.getElementById('ta'); t.focus(); const i = t.value.lastIndexOf('far();') + 1; t.setSelectionRange(i, i); }")
    time.sleep(.3); pg.evaluate("() => { edBody.scrollTop = 0; }"); time.sleep(.3)
    check('before F12 the caret line is out of sight', not ev(pg, SEEN))
    key(pg, 'F12', .4)
    check('the card opens with the declaration', waits(pg, CARD, 'def card'), ev(pg, "$('dfCode').textContent"))
    check('the editor scrolled to the name and the card stands inside the visible part', ev(pg, SEEN) and ev(pg, INSIDE), ev(pg, "[edBody.scrollTop, $('df').getBoundingClientRect().top, edBody.getBoundingClientRect().bottom]"))
    key(pg, 'Escape')
    pg.evaluate("() => { edBody.scrollTop = Math.max(0, lineAt(ta.selectionStart) * LH - edBody.clientHeight * .85); }"); time.sleep(.3)
    s0 = ev(pg, "edBody.scrollTop"); key(pg, 'F12', .4)
    check('a name in the lower third of the view: the card opens, the text does not move', waits(pg, CARD, 'def card') and ev(pg, "edBody.scrollTop") == s0, [s0, ev(pg, "edBody.scrollTop")])
    key(pg, 'Escape')
    check('no page errors', not pg.errs, pg.errs)
    pg.context.close(); stop(srv)
done('d70')
