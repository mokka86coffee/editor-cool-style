# C1: while the commit window is open and seen, its file list follows the repository by the event "repo" (Р55: no timer of its own; a change
#   made outside is found by the branch poll of 4 s or at a focus), with no ticks, message or scroll reset; it is repainted only when the set changed.
#   W1 a file made on disk shows up, unticked; ticks taken off or kept by hand and the message stay as they were
#   W2 20 s with nothing changed: no gitchanges, no git but the branch poll, the list is not repainted
#   W3 a file already in the commit and changed again: two rows, the taken part ticked and "изменён ещё раз" unticked;
#      ticking the second row stages the new edits, the file is one ticked row again
#   W4 "выбрать все" ticks the "изменён ещё раз" row too
#   W5 the window closed: no more gitchanges
#   W6 a save of the editor, a command of the terminal, a branch made there: each shows up without the branch poll
#   W7 an answer that failed is asked for again at the next focus; a change told while git is busy is not lost
#   W9 an upstream set in the terminal (git push -u) takes "ещё не на сервере" away
#   W10 an answer older than the last change that comes late does not leave an old list
#   W8 "выбрать все" over many files: the events of its own git add do not paint the old ticks back, every file is staged
#   W11 opening asks for the list twice (taking everything, when the hooks are through; the event of its own git add asks for nothing, Р73), the radar included, and not for the log; after the window is stopped and the disk pressed again
#      the ticks stay while git takes the new edits
#   W12 a file the pre-commit hook wrote into in place, not added: shown as changed again when git is ready, without an event
#   python3 .claude/tests/commit_watch.py [binary]      (no binary: build this tree)
import os, sys, subprocess, time; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from beacon_test import *

BIN = os.path.join(TMP, 'shim'); os.makedirs(BIN); LOG = os.path.join(BIN, 'log'); open(LOG, 'w').close(); real = shutil.which('git')
open(os.path.join(BIN, 'git'), 'w').write(f"#!/bin/sh\nprintf '%s\\t%s\\n' \"$PPID\" \"$*\" >> '{LOG}'\nexec '{real}' \"$@\"\n"); os.chmod(os.path.join(BIN, 'git'), 0o755)
os.environ.update(PATH=BIN + os.pathsep + os.environ['PATH'], GIT_CONFIG_GLOBAL='/dev/null', GIT_CONFIG_NOSYSTEM='1')
def runs(): return [l for l in open(LOG).read().splitlines() if l.startswith(f'{srv.p.pid}\t')]
# __noPoll: the branch poll of 4 s stands still, so only an event of the server can tell; __fail: the next gitchanges fails
INIT = "(() => { const si = setInterval; window.setInterval = (f, ms, ...a) => si(ms === 4000 ? () => { if (!window.__noPoll) f(); } : f, ms, ...a); })()"
binary = sys.argv[1] if len(sys.argv) > 1 else build()
def git(d, *a): return subprocess.run(['git', '-C', d] + list(a), capture_output=True, text=True).stdout
d = project({'a.txt': 'one\n', 'b.txt': 'one\n'}, git=True)
for c in (['config', 'user.name', 't'], ['config', 'user.email', 't@t']): git(d, *c)
open(os.path.join(d, 'a.txt'), 'a').write('two\n'); open(os.path.join(d, 'b.txt'), 'a').write('two\n')
def rows(path): return "[...$('cmFiles').querySelectorAll('input')].filter(b => cmList[+b.dataset.i] && cmList[+b.dataset.i].path === %r)" % path
def box(path, n=0): return ev(pg, "%s[%d].click()" % (rows(path), n))
COUNT = "(() => { if (!window.__chg) { window.__chg = 0; const c0 = call; call = (op, a) => { if (op === 'gitchanges') { __chg++; if (window.__fail) { __fail = false; return Promise.reject(Error('x')); } if (window.__hold) { __hold = false; return c0(op, a).then(r => new Promise(ok => { window.__free = () => ok(r); })); } } return c0(op, a); }; } return __chg; })()"

with browser() as br:
    srv = start(binary, d, cwd=REPO); pg = page(br, srv.url, init=INIT); ready(pg)
    ev(pg, "localStorage.setItem('beacon-commit-msg', ''), localStorage.setItem('beacon-commit-push', '0')"); ev(pg, COUNT)
    key(pg, 'Alt+k'); wait(pg, "!$('cm').hidden && cm.phase === 'ready'", 'git to wait for the message', 10)
    box('b.txt'); wait(pg, lambda s: 'b.txt' not in git(d, 'diff', '--cached', '--name-only').split() and ev(pg, "cm.phase === 'ready'"), 'b.txt unticked', 10)
    pg.focus('#cmMsg'); pg.keyboard.type('keep me')

    open(os.path.join(d, 'new.txt'), 'w').write('n\n')
    got = waits(pg, "cmList.some(f => f.path === 'new.txt')", 'new.txt in the list', 8)
    st = ev(pg, "({n: %s.map(b => b.checked), a: %s.map(b => b.checked), b: %s.map(b => b.checked), msg: cmMsg.value})" % (rows('new.txt'), rows('a.txt'), rows('b.txt')))
    check('W1 a new file shows up unticked; a.txt stays ticked, b.txt unticked, the message stays', got and st == {'n': [False], 'a': [True], 'b': [False], 'msg': 'keep me'}, st)

    time.sleep(6); ev(pg, "window.__first = $('cmFiles').firstElementChild"); n0 = ev(pg, '__chg'); g0 = len(runs()); time.sleep(20); n = ev(pg, '__chg') - n0; g = len(runs()) - g0
    print(f'open and idle, 20 s: gitchanges {n}, git {g}')
    check('W2 nothing changed for 20 s: no gitchanges, git of the branch poll only, the list is not repainted', n == 0 and g <= 6 and ev(pg, "$('cmFiles').firstElementChild === __first"), (n, g))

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

    time.sleep(1); wait(pg, "cm.phase === 'ready' && !cm.restart", 'git started over to wait', 10)   # closed at the very start of git, the kill comes before it and git stays
    key(pg, 'Escape'); wait(pg, "$('cm').hidden", 'the window to close', 5); time.sleep(1); n1 = ev(pg, '__chg')
    ev(pg, "window.__t0 = performance.now()"); wait(pg, "performance.now() - __t0 > 5000", 'five seconds', 8)
    check('W5 the window closed: no more gitchanges', ev(pg, '__chg') <= n1 + 1, (n1, ev(pg, '__chg')))

    # W6: nobody polls; the server tells by itself
    has = lambda f: "cmList.some(f => f.path === '%s')" % f
    for i in range(12): open(os.path.join(d, f'm{i}.txt'), 'w').write('m\n')
    open_file(pg, 'b.txt'); key(pg, 'Alt+t'); term_ready(pg); time.sleep(1); ev(pg, "window.__noPoll = true")
    ev(pg, 'cmOpen()'); wait(pg, "!$('cm').hidden && cm.phase === 'ready'", 'ready again', 10); time.sleep(1.5)
    ev(pg, "$('cmFiles').scrollTop = 40"); top = ev(pg, "$('cmFiles').scrollTop")
    ev(pg, "(ta.value += 'saved\\n', ta.dispatchEvent(new Event('input')), save())")
    check('W6a a save: b.txt changed again', waits(pg, "%s.length === 2" % rows('b.txt'), 'b.txt twice', 4), ev(pg, 'cmList'))
    check('W6a the scroll stays', top > 0 and ev(pg, "$('cmFiles').scrollTop") == top, top)
    term_run(pg, 'touch term.txt'); check('W6b a command of the terminal: its file, unticked', waits(pg, has('term.txt') + " && !%s[0].checked" % rows('term.txt'), 'term.txt', 4))
    term_run(pg, 'git checkout -qb topic'); check('W6c a branch made in the terminal', waits(pg, "$('cmBranch').textContent.startsWith('topic')", 'topic', 4), ev(pg, "$('cmBranch').textContent"))
    n0 = ev(pg, '__chg'); ev(pg, "dispatchEvent(new Event('focus'))"); time.sleep(1.5); check('W6d a focus with nothing changed: no gitchanges', ev(pg, '__chg') == n0, ev(pg, '__chg') - n0)

    # W9: an upstream appears with nothing ahead or behind it
    git(d, 'init', '-q', '--bare', os.path.join(TMP, 'far.git')); git(d, 'remote', 'add', 'far', os.path.join(TMP, 'far.git')); note = "$('cmBranch').textContent.includes('ещё не на сервере')"; was = ev(pg, note)
    term_run(pg, 'git push -q -u far topic'); check('W9 git push -u in the terminal: "ещё не на сервере" goes away', was and waits(pg, '!' + note, 'the upstream', 4), (was, ev(pg, "$('cmBranch').textContent")))

    # W7: rd.old = false and the radar's own reading out of the way, so the failure falls on the window
    ev(pg, "(window.__load = rdLoad, rdLoad = () => {}, window.__fail = true)"); term_run(pg, 'touch late.txt'); time.sleep(1.5); miss = not ev(pg, has('late.txt'))
    ev(pg, "dispatchEvent(new Event('focus'))"); check('W7a a failed answer: asked for again at the next focus', miss and waits(pg, has('late.txt'), 'late.txt', 4), miss)
    ev(pg, "cm.phase = 'push'"); term_run(pg, 'touch busy.txt'); time.sleep(1.5); miss = not ev(pg, has('busy.txt'))
    ev(pg, "(cm.phase = 'pushfail', cmState('bad', 'push не прошёл'))"); check('W7b told while git is busy: shown when it is over', miss and waits(pg, has('busy.txt'), 'busy.txt', 4), miss)
    ev(pg, "(cm.phase = 'ready', cmState('rdy', 'жду сообщение'))")

    # W10: the list asked for when git is ready again is answered late, and a file comes meanwhile
    time.sleep(1); ev(pg, "void (window.__hold = true)"); box('m0.txt'); held = waits(pg, "!!window.__free", 'the answer held', 10)
    term_run(pg, 'touch race.txt'); time.sleep(1.5); ev(pg, "__free()"); time.sleep(1.5)
    check('W10 an older answer that comes last does not leave an old list', held and ev(pg, has('race.txt')), (held, ev(pg, 'cmList.length')))
    ev(pg, "void (rdLoad = __load)")

    for i in range(12): git(d, 'reset', '-q', '--', f'm{i}.txt')
    ev(pg, 'readBranch()'); waits(pg, "%s[0].checked === false" % rows('m11.txt'), 'm*.txt unticked', 5); pg.click('#cmAll')
    allon = waits(pg, lambda s: ev(pg, "cm.phase === 'ready'") and not git(d, 'diff', '--name-only').split() and not git(d, 'ls-files', '-o').split(), 'all staged', 12)
    time.sleep(1); ticks = ev(pg, "[...$('cmFiles').querySelectorAll('input')].map(b => b.checked)")
    check('W8 "выбрать все" over many files: all staged and ticked, one row each', allon and all(ticks) and len(ticks) == ev(pg, 'cmList.length'), (git(d, 'status', '--short'), ticks))

    # W11: the window opens anew over an edit the radar knows already
    key(pg, 'Escape'); wait(pg, "$('cm').hidden", 'the window to close', 5); open(os.path.join(d, 'a.txt'), 'a').write('five\n'); time.sleep(2.5)
    ev(pg, "(() => { window.__log = 0; const c0 = call; call = (op, a) => { if (op === 'gitlog') __log++; return c0(op, a); }; })()"); n0 = ev(pg, '__chg')
    key(pg, 'Alt+k'); wait(pg, "!$('cm').hidden && cm.phase === 'ready'", 'ready', 10); time.sleep(2.5); n = ev(pg, '__chg') - n0; head = ev(pg, 'cm.head')
    check('W11a opening: 2 gitchanges, no gitlog, HEAD is known', n == 2 and ev(pg, '__log') == 0 and head == git(d, 'rev-parse', 'HEAD').strip(), (n, ev(pg, '__log'), head))
    pg.click('#cmStop'); wait(pg, "cm.phase === 'bad'", 'stopped', 5); time.sleep(1); open(os.path.join(d, 'a.txt'), 'a').write('six\n'); open(os.path.join(d, 'last.txt'), 'w').write('l\n'); time.sleep(1.5)
    ev(pg, "(() => { window.__off = 0; const p0 = cmFilesPaint; cmFilesPaint = (r, all) => { p0(r, all); if (/^(hook|ready)$/.test(cm.phase) && $('cmFiles').querySelector('input:not(:checked)')) __off++; }; })()")
    ev(pg, "void (window.__repo = topics.get('ws:repo'), topics.set('ws:repo', []))")          # the event of the add is late: git is ready before it
    ev(pg, 'cmDisk()'); wait(pg, "cm.phase === 'ready'", 'ready once more', 10); time.sleep(1); ev(pg, "void topics.set('ws:repo', __repo)")
    check('W11b the disk after a stop: the ticks never go out', ev(pg, '__off') == 0 and 'last.txt' in git(d, 'diff', '--cached', '--name-only').split(), ev(pg, '__off'))

    # W12: a hook writes into a file in place and does not add it (prettier --write); the system does not tell of it: the events are cut off
    key(pg, 'Escape'); wait(pg, "$('cm').hidden", 'the window to close', 5); time.sleep(2)
    hook = os.path.join(d, '.git', 'hooks', 'pre-commit'); open(hook, 'w').write('#!/bin/sh\necho hook >> a.txt\n'); os.chmod(hook, 0o755); open(os.path.join(d, 'a.txt'), 'a').write('seven\n'); time.sleep(2.5)
    ev(pg, "void (window.__repo = topics.get('ws:repo'), topics.set('ws:repo', []))")
    key(pg, 'Alt+k'); wait(pg, "!$('cm').hidden && cm.phase === 'ready'", 'ready after the hook', 10)
    check('W12 a hook rewrote a file in place: "изменён ещё раз" at once', waits(pg, "%s.length === 2" % rows('a.txt'), 'a.txt twice', 3), ev(pg, 'cmList'))
    ev(pg, "void topics.set('ws:repo', __repo)"); os.remove(hook)

    # W13: the opening stages once (Р74): its own "git add" is no news under a long hook, and a conflict it has named starts no gitprep
    key(pg, 'Escape'); wait(pg, "$('cm').hidden", 'the window to close', 5); open(hook, 'w').write('#!/bin/sh\nsleep 1\n'); os.chmod(hook, 0o755); open(os.path.join(d, 'long.txt'), 'w').write('l\n'); time.sleep(2.5)
    ev(pg, "(() => { window.__prep = []; const c0 = call; call = (op, a) => { if (op === 'gitprep') __prep.push(!!a.def); return c0(op, a); }; })()"); n0 = ev(pg, '__chg')
    key(pg, 'Alt+k'); wait(pg, "!$('cm').hidden && cm.phase === 'ready'", 'ready after a long hook', 10); time.sleep(1.5); got = (ev(pg, '__chg') - n0, ev(pg, '__prep'), ev(pg, 'cm.all'))
    check('W13a a hook of 1 s: 2 gitchanges, gitprep takes nothing itself, the try counts as "all"', got == (2, [False], True), got)
    key(pg, 'Escape'); wait(pg, "$('cm').hidden", 'the window to close', 5); open(os.path.join(d, 'bad.txt'), 'w').write('<<<<<<< a\n1\n=======\n2\n>>>>>>> b\n'); time.sleep(2.5); ev(pg, 'void (__prep.length = 0)')
    key(pg, 'Alt+k'); ok = waits(pg, "cm.phase === 'bad' && /есть конфликты — bad.txt/.test($('cmNote').textContent)", 'the refusal', 5)
    check('W13b a conflict block: refused by the opening, no gitprep', ok and ev(pg, '__prep') == [], (ok, ev(pg, '__prep')))
    open(os.path.join(d, 'bad.txt'), 'w').write('fixed\n'); time.sleep(1); ev(pg, 'cmDisk()'); ok = waits(pg, "cm.phase === 'ready'", 'ready after the fix', 10)
    check('W13c fixed on disk, the disk: everything is taken again', ok and ev(pg, '__prep') == [True] and 'bad.txt' in git(d, 'diff', '--cached', '--name-only').split(), (ok, ev(pg, '__prep')))
    os.remove(hook)
    check('no page errors', not pg.errs, pg.errs[:3])
done('commit_watch')
