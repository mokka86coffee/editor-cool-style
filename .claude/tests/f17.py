# F17: tasks (js/scene/tasks.js, mode 'task' of #wPop). The strip's «задачи · N» shows no number or title until clicked; the list: number
# and title, newest on top, × removes a row in one click without opening it; adding by four slides (number and title, body, expected,
# actual: Enter, Cmd+Enter, the arrows, back keeps the text, empty slides pass, neither number nor title = no task, Esc keeps the draft);
# the card: number, title, body with line breaks and links as plain text, expected and actual side by side at 1440, an empty block hidden;
# edit, delete, a reload keeps them; each project has its own, kept by the server under HOME/.beacon/tasks (the test's own HOME), a drafted task stays behind;
# the list outlives a restart of the server on another port in a clean browser context; a list from before in localStorage moves to the
# server once (added without repeating ids, the key removed); a failed save shows «не сохранено», keeps the list and goes through on reconnect;
# meetings as before; editor keys typed in a task field do nothing; a clean console.
# D158: the tasks and meetings windows sit near the centre of the screen, inside it at 1440×900 and 760×600, with bigger row fonts.
#   python3 .claude/tests/f17.py        (F17_SHOTS=<folder>: f17-a..d.png)
from beacon_test import *

A = project({'app.ts': 'const a = 1;\n'}); B = project({'b.ts': 'const b = 2;\n'})
binary = build()
SEL = "(s => document.querySelector('#wPop ' + s))"
def q(pg, s, js='!!x'): return pg.evaluate(f"(() => {{ const x = document.querySelector('#wPop ' + {s!r}); return {js}; }})()")
def rows(pg): return pg.evaluate("[...document.querySelectorAll('#wPop .tk-row')].map(r => [r.querySelector('.k') ? r.querySelector('.k').textContent : '', r.querySelector('.t').textContent])")
def btn(pg): return pg.evaluate("document.getElementById('tkBtn').textContent")
def view(pg): return pg.evaluate("document.getElementById('wPop').hidden ? 'closed' : document.getElementById('wPop').dataset.m + ':' + (document.getElementById('wPop').dataset.v || '')")
def click(pg, s): pg.click('#wPop ' + s); time.sleep(.3)
def typ(pg, t): pg.keyboard.type(t); time.sleep(.1)
def focused(pg): return pg.evaluate("document.activeElement && document.activeElement.dataset ? document.activeElement.dataset.f || '' : ''")
def step(pg): return q(pg, '.tk-steps b', "x ? x.textContent : ''")
def nopal(pg):                                                                # a new folder opens its tree in the palette
    if pg.is_visible('#pal'): pg.focus('#pal input') if pg.is_visible('#pal input') else None; key(pg, 'Escape', .3)
def close(pg):                                                                # Esc steps back: card or slides to the list, the list closes
    for _ in range(3):
        if view(pg) == 'closed': return
        if not pg.evaluate("document.getElementById('wPop').contains(document.activeElement)"): pg.focus('#wPop')
        key(pg, 'Escape', .25)
def placed(pg, row):                                                          # D158: the window inside the screen at 1440×900 and 760×600, its centre near the screen's, the row font bigger than before
    out = []
    for w, h in ((1440, 900), (760, 600)):
        pg.set_viewport_size({'width': w, 'height': h}); time.sleep(.3)
        r = pg.evaluate("(() => { const r = $('wPop').getBoundingClientRect(); return [r.left, r.top, r.right, r.bottom]; })()")
        out.append(r[0] >= 0 and r[1] >= 0 and r[2] <= w and r[3] <= h and abs((r[0] + r[2]) / 2 - w / 2) <= w * .25 and abs((r[1] + r[3]) / 2 - h / 2) <= h * .25)
    pg.set_viewport_size({'width': 1440, 'height': 900}); time.sleep(.2)
    fs = pg.evaluate(f"parseFloat(getComputedStyle(document.querySelector('#wPop ' + {row!r})).fontSize)")
    return all(out) and fs >= row_min(row), (out, fs)
def row_min(row): return 13 if 'tk-row' in row else 12
def open_list(pg):
    if view(pg) != 'task:list': close(pg); pg.click('#tkBtn'); time.sleep(.3)

with browser() as br:
    srv = start(binary, A, cwd=REPO, home=TMP)   # chroot goes only inside the home folder: both projects are in it
    pg = page(br, srv.url); ready(pg); open_file(pg, 'app.ts')
    check('the button: «задачи», no count while empty', pg.is_visible('#tkBtn') and btn(pg).strip().lower() == 'задачи', btn(pg))
    pg.click('#tkBtn'); time.sleep(.3)
    check('a click opens the list in #wPop', view(pg) == 'task:list', view(pg))
    check('empty: one quiet invitation row', q(pg, '.tk-empty') and not rows(pg))
    check('a pointer on the add sign', q(pg, '[data-tk=new]', "getComputedStyle(x).cursor !== 'auto' && getComputedStyle(x).cursor !== 'default'"))
    click(pg, '[data-tk=new]')
    check('slide 1: number and title, the number focused, «1 · 4»', focused(pg) == 'num' and q(pg, '[data-f=title]') and step(pg) == '1 · 4', (focused(pg), step(pg)))
    check('a text cursor in the fields', q(pg, '[data-f=num]', "getComputedStyle(x).cursor === 'text' || getComputedStyle(x).cursor.includes('url')"))
    typ(pg, 'DEMO-101'); key(pg, 'Enter')
    check('Enter in the number goes to the title', focused(pg) == 'title' and step(pg) == '1 · 4')
    typ(pg, 'Сетка — контекстное меню')
    cards0, cur0 = ev(pg, 'pocket.cards.length'), ev(pg, 'cur && cur.path')
    for k in ('Alt+w', 'Alt+a', 'Meta+e', 'Meta+s', 'Backspace'): key(pg, k)
    check('editor keys in a task field do nothing to the editor', ev(pg, 'pocket.cards.length') == cards0 and ev(pg, 'cur && cur.path') == cur0 and view(pg) == 'task:slides')
    pg.fill('#wPop [data-f=title]', 'Сетка — контекстное меню'); pg.focus('#wPop [data-f=title]'); key(pg, 'Enter')
    check('Enter in the title: slide 2, the body', focused(pg) == 'body' and step(pg) == '2 · 4', (focused(pg), step(pg)))
    typ(pg, 'строка1'); key(pg, 'Enter'); typ(pg, 'строка2 http://example.test/x')
    check('Enter in the body is a new line', q(pg, '[data-f=body]', 'x.value') == 'строка1\nстрока2 http://example.test/x' and step(pg) == '2 · 4')
    key(pg, 'Meta+Enter', .4)
    check('Cmd+Enter: slide 3, expected', focused(pg) == 'want' and step(pg) == '3 · 4')
    click(pg, '[data-tk=back]')
    check('back: the body again, with its text', step(pg) == '2 · 4' and q(pg, '[data-f=body]', 'x.value').startswith('строка1\n'))
    click(pg, '[data-tk=next]')
    check('the arrow: slide 3', step(pg) == '3 · 4' and focused(pg) == 'want')
    typ(pg, 'меню открывается'); key(pg, 'Meta+Enter', .4)
    check('slide 4, actual', step(pg) == '4 · 4' and focused(pg) == 'got')
    typ(pg, 'ничего не происходит'); key(pg, 'Meta+Enter', .4)
    check('the last «next» saves: the list, one row with number and title', view(pg) == 'task:list' and rows(pg) == [['DEMO-101', 'Сетка — контекстное меню']], rows(pg))
    ok, why = placed(pg, '.tk-row .t'); check('tasks: bigger, near the centre, inside the screen at 1440×900 and 760×600, row font ≥ 13px', ok, why)
    check('the count on the button', btn(pg).endswith('· 1'), btn(pg))
    click(pg, '[data-tk=new]'); typ(pg, 'DEMO-102'); key(pg, 'Enter'); key(pg, 'Enter')
    for _ in range(3): key(pg, 'Meta+Enter', .35)
    check('a task with only a number; empty slides pass; newest on top', rows(pg) and rows(pg)[0] == ['DEMO-102', ''] and len(rows(pg)) == 2, rows(pg))
    click(pg, '[data-tk=new]'); key(pg, 'Meta+Enter', .35)
    check('neither number nor title: no next, a note', step(pg) == '1 · 4' and q(pg, '.msg', "x.textContent.length > 0"))
    pg.focus('#wPop [data-f=title]'); typ(pg, 'черновик'); key(pg, 'Escape', .3)
    check('Esc closes the slides, the list stays', view(pg) == 'task:list')
    click(pg, '[data-tk=new]')
    check('the draft is kept', q(pg, '[data-f=title]', 'x.value') == 'черновик')
    for _ in range(4): key(pg, 'Meta+Enter', .35)
    check('a task with only a title', len(rows(pg)) == 3 and rows(pg)[0][1] == 'черновик', rows(pg))
    close(pg)
    vis = pg.evaluate("document.body.innerText")
    check('closed: no number or title anywhere on screen, only the count', view(pg) == 'closed' and 'DEMO-101' not in vis and 'Сетка' not in vis and btn(pg).endswith('· 3'), (view(pg), btn(pg), pg.evaluate("[...document.querySelectorAll('body *')].filter(e => e.children.length === 0 && (e.innerText || '').includes('Сетка')).map(e => (e.id || e.className || e.tagName) + ' < ' + (e.parentElement.id || e.parentElement.className)).slice(0, 4)")))
    open_list(pg); pg.click('#wPop .tk-row:nth-child(n) >> text=DEMO-101'); time.sleep(.3)
    check('a row opens the card: number, title, body', view(pg) == 'task:card' and q(pg, '.tk-num', 'x.textContent') == 'DEMO-101' and q(pg, '.tk-title', 'x.textContent') == 'Сетка — контекстное меню'
          and q(pg, '.tk-body', 'x.innerText') == 'строка1\nстрока2 http://example.test/x')
    check('a link is plain selectable text', not q(pg, '.tk-body a') and q(pg, '.tk-body', "getComputedStyle(x).userSelect !== 'none'"))
    check('the body scrollbar is thin and dark (dark color-scheme)', q(pg, '.tk-body', "x.offsetWidth - x.clientWidth <= 8 && getComputedStyle(x).colorScheme.includes('dark')"))
    tops = pg.evaluate("['.tk-want', '.tk-got'].map(s => { const e = document.querySelector('#wPop ' + s); return e ? Math.round(e.getBoundingClientRect().top) : null; })")
    check('expected and actual in one row at 1440', None not in tops and tops[0] == tops[1], tops)
    click(pg, '[data-tk=list]')
    check('back to the list', view(pg) == 'task:list')
    pg.click('#wPop .tk-row >> text=DEMO-102'); time.sleep(.3)
    check('both results empty: no row of them', view(pg) == 'task:card' and not q(pg, '.tk-res'))
    click(pg, '[data-tk=edit]')
    check('edit: the slides, filled', view(pg) == 'task:slides' and q(pg, '[data-f=num]', 'x.value') == 'DEMO-102')
    key(pg, 'Enter'); key(pg, 'Enter'); key(pg, 'Meta+Enter', .35); typ(pg, 'только ожидаемый'); key(pg, 'Meta+Enter', .35); key(pg, 'Meta+Enter', .35)
    check('after the edit: its card, expected shown, actual hidden, no new task', view(pg) == 'task:card' and q(pg, '.tk-want') and not q(pg, '.tk-got') and btn(pg).endswith('· 3'), (view(pg), btn(pg), pg.evaluate("[...document.querySelectorAll('body *')].filter(e => e.children.length === 0 && (e.innerText || '').includes('Сетка')).map(e => (e.id || e.className || e.tagName) + ' < ' + (e.parentElement.id || e.parentElement.className)).slice(0, 4)")))
    click(pg, '[data-tk=list]')
    n = len(rows(pg)); pg.hover('#wPop .tk-row:first-of-type'); pg.click('#wPop .tk-row:first-of-type [data-tk-del]'); time.sleep(.3)
    check('× in the list removes the row, no card opens, the count at once', view(pg) == 'task:list' and len(rows(pg)) == n - 1 and 'черновик' not in str(rows(pg)) and btn(pg).endswith('· 2'), (view(pg), rows(pg), btn(pg)))
    pg.click('#wPop .tk-row >> text=DEMO-102'); time.sleep(.3); click(pg, '[data-tk=del]')
    check('delete in the card: back in the list, one left', view(pg) == 'task:list' and rows(pg) == [['DEMO-101', 'Сетка — контекстное меню']] and btn(pg).endswith('· 1'), rows(pg))
    close(pg); pg.reload(); ready(pg)
    nopal(pg)
    check('a reload keeps the tasks', waits(pg, "$('tkBtn').textContent.endsWith('· 1')", 'count') and (open_list(pg) or rows(pg) == [['DEMO-101', 'Сетка — контекстное меню']]), rows(pg))
    # another project
    old = ev(pg, 'myDir'); pg.evaluate("p => chroot(p)", B)
    check('another project: its own count (none), the window not showing A', waits(pg, f"myDir !== {old!r} && $('tkBtn').textContent.trim() === 'задачи'", 'chroot B') and 'DEMO-101' not in str(rows(pg)), (btn(pg), rows(pg), ev(pg, 'myDir')[-12:], ev(pg, 'tk.key')[-14:], pg.inner_text('#pal')[:200]))
    nopal(pg); open_list(pg); click(pg, '[data-tk=new]'); typ(pg, 'B-1'); key(pg, 'Enter'); key(pg, 'Enter')
    for _ in range(3): key(pg, 'Meta+Enter', .35)
    check('a task in B', rows(pg) == [['B-1', '']] and btn(pg).endswith('· 1'))
    click(pg, '[data-tk=new]'); pg.focus('#wPop [data-f=title]'); typ(pg, 'черновик B'); key(pg, 'Escape', .3)
    oldB = ev(pg, 'myDir'); pg.evaluate("p => chroot(p)", A); waits(pg, f"myDir !== {oldB!r}", 'chroot A'); time.sleep(.5); nopal(pg)
    open_list(pg)
    check('back in A: only its task', rows(pg) == [['DEMO-101', 'Сетка — контекстное меню']] and btn(pg).endswith('· 1'), rows(pg))
    click(pg, '[data-tk=new]')
    check('the draft of B did not come along', q(pg, '[data-f=title]', 'x.value') == '' and q(pg, '[data-f=num]', 'x.value') == '')
    close(pg)
    TD = os.path.join(TMP, '.beacon', 'tasks')
    def stored(): return {f: open(os.path.join(TD, f), encoding='utf-8').read() for f in os.listdir(TD)} if os.path.isdir(TD) else {}
    check('kept by the server: two files under HOME/.beacon/tasks, none in localStorage', len(stored()) == 2 and pg.evaluate("Object.keys(localStorage).filter(k => k.startsWith('beacon-tasks:')).length") == 0, (list(stored()), pg.evaluate("Object.keys(localStorage)")))
    check('nothing written into the projects', sorted(os.listdir(A)) == ['app.ts'] and sorted(os.listdir(B)) == ['b.ts'], (os.listdir(A), os.listdir(B)))
    # meetings as before
    pg.click('#meetBtn'); time.sleep(.3)
    check('meetings open as before', view(pg).startswith('meet') and pg.is_visible('#wPop input'))
    pg.fill('#wPop input', '23:58 демо встреча'); key(pg, 'Enter', .3)
    ok, why = placed(pg, '.row .t'); check('meetings: bigger, near the centre, inside the screen at 1440×900 and 760×600, row font ≥ 12px', ok, why)
    pg.click('#wPop .row button[data-i]'); time.sleep(.3)
    pg.fill('#wPop input', '23:58 демо встреча'); key(pg, 'Enter', .3)
    check('a meeting is added and removed', 'демо встреча' in pg.inner_text('#wPop') and (pg.click('#wPop .row button[data-i]') or True) and (time.sleep(.3) or 'демо встреча' not in pg.inner_text('#wPop')))
    close(pg)
    shots = os.environ.get('F17_SHOTS')
    if shots:
        LONG = '\n'.join(['Шаги:', '1. Открыть сетку заказов', '2. Выделить три строки', '3. Правый клик по выделению', 'Окружение: стенд demo, браузер свежий',
                          'Логи: https://example.test/logs/demo-101', 'Повторяется всегда', 'Заметка: на одной строке меню есть', 'Проверено на двух темах', 'Конец описания'])
        T = [dict(id='d1', num='DEMO-101', title='Сетка — контекстное меню', body=LONG, want='Появляется меню с пунктами «копировать», «экспорт», «скрыть столбец».', got='Меню не появляется, срабатывает выделение текста страницы.', t=4),
             dict(id='d2', num='DEMO-104', title='Фильтр по дате сбрасывается', body='', want='', got='', t=3), dict(id='d3', num='DEMO-117', title='Экспорт в CSV теряет кодировку', body='', want='', got='', t=2),
             dict(id='d4', num='DEMO-120', title='Подсказка перекрывает кнопку', body='', want='', got='', t=1)]
        pg.evaluate("t => { tk.list = t; tkSave(); }", T)
        fi = pg.evaluate("FONTS.findIndex(f => JSON.stringify(f).includes('Martian'))")
        ev(pg, f"(setTheme(THEMES.findIndex(t => t[0] === 'лёд')), setFont({fi}))"); time.sleep(.8)
        open_list(pg); time.sleep(.6); pg.screenshot(path=os.path.join(shots, 'f17-a.png'))
        click(pg, '[data-tk=new]'); typ(pg, 'DEMO-130'); key(pg, 'Enter'); typ(pg, 'Окно встреч мигает'); key(pg, 'Enter')
        pg.fill('#wPop [data-f=body]', '\n'.join(LONG.split('\n')[:6])); pg.dispatch_event('#wPop [data-f=body]', 'input'); time.sleep(.6); pg.screenshot(path=os.path.join(shots, 'f17-b.png'))
        key(pg, 'Escape', .3); pg.click('#wPop .tk-row >> text=DEMO-101'); time.sleep(.6); pg.screenshot(path=os.path.join(shots, 'f17-c.png'))
        ev(pg, "setTheme(0)"); time.sleep(.8); pg.screenshot(path=os.path.join(shots, 'f17-d.png'))
    check('a clean console', not pg.errs, pg.errs)
    # D121: the server again on another port, a clean browser context
    port1 = re.search(r':(\d+)/', srv.url).group(1); stop(srv); time.sleep(.3)
    srv = start(binary, A, cwd=REPO, home=TMP); p2 = page(br, srv.url); ready(p2); nopal(p2)
    check('restart on another port: the port is new', re.search(r':(\d+)/', srv.url).group(1) != port1, srv.url)
    check('restart + clean context: A keeps its task', waits(p2, "$('tkBtn').textContent.endsWith('· 1')", 'count after restart') and (open_list(p2) or rows(p2) == [['DEMO-101', 'Сетка — контекстное меню']]), (btn(p2), rows(p2)))
    old = ev(p2, 'myDir'); p2.evaluate("p => chroot(p)", B); waits(p2, f"myDir !== {old!r} && tk.loaded", 'chroot B'); nopal(p2); open_list(p2)
    check('restart: B has only its own', rows(p2) == [['B-1', '']] and btn(p2).endswith('· 1'), rows(p2))
    # the list from before (localStorage) joins the server's, ids not repeated, the key removed
    bid = ev(p2, "tk.list[0] ? tk.list[0].id : ''"); close(p2)
    p2.evaluate("i => localStorage.setItem(tkKeyName(), JSON.stringify([{id: i, num: 'B-1', title: '', body: '', want: '', got: '', t: 1}, {id: 'm1', num: 'OLD-1', title: 'из старого', body: '', want: '', got: '', t: 2}]))", bid)
    p2.evaluate("p => chroot(p)", A); waits(p2, "tk.loaded && $('tkBtn').textContent.endsWith('· 1')", 'chroot A'); nopal(p2)
    p2.evaluate("p => chroot(p)", B); waits(p2, "tk.loaded && $('tkBtn').textContent.endsWith('· 2')", 'chroot B again'); nopal(p2)
    fileB = lambda: [v for v in stored().values() if 'B-1' in v]
    check('merge: B-1 once, OLD-1 added, on the server', waits(p2, "!tk.saving && !tk.dirty", 'saved') and len(fileB()) == 1 and fileB()[0].count('B-1') == 1 and 'OLD-1' in fileB()[0], fileB())
    check('merge: the old key removed', p2.evaluate("Object.keys(localStorage).filter(k => k.startsWith('beacon-tasks:')).length") == 0, p2.evaluate("Object.keys(localStorage)"))
    C = project({'c.ts': 'const c = 3;\n'}); old = ev(p2, 'myDir'); p2.evaluate("p => chroot(p)", C); waits(p2, f"myDir !== {old!r} && tk.loaded", 'chroot C'); nopal(p2)
    p2.evaluate("localStorage.setItem(tkKeyName(), JSON.stringify([{id: 'c1', num: 'C-1', title: 'только локально', body: '', want: '', got: '', t: 5}])); tkRoot(true)")
    check('move: an empty project takes the old list, the key removed', waits(p2, "$('tkBtn').textContent.endsWith('· 1') && !Object.keys(localStorage).some(k => k.startsWith('beacon-tasks:'))", 'moved') and any('C-1' in v for v in stored().values()), (btn(p2), list(stored())))
    # a failed save: the list stays, «не сохранено», saved after the connection is back
    p2.evaluate("window.__rc = call; window.call = (op, a) => op === 'taskssave' ? Promise.reject(new Error('write failed')) : __rc(op, a); 0")
    open_list(p2); click(p2, '[data-tk=new]'); typ(p2, 'C-2'); key(p2, 'Enter'); key(p2, 'Enter')
    for _ in range(3): key(p2, 'Meta+Enter', .35)
    check('save failed: the task on screen, «не сохранено» shown', ['C-2', ''] in rows(p2) and btn(p2).endswith('· 2') and p2.is_visible('#wPop .tk-unsaved') and not any('C-2' in v for v in stored().values()), (rows(p2), btn(p2)))
    p2.evaluate("window.call = __rc; 0"); cut_socket(p2); restore_socket(p2)
    check('connection back: saved, the line gone', waits(p2, "!tk.err && !tk.dirty && !tk.saving", 'resaved') and any('C-2' in v for v in stored().values()) and not p2.is_visible('#wPop .tk-unsaved'), list(stored()))
    check('a clean console after restart', not p2.errs, p2.errs)
done('f17')
