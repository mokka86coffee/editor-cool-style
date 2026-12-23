# The golden rain of the function tree (editor/rail-panel.js, D261): what it paints per frame, where it must paint nothing, what it adds to a key.
#   BEACON_QUIET=1 python3 .claude/tests/meter/rain.py [--sec 5]
# Not a pass/fail test: a table for the review. Counted over a stretch of --sec seconds in each state:
#   frames      frames of the scene's loop (requestAnimationFrame asked from scene/stage.js, by probe.js)
#   rain        RP.rainDraws: frames in which the rain was painted;  veils: repaints of the dark under the names
#   canvas      calls of the 2d context of #railRain and #railVeil (drawImage, clearRect, fill, gradients), per painted frame
#   ms*         inside rpTick and drawFrame per frame (a wrapped function on a loaded machine with the software GPU of the tests: a hint)
# The key: 10 keys with a pause and 30 in a run, with the rain, with «эффекты: выключено» and with the panel hidden: draw() per key, calls of
# rpRain against frames (the rain is painted from a frame only, never from a key), getBoundingClientRect per key.
import os, sys, time
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, os.path.dirname(HERE))
SEC = float(sys.argv[sys.argv.index('--sec') + 1]) if '--sec' in sys.argv else 5
import beacon_test; beacon_test.HL_OFF = False
from beacon_test import *

PROBE = open(os.path.join(HERE, 'probe.js'), encoding='utf-8').read()
def src(n): return ''.join(f'export function f{i}(a: number, b: string) {{\n  if (a > {i}) {{\n    const s = "x{i}" + b;\n    return s;\n  }}\n  return "";\n}}\n\n' for i in range(n))
CNT = r"""() => { window.__cv = {}; window.__rect = 0; window.__rectBy = {}; const P = CanvasRenderingContext2D.prototype;
  for (const n of ['drawImage', 'clearRect', 'fill', 'fillRect', 'stroke', 'createLinearGradient', 'createRadialGradient']) { const r = P[n];
    P[n] = function () { const id = this.canvas.id; if (id === 'railRain' || id === 'railVeil') __cv[id + ' ' + n] = (__cv[id + ' ' + n] || 0) + 1; return r.apply(this, arguments); }; }
  const site = () => { const s = (new Error().stack || '').split('\n'); for (let i = 2; i < s.length; i++) { const m = /((?:js|live)\/[\w\/.-]+\.js)[^\s:)]*:(\d+):\d+/.exec(s[i]); if (m) return m[1].replace(/^js\//, '') + ':' + (m[2] - (/https?:/.test(s[i]) ? 0 : 1)); } return '?'; };
  for (const C of [Element, Range]) { const r = C.prototype.getBoundingClientRect; C.prototype.getBoundingClientRect = function () { __rect++; const k = site(); __rectBy[k] = (__rectBy[k] || 0) + 1; return r.apply(this, arguments); }; }
  __m.wrapAll(); __m.time = true; }"""
TAKE = """async act => { __cv = {}; __rect = 0; __rectBy = {}; __m.take(); const d = RP.rainDraws, v = RP.veils, t = performance.now(); await act; const c = __m.take(), fr = Object.entries(c.raf).filter(e => e[0].startsWith('scene/stage.js')).reduce((a, e) => a + e[1], 0);
  return { sec: (performance.now() - t) / 1000, frames: fr, rain: RP.rainDraws - d, veils: RP.veils - v, cv: __cv, rect: __rect, rectBy: __rectBy, fn: c.fn, fnT: c.fnT, on: RP.rain, seen: rpSeen(), cvHidden: RR.cv ? RR.cv.hidden : null, threads: RR.L.length }; }"""
HIDE = "on => { if (on) { Object.defineProperty(document, 'hidden', { get: () => true, configurable: true }); Object.defineProperty(document, 'visibilityState', { get: () => 'hidden', configurable: true }); } else { delete document.hidden; delete document.visibilityState; } document.dispatchEvent(new Event('visibilitychange')); }"

binary = build(); proj = project({'a.ts': src(38), 'n.txt': 'no functions here\n' * 40}, git=True); srv = start(binary, proj, cwd=REPO)
rows = []
with browser() as br:
    pg = page(br, srv.url, init=PROBE); ready(pg); open_file(pg, 'a.ts'); wait(pg, "RP.shown && RP.rainDraws > 0", 'the panel and the rain', 10); pg.evaluate(CNT)
    pg.evaluate("() => { ta.focus(); const p = starts[149] + 4; ta.setSelectionRange(p, p); reveal(); draw(); }"); time.sleep(2)
    def idle(label):
        time.sleep(1); r = pg.evaluate("s => (" + TAKE + ")(new Promise(r => setTimeout(r, s * 1000)))", SEC); n = max(1, r['rain']); f = max(1, r['frames']); rain = {k[9:]: v for k, v in r['cv'].items() if k.startswith('railRain')}
        r.update(label=label, per={k: round(v / n, 1) for k, v in rain.items()}); rows.append(r)
        print(f"{label}: кадров сцены {r['frames']} ({r['frames'] / r['sec']:.0f}/с), кадров с дождём {r['rain']}, вызовов холста дождя {sum(rain.values())} (на кадр: {r['per'] or 0}), тёмной подложки {r['veils']} {dict((k[9:], v) for k, v in r['cv'].items() if k.startswith('railVeil')) or ''}, "
              f"rpTick {r['fnT'].get('rpTick', 0) / f:.3f} мс*/кадр, drawFrame {r['fnT'].get('drawFrame', 0) / f:.2f} мс*/кадр, дождь включён: {r['on']}, холст скрыт: {r['cvHidden']}"); sys.stdout.flush()
    def keys(label):
        time.sleep(1); out = []
        for name, n, act in (('10 знаков с паузой 1 с', 10, lambda: [(pg.keyboard.press('x'), time.sleep(1)) for _ in range(10)]), ('30 знаков через 80 мс', 30, lambda: (pg.keyboard.type('abcdefghij' * 3, delay=80), time.sleep(1)))):
            pg.evaluate("() => { window.__t = (" + TAKE + ")(new Promise(r => { window.__go = r; })); }"); act(); r = pg.evaluate("() => { __go(); return __t; }"); f = r['fn']; t = r['fnT']
            out.append(f"{name}: draw {f.get('draw', 0)} ({t.get('draw', 0) / max(1, f.get('draw', 0)):.2f} мс*), rpSync {f.get('rpSync', 0)}, rpRain {f.get('rpRain', 0)} при кадров {r['frames']} и rpTick {f.get('rpTick', 0)}, подложка {r['veils']}, getBoundingClientRect {r['rect']} ({r['rect'] / n:.1f} на знак; из rail-panel.js {sum(v for k, v in r['rectBy'].items() if 'rail-panel' in k)}; кто: {' '.join(f'{k}×{v}' for k, v in sorted(r['rectBy'].items(), key=lambda x: -x[1])[:5]) or '—'}), кадров/с {r['frames'] / r['sec']:.0f}")
            r.update(label=label + ' · ' + name); rows.append(r)
        print(f'клавиша · {label}\n   ' + '\n   '.join(out)); sys.stdout.flush()

    idle('панель видна, эффекты включены'); keys('дождь идёт')
    pg.keyboard.press('Alt+e'); idle('панель скрыта (Alt+E)'); keys('панель скрыта'); pg.keyboard.press('Alt+e'); time.sleep(.5)
    pg.evaluate("() => fxSet(2)"); idle('эффекты: выключено'); keys('эффекты выключены'); pg.evaluate("() => fxSet(0)")
    idle('снова включено (панель видна)')
    pg.evaluate("() => setEdH(EDH.length)"); idle('код на всё окно'); pg.evaluate("() => setEdH(0)")
    pg.keyboard.press('Alt+g'); time.sleep(2.5); idle('экран git'); pg.keyboard.press('Alt+g'); time.sleep(1.5); pg.focus('#ta')
    pg.evaluate(HIDE, True); idle('вкладка скрыта (подмена document.hidden)'); pg.evaluate(HIDE, False)
    pg.set_viewport_size({'width': 840, 'height': 900}); idle('узкое окно 840 px (панель спрятана стилями)'); pg.set_viewport_size({'width': 1440, 'height': 900})
    open_file(pg, 'n.txt'); idle('файл без функций (панели нет)')
    print('ошибки страницы:', pg.errs[:5] or 'нет')
stop(srv); shutil.rmtree(TMP, ignore_errors=True)
