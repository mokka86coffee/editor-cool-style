# The live shell of the terminal strip on the page: one zsh for all the commands of a tab.
#   what stays between commands, the exit code, answers to a program, hidden input, Ctrl+C (also while the rc files are read),
#   Ctrl+D, output of the background, the end of the shell, a cut socket and a reload, exit, a progress line, the look of the line
#   python3 .claude/tests/term_shell.py [binary]
# The shell reads the rc files of a temporary HOME, never the owner's. SHOT=<file.png>: one picture of the panel.
import os, sys, time
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from beacon_test import *
from term_orphan import live, sleeps, reap

BUSY = "document.getElementById('term').classList.contains('busy')"
LOG = "[...document.querySelectorAll('#tmLog .tl')].map(e => e.textContent)"
ROW = "$('tmPs').textContent + $('tmA').textContent + $('tmCur').textContent + $('tmB').textContent"
HID = "$('tmPs').textContent.includes('скрытый ввод')"
NEW = 'оболочка завершилась · следующая команда откроет новую'
FRESH = 'новая оболочка: переменные сброшены'
STILL = "matchMedia = (m => q => q.includes('reduced-motion') ? Object.assign(new EventTarget(), {matches: true, media: q}) : m(q))(matchMedia.bind(window));"   # no decoding effect: the text is there at once

def log(pg): return ev(pg, LOG)
def enter(pg, text): pg.focus('#tmIn'); pg.keyboard.insert_text(text); key(pg, 'Enter', .05)
def clear(pg): pg.focus('#tmIn'); key(pg, 'Control+l', .05)
def run(pg, cmd, t=10):
    """Runs cmd to its end: the lines under its row."""
    clear(pg); enter(pg, cmd); ok = waits(pg, '!' + BUSY, cmd, t); time.sleep(.1); return log(pg)[1:] if ok else ['TIMEOUT'] + log(pg)
def sees(pg, text, t=6): return waits(pg, LOG + '.some(l => l.includes(%r))' % text, text, t)
def hist(pg): return ev(pg, "localStorage.getItem('beacon-term-h') || ''")

def main(binary):
    home = project({'.zshrc': "sleep 1.5\nalias hi='echo hello'\nfn() { echo fn-$1 }\n"}); os.environ['ZDOTDIR'] = home
    d = project({'app.ts': 'const a = 1\n', 'sub/x.txt': 'x\n'}); s = start(binary, d, cwd=REPO, home=home)
    with browser() as br:
        pg = page(br, s.url, STILL); ready(pg)
        if ev(pg, "$('term').hidden"): key(pg, 'Alt+t', .4)
        # the rc files are still being read
        enter(pg, 'echo never'); time.sleep(.4); key(pg, 'Control+c'); ok = waits(pg, '!' + BUSY, 'the prompt', 1); l = log(pg)
        check('1 Ctrl+C while the rc files are read: the command is taken back, the shell stays', ok and '^C' in l and NEW not in l, l)
        check('1 and the next command runs in it', run(pg, 'hi') == ['hello'], log(pg))
        # what stays
        run(pg, 'cd sub && export X=1 && alias yo="echo yo"'); check('2 cd stays: the prompt has the folder', ev(pg, ROW).startswith('sub ❯'), ev(pg, ROW))
        check('2 export, alias and function stay', run(pg, 'echo "$X $(basename $PWD)"; yo; fn 7') == ['1 sub', 'yo', 'fn-7'], log(pg))
        check('3 the exit code: ✘ 3', run(pg, '(exit 3)') == ['✘ 3'], log(pg)); check('3 and $? has it', run(pg, 'echo $?') == ['3'], log(pg))
        check('4 Cyrillic', run(pg, 'echo привет, мир') == ['привет, мир'], log(pg))
        check('4 a progress line that ends in \\r is seen, then rewritten', (enter(pg, "clear"), enter(pg, "printf '50%%\\r'; sleep 1; printf '99%%\\r'; sleep .2; printf 'done\\n'"), sees(pg, '50%', 2), waits(pg, '!' + BUSY, 'end'), log(pg)[1:])[2:] == (True, True, ['done']), log(pg))
        # answers
        clear(pg); enter(pg, 'echo "Continue? [y/N]"; read x; echo "got=<$x>"'); sees(pg, 'Continue'); enter(pg, ' yes '); ok = sees(pg, 'got=<')
        l = log(pg); check('5 read gets the line typed, it is seen once', ok and 'got=<yes>' in l and sum(x.strip() == 'yes' for x in l) == 1, l)
        h = hist(pg); check('5 the answer is not in the history', 'yes' not in h.replace('Continue? [y/N]', '') , h[-200:])
        clear(pg); enter(pg, 'sleep 1; echo end'); time.sleep(.3); enter(pg, 'echo not-a-command'); waits(pg, '!' + BUSY, 'end'); time.sleep(.5); l = log(pg)
        check('5 a line nobody read is not run as a command', 'end' in l and not ev(pg, BUSY) and sum('not-a-command' in x for x in l) <= 1 and ev(pg, "$('tmIn').value") == '', l)
        clear(pg); enter(pg, 'cat'); time.sleep(.4); enter(pg, 'to cat'); sees(pg, 'to cat'); key(pg, 'Control+d'); ok = waits(pg, '!' + BUSY, 'cat to end', 3); l = log(pg)
        check('5 Ctrl+D ends the input of cat', ok and l.count('to cat') == 2 and '^C' not in l, l)
        clear(pg); enter(pg, 'sleep 1'); time.sleep(.2); pg.keyboard.insert_text('echo later'); waits(pg, '!' + BUSY, 'end'); check('5 typed on without Enter: waits in the line', ev(pg, "$('tmIn').value") == 'echo later'); ev(pg, "$('tmIn').value = ''")
        # hidden input
        clear(pg); enter(pg, 'sleep .6; read -s p; echo "len=${#p}"; sleep .5'); time.sleep(.2); pg.keyboard.insert_text('draft'); ok = waits(pg, "$('tmPs').textContent.includes('скрытый ввод')", 'hidden', 3)
        a = ev(pg, ROW); pg.keyboard.insert_text('s3cret'); time.sleep(.2); b = ev(pg, ROW)
        check('6 read -s: «скрытый ввод», nothing typed is seen, not even its length', ok and a == b and a.strip() == 'скрытый ввод', (a, b))
        if os.environ.get('SHOT'): shot(pg)
        key(pg, 'Enter', .05); ok = sees(pg, 'len=6'); waits(pg, '!' + BUSY, 'end'); time.sleep(.2)
        everywhere = ev(pg, "$('term').innerHTML + JSON.stringify(Object.assign({}, localStorage)) + JSON.stringify(Object.assign({}, sessionStorage))")
        check('6 the program has it; it is not in the output, the history or the storage', ok and 's3cret' not in everywhere, log(pg)); check('6 what was typed before the password is not brought back', ev(pg, "$('tmIn').value") == '')
        # the start of a password typed too early: it must not become a draft, one Enter away from the history
        clear(pg); enter(pg, "printf 'P: '; sleep 1; read -s p"); sees(pg, 'P:'); pg.keyboard.insert_text('abc'); ok = waits(pg, HID, 'hidden', 3); key(pg, 'Control+c'); ok = waits(pg, '!' + BUSY, 'end', 3) and ok; time.sleep(.2)
        v = ev(pg, "$('tmIn').value"); key(pg, 'Enter', .3); check('6 typed before the question, then Ctrl+C: the line is empty, nothing in the history', ok and v == '' and 'abc' not in hist(pg), (ok, v, hist(pg)[-80:])); waits(pg, '!' + BUSY, 'end')
        clear(pg); enter(pg, "sleep .3; read -s p; echo; sleep 1"); waits(pg, HID, 'hidden', 3); key(pg, 'Enter', .3); pg.keyboard.insert_text('tail'); waits(pg, '!' + BUSY, 'end'); time.sleep(.1); check('6 typed after the question in the same command: not kept either', ev(pg, "$('tmIn').value") == ''); ev(pg, "$('tmIn').value = ''")
        # a line over the limit of the server
        for name, cmd, big in (('seen', 'read x; echo "n=${#x}"', 'ж' * 501), ('hidden', 'read -s x; echo "n=${#x}"', 'z' * 1001)):
            clear(pg); enter(pg, cmd); waits(pg, HID, 'hidden', 3) if name == 'hidden' else time.sleep(.4)
            pg.keyboard.insert_text(big); key(pg, 'Enter', .4); a = (ev(pg, "$('tmIn').value") == big, ev(pg, BUSY), 'слишком длинная строка (до 1000 байт)' in log(pg), (ev(pg, ROW).strip() == 'скрытый ввод') == (name == 'hidden'))
            check('6b over 1000 bytes, ' + name + ': a note, the line stays as it was', all(a), a); key(pg, 'Control+c'); waits(pg, '!' + BUSY, 'end', 3); ev(pg, "$('tmIn').value = ''")
        # Ctrl+D never gets to the browser while a command runs
        pg.evaluate("() => { window.__d = []; addEventListener('keydown', e => { if (e.code === 'KeyD' && e.ctrlKey) __d.push(e.defaultPrevented); }); }")
        clear(pg); enter(pg, 'cat'); time.sleep(.4); pg.keyboard.insert_text('half'); key(pg, 'Control+d', .3); a = (ev(pg, BUSY), ev(pg, "$('tmIn').value"), ev(pg, '__d')); key(pg, 'Control+c'); waits(pg, '!' + BUSY, 'end', 3); ev(pg, "$('tmIn').value = ''")
        clear(pg); enter(pg, 'read -s p'); waits(pg, HID, 'hidden', 3); pg.keyboard.insert_text('half'); key(pg, 'Control+d', .3); b = (ev(pg, BUSY), ev(pg, '__d')); key(pg, 'Control+c'); waits(pg, '!' + BUSY, 'end', 3); ev(pg, "$('tmIn').value = ''")
        check('6c Ctrl+D with text in the line: nothing is sent, the key is taken from the browser', a == (True, 'half', [True]) and b == (True, [True, True]), (a, b))
        clear(pg); enter(pg, 'read -s p'); waits(pg, "$('tmPs').textContent.includes('скрытый ввод')", 'hidden', 3); pg.keyboard.insert_text('hal'); key(pg, 'Control+c'); ok = waits(pg, '!' + BUSY, 'end', 3)
        check('6 Ctrl+C at the password: the prompt is back, the text is gone', ok and ev(pg, ROW).startswith('sub ❯') and ev(pg, "$('tmIn').value") == '', ev(pg, ROW))
        # Ctrl+C and the background
        clear(pg); enter(pg, 'sleep 221'); time.sleep(.6); key(pg, 'Control+c'); ok = waits(pg, '!' + BUSY, 'the prompt', 3); left = sleeps(221); reap(left)
        check('7 Ctrl+C stops sleep, ^C is shown', ok and not left and log(pg)[1:] == ['^C'], (left, log(pg))); check('7 the shell is the same', run(pg, 'echo $X') == ['1'], log(pg))
        clear(pg); enter(pg, '(sleep 1; echo from-behind) &'); ok = waits(pg, '!' + BUSY, 'the prompt', .9); check('8 the background: the prompt at once, its output later', ok and 'from-behind' not in log(pg) and sees(pg, 'from-behind', 3), log(pg))
        # exit closes the panel, the shell lives
        enter(pg, 'exit'); time.sleep(.2); shut = ev(pg, "$('term').hidden"); key(pg, 'Alt+t', .3); check('9 exit closes the panel, the shell lives', shut and run(pg, 'echo $X') == ['1'], (shut, log(pg)))
        # the end of the shell
        l = run(pg, 'kill -9 $$'); check('10 the shell dies: the code and a note', l == ['✘ 137', NEW], l)
        check('10 the next command opens a new one in the same folder, with no second note', run(pg, 'echo "[$X] $(basename $PWD)"') == ['[] sub'], log(pg))
        l = run(pg, 'exit 3'); check('10 exit 3', l == ['✘ 3', NEW], l)
        # a cut socket and a reload
        run(pg, 'export X=2'); cut_socket(pg); restore_socket(pg); ready(pg); check('11 after a cut socket: a note, a new shell', run(pg, 'echo "[$X]"') == [FRESH, '[]'], log(pg)); check('11 the note is shown once', run(pg, 'echo a') == ['a'], log(pg))
        pg.reload(); ready(pg); check('11 after a reload too', run(pg, 'echo b') == [FRESH, 'b'], log(pg))
        check('no errors on the page', not pg.errs, pg.errs)
    stop(s)

def shot(pg):                                                                 # the panel as the owner sees it, in the middle of a hidden input
    key(pg, 'Control+c'); waits(pg, '!' + BUSY, 'end'); ev(pg, "$('tmIn').value = ''"); clear(pg)
    for c in ('cd /tmp && export X=1', 'echo $X', '(exit 3)'): enter(pg, c); waits(pg, '!' + BUSY, c)
    enter(pg, "printf 'Password: '; read -s p"); waits(pg, "$('tmPs').textContent.includes('скрытый ввод')", 'hidden', 3); pg.keyboard.insert_text('abc'); time.sleep(1.6)
    os.makedirs(os.path.dirname(os.environ['SHOT']), exist_ok=True); pg.screenshot(path=os.environ['SHOT'], clip={'x': 860, 'y': 0, 'width': 580, 'height': 420}); raise SystemExit('shot: ' + os.environ['SHOT'])

if __name__ == '__main__':
    if not live(): print('term_shell: skipped, no live shell here (zsh and not BEACON_TERM=line)'); raise SystemExit
    main(sys.argv[1] if len(sys.argv) > 1 else build())
    done('term_shell')
