# F7: effects (js/scene/fx.js): sparks from typing and the idle screensaver. Sparks: density by typing speed, the cap under a held key, one puff
# for paste/undo/redo/Cmd+D/comment, dust for Backspace, the start point at the caret (long line, scrolled file, three code sizes, three editor
# heights, terminal open and closed), one wave per save, no canvas work while nothing is alive, typing cost in 5000 lines with effects on and
# off. Screensaver: starts after the idle time (shortened through window.__fxIdle), not with a window open, a command running, no file, a hidden
# tab; scrolling holds it off and wakes it; wakes by key, mouse move, click, server event; the wake key reaches nothing; everything is as before;
# the focus timer keeps counting; with no screensaver, real clicks right after load, mouse movement and typing reach the radar, the menu and the code. The switch «эффекты» (three states, Alt+X, beacon-fx), the idle time 1/8/15 min (beacon-fx-idle), reduced
# motion, colours from the theme and the highlighting, a clean console.
#   python3 .claude/tests/f7.py        (F7_SHOTS=<folder>: also two screenshots, f7-sparks.png and f7-saver.png)
from beacon_test import *

APP = '\n'.join(['// a file to type in', 'import { readFile } from "node:fs/promises";', '', 'const LIMIT = 4 * 1024;',
                 'export async function load(path: string): Promise<string> {', '  const text = await readFile(path, "utf8");',
                 '  if (text.length > LIMIT) throw new Error("too big: " + path);', '  return text;', '}', ''] +
                [f'export const value{i} = compute({i}, "item {i}"); // filler line {i}' for i in range(60)]) + '\n'
LONGL = 'const long = "' + 'abcdefghij' * 30 + '"; // end'
BIG = '\n'.join([f'const b{i} = {i}; // a line of the big file' for i in range(5000)]) + '\n'
d = project({'app.ts': APP, 'long.ts': '\n'.join([LONGL] * 3 + [f'let x{i} = {i};' for i in range(200)]) + '\n', 'big.ts': BIG,
             'wide.ts': LONGL + '\n' + 'const\tt = "\t' + 'abcdefghij' * 30 + '";\n' + 'const w = "日本語😀 ' + 'abcdefghij' * 30 + '";\n'}, git=True)
SHOTS = os.environ.get('F7_SHOTS')
# the shader runs on the software GL of the test browser and takes most of each frame: stubbed, so the scene's loop (and the effects in it) keeps its pace
NOGL = "(() => { const g = HTMLCanvasElement.prototype.getContext; HTMLCanvasElement.prototype.getContext = function (t, ...a) { return /webgl/.test(t) ? null : g.call(this, t, ...a); }; })()"
INIT_SEND = NOGL + ';' + """window.__saves = 0; (() => { const s = WebSocket.prototype.send; WebSocket.prototype.send = function (m) { if (/"(cmd|op|t)":"save"|"save"/.test(String(m))) window.__saves++; return s.call(this, m); }; })()"""

# the caret's x and the middle of its line on screen, from the painted layer (a Range at the caret's column in the current line)
CARET = """(() => { const [ln, col] = caret(), l = document.querySelector('#hl .l.cur'); if (!l) return null; const w = document.createTreeWalker(l, NodeFilter.SHOW_TEXT); let n, c = 0, r = null;
  while ((n = w.nextNode())) { if (n.parentElement.closest('.lv, s, i')) continue; const p = n.parentElement.closest('[data-c0]'); if (p && n === p.firstChild) c = +p.dataset.c0;
    if (c + n.data.length >= col) { r = document.createRange(); r.setStart(n, col - c); r.setEnd(n, col - c); break; } c += n.data.length; }
  const lr = l.getBoundingClientRect(); const x = r ? (r.getClientRects()[0] || r.getBoundingClientRect()).left : lr.left + 16; return [x, lr.top + lr.height / 2]; })()"""
# the left edge of the character at column col of the painted line row (#hl), from a Range over that character
CHX = """((row, col) => { const w = document.createTreeWalker(document.querySelector('#hl').children[row], NodeFilter.SHOW_TEXT); let n, c = 0;
  while ((n = w.nextNode())) { if (n.parentElement.closest('.lv, s, i')) continue; if (c + n.data.length > col) { const r = document.createRange(); r.setStart(n, col - c); r.setEnd(n, col - c + 1); return r.getClientRects()[0].left; } c += n.data.length; }
  return null; })"""
AT = "(() => { const h = hero.getBoundingClientRect(); return fx.at ? [fx.at[0] + h.left, fx.at[1] + h.top] : null; })()"
def spark_at(pg, what):
    pg.focus('#ta'); pg.keyboard.type('zzz', delay=15); waits(pg, "!fx.pend.n && !fx.pend.puff", 'sparks made', 20)
    ev(pg, "fx.at = null; fx.pend.n = 3; fxWant()"); waits(pg, "!!fx.at", 'sparks', 20); a, c = ev(pg, AT), ev(pg, CARET)
    for _ in range(3): key(pg, 'Backspace', .05)
    ok = bool(a and c) and abs(a[0] - c[0]) <= 6 and abs(a[1] - c[1]) <= 6
    return check('sparks start at the caret: ' + what, ok, [a, c])
def counts(pg): return ev(pg, "({ s: fx.sparks, p: fx.puffs, d: fx.dusts, w: fx.waves, n: fx.P.length, max: fx.max, draws: fx.draws })")
def try_leave(pg): return ev(pg, "(() => { fx.act = performance.now() - fxIdleMs() - 50; fxIdleCheck(); return !!fx.away; })()")
SNAP = """(() => ({ v: ta.value, s: ta.selectionStart, e: ta.selectionEnd, dir: ta.selectionDirection, st: edBody.scrollTop, sl: edBody.scrollLeft, h: cur.hist.length,
  r: cur.redo.length, dirty: cur.dirty, tab: [...document.querySelectorAll('#tabs .tab')].map(t => t.className + t.textContent).join('|'), focus: document.activeElement === ta }))()"""
BL = "({hid: document.hidden, cur: !!cur, vis, gitOpen, busy: tm.busy, cmBusy, win: [...document.querySelectorAll(FX_WINDOWS)].filter(e => !e.hidden).map(e => e.id), mode: fx.mode, away: !!fx.away, eat: [...fx.eatK]})"
def saver(pg):                                                                     # start the screensaver now and let it begin to dissolve
    ok = try_leave(pg)
    if not ok: print('      the screensaver did not start:', ev(pg, BL))
    wait(pg, "fx.away && fx.away.t > .5", 'the screensaver under way', 20)
    return ok
def nudge(pg, t=1.2):                                                              # move the mouse about until the code is back (the page looks at the mouse once in 500 ms)
    t0 = time.time(); i = 0
    while time.time() - t0 < t and ev(pg, "!!fx.away"): i += 1; pg.mouse.move(400 + 60 * (i % 2), 300 + 40 * (i % 2)); time.sleep(.1)
def woke(pg, t=10): return waits(pg, "!fx.away", 'the code back', t)

BIN = build()
with browser() as br:
    srv = start(BIN, d, cwd=REPO, home=tempfile.mkdtemp(prefix='home-', dir=TMP))
    pg = page(br, srv.url, INIT_SEND); ready(pg); open_file(pg, 'app.ts'); time.sleep(.3)
    check('defaults: effects all, idle 8 min = 480000 ms, the constant FX_IDLE is 480000, cap 180',
          ev(pg, "[fx.mode, fxIdleMs(), FX_IDLE, FX_CAP, lsGet('beacon-fx', 0)]") == [0, 480000, 480000, 180, 0], ev(pg, "[fx.mode, fxIdleMs(), FX_IDLE, FX_CAP]"))
    check('effects on, nothing typed yet: no canvas', ev(pg, "!$('fx')"))
    ev(pg, "const i = starts[5] + 30; ta.focus(); ta.setSelectionRange(i, i); reveal(); draw()")

    # 1. slow typing: at most one particle per character; fast typing: a trail; a held key never passes the cap
    c0 = counts(pg); pg.focus('#ta')
    for ch in 'slowtyping': key(pg, ch, .32)
    wait(pg, "!!$('fx') && !fx.pend.n", 'the sparks made', 20); c1 = counts(pg); check('slow typing: at most one spark per character', c1['s'] - c0['s'] <= 10 and c1['p'] == c0['p'], [c0, c1])
    check('the canvas is inside the editor, pointer-events none', ev(pg, "$('fx').parentElement === $('ed') && getComputedStyle($('fx')).pointerEvents === 'none'"))
    # the density follows the real time between the keys (3 and more a key under 140 ms): a loaded machine may type slower than asked, such a round is not
    # fast typing and is typed again; the sparks of the last keys are made in the next frame
    ev(pg, "(() => { let t = 0; window.__gaps = []; ta.addEventListener('input', () => { const n = performance.now(); __gaps.push(Math.round(n - t)); t = n; }); })()")
    for _ in range(12):
        wait(pg, "!fx.P.length && !fx.pend.n", 'no sparks', 20); c1 = counts(pg); ev(pg, "__gaps.length = 0")
        pg.keyboard.type('fasttypingmakesatrail', delay=35); wait(pg, "!fx.pend.n", 'the sparks made', 20); c2 = counts(pg); gaps = ev(pg, "__gaps")[1:]
        if max(gaps) < 140: break
    check('fast typing: a trail (≥ 3 sparks per character on average)', max(gaps) < 140 and c2['s'] - c1['s'] >= 3 * 21 and c2['n'] > 20, [c1, c2, gaps])
    if SHOTS: pg.keyboard.type('xxxxxxxxxx', delay=30); pg.screenshot(path=os.path.join(SHOTS, 'f7-sparks.png'))
    ev(pg, "fx.max = 0"); pg.keyboard.type('h' * 160, delay=8); wait(pg, "!fx.pend.n", 'the sparks made', 20); c3 = counts(pg)
    check('a held key: the particles never pass the cap of 180', 0 < c3['max'] <= 180, c3)
    wait(pg, "fx.P.length === 0 && !fx.live", 'the particles gone', 20)
    check('the particles fade in less than a second', ev(pg, "fx.P.every(p => p.max < 1)"))

    # 2. no particles: the frame call returns at once, no drawing for 1 s
    dr = ev(pg, "fx.draws"); time.sleep(1); check('nothing alive: no canvas work over 1 s', ev(pg, "fx.draws") == dr and ev(pg, "!fx.live"), [dr, ev(pg, "fx.draws")])

    # 3. one puff for paste, undo, redo, Cmd+D, comment toggle; dust for Backspace
    for name, act in [('paste of 200 lines', lambda: pg.keyboard.insert_text('\n'.join(f'pasted{i}();' for i in range(200)))), ('undo', lambda: key(pg, 'Meta+z', .05)),
                      ('redo', lambda: key(pg, 'Meta+Shift+z', .05)), ('Cmd+D', lambda: key(pg, 'Meta+d', .05)), ('comment toggle', lambda: key(pg, 'Meta+/', .05))]:
        pg.focus('#ta'); a = counts(pg); act(); wait(pg, "!fx.pend.puff && !fx.pend.n", 'the puff made', 20); b = counts(pg)
        check(f'{name}: one puff, no sparks, a bounded count', b['p'] - a['p'] == 1 and b['s'] == a['s'] and b['n'] <= 14 + a['n'], [a, b])
    a = counts(pg); pg.keyboard.type('abcdefgh', delay=40); wait(pg, "!fx.pend.n", 'sparks made', 20); b0 = counts(pg)
    for _ in range(8): key(pg, 'Backspace', .04)
    wait(pg, "!fx.pend.dust", 'dust made', 20); b = counts(pg); check('Backspace: pale dust, no sparks, no puff', b['d'] - b0['d'] >= 4 and b['s'] == b0['s'] and b['p'] == b0['p'], [b0, b])
    dust = ev(pg, "fx.P.filter(p => p.vy > 0).length"); check('the dust falls', dust > 0, dust)

    # 4. the start point: a long line mid-way, a scrolled file, three code sizes, three heights, terminal open and closed
    key(pg, 'Meta+s', .6)
    open_file(pg, 'long.ts'); ev(pg, "const i = starts[1] + 200; ta.focus(); ta.setSelectionRange(i, i); reveal(); draw()"); time.sleep(.3)
    spark_at(pg, 'mid-way in a long line, scrolled sideways')
    ev(pg, "const i = starts[150] + 3; ta.focus(); ta.setSelectionRange(i, i); reveal(); draw()"); time.sleep(.3)
    spark_at(pg, 'in a scrolled file')
    for s in (0, 1, 2): ev(pg, f"setSize({s})"); time.sleep(.4); ev(pg, "reveal(); draw()"); time.sleep(.2); spark_at(pg, f'code size {s}')
    ev(pg, "setSize(1)")
    for h in (0, 1, 2): ev(pg, f"setEdH({h})"); time.sleep(.5); ev(pg, "reveal(); draw()"); time.sleep(.2); spark_at(pg, f'editor height {h}')
    ev(pg, "setEdH(0)"); time.sleep(.4)
    ev(pg, "termToggle(true, true)"); time.sleep(.5); ev(pg, "ta.focus(); reveal(); draw()"); time.sleep(.2); spark_at(pg, 'terminal open')
    ev(pg, "termToggle(false, true)"); time.sleep(.5); ev(pg, "ta.focus(); reveal(); draw()"); time.sleep(.2); spark_at(pg, 'terminal closed')

    # 4b. the start point against the painted text (a Range in #hl, not the effects' own arithmetic), at column ≥ 90 of a long line: fonts 1, 2
    # (Martian Mono) and 4 of the font switch × code sizes 0 and 2 × a plain line, a line with tabs, a line with wide characters, a line scrolled
    # sideways; ± 3 px. Then the save wave's centre, and the screensaver's characters 1 and 80 of a line in Martian Mono
    open_file(pg, 'wide.ts'); time.sleep(.3); bad, n = [], 0
    for f in (0, 1, 3):
        for s in (0, 2):
            ev(pg, f"setFont({f}); setSize({s})"); pg.evaluate("document.fonts.ready.then(() => 1)"); time.sleep(.5)
            for ln, col, what in ((0, 90, 'plain'), (1, 90, 'tabs'), (2, 90, 'wide'), (0, 250, 'scrolled sideways')):
                ev(pg, f"(() => {{ const i = starts[{ln}] + {col}; ta.focus(); ta.setSelectionRange(i, i); edBody.scrollLeft = 0; reveal(); draw(); }})()"); time.sleep(.15)
                ev(pg, "fx.at = null; fx.pend.n = 3; fxWant()"); waits(pg, "!!fx.at", 'sparks', 20); a, c, sl = ev(pg, AT), ev(pg, CARET), ev(pg, "edBody.scrollLeft"); n += 1
                if not (a and c and abs(a[0] - c[0]) <= 3 and abs(a[1] - c[1]) <= 3) or (what == 'scrolled sideways' and sl <= 0): bad.append([f + 1, s, what, a, c, sl])
    check(f'sparks at the painted caret ± 3 px: 3 fonts × 2 sizes × plain, tabs, wide, scrolled sideways, column ≥ 90 ({n} places)', not bad, bad)
    ev(pg, "setFont(1); setSize(1)"); pg.evaluate("document.fonts.ready.then(() => 1)"); time.sleep(.4)
    ev(pg, "(() => { const i = starts[2] + 120; ta.focus(); ta.setSelectionRange(i, i); edBody.scrollLeft = 0; reveal(); draw(); })()"); time.sleep(.3)
    wait(pg, "!fx.wave", 'no wave', 20); ev(pg, "fxSaved()"); waits(pg, "!!fx.wave", 'a wave', 20); w, c = ev(pg, "fx.wave && [fx.wave.x + hero.getBoundingClientRect().left, fx.wave.y + hero.getBoundingClientRect().top]"), ev(pg, CARET)
    check('Martian Mono: the save wave starts at the painted caret ± 3 px', bool(w and c) and abs(w[0] - c[0]) <= 3 and abs(w[1] - c[1]) <= 3, [w, c])
    wait(pg, "!fx.wave", 'the wave gone', 20)
    ev(pg, "(() => { const i = starts[0] + 5; ta.focus(); ta.setSelectionRange(i, i); edBody.scrollLeft = 0; edBody.scrollTop = 0; draw(); })()"); time.sleep(.3)
    want = ev(pg, f"[{CHX}(0, 0), {CHX}(0, 79)]"); saver(pg)
    got = ev(pg, "(() => { const h = hero.getBoundingClientRect(), r = fx.away.ch.filter(c => c.hy === fx.away.ch[0].hy); return [r[0] && r[0].hx + h.left, r[76] && r[76].hx + h.left]; })()")
    ev(pg, "fxBack()"); woke(pg)
    check('Martian Mono: the screensaver takes characters 1 and 80 of a line from where they stand ± 3 px', None not in want and None not in got and all(abs(x - y) <= 3 for x, y in zip(want, got)), [want, got])
    ev(pg, "setFont(0); setSize(1)"); time.sleep(.3)

    # 5. a save: exactly one wave; three in a row: still one
    open_file(pg, 'app.ts'); pg.focus('#ta'); wait(pg, "!fx.wave && !fx.live", 'quiet', 20)
    w0 = ev(pg, "fx.waves"); pg.keyboard.type('q', delay=0); key(pg, 'Meta+s', .9)
    check('a save: one wave, and the code brightens', ev(pg, "fx.waves") - w0 == 1, ev(pg, "fx.waves") - w0)
    wait(pg, "!fx.wave", 'the first wave gone', 4); w0 = ev(pg, "fx.waves"); s0 = ev(pg, "__saves")
    for _ in range(3): key(pg, 'Meta+s', .12)
    time.sleep(.9); check('three saves in a row: one wave', ev(pg, "fx.waves") - w0 == 1 and ev(pg, "__saves") - s0 >= 2, [ev(pg, "fx.waves") - w0, ev(pg, "__saves") - s0])

    # 6. typing cost in 5000 lines, effects on and off (ABBA, medians); the input handlers and the spawn in the next frame
    open_file(pg, 'big.ts'); time.sleep(.5)
    TYPE = """async () => { ta.focus(); ta.setSelectionRange(starts[2500], starts[2500]); let s = 0;
      for (let k = 0; k < 20; k++) { fx.kd = { t: performance.now(), mod: false }; const t0 = performance.now(); document.execCommand('insertText', false, 'x');
        await new Promise(r => requestAnimationFrame(() => r())); s += performance.now() - t0; await new Promise(r => setTimeout(r, 40)); } return s; }"""
    on, off = [], []; pg.evaluate(TYPE); time.sleep(.4)
    for want in (0, 1, 1, 0, 0, 1, 1, 0):
        ev(pg, f"fxSet({0 if want else 2})"); time.sleep(.4); (on if want else off).append(pg.evaluate(TYPE)); time.sleep(.4)
    ev(pg, "fxSet(0)"); med = lambda x: sorted(x)[len(x) // 2 - 1:len(x) // 2 + 1]; ta_, tb = sum(med(off)) / 2, sum(med(on)) / 2
    print(f'      typing 20 keys in 5000 lines (input to next frame): effects off {ta_:.1f} ms, on {tb:.1f} ms')
    check('5000 lines: typing with effects within +15 % (or +2 ms) of typing without', tb <= max(ta_ * 1.15, ta_ + 2), [off, on])
    key(pg, 'Meta+z', .3); key(pg, 'Meta+s', .5)

    # 7. the screensaver starts after the idle time; not with a window open, a command running, no file, a hidden tab
    open_file(pg, 'app.ts'); ev(pg, "const i = starts[6] + 10; ta.focus(); ta.setSelectionRange(i, i + 5); edBody.scrollTop = 3 * LH; draw()"); time.sleep(.3)
    ev(pg, "window.__fxIdle = 1500; fx.act = performance.now(); fxArm()")
    check('idle 1.5 s (test override): the screensaver starts by itself', waits(pg, "!!fx.away", 'the screensaver', 4))
    check('the painted code is hidden, the caret is transparent, the glyphs have the highlighting colours',
          ev(pg, "getComputedStyle(hl).visibility === 'hidden' && getComputedStyle(ta).caretColor === 'rgba(0, 0, 0, 0)' && fx.away.ch.length > 50"))
    key(pg, 'Shift', .2); woke(pg)
    ev(pg, "window.__fxIdle = 2500; fx.act = performance.now(); fxArm()"); b = ev(pg, "edBody.getBoundingClientRect()"); pg.mouse.move(b['x'] + 200, b['y'] + 60)
    for _ in range(5): time.sleep(.9); pg.mouse.wheel(0, 30 if _ % 2 else -30)
    check('wheel scrolling every second: no screensaver past the idle time', ev(pg, "!fx.away"))
    ev(pg, "fx.act = performance.now(); fxArm()"); time.sleep(1.3)
    ev(pg, "edBody.scrollTop += 2 * LH"); time.sleep(1.5)
    check('scrolling the code (no wheel) resets the count too', ev(pg, "!fx.away"))
    ev(pg, "window.__fxIdle = 1e9; fxArm()"); ev(pg, "edBody.scrollTop = 3 * LH; draw()"); time.sleep(.2)
    blockers = [('palette', lambda: key(pg, 'Meta+p', .3), lambda: key(pg, 'Escape', .3)),
                ('search', lambda: key(pg, 'Meta+f', .3), lambda: key(pg, 'Escape', .3)),
                ('commit window', lambda: ev(pg, "$('cm').hidden = false"), lambda: ev(pg, "$('cm').hidden = true")),
                ('definition window', lambda: ev(pg, "$('df').hidden = false"), lambda: ev(pg, "$('df').hidden = true")),
                ('hidden tab', lambda: ev(pg, "Object.defineProperty(document, 'hidden', { get: () => true, configurable: true })"), lambda: ev(pg, "delete document.hidden")),
                ('no file open', lambda: ev(pg, "window.__c = cur; cur = null"), lambda: ev(pg, "cur = window.__c"))]
    for name, on_, off_ in blockers:
        on_(); r = try_leave(pg); off_(); check(f'no screensaver with {name}', not r)
        if r: key(pg, 'Shift', .2); woke(pg)
    pg.focus('#ta'); check('with nothing open the same call starts it', try_leave(pg), ev(pg, BL)); key(pg, 'Shift', .2); woke(pg)
    ev(pg, "termToggle(true, true)"); time.sleep(.4); term_run(pg, 'sleep 3', end=False)
    if waits(pg, "tm.busy", 'the command running', 3): check('no screensaver while a terminal command runs', not try_leave(pg))
    else: check('the terminal command started', False)
    wait(pg, "!tm.busy", 'the command done', 8); ev(pg, "termToggle(false, true)"); time.sleep(.3)
    if ev(pg, "!!fx.away"): key(pg, 'Shift', .2); woke(pg)

    # 8. wake: by key (letter, Cmd+S, Cmd+Z, Esc), mouse move, click, wheel, server event; everything as it was
    open_file(pg, 'app.ts'); pg.focus('#ta'); pg.keyboard.type('u', delay=0)
    ev(pg, "const i = starts[6] + 10; ta.focus(); ta.setSelectionRange(i, i + 5); edBody.scrollTop = 3 * LH; draw()"); time.sleep(.3)
    before = ev(pg, SNAP)
    for k_ in ('x', 'Meta+s', 'Meta+z', 'Escape'):
        s0 = ev(pg, "__saves"); saver(pg); key(pg, k_, .1); ok = woke(pg); time.sleep(.2); after = ev(pg, SNAP)
        check(f'the key {k_} wakes the code, reaches nothing (no text, no save, no undo), all as before', ok and after == before and ev(pg, "__saves") == s0, [k_, ok, ev(pg, "__saves") - s0, {x: (before[x], after[x]) for x in before if before[x] != after[x]}])
    # the way back takes frames, and a frame longer than 50 ms counts as 50 in the page (fxPump, stage.js): the time is taken by the same clock, which is the real one unless
    # the machine drops frames. 1.5 s: the page looks at the mouse once in 500 ms, then the code is back within 1 s
    saver(pg); ev(pg, "(() => { let l = performance.now(); window.__back = 0; const f = () => { const n = performance.now(); if (!fx.away) return; __back += Math.min(50, n - l); l = n; requestAnimationFrame(f); }; requestAnimationFrame(f); })()")
    nudge(pg, 20); ok = woke(pg, .3); ms = ev(pg, "__back"); check('a mouse move wakes the code within 1 s', ok and 0 < ms <= 1500, [ok, ms])
    ev(pg, "window.__mv = 0; fxMoveStop(); const f = fxMove; window.fxMove = function (e) { __mv++; return f(e); }; fxMoveSync()")   # count the handler runs
    time.sleep(.7); ev(pg, "__mv = 0")
    t0 = time.time(); ev(pg, "for (let i = 0; i < 100; i++) document.body.dispatchEvent(new PointerEvent('pointermove', { clientX: 200 + 4 * i, clientY: 300, bubbles: true }))"); dt = time.time() - t0   # a real mouse is too slow here: 100 events in one go
    check('100 mouse moves within 300 ms: the handler ran at most once', ev(pg, "__mv") <= 1 and dt < .5, [ev(pg, "__mv"), round(dt, 2)])
    saver(pg); b = ev(pg, "edBody.getBoundingClientRect()"); pg.mouse.click(b['x'] + 120, b['y'] + 40); ok = woke(pg); time.sleep(.2)
    check('a click wakes the code without moving the caret or selecting', ok and ev(pg, SNAP) == before, ev(pg, SNAP))
    saver(pg); pg.mouse.wheel(0, 120); ok = woke(pg); time.sleep(.2); check('the wheel wakes the code and does not scroll it', ok and ev(pg, SNAP) == before, ev(pg, "edBody.scrollTop"))
    key(pg, 'Meta+s', .6); before = ev(pg, SNAP)
    saver(pg); p = os.path.join(d, 'app.ts'); open(p, 'a').write(''); os.utime(p, None)
    check('a server event (the file touched on disk) wakes the code', woke(pg, 6))
    if ev(pg, "typeof pomoToggle === 'function'"):
        ev(pg, "pomo || pomoToggle()"); saver(pg); t1 = ev(pg, "$('pomoBtn').textContent"); time.sleep(2.2); t2 = ev(pg, "$('pomoBtn').textContent")
        check('the focus timer keeps counting under the screensaver', bool(ev(pg, "!!fx.away")) and t1 != t2, [t1, t2]); key(pg, 'Shift', .2); woke(pg); ev(pg, "pomo && pomoToggle()")

    # 9. colours: sparks in the theme's --hot, glyphs in the highlighting's colours; two themes × two looks
    RGB = "(v => { const c = document.createElement('canvas').getContext('2d'); c.fillStyle = v; const s = c.fillStyle; return [1, 3, 5].map(i => parseInt(s.slice(i, i + 2), 16)).join(','); })"
    for th in (0, 1):
        for sy in (0, 2):
            ev(pg, f"setTheme({th}); setSyn({sy})"); time.sleep(.3); pg.focus('#ta'); cs = set()
            hot = ev(pg, RGB + "(getComputedStyle(document.documentElement).getPropertyValue('--hot').trim())")
            for _ in range(8):                                                        # a quarter of the sparks is white by chance, and slow keys give one or none: more are typed until a coloured one is there
                wait(pg, "!fx.P.length && !fx.pend.n && !fx.pend.dust", 'no particles', 20); pg.keyboard.type('ww', delay=20); waits(pg, "!fx.pend.n && fx.P.length > 0", 'sparks', 3)
                cs |= set(ev(pg, "fx.P.map(p => p.c)")); key(pg, 'Backspace', .05); key(pg, 'Backspace', .05)
                if hot in cs: break
            ok1 = hot in cs and cs <= {hot, '255,255,255'}; cs = sorted(cs); saver(pg)
            kc = ev(pg, "(() => { const s = [...hl.querySelectorAll('.k')][0]; return s ? getComputedStyle(s).color : null; })()")
            gc = ev(pg, "[...new Set(fx.away.ch.map(c => c.col))]")
            check(f'theme {th} · look {sy}: sparks in --hot (and white), glyphs in the highlighting colours', ok1 and kc in gc and len(gc) >= 3, [hot, cs, kc, gc[:5]])
            key(pg, 'Shift', .2); woke(pg)
    ev(pg, "setTheme(0); setSyn(synI)")
    if SHOTS:
        saver(pg); ev(pg, "fx.away.t += 6"); time.sleep(.5); pg.screenshot(path=os.path.join(SHOTS, 'f7-saver.png')); key(pg, 'Shift', .2); woke(pg)

    # 10. the switch: three states by click, remembered; the idle time 1 → 8 → 15, remembered, hidden unless «всё»
    states = []
    for _ in range(3): pg.click('#fxBtn'); time.sleep(.1); states.append(ev(pg, "[fx.mode, $('fxBtn').textContent, $('fxBtn').classList.contains('off'), $('fxIdleBtn').textContent]"))
    check('the menu item: all → sparks only → off → all', [s[0] for s in states] == [1, 2, 0] and states[1][2] and states[0][3] == '' and states[2][3] == 'заставка 8 мин', states)
    pg.click('#fxBtn'); time.sleep(.2); m1 = ev(pg, "[fx.mode, lsGet('beacon-fx', 0)]"); pg.click('#fxBtn'); time.sleep(.2)
    check('the menu item steps the state and it is stored', m1 == [1, 1] and ev(pg, "fx.mode") == 2, m1)
    pg.focus('#ta'); key(pg, 'Alt+x', .2); dp = ev(pg, "(() => { const e = new KeyboardEvent('keydown', {code: 'KeyX', key: 'x', altKey: true, bubbles: true, cancelable: true}); ta.dispatchEvent(e); return e.defaultPrevented; })()")
    check('Alt+X does not change the mode and is not default-prevented', ev(pg, "fx.mode") == 2 and not dp, dp)
    pg.focus('#ta'); pg.keyboard.type('zz', delay=20); check('effects off: no canvas, nothing counted', ev(pg, "!$('fx') && fx.P.length === 0")); key(pg, 'Backspace'); key(pg, 'Backspace')
    check('effects off: no screensaver', not try_leave(pg))
    pg.reload(); ready(pg); open_file(pg, 'app.ts')
    check('the state survives a reload', ev(pg, "fx.mode") == 2 and ev(pg, "!$('fx')"))
    ev(pg, "fxSet(0)"); idl = []
    for _ in range(3): pg.click('#fxIdleBtn'); time.sleep(.1); idl.append(ev(pg, "[fx.idle, fxIdleMs(), $('fxIdleBtn').textContent, lsGet('beacon-fx-idle', 8)]"))
    check('the idle time: 8 → 15 → 1 → 8 minutes, stored', [x[0] for x in idl] == [15, 1, 8] and idl[1][1] == 60000 and idl[1][2] == 'заставка 1 мин' and idl[0][3] == 15, idl)
    pg.click('#fxIdleBtn'); pg.click('#fxIdleBtn'); pg.reload(); ready(pg)
    check('the idle time survives a reload (1 min = 60000 ms)', ev(pg, "[fx.idle, fxIdleMs()]") == [1, 60000], ev(pg, "[fx.idle, fxIdleMs()]"))
    ev(pg, "$('fxIdleBtn').click()")
    # 12. the code over the whole window: the scene's loop stops there (kick() refuses with edFull); here it is stopped the same way by hand
    open_file(pg, 'app.ts'); ev(pg, "fxSet(0); window.__fxIdle = 600000; const i = starts[5] + 10; ta.focus(); ta.setSelectionRange(i, i); edBody.scrollTop = 0; draw()")
    ev(pg, "window.__k0 = kick; window.edFull = true; document.documentElement.classList.add('edfull'); kick = () => { if (!window.edFull) __k0(); }; 0"); time.sleep(.3)
    ev(pg, "window.__raf = 0; window.__r0 = requestAnimationFrame; window.requestAnimationFrame = f => { __raf++; return __r0(f); }; 0")
    s0 = ev(pg, "[fx.sparks, fx.draws]"); pg.focus('#ta'); pg.keyboard.type('abc', delay=40)
    flew = waits(pg, f"fx.sparks > {s0[0]} && fx.draws > {s0[1]} && !fx.live && !fx.P.length", 'sparks flew and went out', 5)
    time.sleep(.2); ev(pg, "__raf = 0"); time.sleep(.6); quiet = ev(pg, "[__raf, running, fx.raf]")
    check('whole window: sparks fly and go out on frames of their own, then no frame is asked for', flew and quiet == [0, False, 0], [flew, quiet])
    ok = saver(pg); v0 = ev(pg, "ta.value"); key(pg, 'x', .1); back = waits(pg, "!fx.away", 'the code back', 3)
    wheel = ev(pg, "(() => { const e = new WheelEvent('wheel', { cancelable: true, bubbles: true, deltaY: 10 }); edBody.dispatchEvent(e); return e.defaultPrevented; })()")
    time.sleep(.9); click = ev(pg, "(() => { const e = new MouseEvent('click', { cancelable: true, bubbles: true }); ta.dispatchEvent(e); return e.defaultPrevented; })()")
    check('whole window: the screensaver starts, assembles on a key (the key reaches nothing), then wheel and click work', ok and back and ev(pg, "ta.value") == v0 and not wheel and not click and ev(pg, "!fx.wh && !$('ed').classList.contains('fx-away')"), [ok, back, wheel, click])
    ok = saver(pg)
    ev(pg, "Object.defineProperty(document, 'hidden', { get: () => true, configurable: true }); document.dispatchEvent(new Event('visibilitychange'))")
    gone = ev(pg, "!fx.away && !$('ed').classList.contains('fx-away') && !fx.eatK.size && !fx.eatM && getComputedStyle(hl).visibility !== 'hidden'")
    ev(pg, "delete document.hidden"); v0 = ev(pg, "ta.value"); pg.focus('#ta'); pg.keyboard.type('k', delay=20); typed = ev(pg, "ta.value") != v0; key(pg, 'Backspace', .05)
    check('a tab hidden during the screensaver: the code is visible at once, typing is not swallowed', ok and gone and typed, [ok, gone, typed])
    ev(pg, "window.requestAnimationFrame = __r0; window.edFull = false; document.documentElement.classList.remove('edfull'); kick = __k0; kick()"); time.sleep(.3)
    ok = saver(pg); ev(pg, "window.__ad = fxAwayDraw; fxAwayDraw = () => { throw new Error('test: a broken frame'); }; 0")
    gone = waits(pg, "!fx.away && !$('ed').classList.contains('fx-away')", 'the code back after the error', 2); ev(pg, "fxAwayDraw = __ad; 0")
    d0 = ev(pg, "fx.draws"); f0 = ev(pg, "typeof fpsN === 'number' ? fpsN : -1"); time.sleep(.4); alive = ev(pg, "running")
    check('an error in the effects\' frame: the code is back, the scene\'s loop goes on', ok and gone and alive, [ok, gone, alive])
    ev(pg, "delete window.__fxIdle; fx.act = performance.now(); fxArm()")
    errs = pg.errs[:]; pg.close()

    # 10b. effects on, no screensaver: fx is invisible to the pointer. Real clicks on a radar light, a left-menu item and the code, right after
    # the page loads, right after mouse movement and right after typing (sparks alive)
    TW = ['b/two.ts', 'c/three.ts', 'd/four.ts', 'e/five.ts']; d2 = project({'app.ts': APP, **{f: 'let n = 2;\n' for f in TW}}, git=True)
    for f in TW: open(os.path.join(d2, f), 'a').write('// changed\n')
    srv2 = start(BIN, d2, cwd=REPO, home=tempfile.mkdtemp(prefix='home-', dir=TMP)); pg3 = page(br, srv2.url, NOGL); ready(pg3)
    if not ev(pg3, "$('pal').hidden"): key(pg3, 'Escape', .05)
    wait(pg3, "rd.lay && rd.chg.length === 4", 'four lights on the radar', 15)
    LIGHT = "(f => [f.x + 6, f.y])(rd.lay.list.find(f => (e => e === rdC || !!(e && e.closest && e.closest('.rd-hit')))(document.elementFromPoint(f.x + 6, f.y))))"   # a light no caption or button covers
    TWO = ev(pg3, "rd.lay.list.find(f => (e => e === rdC || !!(e && e.closest && e.closest('.rd-hit')))(document.elementFromPoint(f.x + 6, f.y))).path")
    t0 = ev(pg3, "[performance.now(), fx.mode, !!fx.away]"); pg3.mouse.click(*ev(pg3, LIGHT))
    check('right after the page loads: a real click 6 px off a radar light opens the file', waits(pg3, f"cur && cur.path === {TWO!r}", 'opened', 4), t0)
    for pre in ('mouse movement', 'typing'):
        def before():
            if pre == 'typing':                                                    # the sparks are made in the next frame; keys that came slowly may give none: typed again
                pg3.focus('#ta')
                for _ in range(5):
                    pg3.keyboard.type('xyz', delay=25)
                    if waits(pg3, "fx.P.length > 0 && !fx.away", 'sparks alive', 2): return True
                return False
            for i in range(4): pg3.mouse.move(300 + i * 15, 300 + i * 9)
            return ev(pg3, "!fx.away")
        open_file(pg3, 'app.ts'); time.sleep(.3); ev(pg3, "ta.focus(); ta.setSelectionRange(0, 0)")
        row = ev(pg3, "(r => [r.left + 40, r.top + r.height / 2])(document.querySelector('#hl').children[4].getBoundingClientRect())")
        ok = before(); pg3.mouse.click(*row); at = waits(pg3, "caret()[0] === 4", 'the caret on the line')
        check(f'right after {pre}: a click in the code places the caret on that line', ok and at, [ok, ev(pg3, "caret()")])
        i0 = ev(pg3, "fx.idle"); ok = before(); pg3.mouse.click(*ev(pg3, "(r => [r.left + r.width / 2, r.top + r.height / 2])($('fxIdleBtn').getBoundingClientRect())")); went = waits(pg3, f"fx.idle !== {i0}", 'the idle time switched')
        check(f'right after {pre}: a click on a left-menu item works', ok and went, [ok, i0, ev(pg3, "fx.idle")])
        ok = before(); pg3.mouse.click(*ev(pg3, LIGHT))
        check(f'right after {pre}: a real click 6 px off a radar light opens the file', ok and waits(pg3, f"cur && cur.path === {TWO!r}", 'opened', 4), ok)
    errs += pg3.errs; pg3.context.close(); stop(srv2)

    # 11. reduced motion: nothing is created
    pg2 = page(br, srv.url, NOGL); pg2.emulate_media(reduced_motion='reduce'); pg2.reload(); ready(pg2); open_file(pg2, 'app.ts'); pg2.focus('#ta')
    pg2.keyboard.type('reduced', delay=30); key(pg2, 'Meta+s', .5)
    check('prefers-reduced-motion: no canvas, no particles, no screensaver', ev(pg2, "!$('fx') && fx.sparks === 0 && fx.waves === 0") and not try_leave(pg2))
    for _ in range(7): key(pg2, 'Backspace', .02)
    key(pg2, 'Meta+s', .4); errs += pg2.errs
    check('console clean', not errs, errs)
done('f7')
