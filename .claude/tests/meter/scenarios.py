# What the editor really does in ordinary work: scenario -> counters. Not a pass/fail test: a table for the review after every three tasks.
#   S=<scratchpad>; BEACON_PW=1 BEACON_QUIET=1 $S/pwvenv/bin/python .claude/tests/meter/scenarios.py [--idle 20] [--only word] [--json out.json]
# Counted (the page: probe.js beside this file; the server: here):
#   git / node   processes started, through a counting `git` and `node` first in PATH (arguments and the parent: the server or the shell of the terminal)
#   sysbsd       system calls of the server process over an idle stretch (top -l 1 -stats sysbsd; no administrator rights needed)
#   layouts      LayoutCount / RecalcStyleCount / ScriptDuration of the page's main thread (Chromium's Performance.getMetrics)
# Times here are of a loaded machine and of the software GPU of the tests: the counters are the result, the milliseconds are a hint.
# "net": the counter less what an idle page does in the same time (the scene's frames, the tickers), per one action.
import json, os, subprocess, sys, time
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, os.path.dirname(HERE))
def arg(name, d=None): return sys.argv[sys.argv.index(name) + 1] if name in sys.argv else d
IDLE = float(arg('--idle', 20)); ONLY = arg('--only', ''); OUT = arg('--json')
import beacon_test; beacon_test.HL_OFF = False                                # the owner's default: «подсветка» (the tree of functions) is on
from beacon_test import *

# ---- counting git and node ----
BIN = os.path.join(TMP, 'shim'); os.makedirs(BIN); LOG = os.path.join(BIN, 'log'); open(LOG, 'w').close()
for tool in ('git', 'node'):
    real = shutil.which(tool)
    if real:
        open(os.path.join(BIN, tool), 'w').write(f"#!/bin/sh\nprintf '%s\\t{tool} %s\\n' \"$PPID\" \"$*\" >> '{LOG}'\nexec '{real}' \"$@\"\n"); os.chmod(os.path.join(BIN, tool), 0o755)
os.environ.update(PATH=BIN + os.pathsep + os.environ['PATH'], GIT_CONFIG_GLOBAL='/dev/null', GIT_CONFIG_NOSYSTEM='1',
                  GIT_AUTHOR_NAME='t', GIT_AUTHOR_EMAIL='t@t', GIT_COMMITTER_NAME='t', GIT_COMMITTER_EMAIL='t@t')
def runs(): return [re.sub(r' -C \S+', '', l).split('\t', 1) for l in open(LOG).read().splitlines() if '\t' in l]

def src(n): return ''.join(f'export function f{i}(a: number, b: string) {{\n  if (a > {i}) {{\n    const s = "x{i}" + b;\n    return s;\n  }}\n  return "";\n}}\n\n' for i in range(n))
FILES = {'a.ts': src(38), 'big.ts': src(375), 'b.ts': 'export const b = 1;\n', 'README.md': '# demo\n\ntext\n'}
FILES.update({f'src/m{i}.ts': src(6) for i in range(8)})
PROBE = open(os.path.join(HERE, 'probe.js'), encoding='utf-8').read()
KEYS = ('wsOut', 'wsIn', 'timer', 'raf', 'ev', 'fn', 'mut', 'obs', 'fetch')

binary = build(); proj = project(FILES, git=True); srv = start(binary, proj, cwd=REPO)
open(os.path.join(proj, 'b.ts'), 'a').write('export const c = 2;\n')         # one file differs from the commit: the radar and the branch mark have something to show
results = []; rates = {}; G0 = len(runs())                                   # before this: git of `go build` and of the project's making

def sysbsd(pid):
    try: return int(subprocess.run(['top', '-l', '1', '-pid', str(pid), '-stats', 'pid,sysbsd'], capture_output=True, text=True, timeout=20).stdout.split()[-1])
    except Exception: return None
def take(pg):
    tot = {k: {} for k in KEYS}; tot['wsOutB'] = tot['wsInB'] = 0
    for f in pg.frames:
        try: c = f.evaluate("window.__m ? __m.take() : null")
        except Exception: c = None
        if not c: continue
        for k in KEYS:
            for name, n in c[k].items(): tot[k][name] = tot[k].get(name, 0) + n
        tot['wsOutB'] += c['wsOutB']; tot['wsInB'] += c['wsInB']
    return tot
def metrics(cdp): return {m['name']: m['value'] for m in cdp.send('Performance.getMetrics')['metrics']}
BASES = ('простой: файл открыт', 'простой: открыт терминал')
def want(*names): return not ONLY or any(ONLY in n for n in names)           # is one of these scenarios asked for
def measure(pg, cdp, name, act, settle=0, n=1, base=None, sys_=False, fresh=False, keep=False):
    """act() and then `settle` seconds; n: how many actions act() makes; base: the name of the idle scenario whose rates are taken off; fresh: the counters run since the page's start;
    keep: later scenarios stand on what act() leaves (an open file, an open panel), so with --only it is still done, only not measured."""
    if not want(name):
        if keep: act(); time.sleep(min(settle, 1))
        if name in BASES:        # an idle scenario that others are counted against: a short one, not shown
            take(pg); m0 = metrics(cdp); t0 = time.time(); time.sleep(5); sec = time.time() - t0; c = take(pg); m1 = metrics(cdp)
            rates[name] = {k: {x: v / sec for x, v in c[k].items()} for k in KEYS}; rates[name]['layout'] = (m1['LayoutCount'] - m0['LayoutCount']) / sec; rates[name]['style'] = (m1['RecalcStyleCount'] - m0['RecalcStyleCount']) / sec
        return None
    try:
        if not fresh: take(pg)
        g0 = G0 if fresh else len(runs()); m0 = {} if fresh else metrics(cdp); s0 = sysbsd(srv.p.pid) if sys_ else None; t0 = time.time()
        act(); time.sleep(settle); sec = time.time() - t0
        c = take(pg); m1 = metrics(cdp); s1 = sysbsd(srv.p.pid) if sys_ else None
    except Exception as e:
        print(f'!! {name}: {str(e)[:200]}'); return None
    g = runs()[g0:]; me = str(srv.p.pid)
    r = dict(name=name, n=n, sec=round(sec, 2), c=c, git=[a for p, a in g if p == me and a.startswith('git')], gitsh=[a for p, a in g if p != me and a.startswith('git')], node=[a for p, a in g if a.startswith('node')],
             layout=int(m1['LayoutCount'] - m0.get('LayoutCount', 0)), style=int(m1['RecalcStyleCount'] - m0.get('RecalcStyleCount', 0)), script=round((m1['ScriptDuration'] - m0.get('ScriptDuration', 0)) * 1000),
             task=round((m1['TaskDuration'] - m0.get('TaskDuration', 0)) * 1000), sysbsd=None if s0 is None or s1 is None else s1 - s0, base=base)
    if base is None: rates[name] = {k: {x: v / sec for x, v in c[k].items()} for k in KEYS}; rates[name]['layout'] = r['layout'] / sec; rates[name]['style'] = r['style'] / sec
    results.append(r); show(r); return r
def top(d, k=8): return ' '.join(f'{a}×{round(b, 1) if isinstance(b, float) else b}' for a, b in sorted(d.items(), key=lambda x: -x[1])[:k]) or '—'
def net(r, k):
    """per one action, less the idle page's own work in the same time; only what is left"""
    b = rates.get(r['base'], {}).get(k, {}); o = {}
    for x, v in r['c'][k].items():
        v = (v - b.get(x, 0) * r['sec']) / r['n']
        if v >= .34 and (b.get(x, 0) < 3 or v >= 3): o[x] = round(v, 1)
    return o
def short(args): return ' | '.join(sorted(f'{a[:70]} ×{args.count(a)}' if args.count(a) > 1 else a[:70] for a in set(args))) or ''
def show(r):
    c = r['c']; tot = lambda k: sum(c[k].values()); per = r['base'] is not None
    print(f"\n== {r['name']}  (действий {r['n']}, {r['sec']} с)")
    print(f"   git сервером: {len(r['git'])}  {short(r['git'])}" + (f"\n   git оболочкой терминала: {len(r['gitsh'])}  {short(r['gitsh'])}" if r['gitsh'] else '') + (f"\n   node: {len(r['node'])}  {short(r['node'])}" if r['node'] else ''))
    print(f"   сокет →: {tot('wsOut')} ({c['wsOutB']} б)  {top(c['wsOut'])}\n   сокет ←: {tot('wsIn')} ({c['wsInB']} б)  {top(c['wsIn'])}")
    print(f"   draw(): {c['fn'].get('draw', 0)}   раскладок: {r['layout']}   пересчётов стиля: {r['style']}   скрипт: {r['script']} мс*   задачи потока: {r['task']} мс*" + (f"   системных вызовов сервера: {r['sysbsd']}" if r['sysbsd'] is not None else ''))
    if per:
        for k, t in (('fn', 'функции'), ('timer', 'таймеры'), ('raf', 'кадры'), ('ev', 'слушатели'), ('obs', 'наблюдатели'), ('mut', 'DOM')): print(f"   на действие сверх простоя · {t}: {top(net(r, k), 16)}")
    else:
        print(f"   таймеры: {tot('timer')}  {top(c['timer'], 12)}\n   кадры rAF: {tot('raf')}  {top(c['raf'], 10)}\n   слушатели: {tot('ev')}  {top(c['ev'], 8)}\n   наблюдатели: {tot('obs')}  {top(c['obs'], 6)}")
        print(f"   изменений DOM: {tot('mut')}  {top(c['mut'], 12)}\n   функции: {tot('fn')}  {top(c['fn'], 24)}" + (f"\n   fetch: {top(c['fetch'])}" if c['fetch'] else ''))
    sys.stdout.flush()

with browser() as br:
    pg = page(br, srv.url, init=PROBE); cdp = pg.context.new_cdp_session(pg); cdp.send('Performance.enable')
    M = lambda name, act=lambda: None, settle=0, n=1, base='простой: файл открыт', **k: measure(pg, cdp, name, act, settle, n, base, **k)
    def caret(line): pg.evaluate("l => { ta.focus(); const p = starts[l - 1] + 4; ta.setSelectionRange(p, p); reveal(); draw(); }", line); time.sleep(.6)
    def each(k, n, pause): return lambda: [(pg.keyboard.press(k), time.sleep(pause)) for _ in range(n)]
    def hidden(on):
        pg.evaluate("on => { if (on) { Object.defineProperty(document, 'hidden', { get: () => true, configurable: true }); Object.defineProperty(document, 'visibilityState', { get: () => 'hidden', configurable: true }); } else { delete document.hidden; delete document.visibilityState; } document.dispatchEvent(new Event('visibilitychange')); }", on)
    def w_event(name): pg.evaluate("n => window.dispatchEvent(new Event(n))", name)

    # (и) the project and the first file: the counters run since the page's start; the page's functions are not wrapped yet
    M('открытие проекта и первого файла', lambda: (ready(pg), time.sleep(1.5), open_file(pg, 'a.ts')), 2, base=None, fresh=True, keep=True)
    wrapped = pg.evaluate("__m.wrapAll()")
    if want('открытие проекта и первого файла'): print('   обёрнуто функций страницы:', wrapped, '  слушателей добавлено:', sum(pg.evaluate("__m.listeners").values()))
    caret(150); time.sleep(3)

    # (а) idle
    M('простой: файл открыт', settle=IDLE, base=None, sys_=True)
    hidden(True); time.sleep(1); M('простой: вкладка скрыта (подмена document.hidden; кадры браузер сам не даёт)', settle=IDLE, base=None, sys_=True); hidden(False); time.sleep(1)

    # (б) one character
    M('знак, 300 строк, по одному с паузой 1 с', each('x', 10, 1), n=10)
    M('знаки подряд, 300 строк, 30 знаков через 80 мс', lambda: pg.keyboard.type('abcdefghij' * 3, delay=80), 1, n=30)
    # (в)
    M('Enter', each('Enter', 10, .6), n=10); M('Backspace', each('Backspace', 10, .6), n=10)
    M('стрелка вниз', each('ArrowDown', 10, .5), n=10); M('стрелка вправо', each('ArrowRight', 10, .5), n=10)
    box = pg.evaluate("() => { const r = edBody.getBoundingClientRect(); return [r.left + r.width / 2, r.top + r.height / 2]; }"); pg.mouse.move(*box); time.sleep(.5)
    M('колесо (10 щелчков по 100 px)', lambda: [(pg.mouse.wheel(0, 100), time.sleep(.3)) for _ in range(10)], .5, n=10)
    M('мышь над кодом (40 движений)', lambda: [(pg.mouse.move(box[0] - 200 + i * 9, box[1] - 100 + i * 5), time.sleep(.05)) for i in range(40)], .5, n=40)
    # (г)
    caret(150); pg.keyboard.press('y'); time.sleep(1.2)
    M('сохранение Cmd+S', lambda: pg.keyboard.press('Meta+s'), 2.5)
    # (б) the big file, (д) tabs
    M('открыть второй файл (3000 строк)', lambda: open_file(pg, 'big.ts'), 2, keep=True)
    caret(1500); time.sleep(1)
    M('знак, 3000 строк, по одному с паузой 1 с', each('x', 10, 1), n=10)
    M('знаки подряд, 3000 строк, 30 знаков через 80 мс', lambda: pg.keyboard.type('abcdefghij' * 3, delay=80), 1, n=30)
    M('смена вкладки (Alt+1 / Alt+2)', lambda: [(pg.keyboard.press('Alt+1' if i % 2 == 0 else 'Alt+2'), time.sleep(.8)) for i in range(6)], .5, n=6)
    # (е)
    M('фокус окна: ушёл на 4,5 с и вернулся (2 вкладки файлов)', lambda: [(w_event('blur'), time.sleep(4.5), w_event('focus'), time.sleep(1.5)) for _ in range(3)], n=3)
    # (з)
    pg.focus('#ta')
    M('палитра Cmd+P: открыть и закрыть', lambda: [(pg.keyboard.press('Meta+p'), time.sleep(.8), pg.keyboard.press('Escape'), time.sleep(.6)) for _ in range(3)], n=3)
    M('осьминог Cmd+B: открыть и закрыть', lambda: [(pg.keyboard.press('Meta+b'), time.sleep(1.5), pg.keyboard.press('Meta+b'), time.sleep(.8)) for _ in range(3)], n=3)
    pg.focus('#ta')
    M('дерево функций Alt+E: показать и спрятать', lambda: [(pg.keyboard.press('Alt+e'), time.sleep(.8), pg.keyboard.press('Alt+e'), time.sleep(.6)) for _ in range(3)], n=3)
    def commit_open(): pg.click('#cmBtn'); wait(pg, "!$('cm').hidden", 'the commit window', 5); time.sleep(1.5)
    M('окно коммита: открыть и закрыть', lambda: (commit_open(), pg.keyboard.press('Escape'), time.sleep(1)))
    CI = 'простой: открыто окно коммита'
    if want(CI): commit_open(); M(CI, settle=IDLE, base=None, sys_=True); pg.keyboard.press('Escape'); time.sleep(1)
    GO, GI = 'экран git Alt+G: открыть', 'простой: открыт экран git'
    if want(GO, GI):
        pg.focus('#ta'); M(GO, lambda: pg.keyboard.press('Alt+g'), 3, keep=True)
        M(GI, settle=IDLE, base=None, sys_=True); pg.keyboard.press('Alt+g'); time.sleep(1.5); pg.focus('#ta')
    # (ж) the terminal
    T = 'простой: открыт терминал'; CMDS = ('ls', 'echo 1', 'git status', 'seq 500'); TC = 'терминал: git commit -qam x'
    if want('терминал Alt+T: открыть', T, TC, 'терминал Alt+T: закрыть', *(f'терминал: {c}' for c in CMDS)):
        M('терминал Alt+T: открыть', lambda: (pg.keyboard.press('Alt+t'), term_ready(pg)), 2, keep=True)
        print('   режим терминала:', pg.evaluate("tm.zle ? 'строка zsh (zle)' : tm.zle === false ? 'построчный' : '?'"))
        M(T, settle=IDLE, base=None, sys_=True)
        for cmd in CMDS: M(f'терминал: {cmd}', lambda: term_run(pg, cmd), 2, base=T)
        if want(TC): open(os.path.join(proj, 'README.md'), 'a').write('more\n'); time.sleep(2.5)
        M(TC, lambda: term_run(pg, 'git commit -qam x'), 2, base=T)
        M('терминал Alt+T: закрыть', lambda: pg.keyboard.press('Alt+t'), 1.5)
    print('\nошибки страницы:', pg.errs[:5] or 'нет')

# ---- the table ----
print('\n\n| сценарий | действий | с | git сервером | сокет → | сокет ← | draw | таймеры | кадры | слушатели | DOM | раскладок | сист. вызовы |')
print('|---|---|---|---|---|---|---|---|---|---|---|---|---|')
for r in results:
    c = r['c']; t = lambda k: sum(c[k].values())
    print(f"| {r['name']} | {r['n']} | {r['sec']} | {len(r['git'])} | {t('wsOut')} | {t('wsIn')} | {c['fn'].get('draw', 0)} | {t('timer')} | {t('raf')} | {t('ev')} | {t('mut')} | {r['layout']} | {'' if r['sysbsd'] is None else r['sysbsd']} |")
if OUT: json.dump(results, open(OUT, 'w'), ensure_ascii=False, indent=1)
stop(srv); shutil.rmtree(TMP, ignore_errors=True)
