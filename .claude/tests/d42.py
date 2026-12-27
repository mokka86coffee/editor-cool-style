# D42: lines of wide characters (CJK, emoji) and lines with tabs can be scrolled to their end, and the caret at their end is in view.
#   python3 .claude/tests/d42.py
from beacon_test import *

CJK = '漢字かな語' * 60                                                       # 300 wide characters, one line
CJKL = '漢字かな😀語' * 600                                                  # 3600, longer than LONG: only a piece of it is painted
TABS = '\t' * 60 + 'tail' * 10
BIG = ''.join('    line %d = some(ascii, text) + more;\n' % i for i in range(5000))
CYR = ''.join('// проверка строки %d тут\n' % i for i in range(20500))     # 20500 different lines of Cyrillic, as wide as ASCII
LAT = ''.join('// proverka stroki %d tut\n' % i for i in range(20500))
RU = 'const a = 1; // ' + 'длинный русский комментарий ' * 8 + '\nlet b;\n'
FILES = {'cyr.js': CYR, 'lat.js': LAT, 'ru.js': RU, 'cjkl.txt': CJKL + '\nshort\n', 'cjk.txt': CJK + '\nshort\n', 'tabs.txt': TABS + '\nshort\n', 'big.js': BIG, 'app.ts': 'export function greet(name: string) {\n    return "hi " + name;\n}\n'}
# ASCII figures taken with the code before the fix (same 1440×900 page)
WIDTH_BEFORE = {'app.ts': 569, 'big.js': 569}   # 78 less since the ruler: the code area is narrower by it
INPUT_MS_BEFORE = 657.5

# where the last character of line 0 stands against the visible part of the strip: [its right edge, the strip's left, the strip's right]
LAST = """(() => { const hl = $('hl'), l = ta.value.split('\\n')[0]; hl.innerHTML = '<span class="l">' + esc(l) + '</span>';
  const n = hl.querySelector('.l').firstChild, r = document.createRange(); r.setStart(n, l.length - 1); r.setEnd(n, l.length); const x = r.getBoundingClientRect().right; hlLang = null; draw();
  const eb = document.querySelector('.ed-body'), b = eb.getBoundingClientRect(); return [x, b.left, b.left + eb.clientWidth]; })()"""
END = "(() => { const eb = document.querySelector('.ed-body'); ta.focus(); eb.scrollLeft = 0; ta.setSelectionRange(%d, %d); reveal(); draw(); })()"
INPUT = """(() => { const ta = $('ta'); let best = 1e9; for (let r = 0; r < 5; r++) { const t0 = performance.now();
  for (let i = 0; i < 20; i++) { ta.setRangeText('x', 50, 50, 'end'); ta.dispatchEvent(new Event('input')); } best = Math.min(best, performance.now() - t0); } return best; })()"""

BIN = build()
with browser() as br:
    srv = start(BIN, project(FILES), cwd=REPO, home=tempfile.mkdtemp(prefix='home-', dir=TMP))
    pg = page(br, srv.url, "localStorage.setItem('beacon-map', '0')"); ready(pg)          # the widths were measured without the minimap (F3), which takes 66 px
    ends = {}
    for f in ('cjkl.txt', 'cjk.txt'): open_file(pg, f); ev(pg, "document.querySelector('.ed-body').scrollLeft = 1e9"); time.sleep(.2); ends[f] = ev(pg, LAST)
    check('3600 and 300 wide characters: scrolled to the end, the last one is in view', all(a[2] - a[0] > -4 for a in ends.values()), ends)
    ev(pg, END % (len(CJK), len(CJK))); time.sleep(.2); a = ev(pg, LAST)
    check('caret at the end of the CJK line: the line end is in view', a[1] <= a[0] <= a[2] + 2, a)
    open_file(pg, 'tabs.txt'); ev(pg, END % (len(TABS), len(TABS))); time.sleep(.2); a = ev(pg, LAST)
    check('caret at the end of a line with 60 leading tabs: in view', a[1] <= a[0] <= a[2] + 2, a)
    widths = {}
    for f in WIDTH_BEFORE: open_file(pg, f); widths[f] = ev(pg, "document.querySelector('.ed-body').scrollWidth - GUT")
    t = ev(pg, INPUT)                                                          # big.js is open
    open_file(pg, 'ru.js'); ru = ev(pg, "[parseFloat(edIn.style.width), Math.max(edWidth(), Math.ceil((Math.max(...ta.value.split('\\n').map(l => l.length)) + 8) * CHW) + 48), 32 * CHW]")
    tt = {}
    for f in ('lat.js', 'cyr.js'): open_file(pg, f); tt[f] = ev(pg, INPUT.replace('i < 20', 'i < 10'))
    print('Russian comments: width %s, by the count of characters %s; 10 inputs on 20500 lines: %s' % (ru[0], ru[1], tt))
    print('ASCII scroll widths %s (before %s); 20 inputs on 5000 lines %.1f ms (before %s)' % (widths, WIDTH_BEFORE, t, INPUT_MS_BEFORE))
    check('ASCII files and Russian comments: scroll width as before the fix, a long line up to a step of 32 characters more', all(WIDTH_BEFORE[f] is None or widths[f] == WIDTH_BEFORE[f] for f in widths) and ru[1] <= ru[0] <= ru[1] + ru[2] + 1, [widths, ru])
    check('5000 ASCII lines: 20 keystrokes cost no more than before +30 %; 20500 Cyrillic lines no more than ×1.5 of as many ASCII ones', (INPUT_MS_BEFORE is None or t <= INPUT_MS_BEFORE * 1.3) and tt['cyr.js'] <= tt['lat.js'] * 1.5, [t, tt])
    check('nothing in the console', not pg.errs, pg.errs)
    pg.context.close(); stop(srv)
done('d42')
