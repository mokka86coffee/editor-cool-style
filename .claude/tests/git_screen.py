# The git screen (web/git.html in a frame, gitlog.go/git.go on the server):
# D25 a cut file list says so; D48 one gitlog per opening, nothing drawn or read while closed; D26 branch names git allows (Cyrillic, #, &);
# D27 a delete armed before the list was redrawn does not go through; D24 a renamed file is diffed against its old name;
# D43 a double click on a file not chosen yet opens it on its first change;
# D120 tags sit in a column left of the hash: their count at rest, the names on hovering the hash, all of them above an open commit;
# D140 the tag names pop up framed the size of a branch label, opaque, with no browser title over them; branch labels stay in the row.
import os, sys; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from beacon_test import *

lines50 = ''.join(f'{i}\n' for i in range(1, 51))
d = project({'a.txt': lines50, 'c.txt': lines50, 'd.txt': lines50}, git=True)
g = lambda *c: subprocess.run(['git', '-c', 'user.name=t', '-c', 'user.email=t@t'] + list(c), cwd=d, check=True, capture_output=True)
put = lambda f, t: open(os.path.join(d, f), 'w', encoding='utf-8').write(t)
g('branch', '-M', 'main'); g('branch', 'del-me'); g('branch', 'ветка'); g('branch', 'fix#1')
g('checkout', '-qb', 'tmp/x&y'); put('c.txt', 'one\n' + lines50.split('\n', 1)[1]); g('commit', '-qam', 'xy-only'); g('checkout', '-q', 'main')
put('c.txt', lines50.replace('\n30\n', '\nthirty\n')); put('d.txt', lines50.replace('\n40\n', '\nforty\n')); g('commit', '-qam', 'two files', '-m', 'Issue: TST-1')
g('tag', 'build/5.35.200.0'); g('tag', 'build/5.36.0.0'); g('tag', 'build/5.35.200.1'); g('branch', 'rel/two')
g('mv', 'a.txt', 'b.txt'); put('b.txt', lines50.replace('\n7\n', '\nseven\n')); g('add', '-A'); g('commit', '-qm', 'rename')
g('tag', 'build/very-long-tag-name-for-the-release-candidate-5.37.0.0')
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

    # D120: tags out of the row's flow, the count left of the hash, the names on hovering the hash only
    R = lambda s: f"[...document.querySelectorAll('.cm')].find(r => r.querySelector('.m').textContent.endsWith({s!r}))"
    geo = lambda: F("[...document.querySelectorAll('.cm')].map(r => [r.querySelector('.h').getBoundingClientRect().left, r.querySelector('.m').getBoundingClientRect().left, r.querySelector('.m').getBoundingClientRect().width, r.getBoundingClientRect().top])")
    g0 = geo()
    check('D120: хеши и сообщения на одной вертикали во всех строках', len(g0) >= 4 and len({round(x[0], 1) for x in g0}) == 1 and len({round(x[1], 1) for x in g0}) == 1, g0)
    check('D120: теги не в потоке строки (в .m нет имён тегов)', F("![...document.querySelectorAll('.cm .m')].some(m => /build\\//.test(m.textContent))"), F("document.getElementById('rows').textContent")[:200])
    st = F(f"(() => {{ const r = {R('two files')}, w = r.querySelector('.hw'); return [r.querySelector('.tq').textContent, [...r.querySelectorAll('.tn i')].map(i => i.textContent).join('\\n'), getComputedStyle(r.querySelector('.tn')).opacity, getComputedStyle(r.querySelector('.tn')).visibility, {R('rename')}.querySelector('.tq').textContent, {R('rename')}.querySelector('.tq').getBoundingClientRect().width, r.querySelector('.tq').getBoundingClientRect().width]; }})()")
    check('D120: в покое «3» и «1», имён не видно, во всплывашке все три', st[0] == '3' and st[4] == '1' and st[1].split('\n') == ['build/5.36.0.0', 'build/5.35.200.1', 'build/5.35.200.0'] and st[2] == '0' and st[3] == 'hidden' and st[5] == st[6], st)
    mw = F(f"[{R('two files')}.querySelector('.m').getBoundingClientRect().width, {R('two files')}.querySelector('.ref').getBoundingClientRect().width]")
    check('D120: сообщению с тегами места не меньше, чем без них', all(abs(x[2] - g0[-1][2]) < 1 for x in g0[1:]), (g0, mw))
    F(f"{R('two files')}.scrollIntoView({{block: 'center'}})"); time.sleep(.2); g1 = geo()
    box = F(f"(() => {{ const b = {R('two files')}.querySelector('.m').getBoundingClientRect(); return [b.left + 20, b.top + b.height / 2]; }})()")
    fr().locator('body').hover(position={'x': box[0], 'y': box[1]}, force=True); time.sleep(.4)
    onmsg = F(f"getComputedStyle({R('two files')}.querySelector('.tn')).opacity")
    box = F(f"(() => {{ const b = {R('two files')}.querySelector('.h').getBoundingClientRect(); return [b.left + 8, b.top + b.height / 2]; }})()")
    fr().locator('body').hover(position={'x': box[0], 'y': box[1]}, force=True)
    fw(f"+getComputedStyle({R('two files')}.querySelector('.tn')).opacity > .95", 'tag names shown', 4)   # headless Chrome runs the fade slowly
    hv = F(f"[...{R('two files')}.querySelectorAll('.tn i')].map(i => [i.textContent, getComputedStyle(i.parentNode).opacity, getComputedStyle(i.parentNode).visibility, i.getBoundingClientRect().width > 20])")
    check('D120: наведение на сообщение тегов не показывает', onmsg == '0', onmsg)
    check('D120: наведение на хеш → видны все три имени', len(hv) == 3 and all(float(x[1]) > .95 and x[2] == 'visible' and x[3] for x in hv), hv)
    check('D120: геометрия строк при наведении не изменилась', geo() == g1, (g1, geo()))
    w = F(f"[{R('rename')}.querySelector('.tn i').scrollWidth > {R('rename')}.querySelector('.tn i').clientWidth, {R('rename')}.querySelector('.tq').getBoundingClientRect().width]")
    check('D120: длинное имя тега обрезается, колонка не раздвигается', w[0] and w[1] == st[6], w)
    # D140: branch labels stay framed in the row; the tag names pop up framed the same size, opaque, with no title anywhere above them
    b = F(f"""(() => {{ const r = {R('two files')}, f = r.querySelector('.m .ref'); return [f && f.textContent, f && f.getBoundingClientRect().width > 20,
      Math.max(...[...document.querySelectorAll('.cm')].map(c => c.querySelector('.m').getBoundingClientRect().left - c.getBoundingClientRect().left))]; }})()""")
    check('D140: ветка rel/two видна рамкой в строке, сообщение не сдвинуто (98px, как при D120)', b[0] == 'rel/two' and b[1] and b[2] <= 98.5, b)
    sz = F(f"""(() => {{ const r = {R('two files')}, n = r.querySelector('.tn'), c = getComputedStyle(n), f = r.querySelector('.m .ref'), fb = f.getBoundingClientRect().height;
      return [c.backgroundColor, c.backgroundImage, getComputedStyle(f).fontSize, fb, ...[...n.querySelectorAll('i')].map(i => [getComputedStyle(i).fontSize, i.getBoundingClientRect().height])]; }})()""")
    check('D140: имена тегов во всплывашке размером с рамку ветки (шрифт и высота)', len(sz) == 7 and all(x[0] == sz[2] and abs(x[1] - sz[3]) < 1.5 for x in sz[4:]), sz)
    check('D140: всплывашка тегов непрозрачная', sz[0].startswith('rgb(') and sz[1] == 'none', sz[:2])
    nt = F("[...document.querySelectorAll('.cm .hw')].filter(w => w.closest('[title]') || w.querySelector('[title]')).length + '/' + document.querySelectorAll('.cm .hw').length")
    check('D140: у значка тегов, хеша и строки нет title (нет системной подсказки)', nt.startswith('0/') and nt != '0/0', nt)
    fr().locator('body').hover(position={'x': 2, 'y': 2}, force=True)
    sel = lambda s: F(f"[...document.querySelectorAll('.cm')].find(r => r.querySelector('.m').textContent.endsWith({s!r})).click()")
    sel('two files'); time.sleep(.5)
    t = F("[...document.querySelectorAll('#chT i')].map(i => i.textContent)")
    check('D120: открытый коммит с тремя тегами → три имени над заголовком', t == ['build/5.36.0.0', 'build/5.35.200.1', 'build/5.35.200.0'] and F("document.getElementById('chT').getBoundingClientRect().bottom <= document.querySelector('#side .col-h').getBoundingClientRect().top"), t)

    # D26: branches named with '&' and in Cyrillic show their own graph
    def pick(name):
        F(f"""(() => {{ const b = document.getElementById('branches'); b.dispatchEvent(new Event('mouseenter'));
          [...b.querySelectorAll('.br')].find(r => r.title.startsWith({name!r} + ' ·')).click(); }})()""")
        time.sleep(1); return F("document.getElementById('h2').textContent + ' | ' + document.getElementById('rows').textContent")
    t = pick('tmp/x&y')
    check('D26: клик по tmp/x&y → граф этой ветки (xy-only)', 'граф · tmp/x&y' in t and 'xy-only' in t and 'rename' not in t, t[:160])
    t = pick('ветка')
    check('D26: клик по «ветка» → граф этой ветки', 'граф · ветка' in t and 'rename' not in t and 'xy-only' not in t, t[:160])
    check('D120: в истории без тегов колонки нет', F("document.querySelectorAll('.cm .hw, .cm .tq').length") == 0 and F("document.querySelectorAll('.cm').length") > 0, F("document.getElementById('rows').innerHTML")[:200])
    F("document.querySelector('.cm').click()"); time.sleep(.5)
    check('D120: открытый коммит без тегов → блока тегов нет', F("document.getElementById('chT').children.length === 0 && getComputedStyle(document.getElementById('chT')).display === 'none'"), F("document.getElementById('chT').innerHTML"))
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
    sel('rename'); fw("document.querySelectorAll('#diff .dl').length > 0 && !/читаю/.test(document.getElementById('diff').textContent)", 'rename diff')
    t = F("document.querySelector('#files .f').textContent")
    check('D24: в списке b.txt ← a.txt', 'b.txt' in t and '← a.txt' in t, t)
    a = F("[...document.querySelectorAll('#diff .dl.add')].map(e => e.textContent)")
    check('D24: дифф переименованного — одна добавленная строка «seven», не весь файл', a == ['seven'], a[:4])

    # D132: the message (title, body) runs on; the details line comes after the body
    sel('two files'); fw("document.querySelectorAll('#files .f').length === 2 && !document.getElementById('chB').hidden", 'body shown')
    ys = F("['chH', 'chB', 'chS'].map(i => document.getElementById(i).getBoundingClientRect().top)")
    check('D132: у коммита с телом заголовок выше тела, тело выше строки сведений', ys[0] < ys[1] < ys[2], ys)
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
