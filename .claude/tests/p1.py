# П1 (Документация/Модули/Сцена/Архитектура.md): the radar's full-screen canvases exist only while something is drawn on them.
# #rdC is display: none while the radar is off (rdOn() false); #rdH is display: none while no hover is drawn (rd.hDrawn false).
#   python3 .claude/tests/p1.py
from beacon_test import *

def repo(n_files, changed):
    files = {f'pkg{i % 3}/f{i}.ts': f'export const v{i} = {i};\n' for i in range(n_files)}
    d = project(files, git=True); names = sorted(files)
    for k in changed: open(os.path.join(d, names[k]), 'a').write('// one\n')
    return d

DISP = "getComputedStyle($('%s')).display"
HPIX = """(() => { const f = rd.lay.files[0], d = Math.min(devicePixelRatio || 1, 2); return rdHG.getImageData(Math.round(f.x * d), Math.round(f.y * d), 1, 1).data[3]; })()"""
BIN = build()
with browser() as br:
    srv = start(BIN, repo(10, [1, 4]), home=tempfile.mkdtemp(prefix='home-', dir=TMP)); pg = page(br, srv.url); ready(pg)
    if not ev(pg, "$('pal').hidden"): key(pg, 'Escape')
    wait(pg, "rd.lay && rd.chg.length === 2", 'two changes on the radar', 15); time.sleep(.4)
    check('radar on with changed files: #rdC shown', ev(pg, DISP % 'rdC') != 'none', ev(pg, DISP % 'rdC'))
    pg.mouse.move(5, 5); time.sleep(.3)
    check('pointer away from the radar: #rdH display none', ev(pg, DISP % 'rdH') == 'none', ev(pg, DISP % 'rdH'))
    xy = ev(pg, "[rd.lay.files[0].x + hero.getBoundingClientRect().left, rd.lay.files[0].y + hero.getBoundingClientRect().top]")
    pg.mouse.move(*xy); time.sleep(.4)
    check('hover on a radar file: #rdH shown and painted', ev(pg, "!!rd.hov") and ev(pg, DISP % 'rdH') != 'none' and ev(pg, HPIX) > 0,
          [ev(pg, "!!rd.hov"), ev(pg, DISP % 'rdH'), ev(pg, HPIX)])
    pg.mouse.move(5, 5); time.sleep(.4)
    check('pointer left: #rdH display none again', ev(pg, "!rd.hDrawn") and ev(pg, DISP % 'rdH') == 'none', ev(pg, DISP % 'rdH'))
    # the radar turned off at a wide viewport (the stage narrower than 860): #rdC goes, then comes back with the radar
    ev(pg, "W = 800; narrow = true; rdLayout()")
    check('radar off: #rdC and #rdH display none', ev(pg, DISP % 'rdC') == 'none' and ev(pg, DISP % 'rdH') == 'none', [ev(pg, DISP % 'rdC'), ev(pg, DISP % 'rdH')])
    ev(pg, "W = hero.clientWidth; narrow = W < 860; rdLayout()")
    check('radar on again: #rdC shown', ev(pg, "!!rd.lay") and ev(pg, DISP % 'rdC') != 'none', ev(pg, DISP % 'rdC'))
    check('no page errors', not pg.errs, pg.errs); pg.context.close(); stop(srv)
done('p1')
