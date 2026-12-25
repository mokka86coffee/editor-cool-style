# D356: opening a file moves no plate of the radar (js/scene/radar.js): a plate stays where it stood until the set of changed files is another one.
# Sets of two to five changed files; each of them and two unchanged ones (one deep, with a long caption by the beacon) are opened in turn at both heights of
# the code field, in the theme with the ring and in one with an object of its own; then the changes are read again and a tab is closed. No plate is lost, none lies on the code,
# a caption, a button, another plate or another light.
#   python3 .claude/tests/radar_stay.py        (STAY_SHOT=<file.png>: before / after opening, side by side)
from beacon_test import *

LONG = ''.join(f'export const part{i} = (path?: string[]) => path?.join("$") || "{i}";\n' for i in range(1200))
U, G, S, T = 'app/utils/utils.ts', 'app/components/CanvasGrid/CanvasGrid.tsx', 'app/store/slices/tableSlice.ts', 'lib/api/client.ts'
PLAIN, DEEP = 'app/plain.ts', 'app/components/table/tableStyled/newRealization/row/cell/utils/getJsxElementData.tsx'
RECTS = """Object.fromEntries([...rd.labs].map(([p, e]) => { const r = e.getBoundingClientRect(); return [p, [r.left, r.top, r.right, r.bottom].map(v => Math.round(v * 10) / 10)]; }))"""
NAME = "ringNameBoxes().map(g => [g.left, g.top])"
CLEAN = """(() => { const hr = hero.getBoundingClientRect(), L = [...rd.labs.values()], hit = (a, b) => a.left < b.right && b.left < a.right && a.top < b.bottom && b.top < a.bottom, bad = [];
  L.forEach((e, i) => { const a = e.getBoundingClientRect(); for (const o of L.slice(i + 1)) if (hit(a, o.getBoundingClientRect())) bad.push([e.rdF.path, 'plate']);
    for (const q of rdBusy()) if (hit(a, q)) bad.push([e.rdF.path, 'busy', q.left | 0, q.top | 0, q.right | 0, q.bottom | 0]);
    for (const f of rd.lay.files) if (f !== e.rdF && f.x + hr.left > a.left && f.x + hr.left < a.right && f.y + hr.top > a.top && f.y + hr.top < a.bottom) bad.push([e.rdF.path, 'light']); }); return bad; })()"""

def moved(a, b):
    return {p: (a.get(p), b.get(p)) for p in set(a) | set(b) if p not in a or p not in b or max(abs(x - y) for x, y in zip(a[p], b[p])) > 1}

BIN = build()
SETS = {'two': (G, U), 'three': (T, G, U), 'four': (T, S, G, U), 'root': ('DEFECTS.md', 'web/css/scene/strip.css', 'web/js/scene/strip.js', 'coins.go', 'main.go')}
dirs = {}
for n, fs in SETS.items():
    d0 = project({**{f: LONG if f != T else 'x\n' for f in fs}, PLAIN: 'let x\n', DEEP: LONG}, git=True); t0 = time.time() - 600
    for i, f in enumerate(fs): p = os.path.join(d0, f); open(p, 'a').write('// one\n'); os.utime(p, (t0 + i * 30,) * 2)
    dirs[n] = os.path.join(tempfile.mkdtemp(dir=TMP), 'frontend'); os.rename(d0, dirs[n])   # the length of the folder name on the ring matters
SHOT = os.environ.get('STAY_SHOT')
with browser() as br:
    for n, fs in SETS.items():
        for w, h in ((1440, 900), (1728, 1000)):
            srv = start(BIN, dirs[n], home=tempfile.mkdtemp(prefix='home-', dir=TMP)); pg = page(br, srv.url); pg.set_viewport_size({'width': w, 'height': h}); ready(pg)
            if not ev(pg, "$('pal').hidden"): key(pg, 'Escape')
            wait(pg, f"rd.lay && rd.chg.length === {len(fs)}", 'the changes', 15); pg.mouse.move(5, 5)
            for th in ('маяк', 'планета') if w == 1440 else ('маяк',):
                for eh in (0, 1):
                    while ev(pg, "!!cur"): key(pg, 'Alt+KeyW', .3)
                    ev(pg, f"setTheme(THEMES.findIndex(t => t[0] === {th!r}))"); ev(pg, f"setEdH({eh})"); time.sleep(1.8); first, name, bad, dirt = ev(pg, RECTS), ev(pg, NAME), {}, {}
                    what = f'{n}, {w}, «{th}», code field {(52, 70)[eh]} %'
                    def look(k):
                        time.sleep(.3); m, c = moved(first, ev(pg, RECTS)), ev(pg, CLEAN); nm = ev(pg, NAME)
                        if len(nm) != len(name) or any(abs(x - y) > 1 for p, q in zip(name, nm) for x, y in zip(p, q)): m['the folder name'] = 'moved'
                        if m: bad[k] = m
                        if c: dirt[k] = c
                    look('at rest'); shoot = SHOT and n == 'three' and w == 1440 and th == 'маяк' and eh
                    if shoot: pg.screenshot(path=SHOT + '.0.png')
                    for f in (*fs, PLAIN, DEEP, fs[-1]):
                        ev(pg, f"openFile({f!r})"); wait(pg, f"cur && cur.path === {f!r}", 'opened ' + f); look('open ' + f)
                        if shoot: pg.screenshot(path=SHOT + '.1.png')
                    ev(pg, "rdLoad()"); look('the same changes read again'); key(pg, 'Alt+KeyW', .4); look('closed')
                    check(f'D356 {what}: the plates stay, none moves or goes when a file is opened', len(first) >= min(len(fs), 2) and not bad, (first, bad))
                    check(f'D356 {what}: the plates lie on nothing', not dirt, dirt)
                    print('   ', what, 'plates:', len(first), 'of', min(3, len(fs)))
            check(f'D356 {n} {w}: no page errors', not pg.errs, pg.errs); pg.context.close(); stop(srv)
    if SHOT:
        import base64
        pg = br.new_context(viewport={'width': 2890, 'height': 900}).new_page(); src = [base64.b64encode(open(f'{SHOT}.{k}.png', 'rb').read()).decode() for k in '01']
        pg.set_content('<body style="margin:0;display:flex;gap:10px">' + ''.join(f'<img width=1440 height=900 src="data:image/png;base64,{x}">' for x in src)); pg.screenshot(path=SHOT)
        for k in '01': os.remove(f'{SHOT}.{k}.png')
done('radar_stay')
