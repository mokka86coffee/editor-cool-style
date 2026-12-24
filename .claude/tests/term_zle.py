# The terminal with the line editor of zsh itself (BEACON_TERM=zle): the page has no line of its own, every key goes to the shell.
#   typing, Cyrillic, Ctrl+letter on a Russian layout, Tab, the history, keys as sequences, a paste, Esc, what stays Beacon's, D216,
#   hidden input, the exit code; the life of the shell: the size, Alt+O, exit, a killed shell, a cut socket, a reload, the first answer, the vi keys
#   python3 .claude/tests/term_zle.py [binary]
# The shell reads the rc files and writes the history of a temporary HOME, never the owner's. SHOT=<file.png>: one picture of the panel.
import json, os, sys, time
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from beacon_test import *

BUSY = "document.getElementById('term').classList.contains('busy')"
LOG = "(a => { while (a.length && !a[a.length - 1].trim()) a.pop(); return a; })([...document.querySelectorAll('#tmLog .tl')].filter(e => e.querySelector('.v-on')).map(e => e.textContent))"   # the screen without the past; a cleared screen is drawn to its full height: the blank rows at the end are dropped
IDLE = '!' + BUSY + " && (l => l.length && /^\\S+ > $/.test(l[l.length - 1].trimEnd() + ' '))(" + LOG + ')'   # the last line is an empty prompt
CODE = "document.activeElement && document.activeElement.id === 'ta'"
TERM = "document.activeElement && document.activeElement.id === 'tmIn'"
STILL = "matchMedia = (m => q => q.includes('reduced-motion') ? Object.assign(new EventTarget(), {matches: true, media: q}) : m(q))(matchMedia.bind(window));"
SENT = """window.__k = []; window.__sz = []; window.__op = []; { const f = WebSocket.prototype.send; WebSocket.prototype.send = function (d) {
  let o = {}; try { o = JSON.parse(d); } catch (e) {}
  if (o.op === 'termkeys') __k.push(o.s); if (o.op === 'termkill') __k.push('KILL'); if (o.op === 'termsize') __sz.push([o.rows, o.cols]); if (o.op === 'termopen') __op.push(o.root);
  const r = window.__fake && __fake(o); if (r) return void setTimeout(() => this.onmessage({ data: JSON.stringify({ id: o.id, ...r }) }), 20);   // the answer of another server
  if (window.__slow && o.op === 'termopen') return void setTimeout(() => f.call(this, d), __slow);
  return f.call(this, d); }; }"""

RC = r'''HISTFILE=$HOME/hist HISTSIZE=100 SAVEHIST=100
unsetopt share_history
PROMPT='%1~ > '
bindkey -e
'''

def log(pg): return pg.evaluate('async () => { for (let i = 0; i < 3; i++) await new Promise(requestAnimationFrame); return ' + LOG + '; }')
def sees(pg, text, t=6): return waits(pg, LOG + '.some(l => l.trimEnd() === %s)' % json.dumps(text), text, t)
def part(pg, text, t=6): return waits(pg, LOG + '.some(l => l.includes(%s))' % json.dumps(text), text, t)
def idle(pg, t=8): return waits(pg, IDLE, 'the prompt', t)
def fresh(pg):
    """An empty prompt at the top of an empty screen."""
    pg.focus('#tmIn'); key(pg, 'Control+c', .15); idle(pg); key(pg, 'Control+l', .15); idle(pg); ev(pg, '__k.length = 0')
def put(pg, text): pg.keyboard.insert_text(text)
def run(pg, cmd):
    """Runs cmd to its end: what is under its line, without the next prompt."""
    fresh(pg); put(pg, cmd); key(pg, 'Enter', .15); ok = idle(pg); l = [x.rstrip() for x in log(pg)]
    at = max([i for i, x in enumerate(l) if x.endswith('> ' + cmd)] or [0]); return l[at + 1:-1] if ok else ['TIMEOUT'] + l
def sent(pg): return ev(pg, '__k.splice(0)')
def ru(pg, k, code, **mod):
    """A chord as a Russian layout gives it: the letter is Cyrillic, the code is that of the key. True: taken from the browser."""
    return pg.evaluate("([k, code, mod]) => { const e = new KeyboardEvent('keydown', { key: k, code, bubbles: true, cancelable: true, ...mod }); document.activeElement.dispatchEvent(e); return e.defaultPrevented; }", [k, code, mod or {'ctrlKey': True}])
def paste(pg, text): pg.evaluate("t => { const d = new DataTransfer(); d.setData('text/plain', t); document.activeElement.dispatchEvent(new ClipboardEvent('paste', { clipboardData: d, bubbles: true, cancelable: true })); }", text)

def main(binary):
    home = project({'.zshrc': RC}); os.environ.update(ZDOTDIR=home, BEACON_TERM='zle'); os.environ.pop('HISTFILE', None)
    d = project({'app.ts': 'const a = 1\n', 'long-name-here.txt': 'x\n'}); s = start(binary, d, cwd=REPO, home=home); name = os.path.basename(d)
    with browser() as br:
        pg = page(br, s.url, STILL + SENT); ready(pg); open_file(pg, 'app.ts')
        if ev(pg, "$('term').hidden"): key(pg, 'Alt+t', .4)
        ok = idle(pg, 15); l = log(pg)
        if not check('1 the prompt of zsh itself is there, no line of the page', ok and l[-1].rstrip() == name + ' >' and not ev(pg, "$('tmRow').offsetHeight"), l): return pg_end(pg)
        check('1 the field is an empty textarea of one cell', ev(pg, "$('tmIn').tagName === 'TEXTAREA' && $('tmIn').value === '' && $('tmIn').offsetWidth < 20"))
        # typing
        pg.focus('#tmIn'); pg.keyboard.type('echo hi'); part(pg, '> echo hi', 3); a = (ev(pg, "$('tmIn').value"), log(pg)[-1].rstrip()); key(pg, 'Enter'); ok = sees(pg, 'hi') and idle(pg)
        check('2 typed: drawn by zsh, Enter runs it', ok and a == ('', name + ' > echo hi'), (a, log(pg)))
        check('2 Cyrillic', run(pg, 'echo привет, мир') == ['привет, мир'], log(pg))
        fresh(pg); pg.evaluate("""() => { const t = document.activeElement, f = (n, C, o) => t.dispatchEvent(new C(n, { bubbles: true, ...o }));
          f('compositionstart', CompositionEvent, {}); t.value = 'é'; f('input', InputEvent, { isComposing: true, data: 'é', inputType: 'insertCompositionText' }); window.__mid = __k.length; f('compositionend', CompositionEvent, { data: 'é' }); }""")
        a = (ev(pg, '__mid'), sent(pg), ev(pg, "$('tmIn').value")); check('2 a composition (IME, a dead key) goes once, at its end', a == (0, ['é'], ''), a)
        # the caret and the field are where zsh has its cursor
        fresh(pg); put(pg, 'abc'); part(pg, '> abc'); log(pg); a = pg.evaluate("() => { const r = e => e.getBoundingClientRect(), c = r(document.querySelector('#tmLog .tc')), f = r(document.getElementById('tmIn')), b = r(document.querySelector('#tmLog .tv')); return [Math.abs(c.left - f.left), Math.abs(c.top - f.top), c.left - b.left]; }")
        check('2 the field stands at the caret', a[0] < 1.5 and a[1] < 1.5 and a[2] > 20, a)
        key(pg, 'ArrowLeft', .3); log(pg); a = pg.evaluate("() => { const e = document.querySelector('#tmLog .tc span'), a = e.getAnimations()[0]; return [e.textContent].concat([100, 700].map(t => { if (a) { a.pause(); a.currentTime = t; } return getComputedStyle(e).backgroundColor; }), (a && a.play(), !!a)); }")
        check('2 the caret on a character is a filled block, in both halves of the blink', a[0] == 'c' and a[3] and all(x.startswith('rgb(') for x in a[1:3]), a)
        if os.environ.get('SHOT'):
            fresh(pg); run(pg, 'ls'); put(pg, 'echo "ещё не выполнено"'); part(pg, 'выполнено'); time.sleep(.3); pg.screenshot(path=os.environ['SHOT'], clip=ev(pg, "(r => ({x: r.x - 20, y: 0, width: r.width + 60, height: 420}))($('term').getBoundingClientRect())"))
        # Ctrl+letter on a Russian layout
        fresh(pg); put(pg, 'stty raw -echo; head -c 11 >/dev/null; stty sane'); key(pg, 'Enter'); waits(pg, BUSY, 'busy'); time.sleep(.3); sent(pg)   # a program that takes the bytes as they are
        got = [ru(pg, k, c) for k, c in (('с', 'KeyC'), ('к', 'KeyR'), ('в', 'KeyD'), ('я', 'KeyZ'), ('ы', 'KeyS'), ('а', 'KeyF'), ('з', 'KeyP'), ('д', 'KeyL'), ('у', 'KeyE'), ('и', 'KeyB'), ('л', 'KeyK'))]; time.sleep(.3); a = sent(pg)
        check('3 Ctrl+C/R/D/Z/S/F/P/L/E/B/K on a Russian layout: the bytes, each on its own', idle(pg, 3) and a == ['\x03', '\x12', '\x04', '\x1a', '\x13', '\x06', '\x10', '\x0c', '\x05', '\x02', '\x0b'] and all(got), (a, got))
        check('3 and nothing of Beacon has opened', ev(pg, "$('peek').hidden && $('pal').hidden") and ev(pg, TERM))
        fresh(pg); put(pg, 'sleep 30'); key(pg, 'Enter'); waits(pg, BUSY, 'busy'); ru(pg, 'с', 'KeyC'); ok = idle(pg, 3); l = log(pg)
        check('3 Ctrl+C ends the command, no ✘ (130)', ok and any('^C' in x for x in l) and not any('✘' in x for x in l), l)
        fresh(pg); put(pg, 'sleep 30'); key(pg, 'Enter'); waits(pg, BUSY, 'busy'); time.sleep(.3); ru(pg, 'я', 'KeyZ'); ok = idle(pg, 4); l = log(pg)
        check('3 Ctrl+Z suspends it, no ✘', ok and any('suspended' in x for x in l) and not any('✘' in x for x in l), l); run(pg, 'kill %1; wait')
        fresh(pg); put(pg, 'cat'); key(pg, 'Enter'); waits(pg, BUSY, 'busy'); time.sleep(.2); ru(pg, 'в', 'KeyD'); check('3 Ctrl+D ends the input of cat', idle(pg, 3), log(pg))
        run(pg, 'echo needle-1'); fresh(pg); ru(pg, 'к', 'KeyR'); put(pg, 'needle'); ok = part(pg, 'bck-i-search: needle', 3); key(pg, 'Enter'); check('3 Ctrl+R: the search of zsh', ok and sees(pg, 'needle-1'), log(pg))
        # Tab and the history
        fresh(pg); put(pg, 'cat long'); key(pg, 'Tab'); check('4 Tab completes a file name', part(pg, '> cat long-name-here.txt', 3), log(pg))
        run(pg, 'echo first'); run(pg, 'echo second'); fresh(pg); key(pg, 'ArrowUp'); a = part(pg, '> echo second', 3); key(pg, 'ArrowUp'); check('4 ↑ brings the last commands back', a and part(pg, '> echo first', 3), log(pg))
        top = "(() => { const t = document.getElementById('term').getBoundingClientRect(), r = document.querySelector('#tmLog .v-on').getBoundingClientRect(); return Math.round(r.top - t.top); })()"
        run(pg, 'ls; ls'); run(pg, 'echo after'); log(pg); time.sleep(.1); a = ev(pg, top); run(pg, 'clear'); log(pg); time.sleep(.1); b = (ev(pg, top), log(pg), ev(pg, "(t => [t.clientHeight, t.scrollHeight - t.scrollTop, getComputedStyle(t).maxHeight, tm.grid.rows, tm.v.size().rows, document.querySelector('#tmLog .tv').getBoundingClientRect().height])($('term'))")); check('4 Ctrl+L and clear: the past stays out of sight, also after the next command', abs(a) < 6 and abs(b[0]) < 6 and len(b[1]) == 1, (a, b))
        a = ev(pg, "getComputedStyle($('term')).getPropertyValue('--top').trim()"); check('4 the first row of a cleared screen is not faded at the edge of the panel', a == '0px', a)
        # keys as sequences
        fresh(pg)
        for k in ('ArrowRight', 'ArrowLeft', 'ArrowUp', 'ArrowDown', 'Alt+ArrowLeft', 'Alt+ArrowRight', 'Alt+Backspace', 'Backspace', 'Delete', 'Home', 'End', 'Shift+Tab', 'Control+ArrowRight', 'PageUp'): key(pg, k, .02)
        a = sent(pg); check('5 arrows, words, Backspace, Delete, Home, End: the sequences', a == ['\x1b[C', '\x1b[D', '\x1b[A', '\x1b[B', '\x1bb', '\x1bf', '\x1b\x7f', '\x7f', '\x1b[3~', '\x1b[H', '\x1b[F', '\x1b[Z', '\x1b[1;5C', '\x1b[5~'], a)
        fresh(pg); put(pg, 'echo one two'); part(pg, 'one two'); key(pg, 'Alt+ArrowLeft', .05); key(pg, 'Alt+Backspace', .05); put(pg, 'X'); check('5 and zsh moves and deletes by words', part(pg, '> echo Xtwo', 3), log(pg))
        fresh(pg); put(pg, "printf '\\e[?1h'; cat"); key(pg, 'Enter'); waits(pg, BUSY, 'busy'); time.sleep(.3); sent(pg); key(pg, 'ArrowUp'); a = sent(pg); key(pg, 'Control+c'); idle(pg); check('5 ESC[?1h: the arrows of an application', a == ['\x1bOA'], a)
        # a full-screen program: Alt+arrows with the modifier, as xterm; F-keys with modifiers; the focus told to who asked
        fresh(pg); put(pg, "printf '\\e[?1049h\\e[?1h\\e[?1004h'; cat >/dev/null"); key(pg, 'Enter'); waits(pg, 'tm.busy && tm.m && tm.m.alt && tm.m.focus', 'the second screen'); sent(pg)
        for k in ('Alt+ArrowLeft', 'Alt+ArrowRight', 'Control+ArrowRight', 'Shift+ArrowUp', 'Control+Alt+ArrowDown', 'Shift+Home', 'ArrowLeft', 'Home', 'Control+PageUp', 'Shift+F1', 'Control+F4', 'Alt+F5', 'Control+Shift+F11'): key(pg, k, .02)
        a = sent(pg); check('5 a full-screen program: the modifiers as xterm sends them', a == ['\x1b[1;3D', '\x1b[1;3C', '\x1b[1;5C', '\x1b[1;2A', '\x1b[1;7B', '\x1b[1;2H', '\x1bOD', '\x1bOH', '\x1b[5;5~', '\x1b[1;2P', '\x1b[1;5S', '\x1b[15;3~', '\x1b[23;6~'], a)
        pg.focus('#ta'); a = sent(pg); pg.focus('#tmIn'); b = sent(pg); check('5 ?1004: the program is told of the focus', (a, b) == (['\x1b[O'], ['\x1b[I']), (a, b))
        key(pg, 'Control+c'); idle(pg); sent(pg); pg.focus('#ta'); pg.focus('#tmIn'); key(pg, 'Alt+ArrowLeft', .05); key(pg, 'Shift+F1', .05); a = sent(pg); check('5 and after it all is as before: by words, no word of the focus', a == ['\x1bb'], a)
        # the function keys; F12 is taken by Beacon: the declaration of a name
        fresh(pg); put(pg, 'cat >/dev/null'); key(pg, 'Enter'); waits(pg, BUSY, 'busy'); time.sleep(.2); sent(pg)
        for i in range(1, 12): key(pg, 'F%d' % i, .02)
        a = sent(pg); check('5 F1–F11: the sequences of xterm', a == ['\x1bOP', '\x1bOQ', '\x1bOR', '\x1bOS'] + ['\x1b[%d~' % n for n in (15, 17, 18, 19, 20, 21, 23)], a)
        pg.focus('#tmIn'); a = (ru(pg, 'F5', 'F5', ctrlKey=False), sent(pg)); check('5 F5 with a live shell: taken from the browser, its bytes go', a == (True, ['\x1b[15~']), a)
        ev(pg, 'window.__def = defOpen, window.__n12 = 0, defOpen = () => { __n12++; }, 0'); pg.focus('#tmIn'); key(pg, 'F12'); a = (ev(pg, '__n12'), sent(pg)); ev(pg, 'defOpen = __def, 0'); check('5 F12 stays with Beacon', a == (1, []), a)
        pg.focus('#tmIn'); key(pg, 'Control+c'); idle(pg)
        # a paste
        fresh(pg); paste(pg, 'echo p1\necho p2\x18\x1f\x18\x1e\x1b[201~\n'); part(pg, 'echo p2', 3); time.sleep(.4); a = ''.join(sent(pg)); l = [x.strip() for x in log(pg)]
        check('6 two lines pasted: wait in the line, do not run', 'p1' not in l and 'p2' not in l and not ev(pg, BUSY), l)
        check('6 in brackets, no control characters inside', a == '\x1b[200~echo p1\recho p2\r\x1b[201~', repr(a))
        fresh(pg); put(pg, 'cat >/dev/null'); key(pg, 'Enter'); waits(pg, BUSY, 'busy'); time.sleep(.2); sent(pg); paste(pg, 'x\r\ny\t1'); a = sent(pg); key(pg, 'Control+c'); idle(pg); check('6 the program has not asked for brackets: none', a == ['x\ry\t1'], a)
        # Esc
        fresh(pg); key(pg, 'Escape'); check('7 Esc at the prompt: back to the code, nothing sent', ev(pg, CODE) and sent(pg) == [])
        fresh(pg); put(pg, 'sleep 30'); key(pg, 'Enter'); waits(pg, BUSY, 'busy'); sent(pg); key(pg, 'Escape'); a = sent(pg); check('7 Esc while a program runs: to the program', a == ['\x1b'] and ev(pg, TERM), a)
        # D216
        pg.focus('#ta'); key(pg, 'Control+c'); a = sent(pg); check('8 Ctrl+C from the code while a command runs: \\x03', a == ['\x03'] and idle(pg, 3), a)
        pg.focus('#ta'); key(pg, 'Control+c'); a = sent(pg); check('8 and at the prompt: nothing', a == [], a)
        # Beacon's own
        fresh(pg); key(pg, 'Meta+p', .3); a = ev(pg, "!$('pal').hidden"); key(pg, 'Escape', .3)
        pg.focus('#tmIn'); key(pg, 'Meta+f', .3); b = ev(pg, "!$('peek').hidden"); key(pg, 'Escape', .3)
        type_text(pg, 'const a = 2\n'); pg.focus('#tmIn'); key(pg, 'Meta+s', .8); c = open(os.path.join(d, 'app.ts')).read().startswith('const a = 2')
        pg.focus('#tmIn'); key(pg, 'Control+Backquote', .3); e = ev(pg, "$('term').hidden"); key(pg, 'Alt+t', .4); f = ev(pg, TERM); time.sleep(.2); g = sent(pg)
        check('9 Cmd+P, Cmd+F, Cmd+S, Ctrl+`, Alt+T are Beacon\'s, nothing goes to the shell', (a, b, c, e, f, g) == (True, True, True, True, True, []), (a, b, c, e, f, g))
        pg.keyboard.type('echo z'); check('9 typed right after Alt+T: not lost', part(pg, '> echo z', 3), log(pg))
        # hidden input
        fresh(pg); put(pg, 'read -s "p?Pass: "; echo "len=${#p}"'); key(pg, 'Enter'); ok = waits(pg, "$('term').classList.contains('hide')", 'hidden', 4)
        a = ev(pg, "getComputedStyle(document.querySelector('#tmLog .tc'), '::after').content"); check('10 read -s: «скрытый ввод» at the caret', ok and 'скрытый ввод' in a, (ok, a))
        pg.evaluate("() => { window.__v = []; document.getElementById('tmIn').addEventListener('input', e => __v.push(e.target.value)); }"); pg.keyboard.type('s3cret'); time.sleep(.3)
        everywhere = ev(pg, "document.documentElement.outerHTML + $('tmIn').value + JSON.stringify(__v) + JSON.stringify(Object.assign({}, localStorage)) + JSON.stringify(Object.assign({}, sessionStorage))")
        check('10 what is typed is nowhere on the page or in the storage', 's3cret' not in everywhere and not any(ev(pg, '__v')), ev(pg, '__v'))
        key(pg, 'Enter'); ok = part(pg, 'Pass: len=6') and idle(pg); check('10 the program has it, the mark is gone', ok and not ev(pg, "$('term').classList.contains('hide')"), log(pg))
        # the exit code
        a = run(pg, '(exit 3)'); check('11 ✘ 3 on its own line before the prompt', a == ['✘ 3'], a)
        a = run(pg, "printf abc; false"); check('11 after output with no end of line', a[0].startswith('abc') and a[-1] == '✘ 1', a)
        a = run(pg, 'true'); check('11 none after success', a == [], a)
        fresh(pg); key(pg, 'Enter'); check('11 none after an empty Enter', idle(pg) and not any('✘' in x for x in log(pg)), log(pg))
        pg_end(pg)
    h = open(os.path.join(home, 'hist')).read() if os.path.exists(os.path.join(home, 'hist')) else ''
    check('12 the history is in the HISTFILE of the temporary HOME, no password in it', 'echo second' in h and 's3cret' not in h, h[-200:])

def alive(pid):
    try: os.kill(pid, 0); return True
    except OSError: return False
def pid(pg): return int((run(pg, 'echo $$') or ['0'])[0])
def dies(p, t=5):
    end = time.time() + t
    while alive(p) and time.time() < end: time.sleep(.05)
    return not alive(p)
def width(pg, w): pg.set_viewport_size({'width': w, 'height': 900}); time.sleep(.6)
def size(pg): return ev(pg, '(g => g.rows + " " + g.cols)(tm.v.size())')
LINES = "[...document.querySelectorAll('#tmLog .tl')].map(e => e.textContent.trimEnd())"
WIDEST = "Math.max(...tm.v.m.rows.map(r => tm.v.m.text(r).length)) <= tm.v.m.cols"
def shown(pg, text): return waits(pg, LINES + '.some(l => l.includes(%s))' % json.dumps(text), text, 6)
def folder(pg, d):
    pg.evaluate('p => chroot(p)', d); wait(pg, 'myDir.endsWith("%s")' % os.path.basename(d), 'the folder'); time.sleep(.3); open_file(pg, os.listdir(d)[0]); pg.evaluate("tmIn.focus()")
def show(pg): key(pg, 'Alt+t', 1.1)   # after an Alt chord insert_text is eaten for a second (altEat in typing.js waits for a key)

def life(binary):
    home = project({'.zshrc': RC}); os.environ.update(ZDOTDIR=home, BEACON_TERM='zle')
    d, d2 = os.path.join(home, 'one-%d' % os.getpid()), os.path.join(home, 'two-%d' % os.getpid())   # Alt+O goes only to folders of the HOME
    for x, f in ((d, 'app.ts'), (d2, 'b.ts')): os.mkdir(x); open(os.path.join(x, f), 'w').write('const a = 1\n')
    n1, n2 = os.path.basename(d), os.path.basename(d2); s = start(binary, d, cwd=REPO, home=home)
    with browser() as br:
        # the first answer is late: a line typed and entered into the field of the page before it
        pg = page(br, s.url, STILL + SENT + 'window.__slow = 1500;'); ready(pg)
        pg.focus('#tmIn'); pg.keyboard.type('echo early'); key(pg, 'Enter'); pg.keyboard.type('echo next'); ok = shown(pg, 'early') and part(pg, '> echo next', 12); time.sleep(.3); l = ev(pg, LINES)
        check('13 a line entered before the first answer runs in zsh, what is typed on stays', ok and 'early' in l and not any('не запустилось' in x for x in l) and ev(pg, 'tm.zle === true && !tm.busy'), l)
        ev(pg, '__slow = 0'); open_file(pg, 'app.ts'); pg.focus('#tmIn'); idle(pg)
        # the size
        words = ' '.join('w%02d' % i for i in range(40)); run(pg, 'echo ' + words); ev(pg, '__sz.length = 0')
        ev(pg, "(async () => { const end = performance.now() + 900; while (performance.now() < end) { dispatchEvent(new Event('resize')); await new Promise(r => setTimeout(r, 20)); } window.__mid = __sz.length; })(), 0")   # a window being dragged
        pg.set_viewport_size({'width': 1100, 'height': 900}); time.sleep(1.5); n = ev(pg, '[__mid, __sz.length]'); l = ev(pg, LINES)
        check('14 narrower: the old line wraps again, nothing of it is lost or cut', words in l and ev(pg, WIDEST), (l, ev(pg, 'tm.v.m.cols')))
        check('14 one message about the size after the last change, none while it goes on', n == [0, 1], n)
        a = run(pg, 'stty size'); check('14 the shell has the size of the view', a == [size(pg)], (a, size(pg)))
        run(pg, 'echo ' + words); long = 'echo ' + 'x' * 70; put(pg, long); part(pg, 'xxx'); width(pg, 1440); l = ev(pg, LINES)
        rows = ev(pg, "(w => { const e = [...document.querySelectorAll('#tmLog .tl')].find(e => e.textContent.trimEnd() === w); return e ? e.querySelectorAll('.v-r').length : 0; })(%s)" % json.dumps(words)); cols = ev(pg, 'tm.v.m.cols')
        check('14 wider: the old line takes fewer rows', rows == -(-len(words) // cols), (rows, cols, l))
        check('14 the line begun is there once, whole, on its prompt', [x for x in l if 'xxx' in x] == [n1 + ' > ' + long] , l)
        width(pg, 1000); width(pg, 1440); l = ev(pg, LINES); check('14 and after narrower and wider again', [x for x in l if 'xxx' in x] == [n1 + ' > ' + long], l)
        run(pg, "PROMPT=$'top-%1~\\n> '"); key(pg, 'Control+l'); put(pg, 'abc'); part(pg, '> abc'); width(pg, 1100); width(pg, 1440); l = [x for x in ev(pg, LINES) if x]
        check('14 a prompt of two lines is not doubled', l[-2:] == ['top-' + n1, '> abc'] and l.count('top-' + n1) == ev(pg, "tm.v.m.hist.filter(r => tm.v.m.text(r).startsWith('top-')).length") + 1, l)
        key(pg, 'Control+c'); put(pg, "PROMPT='%1~ > '"); key(pg, 'Enter'); idle(pg)
        fresh(pg); ev(pg, 'setEdH(1)'); time.sleep(.5); pg.focus('#tmIn'); a = run(pg, 'stty size'); check('14 the height of the code area too', a == [size(pg)], (a, size(pg))); ev(pg, 'setEdH(0)'); time.sleep(.4)
        ev(pg, 'setFont(5)'); time.sleep(.6); pg.focus('#tmIn'); a = run(pg, 'stty size'); check('14 and the font', a == [size(pg)], (a, size(pg))); ev(pg, 'setFont(0)'); time.sleep(.4)
        # Alt+O
        p = pid(pg); fresh(pg); put(pg, 'echo beg'); part(pg, '> echo beg'); folder(pg, d2)
        ok = part(pg, n2 + ' > echo beg', 5); put(pg, 'un; echo $$'); key(pg, 'Enter'); check('15 Alt+O at the prompt: the folder is new, the line begun is kept, the shell is the same', ok and sees(pg, 'begun') and sees(pg, str(p)), log(pg)); idle(pg)
        fresh(pg); put(pg, 'sleep 2; pwd'); key(pg, 'Enter'); waits(pg, BUSY, 'busy'); folder(pg, d); b = ev(pg, BUSY); ok = waits(pg, LOG + '.some(l => l.trimEnd() === %s)' % json.dumps(n1 + ' >'), 'the prompt of the new folder', 8); l = log(pg)
        check('15 Alt+O while a command runs: it ends in its own folder, then the shell moves', b and ok and any(x.rstrip().endswith(n2) for x in l) and not ev(pg, 'tm.recwd'), l)
        # exit
        fresh(pg); put(pg, 'exit'); key(pg, 'Enter'); ok = waits(pg, "$('term').hidden", 'closed', 5); c = ev(pg, CODE)
        check('16 exit: the panel is closed, the focus is in the code, the shell is gone', ok and c and dies(p), (ok, c))
        show(pg); ok = idle(pg); q = pid(pg); check('16 opened again: a new shell', ok and q and q != p and ev(pg, TERM), (p, q, log(pg)))
        fresh(pg); key(pg, 'Control+d'); ok = waits(pg, "$('term').hidden", 'closed', 5); check('16 Ctrl+D on an empty line: the same', ok)
        n = ev(pg, '__op.length'); folder(pg, d2); time.sleep(.4); check('16 Alt+O with the panel closed and no shell: none is started', ev(pg, '__op.length') == n, ev(pg, '__op')); folder(pg, d)
        if ev(pg, "$('term').hidden"): pg.focus('#ta'); show(pg)
        idle(pg); fresh(pg); put(pg, 'exit 3'); key(pg, 'Enter'); check('16 exit 3 is an exit too', waits(pg, "$('term').hidden", 'closed', 5), log(pg)); show(pg); idle(pg)
        # a shell that was killed
        p = pid(pg); fresh(pg); put(pg, 'kill -9 $$'); key(pg, 'Enter'); ok = part(pg, 'оболочка завершилась · Enter откроет новую', 5); pg.evaluate("dispatchEvent(new Event('focus'))"); time.sleep(.6)
        check('17 kill -9 $$: a note, the panel stays, no new shell by itself', ok and not ev(pg, "$('term').hidden") and ev(pg, 'tm.dead') and dies(p), log(pg))
        pg.focus('#tmIn'); sent(pg); a = (ru(pg, 'F5', 'F5', ctrlKey=False), ru(pg, 'F11', 'F11', ctrlKey=False), sent(pg)); check('17 a dead shell: F5 and F11 stay with the browser and Beacon', a == (False, False, []), a)
        pg.focus('#tmIn'); key(pg, 'Escape'); a = ev(pg, CODE); pg.focus('#tmIn'); pg.keyboard.press('Enter'); pg.keyboard.type('echo ba'); pg.keyboard.type('ck'); pg.keyboard.press('Enter'); ok = sees(pg, 'back', 10); idle(pg); time.sleep(.3); q = pid(pg)
        check('17 Enter opens a new one, what is typed at once is not lost; Esc led to the code', a and ok and q != p, (a, log(pg)))
        fresh(pg); put(pg, 'kill -9 $$'); key(pg, 'Enter'); part(pg, 'откроет новую', 5); ev(pg, 'tmOpen(true), tmOpen(true), 0'); idle(pg); a = run(pg, 'echo twice'); check('17 asked twice before the answer (another folder on the way back): it works', a == ['twice'], a); q = pid(pg)
        # the connection
        fresh(pg); put(pg, 'sleep 300'); key(pg, 'Enter'); waits(pg, BUSY, 'busy'); cut_socket(pg); time.sleep(3.5); l = ev(pg, LINES)
        check('18 the connection is cut: the log says so once, nothing is busy', len([x for x in l if 'связь оборвалась · команда остановлена' in x]) == 1 and not any('оболочка закрыта' in x for x in l) and not ev(pg, BUSY), l[-6:])
        check('18 and the shell has died with it', dies(q), q); restore_socket(pg); ready(pg); ok = idle(pg); pg.focus('#tmIn'); p = pid(pg); check('18 the connection is back: a new shell by itself', ok and p and p != q, log(pg))
        cut_socket(pg); time.sleep(.3); l = ev(pg, LINES); check('18 cut at the prompt: said too', any('связь оборвалась · оболочка закрыта' in x for x in l), l[-4:])
        ev(pg, 'termToggle(false)')
        n = ev(pg, '__op.length'); restore_socket(pg); ready(pg); a = ev(pg, '__op.length') == n; pg.focus('#ta'); show(pg); ok = idle(pg); q = pid(pg); check('18 back with the panel closed: the shell starts when it is shown', a and ok and q and q != p, (a, log(pg)))
        # a reload
        fresh(pg); put(pg, 'sleep 300'); key(pg, 'Enter'); waits(pg, BUSY, 'busy'); pg.reload(); ready(pg); ok = idle(pg, 15); pg.focus('#tmIn'); p = pid(pg)
        check('19 a reload: the old shell is dead, the new one works', dies(q) and ok and p and p != q, (q, p, log(pg)))
        open_file(pg, 'app.ts'); pg.focus('#tmIn')
        # a paste in pieces
        ev(pg, "__n = 0, __fake = o => o.op === 'termkeys' && o.s.length > 100 ? ++__n === 2 ? { ok: false, err: 'input full' } : { ok: true } : 0, 0"); fresh(pg); paste(pg, 'y' * 200000); put(pg, 'after'); time.sleep(1); a = sent(pg)
        check('20 a big paste goes piece by piece, stops when the shell is full, its end is sent always and before the next key', len(a) == 4 and a[0].startswith('\x1b[200~y') and a[2:] == ['\x1b[201~', 'after'], [(len(x), x[:8]) for x in a])
        ev(pg, "__n = 0, __fake = o => o.op === 'termkeys' && o.s === '\\x1b[201~' && ++__n < 3 ? { ok: false, err: 'input full' } : o.op === 'termkeys' && o.s.length > 100 ? { ok: true } : 0, 0"); key(pg, 'Control+c'); idle(pg); sent(pg); paste(pg, 'y' * 70000); time.sleep(1.5); a = sent(pg)
        check('20 the end that did not get in is sent again', [x for x in a if len(x) < 100] == ['\x1b[201~'] * 3, [(len(x), x[:8]) for x in a]); ev(pg, '__fake = null')
        both = "t => { const p = x => { const d = new DataTransfer(); d.setData('text/plain', x); tmIn.dispatchEvent(new ClipboardEvent('paste', { clipboardData: d, bubbles: true, cancelable: true })); }; t.forEach(p); }"
        BIG = "__fake = o => o.op === 'termkeys' && o.s.length > 100 ? { ok: true } : 0, 0"
        fresh(pg); ev(pg, BIG); pg.evaluate("t => { (%s)([t]); tmIn.dispatchEvent(new KeyboardEvent('keydown', { key: 'c', code: 'KeyC', ctrlKey: true, bubbles: true, cancelable: true })); }" % both, 'y' * 200000); time.sleep(.5); a = sent(pg)
        check('20 Ctrl+C in the middle of a big paste: the paste is closed first, then the key, each on its own', len(a) == 3 and a[0].startswith('\x1b[200~y') and a[1:] == ['\x1b[201~', '\x03'], [(len(x), x[:8]) for x in a])
        fresh(pg); ev(pg, BIG); pg.evaluate(both, ['y' * 100000, 'z' * 300000]); put(pg, 'after'); time.sleep(1.2); a = sent(pg)
        check('20 a second big paste during the first goes in pieces too, in its turn', max(len(x) for x in a) <= 60010 and ''.join(a) == '\x1b[200~' + 'y' * 100000 + '\x1b[201~\x1b[200~' + 'z' * 300000 + '\x1b[201~after', [(len(x), x[:8]) for x in a])
        ev(pg, '__fake = null'); key(pg, 'Control+c'); idle(pg)
        # keys
        fresh(pg); got = [ru(pg, '^', 'Digit6', ctrlKey=True, shiftKey=True), ru(pg, '_', 'Minus', ctrlKey=True, shiftKey=True)]; a = sent(pg); check('21 Ctrl+Shift+6 and Ctrl+Shift+−: ^^ and ^_', a == ['\x1e', '\x1f'] and all(got), (a, got))
        # the vi keys of zsh: Esc is theirs
        fresh(pg); pg.evaluate("onTerm({ ev: 'term', k: 'prompt', vi: true })"); key(pg, 'Escape'); a = sent(pg); check('22 the vi keys at the prompt: Esc goes to zsh', a == ['\x1b'] and ev(pg, TERM), a)
        pg.evaluate("onTerm({ ev: 'term', k: 'end', code: 0, vi: true })"); key(pg, 'Escape'); b = sent(pg); pg.evaluate("onTerm({ ev: 'term', k: 'prompt' })"); key(pg, 'Escape'); c = sent(pg); check('22 after a command too; without them: back to the code', b == ['\x1b'] and c == [] and ev(pg, CODE), (b, c))
        # exit and Alt+O at once: the server tells the end of the old shell just before it answers with a new one
        for why in ('', 'signal'):
            fresh(pg); ev(pg, "__fake = o => o.op === 'termopen' ? { ok: true, live: true, fresh: true, cwd: tm.cwd } : 0, 0")
            pg.evaluate("why => { tmOpen(true); onTerm({ ev: 'term', k: 'gone', code: 0, gone: true, ...(why ? { why } : {}) }); }", why); time.sleep(.5); ev(pg, '__fake = null'); a = ev(pg, "[!!tm.dead, $('term').hidden]")
            l = log(pg); check('22 the end of the old shell is not taken for the end of the new one' + (', ' + why if why else ''), a == [False, False] and not any('завершилась' in x for x in l), (a, l))
            if a[1]: pg.focus('#ta'); show(pg)
            if a[0]: ev(pg, "tmSet('zle', 'live')")
            pg.focus('#tmIn')
        # a server in another mode
        cut_socket(pg); ev(pg, "__fake = o => o.op === 'termopen' ? { ok: true, live: false } : 0, 0"); ev(pg, "tm.ahead = [['echo stale', '']], 0"); restore_socket(pg); ready(pg); time.sleep(.5); ev(pg, "tmIn.focus()"); pg.keyboard.type('echo plain'); time.sleep(.2)
        a = ev(pg, "[tm.zle, tmIn.tagName, $('tmRow').offsetHeight > 0, $('tmA').textContent, document.querySelectorAll('#tmIn').length]"); check('23 the server has no such shell any more: the line of the page is back', a == [False, 'INPUT', True, 'echo plain', 1], a)
        check('23 what waited for a new shell is dropped', ev(pg, '!tm.ahead'), ev(pg, 'tm.ahead'))
        ev(pg, '__fake = null'); cut_socket(pg); restore_socket(pg); ready(pg); ok = waits(pg, 'tm.zle === true', 'zle', 6) and part(pg, '> echo plain', 10); check('23 and has it again', ok, log(pg)); pg1 = pg
        # not a Mac: the browser's own copy and paste
        ctx = "Object.defineProperty(navigator, 'platform', { get: () => 'Linux x86_64' });"; pg = page(br, s.url, STILL + SENT + ctx); time.sleep(.5)
        waits(pg, "!$('ses').hidden", 'the card'); pg.click('#sesGo')
        ready(pg); idle(pg, 15); fresh(pg); got = [ru(pg, 'Insert', 'Insert', shiftKey=True), ru(pg, 'Insert', 'Insert', ctrlKey=True), ru(pg, 'Insert', 'Insert', altKey=False)]; a = sent(pg)
        check('24 off a Mac Shift+Insert and Ctrl+Insert stay with the browser, Insert goes to zsh', got == [False, False, True] and a == ['\x1b[2~'], (got, a)); pg_end(pg)
        p = pid(pg); l = ev(pg1, LINES); pg1.bring_to_front(); pg1.click('#sesGo'); ready(pg1); ok = idle(pg1); pg1.focus('#tmIn'); q = pid(pg1)
        check('24 the session taken by another tab and back: said in the log, a new shell, the shell of that tab is dead', any('оболочка закрыта' in x for x in l) and ok and q and dies(p), (l[-3:], q)); pg_end(pg1); pg = pg1
        p = pid(pg)
    check('25 the page is closed: so is the shell', dies(p), p)

def pg_end(pg): check('no errors on the page', not pg.errs, pg.errs)

if __name__ == '__main__':
    b = sys.argv[1] if len(sys.argv) > 1 else build(); only = os.environ.get('ONLY')   # ONLY=life or main: one half
    if only != 'life': main(b)
    if only != 'main': life(b)
    done('term_zle')
