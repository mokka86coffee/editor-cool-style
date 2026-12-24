# The weight of the code's face. Martian Mono, DM Mono and the two JetBrains fonts are one step (100) heavier than they were first chosen with, in the field and in the painted layer alike, in the
# pinned headers and in the windows that show code; the other six have no face of the next weight and stay as they were, brackets included, with no faked bold. The
# glyphs keep their width (the caret stands on its letter); the terminal keeps its face. INK=1 prints how much each font darkens from its old weight to the next.
#   python3 .claude/tests/font_weight.py
import os, sys; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from beacon_test import *

WAS = {'SF Mono': 400, 'Martian Mono': 300, 'Share Tech Mono': 400, 'IBM Plex Mono': 300, 'Azeret Mono': 300, 'DM Mono': 300, 'Space Mono': 400, 'JetBrains тонкий': 200, 'JetBrains капитель': 300, 'Major Mono': 400}
UP = ('Martian Mono', 'DM Mono', 'JetBrains тонкий', 'JetBrains капитель')
LINE = 'const v = call(alpha, [1, 2]).map(b) + zz'                             # 41 characters: brackets, a called name, operators; the 41st starts where 40 end
# the 40 characters in #hl (their real place) and in the face of the field (a plain span with its computed style: a textarea gives no boxes of its text)
WIDTH = """() => { const l = hl.children[1], w = document.createTreeWalker(l, NodeFilter.SHOW_TEXT), at = k => { w.currentNode = l; let n, p = 0; while ((n = w.nextNode())) { if (p + n.length > k) { const r = document.createRange(); r.setStart(n, k - p); r.setEnd(n, k - p + 1); return r.getBoundingClientRect().left; } p += n.length; } };
  const c = getComputedStyle(ta), s = document.createElement('span'); s.textContent = ta.value.split('\\n')[1].slice(0, 40); s.style.cssText = 'position:absolute;visibility:hidden;white-space:pre'; for (const p of ['fontFamily', 'fontSize', 'fontWeight', 'letterSpacing', 'textTransform']) s.style[p] = c[p];
  document.body.appendChild(s); const f = s.getBoundingClientRect().width; s.remove(); return [at(40) - at(0), f]; }"""
# how much is drawn of the same letters: the old weight in the face of the terminal, which stays on the old files, and the next one in the face of the field
INK = """async ([a, b]) => { const F = [document.getElementById('term'), ta].map(e => getComputedStyle(e).fontFamily), S = 'const value = alphabet;'; await Promise.all([a, b].map((w, i) => document.fonts.load(`${w} 48px ${F[i]}`, S))); const g = Object.assign(document.createElement('canvas'), { width: 1600, height: 90 }).getContext('2d'); return [a, b].map((w, i) => { g.clearRect(0, 0, 1600, 90); g.font = `${w} 48px ${F[i]}`; g.fillText(S, 4, 60); return g.getImageData(0, 0, 1600, 90).data.reduce((s, v, i) => i % 4 === 3 ? s + v : s, 0); }); }"""

binary = build(); proj = project({'a.ts': '// one\n' + LINE + ';\n' + 'let q = 1;\n' * 40}); srv = start(binary, proj, cwd=REPO)
with browser() as br:
    pg = page(br, srv.url); ready(pg); open_file(pg, 'a.ts'); time.sleep(.5)
    names = ev(pg, 'FONTS.map(f => f[0])'); check('the ten fonts of the menu', names == list(WAS), names)
    for i, name in enumerate(names):
        want = WAS[name] + 100 * (name in UP)
        ev(pg, f'(setFont({i}), 0)'); pg.evaluate("async () => { await document.fonts.ready; await new Promise(r => setTimeout(r, 120)); relayout(); }"); time.sleep(.15)
        w = pg.evaluate("() => [ta, hl, document.getElementById('stick')].map(e => +getComputedStyle(e).fontWeight).concat(+getComputedStyle(document.documentElement).getPropertyValue('--code-fw'))")
        check(f'{name}: the field, the painted layer, the pinned headers and the windows are at {want}', w == [want] * 4, w)
        a, b = pg.evaluate(WIDTH); check(f'{name}: 40 characters are as wide in both layers', b > 100 and abs(a - b) <= .5, (a, b))
        x, y = pg.evaluate(INK, [WAS[name], WAS[name] + 100])
        if os.environ.get('INK'): print(f'INK {name}: {x} -> {y} ({(y / x - 1) * 100:+.1f}%)')
        if name in UP: check(f'{name}: the heavier face is drawn, not only named', y > x * 1.03, (x, y))
        q = ev(pg, "[...new Set([...document.querySelectorAll('#hl .o:not(.br)')].map(e => 'o' + getComputedStyle(e).fontWeight).concat([...document.querySelectorAll('#hl .o.br, #hl .p, #hl .f2')].map(e => getComputedStyle(e).fontWeight)))].sort()")
        check(f'{name}: brackets and called names one step heavier, operators at 500: nothing at 600, where a bold begins', q == [str(want + 100), 'o500'], q)
        t = ev(pg, "[getComputedStyle($('term')).fontWeight, getComputedStyle($('term')).fontFamily]"); check(f'{name}: the terminal is as it was', t[0] == '400' and ' Code"' not in t[1] and (name not in UP or t[1].startswith('"' + name.split()[0] + ' Mono"')), t)
    check('no errors', not pg.errs, pg.errs)
stop(srv); done('font_weight')
