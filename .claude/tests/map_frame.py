# О3 (D367): the frame of the minimap (mapFrame, js/scene/minimap.js) takes the scroll that draw() has read (js/editor/view.js) and asks the layout nothing.
#   place  — after steps, jumps, the end of the file, typing, another file, another height and a repaint of the dots the frame stands where the live scroll puts it (1 px);
#   silent — mapFrame reads neither the scroll nor a size of the code area.
#   python3 .claude/tests/map_frame.py
import os, sys; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from beacon_test import *

SRC = ''.join(f'export const v{i} = {i};{" // " + "x" * (i % 60) if i % 3 else ""}\n' for i in range(1200))
FR = "() => new Promise(r => requestAnimationFrame(() => requestAnimationFrame(() => requestAnimationFrame(() => r()))))"
WANT = """() => { const p = mmap.pitch, top = MAP_PAD + edBody.scrollTop / LH * p, h = Math.max(4, edBody.clientHeight / LH * p), a = Math.max(0, Math.min(mmap.H - 4, top)), b = Math.min(mmap.H, Math.max(a + 4, top + h));
  const r = mapBox.getBoundingClientRect(), m = mapCv.getBoundingClientRect(); return [r.top - m.top, r.height, a, b - a, edBody.scrollTop]; }"""
WRAP = """() => { window.__rd = 0; window.__n = 0; let on = false; const f = mapFrame; mapFrame = function () { __n++; on = true; try { return f(); } finally { on = false; } };
  for (const [k, o] of [['scrollTop', Element], ['clientHeight', Element], ['scrollHeight', Element], ['offsetHeight', HTMLElement]]) { const d = Object.getOwnPropertyDescriptor(o.prototype, k);
    Object.defineProperty(edBody, k, { configurable: true, get() { if (on) __rd++; return d.get.call(this); }, set(v) { d.set.call(this, v); } }); } }"""

binary = build(); srv = start(binary, project({'a.ts': SRC, 'b.ts': SRC[:9000], 'few.ts': 'const a = 1;\n'}, git=True), cwd=REPO)
with browser() as br:
    pg = page(br, srv.url); ready(pg); open_file(pg, 'b.ts'); open_file(pg, 'a.ts'); wait(pg, "mmap.shown && mmap.len", 'the minimap'); time.sleep(.8); pg.evaluate(WRAP)
    def at(name):
        pg.evaluate(FR); y, h, wy, wh, top = pg.evaluate(WANT); return [] if abs(y - wy) <= 1 and abs(h - wh) <= 1 else [(name, y, h, wy, wh, top)]
    for mode in (0, 1):
        n = ('обычный вид', 'во всё окно')[mode]; pg.evaluate("m => setEdH(m ? EDH.length : 0)", mode); time.sleep(.6); check(f'{n}: after the change of the height', not (r := at('height')), r)
        bad = []
        for y in (0, 16, 333, 5000, 9999, 1e6, 0, 12000): pg.evaluate("y => { edBody.scrollTop = y; }", y); bad += at(y)
        check(f'{n}: the frame at 8 places of the scroll', not bad, bad[:3])
        r = pg.evaluate("[edBody.scrollTop, mmap.H]"); check(f'{n}: the file is scrolled', r[0] > 5000, r)
        box = pg.evaluate("() => { const r = edBody.getBoundingClientRect(); return [r.left + r.width / 2, r.top + r.height / 2]; }"); pg.mouse.move(*box); bad = []
        for dy in (16, 120, 900, -400): pg.mouse.wheel(0, dy); time.sleep(.1); bad += at(dy)
        check(f'{n}: the wheel', not bad, bad)
        pg.evaluate("() => { ta.focus(); const p = starts[1190]; ta.setSelectionRange(p, p); reveal(); draw(); }"); bad = at('caret')
        for k in ['x', 'Enter', 'Enter', 'Backspace', 'Meta+ArrowUp', 'Meta+ArrowDown']: pg.keyboard.press(k); bad += at(k)
        check(f'{n}: typing and jumps of the caret', not bad, bad)
        pg.evaluate("() => { edBody.scrollTop = 3000; mapQueue(false); }"); bad = at('dots repainted with a scroll'); pg.evaluate("mapQueue(false)"); bad += at('dots repainted')
        for f in ('b.ts', 'few.ts', 'a.ts'): open_file(pg, f); time.sleep(.3); bad += at(f)
        check(f'{n}: a repaint of the dots, another file', not bad, bad)
    r = pg.evaluate("[__rd, __n]"); check('mapFrame reads nothing from the layout', r[0] == 0 and r[1] > 20, r)
    check('no errors on the page', not pg.errs, pg.errs[:3])
stop(srv); done('map_frame')
