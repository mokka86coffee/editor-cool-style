# F1: the revert card. A click on a change mark opens a card (#rv, the twin of the definition card #df) with the changed stretch as it was in
# the last commit and as it is now; Enter or the button puts the old lines back through the editor's history (Cmd/Ctrl+Z brings the new ones
# back), the file on disk stays as it is; Esc closes. Modified, added and removed stretches; two stretches side by side; revert → undo → revert;
# a file not in the last commit; reduced motion; a stretch of 5000 lines; the definition card looks as it did.
#   python3 .claude/tests/f1.py        (F1_SHOTS=<folder>: also two screenshots of the card for the owner)
from beacon_test import *

BASE = [f'const v{i} = {i};' for i in range(1, 13)] + ['console.log(v1);']
J = lambda ls: '\n'.join(ls) + '\n'
WORK = {'mod.js': J(BASE[:4] + ['const x5 = 50;', 'const x6 = 60;'] + BASE[6:]),
        'add.js': J(BASE[:6] + ['const n1 = 1;', 'const n2 = 2;'] + BASE[6:]),
        'del.js': J(BASE[:6] + BASE[8:]),
        'two.js': J(BASE[:3] + ['const y4 = 40;'] + BASE[4:5] + ['const y6 = 60;'] + BASE[6:]),
        'blank.js': J(BASE[:6] + ['', '', ''] + BASE[6:]),
        'big.js': J(BASE[:6] + [f'const b{i} = {i};' for i in range(5000)] + BASE[6:])}
d = project({f: J(BASE) for f in WORK}, git=True)
for f, t in WORK.items(): open(os.path.join(d, f), 'w', encoding='utf-8').write(t)
open(os.path.join(d, 'fresh.js'), 'w', encoding='utf-8').write(J(BASE))
disk = lambda f: open(os.path.join(d, f), encoding='utf-8').read()

CARD = "!$('rv').hidden"
ROWS = "[...$('rvCode').children].map(c => [c.className.replace('q ', '').replace(' cut', ''), c.dataset.n || '', c.textContent.slice(1)])"
def marks_ready(pg, n=1): return waits(pg, f"cur && cur.marks && cur.hunks.length === {n}", 'change marks')
def click_mark(pg, ln, low=False):                                                # a click on the strip of marks at line ln (from 1)
    xy = pg.evaluate("([n, low]) => { const r = document.getElementById('ta').getBoundingClientRect(); return [r.left + 3, r.top + (n - (low ? .2 : .6)) * LH]; }", [ln, low])
    pg.mouse.click(*xy); time.sleep(.35)
def rows(pg): return ev(pg, ROWS)
def f12_at(pg, needle):
    pg.evaluate("n => { const t = document.getElementById('ta'); t.focus(); const i = t.value.lastIndexOf(n) + 1; t.setSelectionRange(i, i); }", needle); key(pg, 'F12', .2)
DFGEO = ("(() => { const e = document.getElementById('df'), r = e.getBoundingClientRect(), q = s => { const x = e.querySelector(s); if (!x) return null; const b = x.getBoundingClientRect(), c = getComputedStyle(x);"
         " return [Math.round(b.left - r.left), Math.round(b.top - r.top), Math.round(b.width), Math.round(b.height), c.backgroundColor, c.borderRadius, c.font]; }; const c = getComputedStyle(e);"
         " return JSON.stringify([Math.round(r.left), Math.round(r.top), Math.round(r.width), Math.round(r.height), c.backgroundColor, c.borderRadius, c.boxShadow, c.padding, q('.pk-bar'), q('#dfX'),"
         " q('.dots i:nth-child(2)'), q('#dfPath'), q('#dfCode'), q('#dfCode .q'), q('.pk-foot'), document.getElementById('dfFoot').textContent]); })()")
# the definition card measured before F1 (the same file, server and window size): the frame must not move by a pixel (78 px to the right since the ruler moved the code)
DF_BEFORE = ('[318,120,300,122,"rgba(11, 15, 22, 0.96)","12px","rgba(0, 0, 0, 0.7) 0px 24px 70px 0px, rgba(0, 0, 0, 0.5) 0px 0px 0px 1px, rgba(255, 255, 255, 0.05) 0px 1px 0px 0px inset","0px 16px 10px 6px",[7,1,276,36,"rgba(0, 0, 0, 0)","0px","16px / 24.8px system-ui, -apple-system, \\"Segoe UI\\", Roboto, sans-serif"],[19,14,11,11,"rgb(255, 95, 87)","50%","13.3333px Arial"],[38,14,11,11,"rgb(254, 188, 46)","50%","italic 16px / 24.8px system-ui, -apple-system, \\"Segoe UI\\", Roboto, sans-serif"],[82,10,151,19,"rgba(0, 0, 0, 0)","0px","10.5px / 10.5px \\"JetBrains Mono\\", \\"SF Mono\\", ui-monospace, Menlo, Consolas, monospace"],[7,37,276,51,"rgba(0, 0, 0, 0)","0px","8.64px / 16px \\"SF Mono\\", ui-monospace, Menlo, monospace"],[7,37,276,16,"rgba(0, 0, 0, 0)","0px","8.64px / 16px \\"SF Mono\\", ui-monospace, Menlo, monospace"],[7,88,276,23,"rgba(0, 0, 0, 0)","0px","500 8px / 12.8px \\"Avenir Next\\", \\"Helvetica Neue\\", system-ui, sans-serif"],"Enter открыть · Esc закрыть"]')
SHOTS = os.environ.get('F1_SHOTS')
def shot(pg, name):                                                              # a screenshot resizes the window once, which closes the cards: held back for the shot
    pg.evaluate("window.__hold = e => e.stopImmediatePropagation(); addEventListener('resize', __hold, true)")
    pg.screenshot(path=os.path.join(SHOTS, name)); check('screenshot ' + name + ': the card is on it', ev(pg, CARD)); pg.evaluate("removeEventListener('resize', __hold, true)")

BIN = build()
with browser() as br:
    srv = start(BIN, d, home=tempfile.mkdtemp(prefix='home-', dir=TMP))
    pg = page(br, srv.url); pg.set_viewport_size({'width': 1280, 'height': 800}); ready(pg)
    if SHOTS: pg.screenshot(path=os.path.join(TMP, 'first.png')); time.sleep(.3)   # the first screenshot of a page takes the focus once

    # a modified stretch: «было» lines 5-6, «сейчас» lines 5-6, two unchanged lines on each side
    # the hand over a mark: the class comes with the mouse on the strip of marks and goes when it leaves; the place is read once per frame, not per event
    open_file(pg, 'mod.js'); marks_ready(pg)
    on = lambda: ev(pg, "$('ta').classList.contains('on-mark')")
    def hover(x, ln):                                                              # the mouse x px from the left edge of the code, in the middle of line ln (from 1)
        pg.mouse.move(*pg.evaluate("([x, n]) => { const r = document.getElementById('ta').getBoundingClientRect(); return [r.left + x, r.top + (n - .5) * LH]; }", [x, ln])); time.sleep(.15)
    seen = []
    for x, ln in ((3, 5), (3, 9), (3, 6), (40, 6), (11, 5), (14, 5), (3, 5), (3, 20)): hover(x, ln); seen.append(on())
    check('hover: the class on a mark only, not beside it, not on an unmarked line, not under the text', seen == [True, False, True, False, True, False, True, False], seen)
    hover(3, 5); was = on(); pg.mouse.move(2, 2); time.sleep(.15)
    check('hover: the class goes when the mouse leaves the code', was and not on(), [was, on()])
    reads = pg.evaluate("""async () => {
      const ta = document.getElementById('ta'), hl = document.getElementById('hl'), P = Element.prototype, was = P.getBoundingClientRect, r = ta.getBoundingClientRect(); let n = 0;
      const frame = () => new Promise(f => requestAnimationFrame(() => setTimeout(f)));
      await frame(); P.getBoundingClientRect = function () { if (this === ta || this === hl) n++; return was.call(this); };
      for (let i = 0; i < 60; i++) { ta.dispatchEvent(new MouseEvent('mousemove', { bubbles: true, clientX: r.left + 3, clientY: r.top + (i % 10 + .5) * LH })); if (i % 10 === 9) await frame(); }
      P.getBoundingClientRect = was; return n; }""")
    print('     geometry reads on 60 mouse moves in 6 frames:', reads)
    check('hover: 60 mouse moves in 6 frames read the place of the code at most 6 times', 0 < reads <= 6, reads)
    click_mark(pg, 5); r = rows(pg)
    check('modified: the card opens with the path, the line and «было в последнем коммите»', ev(pg, CARD) and ev(pg, "$('rvPath').textContent").endswith('mod.js:5 · было в последнем коммите'), ev(pg, "$('rvPath').textContent"))
    check('modified: ctx 3-4, было 5-6, сейчас 5-6, ctx 7-8',
          [x[:2] for x in r] == [['ctx', '3'], ['ctx', '4'], ['old', '5'], ['old', '6'], ['new', '5'], ['new', '6'], ['ctx', '7'], ['ctx', '8']]
          and r[2][2] == 'const v5 = 5;' and r[4][2] == 'const x5 = 50;' and ev(pg, "[...$('rvCode').querySelectorAll('.old i, .new i')].map(i => i.textContent).join('')") == '−−++', r)
    check('the button «откатить» out on the right at the middle of the card, the hint says Enter and Esc', ev(pg, "(() => { const b = $('rvGo').getBoundingClientRect(), w = $('rv').getBoundingClientRect(); return b.right > w.right && Math.abs((b.top + b.bottom - w.top - w.bottom) / 2) <= 3 && /откатить/.test($('rvGo').textContent); })()")
          and ev(pg, "$('rvHint').textContent") == 'Enter откатить · Esc закрыть', ev(pg, "$('rvHint').textContent"))
    cut = ev(pg, "(() => { const c = [...$('rvCode').querySelectorAll('.q.cut')], s = c[0] && getComputedStyle(c[0], '::after'); return [c.length, c[0] && c[0].previousElementSibling.classList.contains('old') && c[0].classList.contains('new'), s && parseFloat(s.height), s && s.animationName]; })()")
    check('modified: one dividing line between «было» and «сейчас», a hair of at most 1px with a running shimmer', cut[:2] == [1, True] and 0 < cut[2] <= 1 and cut[3] == 'rv-cut', cut)
    COLOR = "(s => { const m = s.match(/[\\d.]+/g).map(Number), k = s.startsWith('color(') ? 255 : 1; return [m[0] * k, m[1] * k, m[2] * k, m.length > 3 ? m[3] : 1]; })"
    tones = []
    for th in (0, 1):                                                              # the default theme and «лёд», the blue one
        ev(pg, f"setTheme({th})"); time.sleep(.1); tones.append(ev(pg, "(q => { q.style.transition = 'none'; const c = " + COLOR + "(getComputedStyle(q).color); q.style.transition = ''; return c; })(document.querySelector('#rvCode .q.new'))"))   # read past the colour transition
    ev(pg, "setTheme(0)")
    check('«сейчас» text: in the theme colour, opaque enough and far from the card background in both themes',
          tones[0] != tones[1] and all(t[3] > .5 and abs(t[0] - 11) + abs(t[1] - 15) + abs(t[2] - 22) > 200 for t in tones), tones)
    if SHOTS: shot(pg, 'f1-window.png'); shot(pg, 'f1-line-default.png'); ev(pg, "setTheme(1)"); time.sleep(.7); shot(pg, 'f1-line-blue.png'); ev(pg, "setTheme(0)")
    key(pg, 'Escape')
    check('Esc closes, the keyboard is back in the code, the text is untouched', ev(pg, "$('rv').hidden && document.activeElement === $('ta')") and text(pg) == WORK['mod.js'], ev(pg, "[$('rv').hidden, document.activeElement.id, ta.value.length]"))
    click_mark(pg, 6); key(pg, 'Enter', .1)
    check('revert: the card plays the revert (the new lines go) before it closes', ev(pg, "!$('rv').hidden && $('rv').classList.contains('done')"))
    check('revert: the old lines are back, one undo step, the file is unsaved', text(pg) == J(BASE) and ev(pg, "cur.dirty === true"), text(pg))
    check('revert: the file on disk is not touched', disk('mod.js') == WORK['mod.js'])
    check('revert: the card closes, the mark goes out, the caret stands at the stretch', waits(pg, "$('rv').hidden && cur.hunks.length === 0 && !document.querySelector('#hl .l.mm, #hl .l.ma, #hl s.dl')", 'card closed', 3)
          and ev(pg, "document.activeElement === $('ta') && ta.selectionStart === starts[4]"), ev(pg, "[ta.selectionStart, starts[4], document.activeElement.id]"))
    key(pg, 'Meta+z', .3)
    check('Cmd+Z brings the new lines back in one step, the marks too', text(pg) == WORK['mod.js'] and marks_ready(pg) and waits(pg, lambda _: line_classes(pg, 5)[0].endswith('mm'), 'mark on line 5', 3), [text(pg), line_classes(pg, 5)])
    click_mark(pg, 5); key(pg, 'Enter', .1)
    check('and revert again works', waits(pg, "$('rv').hidden", 'closed', 3) and text(pg) == J(BASE))
    if SHOTS:
        open_file(pg, 'add.js'); marks_ready(pg); click_mark(pg, 7); shot(pg, 'f1-added.png'); key(pg, 'Escape')

    # an added stretch: no «было» block; revert by the button
    open_file(pg, 'add.js'); marks_ready(pg); click_mark(pg, 8); r = rows(pg)
    check('added: no «было», «сейчас» 7-8, ctx 5-6 and 9-10', [x[:2] for x in r] == [['ctx', '5'], ['ctx', '6'], ['new', '7'], ['new', '8'], ['ctx', '9'], ['ctx', '10']], r)
    b = ev(pg, "(() => { const b = $('rvGo').getBoundingClientRect(), w = $('rv').getBoundingClientRect(); return [b.left, b.right, b.top, b.bottom, w.right, innerWidth, innerHeight, $('rv').classList.contains('go-in'), (b.top + b.bottom) / 2 - (w.top + w.bottom) / 2]; })()")
    check('the button stands out of the card on the right, over its edge, at its vertical middle, whole in the window', abs(b[8]) <= 3 and b[1] > b[4] and b[0] < b[4] and b[0] >= 0 and b[1] <= b[5] and b[2] >= 0 and b[3] <= b[6] and not b[7], b)
    pg.click('#rvGo'); time.sleep(.1)
    check('added: the button takes the lines out', text(pg) == J(BASE) and waits(pg, "$('rv').hidden && cur.hunks.length === 0", 'closed', 3), text(pg))

    # three added empty lines: the rows are tinted, the dividing line above the first
    open_file(pg, 'blank.js'); marks_ready(pg); click_mark(pg, 8)
    bl = ev(pg, "[...$('rvCode').querySelectorAll('.q.new')].map(q => [q.textContent.trim(), " + COLOR + "(getComputedStyle(q).backgroundColor)[3], q.classList.contains('cut')])")
    check('added empty lines: each row is tinted, the line stands above the first', len(bl) == 3 and all(x[0] == '+' and x[1] > 0 for x in bl) and [x[2] for x in bl] == [True, False, False], bl)
    key(pg, 'Escape')

    # a removed stretch: marked on the line under it; no «сейчас» block
    open_file(pg, 'del.js'); marks_ready(pg)
    check('removed: the removal has a mark', waits(pg, "!!document.querySelector('#hl s.dl')", 'removal mark', 3))
    click_mark(pg, 7); r = rows(pg)
    check('removed: «было» 7-8, no «сейчас», ctx 5-6 and 7-8 of now', [x[:2] for x in r] == [['ctx', '5'], ['ctx', '6'], ['old', '7'], ['old', '8'], ['ctx', '7'], ['ctx', '8']] and r[2][2] == 'const v7 = 7;', r)
    key(pg, 'Enter', .1)
    check('removed: Enter puts the lines back', text(pg) == J(BASE) and waits(pg, "$('rv').hidden", 'closed', 3), text(pg))

    # two stretches with one unchanged line between them
    open_file(pg, 'two.js'); marks_ready(pg, 2); click_mark(pg, 4); r = rows(pg)
    check('two stretches: the card shows only the clicked one', [x[0] for x in r].count('new') == 1 and [x[:2] for x in r if x[0] != 'ctx'] == [['old', '4'], ['new', '4']], r)
    key(pg, 'Enter', .1); waits(pg, "$('rv').hidden", 'closed', 3)
    check('two stretches: reverting one leaves the other, text and mark', 'const v4 = 4;' in text(pg) and 'const y6 = 60;' in text(pg) and ev(pg, "cur.hunks.length === 1 && cur.hunks[0].b === 5")
          and line_classes(pg, 6)[0].endswith('mm') and not line_classes(pg, 4)[0].endswith('mm'), [text(pg), line_classes(pg, 4), line_classes(pg, 6)])

    # a file not in the last commit: no marks, a click at the edge opens nothing
    open_file(pg, 'fresh.js'); time.sleep(.8)
    check('a file not in the commit: no marks', ev(pg, "cur.head === null && !cur.marks && !document.querySelector('#hl .l.mm, #hl .l.ma, #hl s.dl')"), ev(pg, "[cur.head, !!cur.marks]"))
    click_mark(pg, 3)
    check('a file not in the commit: no card', ev(pg, "$('rv').hidden"))

    # the card and the definition card: opening one closes the other
    open_file(pg, 'mod.js'); key(pg, 'Meta+z', .3); marks_ready(pg)
    f12_at(pg, 'v1);'); wait(pg, "!$('df').hidden", 'def card')
    click_mark(pg, 5)
    check('the definition card open: a click on a mark closes it and opens the revert card', ev(pg, "$('df').hidden && !$('rv').hidden"))
    key(pg, 'F12', .2); waits(pg, "!$('df').hidden", 'def card', 4)
    check('the revert card open: F12 opens the definition card and closes the revert one', ev(pg, "!$('df').hidden && $('rv').hidden"), ev(pg, "[$('df').hidden, $('rv').hidden]"))
    key(pg, 'Escape')

    # reduced motion: no animation, the card closes at once
    pg.emulate_media(reduced_motion='reduce')
    click_mark(pg, 5)
    still = ev(pg, "getComputedStyle(document.querySelector('#rvGo .ar')).animationName === 'none' && getComputedStyle(document.querySelector('#rvCode .q.cut'), '::after').animationName === 'none' && getComputedStyle(document.querySelector('#rvCode .q.new')).transitionDuration.split(', ').every(x => x === '0s')")
    key(pg, 'Enter', 0)
    check('reduced motion: the card closes at once, no «done» class, no transition, the button stands still', ev(pg, "$('rv').hidden && !$('rv').classList.contains('done')") and text(pg) == J(BASE)
          and still,
          ev(pg, "[$('rv').hidden, $('rv').className, getComputedStyle(document.querySelector('#rvGo .ar')).animationName]"))
    pg.emulate_media(reduced_motion='no-preference')

    # the committed text replaced while the card is open: the card closes, the buffer stays as it was
    open_file(pg, 'mod.js'); marks_ready(pg); before = text(pg); click_mark(pg, 5)
    ev(pg, "cur.head = 'other\\ntext\\n'")
    ev(pg, "rvGo()"); time.sleep(.1)   # the revert itself, as Enter on the open card calls it
    check('the committed text replaced under the open card: the revert changes nothing and the card is closed', text(pg) == before and ev(pg, "$('rv').hidden"), (text(pg)[:200], ev(pg, "$('rv').hidden")))

    # a stretch of 5000 added lines: drawn up to a cap with a «… ещё N строк» row, the revert takes them all
    open_file(pg, 'big.js'); marks_ready(pg)
    t0 = time.time(); click_mark(pg, 9); dt = time.time() - t0; r = rows(pg)
    check('5000 lines: the card opens quickly, at most 300 drawn and «… ещё 4700 строк»', ev(pg, CARD) and dt < 2 and len(r) <= 310 and any('ещё 4700 строк' in x[2] for x in r), (dt, len(r), r[-3:]))
    check('5000 lines: the body scrolls inside the card', ev(pg, "$('rvCode').scrollHeight > $('rvCode').clientHeight + 50") and '↑ ↓ листать' in ev(pg, "$('rvHint').textContent"))
    key(pg, 'Enter', .1)
    check('5000 lines: the revert takes them all out', text(pg) == J(BASE) and waits(pg, "$('rv').hidden", 'closed', 3))
    check('the files on disk are untouched by every revert', all(disk(f) == t for f, t in WORK.items()))
    check('no page errors', not pg.errs, pg.errs)
    pg.context.close(); stop(srv)

    # the definition card keeps its frame, place and look; its code is in the editor's font and size (the same file, a fresh page, the default window size)
    srv = start(BIN, project({'plain.js': 'function plain() {\n  return 1;\n}\n\n\nplain();\n'}), home=tempfile.mkdtemp(prefix='home-', dir=TMP))
    pg = page(br, srv.url); ready(pg); open_file(pg, 'plain.js'); f12_at(pg, 'lain();')
    wait(pg, "!$('df').hidden && /function plain/.test($('dfCode').textContent)", 'def card'); time.sleep(.3)
    g = pg.evaluate(DFGEO)
    check('the definition card: the same frame, place and look as before', g == DF_BEFORE, g)
    check('no page errors (definition card)', not pg.errs, pg.errs)
    pg.context.close(); stop(srv)
done('f1')
