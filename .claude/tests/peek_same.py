# The search window over an open file: a letter that leaves the found line where it was does not build the preview again (it depends on the file, its text and
# the line, not on the query), and the preview still stands exactly as a full build would put it, also after it was scrolled by hand. Another line, an edit,
# another file, another palette, a resized window and a window opened anew do build it. A read of a closed file that fails after the arrows have left
# it says nothing: the preview of the file now chosen stays.
#   python3 .claude/tests/peek_same.py
from beacon_test import *

def body(n, marks): return ''.join((marks[i] if i in marks else f'const row{i} = call({i}, "s{i}"); // note {i}') + '\n' for i in range(1, n + 1))
FILES = {'a.ts': body(400, {1: 'const firstword = 1;', 200: 'const middleword = 2;', 230: 'const longword = "' + 'abc ' * 220 + '";', 300: 'const middlother = 3;', 400: 'const lastword = 4;'}),
         'short.ts': 'let a = 1;\nconst tinyword = 2;\nlet b = 3;\n', 'z.ts': 'const tinyword = 9;\n'}
SHOWN = "(() => { const p = $('pkPrev'); return [p.innerHTML, p.scrollTop, p.scrollLeft, $('pkPath').textContent]; })()"
FRAMES = "new Promise(r => requestAnimationFrame(() => requestAnimationFrame(() => r(1))))"
def mark(pg): ev(pg, FRAMES); ev(pg, "(() => { __kid = $('pkPrev').firstChild; })()")
def kept(pg): ev(pg, FRAMES); return ev(pg, "!!__kid && $('pkPrev').firstChild === __kid")
def ask(pg, q): pg.fill('#pkIn', q); ev(pg, FRAMES)
def afresh(pg, q): key(pg, 'Escape', .05); ev(pg, "peekOpen('file')"); ask(pg, ''); ask(pg, q); return ev(pg, SHOWN)     # an empty query clears the preview: the next one is a full build
def put(pg, name): open_file(pg, name); ev(pg, "(() => { ta.focus(); ta.setSelectionRange(0, 0); })()"); ev(pg, "peekOpen('file')")

BIN = build(REPO)
with browser() as br:
    srv = start(BIN, project(FILES)); pg = page(br, srv.url)
    waits(pg, lambda s: s['ses'] == '' and s['ws'] == 1, 'the page to connect'); ev(pg, "document.fonts.ready.then(() => 1)")
    for name, word, line in (('a.ts', 'firstword', 1), ('a.ts', 'middleword', 200), ('a.ts', 'longword', 230), ('a.ts', 'lastword', 400), ('short.ts', 'tinyword', 2)):
        put(pg, name); gold = afresh(pg, word); ask(pg, ''); ask(pg, word[:-3]); mark(pg)
        check(f'{word}: the found line is {line}', ev(pg, "$('pkPrev').querySelector('.hit').dataset.n") == str(line))
        pg.keyboard.type(word[-3:-1]); check(f'{word}: two more letters, the same line: the preview is not built again', kept(pg))
        ev(pg, "(() => { const p = $('pkPrev'); p.scrollTop += 90; p.scrollLeft = 40; })()"); pg.keyboard.type(word[-1]); same = kept(pg); now = ev(pg, SHOWN)
        check(f'{word}: a letter after a scroll by hand: not built again', same)
        check(f'{word}: the same html, place and path as a full build', now == gold, [now[1:], gold[1:], now[0] == gold[0]])
        key(pg, 'Escape', .05)
    # the letters come faster than the frames: the place settled a frame later is the one kept
    put(pg, 'a.ts'); gold = afresh(pg, 'middleword'); ask(pg, '')
    ev(pg, "(() => { for (const q of ['middlew', 'middlewo', 'middlewor', 'middleword']) { $('pkIn').value = q; peekRun(false); } })()"); ev(pg, FRAMES)
    check('four letters in one frame: the place of a full build', ev(pg, SHOWN) == gold)
    # what does change it
    ask(pg, 'middl'); mark(pg); ask(pg, 'middlo'); check('another line: built', not kept(pg) and ev(pg, "$('pkPrev').querySelector('.hit').dataset.n") == '300')
    ask(pg, 'middlew'); mark(pg); ev(pg, "ta.setRangeText('X', starts[200], starts[200], 'end'); ta.dispatchEvent(new Event('input'))"); ask(pg, 'middlewo')
    check('the text edited: built, the new text is shown', not kept(pg) and ev(pg, "$('pkPrev').querySelector('[data-n=\"201\"]').textContent.startsWith('Xconst')"))
    mark(pg); ev(pg, "setSyn(synI + 1)"); ask(pg, 'middlewor'); check('another palette: built', not kept(pg)); ev(pg, "setSyn(synI - 1)"); ask(pg, 'middleword')
    mark(pg); vp = pg.viewport_size; pg.set_viewport_size({'width': vp['width'], 'height': 680}); ev(pg, FRAMES); ask(pg, 'middlewor'); now = ev(pg, SHOWN); built = not kept(pg)
    check('a lower window: built, the place of a full build there', built and now == afresh(pg, 'middlewor')); pg.set_viewport_size(vp); ev(pg, FRAMES); ask(pg, 'middleword')
    mark(pg); key(pg, 'Escape', .05); ev(pg, "peekOpen('file')"); ask(pg, 'middleword'); check('the window opened anew: built', not kept(pg))
    mark(pg); ask(pg, 'nothing like it'); check('nothing found: the preview is empty', ev(pg, "$('pkPrev').innerHTML") == ''); ask(pg, 'middleword'); check('found again: built, on the same line', ev(pg, "$('pkPrev').querySelector('.hit').dataset.n") == '200')
    mark(pg); key(pg, 'Escape', .05); put(pg, 'short.ts'); ask(pg, 'tiny'); check('another file: built', not kept(pg) and 'short.ts' in ev(pg, "$('pkPath').textContent"))
    # the read of a closed file fails: said while it is the chosen one, not over the preview of the file the arrows went on to
    key(pg, 'Escape', .05); put(pg, 'short.ts'); ev(pg, "(() => { const real = call; window.__bad = []; call = (op, args) => op === 'peek' ? new Promise((_, no) => __bad.push(no)) : real(op, args); })()")
    PATH = "$('pkPath').textContent.includes('z.ts')"
    def to_closed():
        ev(pg, "peekOpen('proj')"); pg.fill('#pkIn', ''); pg.fill('#pkIn', 'tinyword'); waits(pg, "pk.hits.length === 2", 'both files found')
        if not ev(pg, PATH): key(pg, 'ArrowDown', .05)
        check('the closed file is chosen, its read is waiting', ev(pg, PATH) and waits(pg, "__bad.length > 0", 'the read'))
    def fail(): ev(pg, "__bad.splice(0).forEach(no => no(new Error('gone')))"); ev(pg, FRAMES)
    to_closed(); fail(); check('the read fails on the chosen file: said', 'не удалось' in ev(pg, "$('pkPrev').textContent"))
    key(pg, 'Escape', .05); to_closed(); key(pg, 'ArrowDown', .05); ev(pg, FRAMES); gold = ev(pg, SHOWN); fail(); now = ev(pg, SHOWN)
    check('the read fails after the arrow left: the preview of the open file stays', 'short.ts' in gold[3] and 'tinyword' in gold[0] and now == gold, [now[3], now[0][:120]])
    check('no errors on the page', not pg.errs, pg.errs)
    stop(srv)
done('peek_same')
