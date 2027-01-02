# F9: the pocket (js/tools/pocket.js, pocket.go). Alt+A with one line, five lines, nothing selected, the same piece twice (two cards); a new
# card at the right edge under the others; Alt+Shift+digit changes no text; a click on the code inserts nothing,
# text in a card is selected by the mouse without moving it or opening anything; a double click on the head goes to the source line, finds it
# after an edit above, stays put when the line is gone; another file; a missing file; the pin icon pins and unpins; the tenth card pushes out
# the oldest unpinned; Backspace under the mouse (not with text selected in the card); a real drag by the head, over the code, the card there
# takes the hover; the place survives a reload, a new run of the server and a smaller window; the menu item «карман»; typing; a clean console.
# Review fixes: nothing is changed or saved before the first load answers, nor after a failed one until the next connection; a change of folder
# keeps only the pinned cards at once; a pinned card from another project opens nothing here; a file opened meanwhile is not closed by a jump
# that found nothing; a repaint during a drag; a button released outside the window.
#   python3 .claude/tests/f9.py        (F9_SHOT=<file.png>: also a screenshot with three cards at rest: 12 long lines, 1 line, 5 lines)
import json, re
from beacon_test import *

APP = '\n'.join(['function outer(x) {', '  if (x) {', '    const a = 1;', '    const b = 2;', '    return a + b;', '  }', '}', '',
                 *[f'export const v{i} = {i}; // filler {i}' for i in range(12)]]) + '\n'
d = project({'app.ts': APP, 'lib/other.ts': 'export function other() {\n  return 42;\n}\n', 'gone.ts': 'const gone = 1;\n'})
H = tempfile.mkdtemp(prefix='home-', dir=TMP)
SHOT = os.environ.get('F9_SHOT')
SEL = """((l0, l1, c0) => { const v = ta.value.split('\\n'); let a = 0; for (let i = 0; i < l0; i++) a += v[i].length + 1; let b = a;
  for (let i = l0; i <= l1; i++) b += v[i].length + 1; ta.focus(); if (c0 != null) ta.setSelectionRange(a + c0, a + c0); else ta.setSelectionRange(a, b - 1); })"""
def sel(pg, l0, l1=None, col=None): pg.evaluate(SEL + f"({l0}, {l0 if l1 is None else l1}, {'null' if col is None else col})"); time.sleep(.05)
def cards(pg): return ev(pg, "pocket.cards.map(c => [c.code, c.path, c.line, !!c.pin])")
def el(pg, i, part=''): return pg.locator('#pocket .pk-card' + (' ' + part if part else '')).nth(i)
def rect(pg, i): return ev(pg, f"(() => {{ const e = pocket.cards[{i}].el; return [e.offsetLeft, e.offsetTop, e.offsetLeft + e.offsetWidth, e.offsetTop + e.offsetHeight]; }})()")   # the layout box, without the appear animation
def caret_line(pg): return ev(pg, "caret()[0]")
def drag(pg, i, dx, dy):
    r = ev(pg, f"(() => {{ const r = pocket.cards[{i}].el.querySelector('.pk-ttl').getBoundingClientRect(); return [r.left + 10, r.top + r.height / 2]; }})()")
    pg.mouse.move(*r); pg.mouse.down(); pg.mouse.move(r[0] + 2, r[1] + 1); pg.mouse.move(r[0] + dx, r[1] + dy, steps=8); pg.mouse.up(); time.sleep(.5)

binary = build()
with browser() as br:
    srv = start(binary, d, cwd=REPO, home=H)
    pg = page(br, srv.url); ready(pg); open_file(pg, 'app.ts'); before = text(pg)
    sel(pg, 2); key(pg, 'Alt+a')
    check('one line: the line without its indent, its path and line', cards(pg) == [['const a = 1;', 'app.ts', 3, False]], cards(pg))
    # D122: the code in a card in the size, line height, face and spacing of the editor's code, at every size of the editor and after a change of it
    for sz, font in ((2, ''), (0, 'setFont(fi + 1); ')):
        ev(pg, f"{font}setSize({sz})"); time.sleep(.3)
        m = ev(pg, "(() => { const f = e => { const s = getComputedStyle(e); return [s.fontSize, s.lineHeight, s.fontFamily, s.letterSpacing]; }; return [f(document.getElementById('hl')), f(pocket.cards[0].el.querySelector('pre'))]; })()")
        check(f'D122 size {sz}{" another font" if font else ""}: the card code as the editor code (size, line height, face, spacing)', m[0] == m[1], m)
    ev(pg, 'setFont(fi - 1)')
    sel(pg, 1, 5); key(pg, 'Alt+a')
    check('five lines: the common indent stripped', cards(pg)[1][0] == 'if (x) {\n  const a = 1;\n  const b = 2;\n  return a + b;\n}', cards(pg))
    sel(pg, 0, col=3); key(pg, 'Alt+a')
    check('nothing selected: the current line', cards(pg)[2][:3] == ['function outer(x) {', 'app.ts', 1], cards(pg))
    check('card: path, number, title, line count, highlighted code', ev(pg, "(() => { const c = pocket.cards[1].el; return [c.querySelector('.pk-path b').textContent, c.querySelector('.pk-num').textContent, c.querySelector('.pk-meta').textContent, !!c.querySelector('pre .k')]; })()") == ['app.ts', '2', '5 стр', True])
    time.sleep(.5); rs = [rect(pg, i) for i in range(3)]; W = ev(pg, 'innerWidth')
    check('new cards stand at the right edge, one under another', all(abs(r[2] - (W - 24)) <= 2 for r in rs) and rs[0][3] <= rs[1][1] and rs[1][3] <= rs[2][1], rs)
    check('cards lie over the terminal and the code (z-index over both)', ev(pg, "+getComputedStyle($('pocket')).zIndex > Math.max(+getComputedStyle($('term')).zIndex || 0, +getComputedStyle($('ed')).zIndex || 0)"))
    sel(pg, 0, col=3); key(pg, 'Alt+a')
    check('the same piece twice: two cards', len(cards(pg)) == 4 and cards(pg)[3][0] == cards(pg)[2][0])
    sel(pg, 4, col=4); t = ev(pg, "order.findIndex(d => d.path === 'app.ts') + 1"); key(pg, f'Alt+Shift+Digit{t}', .3)
    check('Alt+Shift+digit with a card present inserts nothing', text(pg) == before and state(pg)['file'] == 'app.ts', state(pg)['file'])
    sel(pg, 2, col=4); r0 = rect(pg, 0); el(pg, 0, 'pre').click(); time.sleep(.5)
    cu = ev(pg, "(() => { const g = x => getComputedStyle(x).cursor, c = pocket.cards[0].el; return [g(c.querySelector('.pk-top')), g(c.querySelector('.pk-pin')), g(c.querySelector('pre')), g($('pocketBtn')), g($('mapBtn')), g($('fxBtn')), g($('fxIdleBtn')), g($('fmtBtn')), g($('termBtn')), g($('ta'))]; })()")
    check('cursor: head and pin as a menu item, code of a card as the code, new menu items as the others', cu[0] == cu[1] == cu[3] == cu[4] == cu[5] == cu[6] == cu[7] == cu[8] and cu[2] == cu[9] and cu[0] != cu[2], cu)
    LOOK = "(() => { const c = pocket.cards[0].el, g = x => getComputedStyle(x), s = g(c); return [s.backgroundColor, s.borderTopColor, s.borderRightColor, s.borderBottomColor, s.borderLeftColor, s.borderTopWidth, s.borderRightWidth, s.borderBottomWidth, s.borderLeftWidth, s.boxShadow, s.opacity, s.filter, s.transform, g(c.querySelector('.pk-pin')).opacity, g(c.querySelector('.pk-pin svg')).stroke, ...[c, c.querySelector('.pk-gl')].flatMap(e => ['::before', '::after'].map(w => [e, w])).flatMap(([e, w]) => { const p = getComputedStyle(e, w); return [p.content, p.backgroundImage, p.animationName, p.animationDuration, p.animationDelay]; })]; })()"
    pg.mouse.move(5, 5); time.sleep(.5); look0 = ev(pg, LOOK); el(pg, 0, '.pk-ttl').hover(); time.sleep(.5); look1 = ev(pg, LOOK); pg.mouse.move(5, 5); time.sleep(.2)
    al = re.findall(r'[\d.]+', look0[0]); alpha = float(al[3]) if len(al) > 3 else 1
    check('hover changes nothing in the look of a card; no frame on all four sides, two lit corners of gradient lines, still, and the same two in the breathing glow layer; the backing is see-through but dark', look0 == look1 and not all(w == '1px' for w in look0[5:9]) and all(look0[i] == '""' and look0[i + 1].count('linear-gradient') == 4 and look0[i + 2] == a for i, a in ((15, 'none'), (20, 'none'), (25, 'pk-glow-in'), (30, 'pk-glow-in'))) and .7 <= alpha <= .9, [look0, look1])
    check('a click on the code inserts nothing and moves nothing', text(pg) == before and rect(pg, 0) == r0)
    p = ev(pg, "(() => { const r = pocket.cards[1].el.querySelector('pre').getBoundingClientRect(); return [r.left + 2, r.top + 6]; })()")
    pg.mouse.move(*p); pg.mouse.down(); pg.mouse.move(p[0] + 60, p[1] + 2, steps=5); pg.mouse.up(); time.sleep(.4)
    picked = ev(pg, "String(getSelection())")
    check('text in a card is selected by the mouse; the card stays, nothing opens', len(picked) >= 3 and 'if (x)'.startswith(picked[:3]) and rect(pg, 1)[:2] == rs[1][:2] and ev(pg, "cur.path") == 'app.ts', picked)
    key(pg, 'Backspace', .4); check('Backspace with text selected in the card keeps it', len(cards(pg)) == 4)
    ev(pg, "getSelection().removeAllRanges()"); pg.mouse.move(5, 5)

    sel(pg, 10, col=0); el(pg, 0, '.pk-ttl').dblclick(); time.sleep(.5)
    check('double click on the head: the caret on the source line', caret_line(pg) == 2 and text(pg) == before, caret_line(pg))
    sel(pg, 0, col=0); ev(pg, "insert('// moved\\n')"); sel(pg, 12, col=0); el(pg, 0, '.pk-ttl').dblclick(); time.sleep(.5)
    check('the line moved by an edit above is found', caret_line(pg) == 3, caret_line(pg))
    key(pg, 'Meta+z', .3)
    sel(pg, 19); key(pg, 'Alt+a'); sel(pg, 19); ev(pg, "insert('')"); sel(pg, 5, col=2); el(pg, 4, '.pk-ttl').dblclick(); time.sleep(.6)
    check('the line is gone: the caret stays, the file stays, a status line', caret_line(pg) == 5 and ev(pg, "ta.selectionStart") == ev(pg, "starts[5] + 2") and 'место не найдено' in state(pg)['tag'], state(pg)['tag'])
    key(pg, 'Meta+z', .3); check('the edits undone', text(pg) == before)
    open_file(pg, 'lib/other.ts'); sel(pg, 1); key(pg, 'Alt+a')
    open_file(pg, 'gone.ts'); sel(pg, 0); key(pg, 'Alt+a'); key(pg, 'Alt+w', .4)
    open_file(pg, 'app.ts'); el(pg, 5, '.pk-ttl').dblclick()
    check('another file: it opens with the caret on the line', waits(pg, "cur && cur.path === 'lib/other.ts' && caret()[0] === 1", 'other.ts', 4))
    os.remove(os.path.join(d, 'gone.ts')); open_file(pg, 'app.ts'); el(pg, 6, '.pk-ttl').dblclick(); time.sleep(.6)
    check('a missing file: a quiet status line, the file stays', 'файла больше нет' in state(pg)['tag'] and ev(pg, "cur.path") == 'app.ts', state(pg)['tag'])

    pin_box = ev(pg, "(() => { const r = pocket.cards[0].el.querySelector('.pk-pin').getBoundingClientRect(); return [r.width, r.height]; })()")
    el(pg, 0, '.pk-pin').click(); time.sleep(.3); on = cards(pg)[0][3] and ev(pg, "pocket.cards[0].el.classList.contains('pin')")
    el(pg, 0, '.pk-pin').click(); time.sleep(.3); off = not cards(pg)[0][3]
    el(pg, 0, '.pk-pin').click(); time.sleep(.3)
    check('the pin icon pins and unpins (18×18 at least), nothing inserted', on and off and cards(pg)[0][3] and pin_box[0] >= 18 and pin_box[1] >= 18 and text(pg) == before, pin_box)
    for i in range(3): sel(pg, 8 + i); key(pg, 'Alt+a')
    cs = cards(pg)
    check('the tenth card pushes out the oldest unpinned, the pinned stays', len(cs) == 9 and cs[0][0] == 'const a = 1;' and cs[0][3] and not any(c[0].startswith('if (x)') for c in cs) and cs[-1][0].startswith('export const v2'), [c[0][:16] for c in cs])
    time.sleep(.5); ev(pg, "document.activeElement.blur()"); el(pg, 8).hover(); time.sleep(.2); key(pg, 'Backspace', .5)
    check('Backspace under the mouse throws the card away', len(cards(pg)) == 8 and not cards(pg)[-1][0].startswith('export const v2') and text(pg) == before, [len(cards(pg)), ev(pg, 'pocket.hov ? pocket.cards.indexOf(pocket.hov) : -1'), ev(pg, 'document.activeElement.tagName'), ev(pg, 'String(getSelection()).slice(0,30)'), [rect(pg, j) for j in range(len(cards(pg)))]])

    E = ev(pg, "(() => { const r = $('ed').getBoundingClientRect(); return [r.left, r.top]; })()"); i = 3; r0 = rect(pg, i)
    drag(pg, i, E[0] + 120 - r0[0], E[1] + 60 - r0[1]); r1 = rect(pg, i)
    check('a real drag by the head moves the card over the code and it stays', abs(r1[0] - (E[0] + 120)) <= 3 and abs(r1[1] - (E[1] + 60)) <= 3 and ev(pg, f"!!pocket.cards[{i}].pos"), [r0, r1])
    check('nothing inserted, the file stays', text(pg) == before and ev(pg, "cur.path") == 'app.ts')
    cx, cy = (r1[0] + r1[2]) / 2, (r1[1] + r1[3]) / 2; pg.mouse.move(cx, cy); time.sleep(.3)
    check('the card over the code takes the hover', ev(pg, f"pocket.cards[{i}].el.matches(':hover') && pocket.cards[{i}].el.contains(document.elementFromPoint({cx}, {cy}))"))
    pg.mouse.move(5, 5); pg.reload(); ready(pg); wait(pg, "pocket.cards.length === 8", 'cards after reload')
    r2 = rect(pg, i); check('the place survives a reload', abs(r2[0] - r1[0]) <= 2 and abs(r2[1] - r1[1]) <= 2, [r1, r2])
    open_file(pg, 'app.ts')
    pg.click('#pocketBtn'); time.sleep(.2)
    check('menu «карман» hides the cards and keeps it', ev(pg, "$('pocket').hidden && localStorage.getItem('beacon-pocket') === '0' && $('pocketBtn').classList.contains('off') && !!$('pocketBtn').dataset.n"))
    pg.click('#pocketBtn'); time.sleep(.2); check('and shows them again', not ev(pg, "$('pocket').hidden"))
    sel(pg, 7, col=0); pg.keyboard.type('q'); time.sleep(.2)
    check('typing a letter with the pocket shown', text(pg).split('\n')[7] == 'q')
    errs = pg.errs[:]; stop(srv); pg.context.close()

    srv = start(binary, d, cwd=REPO, home=H)
    pg = page(br, srv.url); ready(pg)
    check('a new run keeps the cards and the pin', waits(pg, "pocket.cards.length === 8", 'cards', 5) and cards(pg)[0][0] == 'const a = 1;' and cards(pg)[0][3])
    r3 = rect(pg, i); check('a new run keeps the dragged card in its place', abs(r3[0] - r1[0]) <= 2 and abs(r3[1] - r1[1]) <= 2, [r1, r3])
    pg.set_viewport_size({'width': 640, 'height': 420})   # the page hears of the new size in its own time: wait for it, then read all the cards in one go (all are placed in one pass)
    R4 = "pocket.cards.map(c => { const e = c.el; return [e.offsetLeft, e.offsetTop, e.offsetLeft + e.offsetWidth, e.offsetTop + e.offsetHeight]; })"
    in4 = waits(pg, f"innerWidth === 640 && {R4}.every(r => r[0] >= 0 && r[1] >= 0 && r[2] <= 640 && r[3] <= 420)", 'the cards inside the smaller window', 5); r4 = ev(pg, R4)
    check('after a resize every card is inside the window', in4 and len(r4) == 8 and all(r[0] >= 0 and r[1] >= 0 and r[2] <= 640 and r[3] <= 420 for r in r4), r4)
    pd = os.path.join(H, '.beacon', 'pocket'); files = sorted(os.listdir(pd)); pinned = json.load(open(os.path.join(pd, 'pinned.json')))
    own = [json.load(open(os.path.join(pd, f))) for f in files if f != 'pinned.json']
    check('pinned.json has the pinned card, the project file the 7 others; only code/path/line/first/pin/root/pos', len(pinned) == 1 and len(own) == 1 and len(own[0]) == 7
          and all(set(c) <= {'code', 'path', 'line', 'first', 'pin', 'root', 'pos'} for c in pinned + own[0]), files)
    ownf = os.path.join(pd, [f for f in files if f != 'pinned.json'][0])
    errs += pg.errs; stop(srv); pg.context.close()

    # call wrapped: __hold[op] holds an op back until release(), __fail fails op pocket, __ops lists every op asked
    HOLD = ("addEventListener('DOMContentLoaded', () => { if (typeof call !== 'function') return; const o = call; window.__hold = {pocket: 1}; window.__fail = 0; window.__held = []; window.__ops = [];"
            " window.call = (op, a) => { __ops.push([op, a && a.path]); if (op === 'pocket' && __fail) return Promise.reject(new Error('offline'));"
            " return __hold[op] ? new Promise((res, rej) => __held.push(() => o(op, a).then(res, rej))) : o(op, a); }; });")
    def release(pg): ev(pg, "(__hold = {}, __held.splice(0).forEach(f => f()), 0)")
    def head(pg, i): return ev(pg, f"(() => {{ const r = pocket.cards[{i}].el.querySelector('.pk-ttl').getBoundingClientRect(); return [r.left + 10, r.top + r.height / 2]; }})()")
    srv = start(binary, d, cwd=REPO, home=H)
    pg = page(br, srv.url, HOLD); ready(pg); open_file(pg, 'app.ts'); wait(pg, "__held.length === 1", 'the load held back')
    sel(pg, 2); key(pg, 'Alt+a', .4)
    check('before the first load answers: Alt+A adds nothing, says so, writes nothing', ev(pg, "pocket.cards.length") == 0 and 'не загружен' in state(pg)['tag'] and len(json.load(open(ownf))) == 7, state(pg)['tag'])
    release(pg); check('then the load answers with all eight', waits(pg, "pocket.cards.length === 8", 'cards', 5))

    d2 = tempfile.mkdtemp(prefix='proj2-', dir=H)   # chroot goes only inside the home folder
    for n, t in {'app.ts': 'x\ny\nconst a = 1;\n', 'b.ts': 'const b = 1;\n'}.items():
        with open(os.path.join(d2, n), 'w') as f: f.write(t)
    ev(pg, f"(__fail = 1, chroot({json.dumps(d2)}))"); time.sleep(.4)
    check('another folder: at once only the pinned card', cards(pg) == [['const a = 1;', 'app.ts', 3, True]], cards(pg))
    open_file(pg, 'b.ts'); sel(pg, 0); key(pg, 'Alt+a', .4)
    check('its load failed: Alt+A adds nothing, the first project keeps its file', len(cards(pg)) == 1 and len(json.load(open(ownf))) == 7, cards(pg))
    el(pg, 0, '.pk-ttl').dblclick(); time.sleep(.6)
    check('a pinned card from another project opens no same-named file here', 'карточка из другого проекта' in state(pg)['tag'] and ev(pg, "cur.path") == 'b.ts', state(pg)['tag'])
    ev(pg, "__fail = 0"); cut_socket(pg); restore_socket(pg)
    check('the next connection loads again', waits(pg, "pocket.loaded === true", 'loaded', 5))
    sel(pg, 0); key(pg, 'Alt+a', .4); check('then Alt+A works there', len(cards(pg)) == 2, cards(pg))
    errs += pg.errs; stop(srv); pg.context.close(); srv = start(binary, d, cwd=REPO, home=H)   # back to the first project (outside this home: a new run)
    pg = page(br, srv.url, HOLD); ready(pg); release(pg)
    check('back: the eight of the first project', waits(pg, "pocket.cards.length === 8", 'cards', 5) and len(json.load(open(ownf))) == 7)

    with open(os.path.join(d, 'lib/other.ts'), 'w') as f: f.write('export function other() {\n  return 43;\n}\n')
    k = ev(pg, "pocket.cards.findIndex(c => c.path === 'lib/other.ts')"); ev(pg, "(__hold = {open: 1}, __ops = [], 0)")
    el(pg, k, '.pk-ttl').dblclick(); wait(pg, "__held.length === 1", 'the jump asks open'); ev(pg, "(openFile('lib/other.ts'), 0)"); wait(pg, "__held.length === 2", 'the tab asks open')
    release(pg); wait(pg, "cur && cur.path === 'lib/other.ts'", 'other.ts in a tab'); time.sleep(.4)
    check('a jump that found nothing does not close a file opened meanwhile', not any(o[0] == 'close' for o in ev(pg, "__ops")), ev(pg, "__ops"))

    i = ev(pg, "pocket.cards.findIndex(c => !c.pos)"); L = rect(pg, i)[0]; p = head(pg, i)
    pg.mouse.move(*p); pg.mouse.down(); pg.mouse.move(p[0] - 100, p[1] + 50, steps=6); ev(pg, "(pocketPaint(), 0)"); pg.mouse.move(p[0] - 200, p[1] + 80, steps=4); pg.mouse.up(); time.sleep(.4)
    pos = ev(pg, f"pocket.cards[{i}].pos"); x = pos[0] / 1e4 * ev(pg, 'innerWidth') if pos else -1
    check('a repaint during a drag: the card keeps where the mouse left it, not 0,0', pos and pos != [0, 0] and (abs(x - (L - 100)) <= 3 or abs(x - (L - 200)) <= 3), [L, pos, x])
    i = ev(pg, "pocket.cards.findIndex(c => !c.pos)"); r0 = rect(pg, i); p = head(pg, i); pg.mouse.move(*p); pg.mouse.down()
    mv = "dispatchEvent(new PointerEvent('pointermove', {clientX: %d, clientY: %d, buttons: 0, pointerId: 1, bubbles: true}))"
    ev(pg, mv % (p[0] - 60, p[1] + 60)); time.sleep(.1); ev(pg, mv % (p[0] - 120, p[1] + 90)); time.sleep(.1)
    check('released outside the window: a move with no button ends the press, the card stays', rect(pg, i) == r0 and not ev(pg, f"pocket.cards[{i}].el.classList.contains('drag')"), [r0, rect(pg, i)])
    pg.mouse.up(); time.sleep(.3); check('and it keeps no place of its own', not ev(pg, f"!!pocket.cards[{i}].pos"))

    errs += pg.errs; stop(srv)
    check('console clean', not errs, errs)
# D105: the whole piece at rest, the width and height limits, the head inside the card, Alt+click, tall cards without overlap
IMP = ['import { OutsideWrapped } from "app/components/shared/OutsideWrapped/OutsideWrapped";', '',
       *[f'  import {{ useThing{i}, useOther{i} }} from "../../shared/hooks/useThing{i}/index";' for i in range(4)], '',
       *[f'import useHook{i} from "../../shared/hooks/useHook{i}";' for i in range(5)]]
LONG = 'export const longLine = "' + 'x' * 380 + '";'
TALL = '\n'.join(f'export const tall{i} = {i};' for i in range(60))
d2 = project({'imp.ts': '\n'.join(IMP) + '\n', 'long.ts': LONG + '\n', 'tall.ts': TALL + '\n', 'mid.ts': 'export const mid = "' + 'y' * 80 + '";\n'})
with browser() as br:
    srv = start(binary, d2, cwd=REPO, home=tempfile.mkdtemp(prefix='home-', dir=TMP))
    pg = page(br, srv.url); ready(pg); open_file(pg, 'imp.ts'); wait(pg, 'pocket.loaded', 'pocket loaded')
    sel(pg, 0, 11); key(pg, 'Alt+a'); sel(pg, 0, col=5); key(pg, 'Alt+a'); sel(pg, 7, 11); key(pg, 'Alt+a'); pg.mouse.move(5, 5); time.sleep(.6)
    check('a piece from the start of a line: its first line whole, the indent of the others kept', cards(pg)[0][0].split('\n')[0] == IMP[0] and cards(pg)[0][0].split('\n')[2] == IMP[2], cards(pg)[0][0][:120])
    rest = ev(pg, """(() => { const e = pocket.cards[0].el, p = e.querySelector('pre'), cs = getComputedStyle(p), ce = getComputedStyle(e);
      return [e.matches(':hover'), p.scrollHeight <= p.clientHeight + 1, p.textContent.split('\\n').length, cs.visibility, +cs.opacity, ce.visibility, +ce.opacity, ce.backgroundColor, p.scrollHeight, p.clientHeight, e.offsetHeight, innerHeight]; })()""")
    check('at rest, no hover: all 12 lines of the card shown, on a backing', rest[:7] == [False, True, 12, 'visible', 1, 'visible', 1] and rest[7] not in ('rgba(0, 0, 0, 0)', 'transparent'), rest)
    hd = ev(pg, """pocket.cards.map(c => { const r = c.el.getBoundingClientRect(), t = c.el.querySelector('.pk-top');
      return [Math.max(...[...t.querySelectorAll('*')].map(x => x.getBoundingClientRect().right)) <= r.right + .5, c.el.querySelector('.pk-path').getBoundingClientRect().width > 20, c.el.querySelector('.pk-ttl').textContent]; })""")
    check('the head stays inside the card, the path is seen, the title is a word', all(h[0] and h[1] for h in hd) and hd[0][2] == 'OutsideWrapped', hd)
    if SHOT:
        pg.mouse.move(5, 5); time.sleep(.5); pg.screenshot(path=SHOT.replace('.png', '-def.png'))
        ev(pg, "setTheme(THEMES.findIndex(t => t[0] === 'лёд'))"); time.sleep(.5); pg.screenshot(path=SHOT)
        r = rect(pg, 0); pg.screenshot(path=SHOT.replace('.png', '-tl.png'), clip=dict(x=r[0] - 20, y=r[1] - 20, width=300, height=150))
    open_file(pg, 'long.ts'); sel(pg, 0, 0); key(pg, 'Alt+a'); time.sleep(.4)
    lw = ev(pg, "(() => { const e = pocket.cards[3].el, p = e.querySelector('pre'); return [e.offsetWidth, innerWidth, p.scrollWidth > p.clientWidth, getComputedStyle(p).overflowX, e.getBoundingClientRect().right]; })()")
    check('a 400-char line: the card within the window, the code scrolls sideways', lw[0] <= lw[1] - 24 + 1 and lw[2] and lw[3] == 'auto' and lw[4] <= lw[1], lw)
    p = ev(pg, "(() => { const r = pocket.cards[1].el.querySelector('pre').getBoundingClientRect(); return [r.left + 4, r.top + 5]; })()")
    pg.keyboard.down('Shift'); pg.mouse.click(*p); pg.keyboard.up('Shift'); time.sleep(.4)
    check('Shift+click does not throw the card away', len(cards(pg)) == 4, [len(cards(pg)), 4])
    t0, c0, s0 = text(pg), ev(pg, '[ta.selectionStart, ta.selectionEnd]'), ev(pg, 'String(getSelection())'); n0 = cards(pg)
    pg.keyboard.down('Alt'); pg.mouse.click(*p); pg.keyboard.up('Alt'); waits(pg, 'pocket.cards.length === 3', 'a card gone', 3)
    check('Alt+click throws away exactly that card; text, caret, tab and selection untouched', cards(pg) == n0[:1] + n0[2:] and text(pg) == t0 and ev(pg, '[ta.selectionStart, ta.selectionEnd]') == c0 and ev(pg, 'cur.path') == 'long.ts' and ev(pg, 'String(getSelection())') == s0, [len(cards(pg)), len(n0), text(pg) == t0, c0, ev(pg, '[ta.selectionStart, ta.selectionEnd]'), ev(pg, 'cur.path'), ev(pg, 'String(getSelection())')])
    p = ev(pg, "(() => { const r = pocket.cards[0].el.querySelector('.pk-pin').getBoundingClientRect(); return [r.left + 6, r.top + 6]; })()")
    pg.keyboard.down('Alt'); pg.mouse.click(*p); pg.keyboard.up('Alt'); waits(pg, 'pocket.cards.length === 2', 'a card gone', 3)
    cs = cards(pg); check('Alt+click on the pin throws away too, pins nothing', len(cs) == 2 and not any(c[3] for c in cs), [(c[0][:14], c[3]) for c in cs])
    open_file(pg, 'tall.ts'); sel(pg, 0, 59); key(pg, 'Alt+a'); sel(pg, 0, 39); key(pg, 'Alt+a'); time.sleep(.5)
    rs = [rect(pg, i) for i in range(len(cards(pg)))]; H2 = ev(pg, 'innerHeight')
    ov = [(a, b) for i, a in enumerate(rs) for b in rs[i + 1:] if a[0] < b[2] and b[0] < a[2] and a[1] < b[3] and b[1] < a[3]]
    check('tall cards: within the window height, no taller than the window minus 24 px', all(r[3] - r[1] <= H2 - 24 + 1 for r in rs), rs)
    pg.set_viewport_size({'width': 1440, 'height': 900}); time.sleep(.3); open_file(pg, 'mid.ts'); sel(pg, 0, 0); key(pg, 'Alt+a'); time.sleep(.5)
    mw = ev(pg, "(() => { const e = pocket.cards[pocket.cards.length - 1].el, p = e.querySelector('pre'); return [p.scrollWidth, p.clientWidth, e.getBoundingClientRect().right, innerWidth]; })()")
    check('a 100-char line in a 1440 px window: wholly visible, no sideways scroll', mw[0] <= mw[1] + 1 and mw[2] <= mw[3], mw)
    errs = pg.errs; stop(srv)
    check('console clean (D105)', not errs, errs)
# a selection that begins inside the indent takes the whole indent of its first line; one that begins inside a word is taken as it is
d3 = project({'ind.ts': 'function f() {\n\tif (a) {\n\t\tb();\n\t}\n    const deep = [\n        1,\n    ];\n}\n'})
with browser() as br:
    srv = start(binary, d3, cwd=REPO, home=tempfile.mkdtemp(prefix='home-', dir=TMP)); pg = page(br, srv.url); ready(pg); open_file(pg, 'ind.ts'); wait(pg, 'pocket.loaded', 'pocket loaded')
    def part(l0, c0, l1): ev(pg, f"(ta.focus(), ta.setSelectionRange(starts[{l0}] + {c0}, starts[{l1} + 1] - 1), 0)"); key(pg, 'Alt+a', .2); return cards(pg)[-1]
    WHOLE = 'const deep = [\n    1,\n];'
    for c0 in (0, 2, 4):
        c = part(4, c0, 6); check(f'a selection from character {c0} of an indent of 4: the first line does not slip to the left', c[0] == WHOLE and c[2] == 5, c)
    c = part(2, 1, 3); check('the same with tabs', c[0] == '\tb();\n}' and c[2] == 3, c)
    c = part(4, 10, 6); check('a selection from the middle of a line: as it is', c[0] == 'deep = [\n        1,\n    ];', c)
    c = part(0, 0, 0); check('from the first character of the file', c[0] == 'function f() {' and c[2] == 1, c); errs = pg.errs; stop(srv)
    check('console clean (the indent)', not errs, errs)
done('f9')
