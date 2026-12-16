# D28 D29 D31 D32 D33 D126 D133: the commit window and the terminal strip.
#   D126 the post-commit hook (husky: its own "git add" + "git commit -n") runs to its end
#   D133 push starts only when the commit is over, post-commit and what it left running included; till then the window says the hook runs;
#        a failed post-commit stops the push; Esc while git has the message stops git with its hooks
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

# ---- D133: push waits for the whole commit: post-commit and what it left in the background; a failed post-commit stops the push
d = project({'a.txt': 'one\n'}, git=True)
for c in (['config', 'user.name', 't'], ['config', 'user.email', 't@t']): git(d, *c)
bare = d + '-remote.git'; subprocess.run(['git', 'init', '-q', '--bare', bare], check=True); git(d, 'remote', 'add', 'origin', bare)
seen = d + '-pre-receive.txt'; pr = os.path.join(bare, 'hooks', 'pre-receive')
open(pr, 'w').write('#!/bin/sh\ntest -f %s/marker && echo yes >> %s || echo no >> %s\n' % (d, seen, seen)); os.chmod(pr, 0o755)
ph = os.path.join(d, '.git', 'hooks', 'post-commit'); mk = os.path.join(d, 'marker')
open(ph, 'w').write('#!/bin/sh\nsleep 1\n( sleep 3; echo bg-out; echo done > marker ) &\n'); os.chmod(ph, 0o755)
open(os.path.join(d, '.gitignore'), 'w').write('marker\n'); open(os.path.join(d, 'a.txt'), 'a').write('two\n')
def commit(pg, subject):
    key(pg, 'Alt+k'); wait(pg, "!$('cm').hidden && cm.phase === 'ready'", 'git to wait for the message (%s)' % subject, 10)
    pg.focus('#cmMsg'); key(pg, 'Meta+a', .05); pg.keyboard.type(subject); pg.click('#cmGo')
def watch(pg, t=20):                                                          # (phase, state, marker there) at each change, till the run is over
    out, last, t0 = [], None, time.time()
    while time.time() - t0 < t:
        s = (ev(pg, 'cm.phase'), ev(pg, "$('cmState').textContent"), os.path.exists(mk))
        if s != last: out.append(s); last = s
        if s[0] in ('done', 'pushfail', 'bad', ''): break
        time.sleep(.05)
    return out
with browser() as br:
    srv = start(binary, d, cwd=REPO); pg = page(br, srv.url); ready(pg)
    ev(pg, "localStorage.setItem('beacon-commit-msg', ''), localStorage.setItem('beacon-commit-push', '1')")
    commit(pg, 'D133 bg'); tr = watch(pg)
    pushed = open(seen).read().split() if os.path.exists(seen) else []
    early = [x for x in tr if not x[2] and (x[0] in ('push', 'done') or x[1] == 'готово')]
    check('D133a post-commit left a process running (sleep 3): no push and no "готово" before it ends, the window says the hook runs, its output is in the log',
          tr[-1][0] == 'done' and pushed == ['yes'] and not early and any('хук' in x[1] for x in tr) and 'bg-out' in ev(pg, LOG), (tr, pushed, ev(pg, LOG)[-200:]))
    key(pg, 'Escape', .3)
    open(ph, 'w').write('#!/bin/sh\nsleep 1\necho hook-broke\nexit 4\n'); open(os.path.join(d, 'a.txt'), 'a').write('three\n')
    commit(pg, 'D133 fail'); tr = watch(pg); time.sleep(.5)
    check('D133b post-commit fails (exit 4): the commit stays, no push, the window says post-commit failed with its code',
          tr[-1][0] == 'pushfail' and git(d, 'log', '-1', '--format=%s').strip() == 'D133 fail' and git(bare, 'log', '-1', '--format=%s').strip() == 'D133 bg'
          and open(seen).read().split() == ['yes'] and 'post-commit' in ev(pg, LOG) and '4' in ev(pg, LOG).split('post-commit')[-1], (tr, ev(pg, LOG)[-200:]))
    key(pg, 'Escape', .3)
    # D133c: Esc while git has the message and post-commit runs: git stops with its hooks
    os.remove(mk); open(ph, 'w').write('#!/bin/sh\nsleep 3\necho done > marker\n'); open(os.path.join(d, 'a.txt'), 'a').write('four\n')
    commit(pg, 'D133 esc')
    for _ in range(100):
        if git(d, 'log', '-1', '--format=%s').strip() == 'D133 esc': break
        time.sleep(.05)
    pg.focus('#cmMsg'); key(pg, 'Escape', .3); hid = ev(pg, "$('cm').hidden"); time.sleep(4.5)
    check('D133c Esc while post-commit runs: the window closes, git and the hook are stopped (no marker), nothing is pushed',
          hid and not os.path.exists(mk) and open(seen).read().split() == ['yes'] and ev(pg, 'cm.phase') == '', (hid, os.path.exists(mk), ev(pg, 'cm.phase')))
    stop(srv)
# ---- D133d: the window says which step git is at (pre-commit, writing, post-commit, push), big; "готово" only after all of them.
# post-commit makes a second commit (as the owner's update-version does): both reach the remote
d = project({'a.txt': 'one\n'}, git=True)
for c in (['config', 'user.name', 't'], ['config', 'user.email', 't@t']): git(d, *c)
bare = d + '-remote.git'; subprocess.run(['git', 'init', '-q', '--bare', bare], check=True); git(d, 'remote', 'add', 'origin', bare)
hk = os.path.join(d, '.git', 'hooks')
open(os.path.join(hk, 'pre-commit'), 'w').write('#!/bin/sh\nsleep 2\n')
open(os.path.join(hk, 'post-commit'), 'w').write('#!/bin/sh\n[ -n "$INNER" ] && exit 0\nsleep 2\necho "Теги уйдут на сервер вместе с обычным git push."\necho v >> ver.txt\ngit add ver.txt\nINNER=1 git commit -q --no-verify -m bump\n')
for h in ('pre-commit', 'post-commit'): os.chmod(os.path.join(hk, h), 0o755)
open(os.path.join(d, 'a.txt'), 'a').write('two\n')
def look(pg): return ev(pg, "[cm.phase, ($('cmStep') || {}).textContent || '', $('cmState').textContent]") + [git(bare, 'log', '--format=%s').splitlines()[:2]]
with browser() as br:
    srv = start(binary, d, cwd=REPO); pg = page(br, srv.url); ready(pg)
    ev(pg, "localStorage.setItem('beacon-commit-msg', ''), localStorage.setItem('beacon-commit-push', '1')")
    key(pg, 'Alt+k'); tr, last, t0 = [], None, time.time()
    while time.time() - t0 < 30:
        s = look(pg)
        if s != last: tr.append(s); last = s
        if s[0] == 'ready' and not any(x[0] == 'save' for x in tr):
            pg.focus('#cmMsg'); key(pg, 'Meta+a', .05); pg.keyboard.type('D133 step'); pg.click('#cmGo')
        if s[0] in ('done', 'pushfail', 'bad', '') and len(tr) > 1: break
        time.sleep(.05)
    pre = any(x[0] == 'hook' and 'pre-commit' in x[1] for x in tr); post = any(x[0] == 'save' and 'post-commit' in x[1] for x in tr)
    push = any(x[0] == 'push' and 'push' in x[1] for x in tr)
    first_done = next((x for x in tr if x[0] == 'done' or 'готово' in x[2]), None)
    check('D133d the window shows the step big: "pre-commit" during pre-commit, "post-commit" during post-commit, push, then "готово" with both commits on the remote',
          pre and post and push and tr[-1][0] == 'done' and first_done is not None and first_done[3] == ['bump', 'D133 step']
          and git(bare, 'log', '-2', '--format=%s').split('\n')[:2] == ['bump', 'D133 step'] and 'запушено' not in ev(pg, LOG).split('Теги уйдут')[0],
          (tr, git(bare, 'log', '-2', '--format=%s')))
    stop(srv)
done('commit_term')
