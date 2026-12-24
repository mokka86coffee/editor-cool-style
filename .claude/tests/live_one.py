# Live Ш5 (Документация/Модули/Live-запуск/Архитектура.md): Live is on in one file only. Switching it on in another file switches it off in the
# former one (state, button, notes gone, its run stopped); switching off works as before; after the connection comes back the file with
# Live runs again even when another tab is in front.
#   python3 .claude/tests/live_one.py [binary]      (no binary: build this tree)
import os, sys, time; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from beacon_test import *

binary = sys.argv[1] if len(sys.argv) > 1 else build()
FILES = {'a.js': 'const a = 1 + 2;\na //?\n',
         'b.js': 'const b = 5 * 2;\nb //?\n',
         'slow.js': 'const s = await new Promise(r => setTimeout(() => r(7), 2500));\ns //?\n'}
# Live of any open file by name, not only of the one in front
LV = "(n => { const d = order.find(x => x.path.split('/').pop() === n), l = d && d.lv; return l ? {on: !!l.on, busy: !!l.busy, halted: !!l.halted, items: l.items ? l.items.size : 0, ask: l.ask || 0} : {on: false, busy: false, halted: false, items: 0, ask: 0}; })(%r)"
def lv(pg, name): return ev(pg, LV % name)
def btn(pg): return ev(pg, "({text: $('liveBtn').textContent, on: $('liveBtn').classList.contains('on')})")
def notes(pg): return ev(pg, "document.querySelectorAll('#hl .lv').length")
# the notes go with the next drawn frame, and on a loaded machine that frame may come 0.5-0.9 s later: wait for it, not for a fixed time
def cleared(pg): return waits(pg, lambda s: notes(pg) == 0, 'the notes to go', 5)
def toggle(pg): pg.focus('#ta'); key(pg, 'Alt+l')
def ran(name): return lambda s: (lambda l: l['on'] and not l['busy'] and l['items'] > 0)(lv(pg, name))

with browser() as br:
    srv = start(binary, project(FILES, git=True))
    pg = page(br, srv.url); ready(pg)

    # 1. Live in a.js, then on in b.js → off in a.js, b.js works
    open_file(pg, 'a.js'); toggle(pg); a0 = waits(pg, ran('a.js'), 'a.js Live', 15)
    open_file(pg, 'b.js'); toggle(pg); b1 = waits(pg, ran('b.js'), 'b.js Live', 15)
    la = lv(pg, 'a.js')
    open_file(pg, 'a.js'); time.sleep(.3); cleared(pg); ba, na = btn(pg), notes(pg)
    check('1 on in b.js → a.js off (state, button, no notes), b.js runs', a0 and b1 and not la['on'] and la['items'] == 0 and not ba['on'] and na == 0, (a0, b1, la, ba, na))

    # 2. back in a.js → b.js off
    toggle(pg); a2 = waits(pg, ran('a.js'), 'a.js Live again', 15); lb = lv(pg, 'b.js')
    check('2 on in a.js again → b.js off, a.js runs', a2 and not lb['on'] and lb['items'] == 0, (a2, lb))

    # 3. plain switching off works as before
    toggle(pg); time.sleep(.3); cleared(pg); l3, b3, n3 = lv(pg, 'a.js'), btn(pg), notes(pg)
    check('3 off: a.js off, button off, no notes, nothing else on', not l3['on'] and l3['items'] == 0 and not b3['on'] and n3 == 0 and not lv(pg, 'b.js')['on'], (l3, b3, n3))

    # 4. Live in slow.js, cut while it runs, a.js in front → after the connection is back slow.js runs again
    open_file(pg, 'slow.js'); toggle(pg); wait(pg, lambda s: lv(pg, 'slow.js')['busy'], 'slow.js to run', 8)
    open_file(pg, 'a.js'); cut_socket(pg); h = lv(pg, 'slow.js'); ask = h['ask']
    restore_socket(pg); ready(pg)
    again = waits(pg, lambda s: (lambda l: l['ask'] > ask and l['on'] and not l['busy'] and not l['halted'] and l['items'] > 0)(lv(pg, 'slow.js')), 'slow.js to run again', 15)
    check('4 after the connection is back slow.js runs again with a.js in front', h['halted'] and again and state(pg)['file'] == 'a.js', (h, lv(pg, 'slow.js')))

    check('5 no page errors', not pg.errs, pg.errs)
    stop(srv)
done('live one')
