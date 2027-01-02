# The functions of the file in «камин» (js/kamin/dial.js, rim.js): the dial round the rim of the big disc in the place of the tree with its fan. The data, the key and when it is seen are of rail-panel.js.
#   python3 .claude/tests/kamin_dial.py
from beacon_test import *
import math
L, D = 'светлая камин', 'тёмная камин'
ON = lambda n: f"setTheme(THEMES.findIndex(t => t[0] === '{n}'))"
NOTE = "import { a } from './a';\n\nconst PAUSE = 800;\n\nexport function NoteCard(note: number) {\n  const title = useMemo(() => {\n    return note;\n  });\n" + ''.join(f"\n  const part{i} = (x: number) => {{\n    const inner{i} = (y: number) => {{\n      return y + {i};\n    }};\n    return inner{i}(x);\n  }};\n" for i in range(3)) + ''.join(f"\n  const step{i} = (x: number) => {{\n" + f"    note += {i};\n" * 12 + "  };\n" for i in range(3)) + "}\n" + "\n// end" * 60 + '\n'
MANY = ''.join(f'export function section{i:02d}(x: number) {{\n  return x + {i};\n}}\n\n' for i in range(60)) + '// end\n' * 60
WIDE = ''.join(f'export function aVeryLongNameOfAFunctionThatGoesUnderTheButterfly{i}(x: number) {{\n  return x;\n}}\n\n' for i in range(13))
PALE = ''.join(f'function pale{i}(x) {{\n' + '  x += 1;\n' * 23 + '  return x;\n}\n\n' for i in range(40))
ROWS = """() => [...document.querySelectorAll('#kmDial button')].map(b => { const r = e => { const q = e.getBoundingClientRect(); return [q.x + q.width / 2, q.y + q.height / 2]; }, c = getComputedStyle(b), n = b.querySelector('b'), g = getComputedStyle(n);
  return { i: +b.dataset.i, t: n.textContent, ln: b.querySelector('u').textContent, at: r(b), nm: r(n), nu: r(b.querySelector('u')), pt: r(b.querySelector('i')), cur: b.classList.contains('cur'), h: b.offsetHeight, w: b.offsetWidth, m: new DOMMatrix(c.transform), pr: parseFloat(c.paddingRight), cut: n.scrollWidth > n.clientWidth, fs: g.fontSize, c: g.color, o: getComputedStyle(b.querySelector('i'), '::after').opacity }; })"""
# the end of the lens of a row (k = R - 22): the middle of the right side of its button, by the matrix of the button and of the holder
END = """() => [...document.querySelectorAll('#kmDial button')].map(b => { const [cx, cy, R] = kmRim(), h = new DOMMatrix(getComputedStyle(b.parentNode).transform), m = h.multiply(new DOMMatrix(getComputedStyle(b).transform)), p = m.transformPoint(new DOMPoint(0, 0)); return [+b.dataset.i, cx + p.x, cy + p.y, Math.atan2(m.b, m.a)]; })"""
HIT = "([x, y]) => { const e = document.elementFromPoint(x, y), b = e && e.closest('button'); return b ? b.dataset.k || b.dataset.i || '' : null; }"
WINGS = """() => [...document.querySelectorAll('#kmFly .kw, #kmFly .kb')].every(b => { const r = b.getBoundingClientRect(); let n = 0; for (const [u, v] of [[.5, .5], [.4, .4], [.6, .6], [.4, .6], [.6, .4]]) { const e = document.elementFromPoint(r.x + r.width * u, r.y + r.height * v), q = e && e.closest('button'); if (q && q.closest('#kmDial')) return false; if (q === b) n++; } return n > 0; })"""
COUNT = "window.__raf = 0; { const f = window.requestAnimationFrame; window.requestAnimationFrame = c => { __raf++; return f.call(window, c); }; }"
INK = {L: ('rgb(29, 32, 34)', 'rgb(116, 121, 125)'), D: ('rgb(228, 230, 232)', 'rgb(141, 146, 151)')}

with browser() as br:
    srv = start(build(), project({'note.ts': NOTE, 'many.ts': MANY, 'wide.ts': WIDE, 'pale.ts': PALE, 'plain.txt': 'x\n' * 90}), home=tempfile.mkdtemp(prefix='home-', dir=TMP)); pg = page(br, srv.url, COUNT + "localStorage.setItem('beacon-sidepin', '0');"); ready(pg); pg.set_viewport_size({'width': 1440, 'height': 900})
    if not ev(pg, "$('pal').hidden"): key(pg, 'Escape')
    ev(pg, 'tm.on && termToggle(false)'); open_file(pg, 'note.ts')
    rows = lambda: pg.evaluate(ROWS); ends = lambda: {i: (x, y, a) for i, x, y, a in pg.evaluate(END)}; still_ = lambda: waits(pg, '!drawQ && !kmGl.raf && !kmTh.raf', 'it stands')
    seen = lambda: waits(pg, "RP.shown && rpView === KM_DIAL && !$('kmDial').hidden && $('kmDial').getAnimations({ subtree: true }).every(a => a.playState === 'finished')", 'the dial')
    rim = lambda: pg.evaluate('kmRim()')
    def place(y): cx, cy, R = rim(); t = math.asin((cy - y) / R); return cx - math.cos(t) * (R - 22), cy - math.sin(t) * (R - 22), t
    ev(pg, 'setTheme(0)'); tree_open(pg); check('an old theme: the tree with its fan, nothing of the dial', ev(pg, "rpView === RP_TREE && rpEl.isConnected && $('kmDial').hidden && !document.querySelector('#kmDial button')"))

    for n in (L, D):
        ev(pg, ON(n)); ev(pg, "(ta.focus(), ta.setSelectionRange(0, 0), edBody.scrollTop = 0, draw())"); check(f'«{n}»: the open tree becomes the dial', seen() and ev(pg, "!rpEl.isConnected && !document.querySelector('#rpLayer > *')")); pg.mouse.move(1300, 860); still_()
        N = ev(pg, 'RAIL.list.length'); r = rows(); e = ends(); st = min(42, (900 - 322) / (N - 1)); off = max(math.dist(e[j][:2], place(172 + j * st)[:2]) for j in range(N))
        check(f'{N} rows from y 172 by {st}, each on its radius', len(r) == N and off < .3 and all(abs(e[j][2] - place(172 + j * st)[2]) < .001 for j in range(N)), off)
        check('the name ends at R + 44, a deep one at R + 74', [x['pr'] for x in r] == [96 if o > 1 else 66 for o in ev(pg, 'RAIL.list.map(o => o.d)')], [x['pr'] for x in r])
        check('the number and the name of each', [(x['t'], int(x['ln'])) for x in r] == [(a, b) for a, b in ev(pg, 'RAIL.list.map(o => [o.name, o.a + 1])')])
        pg.wait_for_timeout(500); r = rows(); d = ev(pg, 'RAIL.list.map(o => o.d)'); cur = [x['i'] for x in r if x['cur']]
        check('16, 13.5, 12.5 px; ink for the outer and the current, the others paler', all(x['fs'] == ['16px', '13.5px', '12.5px'][min(2, d[x['i']])] and x['c'] == INK[n][0 if x['cur'] or not d[x['i']] else 1] for x in r), [(x['fs'], x['c']) for x in r][:4])
        check('one is current, its lens is open', len(cur) == 1 and all(x['o'] == ('1' if x['cur'] else '0') for x in r), cur)
        check('no filter', ev(pg, "getComputedStyle($('kmDial')).filter") == 'none')

        check('the edge of light along the rim is away', ev(pg, "getComputedStyle($('kmRib')).visibility") == 'hidden')
        # the thread
        T = lambda: ev(pg, "(() => { const p = document.querySelector('#kmThread path').getAttribute('d').match(/-?[\\d.]+/g).map(Number), f = edBody.getBoundingClientRect(), o = RP.list[RP.cur], y = hl.getBoundingClientRect().top + (rowOf(o.a) - hlTop + .5) * LH; return [p[0], p[1], p[6], p[7], hl.getBoundingClientRect().left, y, f.top + 26, f.bottom - 60, +getComputedStyle($('kmThread')).opacity]; })()")
        def thread(what, j):
            still_(); t = T(); cx, cy, R = rim(); _, _, a = place(172 + j * st); want = min(t[7], max(t[6], t[5])); far = abs(want - t[5]) > 3
            check(what, math.dist(t[:2], (cx - math.cos(a) * (R - 2), cy - math.sin(a) * (R - 2))) < .6 and abs(t[2] - t[4]) < .6 and abs(t[3] - want) < .6 and t[8] == (.35 if far else 1), t); return far
        thread('the thread: from R − 2 of the current lens to 16 px before its line', cur[0])
        ev(pg, '(edBody.scrollTop = 500, draw())'); check('its line is off the screen: to the edge, .35', thread('  the ends', cur[0])); ev(pg, 'edBody.scrollTop = 0'); pg.wait_for_timeout(100)

        # the click: by the name and by the lens
        for what, j, p in (('the name', N - 2, 'nm'), ('the lens', N - 3, 'pt'), ('the number', N - 2, 'nu')):
            r = rows(); b = ev(pg, 'RP.builds'); el = ev(pg, "(window.__row = document.querySelector('#kmDial button'), 1)"); q = r[j][p]; check(f'{what}: the mouse is on its row', pg.evaluate(HIT, q) == str(j), pg.evaluate(HIT, q)); s0 = ev(pg, 'edBody.scrollTop')
            pg.mouse.click(*q); mid = ev(pg, 'edBody.scrollTop'); still_(); v = ev(pg, f"(() => {{ const o = RAIL.list[{j}], f = edBody.getBoundingClientRect(); return [caret()[0] === o.a && caret()[1] === 0, edBody.scrollTop, Math.min(codeTo(rowOf(o.a) * LH - f.height * .26, 1), edBody.scrollHeight - edBody.clientHeight), document.activeElement === ta, RP.cur, RP.shown]; }})()")
            check(f'a click on {what}: the caret, the line at 26 %, the focus in the code, the dial stays', v[0] and abs(v[1] - v[2]) < 1.5 and v[3] and v[4] == j and v[5], v); check('  smoothly, no row is made anew', abs(mid - v[1]) > 3 and ev(pg, 'RP.builds') == b and ev(pg, "__row.isConnected"), [s0, mid, v[1]])
        thread('the thread goes to it', N - 2)
        pg.mouse.move(*rows()[2]['nm']); ok = waits(pg, "getComputedStyle(document.querySelector('#kmDial button[data-i=\"2\"] i'), '::after').opacity === '0.45'", 'the lens'); check('under the mouse: the lens at .45, the name in ink', ok and waits(pg, f"getComputedStyle(document.querySelector('#kmDial button[data-i=\"2\"] b')).color === '{INK[n][0]}'", 'ink')); pg.mouse.move(1300, 860)
        # the way is broken by the wheel and by a key
        pg.evaluate("kmGlide(0, .26)"); pg.mouse.move(800, 400); pg.mouse.wheel(0, 30); check('the wheel breaks the way', waits(pg, '!kmGl.raf', 'it stops', .25) and ev(pg, 'edBody.scrollTop') > 30); pg.wait_for_timeout(300)
        ev(pg, 'edBody.scrollTop = 600'); pg.evaluate("kmGlide(0, .26)"); pg.keyboard.press('Shift'); check('a key too', ev(pg, '!kmGl.raf')); pg.mouse.move(1300, 860)
        # the caret
        ev(pg, "(ta.setSelectionRange(starts[RAIL.list[3].a + 1], starts[RAIL.list[3].a + 1]), draw())"); check('the current one goes after the caret', ev(pg, 'RP.cur') == 3 and [x['i'] for x in rows() if x['cur']] == [3]); ev(pg, 'edBody.scrollTop = 700'); pg.wait_for_timeout(150); check('a scroll does not change it', ev(pg, 'RP.cur') == 3)
        key(pg, 'Escape'); check('Esc does not close it', ev(pg, 'RP.shown')); still_()
        # a scroll writes nothing but the thread
        ev(pg, '(edBody.scrollTop = 100, draw())'); still_()
        w = pg.evaluate("""async () => { let n = 0, x = 0; const o = new MutationObserver(l => { for (const m of l) m.target.closest && m.target.closest('#kmThread') ? x++ : n++; }); o.observe($('kmDial'), { subtree: true, attributes: true, childList: true, characterData: true }); for (let i = 0; i < 20; i++) { edBody.scrollTop += i < 10 ? 12 : -12; await new Promise(r => setTimeout(r, 30)); } o.disconnect(); return [n, x]; }""".replace('$(', G + '('))
        check('a scroll of the code: no row is touched, the thread is', w[0] == 0 and w[1] > 0, w)
        f0 = ev(pg, '__raf'); pg.wait_for_timeout(3000); f1 = ev(pg, '__raf')
        if f1 != f0: pg.wait_for_timeout(3000); f0 = f1 = 0; f0 = ev(pg, '__raf'); pg.wait_for_timeout(3000); f1 = ev(pg, '__raf')
        check('at rest no frame, no motion', f0 == f1 and ev(pg, "!$('kmDial').getAnimations({ subtree: true }).some(a => a.playState === 'running')"), [f0, f1])

        # the code outside of it goes pale
        open_file(pg, 'pale.ts'); waits(pg, 'RP.list && RP.list.length === 40', 'the long file'); still_(); ev(pg, '(() => { while (RAIL.on !== 1) railToggle(); })()')
        MASK = "(() => { const c = getComputedStyle(hl), n = k => parseFloat(c.getPropertyValue(k)), o = RP.list[RP.cur]; return [n('--kda') - rowOf(o.a) * LH, n('--kdb') - (rowOf(o.b) + 1) * LH, n('--kdt') - hlTop * LH, n('--kdw'), c.maskImage.startsWith('linear-gradient'), edIn.classList.contains('km-dim')]; })()"
        ev(pg, "(ta.setSelectionRange(starts[RAIL.list[0].a], starts[RAIL.list[0].a]), draw())"); waits(pg, '!hl.getAnimations().length', 'the edges'); m = ev(pg, MASK); check('the mask: from the first to the last line of the current one, .42', m == [0, 0, 0, .42, True, True], m)
        check('the rows are not dimmed twice, no frame', ev(pg, "[...hl.querySelectorAll('.l.dm > span')].length > 9 && [...hl.querySelectorAll('.l.dm > span')].every(e => getComputedStyle(e).opacity === '1') && getComputedStyle(rlBox).display === 'none'"))
        ev(pg, "(ta.setSelectionRange(starts[RAIL.list[1].a], starts[RAIL.list[1].a]), draw())"); pg.wait_for_timeout(120); a = ev(pg, MASK); waits(pg, '!hl.getAnimations().length', 'the edges'); b = ev(pg, MASK); check('to another function the edges go', a[0] < 0 and b[:3] == [0, 0, 0], [a, b])
        pg.focus('#ta'); ev(pg, 'kmDm.writes = 0'); pg.keyboard.press('ArrowDown'); ev(pg, 'draw()'); check('a step of the caret inside it: nothing is written', ev(pg, 'kmDm.writes') == 0); pg.keyboard.press('End'); pg.keyboard.press('Enter'); ev(pg, 'draw()'); b = ev(pg, MASK); check('Enter: the edge stands at its line at once', b[:3] == [0, 0, 0] and ev(pg, 'kmDm.writes') == 1, [b, ev(pg, 'kmDm.writes')]); pg.keyboard.press('Meta+z'); pg.wait_for_timeout(400)
        ev(pg, 'kmDm.writes = 0'); w = pg.evaluate("async () => { edBody.scrollTop = 0; draw(); kmDm.writes = 0; let bl = 0, t = hlTop; for (let i = 0; i < 40; i++) { edBody.scrollTop += LH; draw(); if (hlTop !== t) { t = hlTop; bl++; } } return [kmDm.writes, bl, edBody.scrollTop, LH]; }"); b = ev(pg, MASK); check('a scroll: one number for a block of 16 lines', w[0] == w[1] > 0 and b[:3] == [0, 0, 0] and not ev(pg, "hl.getAnimations().length"), [w, b])
        check('the top of the screen is out of it: its headers go pale', ev(pg, "(edBody.scrollTop = (RAIL.list[5].a + 4) * LH + edPad, draw(), !stick.hidden && stick.classList.contains('km-lo'))")); check('  in it: bright', ev(pg, "(edBody.scrollTop = (RAIL.list[1].a + 4) * LH + edPad, draw(), !stick.hidden && !stick.classList.contains('km-lo'))")); ev(pg, '(edBody.scrollTop = 0, draw())')
        ev(pg, "(cur.dg = { text: ta.value, mtime: 0, ts: [{ line: 2, col: 3, endLine: 2, endCol: 9, sev: 'error', code: '1', msg: 'x' }], lint: [], edit: -1, at: 0, by: null }, dgIndex(cur.dg), draw())"); q = ev(pg, "(() => { const s = hl.querySelector('.sp-u'), r = s.getBoundingClientRect(), h = hl.getBoundingClientRect(), m = getComputedStyle(hl).maskPosition.split(',').pop().trim(); return [getComputedStyle(hl).maskImage.split('linear-gradient').length - 1, m, r.x - h.x, (r.y + r.height / 2) - h.y]; })()")
        check('the stroke of an error outside keeps its strength: a window in the mask', q[0] == 2 and abs(float(q[1].split()[0][:-2]) - q[2] + 4) < .2 and abs(float(re.findall(r'-?[\d.]+', q[1])[1]) - q[3] - 6.5) < .6, q); ev(pg, "(cur.dg = null, draw())")
        ev(pg, "(ta.focus(), ta.setSelectionRange(starts[1] + 2, starts[1] + 3), draw())"); key(pg, 'Meta+f'); ok = waits(pg, '!!pkHook', 'the search over the code', 3) ; check('the search over the code has it: no mask', ok and waits(pg, "getComputedStyle(hl).maskImage === 'none'", 'off'), ev(pg, "[!!pkHook, $('peek').hidden, pk.view]")); key(pg, 'Escape'); key(pg, 'Escape'); waits(pg, "!pkHook && $('peek').hidden", 'closed'); ev(pg, 'draw()'); check('  and back', seen() and ev(pg, MASK)[5])
        pg.keyboard.press('Alt+s'); check('closed: no mask at once, «подсветка» as it was', ev(pg, "getComputedStyle(hl).maskImage === 'none' && !hl.style.getPropertyValue('--kda')")); pg.keyboard.press('Alt+s'); seen(); pg.mouse.move(1300, 860)

        # 60 functions
        open_file(pg, 'many.ts'); waits(pg, 'RP.list && RP.list.length === 60', 'the other file'); still_(); e = ends(); cx, cy, R = rim(); k = sorted(e); gap = [(e[a][2] - e[b][2]) * R for a, b in zip(k, k[1:])]
        check('60 functions: 18 px along the rim, the first at 172', max(abs(g - 18) for g in gap) < .1 and abs(e[0][2] - place(172)[2]) < .001, [min(gap), max(gap)])
        check('only the rows on the screen are in the document', 30 < len(k) <= 41, len(k))
        r = rows(); pg.mouse.move(*r[5]['nm']); s = ev(pg, 'edBody.scrollTop'); pg.evaluate("window.__n = [0, 0]; new MutationObserver(l => l.forEach(m => m.type === 'attributes' && !m.target.closest('#kmThread') ? m.target.tagName === 'BUTTON' ? __n[1]++ : __n[0]++ : 0)).observe(document.getElementById('kmDial'), { subtree: true, attributes: true })"); pg.mouse.wheel(0, 9); pg.wait_for_timeout(200)
        e2 = ends(); check('the wheel turns it, the code stands', abs((e2[5][2] - e[5][2]) * R - 9) < .1 and ev(pg, 'edBody.scrollTop') == s, (e2[5][2] - e[5][2]) * R); w = ev(pg, '__n'); check('  by one transform', w[0] in (1, 2) and w[1] <= 8 * w[0], w)
        pg.mouse.wheel(0, 5000); pg.wait_for_timeout(200); e = ends(); check('to the last one, at H − 150', 59 in e and abs(e[59][2] - place(750)[2]) < .001 and len(e) <= 41 and 0 not in e, [len(e), max(e)]); check('the current one is turned away: no thread', ev(pg, "getComputedStyle($('kmThread')).visibility") == 'hidden')
        q = next(x for x in rows() if x['i'] == 55)['nm']; check('a row there takes the mouse', pg.evaluate(HIT, q) == '55'); pg.mouse.click(*q); still_(); check('  and the click', ev(pg, 'caret()[0] === RAIL.list[55].a && RP.cur === 55') and ev(pg, "getComputedStyle($('kmThread')).visibility") == 'visible')
        ev(pg, "(ta.setSelectionRange(0, 0), draw())"); e = ends(); check('the caret far away: the dial turns to its function', 0 in e and abs(e[0][2] - place(172)[2]) < .001, sorted(e)[:3]); pg.mouse.move(1300, 860)

        # the wings and the buttons over long names
        open_file(pg, 'wide.ts'); waits(pg, 'RP.list && RP.list.length === 13', 'the third file')
        for w_, h_ in ((1440, 900), (1100, 700), (1920, 1080)):
            pg.set_viewport_size({'width': w_, 'height': h_}); waits(pg, f'W === {w_} && H === {h_}', 'the size'); pg.wait_for_timeout(900); r = rows()
            check(f'{w_}×{h_}: the wings and the buttons take the mouse', waits(pg, f'({WINGS})()', 'the wings')); st = min(42, (h_ - 322) / 12); e = ends(); check('  the rows are in their places', len(r) == 13 and max(math.dist(e[j][:2], place(172 + j * st)[:2]) for j in e) < .3)
            out = ev(pg, "[...document.querySelectorAll('#kmDial u')].map(u => { const b = u.parentNode, m = new DOMMatrix(getComputedStyle(b).transform), [cx, cy] = kmRim(), p = m.transformPoint(new DOMPoint(-b.offsetWidth, 0)), x = cx + p.x, y = cy + p.y; return [Math.hypot(x - 89, y - 76) > 62, x > 20, y < H - 84]; }).every(v => v.every(Boolean))"); check('  a long name is cut before the butterfly, the window and the buttons', out and any(x['cut'] for x in r), [x['w'] for x in r])
            check('  each row: its number, name and lens', all(pg.evaluate(HIT, x[p]) == str(x['i']) for x in (r[0], r[6], r[12]) for p in ('nu', 'nm', 'pt')))
        pg.set_viewport_size({'width': 1440, 'height': 900}); waits(pg, 'W === 1440 && H === 900', 'the size'); pg.wait_for_timeout(700)
        # what stands in its place
        open_file(pg, 'plain.txt'); check('a file without functions: nothing', waits(pg, "!RP.shown && $('kmDial').hidden", 'hidden')); open_file(pg, 'note.ts'); check('back with the other file', seen())
        key(pg, 'Meta+g'); check('the tree of files closes it: no thread, no mask, no wheel', waits(pg, "oc.on && !RP.shown && !RAIL.mm && $('kmDial').hidden && !KM_D.held && getComputedStyle(hl).maskImage === 'none' && !kmTh.raf && !document.querySelector('#kmDial button')", 'aside'))
        pg.evaluate("kmGo('fun')"); check('the functions from the tree: the sheet is on its way back, the end of the thread is at its place', ev(pg, "!oc.on && RP.shown") and seen()); pg.wait_for_timeout(900); still_(); t = T(); check('  at the edge of the code', abs(t[2] - t[4]) < .6, t)
        ev(pg, "peekOpen('proj')"); check('the search: it steps aside', waits(pg, "!RP.shown && $('kmDial').hidden && !kmDm.on", 'aside')); ev(pg, 'peekClose()'); check('  and comes back', waits(pg, 'RP.shown', 'back') and seen())
        key(pg, 'Meta+e'); check('the code over the whole window: the tree', waits(pg, "edFull && RP.shown && rpView === RP_TREE && $('kmDial').hidden", 'the tree')); key(pg, 'Meta+e'); check('  and the dial again', waits(pg, '!edFull', 'the field') and seen())
        pg.keyboard.press('Alt+s'); check('Alt+S closes it at once', ev(pg, "!RP.shown && $('kmDial').hidden && !document.querySelector('#kmDial button')")); pg.keyboard.press('Alt+s'); seen()
    ev(pg, 'setTheme(0)'); check('an old theme again: the tree with its fan', waits(pg, "RP.shown && rpView === RP_TREE && rpEl.isConnected && $('kmDial').hidden && RC.draws > 0", 'the tree'))
    stop(srv)
done('kamin_dial')
