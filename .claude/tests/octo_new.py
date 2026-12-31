# A new file from the tree of folders (js/tools/octo-new.js): the plus at a folder, the big box, a name, Enter — the file is made and opened.
# «корень»: the plus is seen only under the pointer; «листы»: always, at the title of the open folder and nowhere else; a click on it does not fold the folder;
# the keys of the box do not reach the tree; a file that is there is never written over; bad names are not sent; Esc: the box, then the tree; the price at rest.
#   python3 .claude/tests/octo_new.py        (OCTO_SRC=<folder>: another copy of the sources; OCTO_NEW_SHOTS=<folder>: pictures)
from beacon_test import *

LONG = 'a-folder-with-a-very-long-name-' * 4 + 'end'
FILES = {'README.md': '# r\n', 'src/main.ts': 'export const x = 1;\n', 'src/routes.ts': 'x\n', 'src/app/a.ts': 'x\n', 'src/app/ui/b.ts': 'x\n', 'src/lib/z.ts': 'x\n', f'{LONG}/x.ts': 'x\n'}
def rest(pg): waits(pg, '!oc.on || !oc.raf', 'the end of the motion', 10)
def put(pg, path): ev(pg, f"(ocSeek(oc.by.get({path!r})), ocShow('now'))"); rest(pg)
def tree(pg, path=None):
    if not ev(pg, 'oc.on'): key(pg, 'Meta+g', .3)
    if path is not None: put(pg, path)
    rest(pg)
def el(path): return f"[...document.querySelectorAll('.oc-it')].find(e => e.ocN.path === {path!r})"
def rect(pg, path, q=''): return ev(pg, f"(() => {{ const e = {el(path)}, r = (e && {q!r} ? e.querySelector({q!r}) : e)?.getBoundingClientRect(); return r ? [r.left, r.top, r.right, r.bottom] : null; }})()")
def seen(pg, path): return ev(pg, f"(() => {{ const e = {el(path)}?.querySelector('.oc-add'); return !!e && getComputedStyle(e).visibility === 'visible'; }})()")
def over(pg, path): r = rect(pg, path); pg.mouse.move(r[0] + 8, r[1] + 11); time.sleep(.05); return r
def plus(pg, path, dy=0):                                                      # as a hand does: to the name, along it to the plus, a click
    over(pg, path); r = rect(pg, path, '.oc-add'); x, y = (r[0] + r[2]) / 2, (r[1] + r[3]) / 2 + dy; pg.mouse.move(x, y, steps=12); ok = seen(pg, path); pg.mouse.click(x, y); time.sleep(.1); return ok
BOX = "oc.on && !$('ocNew').hidden"
def box(pg): return ev(pg, BOX)
def say(pg): return ev(pg, "$('ocNewErr').textContent")
def val(pg): return ev(pg, "$('ocNewIn').value")
def saves(pg): return ev(pg, "asked.filter(o => o === 'save').length")
def name(pg, s, enter=True): pg.fill('#ocNewIn', s); enter and key(pg, 'Enter', .25)
def made(pg, path): return waits(pg, f"cur && cur.path === {path!r} && !oc.on && $('ocNew').hidden && document.activeElement === ta", 'the new file is open')

BIN = build(os.environ.get('OCTO_SRC') or REPO)
with browser() as br:
    d = project(FILES, git=True); D = lambda p: os.path.join(d, p); body = lambda p: open(D(p)).read()
    srv = start(BIN, d, home=tempfile.mkdtemp(prefix='home-', dir=TMP))
    pg = page(br, srv.url, init="window.__fr = {}; { const f = window.requestAnimationFrame; window.requestAnimationFrame = c => { __fr[c.name] = (__fr[c.name] || 0) + 1; return f.call(window, c); }; }"); ready(pg)
    if not ev(pg, "$('pal').hidden"): key(pg, 'Escape')
    ev(pg, "(() => { const f = window.call; window.asked = []; window.call = function (op, ...a) { asked.push(op); return f.call(this, op, ...a); }; })()")
    open_file(pg, 'src/main.ts')

    # ---- «корень»: the plus ----
    tree(pg, 'src/app'); pg.mouse.move(1300, 200); time.sleep(.1)
    check('«корень»: a plus at every folder and at the project, none at a file', ev(pg, "[...document.querySelectorAll('.oc-it')].every(e => !!e.querySelector('.oc-add') === e.ocN.dir)"))
    check('without the pointer no plus is seen, at the project too', not ev(pg, "[...document.querySelectorAll('.oc-add')].some(e => getComputedStyle(e).visibility === 'visible')"))
    over(pg, 'src/app'); check('under the pointer: the plus of this folder only', seen(pg, 'src/app') and not seen(pg, 'src') and not seen(pg, 'src/lib'))
    a, b = rect(pg, 'src/app'), rect(pg, 'src/app', '.oc-add'); check('it stands right of the name, 22×22, the name is not wider', b[0] - a[2] == 4 and [round(b[2] - b[0]), round(b[3] - b[1])] == [22, 22], [a, b])
    check('the text of the name is the same', ev(pg, f"{el('src/app')}.textContent") == 'app2', ev(pg, f"{el('src/app')}.textContent"))
    ev(pg, "(oc.open.add('src/app'), ocShow('now'))"); rest(pg); o = ev(pg, '[...oc.open].sort()')
    check('from the name to the plus it does not go out; a click opens the box', plus(pg, 'src/app') and box(pg) and ev(pg, "document.activeElement === $('ocNewIn')"))
    check('the folder is not folded, the choice is the same', ev(pg, '[...oc.open].sort()') == o and ev(pg, 'oc.sel.path') == 'src/app', ev(pg, '[...oc.open]'))
    check('the box says where', ev(pg, "$('ocNewDir').textContent").endswith('/src/app'), ev(pg, "$('ocNewDir').textContent"))
    G = ev(pg, "(() => { const r = q => { const b = document.querySelector(q).getBoundingClientRect(); return [b.width, b.height].map(Math.round); }, s = getComputedStyle($('ocNewIn')); return [r('.ocn-box'), r('#ocNewIn')[1], s.fontSize, r('#ocNewGo')]; })()")
    check('it is big: 760 wide, at least 232 high, the field 56, letters 22px, the disk 66×66', G[0][0] == 760 and G[0][1] >= 232 and G[1:] == [56, '22px', [66, 66]], G)
    key(pg, 'Escape', .1); check('Esc closes the box only, the focus is back in the tree', ev(pg, "oc.on && $('ocNew').hidden && document.activeElement === $('ocIn')"))
    check('the lowest pixels of the plus are its own, not of the row under it', plus(pg, 'src/app', 9) and box(pg)); key(pg, 'Escape', .1)
    over(pg, 'src/app'); r = rect(pg, 'src/app'); pg.mouse.click(r[0] + 8, r[1] + 11); time.sleep(.1); rest(pg); check('a click on the name folds the folder, as before', not ev(pg, "oc.open.has('src/app')") and not box(pg))
    key(pg, 'Escape', .1); check('the second Esc closes the tree', not ev(pg, 'oc.on'))
    tree(pg, 'src/app'); pg.keyboard.type('ap'); plus(pg, 'src/app'); s = [box(pg)]
    for _ in range(3): key(pg, 'Escape', .1); s.append(ev(pg, f"[{BOX}, oc.q, oc.on]"))
    check('with letters typed: Esc closes the box, then clears the letters, then the tree', s == [True, [False, 'ap', True], [False, '', True], [False, '', False]], s)

    # ---- the keys of the box, the mouse, the wheel ----
    tree(pg, 'src/app'); plus(pg, 'src/app'); s0 = ev(pg, '[oc.q, oc.sel.path, oc.shows]'); pg.keyboard.type('routes')
    for k in ('ArrowLeft', 'ArrowUp', 'ArrowDown', 'Backspace', 'Tab'): key(pg, k, .03)
    check('letters, arrows, Backspace, Tab: only the field', val(pg) == 'route' and ev(pg, '[oc.q, oc.sel.path, oc.shows]') == s0 and ev(pg, "document.activeElement === $('ocNewIn')"), [val(pg), ev(pg, '[oc.q, oc.sel.path, oc.shows]'), s0])
    r = ev(pg, "(() => { const r = $('ocNewIn').getBoundingClientRect(); return [r.left, r.top, r.right, r.bottom]; })()"); pg.mouse.move(r[0] + 60, r[1] + 28); pg.mouse.down(); pg.mouse.move(r[0] + 5, r[3] + 400, steps=6); pg.mouse.up(); time.sleep(.1)
    check('the name selected by the mouse, released on the ground: the box stays', box(pg) and val(pg) == 'route')
    y = ev(pg, 'oc.scr'); pg.mouse.wheel(0, 300); time.sleep(.2); check('the wheel does not move the tree under the box', ev(pg, 'oc.scr') == y and ev(pg, '!oc.whl'))
    pg.mouse.click(r[0], r[3] + 400); time.sleep(.1); check('a click on the ground closes the box, not the tree', ev(pg, "oc.on && $('ocNew').hidden"))
    plus(pg, 'src/app'); check('opened again: the field is empty', box(pg) and val(pg) == '' and say(pg) == '')
    key(pg, 'Meta+g', .2); check('Cmd+G from the field closes all', ev(pg, "!oc.on && $('ocNew').hidden && document.activeElement === ta"))
    tree(pg, 'src/app'); plus(pg, 'src/app'); key(pg, 'Meta+p', .3); check('Cmd+P: the palette, the box and the tree closed', ev(pg, "!$('pal').hidden && !oc.on && $('ocNew').hidden")); key(pg, 'Escape')

    # ---- bad names: nothing is sent ----
    tree(pg, 'src/app'); plus(pg, 'src/app'); n = saves(pg); res = {}
    for s in ('', '   ', '..', '../x.ts', 'a/../x.ts', './x.ts', '/x.ts', '~/x.ts', 'x/', 'a//b.ts', 'a\\b.ts'): name(pg, s); res[s] = [box(pg), bool(say(pg))]
    check('empty, «..», a slash at the end, a backslash and the like: not sent, the box stays and says so', saves(pg) == n and all(v == [True, bool(k.strip())] for k, v in res.items()), res)
    pg.keyboard.type('q'); check('the next letter takes the message away', say(pg) == '')
    # ---- what is there is not written over ----
    b0 = body('src/routes.ts'); key(pg, 'Escape', .1); plus(pg, 'src'); name(pg, 'routes.ts'); waits(pg, "$('ocNewErr').textContent", 'the answer')
    check('a name that is there: the file is the same, the box says so and stays with the name', body('src/routes.ts') == b0 and box(pg) and 'уже есть' in say(pg) and val(pg) == 'routes.ts' and ev(pg, "document.activeElement === $('ocNewIn')"), [say(pg), box(pg)])
    open(D('src/beside.ts'), 'w').write('made beside\n'); name(pg, 'beside.ts'); waits(pg, "$('ocNewErr').textContent", 'the answer'); check('a file the list does not know yet: the same', body('src/beside.ts') == 'made beside\n' and 'уже есть' in say(pg) and box(pg), say(pg))
    open(D('src/ro.ts'), 'w').write('ro\n'); os.chmod(D('src/ro.ts'), 0o444); name(pg, 'ro.ts'); waits(pg, "$('ocNewErr').textContent", 'the answer'); check('a read-only one: the same', body('src/ro.ts') == 'ro\n' and 'уже есть' in say(pg), say(pg))
    name(pg, 'app'); waits(pg, "$('ocNewErr').textContent", 'the answer'); check('a folder of this name: said, nothing made', 'папка' in say(pg) and os.path.isdir(D('src/app')) and box(pg), say(pg))
    n = saves(pg); name(pg, 'main.ts'); check('a file that is open in a tab: said at once', saves(pg) == n and 'уже есть' in say(pg) and body('src/main.ts') == FILES['src/main.ts'], say(pg))
    # ---- no connection ----
    ev(pg, "(window.__call = window.call, window.call = (op, ...a) => op === 'save' ? Promise.reject(new Error('offline')) : __call(op, ...a), 0)"); name(pg, 'far.ts')
    check('no connection: said, the name stays', box(pg) and 'нет связи' in say(pg) and val(pg) == 'far.ts', say(pg)); ev(pg, '(window.call = __call, 0)')

    # ---- Enter makes and opens ----
    n = saves(pg); pg.fill('#ocNewIn', 'fresh.ts'); ev(pg, "(() => { for (let i = 0; i < 2; i++) $('ocNewIn').dispatchEvent(new KeyboardEvent('keydown', { key: 'Enter', bubbles: true, cancelable: true })); })()")
    check('Enter: the file is open, the tree closed, the focus in the code', made(pg, 'src/fresh.ts')); check('it is on the disk, empty', os.path.isfile(D('src/fresh.ts')) and body('src/fresh.ts') == '' and text(pg) == '')
    check('two Enters: one save', saves(pg) == n + 1, saves(pg) - n)
    check('the list knows it, the radar marks it new', waits(pg, "fileList.includes('src/fresh.ts')", 'the list') and waits(pg, "rd.chg.some(f => f.path === 'src/fresh.ts')", 'the radar', 15))
    tree(pg); check('Cmd+G again: the new file is chosen', ev(pg, 'oc.sel.path') == 'src/fresh.ts' and rect(pg, 'src/fresh.ts'), ev(pg, 'oc.sel.path'))
    plus(pg, 'src/lib'); name(pg, 'deep/er/b.ts'); check('«a/b.ts» makes the folders', made(pg, 'src/lib/deep/er/b.ts') and body('src/lib/deep/er/b.ts') == '')
    tree(pg, 'src'); plus(pg, ''); check('the plus of the project: in its root', ev(pg, "$('ocNewDir').textContent") == ev(pg, 'oc.root.name')); name(pg, '  top.md ', False); pg.click('#ocNewGo'); check('a click on the disk does the same; spaces round the name are dropped', made(pg, 'top.md') and body('top.md') == '')

    # ---- Esc before the answer ----
    ev(pg, "(window.__call = window.call, window.call = (op, ...a) => { const r = __call(op, ...a); return op === 'save' ? new Promise(ok => window.gate = ok).then(() => r) : r; }, 0)"); tree(pg, 'src'); plus(pg, 'src'); name(pg, 'late.ts'); key(pg, 'Escape', .1); ev(pg, '(gate(), window.call = __call, 0)')
    check('Esc before the answer: made, not opened, the open tree shows it', waits(pg, "oc.on && oc.by.has('src/late.ts')", 'the list') and ev(pg, 'cur.path') == 'top.md' and not box(pg)); key(pg, 'Escape', .1)

    # ---- «листы» ----
    tree(pg, 'src/app/a.ts'); pg.click('#ocNav [data-v=sheets]'); rest(pg); pg.mouse.move(1400, 100); time.sleep(.1)
    check('«листы»: one plus, at the title of the open folder, seen without the pointer', ev(pg, "[...document.querySelectorAll('.oc-add')].map(e => [e.parentNode.ocN.path, getComputedStyle(e).visibility])") == [['src/app', 'visible']], ev(pg, "document.querySelectorAll('.oc-add').length"))
    shot(pg, 'OCTO_NEW_SHOTS', 'sheets.png'); s0 = ev(pg, 'oc.dir.path'); plus(pg, 'src/app'); check('a click opens the same box, the sheet stays', box(pg) and ev(pg, 'oc.dir.path') == s0 and ev(pg, "$('ocNewDir').textContent").endswith('/src/app'))
    name(pg, 'c.ts'); check('Enter: made and opened', made(pg, 'src/app/c.ts') and body('src/app/c.ts') == '')
    tree(pg, f'{LONG}/x.ts'); a = rect(pg, LONG, '.oc-add'); b = ev(pg, "(() => { const s = [...OC_SHEETS.pl.values()].find(s => !s.b), h = $('oc').getBoundingClientRect(); return h.left + s.at[0] + 40 + OC_SHEETS.w; })()"); check('a long title: the plus stays on the sheet', a and a[2] < b - 8, [a, b])

    # ---- the price at rest; the light themes ----
    plus(pg, LONG); rest(pg); time.sleep(.4); ev(pg, """(() => { window.__tm = []; for (const k of ['setTimeout', 'setInterval']) { const f = window[k]; window[k] = (c, ...a) => { __tm.push(String(new Error().stack)); return f(c, ...a); }; } })()"""); ev(pg, '__fr = {}'); dr = ev(pg, 'oc.draws'); time.sleep(2)
    check('the box open and at rest, 2 s: no frame, no picture, no timer of the tree', box(pg) and not ev(pg, '__fr').get('ocFrame') and ev(pg, 'oc.draws') == dr and not ev(pg, "__tm.filter(s => /octo/.test(s)).length") and not ev(pg, "$('ocNew').getAnimations({ subtree: true }).filter(a => a.playState === 'running').length"), [ev(pg, '__fr'), ev(pg, '__tm.length')])
    pg.fill('#ocNewIn', 'name.ts')
    for n in ('пыль', 'закат', 'штукатурка', 'оригами'):
        ev(pg, f"(setTheme(THEMES.findIndex(t => t[0] === '{n}')), ocFresh(), $('ocNewIn').focus())"); time.sleep(.5)
        c = ev(pg, "(() => { const y = s => { const c = s.match(/[\\d.]+/g); return .213 * c[0] + .715 * c[1] + .072 * c[2]; }, b = getComputedStyle(document.querySelector('.ocn-box')), f = getComputedStyle($('ocNewIn')), g = getComputedStyle($('ocNewDir')); return [y(b.backgroundColor), y(f.color), y(g.color)].map(Math.round); })()")
        check(f'«{n}»: a light box, dark letters', box(pg) and c[0] > 200 and c[1] < 90 and c[2] < 140, c); shot(pg, 'OCTO_NEW_SHOTS', n + '.png')
    ev(pg, 'setTheme(0)'); ev(pg, 'ocClose(true)'); ev(pg, "lsSet('beacon-tree', 'root')"); check('closed with the tree', ev(pg, "$('ocNew').hidden"))
    check('no page errors', not pg.errs, pg.errs); pg.context.close(); stop(srv)
done('octo_new')
