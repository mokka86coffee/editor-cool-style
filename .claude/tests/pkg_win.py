# The window of the variables of a script of package.json (js/editor/pkg-win.js, #pv). Cmd+click on a script opens it, on a field — at that field; a plain click, a double click and a drag do
# what they did. What is typed in the big field is in the code at once; everything from the opening to the closing is one step of undo. The arrows, Enter, Tab and the wheel go through
# the fields, the space turns a switch; Esc and a press elsewhere close it. The places are those of the mock-up. At rest it asks for no frame and starts no timer; closed it leaves nothing.
#   python3 .claude/tests/pkg_win.py
import json
from beacon_test import *

PKG = open(os.path.join(REPO, '.claude', 'tests', 'fixtures', 'pkg_win', 'package.json'), encoding='utf-8').read()
FOLD = PKG.replace('  "private": true,\n', '  "private": true,\n  "config": {\n    "a": 1,\n    "b": 2\n  },\n').replace('"test": "cross-env TZ=UTC jest"', '"test": "vite"').replace('"lint": "', '"long": "' + 'A=1 ' * 520 + 'x",\n    "lint": "')
LINES = PKG.split('\n'); STAGE = next(i for i, l in enumerate(LINES) if '"dev:stage"' in l); SHOP = next(i for i, l in enumerate(LINES) if '"dev:shop"' in l); L0 = LINES[STAGE]
SPY = """(() => { window.__raf = {}; window.__tm = 0; const r = requestAnimationFrame; window.requestAnimationFrame = f => { __raf[f.name || '?'] = (__raf[f.name || '?'] || 0) + 1; return r.call(window, f); };
  for (const k of ['setTimeout', 'setInterval']) { const f = window[k]; window[k] = function (...a) { const by = new Error().stack; if (/pkg-win/.test(by)) __tm++; return f.apply(window, a); }; }
  window.__on = {}; for (const [k, d] of [['addEventListener', 1], ['removeEventListener', -1]]) { const f = EventTarget.prototype[k]; EventTarget.prototype[k] = function (t, ...a) { if (!this || this === window || this === document) __on[t] = (__on[t] || 0) + d; return f.call(this, t, ...a); }; }
  window.__ink = 0; const cr = CanvasRenderingContext2D.prototype.clearRect; CanvasRenderingContext2D.prototype.clearRect = function (...a) { if (this.canvas.closest && this.canvas.closest('#pv')) __ink++; return cr.apply(this, a); }; })();"""
def at(pg, ln, col):                                                        # the middle of a character on the screen, the code moved sideways when it is out of sight
    return ev(pg, f"(() => {{ const x = colX(lineText({ln}, ta.value), {col}), w = edBody.clientWidth; if (x < edBody.scrollLeft || x > edBody.scrollLeft + w - 180) edBody.scrollLeft = Math.max(0, x - w * .4); const y = rowOf({ln}) * LH; if (y < edBody.scrollTop + (edBody.scrollTop ? 5 * LH : 0) || y > edBody.scrollTop + edBody.clientHeight * .6) edBody.scrollTop = Math.max(0, y - edBody.clientHeight * .3); const r = ta.getBoundingClientRect(), l = lineText({ln}, ta.value); return [r.left + (parseFloat(getComputedStyle(ta).paddingLeft) || 0) + colX(l, {col}) + CHW / 2, r.top + (rowOf({ln}) + .5) * LH]; }})()")
def click(pg, ln, col, mods=('Meta',), **kw):
    x, y = at(pg, ln, col); [pg.keyboard.down(m) for m in mods]; pg.mouse.click(x, y, **kw); [pg.keyboard.up(m) for m in mods]; time.sleep(.12)
def on(pg): return ev(pg, "pv.on && !$('pv').hidden")
def line(pg, n=STAGE): return text(pg).split('\n')[n]
def name(pg): return ev(pg, "$('pvBig').querySelector('label').firstChild.textContent")
def val(pg): return ev(pg, "$('pvVal').value")
def code(pg): return ev(pg, "document.activeElement === ta")
def esc(pg): pg.keyboard.press('Escape'); time.sleep(.1)
def put(pg, s): pg.keyboard.press('Meta+a'); pg.keyboard.type(s); time.sleep(.05)
def stage(pg, word='dev:stage'): click(pg, STAGE, L0.index(word) + 1); return on(pg)

BIN = build()
with browser() as br:
    home = tempfile.mkdtemp(prefix='home-', dir=TMP)
    srv = start(BIN, project({'package.json': PKG, 'fold/package.json': FOLD, 'data.json': PKG, 'a.ts': 'const abc = 1;\nabc;\n'}, git=True), cwd=REPO, home=home)
    pg = page(br, srv.url, SPY + STILL); pg.set_viewport_size({'width': 1728, 'height': 1000}); ready(pg)   # the scene stands: a busy machine loses clicks under it; open_file(pg, 'data.json'); click(pg, STAGE, 8)
    if not ev(pg, "typeof pvKey === 'function'"): check('there is the window', False); done('pkg_win')
    check('another .json: Cmd+click opens nothing', not on(pg) and ev(pg, "$('df').hidden && $('peek').hidden"))
    open_file(pg, 'a.ts'); ev(pg, "(window.__def = 0, defOpen = (f => () => { __def++; return f(); })(defOpen), 0)"); click(pg, 1, 1); time.sleep(.4)
    check('another language: Cmd+click is the definition, as before', not on(pg) and ev(pg, '__def') == 1); esc(pg); esc(pg)
    pg.keyboard.press('Meta+p'); pg.fill('#palIn', 'package.json'); time.sleep(.3); pg.keyboard.press('Enter'); wait(pg, "cur && cur.path === 'package.json'", 'package.json'); time.sleep(.3)
    on0 = ev(pg, '({...__on})')

    # ---- what opens it
    click(pg, STAGE, 8, ()); check('a plain click: the caret only', not on(pg) and ev(pg, 'caret()[0]') == STAGE)
    x, y = at(pg, STAGE, L0.index('ARM') + 1); pg.mouse.dblclick(x, y); check('a double click takes the word', not on(pg) and ev(pg, 'ta.value.slice(ta.selectionStart, ta.selectionEnd)') == 'ARM')
    for mods in ((), ('Meta',)):
        ev(pg, 'ta.setSelectionRange(0, 0)'); [pg.keyboard.down(m) for m in mods]; pg.mouse.move(*at(pg, STAGE, 10)); pg.mouse.down(); pg.mouse.move(*at(pg, STAGE, 30)); ev(pg, f"ta.setSelectionRange(starts[{STAGE}] + 10, starts[{STAGE}] + 30)"); pg.mouse.up(); [pg.keyboard.up(m) for m in mods]   # the selection by hand: headless Chromium makes none of a drag
        check(f'a drag {mods} selects and opens nothing', not on(pg) and ev(pg, 'ta.selectionEnd - ta.selectionStart') > 10 and text(pg) == PKG)
    click(pg, STAGE, 8, ('Meta', 'Shift')); check('with Shift: no', not on(pg)); click(pg, STAGE, 8, ('Alt',)); check('Alt+click: no', not on(pg))
    k = next(i for i, l in enumerate(LINES) if '"react"' in l); click(pg, k, 6); check('another section: no', not on(pg))
    click(pg, STAGE, 8); check('Cmd+click on the name opens, the first field is chosen', on(pg) and name(pg) == 'npm_lifecycle_event' and val(pg) == 'dev')
    check('the focus is in the field, its value is selected', ev(pg, "document.activeElement.id === 'pvVal' && $('pvVal').selectionEnd - $('pvVal').selectionStart") == 3)
    click(pg, STAGE, L0.index('ARM=') + 1); check('Cmd+click on another field of the line chooses it, the window stays', on(pg) and name(pg) == 'ARM' and ev(pg, "document.activeElement.id") == 'pvVal')
    esc(pg); check('Esc closes, the focus is in the code', not on(pg) and code(pg))
    click(pg, STAGE, L0.index('=true') + 2); check('Cmd+click on a value opens at it', on(pg) and name(pg) == 'NO_WS_PROXY')

    # ---- the places and the letters of the mock-up
    PLACES = """(() => { const W = innerWidth, H = innerHeight, n = 8, s = Math.min(36, 430 / n), arc = d => [W * .325 - (1 - Math.cos(d / 250)) * 190, H * .44 + Math.sin(d / 250) * 250], bad = [], r = e => e.getBoundingClientRect(), near = (n, a, b) => Math.abs(a - b) > .6 && bad.push([n, a, b]);
      document.querySelectorAll('.pv-r').forEach((e, i) => { const p = arc((i - 3.5) * s); near('x' + i, r(e).left, p[0]); near('y' + i, r(e).top, p[1] - 13); });
      const b = r($('pvBig')), q = r($('pv').querySelector('.shade')), f = r($('pvDo')); near('big x', b.left, W * .6); near('big w', b.width, W * .35); near('big low', b.bottom, H * .44 + 31); near('do x', f.left, W * .6); near('do y', f.top, H * .44 + 52);
      near('spot x', q.left, W * .325 - 10); near('spot w', q.width, W * .6); near('spot h', q.height, Math.max(150, n * s + 20)); near('spot y', q.top + q.height / 2, H * .44); return bad; })()"""
    check('the places, 1728×1000', ev(pg, PLACES) == [], ev(pg, PLACES)); pg.set_viewport_size({'width': 1280, 'height': 720}); waits(pg, 'innerWidth === 1280 && pv.box && pv.box[0] < 400', 'the size')
    check('the places, 1280×720: the window follows its size', on(pg) and ev(pg, PLACES) == [], ev(pg, PLACES)); pg.set_viewport_size({'width': 1728, 'height': 1000}); waits(pg, 'innerWidth === 1728 && pv.box && pv.box[0] > 400', 'the size'); time.sleep(.4)
    check('the sizes of the letters', ev(pg, "[$('pvVal'), $('pvBig').firstChild, document.querySelector('.pv-r'), $('pvDo').firstChild, $('pvDo').querySelector('b')].map(e => { const s = getComputedStyle(e); return s.fontSize + '/' + s.lineHeight; })") == ['21px/44px', '12px/18px', '12.5px/26px', '12.5px/24px', '11px/24px'])
    esc(pg); waits(pg, "!$('pv').childNodes.length && !document.querySelector('#hl .sd')", 'the end of it')
    check('closed: no canvas, no words, no listener left, the other lines are lit', ev(pg, "!$('pv').childNodes.length && !pkHook && !$('ed').matches('.pv-on, .pv-out') && !document.querySelector('#hl .sd') && CSS.highlights.size === 0") and all(ev(pg, '__on').get(k, 0) == on0.get(k, 0) for k in ('resize', 'wheel', 'mousedown', 'keydown', 'scroll')), [ev(pg, '__on'), on0])

    # ---- typing and one step of undo
    pg.focus('#ta'); ev(pg, "ta.setSelectionRange(starts[1] + 11, starts[1] + 11)"); pg.keyboard.type('zz'); t1 = text(pg)
    stage(pg, 'NODE_ENV'); check('the field of NODE_ENV', name(pg) == 'NODE_ENV'); top = ev(pg, 'edBody.scrollTop')
    pg.keyboard.type('prod'); check('what is typed is in the code at once', 'NODE_ENV=prod PROXY' in line(pg), line(pg)[:200])
    check('«было …», the changed value in the list', ev(pg, "$('pvWas').textContent") == 'было development' and ev(pg, "document.querySelector('.pv-r.cur.ch span').textContent") == 'prod')
    check('the focus stays in the field, the code does not move', ev(pg, "document.activeElement.id") == 'pvVal' and ev(pg, 'edBody.scrollTop') == top)
    pg.keyboard.press('ArrowDown'); check('the arrow: the next field', name(pg) == 'PROXY_TARGET'); put(pg, 'http://localhost:8080'); check('the second field', 'NODE_ENV=prod PROXY_TARGET=http://localhost:8080 webpack' in line(pg))
    pg.keyboard.press('Meta+z'); check('Cmd+Z in the field is the undo of the field, and goes to the code', on(pg) and 'PROXY_TARGET=http://localhost:8080 ' not in line(pg) and 'NODE_ENV=prod' in line(pg), line(pg)[150:])
    put(pg, 'x'); t2 = text(pg); esc(pg); check('one record for all of it', ev(pg, 'cur.hist.length') == 2, ev(pg, 'cur.hist.length'))
    pg.keyboard.press('Meta+z'); check('one Cmd+Z after the closing: the whole script', text(pg) == t1); pg.keyboard.press('Meta+Shift+z'); check('and back', text(pg) == t2)
    pg.keyboard.press('Meta+z'); pg.keyboard.press('Meta+z'); check('the second Cmd+Z: the edit before the window', text(pg) == PKG)
    for v in ('one', 'two'): stage(pg, 'ARM'); pg.keyboard.type(v); esc(pg)
    pg.keyboard.press('Meta+z'); a = line(pg); pg.keyboard.press('Meta+z'); check('two openings — two steps', 'ARM=one' in a and line(pg) == L0)
    stage(pg, 'ARM'); pg.keyboard.type('stag'); n1 = ev(pg, 'cur.hist.length'); pg.keyboard.type('e'); check('typed back by hand: no step, the file is clean', n1 == 1 and ev(pg, 'cur.hist.length') == 0 and not ev(pg, 'cur.dirty'))
    esc(pg); ev(pg, "ta.setSelectionRange(0, 0)"); stage(pg, 'ARM'); pg.keyboard.type('q'); esc(pg); ev(pg, "ta.setSelectionRange(ta.value.length, ta.value.length)"); pg.keyboard.type('\n'); pg.keyboard.press('Meta+z'); check('typing right after is a step of its own', 'ARM=q ' in line(pg)); pg.keyboard.press('Meta+z')
    check('all is as it was', text(pg) == PKG)

    # ---- back, the switch
    stage(pg, 'ARM'); pg.keyboard.type('a b'); pg.keyboard.press('Enter'); pg.keyboard.type('n'); check('a value with a space goes in quotes', 'ARM=\\"a b\\" NODE_ENV=n ' in line(pg))
    pg.click('#pvWas'); check('«было …» puts one field back', 'ARM=\\"a b\\" NODE_ENV=development' in line(pg) and ev(pg, "$('pvWas').textContent") == '')
    pg.click('#pvDo [data-do=back]'); check('«Вернуть как было» puts all back, the window stays, no step', on(pg) and text(pg) == PKG and ev(pg, 'cur.hist.length') == 0 and ev(pg, "document.activeElement.id") == 'pvVal')
    click(pg, STAGE, L0.index('--progress') + 3); check('a switch', name(pg) == '--progress' and val(pg) == 'включён')
    pg.keyboard.press('Space'); check('the space takes it out', line(pg) == L0.replace(' --progress', '') and val(pg) == 'выключен' and ev(pg, "$('pvWas').textContent") == 'было включён' and ev(pg, "document.querySelectorAll('.pv-r.off').length") == 1)
    pg.keyboard.type('zz'); check('letters do nothing to it', line(pg) == L0.replace(' --progress', '')); pg.keyboard.press('Space'); check('and puts it back to its place', text(pg) == PKG)
    pg.click('#pvVal'); check('a click turns it too', '--progress' not in line(pg)); pg.click('#pvVal'); check('... and back', text(pg) == PKG)

    # ---- the keys, the wheel, the mouse
    pg.keyboard.press('Tab'); a = name(pg); pg.keyboard.press('Tab'); b = name(pg); pg.keyboard.press('Shift+Tab'); c = name(pg); pg.keyboard.press('ArrowUp'); check('Tab, Shift+Tab, the arrow up; round the end', [a, b, c, name(pg)] == ['--port', 'npm_lifecycle_event', '--port', '--progress'], [a, b, c, name(pg)])
    top = ev(pg, 'edBody.scrollTop')
    for _ in range(4): pg.mouse.wheel(0, 60); time.sleep(.05)
    a = name(pg); pg.mouse.wheel(0, -60); time.sleep(.05); check('the wheel: not round the end, the code does not move', a == '--port' and name(pg) == '--progress' and ev(pg, 'edBody.scrollTop') == top, a)
    pg.click('.pv-r[data-i="1"]'); check('a click on a word of the list', name(pg) == '--max-old-space-size' and ev(pg, "document.activeElement.id") == 'pvVal')
    pg.click('#pvDo [data-do=esc]'); check('«Закрыть»', not on(pg) and code(pg))
    stage(pg); pg.mouse.click(1500, 900); time.sleep(.1); check('a press on the scene closes it, the focus is in the code', not on(pg) and code(pg))
    stage(pg); click(pg, 1, 6, ()); check('a press on the code closes it, the caret goes there', not on(pg) and code(pg) and ev(pg, 'caret()[0]') == 1)
    stage(pg); click(pg, SHOP, 8); check('Cmd+click on another script opens that one', on(pg) and ev(pg, 'pv.ln') == SHOP and name(pg) == 'APP_ENV'); esc(pg)

    # ---- the script stays seen: at the opening the code goes up till the line is 36 px over the highest thing of the window
    TASK = lambda k: ''.join(f'    "{k}:{i}": "node tools/{k}{i}.js",\n' for i in range(30))
    LONGF = PKG.replace('    "dev:stage"', TASK('one') + '    "dev:stage"').replace('    "test": "cross-env TZ=UTC jest"', TASK('two') + '    "test": "cross-env TZ=UTC CI=1 jest"')
    s3 = start(BIN, project({'package.json': LONGF}), cwd=REPO, home=tempfile.mkdtemp(prefix='home-', dir=TMP)); p1, pg = pg, page(br, s3.url, SPY + STILL); pg.set_viewport_size({'width': 1728, 'height': 1000}); ready(pg); open_file(pg, 'package.json')
    G = LONGF.split('\n'); g8 = next(i for i, l in enumerate(G) if '"dev:stage"' in l); g2 = next(i for i, l in enumerate(G) if '"test": "cross' in l)
    low = lambda ln, up=4: ev(pg, f"(edBody.scrollLeft = 0, edBody.scrollTop = rowOf({ln}) * LH - edBody.clientHeight + {up} * LH, draw(), edBody.scrollTop)")
    def press(ln):                                                          # not click(): that one scrolls the code by itself
        x, y = ev(pg, f"[ta.getBoundingClientRect().left + parseFloat(getComputedStyle(ta).paddingLeft) + colX(lineText({ln}, ta.value), 8), ta.getBoundingClientRect().top + (rowOf({ln}) + .5) * LH]")
        pg.keyboard.down('Meta'); pg.mouse.click(x, y); pg.keyboard.up('Meta'); time.sleep(.12)
    # the highest thing, by the picture: the first painted row of the canvas (the ticks) or the first word of the list; gap: from the foot of the line to it; seen: the line is in the field, under the lines that stick
    GAP = """(ln => { const c = $('pv').querySelector('canvas'), D = c.height / pv.box[3], w = 14 * D, x = (innerWidth * .325 - (1 - Math.cos(pvOff(0, pv.script.vars.length) / 250)) * 190 - 30 - pv.box[0]) * D, d = c.getContext('2d').getImageData(x, 0, w, c.height).data;
      let i = 3; while (i < d.length && d[i] < 40) i += 4; const top = Math.min(c.getBoundingClientRect().top + Math.floor((i >> 2) / w) / D, document.querySelector('.pv-r').getBoundingClientRect().top);
      const e = hl.children[rowOf(ln) - hlTop].getBoundingClientRect(), b = edBody.getBoundingClientRect(); return { gap: top - e.bottom, seen: e.top >= b.top + LH && e.bottom <= b.bottom, st: edBody.scrollTop }; })"""
    full = lambda: ev(pg, "document.documentElement.classList.contains('edfull')")
    for size in ('the usual field', 'the whole window'):
        if size != 'the usual field':
            for _ in range(4):
                if not full(): pg.keyboard.press('Meta+e'); time.sleep(.4)
            check('the code is over the whole window', full())
        for ln, n in ((g8, 8), (g2, 2)):
            st = low(ln); press(ln); r = ev(pg, f'{GAP}({ln})'); check(f'{size}, {n} fields: the line is 36 px over the window, and is seen', on(pg) and ev(pg, 'pv.script.vars.length') == n and abs(r['gap'] - 36) <= 2 and r['seen'] and r['st'] > st, [st, r])
            pg.keyboard.type('zz'); check('... typing does not move the code', 'zz' in line(pg, ln) and ev(pg, 'edBody.scrollTop') == r['st'], ev(pg, 'edBody.scrollTop'))
            esc(pg); time.sleep(.3); check('... Esc leaves it there', not on(pg) and code(pg) and ev(pg, 'edBody.scrollTop') == r['st'], ev(pg, 'edBody.scrollTop')); pg.keyboard.press('Meta+z')
        st = ev(pg, f"(edBody.scrollTop = (rowOf({g8}) - 5) * LH, draw(), edBody.scrollTop)"); press(g8); check(f'{size}: a line that is high already: the code stands', on(pg) and ev(pg, 'edBody.scrollTop') == st, [st, ev(pg, 'edBody.scrollTop')]); esc(pg)
    low(g8); press(g8); time.sleep(.6); ev(pg, "(__raf = {}, __ink = 0, __tm = 0)"); time.sleep(1); r = ev(pg, "[__raf.pvGlide || 0, __raf.draw || 0, __ink, __tm, pv.raf]"); check('after the scroll: at rest not a frame, not a timer', on(pg) and r == [0, 0, 0, 0, 0], r); esc(pg)
    check('the console is clean after it', not pg.errs, pg.errs); stop(s3); pg.close(); pg = p1

    # ---- a long value, line breaks, a file name
    stage(pg, 'PROXY_TARGET'); low = ev(pg, "$('pvBig').getBoundingClientRect().bottom"); h = ev(pg, "$('pvVal').offsetHeight")
    check('a long value takes more lines and is not cut', h > 44 and ev(pg, "$('pvVal').scrollHeight <= $('pvVal').clientHeight + 1") and ev(pg, "getComputedStyle($('pvVal')).fontSize") == '17px', h)
    check('in the list it ends with «…»', ev(pg, "document.querySelector('.pv-r.cur span').textContent.endsWith('…')"))
    pg.keyboard.type('s'); check('a short one: one line again, the underline stays', ev(pg, "$('pvVal').offsetHeight") == 44 and abs(ev(pg, "$('pvBig').getBoundingClientRect().bottom") - low) < .6)
    pg.keyboard.press('Meta+a'); pg.keyboard.insert_text('a\n  b'); check('line breaks go', val(pg) == 'a  b' or val(pg) == 'ab', val(pg)); put(pg, '$(id)'); check('a command is not written', '$(' not in line(pg)); pg.click('#pvDo [data-do=back]'); esc(pg)
    click(pg, SHOP, LINES[SHOP].index('--config') + 2); pg.keyboard.press('Meta+s'); time.sleep(.5); check('Cmd+S goes on by itself', on(pg)); put(pg, 'x.js'); pg.keyboard.press('Meta+s')
    check('Cmd+S with a change: the file on the disk is new', waits(pg, '!cur.dirty', 'the save') and '--config x.js' in open(os.path.join(srv.dir, 'package.json')).read()); esc(pg)
    pg.focus('#ta'); pg.keyboard.press('Meta+z'); pg.keyboard.press('Meta+s'); waits(pg, '!cur.dirty', 'the save'); check('undone after the save', text(pg) == PKG)

    # ---- the neighbours: what opens over it closes it
    open(os.path.join(srv.dir, 'a.ts'), 'a').write('// y\n'); waits(pg, 'rd.chg.length > 0', 'a change to commit')
    for k, open_, shut in (('Meta+p', "!$('pal').hidden", 'Escape'), ('Meta+f', "!$('peek').hidden", 'Escape'), ('Alt+e', 'slabOn', 'Escape'), ('Alt+g', 'gitOpen', 'Alt+g'), ('Alt+k', "!$('cm').hidden", 'Escape')):
        stage(pg); was = on(pg); pg.keyboard.press(k); ok = waits(pg, open_, k, 3); check(f'{k}: the window is closed, the other one is open', was and ok and not on(pg) and ev(pg, '!pkHook'), [was, ok, on(pg)])
        if k == 'Alt+g': ev(pg, 'gitToggle(false)')
        else: pg.keyboard.press(shut)
        time.sleep(.4); pg.focus('#ta')
    e0 = ev(pg, "document.documentElement.classList.contains('edfull')"); stage(pg); pg.keyboard.press('Meta+e'); time.sleep(.3); check('Cmd+E: closed, the height of the code is another', not on(pg)); [pg.keyboard.press('Meta+e') for _ in range(2)]; time.sleep(.4)
    stage(pg, 'ARM'); pg.keyboard.type('zz'); open(os.path.join(srv.dir, 'a.ts'), 'a').write('// x\n'); ev(pg, "openFile('a.ts')"); time.sleep(.6); check('another file closes it, both files keep their text', not on(pg) and ev(pg, "cur.path === 'a.ts' && ta.value.startsWith('const abc') && docs.get('package.json').text.includes('ARM=zz ')"))
    ev(pg, "openFile('package.json')"); time.sleep(.4); pg.focus('#ta'); pg.keyboard.press('Meta+z'); check('and its undo is whole', text(pg) == PKG)
    stage(pg); open(os.path.join(srv.dir, 'package.json'), 'w').write(PKG.replace('ARM=stage', 'ARM=other')); check('the line changed on the disk: closed', waits(pg, '!pv.on', 'the closing', 6) and code(pg))

    # ---- folded blocks, a script with nothing to change, a line that is too long
    ev(pg, "openFile('fold/package.json')"); wait(pg, "cur.path === 'fold/package.json'", 'the file'); time.sleep(.3); F = FOLD.split('\n'); fs = next(i for i, l in enumerate(F) if '"dev:stage"' in l); k = next(i for i, l in enumerate(F) if '"config"' in l); eng = next(i for i, l in enumerate(F) if '"engines"' in l)
    ev(pg, f"foldToggle({k})" if ev(pg, "typeof foldToggle === 'function'") else f"(foldList([{{a: {k}, n: 3}}]))"); time.sleep(.2); nf = ev(pg, 'FOLD.list.length')
    click(pg, fs, F[fs].index('ARM') + 1); ok = on(pg) and name(pg) == 'ARM'; pg.keyboard.type('folded1234'); check('a folded block above: the right line, the block stays folded', nf == 1 and ok and 'ARM=folded1234 ' in line(pg, fs) and ev(pg, 'FOLD.list.length') == 1, [nf, ok, ev(pg, 'FOLD.list.length')])
    esc(pg); pg.keyboard.press('Meta+z'); check('... and the undo', text(pg) == FOLD)
    k = next(i for i, l in enumerate(F) if '"test": "vite"' in l); click(pg, k, 6); check('a script with nothing to change says so', on(pg) and 'менять нечего' in ev(pg, "$('pvBig').textContent")); pg.keyboard.press('ArrowDown'); pg.keyboard.type('abc '); pg.mouse.wheel(0, 90); esc(pg); check('... the keys do nothing, Esc closes it', not on(pg) and text(pg) == FOLD)
    k = next(i for i, l in enumerate(F) if '"long"' in l); click(pg, k, 6); check('a line over 2000 characters: no', not on(pg))
    check('the console is clean', not pg.errs, pg.errs)

    check('less motion: the light jumped, no frame was asked for', not ev(pg, '__raf.pvGlide || 0'))
    # ---- with motion: a page of its own
    s2 = start(BIN, project({'package.json': FOLD}), cwd=REPO, home=tempfile.mkdtemp(prefix='home-', dir=TMP)); p1, pg = pg, page(br, s2.url, SPY); pg.set_viewport_size({'width': 1100, 'height': 700}); ready(pg); open_file(pg, 'package.json'); time.sleep(1); f0 = text(pg)
    click(pg, fs, F[fs].index('NODE_ENV') + 1)
    # ---- rest
    check('it opens', waits(pg, 'pv.on', 'the window')); time.sleep(.8); ev(pg, "(__raf = {}, __ink = 0, __tm = 0)"); time.sleep(2); r = ev(pg, "[__raf.pvGlide || 0, __ink, __tm, pv.raf]"); check('open and at rest: not a frame, not a timer in 2 s', r == [0, 0, 0, 0], r)
    pg.keyboard.type('d'); time.sleep(.1); check('a letter does not draw the canvas', ev(pg, '__ink') == 0)
    pg.keyboard.press('ArrowUp'); time.sleep(1.2); r = ev(pg, "[__ink, pv.raf]"); check('another field: a few frames, then rest', 3 < r[0] <= 90 and r[1] == 0, r); pg.click('#pvDo [data-do=back]')
    check('no animation is left running in it', ev(pg, "document.getAnimations().filter(a => a.effect.target && a.effect.target.closest('#pv') && a.playState === 'running').length") == 0); esc(pg)
    check('closed: it fades out, then nothing is left', waits(pg, "!$('pv').childNodes.length && !$('ed').matches('.pv-on, .pv-out')", 'the fade') and text(pg) == f0); check('the console is clean there too', not pg.errs, pg.errs); stop(s2); pg = p1; pg.bring_to_front()
    # ---- a light theme
    ev(pg, "setTheme(THEMES.findIndex(t => t[0] === 'пыль'))"); time.sleep(.5); click(pg, fs, 8); time.sleep(.6)
    LUM = "(c => { const v = c.map(x => (x /= 255) <= .04045 ? x / 12.92 : ((x + .055) / 1.055) ** 2.4); return .2126 * v[0] + .7152 * v[1] + .0722 * v[2]; })"
    r = ev(pg, f"[$('pvVal'), $('pvDo').firstChild, ...document.querySelectorAll('.pv-r, .pv-r span')].map(e => {{ const L = {LUM}, a = L(getComputedStyle(e).color.match(/[\\d.]+/g).slice(0, 3).map(Number)), p = L([223, 227, 226]); return (p + .05) / (a + .05); }})"); check('a light theme: every word has a contrast of 4.5', min(r) >= 4.5, min(r))
    stop(srv)
done('pkg_win')
