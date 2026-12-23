# D41: a minified file of one 130 KB line must not cost seconds per keystroke; ordinary files look as before.
#   python3 .claude/tests/d41.py
from beacon_test import *

ONE = 'var a=' + ';'.join('f%d=function(x){return x+%d}' % (i, i) for i in range(6000)) + ';\n'
ONE = ONE[:130000] + ';\n'
CJK = '漢字かな😀' * 60 + ONE[300:]
TABS = ''.join('a' * (i % 7) + '\t' for i in range(400)) + ONE[3000:]
FILES = {'min.js': ONE, 'cjk.js': CJK, 'tabs.js': TABS, 'app.ts': 'export function greet(name: string) {\n    return "hi " + name;\n}\n'}
# one keystroke: the text changes, the page repaints, and the next frame is drawn
KEY = """async ch => { const ta = document.getElementById('ta'); ta.focus(); const t0 = performance.now(); document.execCommand('insertText', false, ch);
  document.getElementById('hl').getBoundingClientRect(); await new Promise(r => requestAnimationFrame(() => requestAnimationFrame(r))); return performance.now() - t0; }"""
STEADY = "(() => { const s = getComputedStyle(document.getElementById('hl')); return [s.textShadow, document.getElementById('hl').innerHTML.length]; })()"

# the x of character i of the line: in the piece that is drawn, and in the whole line laid out as the textarea lays it out; they must match
ALIGN = """(() => { const i = %d, hl = $('hl'), x = (root, i) => { const w = document.createTreeWalker(root, NodeFilter.SHOW_TEXT); let n, k = 0; while ((n = w.nextNode())) { if (k + n.length > i) { const r = document.createRange(); r.setStart(n, i - k); r.setEnd(n, i - k + 1); return r.getBoundingClientRect().left; } k += n.length; } return NaN; };
  const whole = () => { hl.innerHTML = '<span class="l">' + esc(ta.value.split('\\n')[0]) + '</span>'; const v = x(hl, i); hlLang = null; draw(); return v; };
  const eb = document.querySelector('.ed-body'); eb.scrollLeft += whole() - eb.getBoundingClientRect().left - 300; draw();   // character i in view, wherever tabs and wide characters put it
  const piece = hl.querySelector('.l span[data-c0]'); if (!piece) return null; const got = x(piece, i - +piece.dataset.c0); return [got, whole()]; })()"""

BIN = build()
with browser() as br:
    srv = start(BIN, project(FILES), cwd=REPO, home=tempfile.mkdtemp(prefix='home-', dir=TMP))
    pg = page(br, srv.url); ready(pg)
    open_file(pg, 'app.ts'); before = ev(pg, STEADY); cls = line_classes(pg, 1)
    t_small = min(pg.evaluate(KEY, 'x') for _ in range(3))
    check('ordinary file: painted and coloured as usual', cls and 'k' in cls[1] and 'f2' in cls[1] and before[0] != 'none', cls)
    open_file(pg, 'min.js'); pg.evaluate("document.getElementById('ta').setSelectionRange(60000, 60000)")
    times = [pg.evaluate(KEY, 'x') for _ in range(3)]
    print('keystroke ms: ordinary %.0f, one long line %s' % (t_small, [round(t) for t in times]))
    check('one 130 KB line: a keystroke takes under 2 s (18–43 s before)', max(times) < 2000, times)
    check('one 130 KB line: the painted layer holds a short piece, not the whole line', ev(pg, "document.getElementById('hl').textContent.length") < 20000, ev(pg, "document.getElementById('hl').textContent.length"))
    check('the text of the file is intact, nothing in the console', len(text(pg)) == len(ONE) + 3 and text(pg).replace('xxx', '', 1) == ONE and not pg.errs, pg.errs or len(text(pg)) - len(ONE))
    ev(pg, "relayout()"); check('measuring the font leaves no sample in the layer', ev(pg, "!/0{1000}/.test($('hl').textContent)"))
    for name, at in (('min.js', 60000), ('cjk.js', 5000), ('tabs.js', 5000)):
        open_file(pg, name); ev(pg, "(ta.focus(), ta.setSelectionRange(%d, %d), reveal(), draw())" % (at, at)); time.sleep(.3)
        xs = ev(pg, ALIGN % at)
        check(name + ': the drawn piece stands where the textarea has those characters', xs and abs(xs[0] - xs[1]) < 4, xs)
    pg.context.close(); stop(srv)
done('d41')
