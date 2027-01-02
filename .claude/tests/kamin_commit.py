# The commit window of «камин», the look «диск» (js/kamin/commit.js, disc.js; css/kamin/commit.css, disc.css), in both themes: every state of git — the words, the colour, the ring of the disc, the locks, the sign, the button;
# the rest (nothing moves, no frame, no layout); the page under the window; the focus; a long list and a long journal; narrow windows; another theme with the window open.
#   Only a temporary repository with a bare remote beside it, in a temporary HOME: the scenario looks at both before it starts.
#   python3 .claude/tests/kamin_commit.py       KMCM_SHOTS=<folder>: pictures of the page
from beacon_test import *
L, D = 'светлая камин', 'тёмная камин'; SHOTS = os.environ.get('KMCM_SHOTS'); ON = lambda n: f"setTheme(THEMES.findIndex(t => t[0] === '{n}'))"
d = project({'src/list/a.txt': 'one\ntwo\n', 'src/b.txt': 'one\n', 'c.txt': 'one\n', 'code.ts': ''.join(f'export const value{i} = {i};\n' for i in range(300))}, git=True); bare = bare_remote(d); hooks, far = os.path.join(d, '.git', 'hooks'), os.path.join(bare, 'hooks')
def git(*c): return subprocess.run(['git'] + list(c), cwd=d, capture_output=True, text=True, env=git_env()).stdout.strip()
TOP = os.path.realpath(tempfile.gettempdir()); org = git('remote', 'get-url', 'origin')
if not os.path.realpath(d).startswith((TOP, os.path.realpath(TMP))) or git('rev-parse', '--show-toplevel') != os.path.realpath(d) or org != bare or not os.path.isdir(org): raise SystemExit('not a temporary repository: ' + d)
def hook(name, body='', at=hooks):
    p = os.path.join(at, name); os.makedirs(at, exist_ok=True)
    if body: open(p, 'w').write('#!/bin/sh\n' + body + '\n'); os.chmod(p, 0o755)
    elif os.path.exists(p): os.remove(p)
def put(name, t='more'):
    os.makedirs(os.path.dirname(os.path.join(d, name)), exist_ok=True); open(os.path.join(d, name), 'a').write(t + '\n')
git('push', '-q', '-u', 'origin', 'main'); GO = os.path.join(TMP, 'go')
def held(name, at=hooks, first='', last=''):
    """A hook that runs till it is let go (go), a minute at the most: no state is over before it is looked at."""
    if os.path.exists(GO + name): os.remove(GO + name)
    hook(name, f'{first}\nn=0; while [ ! -e "{GO + name}" ] && [ $n -lt 600 ]; do sleep .1; n=$((n+1)); done\n{last}', at)
def go(name): open(GO + name, 'w').close()
COUNT = "window.__raf = 0; { const f = window.requestAnimationFrame; window.requestAnimationFrame = c => { __raf++; return f.call(window, c); }; } localStorage.setItem('beacon-commit-push', '0'); localStorage.setItem('beacon-sidepin', '0');"
LOOK = """(() => { const k = document.querySelector('#cmGo .kmdk'); if (!k) return { none: cm.phase }; const m = k.querySelector('.kmdk-mark'), c = (e, p) => getComputedStyle(e)[p], hex = s => '#' + s.match(/\\d+/g).slice(0, 3).map(v => (+v).toString(16).padStart(2, '0')).join('');
  return { words: $('cmState').textContent, head: $('cmStep').textContent, btn: $('cmStop').textContent, tone: hex(c($('cmState'), 'color')), head2: hex(c($('cmStep'), 'color')), dot: hex(c(m.querySelector('.kmc'), 'fill')), ring: k.dataset.ring, l: $('kmCmL').dataset.lit, r: $('kmCmR').dataset.lit, sign: m.dataset.sign || '',
    fire: c(k.querySelector('.kmdk-f'), 'display') !== 'none', lit: ['kmCmL', 'kmCmR'].map(i => +c($(i).querySelector('.h'), 'opacity') > .5).join(), whole: +c(k.querySelector('.en'), 'opacity') > .5 }; })()"""
MOVES = "document.getAnimations().filter(a => a.playState === 'running').map(a => [a.animationName || a.transitionProperty || '?', a.effect.getTiming().duration])"
# the state → words, head (None: the same), button, colour, ring, left, right, sign, the dot has the colour of the state
S = {'hook': ('идут проверки', 'хук pre-commit', 'стоп', 'hot', 'run', 'hot', '', '', 0), 'armed': ('запишу, как пройдут', 'хук pre-commit', 'стоп', 'hot', 'run', 'hot', '', '3', 0), 'rdy': ('жду сообщение', None, 'закрыть', 'ok', '', '', '', '5', 0),
     'can': ('можно сохранять', None, 'закрыть', 'ok', '', '', '', '5', 0), 'save': ('запись коммита', 'хук commit-msg', 'стоп', 'hot', 'run', '', 'hot', '', 0), 'wait': ('post-commit ещё работает', None, 'стоп', 'hot', 'run', '', 'hot', '', 0), 'push': ('отправка', None, 'стоп', 'hot', 'run', '', 'hot', '', 0),
     'ok': ('готово', None, 'закрыть', 'ok', 'ok', '', '', '', 1), 'checks': ('проверки упали', None, 'ещё раз', 'err', 'dim', 'err', '', '', 1), 'commit': ('коммит не прошёл', None, 'ещё раз', 'err', 'dim', '', 'err', '', 1), 'pushfail': ('отправка не прошла', None, 'ещё раз', 'err', 'dim', '', 'err', '', 1),
     'stop': ('остановлено', None, 'ещё раз', 'mid', '', '', '', '', 0), 'lost': ('остановлено', None, 'ещё раз', 'mid', '', '', '', '', 0), 'none': ('не выбрано ни одного файла', None, 'закрыть', 'mid', '', '', '', '', 0), 'empty': ('изменений нет', None, 'закрыть', 'mid', '', '', '', '', 0),
     'conflict': ('есть конфликты', None, 'ещё раз', 'err', '', '', '', '', 1), 'start': ('не сохранено', None, 'ещё раз', 'err', '', '', '', '', 1), 'post': ('post-commit упал', None, 'закрыть', 'err', '', '', '', '', 1), 'fresh': ('сохраню файлы и начну заново', 'идут проверки', 'стоп', 'hot', 'run', 'hot', '', '3', 0)}
COL = {L: {'hot': '#ff5a00', 'ok': '#0a98a5', 'err': '#b80f2e', 'mid': '#74797d'}, D: {'hot': '#ff7a1a', 'ok': '#35cfd6', 'err': '#ff7288', 'mid': '#8d9297'}}
BOX = "(s => { const r = document.querySelector(s).getBoundingClientRect(); return [r.x, r.y, r.right, r.bottom].map(v => +v.toFixed(1)); })"
near = lambda a, b, t=1: len(a) == len(b) and all(abs(x - y) <= t for x, y in zip(a, b))
phase = lambda p: f"!cmEl.hidden && cm.phase === '{p}'"; STEP = "$('cmStep').textContent === 'хук %s'"

with browser() as br:
    srv = start(build(), d, cwd=REPO); pg = page(br, srv.url, init=COUNT); ready(pg); open_file(pg, 'code.ts'); ev(pg, 'tm.on && termToggle(false)'); cdp = pg.context.new_cdp_session(pg); cdp.send('Performance.enable')
    met = lambda: {m['name']: m['value'] for m in cdp.send('Performance.getMetrics')['metrics'] if m['name'] in ('LayoutCount', 'RecalcStyleCount')}
    th = L
    def snap(n): SHOTS and pg.screenshot(path=os.path.join(SHOTS, f"{n}-{'light' if th == L else 'dark'}.png"), timeout=40000)
    def state(k, name='', cond='true', t=12):
        """The window comes to the state and looks as the table says."""
        w, head, btn, tone, ring, l, r, sign, dot = S[k]; ok = waits(pg, f"$('cmState').textContent === '{w}' && ({cond})", w, t) and waits(pg, MOVES + ".every(a => a[0] === 'kmdkrun')", w + ': come to rest', 4); g = ev(pg, LOOK); c = COL[th][tone]
        want = {'words': w, 'head': head or w, 'btn': btn, 'tone': c, 'head2': c, 'ring': ring, 'l': l, 'r': r, 'sign': sign, 'fire': ring == 'run', 'lit': f"{'true' if l else 'false'},{'true' if r else 'false'}", 'whole': ring == 'ok'}
        if dot: want['dot'] = c
        elif sign: want['dot'] = '#ffffff'
        bad = {x: (g.get(x), want[x]) for x in want if g.get(x) != want[x]}; name or (pg.mouse.move(1400, 760), time.sleep(.2), snap(k)); return check(f"{name or k}: {w}", ok and not bad, bad)
    def rest(name):
        f0 = ev(pg, "(e => { e.blur(); return e === cmMsg; })(document.activeElement)"); time.sleep(1.2)   # without the caret: its blinking, two styles a second, is the browser's own
        for _ in range(3):                                                    # again only if it was not quiet: the list of files is asked for after the end of git, and a busy machine paints late
            m = met(); f = ev(pg, '__raf'); t = ev(pg, "$('cmRun').textContent"); time.sleep(2); n = met(); g = ev(pg, '__raf') - f
            if not g and n['LayoutCount'] == m['LayoutCount'] and n['RecalcStyleCount'] - m['RecalcStyleCount'] <= base: break
        check(f'  {name}, 2 s: no frame, no motion, no layout, the clock stands', g == 0 and not ev(pg, MOVES) and n['LayoutCount'] == m['LayoutCount'] and n['RecalcStyleCount'] - m['RecalcStyleCount'] <= base and ev(pg, "$('cmRun').textContent") == t, [g, ev(pg, MOVES), m, n, base]); f0 and pg.focus('#cmMsg')
    def message(t):
        pg.focus('#cmMsg'); key(pg, 'Meta+a', .05); pg.keyboard.press('Backspace')
        if t: pg.keyboard.type(t)
    def closed(): pg.focus('#cmMsg'); key(pg, 'Escape'); wait(pg, 'cmEl.hidden', 'closed'); check('  closed: the code has the keyboard, the page is back', ev(pg, "document.activeElement === ta && !hero.dataset.over && getComputedStyle($('ed')).visibility === 'visible' && !kmCv.id")); time.sleep(.7)
    def opened(): key(pg, 'Alt+k'); wait(pg, phase('ready'), 'git to wait', 12)
    def apart(name):
        """No two parts of the window lie on one another, and none is outside the page."""
        time.sleep(.6); waits(pg, '!' + MOVES + '.length', 'the parts to stand', 5); b = ev(pg, "Object.fromEntries([['well', '.cm-out'], ['sheet', '.cm-msg'], ['disc', '#cmGo'], ['words', '#cmState'], ['ticks', '#kmCmOp'], ['stop', '#cmStop'], ['butterfly', '#kmPk'], ['tag', '#tagS']].map(([n, s]) => [n, %s(s)]).filter(([, r]) => r[2] > r[0]))" % BOX); ks = list(b)
        hit = [(x, y) for i, x in enumerate(ks) for y in ks[i + 1:] if b[x][0] < b[y][2] and b[y][0] < b[x][2] and b[x][1] < b[y][3] and b[y][1] < b[x][3]]; W, H = ev(pg, '[innerWidth, innerHeight]')
        out = [x for x, r in b.items() if r[0] < 0 or r[2] > W or r[1] < 0 or r[3] > H]; return check(name + ': the parts do not lie on one another', not hit and not out, (hit, out, b)) and b

    ev(pg, ON(L)); ev(pg, 'document.activeElement.blur()'); time.sleep(3); m = met(); [ev(pg, '1') for _ in range(2)]; time.sleep(2); base = met()['RecalcStyleCount'] - m['RecalcStyleCount'] + 1   # what the page with no window does in the same time, the questions of the test with it
    print('the page at rest, 2 s: styles', base - 1)
    for th in (L, D):
        ev(pg, ON(th)); time.sleep(.9); print(th)
        held('pre-commit', first='echo "looking at the files"'); [put(f) for f in ('src/list/a.txt', 'src/b.txt', 'n%s.txt' % (th == L))]; time.sleep(.5); key(pg, 'Alt+k')
        if not state('hook', cond="cmOut.textContent.includes('looking')") and 'none' in ev(pg, LOOK): break
        time.sleep(1)
        for _ in range(5):                                                    # the scale of the lines paints itself once or twice after the page is covered
            f = ev(pg, '__raf'); time.sleep(1); f = ev(pg, '__raf') - f
            if not f: break
        check('  a silent hook: one motion, the turn of the fire, 1.1 s; no frame asked', ev(pg, MOVES) == [['kmdkrun', 1100]] and not f, [ev(pg, MOVES), f])
        g = ev(pg, "[...document.querySelectorAll('#cmGo .kmdk-mark svg > *')].map(e => e.getBoundingClientRect().width)"); check('  the sign: the orange is under the halves, not round them', near(g, [82.1, 42.3, 42.3, 32.4], 1.2), g)
        g = ev(pg, f"[{BOX}('.cm-out'), {BOX}('.cm-msg'), {BOX}('#cmGo'), {BOX}('#cmOut'), {BOX}('#cmState'), {BOX}('#cmMsg'), {BOX}('#cmFiles label'), {BOX}('#cmFiles input')]")
        check('  the places of the mock-up', near(g[0], [112, 180, 582, 624]) and near(g[1][:3], [858, 180, 1328]) and near(g[2], [628, 295, 812, 479]) and near(g[3], [137, 233, 557, 603]) and near([g[4][1], g[5][1], g[6][3] - g[6][1]], [500, 233, 29]) and near([g[7][2] - g[7][0], g[7][3] - g[7][1]], [22, 14]), g)
        seen = ev(pg, """[...hero.querySelectorAll('*')].filter(e => !e.closest('#kmD, #kmL, #kmDot, #kmDisc, #kmPen, #kmFire, #kmPk, #kmBf, #hud, #cm, #uiErr, #tagS, .ghost') && e.checkVisibility({ opacityProperty: true, visibilityProperty: true }) && (r => r.width > 1 && r.height > 1 && r.right > 0 && r.bottom > 0 && r.x < innerWidth && r.y < innerHeight)(e.getBoundingClientRect()) && ![...e.children].length)
          .filter(e => e.textContent.trim() || /^(CANVAS|svg|path|IMG|BUTTON|INPUT|TEXTAREA)$/i.test(e.tagName)).map(e => e.tagName + '#' + (e.id || e.className.baseVal || e.className) + '<' + (e.parentNode.id || e.parentNode.className))""")
        check('  of the page only the paper, the strand, the butterfly and the word of the state are seen', not seen, seen[:12])
        row = ev(pg, "(e => [e.querySelector('span i').textContent, e.querySelector('span').lastChild.data, e.querySelector('b').textContent])([...$('cmFiles').querySelectorAll('label')].find(l => l.textContent.includes('a.txt')))"); check('  a file: the path, the name, the letter', row == ['src/list/', 'a.txt', 'M'], row)
        held('commit-msg'); held('post-commit', last='sleep 4 &'); held('pre-receive', far); message('pressed early'); ev(pg, "$('cmPush').checked || $('cmPush').click()"); key(pg, 'Meta+Enter')
        state('armed'); go('pre-commit'); state('save', cond=STEP % 'commit-msg'); go('commit-msg'); waits(pg, STEP % 'post-commit', 'post-commit'); go('post-commit'); state('wait'); state('push'); go('pre-receive'); state('ok'); rest('done')
        t = ev(pg, "[...cmOut.querySelectorAll('.step')].map(e => e.textContent)"); check('  the steps in the journal, each once', [x for x in t if 'хук' not in x] == ['▸ запись коммита', '▸ отправка'] and '▸ хук pre-commit' in t, t)
        check('  the message is empty, the remote has the commit', ev(pg, "cmMsg.value === ''") and git('ls-remote', 'origin', 'main').split()[0] == git('rev-parse', 'HEAD')); closed()
        for h in ('pre-commit', 'commit-msg', 'post-commit'): hook(h)
        hook('pre-receive', '', far); ev(pg, "localStorage.setItem('beacon-commit-push', '0')")

        put('src/b.txt'); put('c.txt'); opened(); state('rdy'); rest('waiting for the message'); pg.click('#cmGo'); time.sleep(.5); check('  the disc without a message: nothing is started', ev(pg, "cm.phase === 'ready' && document.activeElement === cmMsg")); message('the words'); state('can')
        check('  a letter goes, the words are back', (message(''), ev(pg, "$('cmState').textContent"))[1] == 'жду сообщение'); message('the words')
        pg.click('#cmFiles label'); ok = waits(pg, "cmBoxes().some(b => !b.checked) && " + phase('ready'), 'started over', 12); time.sleep(.5); check('  a leaf by the mouse: the caret is in the message again, «взять все»', ok and ev(pg, "document.activeElement === cmMsg && $('cmAll').textContent === 'взять все'"))
        pg.click('#cmAll'); waits(pg, "cmBoxes().every(b => b.checked) && !cm.staging && " + phase('ready'), 'all', 12); pg.click('#cmAll'); state('none', cond='!cmBusy && !cm.staging')
        check('  none of them: 0, «взять все», no clock, no note twice', ev(pg, "[$('cmCount').textContent.replace(/\\d+$/, 'N'), $('cmAll').textContent, $('cmRun').textContent, getComputedStyle($('cmNote')).display]") == ['в коммит: 0 из N', 'взять все', '', 'none']); rest('nothing taken')
        for w, h, R, a, b in ((1100, 700, 70, [50, 158, 434], [666, 158, 1050]), (900, 700, 57.5, [50, 158, 347], [553, 158, 850]), (1440, 900, 92, [112, 180, 582], [858, 180, 1328])):
            pg.set_viewport_size({'width': w, 'height': h}); time.sleep(1.3); q = apart(f'  {w}×{h}, the longest words'); q and check('    the places', near(q['well'][:3], a, 1.5) and near(q['sheet'][:3], b, 1.5) and near([q['disc'][2] - q['disc'][0]], [2 * R], 1.5) and ev(pg, "cm.look.on()"), q); w == 900 and snap('narrow')
        held('pre-commit'); pg.click('#cmAll'); state('hook', 'again, all taken', STEP % 'pre-commit'); pg.click('#cmStop'); state('stop'); g = ev(pg, "getComputedStyle(cmOut.lastChild).color"); check('  its last line is grey', g == ('rgb(116, 121, 125)' if th == L else 'rgb(141, 146, 151)'), g); rest('stopped')
        pg.click('#cmStop'); state('hook', '«ещё раз»: a new run, its own step', STEP % 'pre-commit'); message(''); key(pg, 'Meta+Enter'); check('  Enter without a message: not armed', ev(pg, "!cm.armed && $('cmState').textContent === 'идут проверки'"))
        hook('pre-commit', 'echo "src/list/a.txt:2:1 wrong word"\nsleep 1\nexit 1'); pg.click('#cmStop'); state('stop', 'stopped again'); pg.click('#cmStop'); state('checks', cond="cmOut.querySelector('.cmLink')"); rest('the checks have failed')
        g = ev(pg, "(e => [getComputedStyle(e).color, getComputedStyle(e).textDecorationLine, getComputedStyle(cmOut.querySelector('.step')).color])(cmOut.querySelector('.cmLink'))"); check('  the name of the file is red and underlined, the step is red', g[0] == g[2] == ('rgb(184, 15, 46)' if th == L else 'rgb(255, 114, 136)') and g[1] == 'underline', g)
        pg.click('#cmOut .cmLink'); ok = waits(pg, "cmEl.hidden && cur.path === 'src/list/a.txt'", 'the file'); time.sleep(.3); check('  a click on it: the window is closed, the line is there, the code has the keyboard', ok and ev(pg, "lineAt(ta.selectionStart) === 1 && document.activeElement === ta && !hero.dataset.over")); open_file(pg, 'code.ts')
        hook('pre-commit'); hook('commit-msg', 'sleep .5\nexit 1'); opened(); message('refused'); key(pg, 'Meta+Enter'); state('commit'); hook('commit-msg'); hook('post-commit', 'exit 4'); pg.click('#cmStop'); wait(pg, phase('ready'), 'ready'); pg.focus('#cmMsg'); key(pg, 'Meta+Enter'); state('post'); rest('post-commit has failed')
        n = git('rev-parse', 'HEAD'); pg.click('#cmGo'); time.sleep(.5); check('  the disc does nothing', ev(pg, "cm.phase === 'done'") and git('rev-parse', 'HEAD') == n); pg.click('#cmStop'); time.sleep(.5); check('  «закрыть»', ev(pg, 'cmEl.hidden && document.activeElement === ta')); hook('post-commit')
        hook('pre-receive', 'sleep .5\nexit 1', far); put('c.txt'); opened(); message('not pushed'); ev(pg, "$('cmPush').checked = true"); key(pg, 'Meta+Enter'); state('pushfail'); rest('the push has failed'); held('pre-receive', far); pg.click('#cmStop'); state('push', 'push again'); key(pg, 'Escape'); time.sleep(1.2)
        check('  closed while it pushes: no motion, no cover', ev(pg, "cmEl.hidden && cm.phase === 'push' && !hero.dataset.over") and not ev(pg, MOVES), ev(pg, MOVES)); th0, th = th, (D if th == L else L); ev(pg, ON(th)); time.sleep(.8); key(pg, 'Alt+k'); state('push', 'another theme, opened in the push'); check('  the journal is whole', ev(pg, "cmOut.textContent.includes('▸ отправка')"))
        pg.click('#cmStop'); state('stop', 'a stopped push is grey'); hook('pre-receive', '', far); pg.click('#cmStop'); state('ok', 'pushed'); closed(); th = th0; ev(pg, ON(th)); time.sleep(.6); ev(pg, "localStorage.setItem('beacon-commit-push', '0')")
        open(os.path.join(d, 'bad.txt'), 'w').write('<<<<<<< a\n1\n=======\n2\n>>>>>>> b\n'); time.sleep(.5); key(pg, 'Alt+k'); state('conflict', cond="$('cmNote').querySelector('.cmLink')"); rest('conflicts'); os.remove(os.path.join(d, 'bad.txt')); closed()
        put('c.txt'); opened(); pg.click('#cmNoHook'); ok = waits(pg, "cmOut.textContent.includes('без проверок') && " + phase('ready'), 'no hooks', 12); check('without the checks: the line says so, the caret is in the message', ok and (time.sleep(.3), ev(pg, 'document.activeElement === cmMsg'))[1])
        was = ev(pg, '[cm.phase, cm.armed]'); ev(pg, "(cm.phase = 'x', true)")
        for k, a in (('lost', "'bad', 'остановлено', 'lost'"), ('empty', "'bad', 'нечего', 'empty'"), ('start', "'bad', 'не сохранено', 'start'"), ('fresh', "'hook armed', 'сохраняю файлы', 'fresh'")): ev(pg, f"cmState({a})"); state(k, 'by a call, ' + k)
        ev(pg, "(cm.phase = 'save', cmState('save', 'хук post-commit ещё работает', 'wait'), cmStep({ hook: 'post-commit', on: false, code: 0 }))"); state('wait', 'the end of the step after «wait»'); ev(pg, f"(cm.phase = 'ready', cmState('rdy', 'жду сообщение'))"); closed()

    # the rest is one for both themes
    hook('prepare-commit-msg', 'echo "TASK-1 " > "$1"'); put('c.txt'); opened(); ok = waits(pg, "cmMsg.value !== ''", 'the message of the hook'); check('a message from prepare-commit-msg: «можно сохранять» without a key', ok and ev(pg, "$('cmState').textContent") == 'можно сохранять'); hook('prepare-commit-msg'); closed()
    for i in range(30): put(f'many/file-{i}.txt')
    hook('pre-commit', 'for i in $(seq 1 120); do echo "line $i of a long journal, and it goes on and on so that it has to be folded into two rows at the least"; done\nsleep 1.5\nfor i in $(seq 1 60); do echo more $i; done\nsleep .4'); time.sleep(.5); key(pg, 'Alt+k'); wait(pg, "cmOut.textContent.includes('line 120')", 'the journal', 12); waits(pg, 'cmOut.scrollHeight - cmOut.scrollTop - cmOut.clientHeight < 4', 'its end', 4)
    g = ev(pg, '[cmOut.scrollHeight - cmOut.scrollTop - cmOut.clientHeight, cmOut.scrollWidth - cmOut.clientWidth]'); check('a long journal: it is at its end, nothing goes sideways', abs(g[0]) < 4 and g[1] == 0, g); pg.mouse.move(340, 420); pg.mouse.wheel(0, -700); time.sleep(.3); snap('many'); y = ev(pg, 'cmOut.scrollTop')
    wait(pg, phase('ready'), 'ready', 12); time.sleep(.3); check('  scrolled up: new lines do not throw it down', abs(ev(pg, 'cmOut.scrollTop') - y) < 2, [y, ev(pg, 'cmOut.scrollTop')]); pg.mouse.wheel(0, 9000); time.sleep(.3); ev(pg, "cmAdd('one more', '')"); time.sleep(.2); check('  at the end again: it follows', ev(pg, 'cmOut.scrollHeight - cmOut.scrollTop - cmOut.clientHeight') < 4)
    pg.mouse.wheel(0, -9000); ev(pg, ON(L)); th = L; time.sleep(.9); snap('many'); ev(pg, ON(D)); th = D; time.sleep(.9)
    message('\n'.join('row %d' % i for i in range(20)))
    for w, h in ((1440, 900), (1100, 700), (900, 700)):
        pg.set_viewport_size({'width': w, 'height': h}); time.sleep(1); b = apart(f'30 files, a message of 20 rows, {w}×{h}'); g = ev(pg, "[$('cmFiles').scrollHeight > $('cmFiles').clientHeight + 50, $('cmFiles').clientHeight > 60, cmMsg.offsetHeight <= innerHeight * .22 + 1]"); b and check('  the sheet is in the page, the files scroll in it', b['sheet'][3] <= h - 33 and all(g), [b['sheet'], g])
    pg.set_viewport_size({'width': 1440, 'height': 900}); time.sleep(.6); message('kept'); hook('pre-commit')
    # another theme, the code over the whole window, a narrow window: git goes on, the message stays
    run = ev(pg, 'cm.run'); ev(pg, 'setTheme(0)'); time.sleep(.6); g = ev(pg, "[cm.look === CM_LOOK, !cmEl.querySelector('[class*=kmdk], [id^=kmCm]'), !cmEl.dataset.look && !cmEl.dataset.kind && !cmEl.dataset.tone, !hero.dataset.over, cmMsg.value === 'kept', cmMsg.rows === 2, $('cmStop').textContent === 'стоп', cm.phase === 'ready']"); check('an old theme with the window open: the former look, none of the nodes stays', all(g), g)
    ev(pg, ON(D)); th = D; time.sleep(.6); check('  and back', ev(pg, "cm.look === KM_CM && hero.dataset.over === 'cm' && cmMsg.value === 'kept'") and ev(pg, 'cm.run') == run); state('can', 'the same state')
    pg.set_viewport_size({'width': 840, 'height': 800}); time.sleep(1); a = ev(pg, 'cm.look === CM_LOOK && !hero.dataset.over'); pg.set_viewport_size({'width': 1440, 'height': 900}); time.sleep(1); check('  under 860 px the former look, and back', a and ev(pg, 'cm.look === KM_CM && cm.run') == run, a)
    ev(pg, 'setEdH(EDH.length)'); time.sleep(.5); a = ev(pg, 'cm.look === CM_LOOK'); ev(pg, 'setEdH(0)'); time.sleep(.5); check('  the code over the whole window: the former look, and back', a and ev(pg, 'cm.look === KM_CM'), a)
    key(pg, 'Alt+m', .6); g = ev(pg, "(() => { const w = $('wPop'), r = w.getBoundingClientRect(); return [w.hidden, !!document.elementFromPoint(r.x + r.width / 2, r.y + 12)?.closest('#wPop')]; })()"); check('Alt+M: its window answers over this one', g == [False, True], g); key(pg, 'Alt+m', .4); ev(pg, "$('wPop').hidden || key")
    ev(pg, "(cm.armed = true, flashMsg = null)"); a = ev(pg, "[kmCoverOff('cm'), kmCoverOff(), cmEl.hidden, flashMsg && flashMsg[0]]"); check('kmCoverOff: itself — nothing; a commit on its way is not closed, and it says so', a == [True, False, False, 'идёт коммит · Esc — остановить'], a); ev(pg, '(cm.armed = false)')
    a = ev(pg, "[kmCoverOff(), cmEl.hidden, kmCv.id, kmCoverOff()]"); check('  else it is closed', a == [True, True, '', True], a); time.sleep(.8)
    opened(); pg.mouse.click(60, 720); time.sleep(.3); check('a click past the window closes it, the code has the keyboard', ev(pg, 'cmEl.hidden && document.activeElement === ta'))
    a = ev(pg, "(() => { const html = kmCmDk.outerHTML, e = document.createElement('span'); hero.append(e); const m = kmDkDisc(e, 76); e.dataset.ring = 'run'; const c = s => e.querySelector(s), o = [e.offsetWidth, c('.fi').getBoundingClientRect().width, getComputedStyle(c('.kmdk-f')).animationName, kmDkDisc(e, 60) === m, e.offsetWidth, e.children.length, html === kmCmDk.outerHTML]; e.remove(); return o; })()")
    check('another disc: its own size, its own fire, the first one is as it was', a[0] == 152 and a[2:] == ['kmdkrun', True, 120, 5, True], a)
    t = open(os.path.join(REPO, 'web/js/kamin/disc.js')).read() + open(os.path.join(REPO, 'web/css/kamin/disc.css')).read(); check('disc.*: nothing of the commit window but its name in the list', not re.search(r"#cm|\bcm(Msg|Out|El|Look|State|Files)|kmCm\b", t))
    check('no page errors', not pg.errs, pg.errs[:3])
done('kamin_commit')
