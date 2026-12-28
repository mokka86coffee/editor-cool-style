# «закат» (scene/zakat.js): the third light theme, the first one of pictures. It is in the list and turns on; its pictures are asked for only then and let go with it; the sky is drawn once, again only
# while the sun burns up or fades after a save; the clouds, the town and the 24 glasses by the video card in seven calls, not cut by their box; a second save goes on from where it was; plain paper
# without the pictures; no work while the scene is not seen; a lost context comes back.
#   python3 .claude/tests/theme_zakat.py
from beacon_test import *
import re

LIGHT = "document.documentElement.hasAttribute('data-light')"
SIZE = '(k => glC.width === Math.round(W * k) && glC.height === Math.round(H * k))(Math.min(1, 1100 / W) * glScale)'
# points of the shader in RAD from the centre, y up, sv seconds after a save
SKY = """((sv, pts) => { SC().saved(-1); ownAt = sv < 0 ? -1e9 : performance.now() / 1000 - sv; const o = new Uint8Array(4), k = glC.width / W; for (let i = 0; i < 2; i++) { glDirty = true; drawFrame(performance.now()); }
  const r = pts.map(([x, y]) => { gl.readPixels(Math.round((bx + x * RAD) * k), Math.round(glC.height - (by - y * RAD) * k), 1, 1, gl.RGBA, gl.UNSIGNED_BYTE, o); return [...o].slice(0, 3); }); ownAt = -1e9; return r; })"""
# the object at the time t, sv seconds after a save: its pixels
OBJ = "((t, sv) => { SC().saved(-1); ownG.clearRect(0, 0, W, H); SC().draw(ownG, t, .03, sv); return ownG.getImageData(0, 0, ownC.width, ownC.height).data; })"
INK = "(() => { const d = " + OBJ + "(20, -1); let k = 0; for (let i = 3; i < d.length; i += 4) if (d[i] > 40) k++; return k / (d.length / 4); })()"
DIFF = "((a, b) => { let s = 0; for (let i = 0; i < a.length; i++) s += Math.abs(a[i] - b[i]); return s / a.length; })"

d = project({'src/a.ts': 'export const a = 1;\n', 'src/b.ts': 'export const b = 2;\n'}, git=True); open(os.path.join(d, 'src/b.ts'), 'a').write('// changed\n')
BIN = build()
with browser() as br:
    srv = start(BIN, d); pg = page(br, srv.url); asked = []; pg.on('request', lambda r: '/img/' in r.url and asked.append(r.url.split('/img/')[1]))
    pg.reload(); ready(pg); open_file(pg, 'a.ts'); wait(pg, 'rd.lay && rd.chg.length === 1', 'the radar')
    names = ev(pg, 'THEMES.map(t => t[0])'); check('«закат» is right after «пыль»', names[11:13] == ['пыль', 'закат'], names)
    if 'закат' not in names: done('theme_zakat')
    for _ in range(20):
        if 'пыль' in ev(pg, "$('themeBtn').textContent"): break
        ev(pg, "$('themeBtn').click()"); time.sleep(.1)
    time.sleep(.3); check('the twelve themes before it ask for no picture', not asked, asked)
    ev(pg, "$('themeBtn').click()"); ok = waits(pg, 'picsGot && ownGl && ownGl.u', 'the pictures', 8)
    check('the menu turns it on: its scene, the light mark, the object in place of the ring', ev(pg, f"scene === 'zakat' && {LIGHT} && 'own' in document.documentElement.dataset && SC().light === LIGHTS.zakat"), ev(pg, 'scene'))
    check('its five pictures are asked for, once', ok and sorted(asked) == sorted(f'zakat/{n}.webp' for n in ('in1', 'in2', 'out', 'town', 'soft')), asked)
    row = ev(pg, "(() => { const a = Object.keys(LIGHTS.origami.css), b = LIGHTS.zakat.css; return [a.filter(k => !(k in b)), Object.keys(LIGHTS.origami).filter(k => !(k in LIGHTS.zakat)), getComputedStyle(hero).backgroundColor]; })()")
    check('its row of LIGHTS is whole, the ground is its paper', row == [[], [], 'rgb(217, 213, 207)'], row)
    time.sleep(1)
    time.sleep(1.6)   # the transitions of the colours
    # the main screen: before the filter no colour of its layers is cold; the first palette is that of the mock-up as it comes out of the filter
    cold = ev(pg, """(() => { const out = {}, add = (e, p, s) => { for (const m of s.matchAll(/rgba?\\(([^)]*)\\)/g)) { const [r, g, b, a = 1] = m[1].split(',').map(Number); if (a > .02 && b - r > 2) out[(e.id || e.className.baseVal || e.className || e.tagName) + ' ' + p] = m[0]; } };
      for (const l of document.querySelectorAll('.hero > :not(canvas, ' + LT_WIN + ')')) for (const e of [l, ...l.querySelectorAll('*')]) { if (e.closest('#hl, #stick') || !e.getClientRects().length) continue; for (const q of ['', '::before', '::after']) { const s = getComputedStyle(e, q || null); if (q && s.content === 'none') continue;
        add(e, q + 'color', s.color); add(e, q + 'ground', s.backgroundColor + s.backgroundImage.replace(/url\\([^)]*\\)/g, '')); for (const k of ['Top', 'Right', 'Bottom', 'Left']) if (parseFloat(s['border' + k + 'Width'])) add(e, q + 'border', s['border' + k + 'Color']); if (e instanceof SVGElement && !q) add(e, 'svg', s.fill + s.stroke); add(e, q + 'shadow', s.boxShadow + s.textShadow); } } return out; })()""")
    check('the main screen: no cold colour in its layers', not cold, (len(cold), dict(list(cold.items())[:12])))
    seen = lambda h: (lambda i: [round(min(255, max(0, 2 * (.213 * i[0] + .715 * i[1] + .072 * i[2]) - v))) for v in i])([255 - min(255, v * 1.3) for v in (map(int, re.findall(r'\d+', h)) if h[0] == 'r' else [int(h[j:j + 2], 16) for j in (1, 3, 5)])])
    MOCK = {'--sx': '191716', '--sk': '9c3b0e', '--ss': '3c5b49', '--sf': '2f465f', '--st': '584519', '--sn': '874205', '--sc': '5e5a57', '--so': '434040'}
    ev(pg, 'setSyn(0)'); got = {k: seen(ev(pg, f"getComputedStyle(document.documentElement).getPropertyValue('{k}').trim()")) for k in MOCK}
    check('the first palette: the colours of the mock-up, the comment darker', all(max(abs(v - int(MOCK[k][i:i + 2], 16)) for v, i in zip(c, (0, 2, 4))) <= 4 for k, c in got.items()), got)
    con = lambda h: (lambda L: (max(L) + .05) / (min(L) + .05))([sum(k * ((v / 255 / 12.92) if v / 255 <= .04045 else ((v / 255 + .055) / 1.055) ** 2.4) for k, v in zip((.2126, .7152, .0722), c)) for c in (h, (217, 213, 207))])
    low = {k: round(con(c), 2) for k, c in got.items() if con(c) < (7 if k in ('--sx', '--so') else 4.5)}; check('and they read on the paper: text and signs 7, the rest 4.5', not low, low)
    near = ev(pg, "[...$('lightCss').sheet.cssRules].filter(r => /22, 18, 10/.test(r.cssText)).length"); check('no ground of «оригами» in its twins', near == 0, near)
    halo = ev(pg, "(() => { const s = getComputedStyle(document.querySelector('#ringName text')); return [s.paintOrder.split(' ')[0], s.stroke, parseFloat(s.strokeWidth) >= 3]; })()"); check('the name along the ring has an edge of the paper under its letters', halo[0] == 'stroke' and halo[2] and all(abs(v - m) <= 4 for v, m in zip(map(int, re.findall(r'\d+', halo[1])), (45, 41, 35))), halo)

    # D494: the object is three quarters of its first size round the same point, the name and the buttons stay. The ring is the brightest green on the line up from the centre, .98 of the object's radius
    ys = [.5 + i * .005 for i in range(121)]; up = ev(pg, SKY + f'(-1, {[[0, y] for y in ys]})'); top = ys[max(range(121), key=lambda i: up[i][1])]
    size = ev(pg, "[ownBox[2] / RAD, (bx - ownBox[0]) / RAD, ...SC().bare, (parseFloat($('gitBtn').style.left) - bx) / RAD]")
    check('the object: the ring, the box and the bare place are of .75, the buttons where they were', abs(top - .98 * .75) < .012 and all(abs(a - b) < .015 for a, b in zip(size, (5.1 * .75, 2.75 * .75, -1.9 * .75, .55 * .75, 1.75 * .75, 1.82))), (top, size))
    PTS = '[[.10, -.18], [.45, .22], [-1.6, .9], [.82, .38]]'
    a, b = ev(pg, SKY + f'(-1, {PTS})'), ev(pg, SKY + f'(3, {PTS})')
    check('the sun, the sky in the ring and the paper round it', a[0][0] > 245 and a[0][1] > 200 and a[1][0] - a[1][2] > 50 and max(a[2]) - min(a[2]) < 30 and min(a[2]) > 180, a)
    far = ev(pg, SKY + '(-1, [[0, 3], [-2.4, 1.6], [2.9, 1.6]])'); check('the paper away from the scene is that of the mock-up, #d9d5cf', all(abs(v - m) <= 10 for c in far for v, m in zip(c, (217, 213, 207))), far)
    check('a save: the sky and the halo are brighter', sum(b[1]) > sum(a[1]) + 8 and b[3] != a[3], (a, b))
    check('the sky is drawn at the size of the window', ev(pg, '[glC.width, glC.height]') == ev(pg, '[Math.round(W * DPR), Math.round(H * DPR)]'))
    i = ev(pg, INK); check('the clouds, the town and the glasses are drawn', .3 < i < .8, i)
    check('a save moves the clouds and the glasses, the time alone hardly', ev(pg, f"{DIFF}({OBJ}(20, -1), {OBJ}(20, 3))") > 3 * ev(pg, f"{DIFF}({OBJ}(20, -1), {OBJ}(20.1, -1))"))
    g = ev(pg, "(() => { SC().saved(-1); const v = [-1, 0, .5, 1.4, 4, 13.5].map(zkGlow); SC().saved(3); const w = [0, .5, 1.4].map(zkGlow); SC().saved(-1); const h = zkGlow(9); SC().saved(9); const q = [h, zkGlow(0)]; SC().saved(-1); return { v, w, q }; })()")
    check('the glow: full in 1.4 s, gone after 13 s', g['v'][:2] == [0, 0] and 0 < g['v'][2] < 1 and g['v'][3:] == [1, 1, 0], g)
    check('a second save goes on from the glow there was', g['w'] == [1, 1, 1] and 0 < g['q'][0] < 1 and abs(g['q'][0] - g['q'][1]) < 1e-9, g)

    ev(pg, "(() => { let pf = Infinity; const c = window.__n = { gl: 0, fr: 0, ob: 0, late: 0 }, d = gl.drawArrays, f = drawFrame, g = ownGl.g, s = g.drawArrays, o = SC().draw; gl.drawArrays = function () { c.gl++; return d.apply(this, arguments); }; drawFrame = function (ms) { c.fr++; if (holds && ms - pf >= 29.9) c.late++; pf = ms; return f.apply(this, arguments); }; g.drawArrays = function () { c.ob++; return s.apply(this, arguments); }; return true; })()")
    zero = lambda: ev(pg, '(Object.assign(__n, { gl: 0, fr: 0, ob: 0, late: 0 }), 0)')
    time.sleep(.5); zero(); time.sleep(2); n = ev(pg, '({ ...__n })'); check('at rest: the sky is not drawn again, the object by seven calls in every second frame', n['gl'] == 0 and 0 < n['ob'] <= 7 * ((n['fr'] + n['late']) / 2 + 1), n)
    type_text(pg, '// one\n', False); save(pg); ok = waits(pg, 'zkGlow(ownSv(performance.now() / 1000)) === 1', 'the glow', 6); n = ev(pg, '__n.gl'); check('a save in the editor: the sky is drawn while the sun burns up', ok and n > 0, n)
    time.sleep(.3); zero(); time.sleep(1); held = ev(pg, '__n.gl'); check('the sun at its brightest: not drawn again', held == 0, held)
    waits(pg, 'ownSv(performance.now() / 1000) > 13.2 || ownSv(performance.now() / 1000) < 0', 'the end of it', 16); time.sleep(.3); n = ev(pg, '__n.gl'); zero(); time.sleep(1); m = ev(pg, '__n.gl'); check('it fades and by the 14th second stands still again', n > 10 and m == 0, (n, m))
    ms = ev(pg, "(() => { const a = []; for (let i = 0; i < 80; i++) { const q = performance.now(); SC().draw(ownG, 30 + i / 30, .03, -1); a.push(performance.now() - q); } return a.sort((x, y) => x - y)[40]; })()"); print('   script of a frame of the object, ms:', ms)
    def quiet(): waits(pg, '!running', 'the frame already asked for'); zero(); time.sleep(1.5); return ev(pg, '({ ...__n })')
    ev(pg, 'gitToggle(true)'); time.sleep(.8); a = quiet(); ev(pg, 'gitToggle(false)'); time.sleep(.8); ev(pg, 'setEdH(EDH.length)'); time.sleep(.5); b = quiet(); ev(pg, 'setEdH(0)'); time.sleep(.5)
    check('the scene is not seen: no frames, no draws', all(v == 0 for x in (a, b) for v in x.values()), (a, b))

    lost = ev(pg, "(() => { window.__l = ownGl; window.__x = ownGl.g.getExtension('WEBGL_lose_context'); __x.loseContext(); return true; })()"); time.sleep(.5)
    lost = ev(pg, 'ownGl === __l && ownGl.g.isContextLost()'); ev(pg, '__x.restoreContext()'); ok = waits(pg, f'!ownGl.g.isContextLost() && {INK} > .3', 'the town again', 5); check('a lost context: the town is back after the restore', lost and ok, (lost, ok))

    # the box, in a window tall enough for all of it: nothing but the faint end of a shadow reaches its edges, at rest and after a save
    pg.set_viewport_size({'width': 1440, 'height': 1400}); wait(pg, 'H > 1300 && ownC.height > 0', 'the new size'); time.sleep(.6)
    cut = ev(pg, "(() => { const w = ownC.width, h = ownC.height; let top = 0; for (let i = 0; i < 40; i++) { const d = " + OBJ + "(i * 31.7, i % 2 ? -1 : 3); for (let x = 0; x < w; x++) top = Math.max(top, d[x * 4 + 3], d[((h - 1) * w + x) * 4 + 3]); for (let y = 0; y < h; y++) top = Math.max(top, d[y * w * 4 + 3], d[(y * w + w - 1) * 4 + 3]); } return { top, box: ownBox, H }; })()")
    check('nothing is cut by the box', cut['top'] <= 2 and cut['box'][1] + cut['box'][3] < cut['H'], cut); pg.set_viewport_size({'width': 1440, 'height': 900}); time.sleep(.6)

    ev(pg, 'setTheme(THEMES.length - 1)'); time.sleep(.4); og = ev(pg, "[scene, getComputedStyle(hero).backgroundColor, picsOf, picsGot, $('lightCss').textContent.includes('168,67,16')]")
    check('to «оригами»: its own colours, the pictures let go', og == ['origami', 'rgb(237, 231, 221)', '', None, False], og)
    # one picture does not come: the paper, no sun, no error
    ev(pg, "(PICS.zakat.push('nope'), setTheme(12), true)"); time.sleep(1); p = ev(pg, SKY + '(3, [[.10, -.18], [.45, .22], [-1.6, .9]])')
    check('a picture did not come: plain paper, after a save too', ev(pg, "scene === 'zakat' && picsGot === null") and all(max(c) - min(c) < 30 and min(c) > 180 for c in p) and ev(pg, INK) == 0, p)
    pg.reload(); ready(pg); check('after a reload: «закат» from the start', waits(pg, f"scene === 'zakat' && picsGot && ownGl && {LIGHT} && {INK} > .3", 'the town', 8))
    ev(pg, 'setTheme(0)'); time.sleep(.4); left = ev(pg, "[...document.documentElement.style].filter(k => k.startsWith('--lt-'))")
    check('back to «маяк»: no mark, no colour left, the canvas and the pictures let go, the shader of the old size', not left and not ev(pg, LIGHT) and ev(pg, "$('own').width === 0 && ownGl === null && picsGot === null && picsOf === ''") and ev(pg, SIZE), left)
    errs = [e for e in pg.errs if 'ERR_FAILED' not in str(e)]; check('no errors', not errs, errs[:3]); stop(srv)
done('theme_zakat')
