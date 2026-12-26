# «пыль» (scene/dust.js): the third theme with an object of its own, and the only light one. It is in the list and turns on; the shader and the dust draw;
# html[data-light] stands in it alone; the layers of the main screen are inverted, the object and the windows are not; the lights of the changed files,
# the name, GIT and COMMIT are round and beside the object; a save gathers the dust; no work while the scene is not seen.
#   python3 .claude/tests/theme_dust.py
from beacon_test import *

LIGHT = "document.documentElement.hasAttribute('data-light')"
INV = "(id => getComputedStyle($(id)).filter.includes('invert(1)'))"
INK = "(() => { const d = ownG.getImageData(0, 0, ownC.width, ownC.height).data; let k = 0; for (let i = 3; i < d.length; i += 4) if (d[i] > 40) k++; return k; })()"
# the picture of the shader, read in the same task it is drawn in; x, y in the window
PIX = """(pts => { drawFrame(performance.now()); drawFrame(performance.now()); const k = glC.width / W, o = new Uint8Array(4); return pts.map(([x, y]) => { gl.readPixels(Math.round(x * k), Math.round(glC.height - y * k), 1, 1, gl.RGBA, gl.UNSIGNED_BYTE, o); return [...o].slice(0, 3); }); })"""
ROW = """(() => { const o = hero.getBoundingClientRect(), b = id => { const r = document.getElementById(id).getBoundingClientRect(); return { l: r.left - o.left, r: r.right - o.left, t: r.top - o.top, b: r.bottom - o.top }; };
  return { g: b('gitBtn'), c: b('cmBtn'), t: b('tag'), bx, by, RAD, W, name: $('tagM').textContent, vis: ['gitBtn', 'cmBtn', 'tagM', 'coords'].every(i => $(i).offsetWidth > 0) }; })()"""

files = {f'src/part{i % 3}/f{i}.ts': f'export const v{i} = {i};\n' for i in range(9)}
files['src/server/saveFile.ts'] = open(os.path.join(REPO, 'web/js/scene/themes.js')).read()
d = project(files, git=True)
for i in (0, 1, 5): open(os.path.join(d, f'src/part{i % 3}/f{i}.ts'), 'a').write('// changed\n')
open(os.path.join(d, 'src/fresh.ts'), 'w').write('export {};\n')
os.remove(os.path.join(d, 'src/part2/f8.ts'))

BIN = build()
with browser() as br:
    srv = start(BIN, d); pg = page(br, srv.url); ready(pg); open_file(pg, 'saveFile.ts'); wait(pg, 'rd.lay && rd.chg.length === 5', 'the radar')
    names = ev(pg, 'THEMES.map(t => t[0])'); check('«пыль» is in the list, right after «кольцо»', names[10:] == ['кольцо', 'пыль'], names)
    if 'пыль' not in names: done('theme_dust')
    on = []
    for i in range(len(names)): ev(pg, f'setTheme({i})'); time.sleep(.1); on.append(ev(pg, f"[{LIGHT}, {INV}('ed') || {INV}('side') || {INV}('tag')]"))
    check('the light mark and the inversion stand in «пыль» alone', on == [[False, False]] * 11 + [[True, True]], on)
    ev(pg, 'setTheme(11)'); time.sleep(.6)
    check('its scene, the object in place of the ring', ev(pg, "scene === 'dust' && 'own' in document.documentElement.dataset && getComputedStyle(document.querySelector('#ring canvas')).display === 'none'"), ev(pg, 'scene'))
    p = ev(pg, PIX + '([[bx + RAD * .3, by - RAD * .1], [W * .97, H * .4], [20, H * .5], [bx - RAD * .8, by + RAD * .45]])')
    check('the picture: a dark planet on a light ground, its lost half is light', max(p[0]) < 110 and min(p[1]) > 170 and min(p[2]) > 200 and min(p[3]) > 150, p)
    ink = ev(pg, INK); check('the dust is drawn', ink > 1500, ink)
    box = ev(pg, "(o => [o.offsetLeft, o.offsetTop, o.offsetLeft + o.offsetWidth, o.offsetTop + o.offsetHeight, W, H, o.offsetWidth * o.offsetHeight / W / H])($('own'))")
    check('its canvas: inside the window, less than a third of it', box[0] >= 0 and box[1] >= 0 and box[2] <= box[4] and box[3] <= box[5] and box[6] < .34, box)
    inv = ev(pg, "[...hero.children].filter(e => e.id !== 'rd').map(e => [e.id || e.className, getComputedStyle(e).filter.includes('invert(1)')])"); no = {k for k, v in inv if not v}
    check('every layer of the main screen is inverted, the object, the ground, the canvases in ink and the windows are not', no == {'gl', 'own', 'dg', 'hud', 'fl', 'rdC', 'rdH', 'cm', 'gitView', 'ses', 'wPop', 'wPos', 'rq', 'peek', 'df', 'rv', 'pal', 'oc', 'pocket'} and ev(pg, "[...$('rd').children].every(e => getComputedStyle(e).filter.includes('invert(1)') === (e.id !== 'rdBc'))"), sorted(no))
    dark = "(c => { const d = c.getContext('2d').getImageData(0, 0, c.width, c.height).data; let n = 0, s = 0; for (let i = 0; i < d.length; i += 4) if (d[i + 3] > 60) { n++; s += d[i] + d[i + 1] + d[i + 2]; } return n && s / n / 3; })"
    k = [ev(pg, dark + f"($('{c}'))") for c in ('dg', 'hud')]; check('the noise at the left and the wires are dark ink', all(0 < v < 130 for v in k), k)
    L = ev(pg, "({ d: rd.lay.files.map(f => Math.hypot(f.x - bx, f.y - by) / RAD), n: rd.chg.length, arcs: $('rdHit').querySelectorAll('path').length, dots: $('rdHit').querySelectorAll('circle').length })")
    check('the lights: one per changed file, all round the object, no arcs', L['dots'] == L['n'] == 5 and L['arcs'] == 0 and min(L['d']) >= 1.1 and max(L['d']) <= 1.51, L)
    # what a colour is on the screen: the filters of the layer it stands in, counted by the browser itself on a 1 × 1 canvas
    SEEN = "((e, prop) => { const cs = getComputedStyle(e), c = document.createElement('canvas'); c.width = c.height = 1; const g = c.getContext('2d'); let l = e; while (l.parentElement !== hero && l.parentElement !== $('rd')) l = l.parentElement; const f = getComputedStyle(l).filter; g.filter = f; g.fillStyle = cs[prop]; g.fillRect(0, 0, 1, 1); return [...g.getImageData(0, 0, 1, 1).data]; })"
    red = lambda c: c[0] > 150 and c[0] - max(c[1], c[2]) > 80
    acc = {k: ev(pg, f"{SEEN}(document.querySelector('{q}'), '{prop}')") for k, q, prop in (('dot', '.nav b i', 'backgroundColor'), ('project', '#rootBtn', 'color'), ('saved', '#tagS', 'color'), ('git', '#gitBtn svg', 'stroke'), ('commit', '#cmBtn svg', 'stroke'), ('arc', '#ringName text', 'fill'))}
    check('the accents are the red of the sample', all(red(c) for c in acc.values()), acc)
    lamp = ev(pg, "(() => { const k = rdC.width / W, at = s => { const f = rd.lay.files.find(f => f.st === s), r = rd.labs.has(f.path) ? 18 : 11; return [...rdG.getImageData(Math.round((f.x + r * .3) * k), Math.round(f.y * k), 1, 1).data]; }; return { M: at('M'), A: at('A'), D: at('D'), f: getComputedStyle(rdC).filter + getComputedStyle(rdBcEl).filter }; })()")
    check('the lights keep their colours on the light ground: amber, green, red, no inversion', lamp['f'] == 'nonenone' and lamp['M'][0] > 190 and lamp['M'][0] - lamp['M'][2] > 90 and lamp['M'][1] > 90 and lamp['A'][1] - max(lamp['A'][0], lamp['A'][2]) > 50 and lamp['D'][0] - max(lamp['D'][1], lamp['D'][2]) > 110 and lamp['D'][1] < 80, lamp)
    tx = ev(pg, f"(() => {{ const t = $('term'), h = t.hidden; t.hidden = false; const v = [{SEEN}(t, 'color'), {SEEN}($('meetBtn'), 'color'), {SEEN}($('wxBtn'), 'color')]; t.hidden = h; return v; }})()")
    check('plain text of the terminal and the bottom line are dark grey', all(max(c[:3]) < 100 and max(c[:3]) - min(c[:3]) < 24 for c in tx), tx)
    wv = ev(pg, "(() => { fx.pend.wave = true; fxSpawn(); const w = fx.wave; fx.wave = null; hl.classList.remove('fx-saved'); const c = document.createElement('canvas'); c.width = c.height = 1; const g = c.getContext('2d'); g.filter = getComputedStyle($('ed')).filter; g.fillStyle = `rgb(${w.c})`; g.fillRect(0, 0, 1, 1); return [...g.getImageData(0, 0, 1, 1).data]; })()")
    check('the wave of a save is the accent, not brown', red(wv), wv)
    sp = ev(pg, "(() => { const e = $('rdChip'), h = e.hidden; e.hidden = false; e.classList.add('spark'); const a = e.getAnimations()[0]; a.pause(); const r = [0, 60, 120, 180, 215].map(t => { a.currentTime = t; return getComputedStyle(e).filter; }); a.cancel(); e.classList.remove('spark'); e.hidden = h; return r; })()")
    check('the folder chip stays inverted all through its spark', all(f.startswith('invert(1)') for f in sp), sp)
    er = ev(pg, f"(() => {{ const t = document.querySelector('#ringName text'), a = {SEEN}(t, 'fill'); ringEl.classList.add('err'); const f = getComputedStyle(ringEl).filter, b = {SEEN}(t, 'fill'); ringEl.classList.remove('err'); return {{ a, b, f }}; }})()")
    check('an error: the name on the arc turns another red', 'invert(1)' in er['f'] and red(er['b']) and sum(abs(x - y) for x, y in zip(er['a'], er['b'])) > 50, er)
    warm = ev(pg, "(() => { const was = rpEl.isConnected; if (!was) rpLayer.appendChild(rpEl); const v = [rcSpark, rcSparks[0]].map(e => getComputedStyle(e).backgroundImage); if (!was) rpEl.remove(); return v; })()")
    check('the heart in the sphere of the tree and the sparks of its thread are the accent, no warm white that turns brown', all('255, 137, 110' in w and '226, 190' not in w for w in warm), warm)
    gone = ev(pg, "(() => { const was = dsGl, real = HTMLCanvasElement.prototype.getContext; let n = 0; HTMLCanvasElement.prototype.getContext = function (k) { if (k === 'webgl') { n++; return null; } return real.apply(this, arguments); }; dsGl = null; for (let i = 0; i < 5; i++) dsDraw(ownG, 1, .02, -1); HTMLCanvasElement.prototype.getContext = real; $('gl').dispatchEvent(new Event('webglcontextrestored')); dsDraw(ownG, 1, .02, -1); return [n, !!(dsGl && dsGl.g)]; })()")
    check('no context for the dust: one try, another after the restore event', gone == [1, True], gone)
    ev(pg, "(() => { window.__l = dsGl; window.__x = dsGl.g.getExtension('WEBGL_lose_context'); __x.loseContext(); return true; })()"); time.sleep(.5)
    lost = ev(pg, "dsGl === __l && dsGl.g.isContextLost()"); ev(pg, "__x.restoreContext()"); ok = waits(pg, f"!dsGl.g.isContextLost() && {INK} > 1500", 'the dust again', 5)
    check('a lost context: no new canvas every frame, the dust is back after the restore', lost and ok, (lost, ok))
    r = ev(pg, ROW)
    check('the name over GIT and COMMIT, one row to the right of the object', r['vis'] and 'saveFile' in r['name'] and r['g']['r'] < r['c']['l'] and abs(r['g']['t'] + r['g']['b'] - r['c']['t'] - r['c']['b']) < 2 and r['g']['l'] >= r['bx'] + 1.5 * r['RAD'] and r['c']['r'] <= r['W'] and r['t']['b'] <= r['g']['t'] + 1, r)

    check('before a save the dust is loose', ev(pg, 'dsGather(ownSv(performance.now() / 1000))') == 0)
    half = '([[bx - RAD * .7, by + RAD * .4]])'; a = ev(pg, PIX + half)[0]
    type_text(pg, '// saved\n', False); save(pg); ok = waits(pg, 'dsGather(ownSv(performance.now() / 1000)) > .99', 'gathered', 6); b = ev(pg, PIX + half)[0]
    check('a save: the dust is gathered, the lost half is dark again', ok and sum(b) < sum(a) - 150, (a, b))
    check('and is loose again 13 s later', ev(pg, 'dsGather(4) === 1 && dsGather(13.5) === 0 && dsGather(-1) === 0'))

    ev(pg, "(() => { const c = window.__n = { gl: 0, fr: 0, ds: 0 }, d = gl.drawArrays, f = drawFrame, s = SC().draw; gl.drawArrays = function () { c.gl++; return d.apply(this, arguments); }; drawFrame = function () { c.fr++; return f.apply(this, arguments); }; SC().draw = function () { c.ds++; return s.apply(this, arguments); }; return true; })()")
    def quiet(): waits(pg, '!running', 'the frame already asked for'); ev(pg, 'Object.assign(__n, { gl: 0, fr: 0, ds: 0 })'); time.sleep(2); return ev(pg, '({ ...__n })')
    time.sleep(2); n = ev(pg, '({ ...__n })'); check('at work: one draw of each in every second frame', 0 < n['ds'] == n['gl'] <= n['fr'] / 2 + 1, n)
    ev(pg, 'gitToggle(true)'); time.sleep(.8); a = quiet(); ev(pg, 'gitToggle(false)'); time.sleep(.8)
    ev(pg, 'setEdH(EDH.length)'); time.sleep(.5); b = quiet(); ev(pg, 'setEdH(0)'); time.sleep(.5)
    check('the scene is not seen: no frames, no draws', all(v == 0 for x in (a, b) for v in x.values()), (a, b))
    pg.reload(); ready(pg); check('after a reload: «пыль» from the start', ev(pg, "scene === 'dust' && $('own').width > 0 && " + LIGHT))
    ev(pg, 'setTheme(0)'); time.sleep(.4)
    check('back to «маяк»: no mark, no filter, the canvas 0 × 0, the specks let go', not ev(pg, LIGHT) and not ev(pg, INV + "('ed')") and ev(pg, "$('own').width === 0 && dsGl === null"))
    check('no errors', not pg.errs, pg.errs[:3]); stop(srv)
done('theme_dust')
