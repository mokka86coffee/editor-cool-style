# The tree of functions (js/editor/rail-panel.js) is a helper beside the code: Alt+S opens it and only Alt+S closes it (owner, 25.12) — not Esc, a click, typing,
# time, another file or size. It steps aside for the show of the errors, git, the commit window, a file without functions, and comes back by itself. A click on
# a name goes to the function; between the names the mouse has the code. It lies over the tabs, from the top of the window, at one distance from the left
# edge in every view; its dark is like that of the errors, a big spot of ink with a torn edge.
# Closed, there is nothing of it on the page and no frame; the whole-window code has the whole width, its ruler 30 px from the left.
#   python3 .claude/tests/rail_panel.py [shots-folder]
from beacon_test import *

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
MANY = ''.join(f'function g{i}(x) {{\n  return x + {i};\n}}\n' for i in range(120))
NAMES = '// x\n' * 201 + 'export function getCompositeId(path?: string[]) {\n  return path;\n}\n\nexport function getBaseControlName(path: string) {\n  return path;\n}\n' + '// y\n' * 90
IND = ' ' * 60                                                               # the names stand right of the tree in the whole window too
FIVE = 'export function makeGrid(a: number) {\n' + ''.join(f'{IND}function {n}(x: number) {{\n' + f'{IND}  x += 1;\n' * 8 + f'{IND}}}\n\n' for n in ('alpha', 'offsetOf', 'shift', 'offset', 'last')) + '  return a;\n}\n' + ''.join(f'{IND}function {n}(x: number) {{\n' + '  x += 2;\n' * 6 + '}\n' for n in [f'lone{i}' for i in range(9)]) + '// z\n' * 60
FILES = {'five.ts': FIVE, 'names.ts': NAMES, 'orders.ts': LONG, 'few.ts': FEW, 'many.ts': MANY, 'notes.md': '# no functions\n\ntext\n'}
ROWS = "Array.from(document.querySelectorAll('#railRows .rp-it')).map(e => [e.querySelector('.nm').textContent, +e.querySelector('.ln').textContent, +e.dataset.d])"
LIST = "RAIL.list.map(o => [o.name, o.a + 1, o.d])"
CURROW = "(document.querySelector('#railRows .rp-it.cur .nm') || {}).textContent || ''"
INVIEW = "(() => { const r = document.querySelector('#railRows .rp-it.cur'), l = $('railList'); if (!r) return false; const a = r.getBoundingClientRect(), b = l.getBoundingClientRect(); return a.top >= b.top - 1 && a.bottom <= b.bottom + 1; })()"
RECT = "(e => { const r = e.getBoundingClientRect(); return [r.left, r.top, r.right, r.bottom]; })"
AWAY = "!RP.shown && !$('rail') && !$('rpShade') && !rcFan.width && !document.documentElement.classList.contains('rp-show')"   # not seen: nothing of it goes on
OPEN, SHUT = TREE_ON, "RAIL.mm === 0 && " + AWAY
def shut(pg): pg.keyboard.press('Alt+s'); return waits(pg, SHUT, 'closed')
def at(pg, line, col=6): ev(pg, f"ta.focus(); ta.setSelectionRange(starts[{line}] + {col}, starts[{line}] + {col}); draw()")
# Option+S as a Mac sends it: a plain character, ß, which comes only if the keydown is not cancelled.
MAC_S = """(() => { const e = new KeyboardEvent('keydown', { key: 'ß', code: 'KeyS', altKey: true, bubbles: true, cancelable: true }); ta.dispatchEvent(e);
  if (!e.defaultPrevented) { ta.setRangeText('ß', ta.selectionStart, ta.selectionEnd, 'end'); ta.dispatchEvent(new InputEvent('input', { inputType: 'insertText', data: 'ß', bubbles: true })); }
  ta.dispatchEvent(new KeyboardEvent('keyup', { key: 'ß', code: 'KeyS', altKey: true, bubbles: true })); })()"""
# Option+E, which is not the tree's key, as Safari sends it: a dead key, its accent is in the text at the caret before the keydown comes. And as in WebKit (measured in a WKWebView)
# a new value of the field throws the code to its top; Chromium does not, so SAF_TOP does it here.
SAF_TOP = "(() => { const D = Object.getOwnPropertyDescriptor(HTMLTextAreaElement.prototype, 'value'); Object.defineProperty(ta, 'value', { configurable: true, get() { return D.get.call(this); }, set(v) { D.set.call(this, v); edBody.scrollTop = 3; } }); })()"
SAF_E = """(() => { const k = (t, o) => ta.dispatchEvent(new KeyboardEvent(t, Object.assign({ altKey: true, bubbles: true, cancelable: true }, o))), n = { inputType: 'insertCompositionText', data: '´', isComposing: true, bubbles: true };
  k('keydown', { key: 'Alt', code: 'AltLeft' }); ta.dispatchEvent(new CompositionEvent('compositionstart', { data: '', bubbles: true })); ta.dispatchEvent(new InputEvent('beforeinput', n));
  ta.setRangeText('´', ta.selectionStart, ta.selectionEnd, 'end'); ta.dispatchEvent(new InputEvent('input', n)); k('keydown', { key: '´', code: 'KeyE', keyCode: 229, isComposing: true });
  ta.dispatchEvent(new CompositionEvent('compositionend', { data: '´', bubbles: true })); k('keyup', { key: '´', code: 'KeyE' }); k('keyup', { key: 'Alt', code: 'AltLeft', altKey: false }); })()"""
def rect(pg, e): return ev(pg, RECT + f"({e})")
# the density of the dark at the points of the window, read from its picture
INK = """async pts => { const e = document.getElementById(RP.shown ? 'rpShade' : 'dgShade'); if (!e) return null; const r = e.getBoundingClientRect(), i = new Image(); i.src = getComputedStyle(e).backgroundImage.slice(5, -2); await i.decode();
  const c = document.createElement('canvas'); c.width = i.width; c.height = i.height; const g = c.getContext('2d'); g.drawImage(i, 0, 0);
  return pts.map(([x, y]) => x < r.left || x >= r.right || y < r.top || y >= r.bottom ? 0 : +(g.getImageData(Math.floor((x - r.left) * i.width / r.width), Math.floor((y - r.top) * i.height / r.height), 1, 1).data[3] / 255).toFixed(3)); }"""
ERR = "() => { cur.dg = { text: ta.value, mtime: 0, ts: [{ line: 4, col: 11, endLine: 4, endCol: 16, sev: 'error', code: '1', msg: 'here' }], lint: [], edit: -1, at: 0, by: null }; dgIndex(cur.dg); draw(); }"
TINT = """async id => { const e = document.getElementById(id), i = new Image(); i.src = getComputedStyle(e).backgroundImage.slice(5, -2); await i.decode();
  const c = document.createElement('canvas'); c.width = i.width; c.height = i.height; const g = c.getContext('2d'); g.drawImage(i, 0, 0); return [.12, .5, .8].map(v => [...g.getImageData(20, Math.floor(i.height * v), 1, 1).data.slice(0, 3)]); }"""
def near(a, b, d=5): return all(abs(p - q) <= d for x, y in zip(a, b) for p, q in zip(x, y))
def dark(pg, label, right, bottom):                                          # right, bottom: the end of what stands on it
    W, H = ev(pg, "[innerWidth, innerHeight]"); y1 = min(bottom, H - 4); q = pg.evaluate(INK, [[60, 100], [2, 200], [right, 100], [right, y1 // 2], [60, y1 - 8], [W * .6, H // 2]])
    check(f'{label}: the dark is whole under it, nothing over the right part of the code', q and min(q[:5]) >= .9 and q[5] == 0, q)
    edge = [next((x for x, v in zip(range(0, W, 8), pg.evaluate(INK, [[x, y] for x in range(0, W, 8)]) or [0]) if v < .5), 0) for y in range(60, int(y1), 24)]
    check(f'{label}: its right edge is torn, wider than what stands on it', max(edge) - min(edge) >= 24 and min(edge) > right, edge)

BIN = build()
with browser() as br:
    srv = start(BIN, project(FILES), cwd=REPO, home=tempfile.mkdtemp(prefix='home-', dir=TMP))
    pg = page(br, srv.url); ready(pg); ev(pg, "setEdH(0)"); open_file(pg, 'few.ts'); open_file(pg, 'orders.ts'); at(pg, 11); v0 = text(pg)
    check('at rest: nothing of the tree on the page, no place kept for it', ev(pg, "!$('rail') && !$('railRain') && !document.documentElement.classList.contains('rail-on')"))
    f = ev(pg, "RC.draws"); time.sleep(.5); check('at rest: the fan is not painted', f == 0 and ev(pg, "RC.draws") == 0)
    pg.keyboard.press('Alt+e'); time.sleep(.3); check('Alt+E is not the key of the tree: it stays closed, nothing typed', ev(pg, SHUT) and text(pg) == v0); ev(pg, 'slab.off()')   # it is «плита» (slab.py)
    pg.keyboard.press('Alt+s')
    if not check('Alt+S opens it, nothing typed', waits(pg, OPEN, 'the show') and text(pg) == v0): done('rail_panel')
    check('the rows are the blocks with their line numbers', ev(pg, f"JSON.stringify({ROWS}) === JSON.stringify({LIST})"), ev(pg, ROWS)[:6])
    check('caret in parseDate: its row is the current one, the only one', ev(pg, CURROW) == 'parseDate' and ev(pg, "document.querySelectorAll('#railRows .cur').length") == 1)
    check('the code is not dimmed', ev(pg, "getComputedStyle(hl).opacity") == '1')
    TOP = "(e => { const r = e.getBoundingClientRect(); return !!(document.elementFromPoint(r.left + 6, r.top + 8) || hl).closest('#rail'); })"
    def place(label):
        ev(pg, "(rpList.scrollTop = 0, 0)"); r = rect(pg, "$('rail')"); check(f'{label}: from the top of the window, over the tabs: the first function is on top', r[1] == 0 and ev(pg, TOP + "(RP.rows[0].firstChild)"), r)
        check(f'{label}: the list starts 50 px lower than the dark counts on', abs(ev(pg, "rcFan.getBoundingClientRect().top") - 61) < 1); ax = ev(pg, "rcFan.getBoundingClientRect().left + RC.X"); dark(pg, label, r[2] - 32, r[3] - 50); return ax
    x0 = place('normal view')
    q = ev(pg, "[$('rail').offsetWidth, ...['.rp-it[data-d=\"0\"] .nm', '.rp-it[data-d=\"1\"] .nm', '.rp-it .ln'].map(s => getComputedStyle(document.querySelector('#railRows ' + s)).fontSize)]"); check('the box is 284 px wide, the names are 15 px (nested 14 px), the line number 11 px', q == [284, '15px', '14px', '11px'], q)
    if SHOTS: time.sleep(.4); pg.screenshot(path=SHOTS + '/tree-0.png')
    pg.keyboard.press('Alt+s'); check('Alt+S again closes it, the canvas is let go', waits(pg, SHUT, 'closed')); time.sleep(.3); check('... and it does not come back', ev(pg, SHUT) and text(pg) == v0)
    f = ev(pg, "RC.draws"); time.sleep(.5); check('closed: nothing painted', ev(pg, "RC.draws") == f)
    # nothing but Alt+S closes it
    stays = lambda label, more=True: (time.sleep(.3), check(label, ev(pg, OPEN) and more, ev(pg, "[RAIL.mm, RP.shown]")))
    tree_open(pg); ev(pg, "window.__esc = 0, addEventListener('keydown', e => { if (e.key === 'Escape') __esc++; }), 0"); pg.keyboard.press('Escape'); stays('Esc leaves it, and is not taken by it', ev(pg, '__esc') == 1 and text(pg) == v0)
    pg.keyboard.type('q'); stays('a letter leaves it and goes into the code', len(text(pg)) == len(v0) + 1); pg.keyboard.press('Backspace')
    c = rect(pg, "edBody"); s0 = ev(pg, "ta.selectionStart"); pg.mouse.click(c[2] - 200, c[1] + 60); stays('a click in the code leaves it and moves the caret', ev(pg, "ta.selectionStart") != s0)
    at(pg, 19); check('it follows the caret', waits(pg, f"{CURROW} === RAIL.list[RAIL.cur].name && {CURROW} !== 'parseDate'", 'the row'), ev(pg, CURROW)); at(pg, 11)
    pg.mouse.move(1200, 850); ev(pg, "(DG_T.hold = 300, 0)"); time.sleep(.6); stays('time leaves it'); ev(pg, "(DG_T.hold = 60000, 0)")
    pg.set_viewport_size({'width': 1300, 'height': 700}); waits(pg, "RP.at[1] === 1300", 'the dark'); stays('another size of the window leaves it, its dark is made for the new one', ev(pg, "RP.at[1] === 1300 && RP.at[2] === 700")); pg.set_viewport_size({'width': 1440, 'height': 900}); time.sleep(.4)
    ev(pg, "gitToggle(true)"); check('git: it is away', waits(pg, AWAY + " && RAIL.mm === 1", 'git')); ev(pg, "gitToggle(false)"); check('... and back after it', waits(pg, OPEN + " && RC.H > 0", 'back'))
    ev(pg, "$('cm').hidden = false"); check('the commit window: it is away', waits(pg, AWAY + " && RAIL.mm === 1", 'commit')); ev(pg, "$('cm').hidden = true"); check('... and back after it', waits(pg, OPEN, 'back'))
    ev(pg, "(rpList.scrollTop = 300, 0)"); time.sleep(.1); ev(pg, "(railTreeToggle(), railTreeToggle(), 0)"); time.sleep(.4); check('Alt+S twice at once: open, the fan over what is seen, one dark', waits(pg, OPEN + " && RC.H > 0 && RC.st === rpList.scrollTop && RC.H === RC.vh && document.querySelectorAll('#rpShade').length === 1", 'the canvas'), ev(pg, "[RC.st, rpList.scrollTop, RC.H, RC.vh]"))
    shut(pg)
    # a click on a name
    at(pg, 11); tree_open(pg); ev(pg, "(rpList.scrollTop = 0, 0)"); q = rect(pg, "RP.rows[4].firstChild"); pg.mouse.click(q[0] + 5, q[1] + 8)
    check('a click on a name: the caret on its line, the focus in the code, the show stays', waits(pg, "lineAt(ta.selectionStart) === RAIL.list[4].a && document.activeElement === ta && RAIL.cur === 4 && RP.cur === 4", 'goto') and ev(pg, OPEN))
    ev(pg, "(edBody.scrollTop = 200, 0)"); time.sleep(.3); check('a scroll of the code leaves it', ev(pg, OPEN))
    s = ev(pg, "edBody.scrollTop"); pg.mouse.wheel(0, 300); check('the wheel over a long tree scrolls the tree, not the code', waits(pg, "rpList.scrollTop > 100", 'wheel') and ev(pg, "edBody.scrollTop") == s)
    pg.mouse.move(1200, 850); shut(pg)
    ln = ev(pg, "RAIL.list[RAIL.list.length - 1].a") + 1; at(pg, ln, 2); tree_open(pg); check('the last function: current and in view at the opening', waits(pg, f"{CURROW} === 'step59' && {INVIEW}", 'in view'))
    shut(pg)
    # the errors and the tree
    pg.evaluate(ERR); ev(pg, "dgShowAll()"); check('the show of the errors stands', ev(pg, "!!$('dgRing')")); dark(pg, 'the errors', 190, 280)
    tree_open(pg); check('Alt+S at the show of the errors: the tree instead', ev(pg, "!dgOn && RP.shown")); pg.evaluate("() => draw()"); check('... and a draw leaves it', ev(pg, OPEN))
    ev(pg, "dgShowAll()"); check('the show of the errors over the open tree: the tree is away', waits(pg, f"!!$('dgRing') && !!dgOn.items && RAIL.mm === 1 && {AWAY}", 'the errors')); pg.keyboard.press('Escape'); check('... Esc ends the show, the tree is back', waits(pg, "!dgOn && RC.H > 0 && " + OPEN, 'back'))
    ev(pg, "(DG_T.hold = 400, dgShowAll(), 0)"); check('... by its time too', waits(pg, "RP.shown === false", 'away') and waits(pg, "!dgOn && " + OPEN, 'back', 4)); ev(pg, "(DG_T.hold = 60000, 0)")
    # the text of the window of an error selected, the focus nowhere: Alt+S all the same
    shut(pg); ev(pg, "(edBody.scrollTop = 0, draw(), 0)"); time.sleep(.3); ev(pg, "(dgPop(dgList(cur.dg)[0]), 0)"); q = rect(pg, "$('dgPop').querySelector('.raw, .hd')"); pg.mouse.move(q[0] + 1, q[1] + 8); pg.mouse.down(); pg.mouse.move(q[2], q[1] + 9, steps=4); pg.mouse.up(); v1 = text(pg)
    foc = ev(pg, "document.activeElement === document.body"); pg.keyboard.press('Alt+s'); check('text of an error is selected, the focus is off the code: Alt+S opens the tree', foc and waits(pg, OPEN, 'the tree') and text(pg) == v1, foc); ev(pg, "(getSelection().removeAllRanges(), dgOff(), ta.focus(), 0)")
    # the spot under the tree has the tone of the theme, that of the errors stays black
    th = ev(pg, "themeI"); q = {}; wait(pg, OPEN, 'the tree')
    for n in ('планета', 'маяк'):
        ev(pg, f"(setTheme(THEMES.findIndex(t => t[0] === '{n}')), draw(), 0)"); q[n] = pg.evaluate(TINT, 'rpShade'); check(f'{n}: the spot under the tree has the tone of the theme', near(q[n], ev(pg, "THEMES[themeI][7]")), [q[n], ev(pg, "THEMES[themeI][7]")])
    check('... in «планета» it is grey green, not black', all(r >= 12 and g > r and g >= 18 for r, g, b in q['планета']) and q['планета'] != q['маяк'], q)
    ev(pg, "setTheme(8)"); ev(pg, "$('themeBtn').click()"); k = pg.evaluate(TINT, 'rpShade'); check('the button of the theme under the open tree: the spot takes its tone at once', ev(pg, OPEN) and ev(pg, "themeI") == 9 and near(k, q['планета'], 1), k)
    ev(pg, "setEdH(EDH.length)"); time.sleep(.5); k = pg.evaluate(TINT, 'rpShade'); check('the whole window: the tone of its own ground', near(k, ev(pg, "THEMES[themeI][8]"), 8) and k != q['планета'], k); ev(pg, "setEdH(0)"); time.sleep(.4)
    ev(pg, "dgShowAll()"); k = pg.evaluate(TINT, 'dgShade'); check('the errors in «планета»: the spot is black as it was', near(k, [[5, 8, 13]] * 3, 1), k); ev(pg, f"(dgOff(), setTheme({th}), 0)"); waits(pg, "!dgOn && " + OPEN, 'back')
    # the commit window over it: Alt+S leaves the tree as it was
    ev(pg, "($('cm').hidden = false, 0)"); check('the commit window: the tree is away', waits(pg, AWAY + " && RAIL.mm === 1", 'away')); ev(pg, "(railTreeToggle(), 0)"); check('... Alt+S there does not touch it', ev(pg, "RAIL.mm") == 1)
    ev(pg, "($('cm').hidden = true, 0)"); check('... after it the tree is back', waits(pg, OPEN, 'back'))
    # another file
    open_file(pg, 'few.ts'); check('another file: its own functions', waits(pg, f"{OPEN} && RP.rows.length === 5 && JSON.stringify({ROWS}) === JSON.stringify({LIST})", 'few')); open_file(pg, 'notes.md'); check('a file without functions: nothing of it, but it is still asked for', waits(pg, AWAY + " && RAIL.mm === 1", 'notes'))
    open_file(pg, 'orders.ts'); check('... in the next file it is there again', waits(pg, OPEN + " && RP.rows.length > 60 && RC.H > 0", 'orders')); shut(pg)
    # the whole window
    open_file(pg, 'orders.ts'); at(pg, 11); ev(pg, "setEdH(EDH.length)"); wait(pg, "document.documentElement.classList.contains('edfull')", 'full'); time.sleep(.4)
    e0 = rect(pg, "edBody"); check('whole window: the code starts 30 px and its ruler from the edge', ev(pg, "parseFloat(getComputedStyle(document.querySelector('.ed')).paddingLeft) - (parseFloat(getComputedStyle(document.querySelector('.ed')).getPropertyValue('--gut')) || 22)") == 30, e0)
    tree_open(pg); check('whole window: the code does not move', rect(pg, "edBody") == e0); x1 = place('whole window'); check('the tree at one distance from the left edge in both views, not pressed to it', abs(x0 - x1) < .6 and 28 <= x0 <= 32, [x0, x1])
    if SHOTS: time.sleep(.4); pg.screenshot(path=SHOTS + '/tree-full.png')
    # between the names a click is one in the code, on a name one in the tree; the wheel over the column of a long tree is the tree's everywhere
    at(pg, 0, 0); ev(pg, "(rpList.scrollTop = 0, edBody.scrollTop = 0, 0)"); time.sleep(.1); q = rect(pg, "RP.rows[2].firstChild"); y = q[3] + 8; s0 = ev(pg, "ta.selectionStart"); pg.mouse.click(q[0] + 10, y); time.sleep(.2)
    check('whole window: a click between the names is a click in the code', ev(pg, f"lineAt(ta.selectionStart) === Math.floor(({y} - hl.getBoundingClientRect().top) / LH) + hlTop") and ev(pg, "ta.selectionStart") != s0 and ev(pg, OPEN), [s0, ev(pg, "ta.selectionStart")])
    s0 = ev(pg, "(rpList.scrollTop = 0, edBody.scrollTop)"); pg.mouse.wheel(0, 200); check('... the wheel there scrolls the long tree, not the code (D361)', waits(pg, "rpList.scrollTop > 100", 'wheel') and ev(pg, "edBody.scrollTop") == s0); ev(pg, "(rpList.scrollTop = 0, 0)"); time.sleep(.1); q = rect(pg, "RP.rows[2].firstChild"); s0 = ev(pg, "edBody.scrollTop"); pg.mouse.move(q[0] + 10, q[1] + 8); pg.mouse.wheel(0, 200); check('... on a name the tree', waits(pg, "rpList.scrollTop > 100", 'wheel') and ev(pg, "edBody.scrollTop") == s0); pg.mouse.move(1000, 500); pg.mouse.wheel(0, 200); check('... right of it the code', waits(pg, f"edBody.scrollTop > {s0} + 100", 'wheel'))
    ev(pg, "setEdH(0)"); time.sleep(.4); check('another size of the code leaves it', ev(pg, OPEN)); shut(pg)
    pg.set_viewport_size({'width': 820, 'height': 800}); time.sleep(.4); at(pg, 3); tree_open(pg); check('a narrow window: it opens too', ev(pg, TOP + "(RP.rows[0].firstChild)"))
    pg.reload(); ready(pg); check('after a reload it is closed, nothing is kept', ev(pg, SHUT) and ev(pg, "localStorage.getItem('beacon-rail')") is None)
    # the thread to the code starts at the middle of the line of the name right of the line number
    pg.set_viewport_size({'width': 1440, 'height': 340}); time.sleep(.4); open_file(pg, 'five.ts')                      # so low that the names have no room: the tree is scrolled
    FROM = "(() => { const t = e => { const r = document.createRange(); r.selectNodeContents(e); return r.getBoundingClientRect(); }, e = RP.rows[RL.s], n = t(e.firstChild), k = t(e.lastChild), m = rcStrands[0].getScreenCTM(), P = rcStrands.map(p => p.getAttribute('d').match(/-?[\\d.]+/g).map(Number)); return [+(m.f + P.reduce((s, p) => s + p[1], 0) / P.length - (n.top + n.bottom) / 2).toFixed(1), +(m.e + P[0][0] - k.right).toFixed(1)]; })()"
    for size in ('0', 'EDH.length'):
        ev(pg, f"setEdH({size})"); time.sleep(.5); at(pg, 0); tree_open(pg); bad = []; n = 0; w = 'whole window' if size != '0' else 'normal view'
        for i in range(1, ev(pg, "RAIL.list.length")):
            ev(pg, f"gotoLine(RAIL.list[{i}].a + 1)")
            for scrolled in (False, True):
                k = -1
                if scrolled:
                    k = ev(pg, "RL.links")
                    if not ev(pg, "(() => { const t = rpList.scrollTop, y = RP.y[RP.cur]; rpList.scrollTop = t > 40 ? t - 30 : t + 30; const s = rpList.scrollTop; return s !== t && y > s + 20 && y + 40 < s + rpList.clientHeight; })()"): continue
                if not waits(pg, f"RL.s === {i} && RL.links > {k} && RL.way && !RL.tm && !RL.raf", 'the thread'): bad.append([i, 'no thread']); continue
                d = ev(pg, FROM); n += 1
                if abs(d[0]) > 3 or not 6 <= d[1] <= 10: bad.append([i, scrolled, d])
        check(f'{w}: the thread starts at the middle of the name, right of its number, at every function and after a scroll of the tree', not bad and n >= 20, [n, bad]); shut(pg)
    pg.set_viewport_size({'width': 1440, 'height': 900}); time.sleep(.4)
    # Option+S of a Mac with the caret inside a name: the whole name in the tree; the code and the caret stay where they were, at the opening and at the closing.
    # Option+E, a dead key, open or closed: the tree, the text, the code and the caret all stay
    pg.set_viewport_size({'width': 1440, 'height': 900}); open_file(pg, 'names.ts'); ev(pg, SAF_TOP); v0 = text(pg)
    for size in ('0', 'EDH.length'):
        ev(pg, f"setEdH({size})"); time.sleep(.5)
        for ln, name in ((201, 'getCompositeId'), (205, 'getBaseControlName'), (201, 'getCompositeId')):
            at(pg, ln, 17); ev(pg, "(edBody.scrollTop = 190 * LH, 0)"); time.sleep(.2); w = 'whole window' if size != '0' else 'normal view'
            POS = "[edBody.scrollTop, ta.selectionStart, ta.selectionEnd, document.activeElement === ta]"; p0 = ev(pg, POS)
            ev(pg, SAF_E); time.sleep(.2); ev(pg, 'slab.off()'); time.sleep(.2); pe = ev(pg, POS); check(f'{w}, Option+E inside {name}: no tree, no accent, nothing moves', ev(pg, SHUT) and pe == p0 and text(pg) == v0, [p0, pe])
            for by in ('Option+S', 'Alt+S'):
                ev(pg, MAC_S); waits(pg, OPEN, 'the show'); time.sleep(.2)
                got = ev(pg, f"[{CURROW}, RP.rows.every((e, i) => e.firstChild.textContent === RAIL.list[i].name && e.firstChild.scrollWidth <= Math.ceil(e.firstChild.getBoundingClientRect().width))]")
                check(f'{w}, Option+S inside {name}: its whole name in the tree', got == [name, True], got); ev(pg, SAF_E); time.sleep(.1); ev(pg, 'slab.off()'); time.sleep(.2); p1 = ev(pg, POS); check('... Option+E leaves it open', ev(pg, OPEN))
                if by == 'Alt+S': pg.keyboard.press('Alt+s')
                else: time.sleep(.1); ev(pg, MAC_S)
                waits(pg, SHUT, 'closed'); time.sleep(.2); p2 = ev(pg, POS); check(f'... the code and the caret do not move, nor at the closing by {by}', p0 == p1 == p2 and p0[0] > 1000 and text(pg) == v0, [p0, p1, p2]); ev(pg, "(edBody.scrollTop = 190 * LH, 0)"); time.sleep(.1)
    check('no console errors', not pg.errs, pg.errs)
    pg.context.close()
done('rail_panel')
