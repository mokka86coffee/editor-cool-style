# What frames.py and cost.py share: the keys, the browser, one page, the parser of a Chromium trace, the table. Not run by itself; how to read the numbers: README.md beside.
import bisect, json, os, statistics, sys, tempfile, time
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, os.path.dirname(HERE))
def arg(name, d=None): return sys.argv[sys.argv.index(name) + 1] if name in sys.argv else d
import beacon_test; beacon_test.HL_OFF = False                                # the owner's default: «подсветка» is on
from beacon_test import *
SRC = os.environ.get('METER_SRC') or REPO                                     # another copy of the sources: the same numbers «before»
ONLY = [x.strip() for x in (arg('--only') or '').split(',') if x.strip()]; OUT = arg('--json')
PROBE_CSS, PROBE_JS = arg('--css', ''), arg('--js', '')                       # «switch a part off» for this run only: a style laid over the page, an expression run in it
def hard_gpu(): beacon_test.ARGS[:] = ['--mute-audio', '--enable-gpu', '--ignore-gpu-blocklist'] + (['--use-angle=metal'] if sys.platform == 'darwin' else [])
def load(): return round(os.getloadavg()[0], 1) if hasattr(os, 'getloadavg') else 0
def gpu(pg): return ev(pg, "(() => { const g = document.createElement('canvas').getContext('webgl'), e = g && g.getExtension('WEBGL_debug_renderer_info'); return g ? g.getParameter(e ? e.UNMASKED_RENDERER_WEBGL : g.RENDERER) : 'нет'; })()")
def probe(pg):
    if PROBE_CSS: pg.add_style_tag(content=PROBE_CSS)
    if PROBE_JS: pg.evaluate(PROBE_JS)
def head(pg): print(f"исходники {SRC}\nвидеокарта {gpu(pg)} · нагрузка машины {load()}" + (f" · стиль пробы: {PROBE_CSS}" if PROBE_CSS else '') + (f" · скрипт пробы: {PROBE_JS}" if PROBE_JS else ''), flush=True)
def table(cols, rows):
    print('\n| ' + ' | '.join(cols) + ' |\n|' + '---|' * len(cols))
    for r in rows: print('| ' + ' | '.join(str(x) for x in r) + ' |')
def save_json(res):
    if OUT: json.dump(res, open(OUT, 'w', encoding='utf-8'), ensure_ascii=False, indent=1)

# ---- a trace of Chromium -> milliseconds of the page's main thread by kind. A «forced» style or layout is one asked for from inside a script ----
JS = {'FunctionCall', 'EvaluateScript', 'EventDispatch', 'FireAnimationFrame', 'TimerFire', 'RunMicrotasks', 'v8.callFunction', 'FireIdleCallback'}
PAINT = {'PrePaint', 'Paint', 'Layerize', 'Commit', 'UpdateLayerTree', 'CompositeLayers', 'UpdateLayer', 'PaintImage'}

def union(iv):
    iv.sort(); tot = 0; ce = -1; out = []
    for s, e in iv:
        if s > ce: out.append([s, e]); ce = e
        elif e > ce: out[-1][1] = e; ce = e
    return out
def parse(buf):
    evs = json.loads(buf)['traceEvents']
    names = {(e['pid'], e['tid']): e['args']['name'] for e in evs if e.get('ph') == 'M' and e.get('name') == 'thread_name'}
    X = [e for e in evs if e.get('ph') == 'X' and e.get('dur') is not None]
    cnt = {}
    for e in X:
        k = (e['pid'], e['tid'])
        if names.get(k) == 'CrRendererMain' and e['name'] in ('FunctionCall', 'Layout', 'UpdateLayoutTree', 'Paint', 'PrePaint', 'EventDispatch', 'FireAnimationFrame'): cnt[k] = cnt.get(k, 0) + 1
    if not cnt: return {}
    main = max(cnt, key=cnt.get); by = {}
    for e in X: by.setdefault((e['pid'], e['tid']), []).append(e)
    def busy(k): return sum(b - a for a, b in union([(e['ts'], e['ts'] + e['dur']) for e in by.get(k, [])])) / 1000
    grp = {'main': 0, 'comp': 0, 'raster': 0, 'gpu': 0}
    for k in by:
        n = names.get(k, '')
        if k == main: grp['main'] += busy(k)
        elif k[0] == main[0] and n == 'Compositor': grp['comp'] += busy(k)
        elif k[0] == main[0] and n.startswith('CompositorTileWorker'): grp['raster'] += busy(k)
        elif n in ('CrGpuMain', 'VizCompositorThread'): grp['gpu'] += busy(k)
    M = by[main]; js = union([(e['ts'], e['ts'] + e['dur']) for e in M if e['name'] in JS]); starts_ = [a for a, b in js]
    def inside(e):
        i = bisect.bisect_right(starts_, e['ts']) - 1; return i >= 0 and e['ts'] + e['dur'] <= js[i][1]
    s = lambda names_: sum(e['dur'] for e in M if e['name'] in names_) / 1000
    lay = [e for e in M if e['name'] == 'Layout']; sty = [e for e in M if e['name'] == 'UpdateLayoutTree']
    forced = [e for e in lay + sty if inside(e)]
    fb = {}
    for e in forced:
        a = e.get('args', {}); st = (a.get('beginData') or a.get('data') or {}).get('stackTrace') or a.get('stackTrace') or []
        k = ('раскладка ' if e['name'] == 'Layout' else 'стиль ') + ' < '.join(f"{f.get('functionName') or '(анон)'}@{(f.get('url') or '').split('/')[-1]}:{f.get('lineNumber')}" for f in st[:3]) or '(нет стека)'
        v = fb.setdefault(k, [0, 0]); v[0] += 1; v[1] += e['dur'] / 1000
    fb = sorted(([k, v[0], round(v[1], 1)] for k, v in fb.items()), key=lambda x: -x[2])[:8]
    fk = [sum(1 for e in forced if e['name'] == n) for n in ('UpdateLayoutTree', 'Layout')]
    inv = {}
    for e in evs:
        if e.get('ph') in ('I', 'i', 'R') and (e.get('pid'), e.get('tid')) == main and e.get('name') in ('ScheduleStyleRecalculation', 'InvalidateLayout', 'StyleRecalcInvalidationTracking', 'LayoutInvalidationTracking'):
            d = e.get('args', {}).get('data') or {}; st = d.get('stackTrace') or e.get('args', {}).get('stackTrace') or []
            k = e['name'][:9] + ' ' + str(d.get('nodeName', ''))[:40] + ' ' + str(d.get('reason', ''))[:30] + ' ' + ' < '.join(f"{f.get('functionName') or '(анон)'}@{(f.get('url') or '').split('/')[-1]}:{f.get('lineNumber')}" for f in st[:2])
            inv[k] = inv.get(k, 0) + 1
    inv = sorted(inv.items(), key=lambda x: -x[1])[:16]
    tasks = sorted((b - a) / 1000 for a, b in union([(e['ts'], e['ts'] + e['dur']) for e in M]))
    big = sorted(([e['name'], round(e['dur'] / 1000), (lambda d: f"{d.get('functionName') or d.get('type') or ''}@{(d.get('url') or '').split('/')[-1]}:{d.get('lineNumber', '')}")(e.get('args', {}).get('data') or {})] for e in M if e['dur'] > 50000), key=lambda x: -x[1])[:6]
    gc = sum(e['dur'] for e in M if e['name'] in ('MinorGC', 'MajorGC', 'V8.GC_SCAVENGER', 'V8.GC_MARK_COMPACTOR')) / 1000
    pn = {}
    for e in M:
        if e['name'] in PAINT: pn[e['name']] = pn.get(e['name'], 0) + e['dur'] / 1000
    rast = sum(1 for k in by if k[0] == main[0] and names.get(k, '').startswith('CompositorTileWorker') for e in by[k] if e['name'] == 'RasterTask')
    return dict(main=round(grp['main']), comp=round(grp['comp']), raster=round(grp['raster']), gpu=round(grp['gpu']), script=round(sum(b - a for a, b in js) / 1000), style=round(s({'UpdateLayoutTree'})),
                layout=round(s({'Layout'})), nlay=len(lay), nsty=len(sty), forced=len(forced), forcedStyle=fk[0], forcedLayout=fk[1], styled=sum(e.get('args', {}).get('elementCount') or 0 for e in sty), forcedMs=round(sum(e['dur'] for e in forced) / 1000, 1), paint=round(sum(pn.values())), paintBy={k: round(v, 1) for k, v in pn.items()},
                forcedBy=fb, gc=round(gc), long50=sum(1 for t in tasks if t > 50), long16=sum(1 for t in tasks if t > 16), maxTask=round(tasks[-1]) if tasks else 0, big=big, rasterTasks=rast, inv=inv, npn={n: sum(1 for e in M if e['name'] == n) for n in ('Layerize', 'UpdateLayer', 'Commit', 'Paint', 'PrePaint', 'PaintImage')})
