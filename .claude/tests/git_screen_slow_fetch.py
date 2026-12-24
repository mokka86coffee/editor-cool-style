# The git screen while its opening fetch hangs: the history and the files of a commit show and the arrows go through the commits, the fetch
# still marked as running. The remote here is an ssh address and ssh is a script that waits: no network.
#   python3 .claude/tests/git_screen_slow_fetch.py
from beacon_test import *
import signal

d = project({'a.txt': 'one\n'}, git=True); g = lambda *c: subprocess.run(['git'] + list(c), cwd=d, check=True, env=git_env())
for n in ('two', 'three'): open(os.path.join(d, n + '.txt'), 'w').write(n + '\n'); g('add', '-A'); g('commit', '-qm', n)
asked = os.path.join(TMP, 'asked'); ssh = os.path.join(TMP, 'slow-ssh'); open(ssh, 'w').write(f"#!/bin/sh\necho $$ >> '{asked}'\nexec sleep 40\n"); os.chmod(ssh, 0o755)
g('remote', 'add', 'origin', 'ssh://nowhere.invalid/x.git'); os.environ['GIT_SSH_COMMAND'] = ssh
def end():                                                                    # the waiting scripts, by the pids they wrote (exec keeps the pid)
    for p in open(asked).read().split() if os.path.exists(asked) else []:
        with contextlib.suppress(ProcessLookupError): os.kill(int(p), signal.SIGTERM)
atexit.register(end)
with browser() as br:
    srv = start(build(), d); pg = page(br, srv.url); ready(pg); key(pg, 'Alt+g')
    F = lambda js: next(f for f in pg.frames if '/git' in f.url).evaluate(js)
    HANGS = "document.getElementById('fetchB').className === 'run'"; SHOWN = "[...document.querySelectorAll('#diff .fs')].map(e => e.textContent).join('|')"
    ok = waits(pg, lambda s: os.path.exists(asked), 'git to ask the remote') and waits(pg, lambda s: 'three.txt' in F(SHOWN) and 'читаю' not in F(SHOWN), 'the files of the last commit'); check('the last commit and its files show while the fetch hangs', ok and F(HANGS) and os.path.exists(asked), (F(SHOWN), F(HANGS), os.path.exists(asked)))
    for name in ('two.txt', 'a.txt'):
        F("window.dispatchEvent(new KeyboardEvent('keydown', {key: 'ArrowDown', code: 'ArrowDown', bubbles: true}))"); ok = waits(pg, lambda s: name in F(SHOWN) and 'читаю' not in F(SHOWN), name)
        check(f'↓: the next commit ({name}), the fetch still hangs', ok and F(HANGS), (F(SHOWN), F(HANGS)))
    check('no page errors', not pg.errs, pg.errs)
done('git_screen_slow_fetch')
