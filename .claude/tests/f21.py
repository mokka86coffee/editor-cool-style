# F21: Tab and the grey rest of a command in the terminal (js/tools/terminal.js, op tcomplete in termcomplete.go). The grey rest from the
# history and → / Tab take it; Tab on a path: one folder is written out with "/", several give the common part and a list, Tab again walks
# the list, Esc puts it away; a name with a space goes in quotes; git subcommands, branches after git checkout, npm scripts; after "cd "
# the opened folder comes first while the terminal is elsewhere, then the folders of recent cd commands.
# The line here is Beacon's own (Windows, bash, BEACON_TERM=line): with zsh the grey rest and Tab are those of zsh (term_zle.py).
#   python3 .claude/tests/f21.py
import os, sys, subprocess; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from beacon_test import *

PJ = '{"name": "p", "scripts": {"build": "echo b", "test": "echo t"}}'
os.environ['BEACON_TERM'] = 'line'; binary = build()
with browser() as br:
    d = project({'app.ts': 'const a = 1;\n', 'sample-a.txt': 'a', 'sample-b.txt': 'b', 'src/x.ts': 'x', 'My Docs/n.txt': 'n', 'package.json': PJ}, git=True)
    for b in ('feature-x', 'fix-1'): subprocess.run(['git', 'branch', b], cwd=d, check=True)
    srv = start(binary, d)
    pg = page(br, srv.url); ready(pg)
    ev(pg, "termToggle(true)"); pg.focus('#tmIn'); wait(pg, "tm.cwd !== ''", 'the terminal folder'); ev(pg, "tm.hist = []")
    def line(t): pg.fill('#tmIn', ''); pg.keyboard.type(t); time.sleep(.15)
    def val(): return ev(pg, "tmIn.value")
    def menu(): return ev(pg, "tmMenuEl.hidden ? null : [...tmMenuEl.children].map(e => e.textContent + (e.className ? '*' : ''))")

    line('ls sr'); key(pg, 'Tab')
    check('one folder: written out with "/"', waits(pg, "tmIn.value === 'ls src/'", 'ls src/'), val())
    line('cat sa'); key(pg, 'Tab')
    check('several: the common part and a list', waits(pg, "tmIn.value === 'cat sample-' && !tmMenuEl.hidden", 'list') and menu() == ['sample-a.txt', 'sample-b.txt'], [val(), menu()])
    key(pg, 'Tab')
    check('Tab again walks the list', val() == 'cat sample-a.txt' and menu() == ['sample-a.txt*', 'sample-b.txt'], [val(), menu()])
    key(pg, 'Escape')
    check('Esc puts the list away, the terminal keeps the focus', menu() is None and ev(pg, "document.activeElement.id") == 'tmIn' and val() == 'cat sample-a.txt', [menu(), val()])
    line('cat My'); key(pg, 'Tab')
    check('a name with a space: in quotes, open for a folder', waits(pg, "tmIn.value === 'cat \"My Docs/'", 'quoted'), val())
    line('git ch'); key(pg, 'Tab')
    check('git ch + Tab → git checkout', val() == 'git checkout ', val())
    key(pg, 'Tab')
    check('git checkout + Tab → the branches', waits(pg, "!tmMenuEl.hidden", 'branches') and {'feature-x', 'fix-1'} <= set(menu() or []), menu())
    line('npm run b'); key(pg, 'Tab')
    check('npm run b + Tab → the script', waits(pg, "tmIn.value === 'npm run build '", 'npm'), val())

    # D141: Tab on a word starting with "-" after a git subcommand offers that subcommand's flags, not the ones already in the line
    line('git commit --amend --no-ed'); key(pg, 'Tab')
    check('D141: git commit --amend --no-ed + Tab → --no-edit', val() == 'git commit --amend --no-edit ', val())
    line('git commit --no'); key(pg, 'Tab')
    check('D141: several flags: the common part and the list', val() == 'git commit --no-' and menu() == ['--no-edit', '--no-verify'], [val(), menu()])
    key(pg, 'Escape')
    line('git commit --amend --am'); key(pg, 'Tab')
    check('D141: a flag already in the line is not offered again', val() == 'git commit --amend --am' and menu() is None, [val(), menu()])
    line('git push --force-'); key(pg, 'Tab')
    check('D141: git push --force- + Tab → --force-with-lease', val() == 'git push --force-with-lease ', val())
    line('git checkout -'); key(pg, 'Tab')
    check('D141: git checkout - + Tab → its flags', '-b' in (menu() or []) and '--detach' in (menu() or []), [val(), menu()])
    key(pg, 'Escape')
    line('git stash p'); key(pg, 'Tab')
    check('D141: git stash p + Tab → git stash pop', val() == 'git stash pop ', val())

    ev(pg, "tm.hist = ['echo hello-ghost']"); line('echo he')
    check('the grey rest from the history', ev(pg, "[tm.ghost, tmCur.textContent + tmGh.textContent]") == ['llo-ghost', 'llo-ghost'], ev(pg, "[tm.ghost, tmGh.textContent]"))
    key(pg, 'ArrowRight')
    check('→ takes it', val() == 'echo hello-ghost', val())
    line('echo hel'); key(pg, 'Tab')
    check('Tab with a grey rest takes it', val() == 'echo hello-ghost', val())
    line('ec'); key(pg, 'ArrowLeft')
    check('no grey rest with the caret inside the line', ev(pg, "tm.ghost") == '', ev(pg, "tm.ghost"))

    root = ev(pg, "myDir")
    line('cd src'); key(pg, 'Enter'); wait(pg, "!tm.busy && tm.cwd.endsWith('/src')", 'cd src')
    real = os.path.realpath(d)
    line('cd ')
    check('cd + nothing: the opened folder, as a full path, comes first', waits(pg, "tm.ghost === %r" % real, 'root ghost', 4), [ev(pg, "tm.ghost"), real])
    check('… then the folders of recent cd', ev(pg, "tmCdList()") == [real, 'src'], ev(pg, "tmCdList()"))
    key(pg, 'Tab'); check('Tab takes the folder', val() == 'cd ' + real, val())
    key(pg, 'Enter'); wait(pg, "!tm.busy && tm.cwd === myDir", 'back to the root')
    line('cd ')
    check('in the opened folder: not offered, the recent cd is first', ev(pg, "[tm.ghost, tmCdList()]") == ['src', ['src']], ev(pg, "[tm.ghost, tmCdList()]"))

    # D139: typing on while a command runs is kept and seen, and waits in the line for the command's end
    shown = "tm.busy && ($('tmA').textContent + $('tmCur').textContent + $('tmB').textContent).trimEnd()"
    line('sleep 2'); key(pg, 'Enter'); wait(pg, "tm.busy", 'sleep runs')
    pg.keyboard.type('echo hx'); key(pg, 'Backspace'); pg.keyboard.type('i'); time.sleep(.15)
    check('D139: typed while busy is kept and seen under the output', ev(pg, "[tmIn.value, %s]" % shown) == ['echo hi', 'echo hi'], ev(pg, "[tmIn.value, %s]" % shown))
    rows = ev(pg, "tmLog.querySelectorAll('.cmd').length"); key(pg, 'Enter')
    check('D139: Enter while busy runs nothing and keeps the line', ev(pg, "[tm.busy, tmIn.value, tmLog.querySelectorAll('.cmd').length]") == [True, 'echo hi', rows], ev(pg, "[tm.busy, tmIn.value, tmLog.querySelectorAll('.cmd').length]"))
    wait(pg, "!tm.busy", 'sleep ends', 6)
    check('D139: after the end the line waits with the prompt, caret at the end', ev(pg, "[tmIn.value, $('tmA').textContent, $('tmPs').textContent !== '', tmIn.selectionStart]") == ['echo hi', 'echo hi', True, 7], ev(pg, "[tmIn.value, $('tmA').textContent, $('tmPs').textContent, tmIn.selectionStart]"))
    key(pg, 'Enter')
    check('D139: Enter then runs it', waits(pg, "!tm.busy && tmIn.value === '' && [...tmLog.querySelectorAll('.tl')].some(e => e.textContent === 'hi')", 'echo hi ran'), ev(pg, "tmLog.textContent.slice(-80)"))
    check('no page errors', not pg.errs, pg.errs)
stop(srv); done('f21')
