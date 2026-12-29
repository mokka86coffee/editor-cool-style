# The search window, in a file and across the project, by the owner's final mockup (D498: fixtures/find-mock-wide.html): the places by its formulas from the box of the window, the strip with the seal in a light
# theme and the tear in a dark one, counted by a worker once and kept, the number, a row for a place, the ovals and the threads, both ends of a file, a double click, the wheel, the ways between the looks, and what runs: one timer
# while the window is open, nothing once it is closed.
#   python3 .claude/tests/find_ring.py
from beacon_test import *

MOCK = open(os.path.join(REPO, '.claude/tests/fixtures/find-mock-wide.html'), encoding='utf-8').read()
DRAFT = re.search(r"useDraft\.ts', t: `(.*?)` \}", MOCK, re.S).group(1)
LONG = ''.join(f'const row{i} = needle(needle, {i});\n' if i % 50 == 0 or i == 1 else f'const row{i} = {i};\n' for i in range(1, 5001)).rstrip('\n')
FILES = {'web/editor/hooks/useDraft.ts': DRAFT, 'long.ts': LONG, 'min.js': 'x ' * 1000 + '\nlet x;\n', 'wide.ts': 'const имяДлинное = "' + 'a' * 300 + '" + needle;\nconst b = needleneedle;\n'}
TIMERS = """(() => { const S = setInterval, C = clearInterval; window.__iv = new Map(); setInterval = (f, ms, ...a) => { const id = S(() => { __tick = (window.__tick || 0) + (ms === 250); f(); }, ms, ...a); __iv.set(id, String(f)); return id; };
  clearInterval = id => { __iv.delete(id); C(id); };
  window.__obs = new Set(); const O = MutationObserver.prototype, o = O.observe, d = O.disconnect; O.observe = function (...a) { __obs.add(this); return o.apply(this, a); }; O.disconnect = function () { __obs.delete(this); return d.call(this); };
  window.__work = []; const Wk = Worker; Worker = class extends Wk { constructor(...a) { super(...a); __work.push(this); this.live = true; } postMessage(m, ...a) { this.parts = m.parts; super.postMessage(m, ...a); } terminate() { this.live = false; super.terminate(); } };
  window.__vis = 0; const A = document.addEventListener, R = document.removeEventListener; document.addEventListener = function (t, ...a) { __vis += t === 'visibilitychange'; return A.call(this, t, ...a); }; document.removeEventListener = function (t, ...a) { __vis -= t === 'visibilitychange'; return R.call(this, t, ...a); }; })();"""
LIVE = "[...__iv.values()].filter(x => x.includes('rgFan') || x.includes('RG.g')).length"
REST = "[[...__iv.values()].filter(x => x.includes('RG.g')).length, __obs.has(rgLook), RG.raf, RG.late, RG.t, document.getAnimations().filter(a => a.effect.target && a.effect.target.closest && a.effect.target.closest('#peek')).length + RG.press + (RG.job ? 1 : 0) + __work.filter(w => w.live).length]"
FRAMES = "new Promise(r => requestAnimationFrame(() => requestAnimationFrame(() => requestAnimationFrame(() => r(1)))))"
INK = "(id => { const c = $(id); if (!c.width) return 0; const d = c.getContext('2d').getImageData(0, 0, c.width, c.height).data; let n = 0; for (let i = 3; i < d.length; i += 4) n += d[i] > 0; return n; })"
NODES = "['pkPath', 'pkCount'].every(i => $(i).parentNode.className === 'pk-bar') && ['pkIn', 'pkTip'].every(i => $(i).closest('#peek')) && $('pkOver').querySelectorAll('#pkIn, #pkPath, #pkCount, #pkTip').length === 0"
def box(pg, q): return ev(pg, f"(() => {{ const p = $('peek').getBoundingClientRect(), b = document.querySelector('{q}').getBoundingClientRect(); return [b.left - p.left, b.top - p.top, b.width, b.height]; }})()")
def near(a, b, d=.8): return len(a) == len(b) and all(abs(x - y) <= d for x, y in zip(a, b))
def find(pg, q, at=0):
    ev(pg, f"(() => {{ ta.focus(); ta.setSelectionRange({at}, {at}); peekOpen('file'); }})()"); pg.fill('#pkIn', q); ev(pg, FRAMES)
def at(pg): return ev(pg, "[caret()[0] + 1, ta.value.slice(ta.selectionStart, ta.selectionEnd), $('peek').hidden, document.activeElement.id]")
def count(pg): return ev(pg, "[$('pkCount'), $('pkScope').querySelector('small')].filter(Boolean).map(e => e.textContent)")
# is the line of the code seen: the share left by the fading at its middle
SEEN = "(() => { const p = $('pkPrev'), h = p.querySelector('.hit').offsetTop - p.scrollTop + RG.g.lh / 2, H = p.clientHeight, s = getComputedStyle(p), up = p.classList.contains('t0') ? 1 : h / H / .14, dn = p.classList.contains('b0') ? 1 : (H - h) / H / .14; return Math.min(1, up, dn); })()"

# across the project: the same window; twice on a line of the code, any line, in both searches
MANY = ''.join(f'const m{i} = {"beam(" + str(i) + ")" if i % 40 == 0 else i};\n' for i in range(1, 1001))
PROJ = {'app.ts': 'let one = 1;\nlet two = 2;\nlet three = 3;\nbeam(one);\n' + 'x;\n' * 60, 'src/a/first.ts': 'import x;\n\tconst я = "😀"; мойbeamLong(beam);\nbeam();\n', 'src/b/second.ts': MANY,
  'src/c/a_very_long_file_name_that_does_not_fit_into_the_column_' + 'x' * 30 + '.ts': 'beam;\n', 'z/flood.ts': 'flood;\n' * 450, 'z/pressed.js': 'y ' * 400 + 'faraway;\n',
  # D505: the same names in different folders; a long line with a short name; a long folder with a long name
  **{p: 'sameName;\n' for p in ('index.ts', 'a/common/index.ts', 'b/common/index.ts', 'x/d/e.ts', 'd/e.ts', 'k/only.ts')}, **{p: 'stretched(' + 'argument, ' * 20 + ');\n' for p in ('ui/Button.tsx', 'orders/index.ts', 'payments/index.ts', 'widgets/index.ts')}, 'k/ok.ts': 'stretched(' + 'argument, ' * 20 + ');\n',
  # D508: 'toned' is declared in three files and used in them and in three more
  **{f'tone/{n}.ts': ('export const toned = 1;\n' if n in 'bdf' else '') + 'toned;\ntoned;\n' for n in 'abcdef'},
  'src/integration-gateway-adapters-of-the-bank/payments-and-orders.controller.service.ts': 'export function lengthyName(' + 'a: string, ' * 9 + 'b) {}\n'}
ROWS = "[...document.querySelectorAll('#pkList .pr')].map(r => [r.querySelector('.w').textContent, r.querySelector('.x').textContent, (r.querySelector('.f') || {}).textContent || ''])"
SHOWN = "[pk.hits[pk.sel].path, $('pkPath').textContent.slice(1), +($('pkPrev').querySelector('.hit') || { dataset: {} }).dataset.n, [...$('pkPrev').querySelectorAll('mark.me')].map(m => m.textContent).join('')]"
def across(pg, q, n): ev(pg, "peekOpen('proj')"); pg.fill('#pkIn', q); waits(pg, f"pk.q === '{q}' && pk.note !== 'ищу…' && pk.hits.length === {n} && !!$('pkPrev').querySelector('.hit')", q); ev(pg, FRAMES)
# D508: the threads as rgFan draws them, a row for a row: [its file, chosen, the colours of its lines, their opacities, widths]; the order of the calls: the usual rows by two lines, then the chosen one by three
THREADS = """(() => { const c = $('pkFan').getContext('2d'), L = []; c.stroke = () => L.push([c.strokeStyle, +c.globalAlpha.toFixed(3), +c.lineWidth.toFixed(2)]); rgFan(); delete c.stroke;
  const f = r => pk.hits[RG.list[r.i][0]].path || '', row = (r, l) => [f(r), r.on, [...new Set(l.map(x => x[0]))], l.map(x => x[1]), l.map(x => x[2])], on = RG.rows.find(r => r.on);
  return [...RG.rows.filter(r => !r.on).map((r, k) => [r.i, row(r, L.slice(k * 2, k * 2 + 2))]), [on.i, row(on, L.slice(-3))]].sort((a, b) => a[0] - b[0]).map(x => x[1]); })()"""
def by_file(rows):
    """One colour in a row and in a file, another one in the next file."""
    of = {}; return all(len(r[2]) == 1 and of.setdefault(r[0], r[2][0]) == r[2][0] for r in rows) and all(a[0] == b[0] or a[2] != b[2] for a, b in zip(rows, rows[1:]))
def tones(rows): return {r[0]: r[2][0] for r in rows}
def file_colours(pg):
    across(pg, 'beam', 29); a = ev(pg, THREADS); check('D508: the threads of a file are of one colour, those of the next file of another', len(tones(a)) >= 3 and by_file(a), a)
    check('D508: the usual ones are seen, the chosen one is the thickest', all(.6 <= r[3][0] <= .75 for r in a[1:]) and a[0][1] and a[0][3:] == [[1, .5, .5], [1.9, .85, .85]], a)
    key(pg, 'ArrowDown', .3); b = ev(pg, THREADS); check('D508: another row is chosen: the colours stay, its own too', b[1][1] and by_file(b) and tones(a) == tones(b), b); key(pg, 'Escape')
    ev(pg, "peekOpen('proj', true)"); pg.fill('#pkIn', 'toned'); ev(pg, "(pk.def = true, peekRun(true))"); waits(pg, "pk.note !== 'ищу…' && !!document.querySelector('#pkList .pr.def')", 'the declarations'); ev(pg, FRAMES)
    d = ev(pg, THREADS); order = [r[0] for r in d]; twice_in = [f for f in set(order) if any(x == f and y != f and f in order[i + 1:] for i, (x, y) in enumerate(zip(order, order[1:])))]
    check('«определение», D508: a file met twice has one colour, the neighbours differ', len(twice_in) >= 2 and len(tones(d)) >= 5 and by_file(d), d)
    was = tones(d); i = ev(pg, 'themeI'); dust = ev(pg, "THEMES.findIndex(t => t[0] === 'пыль')"); ev(pg, f'setTheme({dust})'); ev(pg, FRAMES); l = ev(pg, THREADS); ev(pg, f'setTheme({i})'); ev(pg, FRAMES)
    check('D508: a new theme over the open window: its own colours, and back', by_file(l) and not set(tones(l).values()) & set(was.values()) and tones(ev(pg, THREADS)) == was, l); key(pg, 'Escape')
    find(pg, 'x'); f = ev(pg, THREADS); hot, ln = ev(pg, "(() => { const c = document.createElement('canvas').getContext('2d'); return [RG.hot, RG.ln].map(v => (c.strokeStyle = v, c.strokeStyle)); })()")
    check('in the file, D508: the threads as they were', len(f) > 3 and all(r[2] == [hot if r[1] else ln] and (r[1] or all(.16 <= o <= .42 for o in r[3])) for r in f), f); key(pg, 'Escape')
def twice(pg, sel): b = pg.locator(sel).bounding_box(); pg.mouse.dblclick(b['x'] + 90, b['y'] + b['height'] / 2); time.sleep(.4)
def project_search(br, BIN):
    srv = start(BIN, project(PROJ)); pg = page(br, srv.url, TIMERS); waits(pg, lambda s: s['ses'] == '' and s['ws'] == 1, 'the page to connect'); open_file(pg, 'app.ts')
    file_colours(pg)
    across(pg, 'beam', 29); rows = ev(pg, ROWS)
    check('project: the window of the mockup, the number, which one', ev(pg, "$('peek').className") == 'rg' and count(pg) == ['29', '1-е'] and ev(pg, "$('pkScope').firstChild.data") == 'в проекте', (ev(pg, "$('peek').className"), count(pg)))
    check('project: a file is named by its first row only', [r[2] for r in rows[:5]] == ['app.ts', 'a/first.ts', '', 'b/second.ts', ''] and rows[0][:2] == ['4', 'beam(one);'], rows)
    check('project: only the rows in view are in the page', len(rows) == ev(pg, 'RG.g.n') < 29, len(rows))
    check('project: a row is the found name, of any script, the rest of its line', rows[1][:2] == ['2', 'мойbeamLong(beam);'], rows[1])
    key(pg, 'ArrowDown', .3); ev(pg, FRAMES); check('project: the code of a file that is not open, the place lit past an emoji and a tab', ev(pg, SHOWN) == ['src/a/first.ts', 'src/a/first.ts', 2, 'beam'], ev(pg, SHOWN))
    check('project: the oval and the thread', ev(pg, "$('pkPrev').querySelectorAll('.ov path.on').length") == 1 and ev(pg, "$('pkPrev').querySelector('.ov .on').getAttribute('d').length") > 100 and ev(pg, INK + "('pkWay')") > 100 and ev(pg, INK + "('pkFan')") > 500)
    key(pg, 'ArrowDown'); key(pg, 'ArrowDown', .3); ev(pg, FRAMES); check('project: the next file', ev(pg, SHOWN) == ['src/b/second.ts', 'src/b/second.ts', 40, 'beam'] and count(pg)[1] == '4-е', ev(pg, SHOWN))
    ev(pg, "(__kid = $('pkPrev').firstChild, true)"); key(pg, 'ArrowDown', .2); check('project: a near place of the same file: the code is not built again', ev(pg, SHOWN)[2:] == [80, 'beam'] and ev(pg, "$('pkPrev').firstChild === __kid"), ev(pg, SHOWN))
    for _ in range(3): key(pg, 'ArrowDown', .2)
    ev(pg, FRAMES); check('project: a far one: built round it', ev(pg, SHOWN)[2:] == [200, 'beam'] and ev(pg, SEEN) == 1, ev(pg, SHOWN)); check('project: the first row in view has its name again', ev(pg, ROWS)[0][2] != '', ev(pg, ROWS)[0])
    ev(pg, "(() => { const real = call; window.__go = null; call = (op, a) => op === 'peek' ? new Promise(r => __go = r).then(() => real(op, a)) : real(op, a); window.__real = real; pk.cache.clear(); })()"); key(pg, 'ArrowUp'); [key(pg, 'ArrowUp', .02) for _ in range(5)]
    check('project: the code of the chosen file is on its way: no thread to the old one', ev(pg, SHOWN)[0] == 'src/a/first.ts' and ev(pg, "RG.me") is None and ev(pg, INK + "('pkWay')") == 0, ev(pg, SHOWN)); ev(pg, "(call = __real, 0)"); key(pg, 'ArrowDown', .3); key(pg, 'ArrowUp', .3)
    last = ev(pg, 'RG.list.length - 1'); ev(pg, "(pk.sel = 28, peekPaint())"); time.sleep(.3); b = ev(pg, "(() => { const r = document.querySelector('#pkList .on'), f = r.querySelector('.f').getBoundingClientRect(), x = r.querySelector('.x').getBoundingClientRect(); return [r.getBoundingClientRect().right - $('peek').getBoundingClientRect().left, RG.g.list, x.width]; })()"); check('project: a long file name stays in the column and leaves the found one', last == 28 and b[0] <= b[1] - 20 and b[2] > 30, b)
    # D505: «folder/file», more folders only where two files would read the same; the size is --find-file-fs; the text of the line gives way first
    across(pg, 'sameName', 6); got = ev(pg, "Object.fromEntries([...document.querySelectorAll('#pkList .pr')].map(r => [pk.hits[r.dataset.i].path, r.querySelector('.f').textContent]))")
    check('project: the names of the files differ', got == {'index.ts': 'index.ts', 'a/common/index.ts': 'a/common/index.ts', 'b/common/index.ts': 'b/common/index.ts', 'x/d/e.ts': 'x/d/e.ts', 'd/e.ts': 'd/e.ts', 'k/only.ts': 'k/only.ts'}, got)
    FF = "['.f', '.w u'].map(q => parseFloat(getComputedStyle(document.querySelector('#pkList .pr ' + q)).fontSize))"; k = ev(pg, FF); check('project: the name is not smaller than the number of the line', k[0] >= k[1], k)
    ev(pg, "document.documentElement.style.setProperty('--find-file-fs', '17px')"); check('--find-file-fs is its size', ev(pg, FF)[0] == 17, ev(pg, FF)); ev(pg, "document.documentElement.style.removeProperty('--find-file-fs')")
    CUT = "(() => { const r = document.querySelector('#pkList .pr'), P = $('peek').getBoundingClientRect().left, c = q => { const e = r.querySelector(q); return e ? [e.scrollWidth > e.clientWidth, e.getBoundingClientRect().width] : [true, 0]; }; return { x: c('.x'), d: c('.f .fd'), n: c('.f .fn'), end: r.getBoundingClientRect().right - P, list: RG.g.list || 0 }; })()"
    across(pg, 'stretched', 5)
    k = ev(pg, "[...document.querySelectorAll('#pkList .pr')].map(r => { const [x, d, n] = ['.x', '.f .fd', '.f .fn'].map(q => r.querySelector(q)), w = e => { const g = document.createRange(); g.selectNodeContents(e); return g.getBoundingClientRect().width; }, c = e => getComputedStyle(e).color; return [d.textContent + n.textContent, x.scrollWidth > x.clientWidth, Math.abs(d.getBoundingClientRect().width - w(d)) < .1, Math.abs(n.getBoundingClientRect().width - w(n)) < .1, c(d) === c(r.querySelector('.f')) && c(n) === c(d)]; })")
    check('project: a long line: its text is cut; the folder and the name are whole, side by side, of one colour', len(k) == 5 and all(all(r[1:]) for r in k), k)
    ev(pg, "peekOpen('proj', true)"); pg.fill('#pkIn', 'lengthyName'); ev(pg, "(pk.def = true, peekRun(true))"); waits(pg, "pk.note !== 'ищу…' && !!document.querySelector('#pkList .pr.def')", 'the declaration'); k = ev(pg, CUT)
    check('«определение»: a long folder and a long name: the found one, both parts and the column', k['x'][1] > 30 and k['d'][1] > 20 and k['n'][1] > 20 and k['end'] <= k['list'] - 20, k)
    pg.set_viewport_size({'width': 800, 'height': 900}); ev(pg, FRAMES); time.sleep(.2); k = ev(pg, "[parseFloat($('peek').style.getPropertyValue('--rg-col')), $('peek').offsetWidth]"); check('a narrow screen: the list is the whole window', k[0] == k[1], k); pg.set_viewport_size({'width': 1440, 'height': 900}); ev(pg, FRAMES); time.sleep(.2); key(pg, 'Escape')
    across(pg, 'flood', 400); check('project: more than the server gives', count(pg)[0] == '400+', count(pg)); across(pg, 'faraway', 1); check('project: a place past the letters shown: no oval, the thread to its line', ev(pg, "[RG.me.x, RG.me.w]") == [66, 0] and ev(pg, INK + "('pkWay')") > 50, ev(pg, 'RG.me'))
    pg.fill('#pkIn', 'nowhere at all'); waits(pg, "pk.note === 'в проекте не найдено'", 'nothing'); check('project: nothing found', ev(pg, "$('pkList').textContent") == 'в проекте не найдено' and count(pg) == ['0'] and ev(pg, 'RG.t') == 0, count(pg)); key(pg, 'Escape'); check('project: closed, nothing runs', ev(pg, REST) == [0, False, 0, 0, 0, 0], ev(pg, REST))
    ev(pg, "peekOpen('file')"); pg.click('#pkScope'); ev(pg, FRAMES); check('a click on the caption changes where it searches', ev(pg, "$('pkScope').firstChild.data") == 'в проекте'); pg.click('#pkScope'); check('and back', ev(pg, "$('pkScope').firstChild.data") == 'в файле'); key(pg, 'Escape')
    # twice on the code
    across(pg, 'beam', 29); key(pg, 'ArrowDown'); key(pg, 'ArrowDown', .3); pr = pg.locator('#pkPrev .q[data-n="1"]').bounding_box(); pg.mouse.click(pr['x'] + 90, pr['y'] + 12); time.sleep(.2); check('one click on the code: the window stays', ev(pg, "!$('peek').hidden && cur.path") == 'app.ts')
    for _ in range(5):                                                         # headless Chrome now and then drops the start of a drag, in any text of the page
        time.sleep(.6); pg.mouse.move(pr['x'] + 67, pr['y'] + 12); pg.mouse.down(); pg.mouse.move(pr['x'] + 112, pr['y'] + 12, steps=6); pg.mouse.up(); got = ev(pg, "getSelection().toString()")
        if got: break
    check('a selection by the mouse stays', len(got) > 2 and ev(pg, "!$('peek').hidden"), got); time.sleep(.6)
    twice(pg, '#pkPrev .q[data-n="1"]'); check('twice on a line without the word: closed, the file at that line', at(pg)[0] == 1 and at(pg)[2:] == [True, 'ta'] and ev(pg, 'cur.path') == 'src/a/first.ts', at(pg))
    across(pg, 'beam', 29); [key(pg, 'ArrowDown', .1) for _ in range(3)]; time.sleep(.3); twice(pg, '#pkPrev .q[data-n="40"]'); check('twice on a found line: its place', at(pg) == [40, 'beam', True, 'ta'] and ev(pg, 'cur.path') == 'src/b/second.ts', at(pg))
    find(pg, 'beam', 0); twice(pg, '#pkPrev .q[data-n="43"]'); check('in the file: twice on any line', at(pg)[0] == 43 and at(pg)[2:] == [True, 'ta'] and ev(pg, REST) == [0, False, 0, 0, 0, 0], at(pg))
    # «определение»
    ev(pg, "peekOpen('proj', true)"); pg.fill('#pkIn', 'm40'); ev(pg, "(pk.def = true, peekRun(true))"); waits(pg, "pk.note !== 'ищу…' && !!document.querySelector('#pkList .pr.def')", 'the declaration'); check('«определение»: the same window, its caption, the mark of a declaration', ev(pg, "[$('peek').className, $('pkScope').firstChild.data, getComputedStyle(document.querySelector('#pkList .pr.def'), '::after').content]") == ['rg', 'определение', '"◆"'], ev(pg, "$('pkScope').textContent"))
    k = ev(pg, "[$('pkScope').getBoundingClientRect().right, $('pkPath').getBoundingClientRect().left]"); check('its caption does not reach the path', k[0] < k[1], k); check('project: no errors on the page', not pg.errs, pg.errs); pg.context.close(); stop(srv)

BIN = build(REPO)
with browser() as br:
    srv = start(BIN, project(FILES)); pg = page(br, srv.url, TIMERS); waits(pg, lambda s: s['ses'] == '' and s['ws'] == 1, 'the page to connect'); open_file(pg, 'useDraft.ts')
    find(pg, 'draft')
    if not check('the window of the mockup', ev(pg, "$('peek').classList.contains('rg')")): stop(srv); done('find_ring')
    n = ev(pg, "(ta.value.match(/draft/gi) || []).length"); check('the number is of places, not of lines', count(pg) == [str(n), '1-е'] and ev(pg, 'pk.hits.length') < n, (count(pg), n))
    for _ in range(7): key(pg, 'ArrowDown', .02)
    ev(pg, FRAMES); check('the eighth place is the second one of line 7', count(pg)[1] == '8-е' and ev(pg, "[pk.hits[pk.sel].line, pk.k, $('pkPrev').querySelector('.hit').dataset.n]") == [7, 1, '7'], ev(pg, "[pk.hits[pk.sel].line, pk.k]"))
    check('the lines of the places', ev(pg, "RG.list.slice(0, 8).map(([h]) => pk.hits[h].line).join()") == '2,2,2,3,3,3,7,7' and ev(pg, "[...document.querySelectorAll('#pkList .pr')].every(r => r.querySelector('.w').textContent == pk.hits[RG.list[r.dataset.i][0]].line)"))
    check('one row is chosen', ev(pg, "[...document.querySelectorAll('#pkList .pr.on')].map(r => r.dataset.i)") == ['7'])
    for vw, vh in ((1440, 900), (1920, 1080)):
        pg.set_viewport_size({'width': vw, 'height': vh}); ev(pg, FRAMES); w = min(1360, .8 * vw); top = .34 * vh; h = min(640, vh - round(top) - 90); col = round(max(.25 * w, min(328, .36 * w))); X = col * .44; cx = col + 64; cw = w - col - 84;   # D505: the list is 50 wider, the strip, the seal, the number and the caption stay
        T = f'{vw}: '
        p = ev(pg, "(() => { const r = $('peek').getBoundingClientRect(); return [r.left, r.top, r.width, r.height]; })()"); check(T + 'the window stands where it stood', near(p, [.17 * vw, top, w, h], 1.1), (p, [.17 * vw, top, w, h]))
        LH_, st = ev(pg, '[RG.g.lh, RG.g.st]'); check(T + 'the steps of the mockup', [LH_, st] == [25, 31], (LH_, st))
        b = box(pg, '#pkCount'); check(T + 'the number', near(b, [X - 50, 41, 100, 44]), b); b = box(pg, '#pkScope'); check(T + 'the caption', near(b[:2], [X + 66, 88], 1.5), b); b = box(pg, '#pkPath'); check(T + 'the path', near(b[:2], [cx + 66, 88]), b)
        b = box(pg, '.pk-top'); check(T + 'the field', near(b, [cx - 98, 13, cw + 60, 52], 1.2), b); b = box(pg, '#pkIn'); h0 = box(pg, '#pkHow'); check(T + 'the switches, then the query over the code', near([b[0], b[0] + b[2], h0[0], h0[2]], [cx + 66, w - 58, cx - 98, 146], 1.2), (b, h0))
        b = box(pg, '#pkList .pr'); rows = ev(pg, "document.querySelectorAll('#pkList .pr').length"); check(T + 'the rows', near([b[0], b[1], b[3]], [54, 168.5, 30]) and rows == int((h - 182) // 31) and b[2] <= col + 50 - 76 and ev(pg, "$('peek').style.getPropertyValue('--rg-col')") == f'{col + 50}px' and not ev(pg, "!!document.querySelector('#pkList .f')"), (b, rows))
        b = box(pg, '#pkPrev'); check(T + 'the code', near(b, [cx, 114, cw, (h - 128) // 25 * 25]), b); time.sleep(.2); waits(pg, '!RG.job && !RG.late', 'the pictures', 15); b = box(pg, '#pkInk'); check(T + 'the ink, 122 past the box', near(b, [-122, -122, w + 244, h + 244]), b)
        b = box(pg, '#pkObj'); check(T + 'the tear', near(b, [X - 90, -46, w - 8 - X + 70 + 52, 210], 1.5) and ev(pg, INK + "('pkObj')") > 100000, b)
        check(T + 'the veil over the whole page', ev(pg, "(() => { const s = getComputedStyle($('peek'), '::before'); return [parseFloat(s.width), parseFloat(s.height), s.backdropFilter]; })()") == [vw, vh, 'none'])
        check(T + 'nothing drawn sticks out of the box', ev(pg, "(() => { const p = $('peek').getBoundingClientRect(); return ['pkIn', 'pkHow', 'pkPath', 'pkPrev', 'pkFan', 'pkWay', 'pkList'].every(i => { const b = $(i).getBoundingClientRect(); return b.width > 0 && b.left >= p.left - 1 && b.right <= p.right + 1 && b.top >= p.top - 1 && b.bottom <= p.bottom + 1; }); })()"))
    pg.set_viewport_size({'width': 1440, 'height': 900}); ev(pg, FRAMES); time.sleep(.3)
    FS = "[getComputedStyle($('pkIn')).fontSize, getComputedStyle(document.documentElement).getPropertyValue('--find-fs').trim()]"; check('the size of the query is --find-fs', ev(pg, FS) == ['20px', '20px'], ev(pg, FS))
    check('the code has the letters of the editor', ev(pg, "['fontSize', 'fontFamily', 'fontWeight', 'letterSpacing'].every(k => getComputedStyle($('pkPrev'))[k] === getComputedStyle(hl)[k])"), ev(pg, "[getComputedStyle($('pkPrev')).font, getComputedStyle(hl).font]"))
    ev(pg, "document.documentElement.style.setProperty('--find-code-fs', '20px')"); check('--find-code-fs: the code and the list follow', ev(pg, "[getComputedStyle($('pkPrev')).fontSize, getComputedStyle(document.querySelector('#pkList .pr')).fontSize]") == ['20px', '21.48px']); ev(pg, "document.documentElement.style.removeProperty('--find-code-fs')")
    check('the ink, the tear and both canvases of the threads are drawn', all(ev(pg, INK + f"('{c}')") > m for c, m in (('pkInk', 50000), ('pkObj', 100000), ('pkFan', 500), ('pkWay', 100))))
    k = ev(pg, "$('peek').getBoundingClientRect().toJSON()"); X = ev(pg, 'RG.g.x'); pg.mouse.click(k['right'] - 40, k['top'] + 40); check('a press on the end of the strip: the caret at the end of the query', ev(pg, "[document.activeElement.id, $('pkIn').selectionStart, $('pkIn').selectionEnd]") == ['pkIn', 5, 5])
    E = "(() => { const d = $('pkInk').getContext('2d').getImageData(0, 0, $('pkInk').width, $('pkInk').height), W = d.width, H = d.height; let m = 0; for (let x = 0; x < W; x++) m = Math.max(m, d.data[x * 4 + 3], d.data[((H - 1) * W + x) * 4 + 3]); for (let y = 0; y < H; y++) m = Math.max(m, d.data[y * W * 4 + 3], d.data[(y * W + W - 1) * 4 + 3]); return [m, d.data[((H >> 1) * W + (W >> 1)) * 4 + 3]]; })()"
    check('the ink fades before the edge of its canvas, solid in the middle', ev(pg, E)[0] == 0 and ev(pg, E)[1] == 246, ev(pg, E))
    # the ovals
    OV = "(() => { const o = $('pkPrev').querySelector('.ov'), m = $('pkPrev').querySelector('mark.me').getBoundingClientRect(), r = o.querySelector('.on').getBoundingClientRect(); return [o.querySelector('path').getAttribute('d').split('M').length - 1, o.querySelector('.on').getAttribute('d').split('M').length - 1, Math.abs(r.left + r.width / 2 - m.left - m.width / 2), Math.abs(r.top + r.height / 2 - m.top - m.height / 2), r.width - m.width]; })()"
    o = ev(pg, OV); check('an oval round each place, the chosen one apart and on its word', o[0] == ev(pg, 'RG.list.filter(([h, k]) => pk.hits[h].line - pk.from <= RG.to).length') - 1 and o[1] == 1 and o[2] < 3 and o[3] < 3 and 10 < o[4] < 24, (o, n))
    check('one place is lit, the second one of its line', ev(pg, "[...$('pkPrev').querySelectorAll('mark.me')].map(m => [m.dataset.k, m.closest('.q').dataset.n].join())") == ['1,7'])
    kid = ev(pg, "(__kid = $('pkPrev').firstChild, true)"); key(pg, 'ArrowUp'); check('the other place of the line: the code is not built again', kid and ev(pg, "$('pkPrev').firstChild === __kid") and ev(pg, "$('pkPrev').querySelector('mark.me').dataset.k") == '0')
    # what runs
    check('open: one timer', ev(pg, REST)[0] == 1 and ev(pg, 'RG.t') != 0, ev(pg, REST)); ev(pg, '__tick = 0'); time.sleep(2); tick = ev(pg, '__tick'); check('it ticks 4 times a second', 6 <= tick <= 10, tick); check('nothing else moves', ev(pg, REST)[5] == 0, ev(pg, REST))
    READS = """(() => { let n = 0; const P = Element.prototype, g = P.getBoundingClientRect, G = getComputedStyle; P.getBoundingClientRect = function () { n++; return g.call(this); }; getComputedStyle = (...a) => { n++; return G(...a); };
      rgFan(); P.getBoundingClientRect = g; getComputedStyle = G; return n; })()"""
    check('a tick reads no layout', ev(pg, READS) == 0)
    ev(pg, "(() => { Object.defineProperty(document, 'hidden', { get: () => true, configurable: true }); document.dispatchEvent(new Event('visibilitychange')); })()"); check('a hidden tab: no timer', ev(pg, 'RG.t') == 0)
    ev(pg, "(() => { delete document.hidden; document.dispatchEvent(new Event('visibilitychange')); })()"); check('seen again: the timer is back', ev(pg, 'RG.t') != 0)
    pg.fill('#pkIn', 'no such word'); check('nothing found: said, the number is 0, no timer, no thread', ev(pg, "$('pkList').textContent") == 'ничего не нашлось' and count(pg) == ['0'] and ev(pg, 'RG.t') == 0 and ev(pg, INK + "('pkFan') + " + INK + "('pkWay')") == 0, count(pg))
    pg.fill('#pkIn', ''); check('an empty query', ev(pg, "$('pkList').textContent") == 'что ищем?'); pg.fill('#pkIn', 'draft')
    # closing, also at once after a resize and a scroll
    vis = ev(pg, '__vis'); pg.set_viewport_size({'width': 1500, 'height': 900}); ev(pg, FRAMES); ev(pg, "($('pkPrev').scrollTop += 50, peekClose())"); check('closed: no timer, frame, observer, waiting count or animation', ev(pg, REST) == [0, False, 0, 0, 0, 0] and ev(pg, '__vis') == vis - 1, (ev(pg, REST), vis))
    time.sleep(.4); check('and still so later', ev(pg, REST) == [0, False, 0, 0, 0, 0], ev(pg, REST)); pg.set_viewport_size({'width': 1440, 'height': 900}); time.sleep(.2)
    n = ev(pg, '__work.length'); find(pg, 'draft'); check('opened again: nothing is counted anew, the pictures are there at once', ev(pg, '__work.length') == n and ev(pg, "$('peek').className") == 'rg', (ev(pg, '__work.length'), n))
    ev(pg, "setTheme(THEMES.findIndex(t => t[0] === 'пыль'))"); check('a light theme: the seal comes', waits(pg, "$('peek').classList.contains('waxed') && !RG.job", 'the seal', 15)); time.sleep(.3)
    check('its ink, letters and the strip', ev(pg, "[...$('pkInk').getContext('2d').getImageData($('pkInk').width >> 1, $('pkInk').height >> 1, 1, 1).data]") == [243, 245, 248, 250] and ev(pg, "getComputedStyle($('pkIn')).color") == 'rgb(30, 23, 18)' and near(box(pg, '#pkObj'), [X - 64, -42, 1152 - 8 - X + 38 + 52, 164], 1.5), box(pg, '#pkObj'))
    check('the seal: its place, the number under it is clear', near(box(pg, '#pkSeal'), [X - 88, -25, 176, 176], 1) and ev(pg, "getComputedStyle($('pkCount')).color") == 'rgba(0, 0, 0, 0)', box(pg, '#pkSeal'))
    PIX = "(() => { const c = $('pkSeal'), q = c.width / 176, d = c.getContext('2d').getImageData(58 * q, 58 * q, 60 * q, 60 * q).data; let g = 0; for (let i = 0; i < d.length; i += 4) g += d[i + 1] > 120; return [g, Array.from(d.slice(0, 8)).join()]; })()"; a = ev(pg, PIX); n = ev(pg, '__work.length')
    ev(pg, "(__obj = 0, __putI = CanvasRenderingContext2D.prototype.putImageData, CanvasRenderingContext2D.prototype.putImageData = function (...x) { __obj += this.canvas.id !== 'pkSeal'; return __putI.apply(this, x); }, true)")
    pg.fill('#pkIn', 'isDraftOpen'); ev(pg, FRAMES); time.sleep(.3); b = ev(pg, PIX); check('a new number is pressed in, the strip and the ink are not touched', a[0] > 40 and b[0] > 40 and a[0] != b[0] and a[1] == b[1] and ev(pg, '__work.length') == n and ev(pg, '__obj') == 0, (a, b))
    ev(pg, "setTheme(THEMES.findIndex(t => t[0] === 'маяк'))"); time.sleep(.3); check('back to the dark one: kept, not counted', ev(pg, '__work.length') == n and ev(pg, "$('peek').className") == 'rg', ev(pg, "$('peek').className"))
    pg.set_viewport_size({'width': 1440, 'height': 860}); waits(pg, f'__work.length === {n + 1} && !RG.job', 'the ink'); check('another height: only the ink is counted', ev(pg, '__work[__work.length - 1].parts') == ['ink'], ev(pg, '__work[__work.length - 1].parts'))
    ev(pg, "(RG.made.ink.clear(), RG.made.obj.clear(), RG.drawn = {}, RG.shown = {}, peekClose())"); ev(pg, "(ta.focus(), ta.setSelectionRange(0, 0), peekOpen('file'), 0)"); check('the pictures are not here yet: a flat ground, the window works', ev(pg, "$('peek').className + getComputedStyle(document.querySelector('.pk-body'), '::before').backgroundColor + document.querySelectorAll('#pkList .pr[data-i]').length").startswith('rg barergb(6, 10, 14)')); ev(pg, "peekClose()"); check('closed while they are counted: the worker is ended', ev(pg, REST) == [0, False, 0, 0, 0, 0], ev(pg, REST))
    pg.set_viewport_size({'width': 1440, 'height': 900}); ev(pg, FRAMES)
    # D499: closed, the code leaves the page; opened again it is built once, and a line with places is painted once for a show
    ev(pg, "peekClose()"); EMPTY = "[$('pkPrev').childNodes.length, pk.made]"; check('closed: no code is left in the page', ev(pg, EMPTY) == [0, None], ev(pg, EMPTY))
    BUILT = """((q) => { const p = $('pkPrev'), real = paint, by = new Map(), mo = new MutationObserver(() => {}); mo.observe(p, { childList: true }); const a = ta.value.indexOf(q); ta.setSelectionRange(a, a + q.length); ta.blur();   // selected, the focus not in the code: the window, with that query
      paint = function (l, ...a) { by.set(l, (by.get(l) || 0) + 1); return real.call(this, l, ...a); }; try { peekOpen('file'); } finally { paint = real; }
      const built = mo.takeRecords().filter(r => [...r.addedNodes].some(n => n.className !== 'ov')).length; mo.disconnect(); const same = l => pk.lines.filter(x => x === l).length, hit = [...new Set(pk.hits.map(h => pk.lines[h.line - pk.from]))];
      return { q: pk.q, built, kids: p.querySelectorAll('.q').length === pk.lines.length, lit: p.querySelectorAll('.q:has(mark)').length === pk.hits.length, found: hit.length, wrong: hit.filter(l => by.get(l) !== same(l)).map(l => [l, by.get(l), same(l)]).slice(0, 3) }; })"""
    for q in ('draft', 'e'):
        got = ev(pg, f"{BUILT}('{q}')"); check(f'opened again with {q}: the code is built once', got['q'] == q and got['built'] == 1 and got['kids'], got); check(f'{q}: a line with places is painted once', got['found'] > 5 and got['lit'] and not got['wrong'], got); ev(pg, "peekClose()")
    find(pg, 'draft'); ev(pg, "(() => { const p = ta.value.indexOf('draft'); ta.focus(); ta.setSelectionRange(p, p + 5); peekOpen('file'); })()"); check('the window, then over the code: no code is left in the window', ev(pg, "pk.view") == 'over' and ev(pg, EMPTY) == [0, None], ev(pg, EMPTY)); key(pg, 'Escape')
    # a long file: the ends are not faded, the list is a window round the chosen one
    open_file(pg, 'long.ts'); find(pg, 'needle'); check('202 places of 101 lines', count(pg) == ['202', '1-е'] and ev(pg, 'pk.hits.length') == 101, count(pg)); check('the first line of the file is seen', ev(pg, SEEN) == 1 and ev(pg, "$('pkPrev').querySelector('.hit').dataset.n") == '1', ev(pg, SEEN))
    key(pg, 'ArrowUp', .1); ev(pg, FRAMES); check('up from the first: the last place, its line is seen', count(pg)[1] == '202-е' and ev(pg, "$('pkPrev').querySelector('.hit').dataset.n") == '5000' and ev(pg, SEEN) == 1, (count(pg), ev(pg, SEEN)))
    key(pg, 'ArrowDown'); [key(pg, 'ArrowDown', .02) for _ in range(12)]; ev(pg, FRAMES); check('in the middle of the file both edges are faded, the line is in the middle', ev(pg, "$('pkPrev').className") == '' and near([ev(pg, "$('pkPrev').querySelector('.hit').offsetTop - $('pkPrev').scrollTop")], [ev(pg, '(RG.g.cn >> 1) * 25')], 1), ev(pg, "$('pkPrev').className"))
    i = ev(pg, "+document.querySelector('#pkList .pr:nth-child(3)').dataset.i"); b = pg.locator(f'#pkList .pr[data-i="{i}"]').bounding_box(); x, y = b['x'] + 60, b['y'] + 15; want = ev(pg, f"(([h, k]) => [pk.hits[h].line, pk.hits[h].m[k][0]])(RG.list[{i}])")
    pg.mouse.move(x, y); pg.mouse.down(click_count=1); pg.mouse.up(click_count=1); ev(pg, FRAMES); moved = ev(pg, f"document.elementFromPoint({x}, {y}).closest('.pr').dataset.i"); check('a click chooses the row, the list moves under the mouse', ev(pg, 'rgCur()') == i and moved != str(i), (i, moved))
    pg.mouse.down(click_count=2); pg.mouse.up(click_count=2); time.sleep(.3); check('the second click goes to the place that was pressed', at(pg) == [want[0], 'needle', True, 'ta'] and ev(pg, "caret()[1]") in (want[1], want[1] + 6), (at(pg), want))
    find(pg, 'needle'); key(pg, 'ArrowDown'); pg.mouse.move(x, y); pg.mouse.wheel(0, 60); check('the wheel over the list: the next place', waits(pg, 'rgCur() === 2', 'the wheel'), ev(pg, 'rgCur()'))
    pr = pg.locator('#pkPrev').bounding_box(); pg.mouse.move(pr['x'] + 80, pr['y'] + 200); pg.mouse.wheel(0, 1300); check('the wheel over the code scrolls it', waits(pg, "$('pkPrev').scrollTop > 1200", 'the scroll') and ev(pg, 'rgCur()') == 2); ev(pg, FRAMES)
    check('ovals are made for the lines that came into view, the thread to the line that left is gone', ev(pg, "RG.to > 52 && $('pkPrev').querySelector('.ov path').getAttribute('d').length > 100") and ev(pg, INK + "('pkWay')") == 0)
    pg.mouse.click(pr['x'] - 330, pr['y'] - 122); check('a press on the ink past the box stays in the window', ev(pg, "!$('peek').hidden && document.activeElement !== ta")); pg.focus('#pkIn'); key(pg, 'ArrowDown'); key(pg, 'Enter', .3); check('Enter goes to the chosen place of its line', at(pg)[1:] == ['needle', True, 'ta'] and ev(pg, "caret()[0]") == 49, at(pg))
    open_file(pg, 'min.js'); find(pg, 'x'); check('a pressed file: 200 places of a line, the next line is found', ev(pg, 'pk.hits.map(h => h.m.length)') == [200, 1] and count(pg)[0] == '201'); key(pg, 'Escape')
    open_file(pg, 'wide.ts'); find(pg, 'needle'); check('a place past the right edge is brought into sight', ev(pg, "(() => { const m = $('pkPrev').querySelector('mark.me').getBoundingClientRect(), p = $('pkPrev').getBoundingClientRect(); return m.left > p.left && m.right < p.right; })()"))
    key(pg, 'ArrowDown'); key(pg, 'ArrowDown'); check('two places side by side are two', ev(pg, "[...$('pkPrev').querySelectorAll('.hit mark')].map(m => m.dataset.k + (m.className || '-')).join()") == '0-,1me'); pg.fill('#pkIn', 'длин'); check('a name of any script is whole', ev(pg, "document.querySelector('#pkList .x').textContent").startswith('имяДлинное'), ev(pg, "document.querySelector('#pkList .x').textContent"))
    # the ways between the looks: the window, over the code, across the project, back, Esc
    ev(pg, "(() => { const p = ta.value.indexOf('needle'); ta.focus(); ta.setSelectionRange(p, p + 6); peekOpen('file'); })()"); ev(pg, FRAMES); check('the window, then over the code: nothing of the ring runs', ev(pg, "[$('peek').hidden, pk.view, $('peek').className]") == [True, 'over', ''] and ev(pg, REST) == [0, False, 0, 0, 0, 0], ev(pg, REST))
    check('over the code the count is of lines', ev(pg, "$('pkCount').textContent") == '1 из 2', ev(pg, "$('pkCount').textContent")); key(pg, 'Tab', .6); check('Tab: the project, the same window', ev(pg, "[$('peek').hidden, $('peek').className, $('pkScope').firstChild.data]") == [False, 'rg', 'в проекте'] and ev(pg, NODES) and ev(pg, 'RG.t') != 0, ev(pg, "[$('peek').className, $('pkScope').textContent]"))
    key(pg, 'Tab', .3)
    check('Tab again: the ring', ev(pg, "[$('peek').hidden, $('peek').className, $('pkScope').firstChild.data]") == [False, 'rg', 'в файле'] and ev(pg, NODES) and ev(pg, 'RG.t') != 0, ev(pg, "$('peek').className")); key(pg, 'Escape'); check('Esc: closed, all four nodes in their places', ev(pg, "$('peek').hidden && !pkOn()") and ev(pg, NODES) and ev(pg, REST) == [0, False, 0, 0, 0, 0])
    pg.set_viewport_size({'width': 800, 'height': 900}); open_file(pg, 'useDraft.ts'); find(pg, 'draft'); check('a narrow screen: the list alone, inside the page', ev(pg, "getComputedStyle($('pkPrev')).display") == 'none' and ev(pg, "document.querySelectorAll('#pkList .pr').length") > 5 and box(pg, '#pkIn')[2] > 100, box(pg, '#pkIn')); key(pg, 'Escape')
    check('no errors on the page', not pg.errs, pg.errs); pg.context.close()
    project_search(br, BIN)
    pg = page(br, srv.url, "Object.defineProperty(document.fonts, 'ready', { value: Promise.resolve(document.fonts) }); window.__early = 0; new MutationObserver(l => { if (l.some(m => [...m.addedNodes].some(n => n.nodeName === 'SCRIPT'))) { __early++; dispatchEvent(new Event('resize')); } }).observe(document, { childList: true, subtree: true });"); ready(pg)
    check('a resize and the fonts between the scripts while the page loads: no error of the search', ev(pg, '__early') > 5 and not [e for e in pg.errs if re.search(r'\bRG\b|\brg[A-Z]|\bpk\b|peek', e)], (ev(pg, '__early'), pg.errs)); pg.context.close()
    pg = page(br, srv.url, TIMERS + STILL); ready(pg); open_file(pg, 'useDraft.ts'); find(pg, 'draft'); check('less motion: drawn, no timer', ev(pg, 'RG.t') == 0 and ev(pg, INK + "('pkFan')") > 500); pg.context.close()
    pg = page(br, srv.url, "Worker = class { constructor() { throw new Error('no'); } };"); ready(pg); open_file(pg, 'useDraft.ts'); find(pg, 'draft'); check('no worker: the flat ground stays, the search works', ev(pg, "$('peek').className") == 'rg bare' and count(pg)[0] == '32' and not pg.errs, (ev(pg, "$('peek').className"), pg.errs))
    stop(srv)
done('find_ring')
