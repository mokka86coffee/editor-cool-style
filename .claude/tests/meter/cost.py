# What ordinary work costs the page: scenario -> script / style / layout / paint, long tasks, frames, socket. Not a pass/fail test; how to read it: README.md beside.
#   S=<scratchpad>; BEACON_PW=1 BEACON_QUIET=1 $S/pwvenv/bin/python .claude/tests/meter/cost.py [--only 6а,3б,6д] [--rates 1,4] [--json out.json] [--soft]
#   --only    parts of the names (6 idle, 1 the wheel, 2 typing, 3 saving, 4 files and lists, 5 the mouse); «6а», the idle page, is always taken: the last column is counted from it
#   --rates   how many times the processor is slowed; --soft: the software video card of the tests (it holds 6-10 frames a second and the script waits for it: the idle
#             page then costs more than the work and the last column means nothing)
#   --inv     who spoils the style and the layout, by stack; --layers: the count of layers. Both add 30-40 % of time: compare such runs only with each other
#   --attr    a pass more without the trace: milliseconds by function, the functions it calls included
#   --css '<style>', --js '<expression>'   switch a part of the page off for this run
#   METER_SRC=<another copy of the sources>: the same numbers «before»
from lab import *
RATES = [int(x) for x in arg('--rates', '1').split(',')]; ATTR = '--attr' in sys.argv; LAYERS = '--layers' in sys.argv
if '--soft' not in sys.argv: hard_gpu()

def cls(i): return f'''export class Box{i} {{
  private items: number[] = [];
  constructor(private name: string) {{}}
  add(v: number): number {{
    if (v > {i}) {{
      for (let k = 0; k < v; k++) {{
        this.items.push(k * {i});
      }}
      return this.items.length;
    }}
    return 0;
  }}
  total(): number {{
    let s = 0;
    for (const v of this.items) {{
      s += v;
    }}
    return s;
  }}
  label(): string {{
    return `${{this.name}}:${{this.total()}}`;
  }}
}}

export function make{i}(n: string): Box{i} {{
  const b = new Box{i}(n);
  b.add({i} + 1);
  return b;
}}

'''
FILES = {'main.ts': ''.join(cls(i) for i in range(40)),                                    # 1200 lines, 40 classes with methods
         'err.ts': ''.join(cls(i) + (f'const bad{i}: number = "x{i}";\nconst worse{i}: string = make{i}(1);\n\n' if i % 3 == 0 else '') for i in range(20)),
         'flat.ts': ''.join(f'export const v{i} = {i};\n' for i in range(1200)),
         'small.ts': cls(1) * 3, 'tsconfig.json': TSCONFIG, 'README.md': '# demo\n\ntext\n'}
FILES.update({f'src/d{j}/m{i}.ts': cls(i)[:600] + '\n' for j in range(20) for i in range(10)})   # 200 more files
PROBE = open(os.path.join(HERE, 'probe.js'), encoding='utf-8').read()
REC = """;(() => { const R = window.__fr = { on: false, d: [], last: 0 }; const raf = requestAnimationFrame;
  const t = ms => { if (!R.on) return; if (R.last) R.d.push(ms - R.last); R.last = ms; raf(t); };
  R.start = () => { R.d = []; R.last = 0; if (!R.on) { R.on = true; raf(t); } }; R.stop = () => { R.on = false; return R.d; };
  const W = window.__wl = []; const S = WebSocket.prototype.send;
  WebSocket.prototype.send = function (d) { if (typeof d === 'string') { let o = {}; try { o = JSON.parse(d); } catch (e) {} W.push([performance.now(), '>', o.op || '?', o.id || 0, d.length]); if (!this.__h) { this.__h = 1; this.addEventListener('message', m => { let o = {}; try { o = JSON.parse(m.data); } catch (e) {} W.push([performance.now(), '<', o.ev ? 'ev:' + o.ev + (o.k ? '/' + o.k : '') : 'reply', o.id || o.re || 0, (m.data.length || 0)]); }); } } return S.apply(this, arguments); };
})();"""
CATS = ['devtools.timeline', 'disabled-by-default-devtools.timeline', 'disabled-by-default-devtools.timeline.stack', 'toplevel', '__metadata'] + (['disabled-by-default-devtools.timeline.invalidationTracking'] if '--inv' in sys.argv else [])

binary = build(SRC); proj = project(FILES, git=True); has_ts = os.path.isfile(os.path.join(TS, 'lib', 'tsserver.js'))
if has_ts: link_ts(proj)
srv = start(binary, proj, cwd=SRC)
for n in ('small.ts', 'src/d1/m1.ts', 'src/d2/m2.ts'): open(os.path.join(proj, n), 'a').write('export const zz = 2;\n')   # three files differ: the radar has plates
results = []
def top(d, k=10, f=lambda v: v): return ' '.join(f'{a}×{f(b)}' for a, b in sorted(d.items(), key=lambda x: -x[1])[:k]) or '—'
LAST = [True]                                                                 # was the last scenario asked for: info() speaks only after such a one
def want(name): LAST[0] = not ONLY or name.startswith('6а') or any(o in name for o in ONLY); return LAST[0]

with browser() as br:
    pg = page(br, srv.url, init=PROBE + REC); cdp = pg.context.new_cdp_session(pg); cdp.send('Performance.enable'); LY = []
    if LAYERS: cdp.on('LayerTree.layerTreeDidChange', lambda p: LY.append(len(p.get('layers') or []))); cdp.send('LayerTree.enable')
    ready(pg); time.sleep(1.5); open_file(pg, 'main.ts'); time.sleep(1); pg.evaluate("__m.wrapAll()")
    probe(pg); time.sleep(.5); head(pg)
    def pm(): return {m['name']: m['value'] for m in cdp.send('Performance.getMetrics')['metrics']}
    def measure(name, act, settle=.6, n=1, prep=None, frames=True, wl=False):
        if not want(name): return
        for rate in RATES:
            try:
                if prep: prep(); time.sleep(.5)
                cdp.send('Emulation.setCPUThrottlingRate', {'rate': rate}); time.sleep(.3)
                pg.evaluate("__m.take(); __wl.length = 0; 0");
                if frames: pg.evaluate("__fr.start()")
                br.start_tracing(page=pg, categories=CATS); m0 = pm(); t0 = time.time()
                act(); time.sleep(settle * (2 if rate > 1 else 1)); sec = time.time() - t0; m1 = pm()
                tr = parse(br.stop_tracing()); fr = pg.evaluate("__fr.stop()") if frames else []; c = pg.evaluate("__m.take()"); w = pg.evaluate("__wl.slice()")
                cdp.send('Emulation.setCPUThrottlingRate', {'rate': 1})
            except Exception as e:
                print(f'!! {name} x{rate}: {str(e)[:300]}'); cdp.send('Emulation.setCPUThrottlingRate', {'rate': 1}); continue
            fr.sort(); F = dict(n=len(fr), p50=round(fr[len(fr) // 2], 1) if fr else 0, p95=round(fr[int(len(fr) * .95)], 1) if fr else 0, max=round(fr[-1]) if fr else 0, over20=sum(1 for x in fr if x > 20), over34=sum(1 for x in fr if x > 34), over50=sum(1 for x in fr if x > 50))
            r = dict(name=name, rate=rate, load=load(), n=n, sec=round(sec, 2), tr=tr, fr=F, pmScript=round((m1['ScriptDuration'] - m0['ScriptDuration']) * 1000), pmTask=round((m1['TaskDuration'] - m0['TaskDuration']) * 1000),
                     pmLay=int(m1['LayoutCount'] - m0['LayoutCount']), pmSty=int(m1['RecalcStyleCount'] - m0['RecalcStyleCount']), nodes=int(m1['Nodes']), heap=round(m1['JSHeapUsedSize'] / 1e6, 1),
                     ws={k: v for k, v in c['wsOut'].items()}, wsIn=c['wsIn'], wsB=[c['wsOutB'], c['wsInB']], c={k: c[k] for k in ('fn', 'ev', 'raf', 'timer', 'obs', 'mut')})
            results.append(r); t = tr
            print(f"\n== {name} · CPU×{rate} · действий {n} · {r['sec']} с")
            print(f"   поток страницы {t.get('main')} мс: скрипт {t.get('script')} · стиль {t.get('style')} ({t.get('nsty')}) · раскладка {t.get('layout')} ({t.get('nlay')}; вынужденных {t.get('forced')}: стиль {t.get('forcedStyle')}, раскладка {t.get('forcedLayout')} = {t.get('forcedMs')} мс) · отрисовка {t.get('paint')} {t.get('paintBy')} · GC {t.get('gc')}")
            print(f"   вне потока: компоновщик {t.get('comp')} мс · растр {t.get('raster')} мс ({t.get('rasterTasks')} задач) · GPU/viz {t.get('gpu')} мс · задач >16 мс {t.get('long16')}, >50 мс {t.get('long50')}, макс {t.get('maxTask')} мс")
            print(f"   кадры: {F['n']} · p50 {F['p50']} · p95 {F['p95']} · макс {F['max']} мс · >20 мс {F['over20']} · >34 мс {F['over34']} · >50 мс {F['over50']}   сокет → {top(r['ws'])} ({r['wsB'][0]} б) ← {top(r['wsIn'])} ({r['wsB'][1]} б)")
            if t.get('forcedBy'): print('   вынужденные пересчёты по месту вызова (n, мс): ' + ' ‖ '.join(f"{k} ×{n} {ms}" for k, n, ms in t['forcedBy'][:6]))
            if t.get('big'): print('   задачи дольше 50 мс, что внутри: ' + ' ‖ '.join(f'{n} {ms} мс {w}' for n, ms, w in t['big']))
            if t.get('inv'): print('   кто портит стиль/раскладку: ' + ' ‖ '.join(f"{k} ×{n}" for k, n in t['inv']))
            print('   событий отрисовки:', t.get('npn'), f'· слоёв сейчас {LY[-1]}, больше всего {max(LY)}, смен дерева слоёв {len(LY)}' if LY else ''); r['layers'] = max(LY or [0]); del LY[:-1]
            if rate == RATES[0]:
                for k, lab in (('fn', 'функции'), ('ev', 'слушатели'), ('raf', 'кадры rAF'), ('timer', 'таймеры'), ('obs', 'наблюдатели'), ('mut', 'DOM')): print(f"   {lab}: {sum(c[k].values())}  {top(c[k], 14)}")
            if wl and w:
                t00 = w[0][0]; print('   цепочка сокета, мс от первого сообщения: ' + ' | '.join(f"{round(x[0] - t00)} {x[1]}{x[2]}#{x[3]} {x[4]}б" for x in w[:40]))
            sys.stdout.flush()
        if ATTR:                                                              # where the script time goes, by function (inclusive), CPU x1, no tracing
            try:
                if prep: prep(); time.sleep(.5)
                pg.evaluate("__m.take(); __m.time = true; 0"); act(); time.sleep(settle); c = pg.evaluate("__m.time = false; __m.take()")
                print('   время в функциях (включая вложенные), мс: ' + top(c['fnT'], 18, lambda v: round(v, 1))); sys.stdout.flush()
            except Exception as e: print('!! attr', str(e)[:200])

    box = pg.evaluate("() => { const r = edBody.getBoundingClientRect(); return [r.left + r.width / 2, r.top + r.height / 2, r.width, r.height]; }")
    def caret(line): pg.evaluate("l => { ta.focus(); const p = starts[l - 1] + 4; ta.setSelectionRange(p, p); reveal(); draw(); }", line); time.sleep(.4)
    def top_at(line): pg.evaluate("l => { edBody.scrollTop = l * LH; }", line); pg.mouse.move(box[0], box[1])
    def wheel(n=40, dy=120, gap=.025): [(pg.mouse.wheel(0, dy), time.sleep(gap)) for _ in range(n)]
    def full(on): pg.evaluate("on => { if (edFull !== on) setEdH(on ? EDH.length : 0); }", on); time.sleep(.6)
    def tree(on): pg.evaluate("document.activeElement === ta || ta.focus()"); (pg.evaluate("RAIL.mm") == 1) != on and (pg.keyboard.press('Alt+e'), time.sleep(.8))
    def hidden(on):
        pg.evaluate("on => { if (on) { Object.defineProperty(document, 'hidden', { get: () => true, configurable: true }); Object.defineProperty(document, 'visibilityState', { get: () => 'hidden', configurable: true }); } else { delete document.hidden; delete document.visibilityState; } document.dispatchEvent(new Event('visibilitychange')); }", on)
    def info(label, js):
        if not LAST[0]: return
        try: print(f'   [{label}]', json.dumps(pg.evaluate(js), ensure_ascii=False)[:600]); sys.stdout.flush()
        except Exception as e: print(f'   [{label}] !! {str(e)[:200]}')

    caret(300); pg.mouse.move(box[0], box[1]); time.sleep(2)
    # ---- 6. idle ----
    measure('6а простой 8 с: обычный вид, сцена идёт', lambda: None, 8, frames=False)
    measure('6б простой 8 с: вкладка скрыта', lambda: None, 8, frames=False, prep=lambda: (hidden(True), time.sleep(1))); hidden(False); time.sleep(1)
    measure('6в простой 8 с: код во всё окно', lambda: None, 8, frames=False, prep=lambda: full(True)); full(False)
    # ---- 1. the wheel ----
    measure('1а колесо: обычный вид, main.ts (40×120 px)', wheel, 1, n=40, prep=lambda: top_at(200))
    info('липкие строки', "({stick: stick.hidden ? 0 : stick.children.length, hlRows: hl.children.length, spans: hl.querySelectorAll('*').length})")
    measure('1б колесо: обычный вид, flat.ts без вложенности', wheel, 1, n=40, prep=lambda: (pg.evaluate("cur.path").endswith('flat.ts') or open_file(pg, 'flat.ts'), top_at(200)))
    open_file(pg, 'main.ts'); time.sleep(.5)
    measure('1в колесо: код во всё окно', wheel, 1, n=40, prep=lambda: (full(True), top_at(200))); full(False)
    measure('1г колесо над кодом: дерево функций открыто', wheel, 1, n=40, prep=lambda: (caret(300), tree(True), top_at(200)))
    info('дерево', "({shown: RP.shown, long: RP.long, n: RP.list && RP.list.length, held: rpHeld, rc: [RC.w, RC.h, RC.H, RC.dpr], rows: rpRows.children.length})")
    rp = pg.evaluate("() => { const r = rpRows.getBoundingClientRect(); return [r.left + Math.min(60, r.width / 2), r.top + Math.min(200, r.height / 2), r.width, r.height]; }")
    measure('1д колесо над деревом функций (длинное дерево)', lambda: (pg.mouse.move(rp[0], rp[1]), wheel(30, 60)), 1, n=30, prep=lambda: (caret(300), tree(True), pg.evaluate("rpList.scrollTop = 0")))
    measure('5в мышь над деревом функций (60 движений)', lambda: [(pg.mouse.move(rp[0] + i % 7, rp[1] - 150 + i * 5), time.sleep(.016)) for i in range(60)], .5, n=60, prep=lambda: (caret(300), tree(True)))
    measure('4в дерево функций Alt+E: показать и спрятать ×3', lambda: [(pg.keyboard.press('Alt+e'), time.sleep(.8)) for _ in range(6)], .3, n=6, prep=lambda: tree(False)); tree(False)
    measure('1з колесо мелко (120×16 px через 16 мс, как плавная прокрутка): обычный вид', lambda: wheel(120, 16, .016), .6, n=120, prep=lambda: top_at(200))
    measure('1и колесо мелко (120×16 px): код во всё окно', lambda: wheel(120, 16, .016), .6, n=120, prep=lambda: (full(True), top_at(200))); full(False)
    measure('1к колесо мелко (120×16 px): дерево функций открыто', lambda: wheel(120, 16, .016), .6, n=120, prep=lambda: (caret(300), tree(True), top_at(200))); tree(False)
    measure('6г простой 8 с: дерево функций открыто', lambda: None, 8, frames=False, prep=lambda: (caret(300), tree(True))); tree(False)
    info('прокрутка', "(() => { const s = getComputedStyle(edBody); return { overflow: s.overflowY, mask: s.maskImage.slice(0, 40), wc: s.willChange, behavior: s.scrollBehavior, taH: ta.offsetHeight, hlH: hl.offsetHeight, rows: hl.children.length }; })()")
    # ---- 2. typing ----
    measure('2а набор: 30 знаков через 80 мс, main.ts стр. 600', lambda: pg.keyboard.type('abcdefghij' * 3, delay=80), .8, n=30, prep=lambda: caret(600))
    measure('2б набор: Enter ×10', lambda: [(pg.keyboard.press('Enter'), time.sleep(.2)) for _ in range(10)], .5, n=10, prep=lambda: caret(600))
    measure('2в стрелка вниз ×20', lambda: [(pg.keyboard.press('ArrowDown'), time.sleep(.06)) for _ in range(20)], .5, n=20, prep=lambda: caret(600))
    measure('2г набор во всё окно: 30 знаков', lambda: pg.keyboard.type('abcdefghij' * 3, delay=80), .8, n=30, prep=lambda: (full(True), caret(600))); full(False)
    measure('2д набор с открытым деревом: 30 знаков', lambda: pg.keyboard.type('abcdefghij' * 3, delay=80), .8, n=30, prep=lambda: (caret(600), tree(True))); tree(False)
    # ---- 5. the mouse ----
    measure('5а мышь над кодом (60 движений)', lambda: [(pg.mouse.move(box[0] - 250 + i * 8, box[1] - 120 + i * 4), time.sleep(.016)) for i in range(60)], .5, n=60, prep=lambda: caret(300))
    rdb = pg.evaluate("() => { const r = rdC.getBoundingClientRect(); return [r.left, r.top, r.width, r.height]; }"); info('радар', "({box: (r => [r.left, r.top, r.width, r.height])(rdC.getBoundingClientRect()), cv: [rdC.width, rdC.height], on: typeof rdOn === 'function' && rdOn(), plates: rdBox.children.length})")
    measure('5б мышь над радаром (60 движений)', lambda: [(pg.mouse.move(rdb[0] + rdb[2] * (.2 + .6 * i / 60), rdb[1] + rdb[3] * (.3 + .4 * ((i * 7) % 60) / 60)), time.sleep(.016)) for i in range(60)], .5, n=60)
    # ---- 3. the save ----
    def edit_save(): pg.keyboard.type('q'); time.sleep(.3); pg.keyboard.press('Meta+s')
    measure('3а сохранение main.ts (без ошибок)', edit_save, 4, prep=lambda: caret(600), wl=True)
    measure('3а2 сохранение main.ts ещё раз (службы прогреты)', edit_save, 4, prep=lambda: caret(600), wl=True)
    # ---- 4. files ----
    measure('4а смена вкладки Alt+1/Alt+2 ×6', lambda: [(pg.keyboard.press('Alt+1' if i % 2 == 0 else 'Alt+2'), time.sleep(.5)) for i in range(6)], .5, n=6)
    measure('4б открыть файл из палитры (small.ts → main.ts)', lambda: (open_file(pg, 'small.ts'), time.sleep(.6), open_file(pg, 'main.ts')), 1, n=2)
    measure('4г палитра Cmd+P: открыть, 3 буквы, закрыть', lambda: (pg.keyboard.press('Meta+p'), time.sleep(.5), pg.keyboard.type('m12', delay=120), time.sleep(.4), pg.keyboard.press('Escape')), .6, prep=lambda: pg.focus('#ta'))
    measure('4д осьминог Cmd+B: открыть и закрыть', lambda: (pg.keyboard.press('Meta+b'), time.sleep(2), pg.keyboard.press('Meta+b')), .8, prep=lambda: pg.focus('#ta'))
    measure('4е поиск в файле Cmd+F: слово, закрыть', lambda: (pg.keyboard.press('Meta+f'), time.sleep(.4), pg.keyboard.type('total', delay=100), time.sleep(.5), pg.keyboard.press('Escape')), .6, prep=lambda: (pg.focus('#ta'), caret(300)))
    measure('4ж поиск по проекту Cmd+Shift+F: слово, закрыть', lambda: (pg.keyboard.press('Meta+Shift+f'), time.sleep(.4), pg.keyboard.type('label', delay=100), time.sleep(1.5), pg.keyboard.press('Escape')), .6, prep=lambda: (pg.focus('#ta'), caret(300)), wl=True)
    # ---- errors ----
    if has_ts:
        open_file(pg, 'err.ts'); time.sleep(1)
        measure('3б сохранение err.ts (14 ошибок TypeScript)', edit_save, 5, prep=lambda: caret(100), wl=True)
        info('ошибки', "({n: cur.dg && cur.dg.all && cur.dg.all.length, got: cur.dg && cur.dg.got, show: !!(dgOn && dgOn.items), layer: dgLayer ? dgLayer.querySelectorAll('*').length : null})")
        SHOWN = "!!(dgOn && dgOn.items)"
        def show(): caret(100); pg.keyboard.type('q'); time.sleep(.3); pg.keyboard.press('Meta+s'); wait(pg, "!!(dgOn && dgOn.items)", 'the show of errors', 15); time.sleep(.3); pg.mouse.move(box[0] + 300, box[1])
        measure('6д показ ошибок стоит 8 с', lambda: None, 8, frames=False, prep=show)
        if want('6д показ ошибок стоит 8 с'): info('показ стоит и в конце', SHOWN)
        measure('1е колесо: показ ошибок стоит (овалы, нити)', lambda: wheel(20, 60, .03), 1, n=20, prep=show)
        info('показ после колеса', "({show: !!(dgOn && dgOn.items), top: edBody.scrollTop})")
        measure('1ж колесо: ошибки в файле, показа нет (метки, шкала на ободе)', wheel, 1, n=40, prep=lambda: (pg.keyboard.press('Escape'), time.sleep(.3), pg.evaluate("typeof dgOff === 'function' && dgOff()"), top_at(60)))
        measure('5г мышь над кодом с ошибками (60 движений)', lambda: [(pg.mouse.move(box[0] - 300 + i * 8, box[1] - 120 + i * 4), time.sleep(.016)) for i in range(60)], .8, n=60, prep=lambda: (caret(124), top_at(110)))
        measure('2е набор в файле с ошибками: 30 знаков', lambda: pg.keyboard.type('abcdefghij' * 3, delay=80), .8, n=30, prep=lambda: caret(300))
    else: print('нет TypeScript рядом: сценарии с ошибками (3б, 6д, 1е, 1ж, 5г, 2е) пропущены')
    print('\nошибки страницы:', pg.errs[:6] or 'нет')

idle = {r['rate']: r['tr']['main'] / r['sec'] for r in results if r['name'].startswith('6а') and r['tr'].get('main')}
def per(t): n = t['npn']['Layerize']; return f"{t['paintBy'].get('Layerize', 0) / n:.2f} ({n})" if n else '—'
table(['сценарий', 'CPU', 'поток, мс', 'скрипт', 'стиль (n)', 'раскладка (n)', 'вынужд. стиль / раскл.', 'отрисовка', 'Layerize на событие, мс (n)', 'задач >50 мс (макс)', 'кадры >20 / >50 мс', 'поток в секунду: на простой того же прогона', 'нагрузка'],
      [[r['name'], f"×{r['rate']}", t['main'], t['script'], f"{t['style']} ({t['nsty']})", f"{t['layout']} ({t['nlay']})", f"{t['forcedStyle']} / {t['forcedLayout']}", t['paint'], per(t), f"{t['long50']} ({t['maxTask']})",
        f"{F['over20']} / {F['over50']} из {F['n']}" if F['n'] else '—', f"×{t['main'] / r['sec'] / idle[r['rate']]:.2f}" if idle.get(r['rate']) else '—', r['load']] for r in results for t, F in [(r['tr'], r['fr'])] if t])
save_json(results)
stop(srv); shutil.rmtree(TMP, ignore_errors=True)
