# The scroll of the code goes to lines and back through codeTop(), codeTo() and edPadSet() (js/editor/view.js): edPad is the room a heading takes over the first line.
#   journal — scrollTop, the top visible line (by the painted rows) and the caret's line after every step: arrows to both edges, gotoLine, the definition,
#             the minimap, the search over the code and back, another tab and back, a conflict, an import. --save keeps it, --cmp asks for the same numbers;
#   room    — with edPad 0 both functions give what was written by hand before; with 112 (and the same margin put over the code) every way to a line leads to
#             the line, the first line brings the scroll to 0, the other tabs are moved too, and edPadSet(0) brings the old scroll back.
#   python3 .claude/tests/code_scroll.py [--save file | --cmp file]
import json, os, sys; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from beacon_test import *

def body(k, n): return ''.join(f'export function {k}{i}() {{\n  const v = {i};\n\n  return v;\n}}\n' for i in range(n))
CF = ''.join(f'const x{i} = {i};\n' for i in range(200)) + '<<<<<<< HEAD\nours\n=======\ntheirs\n>>>>>>> f\n' + ''.join(f'const y{i} = {i};\n' for i in range(200))
FILES = {'a.ts': "import { target } from './b';\ntarget();\n" + body('fa', 240), 'b.ts': body('fb', 60) + 'export function target() {\n  return 1;\n}\n' + body('fc', 60), 'c.ts': CF}
FR = "() => new Promise(r => requestAnimationFrame(() => requestAnimationFrame(() => requestAnimationFrame(() => r()))))"
AT = """() => { const t = edBody.getBoundingClientRect().top, k = [...hl.children].findIndex(e => e.getBoundingClientRect().bottom > t + .5);
  return [edBody.scrollTop, k < 0 ? -1 : lineOf(hlTop + k) + 1, caret()[0] + 1]; }"""
ROW = "n => { const e = hl.children[rowOf(n - 1) - hlTop]; return e ? e.getBoundingClientRect().top - edBody.getBoundingClientRect().top : null; }"   # where line n stands in the field
mode = sys.argv[1] if len(sys.argv) > 2 else ''; J = []

srv = start(build(), project(FILES, git=True), cwd=REPO)
with browser() as br:
    pg = page(br, srv.url); ready(pg)
    for f in ('c.ts', 'b.ts', 'a.ts'): open_file(pg, f)
    wait(pg, "mmap.shown && mmap.len", 'the minimap'); time.sleep(.6)
    def at(): pg.evaluate(FR); return pg.evaluate(AT)
    def log(name): J.append([name] + at()); return J[-1][1:]
    def caret_to(n): pg.evaluate("n => { ta.focus(); ta.setSelectionRange(starts[n - 1], starts[n - 1]); reveal(); draw(); }", n)
    def go(n): pg.evaluate("n => gotoLine(n)", n)
    def put(y): pg.evaluate("y => { edBody.scrollTop = y; draw(); }", y)
    def map_click(share):
        r = pg.evaluate("() => { const r = mapCv.getBoundingClientRect(); return [r.left + r.width / 2, r.top, Math.min(mmap.H, mmap.n * mmap.pitch)]; }"); pg.mouse.click(r[0], r[1] + r[2] * share); pg.mouse.move(5, 5)
    def definition():
        pg.evaluate("() => { ta.focus(); const i = ta.value.indexOf('target();') + 2; ta.setSelectionRange(i, i); edBody.scrollTop = 2000; draw(); }"); key(pg, 'F12', .4)
        wait(pg, "!$('df').hidden && !!$('dfCode').querySelector('.q[data-n]')", 'the definition'); a = log('definition: the card'); key(pg, 'Enter', .3)
        wait(pg, lambda s: s['file'] == 'b.ts', 'the file of the definition'); return a, log('definition: the file')
    def imports(line):                                                            # two lines put in over the view
        return pg.evaluate("line => { gotoLine(line); const v = ta.value; diPut(v, [{ line: 1, col: 1, endLine: 1, endCol: 1, text: '// one\\n// two\\n' }]); }", line)

    log('start'); pg.focus('#ta')
    for i in range(70): pg.keyboard.press('ArrowDown'); i % 7 or log(f'down {i}')
    for i in range(75): pg.keyboard.press('ArrowUp'); i % 7 or log(f'up {i}')
    top = log('up to the edge'); check('the arrow to the first line: the scroll is 0', top == [0, 1, 1], top)
    key(pg, 'Meta+ArrowDown'); log('the last line'); key(pg, 'ArrowDown'); log('down at the last line'); key(pg, 'ArrowUp'); log('up from the last line'); key(pg, 'Meta+ArrowUp'); log('the first line')
    for n in (1, 2, 10, 50, 700, 1202, 50): go(n); log(f'gotoLine {n}')
    for s in (.5, .02, .97, .3): map_click(s); log(f'the minimap {s}')
    definition(); open_file(pg, 'a.ts'); log('back to a.ts')
    pg.evaluate("() => { gotoLine(403); const s = starts[402] + 16; ta.setSelectionRange(s, s + 4); draw(); }"); log('a word selected')
    key(pg, 'Meta+f', .5); check('the search stands over the code', ev(pg, "pk.view === 'over'")); log('the search over the code'); key(pg, 'Enter', .5); log('the search left'); key(pg, 'Escape', .3); log('after Esc')
    open_file(pg, 'b.ts'); log('tab b'); open_file(pg, 'a.ts'); log('tab a'); open_file(pg, 'c.ts'); log('tab c')
    pg.evaluate("() => { cfShowNext(0); draw(); }"); log('the conflict'); put(6000); pg.evaluate("() => { cfShowNext(0); draw(); }"); log('the conflict from below')
    open_file(pg, 'a.ts'); imports(300); log('an import over the view'); pg.keyboard.press('Meta+z'); log('undone')
    if mode == '--save': json.dump(J, open(sys.argv[2], 'w'), ensure_ascii=False, indent=0)
    if mode == '--cmp':
        was = json.load(open(sys.argv[2])); diff = [(a, b) for a, b in zip(was, J) if a != b]; check(f'the journal is the same, {len(J)} steps', not diff and len(was) == len(J), diff[:4])

    has = pg.evaluate("typeof edPadSet === 'function' && typeof codeTop === 'function' && typeof codeTo === 'function'"); check('codeTop, codeTo and edPadSet are there', has)
    if has:
        r = pg.evaluate("() => { edBody.scrollTop = 333; return [edPad, codeTop(), codeTo(-5), codeTo(0), codeTo(7.5)]; }"); check('no room: the numbers as they are', r == [0, 333, 0, 0, 7.5], r)
        open_file(pg, 'c.ts'); put(0); open_file(pg, 'b.ts'); go(200); b0 = at(); open_file(pg, 'a.ts'); go(500); a0 = at(); off = pg.evaluate(ROW, 500)
        pg.evaluate("() => { const s = document.createElement('style'); s.id = 'room'; s.textContent = '.ed-in { margin-top: 112px; } .ed-body { overflow-anchor: none; }'; document.head.append(s); edPadSet(112); }")
        a1 = at(); check('112: the open file stands, the scroll is 112 more', a1 == [a0[0] + 112, a0[1], a0[2]], [a0, a1])
        r = pg.evaluate("[drawTop, drawRaw]"); check('112: drawTop is of the lines, drawRaw is the scroll itself', r == [a0[0], a0[0] + 112], r)
        open_file(pg, 'b.ts'); b1 = at(); check('112: another tab is moved as well', b1 == [b0[0] + 112, b0[1], b0[2]], [b0, b1])
        open_file(pg, 'c.ts'); c1 = at(); check('112: a tab at 0 stays at 0', c1[0] == 0, c1)
        pg.evaluate("() => { cfShowNext(0); draw(); }"); pg.evaluate(FR); r = pg.evaluate(ROW, 201); h = pg.evaluate("edBody.clientHeight"); check('112: the conflict is in the clear part', r is not None and 0 <= r < h * .62, [r, h])
        open_file(pg, 'a.ts'); a2 = at(); check('112: back on the tab, the same scroll', a2 == a1, [a1, a2])
        go(1); r = at(); check('112: gotoLine(1) gives 0, the first line under the room', r == [0, 1, 1] and pg.evaluate(ROW, 1) == 112 and pg.evaluate("drawTop") == 0, [r, pg.evaluate(ROW, 1)])
        go(50); r = pg.evaluate(ROW, 50); check('112: gotoLine(50) puts the line where it was without the room', r == off, [r, off])
        n = pg.evaluate("() => { const f = e => e.getBoundingClientRect(), b = f(edBody); return [...hl.children].filter(e => f(e).top < b.bottom && f(e).bottom > b.top).length * LH >= b.height - LH; }"); check('112: the field is full of painted lines', n)
        caret_to(50); pg.focus('#ta')
        for _ in range(60): pg.keyboard.press('ArrowUp')
        r = at(); check('112: the arrow to the first line gives 0', r == [0, 1, 1], r)
        bad = []
        for i in range(60):
            pg.keyboard.press('ArrowDown'); r = at(); y = pg.evaluate(ROW, r[2]); 0 <= (-1 if y is None else y) <= h - 16 or bad.append((r, y))
        check('112: the arrow down keeps the line of the caret in the field', not bad, bad[:3])
        map_click(.5); r = at(); pg.evaluate("edBody.scrollTop = 0"); pg.evaluate(FR); map_click(.5); r2 = at(); mid = 6 / pg.evaluate('mmap.H') + pg.evaluate("drawTop + mmap.H / 2") / pg.evaluate("LH * nLines"); check('112: a click in the middle of the minimap shows the middle', r == r2 and abs(mid - .5) < .02, [r, r2, mid])
        card, there = definition(); y = pg.evaluate(ROW, 301); check('112: the definition is in the field', y is not None and abs(y - h * .25) <= 1, [y, h])
        check('112: the card brought its line into view', card[0] == 0, card)
        open_file(pg, 'a.ts'); imports(300); pg.evaluate(FR); y = pg.evaluate(ROW, 302); check('112: an import over the view does not move the code', y is not None and abs(y - off) <= 1, [y, off]); pg.keyboard.press('Meta+z')
        pg.evaluate("() => { gotoLine(403); const s = starts[403]; ta.setSelectionRange(s, s); }"); pg.keyboard.type('fa'); up = waits(pg, "!!document.querySelector('#cmp.on, .cp.on') || CMP.items.length > 0", 'the names', 4); pg.evaluate(FR)
        r = pg.evaluate("() => { const i = document.querySelector('.cp-i'), b = i && i.parentElement.getBoundingClientRect(), y = hl.children[rowOf(CMP.ln) - hlTop].getBoundingClientRect(); return b && [b.top - y.bottom, y.top - b.bottom]; }")
        check('112: the list of names stands at its line', up and r and (abs(r[0] - 4) <= 2 or abs(r[1] - 4) <= 2), r); key(pg, 'Escape'); pg.keyboard.press('Meta+z')
        go(500); pg.evaluate("() => { edPadSet(0); document.getElementById('room').remove(); }"); r = at(); check('0 again: the open file as before', r == a0, [a0, r])
        pg.evaluate("() => { docs.get('b.ts').scroll[0] = 0; edPadSet(112); edPadSet(0); }"); r = at(); check('there and back: the scroll is the same', r == a0, [a0, r]); open_file(pg, 'b.ts'); check('there and back: a tab at 0 stays at 0', at()[0] == 0, at())
    check('no errors on the page', not pg.errs, pg.errs[:3])
stop(srv); done('code_scroll')
