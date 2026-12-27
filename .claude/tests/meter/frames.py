# Which frames the scene loses while the owner jumps and types. Not a pass/fail test; how to read it: README.md beside.
#   S=<scratchpad>; BEACON_PW=1 BEACON_QUIET=1 $S/pwvenv/bin/python .claude/tests/meter/frames.py [--only tree,goto,near,type,long,idle] [--themes оригами,лёд] [--cpu 4] [--reps 2] [--json out.json]
#   tree   12 far jumps by a click in the open tree of functions, one each 100 ms
#   goto   the same 12 jumps with the tree closed (gotoLine)
#   near   12 steps of 6 lines there and back, the tree closed
#   type   30 characters, one each 60 ms, in a file of about 6000 lines
#   long   the same in the line that is the longest of the file and wider than the window: each character widens the field of the code
#          Before EVERY run of type and long the text is put back: otherwise the line grows from run to run and the next theme looks dearer than the last
#   idle   5 seconds of nobody doing anything
# Before each run 1.6 s of rest are measured on the same page: the last column is against them.
#   --soft  the software video card of the tests (without it the real one); --dpr 2; --size 1728x1080
#   --prof  a run more with the profile of the processor: where the main thread stands, by function (self time), and its longest stands
#   --css '<style>', --js '<expression>'   switch a part of the page off for this run; METER_SRC=<another copy of the sources>: the same numbers «before»
from lab import *
import collections
CPU, REPS, DPR = float(arg('--cpu', 4)), int(arg('--reps', 2)), float(arg('--dpr', 2)); VW, VH = map(int, arg('--size', '1728x1080').split('x')); THEMES = arg('--themes', 'оригами').split(',')
KINDS = {'tree': '12 дальних переходов, дерево открыто', 'goto': '12 дальних переходов, дерево закрыто', 'near': '12 ближних шагов', 'type': 'печать, текст возвращён', 'long': 'печать в самой длинной строке, текст возвращён', 'idle': 'простой 5 с'}
if set(ONLY) - set(KINDS): sys.exit('нет такого сценария; есть: ' + ', '.join(KINDS))
if '--soft' not in sys.argv: hard_gpu()
# the file of the owner's sample, as in rail_fan.py: name, line, lines, level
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
FILES = {'sample.ts': sample(), 'big.ts': fns(260)}
# One run inside the page. D: gaps between frames; B: gaps between the draws of the theme's own thing (ownTick, scene/own.js; it draws each second frame)
RUN = """(async o => { const D = [], B = []; let go = true, prev = 0, pb = 0; const sleep = ms => new Promise(r => setTimeout(r, ms));
  const ot = window.ownTick; window.ownTick = t => { if (pb) B.push((t - pb) * 1000); pb = t; ot(t); };
  const tick = t => { if (!go) return; if (prev) D.push(t - prev); prev = t; requestAnimationFrame(tick); }; requestAnimationFrame(tick); const T0 = performance.now();
  try {
    if (o.kind === 'tree') for (const l of o.far) { RP.rows[RP.list.findIndex(q => q.a === l - 1)].dispatchEvent(new MouseEvent('mousedown', { bubbles: true, cancelable: true, button: 0 })); await sleep(100); }
    else if (o.kind === 'goto') for (const l of o.far) { gotoLine(l); await sleep(100); }
    else if (o.kind === 'near') for (let k = 0; k < 12; k++) { const at = starts[(k % 2 ? 446 : 440) - 1]; ta.setSelectionRange(at, at); draw(); await sleep(100); }
    else if (o.kind === 'type' || o.kind === 'long') for (let k = 0; k < 30; k++) { document.execCommand('insertText', false, 'abcdef '[k % 7]); await sleep(60); }
    await sleep(o.kind === 'rest' ? 1600 : o.kind === 'idle' ? 5000 : 400);
  } finally { go = false; window.ownTick = ot; }
  const q = (A, p) => { const s = [...A].sort((a, b) => a - b); return s.length ? +s[Math.min(s.length - 1, Math.floor(s.length * p))].toFixed(1) : 0; }, sum = (A, late) => ({ n: A.length, med: q(A, .5), p95: q(A, .95), max: q(A, 1), late: A.filter(x => x > late).length });
  return { ms: Math.round(performance.now() - T0), frames: sum(D, 25), thing: sum(B, 45) }; })"""
FAR = [65, 109, 196, 220, 310, 436, 568, 602, 644, 703, 730, 109]
TRACE = ['devtools.timeline', 'disabled-by-default-devtools.timeline', 'toplevel', '__metadata']
def run(pg, kind): return ev(pg, RUN + '(' + json.dumps({'kind': kind, 'far': FAR}) + ')')
def take(kind):
    br.start_tracing(page=pg, categories=TRACE)
    try: r = run(pg, kind)
    finally: buf = br.stop_tracing()
    r['tr'] = parse(buf); return r
def caret(line=440, col=4): ev(pg, f"(ta.focus(), ta.setSelectionRange(starts[{line - 1}] + {col}, starts[{line - 1}] + {col}), reveal(), draw(), 0)")
def prepare(kind):
    if kind in ('type', 'long'):                                              # the text of the file as it was before the first run
        ev(pg, "(() => { window.__text ??= ta.value; const L = __text.split('\\n'); if (" + json.dumps(kind == 'long') + ") L[439] = '  // ' + 'x'.repeat(Math.ceil(edWidth() / CHW) + 60); const s = L.join('\\n'); if (ta.value !== s) { ta.value = s; ta.dispatchEvent(new Event('input')); } return 0; })()"); time.sleep(1)
    caret(); time.sleep(2.2)
def profile(cdp, kind):
    prepare(kind); cdp.send('Profiler.enable'); cdp.send('Profiler.setSamplingInterval', {'interval': 200}); cdp.send('Profiler.start'); run(pg, kind); p = cdp.send('Profiler.stop')['profile']; cdp.send('Profiler.disable')
    N = {n['id']: n for n in p['nodes']}; own = collections.Counter(); stand = collections.Counter(); last, t = None, 0
    def name(i): c = N[i]['callFrame']; return (c['functionName'] or '(анон)') + (f"@{c['url'].split('/')[-1]}:{c['lineNumber'] + 1}" if c['url'] else '')
    for i, d in zip(p['samples'], p['timeDeltas'][1:] + [0]):
        n = name(i); own[n] += d / 1000; t = t + d / 1000 if i == last else d / 1000; last = i
        if t > 30 and '(idle)' not in n: stand[n] = max(stand[n], t)
    print('   своё время, мс: ' + ' · '.join(f'{a} {b:.1f}' for a, b in own.most_common(14))); print('   стоит дольше 30 мс подряд: ' + (' · '.join(f'{a} {b:.0f}' for a, b in stand.most_common(6)) or 'нет'), flush=True)

res = []; srv = start(build(SRC), project(FILES), cwd=SRC, home=tempfile.mkdtemp(prefix='home-', dir=TMP))
with browser() as br:
    was = br.new_context; br.new_context = lambda **k: was(**{**k, 'viewport': {'width': VW, 'height': VH}, 'device_scale_factor': DPR}); first = True
    for kind in [k for k in KINDS if not ONLY or k in ONLY]:
        pg = page(br, srv.url); ready(pg); open_file(pg, 'big.ts' if kind in ('type', 'long') else 'sample.ts'); caret()
        if kind == 'tree': tree_open(pg)
        probe(pg); cdp = pg.context.new_cdp_session(pg)
        if first: head(pg); print(f'процессор ×{CPU:g} медленнее, окно {VW}x{VH}, DPR {DPR:g}, прогонов {REPS}', flush=True); first = False
        cdp.send('Emulation.setCPUThrottlingRate', {'rate': CPU})
        for th in THEMES:
            if not ev(pg, f"(() => {{ const i = THEMES.findIndex(t => t[0] === {json.dumps(th)}); if (i < 0) return false; setTheme(i); draw(); return true; }})()"): sys.exit('нет темы ' + th)
            time.sleep(3)
            for k in range(REPS):
                prepare(kind); rest = take('rest'); r = take(kind); r.update(kind=kind, theme=th, rep=k, load=load(), rest=rest); res.append(r); f, b, t = r['frames'], r['thing'], r['tr']
                print(f"{kind:5} {th} {k}: кадров {f['n']} за {r['ms']} мс, >25 мс {f['late']} (в покое {rest['frames']['late']}), макс {f['max']} | предмет {b['n']}: медиана {b['med']}, p95 {b['p95']}, макс {b['max']}, >45 мс {b['late']} | поток {t['main']} мс: скрипт {t['script']}, стиль {t['style']} ({t['styled']} эл.), раскладка {t['layout']}, отрисовка {t['paint']} | нагрузка {r['load']}", flush=True)
            if '--prof' in sys.argv: profile(cdp, kind)
        if pg.errs: print('ошибки страницы:', pg.errs[:4])
        pg.context.close()
rows = []
for kind in KINDS:
    for th in THEMES:
        R = [r for r in res if r['kind'] == kind and r['theme'] == th]
        if not R: continue
        m = lambda f: round(statistics.median(f(r) for r in R), 1); thing = any(r['thing']['n'] for r in R)
        rows.append([KINDS[kind], th, f"{m(lambda r: r['frames']['late']):g} ({', '.join(str(r['frames']['late']) for r in R)})", f"{m(lambda r: r['rest']['frames']['late']):g}", m(lambda r: r['frames']['max']),
                     f"{m(lambda r: r['thing']['med'])} / {m(lambda r: r['thing']['p95'])} / {m(lambda r: r['thing']['max'])}" if thing else 'нет предмета', f"{m(lambda r: r['thing']['late']):g}" if thing else '—',
                     m(lambda r: r['tr']['style']), m(lambda r: r['tr']['layout']), m(lambda r: r['tr']['main']), f"×{m(lambda r: r['tr']['main'] / r['ms'] / max(.001, r['rest']['tr']['main'] / r['rest']['ms']))}", m(lambda r: r['load'])])
table(['сценарий (медиана прогонов)', 'тема', 'кадров >25 мс (по прогонам)', 'то же в покое', 'худший кадр, мс', 'промежутки предмета: медиана / p95 / макс, мс', 'из них >45 мс', 'стиль, мс', 'раскладка, мс', 'поток, мс', 'поток в секунду: на покой', 'нагрузка'], rows)
save_json(res); stop(srv); shutil.rmtree(TMP, ignore_errors=True)
