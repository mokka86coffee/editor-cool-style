# The terminal strip with Beacon's own line: Windows, bash, BEACON_TERM=line (a shell of its own for each line). This test guards that way
# on the page: the line and its caret, the output, cd, Ctrl+C, the history on ↑ ↓, a flood, Esc and Alt+T, clear, a command typed ahead.
# Tab and the grey rest are in f21.py; the line of zsh itself is in term_zle.py.
#   python3 .claude/tests/terminal.py [binary]
import os, sys; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from beacon_test import *
from term_orphan import sleeps, reap

os.environ['BEACON_TERM'] = 'line'
STILL = "matchMedia = (m => q => q.includes('reduced-motion') ? Object.assign(new EventTarget(), {matches: true, media: q}) : m(q))(matchMedia.bind(window));"
def log(pg): return ev(pg, "[...tmLog.querySelectorAll('.tl')].map(e => e.textContent.trimEnd())")
def run(pg, cmd):                                                             # what is printed under the line of cmd
    n = ev(pg, "tmLog.childElementCount"); term_run(pg, cmd); return log(pg)[n + 1:]
def row(pg): return ev(pg, "[tmA.textContent, tmCur.textContent, tmB.textContent]".replace('tmA', "$('tmA')").replace('tmCur', "$('tmCur')").replace('tmB', "$('tmB')"))

binary = sys.argv[1] if len(sys.argv) > 1 else build()
d = project({'app.ts': 'const a = 1\n', 'src/use.ts': 'x\n'}); srv = start(binary, d); name = os.path.basename(d)
with browser() as br:
    pg = page(br, srv.url, STILL); ready(pg); open_file(pg, 'app.ts')
    if ev(pg, "$('term').hidden"): key(pg, 'Alt+t', .4)
    term_ready(pg); pg.focus('#tmIn')
    check('1 the line is the page\'s own, the prompt names the folder', ev(pg, "tm.zle === false && tmIn.tagName === 'INPUT' && !!$('tmRow').offsetHeight") and term_prompt(pg) == name + ' ❯', term_prompt(pg))
    check('2 output, Cyrillic', run(pg, 'echo привет && pwd') == ['привет', os.path.realpath(d)], log(pg))
    check('2 cd stays, the prompt follows', run(pg, 'cd src && ls') == ['use.ts'] and run(pg, 'basename $PWD') == ['src'] and term_prompt(pg) == 'src ❯', (log(pg), term_prompt(pg)))
    check('2 an export does not: each line has a shell of its own', run(pg, 'export Q=1') == [] and run(pg, 'echo "[$Q]"') == ['[]'], log(pg))
    l = run(pg, 'ls nope-zzz'); check('2 a failed command: its message and ✘ code', len(l) == 2 and 'nope-zzz' in l[0] and l[1].startswith('✘ '), l)
    l = run(pg, "printf 'a\\rprogress 100\\n'; printf '\\033[31mred\\033[0m\\n'"); check('2 \\r rewrites the line, colour codes are cut out', l == ['progress 100', 'red'], l)
    pg.keyboard.type('git status'); key(pg, 'ArrowLeft'); key(pg, 'ArrowLeft'); check('3 the caret inside the line', row(pg) == ['git stat', 'u', 's'], row(pg))
    key(pg, 'Control+c'); check('3 Ctrl+C with no command clears the line and shows ^C', ev(pg, 'tmIn.value') == '' and log(pg)[-1].endswith('git status^C'), log(pg)[-2:])
    term_run(pg, 'sleep 231; echo never', end=False); ok = waits(pg, lambda s: sleeps(231), 'sleep'); key(pg, 'Control+c'); ok = waits(pg, '!tm.busy', 'the prompt', 4) and ok; left = sleeps(231); reap(left)
    check('4 Ctrl+C stops the command', ok and not left and log(pg)[-1] == '^C', (ok, left, log(pg)[-2:]))
    pg.keyboard.type('dra'); key(pg, 'ArrowUp'); a = ev(pg, 'tmIn.value'); key(pg, 'ArrowUp'); b = ev(pg, 'tmIn.value'); key(pg, 'ArrowDown'); key(pg, 'ArrowDown'); c = ev(pg, 'tmIn.value')
    check('5 ↑ ↑ the history of the page, ↓ ↓ back to the draft', a == 'sleep 231; echo never' and b.startswith("printf 'a") and c == 'dra', (a, b, c)); ev(pg, "tmIn.value = ''")
    term_run(pg, 'for i in 1 2 3; do echo tick $i; sleep 0.4; done', end=False); ok = waits(pg, "tm.busy && tmLog.lastChild.textContent === 'tick 1'", 'the first line', 5)
    pg.keyboard.type('echo ahead'); wait(pg, '!tm.busy', 'the end'); check('6 lines come as they are printed; typed meanwhile waits in the line', ok and ev(pg, 'tmIn.value') == 'echo ahead' and log(pg)[-1] == 'tick 3', log(pg)[-3:]); ev(pg, "tmIn.value = ''")
    term_run(pg, 'seq 1 400'); a = ev(pg, "[tmLog.lastChild.textContent, Math.abs(tmEl.scrollHeight - tmEl.clientHeight - tmEl.scrollTop) < 3]"); check('7 a flood: the last line, scrolled to the end', a == ['400', True], a)
    pg.focus('#tmIn'); key(pg, 'Escape'); a = ev(pg, 'document.activeElement.id'); key(pg, 'Alt+t'); b = ev(pg, 'document.activeElement.id'); key(pg, 'Alt+t'); check('8 Esc: the code; Alt+T: the line, again: closed', (a, b, ev(pg, "$('term').hidden")) == ('ta', 'tmIn', True), (a, b))
    key(pg, 'Alt+t', 1.1); term_run(pg, 'clear'); check('9 clear', log(pg) == [], log(pg)); term_run(pg, 'exit'); check('9 exit closes the panel', ev(pg, "$('term').hidden"))
    check('no errors on the page', not pg.errs, pg.errs)
stop(srv); done('terminal')
