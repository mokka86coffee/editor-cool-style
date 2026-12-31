# K1: merge conflicts in the git screen (web/git.html; the blocks by the editor's own cfScan/cfWho/cfKeep in js/tools/conflict.js).
# A real merge leaves two files in conflict (one named «<b>x.txt»). Both views («все сразу» and «по файлу»): the conflicted files stand on top
# under «конфликты», each block has «наша / их / обе»; a choice writes the file on disk and the blocks are counted again; after the last block
# the file is added to the index (no unmerged entry, no markers) and leaves the group; a file with blocks left is not added; the file open in
# the editor with unsaved changes is not touched, a window says to save it first; a file name with markup stays text.
# D479: a line `=======` inside a side: no buttons, a line says to edit it in the editor, the file is not written; with a base part (diff3) the choice is right.
# Н9: while the merge goes on the commit window keeps its ticks: one taken off comes back, «снять все» takes nothing off; a tick can still be put on.
import os, sys; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from beacon_test import *

base = ''.join(f'{i}\n' for i in range(1, 31))
d = project({'a.txt': base, '<b>x.txt': base, 'ok.txt': base}, git=True)
g = lambda *c, check=True: subprocess.run(['git', '-c', 'user.name=t', '-c', 'user.email=t@t'] + list(c), cwd=d, check=check, capture_output=True, text=True)
put = lambda f, t: open(os.path.join(d, f), 'w', encoding='utf-8').write(t)
get = lambda f: open(os.path.join(d, f), encoding='utf-8').read()
g('branch', '-M', 'main'); g('checkout', '-qb', 'other')
put('a.txt', base.replace('\n5\n', '\nfive-theirs\n').replace('\n20\n', '\ntwenty-theirs\n')); put('<b>x.txt', base.replace('\n9\n', '\nnine-theirs\n'))
g('commit', '-qam', 'theirs'); g('checkout', '-q', 'main')
put('a.txt', base.replace('\n5\n', '\nfive-ours\n').replace('\n20\n', '\ntwenty-ours\n')); put('<b>x.txt', base.replace('\n9\n', '\nnine-ours\n'))
g('commit', '-qam', 'ours'); g('merge', 'other', check=False); put('ok.txt', base.replace('\n3\n', '\nthree\n'))
unmerged = lambda f: g('ls-files', '-u', '--', f).stdout.strip() != ''
staged = lambda f: f in g('diff', '--cached', '--name-only').stdout.split('\n')
check('setup: два файла в конфликте слияния', unmerged('a.txt') and unmerged('<b>x.txt') and get('a.txt').count('<<<<<<<') == 2)

binary = build()
with browser() as br:
    srv = start(binary, d); pg = page(br, srv.url); ready(pg)
    fr = lambda: next((f for f in pg.frames if '/git' in f.url), None)
    F = lambda js: fr().evaluate(js)
    fw = lambda js, what, t=8: waits(pg, lambda s: fr() and F(js), what, t)
    # a.txt open in the editor with an unsaved change
    open_file(pg, 'a.txt'); pg.focus('#ta'); key(pg, 'Meta+End'); pg.keyboard.insert_text('Z'); time.sleep(.3)
    check('setup: a.txt не сохранён в редакторе', pg.evaluate("docs.get('a.txt').dirty"))
    key(pg, 'Alt+g')
    # the sheet (default view): the group on top, the blocks with their buttons
    fw("document.querySelectorAll('#diff .cfx .cfk').length === 9", 'conflict blocks in the sheet', 12)
    heads = F("[...document.querySelectorAll('#diff > .fg, #diff > .fs > .f')].map(e => e.classList.contains('fg') ? '#' + e.textContent : e.firstChild.textContent)")
    check('простыня: сверху «конфликты · 2», под ней оба конфликтных файла, потом «изменения»', heads[:3] == ['#конфликты · 2', '<b>x.txt', 'a.txt'] and heads[3] == '#изменения', heads)
    check('простыня: у каждого блока «наша / их / обе», блоков 3', F("[...document.querySelectorAll('#diff .cfx')].map(x => [...x.querySelectorAll('.cfk')].map(b => b.textContent.split(' ·')[0]).join('/'))") == ['наша/их/обе'] * 3)
    check('имя «<b>x.txt» — текст, разметки из имени нет', F("!document.querySelector('#diff .fs b, #diff .fg b') && [...document.querySelectorAll('#diff .fs > .f')].some(e => e.firstChild.textContent === '<b>x.txt')"))
    pg.screenshot(path='/private/tmp/claude-501/s/908123214627/scratchpad/k1.png')
    # unsaved in the editor: nothing written, a window says to save first
    A = "[...document.querySelectorAll('#diff .fs')].find(s => s.querySelector('.f').firstChild.textContent === 'a.txt')"
    before = get('a.txt'); F(A + "?.querySelector('.cfk.u')?.click()")
    check('несохранённые правки → окно «сначала сохраните»', waits(pg, "!document.getElementById('uiErr').hidden && /сохраните/.test(document.getElementById('uiErr').textContent)", 'the warning', 4))
    time.sleep(.5); check('несохранённые правки → файл на диске не изменён', get('a.txt') == before)
    fr().locator('body').press('Escape'); time.sleep(.3)
    check('Esc при открытом окне закрывает окно, экран git остаётся', pg.evaluate("document.getElementById('uiErr').hidden && gitOpen"))
    pg.evaluate("gitToggle(false)"); pg.focus('#ta'); key(pg, 'Backspace'); time.sleep(.3)
    check('setup: правка убрана, a.txt чист', not pg.evaluate("docs.get('a.txt').dirty"))
    pg.evaluate("gitToggle(true)"); fw("document.querySelectorAll('#diff .cfx .cfk').length === 9", 'the sheet again', 8)
    # «наша» on the first block of a.txt, by a quick double click: exactly one block is resolved
    fr().locator('.fs[data-i="1"] .cfk.u').first.dblclick(); time.sleep(1.5)
    ok = waits(pg, lambda s: get('a.txt').count('<<<<<<<') == 1, 'a.txt written', 5)
    check('«наша» → на диске наша сторона первого блока, блок исчез', ok and 'five-ours' in get('a.txt') and 'five-theirs' not in get('a.txt'), get('a.txt')[:120])
    check('двойной щелчок → разрешён ровно один блок', get('a.txt').count('<<<<<<<') == 1 and 'twenty-ours' in get('a.txt') and 'twenty-theirs' in get('a.txt'))
    check('простыня: у a.txt остался один блок', fw(A + "?.querySelectorAll('.cfx').length === 1", 'one block left', 5))
    check('файл с оставшимися маркерами не добавлен в индекс', unmerged('a.txt'), g('ls-files', '-s', '--', 'a.txt').stdout)   # git diff --cached lists an unmerged path too: the stages 1-3 say it is not added
    # «их» on the last block: the file goes to the index and leaves the group (after the write the editor reloads a.txt and the screen may
    # read the list again: the click waits until the sheet is quiet)
    time.sleep(1); fw(A + "?.querySelectorAll('.cfx').length === 1 && !/читаю/.test(document.getElementById('diff').textContent)", 'the sheet settled', 5)
    F(A + "?.querySelector('.cfk.n')?.click()")
    ok = waits(pg, lambda s: not unmerged('a.txt'), 'a.txt staged', 6)
    t = get('a.txt')
    check('последний блок → файл в индексе, без маркеров', ok and staged('a.txt') and '<<<<<<<' not in t and '>>>>>>>' not in t and 'twenty-theirs' in t and g('diff', '--cached', '--', 'a.txt').stdout.count('<<<') == 0, (F("document.getElementById('note').textContent"), F(A + "?.innerHTML.slice(0, 300)"), t.replace(chr(10), '|')[:200]))
    check('a.txt ушёл из группы, «конфликты · 1»', fw("document.querySelector('#diff > .fg').textContent === 'конфликты · 1' && document.querySelectorAll('#diff .cfx').length === 1", 'the group of one', 8))
    check('второй файл с блоками в индекс не добавлен', unmerged('<b>x.txt'))
    # the view «по файлу»: the group on top of the list, the blocks of the chosen file, «обе»
    F("document.querySelector('#viewB i[data-v=file]')?.click()")
    check('по файлу: сверху «конфликты · 1» и <b>x.txt', fw("document.querySelector('#files > .fg') && document.querySelector('#files > .fg').textContent === 'конфликты · 1' && document.querySelector('#files > .fg + .f').firstChild.textContent === '<b>x.txt'", 'the list', 6))
    F("document.querySelector('#files > .fg + .f')?.click()")
    check('по файлу: блок с «наша / их / обе»', fw("document.querySelectorAll('#diff .cfx .cfk').length === 3", 'the block', 6))
    F("document.querySelector('#diff .cfk.b')?.click()")
    ok = waits(pg, lambda s: not unmerged('<b>x.txt'), 'x staged', 6); t = get('<b>x.txt')
    check('по файлу: «обе» → обе стороны (наша первой), файл в индексе', ok and staged('<b>x.txt') and t.index('nine-ours') < t.index('nine-theirs') and '=======' not in t, t[:120])
    check('по файлу: группы «конфликты» больше нет', fw("!document.querySelector('#files > .fg') && !document.querySelector('#diff .cfx')", 'no group', 8))
    check('ok.txt не тронут и не в индексе', not staged('ok.txt'))
    # D479: the marker line inside our side, without and with a base part
    if not pg.evaluate('gitOpen'): pg.evaluate('gitToggle(true)')
    F("document.querySelector('#viewB i[data-v=sheet]')?.click()"); SHOTS = os.environ.get('D479_SHOTS')
    d2 = project({'odd.md': 'Title\n\nend\n', 'odd3.md': 'Title\n\nend\n'}, git=True); g2 = lambda *c: subprocess.run(['git', '-c', 'user.name=t', '-c', 'user.email=t@t', '-c', 'core.editor=true'] + list(c), cwd=d2, capture_output=True, text=True)
    put2 = lambda f, t: open(os.path.join(d2, f), 'w').write(t); get2 = lambda f: open(os.path.join(d2, f)).read(); g2('checkout', '-qb', 'other')
    for f in ('odd.md', 'odd3.md'): put2(f, 'Theirs\n\nend\n')
    g2('commit', '-qam', 'theirs'); g2('checkout', '-q', '-')
    for f in ('odd.md', 'odd3.md'): put2(f, 'Heading\n=======\nours\n\nend\n')
    g2('commit', '-qam', 'ours'); g2('merge', 'other'); g2('checkout', '--conflict=diff3', '--', 'odd3.md'); was2 = get2('odd.md')
    check('D479 setup: git оставил блоки со строкой ======= внутри нашей стороны', was2.count('=======') == 2 and '|||||||' in get2('odd3.md'), (was2, get2('odd3.md')))
    srv2 = start(binary, d2)
    for th in ('пыль', '') if SHOTS else ('',):
        pg2 = page(br, srv2.url, init=f"localStorage.setItem('beacon-theme', JSON.stringify('{th}'))" if th else ''); ready(pg2); key(pg2, 'Alt+g'); fr2 = lambda: next(f for f in pg2.frames if '/git' in f.url)
        waits(pg2, lambda s: fr2().evaluate("document.querySelectorAll('#diff .cfx').length === 2"), 'two blocks', 12)
        if SHOTS: time.sleep(1); pg2.screenshot(path=os.path.join(SHOTS, f"d479-{'dust' if th else 'dark'}.png"))
        if th: pg2.context.close()
        if not th:
            S2 = lambda n: f"[...document.querySelectorAll('#diff .fs')].find(s => s.querySelector('.f').title.startsWith('{n} ') || s.querySelector('.f').title === '{n}')"
            r = fr2().evaluate(f"(s => [s.querySelectorAll('.cfk').length, s.querySelector('.cfh').textContent, s.querySelectorAll('.cu, .ct').length])({S2('odd.md')})")
            check('D479: неясный блок → кнопок нет, сказано поправить в редакторе, стороны не окрашены', r[0] == 0 and 'лишняя строка =======' in r[1] and r[2] == 0, r)
            fr2().evaluate(f"{S2('odd3.md')}.querySelector('.cfk.u').click()"); ok = waits(pg2, lambda s: '<<<<<<<' not in get2('odd3.md'), 'odd3 written', 6)
            check('D479: diff3 → «наша» пишет нашу сторону целиком, вместе со строкой =======', ok and get2('odd3.md') == 'Heading\n=======\nours\n\nend\n', get2('odd3.md'))
            time.sleep(1); check('D479: файл с неясным блоком на диске не изменён', get2('odd.md') == was2, get2('odd.md')); check('D479: нет ошибок в консоли', not pg2.errs, pg2.errs[:3])
            if SHOTS: pg2.context.close()
    stop(srv2)
    # Н9: the commit window during the merge
    if pg.evaluate('gitOpen'): pg.evaluate('gitToggle(false)')
    g('config', 'user.name', 't'); g('config', 'user.email', 't@t')
    T = "[...$('cmFiles').querySelectorAll('input')].map(b => b.checked)"; idle = "cm.phase === 'ready' && !cm.staging"
    pg.evaluate("$('cmBtn').click()"); wait(pg, "!$('cm').hidden && " + idle, 'git to wait for the message', 15); t0 = pg.evaluate(T)
    check('Н9 setup: идёт слияние, все галочки стоят', pg.evaluate('gitOp') == 'merge' and len(t0) == 3 and all(t0), (pg.evaluate('gitOp'), t0))
    names = lambda: g('diff', '--cached', '--name-only').stdout; was = names()
    pg.click('#cmFiles input'); time.sleep(1); wait(pg, idle, 'ready', 15)
    check('Н9 снятая галочка возвращается, набор в индексе тот же, заметка объясняет', pg.evaluate(T) == t0 and names() == was and 'идёт слияние' in pg.evaluate("$('cmNote').textContent"), (pg.evaluate(T), names()))
    pg.click('#cmAll'); time.sleep(1.5)
    check('Н9 «снять все» ничего не снимает', pg.evaluate(T) == t0 and names() == was, (pg.evaluate(T), names()))
    put('late.txt', 'l\n'); wait(pg, "$('cmFiles').querySelectorAll('input').length === 4", 'the new file in the list', 15)
    pg.click('#cmFiles input:not(:checked)'); time.sleep(1); wait(pg, idle, 'ready', 15)
    check('Н9 поставить галочку можно', pg.evaluate(T) == [True] * 4 and 'late.txt' in names(), (pg.evaluate(T), names()))
    key(pg, 'Escape', .3)
    check('нет ошибок в консоли', not pg.errs, pg.errs[:3])
done('git_conflicts')
