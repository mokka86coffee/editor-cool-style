# The pocket in «камин» (js/kamin/pocket.js, css/kamin/pocket.css), «прорезь»: the places and the sizes by the mock-up; Alt+A, the pin, Delete and the drag on elements that live on; nine cards in three columns,
# the plate and the gauges free; put away and shown; reload, another size of the window and of the code; the other themes and the whole window have the old look; at rest nothing runs, the wheel writes nothing.
#   python3 .claude/tests/kamin_pocket.py        (KP_COST=1: also the cost of a step of the wheel without cards and with nine)
import json
from beacon_test import *
ON = lambda n: f"setTheme(THEMES.findIndex(t => t[0] === '{n}'))"
L, D = 'светлая камин', 'тёмная камин'
A = ['const title = useMemo(() => {', "  const first = text.split('\\n')[0].trim();", "  return note.title || first;", '}, [note.title, text]);']
B = ['export async function retry(run, times) {', '  for (let n = 1; ; n++) {', '    try {', '      return await run();', '    } catch (error) {', '      if (n === times) throw error;', '      await wait(n * 200);', '    }', '  }', '}', '// end']
C = ['.card {', '  padding: 21px;', '  color: red;', '}']
DEEP = 'web/with/a/very/long/way/of/many/folders/down/to/the/file/that/is/looked/for/and/still/further'
F = project({'src/ui/card/NoteCard.tsx': '\n'.join(['// head', *['  ' + l for l in A], *[f'const v{i} = {i}; // line of the long file' for i in range(5000)]]) + '\n',
             'src/lib/retry.ts': '\n'.join(B) + '\n', 'src/ui/card/card.css': '\n'.join(C) + '\n', DEEP + '/end.ts': 'let one = 1;\n'})
R = "[...pocket.cards].map(c => { const r = c.el.getBoundingClientRect(); return [r.left, r.top, r.width, r.height].map(v => +v.toFixed(1)); })"
COUNT = "window.__raf = 0; { const f = window.requestAnimationFrame; window.requestAnimationFrame = c => { __raf++; return f.call(window, c); }; }"
near = lambda a, b, d=1: abs(a - b) <= d
H = tempfile.mkdtemp(prefix='home-', dir=TMP)
def put(pg, f, a, b, c0=0): open_file(pg, f); ev(pg, f"(ta.focus(), ta.setSelectionRange(starts[{a}] + {c0}, starts[{b} + 1] - 1), 0)"); key(pg, 'Alt+a', .05)
def calm(pg): wait(pg, "pocketEl.getAnimations({ subtree: true }).length === 0", 'the cards to stand', 8); time.sleep(.1)
def head(pg, i): return ev(pg, f"(r => [r.left + 4, r.top + 8])(pocket.cards[{i}].el.querySelector('.kph b').getBoundingClientRect())")
def column(rs, W=1440, top=130):                                               # one column: the right edge, the top, 21 between
    y = top
    for l, t, w, h in rs:
        if not (near(l + w, W - 262) and near(t, y)): return False
        y += h + 21
    return True

with browser() as br:
    srv = start(build(), F, cwd=REPO, home=H); pg = page(br, srv.url, COUNT); ready(pg); pg.set_viewport_size({'width': 1440, 'height': 900}); ev(pg, "lsSet('beacon-sidepin', 0)"); ev(pg, 'tm.on && termToggle(false)'); ev(pg, ON(L)); wait(pg, 'pocket.loaded', 'the pocket')
    for i in range(3): ev(pg, f'setSize({i})'); time.sleep(.3); i == 2 or ev(pg, "getComputedStyle($('hl')).fontSize") != '11px' or ev(pg, f'window.__s = {i}')
    ev(pg, 'setSize(__s)'); time.sleep(.3)                                     # 11 px, the letters of the mock-up
    put(pg, 'NoteCard.tsx', 1, 4, 1); time.sleep(.7); put(pg, 'retry.ts', 0, 10); time.sleep(.7); calm(pg); ev(pg, "(window.__e = pocket.cards.map(c => c.el), 0)"); r0 = ev(pg, R)
    put(pg, 'card.css', 0, 3)
    an = ev(pg, "pocket.cards[2].el.getAnimations().map(a => [a.animationName || a.transitionProperty, a.effect.getTiming().duration, a.effect.getKeyframes()[0].translate])"); mv = ev(pg, "__e.map(e => e.getAnimations().length)")
    check('Alt+A: the new card comes in from 34 px at the right in .5 s, no way from the corner; the others stand', an == [['kpin', 500, '34px']] and mv == [0, 0] and ev(pg, R)[:2] == r0, [an, mv, r0, ev(pg, R)])
    time.sleep(.8); rs = ev(pg, R)
    check('the elements of the cards already there are the same', ev(pg, "__e.every((e, i) => e === pocket.cards[i].el && e.isConnected)"))
    check('the column: the right edges at W − 262, the top at 130, 21 between', column(rs), rs)
    check('the sizes: 4 lines are 155 high, 11 lines 281, 155; the narrow one 210 wide', near(rs[0][3], 155) and near(rs[1][3], 281) and near(rs[2][3], 155) and near(rs[2][2], 210), rs)
    st = ev(pg, "(() => { const q = s => getComputedStyle(pocket.cards[0].el.querySelector(s)), c = getComputedStyle(pocket.cards[0].el); return [c.padding, c.borderRadius, c.backdropFilter, (c.boxShadow.match(/inset/g) || []).length, c.backgroundImage.includes('215deg'), ...['em', '.kph b', 'u', '.kpw', 'pre'].map(s => q(s).fontSize + '/' + q(s).lineHeight + ' ' + q(s).color)]; })()")
    check('the hollow and the letters, light', st == ['16px 22px 19px 27px', '19px', 'none', 2, True, '12px/20px rgb(184, 68, 0)', '15px/20px rgb(29, 32, 34)', '11px/20px rgb(136, 141, 145)', '11px/17px rgb(136, 141, 145)', '11px/18px rgb(29, 32, 34)'], st)
    tx = ev(pg, "pocket.cards.map(c => ['em', '.kph b', 'u', '.kpw span', '.kpw b', '.kpw i'].map(s => c.el.querySelector(s).textContent))")
    check('the head: the number, the title, the lines, the path and the line', tx[0] == ['1', 'title', '4 строки', 'src/ui/card/', 'NoteCard.tsx', '2'] and tx[1][:3] == ['2', 'retry', '11 строк'], tx)
    check('the indent of the first line is whole', ev(pg, "pocket.cards[0].el.querySelector('pre').textContent") == '\n'.join(A))
    sl = ev(pg, "(r => [r.left, r.width, r.height])(pocket.cards[0].el.querySelector('.kps').getBoundingClientRect())"); check('the slit: 11 px at the left edge, the height of the card', near(sl[0], rs[0][0], .1) and near(sl[1], 11, .1) and near(sl[2], rs[0][3], .1), sl)
    # ---- rest ----
    pg.mouse.move(600, 895); time.sleep(1.5); n0 = ev(pg, '__raf'); time.sleep(3); n1 = ev(pg, '__raf')
    check('at rest: no frame in 3 s, no animation in the pocket', n1 == n0 and ev(pg, "pocketEl.getAnimations({ subtree: true }).length") == 0, [n0, n1])
    # ---- the pin: the same element, Delete works with the mouse left where it is ----
    ev(pg, "document.activeElement.blur()"); pg.locator('.kpc').nth(1).locator('button').click(); time.sleep(.05)
    pa = ev(pg, "pocket.cards[1].el.querySelector('.kp1').getAnimations().map(a => [a.transitionProperty, a.effect.getTiming().duration])"); time.sleep(.5)
    check('the pin: the bead grows in .3 s, the card is the same and stands', pa == [['transform', 300]] and ev(pg, "pocket.cards[1].pin && pocket.cards[1].el === __e[1] && __e[1].classList.contains('pin')") and ev(pg, R) == rs, pa)
    check('the card under the mouse is still the one', ev(pg, "pocket.hov === pocket.cards[1]")); pg.locator('.kpc').nth(1).locator('button').click(); time.sleep(.4)
    # ---- Delete ----
    pg.mouse.move(*head(pg, 0)); time.sleep(.1); ev(pg, "(window.__e = pocket.cards.map(c => c.el), document.activeElement.blur(), 0)"); pg.keyboard.press('Delete')
    dl = ev(pg, "[pocket.cards.length, __e[0].isConnected && __e[0].classList.contains('gone'), __e[1].getAnimations().map(a => a.transitionProperty + a.effect.getTiming().duration).join(), __e[1].querySelector('em').textContent, pocket.cards[0].el === __e[1]]")
    check('Delete: out of the pocket at once; it fades while the others go up', dl == [2, True, 'transform500', '1', True], dl)
    time.sleep(.9); rs = ev(pg, R); check('the column has closed up, the faded one is off the page', column(rs) and len(rs) == 2 and not ev(pg, "__e[0].isConnected") and ev(pg, "pocketEl.children.length") == 2, rs)
    # ---- the drag ----
    p = head(pg, 0); pg.mouse.move(*p); pg.mouse.down(); pg.mouse.move(p[0] - 30, p[1] + 20, steps=4); torn = ev(pg, "[__e[2].getAnimations().length, getComputedStyle(__e[1]).opacity, getComputedStyle(__e[1]).transitionDuration]")
    ev(pg, '(pocketPaint(), 0)'); pg.mouse.move(p[0] - 120, p[1] + 60, steps=4); time.sleep(.8); mid = ev(pg, R)
    check('torn off: the others close up at once; it goes with the mouse, also after a repaint', torn[0] == 1 and torn[1:] == ['0.94', '0s'] and near(mid[1][1], 130) and near(mid[0][0], rs[0][0] - 120) and near(mid[0][1], rs[0][1] + 60), [torn, mid])
    pg.mouse.up(); time.sleep(.7); rd = ev(pg, R); check('dropped: it stays there, a whole px', near(rd[0][0], mid[0][0]) and near(rd[0][1], mid[0][1]) and ev(pg, "pocket.cards[0].el === __e[1] && /^translate\\(-?\\d+px, \\d+px\\)$/.test(__e[1].style.transform)"), rd)
    pg.mouse.move(600, 895); open_file(pg, 'NoteCard.tsx'); pg.locator('.kpc').nth(0).locator('.kph b').dblclick(); check('a double click on the head: to its place', waits(pg, "cur.path === 'src/lib/retry.ts' && caret()[0] === 0", 'retry.ts', 4))
    # ---- put away ----
    ev(pg, 'pocketToggle()'); time.sleep(.1); calm(pg); hid = ev(pg, "[getComputedStyle(pocketEl).opacity, getComputedStyle(pocket.cards[0].el).visibility]"); ev(pg, 'pocketToggle()'); time.sleep(.1); calm(pg)
    check('«карман»: they fade where they are and come back there', hid == ['0', 'hidden'] and ev(pg, "getComputedStyle(pocketEl).opacity") == '1' and ev(pg, R) == rd, hid)
    # ---- reload, the size of the window and of the code ----
    pg.reload(); ready(pg); wait(pg, "pocket.cards.length === 2 && pocket.cards[0].el", 'the cards'); ok = ev(pg, "pocket.cards.map(c => c.el.getAnimations().length).join()"); time.sleep(.6); rr = ev(pg, R)
    check('a reload: the cards are at their places, without the coming in', ok == '0,0' and all(near(a, b, 1.1) for x, y in zip(rr, rd) for a, b in zip(x, y)), [ok, rr, rd])
    pg.set_viewport_size({'width': 1920, 'height': 1080}); wait(pg, 'innerWidth === 1920', 'the size'); time.sleep(.2); w = ev(pg, R); check('another window: the column at once at its edge', near(w[1][0] + w[1][2], 1920 - 262) and near(w[1][1], 130), w)
    pg.set_viewport_size({'width': 1440, 'height': 900}); wait(pg, 'innerWidth === 1440', 'the size')
    ev(pg, 'pocketSet([])'); put(pg, 'retry.ts', 0, 3); put(pg, 'retry.ts', 0, 3); calm(pg); ev(pg, 'setSize(szI + 1)'); time.sleep(.4); calm(pg); w = ev(pg, R); check('another size of the code: the cards are of other sizes and still 21 apart', column(w) and w[0][3] != 155, w); ev(pg, 'setSize(szI - 1)')
    # ---- a long way, a long line ----
    ev(pg, 'pocketSet([])'); put(pg, 'end.ts', 0, 0); time.sleep(.6); q = ev(pg, "(() => { const w = pocket.cards[0].el.querySelector('.kpw'), r = w.getBoundingClientRect(), i = w.querySelector('i').getBoundingClientRect(), b = w.querySelector('b').getBoundingClientRect(); return [w.scrollWidth > w.clientWidth, i.right <= r.right + 1, b.right <= i.left, b.left > r.left, pocket.cards[0].el.offsetWidth]; })()")
    check('a long way is cut at its left: the name of the file and then the line are seen; the card is no wider for it', q == [True, True, True, True, 210], q)
    # ---- nine ----
    ev(pg, 'pocketSet([])'); open_file(pg, 'NoteCard.tsx')
    for i in range(9): ev(pg, f"(ta.focus(), ta.setSelectionRange(starts[{1 + i}], starts[{5 + i}] - 1), 0)"); key(pg, 'Alt+a', .05)
    time.sleep(.3); calm(pg); rs = ev(pg, R); cols = sorted({round(l + w) for l, t, w, h in rs})
    check('nine: three columns to the left, none under W − 262, none left of 12, none under H − 60', len(rs) == 9 and len(cols) == 3 and cols[-1] == 1178 and all(l >= 12 and t >= 130 and t + h <= 840 for l, t, w, h in rs), rs)
    fr = ev(pg, "[...document.querySelectorAll('#kmGa button')].map(b => { const r = b.getBoundingClientRect(), e = document.elementFromPoint(r.left + r.width / 2, r.top + r.height / 2); return !!e && b.contains(e) || (e ? e.id + '.' + e.className : 'none'); })"); mp = ev(pg, "(r => r.left)(kmMap.getBoundingClientRect())")
    check('the gauges are free, the plate too', len(fr) == 3 and all(f is True for f in fr) and max(l + w for l, t, w, h in rs) <= 1178.5, [fr, mp])
    # the window of the gauges is over them
    z = ev(pg, "['wx', 'coin', 'meet'].map(k => { wOpen(k); const r = +getComputedStyle($('wPop')).zIndex; wOpen(''); return r; }).concat(+getComputedStyle(pocketEl).zIndex)"); check('the windows of the gauges are over the cards', min(z[:3]) > z[3], z)
    # ---- the wheel writes nothing in the pocket ----
    ev(pg, "ta.focus()"); pg.mouse.move(600, 895); time.sleep(.3)
    n = ev(pg, "(async () => { const m = []; const o = new MutationObserver(l => m.push(...l)); o.observe(pocketEl, { subtree: true, attributes: true, childList: true, characterData: true }); for (let i = 0; i < 300; i++) { edBody.scrollTop += 40; await new Promise(r => requestAnimationFrame(r)); } const top = edBody.scrollTop; insert('q'); await new Promise(r => setTimeout(r, 200)); const n = m.length + o.takeRecords().length; o.disconnect(); return [n, top > 9000]; })()")
    check('300 steps of the code and a letter: nothing is written in the pocket', n == [0, True], n)
    if os.environ.get('KP_COST'):
        cd = pg.context.new_cdp_session(pg); cd.send('Performance.enable'); keep = "(window.__k = pocket.cards, 0)"; ev(pg, keep)
        def cost():
            ev(pg, 'edBody.scrollTop = 0'); time.sleep(.4); g = lambda: {m['name']: m['value'] for m in cd.send('Performance.getMetrics')['metrics']}; a = g()
            ev(pg, "(async () => { for (let i = 0; i < 300; i++) { edBody.scrollTop += 100; await new Promise(r => requestAnimationFrame(r)); } })()"); b = g(); return [round((b[k] - a[k]) / .3, 3) for k in ('ScriptDuration', 'RecalcStyleDuration', 'LayoutDuration')]
        for x in (1, 4):
            cd.send('Emulation.setCPUThrottlingRate', {'rate': x})
            for k in range(3): ev(pg, '(pocket.cards = [], pocketPaint(), 0)'); a = cost(); ev(pg, '(pocket.cards = __k, pocketPaint(true), 0)'); print(f'  ×{x} a step of the wheel, ms (script, styles, layout): no cards {a} = {sum(a):.2f}, nine {(b := cost())} = {sum(b):.2f}')
        cd.send('Emulation.setCPUThrottlingRate', {'rate': 1})
    # ---- the dark one, the old looks ----
    ev(pg, "(window.__e = pocket.cards.map(c => c.el), 0)"); ev(pg, ON(D)); time.sleep(.7); dk = ev(pg, "(c => [c.color, (c.boxShadow.match(/inset/g) || []).length, c.boxShadow.includes('0.75')])(getComputedStyle(__e[0]))")
    check('the dark one: its colours, the same elements', dk == ['rgb(228, 230, 232)', 1, True] and ev(pg, "__e.every((e, i) => e === pocket.cards[i].el)"), dk)
    OLD = "[pocketEl.className, pocketEl.hidden, document.querySelectorAll('#pocket > .pk-card').length, document.querySelectorAll('#pocket > .kpc').length]"
    ev(pg, 'setTheme(0)'); wait(pg, "pocketLook === POCKET_LOOK", 'the old look', 4); o = ev(pg, OLD); c = ev(pg, "(r => [innerWidth - r.right, r.top])(pocket.cards[0].el.getBoundingClientRect())"); check('another theme: the old cards at their old places, no mark of «камин»', o == ['', False, 9, 0] and near(c[0], 24) and near(c[1], 64), [o, c])
    ev(pg, ON(L)); wait(pg, "pocketLook === KM_POCKET", 'the look of «камин»', 4); time.sleep(.3); check('and back', ev(pg, OLD) == ['kpk', False, 0, 9] and near(ev(pg, R)[0][1], 130), ev(pg, OLD))
    ev(pg, 'setEdH(EDH.length)'); time.sleep(.6); o = ev(pg, OLD); ev(pg, 'setEdH(0)'); time.sleep(.6); check('the code over the whole window: the old look, and back', o == ['', False, 9, 0] and ev(pg, OLD) == ['kpk', False, 0, 9], o)
    check('console clean', not pg.errs, pg.errs)
    # ---- «less movement» ----
    pg.emulate_media(reduced_motion='reduce'); pg.reload(); ready(pg); wait(pg, "pocket.cards.length === 9 && pocketLook === KM_POCKET", 'the cards'); time.sleep(.3)
    ev(pg, "(window.__e = pocket.cards.map(c => c.el), pocketDrop(pocket.cards[0]), 0)"); check('«less movement»: gone at once, the column at once', ev(pg, "!__e[0].isConnected && pocketEl.getAnimations({ subtree: true }).length === 0") and near(ev(pg, R)[0][1], 130)); stop(srv)
done('kamin_pocket')
