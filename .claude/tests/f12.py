# F12: the open folder's name along the beacon ring (js/scene/ringname.js, css/scene/ambient.css): the folder name in capitals on the ring's
# upper-left arc, outside the ring and the radar's outer ring, still (no motion), in the ring colour (changes with the theme); a long name
# fits (spacing, size, ellipsis) inside the window and off the top strip and the code area at all three code heights; radar labels avoid it.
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
  const cs = getComputedStyle(s), shown = cs.display !== 'none' && cs.visibility !== 'hidden' && !document.documentElement.classList.contains('edfull');
  const m = t.getScreenCTM(), pts = []; for (let i = 0; i < t.getNumberOfChars(); i++) { const e = t.getExtentOfChar(i);
    for (const q0 of [t.getStartPositionOfChar(i), t.getEndPositionOfChar(i)]) { const p = new DOMPoint(q0.x, q0.y).matrixTransform(m); pts.push(Math.hypot(p.x - ring.left, p.y - ring.top)); } }
  const r = t.getBoundingClientRect(), gl = ringNameBoxes().map(g => [g.left, g.top, g.right, g.bottom]);
  return { text: t.textContent, shown, box: [r.left, r.top, r.right, r.bottom], cx: (r.left + r.right) / 2, cy: (r.top + r.bottom) / 2, bx: ring.left, by: ring.top,
           near: Math.min(...pts), mid: (k => { if (k < 0) return -1; const e = t.getExtentOfChar(k), q = new DOMPoint(e.x + e.width / 2, e.y + e.height / 2).matrixTransform(m); return Math.hypot(q.x - ring.left, q.y - ring.top); })(t.getNumberOfChars() ? t.getNumberOfChars() >> 1 : -1), rad: RAD, fs: parseFloat(getComputedStyle(t).fontSize), rOut: rd.lay && rd.lay.files.length ? rd.lay.rOut : RAD * 1.18, len: t.getComputedTextLength(), circ: 2 * Math.PI * Math.min(...pts),
           filter: getComputedStyle($('ring')).filter, pe: cs.pointerEvents, gl }; })()"""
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
    check('every letter (its baseline) is outside the radar outer ring', a['near'] > a['rOut'], [a['near'], a['rOut']])
    time.sleep(2); b = ev(pg, INFO); check('still: the same box after 2 s', a['box'] == b['box'], [a['box'], b['box']])
    labs = ev(pg, "[...document.querySelectorAll('.rd-lab')].map(e => { const r = e.getBoundingClientRect(); return [r.left, r.top, r.right, r.bottom]; })")
    check('radar labels are placed and none crosses the name', labs and a['gl'] and not any(cross(g, q) for g in a['gl'] for q in labs), [a['gl'], labs])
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
        if i == 0: check('the long name is shown, cut or shrunk within 40 % of the circumference', x['shown'] and x['len'] <= x['circ'] * .4 + 1 and x['text'].startswith('ОЧЕНЬ'), x)
        ok = not x['shown'] or (x['gl'] and all(g[0] >= 0 and g[1] >= 0 and g[2] <= 1440 and g[3] <= 900 and not any(cross(g, q) for q in (ed, nav, strip)) for g in x['gl']))
        check(f'height {i}: inside the window, off the top strip and the code area (or hidden)', ok, [x['shown'], x['box'], ed, nav, strip])
    ev(pg, 'setEdH(0)'); time.sleep(.4); z = ev(pg, INFO)
    check('no radar: the name hugs the ring, its middle within 2.2 letter heights of it', z['shown'] and z['near'] > z['rad'] and 0 < z['mid'] - z['rad'] <= 2.2 * z['fs'], [z['mid'], z['rad'], z['fs']])
    check('a clean console (long name)', not pg.errs, pg.errs); pg.context.close(); stop(srv)
done('f12')
