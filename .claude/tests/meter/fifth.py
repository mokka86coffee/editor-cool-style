# The fifth review (after D263-D272): the counters the other meters do not have. Not a pass/fail test: lines for the table of the review.
#   S=<scratchpad>; BEACON_PW=1 BEACON_QUIET=1 $S/pwvenv/bin/python .claude/tests/meter/fifth.py [--only save,octo,nums,rain] [--sec 4]
#   METER_SRC=<another copy of the sources>: the same counters «before» (what an older revision lacks reads as 0 or «нет»)
#   save   Cmd+S on a file of 304 and of 3000 lines: messages to the server by command and their bytes, against the bytes of the text
#   octo   the octopus (tools/octo.js): an opening, 2 s of it standing open, 25 real moves of the mouse, 25 moves inside one frame, a letter over
#          a folder of 120 files: levels built (ocLevel), pictures (ocDraw), sizes read (getBoundingClientRect / client* / offset* by file:line)
#   nums   the line numbers (#nums, editor/view.js): what a character, Enter, ArrowDown, the wheel write there (records of a MutationObserver),
#          writes of --gut on <html>, lines put into #hl; a change of tab between files of 99 / 304 / 3000 lines; Enter at 999 lines
#   rain   the function tree (editor/rail-panel.js): calls of the 2d context per frame by canvas, repaints of the dark under the names:
#          standing, the list scrolled by the wheel, 10 scrolls inside one frame, the code scrolled, the panel hidden
# Counted without fixed pauses where the page can tell (frames, a silent socket); a stretch of --sec seconds only where the count is «per frame».
import json, os, sys, tempfile, time
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, os.path.dirname(HERE))
def arg(name, d=None): return sys.argv[sys.argv.index(name) + 1] if name in sys.argv else d
ONLY = arg('--only', ''); SEC = float(arg('--sec', 4))
import beacon_test; beacon_test.HL_OFF = False                                # the owner's default: «подсветка» (the tree of functions) is on
from beacon_test import *

SRC = os.environ.get('METER_SRC') or REPO
PROBE = open(os.path.join(HERE, 'probe.js'), encoding='utf-8').read()
def src(n): return ''.join(f'export function f{i}(a: number, b: string) {{\n  if (a > {i}) {{\n    const s = "x{i}" + b;\n    return s;\n  }}\n  return "";\n}}\n\n' for i in range(n))
def lines(n): return ''.join(f'const v{i} = {i};\n' for i in range(1, n + 1))
# counters of the page beside probe.js: canvas calls by canvas, sizes read by the place that asked, records in #nums, writes of the style of <html>, lines put into #hl
CNT = r"""() => { const X = window.__x = { cv: {}, rect: {}, size: {}, cmp: 0, o: [] }, bump = (o, k) => { o[k] = (o[k] || 0) + 1; }, el = id => document.getElementById(id);
  const site = () => { const s = (new Error().stack || '').split('\n'); for (let i = 3; i < s.length; i++) { const m = /((?:js|live)\/[\w\/.-]+\.js)[^\s:)]*:(\d+):\d+/.exec(s[i]); if (m) return m[1].replace(/^js\//, '') + ':' + (m[2] - (/https?:/.test(s[i]) ? 0 : 1)); } return '?'; };
  const P = CanvasRenderingContext2D.prototype;
  for (const n of ['drawImage', 'clearRect', 'fill', 'fillRect', 'stroke']) { const r = P[n]; P[n] = function () { bump(X.cv, (this.canvas.id || 'без id') + ' ' + n); return r.apply(this, arguments); }; }
  for (const C of [Element, Range]) { const r = C.prototype.getBoundingClientRect; C.prototype.getBoundingClientRect = function () { bump(X.rect, site()); return r.apply(this, arguments); }; }
  for (const [C, names] of [[Element, ['clientWidth', 'clientHeight']], [HTMLElement, ['offsetWidth', 'offsetHeight']]]) for (const n of names) { const d = Object.getOwnPropertyDescriptor(C.prototype, n);
    Object.defineProperty(C.prototype, n, { get() { bump(X.size, site()); return d.get.call(this); }, configurable: true }); }
  const inc = String.prototype.includes; String.prototype.includes = function (q, ...a) { if (X.q && q === X.q) X.cmp++; return inc.call(this, q, ...a); };
  const ob = (k, e, opt, f) => { X[k] = 0; if (!e) { X[k] = null; return; } const o = new MutationObserver(rs => { X[k] += f(rs); }); o.observe(e, opt); X.o.push([k, o, f]); };
  ob('nums', el('nums'), { subtree: true, childList: true, characterData: true, attributes: true }, rs => rs.length);
  ob('gut', document.documentElement, { attributes: true, attributeFilter: ['style'] }, rs => rs.length);
  ob('rows', el('hl'), { childList: true }, rs => { let n = 0; for (const r of rs) for (const c of r.addedNodes) if (c.nodeType === 1) n++; return n; });
  window.__xt = () => { for (const [k, o, f] of X.o) X[k] += f(o.takeRecords()); const r = { cv: X.cv, rect: X.rect, size: X.size, cmp: X.cmp, nums: X.nums, gut: X.gut, rows: X.rows };
    X.cv = {}; X.rect = {}; X.size = {}; X.cmp = 0; for (const [k] of X.o) X[k] = 0; return r; };
  __m.wrapAll(); }"""
def add(a, b):
    for k, v in b.items():
        if isinstance(v, dict): add(a.setdefault(k, {}), v)
        elif isinstance(v, (int, float)): a[k] = (a.get(k) or 0) + v
        else: a.setdefault(k, v)
    return a
def pick(d, *subs): return {k: v for k, v in sorted(d.items(), key=lambda x: -x[1]) if not subs or any(s in k for s in subs)}
def fn(x, *names): return ' · '.join(f'{n} {x["fn"].get(n, 0)}' for n in names)
def out(label, text): print(f'{label}: {text}'); sys.stdout.flush()

binary = build(SRC)
class Sect:
    """One section: its own project, server and page; the counters are put in after the first file is open."""
    def __init__(self, br, files, first):
        self.proj = project(files, git=True); self.srv = start(binary, self.proj, cwd=SRC, home=tempfile.mkdtemp(prefix='home-', dir=TMP))
        pg = self.pg = page(br, self.srv.url, init=PROBE); self.cdp = pg.context.new_cdp_session(pg); self.cdp.send('Performance.enable'); ready(pg)
        if not ev(pg, "$('pal').hidden"): key(pg, 'Escape')
        open_file(pg, first); pg.evaluate(CNT); self.settle()
    def take(self):
        r = self.pg.evaluate("() => ({ m: __m.take(), x: __xt() })"); m = r['m']; x = r['x']
        x.update(fn=m['fn'], fnT=m['fnT'], out=m['wsOut'], outB=m['wsOutB'], inn=m['wsIn'], inB=m['wsInB'], frames=sum(v for k, v in m['raf'].items() if k.startswith('scene/stage'))); return x
    def settle(self, quiet=1.5, most=12):
        """until the socket has been silent for `quiet` seconds: what went meanwhile"""
        tot = {}; t0 = last = time.time()
        while time.time() - last < quiet and time.time() - t0 < most:
            time.sleep(.25); x = self.take()
            if x['out'] or x['inn']: last = time.time()
            add(tot, x)
        return tot
    def frames(self, k=3): self.pg.evaluate("async k => { for (let i = 0; i < k; i++) await new Promise(requestAnimationFrame); }", k)
    def calm(self): self.pg.evaluate("() => new Promise(r => setTimeout(() => requestAnimationFrame(() => setTimeout(r, 0)), 350))")   # past the later draws of a key (marks 140 ms, tree 300 ms)
    def put(self, line, col=0): self.pg.evaluate("([l, c]) => { ta.focus(); const p = starts[l - 1] + c; ta.setSelectionRange(p, p); reveal(); draw(); }", [line, col]); self.calm()
    def metrics(self): return {m['name']: m['value'] for m in self.cdp.send('Performance.getMetrics')['metrics']}
    def close(self):
        e = self.pg.errs[:3]; self.pg.context.close(); stop(self.srv)
        if e: out('  ошибки страницы', e)
def want(name): return not ONLY or name in ONLY.split(',')
def section(name, f):
    if not want(name): return
    print(f'\n==== {name}'); sys.stdout.flush()
    try: f()
    except Exception as e: print(f'!! {name}: {str(e)[:400]}'); sys.stdout.flush()

with browser() as br:
    # ---------------- Cmd+S ----------------
    def save_():
        s = Sect(br, {'a.ts': src(38), 'big.ts': src(375), 'b.ts': 'export const b = 1;\n'}, 'a.ts'); pg = s.pg
        for f in ('a.ts', 'big.ts'):
            if f != 'a.ts': open_file(pg, f); s.settle()
            s.put(20, 4); s.take(); pg.keyboard.press('x'); x = s.settle(); size = pg.evaluate("() => new Blob([ta.value]).size")
            out(f'{f} {ev(pg, "nLines")} строк, текст {size} Б · знак', f'сообщений → {sum(x["out"].values())} {x["out"]} {x["outB"]} Б; ← {sum(x["inn"].values())} {x["inn"]} {x["inB"]} Б')
            pg.keyboard.press('Meta+s'); x = s.settle()
            out(f'{f} · Cmd+S', f'сообщений → {sum(x["out"].values())} {x["out"]} {x["outB"]} Б ({x["outB"] / size:.2f} текста); ← {sum(x["inn"].values())} {x["inn"]} {x["inB"]} Б; draw {x["fn"].get("draw", 0)}')
            pg.keyboard.press('Meta+s'); x = s.settle()
            out(f'{f} · Cmd+S ещё раз, без правок', f'сообщений → {sum(x["out"].values())} {x["out"]} {x["outB"]} Б; ← {sum(x["inn"].values())} {x["inn"]}')
        s.close()
    section('save', save_)

    # ---------------- the octopus ----------------
    def octo_():
        files = {'README.md': '# r\n', 'src/main.ts': src(6), 'src/routes.ts': 'x\n', 'src/theme.ts': 'x\n', 'src/app/a.ts': 'x\n', 'src/server/b.ts': 'x\n', 'lib/z.ts': 'x\n'}
        files.update({f'huge/h{i:03d}.ts': 'x\n' for i in range(120)})
        s = Sect(br, files, 'src/main.ts'); pg = s.pg
        def show(label, x, *names):
            out(label, f'{fn(x, *names)} · кадров сцены {x["frames"]} · чтений размеров из octo.js: getBoundingClientRect {pick(x["rect"], "octo") or 0}, client*/offset* {pick(x["size"], "octo") or 0} · холст {pick(x["cv"], "oc") or 0}'
                + (f' · команд {x["out"]}' if x['out'] else ''))
        s.take(); pg.keyboard.press('Meta+b'); wait(pg, 'oc.on', 'the octopus'); x = s.settle(1.0); show('открытие (Cmd+B и пока сокет не стихнет)', x, 'ocOpen', 'ocLevel', 'ocPlace', 'ocLabels', 'ocSize', 'ocMark', 'ocDraw')
        s.take(); time.sleep(2); x = s.take(); show('открыт, человек ничего не делает, 2 с', x, 'ocLevel', 'ocMark', 'ocDraw', 'ocTick')
        at = pg.evaluate("() => [...document.querySelectorAll('#ocLabs .oc-lab')].map(l => { const r = l.getBoundingClientRect(); return [r.left + r.width / 2, r.top + r.height / 2]; })")
        s.frames(2); s.take()
        for i in range(25): p = at[i % len(at)]; pg.mouse.move(p[0] + i % 3, p[1])
        s.frames(3); x = s.take(); show(f'25 настоящих движений мыши по {len(at)} подписям', x, 'ocAt', 'ocHover', 'ocSelMark', 'ocMark', 'ocLevel', 'ocDraw')
        r = pg.evaluate("""() => { const at = [...document.querySelectorAll('#ocLabs .oc-lab')].map(l => [l, l.getBoundingClientRect()]), d0 = oc.draws; __m.take(); __xt();
          for (let i = 0; i < 25; i++) { const [l, r] = at[i % at.length]; l.dispatchEvent(new MouseEvent('mousemove', { bubbles: true, clientX: r.left + 3, clientY: r.top + 3 })); }
          const x = __xt(); return { draws: oc.draws - d0, rect: x.rect, size: x.size, fn: __m.take().fn }; }""")
        s.frames(2); x = s.take(); out('25 движений внутри одного кадра', f'до кадра: картинок {r["draws"]}, getBoundingClientRect {pick(r["rect"], "octo") or 0}, client*/offset* {pick(r["size"], "octo") or 0}, {fn(r, "ocAt", "ocHover")}; за два кадра после: {fn(x, "ocHover", "ocSelMark", "ocDraw")}')
        ev(pg, "ocGo('huge')"); time.sleep(.8); s.frames(3); n = ev(pg, 'oc.items.length'); pg.evaluate("() => { __x.q = '7'; }"); s.take()
        pg.keyboard.type('7'); s.frames(8); x = s.take(); show(f'буква «7» в папке на 120 файлов (на уровне {n} пунктов), 8 кадров', x, 'ocLetters', 'ocHits', 'ocLevel', 'ocLabels', 'ocMark', 'ocDraw'); out('  сравнений буквы с именами', x['cmp'])
        s.close()
    section('octo', octo_)

    # ---------------- the line numbers ----------------
    def nums_():
        s = Sect(br, {'a.ts': src(38), 'n99.ts': lines(99), 'big.ts': src(375), 'n999.ts': lines(998)}, 'a.ts'); pg = s.pg
        if pg.evaluate("() => !document.getElementById('nums')"): out('номеров строк в этой сборке', 'нет')
        def cost(label, act, n):
            s.take(); m0 = s.metrics()
            for _ in range(n): act(); s.calm()
            x = s.take(); m1 = s.metrics(); g = lambda k: f'{(x[k] or 0) / n:.1f}'
            out(label, f'на действие: записей в #nums {g("nums")} · записей --gut на <html> {g("gut")} · строк вставлено в #hl {g("rows")} · {fn(x, "draw", "paint", "numsPut", "gutPut", "sideFit")} на {n} · раскладок* {(m1["LayoutCount"] - m0["LayoutCount"]) / n:.1f}, пересчётов стиля* {(m1["RecalcStyleCount"] - m0["RecalcStyleCount"]) / n:.1f}')
        K = lambda k: (lambda: pg.keyboard.press(k))
        s.put(150, 6); K('x')(); s.calm()
        cost('304 строки · знак', K('x'), 10); cost('304 строки · Backspace', K('Backspace'), 5); cost('304 строки · Enter', K('Enter'), 5); cost('304 строки · стрелка вниз', K('ArrowDown'), 5)
        cost('304 строки · колесо на 3 строки', lambda: pg.evaluate("() => { edBody.scrollTop += LH * 3; }"), 12)
        open_file(pg, 'n99.ts'); s.settle(); open_file(pg, 'big.ts'); s.settle(); s.put(1500, 6); K('x')(); s.calm()
        cost('3000 строк · знак', K('x'), 10); cost('3000 строк · Enter', K('Enter'), 5)
        def sw(a, b):
            def act(): k = sw.k = 1 - getattr(sw, 'k', 1); pg.keyboard.press('Alt+' + str((a, b)[k]))
            return act
        seen = []
        for k in (1, 2, 3): key(pg, f'Alt+{k}', .4); seen.append(f'{ev(pg, "cur.path")} {ev(pg, "nLines")} строк, полоса {ev(pg, "typeof GUT === chr ? 0 : GUT".replace("chr", repr("undefined")))} px')
        out('вкладки Alt+1..3', seen)
        key(pg, 'Alt+1', .4); s.calm(); cost('смена вкладки 304 ↔ 99 строк (цифр столько же)', sw(2, 1), 6)
        key(pg, 'Alt+2', .4); s.calm(); cost('смена вкладки 99 ↔ 3000 строк (3 и 4 цифры)', sw(3, 2), 6)
        open_file(pg, 'n999.ts'); s.settle(); s.put(500, 6); out('  строк в файле', ev(pg, 'nLines'))
        def flip(): k = flip.k = 1 - getattr(flip, 'k', 1); pg.keyboard.press(('Enter', 'Backspace')[k])
        cost('999 строк · Enter и Backspace по очереди (999 ↔ 1000)', flip, 6)
        s.close()
    section('nums', nums_)

    # ---------------- the rain and the dark of the function tree ----------------
    def rain_():
        s = Sect(br, {'a.ts': src(38), 'big.ts': src(375)}, 'a.ts'); pg = s.pg; pg.evaluate('() => { __m.time = true; }'); wait(pg, "RP.shown && RP.rainDraws > 0", 'the panel and the rain', 10)
        CV = ('railRain', 'railVeil', 'railShade')
        def show(label, x, d, n=None):
            rain = d[0]; per = lambda c: {k.split(' ')[1]: round(v / max(1, rain), 1) for k, v in x['cv'].items() if k.startswith(c + ' ')}
            out(label, f'кадров сцены {x["frames"]} · кадров с дождём {rain} · на кадр дождя: {per("railRain") or 0} · подложка: перерисовок {d[1]}' + (f' на {n} действий' if n else '') + f', вызовов холста {pick(x["cv"], "railVeil", "railShade") or 0} · {fn(x, "rpTick", "rpRain", "rpVeilPaint", "rpVeilDue", "rpSync", "draw")}'
                + f' · чтений размеров из rail-panel.js: {pick(x["rect"], "rail-panel") or 0} {pick(x["size"], "rail-panel") or 0}'
                + f' · мс*: rpRain {x["fnT"].get("rpRain", 0) / max(1, rain):.3f} на кадр, rpVeilPaint {x["fnT"].get("rpVeilPaint", 0) / max(1, d[1]):.2f} на перерисовку')
        def span(label, act=None, n=None):
            s.frames(2); s.take(); d = ev(pg, '[RP.rainDraws, RP.veils || 0]')
            if act: act()
            else: time.sleep(SEC)
            s.frames(2); x = s.take(); e = ev(pg, '[RP.rainDraws, RP.veils || 0]'); show(label, x, [e[0] - d[0], e[1] - d[1]], n)
        span(f'дерево видно, 38 функций, {SEC:g} с')
        open_file(pg, 'big.ts'); s.settle(); s.put(1500, 4)
        span(f'дерево видно, 375 функций, {SEC:g} с')
        box = pg.evaluate("() => { const r = rpList.getBoundingClientRect(); return [r.left + r.width / 2, r.top + r.height / 2, rpList.scrollTop, rpList.scrollHeight, rpList.clientHeight]; }"); out('  список дерева: прокрутка / высота всего / видно', box[2:])
        pg.mouse.move(box[0], box[1])
        def wheel(dy, n=10):
            def act():
                for _ in range(n): pg.mouse.wheel(0, dy); s.frames(2)
            return act
        span('колесо над деревом, 10 щелчков по 60 px, по одному на два кадра', wheel(60), 10); out('  прокрутка списка после', ev(pg, 'rpList.scrollTop'))
        span('10 сдвигов списка внутри одного кадра', lambda: pg.evaluate("() => { for (let i = 0; i < 10; i++) rpList.scrollTop -= 7; }"), 10)
        c = pg.evaluate("() => { const r = edBody.getBoundingClientRect(); return [r.left + r.width / 2, r.top + r.height / 2]; }"); pg.mouse.move(c[0], c[1])
        span('колесо над кодом, 10 щелчков по 300 px (курсор на месте)', wheel(300), 10)
        span('стрелка вниз ×24 (курсор проходит три функции)', lambda: [(pg.keyboard.press('ArrowDown'), s.frames(1)) for _ in range(24)], 24)
        pg.keyboard.press('Alt+e'); s.calm()
        span(f'дерево скрыто (Alt+E), {SEC:g} с'); span('дерево скрыто · колесо над кодом, 10 щелчков', wheel(300), 10)
        pg.keyboard.press('Alt+e'); s.calm(); s.close()
    section('rain', rain_)
shutil.rmtree(TMP, ignore_errors=True)
