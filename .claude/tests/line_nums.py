# The ruler left of the code (#nums, view.js), its numbers and its place: the fives, the tens and the caret's line have a number, each at its own line, after a scroll,
# Enter, a deleted line, another tab, in files of 3 to 12000 lines; typing writes nothing there; the strip is as wide in every file, it touches neither the marks of
# the margin (a click on them opens the revert card) nor the menu nor the tree of functions; it is neither selected nor copied. The bend and its counts: ruler.py.
#   python3 .claude/tests/line_nums.py
import os, sys; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from beacon_test import *

SRC = ''.join(f'const v{i} = {i};\n' for i in range(1, 401))
# every visible line of #hl against the numbers at its height: one at a five, a ten and the caret's line, none at the rest. The numbers of the still texts near
# the caret are cut out (clip-path), those of the bend (.n) stand there
SEEN = """() => { const v = edBody.getBoundingClientRect(), bad = [], at = new Map(), r = document.createRange(), ln = caret()[0], T = ta.getBoundingClientRect().top, H = hl.getBoundingClientRect().left; let n = 0, max = 0;
  const add = (k, q) => { if (k > max) max = k; const real = Math.round((q.top + q.height / 2 - T) / LH + .5), off = Math.abs(q.top + q.height / 2 - (T + (real - .5) * LH)); if (!at.has(real)) at.set(real, []); at.get(real).push(k); if (off > 1.6 || q.left < v.left - .5 || q.right > H) bad.push(['place', k, off, q.left - v.left]); };
  for (const e of document.querySelectorAll('#nums .rs span')) { const t = e.firstChild; let p = 0; for (const s of t ? t.data.split('\\n') : []) { if (s && Math.abs(+s - 1 - ln) > 7) { r.setStart(t, p); r.setEnd(t, p + s.length); add(+s, r.getBoundingClientRect()); } p += s.length + 1; } }
  for (const e of document.querySelectorAll('#nums .n b')) if (e.textContent) add(+e.textContent, e.getBoundingClientRect());
  for (const l of hl.children) { const q = l.getBoundingClientRect(), y = q.top + q.height / 2; if (y < v.top || y > v.bottom) continue; n++; const real = Math.round((q.top - T) / LH) + 1, got = at.get(real) || [], want = real % 5 && real !== ln + 1 ? [] : [real]; if ('' + got !== '' + want) bad.push([real, got]); }
  const end = document.querySelector('#nums .rs').getBoundingClientRect().bottom - T; return { n, bad: bad.slice(0, 5), past: max > nLines || end > nLines * LH + 1 }; }"""

binary = build(); proj = project({'a.ts': SRC, 'b.ts': 'let q = 1;\n' * 20, 'three.ts': 'let a;\nlet b;\nlet c;', 'c100.ts': 'let q = 1;\n' * 99 + 'end', 'k.ts': 'let q = 1;\n' * 1500,
  'fn.ts': 'export function one(a: number) {\n' + '  a += 1;\n' * 80 + '}\n', 'big.ts': 'let z = 1;\n' * 12000}, git=True); srv = start(binary, proj, cwd=REPO)
with browser() as br:
    pg = page(br, srv.url); ready(pg); open_file(pg, 'a.ts'); time.sleep(.8); pg.emulate_media(reduced_motion='reduce')   # the bend stands at once: its movement is in ruler.py
    def right(name, least=8):
        pg.evaluate("async () => { for (let i = 0; i < 3; i++) await new Promise(requestAnimationFrame); }"); r = pg.evaluate(SEEN); return check('numbers are those of the lines: ' + name, r['n'] >= least and not r['bad'] and not r['past'], r)
    def put(n, c=0): pg.evaluate("([n, c]) => { ta.focus(); const p = starts[n - 1] + c; ta.setSelectionRange(p, p); reveal(); draw(); }", [n, c])
    right('the start of the file')
    ev(pg, "edBody.scrollTop = 200 * LH"); right('scrolled'); ev(pg, "edBody.scrollTop = 1e9"); right('the end')
    put(150); key(pg, 'Enter'); right('Enter'); check('one line more', ev(pg, 'nLines') == 402); key(pg, 'Meta+z'); right('its undo')
    put(120); pg.evaluate("() => { ta.setSelectionRange(starts[119], starts[120]); insert(''); }"); right('a line deleted')
    pg.evaluate("() => { ta.setSelectionRange(starts[4], ta.value.length); insert(''); }"); right('the file cut to its start', 4)
    key(pg, 'Meta+z'); open_file(pg, 'b.ts'); right('another tab')
    open_file(pg, 'a.ts'); right('and back'); open_file(pg, 'big.ts'); put(11000); right('five digits')
    for f, n in (('three.ts', 3), ('c100.ts', 100), ('k.ts', 1501), ('big.ts', 12001)):
        open_file(pg, f); check(f'{f}: {n} lines', ev(pg, 'nLines') == n)
        for at in sorted({1, min(n, 9), min(n, 11), n}): put(at); right(f'{f}, the caret at line {at}', 3)
        put(1); right(f'{f}, back to the start in one jump', 3)
    # ---- what a key writes there ----
    open_file(pg, 'a.ts'); put(150, 6); time.sleep(.5)
    pg.evaluate("() => { window.__n = 0; window.__o = new MutationObserver(r => { __n += r.length; }); __o.observe(document.getElementById('nums'), { childList: true, characterData: true, attributes: true, subtree: true }); }")
    def wrote(k): ev(pg, "__n = 0"); key(pg, k, .4); pg.evaluate("async () => { for (let i = 0; i < 3; i++) await new Promise(requestAnimationFrame); }"); return ev(pg, "__n")
    check('a character writes nothing', wrote('x') == 0); check('nor Backspace', wrote('Backspace') == 0)
    n = wrote('ArrowDown'); check('ArrowDown: the bend alone', 0 < n <= 30, n); n = wrote('Enter'); check('Enter: the same and the height', 0 < n <= 34, n)
    # ---- the place of the code, and that nothing scrolls to the side ----
    PLACE = "(() => { const h = hl.getBoundingClientRect(), e = $('ed'), r = e.getBoundingClientRect(); return [h.left - r.left - parseFloat(getComputedStyle(e).paddingLeft), edBody.scrollWidth - edBody.clientWidth]; })()"
    check('the strip is as wide as the script takes it', ev(pg, "parseFloat(getComputedStyle(edBody).paddingLeft) === GUT"))
    for k in range(4):
        p = ev(pg, PLACE); check(f'step {k} of Cmd+E: the code at the left edge of its field, no side scroll', abs(p[0]) < .6 and p[1] <= 0, p); right(f'step {k} of Cmd+E'); key(pg, 'Meta+e', .8)
    # ---- the font of the page, the caret's number white in any theme ----
    for t in (0, 1): ev(pg, f"(setTheme({t}), 0)"); time.sleep(.3); q = ev(pg, "[getComputedStyle($('nums')).fontFamily, getComputedStyle(document.querySelector('#nums .cur')).color]"); check(f'theme {t}: the font of the page, the number of the caret white', 'JetBrains Mono' in q[0] and q[1] == 'rgb(255, 255, 255)', q)
    # ---- the pinned headers: over the code exactly, the ruler under them covered, in the three heights ----
    open_file(pg, 'fn.ts'); put(60)
    for k in range(3):
        ev(pg, "(edBody.scrollTop = 30 * LH, draw(), 0)"); time.sleep(.3)
        q = ev(pg, "(() => { const s = $('stick'), b = getComputedStyle(s, '::before'); return [s.hidden, s.getBoundingClientRect().left - hl.getBoundingClientRect().left, parseFloat(b.left) + GUT, parseFloat(b.width) - GUT, b.display]; })()")
        check(f'step {k} of Cmd+E: the pinned header stands over the code and covers the ruler', not q[0] and max(map(abs, q[1:4])) < .6 and q[4] != 'none', q); key(pg, 'Meta+e', .8)
    ev(pg, "(setSize(0), 0)"); open_file(pg, 'big.ts')
    for k in range(4):
        if ev(pg, "document.documentElement.classList.contains('edfull')"): break
        key(pg, 'Meta+e', .8)
    ev(pg, "(document.documentElement.classList.add('rail-on'), document.getElementById('rail').hidden = false, 0)"); put(11000); q = pg.evaluate("() => { const r = document.createRange(); r.selectNodeContents(document.querySelector('#nums .cur b')); return [r.getBoundingClientRect().left, document.getElementById('rail').getBoundingClientRect().right - 9]; }")
    check('whole window: five digits stay right of the names of the tree', q[0] >= q[1] - .5 and q[1] > 100, q)
    ev(pg, "(document.documentElement.classList.remove('rail-on'), document.getElementById('rail').hidden = true, 0)")
    for k in range(4):
        if not ev(pg, "document.documentElement.classList.contains('edfull')"): break
        key(pg, 'Meta+e', .8)
    # ---- the menu on the left: its rows end before the strip, at the usual widths of a window ----
    SIDE = "() => Math.max(...[...document.querySelectorAll('#side > button, #side > .srow, #side .tab')].map(e => e.getBoundingClientRect().right)) - edBody.getBoundingClientRect().left"
    for w in (1280, 1440, 1720):
        pg.set_viewport_size({'width': w, 'height': 900}); ev(pg, "(setSyn(1), 0)"); time.sleep(.5)
        for z in (0, 99, 0): ev(pg, f"(setSize({z}), 0)"); pg.evaluate("async () => { for (let i = 0; i < 4; i++) await new Promise(requestAnimationFrame); }"); q = pg.evaluate(SIDE); check(f'{w}, size {z}: the menu ends before the strip', q <= .5, q)
    pg.set_viewport_size({'width': 1440, 'height': 900}); ev(pg, "(setSize(0), setSyn(0), 0)"); time.sleep(.4)
    x0 = ev(pg, "hl.getBoundingClientRect().left"); open_file(pg, 'a.ts'); time.sleep(.3); check('another count of digits: the code stays where it was', abs(ev(pg, "hl.getBoundingClientRect().left") - x0) < .1)
    # ---- beside the marks of the margin: the caret's dot and line, a changed line, deleted lines, a side of a conflict ----
    put(150, 3); pg.evaluate("() => { insert('x'); }"); check('a changed line has its mark', waits(pg, 'cur.marks && cur.marks[149] === 2', 'the mark', 6))
    b = ev(pg, "[hl.getBoundingClientRect().left + 6, ta.getBoundingClientRect().top + 149.5 * LH]"); pg.mouse.click(*b); check('a click on the mark beside the caret opens the revert card', waits(pg, "!$('rv').hidden", 'the card', 4)); key(pg, 'Escape', .3)
    put(150, 3); ev(pg, "edBody.scrollTop = 140 * LH"); pg.evaluate("() => { insert('x'); cur.marks = new Uint8Array(nLines + 1); cur.marks[149] = 2; cur.marks[151] = 1 | 4; cur.marks[153] = 8 | 4; draw(); hl.children[155 - hlTop].classList.add('cf-u'); }")
    GAP = """() => { const out = [], u = LH / 24, edge = Math.max(document.querySelector('#nums .rs').getBoundingClientRect().right, document.getElementById('rim').getBoundingClientRect().right - 7 * u);   // the arc is 142 of 150 wide, 1 of its stroke
      for (const l of hl.children) { const n = hlTop + 1 + [...hl.children].indexOf(l), x = l.getBoundingClientRect().left, add = (k, v) => out.push([n, k, +(v - edge).toFixed(1)]);
        for (const q of ['::before', '::after']) { const c = getComputedStyle(l, q); if (c.content !== 'none' && c.content !== 'normal') add(q, x + parseFloat(c.left)); }
        for (const e of l.querySelectorAll(':scope > i, :scope > s')) add(e.className || 'dot', e.getBoundingClientRect().left); }
      return out; }"""
    g = pg.evaluate(GAP); seen = {k for _, k, _ in g}; check('no mark of the margin touches the ruler', {'::before', '::after', 'dot', 'dl'} <= seen and all(v >= 1.5 for *_, v in g), g)
    open_file(pg, 'big.ts')
    WIDE = "() => +(document.querySelector('#nums .cur b').getBoundingClientRect().left - edBody.getBoundingClientRect().left).toFixed(1)"
    for n in (4000, 12000):
        put(n); fit = []
        for z in (0, 99):
            for f in range(10): pg.evaluate("([f, z]) => { setFont(f); setSize(z); }", [f, z]); time.sleep(.35); put(n); fit.append(pg.evaluate(WIDE))
        check(f'line {n}: the number is whole in every font and size', min(fit) >= -.5, fit)
    ev(pg, "(setFont(0), setSize(0), 0)"); open_file(pg, 'a.ts'); put(150)
    # ---- a narrow window: no ruler, the strip is the plain margin ----
    pg.set_viewport_size({'width': 850, 'height': 800}); time.sleep(.6); q = ev(pg, "[GUT, getComputedStyle($('nums')).display, hl.getBoundingClientRect().left]"); check('850 px: no ruler, the code at the edge as before', q == [22, 'none', 12], q)
    pg.set_viewport_size({'width': 1440, 'height': 900}); time.sleep(.6); q = ev(pg, "[GUT, Math.ceil(6.25 * LH), getComputedStyle($('nums')).display]"); check('and wide again: the ruler is back', q[0] == q[1] and q[2] == 'block', q); put(150)
    # ---- the screensaver takes the letters from where they stand ----
    d = pg.evaluate("""() => { edBody.scrollTop = 140 * LH; draw(); const l = hl.children[149 - hlTop], h = hero.getBoundingClientRect(), r = document.createRange(), t = document.createTreeWalker(l, NodeFilter.SHOW_TEXT).nextNode(); r.setStart(t, 0); r.setEnd(t, 1);
      const x = r.getBoundingClientRect().left - h.left; fxLeave(); const c = fx.away.ch.find(c => c.ln === 149), out = [c && c.at, c && +(c.x - x).toFixed(2)]; fxBack(); return out; }""")
    check('the screensaver: the first letter starts where it stood', d == [0, 0], d)
    # ---- not selected, not copied ----
    b = ev(pg, "(() => { const r = hl.getBoundingClientRect(), v = edBody.getBoundingClientRect(); return [r.left - 8, v.top + 20, v.top + 120]; })()")
    pg.mouse.move(b[0], b[1]); pg.mouse.down(); pg.mouse.move(b[0], b[2], steps=5); pg.mouse.up(); s = ev(pg, "getSelection().toString()"); check('a drag over the numbers selects none', not any(c.isdigit() for c in s), s)
    put(150); key(pg, 'Meta+a')
    got = pg.evaluate("() => { let t = null; addEventListener('copy', e => { t = e.clipboardData.getData('text/plain') || getSelection().toString(); }, { once: true }); document.execCommand('copy'); return [t, ta.value]; }")
    check('all copied: the text alone', got[0] is None or got[0] == got[1], (got[0] or '')[:80])
    check('nothing in the console', not pg.errs, pg.errs)
stop(srv); done('line_nums')
