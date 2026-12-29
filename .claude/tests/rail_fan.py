# The fan of the tree of functions (js/editor/rail-fan.js), the owner's sample of 26.12: from one point at the left a bundle of thin threads goes to the ring of each
# function, the longer the function the more threads and the bigger the ring; the current one has them in the accent of the theme. One canvas over the seen part of the list,
# painted by events only: at rest there is no frame, no timer, no painting; the two lights breathe by css alone. The root stands: another current function
# changes the lit bundle at once, and one light runs along it (1.9 s, no frames of the script).
#   python3 .claude/tests/rail_fan.py [shots-folder]
from beacon_test import *

SHOTS = sys.argv[1] if len(sys.argv) > 1 else ''
# the names and the lines of the sample: name, line, lines, level
F = [('constructor', 65, 44, 1), ('submitDeliveryAddress', 109, 87, 1), ('normalizeStreet', 131, 22, 2), ('onInitialize', 196, 24, 1), ('stepContactsChanged', 220, 76, 1), ('stepPaymentChanged', 296, 14, 1), ('submitGeneralInformation', 310, 126, 1),
     ('collectErrors', 348, 31, 2), ('focusFirstInvalidField', 392, 18, 2), ('findParcelByCompositeKey', 436, 132, 1), ('resetPickupPoint', 568, 13, 1), ('findWarehouseReserve', 581, 21, 1), ('getCompositeInfo', 602, 6, 1), ('generateTrackNumber', 608, 18, 1),
     ('canMergeWithAnotherOrder', 626, 18, 1), ('handleSubmit', 644, 16, 1), ('updateOrder', 660, 12, 1), ('closePanel', 694, 9, 1), ('addressStepValidator', 703, 14, 1), ('paymentStepValidator', 717, 13, 1), ('contactsStepValidator', 730, 32, 1), ('initializeWithDraft', 762, 40, 1)]
def sample():
    L = [''] * 803; L[0] = 'import { Form } from "./form";'; L[60] = 'export class OrderPresenter {'; L[802] = '}'
    for n, a, k, d in F:
        p = '  ' * d; L[a - 1] = f'{p}const {n} = (value) => {{' if d == 2 else f'{p}{n}(value) {{'
        for i in range(a, a + k - 2): L[i] = f'{p}  value.next({i});'
        L[a + k - 2] = p + ('};' if d == 2 else '}')
    return '\n'.join(L) + '\n'
def fns(n, inner=0): return ''.join(f'function g{i}(x) {{\n' + (f'  const in{i} = (y) => {{\n    return y;\n  }};\n' if inner and i % inner == 0 else '') + '  x.a();\n' * (3 + i * 7 % 40) + '}\n\n' for i in range(n))
FILES = {'sample.ts': sample(), 'few.ts': fns(5), 'long.ts': fns(100), 'go.go': 'package a\n\nfunc One() {\n\tx()\n}\n\nfunc Two() {\n\tx()\n}\n', 'deep.ts': 'function a() {\n  const b = () => {\n    const c = () => {\n      const d = () => {\n        x();\n      };\n    };\n  };\n}\nfunction z() {\n  x();\n}\n', 'plain.ts': 'export const a = 1;\n'}
SPY = "(() => { window.__n = { raf: 0, tm: 0 }; for (const [k, f] of [['raf', 'requestAnimationFrame'], ['tm', 'setTimeout'], ['tm', 'setInterval']]) { const was = window[f].bind(window); window[f] = (...a) => { if (/rail-/.test(new Error().stack)) __n[k]++; return was(...a); }; } for (const k of ['stroke', 'drawImage']) { const P = CanvasRenderingContext2D.prototype, f = P[k]; __n[k] = 0; P[k] = function () { if (this.canvas.closest && this.canvas.closest('#rail')) __n[k]++; return f.apply(this, arguments); }; } })();"
def at(pg, line, col=4): ev(pg, f"ta.focus(); ta.setSelectionRange(starts[{line - 1}] + {col}, starts[{line - 1}] + {col}); draw()")
def tree(pg, f=None):
    if f: open_file(pg, f)
    if not ev(pg, "RAIL.mm === 1"): tree_open(pg)
    wait(pg, TREE_ON + " && RP.doc === cur && RC.builds === RP.builds && RC.H > 0 && RP.ih === innerHeight", 'the tree'); time.sleep(.2)
# of each seen row: how far the ring (its right half in the canvas) is from the middle of the name, px
RINGS = """(() => { const c = rcFan, k = c.width / parseFloat(c.style.width), R = c.getBoundingClientRect(), g = c.getContext('2d'), out = [];
  RP.rows.forEach((e, i) => { const b = e.firstChild.getBoundingClientRect(), y = (b.top + b.bottom) / 2 - R.top; if (y < 12 || y > RC.vh - 12) return; const t = RC.T[i], d = g.getImageData(Math.round((t.x + .5) * k), Math.round((y - 9) * k), Math.ceil(5 * k), Math.round(18 * k)); let s = 0, m = 0;
    for (let q = 3; q < d.data.length; q += 4) if (d.data[q] > 90) { s++; m += Math.floor((q >> 2) / d.width); } out.push(s ? +Math.abs((m / s + .5) / k - 9).toFixed(1) : 99); }); return out; })()"""
# the colour of the middle of the ring i
MID = "(i => { const c = rcFan, k = c.width / parseFloat(c.style.width); return [...c.getContext('2d').getImageData(Math.round(RC.T[i].x * k), Math.round((RP.y[i] + RP.row / 2 - RC.st) * k), 1, 1).data]; })"

BIN = build()
with browser() as br:
    srv = start(BIN, project(FILES), cwd=REPO, home=tempfile.mkdtemp(prefix='home-', dir=TMP))
    pg = page(br, srv.url, init=SPY); ready(pg); ev(pg, "setEdH(0)"); ev(pg, "(setTheme(0), draw(), 0)"); open_file(pg, 'sample.ts'); at(pg, 440); tree_open(pg); time.sleep(4)
    a = ev(pg, "({ ...__n })"); time.sleep(2); b = ev(pg, "({ ...__n })"); check('2 s of rest with the tree open: no frame, no timer, nothing painted', a == b, [a, b])
    if not check('the fan is there', ev(pg, "typeof rcFan === 'object' && !$('rcLive') && !$('rcSpark')")): done('rail_fan')
    tree(pg)
    import math
    size = lambda k: min(1, max(0, math.log(k / 5) / math.log(28)))
    want = [[1 + round(5 * size(k)), round(2 + 2.6 * size(k), 1)] for k in ev(pg, "RAIL.list.map(o => o.b - o.a + 1)")]
    q = ev(pg, "RC.T.map(t => [t.n, t.r])"); check('the longer the function the more threads, the bigger the ring', q[1:] == want[1:] and len({n for n, _ in q[1:]}) >= 5, [q, want])
    q = ev(pg, "RC.T.map(t => t.x)"); check('the rings of the methods at 158 px, of those inside at 190', q == [74] + [158 if d == 1 else 190 for _, _, _, d in F], q)
    q = ev(pg, RINGS); check('every row has its ring, on the middle of the name', len(q) == 23 and max(q) <= 1, q)
    q = ev(pg, "[RP.rows[0].classList.contains('hd'), getComputedStyle(RP.rows[0].firstChild).fontSize, document.querySelectorAll('#railRows .hd').length]"); check('a file of one class: its name is the header', q == [True, '17px', 1], q)
    hot = lambda c: c[3] > 240 and c[0] > 240 and 140 < c[1] < 170 and c[2] < 80
    i, j = 10, 4; check('the current one is filled with the accent', ev(pg, "RC.sel") == i and hot(ev(pg, MID + f"({i})")), ev(pg, MID + f"({i})"))
    n = ev(pg, "RC.draws"); at(pg, 200); pg.wait_for_timeout(100); q = [ev(pg, MID + f"({k})") for k in (j, i)]; check('another function: the accent is at it at once, not at the last one', hot(q[0]) and not hot(q[1]), [q, ev(pg, "RC.draws") - n])
    n = ev(pg, "RC.draws"); at(pg, 201); ev(pg, "draw()"); check('another line of the same function: nothing painted', ev(pg, "RC.draws") == n)
    at(pg, 62, 0); check('the caret in the class outside the methods: the header is the current one', hot(ev(pg, MID + "(0)")) and ev(pg, "RC.sel") == 0); at(pg, 440)
    # the mouse on a name: its bundle too, the current one keeps its own, the root stands
    m0 = ev(pg, "RC.mid"); r = ev(pg, "(r => [r.left + 6, r.top + 6])(RP.rows[4].firstChild.getBoundingClientRect())"); pg.mouse.move(*r); waits(pg, "RC.hov === 4", 'the mouse'); q = [ev(pg, MID + f"({k})") for k in (4, i)]; check('the mouse on a name: it is lit, the current one is lit too, the root stands', all(map(hot, q)) and ev(pg, "RC.mid") == m0, q); pg.mouse.move(1000, 850)
    # the breath: css alone, on the layers of the two lights, only their opacity
    q = ev(pg, "document.getAnimations().filter(a => a instanceof CSSAnimation && a.effect.target.closest('#rail')).map(a => [a.effect.target.className, Object.keys(a.effect.getKeyframes()[0]).filter(k => !/offset|easing|composite/i.test(k)).join()])"); check('the two lights breathe by css, only their opacity', q == [['rc-gl', 'opacity']] * 2, q)
    q = ev(pg, "(() => { const c = [...document.querySelectorAll('.rc-gl')].map(e => { const b = e.getBoundingClientRect(), r = rcFan.getBoundingClientRect(); return [(b.left + b.right) / 2 - r.left, (b.top + b.bottom) / 2 - r.top]; }); return [c, [30, RC.mid], [158, RP.y[10] + RP.row / 2 - RC.st]]; })()"); check('... one under the root, one under the ring of the current', all(abs(x - y) <= 1 for p, w in zip(q[0], q[1:]) for x, y in zip(p, w)), q)
    # by the switch alone, with no draw() after it
    B = "document.getAnimations().filter(a => a.animationName === 'rcBreath').length"
    ev(pg, "(fxSet(2), 0)"); q = [ev(pg, B)]; ev(pg, "(fxSet(1), 0)"); q.append(ev(pg, B)); ev(pg, "(fxSet(0), 0)"); q.append(ev(pg, B)); check('effects off: they stand at once; on again: they breathe at once', q == [0, 2, 2], q)
    # another function: the root stands, its bundle is lit at once, one light runs along it; then nothing. Waited for by what happens, not by the clock: on a busy machine the frames come late
    RUN = "rpEl.getAnimations({ subtree: true }).filter(a => a.effect.target.className === 'rc-run')"
    quiet = lambda: waits(pg, f"!{RUN}.length", 'the end of the light', 15)
    ROOT = "(() => { const b = rcGlRoot.getBoundingClientRect(), c = rpList.getBoundingClientRect(); return [RC.mid, b.left, b.top, c.top + c.height / 2]; })()"
    # is the first thread of the function i in the accent, at its middle
    LIT = "(i => { const c = rcFan, k = c.width / parseFloat(c.style.width), p = rcThread(i, 0, RC.T[i].n, RC.mid, RP.y[i] + RP.row / 2 - RC.st), m = q => (p[q] + 3 * p[q + 2] + 3 * p[q + 4] + p[q + 6]) / 8, d = c.getContext('2d').getImageData(Math.round(m(0) * k) - 1, Math.round(m(1) * k) - 1, 3, 3).data; for (let q = 0; q < d.length; q += 4) if (d[q + 3] > 150 && d[q] > 230 && d[q + 2] < 110) return true; return false; })"
    MOVE = "(async line => { const at = starts[line - 1] + 4, m = [RC.mid], t = performance.now(); ta.setSelectionRange(at, at); draw(); m.push(RC.mid); while (performance.now() - t < 700) { await new Promise(requestAnimationFrame); m.push(RC.mid); } return m; })"
    at(pg, 70); quiet(); r0 = ev(pg, ROOT); check('the root is at the middle of the height of the tree', abs(r0[2] - r0[3]) <= 2, r0)
    q = ev(pg, "(() => { const at = starts[769] + 4; ta.setSelectionRange(at, at); draw(); return [" + LIT + "(RC.sel), " + LIT + "(1), RC.sel, " + RUN + ".length]; })()"); check('another function: its bundle is in the accent at once, the last one is not, the light is on its way', q[0] and not q[1] and q[2] > 15 and q[3] == 1, q)
    at(pg, 70); quiet(); n = ev(pg, "RC.draws"); m = ev(pg, MOVE + "(770)"); check('... the root does not move, in no frame', len(set(m)) == 1 and ev(pg, ROOT) == r0, [m[:20], r0]); q = ev(pg, "RC.draws") - n; check('... one painting for it', q == 1, q)
    at(pg, 70); quiet(); at(pg, 770); q = ev(pg, f"{RUN}.map(a => [a.effect.getComputedTiming().iterations, a.effect.getComputedTiming().endTime])"); check('... one light runs, once', len(q) == 1 and q[0][0] == 1 and q[0][1] <= 1950, q)
    q = ev(pg, "(() => { const a = " + RUN + "[0]; if (!a) return [[[0, 0], [0, 0]], [99, 99], [99, 99]]; const w = a.currentTime, R = rcFan.getBoundingClientRect(), e = a.effect.target, p = t => { a.currentTime = t; const b = e.getBoundingClientRect(); return [(b.left + b.right) / 2 - R.left, (b.top + b.bottom) / 2 - R.top]; }; a.pause(); const o = [p(0), p(1899)]; a.currentTime = w; a.play(); return [o, [30, RC.mid], [RC.T[RC.sel].x, RP.y[RC.sel] + RP.row / 2 - RC.st]]; })()")
    check('... from the root to the ring', all(abs(x - y) <= 7 for p, w in zip(q[0], q[1:]) for x, y in zip(p, w)), q)
    q = quiet(); a = ev(pg, "({ ...__n, draws: RC.draws })"); time.sleep(1); b = ev(pg, "({ ...__n, draws: RC.draws })"); check('... the light has come: quiet, 1 s with no frame, no timer, nothing painted in the tree', q and a == b, [q, a, b])
    q = ev(pg, "(async () => { const d = RC.draws, r = []; for (let i = 0; i < 10; i++) { const at = starts[[109, 220, 310, 436, 568][i % 5]] + 4; ta.setSelectionRange(at, at); draw(); r.push(" + RUN + ".length); await new Promise(requestAnimationFrame); } const a = " + RUN + "[0], k = a && a.effect.getKeyframes().pop().transform.match(/-?[\\d.]+(?=px)/g).map(Number); return [RC.draws - d, Math.max(...r), k, [RC.T[RC.sel].x - 5, RP.y[RC.sel] + RP.row / 2 - RC.st]]; })()"); check('ten quick changes: ten paintings, never two lights, the one left goes to the last function', q[0] == 10 and q[1] == 1 and all(abs(x - y) <= 3 for x, y in zip(q[2], q[3])), q)
    at(pg, 770); quiet(); ev(pg, "(fxSet(2), 0)"); n = ev(pg, "RC.draws"); at(pg, 70); q = ev(pg, f"[RC.draws - {n}, {RUN}.length]"); check('effects off: painted once, no light runs', q == [1, 0], q); ev(pg, "(fxSet(0), 0)"); at(pg, 440)
    # another theme: another accent, in the fan, the lights, the thread and the oval
    A = "[RC.acc, getComputedStyle(rcWay).color, rcOvalImg.src.length + rcOvalImg.src.slice(-900)]"
    ev(pg, "gotoLine(440)"); waits(pg, "RL.way && RL.oval && !RL.tm && !RL.raf", 'the thread'); q0 = ev(pg, A); ev(pg, "(setTheme(1), draw(), 0)"); waits(pg, "RL.way && getComputedStyle(rcWay).color.includes('111')", 'the thread', 3); q = ev(pg, A)
    check('another theme: its accent in the fan, the thread, the oval', q[0] == '111,214,255' and q[1] == 'rgb(111, 214, 255)' and q[2] != q0[2] and ev(pg, MID + "(10)")[:3] == [111, 214, 255], [q0[:2], q[:2]]); ev(pg, "(setTheme(0), draw(), 0)")
    ev(pg, "(setTheme(THEMES.findIndex(t => t[0] === 'пыль')), draw(), 0)"); time.sleep(.2); waits(pg, "RL.way && !RL.tm && !RL.raf", 'the thread')
    q = ev(pg, "(() => { const c = document.createElement('canvas'), g = c.getContext('2d'); c.width = c.height = 1; const out = []; for (const [f, v] of [[getComputedStyle(rpLayer).filter, `rgb(${RC.acc})`], [getComputedStyle($('ed')).filter, `rgb(${Object.keys(DG_ART.rgb).pop().slice(2)})`]]) { g.clearRect(0, 0, 1, 1); g.filter = f; g.fillStyle = v; g.fillRect(0, 0, 1, 1); out.push([...g.getImageData(0, 0, 1, 1).data].slice(0, 3)); } return out; })()"); check('«пыль»: the accent comes out red, #be482d, in the tree and in the oval', all(abs(x - y) <= 14 for c in q for x, y in zip(c, (190, 72, 45))), q)
    # a light scene: what breathes must not lie under the filter of the layer, or the video card filters it anew sixty times a second
    q = ev(pg, "[...document.querySelectorAll('.rc-gl')].map(e => { let p = e, f = []; for (; p; p = p.parentElement) f.push(getComputedStyle(p).filter); const b = e.getBoundingClientRect(), R = rcFan.getBoundingClientRect(); return [f.every(v => v === 'none'), getComputedStyle(e, '::before').filter.includes('invert(1)'), Math.round((b.left + b.right) / 2 - R.left), Math.round((b.top + b.bottom) / 2 - R.top - (e === rcGlRoot ? RC.mid : RP.y[RC.sel] + RP.row / 2 - RC.st))]; })"); check('«пыль»: the two lights lie outside the filter, at their places, in the colour of the paper', q == [[True, True, 30, 0], [True, True, 158, 0]], q)
    if SHOTS: pg.screenshot(path=SHOTS + '/fan-dust.png')
    ev(pg, "(setTheme(0), draw(), 0)"); check('back in the dark: they lie in the tree again, under the fan', ev(pg, "rcGlRoot.parentNode === rpEl && rcGlCur.nextSibling === rcFan"))
    # a new text under the open tree
    at(pg, 440, 4); n = ev(pg, "RC.draws"); p = ev(pg, "RAIL.parses"); ev(pg, "document.execCommand('insertText', false, 'abc')"); wait(pg, f"RAIL.parses > {p}", 'the parse'); time.sleep(.1); check('letters in a body: nothing painted', ev(pg, "RC.draws") == n)
    p = ev(pg, "RAIL.parses"); at(pg, 605, 4); ev(pg, "document.execCommand('insertText', false, '\\n'.repeat(30))"); wait(pg, f"RAIL.parses > {p}", 'the parse'); time.sleep(.1); q = ev(pg, "RC.T[13].n"); check('a body that has grown: more threads at once', q == 1 + round(5 * size(36)), q)
    # which files have a header
    tree(pg, 'few.ts'); check('several functions: no header, all in the first column', ev(pg, "!document.querySelector('#railRows .hd') && RC.T.every(t => t.x === 158)"))
    tree(pg, 'go.go'); check('Go: no header', ev(pg, "!document.querySelector('#railRows .hd')"))
    tree(pg, 'deep.ts'); q = ev(pg, "RC.T.map(t => t.x)"); check('the levels: 158, 190, 208, 226', q == [158, 190, 208, 226, 158], q)
    q = ev(pg, "[...document.querySelectorAll('#railRows .rp-it')].map((e, i) => Math.round(e.firstChild.getBoundingClientRect().left - rcFan.getBoundingClientRect().left - RC.T[i].x))"); check('a name is 14 px from the middle of its ring', q == [14] * 5, q)
    # a short file: the root has air over it
    tree(pg, 'few.ts'); q = ev(pg, ROOT); check('5 functions: the root at the middle too, 100 px of air at least over it', abs(q[2] - q[3]) <= 2 and q[2] >= 100, q)
    # a long tree
    tree(pg, 'long.ts'); r0 = ev(pg, "RC.mid"); at(pg, ev(pg, "RAIL.list[90].a + 1")); time.sleep(.3); q = ev(pg, "[RC.mid, RC.st > 0, RC.st === rpList.scrollTop, " + RUN + ".length]"); check('100 functions, to one out of sight: the list has come to it, the root stands, the light runs', q == [r0, True, True, 1], q)
    ev(pg, "gotoLine(RAIL.list[50].a + 1)"); time.sleep(.6)
    for st in (0, 700, 99999):
        ev(pg, f"(rpList.scrollTop = {st}, 0)"); waits(pg, "RC.st === rpList.scrollTop", 'the scroll'); time.sleep(.1); q = ev(pg, "[RC.H, innerHeight, RC.strokes, RC.mid, RC.vh]"); check(f'100 functions, scrolled by {st}: the canvas is not taller than the window, 120 threads at most, the root stands', q[0] <= q[1] and 60 < q[2] <= 120 and abs(q[3] - q[4] / 2) <= 2, q)
        q = ev(pg, RINGS); check('... every seen row has its ring', len(q) > 30 and max(q) <= 1, q)
    q = ev(pg, "[...document.querySelectorAll('.rc-gl')].map(e => getComputedStyle(e).visibility)"); check('... the light of the current one, scrolled out, is not seen', q == ['visible', 'hidden'], q)
    if SHOTS: ev(pg, "(rpList.scrollTop = 700, 0)"); time.sleep(.3); pg.screenshot(path=SHOTS + '/fan-long.png')
    n = ev(pg, "RC.draws"); time.sleep(1); check('... 1 s of rest: nothing painted', ev(pg, "RC.draws") == n)
    # the price of one painting: the script, and with the raster forced by reading a pixel
    COST = "(() => { const t = [], r = []; for (let i = 0; i < 60; i++) { RC.key = ''; const a = performance.now(); rcDraw(); t.push(performance.now() - a); rcFan.getContext('2d').getImageData(0, 0, 1, 1); r.push(performance.now() - a); } const m = A => +A.sort((a, b) => a - b)[30].toFixed(2); return [RC.strokes, m(t), m(r)]; })()"
    cdp = pg.context.new_cdp_session(pg)
    for f in ('sample.ts', 'long.ts'):
        tree(pg, f); one = ev(pg, COST); cdp.send('Emulation.setCPUThrottlingRate', {'rate': 4}); four = ev(pg, COST); cdp.send('Emulation.setCPUThrottlingRate', {'rate': 1})
        print(f'      ms of a painting, {f} [threads, script, with the raster]: {one}, CPU x4: {four}'); check(f'{f}: the script of a painting is at most 1 ms', one[1] <= 1, one)
    # a narrower window: no name is cut
    tree(pg, 'sample.ts'); pg.set_viewport_size({'width': 1280, 'height': 800}); waits(pg, "RP.ih === 800 && RC.builds === RP.builds", 'the window'); time.sleep(.3)
    q = ev(pg, "RP.rows.filter(r => r.firstChild.scrollWidth > r.firstChild.clientWidth).map(r => r.firstChild.textContent)"); check('1280: no name is cut', not q, q); q = ev(pg, RINGS); check('... the rings are at their names', len(q) == 23 and max(q) <= 1, q)
    pg.keyboard.press('Alt+s'); check('closed: the canvas is let go, the lights too', waits(pg, "!RP.shown && !$('rail') && rcFan.width === 0 && RC.H === 0 && !document.querySelector('.rc-gl')", 'closed')); a = ev(pg, "({ ...__n })"); time.sleep(1); check('... 1 s of rest: nothing', ev(pg, "({ ...__n })") == a)
    ev(pg, "(setTheme(THEMES.findIndex(t => t[0] === 'пыль')), draw(), 0)"); tree(pg); at(pg, 70); time.sleep(.05); pg.keyboard.press('Alt+s'); check('«пыль», closed while the light runs: none is left', waits(pg, "!$('rail') && !document.querySelector('.rc-gl')", 'closed', 2)); tree(pg); check('... opened again: the lights are there', ev(pg, "document.querySelectorAll('.rc-gl').length") == 2)
    check('no errors in the console', not pg.errs, pg.errs)
    pg.context.close(); p2 = page(br, srv.url, init=STILL); ready(p2); tree(p2, 'few.ts'); check('reduced motion: painted, the lights stand', ev(p2, "RC.draws > 0 && !document.getAnimations().some(a => a.effect.target && a.effect.target.closest('.rc-gl'))")); ev(p2, "gotoLine(RAIL.list[4].a + 1)"); check('... another function: no light', ev(p2, "RC.sel === 4 && !document.querySelector('.rc-run')?.getAnimations().length"))
done('rail_fan')
