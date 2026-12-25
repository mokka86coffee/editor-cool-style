# A missing name with several places to import it from: the window of its error (#dgPop, js/editor/diag-import.js) lists them, a click on one puts the
# import in as one step of undo and saves nothing. The real TypeScript service; from the hover in the code and from a phrase of the show.
#   python3 .claude/tests/import_pick.py        (IMPORT_SHOT=<file.png>: the window with its list, x2)
from beacon_test import *
import base64

need_ts('import_pick')
BODY = '// первая строка\n' + ''.join(f'export const v{i} = {i};\n' for i in range(120))
files = {'tsconfig.json': TSCONFIG, 'package.json': '{"name":"p"}', 'warm.ts': 'export const w = 1;\n',
         'one.ts': 'export const twice = 1;\n', 'two.ts': 'export const twice = 2;\n',
         'miss.ts': "import './warm';\n// начало\n", 'show.ts': "import './warm';\n// начало\n", 'far.ts': BODY}
files.update({'only.ts': 'export const single = 1;\n', 'off.ts': "import './warm';\n// начало\n", 'col.ts': "import './warm';\n// начало\n"})
files.update({f'm{i}.ts': f'export const many = {i};\n' for i in range(8)})
d = project(files); link_ts(d)
disk = lambda n: open(os.path.join(d, n)).read()
ROWS = "[...document.querySelectorAll('#dgPop .im-i')].map(e => e.textContent)"
WORD = "n => { const r = hl.children[n - 1 - hlTop].querySelector('.sp-u, .sp-line').getBoundingClientRect(); return [r.left + r.width / 2, r.top + r.height / 2]; }"

def add(pg, name, line):                                                     # typed at the end and saved: the ask is here, the error is marked
    open_file(pg, name); ev(pg, "(() => { ta.focus(); ta.setSelectionRange(ta.value.length, ta.value.length); })()"); pg.keyboard.type(line); save(pg)
    wait(pg, "!cur.dirty && (FIX_ASK.get(cur.path) || []).length && cur.dg && cur.dg.by && cur.dg.by.size", 'the ask and the error', 20)
def word(pg, n):                                                              # the mark is drawn a frame after the data: wait for it, take its middle in the same step
    wait(pg, f"hl.children[{n} - 1 - hlTop] && hl.children[{n} - 1 - hlTop].querySelector('.sp-u, .sp-line')", 'the mark'); return pg.evaluate(WORD, n)
BUSY = "$('dgPop') && $('dgPop').getClientRects().length && $('dgPop').textContent.includes('не получилось, сохрани ещё раз')"
def hover(pg, n):
    pg.mouse.move(5, 5); ev(pg, "dgOff()"); time.sleep(.3); x, y = word(pg, n); pg.mouse.move(x - 2, y); pg.mouse.move(x, y); wait(pg, "$('dgPop')", 'the window'); time.sleep(.25)
def row(pg, i, click=True):                                                  # the mouse goes to the row slowly, as a hand does
    r = pg.locator('#dgPop .im-i').nth(i).bounding_box(); x, y = r['x'] + 60, r['y'] + r['height'] / 2; pg.mouse.move(x, y, steps=12); time.sleep(.3)
    if click: pg.mouse.click(x, y)

with browser() as br:
    srv = start(build(), d, cwd=REPO); pg = page(br, srv.url, OPS); ready(pg)
    t0 = time.time()
    while time.time() - t0 < 60 and not pg.evaluate("call('fix', { path: 'warm.ts', text: 'export const w = twice;\\n' })").get('ask'): time.sleep(.3)

    add(pg, 'miss.ts', 'export const m = [twice];\n'); typed = text(pg); sel = ev(pg, "[ta.selectionStart, ta.selectionEnd]")
    hover(pg, 3); got = waits(pg, ROWS + ".length === 2", 'rows', 3); rows = ev(pg, ROWS)
    check('hover on the error: two rows of places', rows == ['импорт из ./one', 'импорт из ./two'], rows)
    if not got: done('import_pick')
    row(pg, 1, False); time.sleep(2.3)
    check('the mouse on the list holds the window', ev(pg, ROWS) == rows)
    if os.environ.get('IMPORT_SHOT'):
        r = pg.locator('#dgPop').bounding_box(); clip = {'x': max(0, r['x'] - 60), 'y': max(0, r['y'] - 70), 'width': r['width'] + 120, 'height': r['height'] + 100, 'scale': 2}
        png = pg.context.new_cdp_session(pg).send('Page.captureScreenshot', {'clip': clip})['data']; open(os.environ['IMPORT_SHOT'], 'wb').write(base64.b64decode(png))
    row(pg, 1); wait(pg, "ta.value.includes('twice }')", 'the import')
    want = "import { twice } from './two';"
    check('a click on the second: its import is in the text, the rest is whole', want in text(pg) and text(pg).endswith('export const m = [twice];\n') and './one' not in text(pg), repr(text(pg)))
    check('FIX_ASK is empty, the window is closed', ev(pg, "!FIX_ASK.get(cur.path) && !dgOn") and waits(pg, "!$('dgPop')", 'closed', 2))
    check('unsaved: the disk is as it was', ev(pg, "cur.dirty") and disk('miss.ts') == typed, repr(disk('miss.ts')))
    check('the caret stays at its letter, the keys are in the code', ev(pg, "ta.selectionStart === ta.value.length && document.activeElement === ta"))
    key(pg, 'Meta+z', .3)
    check('one Cmd+Z takes the import back', text(pg) == typed and ev(pg, "[ta.selectionStart, ta.selectionEnd]") == sel, repr(text(pg)))
    pg.mouse.move(5, 5); hover(pg, 3)
    check('no ask: the window as before', ev(pg, ROWS) == [] and ev(pg, "!document.querySelector('#dgPop .im') && !!document.querySelector('#dgPop .one')"))

    add(pg, 'show.ts', 'export const s = many;\n'); pg.mouse.move(5, 5); ev(pg, "dgOff()"); time.sleep(.3); ev(pg, "dgShowAll()"); time.sleep(.8)
    r = pg.locator('.dg-ph span').first.bounding_box(); pg.mouse.move(r['x'] + 20, r['y'] + 8, steps=4); time.sleep(.4)
    rows = ev(pg, ROWS); rest = ev(pg, "(document.querySelector('#dgPop .im u') || {}).textContent")
    check('a phrase of the show: six rows and «ещё 2»', len(rows) == 6 and rest == 'ещё 2', [rows, rest])
    ev(pg, "(() => { window.__c = call; window.call = (op, a) => op === 'importApply' ? (window.__bad ? Promise.reject(new Error('net')) : Promise.resolve({ ok: true, state: 'busy', edits: [] })) : __c(op, a); })()")
    was = text(pg); row(pg, 0)
    check('busy: the line about it, the text is whole', waits(pg, BUSY, 'the line', 5) and text(pg) == was)
    ev(pg, "(window.__bad = 1, dgOff())"); hover(pg, 3); row(pg, 0)
    check('a network error: the same line', waits(pg, BUSY, 'the line', 5) and text(pg) == was)
    ev(pg, "(() => { window.call = __c; dgOff(); })()")
    pg.mouse.move(5, 5); time.sleep(.2); ev(pg, "dgShowAll()"); time.sleep(.8); pg.mouse.move(r['x'] + 20, r['y'] + 8, steps=4); time.sleep(.4); row(pg, 2)
    check('from the phrase: the picked import, the show is gone', waits(pg, "ta.value.includes(\"import { many } from './m2';\") && !dgOn", 'import', 5), repr(text(pg)))

    add(pg, 'far.ts', 'export const f = twice;\n'); n = ev(pg, "cur.dg.by.keys().next().value"); y0 = word(pg, n)[1]; hover(pg, n); row(pg, 0)
    waits(pg, "ta.value.includes(\"from './one'\")", 'import', 5); time.sleep(.3)
    y1 = ev(pg, "hl.firstElementChild.getBoundingClientRect().top + (lineAt(ta.value.lastIndexOf('twice')) - hlTop + .5) * LH")
    check('far from the top: the line under the eyes stays in its place', 'import { twice }' in text(pg) and abs(y1 - y0) <= 3, [y0, y1])
    ev(pg, "$('fmtBtn').click()"); add(pg, 'off.ts', 'export const o = single;\n'); hover(pg, 3)   # «формат» off: no fix, the place comes with the messages
    check('no fix on the save, one place: one row', ev(pg, ROWS) == ['импорт из ./only'], ev(pg, ROWS)); row(pg, 0)
    check('… and a click puts it in', waits(pg, "ta.value.includes(\"import { single } from './only';\")", 'import', 5), repr(text(pg)))
    add(pg, 'col.ts', 'export const c = [twice];\n'); hover(pg, 3)
    col = ev(pg, "[getComputedStyle(document.querySelector('#dgPop .im b')).color, getComputedStyle(document.querySelector('#dgPop .one b, #dgPop .hd q')).color]")
    check('the path of the import is not in the colour of the error name', col[0] != col[1], col)
    two = ev(pg, "(() => { const e = document.querySelector('#dgPop .one').parentNode, i = document.querySelector('#dgPop .im-i').closest('#dgPop > *'); return [e !== i && e.id !== 'dgPop', i.getBoundingClientRect().top - e.getBoundingClientRect().bottom]; })()")
    check('two plates, a gap between them', two[0] and two[1] > 0, two)
    a = pg.locator('#dgPop .dg-er').bounding_box(); x = a['x'] + 40; pg.mouse.move(x, a['y'] + a['height'] / 2, steps=4)
    pg.mouse.move(x, a['y'] + a['height'] + two[1] / 2, steps=4); time.sleep(1.5); row(pg, 0, False); time.sleep(1.5)
    check('the mouse crosses the gap to the second plate, the window stays', ev(pg, "!!dgOn && !!document.querySelector('#dgPop .dg-im')"))
    check('a clean console', not pg.errs, pg.errs); stop(srv)
done('import_pick')
