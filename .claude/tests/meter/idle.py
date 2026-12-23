# What the idle server's system calls are made of: one source at a time, by difference. Counters only (top -stats sysbsd), 10 s each.
#   S=<scratchpad>; BEACON_PW=1 BEACON_QUIET=1 $S/pwvenv/bin/python .claude/tests/meter/idle.py [--sec 10]
#   bare      a Go program that does nothing but one time.NewTicker(1 s): the price of a timer's tick itself, with no code of the project
#   sockets   the server with 0 / 1 / 2 silent sockets (no page): each socket has its watchLoop ticker (files.go); then 1 and 3 watched files
#   page      a hidden page (it sends nothing; shown by the names of the socket's messages): without the shell (BEACON_TERM=line),
#             with the shell never shown, with the terminal panel shown and idle
#   --deep    instead of all that: one silent socket that says the page's commands one by one (which of them leaves the server working),
#             and a hidden page measured 5, 45 and 100 s after it was hidden (does the rest fade by itself)
import base64, json, os, socket, struct, subprocess, sys, time
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, os.path.dirname(HERE))
SEC = float(sys.argv[sys.argv.index('--sec') + 1]) if '--sec' in sys.argv else 10
import beacon_test; beacon_test.HL_OFF = False
from beacon_test import *

def sysbsd(pid): return int(subprocess.run(['top', '-l', '1', '-pid', str(pid), '-stats', 'pid,sysbsd'], capture_output=True, text=True, timeout=20).stdout.split()[-1])
def over(pid, sec=SEC): a = sysbsd(pid); t = time.time(); time.sleep(sec); b = sysbsd(pid); return round((b - a) / (time.time() - t) * 10)   # per 10 s; the two `top` take their own time
def line(label, n): print(f'{label}: {n} за 10 с ({n / 10:.1f}/с)'); sys.stdout.flush()

DEEP = '--deep' in sys.argv
if not DEEP:
    d = os.path.join(TMP, 'bare'); os.makedirs(d)
    open(os.path.join(d, 'go.mod'), 'w').write('module bare\n\ngo 1.21\n')
    open(os.path.join(d, 'main.go'), 'w').write('package main\n\nimport (\n\t"os"\n\t"strconv"\n\t"time"\n)\n\nfunc main() {\n\tn, _ := strconv.Atoi(os.Args[1])\n\tfor i := 0; i < n; i++ {\n\t\tgo func() {\n\t\t\tfor range time.NewTicker(time.Second).C {\n\t\t\t}\n\t\t}()\n\t}\n\ttime.Sleep(time.Hour)\n}\n')
    subprocess.run(['go', 'build', '-o', 'bare', '.'], cwd=d, check=True)
    for n in (0, 1, 2):
        p = subprocess.Popen([os.path.join(d, 'bare'), str(n)]); time.sleep(2); line(f'голая программа Go, тикеров 1 с: {n}', over(p.pid)); p.kill(); p.wait()

# ---- silent sockets ----
def ws(url):
    n, v = cookie(url); host = origin(url)[7:]; h, port = host.split(':'); s = socket.create_connection((h, int(port)))
    s.sendall((f'GET /ws HTTP/1.1\r\nHost: {host}\r\nOrigin: http://{host}\r\nCookie: {n}={v}\r\nUpgrade: websocket\r\nConnection: Upgrade\r\nSec-WebSocket-Key: {base64.b64encode(os.urandom(16)).decode()}\r\nSec-WebSocket-Version: 13\r\n\r\n').encode())
    if b' 101 ' not in s.recv(4096): raise SystemExit('no socket')
    return s
ROOT = {}
def say(s, **m):
    if m['op'] != 'hello': m['root'] = ROOT.get('dir', '')
    else: m['sid'] = 'meter'
    b = json.dumps(m).encode(); k = os.urandom(4); n = len(b)
    s.sendall(bytes([0x81]) + (bytes([0x80 | n]) if n < 126 else bytes([0xfe]) + struct.pack('>H', n)) + k + bytes(x ^ k[i % 4] for i, x in enumerate(b))); time.sleep(.5)
    s.setblocking(False); got = b''
    try:
        while True:
            x = s.recv(65536)
            if not x: break
            got += x
    except OSError: pass
    s.setblocking(True); d = re.search(rb'"dir":("(?:[^"\\]|\\.)*")', got)
    if m['op'] == 'hello' and d: ROOT['dir'] = json.loads(d.group(1))
    if b'"ok":false' in got[:300]: print('     отказ:', got[:120])
    return got
def src(n): return ''.join(f'export function f{i}(a: number) {{\n  return a + {i};\n}}\n\n' for i in range(n))
binary = build(); proj = project({'a.ts': src(38), 'b.ts': src(5), 'c.ts': src(5)}, git=True)
if not DEEP:
    os.environ['BEACON_TERM'] = 'line'; srv = start(binary, proj, cwd=REPO); time.sleep(1)
    line('сервер, сокетов 0', over(srv.p.pid))
    a = ws(srv.url); time.sleep(1); line('сервер, молчащих сокетов 1 (тикер watchLoop, файлов под слежением 0)', over(srv.p.pid))
    b = ws(srv.url); time.sleep(1); line('сервер, молчащих сокетов 2', over(srv.p.pid)); b.close(); time.sleep(.5)
    say(a, id=1, op='hello'); say(a, id=2, op='open', path='a.ts'); time.sleep(1); line('сервер, сокет 1, файлов под слежением 1', over(srv.p.pid))
    say(a, id=3, op='open', path='b.ts'); say(a, id=4, op='open', path='c.ts'); time.sleep(1); line('сервер, сокет 1, файлов под слежением 3', over(srv.p.pid))
    a.close(); stop(srv)
else:
    os.environ['BEACON_TERM'] = 'line'; srv = start(binary, proj, cwd=REPO); time.sleep(1); a = ws(srv.url); time.sleep(1)
    line('сервер, молчащий сокет', over(srv.p.pid))
    for i, m in enumerate((dict(op='hello'), dict(op='tree'), dict(op='open', path='a.ts'), dict(op='branch'), dict(op='gitchanges'), dict(op='githead', path='a.ts'), dict(op='meets'), dict(op='tasks'), dict(op='pocket'), dict(op='termopen'), dict(op='term'))):
        r = say(a, id=i + 1, **m); time.sleep(2); line(f"  после команды {m['op']} (ответ {len(r)} б{', ошибка' if b'"ok":false' in r[:300] else ''})", over(srv.p.pid))
    a.close(); stop(srv)
# ---- a hidden page ----
PROBE = open(os.path.join(HERE, 'probe.js'), encoding='utf-8').read()
HIDE = "() => { Object.defineProperty(document, 'hidden', { get: () => true, configurable: true }); Object.defineProperty(document, 'visibilityState', { get: () => 'hidden', configurable: true }); document.dispatchEvent(new Event('visibilitychange')); }"
with browser() as br:
    for label, env, panel in () if DEEP else (('страница скрыта, оболочки нет (BEACON_TERM=line)', 'line', False), ('страница скрыта, обычный запуск, панель терминала не открывалась', None, False), ('страница скрыта, обычный запуск, панель терминала открыта, приглашение ждёт', None, True)):
        if env: os.environ['BEACON_TERM'] = env
        else: os.environ.pop('BEACON_TERM', None)
        srv = start(binary, proj, cwd=REPO); pg = page(br, srv.url, init=PROBE); ready(pg); open_file(pg, 'a.ts'); time.sleep(1)
        if panel: pg.keyboard.press('Alt+t'); term_ready(pg); time.sleep(1)
        pg.evaluate(HIDE); time.sleep(5); pg.evaluate('__m.take()'); n = over(srv.p.pid); c = pg.evaluate('__m.take()')
        kids = subprocess.run(['pgrep', '-P', str(srv.p.pid)], capture_output=True, text=True).stdout.split()
        line(label, n); print(f"     сокет → {c['wsOut'] or 'ничего'}   сокет ← {c['wsIn'] or 'ничего'}   дочерних процессов сервера: {len(kids)}")
        pg.context.close(); stop(srv)
    if DEEP:
        os.environ['BEACON_TERM'] = 'line'; srv = start(binary, proj, cwd=REPO); pg = page(br, srv.url, init=PROBE); ready(pg); open_file(pg, 'a.ts'); time.sleep(1); pg.evaluate(HIDE); t0 = time.time()
        for at in (5, 45, 100):
            time.sleep(max(0, at - (time.time() - t0))); pg.evaluate('__m.take()'); n = over(srv.p.pid); c = pg.evaluate('__m.take()'); line(f'страница скрыта {at} с назад, оболочки нет', n); print(f"     сокет → {c['wsOut'] or 'ничего'}   сокет ← {c['wsIn'] or 'ничего'}")
        pg.context.close(); time.sleep(2); line('та же страница закрыта (сокетов 0)', over(srv.p.pid)); stop(srv)
shutil.rmtree(TMP, ignore_errors=True)
