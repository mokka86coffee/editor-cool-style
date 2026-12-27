# F12: the open folder's name along the beacon ring (js/scene/ringname.js, css/scene/ambient.css): the folder name in capitals on the ring's
# upper-left arc, outside the ring, still (no motion), in the ring colour (changes with the theme); a long name
# fits (spacing, size, ellipsis) inside the window and off the top strip and the code area at all three code heights; the column of the changed files stands off it.
#   python3 .claude/tests/f12.py        (F12_SHOT_A / F12_SHOT_B=<file.png>: default theme / «лёд» screenshots of the `frontend` folder)
from beacon_test import *

def cross(a, b): return a[0] < b[2] and b[0] < a[2] and a[1] < b[3] and b[1] < a[3]
def folder(name, files, changed=()):
    d = os.path.join(tempfile.mkdtemp(prefix='f12-', dir=TMP), name); os.makedirs(d)
    for f, t in files.items(): p = os.path.join(d, f); os.makedirs(os.path.dirname(p), exist_ok=True); open(p, 'w').write(t)
    for c in (['init', '-q'], ['add', '-A'], ['-c', 'user.name=t', '-c', 'user.email=t@t', 'commit', '-qm', 'first']): subprocess.run(['git'] + c, cwd=d, check=True)
    for f in changed: open(os.path.join(d, f), 'a').write('// x\n')
    return d
INFO = """(() => { const s = $('ringName'), t = s && s.querySelector('text'), ring = $('ring').getBoundingClientRect(); if (!s) return null;
  const cs = getComputedStyle(s), shown = cs.display !== 'none' && cs.visibility !== 'hidden' && t.querySelectorAll('tspan:not(.rn-dim)').length * 2 > t.textContent.length && !document.documentElement.classList.contains('edfull');
  const m = t.getScreenCTM(), pts = []; for (let i = 0; i < t.getNumberOfChars(); i++) { const e = t.getExtentOfChar(i);
    for (const q0 of [t.getStartPositionOfChar(i), t.getEndPositionOfChar(i)]) { const p = new DOMPoint(q0.x, q0.y).matrixTransform(m); pts.push(Math.hypot(p.x - ring.left, p.y - ring.top)); } }
  const r = t.getBoundingClientRect(), gl = ringNameBoxes().map(g => [g.left, g.top, g.right, g.bottom]);
  return { text: t.textContent, shown, box: [r.left, r.top, r.right, r.bottom], cx: (r.left + r.right) / 2, cy: (r.top + r.bottom) / 2, bx: ring.left, by: ring.top,
           near: Math.min(...pts), mid: (k => { if (k < 0) return -1; const e = t.getExtentOfChar(k), q = new DOMPoint(e.x + e.width / 2, e.y + e.height / 2).matrixTransform(m); return Math.hypot(q.x - ring.left, q.y - ring.top); })(t.getNumberOfChars() ? t.getNumberOfChars() >> 1 : -1), rad: RAD, fs: parseFloat(getComputedStyle(t).fontSize), rOut: RAD, len: t.getComputedTextLength(), circ: 2 * Math.PI * Math.min(...pts),
           filter: getComputedStyle($('ring')).filter, pe: cs.pointerEvents, gl, dim: [...t.querySelectorAll('tspan')].map(e => e.classList.contains('rn-dim')) }; })()"""
BOX = "(s => { const r = document.querySelector(s).getBoundingClientRect(); return [r.left, r.top, r.right, r.bottom]; })"
BIN = build()
with browser() as br:
    # 1. `frontend` with two changes on the radar
    d = folder('frontend', {'src/app.ts': 'export const a = 1;\n', 'src/view.ts': 'export const v = 1;\n', 'b.ts': 'export const b = 1;\n'}, ['src/app.ts', 'b.ts'])
    srv = start(BIN, d, cwd=REPO, home=tempfile.mkdtemp(prefix='home-', dir=TMP)); pg = page(br, srv.url); pg.set_viewport_size({'width': 1440, 'height': 900}); ready(pg)
    if not ev(pg, "$('pal').hidden"): key(pg, 'Escape')
    wait(pg, "rd.lay && rd.chg.length === 2", 'two changes', 15); time.sleep(.6)
    a = ev(pg, INFO)
    check('the element holds the folder name, shown, pointer-events none', a and a['text'] == 'FRONTEND' and a['shown'] and a['pe'] == 'none', a)
    check('it lies left of and above the ring centre (upper-left arc)', a['cx'] < a['bx'] - 20 and a['cy'] < a['by'] - 20, a)
    check('every letter (its baseline) is outside the ring', a['near'] > a['rOut'], [a['near'], a['rOut']])
    time.sleep(2); b = ev(pg, INFO); check('still: the same box after 2 s', a['box'] == b['box'], [a['box'], b['box']])
    labs = ev(pg, "[...document.querySelectorAll('.rd-row:not([hidden])')].map(e => { const r = e.getBoundingClientRect(); return [r.left, r.top, r.right, r.bottom]; })")
    check('the names of the changed files are there and none crosses the name', labs and a['gl'] and not any(cross(g, q) for g in a['gl'] for q in labs), [a['gl'], labs])
    if os.environ.get('F12_SHOT_A'): pg.screenshot(path=os.environ['F12_SHOT_A'])
    ev(pg, "setTheme(1)"); time.sleep(.6); c = ev(pg, INFO)
    check('after a theme switch the colour (ring hue) differs', c['filter'] != a['filter'] and c['shown'], [a['filter'], c['filter']])
    if os.environ.get('F12_SHOT_B'): pg.screenshot(path=os.environ['F12_SHOT_B'])
    check('a clean console', not pg.errs, pg.errs); pg.context.close(); stop(srv)

    # 2. a 40-character name with Cyrillic and spaces, three code heights
    LONG = ('очень длинное имя проекта для проверки F12 и ещё')[:40]
    d = folder(LONG, {'app.ts': 'export const a = 1;\n'})
    srv = start(BIN, d, cwd=REPO, home=tempfile.mkdtemp(prefix='home-', dir=TMP)); pg = page(br, srv.url); pg.set_viewport_size({'width': 1440, 'height': 900}); ready(pg)
    if not ev(pg, "$('pal').hidden"): key(pg, 'Escape')
    open_file(pg, 'app.ts'); time.sleep(.4)
    for i in range(3):
        ev(pg, f"setEdH({i})"); time.sleep(.5); x = ev(pg, INFO); ed, nav, strip = ev(pg, BOX + "('.ed')"), ev(pg, BOX + "('.nav')"), ev(pg, BOX + "('#strip')")
        if i == 0 and os.environ.get('F12_SHOT_C'): pg.screenshot(path=os.environ['F12_SHOT_C'])
        if i == 0: check('the long name is shown, cut or shrunk within 32 % of the circumference', x['shown'] and x['len'] <= x['circ'] * .32 + 1 and x['text'].startswith('ОЧЕНЬ'), x)
        ok = ev(pg, "document.documentElement.classList.contains('edfull')") and not x['shown'] or x['shown'] and x['gl'] and all(dm or (g[0] >= 0 and g[1] >= 0 and g[2] <= 1440 and g[3] <= 900 and not any(cross(g, q) for q in (ed, nav, strip))) for g, dm in zip(x['gl'], x['dim']))
        check(f'height {i}: shown (hidden only with the code over the whole window); every undimmed letter inside the window, off the top strip and the code area', ok, [x['shown'], x['box'], x['dim'], ed, nav, strip])
    ev(pg, 'setEdH(0)'); time.sleep(.4); z = ev(pg, INFO)
    check('no radar: the name hugs the ring, its middle within 2.2 letter heights of it', z['shown'] and z['near'] > z['rad'] and 0 < z['mid'] - z['rad'] <= 2.2 * z['fs'], [z['mid'], z['rad'], z['fs']])
    check('a clean console (long name)', not pg.errs, pg.errs); pg.context.close(); stop(srv)

    # 3. D118: `frontend` with four changes: the name is always shown (three windows, two themes, a file opened and closed); a box over the
    #    arc moves it along the ring instead of hiding it; letters spin now and then (two at most, in place), never with reduced motion
    d = folder('frontend', {'src/app.ts': 'export const a = 1;\n', 'src/view.ts': 'export const v = 1;\n', 'b.ts': 'export const b = 1;\n', 'lib/c.ts': '1\n', 'lib/d.ts': '1\n'}, ['src/app.ts', 'b.ts', 'lib/c.ts', 'lib/d.ts'])
    srv = start(BIN, d, cwd=REPO, home=tempfile.mkdtemp(prefix='home-', dir=TMP)); pg = page(br, srv.url); ready(pg)
    if not ev(pg, "$('pal').hidden"): key(pg, 'Escape')
    wait(pg, "rd.lay && rd.chg.length === 4", 'four changes', 15)
    COVER = """(() => { const g = ringNameBoxes(), k = g.length >> 1, b = $('cmBtn'); if (!g.length) return null; b.hidden = false;
      Object.assign(b.style, { position: 'fixed', left: (g[k].left + g[k].right) / 2 + 'px', top: (g[k].top + g[k].bottom) / 2 + 'px' }); ringName(); const q = b.getBoundingClientRect(); return [q.left, q.top, q.right, q.bottom]; })()"""
    for th in (0, 1):
        ev(pg, f"setTheme({th})")
        for w, h in ((1490, 1180), (1728, 1117), (2000, 1140)):
            pg.set_viewport_size({'width': w, 'height': h}); time.sleep(.8); x = ev(pg, INFO)
            check(f'theme {th}, {w}x{h}: FRONTEND shown at the ring', x['shown'] and x['text'] == 'FRONTEND' and x['near'] > x['rOut'], x)
            if th == 0 and w == 1490 and os.environ.get('F12_SHOT_A'): pg.screenshot(path=os.environ['F12_SHOT_A'])
            open_file(pg, 'b.ts'); time.sleep(.5); y = ev(pg, INFO); ev(pg, "closeDoc(cur)"); time.sleep(.6); z = ev(pg, INFO)
            check(f'theme {th}, {w}x{h}: still shown with a file open and after closing it', y['shown'] and z['shown'], [y['shown'], z['shown']])
            q = ev(pg, COVER); time.sleep(.2); x = ev(pg, INFO)
            check(f'theme {th}, {w}x{h}: a box over the arc moves the name, not hides it', q and x['shown'] and not any(cross(g, q) for g, dm in zip(x['gl'], x['dim']) if not dm), [q, x['shown'], x['gl'], x['dim']])
            ev(pg, "(b => { b.style.position = b.style.left = b.style.top = ''; ringName(); })($('cmBtn'))")
            time.sleep(.3)                   # the size of a button over the arc changes: the observer alone (no call here) moves the name
            q = ev(pg, COVER.replace("ringName(); const q", "b.style.width = '90px'; b.style.height = '40px'; const q")); time.sleep(.4); x = ev(pg, INFO)
            check(f'theme {th}, {w}x{h}: a resized button moves the name by itself', q and not any(cross(g, q) for g, dm in zip(x['gl'], x['dim']) if not dm), [q, x['gl']])
            ev(pg, "(b => { b.style.position = b.style.left = b.style.top = b.style.width = b.style.height = ''; ringName(); })($('cmBtn'))")
    SPIN = """(() => { const t = $('ringName').querySelector('text'), s = [...t.textContent], sp = [...$('ringName').querySelectorAll('.rn-spin')];
      return [sp.filter(e => e.textContent && e.textContent !== s[+e.dataset.i]).length, sp.length, JSON.stringify(ringNameBoxes()), t.textContent]; })()"""
    def spins(pg, secs):                     # the most letters spun at once, whether it settled back, whether boxes and text held during a spin
        seen, back, same, prev = 0, False, True, None
        for _ in range(int(secs / .05)):
            v = ev(pg, SPIN); seen = max(seen, v[0], v[1])
            if v[1] and prev and prev[1] == 0: same = same and v[2] == prev[2] and v[3] == prev[3]
            if seen and not v[1]: back = True
            if prev and prev[1] and not v[1]: same = same and v[2] == prev[2] and v[3] == prev[3]
            prev = v; time.sleep(.05)
        return seen, back, same
    seen, back, same = spins(pg, 12)
    check('letters spin: 1-2 at a time, then back to the name; boxes and length unchanged', 1 <= seen <= 2 and back and same, [seen, back, same])
    check('a clean console (D118)', not pg.errs, pg.errs); pg.context.close()
    pg = page(br, srv.url, init=STILL); ready(pg)
    if not ev(pg, "$('pal').hidden"): key(pg, 'Escape')
    wait(pg, "rd.lay && rd.chg.length === 4", 'four changes', 15); time.sleep(.5)
    seen, back, same = spins(pg, 9)
    check('reduced motion: no letter ever spins', seen == 0 and ev(pg, INFO)['shown'], [seen])
    pg.context.close(); stop(srv)
done('f12')
