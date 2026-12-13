# D51: after another folder is opened (Alt+O) the terminal prompt names the new folder and a running Live run is stopped on the server.
import os, sys; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from beacon_test import *
from term_orphan import tree, alive

H = os.path.join(TMP, 'home'); os.makedirs(H)
A, B = os.path.join(H, 'projA'), os.path.join(H, 'projB')
os.makedirs(A); os.makedirs(B)
open(os.path.join(A, 'slow.js'), 'w').write("require('child_process').spawn('sleep', ['41'], {stdio: 'ignore'});\nwhile (true) {}\n")
open(os.path.join(B, 'b.js'), 'w').write('const b = 1;\n')
def sleeps_under(pid): return [p for p, c in alive(tree(pid)).items() if c.endswith('sleep 41')]
def term_run(pg, cmd): pg.focus('#tmIn'); pg.keyboard.type(cmd); key(pg, 'Enter')

binary = build()
with browser() as br:
    srv = start(binary, A, home=H)
    pg = page(br, srv.url); ready(pg); open_file(pg, 'slow.js')
    key(pg, 'Alt+t'); wait(pg, "!$('term').hidden && tm.cwd", 'terminal')
    before = ev(pg, 'tmPrompt()')
    pg.focus('#ta'); key(pg, 'Alt+l'); ran = waits(pg, lambda s: sleeps_under(srv.p.pid), 'live to run', 10)
    ev(pg, "chroot('~/projB')"); wait(pg, "myDir === '~/projB'", 'projB')
    pr = waits(pg, "tmPrompt() === 'projB ❯ '", 'the prompt to name projB', 4)
    check('1 после смены папки подсказка терминала — новая папка', before == 'projA ❯ ' and pr, (before, ev(pg, 'tmPrompt()')))
    gone = waits(pg, lambda s: not sleeps_under(srv.p.pid), 'live gone on the server', 5)
    check('2 запущенный Live остановлен на сервере', ran and gone, (ran, sleeps_under(srv.p.pid)))
    term_run(pg, 'pwd'); wait(pg, '!tm.busy && !tm.fx.size', 'pwd')
    out = ev(pg, 'tmLog.innerText')
    check('3 команда терминала идёт в новой папке', os.path.realpath(B) in out or B in out, out[-200:])
    term_run(pg, 'sleep 2'); wait(pg, 'tm.busy', 'sleep 2')
    ev(pg, "chroot('~/projA')"); wait(pg, "myDir === '~/projA'", 'projA')
    pr = waits(pg, "!tm.busy && tmPrompt() === 'projA ❯ '", 'the prompt after sleep to name projA', 6)
    check('3b смена папки во время команды: после её конца подсказка — новая папка', pr, ev(pg, 'tmPrompt()'))
    check('4 нет ошибок на странице', not pg.errs, pg.errs)
    stop(srv)
done('d51')
