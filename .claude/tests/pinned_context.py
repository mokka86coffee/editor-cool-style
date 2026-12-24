# The pinned lines over the code (#stick, web/js/editor/view.js): the lines that open the blocks the top row sits in, outermost first, by
# indentation, so for Python too; «} else {» stands for its if; a statement carried over is not a block; the text lies on the code's own
# column with its font; a click goes to the line and keeps the keys in the code.
#   python3 .claude/tests/pinned_context.py
from beacon_test import *

pad = lambda s, n: ''.join(f'{s}step({i});\n' for i in range(n))
TS_ = ('function outer() {\n  if (ready) {\n' + pad('    ', 20) + '  } else {\n' + pad('    ', 20) + '  }\n  const long = first +\n    second;\n' + pad('  ', 20) + '}\n' + pad('', 60))
PY = 'class Box:\n    def run(self):\n        for x in y:\n' + pad('            ', 40) + pad('', 60)
STICK = "$('stick').hidden ? [] : [...$('stick').children].map(s => [+s.dataset.l, s.textContent.replace(/^\\d+/, '').trim()])"
def top(pg, n):                                                               # line n is the first one at the top of the code; what is pinned then
    ev(pg, f"edBody.scrollTop = {n - 1} * LH"); pg.evaluate("new Promise(r => requestAnimationFrame(() => requestAnimationFrame(() => r())))"); return ev(pg, STICK)
F, IF, ELSE = [1, 'function outer() {'], [2, 'if (ready) {'], [23, '} else {']
with browser() as br:
    srv = start(build(), project({'ctx.ts': TS_, 'ctx.py': PY})); pg = page(br, srv.url); ready(pg); open_file(pg, 'ctx.ts')
    for n, want, what in ((1, [], 'the very top: nothing'), (10, [F, IF], 'inside if: the function and the if'), (30, [F, ELSE], 'inside else: the else, not the if'),
                          (50, [F], 'after the block and a carried-over statement: the function only'), (75, [], 'outside the function: nothing')):
        got = top(pg, n); check(what, got == want, got)
    top(pg, 10); same = ev(pg, "(s => { const a = getComputedStyle(s), b = getComputedStyle(hl); return [a.fontSize === b.fontSize, a.fontFamily === b.fontFamily, Math.abs(s.getBoundingClientRect().left - hl.getBoundingClientRect().left) < 1, Math.abs(s.getBoundingClientRect().height - LH) < 1]; })($('stick').children[0])")
    check('the font, the left edge and the row height are those of the code', all(same), same)
    pg.click('#stick .sl:nth-child(2)'); at = ev(pg, "[ta.value.slice(0, ta.selectionStart).split('\\n').length, document.activeElement.id]")
    check('a click on the second pinned line: the caret on line 2, the focus in the code', at == [2, 'ta'], at)
    open_file(pg, 'ctx.py'); got = top(pg, 20); check('Python', got == [[1, 'class Box:'], [2, 'def run(self):'], [3, 'for x in y:']], got)
    check('no page errors', not pg.errs, pg.errs)
done('pinned_context')
