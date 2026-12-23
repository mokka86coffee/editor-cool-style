# The server answers "githead" beside other commands (R01), so two answers for
# one file may arrive in the other order. The text a file is compared with
# (d.head) must come from the request sent last, not from the answer read last.
#   python3 .claude/tests/head_order.py [binary]      (no binary: build this tree)
import os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from beacon_test import check, done, build, project, start, stop, browser, page, ready, open_file, wait

s = start(sys.argv[1] if len(sys.argv) > 1 else build(), project({'a.txt': 'one\n'}, git=True))
try:
    with browser() as br:
        pg = page(br, s.url); ready(pg); open_file(pg, 'a.txt')
        wait(pg, "cur && typeof cur.head === 'string'", 'the committed text is read')
        got = pg.evaluate("""async () => {
          const was = call, late = []; call = (op, a) => op === 'githead' ? new Promise(r => late.push(r)) : was(op, a);
          const a = headFetch(cur), b = headFetch(cur);
          late[1]({ ok: true, text: 'new\\n' }); await b; late[0]({ ok: true, text: 'old\\n' }); await a;
          const swapped = cur.head, c = headFetch(cur); late[2]({ ok: true, none: true }); await c; call = was;
          return [swapped, cur.head]; }""")
        check('answers in the other order: the later request wins', got[0] == 'new\n', got)
        check('the next answer is taken as before', got[1] is None, got)
finally: stop(s)
done('head_order')
