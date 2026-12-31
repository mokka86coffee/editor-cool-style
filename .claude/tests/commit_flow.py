# The commit window around its checks: the hooks start at the opening; Enter while they run is kept and the commit follows by itself; the message
# of a commit that failed, or of a window closed by Esc, is there at the next opening; a tick taken off while git waits starts the hooks again.
#   D454 Enter kept while the hooks run outlives the start over that a tick or "без проверок" makes; all ticks off forget it
# The rest of the window is in commit_all.py (ticks), commit_term.py (push, failures, a second try), commit_race.py (a cancelled run).
#   python3 .claude/tests/commit_flow.py
from beacon_test import *

d = project({'a.txt': 'one\n', 'b.txt': 'one\n'}, git=True); ran = os.path.join(TMP, 'ran'); hook = os.path.join(d, '.git', 'hooks', 'pre-commit')
os.makedirs(os.path.dirname(hook), exist_ok=True); open(hook, 'w').write(f"#!/bin/sh\necho x >> '{ran}'\nsleep 1.5\n! git diff --cached | grep -q '^+FAIL'\n"); os.chmod(hook, 0o755)
git = lambda *c: subprocess.run(['git'] + list(c), cwd=d, capture_output=True, text=True, env=git_env()).stdout.strip()
def put(**f): [open(os.path.join(d, n + '.txt'), 'a').write(t + '\n') for n, t in f.items()]
runs = lambda: len(open(ran).read().split()) if os.path.exists(ran) else 0
def phase(pg, p): return waits(pg, f"!$('cm').hidden && cm.phase === '{p}'", p, 15)
def message(pg, t): pg.focus('#cmMsg'); key(pg, 'Meta+a', .05); pg.keyboard.type(t)
with browser() as br:
    srv = start(build(), d); pg = page(br, srv.url, init="localStorage.setItem('beacon-commit-push', '0')"); ready(pg)
    put(a='two'); key(pg, 'Alt+k'); ok = phase(pg, 'hook') and waits(pg, lambda s: runs() == 1, 'the hook'); check('opening starts the hooks', ok, runs())
    message(pg, 'early'); key(pg, 'Meta+Enter'); check('Enter while they run: kept', ev(pg, "cm.phase === 'hook' && cm.armed"), ev(pg, "[cm.phase, cm.armed]"))
    ok = phase(pg, 'done'); check('the commit follows by itself', ok and git('log', '-1', '--format=%s') == 'early' and runs() == 1, (git('log', '-1', '--format=%s'), runs())); key(pg, 'Escape')
    put(a='FAIL'); key(pg, 'Alt+k'); message(pg, 'kept'); key(pg, 'Meta+Enter'); ok = phase(pg, 'bad'); key(pg, 'Escape')
    check('a failed check: no commit', ok and git('log', '-1', '--format=%s') == 'early', git('log', '-1', '--format=%s'))
    git('checkout', '-q', 'HEAD', '--', 'a.txt'); put(a='three', b='two'); n = runs(); key(pg, 'Alt+k'); ok = phase(pg, 'ready')
    check('opened again: the message is there', ok and ev(pg, "$('cmMsg').value") == 'kept', ev(pg, "$('cmMsg').value"))
    ev(pg, "[...$('cmFiles').querySelectorAll('input')].find(b => cmList[+b.dataset.i].path === 'a.txt').click()"); ok = waits(pg, lambda s: runs() == n + 2, 'the hooks again') and phase(pg, 'ready')
    check('a tick taken off while git waits: the hooks run again', ok, (n, runs()))
    key(pg, 'Escape'); time.sleep(1); check('Esc while git waits: nothing is committed', git('log', '-1', '--format=%s') == 'early', git('log', '-1', '--format=%s'))
    # D454: Enter is kept through the start over
    last = lambda: git('log', '-1', '--format=%s'); tick = lambda n: ev(pg, "[...$('cmFiles').querySelectorAll('input')].find(b => cmList[+b.dataset.i].path === '%s').click()" % n)
    def early(m):                                                             # the window opened, its hooks running, Enter pressed
        n = runs(); key(pg, 'Alt+k'); phase(pg, 'hook'); waits(pg, lambda s: runs() == n + 1, 'the hook'); message(pg, m); key(pg, 'Meta+Enter', .05); return ev(pg, "cm.phase === 'hook' && cm.armed")
    a0 = early('tick off'); n = runs(); tick('a.txt'); again = waits(pg, lambda s: runs() == n + 1, 'the hooks again'); c = ev(pg, "[cm.phase, cm.armed, $('cmState').textContent, cmEl.classList.contains('armed')]")
    check('D454 a tick taken off after Enter: "сохраню после проверок" stays', a0 and again and c == ['hook', True, 'сохраню после проверок', True], c)
    ok = waits(pg, "cm.phase === 'done'", 'the commit by itself', 8)
    check('D454 the commit follows by itself, without the file taken off', ok and last() == 'tick off' and git('show', '--name-only', '--format=', 'HEAD') == 'b.txt', (ev(pg, 'cm.phase'), last(), git('show', '--name-only', '--format=', 'HEAD'))); key(pg, 'Escape')
    put(b='three'); a0 = early('no hooks'); n = runs(); ev(pg, "$('cmNoHook').click()"); ok = waits(pg, "cm.phase === 'done'", 'the commit without hooks', 8)
    check('D454 "без проверок" ticked after Enter: the commit follows by itself, no hooks', a0 and ok and last() == 'no hooks' and runs() == n, (ev(pg, 'cm.phase'), last(), n, runs())); key(pg, 'Escape')
    put(a='four', b='four'); a0 = early('none left'); ev(pg, "$('cmAll').click()"); off = waits(pg, "cm.phase === 'bad' && !cmBusy && cmNone()", 'all ticks off', 8); c = ev(pg, 'cm.armed')
    tick('a.txt'); ok = phase(pg, 'ready'); time.sleep(1)
    check('D454 all ticks taken off forget Enter: one put back, git waits, no commit', a0 and off and c is False and ok and ev(pg, 'cm.phase') == 'ready' and last() == 'no hooks', (c, ev(pg, 'cm.phase'), last())); key(pg, 'Escape')
    check('no page errors', not pg.errs, pg.errs)
done('commit_flow')
