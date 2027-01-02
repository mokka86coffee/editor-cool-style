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
    r = ev(pg, f"(setTheme(8), boltF = .5, hl.style.filter = 'brightness(1.1)', {ON(D)}, [hl.style.filter, boltF])")       # in one go: no frame of the storm in between
    check('out of the storm in the middle of a strike: the code has no light of it left', r == ['', 0], r)

    # ---- the colours of the code: those of the mock-up, with no filter over the field ----
    ALL = "'#hl #stick #pkPrev #dfCode #rvCode #pocket #rqAnsBody'.split(' ')"
    COL = "(() => { const c = ['x', 'k', 's', 'n', 'c', 'o', 'p', 'f2', 't', 't2', 'v', 'o br'], bad = {}, out = {}; for (const w of " + ALL + ".map(s => document.querySelector(s)).filter(Boolean)) { const r = {}; for (const k of c) { const e = document.createElement('span'); e.className = k; e.textContent = 'x'; w.appendChild(e); const g = getComputedStyle(e), b = getComputedStyle(w); r[k] = [g.color, g.transform, g.fontWeight === b.fontWeight, g.letterSpacing === b.letterSpacing, g.fontStyle].join(' '); e.remove(); } out[w.id] = r; } return out; })()"
    FIRE = {L: ('rgb(29, 32, 34)', 'rgb(184, 68, 0)', 'rgb(115, 121, 126)', 'rgb(136, 141, 145)', 'rgb(255, 106, 0)'), D: ('rgb(228, 230, 232)', 'rgb(255, 145, 71)', 'rgb(150, 156, 161)', 'rgb(123, 129, 134)', 'rgb(255, 122, 26)')}
    # the strongest contrast of a piece of the screen: its commonest colour against the farthest one
    SEEN = """async b => { const i = await createImageBitmap(await (await fetch('data:image/png;base64,' + b)).blob()), c = new OffscreenCanvas(i.width, i.height), x = c.getContext('2d'); x.drawImage(i, 0, 0); const d = x.getImageData(0, 0, i.width, i.height).data, n = {};
      for (let k = 0; k < d.length; k += 4) { const q = [d[k] >> 2, d[k + 1] >> 2, d[k + 2] >> 2].join(); n[q] = (n[q] || 0) + 1; } const Y = c => { const f = v => (v /= 255) <= .03928 ? v / 12.92 : ((v + .055) / 1.055) ** 2.4; return .2126 * f(c[0]) + .7152 * f(c[1]) + .0722 * f(c[2]); };
      const g = Y(Object.entries(n).sort((a, b) => b[1] - a[1])[0][0].split(',').map(v => v * 4 + 2)); let m = 1; for (let k = 0; k < d.length; k += 4) { const y = Y([d[k], d[k + 1], d[k + 2]]); m = Math.max(m, (Math.max(y, g) + .05) / (Math.min(y, g) + .05)); } return +m.toFixed(2); }"""
    import base64
    def clear(sel):
        r = ev(pg, f"(e => {{ if (!e) return null; const r = e.getBoundingClientRect(); return {{ x: r.left, y: r.top, width: Math.min(r.width, innerWidth - r.left), height: Math.min(r.height, innerHeight - r.top) }}; }})(document.querySelector({sel!r}))")
        return pg.evaluate(SEEN, base64.b64encode(pg.screenshot(clip=r)).decode()) if r and r['width'] > 1 and r['height'] > 1 else 0
    was_syn = ev(pg, 'synI'); ev(pg, '(setTheme(0), setSyn(2))'); con = {}
    for n in (L, D):
        ev(pg, ON(n)); time.sleep(.7); x, k, s, c, car = FIRE[n]; got = ev(pg, COL)
        check(f'«{n}»: no filter over the code', ev(pg, "getComputedStyle($('ed')).filter") == 'none')
        want = {q: {'k': k, 's': s, 'n': s, 'c': c}.get(q, x) + ' none true true normal' for q in got['hl']}; bad = {w: {q: v for q, v in r.items() if v != want[q]} for w, r in got.items() if r != want}
        check(f'the words in the field and in {len(got) - 1} windows: the colours of the mock-up, one weight, upright, not grown', not bad, bad)
        r = ev(pg, "[getComputedStyle(ta).caretColor, getComputedStyle(ta, '::selection').backgroundColor, getComputedStyle(hl).textShadow, getComputedStyle($('kmHead').firstChild).color]"); check('the caret, the selection, no engraving, the name of the file', r == [car, 'rgba(255, 122, 26, 0.22)', 'none', x], r)
        r = ev(pg, "(() => { $('synBtn').click(); return [document.documentElement.dataset.syn || '', document.documentElement.classList.contains('syn-deep'), synI, localStorage.getItem('beacon-syn'), $('synBtn').textContent]; })()"); check('the button of the palette goes through those of «камин», the choice of the themes of before waits', r[:4] == ['', False, 2, '2'] and r[4] == 'синтаксис 2/18 · тушь', r); ev(pg, 'setSyn(0)')
        ev(pg, "void (document.documentElement.dataset.t = 1, ta.focus(), gotoLine(40), stick.hidden = false, stickKey = '~', stick.innerHTML = '<span class=\"sl\"><u>1</u><span class=\"x\">header</span></span>')"); time.sleep(.4); a = {'the pinned headers': clear('#stick .sl'), 'the code': clear('#hl')}
        ev(pg, "void (ta.setSelectionRange(starts[41], starts[41]), draw())"); pg.keyboard.type('expor', delay=40); ok = waits(pg, "$('cmp') && !$('cmp').hidden", 'the completion', 4); time.sleep(.4); a['the completion'] = clear('#cmp') if ok else 0; pg.keyboard.press('Escape'); ev(pg, "void (ta.value = cur.saved, ta.dispatchEvent(new Event('input', { bubbles: true })))")
        ev(pg, "(() => { cur.dg = { text: ta.value, mtime: 0, ts: [{ line: 43, col: 3, endLine: 43, endCol: 9, sev: 'error', code: '1', msg: 'wrong' }], lint: [], edit: -1, at: 0, by: null }; dgIndex(cur.dg); draw(); })()"); time.sleep(.3); a['the ring of the errors'] = clear('#dgDot'); ev(pg, 'void (cur.dg = null, draw())')
        key(pg, 'Meta+f', .5); pg.keyboard.type('v5', delay=40); time.sleep(.8); a['the search over the code'] = clear('#hl'); ev(pg, "void (!$('peek').hidden && peekClose())"); time.sleep(.5); con[n] = a
    low = {w: (con[L][w], con[D][w]) for w in con[D] if not con[L][w] or con[L][w] < min(4.5, con[D][w])}; print('   contrast', con); check('the windows of the field read on the light one as on the dark one', not low, low)
    r = ev(pg, "(setTheme(0), [document.documentElement.dataset.syn, $('synBtn').textContent])"); check('an old theme has the chosen palette again', r == ['2', 'синтаксис 3/9 · янтарь и лёд'], r)
    ev(pg, f"(setSyn(4), {ON(D)})"); r = ev(pg, "(() => { const e = $('lh'), s = e.dataset.syn, q = k => { const i = document.createElement('i'); i.className = k; e.appendChild(i); const c = getComputedStyle(i).color; i.remove(); return c; }; e.dataset.syn = 4; const a = ['k', 's', 'x'].map(q); delete e.dataset.syn; const b = ['k', 's', 'x'].map(q); if (s) e.dataset.syn = s; return [a, b]; })()")
    check('the history of the lines keeps the palettes of its own', r == [['rgb(95, 232, 186)', 'rgb(140, 207, 255)', 'rgb(176, 196, 201)'], ['rgb(95, 158, 163)', 'rgb(176, 138, 98)', 'rgb(143, 166, 179)']], r)
    ev(pg, f"(setTheme(0), setSyn({was_syn}), {ON(D)}, delete document.documentElement.dataset.t, ta.blur(), edBody.scrollTop = 0, draw())"); time.sleep(.2)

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
    ev(pg, "void (window.__m = [], new MutationObserver(l => l.forEach(m => __m.push([m.target.closest('#kmSe') ? 'sickle' : m.target.id || m.target.tagName + ' in ' + (m.target.parentElement || {}).id, m.attributeName || m.type].join(' ')))).observe($('km'), { subtree: true, childList: true, attributes: true }), window.__p = 0, ['stroke', 'fill', 'fillRect', 'drawImage', 'clearRect'].forEach(k => { const f = CanvasRenderingContext2D.prototype[k]; CanvasRenderingContext2D.prototype[k] = function () { if (this.canvas.closest('#km')) __p++; return f.apply(this, arguments); }; }))")
    SC_AT = "[(edBody.scrollTop / (edBody.scrollHeight - edBody.clientHeight)), kmAt(), new DOMMatrix(getComputedStyle($('kmFire')).transform).e + $('kmFire').offsetWidth / 2, new DOMMatrix(getComputedStyle($('kmFire').firstElementChild).transform).e + new DOMMatrix(getComputedStyle($('kmFire')).transform).e]"
    at = [ev(pg, SC_AT)]
    ev(pg, 'void (edBody.scrollTop = edBody.scrollHeight)'); time.sleep(.12); mid = ev(pg, SC_AT); time.sleep(1); at.append(ev(pg, SC_AT))
    ev(pg, 'void (edBody.scrollTop = edBody.scrollHeight / 2)'); time.sleep(1.1); at.append(ev(pg, SC_AT))
    check('the place in the file is the share of the scroll', all(abs(a[0] - a[1]) < .004 for a in at), at)
    check('the fire: at 566 at the top of the file, at 1347 at its end', abs(at[0][2] - 566) < 2 and abs(at[1][2] - 1347) < 2, at)
    check('on the way: the window moves, the threads in it stand', 566 < mid[2] < 1346 and abs(mid[3]) < .1, mid)
    m = ev(pg, '__m'); check('a scroll changes two transforms of the strand and those of the sickles, and draws on no canvas', set(m) == {'kmFire style', 'CANVAS in kmFire style', 'sickle style'} and ev(pg, '__p') == 0 and ev(pg, '__b') == 4, (sorted(set(m)), ev(pg, '__p')))
    # ---- the field of the code and the heading ----
    FR = "new Promise(r => requestAnimationFrame(() => requestAnimationFrame(() => requestAnimationFrame(() => r()))))"
    ROW = lambda n: f"(n => {{ const e = hl.children[rowOf(n - 1) - hlTop]; return e ? +(e.getBoundingClientRect().top - edBody.getBoundingClientRect().top).toFixed(1) : null; }})({n})"   # where line n stands in the field
    FULL = "(() => { const f = e => e.getBoundingClientRect(), b = f(edBody), top = Math.max(b.top, f(edIn).top), l = [...hl.children].map(f).filter(r => r.bottom > top && r.top < b.bottom); return l.length > 0 && l[0].top <= top + .6 && (l[l.length - 1].bottom >= b.bottom - .6 || hlTop + hlRows.length === nRows()); })()"
    put = lambda y: (ev(pg, f"void (edBody.scrollTop = {y})"), ev(pg, FR))
    for n, ink, low in ((L, (29, 32, 34), (136, 141, 145)), (D, (228, 230, 232), (123, 129, 134))):
        ev(pg, ON(n)); put(0); time.sleep(.3)
        r = ev(pg, "(() => { const f = s => { const r = document.querySelector(s).getBoundingClientRect(); return [r.left, r.top, r.width, r.height]; }; return { l: f('#hl')[0] + 16, t: f('#hl .l')[1], h: f('#kmHead b'), s: f('#kmHead span'), pad: edPad, txt: $('kmHead').innerText.split('\\n').filter(Boolean) }; })()")
        check(f'«{n}»: the code from X0 = 512.6, its first line at 149', abs(r['l'] - 512.6) <= 1 and abs(r['t'] - 149) <= 1 and r['pad'] == 112, r)
        check('the heading: the name at 71, 34 high, the path at 107', abs(r['h'][0] - 512.6) <= 1 and abs(r['h'][1] - 71) <= 1 and abs(r['h'][3] - 34) < 1 and abs(r['s'][1] - 107) <= 1 and r['txt'] == ['long', 'long.ts'], r)
        import base64
        pic = base64.b64encode(pg.screenshot(clip={'x': 505, 'y': 70, 'width': 130, 'height': 60})).decode()
        far = pg.evaluate("async ([b, far]) => { const i = await createImageBitmap(await (await fetch('data:image/png;base64,' + b)).blob()), c = new OffscreenCanvas(i.width, i.height), x = c.getContext('2d'); x.drawImage(i, 0, 0); const d = x.getImageData(0, 38, i.width, 20).data, e = x.getImageData(0, 0, i.width, 36).data, m = d => { let o = null, v = far ? 999 : -1; for (let k = 0; k < d.length; k += 4) { const s = d[k] + d[k + 1] + d[k + 2]; if (far ? s < v : s > v) { v = s; o = [d[k], d[k + 1], d[k + 2]]; } } return o; }; return [m(e), m(d)]; }", [pic, n == L])
        print('   the strongest pixel of the name and of the path', n, far)
        check('the colours on the screen are those of the mock-up', all(abs(a - b) <= 40 for a, b in zip(far[0], ink)) and all(abs(a - b) <= 30 for a, b in zip(far[1], low)), far)
    for y in (0, 50, 112, 1000, 10 ** 6): put(y); check(f'scrolled to {y}: no line is missing', ev(pg, FULL), ev(pg, '[edBody.scrollTop, hlTop, hlRows.length]'))
    ev(pg, 'gotoLine(1)'); ev(pg, FR); check('gotoLine(1) shows the heading', ev(pg, 'edBody.scrollTop') == 0 and ev(pg, ROW(1)) == 112, ev(pg, 'edBody.scrollTop'))
    ev(pg, 'gotoLine(50)'); ev(pg, FR); r = ev(pg, f"[{ROW(50)}, edBody.clientHeight]"); check('gotoLine(50) puts the line at a quarter of the field', abs(r[0] - r[1] * .25) <= 1, r)
    ev(pg, 'gotoLine(1)'); st = [0]
    for _ in range(40): pg.keyboard.press('ArrowDown'); ev(pg, FR); st.append(ev(pg, 'edBody.scrollTop'))
    lh = ev(pg, 'LH'); check('the arrow down past the clear part: by a line at a time', st[-1] > 100 and max(b - a for a, b in zip(st, st[1:])) <= lh + 1, st)
    for _ in range(40): pg.keyboard.press('ArrowUp')
    ev(pg, FR); check('the arrow up to the first line brings the heading', ev(pg, 'edBody.scrollTop') == 0)
    SCR = lambda n: f"+({ROW(n)} + edBody.getBoundingClientRect().top).toFixed(1)"
    ev(pg, 'gotoLine(50)'); ev(pg, "(ta.setSelectionRange(starts[57] + 13, starts[57] + 16), draw())"); ev(pg, FR); a = ev(pg, SCR(58)), ev(pg, 'edBody.scrollTop')
    key(pg, 'Meta+f', .6); r = ev(pg, "[pk.view, edPad, $('ed').getBoundingClientRect().top, getComputedStyle($('kmHead')).display]"); check('the search in the file with a word selected: its own field at the rim, the heading and the code stay', r == ['km', 112, 37, 'block'] and abs(ev(pg, SCR(58)) - a[0]) <= 1, (r, a, ev(pg, SCR(58))))
    key(pg, 'Escape', .5); b = ev(pg, SCR(58)), ev(pg, 'edBody.scrollTop'); check('and back: the line of the caret is where it was', a == b and ev(pg, 'edPad') == 112, (a, b))
    open_file(pg, 'b.ts'); r = ev(pg, 'edBody.scrollTop'); open_file(pg, 'long.ts'); check('another tab and back: the same scroll', r == 0 and ev(pg, 'edBody.scrollTop') == a[1], (r, a, ev(pg, 'edBody.scrollTop')))
    row0 = ev(pg, 'codeTop() / LH')
    for old in (0, 11):
        ev(pg, f'setTheme({old})'); time.sleep(.3); r = ev(pg, "[edPad, codeTop() / LH, getComputedStyle($('kmHead')).display, $('kmHead').style.cssText]"); ev(pg, ON(D)); time.sleep(.3); q = ev(pg, '[edPad, codeTop() / LH]')
        check(f'to «{names[old]}» and back: the same line at the top, no room there', r[0] == 0 and r[2:] == ['none', ''] and abs(r[1] - row0) < .2 and q[0] == 112 and abs(q[1] - row0) < .2, (row0, r, q))
    was = ev(pg, 'edHi'); ev(pg, 'setEdH(2)'); time.sleep(.3); r = ev(pg, "[edPad, getComputedStyle($('kmHead')).display, $('ed').getBoundingClientRect().left]"); ev(pg, f'setEdH({was})'); time.sleep(.3); check('over the whole window: no heading; back: it is there', r == [0, 'none', 0] and ev(pg, 'edPad') == 112, r)
    ev(pg, "tm.on && $('termBtn').click()"); time.sleep(.3)
    put(0)
    # ---- the size of the code: a step of the owner's less 1 px, the line as in the mock-up; in and out of «камин» the place in every file stays, the caret is on its letter ----
    SIZE = "[parseFloat(getComputedStyle(hl).fontSize), LH, parseFloat(getComputedStyle(ta).fontSize), parseFloat(getComputedStyle(hl).lineHeight)]"
    # the caret of the field and the letter in the layer: the end of a long piece of line 300, by the layout and by CHW
    ON_LETTER = "(() => { const e = hl.children[rowOf(299) - hlTop], t = lineText(299, ta.value), r = document.createRange(), w = document.createTreeWalker(e, 4); let n = t.length - 1, x; while ((x = w.nextNode()) && n > x.length) n -= x.length; r.setStart(x, 0); r.setEnd(x, n); return +(r.getBoundingClientRect().right - e.getBoundingClientRect().left - colX(t, t.length - 1)).toFixed(2); })()"
    open_file(pg, 'c.ts'); open_file(pg, 'long.ts'); zs, was_z = {}, ev(pg, 'szI'); ev(pg, 'setTheme(0)')
    for z in range(3):
        ev(pg, f'setSize({z})'); a = ev(pg, SIZE); ev(pg, ON(D)); b = ev(pg, SIZE); ev(pg, ON(L)); c = ev(pg, SIZE); ev(pg, 'setTheme(0)'); zs[z] = (a, b, c, ev(pg, SIZE))
    ok = all(abs(b[0] - w) < .01 and b[1] == h and b[2] == b[0] and b[3] == h and c == b and a == e and abs(a[0] - 8.64 * k) < .02 for (a, b, c, e), (w, h), k in zip(zs.values(), ((9, 17), (11, 20), (13, 24)), (1, 1.2, 1.4)))
    check('9, 11, 13 px, a line of 17, 20, 24; the old theme keeps its own', ok, zs)
    PLACE = "[codeTop() / LH, [...docs.values()].find(d => d.path === 'b.ts').scroll[0], [...docs.values()].find(d => d.path === 'src/c.ts').scroll[0], edPad, LH]"
    for z in range(3):
        ev(pg, f'(setSize({z}), setTheme(0))'); ev(pg, "void ([...docs.values()].find(d => d.path === 'b.ts').scroll[0] = 200 * LH, [...docs.values()].find(d => d.path === 'src/c.ts').scroll[0] = 0)")
        ev(pg, 'void (edBody.scrollTop = codeTo(294 * LH))'); ev(pg, FR); a = ev(pg, PLACE); ev(pg, ON(D)); ev(pg, FR); b = ev(pg, PLACE); off = ev(pg, ON_LETTER); ev(pg, ON(L)); ev(pg, FR); b2 = ev(pg, PLACE)
        ev(pg, 'setTheme(0)'); ev(pg, FR); c = ev(pg, PLACE); off0 = ev(pg, ON_LETTER); row = lambda p: (p[1] - p[3]) / p[4]
        check(f'step {z}: the same line at the top in «камин» and after it', all(abs(q[0] - 294) < .2 for q in (a, b, b2, c)), (a, b, b2, c))
        check('and in the other tab; a file at its top stays there', all(abs(row(q) - 200) < .2 and q[2] == 0 for q in (b, b2, c)), (b, b2, c)); check('the caret is on its letter', abs(off) < .6 and abs(off0) < .6, (off, off0))
        ev(pg, 'void (edBody.scrollTop = 0)'); ev(pg, ON(D)); r = ev(pg, 'edBody.scrollTop'); ev(pg, 'setTheme(0)'); check('the top of the file is the top', r == 0 and ev(pg, 'edBody.scrollTop') == 0, r)
    ev(pg, f"([...docs.values()].forEach(d => d.scroll[0] = 0), setSize({was_z}), {ON(D)})"); time.sleep(.2); put(0)
    # ---- the scale of the lines: a cut and a number for a row, along the inside of the edge of the disc ----
    RU = "typeof ru === 'object'"
    if check('the scale is there, the ruler is not', ev(pg, RU) and ev(pg, "ru.on && nums.hidden && $('kmRu').width > 0")):
        # where the cut of line n must be, by its row in the page alone: on the radius that meets the edge of the disc (1604.2; 450; 1238.4) at the height of the row, pushed aside by the disc of the butterfly (288; 531): 32,24 at its middle, a bell of .74 of its radius 106
        AT = lambda n, r: f"(() => {{ const e = hl.children[rowOf({n} - 1) - hlTop].getBoundingClientRect(), y = e.top + e.height / 2, s = (450 - y) / 1238.4; return [1604.16 - Math.sqrt(1 - s * s) * {r} + 32.24 * Math.exp(-(((y - 531) / 78.44) ** 2)), 450 - s * {r}, y]; }})()"
        # the middle of what is saturated there on the canvas, and its colour
        INK = lambda p: f"(([x, y]) => {{ const c = $('kmRu'), b = c.getBoundingClientRect(), q = c.width / b.width, W0 = 20, H0 = 7, d = c.getContext('2d').getImageData(Math.round((x - b.left - W0) * q), Math.round((y - b.top - H0) * q), Math.round(2 * W0 * q), Math.round(2 * H0 * q)); let sx = 0, sy = 0, n = 0, C = [0, 0, 0]; for (let j = 0; j < d.height; j++) for (let i = 0; i < d.width; i++) {{ const k = (j * d.width + i) * 4, [r, g, b2, a] = d.data.slice(k, k + 4); if (a < 90 || Math.max(r, g, b2) - Math.min(r, g, b2) < 90) continue; sx += i; sy += j; n++; C[0] += r; C[1] += g; C[2] += b2; }} return n ? [x - W0 + (sx / n + .5) / q, y - H0 + (sy / n + .5) / q, n / q / q, ...C.map(v => Math.round(v / n))] : null; }})({p})"
        ev(pg, "void (window.__tx = [], window.__ft = CanvasRenderingContext2D.prototype.fillText, CanvasRenderingContext2D.prototype.fillText = function (t, x, y) { if (this.canvas.id === 'kmRu') __tx.push([+t, x + ru.x0, y, this.font, this.fillStyle]); return __ft.apply(this, arguments); })")
        NUMS = "(ru.seen = [], __tx.length = 0, kmRuSync(), __tx)"
        ERRS = "ta.focus(), cur.marks = new Uint8Array(nLines + 1), [8, 10, 301, 302, 590].forEach(i => cur.marks[i - 1] = 2), cur.marks[303] = 1, cur.dg = { text: ta.value, mtime: 0, ts: [6, 306, 593].map(l => ({ line: l, col: 1, endLine: l + (l === 306 ? 3 : 0), endCol: 4, sev: 'error', code: '1', msg: 'wrong' })), lint: [{ line: 313, col: 1, endLine: 313, endCol: 4, sev: 'warn', code: '1', msg: 'so so' }], edit: -1, at: 0, by: null }, dgIndex(cur.dg)"
        for n in (L, D):
            ev(pg, ON(n)); worst = [0, 0]; miss = []
            for line, top, marks in ((9, 0, ((6, 'e'), (8, 'c'), (9, 'o'), (10, 'c'))), (304, 290, ((301, 'c'), (302, 'c'), (304, 'c'), (306, 'e'), (313, 'w'))), (596, 575, ((590, 'c'), (593, 'e'), (596, 'o')))):
                ev(pg, f"void (ta.setSelectionRange(starts[{line - 1}], starts[{line - 1}]), {ERRS}, edBody.scrollTop = {top} ? codeTo({top} * LH) : 0, draw())"); time.sleep(.3); waits(pg, '!ru.raf && !ru.live && !drawQ', 'the cuts to stand', 5)
                for l, k in marks:
                    want = ev(pg, AT(l, 1238.4 - 34 - (15 if k in 'ew' or l % 5 == 0 or l == line else 9.5))); got = ev(pg, INK(want[:2]))
                    if not got: miss.append((l, 'no cut')); continue
                    worst = [max(worst[0], abs(got[0] - want[0])), max(worst[1], abs(got[1] - want[1]))]; red, g, b = got[3:]
                    if not {'e': g < 90 and red > 170, 'w': g > 140 and b < 90, 'c': red < 90 and b > 140, 'o': 60 < g < 150 and red > 200}[k]: miss.append((l, k, got))
                num = ev(pg, NUMS); rows = {t[0]: t for t in num}; lim = 1238.4 - 28
                far = [(t[0], t[2], w) for t in num for w in [ev(pg, f"rowOf({t[0]} - 1) >= hlTop && rowOf({t[0]} - 1) < hlTop + hlRows.length ? {AT(t[0], lim)} : null")] if w and abs(t[2] - (5.4 if t[0] == line else 3.8) - w[1]) > 1]
                big = [t[0] for t in num if ' 15px' in t[3] or t[3].startswith('15px')]
                check(f'«{n}», line {line}: the numbers stand at their rows, a large one at the line of the caret alone', len(num) > 7 and not far and big == [line], (far[:3], big, len(num)))
                check('a number at every fifth line and at every one with a message, a long message is counted once', all(t[0] % 5 == 0 or t[0] == line or t[0] in (6, 306, 313, 593) for t in num) and all(l in rows for l, k in marks if k in 'ew'), sorted(rows))
            check('the cuts stand at their rows, in the colours of the caret, a change, an error, a warning', not miss and worst[0] <= 1.5 and worst[1] <= 1, (worst, miss))
        # the caret goes: the cuts flow to it and stand still; the code is not drawn for that
        ev(pg, "void (ta.setSelectionRange(starts[595], starts[595]), draw())"); time.sleep(.8); ev(pg, "void (window.__d = 0, window.__dr = draw, draw = () => { __d++; __dr(); }, ru.paints = 0, __c.raf = 0, ta.setSelectionRange(starts[590], starts[590]), __dr())")
        mid = ev(pg, "new Promise(r => setTimeout(() => r([ru.big, ru.raf !== 0]), 120))"); time.sleep(1); a = ev(pg, '[ru.big, ru.raf, ru.paints, __c.raf, __d]'); time.sleep(1.5); b = ev(pg, '[ru.big, ru.raf, ru.paints, __c.raf, __d]')
        check('a step of the caret: the cuts flow to its line and stop, with no drawing of the code', 590 < mid[0] < 595 and mid[1] and a[:2] == [590, 0] and a[2] > 8 and a[4] <= 1, (mid, a)); check('at rest: no frame and no painting', a == b, (a, b)); ev(pg, 'void (draw = __dr)')
        # a scroll by 100 px a frame: one painting for a frame, nothing of the page is touched by the scale
        r = ev(pg, "(async () => { edBody.scrollTop = 0; await new Promise(r => setTimeout(r, 900)); const m = []; const o = new MutationObserver(l => m.push(...l)); o.observe($('kmRu'), { attributes: true, childList: true }); o.observe(nums, { attributes: true, childList: true, subtree: true, characterData: true }); let worst = 0, all = 0; for (let i = 0; i < 60; i++) { const p = ru.paints; edBody.scrollTop += 100; await new Promise(r => requestAnimationFrame(() => setTimeout(r, 0))); worst = Math.max(worst, ru.paints - p); all += ru.paints - p; } m.push(...o.takeRecords()); return [worst, all, m.length, ru.v.size]; })()")
        check('a scroll: one painting for a frame, no change of the page, only the rows on the screen are kept', r[0] == 1 and r[1] >= 55 and r[2] == 0 and r[3] < 60, r)
        ev(pg, 'void (ta.blur(), edBody.scrollTop = 0, cur.dg = null, cur.marks = null, draw())'); time.sleep(.8)
        r = ev(pg, "(h => { const c = $('kmRu'), a = [getComputedStyle(c).display]; setEdH(2); a.push(c.width, nums.hidden); setEdH(h); a.push(c.width > 0, nums.hidden, ru.on); return a; })(edHi)"); check('over the whole window: the ruler of before; back: the scale', r == ['block', 0, False, True, True, True], r)
        r = ev(pg, f"(() => {{ setTheme(0); const a = [$('kmRu').width, nums.hidden, getComputedStyle($('kmRu')).display, ru.raf]; {ON(D)}; return [...a, $('kmRu').width > 0, nums.hidden]; }})()"); check('an old theme: its ruler, no scale', r == [0, False, 'none', 0, True, True], r)
        ev(pg, 'void (CanvasRenderingContext2D.prototype.fillText = __ft)')
    # ---- the plate instead of the minimap ----
    if check('the plate is there, the minimap is not', waits(pg, "typeof pl === 'object' && pl.on", 'the plate', 4) and ev(pg, "!mmap.shown && mapEl.hidden && !kmMap.hidden && !$('ed').classList.contains('map-on')")):
        r = ev(pg, f"(() => {{ const c = kmPlC, b = c.getBoundingClientRect(), q = c.width / b.width, d = c.getContext('2d').getImageData(0, Math.round((279 - b.top) * q), c.width, 1).data; let x = 0; while (d[x * 4 + 3] < 250) x++; return [pl.cx, pl.cy, pl.cx - (b.left + x / q)]; }})()"); check('the disc: the middle at 1419; 279, the radius 74', r[0] == 1419 and r[1] == 279 and abs(r[2] - 74) <= 1.5, r)
        TEXT = lambda n: f"void (ta.value = Array.from({{ length: {n} }}, (_, i) => '  '.repeat(i % 4) + 'const v' + i + ' = ' + i + ';').join('\\n'), cur.marks = null, cur.dg = null, rescan(), ta.setSelectionRange(0, 0), edBody.scrollTop = 0, draw())"
        keep = ev(pg, 'ta.value'); got = {}
        for n in (40, 130, 3000): ev(pg, TEXT(n)); got[n] = ev(pg, "[kmRays.children.length, pl.q, +(pl.sp * 180 / Math.PI).toFixed(1)]")
        check('the rays: one for a line up to 130, one for 24 lines of 3000', got == {40: [40, 1, 104], 130: [130, 1, 152], 3000: [125, 24, 152]}, got)
        # the petal on its canvas: its ends by the angle, against the lines seen in the page
        PET = "(() => { const c = kmPtC, b = c.getBoundingClientRect(), q = c.width / b.width, d = c.getContext('2d').getImageData(0, 0, c.width, c.height).data; let lo = 9, hi = -9; for (let y = 0; y < c.height; y++) for (let x = 0; x < c.width; x++) { const k = (y * c.width + x) * 4; if (d[k + 3] < 200 || d[k] < 200) continue; const t = Math.asin((pl.cy - b.top - (y + .5) / q) / Math.hypot(pl.cx - b.left - (x + .5) / q, pl.cy - b.top - (y + .5) / q)); lo = Math.min(lo, t); hi = Math.max(hi, t); } const L = t => (pl.sp / 2 - t) / pl.sp * pl.m * pl.q; return [L(hi), L(lo), (hi - lo) * 85]; })()"
        SEEN_L = "(() => { const b = edBody.getBoundingClientRect(), t = edIn.getBoundingClientRect().top; return [(b.top + 14 - t) / LH, (b.bottom - 34 - t) / LH].map(v => Math.max(0, Math.min(nLines, v))); })()"
        for n, tol in ((130, 2), (3000, 999)):
            ev(pg, TEXT(n)); bad = []
            for y in (0, .5, 1):
                ev(pg, f"void (edBody.scrollTop = (nLines * LH - 300) * {y})"); ev(pg, FR); p, s, num = ev(pg, PET), ev(pg, SEEN_L), int(ev(pg, 'kmPlN.textContent')); mid = (s[0] + s[1]) / 2
                if n == 130 and (abs(p[0] - s[0]) > tol or abs(p[1] - s[1]) > tol) or n == 3000 and (abs((p[0] + p[1]) / 2 - mid) > 24 or not 2 <= p[2] <= 6) or not (num == 1 if y == 0 else abs(num - mid) <= 1): bad.append((y, p, s, num))
                i = ev(pg, "[[...kmRays.children].findIndex(e => e.classList.contains('in')), [...kmRays.children].filter(e => e.classList.contains('in')).length]"); q = ev(pg, 'pl.q')
                if i != [int(s[0] // q), -int(-s[1] // q) - int(s[0] // q)]: bad.append((y, 'rays', i, s))
            check(f'{n} lines: the petal, the number and the dark rays are the part on the screen', not bad, bad)
        # a scroll: what of the page changes
        r = ev(pg, "(async () => { edBody.scrollTop = 0; await new Promise(r => setTimeout(r, 400)); const m = [], o = new MutationObserver(l => m.push(...l)); o.observe(kmMap, { subtree: true, attributes: true, childList: true, characterData: true }); const b = pl.builds; let d = 0; const f = mapData; mapData = () => { d++; f(); }; for (let i = 0; i < 50; i++) { edBody.scrollTop += 100; await new Promise(r => requestAnimationFrame(() => requestAnimationFrame(r))); } m.push(...o.takeRecords()); o.disconnect(); mapData = f; const at = [pl.views, __c.raf]; await new Promise(r => setTimeout(r, 1200)); const raf = __c.raf; await new Promise(r => setTimeout(r, 1000)); return [m.length / 50, [...new Set(m.map(x => x.target.nodeName + ' ' + (x.attributeName || x.type)))].sort(), pl.builds - b, d, __c.raf - raf, pl.views - at[0]]; })()")
        print('   a step of the wheel: changes of the page', r[0]); check('a scroll: the number and the tone of the rays at the ends, no more; at rest nothing', r[0] <= 2 and set(r[1]) <= {'B childList', 'path class'} and r[2:5] == [0, 0, 0] and r[5] <= 1, r)
        # the mouse
        RAY = lambda l, k: f"(([x, y]) => [x, y])(kmPt({k}, kmTurn({l} + .5)))"
        ev(pg, TEXT(130)); ev(pg, 'void (ta.focus(), draw())'); ev(pg, FR); x, y = ev(pg, RAY(89, 120)); pg.mouse.move(x, y); time.sleep(.3); r = ev(pg, "[kmMl.innerText.replace(/\\s+/g, ' ').trim(), getComputedStyle(kmMl).opacity, kmMl.getBoundingClientRect().right]"); check('under the mouse: the line and its number, left of the rays', r[0] == 'const v89 = 89;90' and float(r[1]) > .5 and abs(r[2] - ev(pg, 'kmPt(158, kmTurn(89.5))[0]')) < 3, r)
        pg.mouse.down(); pg.mouse.up(); time.sleep(.06); a = ev(pg, 'edBody.scrollTop'); time.sleep(1.4); r = ev(pg, "[edBody.scrollTop, (89 * LH + edPad - edBody.scrollTop) / edBody.clientHeight, ta.selectionStart, document.activeElement === ta]")
        check('a click on a ray: the code goes there smoothly, the line at 46 %, the caret and the focus stay', a < r[0] - 50 and abs(r[1] - .46) < .05 and r[2] == 0 and r[3], (a, r))
        x, y = ev(pg, 'kmPt(85, kmTurn((pl.a + pl.b) / 2))'); a = ev(pg, 'edBody.scrollTop'); pg.mouse.move(x, y); pg.mouse.down(); b = ev(pg, 'edBody.scrollTop'); x2, y2 = ev(pg, 'kmPt(85, kmTurn((pl.a + pl.b) / 2 - 20))'); pg.mouse.move(x2, y2); ev(pg, FR); c = ev(pg, 'edBody.scrollTop'); pg.mouse.up(); check('the petal: taken without a jump, drawn 20 lines up at once', a == b and abs((a - c) / ev(pg, 'LH') - 20) < 1.5, (a, b, c))
        ev(pg, "void (cur.dirty = true, cur.dg = { text: ta.value, mtime: 0, ts: [{ line: 100, col: 3, endLine: 100, endCol: 9, sev: 'error', code: '1', msg: 'wrong' }], lint: [{ line: 20, col: 1, endLine: 20, endCol: 4, sev: 'warn', code: '1', msg: 'so so' }], edit: -1, at: 0, by: null }, dgIndex(cur.dg), cur.marks = new Uint8Array(nLines + 1), cur.marks[49] = 1, cur.marks[59] = 2, draw())"); time.sleep(.4)
        r = ev(pg, "[99, 19, 49, 59].map(k => { const p = kmRays.children[k]; return [p.getAttribute('class').split(' ')[0], getComputedStyle(p).stroke, +p.getTotalLength().toFixed(1)]; })"); check('an error, a warning: long rays, 52; a new line and a changed one teal', r == [['m2', 'rgb(255, 74, 102)', 52], ['m3', 'rgb(255, 200, 58)', 52], ['m5', 'rgb(53, 207, 214)', r[2][2]], ['m1', 'rgb(53, 207, 214)', r[3][2]]] and ev(pg, 'kmBeads.children.length') == 2, r)
        x, y = ev(pg, 'kmPt(160, kmTurn(99.5))'); pg.mouse.click(x, y); time.sleep(.3); r = ev(pg, "[caret(), kmMl.innerText.replace(/\\s+/g, ' ').trim()]"); check('a click on the outer half of a bead: the caret on the error; the caption says it', r[0] == [99, 2] and r[1].endswith('100ошибка'), r)
        pg.mouse.move(700, 800)
        # the caret does not go under the disc
        ev(pg, "void (ta.value = 'x'.repeat(200) + '\\n' + ta.value.slice(0, 900), rescan(), edBody.scrollTop = 0, ta.setSelectionRange(120, 120), reveal(), draw())"); bad = []
        for _ in range(30): pg.keyboard.press('ArrowRight'); bad.append(ev(pg, "(reveal(), hl.getBoundingClientRect().left + 16 + colX(lineText(0, ta.value), caret()[1]))"))
        check('the caret at the end of a long line stands left of the rays', max(bad) <= 1419 - 157, max(bad))
        r = ev(pg, "(h => { const a = [kmMap.getBoundingClientRect().left]; setEdH(2); a.push(pl.on, mmap.shown); setEdH(h); a.push(pl.on, mmap.shown, mapToggle(), pl.on, mmap.shown, mapToggle(), pl.on); return a.filter(x => x != null); })(edHi)"); check('over the whole window: the minimap of before; the switch «карта» is for the plate too', r[1:] == [False, True, True, False, False, False, True], r)
        r = ev(pg, f"(() => {{ setTheme(0); const a = [pl.on, kmMap.hidden, kmPlC.width, kmRays.children.length, mmap.shown, getComputedStyle(kmMap).display, getComputedStyle(edBody).marginRight]; {ON(D)}; return [...a, pl.on, mmap.shown]; }})()"); check('an old theme: its minimap, nothing of the plate', r == [False, True, 0, 0, True, 'none', '66px', True, False], r)
        pg.evaluate("v => { ta.value = v; cur.dirty = false; cur.dg = null; cur.marks = null; rescan(); ta.setSelectionRange(0, 0); ta.blur(); edBody.scrollTop = 0; draw(); }", keep); time.sleep(.3)
    # ---- the row of the open files ----
    TAB = "[...document.querySelectorAll('#tabs .tab[data-i]')].map(e => { const r = e.getBoundingClientRect(), q = s => +new DOMMatrix(getComputedStyle(e, s).transform).a.toFixed(3); return { x: r.left + r.width / 2, y: r.top + r.height / 2, w: r.width, h: r.height, l: q('::before'), r: q('::after'), t: e.innerText.trim(), on: e.classList.contains('on') }; })"
    NEAR = lambda a, b, d=1: abs(a - b) <= d
    open_file(pg, 'c.ts'); open_file(pg, 'long.ts'); pg.mouse.move(700, 700); time.sleep(.8); t = ev(pg, TAB)
    check('three tabs: 124 × 34, the centres at 1033, 1178, 1323 and 88', len(t) == 3 and all(NEAR(a['x'], x) and NEAR(a['y'], 88) and NEAR(a['w'], 124) and NEAR(a['h'], 34) for a, x in zip(t, (1033, 1178, 1323))), t)
    check('the name alone, no folder', [a['t'] for a in t] == ['long.ts', 'b.ts', 'c.ts'], [a['t'] for a in t])
    ev(pg, '__b = 0'); pg.mouse.move(1178, 88); time.sleep(.7); t = ev(pg, TAB); check('the flaps: the file on the screen, the one under the mouse, the rest', [(a['l'], a['r']) for a in t] == [(.855, .855), (.915, .915), (.988, .988)], t)
    pg.mouse.click(1178, 88); time.sleep(.6); pg.mouse.move(700, 700); time.sleep(.6); t = ev(pg, TAB); check('a click opens the file: its flaps, the heading', state(pg)['file'] == 'b.ts' and [a['l'] for a in t] == [.988, .855, .988] and ev(pg, "$('kmHead').innerText").split() == ['b', 'b.ts'], t)
    check('neither draws the paper anew', ev(pg, '__b') == 0)
    type_text(pg, '// x', False); pg.mouse.move(700, 700); time.sleep(.3); r = ev(pg, "[...document.querySelectorAll('#tabs .tab')].map(e => { const i = e.querySelector('i').getBoundingClientRect(), s = e.querySelector('span').getBoundingClientRect(); return [i.width, i.height, i.right < s.left]; })"); check('not saved: a dot of 4 px left of the name, of that file alone', [x[0] for x in r] == [0, 4, 0] and r[1] == [4, 4, True], r)
    ev(pg, "document.documentElement.classList.add('dg-show')"); time.sleep(.3); r = ev(pg, "[getComputedStyle($('side')).opacity, getComputedStyle(document.querySelector('#sideStar')).opacity, document.elementFromPoint(1033, 88).closest('.tab') !== null]"); ev(pg, "document.documentElement.classList.remove('dg-show')"); check('the errors are shown: the tabs stay and take a click', r == ['1', '0', True], r)
    ev(pg, "void [...Array(9)].forEach((_, i) => addDoc('m/file' + i + '.ts', 'x', 0, 0))")
    def many(n):
        ev(pg, f"void (window.__all = window.__all || [...order], order.splice(0, 99, ...__all.slice(0, {n})), paintTabs())"); ev(pg, "document.querySelectorAll('#tabs .tab').forEach((e, i) => { e.hidden = i >= order.length; e.style.display = i >= order.length ? 'none' : ''; })"); ev(pg, 'void show(order[order.length - 1])'); time.sleep(.6); return ev(pg, TAB)[:n]
    t = many(4); check('four tabs: still at the right edge', NEAR(t[3]['x'], 1323) and NEAR(t[0]['x'], 888) and not ev(pg, "document.documentElement.classList.contains('km-nar')"), t)
    t = many(5); r = ev(pg, "[document.querySelector('#kmHead b').getBoundingClientRect().top + (edBody.scrollTop), $('ed').getBoundingClientRect().bottom]")
    check('five tabs: the row from the left edge of the code, 30 high at 74, a step of 134; the heading 52 lower', NEAR(t[0]['x'] - t[0]['w'] / 2, 512.6) and all(NEAR(a['y'], 74) and NEAR(a['h'], 30) and NEAR(a['w'], 124) for a in t) and NEAR(t[1]['x'] - t[0]['x'], 134) and NEAR(r[0], 123), (t, r))
    t = many(12); r = ev(pg, "(b => [b.scrollWidth > b.clientWidth, b.scrollLeft])($('tabs'))"); check('twelve: 90 wide, the row is scrolled, the last one is in sight', all(NEAR(a['w'], 90) for a in t) and r[0] and r[1] > 0 and t[11]['x'] + 45 <= 1440, (t[11], r))
    ev(pg, 'void show(order[0])'); time.sleep(.3); t = ev(pg, TAB); check('the first one again: it is in sight', t[0]['x'] - 45 >= 482, t[0])
    pg.mouse.move(900, 74); pg.mouse.wheel(0, 200); time.sleep(.3); check('the wheel scrolls the row', ev(pg, "$('tabs').scrollLeft") > 100)
    ev(pg, 'setTheme(0)'); time.sleep(.3); r = ev(pg, "[document.documentElement.className.includes('km-nar'), $('tabs').style.cssText, $('ed').style.getPropertyValue('--kmhw'), getComputedStyle($('tabs')).flexDirection]"); ev(pg, ON(L)); time.sleep(.3); check('an old theme: nothing of the row is left', r == [False, '', '', 'column'], r)
    many(3); ev(pg, "void (show(order[0]), [...docs.values()].filter(d => d.path.startsWith('m/')).forEach(d => docs.delete(d.path)), paintTabs(), ev = 0)".replace(', ev = 0', '')); put(0); ev(pg, '__b = 4')
    if os.environ.get('KAMIN_SHOTS'):
        for n, k in ((L, 'light'), (D, 'dark')):
            ev(pg, ON(n)); ev(pg, 'void (edBody.scrollTop = 0)'); time.sleep(2.2); pg.screenshot(path=os.path.join(os.environ['KAMIN_SHOTS'], f'kamin-{k}.png'))
            ev(pg, 'void (edBody.scrollTop = edBody.scrollHeight)'); time.sleep(1.4); pg.screenshot(path=os.path.join(os.environ['KAMIN_SHOTS'], f'kamin-{k}-end.png'))
    resize(pg, 820, 900); time.sleep(.6); check('a narrow window: no strand, no error', ev(pg, "$('kmPen').width === 0")); resize(pg, 1440, 900); time.sleep(.6)
    pg.reload(); ready(pg); check('after a reload: the theme from the start', ev(pg, MARK) != '' and ev(pg, "$('kmDisc').width > 0 && $('themeBtn').querySelector('b').textContent.length < 9"))
    check('no errors', not pg.errs, pg.errs[:3])

    pg.context.close(); time.sleep(.5)                                            # one window at a time: the server lets in the next one
    ctx = br.new_context(viewport={'width': 1440, 'height': 900}, reduced_motion='reduce'); ctx.add_init_script(INIT); give(ctx, srv.url); p2 = ctx.new_page(); p2.goto(origin(srv.url) + '/'); ready(p2); time.sleep(1.2); ready(p2); ev(p2, ON(L))   # the settings of the machine come after the first connection and load the page once more
    open_file(p2, 'b.ts'); r = ev(p2, "['::before', '::after'].map(s => { const c = getComputedStyle(document.querySelector('#tabs .tab'), s); return [c.animationName, parseFloat(c.transitionDuration)]; }).flat()"); check('less motion: the flaps of the tabs stand at once', r == ['none', 0, 'none', 0], r)
    check('less motion: nothing of the paper is animated', ev(p2, "document.getAnimations().filter(a => a.effect.target.closest('#km')).length") == 0 and ev(p2, "['kmFire', 'kmL'].every(i => parseFloat(getComputedStyle($(i)).transitionDuration) === 0)")); ctx.close(); stop(srv)
done('kamin')
