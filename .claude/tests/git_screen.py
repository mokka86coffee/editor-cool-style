# The git screen (web/git.html in a frame, gitlog.go/git.go on the server):
# D25 a cut file list says so; D48 one gitlog per opening, nothing drawn or read while closed; D26 branch names git allows (Cyrillic, #, &);
# D27 a delete armed before the list was redrawn does not go through; D24 a renamed file is diffed against its old name;
# D43 a double click on a file not chosen yet opens it on its first change;
# D120 tags sit in a column left of the hash: their count at rest, the names on hovering the hash, all of them above an open commit;
# D140 the tag names pop up framed the size of a branch label, opaque, with no browser title over them;
# D142 branches join the tags: the row is hash and message only, one count of all labels left of the hash, the names (as the old .ref) on hovering it;
# the branch list has no browser title.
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
    check('D142: открытый коммит без меток (незакоммиченное) → блока меток нет', F("document.getElementById('chT').children.length === 0 && getComputedStyle(document.getElementById('chT')).display === 'none'"), F("document.getElementById('chT').innerHTML"))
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
    check('D142: в покое «4» и «2» (ветки и теги вместе), имён не видно, во всплывашке ветка, потом три тега', st[0] == '4' and st[4] == '2' and st[1].split('\n') == ['rel/two', 'build/5.36.0.0', 'build/5.35.200.1', 'build/5.35.200.0'] and st[2] == '0' and st[3] == 'hidden' and st[5] == st[6], st)
    mw = F(f"{R('two files')}.querySelector('.m').getBoundingClientRect().width")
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
    check('D142: наведение на хеш → видны все четыре имени', len(hv) == 4 and all(float(x[1]) > .95 and x[2] == 'visible' and x[3] for x in hv), hv)
    check('D120: геометрия строк при наведении не изменилась', geo() == g1, (g1, geo()))
    w = F(f"[{R('rename')}.querySelector('.tn i:last-child').scrollWidth > {R('rename')}.querySelector('.tn i:last-child').clientWidth, {R('rename')}.querySelector('.tq').getBoundingClientRect().width]")
    check('D120: длинное имя тега обрезается, колонка не раздвигается', w[0] and w[1] == st[6], w)
    # D142: the row is [count][hash][message][author · time]; the names pop up as the old .ref (values taken from it before D142), opaque, no title
    rw = F("""[...document.querySelectorAll('.cm')].map(r => [[...r.children].map(e => e.className).join(' '), r.querySelectorAll('.tq').length, r.querySelector('.m').children.length,
      r.querySelector('.m').getBoundingClientRect().left - r.getBoundingClientRect().left, r.querySelector('.m').getBoundingClientRect().width, r.querySelector('.m').textContent])""")
    check('D142: в строке только значок+хеш, сообщение, автор; рамок нет', all(x[0] == 'hw m a' and x[1] == 1 and x[2] == 0 for x in rw) and F("document.querySelectorAll('.cm .m .ref, .cm > .ref, .cm [title]:not(.m), .cm[title]').length") == 0, rw)
    check('D142: сообщение не сдвинуто дальше, чем при значке тегов (98px)', max(x[3] for x in rw) <= 98.5, [x[3] for x in rw])
    ini = F(f"(() => {{ const r = [...document.querySelectorAll('.cm')].pop(); return [r.querySelector('.tq').textContent, [...r.querySelectorAll('.tn i')].map(i => i.textContent).sort().join(','), r.querySelector('.m').textContent, r.querySelector('.m').getBoundingClientRect().width, r.querySelector('.m').scrollWidth]; }})()")
    check('D142: у коммита с тремя ветками значок «3», имена в подсказке, сообщение видно целиком', ini[0] == '3' and ini[1] == 'del-me,fix#1,ветка' and ini[2] and ini[3] > 60 and ini[4] <= ini[3] + 1, ini)
    sz = F(f"""(() => {{ const r = {R('two files')}, n = r.querySelector('.tn'), c = getComputedStyle(n);
      return [c.backgroundColor, c.backgroundImage, ...[...n.querySelectorAll('i')].map(i => {{ const s = getComputedStyle(i); return [s.fontSize, s.letterSpacing, s.color, s.borderTopColor, s.borderTopStyle, s.paddingTop, s.paddingLeft, s.paddingBottom, s.fontWeight, s.borderRadius, i.getBoundingClientRect().height]; }})]; }})()""")
    old = ['8px', '1.76px', 'rgb(79, 209, 197)', 'rgb(79, 209, 197)', 'solid', '4px', '7px', '3px', '500', '2px', 20]
    check('D142: имена веток и тегов в подсказке как прежняя рамка ветки (бирюза, 8px, .22em, отступы, высота)', len(sz) == 6 and all(x[:10] == old[:10] and abs(x[10] - old[10]) < 1.5 for x in sz[2:]), sz[2:4])
    check('D140: всплывашка тегов непрозрачная', sz[0].startswith('rgb(') and sz[1] == 'none', sz[:2])
    nt = F("[...document.querySelectorAll('.cm .hw')].filter(w => w.closest('[title]') || w.querySelector('[title]')).length + '/' + document.querySelectorAll('.cm .hw').length")
    check('D140: у значка тегов, хеша и строки нет title (нет системной подсказки)', nt.startswith('0/') and nt != '0/0', nt)
    fr().locator('body').hover(position={'x': 2, 'y': 2}, force=True)
    sel = lambda s: F(f"[...document.querySelectorAll('.cm')].find(r => r.querySelector('.m').textContent.endsWith({s!r})).click()")
    sel('two files'); time.sleep(.5)
    t = F("[...document.querySelectorAll('#chT i')].map(i => i.textContent)")
    check('D142: открытый коммит → ветка, потом три тега над заголовком', t == ['rel/two', 'build/5.36.0.0', 'build/5.35.200.1', 'build/5.35.200.0'] and F("document.getElementById('chT').getBoundingClientRect().bottom <= document.querySelector('#side .col-h').getBoundingClientRect().top"), t)

    # D26: branches named with '&' and in Cyrillic show their own graph
    def pick(name):
        F(f"""(() => {{ const b = document.getElementById('branches'); b.dispatchEvent(new Event('mouseenter'));
          [...b.querySelectorAll('.br')].find(r => r.querySelector('span').textContent === {name!r}).click(); }})()""")
        time.sleep(1); return F("document.getElementById('h2').textContent + ' | ' + document.getElementById('rows').textContent")
    t = pick('tmp/x&y')
    check('D26: клик по tmp/x&y → граф этой ветки (xy-only)', 'граф · tmp/x&y' in t and 'xy-only' in t and 'rename' not in t, t[:160])
    t = pick('ветка')
    check('D26: клик по «ветка» → граф этой ветки', 'граф · ветка' in t and 'rename' not in t and 'xy-only' not in t, t[:160])
    F("[...document.querySelectorAll('.cm')].pop().click()"); time.sleep(.5)
    t = sorted(F("[...document.querySelectorAll('#chT i')].map(i => i.textContent)"))
    check('D142: открытый коммит только с ветками → три ветки над заголовком', t == ['del-me', 'fix#1', 'ветка'], t)
    nt = F("[document.querySelectorAll('#branches .br').length, document.querySelectorAll('#branches .br[title]').length, document.querySelectorAll('#branches .ic[title]').length]")
    check('D142: у строк списка веток нет title (кнопки удаления — с title)', nt[0] > 3 and nt[1] == 0 and nt[2] > 0, nt)
    pick('main')

    # D27: arm the delete, the list is read again, the next click only arms it again; one more deletes
    row = "[...document.querySelectorAll('#branches .br')].find(r => /^del-me$|ещё клик/.test(r.querySelector('span').textContent))"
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
