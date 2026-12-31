# The git screen (web/git.html in a frame, gitlog.go/git.go on the server):
# D25 a cut file list says so; D48 one gitlog per opening, nothing drawn or read while closed; D26 branch names git allows (Cyrillic, #, &);
# D27 a delete armed before the list was redrawn does not go through; D24 a renamed file is diffed against its old name;
# D43 a double click on a file not chosen yet opens it on its first change;
# D120 tags sit in a column left of the hash: their count at rest, the names on hovering the hash, all of them above an open commit;
# D140 the tag names pop up framed the size of a branch label, opaque, with no browser title over them;
# D142 branches join the tags: the row is hash and message only, the labels counted left of the hash, the names (as the old .ref) on hovering;
# D143 two badges of the same size, branches (fork icon) then tags (diamond), each counting and showing on hover only its own names;
# the branch list has no browser title;
# D455 a history read answered after a later one is dropped whole (its refusal too), the fetch it owed is not lost;
# D457 the event "repo" makes the open screen read again: no network, nothing moves; the closed one reads nothing;
# D151 a click on a hash (history row, the open commit's line) copies the full hash and does not open the commit; the message opens it;
# wrap: a long diff line wraps (no sideways scroll), the number and +/- on its first visual line, the rest under the text, a double click gives its number.
# All the above in the view «по файлу» (localStorage beacon-gitview=file); sheet: the view «все сразу» (default) — one gitsheet, sticky headers,
# folding by a click (remembered per commit), what is folded at once, «ещё N строк», binary/rename in one line, double clicks, switching keeps the file.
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
g('tag', 'build/very-long-tag-name-for-the-release-candidate-5.37.00.0')
os.makedirs(os.path.join(d, 'n'))
for i in range(403): put(f'n/{i}.txt', 'x\n')
branches = lambda: subprocess.run(['git', 'branch', '--format=%(refname:short)'], cwd=d, capture_output=True, text=True).stdout.split()

binary = build()
with browser() as br:
    srv = start(binary, d); pg = page(br, srv.url, init="localStorage.setItem('beacon-gitview','file')"); ready(pg)
    fr = lambda: next((f for f in pg.frames if '/git' in f.url), None)
    F = lambda js: fr().evaluate(js)
    fw = lambda js, what, t=8: waits(pg, lambda s: fr() and F(js), what, t)
    key(pg, 'Alt+g')
    fw("/rename/.test(document.body.textContent) && document.querySelectorAll('#files .f').length > 0", 'git log', 12)
    F("""(() => { window.__sent = []; const s = WebSocket.prototype.send; WebSocket.prototype.send = function (x) { try { __sent.push(JSON.parse(x).op); } catch (e) {} return s.call(this, x); }; })()""")
    # D25: the uncommitted row has 403 new files; 400 are listed and the rest is said
    fw("document.querySelectorAll('#files .f').length === 400", 'the cut list', 5)   # the opening may read the log twice (fetch): wait, then read text and count at once
    t, nf = F("[document.getElementById('chS').textContent + ' | ' + ((document.getElementById('more') || {}).textContent || ''), document.querySelectorAll('#files .f').length]")
    check('D142: открытый коммит без меток (незакоммиченное) → блока меток нет', F("document.getElementById('chT').children.length === 0 && getComputedStyle(document.getElementById('chT')).display === 'none'"), F("document.getElementById('chT').innerHTML"))
    check('D25: 403 новых файла → «400 из 403» и «ещё 3»', '400 из 403' in t and 'ещё 3' in t and nf == 400, (t, nf))
    # П3: git open → CSS animations of the scene under #gitView are paused, git's own are not; closed → all running
    PA = """(() => { const A = document.getAnimations().filter(a => a.animationName && a.effect && a.effect.target && a.effect.target.closest && a.effect.target.closest('.hero')); const g = a => a.effect.target.closest('#gitView'); return [A.filter(a => !g(a) && a.playState !== 'finished').map(a => a.playState), A.filter(g).map(a => a.playState), document.documentElement.classList.contains('git-open')]; })()"""
    sc, inn, cl = pg.evaluate(PA)
    check('П3: git открыт → git-open, анимации сцены под ним на паузе', cl and len(sc) >= 3 and all(x == 'paused' for x in sc), (cl, len(sc), set(sc)))
    check('П3: анимации внутри #gitView не на паузе', all(x != 'paused' for x in inn), inn)
    pg.evaluate('gitToggle(false)')
    sc, inn, cl = pg.evaluate(PA)
    check('П3: git закрыт → класса нет, анимации сцены идут', (not cl) and len(sc) >= 3 and all(x == 'running' for x in sc), (cl, len(sc), set(sc)))
    pg.evaluate('gitToggle(true)'); fw("document.querySelectorAll('#files .f').length === 400", 'git reopened', 8)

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
    w = F(f"(() => {{ const i = [...{R('rename')}.querySelectorAll('.kt .tn i')].find(i => i.textContent.length === 60); return i && [i.scrollWidth <= i.clientWidth + 1, {Q('rename', 't')}.getBoundingClientRect().width, i.textContent]; }})()")
    check('G1: имя тега из 60 знаков в подсказке целиком, без обрезки; колонка не раздвигается', w and w[0] and w[1] == st[8] and w[2] == 'build/very-long-tag-name-for-the-release-candidate-5.37.00.0', w)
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
    # G1: the open commit's labels are the same .ref chips as the hash's pop-up: the lane's colour, a remote branch dashed, the whole name (wrapped), no title (the name is already in the chip)
    lane = F(f"getComputedStyle({R('two files')}.querySelector('.kb .tn i')).color")
    ch = F("""(() => { const c = document.getElementById('chT'); return [...c.querySelectorAll('i')].map(i => { const s = getComputedStyle(i), b = i.getBoundingClientRect(), r = c.getBoundingClientRect();
      return [i.className, i.title, i.textContent, s.color, s.borderTopColor, s.borderTopStyle, i.scrollWidth <= i.clientWidth + 1 && i.scrollHeight <= i.clientHeight + 1, b.left >= r.left - .5 && b.right <= r.right + .5]; }); })()""")
    check('G1: метки открытого коммита — чипы .ref цвета своей дорожки (как в подсказке)', len(ch) == 4 and all(x[0] == 'ref' and x[1] == '' and x[3] == lane and x[4] == lane and x[5] == 'solid' for x in ch) and lane != 'rgb(214, 224, 232)', (lane, ch))
    RM = 'origin/' + 'remote-branch-' * 3 + 'x' * 11
    g('update-ref', 'refs/remotes/' + RM, 'main~1'); F("dispatchEvent(new Event('focus'))")   # a remote branch on the open commit, read again on focus
    fw(f"[...document.querySelectorAll('#chT i')].some(i => i.textContent === {RM!r})", 'remote chip')
    ch = [x for x in F("""(() => { const c = document.getElementById('chT'); return [...c.querySelectorAll('i')].map(i => { const s = getComputedStyle(i), b = i.getBoundingClientRect(), r = c.getBoundingClientRect();
      return [i.className, i.title, i.textContent, s.color, s.borderTopColor, s.borderTopStyle, i.scrollWidth <= i.clientWidth + 1 && i.scrollHeight <= i.clientHeight + 1, b.left >= r.left - .5 && b.right <= r.right + .5]; }); })()""") if x[2] == RM]
    check('G1: удалённая ветка в карточке — рамка пунктиром, имя из 60 знаков целиком внутри рамки, без title (имя и так видно)', len(RM) == 60 and len(ch) == 1 and ch[0][0] == 'ref rm' and ch[0][1] == '' and ch[0][5] == 'dashed' and ch[0][6] and ch[0][7], ch)
    g('update-ref', '-d', 'refs/remotes/' + RM); F("dispatchEvent(new Event('focus'))"); fw(f"![...document.querySelectorAll('#chT i')].some(i => i.textContent === {RM!r})", 'remote chip gone')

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
    # D151: a click on the hash copies the FULL hash and leaves the commit; the message opens it; the card's hash copies too
    F("window.__cp = []; navigator.clipboard.writeText = t => { __cp.push(t); return Promise.resolve(); }; 0")   # ends in 0: a string that evaluates to a function is called by Playwright
    s0 = F(SEL); j = F(f"+[...document.querySelectorAll('#rows .cm:not(.wt)')].find(r => +r.dataset.i !== {s0}).dataset.i")
    fh = g('rev-parse', F(f"document.querySelector('#rows .cm[data-i=\"{j}\"] .h').textContent")).stdout.decode().strip()
    fr().click(f"#rows .cm[data-i=\"{j}\"] .h"); time.sleep(.3)
    h1 = [F(SEL), F("__cp.slice()"), F("document.getElementById('note').textContent"), F(f"getComputedStyle(document.querySelector('#rows .cm[data-i=\"{j}\"] .h')).cursor")]
    check('D151: щелчок по хешу → скопирован полный хеш, коммит прежний, подпись «скопировано», курсор copy', len(fh) == 40 and h1[0] == s0 and h1[1] == [fh] and 'скопировано' in h1[2] and h1[3] == 'copy', (s0, j, fh, h1))
    fr().click(f"#rows .cm[data-i=\"{j}\"] .m"); fw(f"{SEL} === {j} && /{fh[:7]}/.test(document.querySelector('#chS b').textContent)", 'commit opened by message', 4)
    fr().click('#chS b'); time.sleep(.3)
    h2 = [F(SEL), F("__cp.slice()"), F("getComputedStyle(document.querySelector('#chS b')).cursor")]
    check('D151: щелчок по сообщению открывает коммит; по хешу в карточке → скопирован полный хеш', h2[0] == j and h2[1] == [fh, fh] and h2[2] == 'copy', (j, h2))
    # D43: double click on the second file of a commit (not chosen yet) opens it on its first change
    pg.evaluate("window.__opened = []; addEventListener('message', e => { if (e.data && e.data.t === 'beacon-open-file') __opened.push(e.data); })")
    sel('two files'); fw("document.querySelectorAll('#files .f').length === 2 && document.querySelectorAll('#diff .dl.add').length > 0", 'two files diff')
    nm = F("[...document.querySelectorAll('#files .f')].map(f => [f.title.split(' ')[0], (f.querySelector('.num') || {}).textContent, !!f.querySelector('.bar')])")
    check('NM: «по файлу» — у файлов коммита числа +N −M слева от полосок', nm == [['c.txt', '+1 −1', True], ['d.txt', '+1 −1', True]] and F("[...document.querySelectorAll('#files .f')].every(f => f.querySelector('.num').nextElementSibling === f.querySelector('.bar'))"), nm)
    fr().dblclick('#files .f[data-i="1"]')
    ok = waits(pg, "window.__opened.length > 0", 'open-file')
    o = pg.evaluate("__opened[0] || null")
    check('D43: двойной клик по невыбранному d.txt → line 40', ok and o and o['path'] == 'd.txt' and o['line'] == 40, o)
    ok = waits(pg, "cur && cur.path === 'd.txt' && $('ta').value.slice(0, $('ta').selectionStart).split('\\n').length === 40", 'editor on d.txt:40')
    check('D43: редактор открыл d.txt на строке 40', ok, pg.evaluate("cur && [cur.path, $('ta').value.slice(0, $('ta').selectionStart).split('\\n').length]".replace("$(", G + "(")))
    check('нет ошибок в консоли', not pg.errs, pg.errs[:3])
    stop(srv)

    # sheet: the view «все сразу» (the default: no beacon-gitview kept)
    big0 = ''.join(f'b{i}\n' for i in range(1, 201))
    d2 = project({'a.txt': lines50, 'big.txt': big0, 'package-lock.json': '{\n  "v": 1\n}\n', 'gone.txt': 'gone 1\ngone 2\ngone 3\n', 'old.txt': lines50}, git=True)
    g2 = lambda *c: subprocess.run(['git', '-c', 'user.name=t', '-c', 'user.email=t@t'] + list(c), cwd=d2, check=True, capture_output=True)
    put2 = lambda f, t: open(os.path.join(d2, f), 'w', encoding='utf-8').write(t)
    open(os.path.join(d2, 'img.bin'), 'wb').write(b'\x00\x01bin\x00' * 20); g2('add', '-A'); g2('commit', '-qm', 'bin')
    put2('a.txt', lines50.replace('\n30\n', '\nthirty\n')); put2('big.txt', ''.join(f'B{i}\n' for i in range(1, 76)) + ''.join(f'b{i}\n' for i in range(76, 201)))
    put2('package-lock.json', '{\n  "v": 2\n}\n'); os.remove(os.path.join(d2, 'gone.txt')); g2('mv', 'old.txt', 'new.txt')
    open(os.path.join(d2, 'img.bin'), 'wb').write(b'\x00\x02bin\x00' * 20); g2('add', '-A'); g2('commit', '-qm', 'sheet')
    put2('a.txt', lines50.replace('\n10\n', '\nten\n')); put2('new.txt', lines50.replace('\n20\n', '\ntwenty\n')); g2('commit', '-qam', 'later two')
    srv2 = start(binary, d2); p2 = page(br, srv2.url); ready(p2)
    fr2 = lambda: next((f for f in p2.frames if '/git' in f.url), None)
    F2 = lambda js: fr2().evaluate(js)
    fw2 = lambda js, what, t=8: waits(p2, lambda s: fr2() and F2(js), what, t)
    key(p2, 'Alt+g')
    fw2("document.querySelectorAll('#diff .fs').length > 0 && !/читаю/.test(document.getElementById('diff').textContent)", 'sheet shown', 12)
    check('sheet: по умолчанию «все сразу»: список файлов скрыт, лента разделов', F2("document.getElementById('side').classList.contains('sheet') && getComputedStyle(document.getElementById('files')).display === 'none' && document.querySelector('#viewB .on').dataset.v === 'sheet'"), F2("document.getElementById('side').className"))
    F2("""(() => { window.__sent = []; const s = WebSocket.prototype.send; WebSocket.prototype.send = function (x) { try { __sent.push(JSON.parse(x).op); } catch (e) {} return s.call(this, x); }; })()""")
    C2 = lambda s: F2(f"[...document.querySelectorAll('.cm')].find(r => r.querySelector('.m').textContent.endsWith({s!r})).click()")
    SH = "document.querySelectorAll('#diff .fs').length > 0 && !/читаю/.test(document.getElementById('diff').textContent)"
    C2('sheet'); fw2(SH + " && document.querySelectorAll('#diff .fs').length === 6", 'sheet commit')
    F2("__sent.length = 0"); C2('later two'); fw2(SH + " && document.querySelectorAll('#diff .fs').length === 2", 'later two'); time.sleep(.3)
    s = F2("[__sent.filter(o => o === 'gitsheet').length, __sent.filter(o => o === 'gitdiff').length, document.querySelectorAll('#diff .fs').length]")
    check('sheet: «later two» → два раздела, один gitsheet, ни одного gitdiff', s == [1, 0, 2], (s, F2("__sent")))
    C2('sheet'); fw2(SH + " && document.querySelectorAll('#diff .fs').length === 6", 'sheet commit')
    SEC = lambda name: f"[...document.querySelectorAll('#diff .fs')].find(s => s.querySelector('.f').title.split(' ')[0] === {name!r})"
    shut = lambda name: F2(f"{SEC(name)}.classList.contains('shut')")
    sh = {n: shut(n) for n in ['a.txt', 'big.txt', 'gone.txt', 'package-lock.json', 'img.bin', 'new.txt']}
    check('sheet: сразу свёрнуты удалённый, package-lock.json и файл на 150 строк (>100); остальные открыты', sh == {'a.txt': False, 'big.txt': True, 'gone.txt': True, 'package-lock.json': True, 'img.bin': False, 'new.txt': False}, sh)
    one = lambda name: F2(f"[{SEC(name)}.querySelector('.fb').children.length, {SEC(name)}.querySelector('.fb').textContent]")
    b1, r1 = one('img.bin'), one('new.txt')
    check('sheet: двоичный и чистое переименование — одна строка', b1 == [1, 'двоичный файл'] and r1 == [1, 'переименован: old.txt → new.txt'], (b1, r1))
    HD = lambda name: f"#diff .fs[data-i=\"{F2(SEC(name) + '.dataset.i')}\"] > .f"
    # one click folds at once (no wait for a double click): the time from the click to the fold, in the page
    T1 = lambda want: F2(f"""new Promise(r => {{ const s = {SEC('a.txt')}, h = s.querySelector('.f'), t0 = performance.now();
      h.dispatchEvent(new MouseEvent('click', {{bubbles: true, detail: 1, clientX: h.getBoundingClientRect().left + 30, clientY: h.getBoundingClientRect().top + 8}}));
      (function w() {{ if (s.classList.contains('shut') === {str(want).lower()}) return r(Math.round(performance.now() - t0)); if (performance.now() - t0 > 600) return r(-1); setTimeout(w, 5); }})(); }})""")
    t1 = T1(True); a1 = shut('a.txt'); time.sleep(.3); t2 = T1(False); a2 = shut('a.txt')
    check('sheet: один щелчок по заголовку сворачивает сразу (<150 мс), второй разворачивает', a1 and not a2 and 0 <= t1 < 150 and 0 <= t2 < 150, (a1, a2, t1, t2))
    F2("__sent.length = 0"); fr2().click(HD('big.txt'), position={'x': 30, 'y': 8}); fw2(f"{SEC('big.txt')}.querySelector('.more')", 'big.txt open', 3)
    bg_ = F2(f"[{SEC('big.txt')}.querySelectorAll('.dl:not(.hunk)').length, {SEC('big.txt')}.querySelector('.more').textContent]")
    check('sheet: раскрыт файл на 150 строк → первые 100 строк и «ещё N»', bg_[0] == 100 and 'ещё 53' in bg_[1], bg_)
    fr2().click(f"{HD('big.txt').replace(' > .f', '')} .more"); fw2(f"!{SEC('big.txt')}.querySelector('.more') && {SEC('big.txt')}.querySelectorAll('.dl:not(.hunk)').length === 153", 'big.txt whole', 3)
    bg_ = F2(f"[{SEC('big.txt')}.querySelectorAll('.dl:not(.hunk)').length, __sent.filter(o => o === 'gitdiff').length]")
    check('sheet: щелчок по «ещё N» догружает файл целиком (gitdiff)', bg_ == [153, 1], bg_)
    st = F2(f"(() => {{ const d = document.getElementById('diff'), h = {SEC('big.txt')}.querySelector('.f'); d.scrollTop = {SEC('big.txt')}.offsetTop + 300; return [getComputedStyle(h).position, getComputedStyle(h).backgroundColor, Math.round(h.getBoundingClientRect().top - d.getBoundingClientRect().top), d.scrollTop]; }})()")
    check('sheet: заголовок файла прилипает к верху ленты, фон непрозрачный', st[0] == 'sticky' and st[1].startswith('rgb(') and abs(st[2]) <= 1 and st[3] > 0, st)
    F2("document.getElementById('diff').scrollTop = 0"); time.sleep(.2)
    p2.evaluate("window.__op = []; window.__pm = postMessage; window.postMessage = function (d) { if (d && d.t === 'beacon-open-file') return __op.push(d); return __pm.apply(this, arguments); }")
    fr2().dblclick(HD('a.txt'), position={'x': 30, 'y': 8}); time.sleep(.5); o0 = p2.evaluate("__op.length"); s0 = shut('a.txt')
    check('sheet: двойной щелчок по заголовку не открывает редактор (два щелчка: свернул и развернул)', o0 == 0 and not s0, (o0, s0))
    A = HD('a.txt').replace(' > .f', '')
    fr2().dblclick(f"{A} .dl[data-n=\"28\"]"); waits(p2, "__op.length > 0", 'open a.txt:28', 3)
    fr2().dblclick(f"{A} .dl.del"); waits(p2, "__op.length > 1", 'open a.txt at a deleted line', 3)
    o = p2.evaluate("__op.map(d => [d.path, d.line])")
    check('sheet: двойной щелчок по строке → её номер (28), по удалённой → следующая строка новой версии (30); не свернулось', o == [['a.txt', 28], ['a.txt', 30]] and not shut('a.txt'), (o, shut('a.txt')))
    # manual folding is remembered when coming back to the commit
    fr2().click(HD('a.txt'), position={'x': 30, 'y': 8}); fw2(f"{SEC('a.txt')}.classList.contains('shut')", 'a.txt folded', 2)
    fr2().click(HD('package-lock.json'), position={'x': 30, 'y': 8}); fw2(f"!{SEC('package-lock.json')}.classList.contains('shut')", 'lock open', 2)
    C2('later two'); fw2(SH + " && document.querySelectorAll('#diff .fs').length === 2", 'later two')
    C2('sheet'); fw2(SH + " && document.querySelectorAll('#diff .fs').length === 6", 'sheet again')
    sh = {n: shut(n) for n in ['a.txt', 'package-lock.json', 'big.txt']}
    check('sheet: ручное сворачивание помнится при возврате к коммиту', sh == {'a.txt': True, 'package-lock.json': False, 'big.txt': False}, sh)
    # D148 in the sheet: after a click in the side, ↓ goes from header to header; switching the view keeps that file
    fr2().click(f"{HD('img.bin').replace(' > .f', '')} .fb"); k0 = int(F2(SEC('img.bin') + '.dataset.i'))
    ON = "+(document.querySelector('#diff .fs > .f.on') || {dataset: {i: -1}}).dataset.i"
    # the stuck file is taken at the next frame: a key pressed before it (a background headless page may draw none for 200 ms) starts from the old one
    F2("document.getElementById('diff').scrollTop = 0"); fw2(ON + " === 0", 'the top file chosen', 3)
    p2.keyboard.press('ArrowDown'); time.sleep(.2); p2.keyboard.press('ArrowDown'); time.sleep(.3)
    k1 = F2(ON)
    check('sheet: ↓↓ после щелчка в ленте → второй раздел ниже верхнего', k1 == 2, (k0, k1))
    fr2().click('#viewB [data-v="file"]'); fw2("document.querySelector('#files .f.on')", 'file view', 3)
    k2 = F2("[+document.querySelector('#files .f.on').dataset.i, localStorage.getItem('beacon-gitview')]")
    fr2().click('#viewB [data-v="sheet"]'); fw2(SH, 'sheet back', 3); time.sleep(.3)
    k3 = F2(f"[{ON}, localStorage.getItem('beacon-gitview')]")
    check('sheet: переключение вида сохраняет файл (туда и обратно)', k2 == [2, 'file'] and k3 == [2, 'sheet'], (k2, k3))
    # coming back to the window: the sheet keeps its place
    REL = f"[document.getElementById('diff').scrollTop, Math.round({SEC('new.txt')}.getBoundingClientRect().top - document.getElementById('diff').getBoundingClientRect().top)]"
    F2(f"document.getElementById('diff').scrollTop = {SEC('new.txt')}.offsetTop - 60"); time.sleep(.3); y0 = F2(REL)
    F2("dispatchEvent(new Event('focus'))"); time.sleep(1.5); fw2(SH, 'sheet reread', 3)
    y1 = F2(REL)
    check('sheet: после возврата фокуса лента на том же месте (файл на той же высоте)', y0[0] > 0 and y1[0] > 0 and abs(y1[1] - y0[1]) <= 2, (y0, y1))
    # NM: +N −M in the headers; a file deleted whole: red background, not struck through; a lone deleted line still struck
    nm = {n: F2(f"({SEC(n)}.querySelector('.f .num') || {{}}).textContent || null") for n in ['a.txt', 'big.txt', 'img.bin', 'gone.txt']}
    check('NM: «все сразу» — числа +N −M в заголовках, у двоичного нет', nm == {'a.txt': '+1 −1', 'big.txt': '+75 −75', 'img.bin': None, 'gone.txt': '+0 −3'}, nm)
    DS = lambda name: F2(f"[...{SEC(name)}.querySelectorAll('.dl.del')].map(l => [getComputedStyle(l).textDecorationLine, getComputedStyle(l).backgroundColor])")
    fr2().click(HD('gone.txt'), position={'x': 30, 'y': 8}); fw2(f"{SEC('gone.txt')}.querySelectorAll('.dl.del').length === 3", 'gone.txt open', 3)
    if shut('a.txt'): fr2().click(HD('a.txt'), position={'x': 30, 'y': 8}); fw2(f"{SEC('a.txt')}.querySelectorAll('.dl.del').length === 1", 'a.txt open', 3)
    gs, aS = DS('gone.txt'), DS('a.txt')
    check('NM: «все сразу» — удалённый целиком файл: красный фон, без зачёркивания', len(gs) == 3 and all(x[0] == 'none' and x[1].startswith('rgba(255, 107, 111') for x in gs), gs)
    check('NM: «все сразу» — одиночная удалённая строка в изменённом файле зачёркнута', len(aS) == 1 and aS[0][0] == 'line-through' and aS[0][1] == 'rgba(0, 0, 0, 0)', aS)
    fr2().click(HD('gone.txt'), position={'x': 30, 'y': 8}); fw2(f"{SEC('gone.txt')}.classList.contains('shut')", 'gone.txt folded', 2)
    # the view is remembered after a reload
    fr2().click('#viewB [data-v="file"]'); time.sleep(.3); p2.reload(); ready(p2); key(p2, 'Alt+g')
    fw2("document.querySelectorAll('#files .f').length > 0", 'file view after reload', 12)
    check('sheet: выбранный вид помнится после перезагрузки', F2("!document.getElementById('side').classList.contains('sheet') && getComputedStyle(document.getElementById('files')).display !== 'none'"), F2("document.getElementById('side').className"))
    FD = "[...document.querySelectorAll('#diff .dl.del')].map(l => [getComputedStyle(l).textDecorationLine, getComputedStyle(l).backgroundColor])"
    C2('sheet'); fw2("document.querySelectorAll('#files .f').length === 6", 'sheet in file view', 4)
    fr2().click(f"#files .f[title^='gone.txt']"); fw2("document.querySelectorAll('#diff .dl.del').length === 3", 'gone.txt in file view', 3); gs = F2(FD)
    fr2().click(f"#files .f[title^='a.txt']"); fw2("document.querySelectorAll('#diff .dl.del').length === 1 && document.querySelector('#diff .dl.del').dataset.n === '30'", 'a.txt in file view', 3); aS = F2(FD)
    check('NM: «по файлу» — удалённый целиком файл: красный фон, без зачёркивания; одиночная удалённая строка зачёркнута', len(gs) == 3 and all(x[0] == 'none' and x[1].startswith('rgba(255, 107, 111') for x in gs) and aS == [['line-through', 'rgba(0, 0, 0, 0)']], (gs, aS))
    # the view «по файлу»: a double click on a diff line opens the file on that line; a deleted line → the next line of the new version
    p2.evaluate("window.__op = []; window.__pm = postMessage; window.postMessage = function (d) { if (d && d.t === 'beacon-open-file') return __op.push(d); return __pm.apply(this, arguments); }")
    fr2().dblclick('#diff .dl[data-n="28"]:not(.del)'); waits(p2, "__op.length > 0", 'file view: open a.txt:28', 3)
    fr2().dblclick('#diff .dl.del'); waits(p2, "__op.length > 1", 'file view: open a.txt at a deleted line', 3)
    o = p2.evaluate("(window.postMessage = __pm), __op.map(d => [d.path, d.line])")
    check('«по файлу»: двойной щелчок по строке diff → её номер (28), по удалённой → следующая (30)', o == [['a.txt', 28], ['a.txt', 30]], o)
    check('sheet: нет ошибок в консоли', not p2.errs, p2.errs[:3])
    stop(srv2)
    # G3: Cmd/Ctrl+F — the search field: in the history a filter (message, hash from 4 chars, changed file names), in the diff <mark> with Enter / Shift+Enter
    d3 = project({'a.txt': lines50, 'package-lock.json': '{\n  "v": 1\n}\n'}, git=True)
    g3 = lambda *c: subprocess.run(['git', '-c', 'user.name=t', '-c', 'user.email=t@t'] + list(c), cwd=d3, check=True, capture_output=True, text=True)
    put3 = lambda f, t: open(os.path.join(d3, f), 'w', encoding='utf-8').write(t)
    put3('a.txt', lines50.replace('\n5\n', '\nfive\n')); g3('commit', '-qam', 'alpha feature')
    put3('<b>x.txt', 'see <b>x here\n'); g3('add', '-A'); g3('commit', '-qm', 'touch weird')
    put3('a.txt', lines50.replace('\n5\n', '\nfive\n').replace('\n10\n', '\nneedle one\n').replace('\n20\n', '\nneedle two\n'))
    put3('package-lock.json', '{\n  "needle": 2\n}\n'); g3('commit', '-qam', 'beta work')
    beta = g3('rev-parse', 'HEAD').stdout.strip()
    log3 = [x.strip().split('\n') for x in g3('log', '--format=%x1e%H%x1f%s', '--name-only').stdout.split('\x1e') if x.strip()]
    def bpre():   # the shortest prefix (from 4) of beta's hash found nowhere else: no other hash starts with it, no message or path holds it
        for n in range(4, 41):
            p = beta[:n]
            if not any(r[0].split('\x1f')[0] != beta and (r[0].split('\x1f')[0].startswith(p) or p in r[0].split('\x1f')[1].lower() or any(p in f.lower() for f in r[1:])) for r in log3): return p
    srv3 = start(binary, d3); p3 = page(br, srv3.url); ready(p3)
    fr3 = lambda: next((f for f in p3.frames if '/git' in f.url), None)
    F3 = lambda js: fr3().evaluate(js)
    fw3 = lambda js, what, t=8: waits(p3, lambda s: fr3() and F3(js), what, t)
    key(p3, 'Alt+g'); fw3("/beta work/.test(document.body.textContent) && document.querySelectorAll('#diff .fs').length > 0", 'g3 log', 12)
    VIS = "[...document.querySelectorAll('.cm')].filter(r => r.offsetParent).map(r => r.querySelector('.m').textContent)"
    fr3().click("#rows .cm .m >> text='alpha feature'"); key(p3, 'Control+f')
    ok = fw3("document.getElementById('q') && document.getElementById('q').offsetParent && document.activeElement.id === 'q'", 'search field', 3)
    check('G3: Ctrl/Cmd+F открывает поле поиска с фокусом', ok)
    p3.keyboard.type('alpha'); ok = fw3(f"JSON.stringify({VIS}) === '[\"alpha feature\"]'", 'filter by message', 3)
    check('G3: слово из сообщения → остаётся только этот коммит', ok, F3(VIS))
    ns = F3("document.getElementById('bg').dataset.strands")
    check('G3: кончик выбранной ветки скрыт фильтром → нити от ветки нет', ns == '0', ns)
    fr3().fill('#q', '<b>x'); ok = fw3(f"JSON.stringify({VIS}) === '[\"touch weird\"]'", 'filter by file', 5)
    check('G3: имя файла «<b>x» → коммит, который его добавил; разметка цела', ok and F3("!document.querySelector('#rows b, #q ~ b')"), F3(VIS))
    bp = bpre(); fr3().fill('#q', bp); ok = fw3(f"{VIS}.includes('beta work')", 'filter by hash', 3)
    check('G3: 4 знака хеша → этот коммит, остальных нет', ok and F3(VIS) == ['beta work'], F3(VIS))
    key(p3, 'Escape'); ok = fw3(f"document.getElementById('q').value === '' && {VIS}.length >= 4 && document.getElementById('q').offsetParent", 'esc clears', 3)
    check('G3: Esc очищает поле, все коммиты снова видны, поле открыто', ok, F3(VIS))
    key(p3, 'Escape'); ok = fw3("!document.getElementById('q').offsetParent", 'esc closes', 3)
    check('G3: второй Esc закрывает поле, экран git остаётся', ok and F3("frameElement.getClientRects().length > 0 && !!frameElement.offsetParent"))
    fr3().click("#rows .cm .m >> text='beta work'"); fw3("document.querySelectorAll('#diff .fs .dl').length > 0 && !/читаю/.test(document.getElementById('diff').textContent)", 'beta sheet', 5)
    fr3().click('#chH'); key(p3, 'Control+f'); p3.keyboard.type('needle')
    MK = "[...document.querySelectorAll('#diff mark')].map(m => [m.textContent, m.classList.contains('on'), !!m.closest('.fs.shut')])"
    ok = fw3("document.querySelectorAll('#diff .dl mark').length === 2", 'marks', 3); mk = F3(MK)
    check('G3: в diff совпадения в <mark>, в свёрнутом файле не ищется, первое — текущее', ok and [m[0] for m in mk] == ['needle', 'needle'] and [m[1] for m in mk] == [True, False] and not any(m[2] for m in mk), mk)
    key(p3, 'Enter'); a1 = [m[1] for m in F3(MK)]; key(p3, 'Shift+Enter'); a2 = [m[1] for m in F3(MK)]
    check('G3: Enter → следующее совпадение, Shift+Enter → предыдущее', a1 == [False, True] and a2 == [True, False], (a1, a2))
    QN = "document.getElementById('qn').textContent"
    fr3().click("#rows .cm .m >> text='touch weird'"); ok = fw3(f"/<b>x here/.test(document.getElementById('diff').textContent) && {QN} === 'нет'", 'other commit: no marks', 5)
    check('G3: другой коммит при открытом поиске в diff → счётчик «нет», меток нет', ok and F3("document.querySelectorAll('#diff mark').length") == 0, F3(QN))
    fr3().click("#rows .cm .m >> text='beta work'"); ok = fw3(f"document.querySelectorAll('#diff .dl mark').length === 2 && {QN} === '1 / 2'", 'beta again: marks', 5)
    check('G3: вернулись к коммиту → совпадения подсвечены заново, счётчик «1 / 2»', ok, [F3(MK), F3(QN)])
    fr3().click(f"{'#diff .fs'}:has(.f[title^='package-lock.json']) .f", position={'x': 30, 'y': 8}); ok = fw3(f"document.querySelectorAll('#diff .dl mark').length === 3 && /\\/ 3$/.test({QN})", 'unfolded: 3 marks', 5)
    check('G3: развернули свёрнутый файл → его совпадения подсвечены, счётчик из 3', ok, [F3(MK), F3(QN)])
    fr3().click("#rows .cm .m >> text='touch weird'"); fw3("/<b>x here/.test(document.getElementById('diff').textContent)", 'weird sheet', 5)
    fr3().click('#chH'); key(p3, 'Control+f'); fr3().fill('#q', '<b>x'); ok = fw3("document.querySelectorAll('#diff .dl mark').length >= 1", 'weird mark', 3)
    check('G3: «<b>x» в diff подсвечен как текст, тегов из данных нет', ok and F3("[...document.querySelectorAll('#diff .dl mark')].every(m => m.textContent === '<b>x' && !m.children.length)"), F3(MK))
    key(p3, 'Escape'); key(p3, 'Escape')
    check('G3: нет ошибок в консоли', not p3.errs, p3.errs[:3])
    stop(srv3)
    # Р62: the opening fetch makes the screen read the repository again only when it brought something; a click on «fetch» always does
    far = os.path.join(tempfile.mkdtemp(prefix='far-', dir=TMP), 'far.git'); d4 = project({'a.txt': lines50}, git=True); mate = d4 + '-mate'
    git4 = lambda cwd, *c: subprocess.run(['git', '-c', 'user.name=t', '-c', 'user.email=t@t'] + list(c), cwd=cwd, check=True, capture_output=True)
    git4(d4, 'branch', '-M', 'main'); git4(d4, 'init', '-q', '--bare', far); git4(d4, 'remote', 'add', 'origin', far); git4(d4, 'push', '-qu', 'origin', 'main'); git4(d4, 'fetch', '-q'); git4(d4, 'clone', '-q', '-b', 'main', far, mate)   # the first fetch ever adds origin/HEAD: a change of its own
    COUNT = "window.__sent = []; { const s = WebSocket.prototype.send; WebSocket.prototype.send = function (x) { try { __sent.push(JSON.parse(x).op); } catch (e) {} return s.call(this, x); }; }"
    srv4 = start(binary, d4); READS = ('gitfetch', 'gitlog', 'gitshow', 'gitsheet')
    def opened(what):   # a fresh page, the screen opened, its fetch over: the page, its frame's eval and the commands sent
        p4 = page(br, srv4.url, init=COUNT); ready(p4); F4 = lambda js: next(f for f in p4.frames if '/git' in f.url).evaluate(js)
        key(p4, 'Alt+g'); ok = waits(p4, lambda s: F4("document.getElementById('fetchB').className === 'ok' && document.querySelectorAll('#diff .fs').length > 0"), what, 12); time.sleep(1.2)
        return p4, F4, ok, F4("__sent.slice()")
    p4, F4, ok, sent = opened('nothing new')
    check('Р62: fetch ничего не принёс → каждая команда чтения ушла один раз', ok and [sent.count(o) for o in READS] == [1, 1, 1, 1], sent)
    F4("__sent.length = 0"); F4("document.getElementById('fetchB').click()"); ok = waits(p4, lambda s: F4("__sent.includes('gitsheet')"), 'read after the click', 5)
    check('Р62: щелчок по «fetch» перечитывает, как раньше, и без новостей', ok and F4("__sent.filter(o => o === 'gitlog').length") == 1, F4("__sent.slice()"))
    check('Р62: нет ошибок в консоли', not p4.errs, p4.errs[:3]); p4.context.close()
    open(os.path.join(mate, 'a.txt'), 'a').write('more\n'); git4(mate, 'commit', '-qam', 'from the mate'); git4(mate, 'push', '-q', 'origin', 'main')
    p4, F4, ok, sent = opened('a new commit')
    got = waits(p4, lambda s: F4("[...document.querySelectorAll('.cm .m')].some(m => m.textContent.endsWith('from the mate'))"), 'the new commit', 5)
    check('Р62: в удалённом новый коммит → история перечитана, он в списке', ok and got and sent.count('gitlog') in (2, 3), sent)   # the third: the event "repo" of the branch now behind (D457)
    p4.context.close(); stop(srv4)
    # D455: a read of the history answered after a later one draws nothing, neither its answer nor its refusal; the fetch it owed is made by the later one
    d5 = project({'a.txt': lines50}, git=True); git4(d5, 'branch', '-M', 'main'); git4(d5, 'checkout', '-qb', 'side'); open(os.path.join(d5, 's.txt'), 'w').write('s\n'); git4(d5, 'add', '-A'); git4(d5, 'commit', '-qm', 'side tip')
    git4(d5, 'checkout', '-q', 'main'); open(os.path.join(d5, 'm.txt'), 'w').write('m\n'); git4(d5, 'add', '-A'); git4(d5, 'commit', '-qm', 'main tip')
    HOLD = """window.__hold = ''; window.__sent = []; { const s = WebSocket.prototype.send; WebSocket.prototype.send = function (x) { const o = JSON.parse(x); __sent.push(o.op);
      if (o.op !== 'gitlog' || !__hold) return s.call(this, x); if (__hold === 'bad') o.op = 'nosuch'; __hold = ''; setTimeout(() => { s.call(this, JSON.stringify(o)); window.__late = true; }, 1200); }; }"""
    srv5 = start(binary, d5); p5 = page(br, srv5.url, init=HOLD); ready(p5); key(p5, 'Alt+g'); F5 = lambda js: next(f for f in p5.frames if '/git' in f.url).evaluate(js)
    fw5 = lambda js, what, t=8: waits(p5, lambda s: F5(js), what, t)
    ROWS = "[...document.querySelectorAll('.cm .m')].map(m => m.textContent).join('|')"; PICK = "(document.querySelector('.br.pick span') || {}).textContent"; SEL = "(document.querySelector('.cm.sel .m') || {}).textContent"
    BR5 = lambda n: f"(document.getElementById('branches').classList.remove('fold'), [...document.querySelectorAll('.br')].find(b => b.firstChild.textContent === '{n}').click())"
    fw5("document.querySelectorAll('#diff .fs').length > 0 && document.getElementById('fetchB').className !== 'run'", 'the screen of D455', 12)
    for how in ('slow', 'bad'):
        F5(BR5('main')); fw5(f"{PICK} === 'main' && {SEL} === 'main tip'", 'main shown'); time.sleep(.5)
        F5(f"__late = false; __hold = '{how}'; {{ const n = Date.now; Date.now = () => n() + 120000; }} __sent.length = 0; dispatchEvent(new Event('focus')); {BR5('side')}")
        fw5("__late", 'the late answer', 5); time.sleep(.8); r = [F5(PICK), F5(SEL), 'side tip' in F5(ROWS), F5("__sent.filter(o => o === 'gitfetch').length")]
        check(f'D455: чтение по фокусу опоздало ({how}) → на экране выбранная ветка и её верхний коммит, fetch не потерян', r == ['side', 'side tip', True, 1], r)
    F5("window.dispatchEvent(new Event('focus'))"); time.sleep(1); check('D455: следующее чтение по фокусу — та же ветка', F5(PICK) == 'side', F5(PICK))
    # D457: the event "repo" makes the open screen read the repository again: one gitlog, no network, nothing on the screen moves; closed it reads nothing
    F5(BR5('main')); fw5(f"{PICK} === 'main' && {SEL} === 'main tip'", 'main shown'); time.sleep(1)
    for k in range(4): open(os.path.join(d5, f'big{k}.txt'), 'w').write(lines50 * 2)
    git4(d5, 'add', '-A'); git4(d5, 'commit', '-qm', 'big')
    for k in range(40): git4(d5, 'commit', '-q', '--allow-empty', '-m', f'filler {k}')
    F5("dispatchEvent(new Event('focus'))"); fw5(f"{ROWS}.includes('filler 39')", 'the fillers'); time.sleep(1)
    row = lambda t: f"[...document.querySelectorAll('.cm')].find(r => r.querySelector('.m').textContent === '{t}').click()"
    F5(row('big')); fw5("document.querySelectorAll('#diff .fs').length === 4 && !/читаю/.test(document.getElementById('diff').textContent)", 'the big commit'); time.sleep(.5)
    TOPS = "[document.getElementById('graph').scrollTop, document.getElementById('diff').scrollTop, (document.querySelector('.f.on') || {title: ''}).title.split(' ')[0]]"; 
    def still():   # the place once it has stopped moving: sections drawn for the first time (content-visibility) shift it a little by themselves
        a = None
        for _ in range(12):
            b = F5(TOPS)
            if a == b: break
            a = b; time.sleep(1.2)
        return b
    OPS = lambda o: F5(f"__sent.filter(o => o === '{o}').length")
    F5("document.getElementById('graph').scrollTop = 300; document.getElementById('diff').scrollTop = 2300; document.getElementById('branches').dispatchEvent(new Event('mouseenter'))"); time.sleep(.5); t0 = still(); F5("__sent.length = 0")
    git4(d5, 'commit', '-q', '--allow-empty', '-m', 'from outside')
    ok = fw5(f"{ROWS}.includes('from outside')", 'the outside commit', 6); time.sleep(3)
    check('D457: коммит из другой программы появился сам, без сети и без перечитывания выбранного', ok and [OPS(o) for o in ('gitlog', 'gitfetch', 'gitshow')] == [1, 0, 0], F5("__sent.slice()"))
    check('D457: выбранный коммит, прокрутка графа и листа, файл, раскрытый список веток на месте', F5(SEL) == 'big' and F5(TOPS) == t0 and t0[0] == 300 and t0[1] > 2000 and F5("!document.getElementById('branches').classList.contains('fold')"), (F5(SEL), t0, F5(TOPS)))
    F5("document.getElementById('branches').dispatchEvent(new Event('mouseleave'))"); time.sleep(.6)
    for k in range(4): open(os.path.join(d5, f'big{k}.txt'), 'w').write((lines50 * 2).replace('\n', '!\n'))
    fw5(f"{ROWS}.includes('Незакоммиченные')", 'the worktree row', 6); F5(row('Незакоммиченные изменения')); FULL = "document.querySelectorAll('#diff .fs').length >= 4 && !/читаю/.test(document.getElementById('diff').textContent)"
    fw5(FULL, 'the worktree'); time.sleep(1); F5("document.querySelectorAll('#diff .fs.shut > .f').forEach(h => h.click())"); time.sleep(1); fw5("document.querySelectorAll('#diff .more').length === 4", 'cut files', 5)
    F5("document.querySelector('#diff .more').click()"); time.sleep(1); F5("document.getElementById('diff').scrollTop = 6500"); time.sleep(.5)
    F5("window.__blink = 0; new MutationObserver(() => { if ([...document.querySelectorAll('#diff .fs')].some(s => /^big/.test(s.querySelector('.f').title) && /читаю/.test(s.textContent))) __blink++; }).observe(document.getElementById('diff'), { childList: true, subtree: true })"); t0 = still()
    open(os.path.join(d5, 'znew.txt'), 'w').write('z\n'); ok = fw5("[...document.querySelectorAll('#diff .f')].some(f => f.title.startsWith('znew'))", 'the new file', 6); time.sleep(1)
    check('D457: «сейчас» перечитано само: новый файл в листе, место, файл и раскрытое «ещё N строк» те же, лист не мигнул', ok and F5(TOPS) == t0 and t0[1] > 5000 and F5("document.querySelectorAll('#diff .more').length") == 3 and F5('__blink') == 0, (t0, F5(TOPS), F5('__blink')))
    F5("document.querySelector('#viewB i[data-v=file]').click()"); time.sleep(.5); F5("document.querySelector('#files .f[data-i=\"2\"]').click()"); fw5("document.querySelectorAll('#diff .dl').length > 150", 'the third file'); F5("document.getElementById('diff').scrollTop = 900"); time.sleep(.3); t0 = still()
    open(os.path.join(d5, 'a0.txt'), 'w').write('z\n'); ok = fw5("[...document.querySelectorAll('#files .f')].some(f => f.title.startsWith('a0'))", 'the new file in the list', 6); time.sleep(1)
    check('D457: вид «по файлу»: тот же файл и место', ok and F5(TOPS) == t0 and t0[1] == 900 and t0[2].startswith('big'), (t0, F5(TOPS)))
    ev(p5, 'gitToggle(false)'); time.sleep(.5); F5("__sent.length = 0"); git4(d5, 'commit', '-q', '--allow-empty', '-m', 'while closed'); time.sleep(2.5); check('D457: экран закрыт → ничего не читает', F5("__sent.slice()") == [], F5("__sent.slice()"))
    ev(p5, 'gitToggle(true)'); check('D457: открыт снова → коммит на месте', fw5(f"{ROWS}.includes('while closed')", 'the closed commit', 6))
    check('D455: нет ошибок в консоли', not p5.errs, p5.errs[:3])
    p5.context.close(); stop(srv5)
done('git_screen')
