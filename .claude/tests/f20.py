# F20: the caret at a bracket lights the bracket and its pair in one colour (js/editor/brackets.js). Nested pairs, a bracket in a string or a
# comment is not taken, brackets on both sides of the caret take the left one, a selection or no bracket lights nothing; typing moves the pair;
# the marks stand on the glyphs (within 1px) after a scroll and a change of size; a pair out of view is simply not seen; every syntax scheme.
#   python3 .claude/tests/f20.py        (F20_SHOT=<file.png>: also a screenshot of the editor with a lit pair)
import os, sys; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from beacon_test import *

L = ['function f(a, b) {',
     '  const s = "(x" + \'[\';',
     '  if (g(a[0], b)) { // ) not this one',
     '    return { k: [1, 2] };',
     '  }',
     *[f'  const v{i} = {i};' for i in range(80)],
     '}']
SRC = '\n'.join(L) + '\n'
SHOT = os.environ.get('F20_SHOT')
def at(ln, col): return sum(len(l) + 1 for l in L[:ln]) + col
def put(pg, o, e=None): pg.evaluate("([s, e]) => { const t = document.getElementById('ta'); t.focus(); t.setSelectionRange(s, e); draw(); }", [o, o if e is None else e]); time.sleep(.25)   # draw() as d41/f10: a test page gets no animation frames
# each mark: [its text, line, column, |x − where the textarea lays that column out|, |top of its line − line × LH|]
MARKS = """[...document.querySelectorAll('#hl .bm')].map(e => { const le = e.closest('#hl > .l'), i = [...hl.children].indexOf(le) + hlTop;
  const w = document.createTreeWalker(le, NodeFilter.SHOW_TEXT); let n, c = 0; while ((n = w.nextNode()) && !e.contains(n)) c += n.data.length;
  const v = ta.value, l = v.slice(starts[i], i + 1 < nLines ? starts[i + 1] - 1 : v.length), t = ta.getBoundingClientRect(), cs = getComputedStyle(ta), r = e.getBoundingClientRect(), lr = le.getBoundingClientRect();
  const x = t.left + parseFloat(cs.paddingLeft) + parseFloat(cs.borderLeftWidth) + colX(l, c) + CHW / 2 - ta.scrollLeft;
  const y = t.top + parseFloat(cs.paddingTop) + parseFloat(cs.borderTopWidth) + i * LH - ta.scrollTop;
  return [e.textContent, i, c, Math.abs((r.left + r.right) / 2 - x), Math.abs(lr.top - y)]; })"""
def marks(pg): return ev(pg, MARKS)
def where(pg): return [m[:3] for m in marks(pg)]
def placed(ms): return all(m[3] <= 1 and m[4] <= 1 for m in ms)

binary = build()
with browser() as br:
    srv = start(binary, project({'b.ts': SRC}))
    pg = page(br, srv.url); ready(pg); open_file(pg, 'b.ts')
    put(pg, at(0, len(L[0])))
    ms = marks(pg); last = len(L) - 1
    check('caret after "{": the brace lit on its glyph, its pair 85 lines down found (out of view, so not painted)', [m[:3] for m in ms] == [['{', 0, 17]] and placed(ms) and ev(pg, 'bmPair') == [[0, 17], [last, 0]], [ms, ev(pg, 'bmPair')])
    put(pg, at(2, 5))
    check('caret before "(" of if: its pair, past the nested g( ) and a[ ]', where(pg) == [['(', 2, 5], [')', 2, 16]], where(pg))
    put(pg, at(2, 10))
    check('caret after "[": the nested pair a[0]', where(pg) == [['[', 2, 9], [']', 2, 11]], where(pg))
    put(pg, at(2, 16))
    check('brackets on both sides "|)": the left one, g( ) is lit', where(pg) == [['(', 2, 7], [')', 2, 15]], where(pg))
    put(pg, at(1, 14))
    check('a bracket in a string is not taken', where(pg) == [], where(pg))
    put(pg, at(1, 21))
    check('a bracket in a single-quoted string is not taken', where(pg) == [], where(pg))
    put(pg, at(2, 24))
    check('a bracket in a comment is not taken', where(pg) == [], where(pg))
    put(pg, at(3, 6))
    check('caret not at a bracket: nothing', where(pg) == [], where(pg))
    put(pg, at(2, 5), at(2, 8))
    check('a selection: nothing', where(pg) == [], where(pg))
    put(pg, at(2, 7)); pg.keyboard.type('zz'); time.sleep(.3)
    check('typing before "(": the pair follows the text', where(pg) == [['(', 2, 9], [')', 2, 17]] and placed(marks(pg)), marks(pg))
    key(pg, 'Meta+z', .3); check('undone', text(pg) == SRC)

    put(pg, at(0, len(L[0]))); ev(pg, f"(edBody.scrollTop = {last - 12} * LH, draw(), 0)"); time.sleep(.3)
    ms = marks(pg)
    check('scrolled: the opening brace out of view, the closing one still on its glyph', [m[:3] for m in ms] == [['}', last, 0]] and placed(ms), ms)
    ev(pg, "(edBody.scrollTop = 0, draw(), 0)"); time.sleep(.3)
    for sz in (0, 2):
        ev(pg, f"setSize({sz})"); time.sleep(.4); put(pg, at(2, 5)); ms = marks(pg)
        check(f'size {sz}: the marks on their glyphs', [m[:3] for m in ms] == [['(', 2, 5], [')', 2, 16]] and placed(ms), ms)
    col = "[...document.querySelectorAll('#hl .bm')].map(e => getComputedStyle(e).color).concat(getComputedStyle(document.querySelectorAll('#hl .l')[2].querySelector('.br:not(.bm)')).color, [...document.querySelectorAll('#hl .s, #hl .k, #hl .x, #hl .o:not(.bm), #hl .t, #hl .n, #hl .f2')].map(e => getComputedStyle(e).color))"
    for s in range(3):
        ev(pg, f"setSyn({s})"); time.sleep(.3); c = ev(pg, col)
        check(f'scheme {s}: both marks one colour, not white, not a token colour', len(c) > 3 and c[0] == c[1] and c[0] not in ('rgb(255, 255, 255)',) and c[0] not in c[2:], c[:3])
    ev(pg, "setSyn(0)")
    if SHOT:
        put(pg, at(2, 5)); time.sleep(.3)
        r = ev(pg, "(() => { const r = $('ed').getBoundingClientRect(); return [r.left, r.top, r.width, r.height]; })()")
        pg.screenshot(path=SHOT, clip=dict(x=r[0], y=r[1], width=min(r[2], 900), height=min(r[3], 420)))
    check('console clean', not pg.errs, pg.errs)
    pg.context.close(); stop(srv)
done('F20')
