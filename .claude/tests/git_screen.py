# The git screen (web/git.html in a frame, gitlog.go/git.go on the server):
# D25 a cut file list says so; D48 one gitlog per opening, nothing drawn or read while closed; D26 branch names git allows (Cyrillic, #, &);
# D27 a delete armed before the list was redrawn does not go through; D24 a renamed file is diffed against its old name;
# D43 a double click on a file not chosen yet opens it on its first change.
import os, sys; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from beacon_test import *

lines50 = ''.join(f'{i}\n' for i in range(1, 51))
d = project({'a.txt': lines50, 'c.txt': lines50, 'd.txt': lines50}, git=True)
g = lambda *c: subprocess.run(['git', '-c', 'user.name=t', '-c', 'user.email=t@t'] + list(c), cwd=d, check=True, capture_output=True)
put = lambda f, t: open(os.path.join(d, f), 'w', encoding='utf-8').write(t)
g('branch', '-M', 'main'); g('branch', 'del-me'); g('branch', 'ветка'); g('branch', 'fix#1')
g('checkout', '-qb', 'tmp/x&y'); put('c.txt', 'one\n' + lines50.split('\n', 1)[1]); g('commit', '-qam', 'xy-only'); g('checkout', '-q', 'main')
put('c.txt', lines50.replace('\n30\n', '\nthirty\n')); put('d.txt', lines50.replace('\n40\n', '\nforty\n')); g('commit', '-qam', 'two files')
g('mv', 'a.txt', 'b.txt'); put('b.txt', lines50.replace('\n7\n', '\nseven\n')); g('add', '-A'); g('commit', '-qm', 'rename')
os.makedirs(os.path.join(d, 'n'))
for i in range(403): put(f'n/{i}.txt', 'x\n')
branches = lambda: subprocess.run(['git', 'branch', '--format=%(refname:short)'], cwd=d, capture_output=True, text=True).stdout.split()

binary = build()
with browser() as br:
    srv = start(binary, d); pg = page(br, srv.url); ready(pg)
    fr = lambda: next((f for f in pg.frames if '/git' in f.url), None)
    F = lambda js: fr().evaluate(js)
    fw = lambda js, what, t=8: waits(pg, lambda s: fr() and F(js), what, t)
    key(pg, 'Alt+g')
    fw("/rename/.test(document.body.textContent) && document.querySelectorAll('#files .f').length > 0", 'git log', 12)
    F("""(() => { window.__sent = []; const s = WebSocket.prototype.send; WebSocket.prototype.send = function (x) { try { __sent.push(JSON.parse(x).op); } catch (e) {} return s.call(this, x); }; })()""")
    # D25: the uncommitted row has 403 new files; 400 are listed and the rest is said
    t = F("document.getElementById('chS').textContent + ' | ' + ((document.getElementById('more') || {}).textContent || '')")
    check('D25: 403 новых файла → «400 из 403» и «ещё 3»', '400 из 403' in t and 'ещё 3' in t and F("document.querySelectorAll('#files .f').length") == 400, t)

    # D48: one gitlog per opening; while closed focus reads nothing (headless Chrome barely runs rAF in a background pane, so drawing is not counted here)
    time.sleep(1); pg.evaluate("gitToggle(false)"); time.sleep(.4); F("__sent.length = 0")
    F("dispatchEvent(new Event('focus'))"); time.sleep(1)
    closed = F("__sent.slice()")
    check('D48: закрытый экран ничего не читает по focus', closed == [], closed)
    pg.evaluate("gitToggle(true)"); time.sleep(1.5)
    n = F("__sent.filter(o => o === 'gitlog').length")
    check('D48: открытие → ровно один gitlog', n == 1, (n, F("__sent")))

    # D26: branches named with '&' and in Cyrillic show their own graph
    def pick(name):
        F(f"""(() => {{ const b = document.getElementById('branches'); b.dispatchEvent(new Event('mouseenter'));
          [...b.querySelectorAll('.br')].find(r => r.title.startsWith({name!r} + ' ·')).click(); }})()""")
        time.sleep(1); return F("document.getElementById('h2').textContent + ' | ' + document.getElementById('rows').textContent")
    t = pick('tmp/x&y')
    check('D26: клик по tmp/x&y → граф этой ветки (xy-only)', 'граф · tmp/x&y' in t and 'xy-only' in t and 'rename' not in t, t[:160])
    t = pick('ветка')
    check('D26: клик по «ветка» → граф этой ветки', 'граф · ветка' in t and 'rename' not in t and 'xy-only' not in t, t[:160])
    pick('main')

    # D27: arm the delete, the list is read again, the next click only arms it again; one more deletes
    row = "[...document.querySelectorAll('#branches .br')].find(r => r.title.startsWith('del-me ·'))"
    clk = lambda: F(f"(() => {{ document.getElementById('branches').dispatchEvent(new Event('mouseenter')); {row}.querySelector('.ic[data-act=local]').click(); }})()")
    clk(); armed1 = F(f"{row}.textContent")
    F("dispatchEvent(new Event('focus'))"); fw(f"{row} && {row}.querySelector('span').textContent === 'del-me'", 'list redrawn')
    clk(); time.sleep(1)
    check('D27: после обновления списка клик снова только взводит, ветка цела', 'ещё клик' in armed1 and 'del-me' in branches() and 'ещё клик' in F(f"{row}.textContent"), (armed1, branches()))
    clk(); time.sleep(1.2)
    check('D27: второй клик подряд удаляет', 'del-me' not in branches(), branches())

    # D24: the renamed file: old name in the list, one changed line in the diff
    sel = lambda s: F(f"[...document.querySelectorAll('.cm')].find(r => r.querySelector('.m').textContent.endsWith({s!r})).click()")
    sel('rename'); fw("document.querySelectorAll('#diff .dl').length > 0 && !/читаю/.test(document.getElementById('diff').textContent)", 'rename diff')
    t = F("document.querySelector('#files .f').textContent")
    check('D24: в списке b.txt ← a.txt', 'b.txt' in t and '← a.txt' in t, t)
    a = F("[...document.querySelectorAll('#diff .dl.add')].map(e => e.textContent)")
    check('D24: дифф переименованного — одна добавленная строка «seven», не весь файл', a == ['seven'], a[:4])

    # D43: double click on the second file of a commit (not chosen yet) opens it on its first change
    pg.evaluate("window.__opened = []; addEventListener('message', e => { if (e.data && e.data.t === 'beacon-open-file') __opened.push(e.data); })")
    sel('two files'); fw("document.querySelectorAll('#files .f').length === 2 && document.querySelectorAll('#diff .dl.add').length > 0", 'two files diff')
    fr().dblclick('#files .f[data-i="1"]')
    ok = waits(pg, "window.__opened.length > 0", 'open-file')
    o = pg.evaluate("__opened[0] || null")
    check('D43: двойной клик по невыбранному d.txt → line 40', ok and o and o['path'] == 'd.txt' and o['line'] == 40, o)
    ok = waits(pg, "cur && cur.path === 'd.txt' && $('ta').value.slice(0, $('ta').selectionStart).split('\\n').length === 40", 'editor on d.txt:40')
    check('D43: редактор открыл d.txt на строке 40', ok, pg.evaluate("cur && [cur.path, $('ta').value.slice(0, $('ta').selectionStart).split('\\n').length]".replace("$(", G + "(")))
    check('нет ошибок в консоли', not pg.errs, pg.errs[:3])
    stop(srv)
done('git_screen')
