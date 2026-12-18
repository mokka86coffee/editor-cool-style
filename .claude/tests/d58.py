# D58 on the git screen: in a repository with no commit yet the uncommitted row does not claim to be compared with
# "the last commit"; once there is one, it does. (The server-side cases of D58 are Go tests in d58_test.go.)
import os, sys; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from beacon_test import *

d = project({'a.txt': 'one\n'})
g = lambda *c: subprocess.run(['git', '-c', 'user.name=t', '-c', 'user.email=t@t'] + list(c), cwd=d, check=True, capture_output=True)
g('init', '-q')

binary = build()
with browser() as br:
    srv = start(binary, d); pg = page(br, srv.url, init="localStorage.setItem('beacon-gitview','file')"); ready(pg)
    fr = lambda: next((f for f in pg.frames if '/git' in f.url), None)
    F = lambda js: fr().evaluate(js)
    fw = lambda js, what, t=8: waits(pg, lambda s: fr() and F(js), what, t)
    key(pg, 'Alt+g')
    fw("document.getElementById('chS').textContent.includes('рабочая папка') && document.querySelectorAll('#files .f').length > 0", 'uncommitted row', 12)
    t = F("document.getElementById('chS').textContent")
    check('нет коммитов → подпись не говорит о «последнем коммите»', 'последнего коммита' not in t and 'коммитов ещё нет' in t, t)

    g('add', '-A'); g('commit', '-qm', 'first'); open(os.path.join(d, 'a.txt'), 'w').write('two\n')
    F("dispatchEvent(new Event('focus'))")
    ok = fw("document.getElementById('rows').textContent.includes('first') && document.getElementById('chS').textContent.includes('рабочая папка')", 'graph with a commit')
    t = F("document.getElementById('chS').textContent")
    check('есть коммит → «относительно последнего коммита»', ok and 'относительно последнего коммита' in t, t)
    check('нет ошибок в консоли', not pg.errs, pg.errs[:3])
    stop(srv)
done('d58')
