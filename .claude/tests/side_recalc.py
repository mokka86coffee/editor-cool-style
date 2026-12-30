# Folding the menu on the left (sideShut takes html.side-open off) restyles the menu, not the whole page: no `*` in the selectors of that class
# (css/side.css). Counted: the largest elementCount of one UpdateLayoutTree in a devtools.timeline trace around the call. And the look of the
# direct children of #side in every theme, folded, unfolded and edfull: z-index of the folded ones is 4, the file tabs and the star 6.
#   python3 .claude/tests/side_recalc.py        SIDE_DUMP=file: the computed styles as JSON; SIDE_SHOTS=folder: the unfolded menu, dark and «пыль»
import json
from beacon_test import *
import beacon_test; beacon_test.SIDE_PIN = False

SEEN = "try { localStorage.setItem('beacon-sideseen', '1'); } catch (e) {};"
LIMIT = 400
LOOK = """[...$('side').children].map(e => { const c = getComputedStyle(e); return [e.id || e.className.split(' ')[0],
  ...['zIndex', 'position', 'pointerEvents', 'opacity', 'visibility', 'display', 'transform', 'filter'].map(p => c[p])]; })"""

def trace(pg, cdp, js):
    evs, end = [], []
    got = lambda p: evs.extend(p['value']); fin = lambda p: end.append(1)
    cdp.on('Tracing.dataCollected', got); cdp.on('Tracing.tracingComplete', fin)
    cdp.send('Tracing.start', {'transferMode': 'ReportEvents', 'traceConfig': {'includedCategories': ['devtools.timeline']}})
    ev(pg, js); time.sleep(.6); cdp.send('Tracing.end'); t = time.time()
    while not end and time.time() - t < 15: pg.wait_for_timeout(50)
    cdp.remove_listener('Tracing.dataCollected', got); cdp.remove_listener('Tracing.tracingComplete', fin)
    return max((x['args'].get('elementCount') or 0 for x in evs if x['name'] == 'UpdateLayoutTree'), default=0)

fns = ''.join(f'export function f{i}(a: number) {{\n  const v{i} = a + {i};\n  return v{i} * 2;\n}}\n' for i in range(150))
BIN = build(REPO)
with browser() as br:
    srv = start(BIN, project({'a.ts': fns}), home=tempfile.mkdtemp(prefix='home-', dir=TMP)); pg = page(br, srv.url, SEEN); ready(pg); open_file(pg, 'a.ts')
    cdp = pg.context.new_cdp_session(pg)
    def unfold():
        r = ev(pg, "(r => [r.left + r.width / 2, r.top + r.height / 2])($('sideStar').querySelector('b').getBoundingClientRect())")
        pg.mouse.move(*r, steps=3); waits(pg, 'sideShown()', 'the menu'); time.sleep(.8)
    def shut(where, opening=unfold):
        opening(); check(f'{where}: the menu is unfolded', ev(pg, 'sideShown()'))
        pg.mouse.move(900, 400); time.sleep(.5)
        n = trace(pg, cdp, 'sideShut()'); print(f'   {where}: folding restyles {n} elements')
        check(f'{where}: folding restyles at most {LIMIT} elements', 0 < n <= LIMIT and not ev(pg, 'sideShown()'), n)
    shut('the code window')
    pg.focus('#ta'); key(pg, 'Alt+e', 1); check('«плита» is open', ev(pg, "!$('sb').hidden")); shut('«плита»', lambda: (ev(pg, 'sideOpen()'), time.sleep(.8))); key(pg, 'Escape', .5)
    # the children of #side in every theme and state
    dump = {}
    ev(pg, "document.head.insertAdjacentHTML('beforeend', '<style id=still>#side, #side * { transition: none !important; animation: none !important; }</style>')")
    for i in range(ev(pg, 'THEMES.length')):
        ev(pg, f'setTheme({i})')
        for state, cls in (('folded', ''), ('unfolded', 'side-open'), ('edfull', 'edfull')):
            ev(pg, f"document.documentElement.classList.remove('side-open', 'edfull'); if ('{cls}') document.documentElement.classList.add('{cls}')")
            dump[f'{i} {state}'] = ev(pg, LOOK)
        ev(pg, "document.documentElement.classList.remove('side-open', 'edfull')")
    bad = [(k, r[:2]) for k, v in dump.items() if k.endswith(' folded') for r in v if r[1] != ('6' if r[0] in ('tabs', 'sideStar') else '4')]
    check('folded, every theme: the rows at z-index 4, the tabs and the star at 6', not bad and len(dump['0 folded']) > 10, bad[:4])
    ev(pg, "$('still').remove()")
    if os.environ.get('SIDE_DUMP'): open(os.environ['SIDE_DUMP'], 'w').write(json.dumps(dump, sort_keys=True))
    check('nothing in the console', not pg.errs, pg.errs)
    pg.context.close()
    if os.environ.get('SIDE_SHOTS'):
        for name, pick in (('dark', None), ('light', 'пыль')):
            pg = page(br, srv.url, SEEN); pg.emulate_media(reduced_motion='reduce'); ready(pg); open_file(pg, 'a.ts')
            if pick: ev(pg, f"setTheme(THEMES.findIndex(t => JSON.stringify(t).toLowerCase().includes('{pick}')))")
            unfold(); time.sleep(2); print('   shot', name, ev(pg, 'themeI'))
            pg.screenshot(path=os.path.join(os.environ['SIDE_SHOTS'], name + '.png'), clip={'x': 0, 'y': 0, 'width': 520, 'height': pg.viewport_size['height']}); pg.context.close()
    stop(srv)
done('side_recalc')
