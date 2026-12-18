# The git screen (web/git.html in a frame, gitlog.go/git.go on the server):
# D25 a cut file list says so; D48 one gitlog per opening, nothing drawn or read while closed; D26 branch names git allows (Cyrillic, #, &);
# D27 a delete armed before the list was redrawn does not go through; D24 a renamed file is diffed against its old name;
# D43 a double click on a file not chosen yet opens it on its first change;
# D120 tags sit in a column left of the hash: their count at rest, the names on hovering the hash, all of them above an open commit;
# D140 the tag names pop up framed the size of a branch label, opaque, with no browser title over them;
# D142 branches join the tags: the row is hash and message only, the labels counted left of the hash, the names (as the old .ref) on hovering;
# D143 two badges of the same size, branches (fork icon) then tags (diamond), each counting and showing on hover only its own names;
# the branch list has no browser title;
# wrap: a long diff line wraps (no sideways scroll), the number and +/- on its first visual line, the rest under the text, a double click gives its number.
import os, sys; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from beacon_test import *

LONG = 'one ' + 'word ' * 40 + 'x' * 200   # ~400 chars: words, then one unbroken run
lines50 = ''.join(f'{i}\n' for i in range(1, 51))
d = project({'a.txt': lines50, 'c.txt': lines50, 'd.txt': lines50}, git=True)
g = lambda *c: subprocess.run(['git', '-c', 'user.name=t', '-c', 'user.email=t@t'] + list(c), cwd=d, check=True, capture_output=True)
put = lambda f, t: open(os.path.join(d, f), 'w', encoding='utf-8').write(t)
g('branch', '-M', 'main'); g('branch', 'del-me'); g('branch', 'ветка'); g('branch', 'fix#1')
g('checkout', '-qb', 'tmp/x&y'); put('c.txt', LONG + '\n' + lines50.split('\n', 1)[1]); g('commit', '-qam', 'xy-only'); g('checkout', '-q', 'main')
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
    Q = lambda s, k: f"{R(s)}.querySelector('.k{k} .tq')"
    st = F(f"(() => {{ const r = {R('two files')}; return [{Q('two files', 'b')}.textContent, {Q('two files', 't')}.textContent, [...r.querySelectorAll('.kb .tn i')].map(i => i.textContent).join('\\n'), [...r.querySelectorAll('.kt .tn i')].map(i => i.textContent).join('\\n'), [...r.querySelectorAll('.tn')].map(n => getComputedStyle(n).opacity + getComputedStyle(n).visibility).join(','), {Q('rename', 'b')}.textContent, {Q('rename', 't')}.textContent, {Q('rename', 't')}.getBoundingClientRect().width, {Q('two files', 't')}.getBoundingClientRect().width, {Q('two files', 'b')}.getBoundingClientRect().width]; }})()")
    check('D143: в покое два значка: веток «1», тегов «3» (у rename «1» и «1»), имён не видно', st[0] == '1' and st[1] == '3' and st[5] == '1' and st[6] == '1' and st[4] == '0hidden,0hidden' and st[7] == st[8] == st[9], st)
    check('D143: в подсказке веток только ветка, в подсказке тегов только три тега', st[2] == 'rel/two' and st[3].split('\n') == ['build/5.36.0.0', 'build/5.35.200.1', 'build/5.35.200.0'], st[2:4])
    ic = F(f"""(() => {{ const p = k => {{ const s = getComputedStyle({R('two files')}.querySelector('.k' + k + ' .tq'), '::after'); return [s.content, s.webkitMaskImage || s.maskImage, s.transform]; }}; return [p('b'), p('t')]; }})()""")
    check('D143: у значков разные иконки (ветка — вилка, тег — ромб)', ic[0][0] != 'none' and ic[1][0] != 'none' and ic[0][1].startswith('url(') and ic[1][1] == 'none' and ic[1][2].startswith('matrix') and ic[0][2] == 'none', ic)
    mw = F(f"{R('two files')}.querySelector('.m').getBoundingClientRect().width")
    check('D120: сообщению с тегами места не меньше, чем без них', all(abs(x[2] - g0[-1][2]) < 1 for x in g0[1:]), (g0, mw))
    F(f"{R('two files')}.scrollIntoView({{block: 'center'}})"); time.sleep(.2); g1 = geo()
    box = F(f"(() => {{ const b = {R('two files')}.querySelector('.m').getBoundingClientRect(); return [b.left + 20, b.top + b.height / 2]; }})()")
    fr().locator('body').hover(position={'x': box[0], 'y': box[1]}, force=True); time.sleep(.4)
    onmsg = F(f"[...{R('two files')}.querySelectorAll('.tn')].map(n => getComputedStyle(n).opacity).join(',')")
    TN = lambda k: f"[...{R('two files')}.querySelectorAll('.k{k} .tn i')].map(i => [i.textContent, getComputedStyle(i.parentNode).opacity, getComputedStyle(i.parentNode).visibility, i.getBoundingClientRect().width > 20])"
    def over(k):   # hover the centre of one badge, wait for its names
        box = F(f"(() => {{ const b = {Q('two files', k)}.getBoundingClientRect(); return [b.left + b.width / 2, b.top + b.height / 2]; }})()")
        fr().locator('body').hover(position={'x': box[0], 'y': box[1]}, force=True)
        fw(f"+getComputedStyle({R('two files')}.querySelector('.k{k} .tn')).opacity > .95", f'{k} names shown', 4)   # headless Chrome runs the fade slowly
        time.sleep(.3); return F(TN('t')), F(TN('b'))
    ht, hb = over('t')
    check('D120: наведение на сообщение имён не показывает', onmsg == '0,0', onmsg)
    check('D143: наведение на значок тегов → видны три тега, ветки скрыты', [x[0] for x in ht] == ['build/5.36.0.0', 'build/5.35.200.1', 'build/5.35.200.0'] and all(float(x[1]) > .95 and x[2] == 'visible' and x[3] for x in ht) and all(x[2] == 'hidden' for x in hb), (ht, hb))
    check('D120: геометрия строк при наведении не изменилась', geo() == g1, (g1, geo()))
    ht, hb = over('b')
    check('D143: наведение на значок веток → видна только ветка, теги скрыты', [x[0] for x in hb] == ['rel/two'] and all(float(x[1]) > .95 and x[2] == 'visible' and x[3] for x in hb) and all(x[2] == 'hidden' for x in ht), (ht, hb))
    fr().locator('body').hover(position={'x': 2, 'y': 2}, force=True); fw(f"getComputedStyle({R('two files')}.querySelector('.kb .tn')).visibility == 'hidden'", 'names hidden', 4)
    box = F(f"(() => {{ const b = {Q('two files', 't')}.getBoundingClientRect(), r = {R('two files')}.getBoundingClientRect(); return [b.left + b.width / 2, r.top + 2, r.height]; }})()")
    fr().locator('body').hover(position={'x': box[0], 'y': box[1]}, force=True); time.sleep(.5)
    top = F(f"getComputedStyle({R('two files')}.querySelector('.kt .tn')).visibility")
    check('D143: наведение у верхнего края строки над значком тегов → подсказка открывается', top == 'visible' and box[2] >= 26, (top, box))
    w = F(f"[{R('rename')}.querySelector('.kt .tn i:last-child').scrollWidth > {R('rename')}.querySelector('.kt .tn i:last-child').clientWidth, {Q('rename', 't')}.getBoundingClientRect().width]")
    check('D120: длинное имя тега обрезается, колонка не раздвигается', w[0] and w[1] == st[8], w)
    # D142: the row is [count][hash][message][author · time]; the names pop up as the old .ref (values taken from it before D142), opaque, no title
    rw = F("""[...document.querySelectorAll('.cm')].map(r => [[...r.children].map(e => e.className).join(' '), r.querySelectorAll('.tq').length, r.querySelector('.m').children.length,
      r.querySelector('.m').getBoundingClientRect().left - r.getBoundingClientRect().left, r.querySelector('.m').getBoundingClientRect().width, r.querySelector('.m').textContent])""")
    check('D143: в строке только два значка+хеш, сообщение, автор; рамок нет', all(x[0] == 'hw m a' and x[1] == 2 and x[2] == 0 for x in rw) and F("document.querySelectorAll('.cm .m .ref, .cm > .ref, .cm [title]:not(.m), .cm[title]').length") == 0, rw)
    check('D143: сообщение сдвинуто не дальше, чем на два значка по 22px (116px; при одном значке D142 было 98px)', max(x[3] for x in rw) <= 116.5, [x[3] for x in rw])
    ini = F(f"(() => {{ const r = [...document.querySelectorAll('.cm')].pop(); return [r.querySelector('.kb .tq').textContent, [...r.querySelectorAll('.kb .tn i')].map(i => i.textContent).sort().join(','), r.querySelector('.m').textContent, r.querySelector('.m').getBoundingClientRect().width, r.querySelector('.m').scrollWidth, r.querySelector('.kt .tq').textContent, r.querySelectorAll('.kt .tn').length]; }})()")
    check('D143: у коммита с тремя ветками значок веток «3», тегов пусто, имена в подсказке веток, сообщение видно целиком', ini[0] == '3' and ini[1] == 'del-me,fix#1,ветка' and ini[2] and ini[3] > 60 and ini[4] <= ini[3] + 1 and ini[5] == '' and ini[6] == 0, ini)
    sz = F(f"""(() => {{ const r = {R('two files')}, ns = [...r.querySelectorAll('.tn')];
      return [ns.map(n => getComputedStyle(n).backgroundColor).join(','), ns.map(n => getComputedStyle(n).backgroundImage).join(','), ...[...r.querySelectorAll('.tn i')].map(i => {{ const s = getComputedStyle(i); return [s.fontSize, s.letterSpacing, s.color, s.borderTopColor, s.borderTopStyle, s.paddingTop, s.paddingLeft, s.paddingBottom, s.fontWeight, s.borderRadius, i.getBoundingClientRect().height]; }})]; }})()""")
    old = ['8px', '1.76px', 'rgb(79, 209, 197)', 'rgb(79, 209, 197)', 'solid', '4px', '7px', '3px', '500', '2px', 20]
    check('D142: имена веток и тегов в подсказке как прежняя рамка ветки (бирюза, 8px, .22em, отступы, высота)', len(sz) == 6 and all(x[:10] == old[:10] and abs(x[10] - old[10]) < 1.5 for x in sz[2:]), sz[2:4])
    check('D140: обе всплывашки непрозрачные', sz[0].count('rgb(') == 2 and 'rgba' not in sz[0] and sz[1] == 'none,none', sz[:2])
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
    # wrap: the long first line of c.txt in xy-only
    sel('xy-only'); fw("document.querySelectorAll('#diff .dl.add').length > 0 && !/читаю/.test(document.getElementById('diff').textContent)", 'xy-only diff')
    w = F("""(() => { const d = document.getElementById('diff'), l = d.querySelector('.dl.add'), b = l.getBoundingClientRect(), lh = parseFloat(getComputedStyle(l).lineHeight);
      const r = document.createRange(); r.selectNodeContents(l); const rs = [...r.getClientRects()].filter(x => x.width > 0);
      return [d.scrollWidth, d.clientWidth, l.dataset.n, l.textContent.length, Math.round(b.height / lh), [...new Set(rs.map(x => Math.round(x.top)))].length,
        Math.min(...rs.map(x => x.left)) - b.left, parseFloat(getComputedStyle(l, '::before').top), parseFloat(getComputedStyle(l, '::after').top), lh]; })()""")
    check('wrap: длинная строка diff → у #diff нет прокрутки вбок', w[0] <= w[1] + 1, w)
    check('wrap: строка ~400 знаков в нескольких визуальных строках', w[3] > 390 and w[4] >= 2 and w[5] >= 2, w)
    check('wrap: номер и метка у первой визуальной строки, продолжение под текстом (не под номером)', w[2] == '1' and 0 <= w[7] < w[9] and 0 <= w[8] < w[9] and w[6] >= 45, w)
    pg.evaluate("window.__wrap = []; window.__pm = postMessage; window.postMessage = function (d) { if (d && d.t === 'beacon-open-file') return __wrap.push(d); return __pm.apply(this, arguments); }")   # caught, the editor is not opened
    hb = F("document.querySelector('#diff .dl.add').getBoundingClientRect().height")
    fr().locator('#diff .dl.add').dblclick(position={'x': 120, 'y': hb - 5}); waits(pg, "__wrap.length > 0", 'open-file', 3)
    o = pg.evaluate("(window.postMessage = __pm), __wrap.map(d => [d.path, d.line])")
    check('wrap: двойной щелчок по продолжению перенесённой строки → c.txt, её номер 1', o == [['c.txt', 1]], o)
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
    SEL, FS = "+document.querySelector('.cm.sel').dataset.i", "+document.querySelector('#files .f.on').dataset.i"
    # arrows: ↑/↓ move through the list last clicked — the files of the open commit, or the commits
    fr().click('#files .f[data-i="1"]'); fw("document.querySelector('#files .f.on').dataset.i === '1'", 'second file chosen'); c0 = F(SEL)
    pg.keyboard.press('ArrowUp'); time.sleep(.3); a1 = [F(FS), F(SEL)]
    pg.keyboard.press('ArrowDown'); time.sleep(.3); a2 = [F(FS), F(SEL)]
    check('стрелки: щелчок по файлу, ↑ затем ↓ → листаются файлы (1→0→1), коммит прежний', a1 == [0, c0] and a2 == [1, c0], (c0, a1, a2))
    F("document.getElementById('branches').dispatchEvent(new Event('mouseleave'))"); fw("document.getElementById('branches').classList.contains('fold')", 'branches folded')   # D27 left the panel open over the rows
    fr().click(f"#rows .cm[data-i=\"{c0}\"] .m"); time.sleep(.3)
    pg.keyboard.press('ArrowDown'); time.sleep(.5); a3 = F(SEL)
    check('стрелки: щелчок по строке истории, ↓ → сменился коммит', a3 == c0 + 1, (c0, a3))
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
