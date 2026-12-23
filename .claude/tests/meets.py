# Meetings: the time by mouse (js/scene/strip.js meetSlots, mode 'meet' of #wPop). Under the field half-hour buttons from the next half-hour
# mark to 20:00 today, the started half-hour dimmed, a taken time dimmed, from 20:00 «на сегодня поздно»; «+15 мин», «+30», «+1 ч» from now,
# rounded up to 5 minutes. A click puts «ЧЧ:ММ » before the typed title (an old time is replaced), the field keeps the focus; Enter adds.
# Н5: from 5 minutes before the start a meeting rings and blinks every minute until it is removed, one sound a minute for all tabs of an address;
# «встреча сейчас» for 10 minutes; no weekday meetings: those kept from before leave the file.
# The typed «10:30 название» works as before. Clicks are forced: #meetBtn.beacon/.soon animate forever, so Playwright's wait for a stable element never ends. The clock is moved by an init script (__at(h, m)), the server keeps meetings in its own HOME.
#   python3 .claude/tests/meets.py        (MEETS_SHOT=<file.png>: the window at 14:10)
from beacon_test import *
import json

CLOCK = """(() => { const R = Date; let off = 0;
  window.__at = (h, m, s) => { const d = new R(); d.setHours(h, m, s || 0, 0); off = d - R.now(); };
  class D extends R { constructor(...a) { if (a.length) super(...a); else super(R.now() + off); } static now() { return R.now() + off; } }
  window.Date = D; })()"""
binary = build()
def slots(pg): return pg.evaluate("[...document.querySelectorAll('#wPop .slots button')].map(b => (b.disabled ? '-' : '') + b.textContent.trim())")
def val(pg): return pg.evaluate("document.querySelector('#wPop input').value")
def infield(pg): return pg.evaluate("document.activeElement === document.querySelector('#wPop input')")
def times(pg): return pg.evaluate("[...document.querySelectorAll('#wPop .row time')].map(t => t.textContent + ' ' + t.nextElementSibling.textContent)")
def reopen(pg):
    if not pg.evaluate("document.getElementById('wPop').hidden"): pg.click('#meetBtn', force=True)
    pg.click('#meetBtn', force=True); wait(pg, "!$('wPop').hidden && !!document.querySelector('#wPop input')", 'the meetings window')

home = tempfile.mkdtemp(prefix='home-', dir=TMP)
with browser() as br:
    srv = start(binary, project(), cwd=REPO, home=home)
    pg = page(br, srv.url, CLOCK); ready(pg); open_file(pg, 'app.ts'); pg.set_default_timeout(4000); pg.evaluate("__at(14, 10)")
    reopen(pg)
    s = slots(pg); act = [x for x in s if not x.startswith('-') and ':' in x]
    check('at 14:10 the grid: 14:00 dimmed, first active 14:30, last 20:00', '-14:00' in s and act[:1] == ['14:30'] and act[-1:] == ['20:00'] and '13:30' not in s and '-13:30' not in s, s)
    pg.click('#wPop .slots button:not([disabled]) >> text=14:30', force=True)
    check('a click puts «14:30 » into the field, the focus in it', waits(pg, "document.querySelector('#wPop input').value === '14:30 '", 'the time') and infield(pg), repr(val(pg)))
    pg.keyboard.type('созвон'); key(pg, 'Enter', .2)
    check('the title and Enter add a 14:30 meeting', waits(pg, "[...document.querySelectorAll('#wPop .row time')].some(t => t.textContent === '14:30')", 'the meeting'), times(pg))
    pg.fill('#wPop input', '15:00 занято'); key(pg, 'Enter', .2)
    check('the typed «15:00 занято» works as before', waits(pg, "[...document.querySelectorAll('#wPop .row time')].some(t => t.textContent === '15:00')", 'typed'), times(pg))
    s = slots(pg); check('the taken 15:00 and 14:30 are dimmed', '-15:00' in s and '-14:30' in s and '15:30' in s, s)
    pg.fill('#wPop input', 'обед'); pg.click('#wPop .quick button >> text=+1 ч', force=True)
    check('«+1 ч» at 14:10 → «15:10 обед», focus in the field', waits(pg, "document.querySelector('#wPop input').value === '15:10 обед'", '+1h') and infield(pg), repr(val(pg)))
    pg.click('#wPop .slots button >> text=16:00', force=True)
    check('another slot replaces the time, the title stays', val(pg) == '16:00 обед', repr(val(pg)))
    check('the slot buttons send nothing: no meeting at 16:00', '16:00 обед' not in ' '.join(times(pg)))
    pg.fill('#wPop input', '')
    pg.evaluate("__at(14, 12)"); reopen(pg); pg.click('#wPop .quick button >> text=+15 мин', force=True)
    check('«+15 мин» at 14:12 rounds up to 14:30', val(pg) == '14:30 ', repr(val(pg)))
    if os.environ.get('MEETS_SHOT'):
        pg.evaluate("__at(14, 10)"); reopen(pg); pg.locator('#wPop').screenshot(path=os.environ['MEETS_SHOT'], timeout=20000)
    pg.set_viewport_size({'width': 760, 'height': 600}); pg.evaluate("__at(9, 10)"); reopen(pg)
    r = pg.evaluate("(() => { const r = document.getElementById('wPop').getBoundingClientRect(); return [r.left, r.top, r.right, r.bottom]; })()")
    check('at 760×600 with a full grid the window stays on the screen', r[0] >= 0 and r[1] >= 0 and r[2] <= 760 and r[3] <= 600, r)
    pg.set_viewport_size({'width': 1440, 'height': 900})
    check('no switch «по будням»', not pg.query_selector('#wKind') and 'будн' not in pg.inner_text('#wPop'))
    pg.evaluate("__at(19, 45)"); reopen(pg)
    s = slots(pg); check('at 19:45: 19:30 dimmed, 20:00 active, no «поздно»', [x for x in s if ':' in x] == ['-19:30', '20:00'] and 'на сегодня поздно' not in pg.inner_text('#wPop'), s)
    pg.evaluate("__at(20, 5)"); reopen(pg)
    s = slots(pg); check('at 20:05 no half-hour buttons, «на сегодня поздно»', not [x for x in s if ':' in x] and 'на сегодня поздно' in pg.inner_text('#wPop'), s)
    pg.evaluate("__at(23, 50)"); reopen(pg); q = pg.evaluate("[...document.querySelectorAll('#wPop .quick button')].map(b => b.disabled)")
    check('at 23:50 «+15 мин», «+30», «+1 ч» are dimmed (past midnight)', q == [True, True, True], q)
    check('no errors on the page', not pg.errs, pg.errs)

    # Н5: the call. A home of its own, with weekday meetings kept from before
    home2 = tempfile.mkdtemp(prefix='home-', dir=TMP); mf = os.path.join(home2, '.beacon', 'meets.json'); os.makedirs(os.path.dirname(mf), 0o700)
    day = pg.evaluate('dayKey()'); pg.context.close()
    json.dump([{'at': '09:00', 'title': 'будни', 'wd': 1}, {'at': '15:00', 'title': 'демо', 'day': day}], open(mf, 'w', encoding='utf-8'))
    srv2 = start(binary, project(), cwd=REPO, home=home2)
    SND = ";addEventListener('DOMContentLoaded', () => { window.__k = []; window.snd = k => __k.push(k); __at(14, 0); window.__reads = 0; if (typeof call !== 'function') return; const c = call; window.call = (op, a) => { if (op === 'meets') __reads++; return c(op, a); }; });" \
          "(() => { const P = (AudioContext.prototype), B = Object.getPrototypeOf(P); Object.defineProperty(B, 'state', { get: () => window.__mute ? 'suspended' : 'running' }); P.resume = () => window.__mute ? new Promise(() => {}) : Promise.resolve(); })()"
    pg = page(br, srv2.url, CLOCK + SND); ready(pg); wait(pg, 'mt.loaded', 'the list')
    def kept():
        try: return [m['title'] for m in json.load(open(mf, encoding='utf-8'))]
        except ValueError: return None
    end = time.time() + 5
    while kept() != ['демо'] and time.time() < end: time.sleep(.1)
    check('weekday meetings from before leave the list and the file', kept() == ['демо'] and pg.evaluate('meets.map(m => m.title).join()') == 'демо', kept())
    btn = lambda p=pg: p.evaluate("$('meetBtn').textContent"); calls = lambda p=pg: p.evaluate("__k.filter(k => k === 'meet').length")
    blink = lambda p=pg: p.evaluate("getComputedStyle($('meetBtn'), '::before').animationName") == 'liveblink'
    def to(p, h, m): p.evaluate("([h, m]) => { __at(h, m, 58); meetArm(); }", [h, m])   # 2 s before the next minute; the page's own alarm does the rest
    two = pg.context.new_page(); two.goto(origin(srv2.url) + '/'); wait(two, "typeof meetTick === 'function' && !!window.__k", 'the second tab'); pg.bring_to_front()
    pg.evaluate("__at(14, 53, 58); meetTick()"); time.sleep(2.6)
    check('6 minutes before: no call', calls() == 0 and not blink(), (calls(), btn()))
    for p in (pg, two): p.evaluate("meets = [{ at: '15:00', title: 'демо', day: dayKey() }]; mt.loaded = true; __at(14, 54, 30); meetTick()")
    n = []; f = []
    two.evaluate("window.__f = 0; new MutationObserver(() => { if (ringEl.classList.contains('call')) __f = 1; }).observe(ringEl, { attributes: true })")
    for m in (54, 55, 56):
        two.evaluate('__f = 0'); to(pg, 14, m); to(two, 14, m); time.sleep(3.4); n.append(calls() + calls(two)); f.append(two.evaluate('__f'))
    check('3 minutes: 3 sounds, one a minute for two tabs of one address', n == [1, 2, 3], n)
    check('the ring flashes every minute in the second tab too', f == [1, 1, 1], f)
    check('the button blinks: «встреча через 3 мин»', blink() and btn() == 'встреча через 3 мин', btn())
    # a tab whose sound the browser holds back (no click in it yet) blinks but does not take the minute from the others
    a, b = calls(), calls(two); two.evaluate('__mute = true; __f = 0'); to(two, 14, 57); time.sleep(3.2); to(pg, 14, 57); time.sleep(2.6)
    check('a tab that cannot sound leaves the minute to another one', calls(two) == b and calls() == a + 1 and two.evaluate('__f') == 1, (calls(two) - b, calls() - a)); two.evaluate('__mute = false')
    pg.evaluate("__k.length = 0; meetTick(); meetTick()"); check('the same minute rings once', calls() == 0, calls())
    pg.click('#meetBtn', force=True); pg.evaluate('wClose()'); check('opening the list does not stop it', blink())
    to(pg, 15, 8); time.sleep(2.6); check('9 minutes after the start: «встреча сейчас», still ringing', btn() == 'встреча сейчас' and calls() == 1 and blink(), (btn(), calls()))
    to(pg, 15, 9); time.sleep(2.6); check('10 minutes after: the count, still ringing and blinking', btn() == 'встречи · 1' and calls() == 2 and blink(), (btn(), calls()))
    to(pg, 15, 40); time.sleep(2.6); check('41 minutes after: the same', btn() == 'встречи · 1' and calls() == 3 and blink() and pg.evaluate("document.title[0]") == '◉', (btn(), calls()))
    pg.click('#meetBtn', force=True); pg.click('#wPop .row button[data-i]', force=True); pg.evaluate('wClose()')
    to(pg, 15, 41); time.sleep(2.6); check('removed: no sound, no blink, no mark in the title', calls() == 3 and not blink() and btn() == 'встречи' and pg.evaluate("document.title[0]") != '◉', (btn(), calls()))
    b = calls(two); check('the second tab of the address rang till now', blink(two) or btn(two) == 'встречи')
    to(two, 15, 41); time.sleep(3); check('removed in one tab: the other tab of the address, without the focus, is silent too', calls(two) == b and not blink(two) and btn(two) == 'встречи', (calls(two) - b, btn(two))); two.close()
    # the same list on another port: a removal there is seen at the next minute, by one read a minute while something rings
    pg.evaluate("__at(15, 50, 30); meets.push({ at: '15:52', title: 'порт', day: dayKey() }); meetSave(); meetTick()"); wait(pg, '!mt.saving && !mt.dirty', 'the save')
    srv3 = start(binary, project(), cwd=REPO, home=home2); p3 = page(br, srv3.url, CLOCK + SND); ready(p3); wait(p3, 'mt.loaded && meets.length === 1', 'the list on another port')
    a = calls(); pg.evaluate('__reads = 0'); to(pg, 15, 50); time.sleep(3); check('ringing: one sound and one read of the list a minute', calls() == a + 1 and pg.evaluate('__reads') == 1, (calls() - a, pg.evaluate('__reads')))
    p3.evaluate("wOpen('meet'); document.querySelector('#wPop .row button[data-i]').click()"); wait(p3, '!mt.saving && !mt.dirty', 'the removal')
    to(pg, 15, 51); time.sleep(3); check('removed on another port: silent at the next minute, without the focus', calls() == a + 1 and not blink() and btn() == 'встречи', (calls() - a, btn()))
    pg.evaluate("__reads = 0; meets = [{ at: '18:00', title: 'позже', day: dayKey() }]; meetTick()"); to(pg, 16, 59); time.sleep(3); check('a reminder an hour before reads nothing', pg.evaluate('__reads') == 0 and pg.evaluate("meetSeen.st") == 60, pg.evaluate('[__reads, meetSeen.st]'))
    p3.context.close(); stop(srv3)
    NONE = "(() => { const st = window.setTimeout; let n = 0; window.setTimeout = (...a) => { n++; return st(...a); }; meetArm(); window.setTimeout = st; return n; })()"
    pg.evaluate("meets = [{ at: '10:00', title: 'вчера', day: '2000-1-1' }]; meetTick()"); check('only meetings of another day: nothing is waited for', pg.evaluate(NONE) == 0); pg.evaluate('meets = []; meetTick()')
    check('no meetings and no open list: nothing is waited for', pg.evaluate(NONE) == 0)
    check('no errors on the page', not pg.errs, pg.errs)
done('meets')
