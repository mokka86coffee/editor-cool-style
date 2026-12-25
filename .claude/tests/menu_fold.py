# The menu of settings on the left is folded into a small star (js/scene/sidemenu.js, css/side.css): at rest its rows are not seen and take no clicks;
# the mouse on the star unfolds them, the mouse in the menu keeps them, SIDE_HOLD ms after it has left they fold again. Nothing moves: the tabs, the
# menu's box and the code window stay where they are, only the running text of the column goes up to the star. The first load ever starts unfolded.
#   python3 .claude/tests/menu_fold.py        MENU_FOLD_SHOTS=folder: pictures of both states
from beacon_test import *
import beacon_test; beacon_test.SIDE_PIN = False                             # the tests' page keeps the menu unfolded unless a test asks

fns = lambda n: ''.join(f'function name{i}(x) {{\n  return x + {i};\n}}\n' for i in range(n))
d = project({'a.ts': fns(20), 'b.ts': fns(3)}, git=True)
SEEN = "try { localStorage.setItem('beacon-sideseen', '1'); } catch (e) {};"
SPY = "window.__raf = []; window.__at = []; { const r = requestAnimationFrame.bind(window); window.requestAnimationFrame = f => { const s = new Error().stack; if (/sidemenu\\.js|sidenoise\\.js/.test(s)) __raf.push(s); return r(f); }; }"
ROWS = "[...document.querySelectorAll('#side > button, #side > .srow')].filter(r => r.offsetParent)"
LOOK = f"{ROWS}.map(r => (c => [r.id || 'srow', +c.opacity, c.visibility])(getComputedStyle(r)))"
RECTS = "JSON.stringify([...document.querySelectorAll('#tabs .tab'), $('side'), $('ed')].map(e => (r => [r.left, r.top, e.id === 'side' ? 0 : r.width, r.height])(e.getBoundingClientRect())))"   # the box of the menu is as wide as its widest row, a fit may change it
CLIP = "+dgC.dataset.clip"
OPEN = "document.documentElement.classList.contains('side-open')"
STAR = "(e => { if (!e || !e.offsetParent) return null; const c = getComputedStyle(e), r = e.querySelector('b').getBoundingClientRect(); return c.visibility === 'visible' && c.opacity === '1' ? [r.left + r.width / 2, r.top + r.height / 2, r.top, r.bottom] : null; })($('sideStar'))"
MID = "(id => { const r = $(id).getBoundingClientRect(); return [r.left + Math.min(r.width / 2, 40), r.top + r.height / 2]; })"

BIN = build()
with browser() as br:
    srv = start(BIN, d, cwd=REPO, home=tempfile.mkdtemp(prefix='home-', dir=TMP))
    pg = page(br, srv.url, SEEN + SPY); ready(pg); open_file(pg, 'a.ts'); pg.mouse.move(900, 400); time.sleep(1)
    folded = lambda: all(o == 0 and v == 'hidden' for _, o, v in ev(pg, LOOK))
    shown = lambda: all(o == 1 and v == 'visible' for _, o, v in ev(pg, LOOK))
    def soon(f, t=30):                                                          # conditions are waited for: headless under load draws a frame in seconds, and ResizeObserver and rAF come with frames
        end = time.time() + t
        while not f() and time.time() < end: time.sleep(.05)
        return f()
    def to(p): pg.mouse.move(p[0], p[1], steps=3)
    # 1. at rest
    look = ev(pg, LOOK); check('at rest every row is unseen', len(look) >= 11 and folded(), look)
    ev(pg, "(() => { $('sndBtn').classList.add('off'); $('fmtBtn').classList.add('off'); })()"); check('… the ones turned off too', soon(folded), ev(pg, LOOK))
    hit = ev(pg, f"{ROWS}.map(r => {{ const q = r.getBoundingClientRect(), e = document.elementFromPoint(q.left + q.width / 2, q.top + q.height / 2); return e && e.closest('#side > button, #side > .srow') ? r.id : ''; }}).filter(Boolean)")
    check('… and takes no clicks', hit == [], hit)
    star = ev(pg, STAR); top = ev(pg, "$('termBtn').getBoundingClientRect().top")
    check('the star is seen, in the place of the first row', bool(star) and abs(star[2] - top) <= 1, [star, top])
    if not star: stop(srv); done('menu_fold'); sys.exit(1)
    gear = ev(pg, """(() => { const b = $('sideStar').querySelector('b'), s = b.querySelectorAll('svg'), q = s[0] && s[0].getBoundingClientRect(), p = s[0] && s[0].querySelector('path');
      return {n: s.length, w: q && q.width, h: q && q.height, text: b.textContent.trim(), glow: getComputedStyle(b, '::after').content, fill: p && getComputedStyle(p).fill, subs: p && (p.getAttribute('d').match(/M/g) || []).length}; })()""")
    check('the sign is a gear: one orange svg of 16×16 with a hole, no font sign', gear == {'n': 1, 'w': 16, 'h': 16, 'text': '', 'glow': '""', 'fill': 'rgb(255, 170, 90)', 'subs': 2}, gear)
    r0, c0 = ev(pg, RECTS), ev(pg, CLIP); check('the running text starts under the star', soon(lambda: abs(ev(pg, CLIP) - ev(pg, STAR)[3] - 14) <= 1), [ev(pg, CLIP), ev(pg, STAR)]); r0, c0, star = ev(pg, RECTS), ev(pg, CLIP), ev(pg, STAR)
    over = ev(pg, f"(e => e && (e.id || e.className || e.tagName))(document.elementFromPoint({star[0]}, {star[1]}))"); print('   on the star, 20 functions:', over)
    TOP = """(() => { const s = $('sideStar'), b = s.querySelector('b'), r = b.getBoundingClientRect(), all = ['rail', 'railShade', 'railRain', 'railList'].map($).filter(Boolean), was = all.map(e => e.style.pointerEvents);
      all.forEach(e => e.style.pointerEvents = 'auto'); const e = document.elementFromPoint(r.left + r.width / 2, r.top + r.height / 2); all.forEach((e, i) => e.style.pointerEvents = was[i]);   // the canvases of the tree take no mouse: for the look at the layers they do
      let o = 1; for (let n = b; n; n = n.parentElement) o *= +getComputedStyle(n).opacity;
      const under = [...document.querySelectorAll('.rp-it .nm, .rp-it .ln, #tabs .tab')].filter(n => { const q = n.getBoundingClientRect(); return q.left < r.right && q.right > r.left && q.top < r.bottom && q.bottom > r.top; }).map(n => n.textContent);
      return {w: r.width, h: r.height, o, top: !!e && s.contains(e), under}; })()"""
    for f, n in (('b.ts', 3), ('a.ts', 20)):
        open_file(pg, f); pg.mouse.move(900, 400); wait(pg, f"RP.rows.length === {n}", 'the tree'); time.sleep(.4); q = ev(pg, TOP)
        check(f'{n} functions: the star is large, opaque, over the tree and its dark, on no name and no tab', q['w'] >= 12 and q['h'] >= 12 and q['o'] >= .8 and q['top'] and not q['under'], q)
    r0, c0, star = ev(pg, RECTS), ev(pg, CLIP), ev(pg, STAR)
    shot(pg, 'MENU_FOLD_SHOTS', 'menu-fold-rest.png')
    # 8. nothing works at rest
    n0, f0 = ev(pg, "__raf.length"), ev(pg, "sideFitRuns"); time.sleep(3)
    check('3 s at rest: no frame asked by the menu, no fit', ev(pg, "__raf.length") == n0 and ev(pg, "sideFitRuns") == f0)
    # 2. the mouse on the star
    ev(pg, "void (SIDE_HOLD = 300)"); to(star)
    check('the mouse on the star unfolds the menu', ev(pg, OPEN) and soon(shown) and not ev(pg, STAR), ev(pg, LOOK)); f1 = ev(pg, "sideFitRuns")
    check('nothing has moved', ev(pg, RECTS) == r0); low = ev(pg, "$('side').getBoundingClientRect().bottom")
    check('the running text starts under the menu', soon(lambda: abs(ev(pg, CLIP) - low - 14) <= 1), [ev(pg, CLIP), low])
    shot(pg, 'MENU_FOLD_SHOTS', 'menu-fold-open.png')
    h0 = ev(pg, "$('hlBtn').textContent"); to(ev(pg, MID + "('hlBtn')")); pg.click('#hlBtn'); check('a row takes a click', ev(pg, "$('hlBtn').textContent") != h0 or ev(pg, "localStorage.getItem('beacon-hlfn')") != '0')
    r1 = ev(pg, RECTS)                                                          # the click has changed the row's own text, the box is as wide as its rows
    # 3–4. the hold
    time.sleep(.9); check('the mouse in the menu keeps it unfolded', ev(pg, OPEN))
    ev(pg, "void (SIDE_HOLD = 60000)"); p = ev(pg, MID + "('themeBtn')"); pg.mouse.move(900, 400); counting = soon(lambda: ev(pg, "sideT") != 0); pg.mouse.move(*p)
    check('back before the time is over: the count is dropped, still unfolded', counting and soon(lambda: ev(pg, "sideT") == 0) and ev(pg, OPEN)); ev(pg, "void (SIDE_HOLD = 300)")
    ev(pg, "$('hlBtn').focus()"); f2 = ev(pg, "sideFitRuns"); ev(pg, "(__at = [], sideShut = (f => () => { f(); __at.push(performance.now()); })(sideShut), $('side').addEventListener('mouseout', () => __at = [performance.now()]), 1)"); pg.mouse.move(900, 400)
    soon(lambda: len(ev(pg, "__at")) == 2); at = ev(pg, "__at"); check('left: folded after the hold, not at once', len(at) == 2 and at[1] - at[0] >= 295, at); check('… all of it', not ev(pg, OPEN) and soon(folded) and bool(ev(pg, STAR)), ev(pg, LOOK))
    check('the focus goes from the row to the code', ev(pg, "document.activeElement.id") == 'ta', ev(pg, "document.activeElement.id"))
    check('again nothing has moved, the text is back under the star', ev(pg, RECTS) == r1 and soon(lambda: ev(pg, CLIP) == c0), [ev(pg, CLIP), c0, r1, ev(pg, RECTS)])
    check('a cycle costs one fit at most', f1 - f0 <= 1 and ev(pg, "sideFitRuns") == f2, [f0, f1, f2, ev(pg, "sideFitRuns")])
    # a row that changes at rest waits for the unfolding
    f3 = ev(pg, "sideFitRuns"); ev(pg, "void ($('pomoBtn').textContent = 'фокус 24:59 и ещё')"); time.sleep(.3); a = ev(pg, "sideFitRuns") - f3
    to(star); soon(lambda: ev(pg, "sideFitRuns") > f3); b = ev(pg, "sideFitRuns") - f3; check('a row changed at rest: no fit then, one when unfolded', (a, b) == (0, 1), [a, b])
    # the column goes out under a still mouse (the view of the errors: opacity 0, pointer-events none): the menu must still fold
    ev(pg, "void ($('side').style.cssText += ';opacity: 0; pointer-events: none')"); time.sleep(.2); pg.mouse.move(star[0] + 2, star[1])
    check('the column put out under the mouse: the menu folds', soon(lambda: not ev(pg, OPEN))); ev(pg, "(s => { s.opacity = s.pointerEvents = ''; })($('side').style)")
    # the tabs are not the menu
    pg.mouse.move(900, 400); soon(lambda: not ev(pg, OPEN)); to(ev(pg, "(r => [r.left + 30, r.top + r.height / 2])(document.querySelector('#tabs .tab').getBoundingClientRect())")); time.sleep(.2); check('the mouse on a tab does not unfold', not ev(pg, OPEN))
    # 9. where the rows are not shown at all
    pg.mouse.move(900, 400); ev(pg, "setEdH(2)"); time.sleep(.3); check('the whole window: no star', ev(pg, "document.documentElement.classList.contains('edfull') && !$('sideStar').offsetParent")); ev(pg, "setEdH(0)")
    resize(pg, 800, 700); check('a window under 860 px: no star', ev(pg, "!$('sideStar').offsetParent")); resize(pg, 1440, 900)
    check('a clean console', not pg.errs, pg.errs)
    # the first load ever
    pg.context.close(); pg = page(br, srv.url); ready(pg); check('the first load: unfolded, the key is written', ev(pg, OPEN) and soon(shown) and ev(pg, "localStorage.getItem('beacon-sideseen')") == '1', ev(pg, "[document.documentElement.className, localStorage.getItem('beacon-sideseen'), JSON.stringify(" + LOOK + ")]"))
    pg.reload(); ready(pg); check('the next one: folded', not ev(pg, OPEN) and soon(folded))
    pg.context.close(); pg = page(br, srv.url); pg.mouse.move(900, 400); check('the first load folds by itself', waits(pg, f"!{OPEN}", 'the fold', 20))
    # the place freed by the fold goes to the file tabs: 12 of them; unfolded by the mouse the list is as before and the rows stay where the star was
    pg.context.close(); names = [f't{i:02}.ts' for i in range(12)]
    for n in names: open(os.path.join(d, n), 'w').write(fns(2))
    pg = page(br, srv.url, SEEN); ready(pg)
    for n in names: open_file(pg, n)
    pg.mouse.move(900, 400); wait(pg, "document.querySelectorAll('#tabs .tab').length >= 12", 'the tabs'); time.sleep(1); ev(pg, "void (SIDE_HOLD = 300, $('tabs').scrollTop = 0)")
    SEEING = "(() => { const t = $('tabs'), r = t.getBoundingClientRect(); return { n: [...t.querySelectorAll('.tab')].filter(e => { const q = e.getBoundingClientRect(); return q.top >= r.top - 1 && q.bottom <= r.bottom + 1; }).length, max: getComputedStyle(t).maxHeight, bottom: r.bottom, over: t.scrollHeight > t.clientHeight, on: (e => { if (!e) return false; const q = e.getBoundingClientRect(); return q.top >= r.top - 1 && q.bottom <= r.bottom + 1; })(t.querySelector('.tab.on')), menu: $('termBtn').getBoundingClientRect().top, rail: JSON.stringify($('rail') && $('rail').getBoundingClientRect()) }; })()"
    a = ev(pg, SEEING); star = ev(pg, STAR); q = ev(pg, TOP); shot(pg, 'MENU_FOLD_SHOTS', 'tabs-rest.png')
    check('12 tabs, folded: the star under the list, the top element at its point', bool(star) and q['top'] and star[2] >= a['bottom'], [q, star, a])
    to(star); soon(lambda: ev(pg, OPEN)); b = ev(pg, SEEING); shot(pg, 'MENU_FOLD_SHOTS', 'tabs-open.png')
    check('folded shows more tabs than unfolded', a['n'] > b['n'] and a['max'] == '540px' and b['max'] == '360px', [a, b])
    check('unfolded: the open file\'s tab stays seen', a['on'] and b['on'], [a, b])
    check('unfolded: the list overflows and scrolls', b['over'] and ev(pg, "(t => (t.scrollTop = 999, t.scrollTop > 0 ? (t.scrollTop = 0, 1) : 0))($('tabs'))") == 1, b)
    check('… the rows are where the star was, under the pointer', abs(b['menu'] - a['menu']) <= 1, [a['menu'], b['menu']])
    covered = ev(pg, f"{ROWS}.filter(r => {{ const q = (r.matches('button') ? r : r.querySelector('button')).getBoundingClientRect(), e = document.elementFromPoint(q.left + 4, q.top + q.height / 2); return !(e && r.contains(e)); }}).map(r => r.id)")
    check('… nothing covers them', covered == [] and b['bottom'] <= b['menu'], covered)
    check('the tree of functions is not moved', a['rail'] == b['rail'], [a['rail'], b['rail']])
    pg.mouse.move(900, 400); soon(lambda: not ev(pg, OPEN)); c = ev(pg, SEEING); check('folded again: the long list is back', (c['n'], c['max'], c['menu']) == (a['n'], a['max'], a['menu']), [a, c])
    # pinned, as the other tests see it
    pg.context.close(); pg = page(br, srv.url, "localStorage.setItem('beacon-sidepin', '1');"); ready(pg); ev(pg, "void (SIDE_HOLD = 300)"); to(ev(pg, MID + "('themeBtn')")); pg.mouse.move(900, 400); time.sleep(.7)
    check('pinned: the list of tabs is as before', ev(pg, "getComputedStyle($('tabs')).maxHeight") == '360px')
    check('pinned: always unfolded, without side-open', not ev(pg, OPEN) and soon(shown) and not ev(pg, STAR)); check('a clean console there too', not pg.errs, pg.errs)
    stop(srv)
done('menu_fold')
