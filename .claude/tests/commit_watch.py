# C1: while the commit window is open and seen, its file list follows the disk (every ~2 s and when the browser window gets focus back),
#   with no ticks, message or scroll reset; it is repainted only when the set changed; asking stops once the window is closed.
#   W1 a file made on disk shows up, unticked; ticks taken off or kept by hand and the message stay as they were
#   W2 the list is not repainted while nothing changed
#   W3 a file already in the commit and changed again: two rows, the taken part ticked and "изменён ещё раз" unticked;
#      ticking the second row stages the new edits, the file is one ticked row again
#   W4 "выбрать все" ticks the "изменён ещё раз" row too
#   W5 the window closed: no more gitchanges
#   python3 .claude/tests/commit_watch.py [binary]      (no binary: build this tree)
import os, sys, subprocess, time; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from beacon_test import *

binary = sys.argv[1] if len(sys.argv) > 1 else build()
def git(d, *a): return subprocess.run(['git', '-C', d] + list(a), capture_output=True, text=True).stdout
d = project({'a.txt': 'one\n', 'b.txt': 'one\n'}, git=True)
for c in (['config', 'user.name', 't'], ['config', 'user.email', 't@t']): git(d, *c)
open(os.path.join(d, 'a.txt'), 'a').write('two\n'); open(os.path.join(d, 'b.txt'), 'a').write('two\n')
def rows(path): return "[...$('cmFiles').querySelectorAll('input')].filter(b => cmList[+b.dataset.i] && cmList[+b.dataset.i].path === %r)" % path
def box(path, n=0): return ev(pg, "%s[%d].click()" % (rows(path), n))
COUNT = "(() => { if (!window.__chg) { window.__chg = 0; const c0 = call; call = (op, a) => { if (op === 'gitchanges') __chg++; return c0(op, a); }; } return __chg; })()"

with browser() as br:
    srv = start(binary, d, cwd=REPO); pg = page(br, srv.url); ready(pg)
    ev(pg, "localStorage.setItem('beacon-commit-msg', ''), localStorage.setItem('beacon-commit-push', '0')"); ev(pg, COUNT)
    key(pg, 'Alt+k'); wait(pg, "!$('cm').hidden && cm.phase === 'ready'", 'git to wait for the message', 10)
    box('b.txt'); wait(pg, lambda s: 'b.txt' not in git(d, 'diff', '--cached', '--name-only').split() and ev(pg, "cm.phase === 'ready'"), 'b.txt unticked', 10)
    pg.focus('#cmMsg'); pg.keyboard.type('keep me')

    open(os.path.join(d, 'new.txt'), 'w').write('n\n')
    got = waits(pg, "cmList.some(f => f.path === 'new.txt')", 'new.txt in the list', 8)
    st = ev(pg, "({n: %s.map(b => b.checked), a: %s.map(b => b.checked), b: %s.map(b => b.checked), msg: cmMsg.value})" % (rows('new.txt'), rows('a.txt'), rows('b.txt')))
    check('W1 a new file shows up unticked; a.txt stays ticked, b.txt unticked, the message stays', got and st == {'n': [False], 'a': [True], 'b': [False], 'msg': 'keep me'}, st)

    ev(pg, "window.__first = $('cmFiles').firstElementChild"); n0 = ev(pg, '__chg')
    waits(pg, "__chg >= %d" % (n0 + 2), 'two more asks', 8)
    check('W2 nothing changed: two more asks, the list is not repainted', ev(pg, "__chg") >= n0 + 2 and ev(pg, "$('cmFiles').firstElementChild === __first"), ev(pg, '__chg'))

    open(os.path.join(d, 'a.txt'), 'a').write('three\n')
    two = waits(pg, "%s.length === 2" % rows('a.txt'), 'a.txt twice', 8)
    st = ev(pg, "%s.map(b => [b.checked, b.closest('label').textContent.includes('изменён ещё раз')])" % rows('a.txt'))
    check('W3a a.txt staged and changed again: two rows, the taken part ticked, "изменён ещё раз" unticked', two and st == [[True, False], [False, True]], st)
    box('a.txt', 1)
    one = waits(pg, lambda s: git(d, 'diff', '--name-only').split() == [] or 'a.txt' not in git(d, 'diff', '--name-only').split(), 'a.txt staged whole', 10) and \
          waits(pg, "%s.length === 1 && %s[0].checked" % (rows('a.txt'), rows('a.txt')), 'a.txt one row', 10)
    check('W3b the tick on "изменён ещё раз" stages the new edits: one ticked row', one, git(d, 'diff', '--name-only'))

    open(os.path.join(d, 'a.txt'), 'a').write('four\n')
    waits(pg, "%s.length === 2 && cm.phase !== 'hook'" % rows('a.txt'), 'a.txt twice again', 10)
    wait(pg, "cm.phase === 'ready'", 'ready', 10); pg.click('#cmAll')
    allon = waits(pg, lambda s: 'a.txt' not in git(d, 'diff', '--name-only').split() and 'new.txt' in git(d, 'diff', '--cached', '--name-only').split(), 'all staged', 10)
    check('W4 "выбрать все" ticks "изменён ещё раз" too: the new edits are staged', allon, (git(d, 'diff', '--name-only'), git(d, 'diff', '--cached', '--name-only')))

    key(pg, 'Escape'); wait(pg, "$('cm').hidden", 'the window to close', 5); n1 = ev(pg, '__chg')
    ev(pg, "window.__t0 = performance.now()"); wait(pg, "performance.now() - __t0 > 5000", 'five seconds', 8)
    check('W5 the window closed: no more gitchanges', ev(pg, '__chg') <= n1 + 1, (n1, ev(pg, '__chg')))
    check('no page errors', not pg.errs, pg.errs[:3])
done('commit_watch')
