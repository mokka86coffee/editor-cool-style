# The terminal with the line editor of zsh itself (BEACON_TERM=zle): the page has no line of its own, every key goes to the shell.
#   typing, Cyrillic, Ctrl+letter on a Russian layout, Tab, the history, keys as sequences, a paste, Esc, what stays Beacon's, D216,
#   hidden input, the exit code. The size, Alt+O, exit, a cut socket and a reload: step 3.3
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
SENT = "window.__k = []; { const f = WebSocket.prototype.send; WebSocket.prototype.send = function (d) { try { const o = JSON.parse(d); if (o.op === 'termkeys') __k.push(o.s); if (o.op === 'termkill') __k.push('KILL'); } catch (e) {} return f.call(this, d); }; }"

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
        a = ev(pg, "$('term').style.getPropertyValue('--top')"); check('4 the first row of a cleared screen is not faded at the edge of the panel', a == '0px', a)
        # keys as sequences
        fresh(pg)
        for k in ('ArrowRight', 'ArrowLeft', 'ArrowUp', 'ArrowDown', 'Alt+ArrowLeft', 'Alt+ArrowRight', 'Alt+Backspace', 'Backspace', 'Delete', 'Home', 'End', 'Shift+Tab', 'Control+ArrowRight', 'PageUp'): key(pg, k, .02)
        a = sent(pg); check('5 arrows, words, Backspace, Delete, Home, End: the sequences', a == ['\x1b[C', '\x1b[D', '\x1b[A', '\x1b[B', '\x1bb', '\x1bf', '\x1b\x7f', '\x7f', '\x1b[3~', '\x1b[H', '\x1b[F', '\x1b[Z', '\x1b[1;5C', '\x1b[5~'], a)
        fresh(pg); put(pg, 'echo one two'); part(pg, 'one two'); key(pg, 'Alt+ArrowLeft', .05); key(pg, 'Alt+Backspace', .05); put(pg, 'X'); check('5 and zsh moves and deletes by words', part(pg, '> echo Xtwo', 3), log(pg))
        fresh(pg); put(pg, "printf '\\e[?1h'; cat"); key(pg, 'Enter'); waits(pg, BUSY, 'busy'); time.sleep(.3); sent(pg); key(pg, 'ArrowUp'); a = sent(pg); key(pg, 'Control+c'); idle(pg); check('5 ESC[?1h: the arrows of an application', a == ['\x1bOA'], a)
        # a paste
        fresh(pg); paste(pg, 'echo p1\necho p2\x18\x1f\x18\x1e\x1b[201~\n'); part(pg, 'echo p2', 3); time.sleep(.4); a = ''.join(sent(pg)); l = [x.strip() for x in log(pg)]
        check('6 two lines pasted: wait in the line, do not run', 'p1' not in l and 'p2' not in l and not ev(pg, BUSY), l)
        check('6 in brackets, no control characters inside', a == '\x1b[200~echo p1\recho p2[201~\r\x1b[201~', repr(a))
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

def pg_end(pg): check('no errors on the page', not pg.errs, pg.errs)

if __name__ == '__main__':
    main(sys.argv[1] if len(sys.argv) > 1 else build()); done('term_zle')
