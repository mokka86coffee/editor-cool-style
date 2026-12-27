# «оригами» (scene/origami.js): the second light theme. It is in the list and turns on; the paper is drawn once and in full sharpness, the ball of sheets by the video card in every
# second frame, never cut by its box; a save puts the sheets in their places, a second save on a whole ball does not throw them about; the sheets turn no faster after ten hours;
# no work while the scene is not seen; a lost context comes back; the canvas is let go with the theme and the size of the other scenes' shader is what it was.
#   python3 .claude/tests/theme_origami.py
import base64
from beacon_test import *

LIGHT = "document.documentElement.hasAttribute('data-light')"
PIX = """(pts => { glDirty = true; drawFrame(performance.now()); glDirty = true; drawFrame(performance.now()); const k = glC.width / W, o = new Uint8Array(4); return pts.map(([x, y]) => { gl.readPixels(Math.round(x * k), Math.round(glC.height - y * k), 1, 1, gl.RGBA, gl.UNSIGNED_BYTE, o); return [...o].slice(0, 3); }); })"""
# the object at the time t, sv seconds after a save: its pixels
OBJ = "((t, sv) => { ownG.clearRect(0, 0, W, H); SC().draw(ownG, t, .03, sv); return ownG.getImageData(0, 0, ownC.width, ownC.height).data; })"
INK = "(() => { const d = " + OBJ + "(20, -1); let k = 0; for (let i = 3; i < d.length; i += 4) if (d[i] > 40) k++; return k / (d.length / 4); })()"
DIFF = "((a, b) => { let s = 0; for (let i = 0; i < a.length; i++) s += Math.abs(a[i] - b[i]); return s / a.length; })"

d = project({'src/a.ts': 'export const a = 1;\n', 'src/b.ts': 'export const b = 2;\n'}, git=True); open(os.path.join(d, 'src/b.ts'), 'a').write('// changed\n')
BIN = build()
with browser() as br:
    srv = start(BIN, d); pg = page(br, srv.url); ready(pg); open_file(pg, 'a.ts'); wait(pg, 'rd.lay && rd.chg.length === 1', 'the radar')
    names = ev(pg, 'THEMES.map(t => t[0])'); check('«оригами» is the last, it does not stand between the white themes; «закат» and «штукатурка» before it', names[-3:] == ['закат', 'штукатурка', 'оригами'], names)
    if 'оригами' not in names: done('theme_origami')
    SIZE = '(k => glC.width === Math.round(W * k) && glC.height === Math.round(H * k))(Math.min(1, 1100 / W) * glScale)'
    for _ in range(20):
        if 'оригами' in ev(pg, "$('themeBtn').textContent"): break
        ev(pg, "$('themeBtn').click()")
    time.sleep(.5)
    check('the menu turns it on: its scene, the light mark, the object in place of the ring', ev(pg, f"scene === 'origami' && {LIGHT} && 'own' in document.documentElement.dataset && SC().light === LIGHTS.origami"), ev(pg, 'scene'))
    row = ev(pg, "(() => { const a = Object.keys(LIGHTS.dust.css), b = LIGHTS.origami.css; return [a.filter(k => !(k in b)), Object.keys(LIGHTS.dust).filter(k => !(k in LIGHTS.origami)), getComputedStyle(hero).backgroundColor]; })()")
    check('its row of LIGHTS is whole, the ground is its paper', row == [[], [], 'rgb(237, 231, 221)'], row)
    ink = ev(pg, "[ink('79,209,197'), ink('255,170,90')]"); a = [int(v) for v in ink[1].split(',')]
    check('the lines are warm ink, the warm accents stay apart', ink[0] == '72,65,58' and a[0] - a[2] > 80, ink)
    time.sleep(1.6)   # the transitions of the colours
    # the ground as it is on the screen: the paper was too beige for the owner («not baked milk, just milk»): r-b was 24…27, g nearer to b than to r
    def at(*pts):
        b = base64.b64encode(pg.screenshot()).decode()
        return pg.evaluate("""async ([b, pts]) => { const i = await createImageBitmap(await (await fetch('data:image/png;base64,' + b)).blob()), g = new OffscreenCanvas(i.width, i.height).getContext('2d'), k = i.width / W; g.drawImage(i, 0, 0);
          return pts.map(([x, y]) => { const d = g.getImageData(Math.round(x * k) - 8, Math.round(y * k) - 8, 17, 17).data; return [0, 1, 2].map(c => { const a = []; for (let j = c; j < d.length; j += 4) a.push(d[j]); return a.sort((x, y) => x - y)[a.length >> 1]; }); }); }""", [b, [list(p) for p in pts]])
    gr = {'the main screen': at((14, 450), (300, 500), (500, 300))}; ev(pg, 'setEdH(EDH.length)'); time.sleep(.6); gr['the editor over the whole window'] = at((700, 600), (1300, 500)); ev(pg, 'setEdH(0)'); time.sleep(.5)
    key(pg, 'Meta+p'); time.sleep(.7); gr['the window of files'] = at((40, 450), (1400, 450)); key(pg, 'Escape'); time.sleep(.4)
    for k, v in gr.items(): check(f'{k}: the ground is milk, not baked milk', all(12 <= c[0] - c[2] <= 19 and 3 <= c[0] - c[1] <= 8 and sum(c) > 670 for c in v), v)
    # the main screen: before the filter no colour of its layers is cold; the first palette is that of the mock-up as it comes out of the filter
    cold = ev(pg, """(() => { const out = {}, add = (e, p, s) => { for (const m of s.matchAll(/rgba?\\(([^)]*)\\)/g)) { const [r, g, b, a = 1] = m[1].split(',').map(Number); if (a > .02 && b - r > 2) out[(e.id || e.className.baseVal || e.className || e.tagName) + ' ' + p] = m[0]; } };
      for (const l of document.querySelectorAll('.hero > :not(canvas, ' + LT_WIN + ')')) for (const e of [l, ...l.querySelectorAll('*')]) { if (e.closest('#hl, #stick') || !e.getClientRects().length) continue; for (const q of ['', '::before', '::after']) { const s = getComputedStyle(e, q || null); if (q && s.content === 'none') continue;
        add(e, q + 'color', s.color); add(e, q + 'ground', s.backgroundColor + s.backgroundImage.replace(/url\\([^)]*\\)/g, '')); for (const k of ['Top', 'Right', 'Bottom', 'Left']) if (parseFloat(s['border' + k + 'Width'])) add(e, q + 'border', s['border' + k + 'Color']); if (e instanceof SVGElement && !q) add(e, 'svg', s.fill + s.stroke); add(e, q + 'shadow', s.boxShadow + s.textShadow); } } return out; })()""")
    check('the main screen: no cold colour in its layers', not cold, (len(cold), dict(list(cold.items())[:12])))
    seen = lambda h: (lambda i: [round(min(255, max(0, 2 * (.213 * i[0] + .715 * i[1] + .072 * i[2]) - v))) for v in i])([255 - min(255, v * 1.3) for v in (map(int, re.findall(r'\d+', h)) if h[0] == 'r' else [int(h[j:j + 2], 16) for j in (1, 3, 5)])])
    MOCK = {'--sx': '1f1814', '--sk': 'a33a25', '--ss': '47603f', '--sf': '2f4960', '--st': '654616', '--sn': '8a4a18', '--sc': '736559', '--so': '4b4038'}
    ev(pg, 'setSyn(0)'); got = {k: seen(ev(pg, f"getComputedStyle(document.documentElement).getPropertyValue('{k}').trim()")) for k in MOCK}
    check('the first palette: the colours of the mock-up (the comment a step darker, 4.5 on this paper)', all(max(abs(v - int(MOCK[k][i:i + 2], 16)) for v, i in zip(c, (0, 2, 4))) <= 4 for k, c in got.items()), got)
    p = ev(pg, PIX + '([[W * .97, H * .4], [20, H * .5], [W * .3, H * .1], [bx + RAD * .3, by + RAD * 1.2]])')
    check('the paper: warm and light, the shadow under the ball', all(min(c) > 170 and 9 < c[0] - c[2] < 22 for c in p[:3]) and sum(p[3]) < sum(p[0]) - 100, p)
    check('the paper is drawn at the size of the window', ev(pg, '[glC.width, glC.height]') == ev(pg, '[Math.round(W * DPR), Math.round(H * DPR)]'), ev(pg, '[glC.width, W, DPR]'))
    check('the ball and the sheets are drawn', .2 < ev(pg, INK) < .7, ev(pg, INK))
    c = ev(pg, "(() => { const d = " + OBJ + "(20, 3), k = ownC.width / ownBox[2], at = (x, y) => { const i = (Math.round((by + y * RAD - ownBox[1]) * k) * ownC.width + Math.round((bx + x * RAD - ownBox[0]) * k)) * 4; return [d[i], d[i + 1], d[i + 2], d[i + 3]]; }; let whole = 0, n = 0; for (let y = -.8; y <= .8; y += .05) for (let x = -.8; x <= .8; x += .05) if (x * x + y * y < .6) { n++; const c = at(x, y); if (c[3] === 255) whole++; } return whole / n; })()")
    check('the ball has no holes to the ground', c == 1, c)

    # the dark of the inside: seen at rest where a sheet has left, gone when the ball is whole
    DARK = "(sv => { const d = " + OBJ + "(20, sv), k = ownC.width / ownBox[2]; let n = 0; for (let j = 0; j < ownC.height; j++) for (let i = 0; i < ownC.width; i++) { const x = (i / k + ownBox[0] - bx) / RAD, y = (j / k + ownBox[1] - by) / RAD; if (x * x + y * y > .5) continue; const q = (j * ownC.width + i) * 4, r = d[q], g = d[q + 1], b = d[q + 2]; if (r > 70 && r < 125 && r - g > 18 && r - g < 36 && g - b > 5 && g - b < 20) n++; } return n; })"
    ev(pg, 'SC().saved(-1)'); a, b = ev(pg, DARK + '(-1)'), ev(pg, DARK + '(3)'); check('a save: every sheet is in its place, the inside is not seen', a > 4000 and b < a * .06, (a, b))
    g = ev(pg, "(() => { SC().saved(-1); const v = [-1, 0, .5, 1.6, 4, 13.5].map(ogGather); SC().saved(3); const w = [0, .5, 1.6].map(ogGather); SC().saved(-1); ogAt = 0; const h = ogGather(9); SC().saved(9); const q = [h, ogGather(0)]; SC().saved(-1); return { v, w, q }; })()")
    check('the gathering: whole in 1.6 s, loose again after 13 s', g['v'][:2] == [0, 0] and 0 < g['v'][2] < 1 and g['v'][3:] == [1, 1, 0], g)
    check('a save on a whole ball leaves it whole, on a half loose one goes on from there', g['w'] == [1, 1, 1] and 0 < g['q'][0] < 1 and abs(g['q'][0] - g['q'][1]) < 1e-9, g)
    type_text(pg, '// one\n', False); save(pg); ok = waits(pg, 'ownSv(performance.now() / 1000) > 1.7 && ogGather(ownSv(performance.now() / 1000)) === 1', 'whole', 6)
    ev(pg, "(() => { window.__min = 2; const f = SC().draw; SC().draw = function (o, t, dt, sv) { __min = Math.min(__min, ogGather(sv)); return f.apply(this, arguments); }; window.__f = f; return 0; })()")
    type_text(pg, '// two\n', False); save(pg); time.sleep(.8); m = ev(pg, '__min'); ev(pg, '(SC().draw = __f, 0)'); check('Cmd+S twice in a row: the ball is whole all the time', ok and m == 1, (ok, m))

    r = ev(pg, f"(() => {{ SC().saved(-1); const v = t => {DIFF}({OBJ}(t, -1), {OBJ}(t + .1, -1)); const med = a => a.sort((x, y) => x - y)[a.length >> 1]; return [60, 36000].map(t => med([0, 7, 14, 21, 28].map(i => v(t + i)))); }})()")
    check('after ten hours the sheets move as in the first minute', 0 < r[1] < r[0] * 1.5 and r[1] > r[0] / 1.5, r)
    lp = ev(pg, f"{DIFF}({OBJ}(3599.99, -1), {OBJ}(3600.01, -1))"); check('no jump where the hour begins again', lp < r[0], (lp, r[0]))

    lost = ev(pg, "(() => { window.__l = ownGl; window.__x = ownGl.g.getExtension('WEBGL_lose_context'); __x.loseContext(); return true; })()"); time.sleep(.5)
    lost = ev(pg, 'ownGl === __l && ownGl.g.isContextLost()'); ev(pg, '__x.restoreContext()'); ok = waits(pg, f'!ownGl.g.isContextLost() && {INK} > .2', 'the ball again', 5); check('a lost context: the ball is back after the restore', lost and ok, (lost, ok))

    ev(pg, "(() => { let pf = Infinity; const c = window.__n = { gl: 0, fr: 0, ob: 0, late: 0 }, d = gl.drawArrays, f = drawFrame, g = ownGl.g, s = g.drawArrays; gl.drawArrays = function () { c.gl++; return d.apply(this, arguments); }; drawFrame = function (ms) { c.fr++; if (holds && ms - pf >= 29.9) c.late++; pf = ms; return f.apply(this, arguments); }; g.drawArrays = function () { c.ob++; return s.apply(this, arguments); }; return true; })()")
    def quiet(): waits(pg, '!running', 'the frame already asked for'); ev(pg, 'Object.assign(__n, { gl: 0, fr: 0, ob: 0, late: 0 })'); time.sleep(1.5); return ev(pg, '({ ...__n })')
    time.sleep(2); n = ev(pg, '({ ...__n })'); check('at work: the paper is not drawn again, the ball by two calls in every second frame', n['gl'] == 0 and 0 < n['ob'] <= n['fr'] + n['late'] + 2, n)
    ms = ev(pg, "(() => { const a = []; for (let i = 0; i < 80; i++) { const q = performance.now(); SC().draw(ownG, 30 + i / 30, .03, -1); a.push(performance.now() - q); } return a.sort((x, y) => x - y)[40]; })()"); print('   script of a frame of the ball, ms:', ms)
    ev(pg, 'gitToggle(true)'); time.sleep(.8); a = quiet(); ev(pg, 'gitToggle(false)'); time.sleep(.8); ev(pg, 'setEdH(EDH.length)'); time.sleep(.5); b = quiet(); ev(pg, 'setEdH(0)'); time.sleep(.5)
    check('the scene is not seen: no frames, no draws', all(v == 0 for x in (a, b) for v in x.values()), (a, b))

    # the box, in a window tall enough for all of it: nothing reaches its edges through the hour, at rest and gathering
    pg.set_viewport_size({'width': 1440, 'height': 1250}); wait(pg, 'H > 1100 && ownC.height > 0', 'the new size'); time.sleep(.6)
    cut = ev(pg, "(() => { const w = ownC.width, h = ownC.height, bad = []; for (let i = 0; i < 480; i++) { const t = i * 7.47; const d = " + OBJ + "(t, i % 6 ? -1 : .8); let n = 0; for (let x = 0; x < w; x++) n += (d[x * 4 + 3] > 0) + (d[((h - 1) * w + x) * 4 + 3] > 0); for (let y = 0; y < h; y++) n += (d[y * w * 4 + 3] > 0) + (d[(y * w + w - 1) * 4 + 3] > 0); if (n) bad.push([t, n]); } return { bad, box: ownBox, H }; })()")
    check('no sheet is cut by the box', not cut['bad'] and cut['box'][1] + cut['box'][3] < cut['H'], cut); pg.set_viewport_size({'width': 1440, 'height': 900}); time.sleep(.6)

    ev(pg, 'setTheme(11)'); time.sleep(.3); du = ev(pg, "[scene, getComputedStyle(hero).backgroundColor, $('lightCss').textContent.includes('176,64,42'), " + SIZE + ']')
    check('to «пыль»: its own colours and the usual size of the shader', du == ['dust', 'rgb(223, 227, 226)', False, True], du)
    # the choice is kept by the name; a number was kept before, when «оригами» was the 13th and «закат» the 14th: the same theme opens, and from then on by its name
    was = {}   # marked as not saved yet, else the set of the machine puts its own theme back
    for raw in ('12', '13', '11', '3', '14', '-1', '"нет такой"', '"пыль"'):
        ev(pg, f"(localStorage.setItem('beacon-theme', '{raw}'), pf.dirty.add('beacon-theme'), prefKeep(), true)"); pg.reload(); ready(pg); was[raw] = ev(pg, "[THEMES[themeI][0], localStorage.getItem('beacon-theme')]")
    want = {'12': 'оригами', '13': 'закат', '11': 'пыль', '3': 'янтарь', '14': 'маяк', '-1': 'маяк', '"нет такой"': 'маяк', '"пыль"': 'пыль'}
    check('a stored number of the old order opens the theme it meant, a name its own, junk the first', was == {k: [v, f'"{v}"'] for k, v in want.items()}, was)
    ev(pg, "setTheme(THEMES.findIndex(t => t[0] === 'оригами'))"); time.sleep(.3); pg.reload(); ready(pg); check('after a reload: «оригами» from the start', ev(pg, f"scene === 'origami' && $('own').width > 0 && {LIGHT} && glC.width === Math.round(W * DPR)"))
    ev(pg, 'setTheme(0)'); time.sleep(.4); left = ev(pg, "[...document.documentElement.style].filter(k => k.startsWith('--lt-'))")
    check('back to «маяк»: no mark, no colour left, the canvas let go, the shader of the old size', not left and not ev(pg, LIGHT) and ev(pg, "$('own').width === 0 && ownGl === null") and ev(pg, SIZE), (left, ev(pg, '[glC.width, glC.height, glScale]')))
    check('no errors', not pg.errs, pg.errs[:3]); stop(srv)
done('theme_origami')
