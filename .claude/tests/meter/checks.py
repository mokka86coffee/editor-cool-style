# The landed tasks and the questions of the review, by counters (see scenarios.py for the way and the caveats).
#   S=<scratchpad>; BEACON_PW=1 BEACON_QUIET=1 $S/pwvenv/bin/python .claude/tests/meter/checks.py
#   Р02   git processes for one "branch" of the page
#   Р06   draw() for a key: in a run of keys and for a single key with a pause; whether each later draw (marks 140 ms, tree 300 ms) changed the picture
#   Р07   time inside histRecord for a key at the end of a file of 300 / 3000 / 6000 lines (a hint: flat = no search from the start)
#   key   where the time of one key goes by function, the same three sizes (inclusive milliseconds, a hint)
#   (the per-character helpers of the tree's parser are left unwrapped, see probe.js: wrapped, railRun read 15 ms* on 3000 lines instead of 0,4;
#   the true comparison of two revisions of the parser is parse_ab.py)
#   idle  system calls of the server in 10 s: no page / a page and no shell (BEACON_TERM=line) / a page and the shell of the terminal
import os, subprocess, sys, time
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, os.path.dirname(HERE))
import beacon_test; beacon_test.HL_OFF = False
from beacon_test import *

BIN = os.path.join(TMP, 'shim'); os.makedirs(BIN); LOG = os.path.join(BIN, 'log'); open(LOG, 'w').close(); real = shutil.which('git')
open(os.path.join(BIN, 'git'), 'w').write(f"#!/bin/sh\nprintf '%s\\t%s\\n' \"$PPID\" \"$*\" >> '{LOG}'\nexec '{real}' \"$@\"\n"); os.chmod(os.path.join(BIN, 'git'), 0o755)
os.environ.update(PATH=BIN + os.pathsep + os.environ['PATH'], GIT_CONFIG_GLOBAL='/dev/null', GIT_CONFIG_NOSYSTEM='1')
def gits(pid): return sum(1 for l in open(LOG).read().splitlines() if l.startswith(str(pid) + '\t'))
def src(n): return ''.join(f'export function f{i}(a: number, b: string) {{\n  if (a > {i}) {{\n    const s = "x{i}" + b;\n    return s;\n  }}\n  return "";\n}}\n\n' for i in range(n))
def sysbsd(pid): return int(subprocess.run(['top', '-l', '1', '-pid', str(pid), '-stats', 'pid,sysbsd'], capture_output=True, text=True, timeout=20).stdout.split()[-1])
def kids(pid): return subprocess.run(['pgrep', '-P', str(pid)], capture_output=True, text=True).stdout.split()
PROBE = open(os.path.join(HERE, 'probe.js'), encoding='utf-8').read()
HIDE = "() => { Object.defineProperty(document, 'hidden', { get: () => true, configurable: true }); document.dispatchEvent(new Event('visibilitychange')); }"
SNAP = """() => { const real = draw; window.__dr = []; draw = function () { const snap = () => hl.innerHTML + '|' + hl.style.transform + '|' + (rlBox.hidden ? '' : rlBox.outerHTML) + '|' + (stick.hidden ? '' : stick.innerHTML) + '|' + posEl.textContent;
  const a = snap(), r = real.apply(this, arguments); __dr.push([window.event ? 'now' : 'later', a !== snap()]); return r; }; }"""
def caret(pg, line, end=False): pg.evaluate("([l, e]) => { ta.focus(); const p = e ? ta.value.length - 1 : starts[l - 1] + 4; ta.setSelectionRange(p, p); reveal(); draw(); }", [line, end]); time.sleep(.8)

binary = build(); proj = project({'a.ts': src(38), 'm.ts': src(375), 'l.ts': src(750)}, git=True)
with browser() as br:
    srv = start(binary, proj, cwd=REPO); pg = page(br, srv.url, init=PROBE); ready(pg); open_file(pg, 'a.ts'); time.sleep(1.5)
    pg.evaluate(HIDE); time.sleep(4.5); g0 = gits(srv.p.pid); pg.evaluate("async () => { for (let i = 0; i < 5; i++) await call('branch'); }"); time.sleep(.3)
    print(f'Р02  git на 5 команд branch: {gits(srv.p.pid) - g0}  (ожидается 5)'); pg.evaluate("() => { delete document.hidden; document.dispatchEvent(new Event('visibilitychange')); }")
    caret(pg, 150); pg.evaluate(SNAP)
    def draws(): d = pg.evaluate("() => __dr.splice(0)"); return {k: (sum(1 for a, c in d if a == k), sum(1 for a, c in d if a == k and c)) for k in ('now', 'later')}
    pg.keyboard.type('abcdefghij' * 3, delay=80); time.sleep(1); d = draws()
    print(f"Р06  30 знаков подряд: draw сразу {d['now'][0]} (изменили картинку {d['now'][1]}), отложенных {d['later'][0]} (изменили картинку {d['later'][1]})")
    for k in range(10): pg.keyboard.press('x'); time.sleep(1)
    d = draws(); print(f"Р06  10 знаков с паузой 1 с: draw сразу {d['now'][0]} (изменили {d['now'][1]}), отложенных {d['later'][0]} (изменили {d['later'][1]})")
    for k in range(10): pg.keyboard.press('ArrowDown'); time.sleep(.5)
    d = draws(); print(f"     10 стрелок вниз: draw сразу {d['now'][0]} (изменили {d['now'][1]}), отложенных {d['later'][0]} (изменили {d['later'][1]})")
    for k in range(10): pg.keyboard.press('Enter'); time.sleep(.7)
    d = draws(); print(f"     10 Enter с паузой 0,7 с: draw сразу {d['now'][0]} (изменили {d['now'][1]}), отложенных {d['later'][0]} (изменили {d['later'][1]})")
    for k in range(10): pg.keyboard.press('Backspace'); time.sleep(.7)
    d = draws(); print(f"     10 Backspace с паузой 0,7 с: draw сразу {d['now'][0]} (изменили {d['now'][1]}), отложенных {d['later'][0]} (изменили {d['later'][1]})")
    pg.context.close()

    pg = page(br, srv.url, init=PROBE); ready(pg)
    for name, lines in (('a.ts', 304), ('m.ts', 3000), ('l.ts', 6000)):
        open_file(pg, name); time.sleep(1.5); pg.evaluate("() => { __m.bare = ['railWord', 'railLetter', 'railIndent']; __m.wrapped || __m.wrapAll(); __m.time = true; }"); caret(pg, 1, end=True); pg.keyboard.press('z'); time.sleep(1.2); pg.evaluate("__m.take()")
        pg.keyboard.type('abcdefghij' * 3, delay=80); c = pg.evaluate("__m.take()"); t = c['fnT']
        want = ['histRecord', 'draw', 'rescan', 'widest', 'cfScan', 'cmpUpdate', 'paintTabs', 'paintTag', 'reveal', 'bmFind', 'mapQueue', 'ringName', 'fxWant']
        print(f"{lines} строк, знак в конце файла, мс на знак*: " + ' '.join(f"{k} {t.get(k, 0) / 30:.2f}" for k in want) + f"   | histRecord вызовов {c['fn'].get('histRecord', 0)}")
        time.sleep(1.2); c = pg.evaluate("__m.take()"); t = c['fnT']; print(f"     после паузы, мс за раз*: " + ' '.join(f"{k} {t.get(k, 0) / max(1, c['fn'].get(k, 1)):.2f}" for k in ('marksNow', 'railRun', 'mapData', 'cmpIndex', 'draw')))
    pg.context.close(); stop(srv)

    for label, env, with_page in (('без страницы', None, False), ('страница скрыта, BEACON_TERM=line (оболочки нет)', 'line', True), ('страница скрыта, терминал не открывался (обычный запуск)', None, True)):
        if env: os.environ['BEACON_TERM'] = env
        else: os.environ.pop('BEACON_TERM', None)
        srv = start(binary, proj, cwd=REPO)
        if with_page: pg = page(br, srv.url); ready(pg); open_file(pg, 'a.ts'); time.sleep(1); pg.evaluate(HIDE)
        time.sleep(3); a = sysbsd(srv.p.pid); time.sleep(10); b = sysbsd(srv.p.pid)
        print(f'простой сервера 10 с · {label}: системных вызовов {b - a}, дочерних процессов {len(kids(srv.p.pid))}')
        if with_page: pg.context.close()
        stop(srv)
shutil.rmtree(TMP, ignore_errors=True)
