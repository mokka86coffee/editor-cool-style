# F20: the caret at a bracket lights the bracket and its pair in one colour (js/editor/brackets.js). Nested pairs, a bracket in a string or a
# comment is not taken, brackets on both sides of the caret take the left one, a selection or no bracket lights nothing; typing moves the pair;
# the marks stand on the glyphs (within 1px) after a scroll and a change of size; a pair out of view is simply not seen; every syntax scheme.
# The caret not at a bracket lights the nearest enclosing pair of any kind (owner 19.12), also a multi-line {} of an if; outside all brackets
# nothing; a scroll does not search again. F20_PERF=1: also the mean search time per caret step in a ~2000-line block (printed, not checked).
#   python3 .claude/tests/f20.py        (F20_SHOT=<file.png>: also a screenshot of the editor with a lit pair)
import os, sys; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from beacon_test import *

L = ['function f(a, b) {',
     '  const s = "(x" + \'[\';',
     '  if (g(a[0], b)) { // ) not this one',
     '    return { k: [1, 2] };',
     '',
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
    srv = start(binary, project({'b.ts': SRC, 'big.ts': '\n'.join(['function big() {', '  if (x) {', *[f'    const v{i} = [{i}];' for i in range(800)], '  }', '  if (y) {', *[f'    const w{i} = [{i}];' for i in range(1190)], '  }', '}']) + '\n'}))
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
    FN = [[0, 17], [last, 0]]; IF = [[2, 18], [5, 2]]
    put(pg, at(1, 14))
    check('a bracket in a string is not taken: the enclosing function braces instead', where(pg) == [['{', 0, 17]] and ev(pg, 'bmPair') == FN, [where(pg), ev(pg, 'bmPair')])
    put(pg, at(1, 21))
    check('a bracket in a single-quoted string is not taken', ev(pg, 'bmPair') == FN, ev(pg, 'bmPair'))
    put(pg, at(1, len(L[1])))
    check('enclosing: string brackets "(" and \'[\' between the caret and the pair do not count', ev(pg, 'bmPair') == FN, ev(pg, 'bmPair'))
    put(pg, at(2, 24))
    check('a bracket in a comment is not taken: the enclosing if braces', where(pg) == [['{', 2, 18], ['}', 5, 2]], where(pg))
    put(pg, at(2, 13))
    check('enclosing: foo(a, |b) lights ( )', where(pg) == [['(', 2, 7], [')', 2, 15]] and placed(marks(pg)), marks(pg))
    put(pg, at(4, 0))
    check('enclosing: an empty line in the body of an if lights its { }', where(pg) == [['{', 2, 18], ['}', 5, 2]] and placed(marks(pg)), marks(pg))
    put(pg, at(3, 18))
    check('enclosing: the nearest of nested pairs, [ ] inside { }', where(pg) == [['[', 3, 16], [']', 3, 21]], where(pg))
    put(pg, at(3, 6))
    check('enclosing: past a whole pair to the right, the if braces', where(pg) == [['{', 2, 18], ['}', 5, 2]], where(pg))
    put(pg, len(SRC))
    check('outside all brackets: nothing', where(pg) == [] and ev(pg, 'bmPair') is None, where(pg))
    put(pg, at(4, 0))
    n0 = ev(pg, "(() => { if (!window.bmN) { const f = bmFind; window.bmN = 0; bmFind = () => (window.bmN++, f()); } return bmN; })()")
    for y in (5, 30, 0): ev(pg, f"(edBody.scrollTop = {y} * LH, draw(), 0)"); time.sleep(.15)
    check('a scroll does not search again; a caret move does', ev(pg, 'bmN') == n0 and (put(pg, at(4, 0) - 1) or ev(pg, 'bmN') == n0 + 1), [n0, ev(pg, 'bmN')])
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
    if os.environ.get('F20_PERF'):
        open_file(pg, 'big.ts'); time.sleep(.3)
        for l0 in (300, 1300):              # the middle of an 800-line if; deep in a 1190-line if
            ms = pg.evaluate("""(l0 => { const f = bmFind; let t = 0, mx = 0; bmFind = () => { const s = performance.now(), r = f(), d = performance.now() - s; t += d; mx = Math.max(mx, d); return r; };
              ta.focus(); for (let k = 0; k < 200; k++) { const o = starts[l0 + k] + 4; ta.setSelectionRange(o, o); draw(); }
              bmFind = f; return [t / 200, mx, bmPair]; })""", l0)
            print(f'PERF from line {l0}: mean search per caret step {ms[0]:.4f} ms, max {ms[1]:.3f} ms, pair {ms[2]}')
    check('console clean', not pg.errs, pg.errs)
    pg.context.close(); stop(srv)
done('F20')
