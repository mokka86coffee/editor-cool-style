# Р61: the server hears from the system of every change in the work tree (watch_tree.go), so the page has no timer for the branch: at rest no git and no
# command, with the commit window open too, and a change made outside shows by itself. Where the server does not watch (here: a project with submodules; also
# Windows, a network volume, too many files) the page asks every 4 s as before. Counts git processes of the server and the commands of the page.
from beacon_test import *
import json
BIN = os.path.join(TMP, 'shim'); os.makedirs(BIN); LOG = os.path.join(BIN, 'log'); open(LOG, 'w').close(); real = shutil.which('git')
open(os.path.join(BIN, 'git'), 'w').write(f"#!/bin/sh\nprintf '%s\\t%s\\n' \"$PPID\" \"$*\" >> '{LOG}'\nexec '{real}' \"$@\"\n"); os.chmod(os.path.join(BIN, 'git'), 0o755)
os.environ.update(PATH=BIN + os.pathsep + os.environ['PATH'], GIT_CONFIG_GLOBAL='/dev/null', GIT_CONFIG_NOSYSTEM='1', GIT_AUTHOR_NAME='t', GIT_AUTHOR_EMAIL='t@t', GIT_COMMITTER_NAME='t', GIT_COMMITTER_EMAIL='t@t')
INIT = """(() => { window.__o = []; const W = WebSocket; window.WebSocket = class extends W { send(d) { __o.push(JSON.parse(d).op); super.send(d); } }; })()"""
BRANCH = "$('gitBranch').textContent"; CHG = "rd.chg.map(f => f.st + f.path).sort().join(' ')"
FILES = {'a.ts': 'const a = 1;\n', 'b.ts': 'const b = 1;\n', 'src/c.ts': 'const c = 1;\n'}
binary = build(); proj = project(FILES, git=True); srv = start(binary, proj, cwd=REPO)
def put(n, t, mode='w'):
    p = os.path.join(proj, n); os.makedirs(os.path.dirname(p), exist_ok=True); open(p, mode).write(t)
def g(*a): subprocess.run([real, '-C', proj, *a], check=True, capture_output=True)
def runs(s): return [l.split('\t', 1)[1] for l in open(LOG).read().splitlines() if l.startswith(f'{s.p.pid}\t')]
def rest(pg, s, sec):
    pg.evaluate("__o = []"); n = len(runs(s)); time.sleep(sec); return {'git': len(runs(s)) - n, 'out': pg.evaluate('__o')}
def told(pg, label, js, sec=2):                                                 # how soon the sign is on the page; under 1 s on a free machine
    t = time.time(); ok = waits(pg, js, label, sec); print(f'{label}: {time.time() - t:.2f} s'); check(label, ok, [ev(pg, BRANCH), ev(pg, CHG)])
with browser() as br:
    pg = page(br, srv.url, init=INIT); ready(pg); wait(pg, "rd.msg === 'изменений нет'", 'the radar'); open_file(pg, 'a.ts'); time.sleep(3)
    check('the server watches', ev(pg, 'repo.watch') is True); r = rest(pg, srv, 10); check('at rest: no git, no command', r == {'git': 0, 'out': []}, r)
    put('src/c.ts', 'more\n', 'a'); told(pg, 'an edit of a file that is not open: the radar and the mark', CHG + " === 'Msrc/c.ts' && " + BRANCH + ".includes('!')"); time.sleep(1.5)
    put('src/new/deep/n.ts', 'n\n'); told(pg, 'a new file in new folders', CHG + " === 'Asrc/new/deep/n.ts Msrc/c.ts' && " + BRANCH + ".includes('?')"); time.sleep(1.5)
    put('src/new/deep/n.ts', 'n2\n'); shutil.rmtree(os.path.join(proj, 'src/new')); told(pg, 'the new file removed', CHG + " === 'Msrc/c.ts'"); time.sleep(1.5)
    g('commit', '-qam', 'two'); told(pg, 'a commit outside', "rd.chg.length === 0 && !" + BRANCH + ".includes('[')"); time.sleep(1.5)
    pg.focus('#ta'); type_text(pg, 'let z;\n'); save(pg); time.sleep(4); r = rest(pg, srv, 10); check('at rest after a save: the same', r == {'git': 0, 'out': []}, r)
    pg.click('#cmBtn'); wait(pg, "!$('cm').hidden && cm.phase === 'ready'", 'the commit window'); time.sleep(3); r = rest(pg, srv, 10); check('at rest, the commit window open: the same', r == {'git': 0, 'out': []}, r)
    put('m.txt', 'm\n'); told(pg, 'a new file while the commit window is open', "$('cmFiles').textContent.includes('m.txt')"); key(pg, 'Escape')
    check('no errors on the page', not pg.errs, pg.errs[:3]); pg.close(); stop(srv)
    proj = project(FILES, git=True); put('.gitmodules', ''); s2 = start(binary, proj, cwd=REPO); p2 = page(br, s2.url, init=INIT); ready(p2); time.sleep(2)
    check('not watched: said so', ev(p2, 'repo.watch') is False); r = rest(p2, s2, 9); check('not watched: the question every 4 s', 2 <= r['out'].count('branch') <= 3 and 2 <= r['git'] <= 3, r)
    put('src/c.ts', 'more\n', 'a'); told(p2, 'not watched: an edit outside comes with the question', BRANCH + ".includes('!')", 6)
    p2.evaluate("Object.defineProperty(document, 'hidden', { get: () => true, configurable: true }); document.dispatchEvent(new Event('visibilitychange'))"); time.sleep(1)
    r = rest(p2, s2, 5); check('not watched, out of sight: nothing', r == {'git': 0, 'out': []}, r)
done('repo_watch')
