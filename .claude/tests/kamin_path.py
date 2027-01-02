# «камин»: the path of the open file in the lower row, left of «сохранён», while the heading over the code is out of sight (js/kamin/path.js, css/kamin/fly.css):
# when it is seen, its place and line of letters, the cut by whole folders, its colour, and that a scroll and rest cost nothing.
#   python3 .claude/tests/kamin_path.py        (PATH_SHOTS=<folder>: path-light.png, path-dark.png, path-1100.png, path-full.png and a few more)
import base64
from beacon_test import *
L, D = 'светлая камин', 'тёмная камин'
DIRS = ['src', 'features', 'orders', 'components', 'list']; NAME = 'OrderListView.ts'; P = '/'.join(DIRS + [NAME])
cut = lambda i: ('…/' if i else '') + '/'.join(DIRS[i:]) + ' / ' + NAME
FULL = cut(0)
SRC = ''.join(f'export const part{k} = (x: number): number => {{\n' + f'  x += {k}; // one more\n' * 9 + f'  return x;\n}};\n// block {k}\n' for k in range(1, 401))
ON = lambda n: f"setTheme(THEMES.findIndex(t => t[0] === '{n}'))"
ERR = "l => { cur.dg = { text: ta.value, mtime: 0, ts: l.map((line, i) => ({ line, col: 3, endLine: line, endCol: 6, sev: i % 2 ? 'warn' : 'error', code: '2304', msg: 'x' })), lint: [], edit: -1, at: 0, by: null }; dgIndex(cur.dg); draw(); }"
FIVE = [3, 90, 300, 301, 900]
RO = """localStorage.setItem('beacon-sidepin', '0'); window.__ro = 0; { const R = ResizeObserver; window.ResizeObserver = class extends R { constructor(f) { super((l, o) => { if (l.some(e => e.target.id === 'tag' || e.target.id === 'kmErr' || e.target.closest('#strip'))) __ro++; f(l, o); }); } }; }"""
S = """() => { const el = document.getElementById('kmPath'), tag = document.getElementById('tag'), st = document.getElementById('tagS'), r = e => e.getBoundingClientRect(), full = document.documentElement.classList.contains('edfull'); if (!el) return { none: true, seen: false, t: null, gap: null, dy: null, left: null };
  const base = e => { const s = document.createElement('i'); s.style.cssText = 'display:inline-block;width:0;height:0;vertical-align:baseline'; e.appendChild(s); const y = r(s).top; s.remove(); return y; };
  const w = document.createRange(); w.selectNodeContents(st); const a = r(el), near = full ? [] : [document.getElementById('kmErr'), ...document.querySelectorAll('#strip button')].map(r).filter(b => b.width).map(b => b.right), edge = Math.max(full ? 30 : Math.max(440, innerWidth * .356), ...near);
  return { t: el.textContent, seen: getComputedStyle(el).visibility === 'visible' && a.width > 0, gap: +(r0(w).left - a.right).toFixed(2), dy: +(base(el) - base(st)).toFixed(2), left: +(a.left - edge).toFixed(1), state: st.textContent, head: document.querySelector('#kmHead span').textContent, box: [a.left, a.right, a.top, a.bottom] };
  function r0(x) { return x.getBoundingClientRect(); } }"""
FR = "() => new Promise(r => { let n = 4; const f = () => --n ? requestAnimationFrame(f) : setTimeout(r, 60); requestAnimationFrame(f); })"
def s(pg): pg.evaluate(FR); return pg.evaluate(S)
def put(pg, y): ev(pg, f'void (edBody.scrollTop = {y})'); return s(pg)
def go(pg, ln, col): ev(pg, f"(ta.focus(), ta.setSelectionRange(starts[{ln - 1}] + {col - 1}, starts[{ln - 1}] + {col - 1}), draw())"); wait(pg, f"$('pos').textContent === 'стр {ln} · кол {col}'", 'caret')
def size(pg, w): pg.set_viewport_size({'width': w, 'height': 900}); time.sleep(.7)
def term(pg, on): ev(pg, f'tm.on !== {str(on).lower()} && termToggle({str(on).lower()})'); time.sleep(.7)
def meet(pg, on): ev(pg, f"($('meetBtn').classList.toggle('soon', {str(on).lower()}), $('meetBtn').textContent = 'встречи')")
def pic(pg, name):
    d = os.environ.get('PATH_SHOTS')
    if d: pg.screenshot(path=os.path.join(d, name))
def ink(pg, light):
    """The fullest point of the letters, from a picture of four times the size."""
    x0, x1, y0, y1 = pg.evaluate(S)['box']; c = pg.context.new_cdp_session(pg)
    c.send('Emulation.setDeviceMetricsOverride', {'width': 1440, 'height': 900, 'deviceScaleFactor': 4, 'mobile': False}); time.sleep(.5)
    png = base64.b64encode(pg.screenshot(clip={'x': x0, 'y': y0, 'width': x1 - x0, 'height': y1 - y0})).decode(); c.send('Emulation.clearDeviceMetricsOverride'); time.sleep(.5)
    q = pg.context.new_page(); got = q.evaluate("""async ([png, k]) => { const i = new Image(); i.src = 'data:image/png;base64,' + png; await i.decode(); const c = document.createElement('canvas'); c.width = i.width; c.height = i.height; const x = c.getContext('2d'); x.drawImage(i, 0, 0);
      const d = x.getImageData(0, 0, c.width, c.height).data; let best = null; for (let n = 0; n < d.length; n += 4) { const p = [d[n], d[n + 1], d[n + 2]], s = k * (p[0] + p[1] + p[2]); if (!best || s > best[0]) best = [s, p]; } return best[1]; }""", [png, -1 if light else 1]); q.close(); pg.bring_to_front(); return got
with browser() as br:
    srv = start(build(), project({P: SRC, 'src/features/orders/api/fetchOrders.ts': SRC, 'root.ts': SRC}), home=tempfile.mkdtemp(prefix='home-', dir=TMP)); pg = page(br, srv.url, RO); ready(pg); size(pg, 1440)
    if not ev(pg, "$('pal').hidden"): key(pg, 'Escape')
    term(pg, False); ev(pg, f"openFile('{P}')"); wait(pg, f"cur && cur.path === '{P}'", 'the file'); time.sleep(.5)
    for n in (L, D):
        ev(pg, ON(n)); waits(pg, "document.documentElement.classList.contains('km-view')", 'the view'); time.sleep(.5); go(pg, 1, 1)
        # ---- when it is seen ----
        v = [put(pg, y)['seen'] for y in (0, 80, 112, 3000, 0)]; check(f'«{n}»: seen only when the heading is gone', v == [False, False, True, True, False], v)
        m = put(pg, 3000); check(f'«{n}»: the words of the heading', m['t'] == FULL == m.get('head'), m)
        ok = lambda m: m['seen'] and abs(m['gap'] - 27) <= .6 and abs(m['dy']) <= .6
        check(f'«{n}»: 27 px to the state, one line of letters', ok(m), m); pic(pg, 'path-light.png' if n == L else 'path-dark.png')
        want = (0x5f, 0x67, 0x6d) if n == L else (0x94, 0x9b, 0xa1); got = ink(pg, n == L) if m['seen'] else None; check(f'«{n}»: the grey of the letters', got and max(abs(a - b) for a, b in zip(got, want)) <= 10, got)
        go(pg, 119, 19); m = put(pg, 3000); check(f'«{n}» стр 119 · кол 19: the same gap', ok(m) and m['t'] == FULL, m)
        pg.keyboard.type('y'); waits(pg, "$('tagS').textContent === 'не сохранён'", 'dirty'); m = put(pg, 3000); check(f'«{n}» не сохранён: the same gap', ok(m) and m['state'] == 'не сохранён', m); key(pg, 'Meta+z'); waits(pg, "$('tagS').textContent === 'сохранён'", 'clean')
        # ---- the room: the table of the look ----
        for w, e, t, mt, pos, i in ((1440, 0, 0, 0, 1, 0), (1440, 0, 1, 0, 1, 0), (1440, 1, 0, 0, 1, 0), (1440, 1, 0, 0, 119, 2), (1440, 1, 1, 0, 1, 3), (1440, 1, 0, 1, 1, 3), (1440, 1, 0, 1, 119, 4),
                                    (1100, 0, 0, 0, 1, 0), (1100, 0, 1, 0, 1, 2), (1100, 1, 0, 0, 1, 4), (1100, 1, 0, 0, 119, None), (1100, 1, 1, 0, 1, None), (900, 0, 0, 0, 1, 4), (900, 1, 0, 0, 1, None)):
            if ev(pg, 'innerWidth') != w: size(pg, w)
            if ev(pg, 'tm.on') != bool(t): term(pg, bool(t))
            meet(pg, bool(mt)); go(pg, pos, 19 if pos > 1 else 1); pg.evaluate(ERR, FIVE if e else []); m = put(pg, 3000)
            what = f'«{n}» {w}' + ' + ошибки' * e + ' + терминал' * t + ' + встреча' * mt + (' стр 119' if pos > 1 else '')
            if i is None: check(what + ': no path', not m.get('none') and m['t'] == '' and not m['seen'], m)
            else: check(f'{what}: {cut(i)}', m['t'] == cut(i) and ok(m) and m['left'] >= 26.9, m)
            if n == D and (w, e, t, mt) in ((1440, 1, 1, 0), (1100, 0, 1, 0)): pic(pg, 'path-1100.png' if w == 1100 else 'path-1440-err-term.png')
            meet(pg, False)
        pg.evaluate(ERR, []); m = s(pg); check(f'«{n}» 900, the errors gone: the last folder', m['t'] == cut(4), m); size(pg, 1440); m = s(pg); check(f'«{n}» 900 → 1440: whole', m['t'] == FULL and ok(m), m)
        ev(pg, "flash('очень длинное сообщение редактора о том, что случилось с этим файлом', true)"); m = s(pg); check(f'«{n}» a long message: shorter or none, on nothing', not m.get('none') and m['t'] != FULL and (not m['t'] or m['left'] >= 26.9), m)
        waits(pg, "$('tagS').textContent === 'сохранён'", 'the message gone'); m = s(pg); check(f'«{n}» the message gone: whole', m['t'] == FULL and ok(m), m)
        # ---- another file ----
        ev(pg, "openFile('root.ts')"); waits(pg, "cur.path === 'root.ts'", 'root.ts'); m = put(pg, 3000); check(f'«{n}» a file of the root: the name alone', m['t'] == 'root.ts' and ok(m), m)
        ev(pg, "openFile('src/features/orders/api/fetchOrders.ts')"); waits(pg, "cur.path.endsWith('fetchOrders.ts')", 'fetchOrders.ts'); m = put(pg, 3000); check(f'«{n}» another file', m['t'] == 'src/features/orders/api / fetchOrders.ts' and ok(m), m)
        ev(pg, f"openFile('{P}')"); waits(pg, f"cur.path === '{P}'", 'back'); m = put(pg, 3000); check(f'«{n}» back', m['t'] == FULL, m)
        # ---- the code over the whole window, the tree of files, a narrow window ----
        put(pg, 0); pg.focus('#ta'); key(pg, 'Meta+e'); waits(pg, "document.documentElement.classList.contains('edfull')", 'full'); time.sleep(.8); m = put(pg, 0); check(f'«{n}» the whole window: seen at the top, in its place', ok(m) and m['t'] == FULL, m)
        if n == D: pic(pg, 'path-full.png')
        for w in (1100, 900): size(pg, w); m = s(pg); check(f'«{n}» the whole window of {w}: the same', ok(m) and m['t'] == FULL, [ev(pg, "'ownRow' in document.documentElement.dataset"), m])
        ev(pg, "delete document.documentElement.dataset.ownRow"); m = s(pg); check(f'«{n}» the whole window, no room for the row of the theme (data-own-row): the same', ok(m), m); size(pg, 1440)
        pg.focus('#ta'); key(pg, 'Meta+e'); waits(pg, "!document.documentElement.classList.contains('edfull')", 'not full'); time.sleep(.8); m = put(pg, 0); check(f'«{n}» back from it: not seen', not m.get('none') and not m['seen'], m)
        put(pg, 3000); ev(pg, 'ocOpen()'); time.sleep(.8); a = s(pg); key(pg, 'Escape'); time.sleep(.8); b = s(pg); check(f'«{n}» the tree of files: not seen, then seen', not a['seen'] and b['seen'], [a, b])
        size(pg, 860); a = s(pg); size(pg, 1440); b = put(pg, 3000); check(f'«{n}» 860: not seen; 1440: seen', not a['seen'] and ok(b) and b['t'] == FULL, [a, b])
        # ---- the mouse over a changed file ----
        ev(pg, "rdHovF({ path: 'src/features/orders/api/fetchOrders.ts', st: 'M', add: 12, del: 3 })"); m = s(pg); check(f'«{n}» the mouse on the fan: on nothing', not m.get('none') and (not m['t'] or ok(m) and m['left'] >= 26.9), m)
        ev(pg, 'rdHovF(null)'); m = s(pg); check(f'«{n}» the mouse gone: as it was', m['t'] == FULL and ok(m), m)
        # ---- the cost ----
        ev(pg, """(() => { window.__w = [0, 0]; window.__mo && __mo.disconnect(); const el = $('kmPath'); if (!el) return; window.__mo = new MutationObserver(l => l.forEach(r => __w[r.target === $('tag') && r.attributeName === 'class' ? 1 : 0] += el === r.target || el.contains(r.target) || r.attributeName === 'class' && r.target === $('tag') ? 1 : 0)); __mo.observe($('tag'), { subtree: true, childList: true, characterData: true, attributes: true, attributeFilter: ['class', 'style'] }); })()""")
        RUN = "async ([a, b]) => { for (let i = 0; i < 120; i++) { edBody.scrollTop = a + (b - a) * i / 119; await new Promise(r => requestAnimationFrame(r)); } await new Promise(r => setTimeout(r, 150)); const w = [...__w, __ro]; __w = [0, 0]; __ro = 0; return w; }"
        has = ev(pg, "!!$('kmPath')"); put(pg, 200); ev(pg, '(__w = [0, 0], __ro = 0)'); a = pg.evaluate(RUN, [200, 60000]); check(f'«{n}» a scroll 200 → 60000: nothing is written', has and a == [0, 0, 0], a)
        put(pg, 0); ev(pg, '(__w = [0, 0], __ro = 0)'); a = pg.evaluate(RUN, [0, 220]); check(f'«{n}» over the edge: one change of the class', has and a == [0, 1, 0], a)
        time.sleep(2); a = ev(pg, '[...__w, __ro]'); check(f'«{n}» 2 s of rest: nothing', has and a == [0, 0, 0], a)
    # ---- the sizes of the code, a folded block ----
    was = ev(pg, 'szI')
    for z in range(3): ev(pg, f'setSize({z})'); time.sleep(.3); v = [put(pg, y)['seen'] for y in (0, 80, 112, 3000, 0)]; check(f'the line of {ev(pg, "LH")} px', v == [False, False, True, True, False], v)
    ev(pg, f'setSize({was})'); ok_f = ev(pg, 'foldToggle(0)'); time.sleep(.4); v = [put(pg, y)['seen'] for y in (0, 80, 112, 3000, 0)]; check('a folded block at the top', ok_f and v == [False, False, True, True, False], [ok_f, v]); ev(pg, 'foldToggle(0)')
    # ---- the old themes ----
    for n in (ev(pg, 'THEMES[0][0]'), 'штукатурка'):
        ev(pg, f"openFile('{P}')"); ev(pg, ON(n)); time.sleep(1); put(pg, 3000)
        v = ev(pg, """(() => { const t = $('tag'), e = $('kmPath'), r = () => (b => [b.x, b.y, b.width, b.height].join())(t.getBoundingClientRect()); if (!e) return null; const a = r(), d = getComputedStyle(e).display, c = t.className; e.remove(); const b = r(); t.prepend(e); return [d, a === b, c]; })()""")
        check(f'«{n}»: no path, the caption where it was', v == ['none', True, 'tag'], v)
        ev(pg, "openFile('root.ts')"); waits(pg, "cur.path === 'root.ts'", 'root.ts'); ev(pg, ON(L)); time.sleep(.8); m = put(pg, 3000); check(f'«{n}» → камин with another file: its path', m['t'] == 'root.ts' and ok(m), m)
    check('no errors of the page', not pg.errs, pg.errs); stop(srv)
done('kamin_path')
