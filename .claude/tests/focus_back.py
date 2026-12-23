# Р56: the window in front again asks the server hello (and the strip its meets), and the server looks at the repository once; what changed outside comes as
# the event "repo". A radar or a HEAD that could not be read is read at the next focus. Counts git processes of the server and the messages of the socket.
# What is changed outside is told by the server, which watches .git and the work tree (watch.go, watch_tree.go), before any focus. The branch poll of 4 s, there
# until the server has said that it watches, is taken out of the page.
from beacon_test import *
import json
BIN = os.path.join(TMP, 'shim'); os.makedirs(BIN); LOG = os.path.join(BIN, 'log'); open(LOG, 'w').close(); real = shutil.which('git')
open(os.path.join(BIN, 'git'), 'w').write(f"#!/bin/sh\nprintf '%s\\t%s\\n' \"$PPID\" \"$*\" >> '{LOG}'\nexec '{real}' \"$@\"\n"); os.chmod(os.path.join(BIN, 'git'), 0o755)
ZD = os.path.join(TMP, 'zdot'); os.makedirs(ZD); open(os.path.join(ZD, '.zshrc'), 'w').close()
os.environ.update(PATH=BIN + os.pathsep + os.environ['PATH'], ZDOTDIR=ZD, GIT_CONFIG_GLOBAL='/dev/null', GIT_CONFIG_NOSYSTEM='1', GIT_AUTHOR_NAME='t', GIT_AUTHOR_EMAIL='t@t', GIT_COMMITTER_NAME='t', GIT_COMMITTER_EMAIL='t@t')
# __fail: the commands whose next request is answered with an error, in place of the server
INIT = """(() => { const si = setInterval; window.setInterval = (f, ms, ...a) => ms === 4000 ? 0 : si(f, ms, ...a);
  window.__o = []; window.__i = []; window.__b = 0; window.__fail = new Set(); const W = WebSocket;
  window.WebSocket = class extends W { constructor(...a) { super(...a); this.addEventListener('message', m => { const o = JSON.parse(m.data); __i.push(o.ev || 'reply'); __b += m.data.length; }); }
    send(d) { const { op, id } = JSON.parse(d); __o.push(op); if (__fail.delete(op)) return void setTimeout(() => this.onmessage({ data: JSON.stringify({ id, ok: false, err: 'x' }) }), 0); super.send(d); } }; })()"""
HOME = os.path.join(TMP, 'home'); A, B = os.path.join(HOME, 'projA'), os.path.join(HOME, 'projB'); os.makedirs(A); os.makedirs(B); open(os.path.join(B, 'z.ts'), 'w').write('z\n')
def put(n, t): open(os.path.join(A, n), 'w').write(t)
def g(*a): subprocess.run([real, '-C', A, *a], check=True, capture_output=True)
BIG = ''.join(f'const line{i} = {i};\n' for i in range(400)); put('a.ts', BIG); put('b.ts', BIG); put('c.ts', 'c\n'); g('init', '-q', '-b', 'main'); g('add', '-A'); g('commit', '-qm', 'one')
binary = build(); srv = start(binary, A, cwd=REPO, home=HOME)
def runs(): return [l for l in open(LOG).read().splitlines() if l.startswith(f'{srv.p.pid}\t')]
def focus(pg, settle=1.5):
    time.sleep(4.2)                                                            # longer than the pause the page once kept between two readings
    pg.evaluate("__o = []; __i = []; __b = 0"); n = len(runs()); pg.evaluate("dispatchEvent(new Event('blur')); dispatchEvent(new Event('focus'))"); time.sleep(settle)
    r = pg.evaluate("({ out: __o, in: __i, bytes: __b })"); r['git'] = len(runs()) - n; return r
def outside(pg, *cmd):                                                         # a git command outside, no focus: what the page asks and hears by itself
    pg.evaluate("__o = []; __i = []; __b = 0"); g(*cmd); told = waits(pg, "__i.includes('repo')", 'the event repo', 3); time.sleep(1)
    r = pg.evaluate("({ out: __o, in: __i })"); r['told'] = bool(told); return r
BRANCH = "$('gitBranch').textContent"; CHG = "rd.chg.map(f => f.st + f.path).sort().join(' ')"
MARKED = "!!cur.marks && cur.marks.some(Boolean)"
quiet = lambda r: set(r['out']) <= {'hello', 'meets'} and r['out'].count('hello') == 1 and r['git'] == 1 and set(r['in']) == {'reply'} and r['bytes'] < 1024
with browser() as br:
    pg = page(br, srv.url, init=INIT); ready(pg); wait(pg, "rd.msg === 'изменений нет'", 'the radar')
    open_file(pg, 'b.ts'); open_file(pg, 'a.ts'); time.sleep(1)
    r = focus(pg); print('focus, 2 tabs:', json.dumps(r)); check('nothing changed: hello and meets, one git, under 1 KB', quiet(r), r)
    key(pg, 'Alt+t'); term_ready(pg); time.sleep(1); zle = ev(pg, 'tm.zle === true')
    r = focus(pg); print('focus, the terminal open:', json.dumps(r)); check('the terminal open: the same, no termopen', quiet(r) if zle else 'termopen' not in r['out'], r)
    # changes made outside
    put('c.ts', 'c2\n'); r = focus(pg); print('focus, a file changed outside:', json.dumps(r)); check('an edit outside: the radar', ev(pg, CHG) == 'Mc.ts', ev(pg, CHG)); check('an edit outside: the branch mark', '[!]' in ev(pg, BRANCH), ev(pg, BRANCH)); check('an edit outside: no HEAD is read', 'githead' not in r['out'], r)
    put('a.ts', BIG + 'more\n'); wait(pg, "cur.path === 'a.ts' && ta.value.endsWith('more\\n')", 'the file read again', 10); check('the marks of the lines', waits(pg, MARKED, 'marks'))
    r = outside(pg, 'commit', '-qam', 'two'); print('a commit outside, no focus:', json.dumps(r)); check('a commit outside: told before any focus', r['told'], r)
    check('a commit outside: the marks', not ev(pg, MARKED)); check('a commit outside: the radar', ev(pg, 'rd.chg.length') == 0, ev(pg, CHG)); check('a commit outside: the branch mark', '[' not in ev(pg, BRANCH), ev(pg, BRANCH))
    check('a commit outside: HEAD of the open tab only', r['out'].count('githead') == 1 and ev(pg, "docs.get('b.ts').headStale === true"), r)
    r = focus(pg); check('and the focus after it reads nothing again', quiet(r) if zle else 'githead' not in r['out'], r); check('the tab out of sight still waits to be shown', ev(pg, "docs.get('b.ts').headStale === true"))
    # a failed reading is made again
    FAILED = "rd.msg === 'изменения не получены'"; ev(pg, "void __fail.add('gitchanges')"); put('c.ts', 'c3\n'); check('the radar could not be read: said so', waits(pg, FAILED, 'the failure'), ev(pg, 'rd.msg'))
    r = focus(pg); check('and is read at the next focus', ev(pg, CHG) == 'Mc.ts', [ev(pg, 'rd.msg'), r]); r = focus(pg); check('and only once', quiet(r) if zle else 'gitchanges' not in r['out'], r)
    ev(pg, "void __fail.add('gitchanges')"); put('c.ts', 'c4\n'); waits(pg, FAILED, 'the failure'); put('d.ts', 'd\n'); g('add', 'd.ts'); ev(pg, 'readBranch()'); check('or at the next event', waits(pg, CHG + " === 'Ad.ts Mc.ts'", 'radar'), ev(pg, CHG))
    put('a.ts', BIG); wait(pg, "!ta.value.endsWith('more\\n')", 'the file read again', 10); OLD = MARKED + ' && cur.headStale === true'; NEW = '!(' + MARKED + ') && !cur.headStale'
    check('the marks before the commit', waits(pg, MARKED, 'marks')); ev(pg, "void __fail.add('githead')"); r = outside(pg, 'commit', '-qam', 'three'); check('HEAD could not be read: the marks are old', r['out'].count('githead') == 1 and ev(pg, OLD), r)
    r = focus(pg); check('and is read at the next focus', ev(pg, NEW) and r['out'].count('githead') == 1, r); r = focus(pg); check('HEAD only once', quiet(r) if zle else 'githead' not in r['out'], r)
    put('a.ts', BIG + 'more\n'); wait(pg, "ta.value.endsWith('more\\n')", 'the file read again', 10); wait(pg, MARKED, 'marks'); ev(pg, "void __fail.add('githead')"); outside(pg, 'commit', '-qam', 'four'); old = ev(pg, OLD)
    put('e.ts', 'e\n'); r = outside(pg, 'add', 'e.ts'); check('or at the next event, HEAD being the same', old and ev(pg, NEW) and r['out'].count('githead') == 1, [old, r])
    # the terminal: a new connection, a folder opened by another tab, a folder opened here
    PWD = lambda: (term_run(pg, 'pwd > "$HOME/pwd"'), open(os.path.join(HOME, 'pwd')).read().strip())[1]
    same = lambda p, d: os.path.realpath(p) == os.path.realpath(d)
    pg.evaluate("__o = []"); cut_socket(pg); restore_socket(pg); time.sleep(1); ok = ev(pg, "__o.includes('termopen')") or not zle; p = PWD(); check('a new connection: the shell is there, in the folder', ok and same(p, A), p)
    cut_socket(pg); p2 = page(br, srv.url); ready(p2); p2.evaluate("call('chroot', { path: '~/projB' })"); p2.close(); time.sleep(.8); restore_socket(pg); time.sleep(1); p = PWD(); check('another tab opened another folder: the shell is in the folder of this one', same(p, A), p)
    p2 = page(br, srv.url); wait(p2, lambda s: s['ses'] != '', 'the question'); p2.click('#sesGo'); wait(p2, lambda s: s['ses'] == '', 'the session'); p2.evaluate("call('chroot', { path: '~/projB' })"); time.sleep(.5)
    wait(pg, lambda s: s['ses'] != '', 'the session lost'); pg.click('#sesGo'); wait(pg, lambda s: s['ses'] == '', 'the session back'); time.sleep(1); p2.close(); p = PWD(); check('the session taken and taken back: the same', same(p, A), p); focus(pg); p = PWD(); check('and after a focus', same(p, A), p)
    pg.evaluate("chroot('~/projB')"); wait(pg, "myDir === '~/projB'", 'the folder'); time.sleep(1); key(pg, 'Escape'); p = PWD(); check('a folder opened here: the shell is in it', same(p, B), p); focus(pg); p = PWD(); check('and after a focus', same(p, B), p)
    check('no errors on the page', not pg.errs, pg.errs[:3])
done('focus_back')
