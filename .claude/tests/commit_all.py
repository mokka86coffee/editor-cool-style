# The commit window takes everything: new (nested folder too), changed and deleted files, and a merge conflict fixed on disk with no "git add".
#   A1 open, message, Cmd+Enter: all four kinds of change are in the commit, the tree is clean
#   A2 a tick taken off (changed, new, deleted): not in the commit, stays on disk as it was
#   A3 a file made or changed while the window is open is not taken (ticks show it)
#   M1 a conflict fixed on disk, never "git add"-ed: in the commit, the merge is finished
#   M2 opened with markers: refused; fixed on disk, the disk button: the merge is finished
#   M3 (Н9) the tick of the fixed file cannot be taken off while the merge goes on: the merge commit holds the fixed file, not our version
#   D1 (D439) an unsaved file changed on disk: Alt+K, twice in a row and after one Cmd+S too, leaves the disk alone and opens nothing; Cmd+S twice writes it
#   python3 .claude/tests/commit_all.py [binary]        (no binary: build this tree)
import os, sys, subprocess, tempfile, time; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from beacon_test import *

os.environ.update(GIT_CONFIG_GLOBAL='/dev/null', GIT_CONFIG_NOSYSTEM='1')
binary = sys.argv[1] if len(sys.argv) > 1 else build()
def git(d, *a): return subprocess.run(['git', '-C', d] + list(a), capture_output=True, text=True).stdout
def put(d, p, s): os.makedirs(os.path.dirname(os.path.join(d, p)), exist_ok=True); open(os.path.join(d, p), 'w').write(s)
def repo():
    d = project({'mod.txt': 'one\n', 'del.txt': 'one\n', 'c.txt': 'base\n'}, git=True)
    git(d, 'config', 'user.name', 't'); git(d, 'config', 'user.email', 't@t'); return d
def dirty(d): put(d, 'mod.txt', 'two\n'); os.remove(os.path.join(d, 'del.txt')); put(d, 'new.txt', 'n\n'); put(d, 'deep/er/new.txt', 'n\n')
def merge(d):
    main = git(d, 'branch', '--show-current').strip()
    git(d, 'checkout', '-qb', 'side'); put(d, 'c.txt', 'side\n'); git(d, 'commit', '-qam', 'side')
    git(d, 'checkout', '-q', main); put(d, 'c.txt', 'main\n'); git(d, 'commit', '-qam', 'main'); git(d, 'merge', 'side')
    assert 'UU c.txt' in git(d, 'status', '--porcelain')
def head(d): return sorted(git(d, 'show', '--diff-merges=first-parent', '--name-status', '--format=', 'HEAD').split('\n'))[1:]
def status(d): return git(d, 'status', '--porcelain', '--untracked-files=all')
def ticks(pg): return ev(pg, "[...$('cmFiles').querySelectorAll('input')].map(b => [cmList[+b.dataset.i].path, b.checked])")
def ready_(pg): wait(pg, "!$('cm').hidden && cm.phase === 'ready' && !cm.staging", 'git to wait for the message', 15)
def untick(pg, p):
    ev(pg, "[...$('cmFiles').querySelectorAll('input')].find(b => cmList[+b.dataset.i].path === %r).click()" % p); time.sleep(1); ready_(pg)
def commit(pg):
    pg.focus('#cmMsg'); pg.keyboard.type('msg'); key(pg, 'Meta+Enter'); wait(pg, "cm.phase === 'done'", 'the commit', 15)

with browser() as br:
    def run(d, body):
        srv = start(binary, d, cwd=REPO, home=tempfile.mkdtemp(prefix='home-', dir=TMP)); pg = page(br, srv.url); ready(pg)
        ev(pg, "localStorage.setItem('beacon-commit-msg', ''), localStorage.setItem('beacon-commit-push', '0')")
        try: body(pg)
        finally: pg.context.close(); stop(srv)
    def opened(pg): ev(pg, "$('cmBtn').click()"); ready_(pg)

    d = repo(); dirty(d)
    def a1(pg):
        opened(pg); t = ticks(pg); check('A1 every file is listed and ticked', len(t) == 4 and all(c for _, c in t), t)
        commit(pg); h = head(d)
        check('A1 new, nested new, changed, deleted are in the commit', h == ['A\tdeep/er/new.txt', 'A\tnew.txt', 'D\tdel.txt', 'M\tmod.txt'], h)
        check('A1 the tree is clean', status(d) == '', status(d))
    run(d, a1)

    d2 = repo(); dirty(d2)
    def a2(pg):
        opened(pg)
        for p in ('mod.txt', 'new.txt', 'del.txt'): untick(pg, p)
        commit(pg); h, s = head(d2), status(d2)
        check('A2 unticked files are not in the commit', h == ['A\tdeep/er/new.txt'], h)
        check('A2 they stay uncommitted on disk, unstaged', s == ' D del.txt\n M mod.txt\n?? new.txt\n', s)
    run(d2, a2)

    d3 = repo(); put(d3, 'mod.txt', 'two\n')
    def a3(pg):
        opened(pg); put(d3, 'late.txt', 'l\n'); put(d3, 'mod.txt', 'three\n'); time.sleep(6); print('ticks after a change under the open window:', ticks(pg))
        commit(pg); h, s = head(d3), status(d3)
        check('A3 a file made or changed with the window open is not in the commit', h == ['M\tmod.txt'] and git(d3, 'show', 'HEAD:mod.txt') == 'two\n' and s == ' M mod.txt\n?? late.txt\n', (h, s))
    run(d3, a3)

    def merged(d): return len(git(d, 'rev-list', '--parents', '-n1', 'HEAD').split()) == 3 and not os.path.exists(os.path.join(d, '.git', 'MERGE_HEAD'))
    d4 = repo(); merge(d4); put(d4, 'c.txt', 'both\n')
    def m1(pg):
        opened(pg); print('M1 ticks:', ticks(pg)); commit(pg)
        check('M1 the fixed file is in the merge commit, the merge is finished', merged(d4) and git(d4, 'show', 'HEAD:c.txt') == 'both\n' and status(d4) == '', (git(d4, 'log', '--oneline', '-3'), status(d4)))
    run(d4, m1)

    d5 = repo(); merge(d5)
    def m2(pg):
        ev(pg, "$('cmBtn').click()"); wait(pg, "!$('cm').hidden && cm.phase === 'bad'", 'the refusal', 15)
        check('M2 markers: refused, the file stays in conflict', 'UU c.txt' in status(d5), (status(d5), ev(pg, "$('cmNote').textContent")))
        put(d5, 'c.txt', 'both\n'); time.sleep(1); ev(pg, "cmDisk()"); ready_(pg); commit(pg)
        check('M2 fixed on disk, the disk button: the merge is finished', merged(d5) and git(d5, 'show', 'HEAD:c.txt') == 'both\n' and status(d5) == '', (git(d5, 'log', '--oneline', '-3'), status(d5)))
    run(d5, m2)

    d6 = repo(); merge(d6); put(d6, 'c.txt', 'both\n'); put(d6, 'mod.txt', 'two\n')
    def m3(pg):
        opened(pg); untick(pg, 'c.txt'); t = ticks(pg)
        check('M3 the tick comes back, the note says why', len(t) == 2 and all(c for _, c in t) and 'идёт слияние' in ev(pg, "$('cmNote').textContent"), (t, ev(pg, "$('cmNote').textContent")))
        commit(pg)
        check('M3 the merge is finished with the fixed file', merged(d6) and git(d6, 'show', 'HEAD:c.txt') == 'both\n' and status(d6) == '', (merged(d6), git(d6, 'show', 'HEAD:c.txt'), status(d6)))
    run(d6, m3)

    d7 = repo(); was = git(d7, 'rev-parse', 'HEAD')
    def d1(pg):
        disk = lambda: open(os.path.join(d7, 'mod.txt')).read()
        open_file(pg, 'mod.txt'); type_text(pg, 'mine\n'); put(d7, 'mod.txt', 'theirs\n'); wait(pg, "cur.conflict", 'the change on disk to be seen', 10)
        ev(pg, "(() => { const was = snd; window.__errs = 0; snd = k => { if (k === 'err') __errs++; return was(k); }; })()"); key(pg, 'Alt+k', 1); n = ev(pg, '__errs'); key(pg, 'Alt+k', 1.5); m = ev(pg, "flashMsg && flashMsg[0]")
        check('D1 Alt+K twice: the disk keeps the text of the other program', disk() == 'theirs\n', disk())
        check('D1 the commit does not start, the status line says why', ev(pg, "$('cm').hidden") and git(d7, 'rev-parse', 'HEAD') == was and 'коммит не запускаю' in (m or ''), m)
        check('D1 … names the file and the reason, one sound', 'mod.txt' in (m or '') and 'изменён на диске' in (m or '') and n == 1, (m, n))
        ev(pg, "cmEl.hidden || cmClose()"); pg.focus('#ta'); key(pg, 'Meta+s', .2); key(pg, 'Alt+k', 1.5)
        check('D1 one Cmd+S, then Alt+K: still not written', disk() == 'theirs\n', disk())
        ev(pg, "cmEl.hidden || cmClose()"); pg.focus('#ta'); key(pg, 'Meta+s', .4); key(pg, 'Meta+s', 1)
        check('D1 Cmd+S twice writes the text of the editor', disk() == 'mine\n' and not ev(pg, "cur.dirty || cur.conflict"), disk())
        key(pg, 'Alt+k'); ready_(pg); check('D1 … and Alt+K opens the window', [p for p, _ in ticks(pg)] == ['mod.txt'], ticks(pg))
    run(d7, d1)
done('commit_all')
