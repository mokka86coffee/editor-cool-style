# Р06: one key is one draw() of the code (js/editor/view.js, typing.js). The input handler draws at once; the selectionchange and the scroll
# that the same key causes come after it and must not draw the same picture again. Two halves:
#   counts  — draw() is wrapped, every call is put down to the event that queued it ('now': called at once); the marks against the last
#             commit (history.js, 140 ms after the last key) and the blocks (rail.js, 300 ms) bring a new picture and a draw of their own: off while counting;
#   picture — after each of many different actions one more draw(), of all the lines anew (`hlLang = null`, Р59), changes nothing: neither the painted lines, nor the caret, the scroll,
#             the pinned lines, the bubble of a message. That one more draw is what the page did itself before Р06.
#   python3 .claude/tests/draw_count.py
import os, sys; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from beacon_test import *

SRC = ''.join(f'export function f{i}(a: number, b: string) {{\n  if (a > {i}) {{\n    const s = "x{i}" + b;\n    return s;\n  }}\n  return "";\n}}\n\n' for i in range(30))
WRAP = """() => { const real = draw, raf = window.requestAnimationFrame; window.__d = []; window.__by = '';
  window.requestAnimationFrame = cb => { if (cb !== window.draw) return raf.call(window, cb);
    const by = window.event ? window.event.type : 'other';
    return raf.call(window, t => { window.__by = by; try { cb(t); } finally { window.__by = ''; } }); };
  window.draw = function () { window.__d.push(window.__by || 'now'); return real(); }; }"""
FRAMES = "async n => { for (let i = 0; i < n; i++) await new Promise(r => setTimeout(() => requestAnimationFrame(() => r()), 0)); }"
SNAP = """() => { const tip = document.getElementById('dgTip'); return { hl: hl.innerHTML, at: hl.style.transform, stick: stick.hidden ? '' : stick.innerHTML, pos: posEl.textContent,
  caret: caret().join(':'), sel: [ta.selectionStart, ta.selectionEnd, ta.selectionDirection].join(), scroll: [edBody.scrollTop, edBody.scrollLeft].join(),
  top: hlTop, on: caret()[0] >= hlTop && caret()[0] < hlTop + hl.children.length, cur: [...hl.children].findIndex(e => e.classList.contains('cur')) + hlTop, tip: dgTipOn ? dgTipOn.line : 0, tipOn: spotTip.shown(), rail: rlBox.hidden ? '' : rlBox.style.cssText.replace(/--c:[^;]*;?/, '') }; }"""
# a queued draw (the marks 140 ms after a key, the blocks 300 ms) is waited for: until its frame the screen is allowed to be behind. Both pictures are taken in one task: no timer gets between
ANEW = "async () => { for (let i = 0; drawQ && i < 60; i++) await new Promise(r => requestAnimationFrame(() => r())); const s = " + SNAP + ", a = s(); hlLang = null; draw(); return [a, s()]; }"

binary = build(); srv = start(binary, project({'a.ts': SRC, 'b.ts': 'const b = 1;\n'}, git=True), cwd=REPO)
with browser() as br:
    pg = page(br, srv.url); ready(pg); open_file(pg, 'a.ts'); pg.focus('#ta'); time.sleep(1.2); pg.evaluate(WRAP)
    frames = lambda n=3: pg.evaluate(FRAMES, n)
    def put(line, col=0): pg.evaluate("([l, c]) => { ta.focus(); const p = starts[l - 1] + c; ta.setSelectionRange(p, p); reveal(); draw(); }", [line, col]); frames(); time.sleep(.25); frames()
    def count(act, n):
        """draws of n actions, each in frames of its own, by what asked for them"""
        pg.evaluate("() => { window.__was = [marksSoon, RAIL.on, RAIL.mm]; marksSoon = () => {}; clearTimeout(marksT); clearTimeout(RAIL.t); RAIL.on = RAIL.mm = 0; __d.length = 0; }")
        for i in range(n): act(i); frames()
        d = pg.evaluate("() => __d.slice()"); pg.evaluate("() => { [marksSoon, RAIL.on, RAIL.mm] = __was; RAIL.doc = null; }")
        return len(d), {k: d.count(k) for k in sorted(set(d))}
    P = lambda k: (lambda i: pg.keyboard.press(k))
    def exact(name, act, n, want=None):
        got, by = count(act, n); want = n if want is None else want
        print(f'      draws: {name}: {got} for {n} {by}')
        check(f'{name}: {want} draws for {n}', got == want, by)

    put(3, 4); exact('characters', lambda i: pg.keyboard.press('abcde fghi'[i % 10]), 50)
    put(60); exact('Enter, the view scrolls after the caret', P('Enter'), 20)
    exact('Backspace', P('Backspace'), 20)
    put(20, 6); exact('Delete', P('Delete'), 5)
    exact('ArrowRight', P('ArrowRight'), 10); exact('Shift+ArrowRight', P('Shift+ArrowRight'), 10)
    put(12); exact('ArrowDown, no scroll', P('ArrowDown'), 3)
    box = pg.evaluate("() => { const r = edBody.getBoundingClientRect(); return [r.left + 120, r.top + 30, LH]; }")
    exact('a click', lambda i: pg.mouse.click(box[0] + 10 * (i % 2), box[1] + box[2] * (2 + i)), 4)
    top = pg.evaluate("() => edBody.scrollTop"); exact('the wheel', lambda i: pg.evaluate("t => { edBody.scrollTop = t; }", top + 40 * (i + 1)), 5)

    # ---- the picture: one more draw changes nothing ----
    def same(name):
        frames(2); a, b = pg.evaluate(ANEW)
        bad = [k for k in a if a[k] != b[k]]; ln = int(a['caret'].split(':')[0]); ok = not bad and (ln == a['cur'] if a['on'] else a['cur'] < a['top'])
        return check('the picture after ' + name, ok, [(k, str(a[k])[:60], str(b[k])[:60]) for k in bad] or [a['caret'], a['cur']])
    def paste(t): pg.evaluate("t => insert(t)", t)
    K = pg.keyboard.press
    for rail in (0, 1):
        pg.evaluate("v => { RAIL.on = v; RAIL.doc = null; RAIL.ln = -1; draw(); }", rail); put(30, 4); w = ' («подсветка»)' if rail else ''
        for name, act in [('a letter', lambda: K('q')), ('a space', lambda: K('Space')), ('an opening bracket', lambda: K('(')), ('a quote', lambda: K('"')), ('Backspace in the pair', lambda: K('Backspace')),
                          ('the closing bracket', lambda: K(')')), ('Enter', lambda: K('Enter')), ('a brace', lambda: K('{')), ('Enter in the braces', lambda: K('Enter')), ('Tab', lambda: K('Tab')), ('Shift+Tab', lambda: K('Shift+Tab')),
                          ('ArrowUp', lambda: K('ArrowUp')), ('ArrowDown', lambda: K('ArrowDown')), ('End', lambda: K('End')), ('Home', lambda: K('Home')), ('Shift+Down', lambda: K('Shift+ArrowDown')),
                          ('Shift+Left', lambda: K('Shift+ArrowLeft')), ('typing over a selection', lambda: K('z')), ('Shift+Up', lambda: K('Shift+ArrowUp')), ('Delete of a selection', lambda: K('Delete')),
                          ('pasting a line', lambda: paste('const p = [1, 2];\n')), ('pasting 40 lines', lambda: paste('let y = 0;\n' * 40)), ('undo', lambda: K('Meta+z')), ('undo again', lambda: K('Meta+z')),
                          ('redo', lambda: K('Meta+Shift+z')), ('Cmd+D', lambda: K('Meta+d')), ('Cmd+X with no selection', lambda: K('Meta+x')), ('Cmd+/', lambda: K('Meta+/')), ('Alt+Up', lambda: K('Alt+ArrowUp')),
                          ('Alt+Backspace', lambda: K('Alt+Backspace')), ('PageDown', lambda: K('PageDown')), ('PageUp', lambda: K('PageUp')), ('a long line, the view goes to the side', lambda: paste('w' * 260)),
                          ('Home, the view comes back', lambda: K('Home')), ('a click', lambda: pg.mouse.click(box[0], box[1] + 60)), ('two keys in one frame', lambda: (K('a'), K('ArrowLeft'), K('b')))]:
            act(); same(name + w)
    pg.evaluate("() => { RAIL.on = 0; draw(); }")

    # ---- the bubble of a message on the caret's line: hidden by a scroll or a blur, given back by the draw after it ----
    pg.evaluate("""() => { const dg = cur.dg = cur.dg || {}; Object.assign(dg, { text: ta.value, edit: -1, lint: [], ts: [70, 71, 150].map(l => ({ line: l, col: 1, endLine: l, endCol: 5, sev: 'error', msg: 'here ' + l, code: 1 })) }); dgIndex(dg); }""")
    put(150); check('the bubble is on the line of the caret', pg.evaluate("() => dgTipOn && dgTipOn.line") == 150)
    def tip(name, line): frames(); time.sleep(.3); t = pg.evaluate("() => dgTipOn && spotTip.shown() ? dgTipOn.line : 0"); check(name, t == line, t); same(name)
    pg.evaluate("() => { const p = starts[69]; ta.setSelectionRange(p, p); reveal(); draw(); }"); tip('the bubble stays after a move that draws at once and scrolls', 70)
    K('ArrowDown'); tip('the bubble follows the caret', 71)
    pg.evaluate("() => { ta.blur(); ta.focus({ preventScroll: true }); }"); frames()
    pg.evaluate("() => { const p = starts[69]; ta.setSelectionRange(p, p); reveal(); draw(); ta.blur(); ta.focus({ preventScroll: true }); }"); tip('the bubble comes back when the focus left and returned before the selectionchange', 70)
    check('nothing in the console', not pg.errs, pg.errs)
done('draw_count')
