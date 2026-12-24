#!/usr/bin/env python3
# Selecting, copying, pasting and the mouse of programs in the terminal ("Шаг 5" of the plan): a selection holds while output comes, what is copied is the text
# of the model, a reader who went up is not pulled down, a big paste arrives whole; a program that asked for the mouse gets its bytes, vim and less too.
#   python3 .claude/tests/term_mouse.py [binary]
# The clipboard of the system is never touched: the event "copy" is sent by the test and its data read from the event.
import json, os, signal, sys, tempfile, time
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from beacon_test import *
from term_zle import RC, STILL, SENT, BUSY, LOG, TERM, fresh, put, run, idle, sees, part, log, paste, sent, ru
from term_orphan import tree, alive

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

# The output waits for the test, not for a time: until_go(n) in a command holds it, go(n) lets it on. A slow machine may take any time to find and select a line.
GO = tempfile.mkdtemp(prefix='go-', dir=TMP)
def until_go(n): return f'until [ -e $GO/{n} ]; do sleep .05; done'
def go(n): open(os.path.join(GO, n), 'w').close()

def start_page(br, s, init=''):
    pg = page(br, s.url, STILL + SENT + ACK + init); ready(pg); open_file(pg, 'app.ts')
    if ev(pg, "$('term').hidden"): key(pg, 'Alt+t', .4)
    return pg

FRAMES = 'async () => { for (let i = 0; i < 4; i++) await new Promise(requestAnimationFrame); }'
MOUSE = "[tm.m.mouse, tm.m.sgr]"
ALT = "tm.m.alt && $('term').classList.contains('alt')"
WHERE = """(([x, y]) => { const r = tm.v.root.getBoundingClientRect(), w = document.querySelector('#term .tp').getBoundingClientRect().width / 100, h = document.querySelector('#tmLog .v-on').getBoundingClientRect().height, n = document.querySelectorAll('#tmLog .v-on').length;
  return [r.left + (x - .5) * w, r.bottom - (n - y + .5) * h]; })(%s)"""
def cell(pg, x, y): return ev(pg, WHERE % json.dumps([x, y]))          # the middle of a cell, counted from 1 as programs do
def prog(pg, modes, alt=True):
    """A program that asked for the mouse and only reads."""
    fresh(pg); put(pg, "stty -echo; printf '%s'; cat >/dev/null" % (('\\e[?1049h\\e[H' if alt else '') + 'программа\\r\\n' + modes)); key(pg, 'Enter'); waits(pg, BUSY, 'busy'); waits(pg, ALT if alt else "tm.busy", 'the program', 4); time.sleep(.5); pg.evaluate(FRAMES); sent(pg)
def leave(pg): key(pg, 'Control+c', .2); idle(pg); time.sleep(.3)
def told(pg): time.sleep(.12); return sent(pg)
def wheel(pg, dy, **o): pg.evaluate("([dy, o]) => document.querySelector('#tmLog .v-on').dispatchEvent(new WheelEvent('wheel', { deltaY: dy, bubbles: true, cancelable: true, clientX: innerWidth - 200, clientY: 60, ...o }))", [dy, o])
def drawing(pg, word): pg.evaluate("s => tm.v.feed('\\x1b[4;1H' + s)", word); pg.evaluate(FRAMES); return ev(pg, "$('tmLog').textContent.includes('%s')" % word)

def notes(pg, br, s):
    """What the review of selecting has found."""
    fresh(pg); run(pg, 'echo gamma')
    down = "o => document.querySelector('#tmLog .tl').dispatchEvent(new MouseEvent('mousedown', { button: 0, buttons: 1, bubbles: true, cancelable: true, ...o }))"
    pg.evaluate(down, {'ctrlKey': True}); pg.evaluate("document.querySelector('#tmLog .tl').dispatchEvent(new MouseEvent('contextmenu', { bubbles: true, cancelable: true }))"); check('7 Ctrl+click with a menu that ate mouseup: drawing goes on', drawing(pg, 'menu'))
    pg.evaluate("dispatchEvent(new MouseEvent('mouseup'))"); pg.evaluate(down, {}); b = line(pg, 'gamma') or [900, 40]; pg.mouse.move(b[0] + 5, b[1] + 3); pg.mouse.move(b[0] + 9, b[1] + 3); check('7 mouseup lost: the next move without a button ends the wait', drawing(pg, 'lost')); pg.evaluate("dispatchEvent(new MouseEvent('mouseup'))")
    run(pg, 'echo gamma'); pick(pg, 'gamma'); a = line(pg, 'gamma'); pg.mouse.click(a[0] + 12, a[1]); time.sleep(.1); check('7 a click inside the selection: the field has the focus', ev(pg, TERM) and ev(pg, "String(getSelection()) === ''"), ev(pg, 'document.activeElement.id'))
    pg.focus('#ta'); key(pg, 'Alt+a', .5); n = ev(pg, 'pocket.cards.length'); time.sleep(1.5); run(pg, 'echo gamma'); pick(pg, 'gamma'); c = ev(pg, "(r => [r.left + r.width / 2, r.bottom - 8])(pocket.cards[0].el.getBoundingClientRect())"); pg.mouse.move(*c); time.sleep(.2); sent(pg); on = ev(pg, 'tm.v.picked() && pocket.hov === pocket.cards[0]'); key(pg, 'Backspace', .4)
    a = (on, n, ev(pg, 'pocket.cards.length'), sent(pg)); check('7 Backspace over a card of the pocket, text selected in the terminal: the card goes, zsh gets nothing', a == (True, 1, 0, []), a); clear_pick(pg)
    LOOK = """() => { const c = document.createElement('canvas').getContext('2d', { willReadFrequently: true }), rgb = (...l) => { c.fillStyle = '#0b110d'; c.fillRect(0, 0, 1, 1); for (const x of l) { c.fillStyle = x; c.fillRect(0, 0, 1, 1); } return [...c.getImageData(0, 0, 1, 1).data].slice(0, 3); };
      const lum = p => p.map(v => (v /= 255) <= .03928 ? v / 12.92 : ((v + .055) / 1.055) ** 2.4).reduce((s, v, i) => s + v * [.2126, .7152, .0722][i], 0);
      return [...document.querySelectorAll('#tmLog .tl')].filter(e => /^sel-/.test(e.textContent)).map(e => { const t = e.querySelector('.v-r > span') || e.querySelector('.v-r'), k = getComputedStyle(t, '::selection'), own = getComputedStyle(t), b = rgb(own.backgroundColor, k.backgroundColor), f = lum(rgb(own.backgroundColor, k.backgroundColor, k.color)), g = lum(b); return [e.textContent.trim(), +((Math.max(f, g) + .05) / (Math.min(f, g) + .05)).toFixed(1), k.color]; }); }"""
    run(pg, "for c in 0 90 2 34 31 32 '30;42' 7 '37;41'; do printf \"\\e[${c}msel-$c\\e[0m\\n\"; done"); a = pg.evaluate(LOOK); check('7 a selected character is readable in any colour (contrast 4.5)', len(a) == 9 and all(x[1] >= 4.5 for x in a), a)
    # a coloured character keeps its colour, a cell with a background its background
    HUES = """() => { const c = document.createElement('canvas').getContext('2d', { willReadFrequently: true }), rgb = (...l) => { c.fillStyle = '#0b110d'; c.fillRect(0, 0, 1, 1); for (const x of l) { c.fillStyle = x; c.fillRect(0, 0, 1, 1); } return [...c.getImageData(0, 0, 1, 1).data].slice(0, 3); };
      const sat = p => Math.max(...p) - Math.min(...p), hue = p => Math.atan2(Math.sqrt(3) * (p[1] - p[2]), 2 * p[0] - p[1] - p[2]) * 180 / Math.PI, turn = (p, q) => { const d = Math.abs(hue(p) - hue(q)); return Math.round(Math.min(d, 360 - d)); };
      const lum = p => p.map(v => (v /= 255) <= .03928 ? v / 12.92 : ((v + .055) / 1.055) ** 2.4).reduce((s, v, i) => s + v * [.2126, .7152, .0722][i], 0);
      return [...document.querySelectorAll('#tmLog .tl')].filter(e => /^hue-/.test(e.textContent)).map(e => { const t = e.querySelector('.v-r > span') || e.querySelector('.v-r'), own = getComputedStyle(t), k = getComputedStyle(t, '::selection'), plate = rgb(own.backgroundColor, k.backgroundColor), f = rgb(own.backgroundColor, k.backgroundColor, k.color), [x, y] = [lum(plate), lum(f)].sort((a, b) => b - a);
        const v = n => own.getPropertyValue(n).trim(), vs = (n, p) => v(n) ? [turn(p, rgb(v(n))), +(sat(p) / sat(rgb(v(n)))).toFixed(2)] : null; return { n: e.textContent.trim().slice(4), contrast: +((x + .05) / (y + .05)).toFixed(2), text: vs('--c', f), plate: vs('--b', plate), rgb: plate }; }); }"""
    codes = ['0', '90', '2', '31', '32', '33', '34', '35', '36', '2;31', '38;5;208', '38;5;240', '30;42', '37;41', '30;43', '41', '7', '7;31', '38;5;16;48;5;220', '38;5;250;48;5;24']
    fresh(pg); run(pg, "for c in %s; do printf \"\\e[${c}mhue-$c\\e[0m\\n\"; done" % ' '.join("'%s'" % c for c in codes)); a = {x['n']: x for x in pg.evaluate(HUES)}
    check('7 selected: readable, whatever the colours (contrast 4.5)', len(a) == len(codes) and all(x['contrast'] >= 4.5 for x in a.values()), [(n, x['contrast']) for n, x in a.items()])
    b = {n: a[n]['text'] for n in ('31', '32', '33', '34', '35', '36', '2;31', '38;5;208')}; check('7 selected: red stays red, blue stays blue', all(h <= 15 and k >= .7 for h, k in b.values()), b)
    b = {n: a[n]['plate'] + [a[n]['rgb']] for n in ('30;42', '37;41', '30;43', '41', '7;31', '38;5;16;48;5;220')}; own = a['0']['rgb']; check('7 selected: PASS and FAIL keep their plates, each unlike the selection', all(h <= 20 and k >= .4 and sum(abs(x - y) for x, y in zip(c, own)) > 60 for h, k, c in b.values()), (own, b))
    # a browser without oklch(from …): such a rule with var() would leave no plate at all, so they lie in @supports, and outside it is a plate of its own
    a = pg.evaluate("""() => { const out = []; const walk = (rules, sup) => { for (const r of rules) { if (r.selectorText && r.selectorText.includes('#term .tv') && r.selectorText.includes('::selection')) out.push([sup, r.selectorText, r.cssText]); else if (r.cssRules) walk(r.cssRules, sup || r instanceof CSSSupportsRule && r.conditionText.includes('oklch(from')); } };
      for (const x of document.styleSheets) { let l = []; try { l = x.cssRules; } catch (e) {} walk(l, false); } return out; }""")
    new = [x for x in a if 'oklch(from' in x[2]]; plain = [x for x in a if not x[0] and '.v-g' in x[1] and 'background' in x[2] and 'oklch(from' not in x[2]]; check('7 selected: oklch(from …) only inside @supports, a plain plate for .v-g outside', len(new) >= 3 and all(x[0] for x in new) and len(plain) >= 1, a)
    fresh(pg); run(pg, "for c in '8' '8;31' '8;31;42' '8;30;42' '8;7'; do printf \"\\e[${c}mhid-$c\\e[0m\\n\"; done")
    a = pg.evaluate("() => [...document.querySelectorAll('#tmLog .tl .v-hi')].filter(e => /^hid-/.test(e.textContent)).map(e => [e.textContent, getComputedStyle(e, '::selection').color])"); check('7 selected: hidden text (ESC[8m) stays hidden, on a background too', len(a) == 5 and all(c == 'rgba(0, 0, 0, 0)' for _, c in a), a)

def programs(pg, s):
    R = '\x1b[<%d;%d;%d%s'
    # a press, a release, a drag, the wheel: SGR
    prog(pg, '\\e[?1002h\\e[?1006h'); check('8 the model knows the modes', ev(pg, MOUSE) == [1002, True], ev(pg, MOUSE)); pg.focus('#ta')
    pg.mouse.move(*cell(pg, 7, 3)); a = told(pg); pg.mouse.down(); b = told(pg); c = drawing(pg, 'живое'); pg.mouse.up(); d = told(pg)
    check('8 SGR: moving sends nothing, a press and a release do, in cells', (a, b, d) == ([], [R % (0, 7, 3, 'M')], [R % (0, 7, 3, 'm')]), (a, b, d)); check('8 the button is down: drawing does not wait', c); check('8 the field has the focus', ev(pg, TERM))
    x, y = cell(pg, 5, 5); pg.mouse.move(x, y); pg.mouse.down(); pg.mouse.move(x + 1, y); pg.mouse.move(x + 1.5, y + 1); pg.mouse.move(*cell(pg, 6, 5)); pg.mouse.move(*cell(pg, 6, 6)); pg.mouse.move(5, 890); pg.mouse.up(); a = told(pg); n = ev(pg, 'tm.m.rows.length')
    check('8 a drag: once a cell, out of the panel the edge', a == [R % (0, 5, 5, 'M'), R % (32, 6, 5, 'M'), R % (32, 6, 6, 'M'), R % (32, 1, n, 'M'), R % (0, 1, n, 'm')], a); check('8 and nothing is selected', ev(pg, "String(getSelection()) === '' && !tm.v.picked()"))
    pg.mouse.move(*cell(pg, 7, 3)); pg.mouse.click(*cell(pg, 7, 3), button='right'); a = told(pg); pg.keyboard.down('Shift'); pg.keyboard.down('Control'); pg.mouse.down(button='middle'); pg.mouse.up(button='middle'); pg.keyboard.up('Control'); pg.keyboard.up('Shift'); b = [x for x in told(pg) if '<' in x]
    check('8 the right button; the middle one with Shift and Ctrl', a == [R % (2, 7, 3, 'M'), R % (2, 7, 3, 'm')] and b == [R % (21, 7, 3, 'M'), R % (21, 7, 3, 'm')], (a, b))
    pg.mouse.wheel(0, 120); a = told(pg); pg.mouse.wheel(0, -120); b = told(pg); check('8 the wheel: one report a click', (a, b) == ([R % (65, 7, 3, 'M')], [R % (64, 7, 3, 'M')]), (a, b))
    # a menu that eats mouseup
    pg.mouse.down(); told(pg); pg.evaluate("document.querySelector('#tmLog .tl').dispatchEvent(new MouseEvent('mousemove', { buttons: 0, bubbles: true, clientX: 1, clientY: 1 }))"); a = told(pg); pg.mouse.up(); b = told(pg); check('8 mouseup lost: released at the next move, once', len(a) == 1 and a[0].endswith('m') and b == [], (a, b))
    # Option: the browser selects
    pg.evaluate("tm.v.feed('\\x1b[2;1Hвыделить меня')"); pg.evaluate(FRAMES); pg.keyboard.down('Alt'); a = line(pg, 'выделить меня'); drag(pg, a, a); pg.mouse.wheel(0, 120); pg.keyboard.up('Alt'); b = ev(pg, COPY); a = told(pg); check('8 with Option the mouse is not for the program: selected and copied', a == [] and b == 'выделить меня', (a, b))
    pg.mouse.click(*cell(pg, 7, 3)); a = told(pg); check('8 a click after it goes to the program, the selection is gone', a == [R % (0, 7, 3, 'M'), R % (0, 7, 3, 'm')] and drawing(pg, 'снова') and not ev(pg, 'tm.v.picked()'), a)
    leave(pg); a = ev(pg, MOUSE); run(pg, 'echo gamma'); b = pick(pg, 'gamma'); check('8 the program has ended and left the modes on: the mouse is ours', a == [0, False] and b == 'gamma', (a, b)); clear_pick(pg)
    # ?1000 only, ?1003, the prior coding
    prog(pg, '\\e[?1000h'); pg.mouse.move(*cell(pg, 7, 3)); pg.mouse.down(); pg.mouse.move(*cell(pg, 9, 3)); pg.mouse.up(); a = told(pg); check('8 ?1000 without ?1006: three bytes, no drag, a release is 3', a == ['\x1b[M' + chr(32) + chr(39) + chr(35), '\x1b[M' + chr(35) + chr(41) + chr(35)], a)
    n = ev(pg, 'tm.m.cols'); pg.mouse.click(*cell(pg, n, 3)); a = told(pg); check('8 a column these bytes cannot say: nothing goes', n < 96 or a == [], (n, a)); leave(pg)
    prog(pg, '\\e[?1003h\\e[?1006h'); pg.mouse.move(*cell(pg, 7, 3)); told(pg); pg.mouse.move(*cell(pg, 8, 3)); a = told(pg); pg.mouse.move(100, 500); b = told(pg); check('8 ?1003: any move over the panel, none outside it', a == [R % (35, 8, 3, 'M')] and b == [], (a, b)); leave(pg)
    # the main screen (fzf --height): rows are counted from the bottom, the past above is ours
    run(pg, 'seq 1 60'); fresh(pg); prog(pg, '\\e[?1000h\\e[?1006h', alt=False); y = ev(pg, 'tm.m.cursor().y'); pg.mouse.click(*cell(pg, 4, y)); a = told(pg); check('8 the main screen: the same cells', a == [R % (0, 4, y, 'M'), R % (0, 4, y, 'm')], (a, y)); leave(pg)

def scrolling(pg, s):
    run(pg, 'seq 1 200'); r = ev(pg, "(t => t.getBoundingClientRect().left + 40)($('term'))"); pg.mouse.move(r, 60); sent(pg); pg.mouse.wheel(0, -200); time.sleep(.5); a = ev(pg, "(t => t.scrollHeight - t.scrollTop - t.clientHeight)($('term'))"); b = sent(pg); check('9 the main screen: the wheel scrolls the past, zsh gets nothing', a > 100 and b == [], (a, b)); ev(pg, 'tm.v.bottom()')
    top = lambda: ev(pg, 'tm.m.text(tm.m.rows[0])')
    fresh(pg); put(pg, 'less lines.txt'); key(pg, 'Enter'); waits(pg, ALT, 'less', 5); time.sleep(.5); pg.mouse.move(*cell(pg, 5, 5)); a = top(); sent(pg); pg.mouse.wheel(0, 120); time.sleep(.4); b, k = top(), sent(pg); pg.mouse.wheel(0, -120); time.sleep(.4); c = top()
    check('9 less: a click of the wheel is three lines, down and up', (a, b, c) == ('line 1', 'line 4', 'line 1') and k == ['\x1bOB' * 3], (a, b, c, k)); sent(pg)
    for i in range(20): wheel(pg, 4)
    time.sleep(.3); a, k = top(), ''.join(sent(pg)); h = ev(pg, "document.querySelector('#tmLog .v-on').getBoundingClientRect().height"); check('9 a trackpad: 80 pixels by 4 are as many lines as fit in them', k.count('\x1bOB') == int(80 / h) and a == 'line %d' % (1 + int(80 / h)), (a, k, h))
    wheel(pg, 9000); time.sleep(.1); k = ''.join(sent(pg)); check('9 a wild jump: a screen at most', 0 < k.count('\x1bOB') <= ev(pg, 'tm.m.rows.length'), k.count('\x1bOB')); wheel(pg, 100, ctrlKey=True); check('9 a pinch (Ctrl) is for the browser', told(pg) == [])
    key(pg, 'q'); idle(pg); prog(pg, ''); pg.mouse.move(*cell(pg, 5, 5)); pg.mouse.wheel(0, -120); a = told(pg); check('9 without ?1 the arrows are ESC [ A', a == ['\x1b[A' * 3], a); leave(pg)
    # the wheel with something selected: what goes to the program lets go of the selection first, or it would scroll unseen
    SHOWN = "[tm.v.picked(), document.querySelector('#tmLog .v-on').textContent.trimEnd(), tm.m.text(tm.m.rows[0])]"
    run(pg, 'seq 1 200'); pick(pg, '199'); sent(pg); pg.mouse.wheel(0, -200); time.sleep(.5); a = ev(pg, "[tm.v.picked(), String(getSelection()).trim(), (t => t.scrollHeight - t.scrollTop - t.clientHeight > 100)($('term'))]"); b = sent(pg); check('9 the main screen, a line selected: the wheel scrolls the past and leaves the selection', a == [True, '199', True] and b == [], (a, b)); clear_pick(pg); ev(pg, 'tm.v.bottom()')
    fresh(pg); put(pg, 'less lines.txt'); key(pg, 'Enter'); waits(pg, ALT, 'less', 5); time.sleep(.5); pick(pg, 'line 3'); was = ev(pg, 'tm.v.picked()'); wheel(pg, 100, ctrlKey=True); was = was and ev(pg, 'tm.v.picked()'); pg.mouse.wheel(0, 120); time.sleep(.5); a = ev(pg, SHOWN); check('9 less, a line selected: the wheel lets it go and the screen follows', was and a == [False, 'line 4', 'line 4'], (was, a)); clear_pick(pg); key(pg, 'q'); idle(pg)
    fresh(pg); put(pg, "vim -u NONE -N -i NONE -c 'set mouse=a' lines.txt"); key(pg, 'Enter'); waits(pg, ALT, 'vim', 6); time.sleep(.9); pg.keyboard.down('Alt'); pick(pg, 'line 3'); pg.mouse.wheel(0, 120); time.sleep(.2); was = ev(pg, 'tm.v.picked()'); pg.keyboard.up('Alt'); pg.mouse.wheel(0, 120); time.sleep(.5); a = ev(pg, SHOWN)
    check('9 vim with the mouse, selected with Option: the same; the wheel with Option leaves it', was and a == [False, 'line 4', 'line 4'], (was, a)); clear_pick(pg); key(pg, 'Escape'); pg.keyboard.type(':q!\r'); idle(pg)
    # vim: with the mouse, then without
    fresh(pg); put(pg, "vim -u NONE -N -i NONE -c 'set mouse=a' lines.txt"); key(pg, 'Enter'); waits(pg, ALT, 'vim', 6); time.sleep(.9); a = ev(pg, MOUSE); check('9 vim has asked for the mouse, in SGR', a[0] in (1000, 1002, 1003) and a[1], a)
    pg.mouse.click(*cell(pg, 4, 6)); time.sleep(.4); a = ev(pg, '(c => [c.x, c.y])(tm.m.cursor())'); check('9 vim: a click puts the cursor there', a == [3, 5], a)
    pg.mouse.wheel(0, 120); time.sleep(.4); a = top(); check('9 vim: the wheel scrolls', a == 'line 4', a)
    v = [p for p, c in alive(tree(s.p.pid)).items() if 'vim' in c]; 
    for p in v: os.kill(p, signal.SIGKILL)
    idle(pg); time.sleep(.4); a = ev(pg, MOUSE); run(pg, 'echo gamma'); b = pick(pg, 'gamma'); check('9 vim killed with -9: the mouse is ours again', len(v) >= 1 and a == [0, False] and b == 'gamma', (v, a, b)); clear_pick(pg)
    fresh(pg); put(pg, "vim -u NONE -N -i NONE -c 'set mouse=' lines.txt"); key(pg, 'Enter'); waits(pg, ALT, 'vim', 6); time.sleep(.9); pg.mouse.move(*cell(pg, 5, 5)); pg.mouse.wheel(0, 120); time.sleep(.4); a = ev(pg, 'tm.m.cursor().y'); check('9 vim without the mouse: the wheel moves by arrows', a == 3, a); key(pg, 'Escape'); pg.keyboard.type(':q!\r'); idle(pg)

def main(binary):
    home = project({'.zshrc': RC}); os.environ.update(ZDOTDIR=home, BEACON_TERM='zle', GO=GO); os.environ.pop('HISTFILE', None)
    d = project({'app.ts': 'const a = 1\n', 'lines.txt': ''.join('line %d\n' % i for i in range(1, 301))}); s = start(binary, d, cwd=REPO, home=home)
    with browser() as br:
        pg = start_page(br, s)
        if not check('0 the prompt', idle(pg, 15), log(pg)): return
        # 1 the selection holds: with the button down, then with it up
        fresh(pg); put(pg, f"clear; seq 1 5; echo alpha one; echo beta two; {until_go('a')}; seq 1 300; {until_go('b')}; seq 1 9000"); key(pg, 'Enter'); sees(pg, 'beta two')
        a, b = line(pg, 'alpha one'), line(pg, 'beta two'); pg.evaluate("() => { window.__n = [...document.querySelectorAll('#tmLog .tl')].filter(e => /^(alpha one|beta two)/.test(e.textContent)); __ack = 0; }")
        drag(pg, a, b, up=False); was = ev(pg, SEL); go('a'); ok = model(pg, '300'); time.sleep(.2); now = ev(pg, SEL)
        check('1 two lines selected, the button is down: output does not touch them', 'alpha one' in was[0] and 'beta two' in was[0] and now == was and now[1] and ok, (was, now, ok))
        check('1 and nothing is drawn meanwhile', not ev(pg, "document.getElementById('tmLog').textContent.includes('299')"))
        pg.mouse.up(); go('b'); ok = model(pg, '9000', 12); time.sleep(.3); now = ev(pg, SEL); check('1 the button is up, the selection is there: a flood does not touch it either', now == was and now[1] and ok, (was, now, ok))
        check('1 the output is confirmed all the same', ev(pg, '__ack') > 0, ev(pg, '__ack')); check('1 the rows kept are not more than the limit', ev(pg, "tm.m.hist.length <= 1500 && document.querySelectorAll('#tmLog .v-r').length < 1600"))
        a = ev(pg, COPY); check('1 what is copied is what was selected', a == 'alpha one\nbeta two', repr(a))
        clear_pick(pg); ok = drawn(pg, '9000') and idle(pg); check('1 the selection is gone: the screen is drawn, at its end', ok and ev(pg, "(t => t.scrollHeight - t.scrollTop - t.clientHeight < 8)(document.getElementById('term'))"), log(pg)[-3:])
        fresh(pg); put(pg, f"clear; echo top row; {until_go('c')}; seq 1 300"); key(pg, 'Enter'); sees(pg, 'top row'); a = line(pg, 'top row'); drag(pg, a, a); go('c'); model(pg, '300'); clear_pick(pg)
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
        run(pg, 'seq 1 200'); fresh(pg); time.sleep(1); put(pg, until_go('d') + '; seq 1 40; sleep 30'); key(pg, 'Enter'); waits(pg, BUSY, 'busy'); pg.evaluate("document.getElementById('term').scrollTop = 300"); time.sleep(.2)
        a = ev(pg, "document.getElementById('term').scrollTop"); go('d'); model(pg, '40'); time.sleep(.3); b = ev(pg, "document.getElementById('term').scrollTop"); check('3 scrolled back: output does not move the reader', a == b == 300, (a, b))
        key(pg, 'x', .4); check('3 a key: the end again', ev(pg, "(t => t.scrollTop > 300 && t.scrollHeight - t.scrollTop - t.clientHeight < 8)(document.getElementById('term'))")); key(pg, 'Control+c'); idle(pg)
        # 4 a paste
        body = ''.join('%05d строка вставки, ещё немного текста\n' % i for i in range(4000)); body = body[:200000]; body = body[:body.rindex('\n') + 1]; f = os.path.join(d, 'pasted.txt')
        fresh(pg); put(pg, 'cat > pasted.txt'); key(pg, 'Enter'); waits(pg, BUSY, 'busy'); time.sleep(.3); paste(pg, body); want = body.encode(); end = time.time() + 20
        while time.time() < end and (not os.path.exists(f) or os.path.getsize(f) < len(want)): time.sleep(.2)
        key(pg, 'Control+d'); idle(pg); got = open(f, 'rb').read(); check('4 200 KB pasted into cat: every byte is there', got == want and len(want) > 200000, (len(got), len(want)))
        fresh(pg); paste(pg, 'echo p1\necho p2\x1b[201~\n'); part(pg, 'echo p2', 3); time.sleep(.4); l = [x.strip() for x in log(pg)]; a = ''.join(sent(pg))
        check('4 two lines wait in the line; the closing bracket inside the text is cut out', 'p1' not in l and 'p2' not in l and not ev(pg, BUSY) and a == '\x1b[200~echo p1\recho p2\r\x1b[201~', (l, repr(a)))
        key(pg, 'Control+c'); idle(pg)
        for f in (lambda: notes(pg, br, s), lambda: programs(pg, s), lambda: scrolling(pg, s)):
            try: f()
            except Exception as e:
                check('the scenario went to its end', False, repr(e)[:400]); pg.keyboard.up('Alt'); pg.mouse.up(); pg.focus('#tmIn')
                if ev(pg, 'tm.m.alt'): key(pg, 'Escape'); pg.keyboard.type(':q!\r'); key(pg, 'q')
                leave(pg)
        check('no errors on the page', not pg.errs, pg.errs); pg.close()
        # off a Mac: Ctrl+Shift+C
        pg = start_page(br, s, LINUX); idle(pg, 15); run(pg, 'echo delta'); pick(pg, 'delta')
        pg.evaluate("() => { document.execCommand = c => { window.__cmd = c; return true; }; }"); a = ru(pg, 'С', 'KeyC', ctrlKey=True, shiftKey=True); check('5 Linux: Ctrl+Shift+C copies, on a Russian layout too', a and ev(pg, 'window.__cmd') == 'copy', a)
        run(pg, 'echo delta'); pick(pg, 'delta'); a = ru(pg, 'Insert', 'Insert', shiftKey=True); check('5 Linux: Shift+Insert with a selection there: the field takes the paste', not a and ev(pg, TERM), a)
        prog(pg, '\\e[?1002h\\e[?1006h'); pg.evaluate("tm.v.feed('\\x1b[2;1Hвыделить меня')"); pg.evaluate(FRAMES); a = line(pg, 'выделить меня'); sent(pg); pg.keyboard.down('Shift'); drag(pg, a, a); pg.keyboard.up('Shift'); b = ev(pg, COPY); a = told(pg)
        check('5 Linux: Shift keeps the mouse from the program', a == [] and b == 'выделить меня', (a, b)); pg.keyboard.down('Alt'); pg.mouse.click(*cell(pg, 7, 3)); pg.keyboard.up('Alt'); a = [x for x in told(pg) if '<' in x]; check('5 Linux: Alt goes with the button', a == ['\x1b[<8;7;3M', '\x1b[<8;7;3m'], a); leave(pg); pg.close()
    stop(s)
    # the line of Beacon over a live zsh: the same view
    os.environ['BEACON_TERM'] = 'shell'; s = start(binary, d, cwd=REPO, home=home)
    with browser() as br:
        pg = start_page(br, s); term_ready(pg); term_run(pg, 'printf "%s  \\n" ' + long); a = pick(pg, long); check('6 BEACON_TERM=shell: the text of the model', a == long, repr(a))
        clear_pick(pg); n = ev(pg, 'tm.v.m.cols'); t = ('0123456789' * 30)[:n - 2]; term_run(pg, 'clear; echo ' + t + '; echo next'); ev(pg, 'tm.v.resize(tm.v.m.cols - 10, tm.v.m.rows.length)'); pg.evaluate(FRAMES); drag(pg, line(pg, t[:n - 10]), line(pg, 'next')); a = ev(pg, COPY); check('6 the panel became narrower: the copy has no characters cut off on the right', a == t[:n - 10] + '\nnext', (a, n)); clear_pick(pg); ev(pg, 'tm.v.resize(tm.v.m.cols + 10, tm.v.m.rows.length)')
        term_run(pg, "printf '\\e[?1000h\\e[?1006h'; sleep .5", end=False); time.sleep(.3); a = ev(pg, 'typeof tm.zle + !!tm.zle'); term_run(pg, 'echo gamma'); a = pick(pg, 'gamma'); check('6 no mouse of programs here', a == 'gamma', a)
        clear_pick(pg); pg.focus('#tmIn'); pg.keyboard.type(f"echo alpha one; {until_go('e')}; seq 1 300"); key(pg, 'Enter'); drawn(pg, 'alpha one'); a = line(pg, 'alpha one')
        pg.evaluate("() => { window.__n = [...document.querySelectorAll('#tmLog .tl')].filter(e => /^alpha one/.test(e.textContent)); }"); drag(pg, a, a); was = ev(pg, SEL); go('e'); waits(pg, "tm.v.m.hist.concat(tm.v.m.rows).some(r => tm.v.m.text(r) === '300')", '300'); time.sleep(.3); now = ev(pg, SEL)
        check('6 and the selection holds', 'alpha one' in was[0] and was == now, (was, now)); clear_pick(pg); check('6 and then all is drawn', drawn(pg, '300')); pg.close()
    stop(s)

if __name__ == '__main__':
    main(sys.argv[1] if len(sys.argv) > 1 else build()); done()
