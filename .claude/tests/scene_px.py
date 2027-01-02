# Scene snapshots before and after a change: the same scenarios in frozen time, compared pixel by pixel.
#   python3 .claude/tests/scene_px.py --save DIR            (on the unchanged code: DIR/<scenario>.png)
#   python3 .claude/tests/scene_px.py --cmp DIR [--tol N]   (on the change: shot again, compared with DIR; a differing shot is kept as DIR/<name>.new.png,
#                                                          and the differing pixels in red as DIR/<name>.diff.png)
#   --only dpr1,theme1   a part of the scenarios;   --list   their names
#   --tol N   a pixel differs when a channel differs by more than N (default 1: on unchanged code the beacon's ring and caption
#             come out ±1 now and then, a few to ~50 pixels — compositor rounding, not found; --tol 0 shows it, `max` is always printed)
# Frozen time (an init script, before the page's own): Math.random seeded (mulberry32), performance.now a virtual clock,
# requestAnimationFrame a queue that __step(n) runs with the times 1000 + i * 16.667 (Math.random seeded again before every frame,
# so the draws made by timers between frames do not shift the scene's own); before a shot every document animation is
# paused at currentTime 1000 and #wake / #strip (the wake line, the clock, the rates) are hidden. The page is read from the repo
# (BEACON_DEV), the server gets a HOME of its own per scenario, the project has a fixed name, dates and mtimes.
# Pillow and numpy are not needed: the PNGs are compared in a blank page (createImageBitmap → getImageData).
import argparse, base64
from beacon_test import *
# layers paused mid-animation were rasterized with ±1 differences from run to run: the animations are run on the main thread
ARGS.extend(['--disable-threaded-animation', '--disable-partial-raster', '--num-raster-threads=1'])

FREEZE = """(() => {
  let s = 20261219; Math.random = () => { s = s + 0x6D2B79F5 | 0; let t = Math.imul(s ^ s >>> 15, 1 | s); t = t + Math.imul(t ^ t >>> 7, 61 | t) ^ t; return ((t ^ t >>> 14) >>> 0) / 4294967296; };
  let vt = 0, q = [], id = 0, n = 0;
  performance.now = () => vt;
  window.requestAnimationFrame = cb => { q.push([++id, cb]); return id; };
  window.cancelAnimationFrame = i => { q = q.filter(e => e[0] !== i); };
  window.__step = k => { for (let j = 0; j < k; j++) { s = 20261219 + n * 7919 | 0; vt = 1000 + (n++) * 16.667; const b = q; q = []; for (const e of b) try { e[1](vt); } catch (x) { console.error(x); } } return q.length; };
  window.__seed = k => { s = 20261219 + k | 0; };                             // for draws a timer makes between frames (a rebuild after a resize)
  window.__freeze = () => { for (const a of document.getAnimations()) try { a.pause(); a.currentTime = 1000; } catch (x) {} };
})()"""
HIDE = '#wake, #strip, #buildTag, #themeBtn { visibility: hidden !important; }'          # #buildTag, #themeBtn: the number of the build and «тема N/M» change with every new file and theme
FILES = {'src/app.ts': 'export const a = 1;\n', 'src/util/math.ts': 'export const add = (a: number, b: number) => a + b;\n',
         'web/page.html': '<p>hi</p>\n', 'README.md': '# scene\n', 'go/main.go': 'package main\n\nfunc main() {}\n'}
DATE = '2026-01-01T12:00:00+00:00'

def scene_project():
    d = os.path.join(TMP, 'scene')                                          # one name in every run: the folder's name is on the page
    for f, t in FILES.items():
        p = os.path.join(d, f); os.makedirs(os.path.dirname(p), exist_ok=True); open(p, 'w').write(t)
    env = dict(os.environ, GIT_AUTHOR_DATE=DATE, GIT_COMMITTER_DATE=DATE)
    for c in (['init', '-q', '-b', 'main'], ['add', '-A'], ['-c', 'user.name=t', '-c', 'user.email=t@t', 'commit', '-qm', 'first']):
        subprocess.run(['git'] + c, cwd=d, check=True, env=env)
    for f in ('src/app.ts', 'src/util/math.ts', 'web/page.html'): open(os.path.join(d, f), 'a').write('// changed\n')
    for root, _, fs in os.walk(d):
        if '.git' not in root:
            for f in fs: os.utime(os.path.join(root, f), (1767268800, 1767268800))
    return d

def open_scene(br, binary, proj, w=1440, h=900, dpr=1, motion='no-preference'):
    srv = start(binary, proj, cwd=REPO, home=tempfile.mkdtemp(prefix='home-', dir=TMP))
    ctx = br.new_context(viewport={'width': w, 'height': h}, device_scale_factor=dpr, reduced_motion=motion)
    ctx.add_init_script(INIT + ";try { localStorage.setItem('beacon-hlfn', '0'); } catch (e) {};" + FREEZE)
    ctx.route(lambda u: not u.startswith(('http://127.0.0.1', 'file:')), lambda r: r.abort())
    give(ctx, srv.url); pg = ctx.new_page(); pg.errs = []
    pg.on('pageerror', lambda e: pg.errs.append('exception: ' + str(e)))
    pg.goto(origin(srv.url) + '/'); ready(pg)
    pg.evaluate('document.fonts.ready.then(() => 1)')
    waits(pg, "typeof rd === 'object' && (!rdOn() || (rd.lay && rd.chg.length === 3))", 'the radar', 10)
    if not ev(pg, "$('pal').hidden"): key(pg, 'Escape')
    pg.evaluate(CALM); time.sleep(.4); step(pg, 4); return srv, pg

def step(pg, n): pg.evaluate(f'__step({n})')
# the ring's name spins its letters every 4-8 s of real time (ringname.js, a setTimeout): no spin while a scenario runs
CALM = "(() => { if (typeof rnSpinT === 'undefined') return; clearTimeout(rnSpinT); rnSpinT = 1; if (rnSpinRaf) { cancelAnimationFrame(rnSpinRaf); rnSpinRaf = 0; rnSpinEnd(); } })()"

def shot(pg):
    waits(pg, "!flashMsg", 'the flash line to go', 4)                       # a flash over the beacon's caption lives 1.5 s of real time
    pg.evaluate(CALM); step(pg, 30); pg.add_style_tag(content=HIDE); pg.mouse.move(*getattr(pg, 'mouse_at', (0, 0)))
    pg.evaluate('__freeze()'); time.sleep(.5); pg.evaluate('__freeze()'); time.sleep(.2)
    return pg.screenshot(caret='hide')

def resize(pg, w, h=900):                                                  # the page rebuilds the scene 180 ms after the last resize (boot.js), the ring's name 250 ms
    pg.evaluate('__seed(77)'); pg.set_viewport_size({'width': w, 'height': h})
    wait(pg, "lw === hero.clientWidth", 'the rebuild after the resize'); time.sleep(.5)
    # the page's own rebuild ran from a timer: the draws other timers made before it (the ring's name, the side, the radar) shift the
    # flickering words of the left column. The same build() once more, from a known seed, starts them from one state in every run
    pg.evaluate('__seed(78); build()'); step(pg, 6); time.sleep(.2)
def hover(pg, xy): pg.mouse_at = (xy[0], xy[1]); pg.mouse.move(*xy); time.sleep(.3)
def theme(i):
    def act(pg):
        ev(pg, f'setTheme({i})')
        if ev(pg, '!!SC().pics'): waits(pg, '!!picsGot', 'the pictures of the theme', 8)
    return act
def git_round(pg):
    ev(pg, 'gitToggle(true)'); time.sleep(.8); step(pg, 4); ev(pg, 'gitToggle(false)'); time.sleep(1.2)    # closing re-reads the heads and reloads the radar 250 ms later (rdSoon)
    waits(pg, 'rd.lay && rd.chg.length === 3', 'the radar after git', 5); time.sleep(.3)
def ed_full(back):
    def act(pg):
        ev(pg, 'setEdH(2)'); time.sleep(.2); step(pg, 6)
        if back: ev(pg, 'setEdH(0)'); time.sleep(.2)
    return act
LIGHT = "(r => [r.left + r.width / 2, r.top + r.height / 2])(rdRows.children[0].getBoundingClientRect())"

# name: (window, DPR, reduced motion, what is done before the shot)
SCENES = {
    'dpr1':        ((1440, 900), 1, 0, None),
    'dpr125':      ((1440, 900), 1.25, 0, None),
    'dpr15':       ((1440, 900), 1.5, 0, None),
    'dpr2':        ((1440, 900), 2, 0, None),
    'resize1200':  ((1440, 900), 1, 0, lambda pg: resize(pg, 1200)),
    'resize1200x2': ((1440, 900), 2, 0, lambda pg: resize(pg, 1200)),
    'narrow820':   ((820, 900), 1, 0, None),
    'theme0':      ((1440, 900), 1, 0, theme(0)),
    'theme1':      ((1440, 900), 1, 0, theme(1)),
    'theme6':      ((1440, 900), 1, 1, theme(6)),
    'theme7':      ((1440, 900), 1, 1, theme(7)),
    'theme2':      ((1440, 900), 1, 1, theme(2)),
    'theme3':      ((1440, 900), 1, 1, theme(3)),
    'theme4':      ((1440, 900), 1, 1, theme(4)),
    'theme5':      ((1440, 900), 1, 1, theme(5)),
    'theme8':      ((1440, 900), 1, 1, theme(8)),
    'theme9':      ((1440, 900), 1, 1, theme(9)),
    'theme10':     ((1440, 900), 1, 1, theme(10)),
    'theme11':     ((1440, 900), 1, 1, theme(11)),
    'theme12':     ((1440, 900), 1, 1, theme(12)),
    'theme13':     ((1440, 900), 1, 1, theme(13)),
    'theme14':     ((1440, 900), 1, 1, theme(14)),
    'radar_off':   ((1440, 900), 1, 0, lambda pg: resize(pg, 850)),
    'radar_light': ((1440, 900), 1, 0, lambda pg: hover(pg, ev(pg, LIGHT))),
    'radar_left':  ((1440, 900), 1, 0, lambda pg: (hover(pg, ev(pg, LIGHT)), hover(pg, (5, 5)))),
    'git_round':   ((1440, 900), 1, 0, git_round),
    'edfull':      ((1440, 900), 1, 0, ed_full(False)),
    'edfull_back': ((1440, 900), 1, 0, ed_full(True)),
    'reduced':     ((1440, 900), 1, 1, None),
}

CMP = """async ([a, b, tol]) => {
  const im = async s => createImageBitmap(await (await fetch('data:image/png;base64,' + s)).blob());
  const A = await im(a), B = await im(b);
  if (A.width !== B.width || A.height !== B.height) return { size: [A.width, A.height, B.width, B.height] };
  const px = i => { const c = new OffscreenCanvas(i.width, i.height), g = c.getContext('2d', { willReadFrequently: true }); g.drawImage(i, 0, 0); return g.getImageData(0, 0, i.width, i.height).data; };
  const da = px(A), db = px(B), w = A.width; let n = 0, mx = 0, x0 = 1e9, y0 = 1e9, x1 = -1, y1 = -1;
  for (let i = 0; i < da.length; i += 4) {
    const d = Math.max(Math.abs(da[i] - db[i]), Math.abs(da[i + 1] - db[i + 1]), Math.abs(da[i + 2] - db[i + 2]), Math.abs(da[i + 3] - db[i + 3]));
    if (d > mx) mx = d;
    if (d > tol) { n++; const p = i >> 2, x = p % w, y = (p / w) | 0; if (x < x0) x0 = x; if (y < y0) y0 = y; if (x > x1) x1 = x; if (y > y1) y1 = y; }
  }
  let diff = null;
  if (n) {                                                                  // the new shot dimmed, the differing pixels red
    const c = new OffscreenCanvas(w, A.height), g = c.getContext('2d'), o = g.createImageData(w, A.height), d = o.data;
    for (let i = 0; i < db.length; i += 4) {
      const e = Math.max(Math.abs(da[i] - db[i]), Math.abs(da[i + 1] - db[i + 1]), Math.abs(da[i + 2] - db[i + 2]), Math.abs(da[i + 3] - db[i + 3])) > tol;
      d[i] = e ? 255 : db[i] >> 2; d[i + 1] = e ? 0 : db[i + 1] >> 2; d[i + 2] = e ? 0 : db[i + 2] >> 2; d[i + 3] = 255;
    }
    g.putImageData(o, 0, 0); const r = new FileReader(), b = await c.convertToBlob();
    diff = await new Promise(ok => { r.onload = () => ok(r.result.split(',')[1]); r.readAsDataURL(b); });
  }
  return { n, mx, box: n ? [x0, y0, x1, y1] : null, diff };
}"""

def main():
    ap = argparse.ArgumentParser(); g = ap.add_mutually_exclusive_group(required=True)
    g.add_argument('--save'); g.add_argument('--cmp'); g.add_argument('--list', action='store_true')
    ap.add_argument('--only', default=''); ap.add_argument('--tol', type=int, default=1)
    a = ap.parse_args()
    if a.list: print(' '.join(SCENES)); return
    names = [n for n in a.only.split(',') if n] or list(SCENES)
    bad = [n for n in names if n not in SCENES]
    if bad: raise SystemExit('unknown scenario: ' + ', '.join(bad) + '; known: ' + ' '.join(SCENES))
    out = a.save or a.cmp; os.makedirs(out, exist_ok=True)
    binary, proj, same, differ, t0 = build(), scene_project(), 0, 0, time.time()
    with browser() as br:
        cx = br.new_context(); cp = cx.new_page(); cp.goto('about:blank')
        for n in names:
            (w, h), dpr, rm, act = SCENES[n]
            srv, pg = open_scene(br, binary, proj, w, h, dpr, 'reduce' if rm else 'no-preference')
            try:
                if act: act(pg)
                png = shot(pg)
            finally:
                errs = pg.errs; pg.context.close(); stop(srv)
            note = ('  page errors: ' + '; '.join(errs)[:160]) if errs else ''
            f = os.path.join(out, n + '.png')
            if a.save:
                open(f, 'wb').write(png); same += 1; print(f'{n}: saved{note}'); continue
            if not os.path.exists(f): differ += 1; print(f'{n}: no saved shot'); continue
            r = cp.evaluate(CMP, [base64.b64encode(open(f, 'rb').read()).decode(), base64.b64encode(png).decode(), a.tol])
            if 'size' in r: differ += 1; print(f'{n}: DIFFER size {r["size"]}{note}')
            elif r['n']: differ += 1; print(f'{n}: DIFFER {r["n"]} px over {a.tol}, max {r["mx"]}, box {r["box"]}{note}')
            else: same += 1; print(f'{n}: same (max {r["mx"]}){note}')
            nf, df = os.path.join(out, n + '.new.png'), os.path.join(out, n + '.diff.png')
            for x in (nf, df):
                if os.path.exists(x): os.remove(x)
            if 'size' in r or r['n']: open(nf, 'wb').write(png)
            if r.get('diff'): open(df, 'wb').write(base64.b64decode(r['diff']))
        cx.close()
    print(f'scene_px: {same} {"saved" if a.save else "same"}, {differ} differ  ({time.time() - t0:.0f} s)')
    sys.exit(1 if differ else 0)

main()
