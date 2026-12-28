# The search in a file «over the code» (the owner's mockup, D496: fixtures/find-mock.html, variant 5): a word is selected, Cmd+F, and the editor stays: the
# block stands at the top of the code, the lines without the word are dim, the word is ringed, a scale is on the right, the path at the bottom right. Esc leaves
# the code where it stands, the caret on the chosen place. The numbers are the mockup's. Nothing works while it is only open.
#   python3 .claude/tests/find_over.py
from beacon_test import *

MOCK = open(os.path.join(REPO, '.claude/tests/fixtures/find-mock.html'), encoding='utf-8').read()
DRAFT = re.search(r"useDraft\.ts', t: `(.*?)` \}", MOCK, re.S).group(1)
LONG = ''.join(f'const row{i} = needle(needle, {i});\n' if i % 50 == 0 else f'const row{i} = {i};\n' for i in range(1, 5001))
FOLDED = 'const needle = 1;\nfunction f() {\n' + ''.join(f'  const a{i} = {i};\n' for i in range(20)) + '  return needle;\n}\n' + 'let z;\n' * 30
FILES = {'web/editor/hooks/useDraft.ts': DRAFT, 'long.ts': LONG, 'folded.ts': FOLDED, 'other.ts': 'let isDraftOpen;\n' * 3}
TIMERS = """(() => { window.__n = 0; const S = setInterval, T = setTimeout, R = requestAnimationFrame; window.__on = false;
  setInterval = (f, ...a) => S(() => { if (__on && String(f).match(/\\bov[A-Z]|\\bpk\\b|peek/)) __n++; f(); }, ...a); setTimeout = (f, ...a) => T(() => { if (__on && String(f).match(/\\bov[A-Z]|\\bpk\\b|peek/)) __n++; typeof f === 'function' && f(); }, ...a); })();"""
FRAMES = "new Promise(r => requestAnimationFrame(() => requestAnimationFrame(() => requestAnimationFrame(() => r(1)))))"
def sel(pg, word, nth=0):                                                     # the nth place of the word selected, the line in view
    ev(pg, f"(() => {{ let p = -1; for (let k = 0; k <= {nth}; k++) p = ta.value.indexOf('{word}', p + 1); ta.focus({{ preventScroll: true }}); ta.setSelectionRange(p, p + {len(word)}); reveal(); draw(); }})()"); ev(pg, FRAMES)
def over(pg, word, nth=0): sel(pg, word, nth); key(pg, 'Meta+f', .05); ev(pg, FRAMES)
def box(pg, q): return ev(pg, f"(() => {{ const p = $('ed').getBoundingClientRect(), b = document.querySelector('{q}').getBoundingClientRect(); return [b.left - p.left, b.top - p.top, b.width, b.height]; }})()")
def near(a, b, d=.6): return len(a) == len(b) and all(abs(x - y) <= d for x, y in zip(a, b))
def at(pg): return ev(pg, "[caret()[0] + 1, ta.value.slice(ta.selectionStart, ta.selectionEnd), pkOn(), document.activeElement.id]")
LINE = "(n => { const e = [...document.querySelectorAll('#hl .l')][rowOf(n - 1) - hlTop].getBoundingClientRect(); return e.top - edBody.getBoundingClientRect().top; })"
ON = "[!$('pkOver').hidden, $('peek').hidden, pkOn()]"

BIN = build(REPO)
with browser() as br:
    srv = start(BIN, project(FILES)); pg = page(br, srv.url, TIMERS); ready(pg); open_file(pg, 'useDraft.ts'); ev(pg, 'setEdH(1)'); time.sleep(.5)
    sel(pg, 'isDraftOpen', 0); was = ev(pg, LINE + '(caret()[0] + 1)'); key(pg, 'Meta+f', .05); ev(pg, FRAMES)
    if not check('a word is selected: over the code, no window', ev(pg, "$('pkOver') && " + ON) == [True, True, True]): stop(srv); done('find_over')
    check('the word is the query, the field has the focus', ev(pg, "[$('pkIn').value, document.activeElement.id]") == ['isDraftOpen', 'pkIn'])
    ev(pg, "pk.how.ab || peekHow('ab')"); ev(pg, FRAMES); check('the count is by lines, the line of the selection is chosen', ev(pg, "$('pkCount').textContent") == '1 из 10')
    # the block, by the mockup
    b = box(pg, '#pkOver .pk-top'); check('the block: 66 left of the code, 22 from the top, 52 high', near([b[0], b[1], b[3]], [-50, 22, 52]) and near([b[2]], [min(940, box(pg, '#ed')[2] + 4)], 1), b)
    check('the caption, the switches and the counter are in it', ev(pg, "['pkScope', 'pkIn', 'pkHow', 'pkCount'].every(i => $(i).closest('#pkOver .pk-top'))") and ev(pg, "$('pkScope').textContent") == 'в файле')
    check('the field starts 136 from the left, the line under it too', near(box(pg, '#pkIn')[:1], [86]), box(pg, '#pkIn'))
    check('the word is seen whole in the field', ev(pg, "$('pkIn').scrollWidth <= $('pkIn').clientWidth"), box(pg, '#pkIn'))
    FS = "[getComputedStyle($('pkIn')).fontSize, getComputedStyle(document.documentElement).getPropertyValue('--find-fs-over').trim()]"
    check('the size of the query is --find-fs-over', ev(pg, FS) == ['20px', '20px'], ev(pg, FS)); ev(pg, "document.documentElement.style.setProperty('--find-fs-over', '23px')")
    check('the variable changed: the field follows', ev(pg, FS)[0] == '23px'); ev(pg, "document.documentElement.style.removeProperty('--find-fs-over')")
    ed = [0, 0] + box(pg, '#ed')[2:]; p = box(pg, '#pkPath'); check('the path: 110 from the right, 70 from the bottom', near([p[0] + p[2], p[1] + p[3]], [ed[0] + ed[2] - 110, ed[3] - 70], 1), (p, ed))
    check('its folder and its name', ev(pg, "[$('pkPath').textContent.replace('\\u200e', ''), $('pkPath').querySelector('b').textContent]") == ['web/editor/hooks/useDraft.ts', 'useDraft.ts'])
    # the code
    for _ in range(3): key(pg, 'ArrowDown', .02)
    ev(pg, FRAMES); time.sleep(.4); check('the fourth is line 21', ev(pg, "[pk.hits[pk.sel].line, $('pkCount').textContent]") == [21, '4 из 10'])
    B = ev(pg, 'edBody.clientHeight'); first = ev(pg, LINE + '(1)') if ev(pg, 'hlTop') == 0 else None
    want = min(110 + 20 * ev(pg, 'LH'), round(B * .46)); check('the chosen line at 46%, the first one not lower than 110', near([ev(pg, LINE + '(21)')], [want], 1.5), (ev(pg, LINE + '(21)'), want))
    check('only the lines with the word are bright', ev(pg, "(() => { const s = new Set(pk.hits.map(h => h.line - 1)); return [...document.querySelectorAll('#hl .l')].every((e, k) => getComputedStyle(e).opacity === (s.has(lineOf(hlTop + k)) ? '1' : '0.26')); })()"))
    n = ev(pg, "(() => { let n = 0; const s = new Map(pk.hits.map(h => [h.line - 1, h.m.length])); for (let k = 0; k < hlRows.length; k++) n += s.get(lineOf(hlTop + k)) || 0; return n; })()")
    check('a ring for each place in view, one line of them chosen', ev(pg, "[$('pkMarks').querySelectorAll('path').length, $('pkMarks').querySelectorAll('path.on').length]") == [n, 1], n)
    check('the word drawn bright stands on the word of the code', ev(pg, """(() => { const b = $('pkMarks').querySelector('b.on').getBoundingClientRect(), h = pk.hits[pk.sel], el = document.querySelectorAll('#hl .l')[h.line - 1 - hlTop], w = document.createTreeWalker(el, 4); let at = 0, t;
      while ((t = w.nextNode())) { const x = h.m[0][0] - at; if (x < t.length) { const r = document.createRange(); r.setStart(t, x); r.setEnd(t, x + 1); return Math.abs(r.getBoundingClientRect().left - b.left) < 1; } at += t.length; } })()"""))
    check('what the editor draws itself is out of sight', ev(pg, "['#stick', '#nums', '#map', '#foldCol'].every(q => getComputedStyle(document.querySelector(q)).visibility === 'hidden')"))
    check('no layer moves by script with a scroll', ev(pg, "$('pkMarks').parentNode === edIn && !$('pkMarks').style.transform"))
    # the scale
    N = ev(pg, 'nLines'); y = ev(pg, "(() => { const p = edBody.getBoundingClientRect().top; return $('pkTick').getBoundingClientRect().top + $('pkTick').offsetHeight / 2 - p; })()")
    check('the chosen tick stands by the formula, with the number', near([y], [120 + (B - 240) * 20 / (N - 1)], 1) and ev(pg, "$('pkTick').textContent") == '21', y)
    check('a tick for each line', ev(pg, "$('pkScale').querySelector('.t').getAttribute('d').split('M').length - 1") == 10)
    r = ev(pg, "(() => { const r = $('ed').getBoundingClientRect(); return [r.right, r.top]; })()"); ty = lambda ln: r[1] + 120 + (B - 240) * (ln - 1) / (N - 1)
    last = ev(pg, 'pk.hits[9].line'); pg.mouse.click(r[0] - 60, ty(last)); ev(pg, FRAMES); check('a click on a tick chooses it, the focus stays in the field', ev(pg, "[pk.sel, document.activeElement.id]") == [9, 'pkIn'], ev(pg, 'pk.sel'))
    # the mouse in the code
    pg.mouse.move(r[0] - 300, r[1] + 300); pg.mouse.wheel(0, -60); time.sleep(.15); check('the wheel: the place before', ev(pg, 'pk.sel') == 8, ev(pg, 'pk.sel'))
    # Esc: the code stays
    st = ev(pg, LINE + '(pk.hits[pk.sel].line)'); ln = ev(pg, 'pk.hits[pk.sel].line'); key(pg, 'Escape'); ev(pg, FRAMES)
    check('Esc: closed, the caret on the chosen place', at(pg) == [ln, 'isDraftOpen', False, 'ta'], at(pg)); check('Esc: the code stands where it stood', near([ev(pg, LINE + f'({ln})')], [st], 1), (st, ev(pg, LINE + f'({ln})')))
    check('all is back as it was', ev(pg, "[$('pkOver').hidden, document.querySelectorAll('#hl .sd').length, $('pkMarks').querySelectorAll('*').length, getComputedStyle($('nums')).visibility, getComputedStyle(edIn).marginTop, !!$('pkIn').closest('#peek'), $('pkPath').parentNode.className, $('pkCount').parentNode.className]")
          == [True, 0, 2, 'visible', '0px', True, 'pk-bar', 'pk-bar'])
    # without a selection: the threads as before
    ev(pg, 'ta.setSelectionRange(0, 0)'); key(pg, 'Meta+f'); check('nothing selected: the threads', ev(pg, "[$('pkOver').hidden, $('peek').className]") == [True, 'thr']); key(pg, 'Escape')
    # double click, a long file
    open_file(pg, 'long.ts'); over(pg, 'needle', 20); t0 = ev(pg, 'edBody.scrollTop')
    check('a long file: 100 lines, no more rings than places in view', ev(pg, "[pk.hits.length, pk.hits[pk.sel].line]") == [100, 550] and ev(pg, "$('pkMarks').querySelectorAll('path').length") <= 6, ev(pg, "[pk.hits.length, pk.sel]"))
    check('on opening the code does not jump', near([ev(pg, LINE + '(550)')], [ev(pg, 'edBody.clientHeight') * .62 - 18], 30))
    pt = ev(pg, "(() => { const h = pk.hits[pk.sel], r = edIn.getBoundingClientRect(), l = ta.value.split('\\n')[h.line - 1]; return [r.left + 16 + colX(l, h.m[1][0]) + CHW * 2, r.top + (h.line - .5) * LH]; })()")
    pg.mouse.move(*pt); pg.mouse.down(click_count=1); pg.mouse.up(click_count=1); ev(pg, FRAMES); pg.mouse.down(click_count=2); pg.mouse.up(click_count=2); time.sleep(.2)
    check('a double click: closed, on the word that was pressed', at(pg) == [550, 'needle', False, 'ta'] and ev(pg, "caret()[1]") == LONG.split('\n')[549].index('needle', 20) + 6, (at(pg), ev(pg, 'caret()')))
    over(pg, 'needle', 20); y = ev(pg, "edIn.getBoundingClientRect().top + (548 - .5) * LH"); pg.mouse.click(pt[0], y); time.sleep(.15); check('a click on a dim line: closed, the caret there', at(pg) == [548, '', False, 'ta'], at(pg))
    # nothing found, Tab, a second Cmd+F
    over(pg, 'needle', 20); pg.fill('#pkIn', 'no such'); ev(pg, FRAMES); check('nothing found', ev(pg, "[$('pkNone').textContent, $('pkCount').textContent, $('pkMarks').querySelectorAll('path').length]") == ['ничего не нашлось', '0', 0])
    pg.fill('#pkIn', 'const'); ev(pg, FRAMES); check('another query', ev(pg, "[$('pkNone').textContent, pk.hits[pk.sel].line]") == ['', 550], ev(pg, 'pk.sel')); key(pg, 'ArrowDown', .05); s = ev(pg, 'pk.sel'); key(pg, 'Meta+f')
    check('Cmd+F again: the query is selected, the choice stays', ev(pg, "[pk.sel, $('pkIn').selectionEnd - $('pkIn').selectionStart]") == [s, 5])
    key(pg, 'Tab', .4); check('Tab: the project, in the window', ev(pg, "[$('pkOver').hidden, $('peek').className, document.activeElement.id, getComputedStyle(edIn).marginTop]") == [True, 'po', 'pkIn', '0px'], ev(pg, ON)); key(pg, 'Escape')
    # folded: the block opens
    open_file(pg, 'folded.ts'); ev(pg, "(foldToggle(1), draw())"); check('a block is folded', ev(pg, 'FOLD.list.length') == 1); over(pg, 'needle', 0); key(pg, 'ArrowDown', .1); ev(pg, FRAMES)
    check('the place inside a folded block: it opens', ev(pg, "[FOLD.list.length, pk.hits[pk.sel].line, $('pkMarks').querySelectorAll('path.on').length]") == [0, 23, 1], ev(pg, "[FOLD.list.length, pk.sel]")); key(pg, 'Escape')
    # another file: the search over the code ends, the place of the file left is kept without the room of the block
    open_file(pg, 'useDraft.ts'); over(pg, 'isDraftOpen', 6); s1 = ev(pg, 'Math.max(0, edBody.scrollTop - pkPad)'); ev(pg, "show([...docs.values()].find(d => d.path === 'folded.ts'))"); ev(pg, FRAMES)
    check('another file: closed, nothing of it is left', ev(pg, "[$('pkOver').hidden, pkOn(), document.querySelectorAll('#hl .sd').length, getComputedStyle(edIn).marginTop]") == [True, False, 0, '0px'] and abs(ev(pg, "[...docs.values()].find(d => d.path.endsWith('useDraft.ts')).scroll[0]") - s1) < 1)
    ev(pg, "show([...docs.values()].find(d => d.path.endsWith('useDraft.ts')))")
    # two places in one line: only the chosen one is bright
    open_file(pg, 'long.ts'); over(pg, 'needle', 21)
    ONE = "(() => { const m = $('pkMarks'), h = pk.hits[pk.sel], y = rowOf(h.line - 1) * LH, b = [...m.querySelectorAll('b')].filter(e => parseFloat(e.style.top) === y); return [m.querySelectorAll('path.on').length, m.querySelectorAll('b.on').length, m.querySelectorAll('s').length, b.findIndex(e => e.className === 'on')]; })()"
    check('two places in a line: the second one chosen, only it is bright', ev(pg, ONE) == [1, 1, 1, 1], ev(pg, ONE)); ev(pg, "ovPick(pk.sel, 0)"); ev(pg, FRAMES)
    check('the first of the same line chosen: the brightness moves to it', ev(pg, ONE) == [1, 1, 1, 0], ev(pg, ONE)); key(pg, 'Escape')
    # the same file shown again (its tab, Alt+digit, Cmd+P): closed, the code stands
    for how in ('show(cur)', 'its tab'):
        open_file(pg, 'long.ts'); over(pg, 'needle', 20); st = ev(pg, LINE + '(550)')
        if how == 'its tab': pg.click('#tabs .tab[data-i="%d"]' % ev(pg, 'order.indexOf(cur)'))
        else: ev(pg, how)
        ev(pg, FRAMES); got = (ev(pg, ON)[0], ev(pg, LINE + '(550)'))
        check(f'the same file, {how}: closed, the code stands', not got[0] and not ev(pg, 'pkOn()') and abs(got[1] - st) <= 1, (st, got))
    open_file(pg, 'useDraft.ts')
    # at rest
    over(pg, 'isDraftOpen', 2); time.sleep(.5); ev(pg, "(window.__d = 0, drawAfter.push(() => __d++), __on = true)"); time.sleep(1.2); check('open and still: no timer and no draw', ev(pg, '[__n, __d]') == [0, 0], ev(pg, '[__n, __d]'))
    ev(pg, 'setEdH(2)'); time.sleep(.5); ev(pg, FRAMES); B = ev(pg, 'edBody.clientHeight'); i = ev(pg, 'pk.hits[pk.sel].line') - 1; y = ev(pg, "(() => { const r = $('pkTick').getBoundingClientRect(); return r.top + r.height / 2 - edBody.getBoundingClientRect().top; })()")
    check('the whole window: the scale is laid out again', near([y], [120 + (B - 240) * i / (N - 1)], 1), (y, B)); b = box(pg, '#pkOver .pk-top'); e = box(pg, '.ed-body'); check('the whole window: the block stands on the code', near([b[1] - e[1]], [22]), (b, e))
    check('no errors on the page', not pg.errs, pg.errs); stop(srv)
done('find_over')
