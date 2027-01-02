# The search in the file in «камин» (js/kamin/find.js): the field at the rim of the big disc, the pale code with the words found, the strokes, the thread, the scale and the plate. What is found and the keys are of peek.js.
#   python3 .claude/tests/kamin_find.py       KMFIND_SHOTS=<folder>: findx-light.png, findx-dark.png (the word found after Russian ones, 1440×900)
from beacon_test import *
import math
L, D = 'светлая камин', 'тёмная камин'
ON = lambda n: f"setTheme(THEMES.findIndex(t => t[0] === '{n}'))"
NOTE = ''.join(f"// block {i}\nconst part{i} = (x: number) => {{\n" + f"  x += {i};\n" * 18 + "  return x;\n};\n" for i in range(3)) + "const title = note.title;\nfunction Title(a) {\n  return title + a;\n}\n" + ''.join(f"const tail{i} = {i};\n" for i in range(90)) + "export { title };\n"
OTHER = "const a = 1;\n" * 5 + "const title = a;\n" + "// end\n" * 60
BIG = ''.join(f'function pale{i}(x) {{\n' + '  x += call(x, "s", 12); // a line\n' * 22 + '  return x;\n}\n' for i in range(200))
COUNT = "window.__raf = 0; { const f = window.requestAnimationFrame; window.requestAnimationFrame = c => { __raf++; return f.call(window, c); }; }"
BOX = "s => { const r = document.querySelector(s).getBoundingClientRect(); return [r.x + r.width / 2, r.y + r.height / 2]; }"
HIT = "([x, y]) => { const e = document.elementFromPoint(x, y), b = e && e.closest('button'); return b ? b.dataset.k || b.id : e && e.tagName + ' ' + e.id; }"
WINGS = "() => [...document.querySelectorAll('#kmFly .kw, #kmFly .kb')].filter(b => { const r = b.getBoundingClientRect(), e = document.elementFromPoint(r.x + r.width / 2, r.y + r.height / 2); return !e || e.closest('button') !== b; }).map(b => b.dataset.k)"

RU = "/**\n * Признак зависимости не выбран. Заготовка есть: цепочки в IQueueMeta (queueName, chainStep, exclude,\n */\n" + "const each = 1;\n" * 60
RU_AT = r"""(() => { const row = hlRows[rowOf(1) - hlTop].el, l = lineText(1, ta.value), base = edIn.getBoundingClientRect().left;
  const at = c => { const w = document.createTreeWalker(row, 4); let n, k = 0; while ((n = w.nextNode())) { if (k + n.length > c) { const r = document.createRange(); r.setStart(n, c - k); r.setEnd(n, c - k + 1); return r.getBoundingClientRect().left - base; } k += n.length; } };
  const hs = [...l.matchAll(/h/gi)].map(m => m.index), d = document.createElement('div'); d.innerHTML = spotPaint(l, [{ line: 2, col: hs[0] + 1, endCol: hs[0] + 2, sev: 'error' }]);
  return [[...document.querySelectorAll('#kmMarks i')].filter(e => Math.floor(parseFloat(e.style.top) / LH) === rowOf(1)).map(e => parseFloat(e.style.left) + 3), hs.map(at), 16 + parseFloat(d.firstChild.style.left)]; })()"""
SHOTS = os.environ.get('KMFIND_SHOTS')

with browser() as br:
    srv = start(build(), project({'note.ts': NOTE, 'other.ts': OTHER, 'big.ts': BIG, 'ru.ts': RU}), home=tempfile.mkdtemp(prefix='home-', dir=TMP)); pg = page(br, srv.url, COUNT + "localStorage.setItem('beacon-sidepin', '0');"); ready(pg); pg.set_viewport_size({'width': 1440, 'height': 900})
    if not ev(pg, "$('pal').hidden"): key(pg, 'Escape')
    ev(pg, 'tm.on && termToggle(false)'); open_file(pg, 'note.ts')
    still_ = lambda: waits(pg, '!drawQ && !kmGl.raf && !kmFsTh.raf && !ru.raf', 'it stands')
    def caret(i): ev(pg, f"(ta.focus(), ta.setSelectionRange({i}, {i}), draw())")
    def find(q=None):
        pg.keyboard.press('Meta+f')
        if q is not None: pg.keyboard.press('Meta+a'); pg.keyboard.type(q)
        still_()
    count = lambda: ev(pg, "$('pkCount').textContent")
    def shut(): return ev(pg, "pk.view === '' && !document.documentElement.classList.contains('km-find') && !kmMarks.children.length && !edIn.classList.contains('km-dim') && getComputedStyle(hl).maskImage === 'none' && !document.querySelector('#kmFind .th[d]')")

    # an old theme: as it was
    ev(pg, 'setTheme(0)'); caret(0); pg.keyboard.press('Meta+f'); check('an old theme: the window, no field at a rim', ev(pg, "!$('peek').hidden && pk.view === '' && RG.on && $('peek').contains($('pkIn')) && getComputedStyle($('kmFind')).display === 'none'")); key(pg, 'Escape')
    ev(pg, "(ta.focus(), ta.setSelectionRange(starts[66] + 6, starts[66] + 11))"); pg.keyboard.press('Meta+f'); check('  a word selected: over the code', ev(pg, "pk.view === 'over' && $('pkOver').contains($('pkIn'))")); key(pg, 'Escape')

    T0 = NOTE.index('title'); pl5 = [m.start() for m in re.finditer('title', NOTE, re.I)]
    for n in (L, D):
        ev(pg, ON(n)); pg.mouse.move(1300, 860); ev(pg, "($('pkIn').value = '', kmFsText())"); caret(0); ev(pg, 'edBody.scrollTop = 0'); still_(); waits(pg, "!document.documentElement.classList.contains('side-open') && getComputedStyle($('kmFind')).opacity === '1'", 'the field')
        cx, cy, R = ev(pg, 'kmRim()'); t = math.asin((cy - 76) / R); P = lambda k: (cx - math.cos(t) * k, cy - math.sin(t) * k); w = min(260, cx - math.sqrt(R * R - (76 - cy) ** 2) - 50 - 200)
        f = ev(pg, "(() => { const s = getComputedStyle($('kmFsF')), m = new DOMMatrix(s.transform); return [parseFloat(s.left) + parseFloat(s.width), parseFloat(s.top) + 19, parseFloat(s.width), Math.atan2(m.b, m.a), $('kmFsB').textContent, getComputedStyle($('kmFind')).filter, getComputedStyle($('kmFsB')).color]; })()")
        check(f'«{n}»: at rest «найти», its end 54 px outside the rim, along the radius', abs(f[0] - P(R + 54)[0]) < .1 and abs(f[1] - 76) < .1 and abs(f[2] - w) < .1 and abs(f[3] - t) < .001 and f[4].startswith('найти') and f[5] == 'none', f)
        o = pg.evaluate(BOX, '#kmFind .o0'); check('the shut lens at R + 16', math.dist(o, P(R + 16)) < .6, [o, P(R + 16)])
        hit = [pg.evaluate(HIT, pg.evaluate(BOX, '#kmFsB')), pg.evaluate(HIT, list(P(R + 16)))]; check('the field and the lens take the mouse', hit[0] == 'kmFsB' and hit[1].startswith('circle'), hit)
        # a click on the word opens it; an empty query leaves the code as it is
        caret(NOTE.index('\n') + 1 + NOTE[NOTE.index('\n') + 1:].index(' =>') ); ev(pg, "($('pkIn').value = '', kmFsText())"); pg.mouse.click(*pg.evaluate(BOX, '#kmFsB')); pg.mouse.move(1300, 860); still_()
        check('a click opens it, the focus in the field, the butterfly stands', ev(pg, "pk.view === 'km' && document.activeElement === $('pkIn') && $('peek').hidden && !document.documentElement.classList.contains('km-cor')"))
        pg.keyboard.press('Meta+a'); pg.keyboard.press('Backspace'); still_(); check('empty: the code as it was, no counter', ev(pg, "pk.view === 'km' && !edIn.classList.contains('km-dim') && $('pkCount').textContent === ''"))
        key(pg, 'Escape'); check('Esc: shut, the focus in the code', shut() and ev(pg, "document.activeElement === ta"))
        # the word at the caret
        caret(T0 + 2); ev(pg, 'edBody.scrollTop = 800'); find(); check('Cmd+F takes the word at the caret', ev(pg, "$('pkIn').value") == 'title' and count() == '1 из 5', count())
        check('  the open lens, the grey one away', waits(pg, "getComputedStyle(document.querySelector('#kmFind .o1')).opacity === '1' && getComputedStyle(document.querySelector('#kmFind .o0')).opacity === '0'", 'the lens'))
        q = ev(pg, "(() => { const s = getComputedStyle($('pkIn')), b = getComputedStyle(document.querySelector('#pkHow [data-how=aa]')), f = (e, p) => getComputedStyle(e, p).content; return [s.fontSize, s.fontWeight, s.textAlign, s.color, b.fontSize, ...[...document.querySelectorAll('#pkHow button')].map(e => f(e, '::before'))]; })()")
        check('19 px, 300, to the rim; «Aa» «[ab]» «.*» 13 px', q == ['19px', '300', 'right', 'rgb(29, 32, 34)' if n == L else 'rgb(228, 230, 232)', '13px', '"Aa"', '"[ab]"', '".*"'], q)
        m = ev(pg, "(() => { const c = hl.getBoundingClientRect(); return [...kmMarks.children].map(e => { const r = e.getBoundingClientRect(); return [r.x - c.x - 16, r.y + 5 - c.y + hlTop * LH, r.width, e.className, getComputedStyle(e).opacity]; }); })()"); ch, lh = ev(pg, 'CHW'), ev(pg, 'LH')
        want = [(NOTE[:p].count('\n'), p - NOTE.rfind('\n', 0, p) - 1) for p in pl5]; want = [x for x in want if ev(pg, f'hlTop <= {x[0]} && {x[0]} < hlTop + hlRows.length')]
        check('a stroke under each word on the screen: 3 px beyond it, 9.5 under the middle', len(m) == len(want) and all(abs(a[0] - (c * ch - 3)) < .3 and abs(a[1] - ((i + .5) * lh + 9.5)) < .3 and abs(a[2] - (5 * ch + 6)) < .3 for a, (i, c) in zip(m, want)), [m, want])
        check('  the chosen one in full strength, the others .75', [x[3:] for x in m] == [['on', '1']] + [['', '0.75']] * (len(m) - 1), m)
        check('the code at .27, a window for each word', ev(pg, "[kmDm.was['--kdw'], kmDm.was['--kdx'].split('no-repeat').length - 1, getComputedStyle(hl).maskImage !== 'none']") == ['0.27', len(want), True])
        th = ev(pg, "document.querySelector('#kmFind .th').getAttribute('d').match(/-?[\\d.]+/g).map(Number)"); c0 = ev(pg, "(() => { const r = hl.getBoundingClientRect(); return [r.x + 16, r.y - hlTop * LH]; })()"); i, c = want[0]
        check('the thread: from R − 24 to 2 px before the stroke of the word', math.dist(th[:2], P(R - 24)) < .2 and abs(th[6] - (c0[0] + c * ch - 2)) < .6 and abs(th[7] - (c0[1] + (i + .5) * lh + 9.5)) < .3, [th, c0])
        check('the scale and the plate stand at its line, a ray with a bead for each of its lines', ev(pg, f"ru.seen[2] === rowOf({i}) && kmFsLines(pk.hits).size === 4 && $('kmMap').querySelector('b').textContent === '{i + 1}' && kmBeads.querySelectorAll('.m4').length === new Set([...kmFsLines(pk.hits)].map(l => Math.floor(l / pl.q))).size"))
        # by places, round
        mk = ev(pg, '(window.__m = [...kmMarks.children], pl.builds)'); w0 = ev(pg, 'kmDm.writes'); pg.keyboard.press('Enter'); still_(); check('Enter: the next place, of the same line', count() == '2 из 5' and ev(pg, 'pk.sel === 0 && pk.k === 1'), count())
        check('  two classes: no stroke made anew, the mask stands', ev(pg, "__m.every((e, i) => e === kmMarks.children[i]) && __m.findIndex(e => e.className === 'on') === 1") and ev(pg, 'kmDm.writes') == w0)
        for _ in range(3): pg.keyboard.press('Enter')
        still_(); v = ev(pg, "[edBody.scrollTop, edBody.scrollHeight - edBody.clientHeight, edPad + (rowOf(pk.hits[pk.sel].line - 1) + .5) * LH - edBody.clientHeight * .46]"); check('the last one is off the screen: brought to 46 %', count() == '5 из 5' and abs(v[0] - min(v[1], v[2])) < 1.5, v)
        pg.keyboard.press('Enter'); still_(); check('round', count() == '1 из 5'); pg.keyboard.press('Shift+Enter'); still_(); check('Shift+Enter: back, round', count() == '5 из 5'); pg.keyboard.press('ArrowUp'); still_(); check('the arrow up too', count() == '4 из 5')
        key(pg, 'Escape'); check('Esc: the caret on the place, all is taken off', shut() and ev(pg, "[document.activeElement === ta, ta.selectionStart, ta.selectionEnd]") == [True, pl5[3], pl5[3] + 5], ev(pg, '[ta.selectionStart, ta.selectionEnd]')); check('  the query stays, pale', ev(pg, "$('kmFsB').textContent") == 'title')
        # the switches, nothing found, a wrong pattern
        caret(0); find('title'); pg.mouse.click(*pg.evaluate(BOX, '#pkHow [data-how=aa]')); still_(); check('«Aa»: 4 places, the focus stays', count().endswith('из 4') and ev(pg, "document.activeElement === $('pkIn')"), count()); pg.mouse.click(*pg.evaluate(BOX, '#pkHow [data-how=aa]')); pg.mouse.move(1300, 860)
        pg.mouse.click(*pg.evaluate(BOX, '#pkCount')); still_(); check('a click on the counter: the next one', count() == '2 из 5', count())
        find('zzzq'); check('nothing found: «нет», the code at .5', count() == 'нет' and ev(pg, "kmDm.was['--kdw'] === '0.5' && !kmMarks.children.length && !document.querySelector('#kmFind .th[d]')"))
        pg.mouse.click(*pg.evaluate(BOX, '#pkHow [data-how=re]')); find('(a'); check('a wrong pattern: «не читается»', count() == 'не читается', count()); pg.mouse.click(*pg.evaluate(BOX, '#pkHow [data-how=re]')); pg.mouse.move(1300, 860)
        # another file, an edit
        find('title'); ev(pg, "show(docs.get('note.ts'))"); pg.evaluate("openFile('other.ts')"); waits(pg, "cur.path === 'other.ts'", 'the file'); still_(); check('another file: the search goes on there, the code is not moved, the focus stays', count() == '1 из 1' and ev(pg, "pk.view === 'km' && document.activeElement === $('pkIn') && edBody.scrollTop === 0 && kmMarks.children.length === 1"), count())
        ev(pg, "show(docs.get('note.ts'))"); still_(); check('and back', count().endswith('из 5'))
        # the plate: the disc is not painted again, the rays only for another answer
        ev(pg, '(window.__b = [pl.builds, 0], window.__mr = kmMapRays, kmMapRays = a => { __b[1]++; __mr(a); }, 0)'); find('titl'); ev(pg, '__b[1] = 0'); d0 = ev(pg, '(window.__d = 0, window.__dr = drawAfter.push(() => { __d++; }), 0)'); pg.keyboard.type('e'); still_(); v = ev(pg, '[pl.builds - __b[0], __b[1], __d]'); ev(pg, '(drawAfter.pop(), kmMapRays = __mr, 0)')
        check('a letter: one draw, the rays once, the disc of the plate never', v[:2] == [0, 1] and v[2] <= 2, v)
        # the butterfly and the buttons answer; rest
        check('the wings and the buttons are not covered', pg.evaluate(WINGS) == [], pg.evaluate(WINGS))
        still_(); pg.wait_for_timeout(600); a = ev(pg, '__raf'); pg.wait_for_timeout(2000); b = ev(pg, '__raf')
        if a != b: pg.wait_for_timeout(2000); a = ev(pg, '__raf'); pg.wait_for_timeout(2000); b = ev(pg, '__raf')
        check('open and at rest: no frame', a == b, [a, b])
        # what shuts it
        r = ev(pg, "(() => { const r = edBody.getBoundingClientRect(); return [r.x + 200, r.y + 400]; })()"); pg.mouse.click(*r); still_(); check('a click in the code: shut, the caret there', shut() and ev(pg, "document.activeElement === ta && ta.selectionStart === ta.selectionEnd"))
        find(''); pg.keyboard.press('Backspace'); ev(pg, 'ta.focus()'); check('the empty field is left: shut', shut())
        caret(T0); find('title'); pg.mouse.click(*pg.evaluate(BOX, '#kmFly [data-k=files]')); pg.mouse.move(1300, 860); check('the tree of files: the search is shut, the field away', waits(pg, 'oc.on', 'the tree') and shut() and waits(pg, "getComputedStyle($('kmFind')).visibility === 'hidden'", 'the field')); key(pg, 'Escape'); waits(pg, '!oc.on', 'the tree')
        pg.keyboard.press('Alt+s'); waits(pg, 'RP.shown', 'the dial'); find('title'); check('over the functions: they step aside, the field is there', waits(pg, "!RP.shown && RAIL.mm && getComputedStyle($('kmFind')).visibility === 'visible'", 'aside') and ev(pg, "document.activeElement === $('pkIn')") and count().endswith('из 5'))
        key(pg, 'Escape'); check('  and come back with their pale code', waits(pg, "RP.shown && edIn.classList.contains('km-dim')", 'the dial') and ev(pg, 'kmDm.find === null')); find('title'); pg.keyboard.press('Alt+s'); check('  asked for from the search: it is shut, they are there', waits(pg, "RP.shown && pk.view === ''", 'the dial')); ev(pg, 'railTreeToggle()'); waits(pg, '!RP.shown', 'no dial')
        caret(T0); find('title'); pg.mouse.click(*pg.evaluate(BOX, '#kmFly [data-k=find]')); check('the wing of the search: across the project, in its window', waits(pg, "!$('peek').hidden && pk.view === '' && pk.scope === 'proj' && $('peek').contains($('pkIn')) && $('peek').contains($('pkCount'))", 'the window')); key(pg, 'Escape'); waits(pg, "$('peek').hidden", 'shut'); pg.mouse.move(1300, 860)
        caret(T0); ev(pg, "peekOpen('proj', true)"); check('«где используется»: the window', ev(pg, "!$('peek').hidden && pk.def && pk.view === ''")); key(pg, 'Escape')
        ev(pg, 'void (dgOn && dgOff())'); caret(0)

    # where the old look stays
    was = ev(pg, 'edHi'); find('title'); ev(pg, 'setEdH(EDH.length)'); still_(); check('the code over the whole window: the search is shut', shut() and ev(pg, "getComputedStyle($('kmFind')).display === 'none'")); caret(0); pg.keyboard.press('Meta+f'); check('  and opens in its window', ev(pg, "!$('peek').hidden && pk.view === '' && $('peek').contains($('pkIn')) && RG.on")); key(pg, 'Escape'); ev(pg, f'setEdH({was})'); still_()
    find('title'); pg.set_viewport_size({'width': 840, 'height': 900}); check('a window of 840: shut', waits(pg, "narrow && pk.view === ''", 'narrow')); ev(pg, "$('pal').hidden || palette(false)"); caret(0); pg.keyboard.press('Meta+f'); check('  and the window', ev(pg, "!$('peek').hidden && pk.view === ''")); key(pg, 'Escape')
    for W_, H_ in ((1100, 700), (1920, 1080), (1440, 900)):
        pg.set_viewport_size({'width': W_, 'height': H_}); waits(pg, f'W === {W_} && H === {H_} && !narrow', 'the size'); still_(); w = ev(pg, "parseFloat($('kmFsF').style.width)"); check(f'{W_}: the field is {w:.0f} wide, its end at the rim', 92 <= w <= 260 and abs(ev(pg, "parseFloat($('kmFsF').style.left) + parseFloat($('kmFsF').style.width) - kmRimP(kmRimT(Math.max(60, Math.min(76, H * .085))), kmRim()[2] + 54)[0]")) < .1)

    # out to an old theme with the search open
    caret(T0); find('title'); ev(pg, 'setTheme(0)'); still_(); check('an old theme with the search open: shut', waits(pg, "pk.view === '' && !edIn.classList.contains('km-dim') && !kmMarks.children.length", 'shut')); caret(0); pg.keyboard.press('Meta+f'); check('  its window has the field again', ev(pg, "!$('peek').hidden && $('peek').contains($('pkIn')) && $('peek').contains($('pkHow')) && !$('pkIn').placeholder")); key(pg, 'Escape')

    # a big file: 200 places, each block of the screen anew, inside a block nothing is written
    ev(pg, ON(D)); open_file(pg, 'big.ts'); caret(0); find('return'); check('a big file: 200 places', count() == '1 из 200', count()); ev(pg, '(edBody.scrollTop = 3000 - 3000 % (16 * LH) + 112, draw())'); w0 = ev(pg, 'kmDm.writes'); ev(pg, '(edBody.scrollTop += 20, draw())'); check('a scroll inside a block: the mask stands', ev(pg, 'kmDm.writes') == w0)
    find('x'); check('more than 90 words on the screen: 90 bright', ev(pg, "KF.shown.length <= 90 || kmDm.was['--kdx'].split('no-repeat').length - 1 === 90")); key(pg, 'Escape')
    check('no errors on the page', not pg.errs, pg.errs[:3]); pg.close()
    # D519: after Russian words in the line the stroke stands on the letter found, and so does the underline of an error
    def fresh(theme, size):   # loaded in this theme and size, as in the morning
        pg = page(br, srv.url, "localStorage.setItem('beacon-sidepin', '0');", keep=True); ready(pg); wait(pg, 'pf.loaded', 'the settings', 20); time.sleep(.5); pg.reload(); ready(pg)   # the page may load itself again once, with the settings of the file
        pg.set_viewport_size({'width': 1440, 'height': 900}); ev(pg, ON(theme)); ev(pg, f'setSize({size})'); waits(pg, '!pf.dirty.size', 'saved', 5); time.sleep(.5); pg.reload(); ready(pg)
        if not ev(pg, "$('pal').hidden"): key(pg, 'Escape')
        ev(pg, 'tm.on && termToggle(false)'); open_file(pg, 'ru.ts'); time.sleep(.6); return pg
    def on_letter(pg, what, theme):
        if not ev(pg, 'kmFs()'): key(pg, 'Meta+f')
        pg.keyboard.press('Meta+a'); pg.keyboard.type('h'); waits(pg, "kmMarks.children.length > 0", 'the strokes', 15); time.sleep(.3); m, r, s = ev(pg, RU_AT)   # after the scene of an old theme the first frames come late here
        check(f'{what}: the strokes on the letters', ev(pg, 'THEMES[themeI][0]') == theme and len(m) == len(r) > 0 and all(abs(a - b) <= 1 for a, b in zip(m, r)), [ev(pg, 'THEMES[themeI][0]'), m, r]); check(f'{what}: the underline of an error too', abs(s - r[0]) <= 1, [s, r]); key(pg, 'Escape')
    for n in (L, D):
        for z in (1, 0, 2):
            pg = fresh(n, z); on_letter(pg, f'{n}, size {z}, Russian words before', n)
            if SHOTS and z == 1: key(pg, 'Meta+f'); pg.keyboard.type('h'); time.sleep(1.5); pg.screenshot(path=f"{SHOTS}/findx-{'light' if n == L else 'dark'}.png", timeout=30000); key(pg, 'Escape')
            check('no errors', not pg.errs, pg.errs[:3]); pg.close()
    pg = fresh('планета', 1)
    for n in (L, D): ev(pg, ON(n)); time.sleep(1.2); on_letter(pg, f'from an old theme into {n}', n); ev(pg, ON('планета')); time.sleep(.8)
    pg.close(); stop(srv)
done('kamin_find')
