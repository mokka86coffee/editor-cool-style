# a work tree of git inside the project: is it a changed file for the page, for the commit window, for the index?
from beacon_test import *
os.environ.update(GIT_CONFIG_GLOBAL='/dev/null', GIT_CONFIG_NOSYSTEM='1')
W = '.claude/worktrees/agent-x'
CHG = "rd.chg.map(f => f.st + f.path).sort().join(' ')"
def g(d, *a): return subprocess.run(['git', *a], cwd=d, env=git_env(), capture_output=True, text=True)
binary = build()
def mk(): return project({'a.ts': 'const a = 1;\n'}, git=True)
with browser() as br:
    # 1. seen by the radar, then removed with the window of the commit never opened
    p = mk(); srv = start(binary, p, cwd=REPO); pg = page(br, srv.url); ready(pg); waits(pg, "rd.msg === 'изменений нет'", 'radar')
    g(p, 'worktree', 'add', '-q', W, '-b', 'tmp-x'); time.sleep(4)
    print('git  :', repr(g(p, 'status', '--porcelain', '-uall').stdout)); print('page :', ev(pg, CHG), '| branch:', ev(pg, "$('gitBranch').textContent"), flush=True)
    check('a work tree inside is not a changed file', ev(pg, CHG) == '', ev(pg, CHG))
    print('remove rc', g(p, 'worktree', 'remove', W).returncode); time.sleep(4)
    print('git  :', repr(g(p, 'status', '--porcelain', '-uall').stdout)); print('page :', repr(ev(pg, CHG)))
    check('removed: gone from the page without a restart', ev(pg, CHG) == '', ev(pg, CHG)); pg.close(); stop(srv)
    # 2. the commit window opened while it is there, then the tree removed
    p = mk(); g(p, 'worktree', 'add', '-q', W, '-b', 'tmp-x'); open(os.path.join(p, 'new.ts'), 'w').write('x\n')
    srv = start(binary, p, cwd=REPO); pg = page(br, srv.url); ready(pg); time.sleep(2)
    key(pg, 'Escape'); open_file(pg, 'a.ts'); pg.click('#cmBtn'); wait(pg, "!$('cm').hidden && cm.phase === 'ready'", 'the commit window')
    print('window:', ev(pg, "cmList.map(f => f.x + f.y + f.path).join(' ')")); idx = g(p, 'ls-files', '-s').stdout; print('index :', idx)
    check('the index has no gitlink', '160000' not in idx); check('the new file is in the index', 'new.ts' in idx)
    g(p, 'worktree', 'remove', '--force', W); time.sleep(4)
    print('removed, git:', repr(g(p, 'status', '--porcelain', '-uall').stdout), 'page:', ev(pg, CHG))
    check('removed after the window: nothing is left of it', 'agent-x' not in g(p, 'status', '--porcelain', '-uall').stdout)
done('nested_worktree')
