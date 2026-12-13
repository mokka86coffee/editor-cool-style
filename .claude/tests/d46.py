# D46: tree and branch are answered off the server's read loop, so their answers can come out of order;
# an answer to an older request must not paint over the answer to a newer one.
import os, sys; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from beacon_test import *

# the first request of `op` answers late, with `fake`; the rest go to the server
SLOW = """([op, fake]) => { const real = call; let first = true;
  call = (o, a) => { if (o === op && first) { first = false; return new Promise(res => setTimeout(() => res(fake), 1200)); } return real(o, a); };
  return true; }"""

binary = build()
with browser() as br:
    srv = start(binary, project({'app.ts': 'const a = 1;\n'}, git=True))
    errs = []
    pg = page(br, srv.url); pg.on('pageerror', lambda e: errs.append(str(e))); ready(pg)
    pg.evaluate(SLOW, ['tree', {'ok': True, 'files': ['STALE.ts'], 'truncated': False}])
    pg.evaluate("palette('tree'); palette('tree')"); time.sleep(2)
    fl = pg.evaluate("JSON.stringify(fileList)")
    check('старый ответ tree после нового не затирает список файлов', 'STALE.ts' not in fl and 'app.ts' in fl, fl)
    pg.keyboard.press('Escape')
    pg.evaluate(SLOW, ['branch', {'ok': True, 'branch': 'STALE-br', 'detached': False}])
    pg.evaluate("readBranch(); readBranch()"); time.sleep(2)
    br_ = pg.evaluate("[document.hidden, document.getElementById('gitBranch').textContent]")
    check('старый ответ branch после нового не затирает ветку', not br_[0] and 'STALE-br' not in br_[1] and br_[1].strip(), br_)
    check('страница без ошибок', not errs, errs)
    stop(srv)
done('d46')
