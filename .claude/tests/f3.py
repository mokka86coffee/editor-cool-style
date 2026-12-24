# F3: the minimap «созвездие» (#map: a canvas of dots and a frame, js/scene/minimap.js) at the right edge of the code. The strip and the end of a
# long line; dots by line length; a changed line in the theme colour and back after undo; a search match in white; the frame follows scrolling
# without a repaint; click and drag; typing cost in a 50 000-line file with and without the strip; the switch and its memory; theme; reduced
# motion; the cards above the strip; a clean console.
#   python3 .claude/tests/f3.py        (F3_SHOTS=<folder>: also two screenshots for the owner, default theme and «лёд»)
from beacon_test import *

LONG = 'const longLine = "' + 'x' * 380 + '"; // ZZEND'
BIG = ([f'const longName{i:02d} = "{"abcdefghij" * 5}";' for i in range(50)] + [''] * 50
       + [('  ' * (i % 4)) + f'value{i} = compute(value{i - 1}, {i}); // needle' if i == 199 else ('  ' * (i % 4)) + f'value{i} = compute(value{i - 1}, {i});' for i in range(100, 300)])
BIG[10] = LONG; BIG[120] = 'function target() { return 1; }'; BIG[121] = 'target();'
LONGF = [('  ' * (i % 4)) + f'const v{i} = compute(v{i - 1}, {i});' for i in range(1500)]
HUGE = [f'const h{i} = {i}; // line of the huge file' for i in range(50000)]
J = lambda ls: '\n'.join(ls) + '\n'
d = project({'big.ts': J(BIG), 'huge.ts': J(HUGE), 'long.ts': J(LONGF), 'short.ts': J([f'let s{i} = {i};' for i in range(20)])}, git=True)

INIT_RAF = """window.__raf = []; (() => { const R = window.requestAnimationFrame.bind(window); window.requestAnimationFrame = f => { __raf.push(String(new Error().stack)); return R(f); }; })()"""
# pixels of the strip in the rows of lines a..b (from 0): lit (alpha > 20), alpha sum, theme-coloured, white, and near the gutter's mark colours: red (deletion, red-dominant), amb (changed), grn (added)
PIX = """([a, b]) => { const c = document.querySelector('#map canvas'), x = c.getContext('2d'), k = mmap.k, y0 = Math.max(0, Math.floor(k * (6 + a * mmap.pitch) - 2 * k)), y1 = Math.min(c.height, Math.ceil(k * (6 + (b + 1) * mmap.pitch) + 2 * k));
  const p = x.getImageData(0, y0, c.width, Math.max(1, y1 - y0)).data, h = getComputedStyle(document.documentElement).getPropertyValue('--hot').trim().replace('#', ''), H = [0, 2, 4].map(i => parseInt(h.slice(i, i + 2), 16));
  const C = c => c.match(/\\d+/g).map(Number), D = C(mmap.col.del), M = C(mmap.col.chg), N = C(mmap.col.add), near = (i, X) => Math.abs(p[i] - X[0]) + Math.abs(p[i + 1] - X[1]) + Math.abs(p[i + 2] - X[2]) < 45;
  let lit = 0, sum = 0, hot = 0, white = 0, red = 0, amb = 0, grn = 0;
  for (let i = 0; i < p.length; i += 4) { const A = p[i + 3]; if (A > 20) lit++; sum += A; if (A > 150 && Math.abs(p[i] - H[0]) + Math.abs(p[i + 1] - H[1]) + Math.abs(p[i + 2] - H[2]) < 45) hot++; if (A > 200 && p[i] > 235 && p[i + 1] > 235 && p[i + 2] > 235) white++; if (A > 150 && p[i] > p[i + 1] + 90 && p[i] > p[i + 2] + 90 && near(i, D)) red++; if (A > 150 && near(i, M)) amb++; if (A > 150 && near(i, N)) grn++; }
  return { lit, sum, hot, white, red, amb, grn }; }"""
def painted(pg): wait(pg, "mmap.col && !mmap.q && !mmap.t && mmap.s === starts && mmap.d === cur && mmap.mk === (cur && cur.marks) && mmap.hits === mapHits()", 'the strip painted anew', 20)   # a new theme drops the colours (mmap.col = null) until the next frame paints, however late that frame is
def pix(pg, a, b): painted(pg); return pg.evaluate(PIX, [a, b])
def redraws(pg): return ev(pg, "mmap.redraws")
def settle(pg, t=.35): time.sleep(t)
def caret_to(pg, line, col=0): pg.evaluate("([l, c]) => { ta.focus(); const i = starts[l] + c; ta.setSelectionRange(i, i); reveal(); draw(); }", [line, col])
# the messages as the server's answers set them (diag.js: dgAsk → dgIndex → queueDraw); e, w: the line of an error and of a warning, 0 for none
def dg_set(pg, e, w):
    pg.evaluate("""([e, w]) => { cur.dg = { text: ta.value, edit: -1, at: 0, by: null,
      ts: e ? [{ line: e, col: 3, endLine: e, endCol: 9, sev: 'error', msg: 'Type error.', code: '2322' }] : [],
      lint: w ? [{ line: w, col: 1, endLine: w, endCol: 6, sev: 'warn', msg: 'Unused.', code: 'no-unused-vars' }] : [] }; dgIndex(cur.dg); queueDraw(); }""", [e, w]); waits(pg, "!mapDgOld()", 'the beacons follow', 5)   # the next frame, late on a busy machine
# the beacons on the strip: line, kind, the core's animation, its colour [r, g, b], the centre x, y, the core's fill alpha (0: a ring)
def beacons(pg): return ev(pg, """[...document.querySelectorAll('#map .mdg')].map(b => { const s = getComputedStyle(b, '::before'), r = b.getBoundingClientRect(),
  c = (s.borderTopColor || '').match(/[\\d.]+/g).map(Number), f = (s.backgroundColor.match(/[\\d.]+/g) || [0, 0, 0, 0]).map(Number);
  return [+b.dataset.line, b.classList.contains('error') ? 'error' : 'warn', s.animationName, c, r.left + r.width / 2, r.top + r.height / 2, f.length > 3 ? f[3] : 1]; })""")
SHOTS = os.environ.get('F3_SHOTS')

BIN = build()
with browser() as br:
    srv = start(BIN, d, cwd=REPO, home=tempfile.mkdtemp(prefix='home-', dir=TMP))
    pg = page(br, srv.url); pg.set_viewport_size({'width': 1280, 'height': 800}); ready(pg)
    open_file(pg, 'big.ts'); wait(pg, "mmap.shown && mmap.d === cur && mmap.redraws > 0", 'the strip painted'); settle(pg)

    # 1. the strip at the right edge, the code area left of it: the end of the long line, scrolled to with End, stands left of the strip
    caret_to(pg, 10); key(pg, 'Meta+ArrowRight', .3)          # the end of the line (End on a Mac scrolls the page)
    g = ev(pg, "(() => { const m = $('map').getBoundingClientRect(), e = $('ed').getBoundingClientRect(), b = edBody.getBoundingClientRect(), l = lineText(10, ta.value);"
               " const x = b.left + GUT + 16 + colX(l, l.length) - edBody.scrollLeft; return { w: Math.round(m.width), right: Math.round(e.right - m.right), gap: Math.round(m.left - b.right), end: Math.round(m.left - x), endIn: x <= b.right, sl: edBody.scrollLeft }; })()")
    check('the strip is 58 px at the right edge; the end of a long line after Cmd+→ is in view, left of the strip', g['w'] == 58 and g['right'] == 0 and g['gap'] >= 4 and g['end'] > 0 and g['endIn'] and g['sl'] > 0, g)
    # 1b. scrolled to the very end: the right edge of the long line's last character, as drawn, is left of the strip
    ev(pg, "edBody.scrollLeft = 1e9"); time.sleep(.2)
    e2 = ev(pg, "(() => { const w = document.createTreeWalker($('hl'), NodeFilter.SHOW_TEXT); let n; while ((n = w.nextNode()) && !n.data.endsWith('ZZEND')); if (!n) return null;"
                " const r = document.createRange(); r.setStart(n, n.data.length - 1); r.setEnd(n, n.data.length); return [r.getBoundingClientRect().right, $('map').getBoundingClientRect().left, edBody.scrollLeft]; })()")
    check('scrolled to the end with the strip on, the right edge of the last character of a long line is left of the strip', bool(e2) and e2[2] > 0 and e2[0] <= e2[1], e2)
    ev(pg, "edBody.scrollLeft = 0"); caret_to(pg, 0)

    # 2. not blank; long lines brighter than empty ones
    full, longs, empties = pix(pg, 0, 299), pix(pg, 3, 45), pix(pg, 55, 95)
    check('the canvas is not blank, and rows of long lines are brighter than rows of empty lines', full['lit'] > 200 and longs['sum'] > 5 * max(1, empties['sum']), [full['lit'], longs['sum'], empties['sum']])

    # 3. a changed line in the gutter's amber, the same after a theme change; undo takes it away
    r0 = redraws(pg); caret_to(pg, 150); pg.keyboard.insert_text('zz '); wait(pg, "cur.marks && cur.marks[150] && mmap.mk === cur.marks", 'marks painted'); settle(pg)
    hot1 = pix(pg, 149, 151)['amb']
    ev(pg, "setTheme(1)"); settle(pg, .5); hot2 = pix(pg, 149, 151)['amb']; r1 = redraws(pg)
    ev(pg, "setTheme(0)"); settle(pg, .5)
    pg.focus('#ta'); key(pg, 'Meta+z', .2); wait(pg, "!(cur.marks && cur.marks[150])", 'marks cleared', 4); settle(pg, .5)
    check('a changed line glows in the gutter\'s amber, also after a theme change, and loses it after undo', hot1 > 0 and hot2 > 0 and r1 > r0 and pix(pg, 0, 299)['amb'] == 0, [hot1, hot2, r0, r1, pix(pg, 0, 299)['amb']])

    # 3b. a deletion below the last line (flag 8 at index nLines) lights the last line's dot, as the editor's gutter shows it on the last line
    ev(pg, "window.__mk = cur.marks; const m = new Uint8Array(nLines + 1); m[nLines] = 8; cur.marks = m; draw()")
    wait(pg, "mmap.mk === cur.marks && !mmap.q", 'marks painted'); settle(pg); last = ev(pg, "nLines - 1"); p3 = pix(pg, last - 1, last)
    ev(pg, "cur.marks = window.__mk; draw()"); wait(pg, "mmap.mk === cur.marks && !mmap.q", 'marks restored'); settle(pg)
    check('a deletion at the end of the file (flag 8 below the last line) lights the last line on the strip in the gutter\'s red', p3['red'] > 0 and p3['amb'] == 0 and p3['grn'] == 0, [last, p3])

    # 3c. on the strip the gutter's colours: a deletion mark (flag 4) at line 100 red, a changed line (flag 2) at 200 amber, an added one (flag 1) at 250 green
    ev(pg, "window.__mk = cur.marks; const m = new Uint8Array(nLines + 1); m[100] = 4; m[200] = 2; m[250] = 1; cur.marks = m; draw()")
    wait(pg, "mmap.mk === cur.marks && !mmap.q", 'marks painted'); settle(pg); pd, pc, pa = pix(pg, 100, 100), pix(pg, 200, 200), pix(pg, 250, 250)
    ev(pg, "cur.marks = window.__mk; draw()"); wait(pg, "mmap.mk === cur.marks && !mmap.q", 'marks restored'); settle(pg)
    check('on the strip a deletion is red, a changed line amber, an added line green, as in the gutter', pd['red'] > 0 and pd['amb'] + pd['grn'] == 0 and pc['amb'] > 0 and pc['red'] + pc['grn'] == 0 and pa['grn'] > 0 and pa['red'] + pa['amb'] == 0, [pd, pc, pa])

    # 4. a search in the file: the match is white
    key(pg, 'Meta+f', .3); pg.keyboard.type('needle'); wait(pg, "mmap.hits && mmap.hits.length === 1", 'the match on the strip'); settle(pg)
    check('with the search window open on the file, the row of the match has white pixels, other rows none', pix(pg, 198, 200)['white'] > 0 and pix(pg, 0, 150)['white'] == 0, pix(pg, 198, 200))
    key(pg, 'Escape', .3)

    # 5. the frame: top and height by scrollTop and clientHeight, it follows scrolling without a repaint
    FR = "(() => { const b = $('map').querySelector('i'), m = $('map').getBoundingClientRect(), r = b.getBoundingClientRect(), p = mmap.pitch; return [r.top - m.top, r.height, 6 + edBody.scrollTop / LH * p, edBody.clientHeight / LH * p]; })()"
    wait(pg, "$('peek').hidden", 'the search window closed'); painted(pg); r0 = redraws(pg); out = []      # its match goes from the strip in a repaint of its own, not to be counted here
    for st in (0, 1500, 3200):
        ev(pg, f"edBody.scrollTop = {st}"); waits(pg, f"(f => Math.abs(f[0] - f[2]) <= 2)({FR})", 'the frame at the new scrollTop', 2); f = ev(pg, FR); out.append([round(v, 1) for v in f])
    check('the frame matches scrollTop/clientHeight (±2 px) and follows scrolling without a repaint', all(abs(f[0] - f[2]) <= 2 and abs(f[1] - f[3]) <= 2 for f in out) and out[0][0] < out[1][0] < out[2][0] and redraws(pg) == r0, [out, r0, redraws(pg)])

    # 6. a click at 75 % of the strip shows the line at 75 % of the file
    m = ev(pg, "(() => { const r = $('map').getBoundingClientRect(); return [r.left, r.top, r.width, r.height]; })()")
    pg.mouse.click(m[0] + 30, m[1] + m[3] * .75); time.sleep(.2)
    vis = ev(pg, "[edBody.scrollTop / LH, (edBody.scrollTop + edBody.clientHeight) / LH]")
    check('a click at 75 % of the strip height scrolls line 225 of 300 into view', vis[0] <= 225 <= vis[1], vis)

    # 6b. the click keeps the focus in the editor: a character typed after it lands in the code
    caret_to(pg, 5); pg.mouse.click(m[0] + 30, m[1] + m[3] * .5); time.sleep(.2); pg.keyboard.type('Q'); time.sleep(.2)
    fo = ev(pg, "[document.activeElement === ta, (document.activeElement || {}).id || document.activeElement.tagName, lineText(5, ta.value).startsWith('Q')]")
    if fo[2]: key(pg, 'Meta+z', .2)
    check('after a click on the strip the textarea keeps the focus and a typed character goes into the code', fo[0] and fo[2], fo)

    # 6c. a wheel in lines (deltaMode 1, Firefox) over the strip scrolls by lines
    wh = ev(pg, "(() => { edBody.scrollTop = 0; $('map').dispatchEvent(new WheelEvent('wheel', { deltaY: 3, deltaMode: 1, bubbles: true })); return [edBody.scrollTop, 3 * LH]; })()")
    check('a wheel of 3 lines over the strip scrolls the code by 3 line heights', abs(wh[0] - wh[1]) <= 1, wh)

    # 7. a drag scrolls continuously, also when the pointer leaves the strip; no text selection starts
    caret_to(pg, 5, 2); ev(pg, "edBody.scrollTop = 0"); trail = []
    pg.mouse.move(m[0] + 30, m[1] + m[3] * .2); pg.mouse.down()
    for f in (.3, .4, .5, .6): pg.mouse.move(m[0] + 30, m[1] + m[3] * f, steps=3); time.sleep(.05); trail.append(ev(pg, "edBody.scrollTop"))
    pg.mouse.move(m[0] - 500, m[1] + m[3] * .8, steps=3); time.sleep(.05); trail.append(ev(pg, "edBody.scrollTop")); pg.mouse.up()
    sel = ev(pg, "[ta.selectionStart, ta.selectionEnd, starts[5] + 2]")
    check('a drag scrolls step by step, outside the strip too, and selects no text', all(a < b for a, b in zip(trail, trail[1:])) and sel[0] == sel[1] == sel[2], [trail, sel])

    # 7b. D123: the strip is as tall as the part of the code one can read. Outside the whole-window size the code dissolves towards the bottom
    # of its area (the mask of .ed-body, css/editor/code.css), so the strip ends where that fade turns faint (--edfade), never below it over the
    # scene; in the whole window (no mask) it ends with the code area. In a 1500-line file scrolled to the end the frame is inside the strip,
    # in the middle too; a click at the strip's bottom shows the end of the file; a short file keeps 4 px a line.
    open_file(pg, 'long.ts'); wait(pg, "mmap.d === cur && mmap.n === 1501", 'the long file on the strip'); settle(pg)
    GEO = """(() => { const m = $('map').getBoundingClientRect(), b = edBody.getBoundingClientRect(), f = $('map').querySelector('i').getBoundingClientRect(),
      full = document.documentElement.classList.contains('edfull'); return { full, hi: edHi, mt: m.top, mb: m.bottom, bt: b.top, bb: b.bottom, ft: f.top, fb: f.bottom }; })()"""
    inside = lambda g: g['ft'] >= g['mt'] - .5 and g['fb'] <= g['mb'] + .5
    low = lambda g: g['mb'] <= (g['bb'] + .5 if g['full'] else g['bt'] + .8 * (g['bb'] - g['bt']))
    geo = []
    for step in range(3):
        ev(pg, "edBody.scrollTop = 1e9"); time.sleep(.3); gb = ev(pg, GEO)
        ev(pg, "edBody.scrollTop = (edBody.scrollHeight - edBody.clientHeight) / 2"); time.sleep(.3); gm = ev(pg, GEO)
        geo.append([gb['hi'], gb['full'], round(gb['mb']), round(gb['bt']), round(gb['bb']), round(gb['fb']), inside(gb), inside(gm), low(gb)])
        pg.focus('#tmIn'); key(pg, 'Meta+KeyE', 1)                   # the height animates: a scrollTop set during it may not hold
    check('1500 lines, every height step and the whole window: the strip ends with the readable code, the frame is inside it at the end and in the middle',
          len(geo) == 3 and geo[2][1] and all(g[6] and g[7] and g[8] for g in geo), geo)
    ev(pg, "edBody.scrollTop = 0"); time.sleep(.2)
    m2 = ev(pg, "(() => { const r = $('map').getBoundingClientRect(); return [r.left, r.top, r.width, r.height]; })()")
    pg.mouse.click(m2[0] + 30, m2[1] + m2[3] - 2); time.sleep(.2)
    end = ev(pg, "[edBody.scrollTop, edBody.scrollHeight - edBody.clientHeight, (edBody.scrollTop + mmap.H) / LH, nLines]")
    check('a click at the bottom of the strip in a 1500-line file scrolls to the end, the last line in the readable part', end[0] >= end[1] - 20 and end[2] >= end[3] - 1, end)
    open_file(pg, 'short.ts'); wait(pg, "mmap.d === cur && mmap.n === 21", 'the short file on the strip'); settle(pg)
    sh = ev(pg, "[mmap.pitch, $('map').getBoundingClientRect().height, mmap.H]")
    check('a short file: 4 px a line, the strip as tall as before (its height kept by mapSize)', sh[0] == 4 and abs(sh[1] - sh[2]) <= 1, sh)

    # 8. typing in a 50 000-line file with and without the strip: the input handlers' time over 20 keystrokes
    open_file(pg, 'huge.ts'); wait(pg, "mmap.d === cur && mmap.n === 50001", 'the huge file on the strip', 15); settle(pg, .6)
    TYPE = """async () => { ta.focus(); ta.setSelectionRange(starts[200], starts[200]); let s = 0;
      for (let k = 0; k < 20; k++) { const t0 = performance.now(); document.execCommand('insertText', false, 'x'); s += performance.now() - t0; await new Promise(r => setTimeout(r, 35)); } return s; }"""
    on, off = [], []; pg.evaluate(TYPE); settle(pg, .4)                          # a warm-up round, not counted
    for want in (0, 1, 1, 0, 0, 1, 1, 0):                                           # ABBA order, medians: the editor's own time per keystroke drifts
        if ev(pg, "mmap.on") != want: ev(pg, "mapToggle()")
        settle(pg, .4); (on if want else off).append(pg.evaluate(TYPE)); settle(pg, .4)
    if not ev(pg, "mmap.on"): ev(pg, "mapToggle()")
    ms = ev(pg, "mmap.ms"); med = lambda x: sorted(x)[len(x) // 2 - 1:len(x) // 2 + 1]; a, b = sum(med(off)) / 2, sum(med(on)) / 2
    print(f'      typing 20 keys in 50 000 lines: without the strip {a:.1f} ms, with {b:.1f} ms (+{(b / a - 1) * 100:.0f} %); one full repaint of the strip {ms:.1f} ms')
    check('50 000 lines: typing with the strip costs within +10 % of typing without it', b <= a * 1.10, [off, on, ms])

    # 9. the switch: off → no strip, the code area takes the width back; remembered after a reload
    open_file(pg, 'big.ts'); w_on = ev(pg, "edBody.clientWidth"); ev(pg, "$('mapBtn').click()"); time.sleep(.3)
    w_off = ev(pg, "edBody.clientWidth"); hid = ev(pg, "$('map').hidden && $('mapBtn').classList.contains('off')")
    pg.reload(); ready(pg); open_file(pg, 'big.ts'); time.sleep(.3)
    kept = ev(pg, "!mmap.on && $('map').hidden && $('mapBtn').classList.contains('off') && $('mapBtn').textContent === 'карта'")
    check('switched off: the strip goes, the code area grows by 66 px, the state survives a reload', hid and w_off - w_on == 66 and kept, [w_on, w_off, hid, kept])
    ev(pg, "$('mapBtn').click()"); time.sleep(.3)

    # 9b. TypeScript and ESLint messages (js/editor/diag.js, `cur.dg`, set here as the server's answer would set it) are beacons on the strip: an
    # error blinks red, a warning yellow (a still red dot is a deletion); only the beacons change, the dots are not repainted; a click on a beacon
    # puts the caret on its line; a message gone (fixed and saved, or its line edited) takes its beacon with it
    open_file(pg, 'big.ts'); caret_to(pg, 0); wait(pg, "!!cur.marks", 'the marks from git', 20); painted(pg); r0 = -1
    while redraws(pg) != r0: r0 = redraws(pg); settle(pg, .5)                          # the marks come from git a moment later
    dg_set(pg, 60, 120); bs = beacons(pg)
    check('an error and a warning: two beacons, on their lines, red and yellow, both blinking', [b[:2] for b in bs] == [[60, 'error'], [120, 'warn']]
          and all(b[2] != 'none' for b in bs) and bs[0][3][0] > 200 and bs[0][3][1] < 150 and bs[1][3][0] > 200 and bs[1][3][1] > 170, bs)
    check('the beacons come without repainting the dots', redraws(pg) == r0, [r0, redraws(pg)])
    for b in reversed(bs):
        out = ev(pg, "(() => { ta.blur(); return document.activeElement !== ta; })()")   # the focus out of the code (from the terminal too: checked by hand)
        pg.mouse.click(b[4], b[5]); settle(pg, .2)
        check(f'the focus out of the code, a click on the beacon of line {b[0]}: the caret on that line, the focus in the code', out and ev(pg, "[lineAt(ta.selectionStart) + 1, document.activeElement === ta]") == [b[0], True],
              ev(pg, "[lineAt(ta.selectionStart) + 1, document.activeElement === ta]"))
    dg_set(pg, 0, 120); bs = beacons(pg)
    check('the error fixed and saved: its beacon goes, the warning stays', [b[:2] for b in bs] == [[120, 'warn']], bs)
    caret_to(pg, 30); pg.keyboard.type('x'); waits(pg, "!mapDgOld()", 'the beacons follow', 5); bs = beacons(pg)
    check('an edit above the warning: its message goes, so does its beacon', bs == [], bs)
    key(pg, 'Meta+z', .2); ev(pg, "cur.dg = null; queueDraw()"); settle(pg, .2)

    # 10. reduced motion: no animation frames requested while idle
    errs = pg.errs[:]; pg.close(); pg = page(br, srv.url, INIT_RAF); pg.set_viewport_size({'width': 1280, 'height': 800}); pg.emulate_media(reduced_motion='reduce'); pg.reload(); ready(pg)
    open_file(pg, 'big.ts'); wait(pg, "mmap.shown && mmap.redraws > 0", 'the strip'); time.sleep(1); ev(pg, "__raf.length = 0"); time.sleep(1)
    raf = ev(pg, "[__raf.length, __raf.filter(s => /minimap/.test(s)).length]")
    check('prefers-reduced-motion: idle for 1 s — no animation frames from the strip (nor the page)', raf[1] == 0 and raf[0] == 0, raf)
    dg_set(pg, 60, 0); bs = beacons(pg)
    check('prefers-reduced-motion: the beacon stays, still, as a ring (not a solid dot, which is a deletion)', len(bs) == 1 and bs[0][2] == 'none' and bs[0][6] == 0, bs)
    ev(pg, "cur.dg = null; queueDraw()")

    # 11. the definition card and the revert window open above the strip
    caret_to(pg, 121, 2); key(pg, 'F12', .3); df = waits(pg, "!$('df').hidden", 'def card', 4)
    ABOVE = "(id => { const c = $(id), r = c.getBoundingClientRect(), z = +getComputedStyle(c).zIndex; return c.parentElement === $('ed').parentElement && z > +getComputedStyle($('ed')).zIndex && c.contains(document.elementFromPoint(r.left + r.width / 2, r.top + r.height / 2)); })"
    dfa = df and ev(pg, ABOVE + "('df')"); key(pg, 'Escape', .2)
    caret_to(pg, 150); pg.keyboard.insert_text('qq '); waits(pg, "cur.marks && cur.marks[150]", 'mark', 4); time.sleep(.3)
    xy = ev(pg, "(() => { const r = ta.getBoundingClientRect(); return [r.left + 3, r.top + 150.4 * LH]; })()"); ev(pg, "marksNow()")
    pg.mouse.click(*xy); rv = waits(pg, "!$('rv').hidden", 'revert card', 4); rva = rv and ev(pg, ABOVE + "('rv')"); key(pg, 'Escape', .2)
    check('the definition card and the revert window open above the strip', dfa and rva, [df, dfa, rv, rva])

    if SHOTS:
        pg.emulate_media(reduced_motion='no-preference'); ev(pg, "setTheme(0)")
        for ln in (40, 41, 42, 220, 221): caret_to(pg, ln); pg.keyboard.insert_text('// edit ')
        caret_to(pg, 60); time.sleep(.4); key(pg, 'Meta+f', .3); pg.keyboard.type('value2'); time.sleep(.8)
        ev(pg, "edBody.scrollTop = 30 * LH"); time.sleep(.4)
        pg.screenshot(path=os.path.join(SHOTS, 'f3-default.png')); ev(pg, "setTheme(1)"); time.sleep(.8)
        pg.screenshot(path=os.path.join(SHOTS, 'f3-blue.png')); ev(pg, "setTheme(0)")

    check('console clean', not errs and not pg.errs, errs + pg.errs)
    stop(srv)
done('f3')
