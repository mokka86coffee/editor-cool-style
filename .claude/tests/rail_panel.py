# The tree of functions is a show, as that of the errors (js/editor/rail-panel.js in the layer of diag-show.js): Alt+E opens and closes it, Esc, a click in
# the code, typing (the letter goes into the code) and 60 s without the mouse close it; the mouse on it holds it; a click on a name goes to the function
# and the show stays; the errors and the tree take the place of each other. It lies over the tabs, from the top of the window, at one distance from the left
# edge in every view; one dark with the errors, a big spot of ink with a torn edge.
# At rest there is nothing of it on the page and no frame; the whole-window code has the whole width, its ruler 30 px from the left.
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
OPEN, SHUT = TREE_ON, "!dgOn && RAIL.mm === 0 && !RP.shown && !$('rail') && !document.documentElement.classList.contains('dg-show')"
def at(pg, line, col=6): ev(pg, f"ta.focus(); ta.setSelectionRange(starts[{line}] + {col}, starts[{line}] + {col}); draw()")
# Option+E as Safari sends it: a dead key, its accent is in the text at the caret before the keydown comes. And as in WebKit (measured in a WKWebView)
# a new value of the field throws the code to its top; Chromium does not, so SAF_TOP does it here.
SAF_TOP = "(() => { const D = Object.getOwnPropertyDescriptor(HTMLTextAreaElement.prototype, 'value'); Object.defineProperty(ta, 'value', { configurable: true, get() { return D.get.call(this); }, set(v) { D.set.call(this, v); edBody.scrollTop = 3; } }); })()"
SAF_E = """(() => { const k = (t, o) => ta.dispatchEvent(new KeyboardEvent(t, Object.assign({ altKey: true, bubbles: true, cancelable: true }, o))), n = { inputType: 'insertCompositionText', data: '´', isComposing: true, bubbles: true };
  k('keydown', { key: 'Alt', code: 'AltLeft' }); ta.dispatchEvent(new CompositionEvent('compositionstart', { data: '', bubbles: true })); ta.dispatchEvent(new InputEvent('beforeinput', n));
  ta.setRangeText('´', ta.selectionStart, ta.selectionEnd, 'end'); ta.dispatchEvent(new InputEvent('input', n)); k('keydown', { key: '´', code: 'KeyE', keyCode: 229, isComposing: true });
  ta.dispatchEvent(new CompositionEvent('compositionend', { data: '´', bubbles: true })); k('keyup', { key: '´', code: 'KeyE' }); k('keyup', { key: 'Alt', code: 'AltLeft', altKey: false }); })()"""
def rect(pg, e): return ev(pg, RECT + f"({e})")
# the density of the dark at the points of the window, read from its picture
INK = """async pts => { const e = document.getElementById('dgShade'); if (!e) return null; const r = e.getBoundingClientRect(), i = new Image(); i.src = getComputedStyle(e).backgroundImage.slice(5, -2); await i.decode();
  const c = document.createElement('canvas'); c.width = i.width; c.height = i.height; const g = c.getContext('2d'); g.drawImage(i, 0, 0);
  return pts.map(([x, y]) => x < r.left || x >= r.right || y < r.top || y >= r.bottom ? 0 : +(g.getImageData(Math.floor((x - r.left) * i.width / r.width), Math.floor((y - r.top) * i.height / r.height), 1, 1).data[3] / 255).toFixed(3)); }"""
ERR = "() => { cur.dg = { text: ta.value, mtime: 0, ts: [{ line: 4, col: 11, endLine: 4, endCol: 16, sev: 'error', code: '1', msg: 'here' }], lint: [], edit: -1, at: 0, by: null }; dgIndex(cur.dg); draw(); }"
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
    f = ev(pg, "RC.frames"); time.sleep(.5); check('at rest: the loop of the threads stands', ev(pg, "RC.raf === 0") and ev(pg, "RC.frames") == f)
    pg.keyboard.press('Alt+e')
    if not check('Alt+E opens it, in the layer of the errors, nothing typed', waits(pg, OPEN, 'the show') and text(pg) == v0): done('rail_panel')
    check('the rows are the blocks with their line numbers', ev(pg, f"JSON.stringify({ROWS}) === JSON.stringify({LIST})"), ev(pg, ROWS)[:6])
    check('caret in parseDate: its row is the current one, the path to it is lit', ev(pg, CURROW) == 'parseDate' and ev(pg, "Array.from(document.querySelectorAll('#railRows .rp-it.anc .nm')).map(e => e.textContent).join(',')") == 'OrderStore,load,normalize')
    check('the threads flow', waits(pg, "RC.frames > 5 && RC.raf !== 0", 'the flow'))
    check('the code is not dimmed', ev(pg, "getComputedStyle(hl).opacity") == '1')
    TOP = "(e => { const r = e.getBoundingClientRect(); return !!(document.elementFromPoint(r.left + 6, r.top + 8) || hl).closest('#rail'); })"
    def place(label):
        ev(pg, "(rpList.scrollTop = 0, 0)"); r = rect(pg, "$('rail')"); check(f'{label}: from the top of the window, over the tabs: the first function is on top', r[1] == 0 and ev(pg, TOP + "(RP.rows[0].firstChild)"), r)
        check(f'{label}: the first cocoon starts 50 px lower than the dark counts on', abs(ev(pg, "rcArt.getBoundingClientRect().top") - 61) < 1); ax = ev(pg, "rcArt.getBoundingClientRect().left + RC.M + RC.geo.AX"); dark(pg, label, r[2] - 32, r[3] - 50); return ax
    x0 = place('normal view')
    if SHOTS: time.sleep(.4); pg.screenshot(path=SHOTS + '/tree-0.png')
    pg.keyboard.press('Alt+e'); check('Alt+E again closes it, the canvases are let go', waits(pg, SHUT + " && RC.raf === 0 && !rcLive.width", 'closed')); time.sleep(.3); check('... and it does not come back', ev(pg, SHUT) and text(pg) == v0)
    f = ev(pg, "RC.frames"); time.sleep(.5); check('closed: no frame', ev(pg, "RC.frames") == f)
    # what closes it
    tree_open(pg); pg.keyboard.press('Escape'); check('Esc closes it', waits(pg, SHUT, 'esc') and text(pg) == v0)
    tree_open(pg); pg.keyboard.type('q'); check('a letter closes it and goes into the code', waits(pg, SHUT, 'letter') and len(text(pg)) == len(v0) + 1); pg.keyboard.press('Backspace')
    tree_open(pg); c = rect(pg, "edBody"); pg.mouse.click(c[2] - 200, c[1] + 60); check('a click in the code closes it', waits(pg, SHUT, 'click'))
    pg.mouse.move(1200, 850); ev(pg, "(DG_T.hold = 500, 0)"); tree_open(pg); check('it goes by itself after its time', waits(pg, SHUT, 'the time', 3)); at(pg, 0, 0); tree_open(pg)
    q = rect(pg, "RP.rows[1].firstChild"); pg.mouse.move(q[0] + 5, q[1] + 8); time.sleep(1); check('the mouse on it holds it', ev(pg, OPEN))
    pg.mouse.move(1200, 850); check('the mouse has left: the time again', waits(pg, SHUT, 'left', 3)); ev(pg, "(DG_T.hold = 60000, 0)")
    # a click on a name
    at(pg, 11); tree_open(pg); ev(pg, "(rpList.scrollTop = 0, 0)"); q = rect(pg, "RP.rows[4].firstChild"); pg.mouse.click(q[0] + 5, q[1] + 8)
    check('a click on a name: the caret on its line, the focus in the code, the show stays', waits(pg, "lineAt(ta.selectionStart) === RAIL.list[4].a && document.activeElement === ta && RAIL.cur === 4 && RP.cur === 4", 'goto') and ev(pg, OPEN))
    ev(pg, "(edBody.scrollTop = 200, 0)"); time.sleep(.3); check('a scroll of the code leaves it', ev(pg, OPEN))
    s = ev(pg, "edBody.scrollTop"); pg.mouse.wheel(0, 300); check('the wheel over a long tree scrolls the tree, not the code', waits(pg, "rpList.scrollTop > 100", 'wheel') and ev(pg, "edBody.scrollTop") == s)
    pg.mouse.move(1200, 850); pg.keyboard.press('Alt+e'); wait(pg, SHUT, 'closed')
    ln = ev(pg, "RAIL.list[RAIL.list.length - 1].a") + 1; at(pg, ln, 2); tree_open(pg); check('the last function: current and in view at the opening', waits(pg, f"{CURROW} === 'step59' && {INVIEW}", 'in view'))
    pg.keyboard.press('Escape'); wait(pg, SHUT, 'closed')
    # the errors and the tree
    pg.evaluate(ERR); ev(pg, "dgShowAll()"); check('the show of the errors stands', ev(pg, "!!$('dgRing')")); dark(pg, 'the errors', 190, 280)
    tree_open(pg); check('Alt+E at the show of the errors: the tree instead', ev(pg, "!$('dgRing') && !!$('rail')")); pg.evaluate("() => draw()"); check('... and a draw leaves it', ev(pg, OPEN))
    ev(pg, "dgShowAll()"); check('the errors instead of the tree, its loop stands', ev(pg, "!!$('dgRing') && !$('rail') && !!dgOn.items && RAIL.mm === 0") and waits(pg, "RC.raf === 0", 'the loop')); pg.keyboard.press('Escape'); waits(pg, SHUT, 'closed')
    # nothing to show
    open_file(pg, 'notes.md'); pg.focus('#ta'); pg.keyboard.press('Alt+e'); time.sleep(.3); check('a file without functions: nothing appears', ev(pg, SHUT))
    open_file(pg, 'orders.ts'); time.sleep(.3); check('... nor later in another file', ev(pg, SHUT)); at(pg, 11); tree_open(pg); open_file(pg, 'few.ts'); check('another file closes it', waits(pg, SHUT, 'file'))
    # the whole window
    open_file(pg, 'orders.ts'); at(pg, 11); ev(pg, "setEdH(EDH.length)"); wait(pg, "document.documentElement.classList.contains('edfull')", 'full'); time.sleep(.4)
    e0 = rect(pg, "edBody"); check('whole window: the code starts 30 px and its ruler from the edge', ev(pg, "parseFloat(getComputedStyle(document.querySelector('.ed')).paddingLeft) - (parseFloat(getComputedStyle(document.querySelector('.ed')).getPropertyValue('--gut')) || 22)") == 30, e0)
    tree_open(pg); check('whole window: the code does not move', rect(pg, "edBody") == e0); x1 = place('whole window'); check('the tree at one distance from the left edge in both views, not pressed to it', abs(x0 - x1) < .6 and 103 <= x0 <= 106, [x0, x1])
    if SHOTS: time.sleep(.4); pg.screenshot(path=SHOTS + '/tree-full.png')
    ev(pg, "setEdH(0)"); check('another size of the code closes it', waits(pg, SHUT, 'size'))
    pg.set_viewport_size({'width': 820, 'height': 800}); time.sleep(.4); at(pg, 3); tree_open(pg); check('a narrow window: it opens too', ev(pg, TOP + "(RP.rows[0].firstChild)"))
    pg.reload(); ready(pg); check('after a reload it is closed, nothing is kept', ev(pg, SHUT) and ev(pg, "localStorage.getItem('beacon-rail')") is None)
    # the thread to the code starts at the middle of the line of the name (of its text: the box of a row is as tall as its cocoon), right of the line number
    pg.set_viewport_size({'width': 1440, 'height': 900}); open_file(pg, 'five.ts')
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
        check(f'{w}: the thread starts at the middle of the name, right of its number, at every function and after a scroll of the tree', not bad and n >= 20, [n, bad]); pg.keyboard.press('Escape'); waits(pg, SHUT, 'closed')
    # Option+E of a Mac with the caret inside a name: the whole name in the tree; the code and the caret stay where they were, at the opening and at the closing
    pg.set_viewport_size({'width': 1440, 'height': 900}); open_file(pg, 'names.ts'); ev(pg, SAF_TOP); v0 = text(pg)
    for size in ('0', 'EDH.length'):
        ev(pg, f"setEdH({size})"); time.sleep(.5)
        for ln, name in ((201, 'getCompositeId'), (205, 'getBaseControlName'), (201, 'getCompositeId')):
            at(pg, ln, 17); ev(pg, "(edBody.scrollTop = 190 * LH, 0)"); time.sleep(.2); w = 'whole window' if size != '0' else 'normal view'
            POS = "[edBody.scrollTop, ta.selectionStart, ta.selectionEnd, document.activeElement === ta]"; p0 = ev(pg, POS)
            for shut in ('Option+E', 'Esc'):
                ev(pg, SAF_E); waits(pg, OPEN, 'the show'); time.sleep(.2)
                got = ev(pg, f"[{CURROW}, RP.rows.every((e, i) => e.firstChild.textContent === RAIL.list[i].name && e.firstChild.scrollWidth <= Math.ceil(e.firstChild.getBoundingClientRect().width))]")
                check(f'{w}, Option+E inside {name}: its whole name in the tree', got == [name, True], got); p1 = ev(pg, POS)
                if shut == 'Esc': pg.keyboard.press('Escape')
                else: time.sleep(.1); ev(pg, SAF_E)
                waits(pg, SHUT, 'closed'); time.sleep(.2); p2 = ev(pg, POS); check(f'... the code and the caret do not move, nor at the closing by {shut}', p0 == p1 == p2 and p0[0] > 1000 and text(pg) == v0, [p0, p1, p2]); ev(pg, "(edBody.scrollTop = 190 * LH, 0)"); time.sleep(.1)
    check('no console errors', not pg.errs, pg.errs)
    pg.context.close()
done('rail_panel')
