# D92: the server answers only freeOps without the tab's folder; every other command (reading ones and the git screen's too) needs root equal
# to the server's folder. The git frame takes the folder from its parent page, so it never shows or deletes another project's branches.
import os, re, sys; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from beacon_test import *

H = os.path.join(TMP, 'home'); os.makedirs(H)
A, B = os.path.join(H, 'projA'), os.path.join(H, 'projB')
def repo(d, tag):
    os.makedirs(d); open(os.path.join(d, 'app.ts'), 'w').write('const a = 1;\n')
    g = lambda *c: subprocess.run(['git', '-c', 'user.name=t', '-c', 'user.email=t@t'] + list(c), cwd=d, check=True, capture_output=True)
    g('init', '-q'); g('add', '-A'); g('commit', '-qm', tag + '1'); g('branch', 'tmp')
    open(os.path.join(d, 'app.ts'), 'w').write('const a = 2; // ' + tag + 'line\n'); g('commit', '-qam', tag + '2')
repo(A, 'commitA'); repo(B, 'commitB')
branches = lambda d: subprocess.run(['git', 'branch', '--format=%(refname:short)'], cwd=d, capture_output=True, text=True).stdout.split()
RAW = """async () => { const ws = new WebSocket(`ws://${location.host}/ws`); await new Promise((r, j) => { ws.onopen = r; ws.onerror = j; });
  let n = 0; const pend = {}; ws.onmessage = m => { const o = JSON.parse(m.data); if (o.id && pend[o.id]) { pend[o.id](o); delete pend[o.id]; } };
  window.raw = (op, a) => new Promise(r => { const i = ++n; pend[i] = r; ws.send(JSON.stringify(Object.assign({ id: i, op }, a || {}))); }); window.rawws = ws; return true; }"""
def raw_page(br, url):   # a context with the key's cookie and a bare socket of its own, no editor on it
    rp = page(br, url); time.sleep(.5); rp.goto(re.match(r'http://[^/]+', url).group(0) + '/git'); rp.evaluate(RAW); return rp
R = lambda rp, op, a=None: rp.evaluate("([op, a]) => raw(op, a)", [op, a or {}])

# 2: one table
go = re.search(r'var freeOps = map\[string\]bool\{(.*?)\}', open(os.path.join(REPO, 'ops.go')).read()).group(1)
js = re.search(r'const AWAY_OPS = new Set\(\[(.*?)\]\)', open(os.path.join(REPO, 'web/js/net.js')).read()).group(1)
fo, ao = sorted(re.findall(r'"(\w+)"', go)), sorted(re.findall(r"'(\w+)'", js))
check('freeOps (ops.go) == AWAY_OPS (net.js)', fo and fo == ao, (fo, ao))

binary = build()
with browser() as br:
    srv = start(binary, A, home=H)
    pg = page(br, srv.url, init="localStorage.setItem('beacon-gitview','file')"); ready(pg)
    fr = lambda: next((f for f in pg.frames if '/git' in f.url), None)
    body = lambda: fr().evaluate("document.body.textContent")
    # 4: the git screen in one folder: log, a commit, its diff
    key(pg, 'Alt+g')
    ok = waits(pg, lambda s: fr() and fr().evaluate("document.readyState === 'complete' && /commitA2/.test(document.body.textContent)"), 'git log', 10)
    check('git: журнал projA', ok and 'commitB' not in body())
    fr().evaluate("[...document.querySelectorAll('.cm')].find(r => /commitA2/.test(r.textContent)).click()")
    ok = waits(pg, lambda s: fr().evaluate("document.querySelectorAll('#files .f').length > 0"), 'commit files')
    if ok: fr().evaluate("document.querySelector('#files .f').click()")
    check('git: клик по коммиту → файлы → дифф', ok and waits(pg, lambda s: fr().evaluate("/commitAline/.test(document.getElementById('diff').textContent)"), 'diff'))
    # 3: another socket of the same tab moves the server to projB; the frame stays on projA
    sid = pg.evaluate('SID'); rp = raw_page(br, srv.url)
    h = R(rp, 'hello', {'sid': sid}); c = R(rp, 'chroot', {'path': '~/projB'})
    # exactly what the frame's call sends, on the frame's own socket (still in the session): branch delete with the tab's folder, and without any
    fr().evaluate("(() => { const w = __ws[__ws.length - 1]; w.send(JSON.stringify({ id: 9001, op: 'gitbranchdel', path: 'tmp', force: true, root: parent.beaconDir() })); w.send(JSON.stringify({ id: 9002, op: 'gitbranchdel', path: 'tmp', force: true })); })()"); time.sleep(.8)
    check('сервер в projB: gitbranchdel с сокета рамки (с root вкладки и без) не удаляет tmp в projB', h.get('ok') and c.get('dir') == '~/projB' and 'tmp' in branches(B), (h, c, branches(B)))
    pg.evaluate("document.querySelector('#gitView iframe').contentWindow.postMessage('beacon-git-open', location.origin)"); time.sleep(.8); t = body()
    check('сервер в projB: рамка пишет «другой папке», журнала projB нет', 'другой папке' in t and 'commitB' not in t, t[-200:])
    rp.evaluate("rawws.close()"); rp.close()
    cut_socket(pg); restore_socket(pg); pg.evaluate("gitToggle(false); gitToggle(true)")
    ok = waits(pg, lambda s: fr().evaluate("/commitA2/.test(document.body.textContent)"), 'log back', 10)
    check('A вернулась: рамка снова показывает projA, не projB', ok and 'commitB' not in body() and pg.evaluate('myDir') == '~/projA', body()[-200:])
    check('ветки tmp целы в обоих репозиториях', 'tmp' in branches(A) and 'tmp' in branches(B), (branches(A), branches(B)))
    # 1: a bare socket that takes the session: without root or with a wrong one every folder command is refused
    rp = raw_page(br, srv.url); h = R(rp, 'hello', {'sid': 'raw', 'take': True})
    OPS = [('tree', {}), ('search', {'text': 'const'}), ('peek', {'path': 'app.ts', 'line': 1}), ('def', {'text': 'a', 'path': 'app.ts'}), ('gitchanges', {}), ('gitlog', {}),
           ('gitbranchdel', {'path': 'tmp', 'force': True}), ('gitpushdel', {'path': 'tmp'}), ('gitfetch', {}), ('open', {'path': 'app.ts'}), ('save', {'path': 'app.ts', 'text': 'X', 'force': True})]
    no = {op: R(rp, op, a).get('err') for op, a in OPS}
    check('без root: все 11 команд → folder changed', h.get('ok') and not h.get('busy') and set(no.values()) == {'folder changed'}, no)
    bad = {op: R(rp, op, dict(a, root='~/projB')).get('err') for op, a in OPS}
    check('чужой root: все 11 команд → folder changed', set(bad.values()) == {'folder changed'}, bad)
    d, hh = R(rp, 'dirs', {'path': '~/'}), R(rp, 'hello', {'sid': 'raw'})
    check('dirs и hello без root отвечают', d.get('ok') and 'projA' in d.get('dirs', []) and hh.get('ok'), (d, hh))
    good = R(rp, 'tree', {'root': '~/projA'})
    check('верный root: tree отвечает; файлы и ветки не тронуты', good.get('ok') and 'app.ts' in good.get('files', []) and open(os.path.join(A, 'app.ts')).read().startswith('const a = 2')
          and 'tmp' in branches(A) and 'tmp' in branches(B), good)
    rp.close()
    check('нет ошибок в консоли страницы', not pg.errs, pg.errs[:3])
    stop(srv)
done('root_check')
