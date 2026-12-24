# «минимап», step 2 of the function rail: the panel with the tree of the file's blocks. The menu item shows and hides it and is kept after a reload;
# Cmd+B (Ctrl+B on Windows) does the same and types nothing; the red button hides only the panel (the dimming stays); the rows are the blocks with
# their line numbers, nested ones further in; the block of the caret is marked and kept in view; a click goes to the function and back to the code;
# a function typed in appears; below the code in the two smaller views (not over the menu), on the left in the full-window view with the code moved
# right (the caret stays on its column); no panel for a .md file; it works with «подсветка» off.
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
MANY = ''.join(f'function g{i}(x) {{\n  return x + {i};\n}}\n' for i in range(120))
FILES = {'orders.ts': LONG, 'few.ts': FEW, 'many.ts': MANY, 'notes.md': '# notes\nfunction a() {\n  x\n}\n'}
ROWS = "Array.from(document.querySelectorAll('#railRows .rp-it')).map(e => [e.querySelector('.nm').textContent, +e.querySelector('.ln').textContent, +e.dataset.d])"
LIST = "RAIL.list.map(o => [o.name, o.a + 1, o.d])"
SHOWN = "(e => !e.hidden && e.getBoundingClientRect().height > 0)($('rail'))"
CURROW = "(document.querySelector('#railRows .rp-it.cur .nm') || {}).textContent || ''"
INVIEW = "(() => { const r = document.querySelector('#railRows .rp-it.cur'), l = $('railList'); if (!r) return false; const a = r.getBoundingClientRect(), b = l.getBoundingClientRect(); return a.top >= b.top - 1 && a.bottom <= b.bottom + 1; })()"
RECT = "(e => { const r = e.getBoundingClientRect(); return [r.left, r.top, r.right, r.bottom]; })"
CAP = "(d => { d.style.cssText = 'position:absolute;height:var(--cap)'; $('rail').appendChild(d); const h = d.getBoundingClientRect().height; d.remove(); return h; })(document.createElement('div'))"   # the old limit
def at(pg, line, col=6): ev(pg, f"ta.focus(); ta.setSelectionRange(starts[{line}] + {col}, starts[{line}] + {col}); draw()")
def apart(a, b): return a[2] <= b[0] or b[2] <= a[0] or a[3] <= b[1] or b[3] <= a[1]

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
    # the normal view: below the code, over the radar, the menu and the tabs free
    pr, sr = ev(pg, RECT + "($('rail'))"), ev(pg, RECT + "($('side'))")
    check('normal view: the panel in the lower part, apart from the left menu', pr[1] > ev(pg, "innerHeight") * .45 and apart(pr, sr), [pr, sr])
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
    pg.click("#railRows .rp-it:nth-child(5)")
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
    pr, sr = ev(pg, RECT + "($('rail'))"), ev(pg, RECT + "($('side'))")
    check('back to the normal view: below again, apart from the menu', pr[1] > ev(pg, "innerHeight") * .45 and apart(pr, sr) and not ev(pg, "document.documentElement.classList.contains('edfull')"), [pr, sr])
    open_file(pg, 'many.ts'); wait(pg, f"{SHOWN} && RAIL.list.length === 120", 'many normal'); pm = ev(pg, RECT + "($('rail'))")
    check('normal view, 120 functions: no taller than before, the same bottom, scrolled', pm[3] - pm[1] <= ev(pg, CAP) + 1 and pm[1] > ev(pg, "innerHeight") * .45
          and ev(pg, "$('railList').scrollHeight > $('railList').clientHeight"), pm)
    open_file(pg, 'few.ts'); wait(pg, f"{SHOWN} && RAIL.list.length === 5", 'few normal'); pf = ev(pg, RECT + "($('rail'))")
    check('normal view, 5 functions: lower, grows up from the same bottom', pf[3] - pf[1] < pm[3] - pm[1] and abs(pf[3] - pm[3]) < 1, [pf, pm])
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
