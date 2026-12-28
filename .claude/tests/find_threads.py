# The search in a file as «нити» (the owner's mockup, D496: fixtures/find-mock.html, variant 2): one row for a line, the rows on the arc of the mockup, the field,
# the code and the counter where it has them, the size of the query from --find-fs; a double click goes to the line that was pressed, though the list has
# moved under the mouse; the timer of the threads lives only while they are seen, and a tick reads no layout.
#   python3 .claude/tests/find_threads.py
import math
from beacon_test import *

MOCK = open(os.path.join(REPO, '.claude/tests/fixtures/find-mock.html'), encoding='utf-8').read()
DRAFT = re.search(r"useDraft\.ts', t: `(.*?)` \}", MOCK, re.S).group(1)
LONG = ''.join(f'const row{i} = needle(needle, {i});\n' if i % 50 == 0 else f'const row{i} = {i};\n' for i in range(1, 5001))
FILES = {'web/editor/hooks/useDraft.ts': DRAFT, 'long.ts': LONG, 'min.js': 'x ' * 1000 + '\nlet x;\n'}
TIMERS = """(() => { const S = setInterval, C = clearInterval; window.__iv = new Map(); setInterval = (f, ms, ...a) => { const id = S(() => { __tick = (window.__tick || 0) + (ms === 83); f(); }, ms, ...a); __iv.set(id, ms); return id; };
  clearInterval = id => { __iv.delete(id); C(id); }; })();"""
LIVE = "[...__iv.values()].filter(x => x === 83).length"
FRAMES = "new Promise(r => requestAnimationFrame(() => requestAnimationFrame(() => r(1))))"
ROWS = """(() => { const p = $('peek').getBoundingClientRect(); return [...document.querySelectorAll('#pkList .pr[data-i]')].map(r => { const b = r.getBoundingClientRect(); return [+r.dataset.i, b.left - p.left - 1, b.top - p.top - 1, b.width, b.height]; }); })()"""
def box(pg, q): return ev(pg, f"(() => {{ const p = $('peek').getBoundingClientRect(), b = document.querySelector('{q}').getBoundingClientRect(); return [b.left - p.left - 1, b.top - p.top - 1, b.width, b.height]; }})()")
def near(a, b, d=.6): return len(a) == len(b) and all(abs(x - y) <= d for x, y in zip(a, b))
def find(pg, q, at=0):
    ev(pg, f"(() => {{ ta.focus(); ta.setSelectionRange({at}, {at}); peekOpen('file'); }})()"); pg.fill('#pkIn', q); ev(pg, FRAMES)
def at(pg): return ev(pg, "[caret()[0] + 1, ta.value.slice(ta.selectionStart, ta.selectionEnd), $('peek').hidden, document.activeElement.id]")

BIN = build(REPO)
with browser() as br:
    srv = start(BIN, project(FILES)); pg = page(br, srv.url, TIMERS); waits(pg, lambda s: s['ses'] == '' and s['ws'] == 1, 'the page to connect'); open_file(pg, 'useDraft.ts')
    find(pg, 'isDraftOpen'); pg.click('#pkHow [data-how="ab"]')
    if not check('the window of threads', ev(pg, "$('peek').classList.contains('thr')")): stop(srv); done('find_threads')
    check('a row for a line: 10 rows for 11 places', ev(pg, "[pk.hits.length, pk.hits.reduce((n, h) => n + h.m.length, 0), $('pkCount').textContent]") == [10, 11, '1 из 10'])
    for _ in range(3): key(pg, 'ArrowDown', .02)
    ev(pg, FRAMES); check('the fourth is line 21', ev(pg, "[pk.hits[pk.sel].line, $('pkCount').textContent, $('pkPrev').querySelector('.hit').dataset.n]") == [21, '4 из 10', '21'])
    for vw in (1440, 1760):
        pg.set_viewport_size({'width': vw, 'height': 900}); ev(pg, FRAMES); W, H = ev(pg, "[$('peek').offsetWidth, $('peek').offsetHeight]"); wide = W >= 1360; y0 = H / 2 - 20
        fl, fw, lx, lw, cl = (48, max(300, W / 2 - 380), W / 2 - 230, 330, W / 2 + 150) if wide else (24, 240, 346, 300, 696)
        want = []
        for k in range(10): y = y0 + (k - 4.5) * 34; want.append([k, lx + 74 * math.sqrt(1 - ((y - y0) / 420) ** 2) - 74, y - 15, lw, 30])
        got = ev(pg, ROWS); check(f'{vw}: the rows stand on the arc', len(got) == 10 and all(near(a, b) for a, b in zip(got, want)), (got[:2], want[:2]))
        check(f'{vw}: the field', near(box(pg, '#pkIn'), [fl, y0 - 51, fw, 52]), box(pg, '#pkIn'))
        b = box(pg, '#pkPrev'); check(f'{vw}: the code: 17 lines by 25, the found one is the ninth', near([b[0], b[1], b[3]], [cl, H / 2 - 215, 425]) and near(box(pg, '#pkPrev .hit')[1:2], [H / 2 - 215 + 200]), (b, box(pg, '#pkPrev .hit')))
        b = box(pg, '#pkPath'); check(f'{vw}: the path over the code', near(b[:2], [cl + 68, H / 2 - 250]), b)
        b = box(pg, '#pkCount'); check(f'{vw}: the counter ends with the field', near([b[0] + b[2]], [fl + fw]), b)
        check(f'{vw}: nothing sticks out of the window', ev(pg, "(() => { const p = $('peek').getBoundingClientRect(); return ['pkIn', 'pkHow', 'pkCount', 'pkPath', 'pkPrev', 'pkFan', 'pkWay'].every(i => { const b = $(i).getBoundingClientRect(); return b.width > 0 && b.left >= p.left && b.right <= p.right && b.top >= p.top && b.bottom <= p.bottom; }); })()"))
    pg.set_viewport_size({'width': 1440, 'height': 900}); ev(pg, FRAMES)
    FS = "[getComputedStyle($('pkIn')).fontSize, getComputedStyle(document.documentElement).getPropertyValue('--find-fs').trim()]"
    check('the size of the query is --find-fs', ev(pg, FS) == ['24px', '24px'], ev(pg, FS)); ev(pg, "document.documentElement.style.setProperty('--find-fs', '27px')")
    check('the variable changed: the field follows', ev(pg, FS)[0] == '27px', ev(pg, FS)); ev(pg, "document.documentElement.style.removeProperty('--find-fs')")
    INK = "(id => { const c = $(id), d = c.getContext('2d').getImageData(0, 0, c.width, c.height).data; let n = 0; for (let i = 3; i < d.length; i += 4) n += d[i] > 0; return n; })"
    check('both canvases are drawn', ev(pg, INK + "('pkFan')") > 500 and ev(pg, INK + "('pkWay')") > 100, (ev(pg, INK + "('pkFan')"), ev(pg, INK + "('pkWay')")))
    check('the found words are lit in the code', ev(pg, "[...$('pkPrev').querySelectorAll('mark')].filter(m => m.textContent === 'isDraftOpen').length") == 11)
    pg.fill('#pkIn', 'DraftMode'); check('another query: the light goes to its words', ev(pg, "[...new Set([...$('pkPrev').querySelectorAll('mark')].map(m => m.textContent))].join()") == 'DraftMode')
    # the timer
    check('open: one timer of the threads', ev(pg, LIVE) == 1); time.sleep(.5); check('it ticks', ev(pg, '__tick') > 2)
    READS = """(() => { let n = 0; const P = Element.prototype, g = P.getBoundingClientRect, G = getComputedStyle; P.getBoundingClientRect = function () { n++; return g.call(this); }; getComputedStyle = (...a) => { n++; return G(...a); };
      thrFan(); P.getBoundingClientRect = g; getComputedStyle = G; return n; })()"""
    check('a tick reads no layout', ev(pg, READS) == 0)
    pg.fill('#pkIn', 'no such word'); check('nothing found: said, no timer', ev(pg, "[$('pkList').textContent, $('pkCount').textContent]") == ['ничего не нашлось', '0'] and ev(pg, LIVE) == 0)
    pg.fill('#pkIn', ''); check('an empty query', ev(pg, "$('pkList').textContent") == 'что ищем?'); pg.fill('#pkIn', 'DraftMode')
    ev(pg, "(() => { Object.defineProperty(document, 'hidden', { get: () => true, configurable: true }); document.dispatchEvent(new Event('visibilitychange')); })()"); check('a hidden tab: no timer', ev(pg, LIVE) == 0)
    ev(pg, "(() => { delete document.hidden; document.dispatchEvent(new Event('visibilitychange')); })()"); check('seen again: the timer is back', ev(pg, LIVE) == 1)
    key(pg, 'Tab', .5); check('Tab, across the project: the window as it was, no timer', ev(pg, "[$('peek').className, " + LIVE + "]") == ['po', 0], ev(pg, "$('peek').className"))
    key(pg, 'Tab'); check('Tab again: the threads', ev(pg, "[$('peek').className, " + LIVE + "]") == ['thr', 1]); key(pg, 'Escape'); check('Esc: closed, no timer, the caret where it was', ev(pg, LIVE) == 0 and at(pg) == [1, '', True, 'ta'], at(pg))
    # a long file: more rows than fit, the list is a window round the chosen one
    pg.click('#pkHow [data-how="ab"]') if ev(pg, "!$('peek').hidden") else None; ev(pg, "lsSet('beacon-find', [])"); open_file(pg, 'long.ts'); find(pg, 'needle')
    check('100 rows for 200 places, 13 on screen', ev(pg, "[pk.hits.length, document.querySelectorAll('#pkList .pr[data-i]').length]") == [100, 13])
    b = pg.locator('#pkList .pr[data-i="10"]').bounding_box(); x, y = b['x'] + 60, b['y'] + 15
    pg.mouse.move(x, y); pg.mouse.down(click_count=1); pg.mouse.up(click_count=1); ev(pg, FRAMES)
    moved = ev(pg, f"document.elementFromPoint({x}, {y}).closest('.pr').dataset.i"); check('a click chooses the row, the list moves under the mouse', ev(pg, 'pk.sel') == 10 and moved != '10', moved)
    pg.mouse.down(click_count=2); pg.mouse.up(click_count=2); time.sleep(.3); check('the second click goes to the line that was pressed, the word selected', at(pg) == [550, 'needle', True, 'ta'], at(pg))
    find(pg, 'needle', 0); pg.mouse.move(x, y); s = ev(pg, 'pk.sel'); pg.mouse.wheel(0, 60); time.sleep(.15); check('the wheel over the list: the next row', ev(pg, 'pk.sel') == s + 1, ev(pg, 'pk.sel'))
    pr = pg.locator('#pkPrev').bounding_box(); pg.mouse.move(pr['x'] + 80, pr['y'] + 200); t = ev(pg, "$('pkPrev').scrollTop"); pg.mouse.wheel(0, 100)
    check('the wheel over the code scrolls it', waits(pg, f"$('pkPrev').scrollTop > {t}", 'the scroll') and ev(pg, 'pk.sel') == s + 1); key(pg, 'Enter', .3); check('Enter goes to the place', at(pg)[1:] == ['needle', True, 'ta'], at(pg))
    open_file(pg, 'min.js'); find(pg, 'x'); check('a pressed file: 200 places of a line, the next line is found', ev(pg, 'pk.hits.map(h => h.m.length)') == [200, 1]); key(pg, 'Escape')
    check('no errors on the page', not pg.errs, pg.errs); pg.context.close()
    pg = page(br, srv.url, TIMERS + STILL); ready(pg); open_file(pg, 'useDraft.ts'); find(pg, 'isDraftOpen'); check('less motion: drawn, no timer', ev(pg, LIVE) == 0 and ev(pg, INK + "('pkFan')") > 500)
    stop(srv)
done('find_threads')
