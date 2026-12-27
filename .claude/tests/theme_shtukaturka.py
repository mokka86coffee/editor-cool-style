# «штукатурка» (scene/shtukaturka.js): the fourth light theme, the second one of pictures: a breach in a plastered wall, a town with domes in it, a lamp in the tower. It stands between «закат» and
# «оригами» and turns on; its three pictures are asked for only then and let go with it; the wall is put together once for a layout and not drawn again; the light of the lamp turns by two calls of the
# video card; a save makes it flare up and crumbs fall, in 9 seconds all is back, a second save goes on from where it was; plain paper without the pictures; no work while the scene is not seen; a lost
# context, of the object or of the wall, comes back; no seam in a wide or a tall window.
#   python3 .claude/tests/theme_shtukaturka.py
from beacon_test import *
import re

LIGHT = "document.documentElement.hasAttribute('data-light')"
SIZE = '(k => glC.width === Math.round(W * k) && glC.height === Math.round(H * k))(Math.min(1, 1100 / W) * glScale)'
ON = "setTheme(THEMES.findIndex(t => t[0] === 'штукатурка'))"
# the wall alone, at points in css px of the window
WALL = """((pts) => { const o = new Uint8Array(4), k = glC.width / W; for (let i = 0; i < 2; i++) { glDirty = true; drawFrame(performance.now()); }
  return pts.map(([x, y]) => { gl.readPixels(Math.round(x * k), Math.round(glC.height - y * k), 1, 1, gl.RGBA, gl.UNSIGNED_BYTE, o); return [...o].slice(0, 3); }); })"""
# the mean of a square of 40 px of the wall
MEAN = """((pts) => { const k = glC.width / W, n = Math.round(40 * k), o = new Uint8Array(n * n * 4); for (let i = 0; i < 2; i++) { glDirty = true; drawFrame(performance.now()); }
  return pts.map(([x, y]) => { gl.readPixels(Math.round(x * k - n / 2), Math.round(glC.height - y * k - n / 2), n, n, gl.RGBA, gl.UNSIGNED_BYTE, o); const s = [0, 0, 0]; for (let i = 0; i < o.length; i++) if (i % 4 < 3) s[i % 4] += o[i]; return s.map(v => +(v / n / n).toFixed(1)); }); })"""
# the light at the time t, sv seconds after a save, no crumbs: its pixels
OBJ = "((t, sv) => { SC().saved(-1); shCrumbs.length = 0; ownG.clearRect(0, 0, W, H); SC().draw(ownG, t, 0, sv); return ownG.getImageData(0, 0, ownC.width, ownC.height).data; })"
INK = "(() => { const d = " + OBJ + "(20, -1); let k = 0; for (let i = 3; i < d.length; i += 4) if (d[i] > 20) k++; return k / (d.length / 4); })()"
SUM = "((d) => { let s = 0; for (let i = 3; i < d.length; i += 4) s += d[i]; return s / d.length * 4; })"
DIFF = "((a, b) => { let s = 0; for (let i = 0; i < a.length; i++) s += Math.abs(a[i] - b[i]); return s / a.length; })"

d = project({'src/a.ts': 'export const a = 1;\n', 'src/b.ts': 'export const b = 2;\n'}, git=True); open(os.path.join(d, 'src/b.ts'), 'a').write('// changed\n')
BIN = build()
with browser() as br:
    srv = start(BIN, d); pg = page(br, srv.url); asked = []; pg.on('request', lambda r: '/img/sh' in r.url and asked.append(r.url.split('/img/')[1]))
    pg.reload(); ready(pg); open_file(pg, 'a.ts'); wait(pg, 'rd.lay && rd.chg.length === 1', 'the radar')
    names = ev(pg, 'THEMES.map(t => t[0])'); check('«штукатурка» is the 14th: after «закат», before «оригами»', names[12:] == ['закат', 'штукатурка', 'оригами'], names)
    if 'штукатурка' not in names: done('theme_shtukaturka')
    kept = [ev(pg, f"themeAt(JSON.stringify({n!r}))") for n in names]; old = [ev(pg, f"THEMES[themeAt('{n}')][0]") for n in (11, 12, 13)]
    check('a choice kept before opens the same theme', kept == list(range(len(names))) and old == ['пыль', 'оригами', 'закат'], (kept, old))
    for _ in range(20):
        if 'закат' in ev(pg, "$('themeBtn').textContent"): break
        ev(pg, "$('themeBtn').click()"); time.sleep(.1)
    time.sleep(.3); check('the thirteen themes before it do not ask for its pictures', not asked, asked)
    ev(pg, "$('themeBtn').click()"); ok = waits(pg, "scene === 'shtukaturka' && picsGot && ownGl && ownGl.u && ownGl.u.key", 'the pictures', 8)
    check('the menu turns it on: its scene, the light mark, the object in place of the ring', ev(pg, f"scene === 'shtukaturka' && {LIGHT} && 'own' in document.documentElement.dataset && SC().light === LIGHTS.shtukaturka"), ev(pg, 'scene'))
    check('its three pictures are asked for, once', ok and sorted(asked) == [f'shtukaturka/{n}.webp' for n in ('ground', 'lamp', 'wall')], asked)
    row = ev(pg, "(() => { const a = Object.keys(LIGHTS.zakat.css), b = LIGHTS.shtukaturka.css; return [a.filter(k => !(k in b)), Object.keys(LIGHTS.zakat).filter(k => !(k in LIGHTS.shtukaturka)), getComputedStyle(hero).backgroundColor]; })()")
    check('its row of LIGHTS is whole, the ground is its paper', row == [[], [], 'rgb(220, 218, 212)'], row)

    far = ev(pg, MEAN + '([[150, 500], [60, 700], [500, 200], [1200, 200], [1380, 420]])'); check('the wall away from the breach is that of the mock-up, 219,218,212', all(abs(v - m) <= 4 for c in far for v, m in zip(c, (219, 218, 212))), far)
    p = ev(pg, WALL + '([[bx, by + 1.3 * RAD], [bx + 1.45 * RAD, by - .2 * RAD], [bx - .6 * RAD, by - .5 * RAD]])'); check('the breach: something darker than the wall is drawn in it', min(sum(c) for c in p) < 560, p)
    check('the wall is drawn at the size of the window', ev(pg, '[glC.width, glC.height]') == ev(pg, '[Math.round(W * DPR), Math.round(H * DPR)]'))
    i = ev(pg, INK); check('the light of the lamp lies on the stones', .05 < i < .8, i)
    a, b = ev(pg, f"{DIFF}({OBJ}(20, -1), {OBJ}(21, -1))"), ev(pg, f"[{SUM}({OBJ}(20, -1)), {SUM}({OBJ}(20, 1)), {SUM}({OBJ}(20, 9))]")
    check('the light turns by itself', a > .3, a); check('a save: it flares up and is back in 9 seconds', b[1] > b[0] * 1.2 and abs(b[2] - b[0]) < .01, b)
    g = ev(pg, "(() => { SC().saved(-1); const v = [-1, 0, .25, .5, 2.4, 8.1].map(shGlow); SC().saved(2); const w = [0, .2, .5].map(shGlow); SC().saved(-1); const h = shGlow(5); SC().saved(5); const q = [h, shGlow(0)]; SC().saved(-1); return { v, w, q }; })()")
    check('the glow: full in half a second, gone after 8', g['v'][:2] == [0, 0] and 0 < g['v'][2] < 1 and g['v'][3:] == [1, 1, 0], g)
    check('a second save goes on from the glow there was', g['w'] == [1, 1, 1] and 0 < g['q'][0] < 1 and abs(g['q'][0] - g['q'][1]) < 1e-9, g)

    ev(pg, "(() => { const c = window.__n = { gl: 0, fr: 0, ob: 0, up: 0 }, d = gl.drawArrays, x = gl.texImage2D, f = drawFrame, g = ownGl.g, s = g.drawArrays, y = g.texImage2D; gl.drawArrays = function () { c.gl++; return d.apply(this, arguments); }; gl.texImage2D = function () { c.up++; return x.apply(this, arguments); }; g.texImage2D = function () { c.up++; return y.apply(this, arguments); }; drawFrame = function () { c.fr++; return f.apply(this, arguments); }; g.drawArrays = function () { c.ob++; return s.apply(this, arguments); }; return true; })()")
    zero = lambda: ev(pg, '(Object.assign(__n, { gl: 0, fr: 0, ob: 0, up: 0 }), 0)')
    time.sleep(.5); zero(); time.sleep(3); n = ev(pg, '({ ...__n })'); c = ev(pg, 'shCrumbs.length')
    check('at rest: the wall is not drawn again, nothing goes to the card, the light by two calls in every second frame', n['gl'] == 0 and n['up'] == 0 and 0 < n['ob'] <= 2 * (n['fr'] / 2 + 1), n); check('at rest: a crumb now and then', c <= 6, c)
    zero(); type_text(pg, '// one\n', False); save(pg); ok = waits(pg, 'shGlow(ownSv(performance.now() / 1000)) === 1', 'the glow', 6); waits(pg, 'shCrumbs.length >= 10', 'the crumbs', 3); c = ev(pg, 'shCrumbs.length'); n = ev(pg, '({ ...__n })')
    check('a save in the editor: the lamp flares up, crumbs fall, the wall stands', ok and 10 <= c <= 160 and n['gl'] == 0 and n['up'] == 0, (c, n))
    waits(pg, 'ownSv(performance.now() / 1000) > 5', 'the fall', 8); c = ev(pg, 'shCrumbs.length'); check('five seconds later they are down', c <= 6, c)
    waits(pg, 'shGlow(ownSv(performance.now() / 1000)) === 0', 'the end of it', 12); n = ev(pg, '({ ...__n })'); check('the light is back, the wall was not touched', n['gl'] == 0 and n['up'] == 0, n)
    ms = ev(pg, "(() => { const a = []; for (let i = 0; i < 80; i++) { const q = performance.now(); SC().draw(ownG, 30 + i / 30, .03, -1); a.push(performance.now() - q); } return a.sort((x, y) => x - y)[40]; })()"); print('   script of a frame of the object, ms:', ms)
    def quiet(): waits(pg, '!running', 'the frame already asked for'); zero(); time.sleep(1.5); return ev(pg, '({ ...__n })')
    ev(pg, 'gitToggle(true)'); time.sleep(.8); a = quiet(); ev(pg, 'gitToggle(false)'); time.sleep(.8); ev(pg, 'setEdH(EDH.length)'); time.sleep(.5); b = quiet(); ev(pg, 'setEdH(0)'); time.sleep(.5)
    check('the scene is not seen: no frames, no draws', all(v == 0 for x in (a, b) for v in x.values()), (a, b))

    halo = ev(pg, "(() => { const f = q => getComputedStyle(document.querySelector(q)).textShadow, s = getComputedStyle(document.querySelector('#ringName text')); return [f('#hl'), f('#term'), s.paintOrder.split(' ')[0], s.stroke]; })()")
    check('the letters of the code, of the terminal and the name have a halo of the paper', all('rgb(30, 28, 24)' in h for h in halo[:2]) and halo[2] == 'stroke' and all(abs(int(v) - m) <= 4 for v, m in zip(re.findall(r'\d+', halo[3]), (39, 37, 31))), (halo[1][-60:], halo[2:]))

    ev(pg, "(() => { window.__l = ownGl; window.__x = ownGl.g.getExtension('WEBGL_lose_context'); __x.loseContext(); return true; })()"); time.sleep(.5)
    lost = ev(pg, 'ownGl === __l && ownGl.g.isContextLost()'); ev(pg, '__x.restoreContext()'); ok = waits(pg, f'!ownGl.g.isContextLost() && {INK} > .05', 'the light again', 5); check('a lost context of the object: the light is back after the restore', lost and ok, (lost, ok))
    PT = '([[bx, by + 1.3 * RAD], [bx + 1.45 * RAD, by - .2 * RAD], [bx - .6 * RAD, by - .5 * RAD], [150, 500]])'; was = ev(pg, WALL + PT)
    ev(pg, "(window.__y = gl.getExtension('WEBGL_lose_context'), __y.loseContext(), true)"); time.sleep(.5); ev(pg, '__y.restoreContext()'); waits(pg, '!gl.isContextLost()', 'the wall', 5); time.sleep(.5); now = ev(pg, WALL + PT); check('a lost context of the wall: the same wall after the restore', was == now, (was, now))

    # the edge of the picture of the wall inside the window: no seam. Along a line the greatest step between two neighbouring means
    for w, h in ((1900, 480), (900, 1300)):
        pg.set_viewport_size({'width': w, 'height': h}); wait(pg, f'W === {w} && ownC.height > 0', 'the new size'); time.sleep(.6)
        far = ev(pg, MEAN + '([[25, 25], [25, H - 25], [W - 25, 25], [W - 25, H - 25], [25, H / 2]])'); check(f'{w} × {h}: the wall goes to every corner', all(abs(v - m) <= 9 for c in far for v, m in zip(c, (219, 218, 212))), far)
    # the box, in a window tall enough for all of it: nothing reaches its edges, at rest and after a save
    pg.set_viewport_size({'width': 1440, 'height': 1400}); wait(pg, 'H > 1300 && ownC.height > 0', 'the new size'); time.sleep(.6)
    cut = ev(pg, "(() => { const w = ownC.width, h = ownC.height; let top = 0; for (let i = 0; i < 24; i++) { const d = " + OBJ + "(i * 1.7, i % 2 ? -1 : 1); for (let x = 0; x < w; x++) top = Math.max(top, d[x * 4 + 3], d[((h - 1) * w + x) * 4 + 3]); for (let y = 0; y < h; y++) top = Math.max(top, d[y * w * 4 + 3], d[(y * w + w - 1) * 4 + 3]); } return { top, box: ownBox, H }; })()")
    check('nothing is cut by the box', cut['top'] <= 3 and cut['box'][1] + cut['box'][3] < cut['H'], cut); pg.set_viewport_size({'width': 1440, 'height': 900}); time.sleep(.6)

    ev(pg, 'setTheme(THEMES.length - 1)'); time.sleep(.4); og = ev(pg, "[scene, picsOf, picsGot, glTex, shCrumbs.length, gl.getError()]"); check('to «оригами»: the pictures, the wall in the card and the crumbs let go', og == ['origami', '', None, None, 0, 0], og)
    ev(pg, "(PICS.shtukaturka.push('nope'), " + ON + ", true)"); time.sleep(1); p = ev(pg, WALL + PT)
    check('a picture did not come: plain paper', ev(pg, "scene === 'shtukaturka' && picsGot === null") and all(abs(v - m) <= 1 for c in p for v, m in zip(c, (220, 218, 212))) and ev(pg, INK) == 0, p)
    pg.reload(); ready(pg); check('after a reload: «штукатурка» from the start', waits(pg, f"scene === 'shtukaturka' && picsGot && ownGl && {LIGHT} && {INK} > .05", 'the light', 8))
    pg.emulate_media(reduced_motion='reduce'); pg.reload(); ready(pg); ok = waits(pg, "still && picsGot && ownGl && ownGl.u && ownGl.u.key", 'the still picture', 8); save(pg); time.sleep(.5); check('reduced motion: a still picture, no crumbs', ok and ev(pg, 'shCrumbs.length === 0 && !running')); pg.emulate_media(reduced_motion='no-preference'); pg.reload(); ready(pg)
    ev(pg, 'setTheme(0)'); time.sleep(.4); left = ev(pg, "[...document.documentElement.style].filter(k => k.startsWith('--lt-'))")
    check('back to «маяк»: no mark, no colour left, the canvas and the pictures let go, the shader of the old size', not left and not ev(pg, LIGHT) and ev(pg, "$('own').width === 0 && ownGl === null && picsGot === null && picsOf === ''") and ev(pg, SIZE), left)
    errs = [e for e in pg.errs if 'ERR_FAILED' not in str(e)]; check('no errors', not errs, errs[:3]); stop(srv)
done('theme_shtukaturka')
