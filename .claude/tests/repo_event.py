# Р54: the server keeps the state of the repository and tells it as the event "repo" only when it is another one; the page asks nothing by itself.
# Counts git processes of the server (a counting git first in PATH) and the messages of the socket. The branch poll of 4 s, there until the server
# has said that it watches the work tree, is taken out of the page.
from beacon_test import *
import json
BIN = os.path.join(TMP, 'shim'); os.makedirs(BIN); LOG = os.path.join(BIN, 'log'); open(LOG, 'w').close(); real = shutil.which('git')
open(os.path.join(BIN, 'git'), 'w').write(f"#!/bin/sh\nprintf '%s\\t%s\\n' \"$PPID\" \"$*\" >> '{LOG}'\nexec '{real}' \"$@\"\n"); os.chmod(os.path.join(BIN, 'git'), 0o755)
os.environ.update(PATH=BIN + os.pathsep + os.environ['PATH'], GIT_CONFIG_GLOBAL='/dev/null', GIT_CONFIG_NOSYSTEM='1', GIT_AUTHOR_NAME='t', GIT_AUTHOR_EMAIL='t@t', GIT_COMMITTER_NAME='t', GIT_COMMITTER_EMAIL='t@t')
INIT = """(() => { const si = setInterval; window.setInterval = (f, ms, ...a) => ms === 4000 ? 0 : si(f, ms, ...a);
  window.__o = []; window.__i = []; window.__b = 0; window.__t = new Set(); const W = WebSocket;
  window.WebSocket = class extends W { constructor(...a) { super(...a); this.addEventListener('message', m => { const o = JSON.parse(m.data); if (o.ev === 'term' || (!o.ev && __t.delete(o.id))) return; __i.push(o.ev || 'reply'); __b += m.data.length; }); }
    send(d) { const { op, id } = JSON.parse(d); if (/^term|^diag$|^tcomplete$/.test(op)) __t.add(id); else __o.push(op); super.send(d); } }; })()"""
binary = build(); proj = project({'a.ts': 'const a = 1;\n', 'b.ts': 'const b = 1;\n'}, git=True); srv = start(binary, proj, cwd=REPO)
P = lambda n: os.path.join(proj, n)
def put(n, t): open(P(n), 'w').write(t)
def runs(): return [l.split('\t', 1)[1] for l in open(LOG).read().splitlines() if l.startswith(f'{srv.p.pid}\t')]
def count(pg, act, settle=1.5):
    pg.evaluate("__o = []; __i = []; __b = 0"); n = len(runs()); act(); time.sleep(settle)
    r = pg.evaluate("({ out: __o, in: __i, bytes: __b })"); r['git'] = len(runs()) - n; return r
BRANCH = "$('gitBranch').textContent"; CHG = "rd.chg.map(f => f.st + f.path).sort().join(' ')"
def hidden(pg, on): pg.evaluate("on => { if (on) Object.defineProperty(document, 'hidden', { get: () => true, configurable: true }); else delete document.hidden; document.dispatchEvent(new Event('visibilitychange')); }", on)
with browser() as br:
    pg = page(br, srv.url, init=INIT); ready(pg)
    check('the first state: the branch', waits(pg, BRANCH + " === 'master' || " + BRANCH + " === 'main'", 'the branch'), ev(pg, BRANCH))
    check('the first state: the radar', waits(pg, "rd.msg === 'изменений нет'", 'the radar'), ev(pg, 'rd.msg'))
    open_file(pg, 'b.ts'); open_file(pg, 'a.ts'); time.sleep(1)
    pg.focus('#ta'); r = count(pg, lambda: (key(pg, 'Meta+p'), time.sleep(.5), key(pg, 'Escape'))); print('Cmd+P:', json.dumps(r)); check('Cmd+P: no git', r['git'] == 0, r)
    type_text(pg, 'const a = 2;\n'); r = count(pg, lambda: save(pg)); print('save:', json.dumps(r)); check('save: 1 check and 4 of gitchanges at most', r['git'] <= 5, r)
    check('save: the radar', waits(pg, CHG + " === 'Ma.ts'", 'radar'), ev(pg, CHG)); check('save: the branch mark', '[!]' in ev(pg, BRANCH), ev(pg, BRANCH))
    check('save: the marks of the lines', waits(pg, "!!cur.marks", 'marks'))
    key(pg, 'Alt+t'); term_ready(pg); time.sleep(1.5)
    r = count(pg, lambda: term_run(pg, 'ls')); print('ls:', json.dumps(r)); check('ls: one git at most, no command, no event', r['git'] <= 1 and not r['out'] and not r['in'] and r['bytes'] == 0, r)
    term_run(pg, 'touch new.ts'); check('touch: the radar', waits(pg, CHG + " === 'Anew.ts Ma.ts'", 'radar'), ev(pg, CHG)); check('touch: the branch mark', '[!?]' in ev(pg, BRANCH), ev(pg, BRANCH))
    r = count(pg, lambda: term_run(pg, 'git add -A; git commit -qm two')); print('commit:', json.dumps(r))
    check('commit: the branch mark', '[' not in ev(pg, BRANCH), ev(pg, BRANCH)); check('commit: the radar', ev(pg, 'rd.chg.length') == 0, ev(pg, CHG))
    check('commit: the marks of the lines', ev(pg, "cur.marks === null || !cur.marks.some(Boolean)"), ev(pg, 'cur.marks')); check('commit: HEAD of the open tab only', r['out'].count('githead') == 1, r)
    check('commit: the other tab waits', ev(pg, "docs.get('b.ts').headStale === true")); r = count(pg, lambda: ev(pg, "show(docs.get('b.ts'))")); check('the other tab: read when shown', r['out'] == ['githead'], r)
    r = count(pg, lambda: (ev(pg, "show(docs.get('a.ts'))"), ev(pg, "show(docs.get('b.ts'))"))); check('and only once', r['out'] == [], r)
    term_run(pg, 'git checkout -qb topic'); check('checkout: the branch', waits(pg, BRANCH + " === 'topic'", 'branch'), ev(pg, BRANCH))
    hidden(pg, True); time.sleep(.3); put('b.ts', 'const b = 2;\n'); r = count(pg, lambda: term_run(pg, 'ls')); check('hidden: nothing', r['git'] == 0 and 'repo' not in r['in'], r)
    hidden(pg, False); check('seen again: the radar', waits(pg, CHG + " === 'Mb.ts'", 'radar'), ev(pg, CHG))
    # the commit window: the list, then the commit; the branch and the radar follow
    key(pg, 'Alt+t'); pg.click('#cmBtn'); wait(pg, "!$('cm').hidden && cm.phase === 'ready'", 'the commit window'); check('the commit window: the list', ev(pg, 'cmList.length') == 1)
    time.sleep(.5); pg.focus('#cmMsg'); pg.keyboard.type('three'); pg.uncheck('#cmPush'); ev(pg, 'cmDisk()'); check('the commit window: done', waits(pg, "cm.phase === 'done'", 'the commit'), ev(pg, "cm.phase + ' ' + cmMsg.value + ' ' + cmOut.textContent + $('cmNote').textContent")); key(pg, 'Escape')
    check('the commit window: the radar', waits(pg, "rd.chg.length === 0", 'radar'), ev(pg, CHG)); check('the commit window: the branch', waits(pg, BRANCH + " === 'topic'", 'branch'), ev(pg, BRANCH))
    # under the git screen the radar waits
    key(pg, 'Alt+g'); time.sleep(1.5); put('a.ts', 'const a = 3;\n'); r = count(pg, lambda: ev(pg, 'readBranch()')); check('git screen: the radar waits', 'gitchanges' not in r['out'] and ev(pg, 'rd.old === true'), r)
    ev(pg, 'gitToggle(false)'); check('git screen closed: the radar', waits(pg, CHG + " === 'Ma.ts'", 'radar'), ev(pg, CHG))
    # the connection back: the branch line again
    cut_socket(pg); check('offline: no branch', ev(pg, BRANCH) == '—'); restore_socket(pg); check('back: the branch', waits(pg, BRANCH + " === 'topic [!]'", 'branch'), ev(pg, BRANCH))
    check('no errors on the page', not pg.errs, pg.errs[:3])
done('repo_event')
