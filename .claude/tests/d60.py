# D60: a file open in the tab disappears from disk and comes back (a branch switch there and back): the tab follows it.
import os, time
from beacon_test import *

BIN = build()
srv = start(BIN, project({'a.txt': 'one\n', 'b.txt': 'bee\n'}), cwd=REPO, home=tempfile.mkdtemp(prefix='home-', dir=TMP))
A, B = os.path.join(srv.dir, 'a.txt'), os.path.join(srv.dir, 'b.txt')
CONFLICT = "$('tagS').textContent.includes('изменён на диске')"
with browser() as br:
    pg = page(br, srv.url); ready(pg); open_file(pg, 'a.txt')
    os.remove(A)
    check('deleted on disk: the tab says so', waits(pg, "$('tagS').textContent.includes('удалён на диске')", 'gone caption'), state(pg)['tag'])
    open(A, 'w').write('two\n')
    back = waits(pg, "document.getElementById('ta').value === 'two\\n'", 'the text read again')
    type_text(pg, 'three\n'); save(pg)
    check('back with other text: read again, no conflict, saved on the first press',
          back and open(A).read() == 'three\n' and not ev(pg, CONFLICT), (text(pg), open(A).read(), state(pg)['tag']))
    open_file(pg, 'b.txt'); st = os.stat(B)
    os.remove(B); time.sleep(2); open(B, 'w').write('bee two\n'); os.utime(B, ns=(st.st_atime_ns, st.st_mtime_ns))
    check('back with the same mtime: read again', waits(pg, "document.getElementById('ta').value === 'bee two\\n'", 'the text read again'), text(pg))
    type_text(pg, 'mine\n'); os.remove(B); time.sleep(2); open(B, 'w').write('theirs\n'); time.sleep(2); save(pg)
    check('with unsaved edits: the text stays, saving asks first',
          text(pg) == 'mine\n' and open(B).read() == 'theirs\n' and waits(pg, CONFLICT, 'conflict caption'), (text(pg), open(B).read(), state(pg)['tag']))
    pg.context.close()
done('d60')
