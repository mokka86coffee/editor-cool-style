# Nothing the terminal strip started may outlive the server by accident (D06):
# whether the server is stopped (Ctrl+C, SIGTERM), its window is closed (SIGHUP)
# or it dies at once (SIGKILL), the shell of a running command must not stay
# behind, least of all spinning at full CPU. With the live shell the background
# ("sleep 300 &") goes too, as when the window of a terminal is closed; what the
# user let go of (nohup, disown) survives all of these. On the prior path
# (bash, BEACON_TERM=line) any background survives. BEACON_TERM set: only that way
# of the terminal; not set: the line of zsh itself, then the shell of step 1. The same
# holds for a Live run and what its file started (D05) and for a commit
# waiting for its message; behind it is one "beacon guard" per server.
#   python3 .claude/tests/term_orphan.py [binary] [abcdefgh]      (no binary: build this tree)
# The server is driven over its WebSocket directly; no browser is needed.
import base64, json, os, re, signal, socket, struct, subprocess, sys, time, urllib.request
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from beacon_test import *

def live():                                                                   # zsh and not BEACON_TERM=line: one live shell per socket
    return os.environ.get('BEACON_TERM') != 'line' and os.path.basename(os.environ.get('BEACON_SHELL') or os.environ.get('SHELL', '')) == 'zsh'
def zle():                                                                    # and its line is that of zsh itself
    return live() and os.environ.get('BEACON_TERM') != 'shell'
def ways():                                                                   # the ways of the terminal a scenario goes through, one after the other
    if 'BEACON_TERM' in os.environ or not live(): yield os.environ.get('BEACON_TERM', ''); return
    for m in ('zle', 'shell'): os.environ['BEACON_TERM'] = m; yield m
    del os.environ['BEACON_TERM']
def foreground(pids):                                                         # without the live shell itself, which outlives its commands
    return [p for p, v in alive(pids).items() if not re.search(r'zsh (\+Z )?-il$', v)]

class WS:
    def __init__(s, url):
        m = re.match(r'http://([\d.]+):(\d+)/', url); host, port = m.group(1), int(m.group(2))
        ck = '='.join(cookie(url))                                            # the helper spends the link's key once and shares the cookie
        s.s = socket.create_connection((host, port)); k = base64.b64encode(os.urandom(16)).decode()
        s.s.sendall((f'GET /ws HTTP/1.1\r\nHost: {host}:{port}\r\nOrigin: http://{host}:{port}\r\nUpgrade: websocket\r\nConnection: Upgrade\r\nSec-WebSocket-Key: {k}\r\nSec-WebSocket-Version: 13\r\nCookie: {ck}\r\n\r\n').encode())
        b = b''
        while b'\r\n\r\n' not in b: b += s.s.recv(1)
        assert b' 101 ' in b, b; s.id = 0; s.s.settimeout(15); s.evs = []
    def send(s, o):
        pl = json.dumps(o).encode(); mk = os.urandom(4); h = bytes([0x81])
        h += bytes([0x80 | len(pl)]) if len(pl) < 126 else bytes([0x80 | 126]) + struct.pack('>H', len(pl))
        s.s.sendall(h + mk + bytes(c ^ mk[i & 3] for i, c in enumerate(pl)))
    def rd(s, n):
        b = b''
        while len(b) < n:
            c = s.s.recv(n - len(b))
            if not c: raise EOFError
            b += c
        return b
    def recv(s):
        h = s.rd(2); n = h[1] & 127
        if n == 126: n = struct.unpack('>H', s.rd(2))[0]
        elif n == 127: n = struct.unpack('>Q', s.rd(8))[0]
        pl = s.rd(n)
        return {'ev': 'CLOSE'} if h[0] & 15 == 8 else json.loads(pl)
    def call(s, op, /, **a):
        s.id += 1; s.send(dict(id=s.id, op=op, **a))
        while True:
            r = s.recv()
            if r.get('ev') == 'CLOSE' or r.get('id') == s.id: return r
            s.evs.append(r)
    def until(s, f, t=10):
        end = time.time() + t
        while time.time() < end:
            for e in s.evs:
                if f(e): s.evs.remove(e); return e
            s.evs.append(s.recv())
        raise AssertionError('no event')
    def begin(s, root, text):                                                 # starts a command: the answer to "term", or an ok once the line of zsh has run it
        if not zle(): return s.call('term', text=text, root=root)
        r = s.call('termopen', root=root, cols=200, rows=50); assert r.get('live'), r
        if r.get('fresh'): s.until(lambda e: e.get('ev') == 'term' and e.get('k') == 'prompt', 20)
        r = s.call('termkeys', s=text + '\r', root=root); assert r.get('ok'), r
        s.until(lambda e: e.get('ev') == 'term' and e.get('k') == 'begin', 10); s.evs = [e for e in s.evs if e.get('k') != 'out']; return r
    def interrupt(s, root): return s.call('termkeys', s='\x03', root=root) if zle() else s.call('termkill')
    def term(s, root, text, t=10):                                            # runs a command to its end: (output, end event)
        if zle():
            s.begin(root, text); out = ''
            while True:
                e = s.until(lambda e: e.get('ev') == 'term' and e.get('k') in ('out', 'end', 'gone'), t)
                if e['k'] != 'out': return re.sub(r'(\x1b\[\d*m)*%(\x1b\[\d*m)* +\r \r$', '', out).replace('\r\n', '\n'), e   # zsh clears the row for its prompt (prompt_sp) before it tells the end
                out += e['s']
        r = s.call('term', text=text, root=root); assert r.get('ok'), r; out = ''
        while True:
            e = s.until(lambda e: e.get('ev') == 'term' and e.get('run') == r['run'], t)
            if e.get('k') == 'out': out += e['s']
            if e.get('k') == 'end': return out.replace('\r\n', '\n'), e             # the live shell has a terminal's ends of lines

def tree(root):                                                               # the processes below pid root
    rows = [l.split() for l in subprocess.run(['ps', '-A', '-o', 'pid=,ppid='], capture_output=True, text=True).stdout.splitlines()]
    kids, out = {}, []
    for p, pp in rows: kids.setdefault(int(pp), []).append(int(p))
    todo = [root]
    while todo:
        for k in kids.get(todo.pop(), []): out.append(k); todo.append(k)
    return out
def alive(pids):                                                              # {pid: (stat, %cpu, command)} of those still there
    if not pids: return {}
    r = subprocess.run(['ps', '-o', 'pid=,stat=,%cpu=,time=,command=', '-p', ','.join(map(str, pids))], capture_output=True, text=True).stdout
    return {int(l.split()[0]): l.split(None, 1)[1].strip() for l in r.splitlines() if l.strip()}
def reap(pids):
    for p in pids:
        try: os.kill(p, signal.SIGKILL)
        except ProcessLookupError: pass

def session(binary):
    s = start(binary, project()); w = WS(s.url); h = w.call('hello', sid='D06A'); return s, w, h['dir']

def guards(pids):                                                             # those of pids that are a "beacon guard"
    return [p for p, v in alive(pids).items() if v.endswith(' guard')]
def gone_within(pids, t):                                                     # seconds until all of pids are gone, or None
    t0 = time.time()
    while time.time() - t0 < t:
        if not alive(pids): return time.time() - t0
        time.sleep(.1)
def sleeps(n):                                                                # pids of "sleep n"
    return [int(l.split()[0]) for l in subprocess.run(['ps', '-A', '-o', 'pid=,command='], capture_output=True, text=True).stdout.splitlines() if l.strip().endswith(f'sleep {n}')]

def server_dies(binary, sig, name):
    """a/b/c: a foreground command runs, the server gets sig: nothing of it is left behind, the guard included."""
    s, w, root = session(binary)
    r = w.begin(root, 'sleep 60'); time.sleep(1.5)
    kids = tree(s.p.pid); g = guards(kids); s.p.send_signal(sig); s.p.wait(5); gt = gone_within(g, 2); time.sleep(4)
    left = alive(kids); print(f'      {name}: children {kids} guard {g} gone in {gt and round(gt, 2)} s, left {left}')
    check(f'{name}: the shell, the command and the one guard (gone in 2 s) are gone', not left and len(g) == 1 and gt is not None, (g, gt, left))
    check(f'{name}: nothing spins', not any(float(v.split()[1]) > 20 for v in left.values()), left)
    reap(left)

def background(binary, sig, name):
    """d: "sleep 300 &" ends with the server or the tab (sig 'close'), nohup lives on; on the prior path both live on."""
    s, w, root = session(binary); here = live()
    out, end = w.term(root, 'sleep 300 & echo bg=$!')
    m = re.search(r'bg=(\d+)', out); bg = int(m.group(1)) if m else 0
    check(f'{name}: the command with "&" ends at once', end.get('code') == 0 and bg, (out, end))
    out, end = w.term(root, '(sleep 301 &) ; nohup sleep 302 >/dev/null 2>&1 & echo ok')
    if sig == 'close': w.s.close()
    else: s.p.send_signal(sig); s.p.wait(5)
    time.sleep(3)
    bgs = [int(l.split()[0]) for l in subprocess.run(['ps', '-A', '-o', 'pid=,command='], capture_output=True, text=True).stdout.splitlines() if re.search(r'\bsleep 30[12]$', l.strip())]
    ok = bg in alive([bg])
    check(f'{name}: the background sleep 300 ' + ('is gone' if here else 'survives'), ok != here, alive([bg]))
    check(f'{name}: (sleep 301 &) and nohup sleep 302 & survive', len(bgs) >= 2, bgs)
    reap([bg] + bgs)

def normal_use(binary):
    """e: output streams, cd persists, termkill stops a foreground command, the exit code comes back."""
    s, w, root = session(binary)
    r = w.begin(root, 'echo one; sleep 1; echo two')
    e = w.until(lambda e: e.get('ev') == 'term' and e.get('k') == 'out' and 'one' in e['s']); t0 = time.time()
    w.until(lambda e: e.get('ev') == 'term' and e.get('k') == 'end')
    check('e: the first line arrives before the command ends', time.time() - t0 > 0.8 and 'two' not in e['s'], e)
    w.term(root, 'mkdir -p sub && cd sub'); out, end = w.term(root, 'pwd')
    check('e: cd persists between commands', out.strip().endswith('/sub'), out)
    out, end = w.term(root, 'exit 3'); check('e: the exit code is reported', end.get('code') == 3, end)
    if zle():
        w.term(root, 'x='); w.begin(root, 'echo in; read x; echo got=$x'); w.until(lambda e: e.get('k') == 'out' and 'in' in e['s'])
        a = w.call('termkeys', s='yes\r', root=root); out = ''
        while 'got=' not in out: out += w.until(lambda e: e.get('ev') == 'term' and e.get('k') == 'out')['s']
        end = w.until(lambda e: e.get('ev') == 'term' and e.get('k') == 'end'); check('e: a command that reads gets the answer', a.get('ok') and 'got=yes' in out and end.get('code') == 0, (a, out, end))
    elif live():
        r = w.call('term', text='echo in; read x; echo got=$x', root=root)          # a new shell after exit 3: an answer sent before the question, while the rc files are read, is lost
        w.until(lambda e: e.get('ev') == 'term' and e.get('run') == r['run'] and e.get('k') == 'out' and 'in' in e['s'])
        a = w.call('terminput', run=r['run'], text='yes', root=root); out = ''
        while 'got=' not in out: out += w.until(lambda e: e.get('ev') == 'term' and e.get('k') == 'out')['s']
        end = w.until(lambda e: e.get('ev') == 'term' and e.get('k') == 'end'); check('e: a command that reads gets the answer', a.get('ok') and 'got=yes' in out and end.get('code') == 0, (a, out, end))
    else: out, end = w.term(root, 'echo in; read x; echo got=$x'); check('e: a command that reads stdin ends at once', end.get('code') == 0 and 'got=' in out, (out, end))
    r = w.begin(root, 'sleep 30'); time.sleep(1); kids = tree(s.p.pid); kids = [k for k in foreground(kids) if k not in guards(kids)]; t0 = time.time()
    w.interrupt(root); e = w.until(lambda e: e.get('ev') == 'term' and e.get('k') == 'end', 5)
    check('e: termkill (Ctrl+C) stops a foreground command', (e.get('code') == 130 if zle() else e.get('killed')) and time.time() - t0 < 3 and not alive(kids), (e, alive(kids)))
    stop(s)

def commit_and_live(binary):
    """f: the commit window starts and stops; a Live run runs."""
    d = project({'app.js': 'const a = 1 + 2;\na\n'}, git=True); open(os.path.join(d, 'app.js'), 'a').write('a * 2\n')
    s = start(binary, d); w = WS(s.url); root = w.call('hello', sid='D06F')['dir']
    r = w.call('gitprep', root=root, **{'def': True}); check('f: gitprep starts', r.get('ok'), r)
    e = w.until(lambda e: e.get('ev') == 'commit' and e.get('k') in ('ready', 'end'), 15)
    check('f: git waits for the message', e.get('k') == 'ready', e)
    w.call('commitkill'); e = w.until(lambda e: e.get('ev') == 'commit' and e.get('k') == 'end', 10)
    check('f: commitkill ends the commit run', e.get('k') == 'end', e)
    r = w.call('live', path='app.js', root=root); check('f: live starts', r.get('ok'), r)
    e = w.until(lambda e: e.get('ev') == 'live' and e.get('type') == 'end', 15); check('f: live ends', bool(e), e)
    stop(s)

def live_stops(binary, how, n):
    """g: a Live run whose file started a child ("sleep n") ends by itself or is stopped in any way: neither the runner nor the child is left (D05)."""
    loop = '' if how == 'end' else 'while (true) {}\n'                         # an endless loop keeps the run going until it is stopped
    d = project({'spawn.js': f"require('child_process').spawn('sleep', ['{n}'], {{stdio: 'ignore'}});\n{loop}"})
    s = start(binary, d); w = WS(s.url); root = w.call('hello', sid='D05G')['dir']
    r = w.call('live', path='spawn.js', root=root); sl = []
    for _ in range(30):
        sl = sleeps(n)
        if sl: break
        time.sleep(.1)
    kids = tree(s.p.pid); kids = [k for k in kids if k not in guards(kids)]
    if how == 'livestop': w.call('livestop')
    elif how == 'close': w.s.close()
    elif how != 'end': s.p.send_signal(how); s.p.wait(5)
    gone = gone_within(kids + sl, 18 if how == 'end' else 4.5)                 # 'end': since D473 a run lasts while the file's child lives, up to the limit of 15 s; then the group is killed
    print(f'      g {how}: runner {kids} child {sl} gone in {gone and round(gone, 2)} s')
    check(f'g: Live {how}: the runner and its child are gone', r.get('ok') and sl and (kids or how == 'end') and gone is not None, (r, kids, sl, alive(kids + sl)))
    reap(kids + sl)

def commit_server_killed(binary):
    """h: the commit window waits for the message, the server dies by SIGKILL: git commit and the editor go too."""
    d = project({'a.txt': 'x\n'}, git=True); open(os.path.join(d, 'a.txt'), 'a').write('y\n')
    s = start(binary, d); w = WS(s.url); root = w.call('hello', sid='D06H')['dir']
    w.call('gitprep', root=root, **{'def': True}); e = w.until(lambda e: e.get('ev') == 'commit' and e.get('k') in ('ready', 'end'), 15)
    kids = tree(s.p.pid); s.p.kill(); s.p.wait(5); gone = gone_within(kids, 4)
    lock = os.path.exists(os.path.join(d, '.git', 'index.lock'))
    print(f'      h: {kids} gone in {gone and round(gone, 2)} s, left {alive(kids)}, .git/index.lock left: {lock}')
    check('h: after SIGKILL no git commit, no git-editor, no guard is left within 4 s', e.get('k') == 'ready' and gone is not None, (e, alive(kids)))
    reap(kids)

if __name__ == '__main__':
    binary = sys.argv[1] if len(sys.argv) > 1 else build()
    only = sys.argv[2] if len(sys.argv) > 2 else 'abcdefgh'
    for m in ways():
        print('      -- BEACON_TERM=' + m)
        if 'a' in only: server_dies(binary, signal.SIGHUP, 'a SIGHUP')
        if 'b' in only: server_dies(binary, signal.SIGKILL, 'b SIGKILL')
        if 'c' in only:
            server_dies(binary, signal.SIGTERM, 'c SIGTERM')
            server_dies(binary, signal.SIGINT, 'c Ctrl+C')
        if 'd' in only:
            background(binary, signal.SIGHUP, 'd SIGHUP')
            background(binary, signal.SIGKILL, 'd SIGKILL')
            background(binary, signal.SIGTERM, 'd SIGTERM')
            background(binary, 'close', 'd the tab closed')
        if 'e' in only: normal_use(binary)
    if set('abd') & set(only):                                                # under bash too: the guard does not depend on the shell
        sh = os.environ.get('SHELL', ''); os.environ['SHELL'] = '/bin/bash'
        if 'a' in only: server_dies(binary, signal.SIGHUP, 'a bash SIGHUP')
        if 'b' in only: server_dies(binary, signal.SIGKILL, 'b bash SIGKILL')
        if 'd' in only:
            background(binary, signal.SIGHUP, 'd bash SIGHUP')
            background(binary, signal.SIGKILL, 'd bash SIGKILL')
        os.environ['SHELL'] = sh
    if 'f' in only: commit_and_live(binary)
    if 'g' in only:
        for i, how in enumerate(('end', 'livestop', 'close', signal.SIGTERM, signal.SIGKILL)): live_stops(binary, how, 61 + i)
    if 'h' in only: commit_server_killed(binary)
    done('term_orphan')
