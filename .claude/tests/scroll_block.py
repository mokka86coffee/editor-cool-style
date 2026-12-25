# О1 (D366): the lines in #hl go by whole blocks of 16 (draw(), js/editor/view.js).
#   cover — at every place of the scroll, after wheel steps, jumps and the end of the file, the painted lines are the lines of the text and stand at their
#           places; the visible ones and 4 more on each side are all there (what was painted before the blocks);
#   still — a scroll inside a block changes no element of #hl: 32 steps of one line add and remove lines at 2 or 3 of them only.
#   python3 .claude/tests/scroll_block.py
import os, sys; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from beacon_test import *

SRC = ''.join(f'export const v{i} = {i};{" // " + "x" * (i % 60) if i % 3 else ""}\n' for i in range(1203))
# in one task after the draw of this place: [problem, ...]
LOOK = """() => { const bad = [], top = edBody.scrollTop, h = edBody.clientHeight, a = Math.max(0, Math.floor(top / LH) - 4), b = Math.min(nLines, Math.ceil((top + h) / LH) + 4);
  const L = ta.value.split('\\n'), k = [...hl.children], f = edBody.getBoundingClientRect();
  if (hlTop > a || hlTop + k.length < b) bad.push(`painted ${hlTop}–${hlTop + k.length}, needed ${a}–${b}`);
  if (hlTop < 0 || hlTop + k.length > nLines) bad.push('lines outside the file');
  k.forEach((e, i) => { if (e.textContent.trimEnd() !== L[hlTop + i].trimEnd()) bad.push('line ' + (hlTop + i + 1) + ': ' + e.textContent.slice(0, 30)); });
  for (const i of [0, k.length >> 1, k.length - 1]) { const y = k[i].getBoundingClientRect().top - f.top - edBody.clientTop + top, w = (hlTop + i) * LH, w0 = edIn.getBoundingClientRect().top - f.top - edBody.clientTop + top + hl.offsetTop; if (Math.abs(y - w - w0) > .6) bad.push(`line ${hlTop + i + 1} stands at ${y}, not ${w + w0}`); }
  return bad.slice(0, 4); }"""
FR = "() => new Promise(r => requestAnimationFrame(() => requestAnimationFrame(() => r())))"

binary = build(); srv = start(binary, project({'a.ts': SRC, 'few.ts': 'const a = 1;\nconst b = 2;\n', 'n16.ts': '\n'.join(f'let q{i};' for i in range(16)), 'n17.ts': '\n'.join(f'let q{i};' for i in range(17))}, git=True), cwd=REPO)
with browser() as br:
    pg = page(br, srv.url); ready(pg); open_file(pg, 'a.ts'); time.sleep(1); pg.focus('#ta')
    def at(y): pg.evaluate("y => { edBody.scrollTop = y; }", y); pg.evaluate(FR); return pg.evaluate(LOOK)
    for mode in ('обычный вид', 'во всё окно'):
        if mode != 'обычный вид': pg.evaluate("setEdH(EDH.length)"); time.sleep(.6)
        LH = pg.evaluate("LH"); bad = {}
        for y in [n * LH + d for n in range(0, 40) for d in (0, 1, LH - 1)] + [0, 1e6, 0, 9000, 5003, 5003 + 31 * LH, 1e6, 1e6 - 1, 300]:
            r = at(y)
            if r: bad[y] = r
        check(f'{mode}: every place of the scroll and every jump is painted in full', not bad, list(bad.items())[:3])
        at(1e6); last = pg.evaluate("[hlTop + hl.children.length, nLines]"); check(f'{mode}: at the end of the file the last line is painted', last[0] == last[1], last)
        at(4096)
        r = pg.evaluate("""async () => { let n = 0, steps = 0; const seen = []; const mo = new MutationObserver(l => { n += l.length; }); mo.observe(hl, { childList: true, subtree: true, characterData: true });
          for (let i = 0; i < 32; i++) { edBody.scrollTop += LH; await (%s)(); const was = n; n = 0; if (was) steps++; seen.push(was); } mo.disconnect(); return [steps, seen]; }""" % FR)
        check(f'{mode}: 32 steps of one line change #hl at 2–4 of them', 2 <= r[0] <= 4, r)
        box = pg.evaluate("() => { const r = edBody.getBoundingClientRect(); return [r.left + r.width / 2, r.top + r.height / 2]; }"); pg.mouse.move(*box); bad = []
        for dy in (16, 16, 120, 700, -300, 1500, -2500, 40): pg.mouse.wheel(0, dy); time.sleep(.08); pg.evaluate(FR); bad += pg.evaluate(LOOK)
        check(f'{mode}: the wheel, small and large steps', not bad, bad[:3])
        pg.evaluate("() => { ta.focus(); const p = starts[600] + 3; ta.setSelectionRange(p, p); reveal(); draw(); }"); bad = []
        for k in ['x', 'Enter', 'Enter', 'y', 'Backspace', 'Backspace', 'Backspace', 'Backspace', 'Delete'] + ['ArrowDown'] * 20: pg.keyboard.press(k); pg.evaluate(FR); bad += pg.evaluate(LOOK)
        check(f'{mode}: typing, lines added and removed, arrows', not bad, bad[:3])
    pg.evaluate("setEdH(0)"); time.sleep(.5)
    for f in ('few.ts', 'n16.ts', 'n17.ts'):
        open_file(pg, f); pg.evaluate(FR); r = at(0) + at(1e6); check(f'{f}: a short file is painted in full at both ends', not r, r)
    check('no errors on the page', not pg.errs, pg.errs[:3])
stop(srv); done('scroll_block')
