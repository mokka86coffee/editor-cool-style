# The smoke and the lightning of the window «история строк» (web/js/tools/line-smoke.js, line-weave.js), without the window: the scripts are put into the page
# here, the canvases stand in a parent of the test. Closed or in a hidden tab: no frame and no timer; the picture is that of the mockup (warm at the bottom right,
# dark in the empty corners); a commit moves the warm place; one weaving for a size; a lost context, a new size, reduced motion, no worker, slow frames.
#   python3 .claude/tests/line_smoke.py            METER=1: the numbers of 10 s (a frame, the opening, the weaving); LOOK=<file.png>: the still picture, 1440x900
import base64, json
from beacon_test import *

# every frame and timer asked for by the two files, the workers, the textures sent to the card
SPY = r"""(() => {
  const S = window.__s = { raf: 0, timer: 0, ms: [], gaps: [], up: [], works: 0, weave: 0, long: [], fake: 0, noWorker: false, noCtx: false };
  const mine = () => /line-(smoke|weave)/.test(new Error().stack); let was = 0, clock = 0;
  const raf = window.requestAnimationFrame; window.requestAnimationFrame = f => { if (!mine()) return raf.call(window, f);
    return raf.call(window, t => { S.raf++; if (was) S.gaps.push(t - was); was = t; const a = performance.now(); f(S.fake ? (clock = (clock || t) + S.fake) : t); S.ms.push(performance.now() - a); }); };
  for (const n of ['setTimeout', 'setInterval']) { const real = window[n]; window[n] = (f, ms, ...a) => { if (!mine()) return real.call(window, f, ms, ...a); return real.call(window, () => { S.timer++; f(); }, ms); }; }
  const W = window.Worker; window.Worker = class extends W { constructor(...a) { if (S.noWorker) throw Error('no worker'); super(...a); if (!mine()) return; S.works++; const t = performance.now(); this.addEventListener('message', () => S.weave = performance.now() - t); } };
  const B = window.Blob; window.Blob = class extends B { constructor(a, o) { super(S.noCtx && mine() ? ["OffscreenCanvas.prototype.getContext = () => { throw Error('no 2d'); };\n", ...a] : a, o); } };
  const T = WebGLRenderingContext.prototype.texImage2D; WebGLRenderingContext.prototype.texImage2D = function (...a) { if (this.canvas.id !== 'lhGl' || a.length > 6) return T.apply(this, a);
    const t = performance.now(); T.apply(this, a); S.up.push([a[5].width, Math.round((performance.now() - t) * 10) / 10]); };
  new PerformanceObserver(l => l.getEntries().forEach(e => S.long.push(Math.round(e.duration)))).observe({ entryTypes: ['longtask'] });
})()"""
BOXES = [865, 54, 1344, 297, 104, 320, 666, 716]                              # «было», «стало» of the mockup at 1440x900
def st(i, n=8): return json.dumps({'i': i, 'n': n, 'boxes': BOXES})
def spy(pg): return pg.evaluate('__s')
def put(pg):
    """the scene asleep, as under git; the parent over the page; the two scripts"""
    ready(pg); pg.evaluate("""() => { gitOpen = true; document.documentElement.classList.add('git-open');
      const d = document.createElement('div'); d.id = 'lhTest'; d.style.cssText = 'position:fixed;inset:0;z-index:99999;background:#0c1417'; document.body.append(d); }""")
    for f in ('line-weave', 'line-smoke'): pg.add_script_tag(content=open(os.path.join(REPO, 'web/js/tools', f + '.js'), encoding='utf-8').read() + f'\n//# sourceURL=js/tools/{f}.js')
    time.sleep(1)
def opened(pg, i=0): pg.evaluate(f"lhSmoke.open(document.getElementById('lhTest'), {st(i)})")
def big(pg): return [u for u in spy(pg)['up'] if u[0] > 400]
def woven(pg, uploads=3, t=25):
    ok = waits(pg, f'__s.up.filter(u => u[0] > 400).length >= {uploads}', 'the weaving', t); time.sleep(2.5); return ok
def frames(pg, sec):
    a = spy(pg); time.sleep(sec); b = spy(pg); return b['raf'] - a['raf'], b['timer'] - a['timer']
def hidden(pg, on):
    pg.evaluate("""on => { if (on) Object.defineProperty(document, 'hidden', { get: () => true, configurable: true }); else delete document.hidden;
      document.dispatchEvent(new Event('visibilitychange')); }""", on)
def look(pg, *areas):
    """mean [r, g, b] of areas (x, y, half) of the picture on the screen"""
    b = base64.b64encode(pg.screenshot()).decode()
    return pg.evaluate("""async ([b, A]) => { const im = new Image(); im.src = 'data:image/png;base64,' + b; await im.decode(); const c = document.createElement('canvas'); c.width = im.width; c.height = im.height;
      const g = c.getContext('2d'); g.drawImage(im, 0, 0); return A.map(([x, y, h]) => { const d = g.getImageData(x - h, y - h, 2 * h, 2 * h).data, s = [0, 0, 0]; for (let i = 0; i < d.length; i += 4) for (let k = 0; k < 3; k++) s[k] += d[i + k];
      return s.map(v => Math.round(v / (d.length / 4) * 10) / 10); }); }""", [b, areas])
WARM, FAR, CORNER, TEAL = (1390, 720, 40), (180, 160, 60), (1200, 420, 25), (440, 300, 40)
warmth = lambda c: c[0] - c[2]

binary = build(); srv = start(binary, project({'a.ts': 'export const a = 1;\n'}))
with browser() as br:
    pg = page(br, srv.url, init=SPY); put(pg)
    check('the scripts alone: no frame, no timer, no worker', (lambda s: not s['raf'] and not s['timer'] and not s['works'])(spy(pg)), spy(pg))
    pg.evaluate("__s.long.length = 0"); opened(pg); check('two canvases in the parent', pg.evaluate("[...document.querySelectorAll('#lhTest > canvas')].map(c => c.id).join()") == 'lhGl,lhBolt')
    check('the smoke is woven', woven(pg)); s = spy(pg); check('by one worker, to the card at most 4 times', s['works'] == 1 and len(big(pg)) <= 4, s['up'])
    print('   opening: long tasks', s['long'], 'ms; weaving', round(s['weave']), 'ms; textures [width, ms]', s['up'])
    w, f, c, t = look(pg, WARM, FAR, CORNER, TEAL); print('   warm', w, 'far', f, 'empty', c, 'stream', t)
    check('warm at the bottom right', warmth(w) > 25, w); check('the empty place is dark', max(c) < 70 and warmth(c) < 0, c); check('the stream is teal and lighter than the ground', sum(t) > sum(c) + 15 and warmth(t) < 0, [t, c])
    bolt = "(() => { const c = document.getElementById('lhBolt'), d = c.getContext('2d').getImageData(0, 0, c.width, c.height).data; let n = 0; for (let i = 3; i < d.length; i += 4) n += d[i] > 0; return n; })()"
    check('the lightning is drawn', pg.evaluate(bolt) > 500)
    pg.evaluate("(() => { const g = document.getElementById('lhBolt').getContext('2d'); window.__st = 0; const r = g.stroke; g.stroke = function () { __st++; return r.call(this); }; })()")
    a = frames(pg, 1.5); check('it moves while open, by frames alone', a[0] > 5 and not a[1], a); check('the grown lightning is not drawn again', pg.evaluate('__st') == 0)
    if os.environ.get('METER'):
        pg.evaluate('__s.ms.length = __s.gaps.length = 0'); time.sleep(10); s = spy(pg); m, g = sorted(s['ms']), sorted(s['gaps'])
        print(f"   10 s: {len(m)} frames asked, script median {m[len(m) // 2]:.2f} ms, 95% {m[int(len(m) * .95)]:.2f}, worst {m[-1]:.2f}; gap median {g[len(g) // 2]:.1f}, worst {g[-1]:.1f}; canvas", pg.evaluate("document.getElementById('lhGl').width"))

    pg.evaluate(f'lhSmoke.go({st(7)})'); time.sleep(3); w2, f2 = look(pg, WARM, FAR); print('   the oldest: warm', w2, 'far', f2)
    check('another commit: the warm place goes there', warmth(w2) < warmth(w) - 20 and warmth(f2) > warmth(f) + 20, [w2, f2]); check('and a new lightning grows', pg.evaluate('__st') > 0)
    n = pg.evaluate('__st'); pg.evaluate(f'lhSmoke.go({st(7)})'); time.sleep(1); check('the same commit: no new lightning', pg.evaluate('__st') == n)

    hidden(pg, True); time.sleep(.3); a = frames(pg, 1.5); check('hidden tab: no frame, no timer', a == (0, 0), a)
    hidden(pg, False); a = frames(pg, 1); check('the tab is back: it moves', a[0] > 3, a)
    pg.evaluate('lhSmoke.close()'); a = frames(pg, 1.5); check('closed: no frame, no timer', a == (0, 0), a)
    hidden(pg, True); hidden(pg, False); pg.evaluate(f'lhSmoke.go({st(3)}); lhSmoke.size()'); a = frames(pg, 1); check('closed: the tab, a commit and a size wake nothing', a == (0, 0), a)
    k = len(big(pg)); opened(pg); time.sleep(1.5); s = spy(pg); check('opened again: nothing is woven or sent anew', s['works'] == 1 and len(big(pg)) == k, s['works'])
    check('opened again: the same two canvases', pg.evaluate("document.querySelectorAll('#lhGl, #lhBolt').length") == 2)

    pg.set_viewport_size({'width': 1200, 'height': 800}); pg.evaluate('for (let k = 0; k < 5; k++) lhSmoke.size()'); check('a new size is woven', woven(pg, k + 1)); s = spy(pg)
    check('once, and sent once, whole', s['works'] == 2 and len(big(pg)) == k + 1 and big(pg)[-1][0] == 1200, s['up'])
    check('the canvases have the new shape', abs(pg.evaluate("(c => c.width / c.height)(document.getElementById('lhGl'))") - 1.5) < .01)
    w = look(pg, (1158, 640, 35))[0]; check('the warm end is in its place', warmth(w) > 20, w)

    pg.evaluate("window.__x = document.getElementById('lhGl').getContext('webgl').getExtension('WEBGL_lose_context'); __x.loseContext()"); time.sleep(.5)
    pg.evaluate(f'lhSmoke.go({st(1)})'); time.sleep(.5); k = len(big(pg)); pg.evaluate('__x.restoreContext()')
    check('a lost context: woven again when it is back', woven(pg, k + 3)); w = look(pg, (1158, 640, 35))[0]; check('and the picture is back', warmth(w) > 15, w)
    pg.evaluate('lhSmoke.close(); __x.loseContext()'); time.sleep(.3); pg.evaluate('__x.restoreContext()'); time.sleep(.3); a = frames(pg, 1); check('lost and back while closed: nothing runs', a == (0, 0) and spy(pg)['works'] == 3, a)
    check('no errors in the console', not pg.errs, pg.errs); pg.context.close()

    # the clock of the frames is the test's: 16.7 ms keeps the canvas, 40 ms makes it smaller, and it stays so
    pg = page(br, srv.url, init=SPY); put(pg); pg.evaluate('__s.fake = 16.7'); opened(pg); woven(pg); wait(pg, '__s.raf > 200', 'frames', 40); wide = "document.getElementById('lhGl').width"
    check('quick frames: the full canvas', pg.evaluate(wide) == 1440, pg.evaluate(wide)); pg.evaluate('__s.fake = 40'); check('slow frames: the canvas of .75', waits(pg, wide + ' === 1080', 'smaller', 30), pg.evaluate(wide))
    pg.evaluate('__s.fake = 16.7'); n = spy(pg)['raf']; wait(pg, f'__s.raf > {n + 100}', 'frames', 40); check('it does not grow back', pg.evaluate(wide) == 1080)
    pg.evaluate('lhSmoke.close()'); pg.context.close()

    pg = page(br, srv.url, init=SPY); put(pg); pg.evaluate('__s.noWorker = true; __s.long.length = 0'); opened(pg)      # by hand, in the frames
    check('no worker: woven in the page', waits(pg, '__s.up.length > 5 && ' + "(window.__q = __s.up.length) && true", 'the weaving', 40)); 
    end = time.time() + 60; q = -1
    while time.time() < end and q != len(big(pg)): q = len(big(pg)); time.sleep(3)
    time.sleep(1); w = look(pg, WARM)[0]; check('no worker: the same warm end', warmth(w) > 25, w); print('   no worker: sent', q, 'times, long tasks', spy(pg)['long'])
    pg.evaluate('lhSmoke.close()'); a = frames(pg, 1.5); check('no worker, closed: no frame, no timer', a == (0, 0), a); check('no errors there', not pg.errs, pg.errs); pg.context.close()

    pg = page(br, srv.url, init=SPY); pg.emulate_media(reduced_motion='reduce'); pg.reload(); put(pg); opened(pg); check('reduced motion: woven', woven(pg)); a = frames(pg, 1.5)
    check('reduced motion: the picture stands', a == (0, 0), a); w = look(pg, WARM)[0]; check('reduced motion: the picture is there', warmth(w) > 25, w); shot(pg, 'LOOK')
    n = spy(pg)['raf']; pg.evaluate(f'lhSmoke.go({st(7)})'); time.sleep(1); check('reduced motion: one frame for a commit', spy(pg)['raf'] == n + 1, spy(pg)['raf'] - n); check('and the warm place is there', warmth(look(pg, FAR)[0]) > 0)
    check('no errors with reduced motion', not pg.errs, pg.errs); pg.context.close()

    # A → B → A before B is woven: what was woven for B does not reach the card
    pg = page(br, srv.url, init=SPY); put(pg); opened(pg); woven(pg)
    pg.set_viewport_size({'width': 1200, 'height': 800}); pg.evaluate('lhSmoke.size()'); wait(pg, '__s.works === 2', 'the weaving of B', 10)
    pg.set_viewport_size({'width': 1440, 'height': 900}); pg.evaluate('lhSmoke.size()'); time.sleep(5)
    check('back to the old size: the threads on the card are of it', big(pg)[-1][0] == 1440, spy(pg)['up']); pg.evaluate('lhSmoke.close()'); pg.context.close()

    pg = page(br, srv.url, init=SPY); put(pg); pg.evaluate('__s.noCtx = true'); opened(pg)                  # the worker fails inside its message
    check('a failing worker: woven in the page', woven(pg, 1, 40)); w = look(pg, WARM)[0]; check('a failing worker: the smoke is there', warmth(w) > 25, w)
    check('a failing worker: no errors', not pg.errs, pg.errs); pg.evaluate('lhSmoke.close()'); pg.context.close()

    pg = page(br, srv.url, init=SPY); put(pg)                                                                # the shader does not link
    pg.evaluate("""(() => { const P = WebGLRenderingContext.prototype, f = P.getProgramParameter; P.getProgramParameter = function (p, n) { return this.canvas.id === 'lhGl' && n === this.LINK_STATUS ? false : f.call(this, p, n); }; })()""")
    opened(pg); time.sleep(2); a = frames(pg, 1.5); check('no shader: the canvas is hidden', pg.evaluate("getComputedStyle(document.getElementById('lhGl')).display") == 'none')
    check('no shader: no frame, no timer', a == (0, 0), a); n = spy(pg)['raf']; pg.evaluate(f'lhSmoke.go({st(3)}); lhSmoke.size()'); time.sleep(1); check('no shader: a commit and a size wake nothing', spy(pg)['raf'] == n)
    check('no shader: no errors', not pg.errs, pg.errs); pg.evaluate('lhSmoke.close()'); pg.context.close()

    pg = page(br, srv.url, init=SPY); put(pg)                                                                # a card with a small limit of a texture
    pg.evaluate("""(() => { const P = WebGLRenderingContext.prototype, f = P.getParameter; P.getParameter = function (n) { return this.canvas.id === 'lhGl' && n === this.MAX_TEXTURE_SIZE ? 1000 : f.call(this, n); }; })()""")
    opened(pg); check('a small card: woven', woven(pg)); check('a small card: the texture is within its limit', max(u[0] for u in big(pg)) == 1000, spy(pg)['up']); pg.evaluate('lhSmoke.close()'); pg.context.close()
stop(srv); done('line_smoke')
