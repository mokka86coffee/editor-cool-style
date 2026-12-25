# The seventh review (after D284-D295): sixth.py with three sections more (idle7, caret, syn). Not a pass/fail test: lines for the table of the review.
#   idle7   2 seconds of nobody doing anything by theme (the first one, «лёд», «гроза») with the radar on: frames, timers, changes of the DOM, layouts*,
#           the filter of #ring, its running animations, layers and paints of layers (CDP LayerTree; a hint)
#   caret   a file of 3000 lines: a step of the caret down, a jump to a far line, a turn of the wheel by a screen, PageDown: records in #nums, numsPut, draw
#   ring    #ring after `seq 400` in the terminal, «гроза», three windows of --sec seconds: records of the place of the name (when, who called, what of the key differs), of the spin, others
#   syn     the palette of syntax: old -> old, old -> new, new -> new, new -> old: draw, paint, lines put into #hl, changes of the DOM
#   S=<scratchpad>; BEACON_PW=1 BEACON_QUIET=1 $S/pwvenv/bin/python .claude/tests/meter/seventh.py [--only term,commit,tab,key,live,idle7,ring,caret,syn] [--sec 10] [--hook 1]
#   METER_SRC=<another copy of the sources>: the same counters «before» (what an older revision lacks reads as 0 or «нет»)
#   term    the terminal: opening, --sec seconds of it standing open, `echo 1`, `seq 200` twice: messages and bytes of the socket by command and event,
#           git of the server and of the shell (a counting `git` first in PATH), changes of the DOM in the panel, the page's functions, layouts*
#   commit  the commit window: opening, closing, Alt+K twice at once, opening-Esc-opening at once: git processes of the server by arguments, commands of the page;
#           --hook N: with a pre-commit hook of N seconds
#   tab     a change of tab between files of 304 / 99 / 3000 lines: draw, gutPut, sideFit and who asked for it (the observers of scene/sidenoise.js by
#           place; the sizes that changed, by element: the ResizeObserver of the side menu is put again with the same work and a count)
#   key     a character, Enter, Backspace in files of 304 and 3000 lines: lines put into #hl, records in #nums, measureText and sizes read by file:line
#   live    Live on / off / on in another file / a character with Live on / --sec seconds with Live on; the function tree hidden and shown (Alt+E)
# The five idle states, the git screen and the general scenarios are those of scenarios.py; this file adds what it does not count.
import json, os, sys, tempfile, time
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, os.path.dirname(HERE))
def arg(name, d=None): return sys.argv[sys.argv.index(name) + 1] if name in sys.argv else d
ONLY = arg('--only', ''); SEC = float(arg('--sec', 10)); HOOK = float(arg('--hook', 0))
import beacon_test; beacon_test.HL_OFF = False                                # the owner's default: «подсветка» is on (the tree of functions is closed at start, Alt+E opens it)
from beacon_test import *

# ---- counting git (as in scenarios.py): arguments and the parent, the server or the shell of the terminal ----
BIN = os.path.join(TMP, 'shim'); os.makedirs(BIN); LOG = os.path.join(BIN, 'log'); open(LOG, 'w').close()
REAL = shutil.which('git'); open(os.path.join(BIN, 'git'), 'w').write(f"#!/bin/sh\nprintf '%s\\tgit %s\\n' \"$PPID\" \"$*\" >> '{LOG}'\nexec '{REAL}' \"$@\"\n"); os.chmod(os.path.join(BIN, 'git'), 0o755)
os.environ.update(PATH=BIN + os.pathsep + os.environ['PATH'], GIT_CONFIG_GLOBAL='/dev/null', GIT_CONFIG_NOSYSTEM='1',
                  GIT_AUTHOR_NAME='t', GIT_AUTHOR_EMAIL='t@t', GIT_COMMITTER_NAME='t', GIT_COMMITTER_EMAIL='t@t')
def runs(): return [re.sub(r' -C \S+', '', l).split('\t', 1) for l in open(LOG).read().splitlines() if '\t' in l]
def short(args): return ' | '.join(sorted(f'{a[:70]} ×{args.count(a)}' if args.count(a) > 1 else a[:70] for a in set(args))) or ''
def top(d, k=14): return ' '.join(f'{a}×{round(b, 1) if isinstance(b, float) else b}' for a, b in sorted(d.items(), key=lambda x: -x[1])[:k]) or '—'
def js(n): return ''.join(f'function f{i}(a, b) {{\n  if (a > {i}) {{\n    const s = "x{i}" + b;\n    return s;\n  }}\n  return "";\n}}\n\n' for i in range(n))

SRC = os.environ.get('METER_SRC') or REPO
PROBE = open(os.path.join(HERE, 'probe.js'), encoding='utf-8').read()
def src(n): return ''.join(f'export function f{i}(a: number, b: string) {{\n  if (a > {i}) {{\n    const s = "x{i}" + b;\n    return s;\n  }}\n  return "";\n}}\n\n' for i in range(n))
def lines(n): return ''.join(f'const v{i} = {i};\n' for i in range(1, n + 1))
# counters of the page beside probe.js: canvas calls by canvas, sizes read by the place that asked, records in #nums, writes of the style of <html>, lines put into #hl
CNT = r"""() => { const X = window.__x = { cv: {}, rect: {}, size: {}, mt: {}, ro: {}, cmp: 0, o: [] }, bump = (o, k) => { o[k] = (o[k] || 0) + 1; }, el = id => document.getElementById(id);
  const site = () => { const s = (new Error().stack || '').split('\n'); for (let i = 3; i < s.length; i++) { const m = /((?:js|live)\/[\w\/.-]+\.js)[^\s:)]*:(\d+):\d+/.exec(s[i]); if (m) return m[1].replace(/^js\//, '') + ':' + (m[2] - (/https?:/.test(s[i]) ? 0 : 1)); } return '?'; };
  const P = CanvasRenderingContext2D.prototype;
  for (const n of ['drawImage', 'clearRect', 'fill', 'fillRect', 'stroke']) { const r = P[n]; P[n] = function () { bump(X.cv, (this.canvas.id || 'без id') + ' ' + n); return r.apply(this, arguments); }; }
  for (const C of [Element, Range]) { const r = C.prototype.getBoundingClientRect; C.prototype.getBoundingClientRect = function () { bump(X.rect, site()); return r.apply(this, arguments); }; }
  for (const [C, names] of [[Element, ['clientWidth', 'clientHeight']], [HTMLElement, ['offsetWidth', 'offsetHeight']]]) for (const n of names) { const d = Object.getOwnPropertyDescriptor(C.prototype, n);
    Object.defineProperty(C.prototype, n, { get() { bump(X.size, site()); return d.get.call(this); }, configurable: true }); }
  { const r = P.measureText; P.measureText = function () { bump(X.mt, site()); return r.apply(this, arguments); }; }
  const inc = String.prototype.includes; String.prototype.includes = function (q, ...a) { if (X.q && q === X.q) X.cmp++; return inc.call(this, q, ...a); };
  const ob = (k, e, opt, f) => { X[k] = 0; if (!e) { X[k] = null; return; } const o = new MutationObserver(rs => { X[k] += f(rs); }); o.observe(e, opt); X.o.push([k, o, f]); };
  ob('nums', el('nums'), { subtree: true, childList: true, characterData: true, attributes: true }, rs => rs.length);
  ob('gut', document.documentElement, { attributes: true, attributeFilter: ['style'] }, rs => rs.length);
  ob('rows', el('hl'), { childList: true }, rs => { let n = 0; for (const r of rs) for (const c of r.addedNodes) if (c.nodeType === 1) n++; return n; });
  window.__xt = () => { for (const [k, o, f] of X.o) X[k] += f(o.takeRecords()); const r = { cv: X.cv, rect: X.rect, size: X.size, mt: X.mt, ro: X.ro, cmp: X.cmp, nums: X.nums, gut: X.gut, rows: X.rows };
    X.cv = {}; X.rect = {}; X.size = {}; X.mt = {}; X.ro = {}; X.cmp = 0; for (const [k] of X.o) X[k] = 0; return r; };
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
        open_file(pg, first); pg.evaluate(CNT); self.settle(); self.g0 = len(runs())
    def take(self):
        r = self.pg.evaluate("() => ({ m: __m.take(), x: __xt() })"); m = r['m']; x = r['x']
        x.update(timer=m['timer'], raf=m['raf'], mut=m['mut'], obs=m['obs'], fn=m['fn'], fnT=m['fnT'], out=m['wsOut'], outB=m['wsOutB'], inn=m['wsIn'], inB=m['wsInB'], frames=sum(v for k, v in m['raf'].items() if k.startswith('scene/stage'))); return x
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
    def git(self):
        """git started since the last call: by the server, by anyone else (the shell of the terminal)"""
        g = runs()[self.g0:]; self.g0 += len(g); me = str(self.srv.p.pid); return [a for p, a in g if p == me], [a for p, a in g if p != me]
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
    def line(x, *fns, pre=()):
        """what every section shows: the socket, the named functions, the functions by prefix"""
        t = f'сообщений → {sum(x["out"].values())} {x["out"]} {x["outB"]} Б; ← {sum(x["inn"].values())} {x["inn"]} {x["inB"]} Б'
        if fns: t += ' · ' + fn(x, *fns)
        if pre: t += ' · функции: ' + top({k: v for k, v in x['fn'].items() if k.startswith(tuple(pre))}, 18)
        return t
    def rest(x): return f'таймеры {top(x["timer"], 8)} · кадры не сцены {top({k: v for k, v in x["raf"].items() if not k.startswith("scene/")}, 6)} · наблюдатели {top(x["obs"], 6)} · DOM {top(x["mut"], 8)} (всего {sum(x["mut"].values())})'

    # ---------------- the terminal ----------------
    def term_():
        s = Sect(br, {'a.ts': src(38), 'b.ts': 'export const b = 1;\n'}, 'a.ts'); pg = s.pg; PRE = ('tm', 'term', 'onTerm', 'draw', 'readBranch', 'heads', 'rd')
        def show(label, x, m0):
            m1 = s.metrics(); gs, gh = s.git()
            out(label, line(x, pre=PRE) + f' · git сервером {len(gs)} {short(gs)} · git оболочкой {len(gh)} · {rest(x)} · раскладок* {m1["LayoutCount"] - m0["LayoutCount"]:.0f}, пересчётов стиля* {m1["RecalcStyleCount"] - m0["RecalcStyleCount"]:.0f}')
        s.take(); s.git(); m0 = s.metrics(); pg.keyboard.press('Alt+t'); term_ready(pg); x = s.settle(1.0); show('открыть (Alt+T)', x, m0)
        out('  режим', pg.evaluate("tm.zle ? 'строка zsh (zle)' : tm.zle === false ? 'построчный' : '?'"))
        s.take(); m0 = s.metrics(); time.sleep(SEC); x = s.take(); show(f'открыт, человек ничего не делает, {SEC:g} с (кадров сцены {x["frames"]})', x, m0)
        for cmd in ('echo 1', 'seq 200', 'seq 200'):
            s.take(); m0 = s.metrics(); term_run(pg, cmd); x = s.settle(1.0); show(f'{cmd} (клавиш {len(cmd) + 1})', x, m0)
            out('  строк в журнале панели', ev(pg, "document.querySelectorAll('#tmLog .tl').length || $('tmLog').childElementCount"))
        s.take(); m0 = s.metrics(); time.sleep(SEC); x = s.take(); show(f'после вывода, человек ничего не делает, {SEC:g} с', x, m0)
        s.close()
    section('term', term_)

    # ---------------- the commit window ----------------
    def commit_():
        files = {'a.ts': src(38), 'big.ts': src(375), 'b.ts': 'export const b = 1;\n', 'README.md': '# demo\n\ntext\n'}; files.update({f'src/m{i}.ts': src(6) for i in range(8)})
        s = Sect(br, files, 'a.ts'); pg = s.pg; open(os.path.join(s.proj, 'b.ts'), 'a').write('export const c = 2;\n'); time.sleep(2); s.settle()
        if HOOK: h = os.path.join(s.proj, '.git', 'hooks', 'pre-commit'); os.makedirs(os.path.dirname(h), exist_ok=True); open(h, 'w').write(f'#!/bin/sh\nsleep {HOOK:g}\n'); os.chmod(h, 0o755); time.sleep(1); s.settle()
        def show(label, x):
            gs, gh = s.git(); out(label, line(x, 'cmOpen', 'cmPrep', 'cmPeek', 'cmClose', 'draw') + f' · git сервером {len(gs)}: {short(gs)}')
        def opened(): wait(pg, "!$('cm').hidden", 'the commit window', 5)
        st = lambda: ev(pg, "({hidden: $('cm').hidden, cls: $('cm').className, note: $('cmNote').textContent, files: $('cmFiles').querySelectorAll('input').length})")
        for i in (1, 2):
            s.take(); s.git(); pg.click('#cmBtn'); opened(); x = s.settle(); show(f'открыть ({i}-й раз)', x); out('  окно', st())
            pg.keyboard.press('Escape'); x = s.settle(); show('закрыть (Esc)', x)
        pg.focus('#ta'); s.take(); s.git(); pg.keyboard.press('Alt+k'); pg.keyboard.press('Alt+k'); opened(); x = s.settle(); show('Alt+K дважды подряд', x); out('  окно', st())
        pg.keyboard.press('Escape'); x = s.settle(); show('закрыть (Esc)', x)
        s.take(); s.git(); pg.keyboard.press('Alt+k'); opened(); pg.keyboard.press('Escape'); pg.keyboard.press('Alt+k'); opened(); x = s.settle(); show('открыть, Esc и сразу открыть (без пауз)', x); out('  окно', st())
        pg.keyboard.press('Escape'); x = s.settle(); show('закрыть (Esc)', x)
        s.close()
    section('commit', commit_)

    # ---------------- a change of tab ----------------
    def cost(s, label, act, n, *fns):
        pg = s.pg; s.take(); m0 = s.metrics()
        for _ in range(n): act(); s.calm()
        s.frames(3); x = s.take(); m1 = s.metrics(); g = lambda k: f'{(x[k] or 0) / n:.1f}'
        out(label, f'на {n} действий: {fn(x, "draw", "paint", "numsPut", "gutPut", "sideFitSoon", "sideFit")} · на действие: записей в #nums {g("nums")} · записей --gut {g("gut")} · строк вставлено в #hl {g("rows")}'
            + f' · measureText {sum(x["mt"].values())} {pick(x["mt"]) or ""} · чтений размеров: getBoundingClientRect {top(x["rect"], 6)}; client*/offset* {top(x["size"], 6)}'
            + f' · наблюдатели {top(x["obs"], 6)} · что сменило размер (ResizeObserver бокового меню) {x["ro"] or 0} · раскладок* {(m1["LayoutCount"] - m0["LayoutCount"]) / n:.1f}, пересчётов стиля* {(m1["RecalcStyleCount"] - m0["RecalcStyleCount"]) / n:.1f}')
        return x
    def tab_():
        s = Sect(br, {'a.ts': src(38), 'n99.ts': lines(99), 'big.ts': src(375)}, 'a.ts'); pg = s.pg
        open_file(pg, 'n99.ts'); s.settle(); open_file(pg, 'big.ts'); s.settle()
        # the ResizeObserver of the side menu again, doing the same and saying whose size changed
        had = pg.evaluate("""() => { if (typeof sideRO === 'undefined' || !sideRO) return false; sideRO.disconnect();
          sideRO = new ResizeObserver(es => { for (const e of es) { const t = e.target, k = t.id ? '#' + t.id : 'строка меню'; __x.ro[k] = (__x.ro[k] || 0) + 1; } sideFitSoon(); });
          sideRO.observe(document.getElementById('ed')); sideFitSoon(); return true; }"""); s.calm(); s.frames(4); s.take(); out('ResizeObserver бокового меню (sideRO)', 'есть' if had else 'нет в этой сборке')
        def sw(a, b):
            def act(): k = sw.k = 1 - getattr(sw, 'k', 1); pg.keyboard.press('Alt+' + str((a, b)[k]))
            return act
        seen = []
        for k in (1, 2, 3): key(pg, f'Alt+{k}', .4); seen.append(f'{ev(pg, "cur.path")} {ev(pg, "nLines")} строк, полоса {ev(pg, "GUT")} px')
        out('вкладки Alt+1..3', seen)
        key(pg, 'Alt+1', .4); s.calm(); cost(s, 'смена вкладки 304 ↔ 99 строк (цифр столько же)', sw(2, 1), 6)
        key(pg, 'Alt+2', .4); s.calm(); cost(s, 'смена вкладки 99 ↔ 3000 строк (3 и 4 цифры)', sw(3, 2), 6)
        sw.k = 1; s.take(); pg.keyboard.press('Alt+3'); r = pg.evaluate("""async () => { const o = []; for (let i = 0; i < 8; i++) { await new Promise(requestAnimationFrame); const m = __m.take(), x = __xt();
          o.push((m.fn.draw || 0) + ' draw, ' + (m.fn.gutPut || 0) + ' gutPut, ' + (m.fn.sideFit || 0) + ' sideFit, размер сменили ' + JSON.stringify(x.ro)); } return o; }""")
        out('одна смена 99 → 3000 по кадрам', r)
        s.close()
    section('tab', tab_)

    # ---------------- a key in the editor ----------------
    def key_():
        s = Sect(br, {'a.ts': src(38), 'big.ts': src(375)}, 'a.ts'); pg = s.pg; K = lambda k: (lambda: pg.keyboard.press(k))
        out('шрифт номеров / кода', ev(pg, "[$('nums') ? getComputedStyle($('nums')).fontFamily : 'нет', getComputedStyle($('hl')).fontFamily]"))
        s.put(150, 6); K('x')(); s.calm()
        cost(s, '304 строки · знак', K('x'), 10); cost(s, '304 строки · Backspace', K('Backspace'), 5); cost(s, '304 строки · Enter', K('Enter'), 5); cost(s, '304 строки · стрелка вниз', K('ArrowDown'), 5)
        open_file(pg, 'big.ts'); s.settle(); s.put(1500, 6); K('x')(); s.calm()
        cost(s, '3000 строк · знак', K('x'), 10); cost(s, '3000 строк · Enter', K('Enter'), 5)
        s.close()
    section('key', key_)

    # ---------------- Live and the panel on the right ----------------
    def live_():
        s = Sect(br, {'a.js': 'const a = 1 + 2;\na //?\n' + js(20), 'b.js': 'const b = 5 * 2;\nb //?\n' + js(20)}, 'a.js'); pg = s.pg
        PRE = ('live', 'runLive', 'paintLive', 'onLive', 'rp', 'draw', 'paint')
        ran = lambda: wait(pg, "cur && cur.lv && cur.lv.on && !cur.lv.busy && cur.lv.items && cur.lv.items.size > 0", 'Live', 15)
        def show(label, x): out(label, line(x, pre=PRE) + f' · чтений размеров из rail-panel.js: {pick(x["rect"], "rail-panel") or 0} {pick(x["size"], "rail-panel") or 0} · холсты панели {pick(x["cv"], "rcDim", "rcLit", "rcLive") or 0}')
        for i in (1, 2):
            pg.focus('#ta'); s.calm(); s.take(); pg.keyboard.press('Alt+l'); ran(); x = s.settle(1.0); show(f'Live включить ({i}-й раз)', x)
            s.take(); pg.keyboard.press('Alt+l'); x = s.settle(1.0); show('Live выключить', x)
        pg.keyboard.press('Alt+l'); ran(); s.settle(1.0); s.put(2, 0); s.take(); pg.keyboard.press(' '); s.calm(); ran(); x = s.settle(1.0); show('знак при включённом Live', x)
        s.take(); time.sleep(SEC); x = s.take(); show(f'Live включён, человек ничего не делает, {SEC:g} с', x); out('  ' + rest(x), '')
        open_file(pg, 'b.js'); s.settle(1.0); pg.focus('#ta'); s.take(); pg.keyboard.press('Alt+l'); ran(); x = s.settle(1.0); show('Live включить в другом файле (в первом был включён)', x)
        s.take(); pg.keyboard.press('Alt+1'); x = s.settle(1.0); show('вернуться на первую вкладку', x)
        s.take(); pg.keyboard.press('Alt+2'); x = s.settle(1.0); show('на вкладку с Live', x)
        s.take(); pg.keyboard.press('Alt+l'); x = s.settle(1.0); show('Live выключить', x)
        s.take(); pg.keyboard.press('Alt+e'); x = s.settle(1.0); show('дерево функций показать (Alt+E)', x)
        s.take(); pg.keyboard.press('Alt+e'); x = s.settle(1.0); show('дерево функций спрятать (Alt+E)', x)
        s.close()
    section('live', live_)

    # ---------------- the seventh review: idle by theme with the radar on ----------------
    def idle7_():
        s = Sect(br, {'a.ts': src(38), 'b.ts': 'export const b = 1;\n'}, 'a.ts'); pg = s.pg
        open(os.path.join(s.proj, 'b.ts'), 'a').write('export const c = 2;\n'); open(os.path.join(s.proj, 'new.ts'), 'w').write('export const n = 1;\n')
        pg.evaluate("() => window.dispatchEvent(new Event('focus'))"); time.sleep(2.5); s.settle()
        lay = {'n': None, 'paint': 0}
        try:
            s.cdp.on('LayerTree.layerTreeDidChange', lambda p: lay.__setitem__('n', len(p.get('layers') or [])) if p.get('layers') is not None else None)
            s.cdp.on('LayerTree.layerPainted', lambda p: lay.__setitem__('paint', lay['paint'] + 1)); s.cdp.send('LayerTree.enable')
        except Exception as e: out('LayerTree', str(e)[:120])
        for name in (None, 'лёд', 'гроза'):
            if name: pg.evaluate("n => setTheme(THEMES.findIndex(t => t[0] === n))", name)
            pg.wait_for_timeout(1500); s.take(); lay['paint'] = 0; m0 = s.metrics(); pg.wait_for_timeout(int(SEC * 1000)); x = s.take(); m1 = s.metrics()
            st = pg.evaluate("""() => { const r = document.getElementById('ring'), h = document.querySelector('.hero'), an = document.getAnimations();
              return { тема: THEMES[themeI][0], радар: h.classList.contains('rd-on'), файлов: rd.chg.length, фильтр: getComputedStyle(r).filter, rds: h.style.getPropertyValue('--rds'),
                анимаций: an.length, 'из них в #ring': an.filter(a => a.effect && a.effect.target && r.contains(a.effect.target)).length, 'will-change #ring': getComputedStyle(r).willChange }; }""")
            notscene = {k: v for k, v in x['fn'].items() if k.startswith(('rd', 'draw', 'paint', 'setTheme', 'sideFit', 'numsPut', 'gutPut'))}
            out(f'простой {SEC:g} с', f'{st} · сообщений → {sum(x["out"].values())} ← {sum(x["inn"].values())} · кадров сцены {x["frames"]} · кадры {top(x["raf"], 6)} · {rest(x)} · функции радара и редактора {notscene or 0}'
                + f' · холсты {top(x["cv"], 6)} · раскладок* {m1["LayoutCount"] - m0["LayoutCount"]:.0f}, пересчётов стиля* {m1["RecalcStyleCount"] - m0["RecalcStyleCount"]:.0f} · слоёв {lay["n"]}, перерисовок слоёв {lay["paint"]}')
        s.close()
    section('idle7', idle7_)

    # ---------------- the ring after an output of the terminal: who writes into #ring while nobody does anything (Р80) ----------------
    def ring_():
        s = Sect(br, {'a.ts': src(38), 'b.ts': 'export const b = 1;\n'}, 'a.ts'); pg = s.pg
        open(os.path.join(s.proj, 'b.ts'), 'a').write('export const c = 2;\n'); pg.evaluate("() => window.dispatchEvent(new Event('focus'))"); time.sleep(2.5); s.settle()
        pg.evaluate("n => setTheme(THEMES.findIndex(t => t[0] === n))", 'гроза'); pg.wait_for_timeout(1500)
        pg.evaluate(r"""() => { const R = window.__ring = { t0: 0, log: [], spin: 0, other: {}, calls: 0 }, box = document.getElementById('ring');
          const sort = rs => { for (const r of rs) { const e = r.target, n = e.nodeType === 1 ? e : e.parentElement, k = [...r.addedNodes, ...r.removedNodes, n].filter(Boolean);
            if (k.some(q => q.nodeType === 1 && (q.classList.contains('rn-spin') || (q === n && r.attributeName === 'class' && n.localName === 'tspan'))) || !n) R.spin++;
            else { const w = (e.id || (e.className && e.className.baseVal === undefined && '.' + e.className) || e.localName || e.nodeName) + ' ' + (r.attributeName || r.type); R.other[w] = (R.other[w] || 0) + 1; R.last = +((performance.now() - R.t0) / 1000).toFixed(1); } } };
          const o = new MutationObserver(sort); o.observe(box, { subtree: true, childList: true, attributes: true, characterData: true }); R.flush = () => sort(o.takeRecords());
          const f = window.ringName; window.ringName = function () { R.flush(); R.calls++; const a = rnKey.split('|'), by = (new Error().stack || '').split('\n').slice(2, 4).map(l => l.trim().replace(/https?:\/\/[^/]*\//, '')).join(' < ');
            f(); const n = o.takeRecords().length, b = rnKey.split('|'); if (n) R.log.push({ t: +((performance.now() - R.t0) / 1000).toFixed(1), n, by, was: a.filter((v, i) => v !== b[i]).join(), now: b.filter((v, i) => v !== a[i]).join() }); };
          window.__ringTake = () => { R.flush(); const r = { log: R.log, spin: R.spin, other: R.other, last: R.last, calls: R.calls }; R.log = []; R.spin = 0; R.other = {}; R.last = 0; R.calls = 0; R.t0 = performance.now(); return r; }; }""")
        def show(label):
            pg.evaluate("() => { __ringTake(); }"); pg.wait_for_timeout(int(SEC * 1000)); r = pg.evaluate("() => __ringTake()")
            out(f'{label}, {SEC:g} с', f'записей места {sum(l["n"] for l in r["log"])} за {len(r["log"])} раз · вращение буквы {r["spin"]} · прочие {r["other"] or 0} (последняя на {r["last"] or 0} с) · вызовов ringName {r["calls"]}')
            for l in r['log']: out('  ', f'{l["t"]} с: {l["n"]} записей · {l["by"]} · было {l["was"]} · стало {l["now"]}')
        show('без терминала'); s.put(3); pg.keyboard.type('seq 400'); show('без терминала, сразу после 7 букв в редакторе (.glow: energy, scene/stage.js drawFrame)'); pg.keyboard.press('Alt+t'); term_ready(pg); s.settle(1.0); show('терминал открыт'); show('терминал открыт, ещё')
        term_run(pg, 'seq 400'); show('сразу после вывода 400 строк'); show('после вывода, второе окно'); show('после вывода, третье окно')
        term_run(pg, 'seq 400'); pg.evaluate('() => { energy = 0; }'); pg.wait_for_timeout(300); show('ещё один вывод, energy обнулена')
        s.close()
    section('ring', ring_)

    # ---------------- the seventh review: the caret and the scroll against the ruler ----------------
    def caret_():
        s = Sect(br, {'a.ts': src(38), 'big.ts': src(375)}, 'a.ts'); pg = s.pg; open_file(pg, 'big.ts'); s.settle(); s.put(1500, 6)
        box = pg.evaluate("() => { const r = edBody.getBoundingClientRect(); return [r.left + r.width / 2, r.top + r.height / 2, r.height]; }"); pg.mouse.move(box[0], box[1])
        cost(s, '3000 строк · стрелка вниз', lambda: pg.keyboard.press('ArrowDown'), 10)
        def jump(): k = jump.k = 1 - getattr(jump, 'k', 1); pg.evaluate("l => { const p = starts[l - 1] + 4; ta.setSelectionRange(p, p); reveal(); draw(); }", (200, 2800)[k])
        cost(s, '3000 строк · прыжок на далёкую строку (200 ↔ 2800)', jump, 4)
        s.put(1500, 6); cost(s, f'3000 строк · колесо на экран ({box[2]:.0f} px) вниз', lambda: pg.mouse.wheel(0, box[2]), 4)
        cost(s, '3000 строк · PageDown', lambda: pg.keyboard.press('PageDown'), 4)
        s.close()
    section('caret', caret_)

    # ---------------- the seventh review: the palette of syntax ----------------
    def syn_():
        s = Sect(br, {'a.ts': src(38), 'big.ts': src(375)}, 'a.ts'); pg = s.pg; s.put(150, 6)
        out('строк в #hl / палитра', ev(pg, "[$('hl').childElementCount, synI, SYN.length, SYN_DEEP]"))
        for label, i in (('ничего (для сравнения)', -1), ('старая → старая (0 → 1)', 1), ('старая → новая (1 → 3)', 3), ('новая → новая (3 → 6)', 6), ('новая → старая (6 → 0)', 0), ('щелчок по кнопке (0 → 1)', None), ('старая → новая (1 → 8)', 8), ('обратно (8 → 0)', 0)):
            s.take(); m0 = s.metrics()
            if i == -1: pass
            elif i is None: pg.evaluate("() => document.getElementById('synBtn').click()")
            else: pg.evaluate("i => setSyn(i)", i)
            s.calm(); s.frames(3); x = s.take(); m1 = s.metrics()
            out(label, f'{fn(x, "setSyn", "draw", "paint", "hlPut", "relayout", "numsPut", "sideFitSoon", "sideFit")} · getBoundingClientRect {top(x["rect"], 4)} · строк вставлено в #hl {x["rows"]} · записей в #nums {x["nums"]} · сообщений → {sum(x["out"].values())} {x["out"]} · DOM {top(x["mut"], 6)} · функции не сцены {top({k: v for k, v in x["fn"].items() if k.startswith(("rn", "ringName", "pref", "lsSet", "rd", "kick", "relayout"))}, 10)} · раскладок* {m1["LayoutCount"] - m0["LayoutCount"]:.0f}, пересчётов стиля* {m1["RecalcStyleCount"] - m0["RecalcStyleCount"]:.0f}')
        vp = pg.viewport_size
        for label, w in (('окно уже на 60 px', vp['width'] - 60), ('окно обратно', vp['width'])):
            s.take(); m0 = s.metrics(); pg.set_viewport_size({'width': w, 'height': vp['height']}); time.sleep(.6); s.calm(); s.frames(3); x = s.take(); m1 = s.metrics()
            out(label, f'{fn(x, "draw", "relayout", "sideFitSoon", "sideFit", "ringName", "rdPaint", "rdLayout", "gutPut")} · getBoundingClientRect {top(x["rect"], 5)} · наблюдатели {top(x["obs"], 8)} · раскладок* {m1["LayoutCount"] - m0["LayoutCount"]:.0f}')
        s.close()
    section('syn', syn_)
shutil.rmtree(TMP, ignore_errors=True)
