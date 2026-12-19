# D38: a new Live run starts clean: what the previous run is still printing (its events carry the old run number and keep
# arriving until the server's reply with the new number) never mixes into the new run's values, also with two saves in a row.
# The page's 'live' request is held back a little (a slow link), so that the old run's events surely arrive in that window.
#   python3 .claude/tests/d38.py [binary]      (no binary: build this tree)
import os, sys, time; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from beacon_test import *

binary = sys.argv[1] if len(sys.argv) > 1 else build()
OLD = "(async () => {\n  for (let i = 0; i < 3000; i++) {\n    await new Promise(r => setTimeout(r, 3));\n    console.log('old' + i);\n  }\n})();\n"
NEW = "const n = 'new';\nconsole.log(n);\n"
d = project({'app.js': OLD})
HOLD = """(() => { const real = call; call = async (op, args) => { if (op === 'live') await new Promise(z => setTimeout(z, 400)); return real(op, args); }; })()"""
LV = "(() => { const lv = cur.lv; const all = [...lv.items.values()].flat().map(i => i.text); return {busy: !!lv.busy, btn: $('liveBtn').textContent, old: all.filter(t => /old/.test(t)).length, nw: all.filter(t => /new/.test(t)).length}; })()"

with browser() as br:
    srv = start(binary, d, cwd=REPO)
    pg = page(br, srv.url); ready(pg); open_file(pg, 'app.js')
    key(pg, 'Meta+l')
    streaming = waits(pg, f"{LV.replace('$(', G + '(')}.old > 20", 'the old run to stream', 15)
    check('1 the first run streams its values', streaming, ev(pg, LV))
    ev(pg, HOLD)

    # one save: the new run must not take the old run's values
    type_text(pg, NEW); save(pg)
    ok = waits(pg, f"!{LV.replace('$(', G + '(')}.busy", 'the new run to end', 15); s = ev(pg, LV)
    check('2 one save: the new run shows its own value and nothing of the old run', ok and s['nw'] >= 1 and s['old'] == 0, s)

    # back to the streaming file, then two saves in a row while it streams
    type_text(pg, OLD); save(pg)
    waits(pg, f"{LV.replace('$(', G + '(')}.old > 20", 'the old run to stream again', 15)
    type_text(pg, NEW); pg.focus('#ta'); key(pg, 'Meta+s', .05); key(pg, 'Meta+s', .05)
    ok = waits(pg, f"!{LV.replace('$(', G + '(')}.busy", 'the last run to end', 15); time.sleep(.5); s = ev(pg, LV)
    check('3 two saves in a row: only the last run\'s value, the button is not stuck', ok and s['nw'] >= 1 and s['old'] == 0 and not live_state(pg)['busy'], s)   # the button shows dots, not words: Live is told by its state

    # the answer held back instead (the new run's own events come before it): they are kept, then shown, and the run ends
    ev(pg, "(() => { const real = call; call = async (op, args) => { if (op === 'live') await new Promise(z => setTimeout(z, 400)); const r = await real(op, args); if (op === 'live') await new Promise(z => setTimeout(z, 1500)); return r; }; })()")
    type_text(pg, NEW + '// again\n'); save(pg)
    ok = waits(pg, f"!{LV.replace('$(', G + '(')}.busy", 'the run with a late answer to end', 15); s = ev(pg, LV)
    check('4 events before the answer: the new run\'s value is there and the run ends', ok and s['nw'] >= 1 and s['old'] == 0, s)

    # the connection drops while the request waits: Live stays on and runs again once the socket is back
    type_text(pg, NEW + '// once more\n'); save(pg); time.sleep(.1); cut_socket(pg); time.sleep(.5)
    on = ev(pg, 'cur.lv.on'); restore_socket(pg)
    back = waits(pg, f"(() => {{ const s = {LV.replace('$(', G + '(')}; return cur.lv.on && !s.busy && s.nw >= 1; }})()", 'Live to run again', 15)
    check('5 a drop during the request: Live stays on and runs again after the restore', on and back, (on, ev(pg, LV)))
    check('6 no page errors', not pg.errs, pg.errs)
    stop(srv)
done('D38')
