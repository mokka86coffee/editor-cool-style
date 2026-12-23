# Р63: no timer of the page runs idle. The focus timer ticks only while it runs, the green line only while it is seen (not under the git screen, not in a
# hidden tab, not under tall code, not in a narrow window) and is back at once; meetings wait for their next threshold; «fetch · N мин назад» only on screen.
# Counted by meter/probe.js: callbacks of setInterval by delay (85: the line, 1000: the focus timer, 15000: meetings, 20000: the fetch label).
#   python3 .claude/tests/idle_timers.py        (about 2.5 minutes; IDLE=20 for the numbers of the scenario document)
import json
from beacon_test import *

IDLE = float(os.environ.get('IDLE', 6))
PROBE = open(os.path.join(os.path.dirname(os.path.abspath(__file__)), 'meter', 'probe.js'), encoding='utf-8').read()
CLOCK = """;(() => { const R = Date; let off = 0;
  window.__at = (h, m, s) => { const d = new R(); d.setHours(h, m, s || 0, 0); off = d - R.now(); };
  class D extends R { constructor(...a) { if (a.length) super(...a); else super(R.now() + off); } static now() { return R.now() + off; } }
  window.Date = D; })()"""
def ticks(fr, sec):
    """how many times each setInterval of the page fired in sec seconds: {delay: n}"""
    fr.evaluate('__m.take()'); time.sleep(sec); o = {}
    for k, n in fr.evaluate('__m.take()')['timer'].items():
        kind, _, ms = k.split(' ')
        if kind == 'setInterval': o[int(ms[:-2])] = o.get(int(ms[:-2]), 0) + n
    return o
def hidden(pg, on):
    pg.evaluate("""on => { if (on) Object.defineProperty(document, 'hidden', { get: () => true, configurable: true }); else delete document.hidden;
      document.dispatchEvent(new Event('visibilitychange')); }""", on)
LINE = "document.getElementById('wake')"
def alive(pg, t=1.5):
    """the line is shown and changes"""
    if not waits(pg, f"!{LINE}.hidden", 'the line', t): return False
    s = pg.evaluate(LINE + '.textContent'); return waits(pg, f"{LINE}.textContent !== {json.dumps(s)}", 'another picture', max(t, 9))   # a phrase stands still for up to 8 s

binary = build(); proj = project({'a.ts': 'export const a = 1;\n'}, git=True); far = os.path.join(TMP, 'far.git')
for a in (['clone', '-q', '--bare', proj, far], ['-C', proj, 'remote', 'add', 'origin', far]): subprocess.run(['git', *a], check=True, capture_output=True)
srv = start(binary, proj)
with browser() as br:
    pg = page(br, srv.url, init=PROBE); ready(pg); open_file(pg, 'a.ts'); time.sleep(1.5)
    t = ticks(pg, IDLE); print('   file open:', t)
    check('the focus timer is off: it does not tick', t.get(1000, 0) == 0, t); check('the line is seen: it runs at its pace', t.get(85, 0) > IDLE * 5, t)
    check('the line is shown and changes', alive(pg))

    key(pg, 'Alt+g'); wait(pg, "!$('gitView').hidden", 'git'); time.sleep(1)
    t = ticks(pg, IDLE); print('   git screen:', t)
    check('git screen: the line and the focus timer do not tick', not t.get(85) and not t.get(1000), t); check('git screen: the line is hidden', pg.evaluate(LINE + '.hidden'))
    pg.evaluate('gitToggle(false)'); check('git screen closed: the line is back and changes', alive(pg))

    hidden(pg, True); time.sleep(.5); t = ticks(pg, IDLE); print('   hidden tab:', t)
    check('hidden tab: the line and the focus timer do not tick', not t.get(85) and not t.get(1000), t)
    hidden(pg, False); check('the tab is back: the line changes', alive(pg))

    pg.focus('#ta')
    for i in (1, 2):                                                          # a short file: the field's own height stays the same, only the setting changes
        key(pg, 'Meta+e', .5); t = ticks(pg, 1.5); check(f'code size {i}: the line is hidden and does not tick', pg.evaluate(LINE + '.hidden') and not t.get(85), t)
    key(pg, 'Meta+e'); check('the first size again: the line is back', alive(pg))
    pg.set_viewport_size({'width': 800, 'height': 900}); time.sleep(1.5); t = ticks(pg, 1.5)
    check('narrow window: the line is hidden and does not tick', pg.evaluate(LINE + '.hidden') and not t.get(85), t)
    pg.set_viewport_size({'width': 1440, 'height': 900}); check('wide again: the line is back', alive(pg, 5))

    pg.evaluate('pomoToggle()'); a = pg.evaluate("$('pomoBtn').textContent"); t = ticks(pg, 3.2)
    check('the focus timer runs: ticks once a second, the label moves', 2 <= t.get(1000, 0) <= 4 and pg.evaluate("$('pomoBtn').textContent") != a, t)
    pg.evaluate('pomoToggle()'); time.sleep(1.1); t = ticks(pg, 2.5); check('the focus timer stopped: no ticks', not t.get(1000), t)
    check('no errors in the console', not pg.errs, pg.errs); pg.context.close()

    # the end of the focus comes in a hidden tab too
    pg = page(br, srv.url, init=PROBE + ";if (!localStorage.getItem('beacon-pomo')) localStorage.setItem('beacon-pomo', JSON.stringify({ t0: Date.now() - 25 * 60e3 + 12e3, rest: 0 }))")
    ready(pg); check('a kept focus goes on after a load', pg.evaluate("pomo && !pomo.rest && $('pomoBtn').className === 'cap run'")); hidden(pg, True); t = ticks(pg, 4)
    check('hidden tab, the focus runs: no ticks every second', not t.get(1000), t)
    check('hidden tab: the focus ends in its time', waits(pg, 'pomo && pomo.rest === 1', 'the break', 14))
    hidden(pg, False); check('back: the label tells the break', waits(pg, "/^перерыв/.test($('pomoBtn').textContent)", 'label', 1)); check('no errors in the console', not pg.errs, pg.errs); pg.context.close()

    # meetings: by the clock of the page
    pg = page(br, srv.url, init=PROBE + CLOCK); ready(pg); wait(pg, 'mt.loaded', 'the list'); btn = "$('meetBtn')"
    def meet(at):
        pg.evaluate("at => { meets = [{ at, title: 'созвон', day: dayKey() }]; meetTick(); }", at); return pg.evaluate("$('meetBtn').textContent")
    pg.evaluate('__at(13, 54, 55)'); s = meet('14:00')
    check('6 minutes before: only the count', s == 'встречи · 1', s); check('5 minutes before: the reminder', waits(pg, btn + ".textContent === 'встреча через 5 мин'", 'soon', 8), pg.evaluate("$('meetBtn').textContent"))
    pg.evaluate('__at(13, 55, 56)'); meet('14:00'); check('a minute later: 4 minutes', waits(pg, btn + ".textContent === 'встреча через 4 мин'", '4', 8))
    pg.evaluate('__at(13, 59, 56)'); meet('14:00'); check('the start: «встреча сейчас»', waits(pg, btn + ".textContent === 'встреча сейчас'", 'now', 8))
    pg.evaluate("document.title = 'x'"); check('the mark in the title comes back during a meeting', waits(pg, "document.title[0] === '◉'", 'title', 17))
    pg.evaluate('__at(14, 4, 56)'); meet('14:00'); check('5 minutes after the start: the count again', waits(pg, btn + ".textContent === 'встречи · 1'", 'count', 8))
    pg.evaluate('__at(14, 29, 56)'); meet('14:00'); check('half an hour after: done', waits(pg, btn + ".textContent === 'встречи'", 'done', 8))
    pg.evaluate('__at(13, 29, 56)'); meet('15:00'); check('90 minutes before: the button blinks', waits(pg, btn + ".classList.contains('ping')", 'ping', 8))
    pg.evaluate('__at(23, 59, 56)'); meet('23:58'); check('midnight: the meetings of yesterday are gone', waits(pg, btn + ".textContent === 'встречи'", 'midnight', 8), pg.evaluate("$('meetBtn').textContent"))
    pg.evaluate('__at(14, 9, 56)'); pg.evaluate("meets = []; meetTick(); wOpen('meet')"); q = "document.querySelector('#wPop .slots button')"
    pg.evaluate('__at(14, 29, 57); wPaint()'); check('the open window: the slots follow the clock', waits(pg, "document.querySelectorAll('#wPop .slots button')[0].textContent === '14:30'", 'slots', 17)); pg.evaluate('wClose()')
    # the machine slept: the clock jumps, the timers know nothing. Meanwhile the closed git screen is counted
    key(pg, 'Alt+g'); wait(pg, lambda s: any('/git' in f.url for f in pg.frames), 'the frame'); time.sleep(2); fr = next(f for f in pg.frames if '/git' in f.url)
    F = "document.getElementById('fetchB').textContent"; check('git screen: the fetch went', waits(fr, F + " === 'fetch · только что'", 'fetch', 10), fr.evaluate(F))
    fr.evaluate("(d => __at(d.getHours(), d.getMinutes() + 3, d.getSeconds() + 5))(new Date())")
    check('git screen: the label tells the minutes', waits(fr, F + " === 'fetch · 3 мин назад'", 'label', 23), fr.evaluate(F))
    pg.evaluate('gitToggle(false)'); time.sleep(1.5); pg.evaluate('__at(13, 0, 0)'); meet('15:00'); time.sleep(21)   # 1.5: the focus back reads the list from the server
    fr.evaluate('__m.take()'); pg.evaluate('__at(14, 0, 30)')
    t = ticks(pg, 22); f = fr.evaluate('__m.take()')['timer']; print('   a meeting ahead, 22 s:', t, ' closed git screen:', f)
    check('a meeting is ahead: no tick of 15 s', not t.get(15000), t); check('the closed git screen: its label does not tick', not any('20000ms' in k for k in f), f)
    check('after a sleep of an hour: the reminder is there in a minute', waits(pg, 'meetSeen.st === 60', 'the 60 minutes', 62), pg.evaluate("$('meetBtn').textContent")); check('no errors in the console', not pg.errs, pg.errs)
stop(srv); done()
