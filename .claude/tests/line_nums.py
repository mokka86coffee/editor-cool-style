# The line numbers left of the code (#nums, view.js): each stands at its own line after a scroll, Enter, a deleted line, another tab; typing writes
# nothing there; the code has not moved; they are neither selected nor copied.
#   python3 .claude/tests/line_nums.py
import os, sys; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from beacon_test import *

SRC = ''.join(f'const v{i} = {i};\n' for i in range(1, 401))
# every visible line of #hl: the number drawn at its height, by a Range in the text of the column, against its place in the file; and the caret's one
SEEN = """() => { const v = edBody.getBoundingClientRect(), bad = []; let n = 0; const box = $('nums'), t = [...box.childNodes].find(c => c.nodeType === 3), at = new Map(), r = document.createRange(); let p = 0;
  for (const s of t.data.split('\\n')) { if (s) { r.setStart(t, p); r.setEnd(t, p + s.length); const q = r.getBoundingClientRect(); at.set(Math.round(q.top + q.height / 2), [+s, q]); } p += s.length + 1; }
  const near = y => { for (const d of [0, 1, -1, 2, -2]) if (at.has(Math.round(y) + d)) return at.get(Math.round(y) + d); return [0, null]; };
  const T = ta.getBoundingClientRect().top;
  for (const l of hl.children) { const q = l.getBoundingClientRect(), y = q.top + q.height / 2; if (y < v.top || y > v.bottom) continue; n++; const real = Math.round((q.top - T) / LH) + 1, [k, b] = near(y);
    if (k !== real || b.left < v.left || b.right > hl.getBoundingClientRect().left) bad.push([k, real]); }
  const c = box.querySelector('b'), cb = c.getBoundingClientRect(), ln = caret()[0]; if (+c.textContent !== ln + 1 || Math.abs(cb.top + cb.height / 2 - (T + (ln + .5) * LH)) > 2) bad.push(['caret', c.textContent, ln + 1]);
  return { n, bad: bad.slice(0, 5), last: +t.data.trim().split('\\n').pop() }; }""".replace("$(", G + "(")

binary = build(); proj = project({'a.ts': SRC, 'b.ts': 'let q = 1;\n' * 20, 'big.ts': 'let z = 1;\n' * 12000}, git=True); srv = start(binary, proj, cwd=REPO)
with browser() as br:
    pg = page(br, srv.url); ready(pg); open_file(pg, 'a.ts'); time.sleep(.8)
    def right(name, least=8):
        pg.evaluate("async () => { for (let i = 0; i < 3; i++) await new Promise(requestAnimationFrame); }"); r = pg.evaluate(SEEN); return check('numbers are those of the lines: ' + name, r['n'] >= least and not r['bad'], r)
    def put(n, c=0): pg.evaluate("([n, c]) => { ta.focus(); const p = starts[n - 1] + c; ta.setSelectionRange(p, p); reveal(); draw(); }", [n, c])
    right('the start of the file')
    ev(pg, "edBody.scrollTop = 200 * LH"); right('scrolled'); ev(pg, "edBody.scrollTop = 1e9"); right('the end')
    put(150); key(pg, 'Enter'); right('Enter'); check('one line more', ev(pg, 'nLines') == 402); key(pg, 'Meta+z'); right('its undo')
    put(120); pg.evaluate("() => { ta.setSelectionRange(starts[119], starts[120]); insert(''); }"); right('a line deleted')
    pg.evaluate("() => { ta.setSelectionRange(starts[4], ta.value.length); insert(''); }"); right('the file cut to its start', 4); check('no number past the last line', pg.evaluate(SEEN)['last'] == ev(pg, 'nLines'))
    key(pg, 'Meta+z'); open_file(pg, 'b.ts'); right('another tab'); check('its last number', pg.evaluate(SEEN)['last'] == ev(pg, 'nLines'))
    open_file(pg, 'a.ts'); right('and back'); open_file(pg, 'big.ts'); put(11000); right('five digits')
    # ---- what a key writes there ----
    open_file(pg, 'a.ts'); put(150, 6); time.sleep(.5)
    pg.evaluate("() => { window.__n = 0; window.__o = new MutationObserver(r => { __n += r.length; }); __o.observe(document.getElementById('nums'), { childList: true, characterData: true, attributes: true, subtree: true }); }")
    def wrote(k): ev(pg, "__n = 0"); key(pg, k, .4); return ev(pg, "__n")
    check('a character writes nothing', wrote('x') == 0); check('nor Backspace', wrote('Backspace') == 0)
    n = wrote('ArrowDown'); check('ArrowDown: only the number of the caret', 0 < n <= 3, n); n = wrote('Enter'); check('Enter: the same', 0 < n <= 3, n)
    # ---- the place of the code, and that nothing scrolls to the side ----
    PLACE = "(() => { const h = hl.getBoundingClientRect(), e = $('ed'), r = e.getBoundingClientRect(); return [h.left - r.left - parseFloat(getComputedStyle(e).paddingLeft), edBody.scrollWidth - edBody.clientWidth]; })()"
    check('the strip is as wide as the script takes it', ev(pg, "parseFloat(getComputedStyle(edBody).paddingLeft) === GUT"))
    for k in range(4):
        p = ev(pg, PLACE); check(f'step {k} of Cmd+E: the code at the left edge of its field, no side scroll', abs(p[0]) < .6 and p[1] <= 0, p); right(f'step {k} of Cmd+E'); key(pg, 'Meta+e', .8)
    # ---- the colour and the font the owner chose; as large as the code, whatever its size; and beside the tree of functions in the whole window ----
    SIZE = "(() => { const n = getComputedStyle($('nums')); return [parseFloat(n.fontSize) / parseFloat(getComputedStyle(hl).fontSize), n.color, n.fontFamily, getComputedStyle($('nums').querySelector('b')).color.endsWith(' / 0.4)')]; })()".replace("$(", G + "(")
    for z in (0, 99): ev(pg, f"(setSize({z}), 0)"); time.sleep(.3); q = ev(pg, SIZE); check(f'size {z}: the numbers are as large as the code, in their own colour and font, that of the caret whitish', .99 <= q[0] <= 1.01 and q[1:] == ['rgba(39, 110, 161, 0.77)', 'Papyrus, fantasy', True], q)
    ev(pg, "(setSize(0), 0)"); open_file(pg, 'big.ts')
    for k in range(4):
        if ev(pg, "document.documentElement.classList.contains('edfull')"): break
        key(pg, 'Meta+e', .8)
    ev(pg, "(document.documentElement.classList.add('rail-on'), document.getElementById('rail').hidden = false, 0)"); put(11000); q = pg.evaluate("() => { const r = document.createRange(); r.selectNodeContents(document.getElementById('nums')); return [r.getBoundingClientRect().left, document.getElementById('rail').getBoundingClientRect().right - 9]; }")
    check('whole window: five digits stay right of the names of the tree', q[0] >= q[1] - .5 and q[1] > 100, q)
    ev(pg, "(document.documentElement.classList.remove('rail-on'), document.getElementById('rail').hidden = true, 0)")
    for k in range(4):
        if not ev(pg, "document.documentElement.classList.contains('edfull')"): break
        key(pg, 'Meta+e', .8)
    # ---- the menu on the left: its rows end before the strip, at the usual widths of a window ----
    SIDE = "() => { const f = edBody.getBoundingClientRect().left, n = parseFloat(getComputedStyle(document.getElementById('nums')).fontSize) / parseFloat(getComputedStyle(hl).fontSize); return [GUT, n, Math.max(...[...document.querySelectorAll('#side > button, #side > .srow, #side .tab')].map(e => e.getBoundingClientRect().right)) - f]; }"
    for w in (1280, 1440, 1720):
        pg.set_viewport_size({'width': w, 'height': 900})
        for f in ('a.ts', 'big.ts'):
            for z in (0, 99):
                open_file(pg, f); ev(pg, f"(setSize({z}), setSyn(1), 0)"); time.sleep(.5); q = pg.evaluate(SIDE); check(f'{w}, {f}, size {z}: the menu ends before the strip, the numbers whole', q[2] <= .5 and q[1] > .99, q)
    pg.set_viewport_size({'width': 1440, 'height': 900}); ev(pg, "(setSize(0), setSyn(0), 0)"); time.sleep(.4)
    x0 = ev(pg, "hl.getBoundingClientRect().left"); open_file(pg, 'a.ts'); time.sleep(.3); check('another count of digits: the code stays where it was', abs(ev(pg, "hl.getBoundingClientRect().left") - x0) < .1)
    # ---- beside the marks of the margin: the caret's dot and line, a changed line, deleted lines, a side of a conflict ----
    put(150, 3); ev(pg, "edBody.scrollTop = 140 * LH"); pg.evaluate("() => { insert('x'); cur.marks = new Uint8Array(nLines + 1); cur.marks[149] = 2; cur.marks[151] = 1 | 4; cur.marks[153] = 8 | 4; draw(); hl.children[155 - hlTop].classList.add('cf-u'); }")
    GAP = """() => { const t = [...document.getElementById('nums').childNodes].find(c => c.nodeType === 3), r = document.createRange(), out = []; let p = 0; const num = {};
      for (const s of t.data.split('\\n')) { if (s) { r.setStart(t, p); r.setEnd(t, p + s.length); num[s] = r.getBoundingClientRect().right; } p += s.length + 1; }
      num.caret = document.querySelector('#nums b').getBoundingClientRect().right;
      for (const l of hl.children) { const n = hlTop + 1 + [...hl.children].indexOf(l), x = l.getBoundingClientRect().left, add = (k, v) => out.push([n, k, +(v - Math.max(num[n], n === caret()[0] + 1 ? num.caret : 0)).toFixed(1)]);
        for (const q of ['::before', '::after']) { const c = getComputedStyle(l, q); if (c.content !== 'none' && c.content !== 'normal') add(q, x + parseFloat(c.left)); }
        for (const e of l.querySelectorAll(':scope > i, :scope > s')) add(e.className || 'dot', e.getBoundingClientRect().left); }
      return out; }"""
    g = pg.evaluate(GAP); seen = {k for _, k, _ in g}; check('no mark of the margin touches a number', {'::before', '::after', 'dot', 'dl'} <= seen and all(v >= 1.5 for *_, v in g), g)
    open_file(pg, 'big.ts')
    WIDE = "() => { const b = document.getElementById('nums'), r = document.createRange(); r.selectNodeContents(b); return +(r.getBoundingClientRect().left - edBody.getBoundingClientRect().left).toFixed(1); }"
    for n in (4000, 11000, 10000):   # 0 and 4: the widest digits of Papyrus
        put(n); fit = []
        for z in (0, 99):
            for f in range(10): pg.evaluate("([f, z]) => { setFont(f); setSize(z); }", [f, z]); time.sleep(.35); put(n); fit.append(pg.evaluate(WIDE))
        check(f'line {n}: the number is whole in every font and size', min(fit) >= -.5, fit)
    ev(pg, "(setFont(0), setSize(0), 0)"); open_file(pg, 'a.ts'); put(150)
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
