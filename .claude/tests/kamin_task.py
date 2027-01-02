# The gauge «задачи» of «камин» and its window (js/kamin/gauge.js kmGaTask, js/kamin/task.js, css/kamin/task.css: a look for the tasks, scene/tasks.js tkLooks): the place, a petal for each task, no folder, not loaded, privacy;
# the list, the card, the four steps, the change of a task, the error, the draft, «не сохранено», «загрузка», a long list, how it closes, rest; an old theme and «камин» without the gauges: the former window.
# The tasks are made up, kept by the test's own server in a temporary HOME; nothing goes to the network.
#   python3 .claude/tests/kamin_task.py
from beacon_test import *
L, D = 'светлая камин', 'тёмная камин'
ON = lambda n: f"setTheme(THEMES.findIndex(t => t[0] === '{n}'))"
INIT = """;(() => { localStorage.setItem('beacon-sidepin', '0'); localStorage.setItem('beacon-coins', '[]');
  window.__raf = 0; const f = window.requestAnimationFrame; window.requestAnimationFrame = g => { __raf++; return f.call(window, g); };
  window.__shown = []; addEventListener('animationstart', e => { if (e.target.closest && e.target.closest('#wPop')) __shown.push(e.animationName); }, true);
  window.__log = []; for (const k of ['log', 'info', 'warn', 'error']) { const c = console[k]; console[k] = (...a) => { __log.push(a.join(' ')); c.apply(console, a); }; } })()"""
SET = "n => { tk.list = Array.from({ length: n }, (_, i) => ({ id: 'd' + i, num: 'DEMO-' + (i + 1), title: 'Выдуманное дело ' + (i + 1), body: i ? '' : 'первая строка\\n<b>вторая</b>', want: i ? '' : 'так', got: '', t: 1.7e12 + i * 1e6 })); tkSave(); }"
G_ = "document.querySelector('#kmGa [data-k=task]')"
FACE = f"(g => g && [[...g.querySelectorAll('text')].map(t => t.textContent), g.querySelectorAll('.pet').length, g.querySelectorAll('.pen').length])({G_})"
BOX = "(r => [r.x, r.right, r.y, r.bottom])(wp.getBoundingClientRect())"
near = lambda a, b, d=1: len(a) == len(b) and all(abs(x - y) <= d for x, y in zip(a, b))
TX = lambda pg, s: ev(pg, f"[...wp.querySelectorAll('{s}')].map(e => e.textContent.trim())")
CSS = lambda pg, s, *p: ev(pg, f"(c => [{','.join(f'c.{x}' for x in p)}])(getComputedStyle({'wp' if s == ':scope' else f'wp.querySelector({s!r})'}))")
PUT = """l => { cur.dg = { text: ta.value, mtime: 0, ts: l.map(([line, sev]) => ({ line, col: 17, endLine: line, endCol: 25, sev, code: '2304', msg: `Cannot find name 'value${line}'.` })), lint: [], edit: -1, at: 0, by: null }; dgIndex(cur.dg); draw(); }"""
ROW = """(() => { const e = $('kmErr'), on = e.getClientRects().length > 0, P = ['fontFamily', 'fontSize', 'fontWeight', 'letterSpacing', 'textTransform'], of = q => P.map(p => getComputedStyle(q)[p]), w = [...e.querySelectorAll('button span')].find(x => x.getClientRects().length);
  const txt = q => { const r = document.createRange(); r.selectNodeContents(q); return r.getBoundingClientRect(); }, parts = [...e.children].map(x => x.getBoundingClientRect()).filter(r => r.width), b = tkBtn.getBoundingClientRect();
  return { tk: of(tkBtn), er: on ? of(w) : null, line: [txt(tkBtn).bottom, on ? txt(w).bottom : 0], x: b.x, gap: b.x - Math.max(0, ...parts.map(r => r.right)), step: parts.length > 1 ? parts[1].x - parts[0].right : 21 }; })()"""
VIEW = "wp.hidden ? 'closed' : wp.dataset.m + ':' + wp.dataset.v"; FOC = "document.activeElement.dataset.f || ''"
STEPS = "[...wp.querySelectorAll('.kts i')].map(i => i.className).join()"; SAVED = '!tk.saving && !tk.dirty'
def gauge(pg, k='task'): r = ev(pg, f"(r => [r.x + r.width / 2, r.y + r.height / 2])(document.querySelector('#kmGa [data-k={k}]').getBoundingClientRect())"); pg.mouse.click(*r); time.sleep(.1); ev(pg, "Promise.all(wp.getAnimations().map(a => a.finished)).then(() => 1)")
def click(pg, s): pg.click('#wPop ' + s); time.sleep(.1)

with browser() as br:
    srv = start(build(), project({'a.ts': ''.join(f'const name{i:03d} = value{i:03d};\n' for i in range(1, 200))}), home=tempfile.mkdtemp(prefix='home-', dir=TMP))
    ctx = page(br, srv.url, INIT).context; ctx.route(lambda u: not u.startswith(origin(srv.url)), lambda r: r.abort()); pg = ctx.pages[0]; pg.reload(); ready(pg); pg.set_default_timeout(4000)
    if not ev(pg, "$('pal').hidden"): key(pg, 'Escape')
    ev(pg, 'tm.on && termToggle(false)'); open_file(pg, 'a.ts'); ev(pg, 'setTheme(0)'); waits(pg, 'tk.loaded', 'the list'); pg.evaluate(SET, 3)
    look = line = None
    for n in (L, D):
        dark = n == D; ev(pg, 'wClose()'); ev(pg, 'setTheme(0)'); pg.evaluate(SET, 3); ev(pg, ON(n)); time.sleep(1)
        r = ev(pg, f"(g => g && (r => [r.x + r.width / 2, r.y + r.height / 2, r.width - 1])(g.getBoundingClientRect()))({G_})")
        if not check(f'«{n}»: the fourth gauge, in its place', bool(r) and near(r, [1202, 676.8, 66], .6), r): break
        check('the list was there before the theme: its number at once', ev(pg, FACE) == [['3', 'задачи'], 3, 7], ev(pg, FACE)); check('the button of the row is gone', ev(pg, 'tkBtn.getClientRects().length') == 0)
        for k, word, p in ((0, 'задач', 0), (1, 'задача', 1), (10, 'задач', 10), (13, 'задач', 10), (3, 'задачи', 3)):
            pg.evaluate(SET, k); check(f'{k}: the number, the word, the petals', ev(pg, FACE) == [[str(k), word], p, 10 - p], ev(pg, FACE))
        a = ev(pg, f"[...{G_}.querySelectorAll('.pet')].map(p => {{ const a = p.getPointAtLength(0), b = p.getPointAtLength(p.getTotalLength() / 2); return [Math.atan2(b.x, -b.y) * 180 / Math.PI, Math.hypot(a.x, a.y), Math.hypot(b.x, b.y)]; }}).flat()"); check('the petals from −108° by 24°, .47…0.81 of the radius', near(a, [x for j in range(3) for x in (-108 + 24 * j, 33 * .47, 33 * .81)], .6), a)
        c = ev(pg, f"[...{G_}.querySelectorAll('text, .pet')].map(t => getComputedStyle(t)).flatMap(c => [c.fill, c.fontSize, c.fontWeight, c.strokeWidth, c.strokeOpacity])"); check('the colours and the letters', c[0:5:4] and c[15:18] == (['rgb(228, 230, 232)', '13px', '300'] if dark else ['rgb(29, 32, 34)', '13px', '300']) and c[20:23] == (['rgb(141, 146, 151)', '8px', '400'] if dark else ['rgb(116, 121, 125)', '8px', '400']) and [c[0], c[3], c[4]] == (['rgb(255, 122, 26)', '0.7px', '0.2'] if dark else ['rgb(255, 90, 0)', '0.7px', '0.95']), c)
        ev(pg, f"(window.__n = 0, window.__ob = new MutationObserver(l => __n += l.length), __ob.observe({G_}, {{ childList: true, subtree: true, attributes: true }}), tk.list[0].title = 'Выдуманное иначе', tkSave())"); check('a task is changed, the number is not: nothing is written', ev(pg, 'new Promise(r => setTimeout(() => r(__n), 60))') == 0, ev(pg, '__n')); ev(pg, '__ob.disconnect()')
        SECRET = "/DEMO|Выдуман/"; ATTR = f"[...document.querySelectorAll('*')].flatMap(e => [...e.attributes].map(a => a.value)).concat(document.title, __log).filter(s => {SECRET}.test(s))"
        check('no number and no title on the gauge, in an attribute, in the console', not ev(pg, f"{SECRET}.test($('kmGa').outerHTML)") and ev(pg, ATTR) == [] and ev(pg, f"[{G_}.getAttribute('aria-label'), {G_}.title, {G_}.querySelectorAll('title').length]") == ['задачи', '', 0], ev(pg, ATTR))
        check('nor anywhere on the page while the window is closed', not ev(pg, f"{SECRET}.test(document.body.innerText)"))
        ev(pg, "(window.__key = tk.key, tk.key = '', tkCount())"); r = ev(pg, "[...document.querySelectorAll('#kmGa button')].map(b => b.getClientRects().length)"); ev(pg, '(tk.key = __key, tkCount())'); check('no folder: no gauge, the three stay; the folder is back with as many tasks: it is there', r == [1, 1, 1, 0] and ev(pg, f"{G_}.getClientRects().length") == 1, r)

        # the list
        ev(pg, '__shown.length = 0'); gauge(pg); r = ev(pg, BOX); check('a click: the list, 858…1148, its middle at the middle of the gauge', ev(pg, VIEW) == 'task:list' and near([r[0], r[1], (r[2] + r[3]) / 2], [858, 1148, 676.8]), [ev(pg, VIEW), r])
        card = CSS(pg, ':scope', 'width', 'borderRadius', 'paddingTop', 'paddingLeft', 'paddingBottom', 'zIndex', 'clipPath', 'fontSize', 'color'); check('the card of the gauges', card == ['290px', '23px', '19px', '23px', '20px', '26', 'none', '13px', 'rgb(228, 230, 232)' if dark else 'rgb(29, 32, 34)'] and ev(pg, "getComputedStyle(wp, '::after').display") == 'none', card)
        check('the newest first, rows of 28 px', TX(pg, '.ktr > b') == ['DEMO-3', 'DEMO-2', 'DEMO-1'] and ev(pg, "[...wp.querySelectorAll('.ktr')].every(e => e.offsetHeight >= 28 && e.offsetHeight <= 30)"), ev(pg, "[...wp.querySelectorAll('.ktr')].map(e => e.offsetHeight)")); check('«новая задача»', TX(pg, '[data-tk=new]') == ['новая задача']); check('the names of the crosses say no number', ev(pg, ATTR) == [])
        click(pg, '[data-tk-del=d1]'); check('the cross: gone at once, the gauge too, the card does not open', TX(pg, '.ktr > b') == ['DEMO-3', 'DEMO-1'] and ev(pg, FACE)[0] == ['2', 'задачи'] and ev(pg, VIEW) == 'task:list')
        # the card, the change
        click(pg, '[data-tk-open=d0]'); t = ev(pg, 'wp.innerText'); check('the card: the number, the title, the blocks that are, the text as typed', ev(pg, VIEW) == 'task:card' and TX(pg, '.ktp > span') == ['что сделать', 'как должно быть'] and 'первая строка\n<b>вторая</b>' in t and 'DEMO-1' in t, t); check('the day of the task is kept, small', re.match(r'\d+ \S+$', TX(pg, '.kth time')[0]) and CSS(pg, '.kth time', 'fontSize') == ['11.5px']); check('the title 16/22', CSS(pg, '.ktt', 'fontSize', 'lineHeight', 'fontWeight') == ['16px', '22px', '400'])
        click(pg, '[data-tk=edit]'); check('«править»: the four steps, filled', TX(pg, '.kth b') == ['правка задачи'] and ev(pg, "wp.querySelector('[data-f=title]').value") == 'Выдуманное иначе'); pg.fill('#wPop [data-f=title]', 'Выдуманное заново')
        for _ in range(4): click(pg, '[data-tk=next]')
        check('saved: its card, the same number of tasks', ev(pg, VIEW) == 'task:card' and TX(pg, '.ktt') == ['Выдуманное заново'] and ev(pg, 'tk.list.length') == 2, TX(pg, '.ktt')); click(pg, '[data-tk=list]')
        # the four steps
        click(pg, '[data-tk=new]'); check('step 1: the caret in the number, the first of four dashes', ev(pg, FOC) == 'num' and ev(pg, STEPS) == 'y,,,' and TX(pg, '.kth b') == ['новая задача'], [ev(pg, FOC), ev(pg, STEPS)]); f = CSS(pg, '[data-f=num]', 'width', 'height', 'borderRadius', 'fontSize', 'outlineStyle'); check('a field of 244×33', f == ['244px', '33px', '10px', '13px', 'none'], f); h = ev(pg, 'wp.offsetHeight')
        click(pg, '[data-tk=next]'); check('nothing typed: the word in red, 19 px higher', TX(pg, '.msg') == ['нужен номер или заголовок'] and ev(pg, 'wp.offsetHeight') - h == 19 and CSS(pg, '.msg', 'fontSize', 'color') == ['11.5px', 'rgb(255, 114, 136)' if dark else 'rgb(184, 15, 46)'], [TX(pg, '.msg'), ev(pg, 'wp.offsetHeight') - h])
        pg.keyboard.type('DEMO-77'); check('typing: the word is gone', TX(pg, '.msg') == [''] and ev(pg, 'wp.offsetHeight') == h and ev(pg, 'tk.msg') == ''); key(pg, 'Enter'); check('Enter: to the title', ev(pg, FOC) == 'title'); pg.keyboard.type('Выдуманное новое'); key(pg, 'Enter')
        b = CSS(pg, 'textarea', 'width', 'height'); check('step 2: the large field of 244×90, the caret in it', b == ['244px', '90px'] and ev(pg, FOC) == 'body' and ev(pg, STEPS) == 'd,y,,' and TX(pg, '.ktf > span') == ['что сделать, как повторить'], [b, ev(pg, STEPS)]); pg.keyboard.type('шаг'); key(pg, 'Meta+Enter'); check('step 3', ev(pg, FOC) == 'want' and TX(pg, '.ktf > span') == ['как должно быть']); pg.keyboard.type('черновик')
        # the draft
        pg.mouse.click(600, 500); check('a click in the code: closed', ev(pg, VIEW) == 'closed'); gauge(pg); check('the gauge again: the list, «продолжить черновик»', ev(pg, VIEW) == 'task:list' and TX(pg, '[data-tk=new]') == ['продолжить черновик'], TX(pg, '[data-tk=new]')); click(pg, '[data-tk=new]'); check('the same step, all that was typed', ev(pg, FOC) == 'want' and ev(pg, "wp.querySelector('textarea').value") == 'черновик')
        key(pg, 'Escape'); check('Esc: to the list, the draft stays', ev(pg, VIEW) == 'task:list' and TX(pg, '[data-tk=new]') == ['продолжить черновик']); key(pg, 'Escape'); check('Esc in the list: closed, the caret in the code', ev(pg, VIEW) == 'closed' and ev(pg, 'document.activeElement === ta')); gauge(pg); click(pg, '[data-tk=new]')
        click(pg, '[data-tk=back]'); check('«назад»: the step before', ev(pg, FOC) == 'body' and ev(pg, STEPS) == 'd,y,,'); key(pg, 'Meta+Enter'); key(pg, 'Meta+Enter'); check('step 4: «сохранить»', ev(pg, FOC) == 'got' and TX(pg, '[data-tk=next]')[0].startswith('сохранить'), TX(pg, '[data-tk=next]')); key(pg, 'Meta+Enter')
        check('saved: the list, the new one is first, the gauge has one more', ev(pg, VIEW) == 'task:list' and TX(pg, '.ktr > b') == ['DEMO-77', 'DEMO-3', 'DEMO-1'] and ev(pg, FACE)[0] == ['3', 'задачи'], TX(pg, '.ktr > b')); check('and on the server', waits(pg, SAVED, 'saved') and pg.evaluate("async () => (await call('tasks')).items.some(t => t.num === 'DEMO-77' && t.body === 'шаг' && t.want === 'черновик')"))
        check('one showing at each opening, none from screen to screen', ev(pg, '__shown') == ['kpTask'] * 3, ev(pg, '__shown')); a = CSS(pg, ':scope', 'animationDuration', 'animationTimingFunction'); check('.32 s', a == ['0.32s', 'cubic-bezier(0.2, 0.9, 0.25, 1)'], a)
        # not saved, loading
        check('saved: no word about it', ev(pg, "wp.querySelector('.tk-unsaved').getClientRects().length") == 0); ev(pg, "(window.__rc = call, window.call = (op, a) => op === 'taskssave' ? Promise.reject(new Error('x')) : __rc(op, a), 0)"); pg.focus('#wPop .ktr:first-child'); key(pg, 'Delete'); ok = waits(pg, 'tk.err', 'the failure'); r = ev(pg, "(e => [e.textContent, e.getClientRects().length, getComputedStyle(e).color])(wp.querySelector('.tk-unsaved'))")
        check('Delete on a row; not taken by the server: «не сохранено» in red', ok and TX(pg, '.ktr > b') == ['DEMO-3', 'DEMO-1'] and r == ['не сохранено', 1, 'rgb(255, 114, 136)' if dark else 'rgb(184, 15, 46)'], r); ev(pg, '(window.call = __rc, tkFlush())'); check('taken: the word is gone', waits(pg, f"{SAVED} && !tk.err && !wp.querySelector('.tk-unsaved').getClientRects().length", 'saved'))
        ev(pg, "(wClose(), window.__go = null, window.call = (op, a) => op === 'tasks' ? new Promise(r => __go = () => r(__rc(op, a))) : __rc(op, a), tk.list = [], tk.loaded = false, tkCount())"); check('not loaded: no number, the word, ten marks', ev(pg, FACE) == [['задачи'], 0, 10], ev(pg, FACE)); gauge(pg); check('its window: «загрузка», the list is asked for', TX(pg, '.kw0') == ['загрузка'] and ev(pg, '!!__go'), TX(pg, '.kw0')); ev(pg, '(window.call = __rc, __go())'); check('the answer: the list and the number', waits(pg, "wp.querySelectorAll('.ktr').length === 2", 'the list') and ev(pg, FACE)[0] == ['2', 'задачи'])
        pg.evaluate(SET, 0); ev(pg, 'tkPaint()'); check('nothing: «задач нет», 104 px', TX(pg, '.kw0') == ['задач нет'] and ev(pg, 'wp.offsetHeight') == 104, [TX(pg, '.kw0'), ev(pg, 'wp.offsetHeight')])
        # a long list
        pg.evaluate(SET, 30); ev(pg, 'tkPaint()'); r = ev(pg, BOX); hit = "(s => { const e = wp.querySelector(s), r = e.getBoundingClientRect(), h = document.elementFromPoint(r.x + r.width / 2, r.y + r.height / 2); return e.contains(h); })"; check('30: inside the window, «новая задача» and a cross are in sight', r[2] >= 61 and r[3] <= 839 and ev(pg, hit + "('[data-tk=new]')") and ev(pg, hit + "('[data-tk-del=d29]')"), r)
        pg.mouse.move(1000, 400); pg.mouse.wheel(0, 3000); time.sleep(.4); check('the wheel: the last one', ev(pg, hit + "('[data-tk-open=d0]')") and ev(pg, hit + "('[data-tk=new]')")); check('no scrolling sideways', ev(pg, "(e => e.scrollWidth <= e.clientWidth)(wp.querySelector('.tk-scroll'))"))
        ev(pg, "(tk.list[0].body = 'длинный текст '.repeat(400), tkGo('card', 'd0'))"); r = ev(pg, BOX); check('a long card: inside the window, its buttons in sight', r[2] >= 61 and r[3] <= 839 and ev(pg, hit + "('[data-tk=del]')"), r); pg.evaluate(SET, 3)
        # how it closes
        gauge(pg); gauge(pg); gauge(pg, 'wx'); r = ev(pg, 'wp.dataset.m'); gauge(pg); check('another gauge, and back: one window', r == 'wx' and ev(pg, VIEW) == 'task:list', r); gauge(pg); check('the same gauge again: closed', ev(pg, VIEW) == 'closed')
        for what, a, z in (('the tree of files', 'ocToggle()', 'ocClose(true)'), ('the terminal', 'termToggle(true)', 'termToggle(false)'), ('git', 'gitToggle(true)', 'gitToggle(false)')):
            gauge(pg); up = ev(pg, VIEW) == 'task:list'; ev(pg, a); check(f'{what}: closed', up and waits(pg, 'wp.hidden', what, 4)); ev(pg, z); time.sleep(.5)
        # under the terminal there are no gauges: the button of the row and the former window. LOOK: every computed property of the window and all in it; the same must come without the mark of the gauges
        LOOK = "(() => [wp, ...wp.querySelectorAll('*')].flatMap((e, i) => [null, '::before', '::after'].flatMap(q => { const c = getComputedStyle(e, q); return [...c].filter(p => p[0] !== '-' || p[1] !== '-').map(p => `${i} ${e.className} ${q || ''} ${p}: ${c.getPropertyValue(p)}`); })))()"
        BTN = "(r => [r.width > 0, !!r.width && document.elementFromPoint(r.x + r.width / 2, r.y + r.height / 2) === tkBtn])(tkBtn.getBoundingClientRect())"
        ev(pg, 'termToggle(true)'); waits(pg, 'tm.on', 'the terminal'); time.sleep(.8); r = ev(pg, BTN); check('the terminal: the button of the row is there and takes the mouse, the other ones are not', r == [True, True] and ev(pg, "['coins', 'wxBtn', 'meetBtn'].map(i => $(i).getClientRects().length)") == [0, 0, 0], r)
        # the button beside the count of the errors: one look, one line of the letters, one step; no count: in its place
        for what, l in (('1 error, 5 warnings', [[3, 'error']] + [[i, 'warn'] for i in (5, 6, 90, 95, 99)]), ('25 and 30', [[i, 'error'] for i in range(1, 26)] + [[i, 'warn'] for i in range(60, 90)]), ('1 warning', [[3, 'warn']]), ('none', [])):
            pg.evaluate(PUT, l); pg.evaluate('() => new Promise(r => requestAnimationFrame(() => requestAnimationFrame(r)))'); q = ev(pg, ROW)
            if l: check(f'{what}: the button has the letters of the count, on its line', q['tk'] == q['er'] and abs(q['line'][0] - q['line'][1]) < 1, q); check('  after it, one step away', abs(q['gap'] - q['step']) < .6, [q['gap'], q['step']])
            else: check('no errors: in the place of the count, the same letters', abs(q['x'] - 512.6) < .6 and q['tk'] == look and abs(q['line'][0] - line) < 1, [q, look, line])
            look, line = q['er'] or look, q['line'][1] or line
        if r == [True, True]:
            pg.click('#tkBtn'); time.sleep(.3); check('a click: the former window', ev(pg, VIEW) == 'task:list' and len(TX(pg, '.tk-row')) == 3 and TX(pg, '.ktr') == [], ev(pg, VIEW))
            for what, a in (('the list', '0'), ('the card', "tkGo('card', 'd0')"), ('a step', "(tkGo('list'), tkGo('slides'), tk.step = 1, tkPaint())")):
                ev(pg, a); pg.mouse.move(700, 20); time.sleep(.4); x = ev(pg, LOOK); ev(pg, "document.documentElement.classList.remove('km-ga')"); y = ev(pg, LOOK); ev(pg, "document.documentElement.classList.add('km-ga')"); d = [q for q in zip(x, y) if q[0] != q[1]]; check(f'{what}: to the last property that of «камин» without the gauges', len(x) == len(y) and not d, d[:12])
            ev(pg, "(tk.d = null, tkGo('list'))"); ev(pg, 'termToggle(false)'); time.sleep(.8); check('the terminal is closed with it open: the window of the gauge', ev(pg, VIEW) == 'task:list' and len(TX(pg, '.ktr')) == 3 and TX(pg, '.tk-row') == [], TX(pg, '.tk-row'))
        ev(pg, '(wClose(), tm.on && termToggle(false))'); time.sleep(.5); check('closed: the button is gone, the gauge is there', ev(pg, BTN)[0] is False and ev(pg, f"{G_}.getClientRects().length") == 1)
        gauge(pg); click(pg, '[data-tk=new]'); pg.keyboard.type('DEMO-5'); pg.set_viewport_size({'width': 1440, 'height': 540}); ok = waits(pg, "!document.documentElement.classList.contains('km-ga')", 'a low window', 4); time.sleep(.3); check('a low window: the former window at once, the draft in it, the button in the row', ok and ev(pg, "!!wp.querySelector('.tk-nav') && wp.querySelector('[data-f=num]').value") == 'DEMO-5' and ev(pg, 'tkBtn.getClientRects().length') == 1)
        pg.set_viewport_size({'width': 1440, 'height': 900}); waits(pg, "document.documentElement.classList.contains('km-ga')", 'the gauges', 4); time.sleep(.3); check('and back', ev(pg, "!!wp.querySelector('.ktn') && wp.querySelector('[data-f=num]').value") == 'DEMO-5'); ev(pg, '(tk.d = null, tk.view = "list", tkPaint())'); pg.mouse.move(700, 870)
        for _ in range(4):
            ev(pg, '__raf = 0'); time.sleep(2); r = ev(pg, "[__raf, document.getAnimations().filter(a => a.playState === 'running').length]")
            if r == [0, 0]: break
        check('open, at rest: no frames', r == [0, 0], r)
    ev(pg, 'wClose()'); ev(pg, 'setTheme(0)'); time.sleep(.6); pg.click('#tkBtn'); check('an old theme: the former markup', len(TX(pg, '.tk-row')) == 3 and TX(pg, '.ktr') == []); check('no errors on the page', not pg.errs, pg.errs)
    stop(srv)
done('kamin_task')
