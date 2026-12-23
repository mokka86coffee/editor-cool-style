# Р59: draw() writes only the lines of #hl that changed. Counted: calls of paint() for them (those of the pinned lines and of the search for a pair
# of brackets are not: `pair` is printed beside) and line elements put into #hl (a MutationObserver), per action;
# and after each action the painted lines are the same as those made from nothing.
#   python3 .claude/tests/row_paint.py
import os, sys; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import beacon_test; beacon_test.HL_OFF = False                                # the owner's default: «подсветка» is on
from beacon_test import *

SRC = ''.join(f'export function f{i}(a: number, b: string) {{\n  if (a > {i}) {{\n    const s = "x{i}" + b;\n    return s;\n  }}\n  return "";\n}}\n\n' for i in range(40))
CF = 'const a = 1;\n<<<<<<< HEAD\nconst b = 2;\nconst c = 3;\n=======\nconst b = 4;\n>>>>>>> other\nconst d = 5;\nconst e = 6;\n'
WRAP = """() => { const p = paint, d = draw, s = stickPaint, m = bmMark, at = drawAfter.indexOf(bmMark); window.__c = { paint: 0, pair: 0, rows: 0, draw: 0, ms: [] }; let pinned = false, pair = false;
  paint = function (...a) { if (pair) __c.pair++; else if (!pinned) __c.paint++; return p(...a); };
  stickPaint = function (...a) { pinned = true; try { return s(...a); } finally { pinned = false; } };
  drawAfter[at] = () => { pair = true; try { m(); } finally { pair = false; } };
  draw = function () { __c.draw++; const t = performance.now(), r = d(); __c.ms.push(performance.now() - t); return r; };
  const take = rs => { for (const r of rs) for (const n of r.addedNodes) if (n.nodeType === 1 && n.classList.contains('l')) __c.rows++; };
  const o = new MutationObserver(take); o.observe(hl, { childList: true }); window.__take = () => { take(o.takeRecords()); const c = __c; __c = { paint: 0, pair: 0, rows: 0, draw: 0, ms: [] }; return c; }; }"""
# the same lines, made from nothing: every element of the layer thrown away and drawn again
ANEW = "() => { const s = () => hl.innerHTML.replace(/ style=\"animation-delay[^\"]*\"/g, '') + hl.style.transform, a = s(); hlLang = null; draw(); const b = s(); return [a, b]; }"

binary = build(); proj = project({'a.ts': SRC, 'b.ts': SRC.replace('return', 'throw'), 'cf.ts': CF, 'big.ts': SRC * 20}, git=True); srv = start(binary, proj, cwd=REPO)
with browser() as br:
    pg = page(br, srv.url); ready(pg); open_file(pg, 'b.ts'); open_file(pg, 'a.ts'); wait(pg, "typeof cur.head === 'string' && cur.marks", 'the commit'); time.sleep(1.8); pg.evaluate(WRAP)
    def quiet(): pg.evaluate("() => new Promise(r => setTimeout(() => requestAnimationFrame(() => setTimeout(r, 0)), 350))")
    def put(line, col=0): pg.evaluate("([l, c]) => { ta.focus(); const p = starts[l - 1] + c; ta.setSelectionRange(p, p); reveal(); draw(); }", [line, col]); quiet(); pg.evaluate("() => __take()")
    def anew(name):
        a, b = pg.evaluate(ANEW); pg.evaluate("() => __take()"); k = next((i for i, (x, y) in enumerate(zip(a, b)) if x != y), min(len(a), len(b)))
        return check('the picture after ' + name, a == b, (a[max(0, k - 80):k + 80], b[max(0, k - 80):k + 80]))
    def cost(name, act, most=None, n=1):
        """lines written per action, the later draws of the pause included"""
        for _ in range(n): act(); quiet()
        c = pg.evaluate("() => __take()"); vis = ev(pg, "hl.children.length")
        print(f'      {name}: paint {c["paint"] / n:.1f}, lines {c["rows"] / n:.1f}, draws {c["draw"] / n:.1f}, pair {c["pair"] / n:.1f} (on screen {vis})')
        if most is not None: check(f'{name}: at most {most} lines', c['paint'] / n <= most and c['rows'] / n <= most, c)
        anew(name)
    K = lambda k: (lambda: pg.keyboard.press(k))
    put(60, 12); K('x')(); quiet(); pg.evaluate("() => __take()")               # the first key in a clean line brings its mark
    cost('a character inside a line', K('x'), 3, 10); cost('Backspace', K('Backspace'), 3, 5)
    put(60, 0); cost('ArrowRight', K('ArrowRight'), 2, 4)
    pg.evaluate("() => { edBody.scrollTop = 55 * LH; }"); quiet(); pg.evaluate("() => { const p = starts[58]; ta.setSelectionRange(p, p); draw(); }"); quiet(); pg.evaluate("() => __take()"); cost('ArrowDown', K('ArrowDown'), 2, 6); cost('ArrowUp', K('ArrowUp'), 2, 6); cost('Shift+ArrowDown', K('Shift+ArrowDown'), 2, 3)
    put(60, 6); cost('Enter', K('Enter'), 6, 3); put(64, 0); cost('Backspace joining lines', K('Backspace'), 6)
    put(60); cost('20 lines pasted', lambda: pg.evaluate("() => insert('let y = 0;\\n'.repeat(20))"))
    cost('undo of it', K('Meta+z'))
    put(100); cost('the wheel, 3 lines', lambda: pg.evaluate("() => { edBody.scrollTop += LH * 3; }"), 4, 4)
    cost('the wheel back, 3 lines', lambda: pg.evaluate("() => { edBody.scrollTop -= LH * 3; }"), 4, 4)
    cost('another tab', lambda: open_file(pg, 'b.ts')); cost('and back', lambda: open_file(pg, 'a.ts'))

    # ---- a change in one line that colours those below ----
    put(100); cost('/* opens a comment', lambda: pg.evaluate("() => insert('/* ')")); check('the lines below are a comment', ev(pg, "hl.children[104 - hlTop].firstElementChild.className") == 'c'); cost('its undo', K('Meta+z')); check('and are code again', ev(pg, "!hl.children[104 - hlTop].querySelector('.c')"))
    put(100); cost('a template string opened', lambda: pg.evaluate("() => insert('const q = `')")); cost('its undo ', K('Meta+z'))
    # ---- the pair of brackets: one at a time ----
    put(57, 18); cost('the caret at a bracket', K('ArrowRight')); put(61, 0); put(57, 18); n = ev(pg, "hl.querySelectorAll('.bm').length"); pg.evaluate("() => { const p = ta.value.indexOf('const s') + 2; ta.setSelectionRange(p, p); draw(); }"); m = ev(pg, "hl.querySelectorAll('.bm').length"); check('the pair is lit, then let go', n == 2 and m == 0, (n, m)); anew('the pair let go')
    # ---- messages, a Live note, a long line, a selection moved by lines ----
    pg.evaluate("() => { const dg = cur.dg = cur.dg || {}; Object.assign(dg, { text: ta.value, edit: -1, lint: [], ts: [62, 63].map(l => ({ line: l, col: 3, endLine: l, endCol: 7, sev: 'error', msg: 'here ' + l, code: 1 })) }); dgIndex(dg); }")
    cost('messages on two lines', lambda: pg.evaluate("() => draw()"), 2); check('they are painted', ev(pg, "hl.querySelectorAll('.sp-u, .sp-line').length") > 0)
    cost('messages gone', lambda: pg.evaluate("() => { cur.dg = null; draw(); }"), 2); check('they are not', ev(pg, "hl.querySelectorAll('.sp-u, .sp-line').length") == 0)
    put(60); pg.evaluate("() => insert('w'.repeat(2500) + '\\n')"); quiet(); cost('to the side in a long line', lambda: pg.evaluate("() => { edBody.scrollLeft += 900; }")); cost('Home', lambda: pg.evaluate("() => { edBody.scrollLeft = 0; }"))
    put(60); cost('Alt+Down', K('Alt+ArrowDown')); cost('Cmd+D', K('Meta+d')); cost('Cmd+/', K('Meta+/')); cost('End of the file', K('Meta+ArrowDown')); cost('its start', K('Meta+ArrowUp'))
    # ---- conflict sides: their classes follow the text on lines that stay ----
    open_file(pg, 'cf.ts'); wait(pg, "hl.querySelectorAll('.cf-u').length === 2 && hl.querySelectorAll('.cf-t').length === 1", 'the sides'); quiet(); anew('a file with a conflict')
    put(9); cost('ArrowUp beside a conflict', K('ArrowUp'), 2); put(3); cost('a key inside a side', K('x'), 3)
    pg.evaluate("() => { const p = ta.value.indexOf('<<<<<<<'); ta.setSelectionRange(p, p + 13); insert(''); }"); quiet(); check('the opening line gone: no sides', ev(pg, "hl.querySelectorAll('[class*=cf-]').length") == 0); anew('the conflict broken')
    # ---- the time of draw() for one character, by the size of the file ----
    for f in ('a.ts', 'big.ts'):
        open_file(pg, f); time.sleep(.6); put(60, 12)
        for _ in range(40): pg.keyboard.press('x')
        ms = sorted(pg.evaluate("() => __take()")['ms']); print(f'      draw() on a character, {f}, {ev(pg, "nLines")} lines: median {ms[len(ms) // 2]:.2f} ms')
    check('nothing in the console', not pg.errs, pg.errs)
stop(srv); done('row_paint')
