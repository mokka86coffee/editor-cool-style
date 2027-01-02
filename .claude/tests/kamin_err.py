# The errors in «камин» (js/kamin/err.js, css/kamin/err.css): the lens under the word, the card of one error, the count under the code: its numbers, the forms of the words, «выше / ниже», the click; the old themes as they were; nothing at rest.
# No tsserver: the answers are put into cur.dg by hand.
#   python3 .claude/tests/kamin_err.py
from beacon_test import *
L, D = 'светлая камин', 'тёмная камин'
ON = lambda n: f"setTheme(THEMES.findIndex(t => t[0] === '{n}'))"
SRC = ''.join(f'const name{i:03d} = value{i:03d};\n' for i in range(1, 121))
PUT = """l => { cur.dg = { text: ta.value, mtime: 0, ts: l.map(([line, sev, more]) => Object.assign({ line, col: 17, endLine: line, endCol: 25, sev, code: '2304', msg: `Cannot find name 'value${line}'.` }, more)), lint: [], edit: -1, at: 0, by: null }; dgIndex(cur.dg); draw(); }"""
COUNT = """window.__raf = 0; window.__tm = 0; window.__dom = 0; { const f = window.requestAnimationFrame, t = window.setTimeout; window.requestAnimationFrame = c => { __raf++; return f.call(window, c); };
  window.setTimeout = (c, ms, ...a) => { if (/diag-show|err\\.js/.test(new Error().stack)) __tm++; return t.call(window, c, ms, ...a); }; }"""
TXT = "() => { const e = document.getElementById('kmErr'); return !e || getComputedStyle(e).display === 'none' ? null : [...e.children].filter(c => !c.hidden && c.textContent).map(c => c.textContent); }"
WORD = "n => { const r = hl.children[rowOf(n - 1) - hlTop].querySelector('.sp-u').getBoundingClientRect(); return [r.x + r.width / 2, r.y + r.height / 2, r.x, r.y - 1 + LH]; }"
CSS = """() => { const s = hl.querySelector('.sp-u.error'), w = hl.querySelector('.sp-u.warn'), g = (e, p) => getComputedStyle(e, p), a = g(s, '::after'), b = g(w, '::after'); return [g(s).backgroundColor, g(s).boxShadow, a.height, a.left, a.right, decodeURIComponent(a.backgroundImage), decodeURIComponent(b.backgroundImage), +(parseFloat(a.top) - s.offsetHeight / 2).toFixed(1)]; }"""
GR = {L: [('#d60c2e', '#fa4252'), ('#eea600', '#ffd02e'), '.95'], D: [('#ec1e42', '#ff5c6a'), ('#f4b20c', '#ffda4e'), '.12']}
INK = {L: ['rgb(184, 15, 46)', 'rgb(138, 98, 0)', 'rgb(136, 141, 145)', 'rgb(29, 32, 34)'], D: ['rgb(255, 114, 136)', 'rgb(255, 210, 79)', 'rgb(123, 129, 134)', 'rgb(228, 230, 232)']}
WANT = """(() => { const f = edBody.getBoundingClientRect(), y = n => hl.getBoundingClientRect().top + (rowOf(n - 1) - hlTop + .5) * LH, L = cur.dg.all.map(m => y(m.line)), u = L.filter(v => v < f.top + 20).length, d = L.filter(v => v > f.bottom - 50).length;
  return [u && u + ' выше', d && d + ' ниже'].filter(Boolean).join(', '); })()"""
FREE = "(() => { const r = e => e.getBoundingClientRect(), S = [...$('strip').children].filter(e => e.id !== 'coins' && r(e).width).map(e => r(e)); return [[...document.querySelectorAll('#kmErr button')].every(b => { const q = r(b); return [q.x + 3, q.x + q.width / 2, q.right - 3].every(x => (document.elementFromPoint(x, q.y + 10).closest('button')) === b); }), S[0].x - r($('kmErr')).right, r($('tag')).x - Math.max(...S.map(q => q.right))]; })()"
OLD = "() => { const s = hl.querySelector('.sp-u.error'), c = getComputedStyle(s); return [c.backgroundColor, c.boxShadow, getComputedStyle(s, '::after').content, getComputedStyle(dgDot).visibility, getComputedStyle(document.querySelector('#kmErr') || dgDot).display]; }"

with browser() as br:
    srv = start(build(), project({'a.ts': SRC}), home=tempfile.mkdtemp(prefix='home-', dir=TMP)); pg = page(br, srv.url, COUNT + "localStorage.setItem('beacon-sidepin', '0');"); ready(pg); pg.set_viewport_size({'width': 1440, 'height': 900})
    if not ev(pg, "$('pal').hidden"): key(pg, 'Escape')
    ev(pg, 'tm.on && termToggle(false)'); open_file(pg, 'a.ts'); MIX = [[3, 'error'], [6, 'warn'], [90, 'error'], [100, 'error'], [110, 'warn']]
    put = lambda l: pg.evaluate(PUT, l); txt = lambda: pg.evaluate(TXT)
    gone = lambda: waits(pg, "!dgOn && (!dgLayer || !dgLayer.firstChild)", 'the card is gone', 6)

    ev(pg, 'setTheme(0)'); put(MIX); old = pg.evaluate(OLD); check('an old theme: the ground and the stroke of spots.css, the ring, no count', old[0] == 'rgba(255, 110, 92, 0.2)' and '-1.5px' in old[1] and old[2] == 'none' and old[3] == 'visible' and old[4] == 'none', old)
    for n in (L, D):
        ev(pg, ON(n)); put(MIX); waits(pg, "document.documentElement.classList.contains('km-view')", 'the view'); pg.mouse.move(1300, 880)
        c = pg.evaluate(CSS); (e1, e2), (w1, w2), lip = GR[n]
        check(f'«{n}»: no ground under the word, a lens 9.5 px under its middle, 3 px wider', c[0] == 'rgba(0, 0, 0, 0)' and c[1] == 'none' and c[2:5] == ['6px', '-3.6px', '-3px'] and c[7] == 7.5, [*c[:5], c[7]])
        check('its colours, those of the warning, the white edge', e1 in c[5] and e2 in c[5] and w1 in c[6] and w2 in c[6] and f"opacity='{lip}'" in c[5], c[5])
        check('the ring is hidden, yet there', ev(pg, "getComputedStyle(dgDot).visibility === 'hidden' && dgDot.isConnected"))
        check('the count: the numbers, the words, those below', txt() == ['3 ошибки', '2 предупреждения', '3 ниже'], txt())
        k = ev(pg, "[...$('kmErr').querySelectorAll('b')].map(b => getComputedStyle(b).color).concat(getComputedStyle($('kmErr')).color)"); check('its colours', k == INK[n][:3], k)
        r = ev(pg, "(() => { const r = $('kmErr').getBoundingClientRect(); return [r.x - hl.getBoundingClientRect().x - 16, innerHeight - r.bottom]; })()"); check('from the left edge of the text, 13 px over the end of the window', abs(r[0]) < 1 and abs(r[1] - 13) < 1, r)
        r = ev(pg, FREE); check('nothing lies on it: the code, the meetings, the state', r[0] and r[1] >= 8 and r[2] >= 0, r)
        x, y, wx, low = pg.evaluate(WORD, 3); pg.mouse.move(x, y); ok = waits(pg, "dgOn && dgOn.m && $('dgPop').getAnimations().every(a => a.playState === 'finished')", 'the card')
        q = ev(pg, "(() => { const p = $('dgPop'), r = p.getBoundingClientRect(), c = getComputedStyle(p); return { at: [r.x, r.y], t: p.innerText, c: [c.color, c.borderRadius, c.fontSize, c.padding, getComputedStyle(dgLayer).filter], oval: !!document.querySelector('.dg-ov'), turn: dgLayer.getAnimations({ subtree: true }).filter(a => a.effect.getTiming().iterations !== 1).length }; })()")
        check('the card: the phrase, the message, the code of the error', 'value3' in q['t'] and ev(pg, 'dgText(cur.dg.all[0])').split("'")[0].strip() in q['t'] and q['t'].strip().endswith('TS2304'), q['t'])
        check('its look: ink, a radius of 21, 12.5 px, no filter; no oval, nothing turns', q['c'] == [INK[n][3], '21px', '12.5px', '13px 21px 14px', 'none'] and not q['oval'] and not q['turn'], q)
        check('8 px under the row; the text begins where the word does', abs(q['at'][1] - low - 8) < 1 and abs(q['at'][0] + 21 - wx) < 1, [q['at'], low, wx])
        pg.mouse.move(1300, 880); check('the mouse has left: it goes', gone())

        # the numbers
        put([]); check('no errors: no count, no flash, the meetings in their place', txt() is None and ev(pg, "Math.abs($('strip').getBoundingClientRect().x - hl.getBoundingClientRect().x - 16) < 1") and ev(pg, '!dgDot'), txt())
        put([[3, 'error']]); check('one', txt() == ['1 ошибка'], txt()); put([[3, 'warn']]); check('one warning', txt() == ['1 предупреждение'], txt())
        put([[i, 'error'] for i in range(1, 6)] + [[i, 'warn'] for i in range(11, 22)]); check('5 and 11', txt()[:2] == ['5 ошибок', '11 предупреждений'], txt())
        put(MIX)
        for what, to in (('a scroll to the end', '1e6'), ('in the middle', 'edPad + 50 * LH'), ('the top again', '0')):
            ev(pg, 'edBody.scrollTop = ' + to); time.sleep(.1); want = ev(pg, WANT); ok = waits(pg, f"!drawQ && $('kmErr').lastChild.textContent === {want!r}", what); check(f'{what}: by the place of each row', ok and {'1e6': 'выше' in want, '0': want == '3 ниже'}.get(to, want == '2 выше, 2 ниже'), [txt(), want])
        ev(pg, "(ta.focus(), ta.setSelectionRange(starts[49], starts[49]))"); pg.keyboard.type('x'); waits(pg, '!drawQ', 'drawn'); ev(pg, 'draw()'); check('an edit takes away those below it', txt() and txt()[:2] == ['1 ошибка', '1 предупреждение'], txt()); key(pg, 'Meta+z'); ev(pg, 'edBody.scrollTop = 0')

        # the click
        put(MIX); waits(pg, '!drawQ', 'drawn'); B = lambda v: ev(pg, f"(r => [r.x + r.width / 2, r.y + 10])(document.querySelector('#kmErr [data-v={v}]').getBoundingClientRect())")
        hit = ev(pg, "[...document.querySelectorAll('#kmErr button')].every(b => { const r = b.getBoundingClientRect(); return document.elementFromPoint(r.x + r.width / 2, r.y + 10).closest('button') === b; })"); check('the buttons take the mouse', hit)
        pg.mouse.click(*B('error')); check('a click opens the show of the errors alone; «выше / ниже» are away', waits(pg, "dgOn && dgOn.items && dgOn.items.length === 3 && dgOn.items.every(m => m.sev === 'error')", 'the show') and txt() == ['3 ошибки', '2 предупреждения'], txt())
        check('its button is lit, the focus is in the code', ev(pg, "[...document.querySelectorAll('#kmErr button')].map(b => b.classList.contains('y')).join() === 'true,false' && document.activeElement === ta"))
        pg.mouse.click(*B('warn')); check('the other one: the warnings', ev(pg, "dgOn && dgOn.items && dgOn.items.length === 2 && document.querySelector('#kmErr .y').dataset.v === 'warn'")); pg.mouse.click(*B('warn')); check('the same again closes it', ev(pg, '!dgOn') and txt()[-1] == '3 ниже', txt()); gone()
        pg.mouse.move(1300, 880); time.sleep(1.2); z = ev(pg, '[__raf, __tm]'); time.sleep(3); z2 = ev(pg, '[__raf, __tm]')
        if z2[0] != z[0]: time.sleep(4); z = ev(pg, '[__raf, __tm]'); time.sleep(3); z2 = ev(pg, '[__raf, __tm]')
        check('at rest no frame, no timer, no motion', z == z2 and ev(pg, "$('kmErr').getAnimations({ subtree: true }).length === 0"), [z, z2])

    # with the terminal under the code; in windows of other sizes
    put(MIX); ev(pg, 'termToggle(true)'); ok = waits(pg, "tm.on && edBody.clientHeight < 600", 'the terminal'); r = ev(pg, "(r => [innerHeight - r.bottom, r.y - $('term').getBoundingClientRect().bottom])($('kmErr').getBoundingClientRect())"); check('the terminal: the count stays under it', ok and abs(r[0] - 13) < 1 and r[1] > 0 and ev(pg, FREE)[0], r)
    w = ev(pg, WANT); check('«выше / ниже» by the field that is left', waits(pg, f"$('kmErr').lastChild.textContent === {w!r}", 'below'), [txt(), w]); ev(pg, 'termToggle(false)'); waits(pg, 'edBody.clientHeight > 600', 'the field')
    for W_ in (1100, 1920):
        pg.set_viewport_size({'width': W_, 'height': 900}); time.sleep(.6); ev(pg, 'draw()'); r = ev(pg, FREE); check(f'{W_} px: nothing lies on it', r[0] and r[1] >= 0, r)
    pg.set_viewport_size({'width': 1440, 'height': 900}); time.sleep(.6)

    # the places to import from
    ev(pg, "diKeep(cur.path, [{ name: 'value3', sources: [{ source: './values' }] }])"); x, y, *_ = pg.evaluate(WORD, 3); pg.mouse.move(x, y); waits(pg, "document.querySelector('#dgPop .dg-im')", 'the plate'); c = ev(pg, "[...document.querySelectorAll('#dgPop .dg-er, #dgPop .dg-im')].map(e => getComputedStyle(e).borderRadius)"); check('with places to import from: two cards', c == ['21px', '21px'], c)
    pg.mouse.move(1300, 880); gone()

    # out of the view and back
    ev(pg, ON(L)); put(MIX); key(pg, 'Meta+e', .5)
    while not ev(pg, 'edFull'): key(pg, 'Meta+e', .5)
    ev(pg, 'edBody.scrollTop = 0')
    check('the code over the whole window: the old mark and the ring', waits(pg, "!document.documentElement.classList.contains('km-view') && getComputedStyle(dgDot).visibility === 'visible' && getComputedStyle($('kmErr')).display === 'none' && getComputedStyle(hl.querySelector('.sp-u')).boxShadow !== 'none'", 'the ring'))
    for _ in range(6):
        if not ev(pg, 'edFull'): break
        key(pg, 'Meta+e', .5)
    check('back: the count', waits(pg, "document.documentElement.classList.contains('km-view') && getComputedStyle($('kmErr')).display === 'flex'", 'the count'))

    # ---------- the disc of the errors (js/kamin/err-disc.js) ----------
    ROWS = """() => { const [cx, cy, R] = kmRim(); return [...document.querySelectorAll('#kmErrs button[data-j]')].map(b => { const r = b.getBoundingClientRect(), i = b.querySelector('i').getBoundingClientRect(), t = b.querySelector('span'), q = t.getBoundingClientRect(), c = getComputedStyle(t);
      return { j: +b.dataset.j, t: t.textContent, n: t.querySelector('u').textContent, y: b.classList.contains('y'), c: c.color, b: t.querySelector('b') ? getComputedStyle(t.querySelector('b')).color : '', fs: c.fontSize, cut: t.scrollWidth > t.clientWidth, tx: [q.x + q.width / 2, q.y + q.height / 2], left: q.x, lf: [i.x + i.width / 2, i.y + i.height / 2], ld: Math.hypot(i.x + i.width / 2 - cx, i.y + i.height / 2 - cy) - R }; }); }"""
    HIT = "([x, y]) => { const e = document.elementFromPoint(x, y), b = e && e.closest('button'); return b ? b.dataset.j || b.dataset.k || b.id : ''; }"
    FREEB = """() => [...document.querySelectorAll('#kmFly button')].filter(b => { const r = b.getBoundingClientRect(), x = r.x + r.width / 2, y = r.y + r.height / 2; return (document.elementFromPoint(x, y) || document.body).closest('button') !== b; }).map(b => { const r = b.getBoundingClientRect(), e = document.elementFromPoint(r.x + r.width / 2, r.y + r.height / 2); return b.dataset.k + ' ' + (e ? e.tagName + '#' + e.id + '.' + e.className : ''); })"""
    LEFT = """() => [!dgOn, !kmEd.o, !KM_ED.held, !kmEd.th.size, !(kmDm.at && kmDm.at[3]), !/only-/.test(edIn.className), !document.documentElement.classList.contains('dg-show'), !document.querySelector('#kmErrs button') || getComputedStyle(dgLayer).opacity === '0'].map(Number).join('')"""
    CLEAN = '1' * 8
    pg.set_viewport_size({'width': 1440, 'height': 900}); time.sleep(.6); four = [[3, 'error'], [6, 'warn'], [31, 'error'], [90, 'error'], [100, 'error'], [110, 'warn']]
    show = lambda l, k='error': (ev(pg, 'dgOff()'), ev(pg, 'edBody.scrollTop = 0'), pg.evaluate(PUT, l), pg.mouse.move(1300, 880), ev(pg, f"document.querySelector('#kmErr [data-v={k}]').click()"), waits(pg, f"dgOn && dgOn.items && document.querySelector('#kmErrs button[data-j]') && document.documentElement.classList.contains('km-cor')", 'the disc', 4), time.sleep(1.1))
    for n in (L, D):
        ev(pg, ON(n)); show(four); R_ = pg.evaluate(ROWS) if ev(pg, "!!document.querySelector('#kmErrs')") else []
        check(f'«{n}»: a row for each error, with the number of its line', [r['n'] for r in R_] == ['3', '31', '90', '100'], [r['t'] for r in R_])
        if not R_: continue
        g = ev(pg, "(() => { const d = $('kmEdD').getBoundingClientRect(), a = [0, 1, 2, 3].map(j => { const [x, y] = kmRimP(kmRimT(306 + j * 42), kmRim()[2] + 20); return [x, y]; }); return [d.x + d.width / 2, d.y + d.height / 2, d.width, $('kmEdD').textContent, document.querySelectorAll('#kmErrs .pt svg > g').length, a]; })()")
        check('the disc: (238, 178), a radius of 50, the number, a petal for each', abs(g[0] - 237.6) < 1 and abs(g[1] - 178) < 1 and abs(g[2] - 101) < .1 and g[3] == '4' and g[4] == 8, g)
        check('the rows stand from 306 by 42, the lens at R + 20', all(abs(r['ld'] - 20) < 14 and abs(r['lf'][1] - a[1]) < 6 for r, a in zip(R_, g[5])), [[r['lf'], a] for r, a in zip(R_, g[5])])
        check('the first is chosen, in ink; the names in the colour of the error, 12 px', [r['y'] for r in R_] == [True, False, False, False] and R_[0]['c'] == INK[n][3] and R_[1]['c'] != INK[n][3] and R_[0]['b'] == INK[n][0] and R_[0]['fs'] == '12px', R_[:2])
        m = ev(pg, "[getComputedStyle(hl).opacity, getComputedStyle($('kmRu')).opacity, kmDm.at && kmDm.at[2], getComputedStyle(hl).maskImage.split('linear-gradient').length - 2, hl.style.getPropertyValue('--kdw')]")
        check('the code is pale, .27; the two words in sight are bright, with their strokes; the scale of the lines stays', m[0] == '1' and m[1] == '1' and m[2] == .27 and m[3] == 4 and m[4] == '0.27', m)
        check('the stroke of a warning is away', ev(pg, "getComputedStyle(hl.querySelector('.sp-u.warn'), '::after').display === 'none' && getComputedStyle(hl.querySelector('.sp-u.error'), '::after').display !== 'none'"))
        t = ev(pg, "[...document.querySelectorAll('#kmEdT > g')].map(g => { const p = g.querySelector('path'), a = p.getPointAtLength(0), b = p.getPointAtLength(p.getTotalLength()); return [a.x, a.y, b.x, b.y, +g.style.opacity]; })"); w = [pg.evaluate(WORD, k) for k in (3, 31)]
        check('a thread to each word in sight: to 2 px before it, 9.5 under its middle; the chosen one in full', len(t) == 2 and all(abs(a[2] - (q[2] - 2)) < 1 and abs(a[3] - q[1] - 9.5) < 1.1 for a, q in zip(t, w)) and [a[4] for a in t] == [1, .5], [t, w])
        check('the text and the lens both take the mouse', all(pg.evaluate(HIT, r[k]) == str(r['j']) for r in R_ for k in ('tx', 'lf')), R_)
        b = pg.evaluate(FREEB); check('the wings and the buttons take it too', b == [], b); pg.mouse.move(*R_[1]['tx']); time.sleep(.4)
        check('the mouse on a row chooses it: no card, the code stands', [r['y'] for r in pg.evaluate(ROWS)] == [False, True, False, False] and ev(pg, "getComputedStyle($('dgPop')).opacity === '0' && edBody.scrollTop === 0"))
        pg.mouse.move(*w[0][:2]); check('the mouse on the word: its card, its row', waits(pg, "dgOn.i === 0 && getComputedStyle($('dgPop')).opacity === '1' && document.querySelector('#kmErrs .y[data-j=\"0\"]')", 'the card')); q = ev(pg, "(r => [r.x, r.y])($('dgPop').getBoundingClientRect())"); check('the card 8 px under the row, its text at the word', abs(q[1] - w[0][3] - 8) < 1 and abs(q[0] + 21 - w[0][2]) < 1, [q, w[0]])
        pg.mouse.move(1300, 880); time.sleep(2.4); z = ev(pg, '[__raf, __tm]'); time.sleep(3); z2 = ev(pg, '[__raf, __tm]')
        if z2 != z: time.sleep(4); z = ev(pg, '[__raf, __tm]'); time.sleep(3); z2 = ev(pg, '[__raf, __tm]')
        check('the list stands: at rest no frame, no timer, no motion', z == z2 and ev(pg, "!dgLayer.getAnimations({ subtree: true }).some(a => a.playState === 'running')"), [z, z2])
        for k, j, ln in (('tx', 2, 90), ('lf', 1, 31)):
            show(four); r = pg.evaluate(ROWS)[j]; pg.mouse.click(*r[k]); ok = waits(pg, f"!dgOn?.items && !kmGl.raf && dgPin && dgPin.line === {ln} && $('dgPop') && !drawQ", 'there', 5); time.sleep(.3)
            at = ev(pg, f"[lineOf(rowOf(caret()[0])), caret()[1], (rowOf({ln} - 1) * LH + edPad - edBody.scrollTop) / edBody.clientHeight, document.activeElement === ta]"); low = pg.evaluate(WORD, ln)[3]; q = ev(pg, "$('dgPop') && $('dgPop').getBoundingClientRect().y")
            top = ev(pg, f"codeTo(rowOf({ln} - 1) * LH - edBody.clientHeight * .42, {ln}) > 0")
            check(f"a click on the {'text' if k == 'tx' else 'lens'}: the caret at the error, 42 % of the height, the card under it", ok and at[0] == ln - 1 and at[1] == 16 and (not top or abs(at[2] - .42) < .01) and at[3] and q and abs(q - low - 8) < 1.5, [at, q, low, top])
            check('the list is away, nothing of it is left', pg.evaluate(LEFT)[1:6] == '11111' and ev(pg, "getComputedStyle(hl).maskImage === 'none'"), pg.evaluate(LEFT))
    # how it goes
    for what, do in (('Escape', lambda: key(pg, 'Escape')), ('a key in the code', lambda: pg.keyboard.press('ArrowRight')), ('its disc', lambda: pg.mouse.click(238, 160)), ('the tree of files', lambda: key(pg, 'Meta+g')), ('an old theme', lambda: ev(pg, 'setTheme(0)'))):
        show(four); ev(pg, 'ta.focus()'); do(); time.sleep(.4); check(f'{what} closes it, nothing is left', pg.evaluate(LEFT) == CLEAN and ev(pg, "getComputedStyle(hl).maskImage === 'none'"), pg.evaluate(LEFT))
        if what == 'the tree of files': check('the tree is open, the scale goes with the sheet', ev(pg, "oc.on && getComputedStyle($('kmRu')).translate !== 'none'")); ev(pg, 'ocClose(true)'); time.sleep(.9)
    now = pg.evaluate(OLD); check('the old theme as it was', now == old, [old, now]); ev(pg, 'dgShowAll()'); check('its show is the old one: phrases, a ring, no disc', ev(pg, "!!document.querySelector('#dgShow.all .dg-ph') && !!$('dgRing') && !$('kmErrs') && !dgLayer.classList.contains('kmc')")); ev(pg, 'dgOff()'); ev(pg, ON(L)); time.sleep(.5)
    for _ in range(2): show(four); check('each time the rows come one after another', ev(pg, "document.querySelectorAll('#kmEdH button.in').length === 4"))
    show(four, 'warn'); check('the warnings alone', [r['n'] for r in pg.evaluate(ROWS)] == ['6', '110'])
    ev(pg, 'dgOff()'); put([[6, 'warn']]); ev(pg, "(() => { const dg = cur.dg; cur.dirty = false; dg.show = true; dg.got = [...DG_SRC]; dgMark(dg); dgFresh = dg; draw(); })()"); check('after a save with warnings alone it does not open', ev(pg, '!dgOn'))
    put(four); ev(pg, "(() => { const dg = cur.dg; cur.dirty = false; dg.show = true; dg.got = [...DG_SRC]; dgMark(dg); dgFresh = dg; draw(); })()"); check('with an error: all of them', ev(pg, "dgOn && dgOn.items.length === 6 && !!$('kmErrs')"))
    # a scroll: the threads alone
    show(four); ev(pg, "window.__n = 0; window.__mo = new MutationObserver(l => __n += l.filter(m => !m.target.closest('#kmEdT')).length); __mo.observe($('kmErrs'), { subtree: true, childList: true, attributes: true })"); ev(pg, 'edBody.scrollTop = 60'); time.sleep(.3); t = ev(pg, "(p => { const b = p.getPointAtLength(p.getTotalLength()); return [b.x, b.y]; })(document.querySelector('#kmEdT > g path'))"); w = pg.evaluate(WORD, 31 if ev(pg, "document.querySelector('#kmEdT > g').dataset.j === '1'") else 3)
    check('a scroll of the code: the threads go with the words, the disc and the rows are not touched', ev(pg, '__n') == 0 and abs(t[1] - w[1] - 9.5) < 1.1, [ev(pg, '__n'), t, w]); ev(pg, '__mo.disconnect()')
    # forty of them
    show([[i, 'error'] for i in range(1, 41)]); R_ = pg.evaluate(ROWS); check('forty: the list is long, only the rows in sight are in the document', ev(pg, 'KM_ED.long && KM_ED.held') and len(R_) < 36 and ev(pg, "$('kmEdD').textContent") == '40', len(R_))
    check('more than twelve threads: one line each, but the chosen one', ev(pg, "[...document.querySelectorAll('#kmEdT > g')].filter(g => g.querySelectorAll('path').length > 1).length <= 1"))
    st = ev(pg, 'edBody.scrollTop'); pg.mouse.move(*R_[10]['tx'])
    for _ in range(12): pg.mouse.wheel(0, 120)
    time.sleep(.3); R2 = pg.evaluate(ROWS); check('the wheel over it turns it to the last one, the code stands', max(r['j'] for r in R2) == 39 and ev(pg, 'KM_ED.turn > 0 && KM_ED.turn === KM_ED.max') and ev(pg, 'edBody.scrollTop') == st, [r['j'] for r in R2])
    last = next(r for r in R2 if r['j'] == 38); pg.mouse.click(*last['tx']); check('a turned row is clicked where it stands', waits(pg, 'dgPin && dgPin.line === 39 && !kmGl.raf', 'there', 5)); ev(pg, 'dgOff()')
    # in a small window
    pg.set_viewport_size({'width': 1100, 'height': 700}); time.sleep(.8); show(four); R_ = pg.evaluate(ROWS); check('1100 × 700: the wings, the buttons, the texts and the lenses all take the mouse', len(R_) == 4 and pg.evaluate(FREEB) == [] and all(pg.evaluate(HIT, r[k]) == str(r['j']) for r in R_ for k in ('tx', 'lf')), [pg.evaluate(FREEB), R_]); ev(pg, 'dgOff()'); pg.set_viewport_size({'width': 1440, 'height': 900}); time.sleep(.8)


    # ---------- the joints: what opens closes what it cannot stand beside, nothing is left ----------
    ev(pg, 'ta.focus()'); HTML = "document.documentElement.className.split(' ').sort().join(' ')"
    ev(pg, 'dgOff()'); pg.evaluate(PUT, []); ev(pg, "(ta.value = 'function one(x) {\\n  return value002;\\n}\\n\\n' + 'function two(x) {\\n  return value002;\\n}\\n\\n'.repeat(30), ta.dispatchEvent(new Event('input')))"); waits(pg, 'RAIL.doc === cur && RAIL.list.length === 31 && !drawQ', 'the functions', 6); FN = [[2, 'error'], [6, 'warn'], [10, 'error'], [90, 'error']]
    back = lambda: pg.evaluate(LEFT)[1:6] == '11111'
    ev(pg, 'RAIL.mm || railTreeToggle()'); waits(pg, "RP.shown && kmDm.at && kmDm.at[2] === .42", 'the dial'); show(FN); check('over the functions: the list alone, .27', ev(pg, "!RP.shown && RAIL.mm === 1 && $('kmDial').hidden && kmDm.at[2] === .27 && !KM_D.held") and ev(pg, "getComputedStyle(hl).maskImage !== 'none'"))
    ev(pg, 'ta.focus()'); key(pg, 'Escape'); check('it goes: the functions are back, with their own pale', waits(pg, "!dgOn && RP.shown && kmDm.at && kmDm.at[2] === .42 && !$('kmDial').hidden", 'the dial') and back(), pg.evaluate(LEFT))
    show(FN); pg.mouse.click(*ev(pg, "(r => [r.x + r.width / 2, r.y + r.height / 2])(kmBtn.fun.getBoundingClientRect())")); check('the button of the functions over the list: they come', waits(pg, '!dgOn && RP.shown', 'the dial') and back()); ev(pg, 'RAIL.mm && railTreeToggle()')
    show(FN); pg.mouse.click(*ev(pg, "(r => [r.x + r.width / 2, r.y + r.height / 2])(kmBtn.fun.getBoundingClientRect())")); check('the same when they were not asked for', waits(pg, '!dgOn && RP.shown && RAIL.mm === 1', 'the dial') and back()); ev(pg, 'RAIL.mm && railTreeToggle()')
    for k, op, is_, no in (('find', "peekOpen('proj')", "!$('peek').hidden", 'peekClose()'), ('commit', "$('cm').hidden = false", "!$('cm').hidden", 'cmClose()'), ('files', 'ocToggle()', 'oc.on', 'ocClose(true)'), ('set', "kmGo('set')", "document.documentElement.classList.contains('side-open')", 'sideShut()'), ('git', 'gitToggle(true)', 'gitOpen', 'gitToggle(false)'), ('db', 'rqOpen()', "!$('rq').hidden", 'rqClose()')):
        show(FN); ev(pg, op); check(f'«{k}» opens: the list goes, nothing is left', waits(pg, f'{is_} && !dgOn', k, 4) and back(), pg.evaluate(LEFT)); time.sleep(.3)
        if k not in ('git', 'db'): ev(pg, "document.querySelector('#kmErr [data-v=error]').click()"); check('the button of the count closes it and opens the list', waits(pg, f'!({is_}) && dgOn && dgOn.items', 'the list', 4) and (time.sleep(.3) or ev(pg, '!!(dgOn && dgOn.items)')))
        ev(pg, f'dgOff(), ({is_}) && {no}'); time.sleep(.8)
    show(FN); ev(pg, 'termToggle(true)'); check('the terminal under the code: the field is another, the list goes', waits(pg, 'tm.on && !dgOn && edBody.clientHeight < 600', 'the terminal', 5) and back()); time.sleep(.6); ev(pg, 'edBody.scrollTop = 0'); ev(pg, "document.querySelector('#kmErr [data-v=error]').click()"); time.sleep(1); r = ev(pg, "[...document.querySelectorAll('#kmEdT > g path:first-of-type')].map(p => p.getPointAtLength(p.getTotalLength()).y)"); R_ = pg.evaluate(ROWS)
    check('with it open the list stands beside it: the threads end in the field, the rows and the count take the mouse', ev(pg, '!!(dgOn && dgOn.items)') and len(r) >= 1 and max(r) < ev(pg, 'ru.bot') and all(pg.evaluate(HIT, q[k]) == str(q['j']) for q in R_ for k in ('tx', 'lf')) and ev(pg, FREE)[0], [r, ev(pg, 'ru.bot')]); ev(pg, 'dgOff()'); ev(pg, 'termToggle(false)'); waits(pg, 'edBody.clientHeight > 600', 'the field')
    ev(pg, 'RAIL.mm || railTreeToggle()'); clean = None
    for _ in range(2):
        show(FN); ev(pg, 'ta.focus()'); key(pg, 'Meta+e', .6); check('the code over the whole window: no disc, no mask, no class of it', ev(pg, "edFull && !dgOn && !document.documentElement.classList.contains('km-view') && !document.documentElement.classList.contains('km-cor') && getComputedStyle(hl).maskImage === 'none'") and back(), ev(pg, HTML))
        for _ in range(4):
            if not ev(pg, 'edFull'): break
            key(pg, 'Meta+e', .6)
        check('back: the functions as they were', waits(pg, "!edFull && RP.shown && !$('kmDial').hidden && kmDm.at && kmDm.at[2] === .42", 'the dial', 4)); now = ev(pg, HTML); check('the same classes each time', clean in (None, now), [clean, now]); clean = now
    ev(pg, 'RAIL.mm && railTreeToggle()'); time.sleep(.5)
    show(FN); ev(pg, ON(D)); time.sleep(.9); check('another theme of «камин»: the list stands, in its colours', ev(pg, "dgOn && dgOn.items.length === 3 && $('kmErrs').querySelectorAll('button[data-j]').length === 3 && !document.querySelector('#kmEdH .in') && getComputedStyle(document.querySelector('#kmEdH b')).color === 'rgb(255, 114, 136)' && document.querySelector('#kmEdT path').getAttribute('stroke') && /ec1e42/.test($('kmEdT').innerHTML)"))
    ev(pg, 'setTheme(0)'); time.sleep(.5); check('an old theme: nothing is left', pg.evaluate(LEFT) == CLEAN and ev(pg, "!/km-/.test(document.documentElement.className) && getComputedStyle(hl).maskImage === 'none'"), [pg.evaluate(LEFT), ev(pg, HTML)]); ev(pg, ON(L)); time.sleep(.8); check('and back: the count, no list', ev(pg, "!dgOn && !$('kmErr').hidden && !document.documentElement.classList.contains('km-cor')"))
    TABS = "[...document.querySelectorAll('#tabs .tab')].every(t => { const r = t.getBoundingClientRect(); return t.contains(document.elementFromPoint(r.x + r.width / 2, r.y + r.height / 2)); })"
    APART = """() => { const r = e => e.getBoundingClientRect(), hit = (a, b) => a.width && b.width && a.x < b.right && b.x < a.right && a.y < b.bottom && b.y < a.bottom, E = [...document.querySelectorAll('#kmErr button, #strip > *, #tag, #kmGa > *')].filter(e => getComputedStyle(e).visibility !== 'hidden' && r(e).width), out = [];
      for (const a of E) for (const b of E) if (a !== b && a.parentNode !== b.parentNode && hit(r(a), r(b))) out.push((a.id || a.className || a.tagName) + ' × ' + (b.id || b.className || b.tagName)); return out; }"""
    for w_, h_ in ((1440, 900), (1100, 700)):
        pg.set_viewport_size({'width': w_, 'height': h_}); time.sleep(.8)
        for what in ('the list', 'the functions'):
            if what == 'the list': show(FN)
            else: ev(pg, 'dgOff()'); ev(pg, 'RAIL.mm || railTreeToggle()'); time.sleep(1)
            check(f'{w_}: {what}: the tabs take the mouse', ev(pg, TABS)); o = pg.evaluate(APART); check('the count, «задачи», the state and the gauges lie apart', o == [], o)
        ev(pg, 'RAIL.mm && railTreeToggle()')
    pg.set_viewport_size({'width': 1440, 'height': 900}); time.sleep(.8); ev(pg, 'dgOff()'); key(pg, 'Meta+z'); ev(pg, f"(ta.value = {SRC!r}, ta.dispatchEvent(new Event('input')))"); time.sleep(.6); put(MIX)

    ev(pg, 'setTheme(0)'); ev(pg, 'edBody.scrollTop = 0'); ev(pg, 'draw()'); now = pg.evaluate(OLD); check('an old theme again: all as before', now == old, [old, now])
    check('the light twins know nothing of it', ev(pg, "!/kmErr|kmc|km-view/.test(($('lightCss') || {}).textContent || '')")); stop(srv)
done()
