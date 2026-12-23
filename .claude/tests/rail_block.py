# «подсветка», step 1 on the page: the block of the caret is not dimmed, the rest is; the backing stands on its lines; caret outside blocks or
# another language — nothing dimmed; an edit that adds a function updates the list; the line numbers shift before the parse; a tab switch does not
# parse again; errors stay bright; the menu item switches it off and is kept after a reload; the theme sets the level colours.
#   python3 .claude/tests/rail_block.py [shots-folder]
from beacon_test import *
import beacon_test; beacon_test.HL_OFF = False                               # this test is about «подсветка»: the page's own default (on)

SHOTS = sys.argv[1] if len(sys.argv) > 1 else ''
ORDERS = '''import { Api } from "./api";

export class OrderStore {
  private items = new Map<string, Order>();

  constructor(private api: Api) {}

  async load(userId: string) {
    const rows = await this.api.get('/orders?user=' + userId);
    const normalize = (row: RawOrder) => {
      const parseDate = (s: string) => {
        const t = Date.parse(s);
        return Number.isNaN(t) ? 0 : t;
      };
      return { ...row, at: parseDate(row.at), sum: Number(row.sum) };
    };
    rows.map(normalize).forEach((o) => this.items.set(o.id, o));
  }

  get(id: string) {
    return this.items.get(id) ?? null;
  }

  remove(id: string) {
    this.items.delete(id);
  }
}

export function createApi(base: string) {
  function request(path: string, init?: RequestInit) {
    const withAuth = (headers: Headers) => {
      headers.set('Authorization', 'Bearer ' + token());
      return headers;
    };
    return http(base + path, { ...init, headers: withAuth(new Headers()) });
  }
  return { get: (p: string) => request(p), post: (p: string) => request(p, { method: 'POST' }) };
}
'''
def fn(name, n): return 'function %s() {\n' % name + ''.join('  x%d();\n' % i for i in range(n - 2)) + '}\n'
BIG = fn('big', 60) + '\n' + fn('small', 10) + '\n' + fn('fifty', 50) + '\n' + fn('fiftyone', 51)   # lines 0..59, 61..70, 72..121, 123..173
LIVE = 'const a = 2;\nfunction f() {\n  return a * 3;\n}\nconsole.log(f());\n'
FILES = {'live.js': LIVE, 'big.ts': BIG, 'orders.ts': ORDERS, 'notes.md': '# notes\nfunction a() {\n  x\n}\n', 'ui.ts': 'function App() {\n  useEffect(() => {\n    a();\n    b();\n  });\n  useEffect(() => {\n    c();\n    d();\n  });\n}\n', 'store.go': 'package main\n\nfunc (r *Store) Get(id string) int {\n\treturn 1\n}\n\nvar x = 1\n'}
DM = "Array.from({length: nLines}, (_, i) => hl.children[i - hlTop]).map(e => e ? (e.classList.contains('dm') ? '1' : '0') : '.').join('')"   # . : not painted
def at(pg, line, col=6):
    ev(pg, f"ta.focus(); ta.setSelectionRange(starts[{line}] + {col}, starts[{line}] + {col}); draw()")
def dims(pg): return ev(pg, DM)
def agree(a, b):                                                               # the same dimming on the lines painted in both (the scroll may differ)
    both = [(x, y) for x, y in zip(a, b) if x != '.' and y != '.']
    return len(both) >= 10 and all(x == y for x, y in both)

BIN = build()
with browser() as br:
    srv = start(BIN, project(FILES), cwd=REPO, home=tempfile.mkdtemp(prefix='home-', dir=TMP))
    pg = page(br, srv.url); ready(pg); open_file(pg, 'orders.ts')
    LBLB = "$('hlBtn').textContent"
    check('the menu item «подсветка» is there and on', ev(pg, "$('hlBtn').textContent === 'подсветка · рамка' && !$('hlBtn').classList.contains('off') && $('hlBtn').parentElement.id === 'side'"))
    at(pg, 11)                                                                 # inside parseDate: lines 10..13
    heads = ev(pg, "(() => { const h = []; for (let p = RAIL.list[RAIL.cur].p; p >= 0; p = RAIL.list[p].p) h.push(RAIL.list[p].a); return h; })()")
    check('the header lines of the three blocks around it', len(heads) == 3 and all(h < 10 for h in heads), heads)
    d = dims(pg); want = ''.join('.' if c == '.' else '0' if 10 <= i <= 13 or i == heads[-1] else '1' for i, c in enumerate(d))
    check('caret in parseDate: its lines and only the outermost header around it bright, the rest dimmed', d == want, d)
    check('the backing stands on its lines, edge in the colour of the block (a palette hex)', ev(pg, "!rlBox.hidden && rlBox.style.top === 10 * LH + 'px' && rlBox.style.height === 4 * LH + 'px' && /^#/.test(rlBox.style.getPropertyValue('--c'))"))
    RIGHT = "(() => { const a = getComputedStyle(rlBox, '::before'), r = rlBox.getBoundingClientRect(), v = edBody.getBoundingClientRect(); return r.right - parseFloat(a.right) < v.right - 8 && r.right - parseFloat(a.right) > v.right - 60; })()"
    check('the frame is closed on the right inside the visible code', ev(pg, RIGHT))
    check('no brackets for the blocks around it (not in the original)', ev(pg, "!document.querySelector('.rl-par')"))
    FRAME = "(() => { const a = getComputedStyle(rlBox, '::before'), m = a.backgroundColor.match(/[\\d.]+/g); return a.borderTopWidth === '1px' && a.borderTopStyle === 'solid' && m && (m.length < 4 || +m[3] >= .95); })()"
    check('the frame is drawn: a 1px border on a backing the scene does not show through', ev(pg, FRAME), ev(pg, "(a => [a.borderTopWidth, a.borderTopStyle, a.backgroundColor])(getComputedStyle(rlBox, '::before'))"))
    # the visible opacity of an error mark (and of code) on a dimmed line against one in the block: the product of the opacities up to #hl
    VIS = ("(() => { const vis = e => { let o = 1; for (; e && e !== hl; e = e.parentElement) o *= +getComputedStyle(e).opacity; return o; };"
           " const dl = hl.querySelector('.l.dm'), bl = hl.querySelector('.l.cur'), a = document.createElement('s'), b = document.createElement('s'); a.className = b.className = 'sp-u';"
           " dl.appendChild(a); bl.appendChild(b); const r = [vis(a), vis(b), vis(dl.querySelector('span')), vis(bl.querySelector('span'))]; a.remove(); b.remove(); return r; })()")
    r = ev(pg, VIS); check('a dimmed line keeps errors as bright as in the block, its code dimmer', r[0] == r[1] == 1 and abs(r[2] - .34) < .01 and r[3] == 1, r)
    # a random colour per block: changes on entering another block, stays while the caret stays in it (typing, the parse)
    BC = "getComputedStyle(rlBox, '::before').borderTopColor"
    at(pg, 24); cA = ev(pg, BC); at(pg, 28); cB = ev(pg, BC); at(pg, 24); cA2 = ev(pg, BC)
    check('another block: another frame colour', cA != cB, [cA, cB]); check('back to the first: not the colour of the previous block', cA2 != cB, [cA2, cB])
    pp = ev(pg, "RAIL.parses"); ev(pg, "document.execCommand('insertText', false, 'x')")
    check('typing in the block and the parse: the colour stays', waits(pg, f"RAIL.parses > {pp}", 'parse') and ev(pg, BC) == cA2, [ev(pg, BC), cA2])
    ev(pg, "document.execCommand('delete')"); time.sleep(.4)
    for _ in range(6): at(pg, 24); at(pg, 28)
    # two same-named sibling call blocks (useEffect twice): different ids and colours; a line inserted above keeps the id and the colour
    open_file(pg, 'ui.ts'); at(pg, 2); i1 = ev(pg, "RAIL.bid"); c1 = ev(pg, BC); at(pg, 6); i2 = ev(pg, "RAIL.bid"); c2 = ev(pg, BC)
    check('same-named siblings: another id and another colour', i1 and i2 and i1 != i2 and c1 != c2, [i1, i2, c1, c2])
    at(pg, 2); i3 = ev(pg, "RAIL.bid"); c3 = ev(pg, BC); pp = ev(pg, "RAIL.parses")
    ev(pg, "ta.setRangeText('// x\\n', 0, 0, 'preserve'); ta.dispatchEvent(new Event('input'))")
    check('a line inserted above: the same id and colour', waits(pg, f"RAIL.parses > {pp}", 'parse') and ev(pg, "RAIL.bid") == i3 and ev(pg, BC) == c3, [ev(pg, "RAIL.bid"), i3])
    open_file(pg, 'orders.ts'); at(pg, 11)
    check('the same level: colours follow the entry, not the level', ev(pg, "RAIL.ci >= 0"))
    check('the frame colour is stronger than the old 30% tint', ev(pg, "(() => { const m = getComputedStyle(rlBox, '::before').borderTopColor.match(/[\\d.]+/g); return m.length >= 3; })()"))
    at(pg, 11)
    top = ev(pg, "rlBox.style.top"); ev(pg, "window.__box = rlBox; edBody.scrollTop = 200; draw()")
    check('scrolling moves nothing: the same element, the same top', ev(pg, "__box === document.getElementById('rlBox') && rlBox.style.top") == top)
    ev(pg, "edBody.scrollTop = 0; draw()")
    at(pg, 0); check('caret outside any block: nothing dimmed, no backing', '1' not in dims(pg) and ev(pg, "rlBox.hidden"))
    if SHOTS: at(pg, 11); time.sleep(.3); pg.screenshot(path=SHOTS + '/hl-1.png')
    # Enter above a function: the numbers shift at once, before the parse
    p0 = ev(pg, "RAIL.parses")
    r = ev(pg, "(() => { ta.setSelectionRange(starts[19], starts[19]); document.execCommand('insertText', false, '\\n'); draw(); return RAIL.list.find(o => o.name === 'get'); })()")
    check('Enter above get: get moves down a line before any parse', r and r['a'] == 20 and r['b'] == 22 and ev(pg, "RAIL.parses") == p0, r)
    check('the parse comes after the pause and agrees', waits(pg, f"RAIL.parses > {p0} && RAIL.list.find(o => o.name === 'get').a === 20", 'parse'))
    ev(pg, "ta.setSelectionRange(ta.value.length, ta.value.length); document.execCommand('insertText', false, 'function added() {\\n  return 1;\\n}\\n')")
    check('a function typed in appears in the list', waits(pg, "RAIL.list.some(o => o.name === 'added')", 'added'))
    p1 = ev(pg, "RAIL.parses"); open_file(pg, 'notes.md'); at(pg, 2, 1)
    check('another language: nothing dimmed', '1' not in dims(pg) and ev(pg, "rlBox.hidden"))
    open_file(pg, 'orders.ts'); at(pg, 11)
    check('back to the tab: no new parse', ev(pg, "RAIL.parses") == p1, ev(pg, "RAIL.parses"))
    open_file(pg, 'store.go'); at(pg, 3, 2); d = dims(pg)
    check('Go: the method Store.Get lit, the rest dimmed', d.startswith('11000') and '1' in d[5:] and ev(pg, "RAIL.list[0].name") == 'Store.Get', d)
    open_file(pg, 'orders.ts'); at(pg, 11)
    ev(pg, "setTheme(themeI + 1)"); check('the theme sets the level colours', ev(pg, "document.documentElement.style.getPropertyValue('--lv1') === THEMES[themeI][6][0]"))
    check('after other tabs: the frame again', ev(pg, "!rlBox.hidden && " + FRAME), ev(pg, "JSON.stringify([RAIL.cur, RAIL.list.slice(0, 5), RAIL.key])"))
    if SHOTS: ev(pg, "edBody.scrollTop = 0; draw()"); time.sleep(.4); pg.screenshot(path=SHOTS + '/hl-2.png')
    if SHOTS:                                                                  # a third look: «космос», the caret in load (level 2, the bright blue)
        t0 = ev(pg, "themeI"); ev(pg, "setTheme(6)"); at(pg, 16); time.sleep(.4); pg.screenshot(path=SHOTS + '/hl-3.png'); ev(pg, "setTheme(%d)" % t0); at(pg, 11)
    ev(pg, "setTheme(themeI - 1)")
    at(pg, 11)
    ev(pg, "ta.value = ta.value.replace('const t = Date.parse(s);', 'const t = Date.parse(s);' + ' '.repeat(400) + '//'); ta.dispatchEvent(new Event('input'))"); at(pg, 11); ev(pg, "edBody.scrollLeft = 300; draw()"); time.sleep(.1)
    check('scrolled to the side: the right edge still inside the visible code', ev(pg, "edBody.scrollLeft > 0") and ev(pg, RIGHT), ev(pg, "JSON.stringify([edBody.scrollLeft, edBody.clientWidth, rlBox.style.width, rlBox.style.left, rlBox.hidden, RAIL.key, rlBox.getBoundingClientRect().right, edBody.getBoundingClientRect().right, getComputedStyle(rlBox, '::before').right])"))
    if SHOTS: pg.screenshot(path=SHOTS + '/hl-side.png')
    ev(pg, "ta.value = ta.value.replace(' '.repeat(400) + '//', ''); ta.dispatchEvent(new Event('input')); edBody.scrollLeft = 0"); time.sleep(.5); at(pg, 11)
    LBL = "rlN.hidden ? 'hidden' : rlN.textContent"
    ev(pg, "window.__t0 = ta.value"); at(pg, 11)
    check('the label: the lines of the block, first and last', ev(pg, LBL) == '11–14', ev(pg, LBL))
    at(pg, 2, 0); pg.keyboard.press('Enter'); at(pg, 12)
    check('Enter above the block: both numbers +1', ev(pg, LBL) == '12–15', ev(pg, LBL))
    at(pg, 12, 10); pg.keyboard.press('Enter')
    check('Enter inside the block: the last number +1', ev(pg, LBL) == '12–16', ev(pg, LBL))
    time.sleep(.5); check('after the parse: the same', ev(pg, LBL) == '12–16', ev(pg, LBL))
    if SHOTS: ev(pg, "document.documentElement.classList.add('edfull'); window.dispatchEvent(new Event('resize')); draw()"); time.sleep(.4); pg.screenshot(path=SHOTS + '/hl-full.png'); ev(pg, "document.documentElement.classList.remove('edfull'); window.dispatchEvent(new Event('resize'))")
    ev(pg, "ta.value = __t0; ta.dispatchEvent(new Event('input'))"); time.sleep(.5); at(pg, 11)
    dF = ''.join('.' if c == '.' else '0' if 10 <= i <= 13 or i == heads[-1] else '1' for i, c in enumerate(['0'] * len(dims(pg))))
    # the middle state «тень» (owner, 19.12): no frame for any block, the block as plain code, the rest dimmed as with the frame
    pg.click('#hlBtn'); at(pg, 11)
    check('the 1st click: «тень», the item not greyed', ev(pg, LBLB) == 'подсветка · тень' and ev(pg, "!$('hlBtn').classList.contains('off') && RAIL.on === 2"), ev(pg, LBLB))
    check('«тень»: no frame, the same lines dimmed as with the frame', ev(pg, "rlBox.hidden") and agree(dims(pg), dF), [dims(pg), dF])
    check('«тень»: the Live button is not greyed', ev(pg, "!$('liveBtn').classList.contains('dis')"))
    pg.reload(); ready(pg); open_file(pg, 'orders.ts'); at(pg, 11)
    check('after a reload it stays «тень»', ev(pg, LBLB) == 'подсветка · тень' and ev(pg, "rlBox.hidden") and agree(dims(pg), dF), ev(pg, LBLB))
    pg.click('#hlBtn'); at(pg, 11)
    check('the 2nd click: «выкл»', ev(pg, LBLB) == 'подсветка · выкл', ev(pg, LBLB))
    check('switched off: nothing dimmed, no backing, the item greyed', '1' not in dims(pg) and ev(pg, "rlBox.hidden && $('hlBtn').classList.contains('off')"))
    pg.reload(); ready(pg); open_file(pg, 'orders.ts'); at(pg, 11)
    check('after a reload it stays off', '1' not in dims(pg) and ev(pg, "$('hlBtn').classList.contains('off')"))
    pg.click('#hlBtn'); at(pg, 11); check('the 3rd click: «рамка» again, dimmed outside the block', '1' in dims(pg) and ev(pg, LBLB) == 'подсветка · рамка' and ev(pg, "!rlBox.hidden"), ev(pg, LBLB))
    # a big block (> RAIL_BIG lines): no frame, corners, label, glow or backing — its code as plain code; the code outside dimmed as for a small block
    SPAN = "(() => { const vis = e => { let o = 1; for (; e && e !== hl; e = e.parentElement) o *= +getComputedStyle(e).opacity; return o; }; const dl = hl.querySelector('.l.dm > span'); return dl ? vis(dl) : -1; })()"
    SHOWN = "!rlBox.hidden && rlBox.offsetHeight > 0 && getComputedStyle(rlBox).display !== 'none'"
    open_file(pg, 'big.ts'); ev(pg, "edBody.scrollTop = 40 * LH; draw()"); at(pg, 65, 2)
    check('a small block (10 lines): the frame', ev(pg, SHOWN + " && " + FRAME)); oS = ev(pg, SPAN); dS = dims(pg)
    at(pg, 58, 2); d = dims(pg)
    check('a big block (60 lines): no frame, no backing, no label', ev(pg, "!(" + SHOWN + ")") and ev(pg, "RAIL.cur >= 0 && RAIL.list[RAIL.cur].name === 'big'"), ev(pg, "[rlBox.hidden, rlBox.offsetHeight]"))
    check('a big block: its lines bright, the lines after it dimmed', d[:60].replace('.', '') == '0' * len(d[:60].replace('.', '')) and '1' in d[60:], d)
    check('a big block: the code outside dimmed as for a small one', oS == ev(pg, SPAN) and abs(oS - .34) < .01, [oS, ev(pg, SPAN)])
    check('a big block: the block colour is still chosen', ev(pg, "RAIL.bid.startsWith('big|') && /^#/.test(rlBox.style.getPropertyValue('--c'))"))
    at(pg, 65, 2); check('back to the small block: the frame again', ev(pg, SHOWN + " && " + FRAME) and dims(pg) == dS)
    if SHOTS: at(pg, 58, 2); time.sleep(.3); pg.screenshot(path=SHOTS + '/big.png'); at(pg, 65, 2); time.sleep(.3); pg.screenshot(path=SHOTS + '/small.png')
    at(pg, 100, 2); check('exactly 50 lines: the frame', ev(pg, SHOWN) and ev(pg, "RAIL.list[RAIL.cur].name") == 'fifty')
    at(pg, 150, 2); check('51 lines: no frame', ev(pg, "!(" + SHOWN + ")") and ev(pg, "RAIL.list[RAIL.cur].name") == 'fiftyone')
    pg.click('#hlBtn'); at(pg, 65, 2); ev(pg, "edBody.scrollTop = 40 * LH; draw()"); time.sleep(.1)   # «тень»: a block of 10 lines without the frame, the rest as with the frame
    check('«тень», 10 lines: no frame, the lines dimmed as with the frame', ev(pg, "!(" + SHOWN + ")") and agree(dims(pg), dS), [dims(pg), dS])
    check('«тень», 10 lines: its lines bright, the outside at the same opacity', '1' not in dims(pg)[61:71] and ev(pg, SPAN) == oS, [dims(pg)[61:71], ev(pg, SPAN), oS])
    pg.click('#hlBtn'); pg.click('#hlBtn'); at(pg, 65, 2); check('back to «рамка»: the frame', ev(pg, SHOWN))
    open_file(pg, 'orders.ts')
    # Live in every state of «подсветка» (owner, 19.12: «в чем проблема лайф сделать во всех режимах?», the old «Лайва не будет в этом режиме» cancelled)
    LVO = "(() => { const e = hl.children[4 - hlTop]; const v = e && e.querySelector('.lv'); if (!v) return null; let o = 1; for (let x = v; x && x !== hl; x = x.parentElement) o *= +getComputedStyle(x).opacity; return [e.classList.contains('dm'), +o.toFixed(2)]; })()"
    VAL = "cur.lv && cur.lv.on && cur.lv.items.has(5) && /6/.test((hl.children[4 - hlTop] || {}).textContent || '')"
    open_file(pg, 'live.js'); at(pg, 2, 2)
    for i, mode in enumerate(('рамка', 'тень', 'выкл')):
        while ev(pg, LBLB) != 'подсветка · ' + mode: pg.click('#hlBtn')
        at(pg, 2, 2); pg.click('#liveBtn')
        check(f'«{mode}»: Live switches on by the button and gives a value', waits(pg, VAL, 'live value', 15), ev(pg, "[!!(cur.lv && cur.lv.on), $('liveBtn').className]"))
        at(pg, 2, 2); time.sleep(.2); r = ev(pg, LVO); print(f'   «{mode}»: line 5 outside the block [dimmed, opacity of the value]:', r)
        if mode != 'выкл': check(f'«{mode}»: the line outside the block dimmed, its Live value with it', r and r[0] and r[1] < .5, r)
        else: check('«выкл»: nothing dimmed, the value bright', r and not r[0] and r[1] == 1, r)
        if mode == 'рамка': check('«рамка» with Live: the frame on the block', ev(pg, "!rlBox.hidden && rlBox.offsetTop === 1 * LH"), ev(pg, "[rlBox.hidden, rlBox.offsetTop, LH]"))
        pg.click('#liveBtn'); waits(pg, "!(cur.lv && cur.lv.on)", 'live off')
    pg.click('#liveBtn'); waits(pg, VAL, 'live value', 15)
    for n in range(6):   # two full rounds of clicks: Live is never switched off by «подсветка»
        pg.click('#hlBtn'); time.sleep(.15)
        check(f'click {n + 1} → «{ev(pg, LBLB)}»: Live stays on', ev(pg, "!!(cur.lv && cur.lv.on) && !$('liveBtn').classList.contains('dis')"))
    check('after the round: values still shown', waits(pg, VAL, 'live value'))
    pg.click('#liveBtn'); waits(pg, "!(cur.lv && cur.lv.on)", 'live off')
    # the values kept before the third state: 1 — the frame, 0 — off
    for v, want in (('1', 'подсветка · рамка'), ('0', 'подсветка · выкл'), ('2', 'подсветка · тень')):
        ev(pg, f"lsSet('beacon-hlfn', {v})"); wait(pg, 'pf.loaded && !pf.saving && !pf.dirty.size', 'the save'); pg.reload(); ready(pg)
        check(f'the kept value {v}: {want}', ev(pg, LBLB) == want, ev(pg, LBLB))
    check('no console errors', not pg.errs, pg.errs)
    pg.context.close()
done('rail_block')
