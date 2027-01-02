# «камин»: two themes, «светлая камин» and «тёмная камин» (js/kamin/, css/kamin/kamin.css). Their names and marks; no mark and no canvas of theirs in the other fifteen; at rest no frame
# of the scene and no tick of the green line; the folder tree learns of a changed file without frames; there and back an old theme is what it was; the paper (the two discs, the rib,
# the strand) is drawn once for a theme and a size, and a scroll moves nothing but the two transforms of the strand.
#   python3 .claude/tests/kamin.py        (KAMIN_SHOTS=<folder>: also kamin-light.png, kamin-dark.png, 1440 × 900)
from beacon_test import *

# what fires by itself: requestAnimationFrame, and the timers by their delay
COUNT = """(() => { const c = window.__c = { raf: 0, t: {} }, r = requestAnimationFrame.bind(window); window.requestAnimationFrame = f => r(ms => { c.raf++; f(ms); });
  for (const k of ['setTimeout', 'setInterval']) { const real = window[k].bind(window); window[k] = (f, ms, ...a) => real(typeof f !== 'function' ? f : (...x) => { c.t[ms | 0] = (c.t[ms | 0] || 0) + 1; return f(...x); }, ms, ...a); } })()"""
MARK = "document.documentElement.dataset.kamin || ''"
RECTS = "['.ed', '#tabs', '#map', '#term', '#tag', '#strip', '#stick', '#ringName'].map(s => { const e = document.querySelector(s), r = e && e.getBoundingClientRect(); return r ? [s, r.left, r.top, r.width, r.height].join() : s; })"
CANV = "['gl', 'own', 'dg', 'hud', 'fl'].map(i => { const c = $(i); return [i, c.width, c.height, getComputedStyle(c).display].join(); })"
ON = lambda n: f"setTheme(THEMES.findIndex(t => t[0] === '{n}'))"
L, D = 'светлая камин', 'тёмная камин'

d = project({'long.ts': ''.join(f'export const v{i} = {i}; // line {i}\n' for i in range(600)), 'b.ts': 'const b = 1;\n', 'src/c.ts': 'const c = 1;\n'}, git=True)
open(os.path.join(d, 'b.ts'), 'a').write('// changed\n')
BIN = build()
with browser() as br:
    srv = start(BIN, d, cwd=REPO); pg = page(br, srv.url, COUNT); ready(pg); open_file(pg, 'long.ts'); wait(pg, 'rd.lay && rd.chg.length === 1', 'the radar')
    names = ev(pg, 'THEMES.map(t => t[0])'); check('the two themes stand at the end of the list', len(names) == 17 and names[15:] == [L, D], names)
    if L not in names: done('kamin')

    # ---- the other fifteen ----
    bad = []
    for i in range(15):
        ev(pg, f'setTheme({i})'); time.sleep(.08)
        if ev(pg, MARK) or ev(pg, "getComputedStyle($('km')).display !== 'none' || [...$('km').querySelectorAll('canvas')].some(c => c.width)"): bad.append(names[i])
    check('no mark, no layer and no canvas of «камин» in the other themes', not bad, bad)
    css = ev(pg, "(setTheme(11), $('lightCss').textContent)"); check('the light twins of the old themes know nothing of «камин»', 'kamin' not in css and '#km' not in css)
    src = re.sub(r'/\*.*?\*/', '', open(os.path.join(REPO, 'web/css/kamin/kamin.css')).read(), flags=re.S)
    sels = [s.strip() for s in re.findall(r'([^{}]+)\{[^{}]*\}', re.sub(r'@keyframes [\w-]+ \{(?:[^{}]*\{[^{}]*\})*\s*\}', '', re.sub(r'@media[^{]*\{', '', src)))]
    check('every rule of kamin.css is for «камин» alone, but for the first, which hides the layer', sels[0].startswith('#km') and all(p.strip().startswith('html[data-kamin') for s in sels[1:] for p in re.split(r',(?![^(]*\))', s)), [s for s in sels[1:] if not s.startswith('html[data-kamin')])

    # ---- there and back ----
    for old in (0, 9, 11):
        ev(pg, f'setTheme({old})'); time.sleep(.5); a = ev(pg, RECTS), ev(pg, CANV), ev(pg, "document.documentElement.style.cssText")
        for n in (L, D): ev(pg, ON(n)); time.sleep(.3)
        ev(pg, f'setTheme({old})'); time.sleep(.5); b = ev(pg, RECTS), ev(pg, CANV), ev(pg, "document.documentElement.style.cssText")
        check(f'«{names[old]}» after «камин» is what it was', a == b, [x for p, q in zip(a, b) for x in zip(p, q) if x[0] != x[1]][:3])
        f = ev(pg, 'new Promise(r => { let n = 0; const f = drawFrame; drawFrame = ms => { n++; f(ms); }; setTimeout(() => { drawFrame = f; r(n); }, 1500); })'); check('and its frames run again', f >= 2, f)

    # ---- the marks and the rest ----
    for n, kind, title in ((L, 'light', 'светлая'), (D, 'dark', 'тёмная')):
        ev(pg, ON(n)); time.sleep(.3)
        check(f'«{n}»: its marks', ev(pg, MARK) == kind and ev(pg, "document.documentElement.hasAttribute('data-light')") == (kind == 'light') and ev(pg, "'own' in document.documentElement.dataset"))
        check('its name in the switch is without «камин», it is kept whole', ev(pg, "$('themeBtn').querySelector('b').textContent") == title and ev(pg, "JSON.parse(localStorage.getItem('beacon-theme'))") == n, ev(pg, "$('themeBtn').textContent"))
        check('the canvases of the scene are let go', ev(pg, "[hudC, flC, dgC, $('own')].every(c => !c.width && !c.height) && !words.length && !strands.length"), ev(pg, CANV))
        check('the layer of the paper and the tabs are not inverted', ev(pg, "[$('km'), $('tabs'), $('side')].every(e => getComputedStyle(e).filter === 'none')"))
        time.sleep(1.8)                                                           # the rib is drawn in 1.5 s, the ground fades in .6 s
        ev(pg, "void (window.__f = 0, window.__df = drawFrame, drawFrame = ms => { __f++; __df(ms); }, window.__w = 0, window.__mo = new MutationObserver(m => { __w += m.length; }), __mo.observe($('wake'), { subtree: true, childList: true, attributes: true }), __c.raf = 0, __c.t = {})"); time.sleep(3)
        r = ev(pg, "({ f: __f, w: __w, raf: __c.raf, t: __c.t, an: document.getAnimations().filter(a => a.playState === 'running' && a.effect.getTiming().iterations === Infinity).map(a => a.animationName + ' ' + (a.effect.target.id || a.effect.target.className)) })"); ev(pg, 'void (drawFrame = __df, __mo.disconnect())')
        check('3 s at rest: no frame, no tick of the green line or of the letter on the ring', r['f'] == 0 and r['raf'] == 0 and r['w'] == 0 and '85' not in r['t'] and ev(pg, 'rnSpinT === 0'), r)
        check('and no endless animation', not r['an'], r['an'])
    ev(pg, 'setTheme(8)'); ev(pg, "void (boltF = .5, hl.style.filter = 'brightness(1.1)')"); ev(pg, ON(D)); time.sleep(.2)
    check('out of the storm in the middle of a strike: the code has no light of it left', ev(pg, "hl.style.filter === ''"))

    # ---- the sparks go by frames of their own, and end ----
    ev(pg, "void (fx.pend.n = 4, fxWant())"); time.sleep(.1); live = ev(pg, 'fx.raf || !fx.live'); ok = waits(pg, '!fx.live && !fx.raf', 'the sparks to end', 6); check('sparks live and die without the scene', bool(live) and ok)

    # ---- the folder tree without the frames of the scene ----
    ev(pg, 'void ocOpen()')
    time.sleep(.8); was = ev(pg, 'oc.st.size'); open(os.path.join(d, 'src/c.ts'), 'a').write('// changed\n')
    ev(pg, "emit('repo:files')") if not waits(pg, 'rd.chg.length === 2', 'the change', 5) else None
    check('the folder tree sees a file changed meanwhile', ev(pg, 'oc.on') and waits(pg, f'oc.st.size > {was} && oc.chgRef === rd.chg', 'the tree', 5), (was, ev(pg, 'oc.st.size')))
    ev(pg, ON(L)); time.sleep(.2); check('and takes the colours of the other theme', ev(pg, 'oc.th === themeI')); key(pg, 'Escape', .6)

    # ---- the paper ----
    ev(pg, "void (window.__b = 0, window.__k = kmBuild, kmBuild = () => { __b++; __k(); })")
    ev(pg, ON(D)); one = ev(pg, '__b'); ev(pg, ON(L)); two = ev(pg, '__b'); resize(pg, 1300, 860); time.sleep(.6); three = ev(pg, '__b'); resize(pg, 1440, 900); time.sleep(.6)
    check('one drawing for a theme, one for a size', (one, two, three, ev(pg, '__b')) == (1, 2, 3, 4), (one, two, three, ev(pg, '__b')))
    open_file(pg, 'b.ts'); open_file(pg, 'long.ts'); check('another file draws nothing anew', ev(pg, '__b') == 4)
    ev(pg, "void (edBody.scrollTop = 0)"); time.sleep(1.2)
    PX = "(a => { const c = $('kmDisc'), q = c.width / W, g = c.getContext('2d'); return a.map(([x, y]) => [...g.getImageData(Math.round(x * q), Math.round(y * q), 1, 1).data]); })"
    edge = ev(pg, f"(y => {{ const r = []; for (let x = 340; x < 480; x++) r.push({PX}([[x, y]])[0][3]); return 340 + r.findIndex(a => a === 255); }})"  "(450)"); top = ev(pg, f"(y => {{ const r = []; for (let x = 340; x < 480; x++) r.push({PX}([[x, y]])[0][3]); return 340 + r.findIndex(a => a === 255); }})" "(1)")
    check('the big disc: its edge at 366 in the middle of the height, at 451 at the top', abs(edge - 366) <= 1 and abs(top - 451) <= 2, (edge, top))
    # a scroll: what changes in the layer of the paper
    ev(pg, "void (window.__m = [], new MutationObserver(l => l.forEach(m => __m.push([m.target.id || m.target.tagName + ' in ' + m.target.parentElement.id, m.attributeName || m.type].join(' ')))).observe($('km'), { subtree: true, childList: true, attributes: true }), window.__p = 0, ['stroke', 'fill', 'fillRect', 'drawImage', 'clearRect'].forEach(k => { const f = CanvasRenderingContext2D.prototype[k]; CanvasRenderingContext2D.prototype[k] = function () { if (this.canvas.closest('#km')) __p++; return f.apply(this, arguments); }; }))")
    SC_AT = "[(edBody.scrollTop / (edBody.scrollHeight - edBody.clientHeight)), kmAt(), new DOMMatrix(getComputedStyle($('kmFire')).transform).e + $('kmFire').offsetWidth / 2, new DOMMatrix(getComputedStyle($('kmFire').firstElementChild).transform).e + new DOMMatrix(getComputedStyle($('kmFire')).transform).e]"
    at = [ev(pg, SC_AT)]
    ev(pg, 'void (edBody.scrollTop = edBody.scrollHeight)'); time.sleep(.12); mid = ev(pg, SC_AT); time.sleep(1); at.append(ev(pg, SC_AT))
    ev(pg, 'void (edBody.scrollTop = edBody.scrollHeight / 2)'); time.sleep(1.1); at.append(ev(pg, SC_AT))
    check('the place in the file is the share of the scroll', all(abs(a[0] - a[1]) < .004 for a in at), at)
    check('the fire: at 566 at the top of the file, at 1347 at its end', abs(at[0][2] - 566) < 2 and abs(at[1][2] - 1347) < 2, at)
    check('on the way: the window moves, the threads in it stand', 566 < mid[2] < 1346 and abs(mid[3]) < .1, mid)
    m = ev(pg, '__m'); check('a scroll changes two transforms and draws on no canvas', set(m) == {'kmFire style', 'CANVAS in kmFire style'} and ev(pg, '__p') == 0 and ev(pg, '__b') == 4, (sorted(set(m)), ev(pg, '__p')))
    if os.environ.get('KAMIN_SHOTS'):
        for n, k in ((L, 'light'), (D, 'dark')):
            ev(pg, ON(n)); ev(pg, 'void (edBody.scrollTop = 0)'); time.sleep(2.2); pg.screenshot(path=os.path.join(os.environ['KAMIN_SHOTS'], f'kamin-{k}.png'))
            ev(pg, 'void (edBody.scrollTop = edBody.scrollHeight)'); time.sleep(1.4); pg.screenshot(path=os.path.join(os.environ['KAMIN_SHOTS'], f'kamin-{k}-end.png'))
    resize(pg, 820, 900); time.sleep(.6); check('a narrow window: no strand, no error', ev(pg, "$('kmPen').width === 0")); resize(pg, 1440, 900); time.sleep(.6)
    pg.reload(); ready(pg); check('after a reload: the theme from the start', ev(pg, MARK) != '' and ev(pg, "$('kmDisc').width > 0 && $('themeBtn').querySelector('b').textContent.length < 9"))
    check('no errors', not pg.errs, pg.errs[:3])

    pg.context.close(); time.sleep(.5)                                            # one window at a time: the server lets in the next one
    ctx = br.new_context(viewport={'width': 1440, 'height': 900}, reduced_motion='reduce'); ctx.add_init_script(INIT); give(ctx, srv.url); p2 = ctx.new_page(); p2.goto(origin(srv.url) + '/'); ready(p2); time.sleep(1.2); ready(p2); ev(p2, ON(L))   # the settings of the machine come after the first connection and load the page once more
    check('less motion: nothing of the paper is animated', ev(p2, "document.getAnimations().filter(a => a.effect.target.closest('#km')).length") == 0 and ev(p2, "['kmFire', 'kmL'].every(i => parseFloat(getComputedStyle($(i)).transitionDuration) === 0)")); ctx.close(); stop(srv)
done('kamin')
