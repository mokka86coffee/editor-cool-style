# What watching the open files and the .git folder costs the idle server, and how soon a change made outside is told. A silent socket, no page:
# system calls by `top -stats sysbsd` with 0, 1 and 5 open files; then the time from the change to the event "changed" / "gone" / "repo".
#   S=<scratchpad>; BEACON_PW=1 BEACON_QUIET=1 $S/pwvenv/bin/python .claude/tests/meter/watch.py [--sec 10]
import base64, json, os, socket, struct, subprocess, sys, time
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, os.path.dirname(HERE))
SEC = float(sys.argv[sys.argv.index('--sec') + 1]) if '--sec' in sys.argv else 10
from beacon_test import *

def sysbsd(pid): return int(subprocess.run(['top', '-l', '1', '-pid', str(pid), '-stats', 'pid,sysbsd'], capture_output=True, text=True, timeout=20).stdout.split()[-1])
def rate(pid): a = sysbsd(pid); t = time.time(); time.sleep(SEC); b = sysbsd(pid); return (b - a) / (time.time() - t)
def fds(pid): return len(subprocess.run(['lsof', '-a', '-p', str(pid), '-d', '0-9999'], capture_output=True, text=True).stdout.splitlines()) - 1

class Sock:
    def __init__(self, url):
        n, v = cookie(url); host = origin(url)[7:]; h, port = host.split(':'); self.s = socket.create_connection((h, int(port))); self.id = 0; self.dir = ''; self.events = []
        self.s.sendall((f'GET /ws HTTP/1.1\r\nHost: {host}\r\nOrigin: http://{host}\r\nCookie: {n}={v}\r\nUpgrade: websocket\r\nConnection: Upgrade\r\nSec-WebSocket-Key: {base64.b64encode(os.urandom(16)).decode()}\r\nSec-WebSocket-Version: 13\r\n\r\n').encode())
        got = b''
        while b'\r\n\r\n' not in got: got += self.s.recv(1)
        if b' 101 ' not in got: raise SystemExit('no socket')
    def exact(self, n):
        b = b''
        while len(b) < n:
            x = self.s.recv(n - len(b))
            if not x: raise SystemExit('socket closed')
            b += x
        return b
    def recv(self):
        n = self.exact(2)[1]
        if n == 126: n = struct.unpack('>H', self.exact(2))[0]
        elif n == 127: n = struct.unpack('>Q', self.exact(8))[0]
        return json.loads(self.exact(n))
    def say(self, op, **m):
        self.id += 1; b = json.dumps({'id': self.id, 'op': op, 'root': self.dir, **m}).encode(); k = os.urandom(4); n = len(b)
        self.s.sendall(bytes([0x81]) + (bytes([0x80 | n]) if n < 126 else bytes([0xfe]) + struct.pack('>H', n)) + k + bytes(x ^ k[i % 4] for i, x in enumerate(b)))
        while True:
            r = self.recv()
            if r.get('id') == self.id: break
        self.dir = r.get('dir', self.dir); return r
    def wait(self, want, sec=6):   # ms until an event that suits, None when there is none
        t = time.time(); self.s.settimeout(sec)
        try:
            while True:
                if want(self.recv()): return round((time.time() - t) * 1000)
        except OSError: return None
        finally: self.s.settimeout(None)

os.environ['BEACON_TERM'] = 'line'; bad = []
def check(label, ok): print(('ok   ' if ok else 'FAIL ') + label); sys.stdout.flush(); ok or bad.append(label)
names = [f'src/{c}.ts' for c in 'abcde']; proj = project({n: 'export const x = 1;\n' for n in names}, git=True)
srv = start(build(), proj, cwd=REPO); pid = srv.p.pid; time.sleep(1); base = rate(pid); print(f'сокетов 0: {base:.1f}/с, дескрипторов {fds(pid)}')
a = Sock(srv.url); a.say('hello', sid='meter'); time.sleep(3); n = rate(pid); check(f'сокет, файлов 0: {n:.1f}/с, дескрипторов {fds(pid)}', n <= 2)
a.say('open', path=names[0]); time.sleep(1); n = rate(pid); check(f'файлов 1: {n:.1f}/с, дескрипторов {fds(pid)}', n <= 2)
for x in names[1:]: a.say('open', path=x)
time.sleep(1); n = rate(pid); five = fds(pid); check(f'файлов 5: {n:.1f}/с, дескрипторов {five}', n <= 2)
def sh(line): subprocess.run(['sh', '-c', line], cwd=proj, check=True, capture_output=True)
f = names[0]
for label, line, want in (('правка на месте', f'echo 2 >> {f}', lambda e: e.get('ev') == 'changed'), ('замена переименованием', f'echo 3 > t; mv t {f}', lambda e: e.get('ev') == 'changed'),
        ('снова на месте', f'echo 4 >> {f}', lambda e: e.get('ev') == 'changed'), ('удалён', f'rm {f}', lambda e: e.get('ev') == 'gone'), ('создан заново', f'echo 5 > {f}', lambda e: e.get('ev') == 'changed'),
        ('git checkout -b t', 'git checkout -q -b t', lambda e: e.get('ev') == 'repo' and e['branch']['branch'] == 't'), ('git add', 'git add -A', lambda e: e.get('ev') == 'repo' and '+' in e['branch']['flags']),
        ('git commit', 'git -c user.name=a -c user.email=a@b.c commit -qm x', lambda e: e.get('ev') == 'repo' and e['branch']['flags'] == '')):
    time.sleep(1.5); sh(line); ms = a.wait(want); check(f'{label}: событие через {ms} мс', ms is not None and ms < 1000)
for x in names: a.say('close', path=x)
time.sleep(1); print(f'файлы закрыты: дескрипторов {fds(pid)}'); a.s.close(); time.sleep(1); print(f'сокет закрыт: дескрипторов {fds(pid)}')
stop(srv); shutil.rmtree(TMP, ignore_errors=True)
print('ИТОГ:', 'ok' if not bad else f'не прошло {len(bad)}'); sys.exit(bool(bad))
