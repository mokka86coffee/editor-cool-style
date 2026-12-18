# Meetings: the time by mouse (js/scene/strip.js meetSlots, mode 'meet' of #wPop). Under the field half-hour buttons from the next half-hour
# mark to 20:00 today, the started half-hour dimmed, a taken time dimmed, from 20:00 «на сегодня поздно»; «+15 мин», «+30», «+1 ч» from now,
# rounded up to 5 minutes. A click puts «ЧЧ:ММ » before the typed title (an old time is replaced), the field keeps the focus; Enter adds.
# The typed «10:30 название» works as before. Clicks are forced: #meetBtn.beacon/.soon animate forever, so Playwright's wait for a stable element never ends. The clock is moved by an init script (__at(h, m)), the server keeps meetings in its own HOME.
#   python3 .claude/tests/meets.py        (MEETS_SHOT=<file.png>: the window at 14:10)
from beacon_test import *

CLOCK = """(() => { const R = Date; let off = 0;
  window.__at = (h, m) => { const d = new R(); d.setHours(h, m, 0, 0); off = d - R.now(); };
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
    pg.click('#wKind', force=True); reopen(pg); s = slots(pg)
    check('«по будням» has the same grid', 'по будням' == pg.text_content('#wKind') and '9:30' in ' '.join(s) and '20:00' in s, s)
    pg.click('#wKind', force=True)
    pg.evaluate("__at(19, 45)"); reopen(pg)
    s = slots(pg); check('at 19:45: 19:30 dimmed, 20:00 active, no «поздно»', [x for x in s if ':' in x] == ['-19:30', '20:00'] and 'на сегодня поздно' not in pg.inner_text('#wPop'), s)
    pg.evaluate("__at(20, 5)"); reopen(pg)
    s = slots(pg); check('at 20:05 no half-hour buttons, «на сегодня поздно»', not [x for x in s if ':' in x] and 'на сегодня поздно' in pg.inner_text('#wPop'), s)
    pg.evaluate("__at(23, 50)"); reopen(pg); q = pg.evaluate("[...document.querySelectorAll('#wPop .quick button')].map(b => b.disabled)")
    check('at 23:50 «+15 мин», «+30», «+1 ч» are dimmed (past midnight)', q == [True, True, True], q)
    check('no errors on the page', not pg.errs, pg.errs)
done('meets')
