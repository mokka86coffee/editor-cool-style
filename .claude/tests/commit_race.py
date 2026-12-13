# A commit or push must not start "without a page" (D04): a cancel (commitkill)
# or a closed tab that arrives before the run is registered makes the start a
# no-op, and the commit slot stays free. The repository has a slow pre-commit
# hook that leaves a line in hook.log, so a stray commit is visible.
#   python3 .claude/tests/commit_race.py [binary]      (no binary: build this tree)
# The server is driven over its WebSocket directly; no browser is needed.
import json, os, struct, subprocess, sys, time
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from beacon_test import check, done, build, project, start, stop
from term_orphan import WS

def frame(o):                                                                 # one masked text frame, as WS.send builds it
    pl = json.dumps(o).encode(); mk = os.urandom(4); h = bytes([0x81])
    h += bytes([0x80 | len(pl)]) if len(pl) < 126 else bytes([0x80 | 126]) + struct.pack('>H', len(pl))
    return h + mk + bytes(c ^ mk[i & 3] for i, c in enumerate(pl))

def together(w, *ops):                                                        # several requests in one write; their answers by id
    fr = b''; ids = []
    for op, a in ops:
        w.id += 1; ids.append(w.id); fr += frame(dict(id=w.id, op=op, **a))
    w.s.sendall(fr); got = {}
    while len(got) < len(ids):
        r = w.recv()
        if r.get('id') in ids: got[r['id']] = r
        else: w.evs.append(r)
    return [got[i] for i in ids]

def git(d, *a): return subprocess.run(['git', '-C', d] + list(a), capture_output=True, text=True).stdout
def commits(d): return int(git(d, 'rev-list', '--count', 'HEAD').strip() or 0)

def left(pid):                                                                # git processes below the server (the guard aside)
    ps = subprocess.run(['ps', '-A', '-o', 'pid=,ppid=,command='], capture_output=True, text=True).stdout.splitlines()
    rows = [(int(l.split(None, 2)[0]), int(l.split(None, 2)[1]), l.split(None, 2)[2] if len(l.split(None, 2)) > 2 else '') for l in ps]
    kids, todo = [], [pid]
    while todo:
        p = todo.pop(); ch = [r for r in rows if r[1] == p]; kids += ch; todo += [r[0] for r in ch]
    return [r for r in kids if ' guard' not in r[2] and ('git' in r[2] or 'sleep' in r[2])]

binary = sys.argv[1] if len(sys.argv) > 1 else build()
d = project({'app.js': 'a\n'}, git=True); log = d + '.hook.log'
git(d, 'config', 'user.name', 't'); git(d, 'config', 'user.email', 't@t')
hook = os.path.join(d, '.git', 'hooks', 'pre-commit')
open(hook, 'w').write(f'#!/bin/sh\nsleep 2\necho hook-ran >> "{log}"\n'); os.chmod(hook, 0o755)
bare = d + '.remote.git'; subprocess.run(['git', 'init', '-q', '--bare', bare], check=True); git(d, 'remote', 'add', 'origin', bare)
s = start(binary, d); w = WS(s.url); root = w.call('hello', sid='D04')['dir']
def change(): open(os.path.join(d, 'app.js'), 'a').write('b\n')
def hooked(): return os.path.exists(log) and 'hook-ran' in open(log).read()
change(); n0 = commits(d)

# 1: gitprep and commitkill in one write, 20 times
res = [together(w, ('gitprep', {'root': root, 'def': True}), ('commitkill', {}))[0] for _ in range(20)]
time.sleep(3)
check('1: gitprep+commitkill in one write: nothing runs, no commit, no hook', not hooked() and commits(d) == n0 and not left(s.p.pid),
      ([r.get('err') for r in res], hooked(), commits(d) - n0, left(s.p.pid)))

# 2: gitprep, then the socket closes at once, 20 times
for _ in range(20):
    x = WS(s.url); x.call('hello', sid='D04'); x.s.sendall(frame(dict(id=1, op='gitprep', root=root, **{'def': True}))); x.s.close()
time.sleep(3)
check('2: gitprep then close: nothing left after 3 s, no commit, no hook', not hooked() and commits(d) == n0 and not left(s.p.pid),
      (hooked(), commits(d) - n0, left(s.p.pid)))

def ev(r, ks, t=15):                                                          # the next event of run r whose k is one of ks
    if not r.get('ok'): return {}
    return w.until(lambda e: e.get('ev') == 'commit' and e.get('run') == r['run'] and e.get('k') in ks, t)

# 3: gitprep, ready, cancel (as before)
r = w.call('gitprep', root=root, **{'def': True}); e = ev(r, ('ready', 'end'))
w.call('commitkill'); end = ev(r, ('end',), 10)
check('3: cancel after ready ends the run, no commit', e.get('k') == 'ready' and end.get('killed') and commits(d) == n0, (r, e, end))

# 4: a normal commit and push
r = w.call('gitprep', root=root, **{'def': True}); e = ev(r, ('ready', 'end'))
m = w.call('gitmsg', root=root, text='race test commit'); end = ev(r, ('end',))
check('4: a normal commit lands', m.get('ok') and end.get('code') == 0 and 'race test commit' in git(d, 'log', '-1', '--format=%s'), (r, e, m, end))
r = w.call('gitpush', root=root); end = ev(r, ('end',))
check('5: push to a local bare remote', end.get('code') == 0 and 'race test commit' in git(bare, 'log', '-1', '--format=%s'), (r, end))

# 5: two gitprep in a row
change()
a, b = together(w, ('gitprep', {'root': root, 'def': True}), ('gitprep', {'root': root, 'def': True}))
first = a if a.get('ok') else b
check('6: two gitprep in a row: one runs, the other is busy', sorted([a.get('err', 'ok'), b.get('err', 'ok')]) == ['busy', 'ok'], (a, b))
w.call('commitkill'); ev(first, ('end',), 10)
r = w.call('gitprep', root=root, **{'def': True}); w.call('commitkill'); end = ev(r, ('end',), 10)
check('7: after the first ends the slot is free', r.get('ok') and end.get('killed'), (r, end))
stop(s); done('commit_race')
