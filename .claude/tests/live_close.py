# Н1: closing the tab of a file whose Live run is going stops the run at once (the process is gone, not left to finish);
# closing another file's tab does not touch it; a file with unsaved edits stops only with the second press, the one that closes it.
#   python3 .claude/tests/live_close.py [binary]      (no binary: build this tree)
import os, sys, tempfile, time; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from beacon_test import *

binary = sys.argv[1] if len(sys.argv) > 1 else build()
# the run says its pid in a file and then works for 12 s (the limit is 15)
SLOW = "require('fs').writeFileSync(__dirname + '/pid', String(process.pid));\nawait new Promise(r => setTimeout(r, 12000));\n"
def alive(pid):
    try: os.kill(pid, 0); return True                                         # signal 0: only asks
    except ProcessLookupError: return False
def run(pg, folder):                                                         # Live on in the file in front → the pid of its run
    f = os.path.join(folder, 'pid')
    if os.path.exists(f): os.remove(f)
    pg.focus('#ta'); key(pg, 'Alt+l')
    waits(pg, lambda s: os.path.exists(f) and open(f).read(), 'the run to say its pid', 10); return int(open(f).read())
def gone(pg, pid): return waits(pg, lambda s: not alive(pid), 'the run to stop', 4)
def opened(pg): return ev(pg, "order.map(d => d.path.split('/').pop())")

with browser() as br:
    d = project({'slow.js': SLOW, 'a.js': 'const a = 1;\n'}, git=True)
    srv = start(binary, d, home=tempfile.mkdtemp(prefix='home-', dir=TMP))
    pg = page(br, srv.url); ready(pg)

    open_file(pg, 'slow.js'); pid = run(pg, d)
    open_file(pg, 'a.js'); pg.focus('#ta'); key(pg, 'Alt+w', 1)
    check('1 another tab closed: the run goes on', opened(pg) == ['slow.js'] and alive(pid) and live_state(pg)['busy'], (opened(pg), live_state(pg)))
    pg.focus('#ta'); key(pg, 'Alt+w')
    check('2 the tab of the running file closed: its process is gone at once', opened(pg) == [] and gone(pg, pid), opened(pg))

    open_file(pg, 'slow.js'); check('3 opened again: Live is off', not live_state(pg)['on'], live_state(pg))
    pid = run(pg, d); pg.focus('#ta'); pg.keyboard.type(' '); key(pg, 'Alt+w', .5)
    still = opened(pg) == ['slow.js'] and alive(pid)
    key(pg, 'Alt+w'); check('4 unsaved: the first press only warns and the run goes on, the second closes and stops', still and opened(pg) == [] and gone(pg, pid), (still, opened(pg)))
    check('5 no page errors', not pg.errs, pg.errs)
    stop(srv)
done('live close')
