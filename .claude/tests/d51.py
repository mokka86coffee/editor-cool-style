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
def prompt_is(pg, name):                                                      # what the panel shows, and what the page knows
    return waits(pg, lambda s: ev(pg, '!tm.busy && tmPrompt()') == name + ' ❯ ' and term_prompt(pg) == name + ' ❯', 'the prompt to name ' + name, 6)

binary = build()
with browser() as br:
    srv = start(binary, A, home=H)
    pg = page(br, srv.url); ready(pg); open_file(pg, 'slow.js')
    key(pg, 'Alt+t'); term_ready(pg)
    before = prompt_is(pg, 'projA')
    pg.focus('#ta'); key(pg, 'Alt+l'); ran = waits(pg, lambda s: sleeps_under(srv.p.pid), 'live to run', 10)
    ev(pg, "chroot('~/projB')"); wait(pg, "myDir === '~/projB'", 'projB')
    pr = prompt_is(pg, 'projB')
    check('1 после смены папки подсказка терминала — новая папка', before and pr, (before, ev(pg, 'tmPrompt()'), term_prompt(pg)))
    gone = waits(pg, lambda s: not sleeps_under(srv.p.pid), 'live gone on the server', 5)
    check('2 запущенный Live остановлен на сервере', ran and gone, (ran, sleeps_under(srv.p.pid)))
    term_run(pg, 'pwd'); out = "[...document.querySelectorAll('#tmLog .tl')].map(e => e.textContent).join('')"   # a long path goes over several rows
    said = waits(pg, lambda s: os.path.realpath(B) in ev(pg, out), 'the folder', 4)
    check('3 команда терминала идёт в новой папке', said, ev(pg, out)[-200:])
    term_run(pg, 'sleep 2', end=False)
    ev(pg, "chroot('~/projA')"); wait(pg, "myDir === '~/projA'", 'projA')
    pr = prompt_is(pg, 'projA')
    check('3b смена папки во время команды: после её конца подсказка — новая папка', pr, (ev(pg, 'tmPrompt()'), term_prompt(pg)))
    check('4 нет ошибок на странице', not pg.errs, pg.errs)
    stop(srv)
done('d51')
