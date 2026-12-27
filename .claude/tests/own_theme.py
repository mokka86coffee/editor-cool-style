# Themes with an object of their own in place of the beacon's ring (scene/own.js: «планета», scene/planet.js; «кольцо», scene/ring.js):
# the two themes and the nine old names; the mark data-own and what it hides; the object's canvas; the lights of the changed files stay
# around the object and open their files, no arcs; the name, GIT and COMMIT to the right in one row; the answer to a save; the sleep;
# the way back to an old theme; a shader that fails to compile falls back to the clouds.
#   python3 .claude/tests/own_theme.py        (OWN_SHOTS=<folder>: also planet-full.png, planet-saved.png)
from beacon_test import *

OLD = ['маяк', 'лёд', 'кислота', 'янтарь', 'пурпур', 'уголь', 'космос', 'океан', 'гроза']
SHOWN = "[...document.querySelectorAll('#ring canvas, #ring .pulse, #ring .glow, #pomo')].filter(e => getComputedStyle(e).display !== 'none').length"
OWN = "'own' in document.documentElement.dataset"
ROW = """(() => { const o = hero.getBoundingClientRect(), b = id => { const r = document.getElementById(id).getBoundingClientRect(); return { l: r.left - o.left, r: r.right - o.left, t: r.top - o.top, b: r.bottom - o.top }; };
  return { g: b('gitBtn'), c: b('cmBtn'), t: b('tag'), bx, by, RAD, W }; })()"""
COUNT = """(() => { const c = window.__n = { gl: 0, fr: 0, arc: 0, late: 0 }; let pf = Infinity;   /* late: the frames after a lost one while the page holds its rate (holds, stage.js): only there may the object be drawn out of turn */ const d = gl.drawArrays; gl.drawArrays = function () { c.gl++; return d.apply(this, arguments); };
  const f = drawFrame; drawFrame = function (ms) { c.fr++; if (holds && ms - pf >= 29.9) c.late++; pf = ms; return f.apply(this, arguments); }; const a = ownG.arc; ownG.arc = function () { c.arc++; return a.apply(this, arguments); }; return true; })()"""
def counted(pg, t=2, asleep=False):
    if asleep: waits(pg, '!running', 'the frame already asked for')            # on a loaded machine it comes late; a scene that does not sleep never stops here
    ev(pg, "Object.assign(__n, { gl: 0, fr: 0, arc: 0, late: 0 })"); time.sleep(t); return ev(pg, "({ ...__n })")

files = {f'src/part{i % 3}/f{i}.ts': f'export const v{i} = {i};\n' for i in range(12)}
files['src/server/saveFile.ts'] = open(os.path.join(REPO, 'web/js/scene/themes.js')).read()
d = project(files, git=True)
for i in (0, 1, 5, 8): open(os.path.join(d, f'src/part{i % 3}/f{i}.ts'), 'a').write('// changed\n')
open(os.path.join(d, 'src/fresh.ts'), 'w').write('export {};\n')

BIN = build()
with browser() as br:
    srv = start(BIN, d); pg = page(br, srv.url); ready(pg); open_file(pg, 'saveFile.ts'); wait(pg, 'rd.lay && rd.chg.length === 5', 'the radar')
    names = ev(pg, 'THEMES.map(t => t[0])')
    check('fifteen themes, the first nine as before', names[:9] == OLD and names[9:] == ['планета', 'кольцо', 'пыль', 'закат', 'штукатурка', 'оригами'], names)
    if len(names) < 15: done('own_theme')
    arcs0 = ev(pg, "$('rdHit').querySelectorAll('path').length"); old = ev(pg, "[$('gitBtn').style.left, $('gitBtn').style.top, $('cmBtn').style.top, $('tag').style.left, $('tag').style.top, glC.width]")
    check('an old theme: no mark, the ring is there, the arcs are targets', not ev(pg, OWN) and ev(pg, SHOWN) == 5 and arcs0 > 0, (ev(pg, SHOWN), arcs0))

    ev(pg, 'setTheme(9)'); time.sleep(.6)
    check('«планета»: its scene, the mark, no sprites of the ring and no timer arc', ev(pg, "scene === 'planet' && " + OWN) and ev(pg, SHOWN) == 0, ev(pg, 'scene'))
    box = ev(pg, "[$('own').width, $('own').offsetWidth, $('own').offsetLeft + $('own').offsetWidth / 2 - bx, $('own').offsetTop + $('own').offsetHeight / 2 - by, RAD]")
    check("the object's canvas: a box of at most 3.2 RAD round the beacon's point", 0 < box[1] <= 3.2 * box[4] + 4 and box[0] > 0 and abs(box[2]) <= 1 and abs(box[3]) <= 1, box)
    L = ev(pg, "({ d: rd.lay.files.map(f => Math.hypot(f.x - bx, f.y - by) / RAD), n: rd.chg.length, arcs: $('rdHit').querySelectorAll('path').length, dots: $('rdHit').querySelectorAll('circle').length })")
    check('the lights: one per changed file, all outside the object, no arcs', L['dots'] == L['n'] == 5 and L['arcs'] == 0 and min(L['d']) >= 1.1 and max(L['d']) <= 1.51, L)
    r = ev(pg, ROW)
    def row_ok(r): return (r['g']['r'] < r['c']['l'] and abs(r['g']['t'] + r['g']['b'] - r['c']['t'] - r['c']['b']) < 2 and r['g']['l'] >= r['bx'] + 1.5 * r['RAD']
                           and r['c']['r'] <= r['W'] and r['t']['l'] >= r['bx'] + 1.5 * r['RAD'] and r['t']['b'] <= r['g']['t'] + 1)
    check('the name over GIT and COMMIT, one row to the right of the object, inside the window', row_ok(r), r)
    xy = ev(pg, "(o => { const f = rd.lay.files.find(f => f.path.endsWith('f5.ts')); return [f.x + o.left, f.y + o.top]; })(hero.getBoundingClientRect())")
    pg.mouse.move(*xy); time.sleep(.3); check('hover on a light: its label, no error', ev(pg, 'rd.hov && rd.hov.f && !!document.querySelector(".rd-lab.on")')); pg.mouse.click(*xy)
    check('a click on a light opens the file', waits(pg, lambda s: s['file'] == 'f5.ts', 'f5', 5))
    pg.mouse.move(5, 5); open_file(pg, 'saveFile.ts')

    ev(pg, 'glScale = 1; sizeGL(); true'); time.sleep(2)
    if os.environ.get('OWN_SHOTS'): pg.screenshot(path=os.path.join(os.environ['OWN_SHOTS'], 'planet-full.png'))
    check('before a save: no reaction', ev(pg, 'ownSv(performance.now() / 1000)') == -1)
    type_text(pg, '// saved\n', False); save(pg); sv = ev(pg, 'ownSv(performance.now() / 1000)')
    check('a save: the reaction runs', 0 <= sv < 6, sv)
    if os.environ.get('OWN_SHOTS'): wait(pg, 'ownSv(performance.now() / 1000) >= 2', 'two seconds'); pg.screenshot(path=os.path.join(os.environ['OWN_SHOTS'], 'planet-saved.png'))
    wait(pg, 'ownSv(performance.now() / 1000) > 5.2', 'the sparks to calm down', 9)

    ev(pg, COUNT); n = counted(pg); print('own_theme: at work, 2 s:', n)
    check('at work: one shader draw in every second frame, at most 94 sparks', 0 < n['gl'] <= (n['fr'] + n['late']) / 2 + 1 and n['arc'] <= 94 * n['gl'], n)
    ev(pg, 'gitToggle(true)'); time.sleep(.8); a = counted(pg, asleep=True); ev(pg, 'gitToggle(false)'); time.sleep(.8)
    ev(pg, 'setEdH(2)'); time.sleep(.5); b = counted(pg, asleep=True); ev(pg, 'setEdH(0)'); time.sleep(.5)
    ev(pg, 'vis = false'); time.sleep(.3); c = counted(pg, asleep=True); ev(pg, 'vis = true; kick()')
    print('own_theme: under git, under the full code, hidden, 2 s each:', a, b, c)
    check('the scene is not seen: no frames, no draws', all(v == 0 for x in (a, b, c) for v in x.values()), (a, b, c))

    ev(pg, "$('gitBtn').querySelector('em').textContent = 'a-very-long-branch-name-that-has-no-room-here +12 -34'"); time.sleep(.3); r = ev(pg, ROW)
    check('a long branch: the row holds, GIT is cut', row_ok(r), r)
    DEF = "(near => near($('gitBtn').style.left, bx) && near($('cmBtn').style.left, bx) && near($('tag').style.left, bx + 16) && near($('gitBtn').style.top, by + RAD * .46) && near($('cmBtn').style.top, by + RAD * .46 + 42) && near($('tag').style.top, by) && $('gitBtn').style.maxWidth === '' && !('ownRow' in document.documentElement.dataset))((v, x) => Math.abs(parseFloat(v) - x) < .01)"
    resize(pg, 870, 900); time.sleep(.5); check('870 px, no room for the row: the name and the buttons where the old themes have them', ev(pg, "!narrow && " + DEF), ev(pg, ROW))
    resize(pg, 1000, 900); time.sleep(.5); check('1000 px: the row', ev(pg, "'ownRow' in document.documentElement.dataset") and row_ok(ev(pg, ROW)), ev(pg, ROW))
    ev(pg, "(window.__b = build, build = () => { throw new Error('build') }, $('cmBtn').style.minWidth = '180px')"); time.sleep(.4)
    check('a button grew and the row has no room, with no build(): the old places at once', ev(pg, DEF), ev(pg, ROW))
    ev(pg, "$('cmBtn').style.minWidth = ''"); time.sleep(.4); check('it shrank: the row again', ev(pg, "'ownRow' in document.documentElement.dataset") and row_ok(ev(pg, ROW)), ev(pg, ROW)); ev(pg, 'build = __b; true')
    resize(pg, 820, 900); time.sleep(.5)
    check('a narrow window: the buttons at the present place, no radar', ev(pg, "narrow && $('gitBtn').style.left === bx + 'px' && $('gitBtn').style.maxWidth === '' && !('ownRow' in document.documentElement.dataset)"))
    resize(pg, 1440, 900); time.sleep(.5); check('and back: the row again', row_ok(ev(pg, ROW)))

    # «кольцо»: straight from the other theme with an object, so the stage has to be laid out for another description
    ev(pg, 'setTheme(10)'); time.sleep(.6)
    check('«кольцо» after «планета»: its scene, the mark, no ring of the beacon, the sparks of the planet let go', ev(pg, "scene === 'ring' && plSparks.length === 0 && " + OWN) and ev(pg, SHOWN) == 0, ev(pg, 'scene'))
    box = ev(pg, "(o => ({ l: o.offsetLeft, t: o.offsetTop, w: o.offsetWidth, h: o.offsetHeight, pw: o.width, ph: o.height, bx, by, RAD, W, H }))($('own'))")
    check('its canvas: up to 2.4 RAD round the point, inside the window, not the whole screen, at most a million pixels', box['pw'] > 0 and abs(box['l'] + 2.4 * box['RAD'] - box['bx']) < 2 and abs(box['t'] + 2.1 * box['RAD'] - box['by']) < 2
          and box['l'] + box['w'] <= box['W'] and box['t'] + box['h'] <= box['H'] and box['w'] * box['h'] < box['W'] * box['H'] / 2 and box['pw'] * box['ph'] <= 1.002e6, box)
    L = ev(pg, "({ d: rd.lay.files.map(f => Math.hypot(f.x - bx, f.y - by) / RAD), n: rd.chg.length, arcs: $('rdHit').querySelectorAll('path').length, dots: $('rdHit').querySelectorAll('circle').length })")
    check('the lights round the ring, no arcs; the row beside it', L['dots'] == L['n'] >= 5 and L['arcs'] == 0 and min(L['d']) >= 1.1 and row_ok(ev(pg, ROW)), L)
    ev(pg, "(() => { const c = __n; c.st = c.gr = 0; const s = ownG.stroke; ownG.stroke = function () { c.st++; return s.apply(this, arguments); }; for (const k of ['createLinearGradient', 'createRadialGradient']) { const f = ownG[k]; ownG[k] = function () { c.gr++; return f.apply(this, arguments); }; } const d = SC().draw; SC().draw = function () { c.dr = (c.dr || 0) + 1; return d.apply(this, arguments); }; return true; })()")
    def rcount(): waits(pg, '!running', 'the frame already asked for'); ev(pg, 'Object.assign(__n, { st: 0, gr: 0, dr: 0 })'); return counted(pg, asleep=True)
    ev(pg, 'Object.assign(__n, { gl: 0, fr: 0, st: 0, gr: 0, dr: 0, late: 0 })'); wait(pg, '__n.dr >= 4', 'four frames of the ring', 60); n = ev(pg, '({ ...__n })'); print('own_theme: «кольцо» at work:', n)   # by frames, not by seconds: without a video card its frame takes hundreds of ms
    check('at work: the background stands still, the ring in every second frame, at most 150 strokes a frame, no new gradients', n['gl'] == 0 and 0 < n['dr'] <= (n['fr'] + n['late']) / 2 + 1 and n['st'] <= 150 * n['dr'] and n['gr'] == 0, n)
    check('and something is drawn', ev(pg, "(() => { const d = ownG.getImageData(0, 0, ownC.width, ownC.height).data; let k = 0; for (let i = 3; i < d.length; i += 4) if (d[i] > 60) k++; return k; })()") > 2000)
    type_text(pg, '// ring\n', False); save(pg); sv = ev(pg, 'ownSv(performance.now() / 1000)'); check('a save: the pulse runs', 0 <= sv < 6, sv)
    q0 = ev(pg, "[glScale, sessionStorage.getItem('beacon-q')]")
    ev(pg, 'slow = 5; fpsN = 0; fpsT = performance.now() / 1000 - 3; drawFrame(performance.now()); true'); time.sleep(.2)
    check('a slow frame does not shrink the background', ev(pg, "[glScale, sessionStorage.getItem('beacon-q')]") == q0, q0)
    ev(pg, 'gitToggle(true)'); time.sleep(.8); a = rcount(); ev(pg, 'gitToggle(false)'); time.sleep(.8)
    ev(pg, 'vis = false'); time.sleep(.3); c = rcount(); ev(pg, 'vis = true; kick()')
    check('«кольцо» is not seen: no frames, no draws', all(v == 0 for x in (a, c) for v in x.values()), (a, c))
    ev(pg, 'glDirty = false; true'); resize(pg, 1300, 800); time.sleep(.8); check('another size: the background is drawn again, the row holds', ev(pg, '__n.gl') > 0 and not ev(pg, 'glDirty') and row_ok(ev(pg, ROW)), ev(pg, '__n'))
    resize(pg, 1440, 900); time.sleep(.5)
    ev(pg, 'setTheme(9)'); time.sleep(.4); check('back to «планета»: its box, the arrays of the ring let go', ev(pg, "scene === 'planet' && rg === null && Math.abs($('own').offsetWidth - 3.2 * RAD) <= 4"))
    ev(pg, 'setTheme(10)'); time.sleep(.3)

    ev(pg, 'setTheme(0)'); time.sleep(.5)
    now = ev(pg, "[$('gitBtn').style.left, $('gitBtn').style.top, $('cmBtn').style.top, $('tag').style.left, $('tag').style.top, Math.round(Math.min(1, 1100 / W) * W)]")
    check('back to «маяк»: no mark, the canvas 0 × 0, everything at its place', not ev(pg, OWN) and ev(pg, "$('own').width + $('own').height + plSparks.length + (rg ? 1 : 0)") == 0 and ev(pg, SHOWN) == 5 and now == old, (now, old))
    check('and the radar is the old one', ev(pg, "Math.abs(rd.lay.rIn - RAD * .42) < 1e-6 && $('rdHit').querySelectorAll('path').length") > 0)
    check('no errors', not pg.errs, pg.errs[:3])

    # the theme is kept: the page starts in it
    ev(pg, 'setTheme(9)'); time.sleep(.4); pg.reload(); ready(pg)
    check('after a reload: «планета» from the start, in its row', ev(pg, "scene === 'planet' && " + OWN) and row_ok(ev(pg, ROW)) and ev(pg, "$('own').width") > 0, ev(pg, 'scene'))
    ev(pg, "(window.__x = gl.getExtension('WEBGL_lose_context')).loseContext()"); time.sleep(.4); ev(pg, '__x.restoreContext()'); time.sleep(.8)
    check('a lost context comes back: the same theme, the same row', ev(pg, "scene === 'planet' && " + OWN) and row_ok(ev(pg, ROW)))
    # a broken shader
    pg.add_init_script("(o => { WebGLRenderingContext.prototype.shaderSource = function (sh, t) { return o.call(this, sh, t.includes('float smoke(') ? t.replace('void main(){', 'void main(){ broken;') : t); }; })(WebGLRenderingContext.prototype.shaderSource)")
    pg.reload(); ready(pg)
    check('a broken shader: the clouds, no mark, the old places', ev(pg, "themeI === 9 && scene === 'matter' && !(" + OWN + ") && Math.abs(parseFloat($('gitBtn').style.left) - bx) < .01 && $('own').width === 0"), ev(pg, 'scene'))
    stop(srv)

    # nothing is changed: the quiet line would lie on the object
    srv = start(BIN, project({'a.ts': 'export const a = 1;\n'}, git=True)); pg = page(br, srv.url); ready(pg); wait(pg, "rd.msg === 'изменений нет'", 'the radar')
    LINE = "getComputedStyle($('rdPath')).display !== 'none'"; a = ev(pg, LINE); ev(pg, 'setTheme(9)'); time.sleep(.4); b = ev(pg, "[scene, " + LINE + "]"); ev(pg, "rd.msg = 'изменения не получены'; rdPathPaint()"); e = ev(pg, LINE)
    ev(pg, "rd.msg = 'изменений нет'; rdPathPaint(); setTheme(0)"); time.sleep(.4); c = ev(pg, LINE)
    check('no changes: «изменений нет» in an old theme, not over the planet, back again; an error is said in both', a and b == ['planet', False] and e and c, (a, b, e, c))
    stop(srv)
done('own_theme')
