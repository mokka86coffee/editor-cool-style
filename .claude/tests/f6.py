# F6: the last step of Alt+E is the whole window (html.edfull, js/editor/height.js, css/editor/code.css): the code area covers the viewport above
# the scene, the menu, the beacon and the terminal; typing, more rows, the palette and the search window above it, the strip at its right edge,
# the scene loop asleep, the terminal stepping it back; the next press restores every rect; a reload keeps the size; a clean console.
#   python3 .claude/tests/f6.py        (F6_SHOT=<file.png>: also a 1440×900 screenshot of the whole-window size)
from beacon_test import *

BIG = '\n'.join(f'function f{i}(a: number): number {{ return a * {i} + {i % 7}; }} // line {i}' for i in range(400)) + '\n'
d = project({'big.ts': BIG}, git=True)
RECTS = "['ed', 'side', 'ring', 'termBtn'].map(id => { const r = $(id).getBoundingClientRect(); return [id, Math.round(r.left), Math.round(r.top), Math.round(r.width), Math.round(r.height)]; })"
IN_ED = "(([x, y]) => { const e = document.elementFromPoint(x, y); return !!e && !!e.closest('#ed'); })"
ROWS = "Math.floor(edBody.clientHeight / LH)"
def alt_e(pg): pg.focus('#ta'); key(pg, 'Alt+KeyE', .3)

BIN = build()
with browser() as br:
    srv = start(BIN, d, cwd=REPO, home=tempfile.mkdtemp(prefix='home-', dir=TMP))
    pg = page(br, srv.url); ready(pg); open_file(pg, 'big.ts'); wait(pg, "mmap.shown && mmap.d === cur", 'the strip'); time.sleep(.3)
    r0 = ev(pg, RECTS); hit0 = ev(pg, "['termBtn', 'gitBtn'].map(id => { const r = $(id).getBoundingClientRect(); return [r.left + r.width / 2, r.top + r.height / 2]; })")
    ring0 = ev(pg, "[bx, by]")

    # 1. the terminal open and focused, then sizes 2 and 3: the terminal hides, the code area covers the window
    if not ev(pg, "tm.on"): key(pg, 'Alt+KeyT', .3)
    wait(pg, "tm.on && !$('term').hidden", 'the terminal'); pg.focus('#tmIn')
    alt_e(pg); wait(pg, "edHi === 1 && !edFull", 'size 2'); rows2 = ev(pg, ROWS)
    pg.focus('#tmIn'); key(pg, 'Alt+KeyE', .3); wait(pg, "edFull && document.documentElement.classList.contains('edfull')", 'size 3'); time.sleep(.3)
    g = ev(pg, "(() => { const r = $('ed').getBoundingClientRect(); return [r.width * r.height / (innerWidth * innerHeight), getComputedStyle($('ed')).backgroundColor]; })()")
    pts = ev(pg, "[[30, 30], [innerWidth - 30, 30], [30, innerHeight - 30], [innerWidth - 30, innerHeight - 30], [innerWidth / 2, innerHeight / 2]]")
    inside = [ev(pg, IN_ED + f"({p})") for p in pts]
    check('size 3: the code area covers ≥ 96 % of the window on an opaque ground; the four corners (30 px in) and the centre hit it', g[0] >= .96 and inside == [True] * 5 and g[1].startswith('rgb(') , [g, inside])
    under = [ev(pg, IN_ED + f"({p})") for p in hit0 + [ring0]]
    check('the menu button, the git mark and the beacon ring are under it, the open terminal hidden, the focus in the code', under == [True] * 3 and ev(pg, "tm.on && !$('term').offsetParent && document.activeElement === ta"), under)
    time.sleep(.3); check('the scene loop sleeps while the code covers the window', ev(pg, "!running"))

    # 2. more rows than size 2; typing at line 380 works and the caret line is in view
    rows3 = ev(pg, ROWS)
    pg.evaluate("() => { ta.focus(); const i = starts[380]; ta.setSelectionRange(i, i); reveal(); draw(); }"); pg.keyboard.type('QQ'); time.sleep(.3)
    t = ev(pg, "(() => { const b = edBody.getBoundingClientRect(), y = ta.getBoundingClientRect().top + 380 * LH; return [lineText(380, ta.value).startsWith('QQ'), y >= b.top && y + LH <= b.bottom]; })()")
    check('more rows than at size 2; typed text lands at line 380 and that line is in view', rows3 > rows2 and t == [True, True], [rows2, rows3, t])

    # 3. the strip inside the code area, at its right edge; the tabs show along the top
    m = ev(pg, "(() => { const e = $('ed').getBoundingClientRect(), m = $('map').getBoundingClientRect(), p = parseFloat(getComputedStyle($('ed')).paddingRight); return [!$('map').hidden, m.left >= e.left && m.right <= e.right && m.top >= e.top && m.bottom <= e.bottom, Math.round(e.right - p - m.right)]; })()")
    tb = ev(pg, "(() => { const t = document.querySelector('#tabs .tab.on'); if (!t) return null; const r = t.getBoundingClientRect(); const e = document.elementFromPoint(r.left + r.width / 2, r.top + r.height / 2); return !!e && t.contains(e); })()")
    check('the minimap is inside the code area at its right edge; the open file\'s tab is visible and clickable', m[0] and m[1] and abs(m[2]) <= 1 and tb, [m, tb])

    # 4. the palette and the search window above it
    key(pg, 'Meta+p', .3); pa = waits(pg, "!$('pal').hidden", 'palette', 3) and ev(pg, "(() => { const r = $('palIn').getBoundingClientRect(); return document.elementFromPoint(r.left + 20, r.top + r.height / 2) === $('palIn'); })()")
    key(pg, 'Escape', .3); pg.focus('#ta'); key(pg, 'Meta+f', .3); pg.keyboard.type('f12'); time.sleep(.4)
    pk = waits(pg, "!$('peek').hidden", 'search', 3) and ev(pg, "(() => { const r = $('peek').getBoundingClientRect(); const e = document.elementFromPoint(r.left + r.width / 2, r.top + 30); return !!e && $('peek').contains(e); })()")
    key(pg, 'Escape', .3)
    check('the palette and the search window open above it and take the pointer', pa and pk, [pa, pk])

    if os.environ.get('F6_SHOT'): ev(pg, "edBody.scrollTop = 0"); time.sleep(.3); pg.screenshot(path=os.environ['F6_SHOT'])

    # 5. a reload keeps size 3; the next press restores every rect of size 1
    pg.reload(); ready(pg); open_file(pg, 'big.ts'); time.sleep(.3)
    check('a reload keeps the whole-window size', ev(pg, "edFull && edHi === 2 && document.documentElement.classList.contains('edfull')"))
    alt_e(pg); wait(pg, "edHi === 0 && !edFull", 'size 1'); time.sleep(.3); r1 = ev(pg, RECTS)
    check('the next press: size 1, the code area, menu, ring and terminal button where they were', r1 == r0 and ev(pg, "!document.documentElement.classList.contains('edfull')"), [r0, r1])

    # 6. the terminal key while the code covers the window: back to size 1, the terminal open
    alt_e(pg); alt_e(pg); wait(pg, "edFull", 'size 3 again'); key(pg, 'Alt+KeyT', .4)
    check('Alt+T at size 3 brings the code area back to size 1 and opens the terminal', ev(pg, "!edFull && edHi === 0 && tm.on && !!$('term').offsetParent && document.activeElement === tmIn"))

    # 7. D137: an Alt chord Beacon takes types nothing. On a Mac Option+letter is a character, Option+E a dead key: Safari begins a composition with ´
    # even when the keydown is cancelled, and the relayout of the new size commits it. Emulated here: the keydown as Safari sends it, then the browser
    # inserting the character anyway (beforeinput + input); for E the commit after the size changed. Option+U, which Beacon does not take, keeps its accent.
    ev(pg, """window.__put = (d, type, cancel, comp) => { const b = new InputEvent('beforeinput', { inputType: type, data: d, isComposing: comp, bubbles: true, cancelable: cancel });
      ta.dispatchEvent(b); if (cancel && b.defaultPrevented) return; ta.setRangeText(d, ta.selectionStart, ta.selectionEnd, 'end');
      ta.dispatchEvent(new InputEvent('input', { inputType: type, data: d, isComposing: comp, bubbles: true })); }""")
    MAC = """(([code, key, data, comp, shift]) => { const kd = new KeyboardEvent('keydown', { code, key, altKey: true, shiftKey: !!shift, bubbles: true, cancelable: true });
      ta.dispatchEvent(kd); if (comp) ta.dispatchEvent(new CompositionEvent('compositionstart', { data: '', bubbles: true }));
      if (data) window.__put(data, comp ? 'insertCompositionText' : 'insertText', !comp, !!comp); return kd.defaultPrevented; })"""
    COMMIT = "(d => { ta.dispatchEvent(new CompositionEvent('compositionend', { data: d, bubbles: true })); window.__put(d, 'insertFromComposition', false, false); })"
    pg.focus('#ta'); ev(pg, "ta.setSelectionRange(0, 0)"); t0 = text(pg); h0 = ev(pg, "edHi")
    ev(pg, MAC + "(['KeyE', 'Dead', '´', true])"); wait(pg, f"edHi === {(h0 + 1) % 3}", 'the next size by Option+E'); time.sleep(.6)
    t1 = text(pg); ev(pg, COMMIT + "('´')"); time.sleep(.3); t2 = text(pg)
    check('Option+E as Safari sends it (dead key ´, composition, commit after the size changed): the size steps, the text stays', t1 == t0 and t2 == t0, [t1[:12], t2[:12]])
    ev(pg, MAC + "(['KeyE', '´', '´', false, true])"); time.sleep(.4); ev(pg, "setEdH(" + str(h0) + ")")
    left = []
    for code, ch in [('KeyA', 'å'), ('KeyG', '©'), ('KeyM', 'µ'), ('KeyO', 'ø'), ('KeyK', '˚'), ('KeyT', '†'), ('Equal', '≠'), ('Minus', '–'), ('Digit1', '¡')]:
        ev(pg, MAC + f"(['{code}', '{ch}', '{ch}', false])"); time.sleep(.3)
        if code == 'KeyK': key(pg, 'Escape', .3)
        elif code in ('KeyG', 'KeyM', 'KeyO', 'KeyT', 'Equal', 'Minus'): ev(pg, MAC + f"(['{'Minus' if code == 'Equal' else 'Equal' if code == 'Minus' else code}', '', '', false])"); time.sleep(.3)
        pg.focus('#ta'); ev(pg, "ta.setSelectionRange(0, 0)")
        if text(pg) != t0: left.append(code)
    check('Option+Shift+E, A, G, M, O, K, T, =, −, 1 as on a Mac: the command runs, its character stays out of the text', not left, left)
    time.sleep(1.2); pg.keyboard.type('x'); time.sleep(.2)
    check('a plain key after them types as always', text(pg) == 'x' + t0, text(pg)[:12])
    ev(pg, MAC + "(['KeyU', 'Dead', '¨', true])"); ev(pg, "ta.dispatchEvent(new CompositionEvent('compositionend', { data: '¨', bubbles: true }))"); time.sleep(.2)
    check('Option+U, which Beacon does not take, still begins an accent in the text', text(pg) == 'x¨' + t0, text(pg)[:12])

    check('console clean', not pg.errs, pg.errs)
    stop(srv)
done('f6')
