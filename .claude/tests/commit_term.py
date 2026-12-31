# D28 D29 D31 D32 D33 D126 D133 D138: the commit window and the terminal strip.
#   D126 the post-commit hook (husky: its own "git add" + "git commit -n") runs to its end
#   D133 push starts only when the commit is over, post-commit and what it left running included; till then the window says the hook runs;
#        a failed post-commit stops the push; Esc while git has the message stops git with its hooks
#   D138 a commit tried again after a failed pre-commit takes the working tree as it is now: what the first try staged, the edits
#        made since (by hand or by the hook), new files when the first try took everything; unsaved editor buffers are saved first
#   D33  0x1e and other control bytes in a command's output arrive as printed; a fake end mark changes neither code nor folder
#   D29  commit.verbose=true: no diff in the message
#   D28  a file named "-x.txt" is unticked, ticked and committed
#   D31  all ticks off: the window says so, the old log is gone, Cmd+Enter neither ticks everything nor runs "git add -A"
#   D32  the window closed during push: push goes on and ends; Alt+K shows it while it runs
#   D453 push failed with the window open, then Esc: with nothing new to commit Alt+K shows that window again and the disk pushes; with
#        new edits it is the usual window, and its push takes both commits; the failed push of one folder is never repeated in another
#   D144 opening the window takes everything ("git add -A"): after a merge with a conflict fixed on disk (the merge commit goes through),
#        after a page reload with a file staged by hand; a conflict block left in a file stops the commit and the window names the file
#   NV   the tick "без проверок": git commit --no-verify, the pre-commit hook does not run (ticked at once after opening too: the stop
#        that beats the start of git starts it over); the tick is off at each opening
#   LNK  a failed commit: file names in the log, and in the note under the list (LNK3), are links; a click opens the file (at line:col when the output has one), the window closes
#   python3 .claude/tests/commit_term.py [binary]      (no binary: build this tree)
import os, re, sys, subprocess, time; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from beacon_test import *
from term_orphan import WS, ways

binary = sys.argv[1] if len(sys.argv) > 1 else build()
def git(d, *a): return subprocess.run(['git', '-C', d] + list(a), capture_output=True, text=True, env=git_env()).stdout

# ---- D33, over the socket: what the server sends is what the command printed
for way in ways():
    s0 = start(binary, project({'a.txt': 'x\n'})); w = WS(s0.url); root = w.call('hello', sid='D33')['dir']
    out, end = w.term(root, r"printf 'a\036b\0360\036/\036c\001\033[0m\n'; false")
    check(way + ' D33a 0x1e, 0x01, ESC arrive intact; a fake mark "<1e>0<1e>/<1e>" changes neither the code (1) nor the folder',
          out == 'a\x1eb\x1e0\x1e/\x1ec\x01\x1b[0m\n' and end['code'] == 1 and end['cwd'] not in ('/', ''), (out, end))
    out, end = w.term(root, 'ps -ww -o args= -p $$; echo tail')
    check(way + ' D33b the shell\'s own command line (ps) does not hold the mark: output is whole, code 0',
          ('printf' in out or re.search(r'zsh (\+Z )?-il\n', out)) and out.endswith('tail\n') and end['code'] == 0, (out[-120:], end))
    stop(s0)

# ---- the commit window
d = project({'a.txt': 'one\n'}, git=True)
for c in (['config', 'user.name', 't'], ['config', 'user.email', 't@t'], ['config', 'commit.verbose', 'true']): git(d, *c)
bare = bare_remote(d)
hook = os.path.join(bare, 'hooks', 'pre-receive'); open(hook, 'w').write('#!/bin/sh\nsleep 4\n'); os.chmod(hook, 0o755)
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
# ---- D453: a failed push outlives Esc
d = project({'a.txt': 'one\n'}, git=True); other = project({'z.txt': 'one\n'}, git=True)
bare = bare_remote(d); obare = bare_remote(other); hook = os.path.join(bare, 'hooks', 'pre-receive')
def remote(ok): open(hook, 'w').write('#!/bin/sh\nexit %d\n' % (0 if ok else 1)); os.chmod(hook, 0o755)
def head(r): return git(r, 'rev-parse', '-q', '--verify', 'main').strip()
def fail_push(subject):                                                       # a commit whose push fails while the window is open, then Esc
    remote(False); open(os.path.join(d, 'a.txt'), 'a').write(subject + '\n'); key(pg, 'Alt+k'); wait(pg, "!$('cm').hidden && cm.phase === 'ready'", 'git to wait (%s)' % subject, 10)
    pg.focus('#cmMsg'); key(pg, 'Meta+a', .05); pg.keyboard.type(subject); ev(pg, "$('cmPush').checked = true"); pg.click('#cmGo')
    ok = waits(pg, "cm.phase === 'pushfail' && !cmBusy", 'the push to fail', 15); pg.focus('#cmMsg'); key(pg, 'Escape', .3); return ok and ev(pg, "$('cm').hidden")
with browser() as br:
    srv = start(binary, d, cwd=REPO, home=TMP); pg = page(br, srv.url); ready(pg); ev(pg, "localStorage.setItem('beacon-commit-msg', '')")
    f = fail_push('D453 one'); key(pg, 'Alt+k'); back = waits(pg, "!$('cm').hidden", 'the window again', 5)
    c = ev(pg, "({phase: cm.phase, state: $('cmState').textContent, bad: cmEl.classList.contains('bad'), log: cmOut.textContent})")
    check('D453a push failed, Esc, Alt+K with nothing new: the window is back with "push не прошёл"', f and back and c['phase'] == 'pushfail' and c['state'] == 'push не прошёл' and c['bad'] and 'push не прошёл' in c['log'], c)
    remote(True); ok = back and (pg.click('#cmGo') or waits(pg, "cm.phase === 'done'", 'the push again', 15))
    check('D453b the disk pushes that commit', ok and head(bare) == head(d), (ev(pg, 'cm.phase'), head(bare), head(d))); ev(pg, 'cmClose()')

    f = fail_push('D453 two'); remote(True); open(os.path.join(d, 'a.txt'), 'a').write('new work\n'); key(pg, 'Alt+k')
    ok = waits(pg, "!$('cm').hidden && cm.phase === 'ready'", 'the usual window', 10); c = ev(pg, "({phase: cm.phase, log: cmOut.textContent})")
    check('D453c push failed, Esc, a new edit, Alt+K: the usual window, the hooks run', f and ok and 'push не прошёл' not in c['log'], c)
    pg.focus('#cmMsg'); key(pg, 'Meta+a', .05); pg.keyboard.type('D453 three'); pg.click('#cmGo'); ok = waits(pg, "cm.phase === 'done'", 'commit and push', 15)
    check('D453d its commit and push take both commits', ok and head(bare) == head(d) and git(bare, 'log', '-2', '--format=%s', 'main').split('\n')[:2] == ['D453 three', 'D453 two'], git(bare, 'log', '-3', '--format=%s', 'main')); ev(pg, 'cmClose()')

    f = fail_push('D453 four'); remote(True); was = head(bare); mine = ev(pg, 'myDir')
    pg.evaluate('p => chroot(p)', other); wait(pg, f"myDir !== {mine!r}", 'the other folder', 10); ev(pg, 'palette(false)'); ev(pg, 'cmOpen()'); time.sleep(.5)
    c = ev(pg, "({hidden: $('cm').hidden, flash: flashMsg && flashMsg[0]})")
    check('D453e another folder with nothing to commit: no window of the failed push', f and c['hidden'] and 'нечего коммитить' in (c['flash'] or '') and head(obare) == '' and head(bare) == was, (c, head(obare)))
    ev(pg, "$('cm').hidden = false"); ev(pg, 'cmDisk()'); time.sleep(1); c = ev(pg, "({phase: cm.phase, note: $('cmNote').textContent})"); ev(pg, "$('cm').hidden = true")
    check('D453f the disk of that push in another folder pushes nothing', head(obare) == '' and c['phase'] == 'pushfail' and 'другой папк' in c['note'], (c, head(obare)))
    other2 = ev(pg, 'myDir'); pg.evaluate('p => chroot(p)', d); wait(pg, f"myDir !== {other2!r}", 'the first folder', 10); ev(pg, 'palette(false)'); ev(pg, 'cmOpen()')
    back = waits(pg, "!$('cm').hidden && cm.phase === 'pushfail'", 'the window of the failed push', 5); ok = back and (pg.click('#cmGo') or waits(pg, "cm.phase === 'done'", 'the push again', 15))
    check('D453g back in its own folder: the window and the push again', ok and head(bare) == head(d) != was, (ev(pg, 'cm.phase'), head(bare), head(d)))
    check('D453 no page errors', not pg.errs, pg.errs)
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
bare = bare_remote(d)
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
          tr[-1][0] == 'done' and git(d, 'log', '-1', '--format=%s').strip() == 'D133 fail' and git(bare, 'log', '-1', '--format=%s').strip() == 'D133 bg'
          and open(seen).read().split() == ['yes'] and 'post-commit' in ev(pg, LOG) and '4' in ev(pg, LOG).split('post-commit')[-1], (tr, ev(pg, LOG)[-200:]))
    # Н8: the disk after it is dead, with "и push" and without: not lit, and a click or Cmd+Enter starts nothing, though there is something to commit
    def dead(name):
        open(os.path.join(d, 'a.txt'), 'a').write(name + '\n'); n = git(d, 'rev-list', '--count', 'HEAD').strip()
        ev(pg, "window.__sent = [], window.__call = window.__call || call, call = (op, a) => { __sent.push(op); return __call(op, a); }, 0")
        look = ev(pg, "(s => [cmEl.className, s.boxShadow, s.animationName, getComputedStyle($('cmGo').querySelector('svg')).filter])(getComputedStyle($('cmGo')))")
        pg.click('#cmGo'); time.sleep(1); pg.focus('#cmMsg'); pg.keyboard.type('again'); key(pg, 'Meta+Enter'); time.sleep(1.5)
        sent = [x for x in ev(pg, '__sent') if x in ('gitpush', 'gitprep', 'gitmsg', 'gitstage')]; ev(pg, "call = __call, 0")
        check('Н8 %s: the disk is not lit and not red' % name, 'bad' not in look[0].split() and look[1:] == ['none', 'none', 'none'], look)
        check('Н8 %s: the disk starts neither a push nor a commit' % name, not sent and ev(pg, 'cm.phase') == 'done' and git(d, 'rev-list', '--count', 'HEAD').strip() == n, (sent, ev(pg, 'cm.phase')))
        check('Н8 %s: "отправить всё равно" is not offered' % name, 'всё равно' not in ev(pg, LOG), ev(pg, LOG)[-200:])
        key(pg, 'Escape', .3); ev(pg, "localStorage.setItem('beacon-commit-msg', ''), 0")
    dead('with push')
    ev(pg, "localStorage.setItem('beacon-commit-push', '0')"); commit(pg, 'N8 no push'); watch(pg); time.sleep(.5); dead('without push')
    ev(pg, "localStorage.setItem('beacon-commit-push', '1')")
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
bare = bare_remote(d)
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
# ---- D138: the second try after a failed pre-commit takes what changed since the first one
# pre-commit fails while the marker is missing; mode "hook" also changes a.txt before failing (lint-staged fixing a file)
d = project({'a.txt': 'one\n', 'k.txt': 'k\n'}, git=True)
for c in (['config', 'user.name', 't'], ['config', 'user.email', 't@t']): git(d, *c)
mk = d + '-pass'; hk = os.path.join(d, '.git', 'hooks', 'pre-commit')
def hook(fix=False): open(hk, 'w').write('#!/bin/sh\n[ -f "%s" ] && exit 0\n%secho "hook: errors"\nexit 1\n' % (mk, 'echo hookfix >> a.txt\n' if fix else '')); os.chmod(hk, 0o755)
def wr(name, t, mode='a'): open(os.path.join(d, name), mode).write(t)
def stat(): return sorted(git(d, 'show', '--name-only', '--format=', 'HEAD').split())
def ticks(): return ev(pg, "cmList.filter((f, i) => $('cmFiles').querySelector('input[data-i=\"' + i + '\"]').checked).map(f => f.path).sort()")
def attempt(pg, subject):                                                        # the disk once more: the list, then git; the message once git waits
    pg.click('#cmGo'); ok = waits(pg, "cm.phase === 'ready'", 'git to wait (' + subject + ')', 15); seen = ticks()
    pg.focus('#cmMsg'); key(pg, 'Meta+a', .05); pg.keyboard.type(subject); pg.click('#cmGo')
    return ok and waits(pg, "cm.phase === 'done'", 'the commit ' + subject, 15), seen
def fail_first(pg):
    if os.path.exists(mk): os.remove(mk)
    if not ev(pg, "$('cm').hidden"): pg.focus('#cmMsg'); key(pg, 'Escape', .3)
    key(pg, 'Alt+k'); return waits(pg, "!$('cm').hidden && cm.phase === 'bad' && !cmBusy", 'the first try to fail', 15)
with browser() as br:
    srv = start(binary, d, cwd=REPO); pg = page(br, srv.url); ready(pg)
    ev(pg, "localStorage.setItem('beacon-commit-msg', ''), localStorage.setItem('beacon-commit-push', '0')")
    # a: everything taken at the first try; then a.txt edited again and a new file made
    hook(); wr('a.txt', 'two\n'); wr('b.txt', 'b\n', 'w'); f = fail_first(pg)
    wr('a.txt', 'fix\n'); wr('c.txt', 'c\n', 'w'); open(mk, 'w').write('')
    ok, seen = attempt(pg, 'D138a'); body = git(d, 'show', 'HEAD:a.txt')
    check('D138a first try took everything and failed; a.txt edited and c.txt made after it: the second try ticks and commits all of it, nothing left over',
          f and ok and seen == ['a.txt', 'b.txt', 'c.txt'] and stat() == ['a.txt', 'b.txt', 'c.txt'] and body == 'one\ntwo\nfix\n' and git(d, 'status', '--porcelain') == '', (f, ok, seen, stat(), body, git(d, 'status', '--porcelain')))
    # b: the hook itself changes a.txt and fails (lint-staged): the second try takes its change
    hook(fix=True); wr('a.txt', 'three\n'); f = fail_first(pg); open(mk, 'w').write('')
    ok, seen = attempt(pg, 'D138b'); body = git(d, 'show', 'HEAD:a.txt')
    check('D138b the hook changed a.txt and failed: the second try commits the change too, nothing left over',
          f and ok and body.endswith('three\nhookfix\n') and git(d, 'status', '--porcelain') == '', (f, ok, body, git(d, 'status', '--porcelain')))
    # c: files picked by hand in the window (opening ticks both k.txt and e.txt, e.txt unticked after the failed try): the second try takes
    #    k.txt as it is now, e.txt stays out (D144: opening always takes everything, the pick is made in the window)
    hook(); wr('k.txt', 'k2\n'); wr('e.txt', 'e\n', 'w'); f = fail_first(pg)
    box('e.txt'); f = f and waits(pg, lambda s: 'e.txt' not in staged() and ev(pg, "cm.phase === 'bad' && !cmBusy"), 'unticked e.txt (D138c)', 15)
    wr('k.txt', 'k3\n'); wr('g.txt', 'g\n', 'w'); open(mk, 'w').write('')
    ok, seen = attempt(pg, 'D138c'); body = git(d, 'show', 'HEAD:k.txt')
    check('D138c files picked by hand: the second try takes the picked k.txt with its later edit; e.txt and the new g.txt stay out',
          f and ok and seen == ['k.txt'] and stat() == ['k.txt'] and body == 'k\nk2\nk3\n', (f, ok, seen, stat(), body))
    git(d, 'add', '-A'); git(d, 'commit', '-qm', 'rest', '--no-verify')
    # d: an edit made in the editor after the failed try and not saved: the disk saves it first, the commit has it
    hook(); wr('a.txt', 'four\n'); f = fail_first(pg); key(pg, 'Escape')
    open_file(pg, 'a.txt'); pg.focus('#ta'); key(pg, 'Meta+ArrowDown', .05); pg.keyboard.insert_text('unsaved\n'); time.sleep(.3); open(mk, 'w').write('')
    dirty = ev(pg, "order.filter(x => x.dirty).length")
    key(pg, 'Alt+k'); ok = waits(pg, "!$('cm').hidden && cm.phase === 'ready'", 'git to wait (D138d)', 15); seen = ticks()
    pg.focus('#cmMsg'); key(pg, 'Meta+a', .05); pg.keyboard.type('D138d'); pg.click('#cmGo')
    ok = ok and waits(pg, "cm.phase === 'done'", 'the commit D138d', 15); body = git(d, 'show', 'HEAD:a.txt')
    check('D138d a.txt edited in the editor after the failed try, not saved: the commit saves it first and takes it; nothing unsaved is left',
          f and dirty == 1 and ok and body.endswith('four\nunsaved\n') and ev(pg, "order.filter(x => x.dirty).length") == 0 and git(d, 'status', '--porcelain') == '', (f, dirty, ok, seen, body, git(d, 'status', '--porcelain')))
    # e: the note under the list says the unsaved files will be saved, not that they will be left out
    ev(pg, "order[0].dirty = true, cmPaint()"); note = ev(pg, "$('cmNote').textContent"); ev(pg, "order[0].dirty = false, cmPaint()")
    check('D138e the note under the list: "сохраню 1 файл перед коммитом"', note == 'сохраню 1 файл перед коммитом', note)
    # f: a buffer left unsaved while git already runs: the disk saves it, starts git over on the saved files, then commits
    pg.focus('#cmMsg'); key(pg, 'Escape', .3); wr('k.txt', 'k4\n'); key(pg, 'Alt+k'); ok = waits(pg, "!$('cm').hidden && cm.phase === 'ready'", 'git to wait (D138f)', 15)
    ev(pg, "ta.value = ta.value + 'late\\n', ta.dispatchEvent(new Event('input'))"); dirty = ev(pg, "order.filter(x => x.dirty).length")
    pg.focus('#cmMsg'); key(pg, 'Meta+a', .05); pg.keyboard.type('D138f'); pg.click('#cmGo')
    ok = ok and waits(pg, "cm.phase === 'done'", 'the commit D138f', 20); body = git(d, 'show', 'HEAD:a.txt')
    check('D138f an edit left unsaved while git waits for the message: the disk saves it, git starts over, the commit has it',
          ok and dirty == 1 and body.endswith('unsaved\nlate\n') and git(d, 'log', '-1', '--format=%s').strip() == 'D138f' and git(d, 'status', '--porcelain') == '', (ok, dirty, body, git(d, 'status', '--porcelain')))
    # g: the same start over, but Esc while the unsaved file is still being saved: git must not start again behind the closed window
    pg.focus('#cmMsg'); key(pg, 'Escape', .3); wr('k.txt', 'k5\n'); key(pg, 'Alt+k'); ok = waits(pg, "!$('cm').hidden && cm.phase === 'ready'", 'git to wait (D138g)', 15)
    ev(pg, "window.__save0 = save, window.__saving = false, save = async function () { if (cm.restart === 'fresh') { window.__saving = [cm.phase, cmBusy, Date.now()]; await new Promise(r => setTimeout(r, 1500)); } return __save0(); }")
    ev(pg, "ta.value = ta.value + 'esc\\n', ta.dispatchEvent(new Event('input'))")
    pg.focus('#cmMsg'); key(pg, 'Meta+a', .05); pg.keyboard.type('D138g'); pg.click('#cmGo')
    sv = waits(pg, "window.__saving", 'the save before the start over (D138g)', 10)
    busy = ev(pg, "[cm.phase, cmBusy, Date.now() - window.__saving[2]]")         # the gap between the killed git and the new one: still busy, Enter must not go to the dead git
    pg.focus('#cmMsg'); key(pg, 'Escape', .3); time.sleep(4)
    st = ev(pg, "[$('cm').hidden, cm.phase, cmBusy, cm.armed]"); ev(pg, "save = __save0")
    check('D138g Esc while the unsaved file is saved before git starts over: the window stays closed, git does not run, nothing is committed',
          ok and sv and busy[1] and busy[2] < 1200 and st == [True, '', False, False] and git(d, 'log', '-1', '--format=%s').strip() == 'D138f', (ok, sv, busy, st, git(d, 'log', '-1', '--format=%s')))
    # h: Alt+K while a file cannot be saved yet (the formatter is still on it): the window does not open silently
    ev(pg, "cur.dirty = true, cur.fmting = true, flashMsg = null"); key(pg, 'Alt+k'); time.sleep(1.5)
    st = ev(pg, "[$('cm').hidden, flashMsg && flashMsg[0]]"); ev(pg, "cur.fmting = false")
    check('D138h a file the formatter still holds: Alt+K says the files are not saved instead of doing nothing',
          st[0] and 'не все файлы сохранены' in (st[1] or ''), st)
    stop(srv)
# ---- D144: opening the window takes everything
d = project({'m.txt': 'one\n'}, git=True)
for c in (['config', 'user.name', 't'], ['config', 'user.email', 't@t']): git(d, *c)
def wr(name, t, mode='w'): open(os.path.join(d, name), mode).write(t)
git(d, 'checkout', '-q', '-b', 'side'); wr('m.txt', 'side\n'); git(d, 'commit', '-qam', 'side')
git(d, 'checkout', '-q', '-'); wr('m.txt', 'main\n'); git(d, 'commit', '-qam', 'main'); git(d, 'merge', 'side')
with browser() as br:
    srv = start(binary, d, cwd=REPO); pg = page(br, srv.url); ready(pg)
    ev(pg, "localStorage.setItem('beacon-commit-msg', ''), localStorage.setItem('beacon-commit-push', '0')")
    # a: the conflict block is still in m.txt: git does not start, the window names the file
    key(pg, 'Alt+k'); ok = waits(pg, "!$('cm').hidden && cm.phase === 'bad' && !cmBusy", 'the conflict to stop the commit (D144a)', 15); log = ev(pg, LOG)
    check('D144a m.txt still holds a conflict block: no commit, the window says "нельзя закоммитить: есть конфликты — m.txt", m.txt stays unresolved (UU)',
          ok and 'нельзя закоммитить: есть конфликты — m.txt' in log and 'git commit' not in log and git(d, 'status', '--porcelain').startswith('UU m.txt') and git(d, 'log', '-1', '--format=%s').strip() == 'main', (ok, log[-300:], git(d, 'log', '-1', '--format=%s'), git(d, 'status', '--porcelain')))
    # LNK1: "m.txt" in that line is a link: a click opens it and closes the window
    links = ev(pg, "[...cmOut.querySelectorAll('.cmLink')].map(a => a.textContent)")
    if links: pg.click('#cmOut .cmLink'); time.sleep(.3)
    ok = waits(pg, "$('cm').hidden && cur && cur.path === 'm.txt'", 'm.txt to open from the conflict line (LNK1)', 5)
    check('LNK1 "есть конфликты — m.txt": m.txt is a link, a click opens it and closes the window', ok and links == ['m.txt'], (links, ev(pg, "[$('cm').hidden, cur && cur.path]")))
    if not ev(pg, "$('cm').hidden"): pg.focus('#cmMsg'); key(pg, 'Escape', .3)
    # LNK3: the note under the list ("нельзя закоммитить: есть конфликты — m.txt") has m.txt as a link too: a click opens it and closes the window
    key(pg, 'Alt+k'); ok = waits(pg, "!$('cm').hidden && cm.phase === 'bad' && !cmBusy", 'the conflict again (LNK3)', 15)
    ok = ok and waits(pg, "$('cmNote').querySelectorAll('.cmLink').length > 0", 'a link in the note (LNK3)', 5)
    note = ev(pg, "[$('cmNote').textContent, [...$('cmNote').querySelectorAll('.cmLink')].map(a => a.textContent)]")
    if ok: pg.click('#cmNote .cmLink'); time.sleep(.3)
    ok = ok and waits(pg, "$('cm').hidden && cur && cur.path === 'm.txt'", 'm.txt to open from the note (LNK3)', 5)
    check('LNK3 the note "есть конфликты — m.txt": m.txt is a link, a click opens it and closes the window',
          ok and note[1] == ['m.txt'] and note[0] == 'нельзя закоммитить: есть конфликты — m.txt', (ok, note, ev(pg, "[$('cm').hidden, cur && cur.path]")))
    if not ev(pg, "$('cm').hidden"): pg.focus('#cmMsg'); key(pg, 'Escape', .3)
    # b: the conflict fixed and saved, a new file made: Alt+K ticks everything and the merge commit goes through
    wr('m.txt', 'both\n'); wr('n.txt', 'n\n')
    key(pg, 'Alt+k'); ok = waits(pg, "!$('cm').hidden && cm.phase === 'ready'", 'git to wait (D144b)', 15); seen = ticks()
    pg.focus('#cmMsg'); key(pg, 'Meta+a', .05); pg.keyboard.type('D144b merge'); pg.click('#cmGo')
    ok = ok and waits(pg, "cm.phase === 'done'", 'the merge commit D144b', 15); parents = git(d, 'rev-list', '--parents', '-1', 'HEAD').split()
    check('D144b after a merge with a conflict fixed on disk: every file ticked, the merge commit (two parents) is made, nothing left over',
          ok and seen == ['m.txt', 'n.txt'] and len(parents) == 3 and git(d, 'show', 'HEAD:m.txt') == 'both\n' and git(d, 'status', '--porcelain') == '', (ok, seen, parents, git(d, 'status', '--porcelain')))
    # c: a file staged by hand, a new one not, the page reloaded: Alt+K ticks and stages both
    wr('p.txt', 'p\n'); git(d, 'add', 'p.txt'); wr('q.txt', 'q\n'); pg.reload(); ready(pg)
    key(pg, 'Alt+k'); ok = waits(pg, "!$('cm').hidden && cm.phase === 'ready'", 'git to wait (D144c)', 15); seen = ticks()
    check('D144c after a reload with p.txt staged by hand and q.txt new: both ticked and staged',
          ok and seen == ['p.txt', 'q.txt'] and sorted(staged()) == ['p.txt', 'q.txt'], (ok, seen, staged()))
    pg.focus('#cmMsg'); key(pg, 'Escape', .3)
    stop(srv)
# ---- LNK2: a pre-commit hook fails with ESLint-style output: the paths are links, line:col opens the file there
d = project({'src/a.js': 'one\ntwo\nthree x\nfour\n', 'pkg/lib/b.js': 'b\n'}, git=True)
for c in (['config', 'user.name', 't'], ['config', 'user.email', 't@t']): git(d, *c)
open(os.path.join(d, 'src/a.js'), 'a').write('five\n')
hk = os.path.join(d, '.git', 'hooks', 'pre-commit')
open(hk, 'w').write('#!/bin/sh\necho\necho "$PWD/src/a.js"\necho "  3:7  error  \'x\' is not defined  no-undef"\necho\necho "lib/b.js:1:1: warning"\necho "src/nope.js:1:1: error"\necho "1 problem"\nexit 1\n'); os.chmod(hk, 0o755)
with browser() as br:
    srv = start(binary, d, cwd=REPO); pg = page(br, srv.url); ready(pg)
    ev(pg, "localStorage.setItem('beacon-commit-msg', ''), localStorage.setItem('beacon-commit-push', '0')")
    key(pg, 'Alt+k'); ok = waits(pg, "!$('cm').hidden && cm.phase === 'bad' && !cmBusy", 'the hook to fail (LNK2)', 15)
    ok = ok and waits(pg, "cmOut.querySelectorAll('.cmLink').length >= 3", 'links in the log (LNK2)', 5)
    links = ev(pg, "[...cmOut.querySelectorAll('.cmLink')].map(a => [a.textContent, a.dataset.path, a.dataset.line || ''])")
    check('LNK2a the absolute path, "3:7" under it and lib/b.js (from a subfolder) are links; src/nope.js (not on disk) is not',
          ok and [l[1] for l in links] == ['src/a.js', 'src/a.js', 'pkg/lib/b.js'] and links[1][2] == '3' and 'src/nope.js' not in str(links), (ok, links, ev(pg, LOG)[-300:]))
    if ok: ev(pg, "[...cmOut.querySelectorAll('.cmLink')].find(a => a.textContent === '3:7').scrollIntoView()"); pg.click('#cmOut .cmLink >> text="3:7"'); time.sleep(.3)
    ok = waits(pg, "$('cm').hidden && cur && cur.path === 'src/a.js'", 'src/a.js to open (LNK2b)', 5)
    at = ev(pg, "cur ? caret() : null")
    check('LNK2b a click on "3:7" opens src/a.js with the caret on line 3, column 7, the window closed', ok and at == [2, 6], (ok, at))
    stop(srv)
# ---- NV: "без проверок" = git commit --no-verify: a failing pre-commit does not run; the tick is off at each opening
d = project({'a.txt': 'one\n'}, git=True)
for c in (['config', 'user.name', 't'], ['config', 'user.email', 't@t']): git(d, *c)
open(os.path.join(d, 'a.txt'), 'a').write('two\n'); ran = d + '-hook-ran'
hk = os.path.join(d, '.git', 'hooks', 'pre-commit'); open(hk, 'w').write('#!/bin/sh\nsleep 2\ntouch "%s"\necho "hook: errors"\nexit 1\n' % ran); os.chmod(hk, 0o755)
with browser() as br:
    srv = start(binary, d, cwd=REPO); pg = page(br, srv.url); ready(pg)
    ev(pg, "localStorage.setItem('beacon-commit-msg', ''), localStorage.setItem('beacon-commit-push', '0')")
    # a: without the tick the hook runs and the commit fails
    key(pg, 'Alt+k'); ok = waits(pg, "!$('cm').hidden && cm.phase === 'bad' && !cmBusy", 'the hook to fail (NVa)', 15)
    ok = ok and waits(pg, "cmOut.textContent.includes('hook: errors')", "the hook's output (NVa)", 5)
    check('NVa no tick: the pre-commit hook runs (its mark is made) and the commit fails', ok and os.path.exists(ran), (ok, ev(pg, LOG)[-200:]))
    os.remove(ran); pg.focus('#cmMsg'); key(pg, 'Escape', .3)
    # b: the window opened again: the tick is off; ticked while the hook sleeps, git starts over with --no-verify and the commit goes through
    key(pg, 'Alt+k'); w1 = waits(pg, "!$('cm').hidden && cm.phase === 'hook' && cmBusy", 'git to start (NVb)', 15); off = ev(pg, "$('cmNoHook').checked")
    ev(pg, "$('cmNoHook').click()"); w2 = waits(pg, "cm.phase === 'ready' && cm.nohook", 'git to wait without the hooks (NVb)', 15)
    pg.focus('#cmMsg'); key(pg, 'Meta+a', .05); pg.keyboard.type('NVb subject'); pg.click('#cmGo')
    w3 = waits(pg, "cm.phase === 'done'", 'the commit NVb', 15); time.sleep(2.5); log = ev(pg, LOG); ok = [w1, w2, w3] == [True] * 3
    check('NVb the tick off at opening; ticked: "git commit --no-verify", the hook never ran, the log says "проверки пропущены", the commit is made',
          ok and off is False and not os.path.exists(ran) and 'проверки пропущены' in log and '--no-verify' in log and git(d, 'log', '-1', '--format=%s').strip() == 'NVb subject', ([w1, w2, w3], off, os.path.exists(ran), ev(pg, "[cm.phase, cmBusy, cm.armed, cm.restart, $('cmState').textContent, cmMsg.value]"), log[-300:]))
    # c: the next opening has the tick off again, and the hook runs
    open(os.path.join(d, 'a.txt'), 'a').write('three\n'); pg.focus('#cmMsg'); key(pg, 'Escape', .3)
    key(pg, 'Alt+k'); ok = waits(pg, "!$('cm').hidden && cm.phase === 'bad' && !cmBusy", 'the hook to fail again (NVc)', 15)
    check('NVc opened again: the tick is off and the hook runs again', ok and ev(pg, "$('cmNoHook').checked") is False and os.path.exists(ran), (ok, ev(pg, "$('cmNoHook').checked")))
    pg.focus('#cmMsg'); key(pg, 'Escape', .3)
    stop(srv)
done('commit_term')
