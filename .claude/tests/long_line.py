# Typing in the longest line of a file, wider than the window: the width of the field goes by steps of 32 characters, so that few keys lay the whole text out again.
# The end of the line can still be scrolled to, the caret there is in view, and past the end there is no more than a step of empty room.
#   python3 .claude/tests/long_line.py
from beacon_test import *

SRC = ''.join(f'const v{i} = {i};\n' for i in range(1, 121))
SPY = """(() => { window.__w = 0; const f = rescan; rescan = function () { const a = edIn.style.width; f(); if (edIn.style.width !== a) __w++; }; })()"""
# [the width of the field, the width the longest line needs, the visible width, a step]
W = "(() => { const m = Math.max(...ta.value.split('\\n').map(l => l.length)); return [parseFloat(edIn.style.width), Math.ceil((m + 8) * CHW) + 48, edWidth(), 32 * CHW]; })()"
CARET = "(() => { const [l, c] = caret(), x = hl.getBoundingClientRect().left + colX(lineText(l, ta.value), c), b = edBody.getBoundingClientRect(); return [x, b.left + GUT, b.left + edBody.clientWidth]; })()"

srv = start(build(), project({'a.ts': SRC, 'b.ts': SRC}), cwd=REPO, home=tempfile.mkdtemp(prefix='home-', dir=TMP))
with browser() as br:
    pg = page(br, srv.url); ready(pg); open_file(pg, 'a.ts'); ev(pg, SPY)
    def put(line, col): pg.evaluate("([n, c]) => { ta.focus(); const p = starts[n - 1] + c; ta.setSelectionRange(p, p); reveal(); draw(); }", [line, col])
    def line(n, s): pg.evaluate("([n, s]) => { ta.focus(); ta.setSelectionRange(starts[n - 1], starts[n] - 1); insert(s); }", [n, s])
    def keys(k, n=30):
        ev(pg, "__w = 0")
        for _ in range(n): pg.keyboard.press(k)
        time.sleep(.2); return ev(pg, "__w")
    def fits(name):                                                            # room for the line, and no more than a step over it; what fits the window leaves the field as wide as the window
        w, need, view, step = r = ev(pg, W); return check(name + ': the width of the field', w == view if need <= view else need <= w <= need + step + 1, r)
    def seen(name): x, a, b = r = ev(pg, CARET); return check(name + ': the caret is in view', a - 1 <= x <= b, r)
    lim = ev(pg, "Math.floor((edWidth() - 48) / CHW - 8)"); check('the window is narrower than the lines below', 20 < lim < 400, lim)

    put(60, 5); n = keys('x'); check('30 keys in a short line: the width stays', n == 0, n); fits('a short line')
    long = '// ' + 'x' * (lim + 60); ev(pg, "__w = 0"); line(60, long); check('a long line put in: one change', ev(pg, "__w") == 1); fits('a long line put in')
    put(60, 3); n = keys('x'); check('30 keys at the start of the longest line: 2 changes at most', n <= 2, n); fits('typed at the start')
    put(60, len(long) + 30); n = keys('x'); check('30 keys at its end: 2 at most', n <= 2, n); fits('typed at the end'); seen('typed at the end')
    ev(pg, "edBody.scrollLeft = 1e9"); time.sleep(.2); seen('scrolled to the end')
    w0 = ev(pg, W)[0]; n = keys('Backspace', 40); check('40 characters deleted: 1 or 2 changes', 1 <= n <= 2, n); check('the field is narrower', ev(pg, W)[0] < w0); fits('deleted'); seen('deleted')
    put(60, 40); key(pg, 'Enter'); fits('the line cut in two')
    key(pg, 'Backspace'); fits('and joined again')
    line(60, 'let a;'); fits('the long line gone'); check('nothing to scroll to the side', ev(pg, "edBody.scrollWidth - edBody.clientWidth") == 0)
    # a line that fits, but whose next step does not: nothing to scroll yet
    line(60, 'y' * (lim - 1)); fits('a line that just fits'); check('it does not scroll to the side', ev(pg, "edBody.scrollWidth - edBody.clientWidth") == 0)
    put(60, lim - 1); n = keys('y', 4); check('it outgrows the window: one change', n == 1, n); fits('it outgrew the window'); seen('it outgrew the window')
    line(60, long); open_file(pg, 'b.ts'); fits('another tab'); open_file(pg, 'a.ts'); fits('and back')
    resize(pg, 1100, 800); time.sleep(.5); fits('another window'); check('nothing in the console', not pg.errs, pg.errs)
    pg.context.close()
stop(srv); done('long_line')
