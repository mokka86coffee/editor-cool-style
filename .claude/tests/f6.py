# F6: the last step of Cmd+E (Ctrl+E on Windows) is the whole window (html.edfull, js/editor/height.js, css/editor/code.css): the code area covers the viewport above
# the scene, the menu, the beacon and the terminal; typing, more rows, the palette and the search window above it, the strip at its right edge,
# the scene loop asleep, the terminal stepping it back; the next press restores every rect; a reload keeps the size; a clean console.
#   python3 .claude/tests/f6.py        (F6_SHOT=<file.png>: also a 1440×900 screenshot of the whole-window size)
from beacon_test import *

BIG = '\n'.join(f'function f{i}(a: number): number {{ return a * {i} + {i % 7}; }} // line {i}' for i in range(400)) + '\n'
d = project({'big.ts': BIG}, git=True)
RECTS = "['ed', 'side', 'ring', 'termBtn'].map(id => { const r = $(id).getBoundingClientRect(); return [id, Math.round(r.left), Math.round(r.top), Math.round(r.width), Math.round(r.height)]; })"
IN_ED = "(([x, y]) => { const e = document.elementFromPoint(x, y); return !!e && !!e.closest('#ed'); })"
ROWS = "Math.floor(edBody.clientHeight / LH)"
def ed_key(pg): pg.focus('#ta'); key(pg, 'Meta+KeyE', .3)

BIN = build()
with browser() as br:
    srv = start(BIN, d, cwd=REPO, home=tempfile.mkdtemp(prefix='home-', dir=TMP))
    pg = page(br, srv.url); ready(pg); open_file(pg, 'big.ts'); wait(pg, "mmap.shown && mmap.d === cur", 'the strip'); time.sleep(.3)
    r0 = ev(pg, RECTS); hit0 = ev(pg, "['termBtn', 'gitBtn'].map(id => { const r = $(id).getBoundingClientRect(); return [r.left + r.width / 2, r.top + r.height / 2]; })")
    ring0 = ev(pg, "[bx, by]")

    # 1. the terminal open and focused, then sizes 2 and 3: the terminal hides, the code area covers the window
    if not ev(pg, "tm.on"): key(pg, 'Alt+KeyT', .3)
    wait(pg, "tm.on && !$('term').hidden", 'the terminal'); pg.focus('#tmIn')
    ed_key(pg); wait(pg, "edHi === 1 && !edFull", 'size 2'); rows2 = ev(pg, ROWS)
    pg.focus('#tmIn'); key(pg, 'Meta+KeyE', .3); wait(pg, "edFull && document.documentElement.classList.contains('edfull')", 'size 3'); time.sleep(.3)
    g = ev(pg, "(() => { const r = $('ed').getBoundingClientRect(); return [r.width * r.height / (innerWidth * innerHeight), getComputedStyle($('ed')).backgroundColor]; })()")
    pts = ev(pg, "[[30, 30], [innerWidth - 30, 30], [30, innerHeight - 30], [innerWidth - 30, innerHeight - 30], [innerWidth / 2, innerHeight / 2]]")
    inside = [ev(pg, IN_ED + f"({p})") for p in pts]
    check('size 3: the code area covers ≥ 96 % of the window on an opaque ground; the four corners (30 px in) and the centre hit it', g[0] >= .96 and inside == [True] * 5 and g[1].startswith('rgb(') , [g, inside])
    COVER = "(([x, y]) => { const e = document.elementFromPoint(x, y), c = e && e.closest('#ed'); return c ? c.id : e && (e.id || e.tagName); })"
    over = [ev(pg, COVER + f"({p})") for p in hit0 + [ring0]]
    check('the menu button, the git mark and the beacon ring are under it, no tree of functions unasked, the open terminal hidden, the focus in the code', over == ['ed'] * 3 and ev(pg, "!$('rail') && tm.on && !$('term').offsetParent && document.activeElement === ta"), over)
    check('the scene loop sleeps while the code covers the window', waits(pg, "!running", 'the loop asleep', 3))   # waits for it: under load the last frame lands late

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
    ed_key(pg); wait(pg, "edHi === 0 && !edFull", 'size 1'); end = time.time() + 3; r1 = ev(pg, RECTS)
    while r1 != r0 and time.time() < end: time.sleep(.1); r1 = ev(pg, RECTS)   # after the reload the menu is fitted late under load: wait for it, not a pause
    check('the next press: size 1, the code area, menu, ring and terminal button where they were', r1 == r0 and ev(pg, "!document.documentElement.classList.contains('edfull')"), [r0, r1])

    # 6. the terminal key while the code covers the window: back to size 1, the terminal open
    ed_key(pg); ed_key(pg); wait(pg, "edFull", 'size 3 again'); key(pg, 'Alt+KeyT', .4)
    check('Alt+T at size 3 brings the code area back to size 1 and opens the terminal', ev(pg, "!edFull && edHi === 0 && tm.on && !!$('term').offsetParent && document.activeElement === tmIn"))

    # 7. D137: an Alt chord Beacon takes types nothing. On a Mac Option+letter is a character. Emulated here: the keydown as Safari sends it, then
    # the browser inserting the character anyway (beforeinput + input). Option+U, which Beacon does not take, keeps its accent; Option+E (taken, and empty for now) and Option+S (the function tree) type nothing.
    ev(pg, """window.__put = (d, type, cancel, comp) => { const b = new InputEvent('beforeinput', { inputType: type, data: d, isComposing: comp, bubbles: true, cancelable: cancel });
      ta.dispatchEvent(b); if (cancel && b.defaultPrevented) return; ta.setRangeText(d, ta.selectionStart, ta.selectionEnd, 'end');
      ta.dispatchEvent(new InputEvent('input', { inputType: type, data: d, isComposing: comp, bubbles: true })); }""")
    MAC = """(([code, key, data, comp, shift]) => { const kd = new KeyboardEvent('keydown', { code, key, altKey: true, shiftKey: !!shift, bubbles: true, cancelable: true });
      ta.dispatchEvent(kd); if (comp) ta.dispatchEvent(new CompositionEvent('compositionstart', { data: '', bubbles: true }));
      if (data) window.__put(data, comp ? 'insertCompositionText' : 'insertText', !comp, !!comp); return kd.defaultPrevented; })"""
    pg.focus('#ta'); ev(pg, "ta.setSelectionRange(0, 0)"); t0 = text(pg)
    left = []
    for code, ch in [('KeyA', 'å'), ('KeyG', '©'), ('KeyM', 'µ'), ('KeyO', 'ø'), ('KeyK', '˚'), ('KeyT', '†'), ('Equal', '≠'), ('Minus', '–'), ('Digit1', '¡')]:
        ev(pg, MAC + f"(['{code}', '{ch}', '{ch}', false])"); time.sleep(.3)
        if code == 'KeyK': key(pg, 'Escape', .3)
        elif code in ('KeyG', 'KeyM', 'KeyO', 'KeyT', 'Equal', 'Minus'): ev(pg, MAC + f"(['{'Minus' if code == 'Equal' else 'Equal' if code == 'Minus' else code}', '', '', false])"); time.sleep(.3)
        pg.focus('#ta'); ev(pg, "ta.setSelectionRange(0, 0)")
        if text(pg) != t0: left.append(code)
    check('Option+A, G, M, O, K, T, =, −, 1 as on a Mac: the command runs, its character stays out of the text', not left, left)
    time.sleep(1.2); pg.keyboard.type('x'); time.sleep(.2)
    check('a plain key after them types as always', text(pg) == 'x' + t0, text(pg)[:12])
    ev(pg, MAC + "(['KeyU', 'Dead', '¨', true])"); ev(pg, "ta.dispatchEvent(new CompositionEvent('compositionend', { data: '¨', bubbles: true }))"); time.sleep(.2)
    check('Option+U, which Beacon does not take, still begins an accent in the text', text(pg) == 'x¨' + t0, text(pg)[:12])
    h0 = ev(pg, 'edHi'); mm0 = ev(pg, '!!RAIL.mm'); e_taken = ev(pg, MAC + "(['KeyE', 'Dead', '´', true])"); ev(pg, "ta.dispatchEvent(new CompositionEvent('compositionend', { data: '´', bubbles: true }))"); time.sleep(.4)
    check('D513: Option+E is «плита»: cancelled, it opens, the tree and the size stay, its accent stays out of the text', e_taken and ev(pg, 'slabOn') and ev(pg, '!!RAIL.mm') == mm0 and ev(pg, 'edHi') == h0 and text(pg) == 'x¨' + t0, [e_taken, mm0, ev(pg, '!!RAIL.mm'), h0, ev(pg, 'edHi'), text(pg)[:12]])
    pg.keyboard.press('Escape'); time.sleep(.2); check('Esc closes it, the focus is in the code again', ev(pg, '!slabOn && document.activeElement === ta'))

    for want in (not mm0, mm0):
        s_taken = ev(pg, MAC + "(['KeyS', 'ß', 'ß', false])"); time.sleep(.4)
        check(f'D513: Option+S is the function tree: cancelled, the tree {"opens" if want else "closes"}, the size stays, no ß in the text', s_taken and ev(pg, '!!RAIL.mm') == want and ev(pg, 'edHi') == h0 and text(pg) == 'x¨' + t0, [s_taken, ev(pg, '!!RAIL.mm'), text(pg)[:12]])

    # 7b. the order Safari really sends (WebKit, native keys): the composition and its accent come BEFORE the keydown (keyCode 229), so nothing is armed
    # unless another chord was taken within the last second. After a pause Option+E (it opens «плита», D513) types nothing, not even into the undo history.
    SAF = """(([code, data]) => { const k = (t, o) => { const e = new KeyboardEvent(t, Object.assign({ altKey: true, bubbles: true, cancelable: true }, o)); ta.dispatchEvent(e); return e.defaultPrevented; };
      k('keydown', { key: 'Alt', code: 'AltLeft' }); ta.dispatchEvent(new CompositionEvent('compositionstart', { data: '', bubbles: true })); window.__put(data, 'insertCompositionText', false, true);
      const r = k('keydown', { key: data, code, keyCode: 229, isComposing: true }); k('keyup', { key: data, code }); k('keyup', { key: 'Alt', code: 'AltLeft', altKey: false }); return r; })"""
    for pause, what in ((1.8, 'after a pause'), (.1, 'at once after another')):
        pg.focus('#ta'); time.sleep(pause); t1 = text(pg); n1 = ev(pg, 'cur.hist.length'); mm1 = ev(pg, '!!RAIL.mm'); took = ev(pg, SAF + "(['KeyE', '´'])"); time.sleep(.05 if pause > 1 else .3)
        check(f'Option+E in the order of Safari, {what}: «плита» opens, the tree stays, no accent in the text or the undo history, after Esc the focus is in the code', took and ev(pg, 'slabOn') and (pg.keyboard.press('Escape') or ev(pg, '!slabOn')) and ev(pg, '!!RAIL.mm') == mm1 and text(pg) == t1 and ev(pg, 'cur.hist.length') == n1 and ev(pg, "document.activeElement === ta"), [took, text(pg)[:12], n1, ev(pg, 'cur.hist.length')])
    time.sleep(1.2); t1 = text(pg); ev(pg, SAF + "(['KeyU', '¨'])"); time.sleep(.1)
    check('Option+U in the order of Safari keeps its accent, and Beacon knows of it', text(pg) != t1 and '¨' in text(pg) and ev(pg, 'cur.last === ta.value && cur.dirty'), text(pg)[:12])

    # 7c. what is typed after Option+E is never eaten: whether compositionend came before the keydown (the command itself ended the composition), after it, or not
    # at all; after the field was left and entered again; and text that comes with no key (dictation, a paste from the menu) once the chord is over.
    SAFE = """(end => { const k = (t, o) => ta.dispatchEvent(new KeyboardEvent(t, Object.assign({ altKey: true, bubbles: true, cancelable: true }, o))), fin = () => ta.dispatchEvent(new CompositionEvent('compositionend', { data: '´', bubbles: true }));
      k('keydown', { key: 'Alt', code: 'AltLeft' }); ta.dispatchEvent(new CompositionEvent('compositionstart', { data: '', bubbles: true })); window.__put('´', 'insertCompositionText', false, true);
      if (end === 'before') fin(); k('keydown', { key: '´', code: 'KeyE', keyCode: 229, isComposing: true }); if (end === 'after') fin(); k('keyup', { key: '´', code: 'KeyE' }); k('keyup', { key: 'Alt', code: 'AltLeft', altKey: false }); })"""
    ate = []
    for end in ('before', 'after', 'none'):
        for then in ('keys', 'refocus', 'no key'):
            time.sleep(1.2); ev(pg, "(() => { ta.blur(); ta.focus(); ta.setSelectionRange(0, 0); })()"); t1 = text(pg); ev(pg, SAFE + f"('{end}')"); pg.keyboard.press('Escape')   # out of «плита»
            if then == 'refocus': ev(pg, "(() => { ta.blur(); ta.focus(); })()")
            if then == 'no key': time.sleep(1.2); ev(pg, "document.execCommand('insertText', false, 'abc')")
            else: pg.keyboard.type('abc')
            time.sleep(.1)
            if text(pg) != 'abc' + t1: ate.append([end, then, text(pg)[:8]])
    check('what is typed after Option+E lands in the text, however its composition ended', not ate, ate)

    # 8. D154: the size key is Cmd+E on a Mac, Ctrl+E elsewhere: one key round the three sizes, in the code and outside it, its browser action
    # (find the selection; the search bar) cancelled. Alt+S (D513) is the function tree and leaves the size; Alt+E is «плита»; Alt+Shift+E, Cmd+Shift+E, Ctrl+E on a Mac, Alt+Shift+S do nothing.
    DISP = "(o => { const k = new KeyboardEvent('keydown', Object.assign({ code: 'KeyE', key: 'e', bubbles: true, cancelable: true }, o)); ta.dispatchEvent(k); return [k.defaultPrevented, edHi, !!RAIL.mm]; })"
    S_KEY = "{ code: 'KeyS', key: 's', altKey: true }"
    ev(pg, "setEdH(0)"); time.sleep(.3); seq = []
    for where in ('#ta', None, '#ta'):
        if where: pg.focus(where)
        else: ev(pg, "document.activeElement.blur()")
        key(pg, 'Meta+KeyE', .35); seq.append(ev(pg, 'edHi'))
    check('Cmd+E steps round the three sizes, 52 → 70 → the whole window → 52, in the code and outside it', seq == [1, 2, 0], seq)
    pg.focus('#ta'); t0 = text(pg); mm = ev(pg, '!!RAIL.mm'); a = ev(pg, DISP + "({ metaKey: true })"); time.sleep(.3)
    b = [ev(pg, DISP + f"({o})") for o in ("{ altKey: true }", S_KEY, "{ altKey: true, shiftKey: true }", "{ metaKey: true, shiftKey: true }", "{ ctrlKey: true }", S_KEY.replace(' }', ', shiftKey: true }'))]; sl = ev(pg, "slabOn"); ev(pg, "slab.off()"); time.sleep(.3)
    check('Mac: Cmd+E is cancelled and steps; Alt+E is cancelled, opens «плита» and leaves the tree; Alt+S opens the function tree, the size stays; Alt+Shift+E, Cmd+Shift+E, Ctrl+E (end of line), Alt+Shift+S take nothing and leave the tree', a == [True, 1, mm] and not mm and b == [[True, 1, False], [True, 1, True]] + [[False, 1, True]] * 4 and sl and text(pg) == t0, [a, b, sl])
    ev(pg, "setEdH(0)"); time.sleep(.3)
    check('console clean', not pg.errs, pg.errs)
    pg.close(); stop(srv); os.environ['BEACON_TERM'] = 'line'                      # on Windows the line of the terminal is Beacon's own
    srv = start(BIN, d, cwd=REPO, home=tempfile.mkdtemp(prefix='home-', dir=TMP))
    pw = page(br, srv.url, "Object.defineProperty(Navigator.prototype, 'platform', { get: () => 'Win32' })"); ready(pw); time.sleep(.3)
    open_file(pw, 'big.ts'); mm = ev(pw, '!!RAIL.mm'); w = [ev(pw, DISP + f"({o})") for o in ("{ ctrlKey: true }", "{ metaKey: true }", "{ altKey: true }", S_KEY, "{ ctrlKey: true, shiftKey: true }")]
    check('Windows: Ctrl+E is cancelled and steps; Alt+E is cancelled, opens «плита» and leaves the tree; Alt+S switches the function tree, the size stays; Win+E, Ctrl+Shift+E take nothing', w == [[True, 1, mm], [False, 1, mm], [True, 1, mm], [True, 1, True], [False, 1, True]] and not mm and ev(pw, 'slabOn'), w); ev(pw, 'slab.off()')
    ev(pw, "tm.on || termToggle(true, true)"); time.sleep(.4)
    t = ev(pw, "(() => { tmIn.focus(); const h = edHi, k = new KeyboardEvent('keydown', { code: 'KeyE', key: 'e', ctrlKey: true, bubbles: true, cancelable: true }); tmIn.dispatchEvent(k); return [document.activeElement === tmIn, k.defaultPrevented, edHi === h]; })()")
    check('Windows: Ctrl+E in the terminal stays the shell\'s end of line: not cancelled, the size stays', t == [True, False, True], t)
    check('console clean (Windows)', not pw.errs, pw.errs)
    stop(srv)
done('f6')
