# З13, Ш5: folding by the mouse (js/editor/fold.js, fold-mark.js, css/editor/fold.css). Everything is done with a real mouse at what is on the screen.
#   signs    — none without the mouse; over the ruler or the left edge of the code one at each line that opens a block of two lines or more, at the row of that line,
#              clear of the change marks; the mouse coming and going paints no code;
#   a click  — folds: the lines are gone, `⋯ n` after the header, the sign stays; a click on the sign or on `⋯ n` opens; one draw each;
#   also     — an error inside, a file with a conflict, blocks one in another, another tab and back, a reload, a narrow window.
#   python3 .claude/tests/fold_ui.py
import os, sys; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from beacon_test import *

SRC = ''.join(f'''export function f{i}(a: number) {{
  const s{i} = "{{ [ (";
  if (a > {i}) {{
    const u = a;
    return u * {i};
  }}
  [1, 2].map(x => {{
    return x;
  }});
  call{i}(a, {{ b: 1 }});
  return s{i};
}}
''' for i in range(30))
F = lambda i: 12 * i                                                                       # f(i) starts here (lines from 0); its `if` two lines below; the body of .map is one line: no sign
BLOCK = "<<<<<<< HEAD\nconst ours = 1;\n=======\nconst theirs = 1;\n>>>>>>> feature\n"
SIGNS = """() => [...document.querySelectorAll('#foldCol .fs')].map(e => { const r = e.getBoundingClientRect(), T = ta.getBoundingClientRect(), R = edBody.getBoundingClientRect(), m = (r.top + r.bottom) / 2;
  return { line: lineOf(Math.floor((m - T.top) / LH)), off: Math.abs((m - T.top) / LH % 1 - .5) * LH, shut: e.classList.contains('shut'), x: (r.left + r.right) / 2, y: m, gap: T.left - r.right, left: r.left - R.left, seen: m > R.top && m < R.bottom }; })"""
PLATE = """i => { const e = hl.children[rowOf(i) - hlTop], p = e && e.querySelector('.fold-n'); if (!p) return null; const r = p.getBoundingClientRect(), t = document.createRange(); t.selectNodeContents(e.firstChild);
  return { txt: getComputedStyle(p, '::before').content.replace(/^"|"$/g, '').replace('" attr(data-n) "', p.dataset.n), n: p.dataset.n, cls: p.className, x: (r.left + r.right) / 2, y: (r.top + r.bottom) / 2, h: e.offsetHeight, row: e.textContent }; }"""
# the two arrows of each sign, from the top: 1 — the tip looks down, -1 — up (by the screen, transforms and all)
ARROWS = """() => [...document.querySelectorAll('#foldCol .fs')].map(e => ({ shut: e.classList.contains('shut'), a: [...e.querySelectorAll('path')].map(p => {
  const m = p.getScreenCTM(), at = k => p.getPointAtLength(p.getTotalLength() * k).matrixTransform(m), a = at(0), t = at(.5); return [t.y, Math.sign(t.y - a.y)]; }).sort((x, y) => x[0] - y[0]).map(q => q[1]) }))"""
d = project({'a.ts': SRC, 'b.ts': 'const b = 1;\n', 'w.ts': 'const long = (' + ', '.join(f'argument{i}: number' for i in range(40)) + ') => {\n  one();\n  two();\n};\nfunction other() {\n  x();\n  y();\n}\n', 'c.ts': SRC + BLOCK,
             'z.ts': ''.join('function z() {\n' if i == 9 else f'const z{i} = {i};\n' for i in range(1600))}, git=True); srv = start(build(), d, cwd=REPO)
open(os.path.join(d, 'a.ts'), 'w').write(SRC.replace('const u = a;', 'const u = a + 0;', 1))
with browser() as br:
    pg = page(br, srv.url); ready(pg); open_file(pg, 'b.ts'); open_file(pg, 'a.ts'); time.sleep(.8); pg.focus('#ta'); pg.evaluate(WRAP); js = pg.evaluate; LH = js('LH')
    fr = lambda n=4: js(FRAMES, n); folds = lambda: js("() => FOLD.list.map(b => [b.a, b.n])"); text0 = js("ta.value")
    signs = lambda: {s['line']: s for s in js("() => document.getElementById('foldCol') ? (" + SIGNS + ")() : []")}
    plate = lambda i: js(PLATE, i)
    def over(x=-20): b = js("() => { const r = ta.getBoundingClientRect(), q = edBody.getBoundingClientRect(); return [r.left, q.top]; }"); pg.mouse.move(b[0] + x, b[1] + 60); fr()
    def away(): b = js("() => { const r = ta.getBoundingClientRect(), q = edBody.getBoundingClientRect(); return [r.left, q.top]; }"); pg.mouse.move(b[0] + 300, b[1] + 60); fr()
    def draws(f): fr(); js("() => { __d.length = 0; }"); f(); time.sleep(.12); fr(6); return js("__d")
    def click(p): pg.mouse.move(p['x'], p['y']); fr(); return draws(lambda: pg.mouse.click(p['x'], p['y']))
    LOOK = "() => [hl.innerHTML, document.getElementById('nums').innerHTML, edIn.style.height, edIn.scrollWidth]"

    # ---- without the mouse, over the strip, away again ----
    away(); was = js(LOOK); check('no sign without the mouse', signs() == {} and js("!!document.getElementById('foldCol')"))
    n = draws(over); s = signs(); shown = js("() => [lineOf(hlTop), lineOf(hlTop + hl.children.length - 1)]")
    if not check('the mouse over the ruler: the signs come', len(s) > 3, s): done()
    want = [i for k in range(30) for i in (F(k), F(k) + 2) if shown[0] <= i <= shown[1]]
    check('at each line that opens a block of two lines or more, and at no other', sorted(s) == want, [sorted(s), want])
    check('each at the middle of its row', all(q['off'] < 1 for q in s.values()), [q['off'] for q in s.values()])
    check('left of the code, clear of the change marks, inside the strip', all(q['gap'] >= 0 and q['left'] >= 0 for q in s.values()), list(s.values())[:1])
    check('the mouse coming over the strip paints no code', n == [], n); check('and changes nothing in it', js(LOOK) == was)
    a = js(ARROWS); check('a block that can be folded: two arrows, tips to each other', a and all(q == {'shut': False, 'a': [1, -1]} for q in a), a[:2])
    # the drawing of the sign (units of its 24×24 box, so no hover scale in it) is smaller than the first one, 12 wide and 16 high; what takes the click is not
    z = js("() => { const e = document.querySelector('#foldCol .fs'), b = [...e.querySelectorAll('path')].map(p => p.getBBox()); return [Math.max(...b.map(q => q.width)), Math.max(...b.map(q => q.y + q.height)) - Math.min(...b.map(q => q.y)), b[0].y + b[1].y + b[1].height, e.offsetWidth, e.offsetHeight]; }")
    check('the arrows are smaller, about the same centre', 9.6 <= z[0] <= 10.2 and 12.8 <= z[1] <= 13.6 and abs(z[2] - 24) < .1, z)
    check('what takes the click is as large as before', abs(z[3] - 25 * LH / 24) <= 1 and abs(z[4] - LH) <= 1, z)
    n = draws(lambda: over(5)); check('the left edge of the code: the signs stay, no draw', sorted(signs()) == want and n == [], n)
    n = draws(away); check('the mouse away: no sign, no draw', signs() == {} and n == [], n)

    # ---- a click on the sign ----
    over(); n = click(signs()[F(1)]); check('a click folds the block', folds() == [[F(1), 10]], folds()); check('one draw', len(n) == 1, n)
    p = plate(F(1)); check('`⋯ 10` stands after the header', p and p['n'] == '10' and '⋯' in p['txt'], p); check('it is no part of the text of the row, the row is as high as before', p and p['row'] == f'export function f1(a: number) {{' and abs(p['h'] - LH) < 1, p)
    check('the next row is the closing bracket', js("i => hl.children[rowOf(i) + 1 - hlTop].textContent", F(1)) == '}' and js("ta.value") == text0)
    away(); s = signs(); check('the sign of the folded block stays without the mouse, in another state', sorted(s) == [F(1)] and s[F(1)]['shut'], s)
    time.sleep(.3); a = js(ARROWS); check('the folded one: the arrows look away from each other', a == [{'shut': True, 'a': [-1, 1]}], a)
    n = click(s[F(1)]); check('a click on it opens, one draw', folds() == [] and len(n) == 1, [folds(), n]); away(); check('all is as before', js("hl.querySelector('.fold-n')") is None and signs() == {} and js("edIn.style.height") == was[2])

    # ---- the plate ----
    over(); click(signs()[F(1)]); js("() => { ta.focus(); ta.setSelectionRange(3, 3); draw(); }"); p = plate(F(1)); pg.mouse.move(p['x'], p['y']); pg.mouse.move(p['x'] + 1, p['y']); fr(); check('the hand over the plate', js("ta.classList.contains('on-fold')"))
    n = draws(lambda: pg.mouse.click(p['x'], p['y'])); check('a click on the plate opens, one draw, the caret stays', folds() == [] and len(n) == 1 and js("[ta.selectionStart, ta.selectionEnd]") == [3, 3], [folds(), n, js("[ta.selectionStart, ta.selectionEnd]")])
    pg.mouse.move(p['x'] + 1, p['y'] + 2); fr(); check('no hand after it', not js("ta.classList.contains('on-fold')"))
    over(); click(signs()[F(1)]); p = plate(F(1)); pg.mouse.dblclick(p['x'], p['y']); fr(); check('a double click: the same, no word is selected', folds() == [] and js("ta.selectionStart === ta.selectionEnd"), folds())
    js("() => document.activeElement.blur()"); over(); n = click(signs()[F(1)]); check('without the caret in the code: folds with one draw too', folds() == [[F(1), 10]] and len(n) == 1, [folds(), n]); click(signs()[F(1)]); pg.focus('#ta')

    # ---- one in another ----
    over(); click(signs()[F(1) + 2]); check('the inner block', folds() == [[F(1) + 2, 2]], folds()); click(signs()[F(1)]); check('the outer one takes it in', folds() == [[F(1), 10]], folds())
    click(signs()[F(1)]); check('the outer one opened: the inner one is open', folds() == [], folds())

    # ---- an error inside ----
    ERR = "([l, sev]) => { cur.dg = { text: ta.value, mtime: 0, ts: l.map(i => ({ line: i + 1, col: 3, endLine: i + 1, endCol: 6, sev, code: '1', msg: 'wrong' })), lint: [], edit: -1, at: 0, by: null }; dgIndex(cur.dg); draw(); }"
    over(); click(signs()[F(1)]); click(signs()[F(2)]); away(); js(ERR, [[F(1) + 3], 'error']); fr()
    check('an error inside: a class on the plate and on the sign', 'er' in plate(F(1))['cls'].split() and js("document.querySelectorAll('#foldCol .fs.er').length") == 1, plate(F(1))); check('none on the block without one', plate(F(2))['cls'] == 'fold-n', plate(F(2)))
    js(ERR, [[F(1) + 3], 'warn']); fr(); check('a warning: its own class', 'wr' in plate(F(1))['cls'].split(), plate(F(1)))
    js("() => { cur.dg = null; draw(); }"); fr(); check('the error is gone: so is the class', plate(F(1))['cls'] == 'fold-n' and js("document.querySelectorAll('#foldCol .er, #foldCol .wr').length") == 0)

    # ---- another tab and back; a file with a conflict ----
    keep = folds(); open_file(pg, 'b.ts'); fr(); check('another file: no sign of this one', signs() == {} and folds() == []); open_file(pg, 'a.ts'); fr(); check('back: folded as it was', folds() == keep and len(keep) == 2 and sorted(signs()) == [F(1), F(2)] and plate(F(1)) is not None, folds())
    open_file(pg, 'w.ts'); fr(); over(); click(signs()[0]); p = plate(0); r = js("() => { const q = edBody.getBoundingClientRect(); return [q.left, q.right]; }")
    # the text of a long header goes out before the plate: `end` is where the mask is empty; the plate is inside the frame of the function
    CUT = """() => { const e = hl.children[0], p = e.querySelector('.fold-n').getBoundingClientRect(), h = e.querySelector('.fold-h'), q = edBody.getBoundingClientRect(), t = document.createRange(); t.setStart(e, 0); t.setEndBefore(e.querySelector('.fold-n'));
      const m = h && getComputedStyle(h).maskImage.match(/([\\d.]+)px\\)$/); return { end: m ? h.getBoundingClientRect().left + +m[1] : null, text: t.getBoundingClientRect().right, left: p.left, right: q.right - p.right, h: e.offsetHeight }; }"""
    c = js(CUT); check('no text under the plate or right of it, the plate is clear of the edge', c['end'] is not None and c['left'] - 12 < c['end'] <= c['left'] and c['text'] > c['left'] and c['right'] > 24 and c['h'] == LH, c)
    js("() => { edBody.scrollLeft = 90; }"); fr(); c = js(CUT); check('scrolled aside: too', c['end'] is not None and c['left'] - 12 < c['end'] <= c['left'], c)
    js("() => { edBody.scrollLeft = 1e6; }"); fr(); c = js(CUT); check('scrolled to the end of the header: the whole of it, the plate after it', c['end'] is None and c['text'] < c['left'], c); js("() => { edBody.scrollLeft = 0; }"); fr()
    # «подсветка»: the caret outside the block, so its header is dimmed as any row: the wrapper is not, its spans are
    js("() => { ta.selectionStart = ta.selectionEnd = ta.value.indexOf('x();'); }"); pg.click('#hlBtn'); js("() => draw()"); fr(6)
    DIM = """() => { const o = e => e && +getComputedStyle(e).opacity, h = hl.querySelector('.fold-h'), row = h && h.parentElement, plain = [...hl.querySelectorAll('.l.dm')].find(e => e !== row && e.querySelector(':scope > span'));
      return { dm: !!row && row.classList.contains('dm'), wrap: o(h), span: o(h && h.querySelector(':scope > span')), plain: o(plain && plain.querySelector(':scope > span')) }; }"""
    q = js(DIM); check('«подсветка»: a long folded header is dimmed as the rows around it', q['dm'] and q['wrap'] == 1 and q['plain'] is not None and q['plain'] < 1 and q['span'] == q['plain'], q)
    while js('RAIL.on'): pg.click('#hlBtn')
    fr(); p = plate(0)
    if check('a header longer than the field: the plate stands at its right edge, in view', p and r[0] < p['x'] < r[1] - 10, [p and p['x'], r]): pg.mouse.click(p['x'], p['y']); fr(); check('and a click on it opens', folds() == [], folds())
    open_file(pg, 'c.ts'); fr(); over(); check('a file with a conflict: no signs', signs() == {}, signs()); check('nor does it fold', js("() => foldToggle(0)") is False and folds() == [])
    open_file(pg, 'a.ts'); fr(); check('folded before the conflict', len(folds()) == 2)
    js("t => { ta.value = ta.value + t; rescan(); draw(); }", BLOCK); time.sleep(.2); fr(); over(); r = js("() => [cfBlocks().length, hl.querySelectorAll('.fold-n').length, hl.children[Math.min(13, hl.children.length - 1)].textContent]")
    check('the conflict comes: all is opened, no signs', folds() == [] and signs() == {} and r[:2] == [1, 0] and 'const s1' in r[2], [folds(), r])
    js("t => { ta.value = t; rescan(); draw(); }", text0); fr(); over(); check('the conflict is gone: the signs are back', len(signs()) > 3)

    # ---- scrolled, narrow, after a reload ----
    js("() => { edBody.scrollTop = 130 * LH; }"); fr(6); s = signs(); check('scrolled under the mouse: the signs of the new lines', all(q['off'] < 1 for q in s.values()) and all(i % 12 in (0, 2) for i in s) and min(s) > 100, sorted(s))
    pg.set_viewport_size({'width': 800, 'height': 900}); time.sleep(.5); js("() => { edBody.scrollTop = 0; draw(); }"); over(-11); s = signs(); q = s.get(F(1))
    if check('a narrow window: the sign is in the margin', q and q['gap'] >= 0 and q['left'] >= 0, q): click(q); check('and folds', folds() == [[F(1), 10]], folds())
    pg.set_viewport_size({'width': 1440, 'height': 900}); time.sleep(.4)
    pg.reload(); ready(pg); open_file(pg, 'a.ts'); time.sleep(.5); check('a reload forgets the folded', js("() => FOLD.list.length") == 0 and js("cur.folds.length === 0"))
    # ---- a long file, a bracket with no pair: the sign is there (the pair is looked for 1500 lines down), a click finds none ----
    pg.evaluate(WRAP); open_file(pg, 'z.ts'); fr(6); z = js('ta.value'); over(); q = signs().get(9)
    if check('a bracket with no pair far down: a sign at its line', q, sorted(signs())): click(q); check('a click folds nothing and the sign goes', folds() == [] and 9 not in signs() and js('ta.value') == z, [folds(), sorted(signs())])
    check('a clean console', not pg.errs, pg.errs[:3])
stop(srv); done()
