# D28 D29 D31 D32 D33 D126: the commit window and the terminal strip.
#   D126 the post-commit hook (husky: its own "git add" + "git commit -n") runs to its end, also with the window closed by Esc meanwhile
#   D33  0x1e and other control bytes in a command's output arrive as printed; a fake end mark changes neither code nor folder
#   D29  commit.verbose=true: no diff in the message
#   D28  a file named "-x.txt" is unticked, ticked and committed
#   D31  all ticks off: the window says so, the old log is gone, Cmd+Enter neither ticks everything nor runs "git add -A"
#   D32  the window closed during push: push goes on and ends; Alt+K shows it while it runs
#   python3 .claude/tests/commit_term.py [binary]      (no binary: build this tree)
import os, sys, subprocess, time; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from beacon_test import *
from term_orphan import WS

binary = sys.argv[1] if len(sys.argv) > 1 else build()
def git(d, *a): return subprocess.run(['git', '-C', d] + list(a), capture_output=True, text=True).stdout

# ---- D33, over the socket: what the server sends is what the command printed
s0 = start(binary, project({'a.txt': 'x\n'})); w = WS(s0.url); root = w.call('hello', sid='D33')['dir']
out, end = w.term(root, r"printf 'a\036b\0360\036/\036c\001\033[0m\n'; false")
check('D33a 0x1e, 0x01, ESC arrive intact; a fake mark "<1e>0<1e>/<1e>" changes neither the code (1) nor the folder',
      out == 'a\x1eb\x1e0\x1e/\x1ec\x01\x1b[0m\n' and end['code'] == 1 and end['cwd'] not in ('/', ''), (out, end))
out, end = w.term(root, 'ps -ww -o args= -p $$; echo tail')
check('D33b the shell\'s own command line (ps) does not hold the mark: output is whole, code 0',
      'printf' in out and out.endswith('tail\n') and end['code'] == 0, (out[-120:], end))
stop(s0)

# ---- the commit window
d = project({'a.txt': 'one\n'}, git=True)
for c in (['config', 'user.name', 't'], ['config', 'user.email', 't@t'], ['config', 'commit.verbose', 'true']): git(d, *c)
bare = d + '-remote.git'; subprocess.run(['git', 'init', '-q', '--bare', bare], check=True)
hook = os.path.join(bare, 'hooks', 'pre-receive'); open(hook, 'w').write('#!/bin/sh\nsleep 4\n'); os.chmod(hook, 0o755)
git(d, 'remote', 'add', 'origin', bare)
open(os.path.join(d, 'a.txt'), 'a').write('two\n'); open(os.path.join(d, '-x.txt'), 'w').write('x\n')
LOG = "cmOut.textContent"
def box(path): return ev(pg, "(() => { const i = cmList.findIndex(f => f.path === %r); $('cmFiles').querySelector('input[data-i=\"' + i + '\"]').click(); })()" % path)
def staged(): return git(d, 'diff', '--cached', '--name-only').split()

with browser() as br:
    srv = start(binary, d, cwd=REPO); pg = page(br, srv.url); ready(pg)
    ev(pg, "localStorage.setItem('beacon-commit-msg', ''), localStorage.setItem('beacon-commit-push', '0')")
    key(pg, 'Alt+k'); wait(pg, "!$('cm').hidden && cm.phase === 'ready'", 'git to wait for the message', 10)
    msg = ev(pg, 'cmMsg.value')
    check('D29a commit.verbose=true: the message field gets no diff', 'diff' not in msg and '+two' not in msg, msg[:120])

    box('-x.txt'); off = waits(pg, lambda s: '-x.txt' not in staged() and ev(pg, "cm.phase === 'ready'"), 'unticked -x.txt', 10)
    box('-x.txt'); on = waits(pg, lambda s: '-x.txt' in staged() and ev(pg, "cm.phase === 'ready'"), 'ticked -x.txt', 10)
    check('D28a "-x.txt": the tick takes it out of the index and puts it back', off and on, (off, on, staged()))
    pg.focus('#cmMsg'); key(pg, 'Meta+a', .05); pg.keyboard.type('D28 D29 subject'); pg.click('#cmGo')
    wait(pg, "cm.phase === 'done'", 'the commit', 10)
    body = git(d, 'log', '-1', '--format=%B').strip()
    check('D28b D29b "-x.txt" is committed; the message is only what was typed', git(d, 'ls-files', '--', '-x.txt') == '-x.txt\n' and body == 'D28 D29 subject', body[:120])

    # D31
    pg.focus('#cmMsg'); key(pg, 'Escape')
    open(os.path.join(d, 'a.txt'), 'a').write('three\n'); open(os.path.join(d, 'b.txt'), 'w').write('b\n'); n0 = git(d, 'rev-list', '--count', 'HEAD')
    key(pg, 'Alt+k'); wait(pg, "!$('cm').hidden && cm.phase === 'ready'", 'git to wait again', 10)
    pg.click('#cmAll'); wait(pg, "cm.phase === 'bad' && !cmBusy", 'all ticks off', 10)
    log = ev(pg, LOG)
    check('D31a all ticks off: the log says "не выбрано", the old "проверки пройдены" is gone', 'не выбрано ни одного файла' in log and 'проверки пройдены' not in log and ev(pg, "$('cmNote').textContent") == 'не выбрано ни одного файла', log[:160])
    pg.focus('#cmMsg'); pg.keyboard.type('D31'); key(pg, 'Meta+Enter', 1.5)
    c = ev(pg, "({phase: cm.phase, ticked: [...$('cmFiles').querySelectorAll('input')].filter(b => b.checked).length})")
    check('D31b Cmd+Enter with nothing ticked: nothing ticked, nothing staged, no commit', c['phase'] == 'bad' and c['ticked'] == 0 and staged() == [] and git(d, 'rev-list', '--count', 'HEAD') == n0, (c, staged()))

    # D32
    pg.click('#cmAll'); wait(pg, "cm.phase === 'ready'", 'all ticked again', 10)
    ev(pg, "$('cmPush').checked = true"); pg.click('#cmGo'); wait(pg, "cm.phase === 'push' && cmBusy", 'push to start', 10)
    pg.focus('#cmMsg'); key(pg, 'Escape', .5)
    c = ev(pg, "({hidden: $('cm').hidden, phase: cm.phase, busy: cmBusy})")
    check('D32a Esc during push: the window closes, push goes on', c == {'hidden': True, 'phase': 'push', 'busy': True}, c)
    key(pg, 'Alt+k', .5); c = ev(pg, "({hidden: $('cm').hidden, phase: cm.phase, log: cmOut.textContent})")
    check('D32b Alt+K during push shows the window with the push running', not c['hidden'] and c['phase'] == 'push' and 'git push' in c['log'], c)
    pg.focus('#cmMsg'); key(pg, 'Escape')
    ok = waits(pg, "cm.phase === 'done'", 'push to end with the window closed', 15)
    check('D32c push ends with the window closed: the remote has the commit, the result is in the log', ok and git(bare, 'rev-parse', 'HEAD') == git(d, 'rev-parse', 'HEAD') and 'запушено' in ev(pg, LOG), ev(pg, 'cm.phase'))

    # D32: a failed push with the window closed; Alt+K shows it, the disk pushes again
    open(hook, 'w').write('#!/bin/sh\nsleep 3\nexit 1\n'); open(os.path.join(d, 'a.txt'), 'a').write('four\n')
    key(pg, 'Alt+k'); wait(pg, "!$('cm').hidden && cm.phase === 'ready'", 'git to wait (push 2)', 10)
    pg.focus('#cmMsg'); key(pg, 'Meta+a', .05); pg.keyboard.type('push fails'); ev(pg, "$('cmPush').checked = true"); pg.click('#cmGo')
    wait(pg, "cm.phase === 'push'", 'push 2 to start', 10); pg.focus('#cmMsg'); key(pg, 'Escape', .3)
    f = waits(pg, "cm.phase === 'pushfail' && flashMsg && flashMsg[0] === 'push не прошёл'", 'the failed push to show as a flash', 15)
    key(pg, 'Alt+k', .5); c = ev(pg, "({hidden: $('cm').hidden, phase: cm.phase, log: cmOut.textContent})")
    check('D32d push fails with the window closed: a flash says so; Alt+K shows the window with the error', f and not c['hidden'] and c['phase'] == 'pushfail' and 'push не прошёл' in c['log'], c)
    open(hook, 'w').write('#!/bin/sh\nexit 0\n'); pg.click('#cmGo')
    ok = waits(pg, "cm.phase === 'done'", 'the second push', 15)
    check('D32e the disk pushes again after the remote is fixed', ok and git(bare, 'rev-parse', 'HEAD') == git(d, 'rev-parse', 'HEAD'), ev(pg, 'cm.phase'))
    stop(srv)
# ---- D126: the post-commit hook runs to its end, and may commit again itself (husky: "git add" + "git commit -n")
d = project({'a.txt': 'one\n', 'version.txt': 'v1\n'}, git=True)
for c in (['config', 'user.name', 't'], ['config', 'user.email', 't@t']): git(d, *c)
ph = os.path.join(d, '.git', 'hooks', 'post-commit')
open(ph, 'w').write('#!/bin/sh\nsleep 2\necho v2 > version.txt\ngit add version.txt && git commit -n -m bump\necho "rc=$?" > hook-rc.txt\necho hook-end\n'); os.chmod(ph, 0o755)
open(os.path.join(d, 'a.txt'), 'a').write('two\n')
with browser() as br:
    srv = start(binary, d, cwd=REPO); pg = page(br, srv.url); ready(pg)
    ev(pg, "localStorage.setItem('beacon-commit-msg', ''), localStorage.setItem('beacon-commit-push', '0')")
    key(pg, 'Alt+k'); wait(pg, "!$('cm').hidden && cm.phase === 'ready'", 'git to wait for the message (D126)', 10)
    pg.focus('#cmMsg'); key(pg, 'Meta+a', .05); pg.keyboard.type('D126 subject'); pg.click('#cmGo')
    ok = waits(pg, "cm.phase === 'done'", 'the commit with its post-commit hook', 15); time.sleep(1)
    rc = open(os.path.join(d, 'hook-rc.txt')).read().strip() if os.path.exists(os.path.join(d, 'hook-rc.txt')) else None
    subj = git(d, 'log', '-2', '--format=%s').split('\n')[:2]
    st = git(d, 'status', '--porcelain', '--', 'version.txt')
    check('D126a post-commit with its own "git add" + "git commit -n": rc=0, two commits, version.txt clean, the hook\'s output in the log',
          ok and rc == 'rc=0' and subj == ['bump', 'D126 subject'] and st == '' and 'hook-end' in ev(pg, LOG), (ok, rc, subj, st, ev(pg, LOG)[-300:]))
    stop(srv)

# D126b: the window closed (Esc) while the post-commit hook still runs: git and the hook go on to the end, the result comes as a flash
for f in ('hook-rc.txt',): os.remove(os.path.join(d, f))
open(ph, 'w').write('#!/bin/sh\nsleep 2\necho v3 > version.txt\ngit add version.txt && git commit -n -m bump2\necho "rc=$?" > hook-rc.txt\n')
open(os.path.join(d, 'a.txt'), 'a').write('three\n')
with browser() as br:
    srv = start(binary, d, cwd=REPO); pg = page(br, srv.url); ready(pg)
    ev(pg, "localStorage.setItem('beacon-commit-msg', ''), localStorage.setItem('beacon-commit-push', '0')")
    key(pg, 'Alt+k'); wait(pg, "!$('cm').hidden && cm.phase === 'ready'", 'git to wait (D126b)', 10)
    pg.focus('#cmMsg'); key(pg, 'Meta+a', .05); pg.keyboard.type('D126 esc'); pg.click('#cmGo')
    for _ in range(100):
        if git(d, 'log', '-1', '--format=%s').strip() == 'D126 esc': break
        time.sleep(.05)
    pg.focus('#cmMsg'); key(pg, 'Escape', .3); hid = ev(pg, "$('cm').hidden")
    f = waits(pg, "flashMsg && flashMsg[0] === 'закоммичено'", 'the flash after the hook', 15); time.sleep(.5)
    rc = open(os.path.join(d, 'hook-rc.txt')).read().strip() if os.path.exists(os.path.join(d, 'hook-rc.txt')) else None
    subj = git(d, 'log', '-2', '--format=%s').split('\n')[:2]
    check('D126b Esc while post-commit runs: the window closes, the hook ends (rc=0, its own commit made), a flash says "закоммичено"',
          hid and f and rc == 'rc=0' and subj == ['bump2', 'D126 esc'] and git(d, 'status', '--porcelain', '--', 'version.txt') == '', (hid, f, rc, subj))
    stop(srv)
done('commit_term')
