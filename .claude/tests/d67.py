# D67: at the three font sizes («−» / «+») the search window keeps a long path inside its column, at most five lines an item, rows apart,
# and the definition card stays inside the window.
#   python3 .claude/tests/d67.py
from beacon_test import *

DEEP = '/'.join(['some-rather-long-folder-name-%d' % i for i in range(5)]) + '/'
DECL = DEEP + 'a_file_name_that_is_wider_than_the_path_column_of_the_search_window_' + 'z' * 20 + '.ts'
APP = 'import { findThing } from "./x";\n' + ' ' * 90 + 'findThing(1);\n' + ''.join('const v%d = %d;\n' % (i, i) for i in range(20)) + 'findThing(2);\n'
FILES = {'app.ts': APP, DECL: 'export function findThing(n: number) {\n  return n;\n}\n', 'b.ts': 'findThing(3);\n'}
CARD = """(() => { const r = $('df').getBoundingClientRect(); return { ok: !$('df').hidden && r.left >= 0 && r.top >= 0 && r.right <= innerWidth && r.bottom <= innerHeight, r: [r.left, r.top, r.right, r.bottom].map(Math.round) }; })()"""
LIST = """(() => { const rs = [...document.querySelectorAll('#pkList .pr.po')], L = $('pkList').getBoundingClientRect(); return rs.map((r, k) => { const b = r.getBoundingClientRect(), w = r.querySelector('.w'), n = rs[k + 1];
  return { t: (h => h.path + ':' + h.line)(pk.hits[+r.dataset.i]).slice(-12), rows: Math.round(w.getBoundingClientRect().height / parseFloat(getComputedStyle(w).lineHeight)), apart: !n || b.bottom <= n.getBoundingClientRect().top + .5,
    inside: [...r.querySelectorAll('.pl')].every(p => p.getBoundingClientRect().right <= L.right + .5 && p.scrollWidth <= p.clientWidth + 1) }; }); })()"""
def f12_at(pg, needle, k):                                                     # the caret in the k-th occurrence of needle, then F12
    pg.evaluate("([n, k]) => { const t = document.getElementById('ta'); t.focus(); let i = -1; for (let j = 0; j <= k; j++) i = t.value.indexOf(n, i + 1); t.setSelectionRange(i + 2, i + 2); }", [needle, k])
    key(pg, 'F12', .5)
BIN = build(REPO)
cards, lists = [], []
with browser() as br:
    srv = start(BIN, project(FILES), home=tempfile.mkdtemp(prefix='home-', dir=TMP)); pg = page(br, srv.url)
    # headless Chrome hands the page the 'resize' of a new viewport only at its next frame, which may come seconds later, while a card
    # is open (any resize closes the card): the test asks for frames until the page has taken the new size and rebuilt the scene for it
    ev(pg, "(window.__rs = 0, addEventListener('resize', () => __rs++), 1)")
    pg.set_viewport_size({'width': 1280, 'height': 800})
    up = waits(pg, lambda s: s['ses'] == '' and s['ws'] == 1, 'the page to connect')
    up = waits(pg, "(requestAnimationFrame(() => 0), __rs > 0 && lw === hero.clientWidth && lh === hero.clientHeight)", 'the new size') and up
    open_file(pg, 'app.ts')
    for sz in (0, 1, 2):                                                       # smallest (also the default), middle, largest
        if sz: pg.focus('#ta'); key(pg, 'Alt+Equal', 1)                        # «+», as the owner presses it
        else: ev(pg, 'setSize(0)'); time.sleep(.4)
        if ev(pg, 'szI') != sz: cards.append((sz, -1, {'ok': False, 'r': 'size %s' % ev(pg, 'szI')}))
        for k in (0, 1):                                                       # the call far right on line 2, the call on the last line
            f12_at(pg, 'findThing(', k); waits(pg, "!$('df').hidden && /function findThing/.test($('dfCode').textContent)", 'def card')
            cards.append((sz, k, ev(pg, CARD))); key(pg, 'Escape', .3)
        key(pg, 'Meta+Shift+f'); pg.fill('#pkIn', 'findThing'); waits(pg, "document.querySelectorAll('#pkList .pr.po').length === 5", 'five hits'); time.sleep(.3)
        lists.append((sz, ev(pg, LIST))); key(pg, 'Escape', .3)
    check('the definition card lies inside the window at all three sizes', up and all(c[2]['ok'] for c in cards), cards)
    check('rows of the list (five at each size) do not overlap', all(len(l) == 5 for _, l in lists) and all(x['apart'] for _, l in lists for x in l), lists)
    check('path text does not run out of the column', all(x['inside'] for _, l in lists for x in l), lists)
    check('an item takes at most five lines', all(x['rows'] <= 5 for _, l in lists for x in l), lists)
    check('nothing in the console', not pg.errs, pg.errs)
    pg.context.close(); stop(srv)
done('d67')
