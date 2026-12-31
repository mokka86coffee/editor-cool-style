# Live run (Документация/Модули/Live-запуск/Архитектура.md): one scenario that each step of the plan adds to.
# Ш0: the shared parts exist and work on their own, nobody calls them yet — the error window (uiErr), the three waiting dots (waitDots),
# the error place (spotPaint); Live itself is told by its state (live_state), not by the button's text.
#   python3 .claude/tests/live_steps.py [binary]      (no binary: build this tree)
import os, sys, time; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from beacon_test import *

binary = sys.argv[1] if len(sys.argv) > 1 else build()
FILES = {'a.js': 'const a = 1 + 2;\na //?\n',
         'b.js': 'const b = await new Promise(r => setTimeout(() => r(7), 3000));\nb //?\n',
         'lib.go': 'package lib\n\nfunc Two() int { return 2 }\n',
         'loop.js': 'while (true) {}\n',
         'err.js': "const x = 1;\nthrow new Error('boom');\n",
         'flood.js': 'let i = 0;\nsetInterval(() => console.log(i++), 0);\n',
         'sync.js': 'let i = 0;\nwhile (true) console.log(i++);\n',
         'fifty.js': 'for (let i = 0; i < 50; i++) console.log(i);\n',
         'deaf.js': "require('fs').writeFileSync(__dirname + '/pid', String(process.pid));\nprocess.on('SIGTERM', () => {});\nsetInterval(() => {}, 1000);\nconsole.log('deaf');\n",
         'late.js': "setTimeout(() => console.log('late'), 2000);\n",
         'burst.js': "setTimeout(() => { for (let i = 0; i < 20000; i++) console.log(i); }, 1000);\n",
         'slow.js': 'const b = await new Promise(r => setTimeout(() => r(7), 3000));\nb //?\n',
         'main.go': 'package main\n\nimport "fmt"\n\nfunc main() {\n\tfmt.Println(1 + 2)\n}\n'}
SHOT = os.environ.get('LIVE_SHOT', '')
# the page's animations: only transform/opacity are animated; an endless one is the dots' alone
ANIMS = """[...document.styleSheets].flatMap(s => { try { return [...s.cssRules]; } catch (e) { return []; } })
  .filter(r => r.type === 7 && /^(ue|wd)/.test(r.name)).map(r => ({name: r.name, props: [...r.cssRules].flatMap(k => [...k.style])}))"""

with browser() as br:
    srv = start(binary, project(FILES, git=True))
    pg = page(br, srv.url); ready(pg); open_file(pg, 'a.js')

    # 1. the error window
    ok = ev(pg, "typeof uiErr === 'function' && typeof uiErrClose === 'function'")
    check('1a uiErr is there and not shown on load', ok and not ev(pg, "!!document.getElementById('uiErr') && !$('uiErr').hidden"))
    if ok:
        ev(pg, "uiErr('<b>go</b> не найден: нет компилятора')"); time.sleep(.3)
        w = ev(pg, "(() => { const e = $('uiErr'), b = e.querySelector('.ue-box').getBoundingClientRect(); return {shown: !e.hidden && getComputedStyle(e).display !== 'none', text: e.querySelector('.ue-text').textContent, tags: e.querySelectorAll('.ue-text b').length, cx: b.left + b.width / 2 - innerWidth / 2, cy: b.top + b.height / 2 - innerHeight / 2, w: b.width, top: !!document.elementFromPoint(innerWidth / 2, innerHeight / 2)?.closest('#uiErr'), at: (document.elementFromPoint(innerWidth / 2, innerHeight / 2) || {}).id, z: +getComputedStyle(e).zIndex, bd: getComputedStyle(e).backdropFilter}; })()")
        check('1b shown, in the middle, small, under #ses; the text goes in as text', w['shown'] and w['text'] == '<b>go</b> не найден: нет компилятора' and w['tags'] == 0
              and abs(w['cx']) < 4 and abs(w['cy']) < 60 and w['w'] < 600 and 20 < w['z'] < 30 and w['bd'] in ('none', '') and w['top'], w)
        if SHOT:
            ev(pg, "waitDots($('liveBtn'), true)"); ev(pg, "$('uiErr').getAnimations({subtree: true}).forEach(a => a.finish())"); time.sleep(.5); pg.screenshot(path=SHOT); ev(pg, "waitDots($('liveBtn'), false)")
        key(pg, 'Escape'); c1 = ev(pg, "({hidden: $('uiErr').hidden, focus: document.activeElement === ta, file: $('tagM').textContent})")
        ev(pg, "uiErr('первое')"); ev(pg, "uiErr('второе')"); one = ev(pg, "document.querySelectorAll('#uiErr').length === 1 && $('uiErr').querySelector('.ue-text').textContent === 'второе'")
        bx = ev(pg, "(r => [r.left + r.width / 2, r.top + r.height / 2])($('uiErr').querySelector('.ue-box').getBoundingClientRect())")
        pg.mouse.click(bx[0], bx[1]); time.sleep(.2); stay = ev(pg, "!$('uiErr').hidden && getComputedStyle($('uiErr').querySelector('.ue-text')).userSelect === 'text'")
        pg.mouse.click(200, 200); time.sleep(.2); c2 = ev(pg, "({hidden: $('uiErr').hidden, focus: document.activeElement === ta, stay: %s})" % ('true' if stay else 'false'))
        check('1c Esc closes it (the file stays open), a second call replaces the text, a click on the plate keeps it (text selectable), a click beside closes it; focus back in the code',
              c1['hidden'] and c1['focus'] and c1['file'] == 'a.js' and one and c2['stay'] and c2['hidden'] and c2['focus'], (c1, one, c2))

    # 2. the three dots
    ok = ev(pg, "typeof waitDots === 'function'")
    if ok:
        ev(pg, "waitDots($('liveBtn'), true); waitDots($('liveBtn'), true)"); time.sleep(.2)
        d = ev(pg, "(() => { const w = $('liveBtn').querySelector('.wdots'), i = w ? [...w.querySelectorAll('i')] : []; return {n: $('liveBtn').querySelectorAll('.wdots i').length, shown: !!w && !w.hidden && getComputedStyle(w).display !== 'none', anim: i.map(e => getComputedStyle(e).animationName), delays: i.map(e => getComputedStyle(e).animationDelay)}; })()")
        ev(pg, "waitDots($('liveBtn'), false)"); off = ev(pg, "(() => { const w = $('liveBtn').querySelector('.wdots'); return !w || w.hidden && getComputedStyle(w).display === 'none'; })()")
        check('2 dots: three, shown, lit in turn by opacity only (one animation, three delays); a second call adds none; off hides them',
              d['n'] == 3 and d['shown'] and len(set(d['anim'])) == 1 and d['anim'][0] != 'none' and len(set(d['delays'])) == 3 and off, (d, off))
    else: check('2 waitDots is there', False)

    # 3. animations: transform/opacity only; endless only the dots; reduced motion stops them
    a = ev(pg, ANIMS); bad = [x for x in a if any(p not in ('transform', 'opacity') for p in x['props'])] + [x for x in a if x['name'].startswith('wd') and any(p != 'opacity' for p in x['props'])]
    check('3a the new animations touch only transform and opacity; the dots only opacity', len(a) >= 2 and not bad, a)
    pg.emulate_media(reduced_motion='reduce'); ev(pg, "waitDots($('liveBtn'), true); uiErr('x')"); time.sleep(.2)
    rm = ev(pg, "({dots: [...document.querySelectorAll('#liveBtn .wdots i')].map(e => getComputedStyle(e).animationName), box: getComputedStyle($('uiErr').querySelector('.ue-box')).animationName, dim: getComputedStyle($('uiErr')).animationName})")
    ev(pg, "waitDots($('liveBtn'), false); uiErrClose()"); pg.emulate_media(reduced_motion='no-preference')
    check('3b prefers-reduced-motion: no animation in the dots or the window', all(x == 'none' for x in rm['dots']) and rm['box'] == 'none' and rm['dim'] == 'none', rm)

    # 4. the error place: no columns → the whole line
    sp = ev(pg, "typeof spotPaint === 'function' ? (() => { const h = spotPaint('const a = 1;', [{sev: 'error'}]), r = spotPaint('const a = 1;', [{col: 7, endCol: 8, sev: 'warn'}]); return {whole: h.includes('sp-line') && h.includes('error'), range: r.includes('sp-u') && r.includes('warn') && /left:\\d/.test(r), none: spotPaint('x', []) === ''}; })() : null")
    check('4 spotPaint: without columns the whole line, with columns the range, nothing for none', sp and sp['whole'] and sp['range'] and sp['none'], sp)

    # 4c. spotsFor joins a source's list
    joined = ev(pg, "(() => { SPOT_SRC.__t = { list: n => n === 1 ? [{ sev: 'error' }] : [] }; const r = spotsFor(1, 'x', 0, '').includes('sp-line') && spotsFor(2, 'x', 0, '') === ''; delete SPOT_SRC.__t; return r; })()")
    check('4c spotsFor joins a source', joined is True, joined)

    # 5. Live itself, told by its state
    pg.focus('#ta'); key(pg, 'Alt+l')
    on = waits(pg, lambda s: live_state(pg)['on'] and not live_state(pg)['busy'] and live_state(pg)['items'] > 0, 'a Live note', 15)
    type_text(pg, 'const a = 2 + 3;\na //?\n'); save(pg)
    again = waits(pg, lambda s: live_state(pg)['on'] and not live_state(pg)['busy'] and live_state(pg)['items'] > 0, 'a note after save', 15)
    check('5 Live: on, saved, a note is there (by live_state)', on and again, live_state(pg))
    key(pg, 'Alt+l')

    # 7. (Ш7, page side) a refused start (no node, old server…) → the error window in the middle, Live off, nothing in the lines, no «прервано»;
    #    switched off by hand meanwhile → nothing; no connection → no window, Live waits (halted)
    ev(pg, "window.__realCall = window.__realCall || call; 0")   # 0: a function as the result would be called by evaluate
    def fake(msg, delay=0):   # op live fails with msg after delay ms; window.__thrown counts the failures
        ev(pg, "window.__thrown = 0; call = async (op, args) => { if (op !== 'live') return __realCall(op, args); await new Promise(z => setTimeout(z, %d)); __thrown++; throw new Error('%s'); }; 0" % (delay, msg))
    UE = "(e => ({shown: !!e && !e.hidden, text: e ? e.querySelector('.ue-text').textContent : ''}))(document.getElementById('uiErr'))"
    fake('node not found'); pg.focus('#ta'); key(pg, 'Alt+l')
    shown = waits(pg, "(e => !!e && !e.hidden)(document.getElementById('uiErr'))", 'the error window', 5)
    clean = waits(pg, "!document.querySelectorAll('#hl .lv').length", 'no Live notes in the lines', 3); w, s = ev(pg, UE), live_state(pg)   # the lines are redrawn in the next frame
    check('7a refused start: the window with the reason, Live off, nothing in the lines', shown and 'node' in w['text'] and 'прерван' not in w['text'] and not s['on'] and clean, [w, s])
    key(pg, 'Escape')
    fake('node not found', 600); pg.focus('#ta'); key(pg, 'Alt+l', .05); key(pg, 'Alt+l')
    waits(pg, "window.__thrown > 0", 'the late failure', 5); waits(pg, "false", 'a window that should not come', .4)
    check('7b switched off by hand during the start: no window', not ev(pg, UE)['shown'], ev(pg, UE))
    fake('offline'); pg.focus('#ta'); key(pg, 'Alt+l')
    waits(pg, "window.__thrown > 0", 'the offline failure', 5); halted = waits(pg, lambda s: live_state(pg)['halted'], 'Live waiting for the connection', 3)
    check('7c no connection: no window, Live stays on and waits', halted and live_state(pg)['on'] and not ev(pg, UE)['shown'], [live_state(pg), ev(pg, UE)])
    key(pg, 'Alt+l'); ev(pg, "call = __realCall; 0")

    # 8. (Ш8) the three dots on «live» while it runs, waits for the save or for the connection; no words «live…» / «jest»; the dots go after
    DOTS = "(b => { const w = b.querySelector(':scope > .wdots'); return {on: !!w && !w.hidden, n: w ? w.querySelectorAll('i').length : 0, moving: !!w && !w.hidden && w.getAnimations({subtree: true}).length > 0, text: b.textContent, el: w}; })($('liveBtn'))"
    dots = lambda: {k: v for k, v in ev(pg, DOTS).items() if k != 'el'}
    fake('offline'); pg.focus('#ta'); key(pg, 'Alt+l'); waits(pg, lambda s: live_state(pg)['halted'], 'Live waiting for the connection', 3)
    d0 = dots(); key(pg, 'Alt+l'); ev(pg, "call = __realCall; 0")
    check('8a waiting for the connection: the dots', d0['on'] and d0['n'] == 3, d0)
    open_file(pg, 'b.js'); pg.focus('#ta'); key(pg, 'Alt+l')
    waits(pg, lambda s: live_state(pg)['busy'], 'the slow run', 5); d1 = dots(); ev(pg, "window.__dots = " + DOTS.replace("})($('liveBtn'))", "})($('liveBtn')).el; 0"))
    ok = waits(pg, lambda s: not live_state(pg)['busy'], 'the slow run to end', 15); d2 = dots()
    check('8b running: three moving dots, no «…» or «jest» in the button', d1['on'] and d1['n'] == 3 and d1['moving'] and '…' not in d1['text'] and 'jest' not in d1['text'], d1)
    same = ev(pg, "window.__dots === $('liveBtn').querySelector('.wdots')")
    check('8c run over: no dots; the dots were one element through the run', ok and not d2['on'] and same, [d2, same])
    key(pg, 'Alt+l'); type_text(pg, 'const b = 5;\nb //?\n'); key(pg, 'Alt+l'); d3 = dots()
    save(pg); ok = waits(pg, lambda s: not live_state(pg)['busy'] and live_state(pg)['items'] > 0, 'the run after save', 15); d4 = dots()
    check('8d on with unsaved edits: dots until saved, none after the run', d3['on'] and ok and not d4['on'], [d3, d4])
    key(pg, 'Alt+l'); open_file(pg, 'a.js')

    # 9. (Ш6) errors of the start itself come as their own event: the window in the middle, nothing in the lines; Live stays on, the run over.
    #    An ordinary error in the code is still shown at its line, with no window.
    open_file(pg, 'lib.go'); pg.focus('#ta'); key(pg, 'Alt+l')
    shown = waits(pg, "(e => !!e && !e.hidden)(document.getElementById('uiErr'))", 'the window for lib.go', 10)
    clean = waits(pg, "!document.querySelectorAll('#hl .lv').length", 'no Live notes in the lines', 3); w, s = ev(pg, UE), live_state(pg)
    check('9a Go without package main: the window, nothing in the lines, the run over', shown and 'package main' in w['text'] and not s['busy'] and s['items'] == 0 and clean, [w, s])
    key(pg, 'Escape'); key(pg, 'Alt+l')
    open_file(pg, 'loop.js'); pg.focus('#ta'); key(pg, 'Alt+l')
    shown = waits(pg, "(e => !!e && !e.hidden)(document.getElementById('uiErr'))", 'the window for the endless loop', 30)
    w, s = ev(pg, UE), live_state(pg)
    check('9b endless loop: «запуск Live занял больше 15 с», no «прервано», nothing in the lines, run over', shown and w['text'] == 'запуск Live занял больше 15 с' and not s['busy'] and s['items'] == 0, [w, s])
    key(pg, 'Escape'); key(pg, 'Alt+l')
    open_file(pg, 'err.js'); pg.focus('#ta'); key(pg, 'Alt+l')
    ok = waits(pg, lambda s: not live_state(pg)['busy'] and live_state(pg)['items'] > 0, 'the error at its line', 15)
    red = waits(pg, "document.querySelectorAll('#hl .lv.error').length > 0", 'the note drawn', 2)
    check('9c an error in the code: at its line, no window', ok and not ev(pg, UE)['shown'] and red, [ev(pg, UE), live_state(pg)])
    key(pg, 'Alt+l'); open_file(pg, 'a.js')
    # 9d. a fault of file A that came while A was in the background is dropped when Live goes to B: back on A, no window
    ev(pg, "(d => { d.lv = d.lv || {}; Object.assign(d.lv, { on: true, busy: false, items: new Map(), run: -1, fault: 'запуск Live занял больше 15 с' }); })(docs.get('lib.go')); 0")
    pg.focus('#ta'); key(pg, 'Alt+l'); waits(pg, lambda s: not live_state(pg)['busy'], 'a.js run', 15); key(pg, 'Alt+l')
    open_file(pg, 'lib.go'); waits(pg, "false", 'a window that should not come', .4)
    check('9d fault of a file Live left: no window on return', not ev(pg, UE)['shown'], ev(pg, UE))
    key(pg, 'Escape'); open_file(pg, 'a.js')

    # 10. (D472) a print in a loop does not flood the page: a line gets its first 200 values, the note how many are not shown and the last four;
    #     the page answers meanwhile; the run is over at the limit of 15 s; a short loop is shown whole
    LINE = "(n => { const a = (cur.lv.items.get(n) || []).map(i => i.text); return {n: a.length, tail: a.slice(-5)}; })"
    ev(pg, "window.__lvN = 0; { const f = onLive; onLive = m => { window.__lvN++; f(m); }; } 0")
    def flood(name, line, limit=22):
        ev(pg, "window.__lvN = 0"); open_file(pg, name); pg.focus('#ta'); t0 = time.time(); key(pg, 'Alt+l')
        waits(pg, lambda s: live_state(pg)['items'] > 0, 'the first value', 10); time.sleep(3); t1 = time.time(); ev(pg, "1"); lag = time.time() - t1
        over = waits(pg, lambda s: not live_state(pg)['busy'], 'the end of ' + name, limit); took = time.time() - t0
        r = dict(ev(pg, LINE + f"({line})"), events=ev(pg, "window.__lvN"), over=over, took=round(took, 1), lag=round(lag, 2), win=ev(pg, UE)['shown'])
        key(pg, 'Escape'); key(pg, 'Alt+l'); return r
    r = flood('flood.js', 2)
    check('10a setInterval printing: at most 205 values at the line, the last ones shown, over at 15 s, no window', r['over'] and r['n'] == 205 and r['events'] < 215 and r['tail'][0].startswith('… ещё ')
          and r['tail'][4].isdigit() and int(r['tail'][4]) > 200 and 14 < r['took'] < 18 and r['lag'] < .5 and not r['win'], r)
    r = flood('sync.js', 2)
    check('10b an endless loop that prints: at most 205 values, over at 15 s, the window says so', r['over'] and 0 < r['n'] <= 205 and r['events'] < 215 and r['took'] < 18 and r['lag'] < .5 and r['win'], r)
    open_file(pg, 'fifty.js'); pg.focus('#ta'); key(pg, 'Alt+l')
    ok = waits(pg, lambda s: not live_state(pg)['busy'] and live_state(pg)['items'] > 0, 'fifty values', 15); r = ev(pg, LINE + "(1)")
    check('10c fifty values: all shown', ok and r['n'] == 50 and r['tail'][4] == '49', r)
    key(pg, 'Alt+l')

    # 11. (D473) what a timer prints after the end of the file is shown, and the run is over right after it, not at the limit;
    #     a file with nothing left to do ends at once; everything sent just before the end arrives. (An endless setInterval: 10a.)
    def run(name):
        open_file(pg, name); pg.focus('#ta'); t0 = time.time(); key(pg, 'Alt+l')
        over = waits(pg, lambda s: not live_state(pg)['busy'], 'the end of ' + name, 20)
        r = dict(ev(pg, LINE + "(1)"), over=over, took=round(time.time() - t0, 1), win=ev(pg, UE)['shown']); key(pg, 'Alt+l'); return r
    r = run('late.js')
    check('11a a timer of 2 s after the end of the file: its value is shown, the run is over right after it', r['over'] and r['tail'] == ['late'] and 2 <= r['took'] < 6 and not r['win'], r)
    r = run('burst.js')
    check('11b 20 000 values just before the end: the count is whole, the last one is shown', r['over'] and r['n'] == 205 and r['tail'] == ['… ещё 19796', '19996', '19997', '19998', '19999'] and r['took'] < 8, r)
    r = run('fifty.js')
    check('11c no timers: over at once', r['over'] and r['n'] == 50 and r['took'] < 2.5, r)

    # 12. (D474) values of another text than the one on the screen are dim: an edit before the first value, a file changed from outside
    #     (also after a letter typed and undone: the rows are still not those of the run); Cmd+S runs again, bright
    LV = "(a => ({n: a.length, dim: a.filter(e => e.classList.contains('stale')).length}))([...document.querySelectorAll('#hl .lv')])"
    def outside(name, body):
        with open(os.path.join(srv.dir, name), 'w') as f: f.write(body)
        return waits(pg, f"ta.value.startsWith({body[:12]!r})", 'the new text from the disk', 15)
    bright, dim = f"(r => r.n > 0 && r.dim === 0)({LV})", f"(r => r.n > 0 && r.dim === r.n)({LV})"
    SLOW = 'const b = await new Promise(r => setTimeout(() => r(7), 3000));\nb //?\n'
    open_file(pg, 'slow.js'); pg.focus('#ta'); key(pg, 'Alt+l'); waits(pg, lambda s: live_state(pg)['busy'], 'the slow run', 5)
    ev(pg, "ta.setSelectionRange(0, 0)"); pg.keyboard.type('//'); key(pg, 'Enter'); early = live_state(pg)['items']
    waits(pg, lambda s: not live_state(pg)['busy'], 'its end', 15); ok = waits(pg, dim, 'dim values', 2)
    check('12a an edit before the first value: the values come dim', early == 0 and ok, [early, ev(pg, LV)])
    save(pg); waits(pg, lambda s: not live_state(pg)['busy'], 'the run after save', 15); ok = waits(pg, bright, 'bright values', 2)
    check('12b saved: bright', ok, ev(pg, LV))
    ok = outside('slow.js', '// one\n// two\n' + SLOW) and waits(pg, dim, 'dim values', 2)
    check('12c changed from outside: dim, no new run', ok and not live_state(pg)['busy'], ev(pg, LV))
    pg.focus('#ta'); pg.keyboard.type('x'); key(pg, 'Meta+z', .4)
    check('12d a letter typed and undone after that: still dim', not ev(pg, "cur.dirty") and ev(pg, dim), [ev(pg, "cur.dirty"), ev(pg, LV)])
    save(pg); waits(pg, lambda s: not live_state(pg)['busy'], 'the run after save', 15); ok = waits(pg, bright, 'bright values', 2)
    pg.focus('#ta'); pg.keyboard.type('x'); time.sleep(.3); d = ev(pg, dim); key(pg, 'Meta+z', .4)
    check('12e saved: bright; an edit dims, its undo brings the brightness back', ok and d and ev(pg, bright), [ok, d, ev(pg, LV)])
    key(pg, 'Alt+l'); open_file(pg, 'a.js')

    # 13. a file that ignores SIGTERM (as servers do) and holds a timer is stopped at the limit all the same: its process is gone
    pidfile = os.path.join(srv.dir, 'pid')
    open_file(pg, 'deaf.js'); pg.focus('#ta'); t0 = time.time(); key(pg, 'Alt+l')
    over = waits(pg, lambda s: not live_state(pg)['busy'], 'the end of deaf.js', 20); took = round(time.time() - t0, 1)
    pid = int(open(pidfile).read())                                              # written by the run itself
    def alive():
        try: os.kill(pid, 0); return True                                        # signal 0: only asks
        except ProcessLookupError: return False
    gone = waits(pg, lambda s: not alive(), 'its process to be gone', 2); r = ev(pg, LINE + "(4)")
    check('13 SIGTERM ignored: over at 15 s, the value shown, the process gone', over and gone and 14 < took < 18 and r['tail'] == ['deaf'] and not ev(pg, UE)['shown'], [over, gone, took, r])
    if alive(): os.kill(pid, 9)                                                  # this run's own process, when the check failed
    key(pg, 'Alt+l'); open_file(pg, 'a.js')

    check('6 no page errors', not pg.errs, pg.errs)
    stop(srv)
done('live steps')
