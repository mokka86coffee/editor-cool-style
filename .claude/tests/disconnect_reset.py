# D19: when the socket closes or the session goes to another tab, nothing on the page keeps waiting for a run the server has stopped:
# the terminal takes input again and says why, the commit window stops its clock and says what became of the commit, Live is off.
# What the user typed stays. After the socket is back every tool starts again at once.
#   python3 .claude/tests/disconnect_reset.py [binary]      (no binary: build this tree)
import os, sys, subprocess, time; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from beacon_test import *
from term_orphan import WS, tree, alive

binary = sys.argv[1] if len(sys.argv) > 1 else build()
SLOW = 'const t = Date.now(); while (Date.now() - t < 20000) {}\nconst a = 1;\na\n'
d = project({'app.js': 'const a = 1 + 2;\na\n', 'slow.js': SLOW}, git=True)
hook = os.path.join(d, '.git', 'hooks', 'pre-commit'); open(hook, 'w').write('#!/bin/sh\nsleep 20\n'); os.chmod(hook, 0o755)
open(os.path.join(d, 'app.js'), 'a').write('a * 2\n')
def ncommits(): return int(subprocess.run(['git', 'rev-list', '--count', 'HEAD'], cwd=d, capture_output=True, text=True).stdout)
TM = "(async () => { for (let i = 0; i < 3; i++) await new Promise(requestAnimationFrame); return {busy: tm.busy, ro: tmIn.readOnly, log: tmLog.textContent}; })()"   # the live shell is drawn once a frame
def sleeps_under(pid): return [p for p, c in alive(tree(pid)).items() if c.endswith('sleep 37')]

with browser() as br:
    srv = start(binary, d)
    pg = page(br, srv.url); ready(pg); open_file(pg, 'slow.js')

    # 1. terminal: a running command, the socket drops
    key(pg, 'Alt+t'); wait(pg, "!$('term').hidden", 'terminal'); term_run(pg, 'sleep 37', end=False)
    wait(pg, lambda s: ev(pg, 'tm.busy') and sleeps_under(srv.p.pid), 'sleep to run')
    cut_socket(pg); time.sleep(1); t = ev(pg, TM)
    gone = waits(pg, lambda s: not sleeps_under(srv.p.pid), 'sleep gone on the server', 5)
    restore_socket(pg); ready(pg); term_run(pg, 'echo ok-D19')
    out = waits(pg, lambda s: 'ok-D19\n' in ev(pg, 'tmLog.innerText') or ev(pg, "[...tmLog.querySelectorAll('.tl')].some(e => e.textContent === 'ok-D19')"), 'echo output', 5)
    check('1 terminal: input unlocked within 1 s, the log says why; after restore a command runs; the sleep is gone on the server',
          not t['busy'] and not t['ro'] and 'связь оборвалась · команда остановлена' in t['log'] and out and gone, (t, out, gone))
    for c in ('true', 'ls', 'true'): term_run(pg, c)
    time.sleep(.6)                                                            # idle: git, asked after each command, has answered too
    cut_socket(pg); restore_socket(pg); ready(pg); free = 0
    for i in range(10): term_run(pg, 'true' if i % 2 else 'ls'); free += waits(pg, "!tm.busy && !tmIn.readOnly", 'command %d' % i, 8)
    check('1b terminal idle through a drop (old run numbers): 10 quick commands after restore each unlock the input', free == 10, free)
    key(pg, 'Alt+t')

    # 2. commit window with a slow pre-commit hook
    key(pg, 'Alt+k'); wait(pg, "!$('cm').hidden && cm.phase === 'hook' && cm.run > 0", 'the hook to run', 10)
    pg.focus('#cmMsg'); key(pg, 'Meta+a', .05); pg.keyboard.type('сообщение D19'); time.sleep(.3)
    cut_socket(pg); time.sleep(.3); r1 = ev(pg, "$('cmRun').textContent"); time.sleep(.5)
    c = ev(pg, "({run: $('cmRun').textContent, phase: cm.phase, busy: cmBusy, note: $('cmNote').textContent, msg: cmMsg.value, open: !$('cm').hidden})")
    check('2a commit: the clock stops, the note says git stopped and there is no commit, the message is kept',
          c['run'] == r1 and c['phase'] == 'bad' and not c['busy'] and 'связь оборвалась · git остановлен, коммита нет' in c['note'] and c['msg'] == 'сообщение D19' and c['open'], c)
    restore_socket(pg); ready(pg); open(hook, 'w').write('#!/bin/sh\nexit 0\n')
    pg.focus('#cmMsg'); key(pg, 'Escape'); closed = ev(pg, "$('cm').hidden")
    ev(pg, "localStorage.setItem('beacon-commit-push', '0')"); key(pg, 'Alt+k')
    wait(pg, "!$('cm').hidden && cm.phase === 'ready'", 'git to wait for the message', 10)
    kept = ev(pg, 'cmMsg.value'); pg.click('#cmGo')
    ok = waits(pg, "cm.phase === 'done'", 'the commit', 10)
    head = subprocess.run(['git', 'log', '-1', '--format=%s'], cwd=d, capture_output=True, text=True).stdout.strip()
    check('2b commit: after restore Esc closes the window, a new commit starts with the kept message and completes', closed and kept == 'сообщение D19' and ok and head == 'сообщение D19' and ncommits() == 2, (closed, kept, ok, head, ev(pg, 'cm.phase + " | " + cmOut.textContent.slice(-200) + " | " + $("cmNote").textContent')))
    pg.focus('#cmMsg'); key(pg, 'Escape')
    post = os.path.join(d, '.git', 'hooks', 'post-commit'); open(post, 'w').write('#!/bin/sh\nsleep 20\n'); os.chmod(post, 0o755)
    open(os.path.join(d, 'app.js'), 'a').write('a * 3\n'); key(pg, 'Alt+k'); wait(pg, "!$('cm').hidden && cm.phase === 'ready' && cm.head", 'git to wait again', 10)
    pg.focus('#cmMsg'); key(pg, 'Meta+a', .05); pg.keyboard.type('второй D19'); pg.click('#cmGo')
    made = waits(pg, lambda s: ev(pg, "cm.phase === 'save'") and ncommits() == 3, 'the commit, post-commit sleeping', 10)
    cut_socket(pg); lost = ev(pg, 'cm.phase'); restore_socket(pg); ready(pg); os.remove(post)
    open(os.path.join(d, 'b.txt'), 'w').write('other change\n'); pg.click('#cmGo')
    said = waits(pg, "cm.phase === 'done' && cmOut.textContent.includes('коммит сделан') && cmMsg.value === ''", 'the commit found', 8); time.sleep(1)
    check('2c commit cut off while saving: the disk finds the commit, says so, makes no second one', made and lost == 'lost' and said and ncommits() == 3, (made, lost, said, ncommits(), ev(pg, "cm.phase + ' | ' + cmOut.textContent.slice(-160)")))
    pg.focus('#cmMsg'); key(pg, 'Escape'); pg.focus('#ta')

    # 3. Live on a long-running file
    pg.focus('#ta'); key(pg, 'Alt+l'); wait(pg, lambda s: live_state(pg)['busy'], 'live to run', 10); time.sleep(.5)
    cut_socket(pg); lb = live_state(pg)
    check('3a live: not left running after the socket drops, Live stays on', lb['on'] and not lb['busy'] and not lb['jestBusy'], lb)
    restore_socket(pg); again = waits(pg, "cur.lv.on && cur.lv.busy", 'live to run again by itself', 6)
    type_text(pg, 'const a = 1 + 2;\nconsole.log(a * 2)\n'); save(pg)
    res = waits(pg, "cur.lv.on && !cur.lv.busy && cur.lv.items.size > 0", 'a live result', 10)
    check('3b live: after restore Live runs again by itself and gives a result', again and res, live_state(pg))

    # 4. the session taken by a raw socket while a command runs
    key(pg, 'Alt+t'); wait(pg, "!$('term').hidden", 'terminal'); term_run(pg, 'sleep 37', end=False)
    wait(pg, lambda s: ev(pg, 'tm.busy'), 'sleep to run')
    w = WS(srv.url); w.call('hello', sid='D19RAW', take=True)
    wait(pg, lambda s: s['ses'] == 'out', 'the card'); t = ev(pg, TM)
    w.s.close(); pg.click('#sesGo'); wait(pg, lambda s: s['ses'] == '' and s['ws'] == 1, 'the session back', 10); ready(pg)
    lv4 = waits(pg, "cur.lv.on && !cur.lv.busy && cur.lv.items.size > 0 && !cur.lv.stale", 'live again after taking back', 10); term_run(pg, 'echo back-D19')
    back = waits(pg, "[...tmLog.querySelectorAll('.tl')].some(e => e.textContent === 'back-D19')", 'echo output', 5)
    check('4 session taken: terminal unlocked with «сессия в другой вкладке · команда остановлена»; taken back, a command runs and Live gives values again',
          not t['busy'] and not t['ro'] and 'сессия в другой вкладке · команда остановлена' in t['log'] and back and lv4, (t, back, lv4))

    check('5 no page errors', not pg.errs, pg.errs)
    stop(srv)
done('disconnect reset')
