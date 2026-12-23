#!/usr/bin/env python3
# Selecting, copying and pasting in the terminal (steps 1–4 of "Шаг 5" of the plan): a selection holds while output comes, what is copied is the text
# of the model, a reader who went up is not pulled down, a big paste arrives whole.
#   python3 .claude/tests/term_mouse.py [binary]
# The clipboard of the system is never touched: the event "copy" is sent by the test and its data read from the event.
import json, os, sys, time
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from beacon_test import *
from term_zle import RC, STILL, SENT, BUSY, LOG, TERM, fresh, put, run, idle, sees, part, log, paste, sent, ru

ACK = "window.__ack = 0; { const f = WebSocket.prototype.send; WebSocket.prototype.send = function (d) { if (String(d).includes('\"termack\"')) __ack++; return f.call(this, d); }; }"
LINUX = "Object.defineProperty(navigator, 'platform', { get: () => 'Linux x86_64' });"
COPY = "(() => { const d = new DataTransfer(), e = new ClipboardEvent('copy', { clipboardData: d, bubbles: true, cancelable: true }); (document.activeElement || document.body).dispatchEvent(e); return e.defaultPrevented ? d.getData('text/plain') : 'NATIVE ' + getSelection(); })()"
MODEL = "tm.m.hist.concat(tm.m.rows).some(r => tm.m.text(r) === %s)"
LINE = """(([want, last]) => { const all = [...document.querySelectorAll('#tmLog .tl')].filter(e => last ? e.textContent.includes(want) : e.textContent.trimEnd() === want), e = all[all.length - 1]; if (!e) return null;
  const r = document.createRange(); r.selectNodeContents(e); const q = [...r.getClientRects()].filter(x => x.width), a = q[0], b = q[q.length - 1]; return [a.left, a.top + a.height / 2, b.right, b.top + b.height / 2]; })(%s)"""
def line(pg, text, has=False): return pg.evaluate(LINE % json.dumps([text, has]))
def drag(pg, a, b, up=True):
    """The mouse from the start of line a to a little behind the end of line b."""
    pg.mouse.move(a[0] + 1, a[1]); pg.mouse.down(); pg.mouse.move(b[2] - 9, b[3], steps=4); pg.mouse.move(b[2] + 3, b[3], steps=2)
    if up: pg.mouse.up(); time.sleep(.1)
def pick(pg, text, has=False):
    a = line(pg, text, has); drag(pg, a, a); return ev(pg, COPY)
def model(pg, text, t=8): return waits(pg, MODEL % json.dumps(text), text, t)
def clear_pick(pg):
    b = pg.evaluate("(r => [r.right - 6, r.top + 6])(document.getElementById('term').getBoundingClientRect())"); pg.mouse.click(*b); time.sleep(.15)
SEL = "[String(getSelection()), __n.every(e => e.isConnected), __n.map(e => e.textContent.trimEnd()).join()]"
def drawn(pg, text, t=6): return waits(pg, "[...document.querySelectorAll('#tmLog .tl')].some(e => e.textContent.trimEnd() === %s)" % json.dumps(text), text, t)

def start_page(br, s, init=''):
    pg = page(br, s.url, STILL + SENT + ACK + init); ready(pg); open_file(pg, 'app.ts')
    if ev(pg, "$('term').hidden"): key(pg, 'Alt+t', .4)
    return pg

def main(binary):
    home = project({'.zshrc': RC}); os.environ.update(ZDOTDIR=home, BEACON_TERM='zle'); os.environ.pop('HISTFILE', None)
    d = project({'app.ts': 'const a = 1\n'}); s = start(binary, d, cwd=REPO, home=home)
    with browser() as br:
        pg = start_page(br, s)
        if not check('0 the prompt', idle(pg, 15), log(pg)): return
        # 1 the selection holds: with the button down, then with it up
        fresh(pg); put(pg, "clear; seq 1 5; echo alpha one; echo beta two; sleep 1.5; seq 1 300; sleep 1.5; seq 1 9000"); key(pg, 'Enter'); sees(pg, 'beta two'); time.sleep(.3)
        a, b = line(pg, 'alpha one'), line(pg, 'beta two'); pg.evaluate("() => { window.__n = [...document.querySelectorAll('#tmLog .tl')].filter(e => /^(alpha one|beta two)/.test(e.textContent)); __ack = 0; }")
        drag(pg, a, b, up=False); was = ev(pg, SEL); ok = model(pg, '300'); time.sleep(.2); now = ev(pg, SEL)
        check('1 two lines selected, the button is down: output does not touch them', 'alpha one' in was[0] and 'beta two' in was[0] and now == was and now[1] and ok, (was, now, ok))
        check('1 and nothing is drawn meanwhile', not ev(pg, "document.getElementById('tmLog').textContent.includes('299')"))
        pg.mouse.up(); ok = model(pg, '9000', 12); time.sleep(.3); now = ev(pg, SEL); check('1 the button is up, the selection is there: a flood does not touch it either', now == was and now[1] and ok, (was, now, ok))
        check('1 the output is confirmed all the same', ev(pg, '__ack') > 0, ev(pg, '__ack')); check('1 the rows kept are not more than the limit', ev(pg, "tm.m.hist.length <= 1500 && document.querySelectorAll('#tmLog .v-r').length < 1600"))
        a = ev(pg, COPY); check('1 what is copied is what was selected', a == 'alpha one\nbeta two', repr(a))
        clear_pick(pg); ok = drawn(pg, '9000') and idle(pg); check('1 the selection is gone: the screen is drawn, at its end', ok and ev(pg, "(t => t.scrollHeight - t.scrollTop - t.clientHeight < 8)(document.getElementById('term'))"), log(pg)[-3:])
        fresh(pg); put(pg, "clear; echo top row; sleep 1.5; seq 1 300"); key(pg, 'Enter'); sees(pg, 'top row'); time.sleep(.3); a = line(pg, 'top row'); drag(pg, a, a); model(pg, '300'); clear_pick(pg)
        ok = drawn(pg, '300') and idle(pg); time.sleep(.2); check('1 a line at the very edge, where the browser scrolls a little by itself: the end is followed again', ok and ev(pg, "(t => t.scrollHeight - t.scrollTop - t.clientHeight < 8)(document.getElementById('term'))"), log(pg)[-3:])
        # typing with a selection: a click on a selection leaves the focus on the page
        run(pg, 'echo gamma'); pick(pg, 'gamma'); put_at = ev(pg, "document.activeElement === document.body"); pg.keyboard.type('echo typed'); ok = part(pg, '> echo typed', 3)
        check('1 typed with a selection there: goes to the shell, the selection is gone', put_at and ok and ev(pg, TERM) and ev(pg, "String(getSelection()) === ''"), log(pg)[-2:])
        run(pg, 'echo gamma'); pick(pg, 'gamma'); a = ru(pg, 'v', 'KeyV', ctrlKey=False, metaKey=True); check('1 Cmd+V with a selection there: the field takes the paste', not a and ev(pg, TERM), a)
        run(pg, 'echo gamma'); pick(pg, 'gamma'); sent(pg); key(pg, 'ArrowUp'); check('1 and a key that is not a character', sent(pg) == ['\x1b[A'] and part(pg, '> echo gamma', 3), log(pg)[-2:])
        # 2 the text of the model
        long = ''.join(chr(97 + i % 26) for i in range(200)); run(pg, 'printf "%s\\n" ' + long); a = pick(pg, long); check('2 a line of 200 characters wrapped by the width: one line', a == long and ev(pg, 'tm.m.cols') < 200, repr(a))
        run(pg, "printf 'tail   \\nnext      \\n'"); a, b = line(pg, 'tail'), line(pg, 'next'); drag(pg, a, b); a = ev(pg, COPY); check('2 no blanks at the ends of lines', a == 'tail\nnext', repr(a))
        run(pg, "printf 'x \\uE0A0 main \\UF0001 y\\n'"); a = pick(pg, 'x ⎇ main • y'); check('2 the icons are those of the program', a == 'x \ue0a0 main \U000f0001 y', repr(a))
        run(pg, "echo 'Привет, 😀 мир 日本 é'"); a = pick(pg, 'Привет, 😀 мир 日本 é'); check('2 emoji, wide characters, Cyrillic', a == 'Привет, 😀 мир 日本 é', repr(a))
        n = ev(pg, 'tm.m.cols'); t = 'a' * (n - 2) + ' ' + '日' * 4; run(pg, "echo '%s'" % t); a = pick(pg, '日日日日', True); check('2 a wide character that did not fit: no blank of its own, the real one is there', a == t, repr(a))
        run(pg, "printf 'one\\n\\ntwo\\n'"); a, b = line(pg, 'one'), line(pg, 'two'); drag(pg, a, b); a = ev(pg, COPY); check('2 a blank line between stays', a == 'one\n\ntwo', repr(a))
        run(pg, "printf '\\e[32mgreen\\e[0m and \\e[1;31mred\\e[0m\\n'"); a = line(pg, 'green and red'); pg.mouse.dblclick(a[0] + 12, a[1]); time.sleep(.1); a = ev(pg, COPY).strip(); check('2 a part of a line: a word', a == 'green', repr(a))
        clear_pick(pg); a = ev(pg, COPY); check('2 nothing is selected: the browser does it as before', a.startswith('NATIVE'), repr(a))
        # 3 up in the past
        run(pg, 'seq 1 200'); fresh(pg); time.sleep(1); put(pg, 'sleep 1; seq 1 40; sleep 30'); key(pg, 'Enter'); waits(pg, BUSY, 'busy'); pg.evaluate("document.getElementById('term').scrollTop = 300"); time.sleep(.2)
        a = ev(pg, "document.getElementById('term').scrollTop"); model(pg, '40'); time.sleep(.3); b = ev(pg, "document.getElementById('term').scrollTop"); check('3 scrolled back: output does not move the reader', a == b == 300, (a, b))
        key(pg, 'x', .4); check('3 a key: the end again', ev(pg, "(t => t.scrollTop > 300 && t.scrollHeight - t.scrollTop - t.clientHeight < 8)(document.getElementById('term'))")); key(pg, 'Control+c'); idle(pg)
        # 4 a paste
        body = ''.join('%05d строка вставки, ещё немного текста\n' % i for i in range(4000)); body = body[:200000]; body = body[:body.rindex('\n') + 1]; f = os.path.join(d, 'pasted.txt')
        fresh(pg); put(pg, 'cat > pasted.txt'); key(pg, 'Enter'); waits(pg, BUSY, 'busy'); time.sleep(.3); paste(pg, body); want = body.encode(); end = time.time() + 20
        while time.time() < end and (not os.path.exists(f) or os.path.getsize(f) < len(want)): time.sleep(.2)
        key(pg, 'Control+d'); idle(pg); got = open(f, 'rb').read(); check('4 200 KB pasted into cat: every byte is there', got == want and len(want) > 200000, (len(got), len(want)))
        fresh(pg); paste(pg, 'echo p1\necho p2\x1b[201~\n'); part(pg, 'echo p2', 3); time.sleep(.4); l = [x.strip() for x in log(pg)]; a = ''.join(sent(pg))
        check('4 two lines wait in the line; the closing bracket inside the text is cut out', 'p1' not in l and 'p2' not in l and not ev(pg, BUSY) and a == '\x1b[200~echo p1\recho p2\r\x1b[201~', (l, repr(a)))
        key(pg, 'Control+c'); pg.close()
        # off a Mac: Ctrl+Shift+C
        pg = start_page(br, s, LINUX); idle(pg, 15); run(pg, 'echo delta'); pick(pg, 'delta')
        pg.evaluate("() => { document.execCommand = c => { window.__cmd = c; return true; }; }"); a = ru(pg, 'С', 'KeyC', ctrlKey=True, shiftKey=True); check('5 Linux: Ctrl+Shift+C copies, on a Russian layout too', a and ev(pg, 'window.__cmd') == 'copy', a); pg.close()
    stop(s)
    # the line of Beacon over a live zsh: the same view
    os.environ['BEACON_TERM'] = 'shell'; s = start(binary, d, cwd=REPO, home=home)
    with browser() as br:
        pg = start_page(br, s); term_ready(pg); term_run(pg, 'printf "%s  \\n" ' + long); a = pick(pg, long); check('6 BEACON_TERM=shell: the text of the model', a == long, repr(a))
        clear_pick(pg); pg.focus('#tmIn'); pg.keyboard.type('echo alpha one; sleep 1.5; seq 1 300'); key(pg, 'Enter'); drawn(pg, 'alpha one'); time.sleep(.3); a = line(pg, 'alpha one')
        pg.evaluate("() => { window.__n = [...document.querySelectorAll('#tmLog .tl')].filter(e => /^alpha one/.test(e.textContent)); }"); drag(pg, a, a); was = ev(pg, SEL); waits(pg, "tm.v.m.hist.concat(tm.v.m.rows).some(r => tm.v.m.text(r) === '300')", '300'); time.sleep(.3); now = ev(pg, SEL)
        check('6 and the selection holds', 'alpha one' in was[0] and was == now, (was, now)); clear_pick(pg); check('6 and then all is drawn', drawn(pg, '300')); pg.close()
    stop(s)

if __name__ == '__main__':
    main(sys.argv[1] if len(sys.argv) > 1 else build()); done()
