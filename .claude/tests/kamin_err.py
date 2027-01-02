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
    ev(pg, 'setTheme(0)'); ev(pg, 'edBody.scrollTop = 0'); ev(pg, 'draw()'); now = pg.evaluate(OLD); check('an old theme again: all as before', now == old, [old, now])
    check('the light twins know nothing of it', ev(pg, "!/kmErr|kmc|km-view/.test(($('lightCss') || {}).textContent || '')")); stop(srv)
done()
