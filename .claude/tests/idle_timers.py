# Р63: no timer of the page runs idle. The focus timer ticks only while it runs, the green line only while it is seen (not under the git screen, not in a
# hidden tab, not under tall code, not in a narrow window) and is back at once; meetings wait for their next threshold; «fetch · N мин назад» only on screen.
# Р64: the coins' turn (5.6 s) and the spin of a letter of the ring's name (4–8 s) wait too while the tab is hidden or git covers the scene, and keep their moment.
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
def turns(fr, sec):
    """calls of the timers of the coins and of the ring's name in sec seconds, by place; an alarm() is set in core.js, its steps of a minute are not theirs"""
    fr.evaluate('__m.take()'); time.sleep(sec); o = {}
    for k, n in fr.evaluate('__m.take()')['timer'].items():
        _, at, ms = k.split(' ')
        if 'scene/strip.js' in at or 'scene/ringname.js' in at or at.startswith('core.js') and int(ms[:-2]) <= 8000: o[k] = n
    return o
def hidden(pg, on):
    pg.evaluate("""on => { if (on) Object.defineProperty(document, 'hidden', { get: () => true, configurable: true }); else delete document.hidden;
      document.dispatchEvent(new Event('visibilitychange')); }""", on)
LINE = "document.getElementById('wake')"
def alive(pg, t=1.5):
    """the line is shown and changes"""
    if not waits(pg, f"!{LINE}.hidden", 'the line', t): return False
    s = pg.evaluate(LINE + '.textContent'); return waits(pg, f"{LINE}.textContent !== {json.dumps(s)}", 'another picture', max(t, 9))   # a phrase stands still for up to 8 s

COIN = "[...document.querySelectorAll('#coins .cs')].findIndex(e => e.classList.contains('is-on'))"
SPIN = "!!document.querySelector('#ringName .rn-spin')"
def unseen(pg, what, off, on):
    """off() hides the scene, on() shows it: nothing of the coins and the name runs between, a turn whose time has passed comes at once, one whose time has not waits"""
    pg.evaluate('paintCoins()'); wait(pg, COIN + ' === coinI', 'the coin'); off(); time.sleep(1); i = pg.evaluate(COIN)
    t = turns(pg, max(IDLE, 10)); print(f'   {what}, coins and name:', t); check(f'{what}: the coins and the name do not tick', not t, t); check(f'{what}: the same coin', pg.evaluate(COIN) == i)
    pg.evaluate("window.__spun = 0; new MutationObserver(() => { if (document.querySelector('#ringName .rn-spin')) window.__spun = 1; }).observe($('ringName'), { childList: true })")
    on(); check(f'{what}, then back: the next coin at once', waits(pg, f'{COIN} === {(i + 1) % 4}', 'the next coin', 1.5)); check(f'{what}, then back: a letter spins at once', waits(pg, 'window.__spun === 1', 'the spin', 1.5))
    check(f'{what}, then back: the coins go on', waits(pg, f'{COIN} === {(i + 2) % 4}', 'one more', 7)); check(f'{what}, then back: the name goes on', waits(pg, '!' + SPIN, 'the end', 2) and waits(pg, SPIN, 'one more', 10))
    pg.evaluate('paintCoins()'); t0 = time.time(); i = pg.evaluate('coinI'); time.sleep(1); off(); time.sleep(1); on(); time.sleep(max(0, t0 + 4.5 - time.time()))
    check(f'{what} for a second: the coin stands its time', pg.evaluate(COIN) == i); check(f'{what} for a second: and changes in its time', waits(pg, f'{COIN} === {(i + 1) % 4}', 'in time', max(.1, t0 + 6.6 - time.time())))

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

    unseen(pg, 'hidden tab', lambda: hidden(pg, True), lambda: hidden(pg, False))
    unseen(pg, 'git screen', lambda: pg.evaluate('gitToggle(true)'), lambda: pg.evaluate('gitToggle(false)'))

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

    # a page loaded in a background tab: no frame comes there (kept back here till the return), and by the return the first coin's time has passed
    BACK = """;(() => { const raf = window.requestAnimationFrame, q = []; let hid = true; Object.defineProperty(document, 'hidden', { get: () => hid, configurable: true });
      window.requestAnimationFrame = f => hid ? (q.push(f), 0) : raf.call(window, f); window.__log = [];
      window.__show = () => { const on = () => [...document.querySelectorAll('#coins .cs')].flatMap((e, i) => e.classList.contains('is-on') ? [i] : []).join('+');
        new MutationObserver(() => { const s = on(); if (s !== __log[__log.length - 1]) __log.push(s); }).observe(document.getElementById('coins'), { subtree: true, attributes: true, attributeFilter: ['class'] });
        hid = false; for (const f of q.splice(0)) raf.call(window, f); document.dispatchEvent(new Event('visibilitychange')); }; })()"""
    pg = page(br, srv.url, init=PROBE + BACK); time.sleep(8); check('loaded in the background: no coin yet', pg.evaluate(COIN) == -1)
    pg.evaluate('__show()'); time.sleep(13); s = pg.evaluate('__log'); print('   loaded in the background, coins shown after the return:', s)
    check('loaded in the background, then back: one coin at a time', len(s) >= 3 and all(len(x) == 1 for x in s), s); check('no errors in the console', not pg.errs, pg.errs); pg.context.close()

    # meetings: by the clock of the page
    pg = page(br, srv.url, init=PROBE + CLOCK); ready(pg); wait(pg, 'mt.loaded', 'the list'); btn = "$('meetBtn')"
    def meet(at):
        pg.evaluate("at => { meets = [{ at, title: 'созвон', day: dayKey() }]; meetSave(); meetTick(); }", at); wait(pg, '!mt.saving && !mt.dirty', 'the save'); return pg.evaluate("$('meetBtn').textContent")
    pg.evaluate('__at(13, 54, 55)'); s = meet('14:00')
    check('6 minutes before: only the count', s == 'встречи · 1', s); check('5 minutes before: the reminder', waits(pg, btn + ".textContent === 'встреча через 5 мин'", 'soon', 8), pg.evaluate("$('meetBtn').textContent"))
    pg.evaluate('__at(13, 55, 56)'); meet('14:00'); check('a minute later: 4 minutes', waits(pg, btn + ".textContent === 'встреча через 4 мин'", '4', 8))
    pg.evaluate('__at(13, 59, 56)'); meet('14:00'); check('the start: «встреча сейчас»', waits(pg, btn + ".textContent === 'встреча сейчас'", 'now', 8))
    pg.evaluate("document.title = 'x'; __at(14, 0, 56); meetArm()"); check('the mark in the title comes back with the next minute', waits(pg, "document.title[0] === '◉'", 'title', 8))
    pg.evaluate('__at(14, 9, 56)'); meet('14:00'); check('10 minutes after the start: the count again', waits(pg, btn + ".textContent === 'встречи · 1'", 'count', 8))
    pg.evaluate('__at(14, 29, 56)'); meet('14:00'); check('half an hour after: it waits to be removed', waits(pg, "new Date().getMinutes() === 30 && " + btn + ".textContent === 'встречи · 1' && " + btn + ".classList.contains('soon')", 'the call', 8))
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
