# D95 + D20: a tab from an earlier run of the server (started again on the same port, maybe in another folder) never drags it back into its
# own folder and never takes the session silently; while it cannot get in, the caption says why («сервер перезапущен…», «сервер не отвечает»).
import os, sys, subprocess, re; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from beacon_test import *

H = os.path.join(TMP, 'home'); os.makedirs(H)
A, B = os.path.join(H, 'projA'), os.path.join(H, 'projB')
for d, f in ((A, 'app.ts'), (B, 'b.ts')):
    os.makedirs(d); open(os.path.join(d, f), 'w').write('const a = 1;\n')
SENT = "(() => { const s = WebSocket.prototype.send; WebSocket.prototype.send = function (d) { (window.__sent = window.__sent || []).push(JSON.parse(d).op); return s.call(this, d); }; })()"
runs = []
def again(port, folder, n):   # a new run of the server on the same port
    log = os.path.join(TMP, f'again{n}.log'); p = subprocess.Popen([binary, '-no-open', '-port', port, folder], cwd=TMP, stdout=open(log, 'w'), stderr=subprocess.STDOUT, env=dict(os.environ, HOME=H)); runs.append(p)
    for _ in range(100):
        m = re.search(r'open:\s+(http\S+)', open(log).read())
        if m: return p, m.group(1)
        time.sleep(.05)
    raise SystemExit('the server did not start again')
def finish(p): p.terminate(); p.wait(3)
def link(pg, url):   # the new link opened in the same browser (context) as pg: its cookie becomes valid for the new run
    pn = pg.context.new_page(); pn.errs = []; pn.on('pageerror', lambda e: pn.errs.append('exception: ' + str(e))); pn.goto(url); ready(pn); return pn
def hello_dir(pg): return pg.evaluate("window.call('hello').then(h => h.dir)")
def says(pg, what): return what in state(pg)['tag']

binary = build()
with browser() as br:
    srv = start(binary, A, home=H); port = re.search(r':(\d+)/', srv.url).group(1)
    try:
        pa = page(br, srv.url, SENT); ready(pa); open_file(pa, 'app.ts'); type_text(pa, 'const a = 2; // unsaved\n')
        key(pa, 'Alt+g'); wait(pa, "!$('gitView').hidden", 'the git screen'); time.sleep(1.5); fr = [f for f in pa.frames if '/git' in f.url][0]   # left open: oldRun closes it
        stop(srv); time.sleep(.4); p2, url2 = again(port, B, 2)
        check('D20: a new run, old cookie: the caption says «сервер перезапущен · откройте новую ссылку…»', waits(pa, "$('tagS').textContent.includes('сервер перезапущен · откройте новую ссылку')", 'restart caption', 6), state(pa)['tag'])
        n0 = ev(pa, '__sent.length'); pa.context.request.get(url2)   # the new link's cookie, no page of the new run yet
        gone = waits(pa, lambda s: s['ses'] == 'gone', 'the old tab finds the new run', 15); quiet = waits(fr, 'typeof out !== "undefined" && out', 'the old git frame goes quiet', 6)   # noted only; time.sleep(.6)
        pb = pa.context.new_page(); pb.errs = []; pb.goto(url2); free = waits(pb, lambda s: s['ses'] == '' and s['ws'] == 1, 'the new page enters', 6)
        check('D95 git frame: the old tab closes git, its frame stays out, the new page gets the session without a question', gone and free and ev(pa, '!gitOpen'), str([gone, quiet, free, ev(pa, '!gitOpen'), state(pb)['ses']]))
        sent = ev(pa, f'__sent.slice({n0})')
        check('D95: the server stays in projB, the new page shows projB, the old tab never chroots', gone and hello_dir(pb).endswith('projB') and 'projB' in state(pb)['root'] and state(pb)['ses'] == '' and 'chroot' not in sent, str(sent))
        check('D95 unsaved: text kept, selectable, read-only, nothing but hello sent, the caption says what to do', text(pa) == 'const a = 2; // unsaved\n' and ev(pa, 'ta.readOnly') and not pa.evaluate("!document.getElementById('ta').dispatchEvent(new KeyboardEvent('keydown', {code: 'KeyC', key: 'c', metaKey: true, bubbles: true, cancelable: true}))")
              and set(sent) <= {'hello'} and says(pa, 'несохранённый текст скопируйте') and state(pa)['ws'] > 1, str(sent) + ' ' + state(pa)['tag'])
        pa.context.close()   # pb too: the same browser

        # no unsaved text: the old tab reloads into the new run as a fresh tab
        pc = page(br, url2); ready(pc); open_file(pc, 'b.ts'); ev(pc, 'window.__mark = 1')
        finish(p2)
        check('D20: nothing listens: «сервер не отвечает»', waits(pc, "$('tagS').textContent === 'сервер не отвечает'", 'no answer', 6), state(pc)['tag'])
        p3, url3 = again(port, A, 3)
        check('D20: started again: «сервер перезапущен…», retries slowly', waits(pc, "$('tagS').textContent.includes('сервер перезапущен')", 'restart caption', 6), state(pc)['tag'])
        pd = link(pc, url3)
        reloaded = waits(pc, "window.__mark === undefined && document.readyState === 'complete'", 'the old tab reloads', 15); time.sleep(1)
        errs = [e for e in pc.errs if 'WebSocket connection' not in e]
        check('no unsaved text: the old tab reloads, the server stays in projA, the new page keeps the session, no errors', reloaded and hello_dir(pd).endswith('projA') and state(pd)['ses'] == '' and waits(pc, lambda s: s['ses'] == 'ask', 'the reloaded tab asks') and not errs, str(errs[:2]))

        # a plain reconnect to the same run: as before
        open_file(pd, 'app.ts'); cut_socket(pd); restore_socket(pd); time.sleep(.6); s = state(pd)
        check('same run: reconnects, same folder, file open, no restart message', s['ses'] == '' and 'projA' in s['root'] and 'app.ts' in s['tabs'] and 'перезапущен' not in s['tag'] and hello_dir(pd).endswith('projA'), str(s))
        check('no page errors in the new page', not [e for e in pd.errs if 'WebSocket connection' not in e], str(pd.errs[:2]))
    finally:
        for p in runs: finish(p)
done('restart')
