# F18: meeting reminders (js/scene/strip.js meetRemind, css/scene/strip.css). 90 minutes before the next meeting: one quiet sound and
# ~20 s of a soft blink of the strip's «встречи» button; 60 minutes: a different sound and the same blink; from 30 minutes to the start:
# the button breathes like a beacon. «звук» off silences only the sounds of the code (save, err, tick). A page opened inside a threshold plays nothing; a reload
# does not ring a threshold again (localStorage `beacon-meets-rung`). In the list the next meeting is marked and nothing moves.
# A removed meeting recomputes the button at once; after the start it only blinks (the call every minute: meets.py). Editor keys typed in the meetings' field do nothing.
# D129: the list is kept by the server in HOME/.beacon/meets.json (the test's own HOME; folder 0700, file 0600), one for the machine:
# a list from before in localStorage `beacon-meets` moves there once (yesterday's one-offs dropped) and is not read again; another server
# on another port with another project, in a clean browser context, shows the same list; a failed save says «не сохранено» and goes
# through on the next connection.
# The clock is moved by an init script (Date with an offset kept in sessionStorage); sounds are counted by a wrapper over snd() and,
# across a reload, by the oscillators made.
#   python3 .claude/tests/f18.py        (F18_SHOT=<file.png>: the open list, theme «лёд», Martian Mono)
from beacon_test import *
import json, stat

A = project({'app.ts': 'const a = 1;\n', 'b.ts': 'const b = 2;\n'}); B = project({'c.ts': 'const c = 3;\n'})
MF = os.path.join(TMP, '.beacon', 'meets.json')
binary = build()
CLOCK = """(() => { try {
  const R = Date, off = () => +(sessionStorage.getItem('__off') || 0);
  class D extends R { constructor(...a) { if (a.length) super(...a); else super(R.now() + off()); } static now() { return R.now() + off(); } }
  window.Date = D; window.__osc = 0;
  const AC = window.AudioContext; if (AC) { const c = AC.prototype.createOscillator; AC.prototype.createOscillator = function () { window.__osc++; return c.call(this); }; }
} catch (e) {} })()"""
WRAP = "(() => { window.__k = []; const o = snd; window.snd = k => { const n = __osc; o(k); if (__osc > n) __k.push(k); }; })()"
def at(pg, h, m, tick=True):                                                  # the page's clock: today at h:m:30
    pg.evaluate("([h, m, t]) => { const R = Object.getPrototypeOf(Date), d = new R(); d.setHours(h, m, 30, 0); sessionStorage.setItem('__off', String(d - R.now())); if (t) meetTick(); }", [h, m, tick])
def cls(pg): return pg.evaluate("document.getElementById('meetBtn').className")
def has(pg, c): return c in cls(pg).split()
def snds(pg): return pg.evaluate("window.__k")
def anim(pg): return pg.evaluate("getComputedStyle(document.getElementById('meetBtn')).animationName")
def setm(pg, ms): pg.evaluate("ms => { meets.length = 0; ms.forEach(([at, title]) => meets.push({ at, title, day: dayKey() })); meetSave(); meetTick(); }", ms)
def mfile(want=None, t=5):                                                     # the server's file, waited for until want(list) holds
    end = time.time() + t
    while True:
        try: v = json.load(open(MF, encoding='utf-8'))
        except (OSError, ValueError): v = None
        if want is None or (v is not None and want(v)) or time.time() > end: return v
        time.sleep(.2)
def titles(v): return sorted(m.get('title') for m in v or [])
def nopal(pg):                                                                # a reload opens the folder's tree in the palette
    if pg.is_visible('#pal'): pg.focus('#pal input') if pg.is_visible('#pal input') else None; key(pg, 'Escape', .3)
def reload(pg): pg.reload(); ready(pg); time.sleep(1.2); nopal(pg); pg.evaluate(WRAP)
def lst(pg): return pg.evaluate("[...document.querySelectorAll('#wPop .row')].map(r => [r.classList.contains('near'), r.querySelector('.t') ? r.querySelector('.t').textContent : '', [r, ...r.querySelectorAll('*')].every(x => getComputedStyle(x).animationName === 'none')])")

with browser() as br:
    srv = start(binary, A, cwd=REPO, home=TMP)
    pg = page(br, srv.url, CLOCK); ready(pg); open_file(pg, 'app.ts'); pg.evaluate(WRAP)
    check('no meetings file before the first meeting', mfile() is None and ev(pg, 'mt.loaded'), ev(pg, 'mt'))
    ev(pg, "localStorage.setItem('beacon-meets', JSON.stringify([{ at: '09:15', title: 'старая', day: dayKey() }, { at: '07:00', title: 'вчерашняя', day: '2000-1-1' }]))"); reload(pg)
    check('a list from before moves to the server once, without yesterday', titles(mfile(lambda v: len(v) > 0)) == ['старая'] and ev(pg, "meets.map(m => m.title).join()") == 'старая', (mfile(), ev(pg, 'meets')))
    ev(pg, "localStorage.setItem('beacon-meets', JSON.stringify([{ at: '08:00', title: 'лишняя', day: dayKey() }]))"); reload(pg)
    check('with the file there localStorage is not read again', ev(pg, "mt.loaded && meets.map(m => m.title).join()") == 'старая' and titles(mfile()) == ['старая'], ev(pg, 'meets'))
    check('folder 0700, file 0600', stat.S_IMODE(os.stat(MF).st_mode) == 0o600 and stat.S_IMODE(os.stat(os.path.dirname(MF)).st_mode) == 0o700)
    at(pg, 10, 0, False); setm(pg, [['11:35', 'демо A'], ['14:00', 'демо B']])
    check('a change is written to the file', titles(mfile(lambda v: 'демо A' in titles(v))) == ['демо A', 'демо B'], mfile())
    check('95 minutes: the button is calm, no sound', not has(pg, 'ping') and not has(pg, 'beacon') and snds(pg) == [] and anim(pg) == 'none', (cls(pg), snds(pg)))
    check('nothing but a count on the button', 'демо' not in pg.inner_text('#strip'), pg.inner_text('#meetBtn'))
    at(pg, 10, 5)
    check('90 minutes: one sound and the blink', snds(pg) == ['meet90'] and has(pg, 'ping') and anim(pg) == 'meetPing', (snds(pg), cls(pg), anim(pg)))
    at(pg, 10, 6)
    check('the next tick inside the threshold rings nothing more', snds(pg) == ['meet90'], snds(pg))
    time.sleep(20.5)
    check('~20 s later the blink is gone', not has(pg, 'ping'), cls(pg))
    at(pg, 10, 35)
    check('60 minutes: a second, different sound and the blink', snds(pg) == ['meet90', 'meet60'] and has(pg, 'ping'), (snds(pg), cls(pg)))
    at(pg, 11, 5)
    check('30 minutes: the beacon holds, the blink is over', has(pg, 'beacon') and not has(pg, 'ping') and anim(pg) == 'meetBeacon', (cls(pg), anim(pg)))
    at(pg, 11, 20)
    check('still the beacon at 15 minutes, no more sounds', has(pg, 'beacon') and snds(pg) == ['meet90', 'meet60'], (cls(pg), snds(pg)))
    pg.emulate_media(reduced_motion='reduce'); time.sleep(.2)
    check('reduced motion: no animation, the beacon stays lit', anim(pg) == 'none' and has(pg, 'beacon'), anim(pg))
    pg.emulate_media(reduced_motion='no-preference')
    pg.click('#meetBtn'); time.sleep(.3); L = lst(pg)
    check('the list: the next meeting marked, the other not, nothing moves', [r[0] for r in L] == [True, False] and L[0][1] == 'демо A' and all(r[2] for r in L), L)
    pg.focus('#wPop input'); tabs0, cur0 = ev(pg, 'document.querySelectorAll(".tab").length'), ev(pg, 'cur && cur.path')
    key(pg, 'Alt+w', .3); key(pg, 'Meta+e', .2)
    check('Alt+W in the meetings field closes no file', ev(pg, 'cur && cur.path') == cur0 and ev(pg, 'document.querySelectorAll(".tab").length') == tabs0 and pg.is_visible('#wPop'), (cur0, ev(pg, 'cur && cur.path')))
    key(pg, 'Escape', .3)
    check('Esc still closes the list', not pg.is_visible('#wPop'))
    # a reload inside a rung threshold: at 62 minutes the page opens, at 60 it sees the crossing, the store says it has rung
    at(pg, 10, 33, False); reload(pg)
    check('a page opened inside a threshold plays nothing', ev(pg, 'window.__osc') == 0 and not has(pg, 'ping'), ev(pg, 'window.__osc'))
    at(pg, 10, 35)
    check('a reload does not ring the 60 again', snds(pg) == [] and not has(pg, 'ping'), snds(pg))
    pg.click('#meetBtn'); time.sleep(.3); pg.click('#wPop .row button[data-i]'); time.sleep(.3)
    check('the meeting removed: the button recomputed at once', not has(pg, 'ping') and not has(pg, 'beacon') and len(lst(pg)) == 1, cls(pg))
    key(pg, 'Escape', .3)
    # «звук» off silences the sounds of the code only (Н4)
    ev(pg, 'sndToggle()'); at(pg, 12, 25); at(pg, 12, 30)
    check('«звук» off: the reminder still sounds, the blink is there', snds(pg) == ['meet90'] and has(pg, 'ping'), (snds(pg), cls(pg)))
    ev(pg, "(__k.length = 0, ['save', 'err', 'tick', 'meet', 'meet90', 'meet60', 'pomo', 'rest'].forEach(k => snd(k)))")
    check('«звук» off: save, err and tick are silent, meetings, focus and break are not', snds(pg) == ['meet', 'meet90', 'meet60', 'pomo', 'rest'], snds(pg))
    notes = ev(pg, "(() => { const o = tone, n = []; window.tone = (f, at, dur, type, vol) => n.push([f, at, dur, type, vol]); snd('meet'); window.tone = o; return n.map(x => [x[0], Math.round((x[1] - n[0][1]) * 100) / 100, x[2], x[3], x[4]]); })()")
    check('the meeting call: «маяк», 220 and 330 Hz twice, .75 and .5', notes == [[220, 0, 1.1, 'sine', .75], [330, .22, 1, 'sine', .5], [220, 1.4, 1.1, 'sine', .75], [330, 1.62, 1, 'sine', .5]], notes)
    ev(pg, 'sndToggle()')
    at(pg, 13, 10, False); reload(pg)
    check('opened at 50 minutes: no sound, no blink', ev(pg, 'window.__osc') == 0 and not has(pg, 'ping') and not has(pg, 'beacon'), (ev(pg, 'window.__osc'), cls(pg)))
    at(pg, 13, 35, False); reload(pg)
    check('opened at 25 minutes: the beacon at once, no sound', ev(pg, 'window.__osc') == 0 and has(pg, 'beacon'), (ev(pg, 'window.__osc'), cls(pg)))
    at(pg, 14, 0)
    check('the meeting started: no beacon, no blink', not has(pg, 'beacon') and not has(pg, 'ping') and has(pg, 'now'), cls(pg))
    # another server, port and project, a clean browser context: the same list; a failed save says so and goes through on reconnect
    srv2 = start(binary, B, cwd=REPO, home=TMP); p2 = page(br, srv2.url); ready(p2); nopal(p2)
    check('another port and project: the same meetings', waits(p2, "mt.loaded && meets.map(m => m.title).join() === 'демо B'", 'meetings on the second server'), ev(p2, 'meets'))
    os.chmod(MF, 0o400); os.chmod(os.path.dirname(MF), 0o500)                     # no temporary file and no writing in place
    try:
        ev(p2, "(meets.push({ at: '16:00', title: 'демо C', day: dayKey() }), meetSave())"); p2.click('#meetBtn'); time.sleep(.4)
        check('a failed save: «не сохранено», the meeting stays', waits(p2, "mt.err && document.querySelector('#wPop .msg').textContent === 'не сохранено'", 'unsaved') and 'демо C' in p2.inner_text('#wPop'))
    finally: os.chmod(os.path.dirname(MF), 0o700); os.chmod(MF, 0o600)
    ev(p2, 'meetSync()')
    check('the next connection saves it', titles(mfile(lambda v: 'демо C' in titles(v))) == ['демо B', 'демо C'] and waits(p2, "!mt.err && document.querySelector('#wPop .msg').textContent === ''", 'saved'), mfile())
    # the list changed elsewhere while the window is open: on focus the window shows the new list, so «×» hits the right meeting
    ev(p2, "wOpen('meet')"); dk = ev(p2, 'dayKey()')
    with open(MF, 'w', encoding='utf-8') as f: json.dump([{'at': '17:00', 'title': 'демо D', 'day': dk}, {'at': '18:00', 'title': 'демо E', 'day': dk}], f)
    ev(p2, "window.dispatchEvent(new Event('focus'))")
    check('the open window repaints after a list from elsewhere', waits(p2, "[...document.querySelectorAll('#wPop .row .t')].map(e => e.textContent).join() === 'демо D,демо E'", 'repainted'), p2.inner_text('#wPop'))
    p2.click('#wPop button[data-i="0"]'); time.sleep(.4)
    check('«×» removes the meeting that is shown', titles(mfile(lambda v: len(v) == 1)) == ['демо E'], mfile())
    check('the second page: a clean console', not p2.errs, p2.errs)
    stop(srv2); p2.context.close()
    shot = os.environ.get('F18_SHOT')
    if shot:
        at(pg, 9, 50); setm(pg, [['09:30', 'утренний созвон'], ['10:30', 'разбор задач команды'], ['16:00', 'планирование спринта']])
        fi = pg.evaluate("FONTS.findIndex(f => JSON.stringify(f).includes('Martian'))")
        ev(pg, f"(setTheme(THEMES.findIndex(t => t[0] === 'лёд')), setFont({fi}))"); time.sleep(.8)
        pg.click('#meetBtn'); time.sleep(.6); pg.screenshot(path=shot)
    check('a clean console', not pg.errs, pg.errs)
done('f18')
