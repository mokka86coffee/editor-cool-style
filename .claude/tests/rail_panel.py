# «минимап», step 2 of the function rail: the panel with the tree of the file's blocks. The menu item shows and hides it and is kept after a reload;
# Cmd+B (Ctrl+B on Windows) does the same and types nothing; the red button hides only the panel (the dimming stays); the rows are the blocks with
# their line numbers, nested ones further in; the block of the caret is marked and kept in view; a click goes to the function and back to the code;
# a function typed in appears; in the two smaller views it hangs left of the code, the rows centred on the code window, growing up and down alike, scrolled
# only when taller than that window, over the menu, the mouse taken by the names and numbers only; in the full-window view on the left with the code moved
# right (the caret stays on its column), at the same place as before the move; no panel for a .md file; it works with «подсветка» off.
#   python3 .claude/tests/rail_panel.py [shots-folder]
from beacon_test import *
import beacon_test; beacon_test.HL_OFF = False                               # the red button must leave the dimming on: «подсветка» on (the page's default)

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
LONG = ORDERS + ''.join(f'\nexport function step{i}(x: number) {{\n  return x + {i};\n}}\n' for i in range(60))
FEW = ''.join(f'function f{i}(x) {{\n  return x + {i};\n}}\n' for i in range(5))
def fns(n): return ''.join(f'function n{i}(x) {{\n  return x + {i};\n}}\n' for i in range(n))
MANY = ''.join(f'function g{i}(x) {{\n  return x + {i};\n}}\n' for i in range(120))
FILES = {'orders.ts': LONG, 'few.ts': FEW, 'many.ts': MANY, **{f'n{n}.ts': fns(n) for n in (3, 8, 20, 40)}, 'arrows.ts': ''.join(f'const a{i} = (x) => {{ return x + {i}; }};\n' for i in range(3)), 'long.ts': ''.join(f'function theVeryLongNameOfAFunctionThatIsSurelyCutInThePanel{i}(x) {{\n  return x + {i};\n}}\n' for i in range(8)), 'notes.md': '# notes\nfunction a() {\n  x\n}\n'}
ROWS = "Array.from(document.querySelectorAll('#railRows .rp-it')).map(e => [e.querySelector('.nm').textContent, +e.querySelector('.ln').textContent, +e.dataset.d])"
LIST = "RAIL.list.map(o => [o.name, o.a + 1, o.d])"
SHOWN = "(e => !e.hidden && e.getBoundingClientRect().height > 0)($('rail'))"
CURROW = "(document.querySelector('#railRows .rp-it.cur .nm') || {}).textContent || ''"
INVIEW = "(() => { const r = document.querySelector('#railRows .rp-it.cur'), l = $('railList'); if (!r) return false; const a = r.getBoundingClientRect(), b = l.getBoundingClientRect(); return a.top >= b.top - 1 && a.bottom <= b.bottom + 1; })()"
RECT = "(e => { const r = e.getBoundingClientRect(); return [r.left, r.top, r.right, r.bottom]; })"
BOX = "(() => { const r = e => (q => [q.left, q.top, q.right, q.bottom])(e.getBoundingClientRect()), l = $('railList'); return { rail: r($('rail')), list: r(l), code: r(edBody), sh: l.scrollHeight, ch: l.clientHeight }; })()"
def tree(pg, n, v=None):                                                     # the file of n functions, laid out
    if v is not None: ev(pg, f"setEdH({v})")
    open_file(pg, f'n{n}.ts'); wait(pg, f"{SHOWN} && RP.rows.length === {n}", f'{n} rows'); pg.evaluate("async () => { for (let i = 0; i < 4; i++) await new Promise(requestAnimationFrame); }"); return ev(pg, BOX)
def mid(b): return (b[1] + b[3]) / 2
def left_of_code(pg, b, w): return b['rail'][0] >= 0 and b['rail'][2] <= ev(pg, "innerWidth") * .19 - 22 and abs(b['rail'][2] - b['rail'][0] - w) <= 1 and abs(b['rail'][1] - round(b['rail'][1])) < .01
def at(pg, line, col=6): ev(pg, f"ta.focus(); ta.setSelectionRange(starts[{line}] + {col}, starts[{line}] + {col}); draw()")

BIN = build()
with browser() as br:
    srv = start(BIN, project(FILES), cwd=REPO, home=tempfile.mkdtemp(prefix='home-', dir=TMP))
    pg = page(br, srv.url); ready(pg); ev(pg, "setEdH(0)"); open_file(pg, 'orders.ts')
    check('there is no menu item «минимап»; the panel is on', ev(pg, "!$('rpBtn') && ![...document.querySelectorAll('#side button')].some(b => b.textContent === 'минимап') && !$('rail').hidden"))
    check('the panel is shown', waits(pg, SHOWN, 'panel'))
    check('the rows are the blocks with their line numbers', waits(pg, f"JSON.stringify({ROWS}) === JSON.stringify({LIST})", 'rows'), ev(pg, ROWS)[:6])
    check('a node: the line number under the name, from the same left edge', ev(pg, "(r => { const a = r.querySelector('.nm').getBoundingClientRect(), b = r.querySelector('.ln').getBoundingClientRect(); return b.top >= a.bottom - 2 && Math.abs(a.left - b.left) < 1; })(document.querySelectorAll('#railRows .rp-it')[2])"))
    check('the names not on one ruler: rows of one level have different shifts', len(set(ev(pg, "Array.from(document.querySelectorAll('#railRows .rp-it[data-d=\"0\"]')).map(e => e.style.getPropertyValue('--j'))"))) > 1)
    check('no plate: no bar, caption or lights; no ground, frame, shadow or corners', ev(pg, "!$('railCap') && !document.querySelector('#rail .rp-bar, #rail .dots') && (c => c.backgroundImage === 'none' && c.backgroundColor === 'rgba(0, 0, 0, 0)' && c.borderTopWidth === '0px' && c.boxShadow === 'none')(getComputedStyle($('rail'))) && getComputedStyle($('rail'), '::after').content === 'none'"))
    check('nesting is seen: a deeper row starts further in', ev(pg, "(() => { const p = d => parseFloat(getComputedStyle(document.querySelector('#railRows .rp-it[data-d=\"' + d + '\"]')).paddingLeft); return p(0) < p(1) && p(1) < p(2) && p(2) < p(3); })()"))
    check('the branches: one svg in the list, one path per nested row', ev(pg, "$('railWire').parentElement === $('railList') && $('railWire').querySelectorAll('path.br').length === RAIL.list.filter(o => o.p >= 0).length"))
    at(pg, 11)                                                                   # inside parseDate
    check('caret in parseDate: its row is the current one', waits(pg, f"{CURROW} === 'parseDate'", 'cur row'), ev(pg, CURROW))
    check('the path up to it is lit', ev(pg, "Array.from(document.querySelectorAll('#railRows .rp-it.anc .nm')).map(e => e.textContent).join(',')") == 'OrderStore,load,normalize'
          and ev(pg, "$('railWire').querySelectorAll('path.hot').length") == 3)
    # the normal view: left of the code, over the menu; a long tree is as tall as the code window
    pg.evaluate("async () => { for (let i = 0; i < 4; i++) await new Promise(requestAnimationFrame); }"); b = ev(pg, BOX); check('normal view: the panel left of the code, as tall as the code window at most', left_of_code(pg, b, 240) and abs(b['rail'][1] - b['code'][1]) <= 2 and abs(b['rail'][3] - b['code'][3]) <= 2, b)
    wsvg = ev(pg, "window.__svg = $('railWire'); 1")
    if SHOTS: time.sleep(.3); pg.screenshot(path=SHOTS + '/mm-1.png')
    # a long file: the caret in the last function, its row in view
    ln = ev(pg, "RAIL.list[RAIL.list.length - 1].a") + 1; at(pg, ln, 2)
    check('the last function: current and in the visible part of the panel', waits(pg, f"{CURROW} === 'step59' && {INVIEW}", 'in view'), [ev(pg, CURROW), ev(pg, INVIEW)])
    check('a change of the current row keeps the same svg', ev(pg, "__svg === $('railWire')"))
    # the tree is built again only when its content changes: not after typing in a body with a pause, not after Enter in a body
    b0 = ev(pg, "RP.builds"); p0 = ev(pg, "RAIL.parses"); at(pg, 12, 8)
    ev(pg, "document.execCommand('insertText', false, 'ab')")
    wait(pg, f"RAIL.parses > {p0}", 'parse after letters'); ev(pg, "draw()")
    check('letters in a body and the pause: the tree not built again', ev(pg, "RP.builds") == b0, ev(pg, "RP.builds"))
    ln20 = ev(pg, "+document.querySelectorAll('#railRows .rp-it')[5].querySelector('.ln').textContent"); p1 = ev(pg, "RAIL.parses")
    ev(pg, "document.execCommand('insertText', false, '\\n')"); ev(pg, "draw()")
    wait(pg, f"RAIL.parses > {p1}", 'parse after Enter'); ev(pg, "draw()")
    check('Enter in a body: not built again, the numbers below moved', ev(pg, "RP.builds") == b0 and ev(pg, "+document.querySelectorAll('#railRows .rp-it')[5].querySelector('.ln').textContent") == ln20 + 1
          and ev(pg, f"JSON.stringify({ROWS}) === JSON.stringify({LIST})"), [ev(pg, "RP.builds"), b0, ln20])
    # the names alternate in colour: neighbours differ, a few hues, steady after typing; the dots half the size, the names 0.935 of the old size
    NMC = "Array.from(document.querySelectorAll('#railRows .rp-it .nm')).map(e => getComputedStyle(e).color)"
    nc0 = ev(pg, NMC)
    cur = ev(pg, "document.querySelector('#railRows .rp-it.cur .nm')?.textContent")
    nm1 = ev(pg, "Array.from(document.querySelectorAll('#railRows .rp-it[data-d=\"1\"]:not(.cur):not(.anc) .nm')).map(e => getComputedStyle(e).color)")
    check('names: all of one level (not current, not ancestors) one colour', len(nm1) >= 2 and len(set(nm1)) == 1, nm1[:3])
    DC = "Array.from(document.querySelectorAll('#railRows .rp-it')).map(e => getComputedStyle(e, '::before').borderTopColor)"
    BC = "Array.from(document.querySelectorAll('#railWire path.br')).map(e => getComputedStyle(e).stroke)"
    nc0 = ev(pg, DC); bc0 = ev(pg, BC)
    check('dots: neighbours differ in stroke, a few hues', len(nc0) >= 6 and sum(nc0[i] != nc0[i+1] for i in range(len(nc0)-1)) >= len(nc0) - 3 and len(set(nc0)) >= 3, nc0[:4])
    check('a branch has the colour of its dot', all(bc0[j] == ev(pg, f"getComputedStyle(document.querySelector('#railRows .rp-it[data-i=\"' + document.querySelectorAll('#railWire path.br')[{j}].dataset.i + '\"]'), '::before').borderTopColor") for j in range(min(4, len(bc0)))), bc0[:2])
    DOT = "(() => { const c = getComputedStyle(document.querySelector('#railRows .rp-it:not(.cur)'), '::before'); return [parseFloat(c.width), parseFloat(getComputedStyle(document.querySelector('#railRows .rp-it[data-d=\"1\"] .nm')).fontSize)]; })()"
    dw, fz = ev(pg, DOT)
    check('the dots half the size (was 8px), the names 0.935 of the old size (was 11.5 - 0.5 per level)', abs(dw - 4) < .6 and abs(fz - 0.935 * 11) < .3, [dw, fz])
    p2 = ev(pg, "RAIL.parses"); at(pg, 12, 8); ev(pg, "document.execCommand('insertText', false, 'q')"); ev(pg, "draw()")
    wait(pg, f"RAIL.parses > {p2}", 'parse after q'); ev(pg, "draw()")
    check('after typing a letter the colours of dots and branches are the same', ev(pg, DC) == nc0 and ev(pg, BC) == bc0)
    check('no browser tooltips on the rows; the buttons keep theirs', ev(pg, "!document.querySelector('#railRows [title]') && !!$('hlBtn').title"))
    # a click on a row: the caret at the function, the focus in the code
    ev(pg, "document.querySelector('#railRows .rp-it .nm').closest('.rp-it').parentElement.scrollTop = 0; $('railList').scrollTop = 0")
    pg.click("#railRows .rp-it:nth-child(5) .nm")
    a5 = ev(pg, "RAIL.list[4].a")
    check('a click on a row: the caret on its line, the focus in the code', waits(pg, f"lineAt(ta.selectionStart) === {a5} && document.activeElement === ta", 'goto'), [ev(pg, "lineAt(ta.selectionStart)"), a5])
    # a function typed in appears
    ev(pg, "ta.setSelectionRange(ta.value.length, ta.value.length); document.execCommand('insertText', false, 'function added() {\\n  return 1;\\n}\\n')")
    check('a function typed in appears in the tree', waits(pg, "Array.from(document.querySelectorAll('#railRows .nm')).some(e => e.textContent === 'added')", 'added'))
    check('a new function: the tree built again', ev(pg, "RP.builds") > b0)
    # the panel is always on: no menu item, no red button, Cmd/Ctrl+B is the octopus and does not touch it
    at(pg, 11); v0 = text(pg)
    check('no red button on the panel', ev(pg, "!$('railX') && !document.querySelector('#rail .dots button')"))
    pg.keyboard.press('ControlOrMeta+b'); check('Cmd/Ctrl+B opens the octopus, the panel stays, nothing typed', waits(pg, "oc.on", 'oc') and ev(pg, SHOWN) and text(pg) == v0)
    pg.keyboard.press('ControlOrMeta+b'); check('Cmd/Ctrl+B again closes the octopus, the panel stays', waits(pg, "!oc.on", 'oc off') and ev(pg, SHOWN) and text(pg) == v0)
    pg.keyboard.press('Alt+e'); check('Alt+E hides the panel, nothing typed', waits(pg, "$('rail').hidden && RAIL.mm === 0", 'alt-e off') and text(pg) == v0)
    pg.reload(); ready(pg); open_file(pg, 'orders.ts'); at(pg, 11)
    check('the hidden state survives a reload', waits(pg, "$('rail').hidden && RAIL.mm === 0", 'stays off') and ev(pg, "lsGet('beacon-rail', 1)") == 0)
    ev(pg, "ta.blur(); document.body.focus()"); v1 = text(pg); pg.keyboard.press('Alt+e'); check('Alt+E without focus in the editor shows it again, nothing typed', waits(pg, SHOWN, 'alt-e on') and ev(pg, "RAIL.mm === 1") and text(pg) == v1)
    check('still no menu item and no red button', ev(pg, "!$('rpBtn') && !$('railX')"))
    pg.reload(); ready(pg); open_file(pg, 'orders.ts'); at(pg, 11)
    check('the shown state survives a reload', waits(pg, SHOWN, 'stays on') and ev(pg, "RAIL.mm === 1"))
    # the full-window view: on the left, the code moved right, the caret on its column
    LONGL = 30                                                                    # the longest line of the file, the caret at its end
    ev(pg, f"ta.focus(); ta.setSelectionRange(starts[{LONGL}] + 40, starts[{LONGL}] + 40); draw()")
    dot = "(() => { const i = hl.querySelector('.l.cur i'); return i ? i.getBoundingClientRect().left - hl.getBoundingClientRect().left : null; })()"
    ev(pg, "setEdH(EDH.length)")
    wait(pg, "!$('rail').hidden && document.documentElement.classList.contains('rail-on')", 'full on')
    d0 = ev(pg, dot); ev(pg, "RAIL.mm = 0; RAIL.doc = null; RAIL.ln = -1; draw()"); wait(pg, "!document.documentElement.classList.contains('rail-on') && hl.getBoundingClientRect().left < GUT + 40", 'full off'); d_off, x_off = ev(pg, dot), ev(pg, RECT + "(hl)")[0]
    ev(pg, "RAIL.mm = 1; RAIL.doc = null; RAIL.ln = -1; draw()"); wait(pg, "!$('rail').hidden && hl.getBoundingClientRect().left > $('rail').getBoundingClientRect().right", 'full on 2')
    pr, hr, tr = ev(pg, RECT + "($('rail'))"), ev(pg, RECT + "(hl)"), ev(pg, RECT + "(ta)")
    check('full window: the panel on the left, the code to the right of it', pr[0] < 80 and hr[0] >= pr[2] and abs(hr[0] - tr[0]) < 1 and hr[0] - x_off > 200, [pr, hr, tr, x_off])
    check('full window: the caret on the same column with and without the panel', d0 is not None and abs(ev(pg, dot) - d_off) < 1 and abs(d0 - d_off) < 1, [d0, d_off, ev(pg, dot)])
    check('full window: the code width is measured again', ev(pg, "parseFloat(edIn.style.width) >= edWidth() && edBody.getBoundingClientRect().left >= $('rail').getBoundingClientRect().right"), ev(pg, "[edIn.style.width, edBody.clientWidth, edBody.getBoundingClientRect().left, $('rail').getBoundingClientRect().right]"))
    if SHOTS: at(pg, 11); time.sleep(.3); pg.screenshot(path=SHOTS + '/mm-2.png')
    # the height by the content: a few functions make a low panel; many: no taller than before, scrolled
    open_file(pg, 'few.ts'); wait(pg, f"{SHOWN} && RAIL.list.length === 5", 'few')
    hf = ev(pg, "$('rail').getBoundingClientRect().height")
    check('full window, 5 functions: the panel lower than 45 % of the window', hf < ev(pg, "innerHeight") * .45, [hf, ev(pg, "innerHeight")])
    open_file(pg, 'many.ts'); wait(pg, f"{SHOWN} && RAIL.list.length === 120", 'many')
    pr = ev(pg, RECT + "($('rail'))")
    check('full window, 120 functions: the panel within the window, the list scrolls', pr[3] <= ev(pg, "innerHeight") - 30 and ev(pg, "$('railList').scrollHeight > $('railList').clientHeight + 100"), pr)
    open_file(pg, 'notes.md')
    check('full window, a .md file: no panel, the code back on the left', waits(pg, "$('rail').hidden && !document.documentElement.classList.contains('rail-on') && hl.getBoundingClientRect().left < GUT + 40", 'md full'))
    open_file(pg, 'orders.ts'); at(pg, 11); wait(pg, SHOWN, 'ts full')
    ev(pg, "setEdH(0)"); wait(pg, "!document.documentElement.classList.contains('edfull')", 'normal')
    # the whole window: the place, the width and the mouse are those of before the move of the normal view (D304); the dark is painted there
    for n, h in ((3, 154), (8, 324), (40, 782)):
        b = tree(pg, n, 2); check(f'full window, {n} functions: the place of before', all(abs(x - y) < .6 for x, y in zip(b['rail'], (44.55, 74, 328.55, 74 + h))), b['rail'])
    b = tree(pg, 8); check('full window: the empty end of a row is the row', ev(pg, "(r => !!document.elementFromPoint(r.right - 4, r.top + 12).closest('.rp-it'))(RP.rows[2].getBoundingClientRect())"))
    INKAT = "(() => { const c = $('railVeil'); if (getComputedStyle(c).display === 'none') return -1; const q = RP.rows[2].firstChild.getBoundingClientRect(), b = c.getBoundingClientRect(), k = c.width / b.width; return c.getContext('2d').getImageData(Math.round((q.left + 5 - b.left) * k), Math.round((q.top + 6 - b.top) * k), 1, 1).data[3]; })()"
    tree(pg, 8, 0); check('normal view: the wide dark is not shown', ev(pg, INKAT) == -1); e0 = ev(pg, "RP.ends.slice()")
    # the dark under the names in the normal view is dense (the menu under it is not read): the alpha from the start to the end of every name and number
    UNDER = """(() => { const c = $('railShade'), b = c.getBoundingClientRect(), k = c.width / b.width, d = c.getContext('2d').getImageData(0, 0, c.width, c.height).data, r = document.createRange(); let min = 255;
      for (const row of RP.rows) for (const e of row.children) { r.selectNodeContents(e); const q = r.getBoundingClientRect(); for (const x of [q.left + 1, (q.left + q.right) / 2, q.right - 1])
        min = Math.min(min, d[(Math.floor((q.top + q.height / 2 - b.top) * k) * c.width + Math.floor((x - b.left) * k)) * 4 + 3]); }
      return min; })()"""
    check('normal view: the dark under every name and number is dense (alpha .85)', waits(pg, UNDER + " >= 217", 'the dense dark', 2), ev(pg, UNDER))
    # long names cut by the panel: the dark ends before the ruler of the line numbers and the code
    CLEAR = """(() => { const c = $('railShade'), b = c.getBoundingClientRect(), k = c.width / b.width, d = c.getContext('2d').getImageData(0, 0, c.width, c.height).data, r = document.createRange(); let x0 = hl.getBoundingClientRect().left, max = 0;
      for (const e of document.querySelectorAll('#nums .rs span, #nums .n b')) if (e.textContent.trim()) { r.selectNodeContents(e); for (const q of r.getClientRects()) if (q.width) x0 = Math.min(x0, q.left); }
      for (let x = Math.max(0, Math.floor((x0 - b.left) * k)); x < c.width; x++) for (let y = 0; y < c.height; y++) max = Math.max(max, d[(y * c.width + x) * 4 + 3]);
      return max; })()"""
    open_file(pg, 'long.ts'); wait(pg, f"{SHOWN} && RP.rows.length === 8", 'long'); time.sleep(.5)
    check('normal view, cut names: no dark over the line numbers and the code', ev(pg, "RP.rows[0].firstChild.scrollWidth > RP.rows[0].firstChild.clientWidth") and ev(pg, CLEAR) <= 8, ev(pg, CLEAR))
    tree(pg, 8, 0)
    ev(pg, "setEdH(2)"); check('full window again, the same file: the dark is painted under the names', waits(pg, INKAT + " > 230", 'the dark', 4), ev(pg, INKAT))
    # the normal view: centred on the code window (its real height: a short file has a lower one), growing up and down alike; scrolled only when taller
    for v in (0, 1):
        b3, b8 = tree(pg, 3, v), tree(pg, 8)
        for n, b in ((3, b3), (8, b8)):
            check(f'view {v}, {n} functions: the rows at the middle of the code window, no scroll', abs(mid(b['list']) - mid(b['code'])) <= 2 and b['sh'] <= b['ch'], [mid(b['list']) - mid(b['code']), b])
            check(f'view {v}, {n} functions: left of the code', left_of_code(pg, b, 240), b['rail'])
        g = [(b3['list'][1] - mid(b3['code'])) - (b8['list'][1] - mid(b8['code'])), (b8['list'][3] - mid(b8['code'])) - (b3['list'][3] - mid(b3['code']))]
        check(f'view {v}: from 3 to 8 functions it grows up and down alike', g[0] > 60 and abs(g[0] - g[1]) <= 2, g)
        for n in (20, 40):
            b = tree(pg, n); check(f'view {v}, {n} functions: as tall as the code window, scrolled', abs(b['rail'][1] - b['code'][1]) <= 2 and abs(b['rail'][3] - b['code'][3]) <= 2 and b['sh'] > b['ch'], b)
    open_file(pg, 'arrows.ts'); 
    if waits(pg, f"{SHOWN} && RP.rows.length === 3", 'arrows', 3): time.sleep(.3); b = ev(pg, BOX); check('a file of three lines: the rows still at the middle of its code window, or as tall as it', abs(mid(b['list']) - mid(b['code'])) <= 2 or abs(b['rail'][3] - b['code'][3]) <= 2, b)
    # the mouse: only the names and the numbers; the menu under the free part of the box is pressed as ever
    tree(pg, 8, 1)                                                              # the taller view: here the open files have pushed the menu down
    P = """(() => { const b = $('rail').getBoundingClientRect(); for (const e of document.querySelectorAll('#side > button')) { const r = e.getBoundingClientRect(); for (let y = r.top + 2; y < r.bottom - 1; y += 2) for (let x = r.right - 3; x > r.left; x -= 4) {
      if (x < b.left || x > b.right || y < b.top + 40 || y > b.bottom - 12) continue; const row = RP.rows.find(q => { const t = q.getBoundingClientRect(); return y >= t.top && y < t.bottom; }); if (row && x > row.firstChild.getBoundingClientRect().right + 3 && (document.elementFromPoint(x, y) || document.body).closest('#side')) return [x, y, e.id]; } } return null; })()"""
    p = ev(pg, P); check('normal view: right of a name, inside the box, the point is the menu under it', bool(p), p or ev(pg, "[...document.querySelectorAll('#side > button')].map(e => { const r = e.getBoundingClientRect(), q = document.elementFromPoint(r.right - 3, r.top + 4); return [e.id, r.left | 0, r.top | 0, r.right | 0, q && (q.id || q.className)]; })"))
    if p:
        ev(pg, f"document.getElementById('{p[2]}').addEventListener('click', e => {{ window.__hit = e.isTrusted; e.stopImmediatePropagation(); }}, {{ capture: true, once: true }})"); pg.mouse.click(p[0], p[1])
        check('a click there presses the menu', ev(pg, "window.__hit === true"))
    q = ev(pg, "(r => [r.left + 6, r.top + 6])(RP.rows[5].firstChild.getBoundingClientRect())")
    check('a point of a name is the row', ev(pg, f"document.elementFromPoint({q[0]}, {q[1]}).closest('.rp-it') === RP.rows[5]")); pg.mouse.click(*q)
    check('a click on a name goes to the function', waits(pg, "lineAt(ta.selectionStart) === RAIL.list[5].a && document.activeElement === ta", 'goto name'))
    # another window size: narrower, the ends of the names measured again; back
    pg.set_viewport_size({'width': 1280, 'height': 720}); time.sleep(.5); b = ev(pg, BOX)
    check('1280 x 720: 209px wide, left of the code, at the middle', left_of_code(pg, b, 209) and abs(mid(b['list']) - mid(b['code'])) <= 2, b)
    pg.set_viewport_size({'width': 1440, 'height': 900}); time.sleep(.5)
    # the rain on a dense screen: the canvas has a limit and is not made anew each frame
    tree(pg, 40, 1); ev(pg, "(DPR = 2, 1)"); pg.evaluate("async () => { for (let i = 0; i < 3; i++) await new Promise(requestAnimationFrame); const f = rpSprite; window.__sp = 0; rpSprite = function () { __sp++; return f.apply(this, arguments); }; RR.cv.__w = RR.cv.width; const d = RP.rainDraws; for (let i = 0; i < 300 && RP.rainDraws < d + 3; i++) await new Promise(requestAnimationFrame); }")
    m = ev(pg, "[RR.cv.width * RR.cv.height, __sp, RR.dpr, RR.cv.width]"); check('the rain at 2 pixels per px: at most 0.81 Mpx, sized once', 600000 < m[0] <= 812000 and m[1] == 0 and m[2] == 2, m)
    ev(pg, "(DPR = 1, 1)"); ev(pg, "setEdH(0)")
    # another language: no panel
    open_file(pg, 'notes.md'); at(pg, 2, 1)
    check('a .md file: no panel', waits(pg, "$('rail').hidden", 'md'))
    open_file(pg, 'orders.ts'); at(pg, 11); wait(pg, SHOWN, 'back')
    # «подсветка» off, «минимап» on: the tree is still there and follows the caret
    pg.click('#hlBtn'); pg.click('#hlBtn'); at(pg, 20)                          # рамка → тень → выкл
    check('«подсветка» off: nothing dimmed, the tree there and current', waits(pg, f"{SHOWN} && {CURROW} === 'get' && !hl.querySelector('.l.dm')", 'hl off'), ev(pg, CURROW))
    ev(pg, "ta.setSelectionRange(ta.value.length, ta.value.length); document.execCommand('insertText', false, 'function more() {\\n  return 2;\\n}\\n')")
    check('«подсветка» off: a new function still appears', waits(pg, "Array.from(document.querySelectorAll('#railRows .nm')).some(e => e.textContent === 'more')", 'more'))
    pg.click('#hlBtn')
    check('no console errors', not pg.errs, pg.errs)
    pg.context.close()
done('rail_panel')
