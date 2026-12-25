# The project radar (js/scene/radar.js): the changed files of the opened folder drawn around the beacon, in place of its plain ring.
# Projects of 20, 500 and 5000 files; no changes; one change; 15 (tree) / 16 and 30 (flat view); 400 changes (hover repaint time);
# not a git folder; a file 10 levels deep (at most 4 rings, squeezed chains, no group up to 15 changes); opening by a real mouse click
# near a light and on a label; no list, no menu button, Alt+R untouched; small tinted labels; no folder names on arcs, the folder
# chip on hover (stays 5 s, opens the palette); a deleted file does not open; the scene's captions stay where they were;
# a narrow window; reduced motion; the eleven themes.
#   python3 .claude/tests/radar.py        (RADAR_SHOTS=<folder>: also the three screenshots for the owner)
from beacon_test import *
import json, subprocess

def repo(n_files, changed, deleted=(), extra=None, nest=lambda i: f'pkg{i % 7}/sub{i % 3}'):
    """A git project of n_files files, then `changed` of them modified, `deleted` removed, `extra` added (untracked)."""
    files = {f'{nest(i)}/f{i}.ts': f'export const v{i} = {i};\n' for i in range(n_files)}
    d = project(files, git=True); names = sorted(files)
    for k in changed: open(os.path.join(d, names[k]), 'a').write('// one\n// two\n')
    for k in deleted: os.remove(os.path.join(d, names[k]))
    for f, t in (extra or {}).items():
        p = os.path.join(d, f); os.makedirs(os.path.dirname(p), exist_ok=True); open(p, 'w').write(t)
    return d

LOAD = "(async () => { const t = performance.now(); await rdLoad(); return performance.now() - t; })()"
LABS = "[...document.querySelectorAll('.rd-lab')].map(e => { const r = e.getBoundingClientRect(); return [r.left, r.top, r.right, r.bottom]; })"
BUSY = "rdBusy().map(r => [r.left, r.top, r.right, r.bottom])"
def cross(a, b): return a[0] < b[2] and b[0] < a[2] and a[1] < b[3] and b[1] < a[3]
def labels_clean(pg):
    labs, busy = ev(pg, LABS), ev(pg, BUSY)
    bad = [(a, b) for i, a in enumerate(labs) for b in labs[i + 1:] if cross(a, b)] + [(a, b) for a in labs for b in busy if cross(a, b)]
    return labs, bad
def fresh(br, d, w=1440, h=900, motion='no-preference'):
    srv = start(BIN, d, home=tempfile.mkdtemp(prefix='home-', dir=TMP)); pg = page(br, srv.url)
    pg.emulate_media(reduced_motion=motion); pg.set_viewport_size({'width': w, 'height': h}); ready(pg)
    if not ev(pg, "$('pal').hidden"): key(pg, 'Escape')
    return srv, pg
def loaded(pg, n): return waits(pg, f"rd.lay && rd.chg.length === {n}", f'{n} changes on the radar', 15)
def lights(pg): return ev(pg, "rd.lay.files.map(f => [f.path, f.x, f.y, f.st])")
def end(srv, pg, what):
    check(what + ': no page errors', not pg.errs, pg.errs); pg.context.close(); stop(srv)
SHOTS = os.environ.get('RADAR_SHOTS')

BIN = build()
with browser() as br:
    # ---- opening time on 20, 500 and 5000 files with a few changes ----
    for n in (20, 500, 5000):
        srv, pg = fresh(br, repo(n, [1, n // 2, n - 1]))
        ok = loaded(pg, 3); t = ev(pg, LOAD)
        print(f'radar: {n} files, 3 changed: gitchanges + layout + paint {t:.0f} ms')
        check(f'{n} files: three lights, opened in under 1.5 s', ok and ev(pg, "rd.lay.files.length") == 3 and t < 1500, t)
        end(srv, pg, f'{n} files')

    # ---- no changes; not a git folder ----
    srv, pg = fresh(br, repo(5, []))
    check('no changes: the quiet line «изменений нет», no lights, the ring is there', waits(pg, "rd.msg === 'изменений нет' && !$('rdPath').hidden", 'quiet line')
          and ev(pg, "rd.lay.files.length === 0 && getComputedStyle($('ring')).display !== 'none'"))
    end(srv, pg, 'no changes')
    srv, pg = fresh(br, project({'a.txt': 'x\n'}))
    check('not a git folder: «папка не под git», no lights', waits(pg, "rd.msg === 'папка не под git'", 'quiet line') and ev(pg, "rd.lay.files.length === 0"))
    end(srv, pg, 'not git')

    # ---- one changed file ----
    srv, pg = fresh(br, repo(10, [3]))
    check('one changed file: one light, one label', loaded(pg, 1) and ev(pg, "[rd.lay.files.length, document.querySelectorAll('.rd-lab').length]") == [1, 1])
    check('no list on the right, no radar button in the menu', ev(pg, "!document.getElementById('rdList') && !document.getElementById('radarBtn')"))
    end(srv, pg, 'one change')

    # ---- D113: a small live beacon over the light of each modified file (DOM over the canvas), none on a new one; the lights stay put ----
    srv, pg = fresh(br, repo(10, [2, 5, 7], extra={'src/fresh.ts': 'x\n'}))
    loaded(pg, 4); before = lights(pg); mod = sorted(p for p, _, _, s in before if s == 'M')
    BC = """[...document.querySelectorAll('#rdBc .rd-bc')].map(e => { const r = e.getBoundingClientRect(), h = hero.getBoundingClientRect(), a = getComputedStyle(e, '::after');
      return [e.dataset.p, r.left - h.left, r.top - h.top, a.animationName, a.animationDelay, a.opacity]; })"""
    bc = ev(pg, BC)
    at = lambda b: any(p == b[0] and abs(x - b[1]) <= 1 and abs(y - b[2]) <= 1 for p, x, y, _ in before)
    check('D113: each modified file has an animated beacon on its light, the new file none', len(mod) == 3 and sorted(b[0] for b in bc) == mod
          and all(b[3] != 'none' and at(b) for b in bc), [bc, before])
    check('D113: the beacons are out of phase and take no pointer', len({b[4] for b in bc}) == len(bc) and ev(pg, "getComputedStyle($('rdBc')).pointerEvents") == 'none', bc)
    ev(pg, "document.querySelectorAll('#rdBc .rd-bc').forEach(e => e.d113 = 1); rdHover({ f: rd.lay.files[0] })")
    check('D113: a repaint (hover) keeps the lights in place and the same beacons (no restart)', lights(pg) == before
          and ev(pg, "[...document.querySelectorAll('#rdBc .rd-bc')].every(e => e.d113 === 1)") and len(ev(pg, BC)) == 3, lights(pg))
    pg.emulate_media(reduced_motion='reduce'); time.sleep(.1); bc = ev(pg, BC)
    check('D113: reduced motion: a still halo, no animation', bc and all(b[3] == 'none' and float(b[5]) > 0 for b in bc), bc)
    end(srv, pg, 'beacons')

    # ---- 15 → tree, 16 → flat ----
    for n, flat in ((15, False), (16, True)):
        srv, pg = fresh(br, repo(70, list(range(0, 4 * n, 4))))
        loaded(pg, n); L = ev(pg, "({flat: rd.lay.flat, rings: [...new Set(rd.lay.folds.map(f => f.d))], folds: rd.lay.folds.length, tops: Object.values(rd.chg.reduce((o, f) => (o[f.path.split('/')[0]] = (o[f.path.split('/')[0]] || 0) + 1, o), {})).filter(n => n > 1).length})")
        if flat: check('16 changes: the flat view, one ring of arcs, one arc per top folder of two files or more', L['flat'] and L['rings'] == [1] and L['folds'] == L['tops'], L)
        else: check('15 changes: the folder tree', not L['flat'] and len(L['rings']) > 1, L)
        pts = {(round(x), round(y)) for _, x, y, _ in lights(pg)}
        check(f'{n} changes: no two lights in one place', len(pts) == n, len(pts))
        end(srv, pg, f'{n} changes')

    # ---- D135: up to 15 changes every file is a light of its own (no groups), the 3 freshest labelled, the rest named on hover;
    #      past 15 the folder groups carry a label «folder · N files», a folder of one file is that file, not a group ----
    DIRS = ['a/b/c/d/e', 'a/b/c/d/f', 'a/b/x', 'a/y', 'k/l/m/n/o', 'k/p']
    d = repo(13, list(range(13)), nest=lambda i: DIRS[i % 6]); names = sorted(f'{DIRS[i % 6]}/f{i}.ts' for i in range(13))
    now = time.time(); newest = names[2], names[7], names[11]
    for k in range(13): os.utime(os.path.join(d, names[k]), (now - 1000 + k, now - 1000 + k))
    for i, p in enumerate(newest): os.utime(os.path.join(d, p), (now + 10 + i, now + 10 + i))
    srv, pg = fresh(br, d); loaded(pg, 13)
    L = ev(pg, "({files: rd.lay.files.length, deep: rd.lay.folds.filter(f => f.deep).length, hits: document.querySelectorAll('#rdHit circle').length, d: Math.max(...rd.lay.files.map(f => f.d)), labs: [...document.querySelectorAll('.rd-lab')].map(l => l.rdF.path).sort()})")
    check('D135 13 changes in 6 folders: 13 lights of their own, no group, at most 4 rings', L['files'] == 13 and L['deep'] == 0 and L['hits'] == 13 and L['d'] <= 4, L)
    check('D135 13 changes: labels on the 3 freshest files only', L['labs'] == sorted(newest), (L['labs'], sorted(newest)))
    labs, bad = labels_clean(pg); check('D135 13 changes: the labels cross nothing', not bad, bad[:2])
    if os.environ.get('D135_SHOT'): pg.screenshot(path=os.environ['D135_SHOT'])
    f = ev(pg, "rd.lay.list.find(f => !rd.labs.has(f.path) && f.path.startsWith('a/b/c/d/e/'))"); pg.mouse.move(f['x'], f['y']); time.sleep(.3)
    on = ev(pg, "[...document.querySelectorAll('.rd-lab.on')].map(l => [l.children[1].textContent, l.children[2].textContent])")
    check('D135 hover on an unlabelled light: its name and folder shown', ev(pg, f"!!rd.hov && rd.hov.f && rd.hov.f.path === {f['path']!r}") and len(on) == 1
          and on[0][0].upper() == f['path'].split('/')[-1].upper() and on[0][1].upper().endswith('D/E'), (f['path'], on))
    pg.mouse.move(5, 5)
    check('D135 the pointer leaves: the hover label is gone, the 3 stay', waits(pg, "document.querySelectorAll('.rd-lab.tmp, .rd-lab.out').length === 0 && document.querySelectorAll('.rd-lab').length === 3", 'three labels', 2))
    end(srv, pg, 'D135 13 changes')
    srv, pg = fresh(br, repo(19, list(range(19)), extra={'solo/one.ts': 'x\n'}, nest=lambda i: f'p{i % 5}/q')); loaded(pg, 20)
    L = ev(pg, """({flat: rd.lay.flat, folds: rd.lay.folds.map(fd => [fd.name, fd.n, (e => e ? e.textContent : '')([...document.querySelectorAll('.rd-fl')].find(e => e.rdFd === fd))]),
                   solo: rd.lay.files.some(f => f.path === 'solo/one.ts'), hits: document.querySelectorAll('#rdHit circle').length})""")
    check('D135 20 changes: groups, none of one file; the lone file is a light of its own', L['flat'] and L['folds'] and all(n > 1 for _, n, _ in L['folds'])
          and 'solo' not in [x[0] for x in L['folds']] and L['solo'] and L['hits'] == 20, L)
    check('D135 20 changes: every group has a label with its folder name and the number of files', all(t and nm.upper() in t.upper() and str(n) in t for nm, n, t in L['folds']), L['folds'])
    R = ev(pg, "[...document.querySelectorAll('.rd-lab, .rd-fl')].map(e => { const r = e.getBoundingClientRect(); return [r.left, r.top, r.right, r.bottom]; })"); busy = ev(pg, BUSY)
    bad = [(a, b) for i, a in enumerate(R) for b in R[i + 1:] if cross(a, b)] + [(a, b) for a in R for b in busy if cross(a, b)]
    near = ev(pg, "[...document.querySelectorAll('.rd-fl')].filter(e => { const r = e.getBoundingClientRect(), h = hero.getBoundingClientRect(); return Math.hypot(Math.max(r.left - h.left - bx, 0, bx - r.right + h.left), Math.max(r.top - h.top - by, 0, by - r.bottom + h.top)) < rd.lay.rIn; }).length")
    check('D135 20 changes: the group labels cross no file label, caption or button, and keep off the beacon', not bad and near == 0, (bad[:2], near))
    end(srv, pg, 'D135 20 changes')

    # ---- 30 changes: labels do not overlap each other, the captions or the buttons ----
    #      one time for all the files: the 3 labels go to the first of the list. Left to the millisecond each was written in, they now and then
    #      stood all around the hovered light, and its own label had no free place left
    d = repo(90, list(range(0, 90, 3)), deleted=[1]); now = time.time()
    for r, _, fs in os.walk(d):
        if '.git' not in r.split(os.sep): [os.utime(os.path.join(r, f), (now, now)) for f in fs]
    srv, pg = fresh(br, d)
    loaded(pg, 31); labs, bad = labels_clean(pg)
    check('30 changes: flat view; some labels, the rest lights; none overlapping another, a caption or a button', ev(pg, "rd.lay.flat") and 3 <= len(labs) < 31 and not bad, (len(labs), bad[:2]))
    f = ev(pg, "rd.lay.list[12]"); own = ev(pg, "rd.labs.has(rd.lay.list[12].path)"); pg.mouse.move(f['x'], f['y']); time.sleep(.3)
    labs, bad = labels_clean(pg)
    check('hover on a light without a label: its label shown, still no overlaps', not own and ev(pg, "!!rd.hov && rd.hov.f === rd.lay.list[12]")
          and any(f['path'].split('/')[-1].upper() in t.upper() for t in ev(pg, "[...document.querySelectorAll('.rd-lab.on b')].map(b => b.textContent)")) and not bad, (bad[:2], ev(pg, "[rd.hov && rd.hov.f && rd.hov.f.path, rd.lay.list[12].path, [...document.querySelectorAll('.rd-lab.on b')].map(b => b.textContent)]")))
    if SHOTS: pg.screenshot(path=os.path.join(SHOTS, 'radar-30.png'))
    end(srv, pg, '30 changes')

    # ---- 400 changes: hover repaint time ----
    srv, pg = fresh(br, repo(800, list(range(0, 800, 2))))
    loaded(pg, 400); times = []
    for i in range(0, 400, 23):
        f = ev(pg, f"rd.lay.list[{i}]"); pg.mouse.move(f['x'], f['y']); time.sleep(.08); times.append(ev(pg, 'rd.ms'))
    times.sort(); print(f'radar: 400 changes, hover repaint median {times[len(times) // 2]:.1f} ms, worst {times[-1]:.1f} ms')
    check('400 changes: hover repaints in under 16 ms', times[-1] < 16, times)
    end(srv, pg, '400 changes')

    # ---- a file 10 levels deep: at most 4 rings, squeezed chains, every file a light of its own (D135) ----
    deep = 'd/' + '/'.join(f'l{i}' for i in range(1, 10))
    extra = {f'{deep}/bottom.ts': 'x\n', 'd/l1/one.ts': 'x\n', 'd/l1/l2/two.ts': 'x\n', 'd/l1/l2/l3/three.ts': 'x\n', 'd/l1/l2/l3/l4/four.ts': 'x\n', 'chain/a/b/c/leaf.ts': 'x\n'}
    srv, pg = fresh(br, repo(4, [0], extra=extra))
    loaded(pg, 7); L = ev(pg, "({d: Math.max(...rd.lay.files.map(f => f.d), ...rd.lay.folds.map(f => f.d)), names: rd.lay.folds.map(f => f.name), deep: rd.lay.folds.filter(f => f.deep).map(f => [f.path, f.n])})")
    check('10 levels: at most 4 rings', L['d'] <= 4, L)
    check('10 levels: a chain of single folders is one arc «chain/a/b/c»', 'chain/a/b/c' in L['names'], L['names'])
    check('10 levels (D135): no group light, the files deeper than the 4th ring are lights of their own on it', not L['deep'] and ev(pg, "rd.lay.files.length === 7 && document.querySelectorAll('#rdHit circle').length === 7"), L['deep'])
    # no folder names drawn on the arcs: no text on the canvas at all
    drawn = ev(pg, "(() => { const t = []; const f = rdG.fillText; rdG.fillText = function (s, ...a) { t.push(String(s)); return f.call(this, s, ...a); }; rdPaint(); rdG.fillText = f; return t; })()")
    check('no folder text on the arcs', all(x.isdigit() for x in drawn) and not any(fd.upper().replace('/', '') in x.replace(' ', '') for fd in L['names'] for x in drawn), drawn)
    # hover on an arc: the folder's path in a chip beside it, with a spark; it stays 5 s after the pointer left, then goes
    ARC = "(() => { const f = rd.lay.folds.find(f => f.name === %r); const m = (f.a0 + f.a1) / 2; return [bx + Math.cos(m) * f.r, by + Math.sin(m) * f.r]; })()"
    pg.mouse.move(*ev(pg, ARC % 'chain/a/b/c')); time.sleep(.3)
    chip = ev(pg, "[$('rdChip').hidden, $('rdChip').textContent, getComputedStyle($('rdChip')).animationName]")
    check('hover on an arc: the chip with the folder path, a spark', chip[0] is False and chip[1].startswith('chain/a/b/c') and chip[2] == 'rdSpark', chip)
    pg.mouse.move(5, 450); time.sleep(3)
    check('the chip is still there 3 s after the pointer left', ev(pg, "!$('rdChip').hidden"))
    time.sleep(3)
    check('the chip is gone after ~6 s', ev(pg, "$('rdChip').hidden"))
    pg.mouse.move(*ev(pg, ARC % 'chain/a/b/c')); time.sleep(.3); oth = ev(pg, "rd.lay.folds.find(f => f.name !== 'chain/a/b/c' && f.d === 1).name"); pg.mouse.move(*ev(pg, ARC % oth)); time.sleep(.3)
    check('hover on another arc: the chip changes to it', ev(pg, "$('rdChip').textContent").startswith(oth + '/') and not ev(pg, "$('rdChip').hidden"), ev(pg, "$('rdChip').textContent"))
    pg.mouse.move(*ev(pg, ARC % 'chain/a/b/c')); time.sleep(.3)
    cb = ev(pg, "(r => [r.left + r.width / 2, r.top + r.height / 2])($('rdChip').getBoundingClientRect())"); pg.mouse.move(5, 450); time.sleep(.5); pg.mouse.click(*cb); time.sleep(.4)
    check('a click on the chip: the palette opens with that folder current', ev(pg, "!$('pal').hidden && palHits[palSel] && palHits[palSel].path === 'chain/a/b/c' && $('rdChip').hidden"), ev(pg, "palHits[palSel] && palHits[palSel].path"))
    key(pg, 'Escape'); wait(pg, "$('pal').hidden", 'palette closed')
    # a click on a folder arc: the palette opens on it, its row selected
    fd = ev(pg, "(() => { const f = rd.lay.folds.find(f => f.name === 'chain/a/b/c'); const m = (f.a0 + f.a1) / 2; return [bx + Math.cos(m) * f.r, by + Math.sin(m) * f.r]; })()")
    pg.mouse.click(*fd); time.sleep(.4)
    check('a click on a folder: the palette opens with that folder current', ev(pg, "!$('pal').hidden && palHits[palSel] && palHits[palSel].path === 'chain/a/b/c'"), ev(pg, "palHits[palSel] && palHits[palSel].path"))
    key(pg, 'Escape')
    end(srv, pg, 'deep')

    # ---- opening: by digit, by a light, by a row; a deleted file; Esc; letters do nothing; the scene stays put ----
    srv, pg = fresh(br, repo(30, [0, 4, 8, 12], deleted=[2], extra={'web/new.ts': 'a\nb\nc\n'}))
    loaded(pg, 6)
    GEO = "['#ring', '#tag', '#gitBtn', '#cmBtn', '.ed', '#side', '#strip'].map(s => { const r = document.querySelector(s).getBoundingClientRect(); return [s, Math.round(r.left), Math.round(r.top), Math.round(r.width), Math.round(r.height)]; })"
    g1 = ev(pg, GEO); ev(pg, "rdBox.hidden = true; rdC.style.display = 'none'"); g0 = ev(pg, GEO); ev(pg, "rdBox.hidden = false; rdC.style.display = ''")
    check('the beacon, its captions, GIT/COMMIT and the code: the same geometry with the radar as without it', g0 == g1 and ev(pg, "Math.round(parseFloat($('ring').style.left)) === Math.round(bx)"), (g0, g1))
    labs, bad = labels_clean(pg)
    check('file labels do not cross the captions and buttons of the scene', labs and not bad, bad[:2])
    nw = ev(pg, "rd.lay.list.find(f => f.path === 'web/new.ts')"); check('a new untracked file: green, +3', nw and nw['st'] == 'A' and nw['add'] == 3, nw)
    EP = "((x, y) => { const e = document.elementFromPoint(x, y); return e ? e.tagName + '#' + e.id + '.' + e.className : ''; })"
    f = ev(pg, "rd.lay.list.find(f => f.st === 'M')"); print('radar: under a light +6 px:', ev(pg, f"{EP}({f['x'] + 6}, {f['y']})"))
    pg.mouse.click(f['x'] + 6, f['y']); check('a real click 6 px off a light opens the file', waits(pg, f"cur && cur.path === {f['path']!r}", 'opened by click', 4))
    check('after the click the palette\'s current folder is the file\'s folder', ev(pg, f"expanded.has(dirOf({f['path']!r}))"))
    lb = ev(pg, "(() => { for (const l of document.querySelectorAll('.rd-lab')) { if (l.rdF.st === 'D' || (cur && l.rdF.path === cur.path)) continue; const r = l.querySelector('b').getBoundingClientRect(); return [l.rdF.path, r.left + r.width / 2, r.top + r.height / 2]; } })()")
    print('radar: under a label name:', ev(pg, f"{EP}({lb[1]}, {lb[2]})"))
    pg.mouse.move(lb[1], lb[2]); time.sleep(.3)
    check('hover on a label: its file is hovered, a pointer cursor', ev(pg, f"!!rd.hov && rd.hov.f && rd.hov.f.path === {lb[0]!r}") and ev(pg, f"getComputedStyle(document.elementFromPoint({lb[1]}, {lb[2]}).closest('.rd-lab')).cursor") != 'auto', ev(pg, f"[rd.hov && rd.hov.f && rd.hov.f.path, {lb[0]!r}, getComputedStyle(document.elementFromPoint({lb[1]}, {lb[2]}).closest('.rd-lab')).cursor]"))
    pg.mouse.click(lb[1], lb[2]); check('a real click on a label opens the file', waits(pg, f"cur && cur.path === {lb[0]!r}", 'opened by label', 4))
    # with a file open the editor stands beside the ring: a folder path never lies over the code, the tabs, the captions or a file label
    CHIP = """(() => { const c = $('rdChip'); if (c.hidden) return null; const r = c.getBoundingClientRect(), x = (a, b) => a.left < b.right && b.left < a.right && a.top < b.bottom && b.top < a.bottom;
      const over = [...rdBusy(), ...[...document.querySelectorAll('.rd-lab')].map(e => e.getBoundingClientRect())].filter(q => x(r, q)).length;
      const ed = document.querySelector('.ed').getBoundingClientRect(), pts = [[r.left + 2, r.top + 2], [r.right - 2, r.bottom - 2], [(r.left + r.right) / 2, (r.top + r.bottom) / 2]];
      return [over, pts.filter(([px, py]) => px > ed.left && px < ed.right && py > ed.top && py < ed.bottom && document.elementFromPoint(px, py) === c).length]; })()"""
    seen, badc, nfold = 0, [], ev(pg, "rd.lay.folds.length")
    for i in range(nfold):
        pg.mouse.move(*ev(pg, f"(f => {{ const m = (f.a0 + f.a1) / 2; return [bx + Math.cos(m) * f.r, by + Math.sin(m) * f.r]; }})(rd.lay.folds[{i}])")); time.sleep(.25)
        c = ev(pg, CHIP)
        if c: seen += 1
        if c and (c[0] or c[1]): badc.append((i, c))
    print(f'radar: editor open, {nfold} arcs hovered, path shown at {seen}')
    check('editor open: a folder path never covers the code, a caption, a button or a file label', not badc, badc)
    pg.mouse.move(5, 450); ev(pg, "rdChipHide()")
    dl = ev(pg, "rd.lay.list.find(f => f.st === 'D')"); was = ev(pg, "cur.path")
    pg.mouse.move(dl['x'], dl['y']); time.sleep(.3)
    hint = ev(pg, "[...document.querySelectorAll('.rd-lab.on u')].map(u => u.textContent).join()")
    pg.mouse.click(dl['x'], dl['y']); time.sleep(.3)
    check('a deleted file: red, struck through, «Alt+G» once in its label and no word, does not open', dl['st'] == 'D' and 'удалён' not in hint and hint.count('Alt+G') == 1 and ev(pg, "cur.path") == was
          and 'удалён · Alt+G' in ev(pg, "$('tag').textContent") and ev(pg, "getComputedStyle(document.querySelector('.rd-lab.on b')).textDecorationLine") == 'line-through', (hint, ev(pg, "$('tag').textContent")))
    # a save refreshes the radar
    other = ev(pg, "fileList.find(p => !rd.chg.some(f => f.path === p))"); ev(pg, f"openFile({other!r})"); wait(pg, f"cur && cur.path === {other!r}", 'other file')
    type_text(pg, 'changed\n'); save(pg)
    check('a save: the radar asks git again and shows the new change', loaded(pg, 7))
    end(srv, pg, 'open')

    # ---- Alt+R belongs to nobody: the radar does not take it; the status letters ----
    srv, pg = fresh(br, repo(10, [1, 2, 3]))
    loaded(pg, 3)
    was = ev(pg, "fileList.find(p => !rd.chg.some(f => f.path === p))"); ev(pg, f"openFile({was!r})"); wait(pg, f"cur && cur.path === {was!r}", 'an unchanged file')
    ev(pg, "addEventListener('keydown', e => { if (e.code === 'KeyR' && e.altKey) window.__altR = e.defaultPrevented; })"); t0 = text(pg); key(pg, 'Alt+r', .3)
    check('Alt+R: not default-prevented, nothing of the radar changes', ev(pg, "window.__altR") is False and ev(pg, "typeof rdFocus === 'undefined' && typeof rdKey === 'undefined' && $('pal').hidden"), ev(pg, "window.__altR"))
    st = ev(pg, "[['R', ' '], ['R', 'M'], ['A', 'D'], ['D', ' '], ['M', 'D'], ['A', 'M'], ['?', '?'], ['M', ' ']].map(([x, y]) => rdSt(x, y))")
    check('status: renamed is modified; D only when the worktree letter is D (or a staged removal)', st == ['M', 'M', 'D', 'D', 'D', 'A', 'A', 'M'], st)
    end(srv, pg, 'keys')

    # ---- D115: the radar follows git, not the tabs: two files opened by their labels, the first closed by Alt+click on its tab, then the current by Alt+W ----
    srv, pg = fresh(br, repo(60, [5, 22, 41])); loaded(pg, 3)
    RS = "(() => { rdPaint(); return [[...document.querySelectorAll('.rd-lab')].map(l => l.rdF.path).sort(), rd.lay.files.length, !!rd.hov, [...rd.bc.values()].filter(e => e.classList.contains('dm')).length]; })()"
    def lab_open(skip):
        lb = ev(pg, "(s => { for (const l of document.querySelectorAll('.rd-lab')) { if (s.includes(l.rdF.path)) continue; const r = l.querySelector('b').getBoundingClientRect(); return [l.rdF.path, r.left + r.width / 2, r.top + r.height / 2]; } })(%s)" % json.dumps(skip))
        pg.mouse.move(lb[1], lb[2]); time.sleep(.2); pg.mouse.click(lb[1], lb[2]); wait(pg, f"cur && cur.path === {lb[0]!r}", 'opened by label', 4); return lb[0]
    def tab_at(p): return ev(pg, f"(r => [r.left + r.width / 2, r.top + r.height / 2])(document.querySelector('.tab[data-i=\"' + order.findIndex(d => d.path === {p!r}) + '\"]').getBoundingClientRect())")
    s0 = ev(pg, RS); a = lab_open([]); b = lab_open([a])
    t = tab_at(a); pg.mouse.move(*t, steps=8); pg.keyboard.down('Alt'); pg.mouse.click(*t); pg.keyboard.up('Alt'); time.sleep(.5)
    s1 = ev(pg, RS)
    check('D115: Alt+click on the tab of an earlier file: every light, label and beacon stays, none dimmed', ev(pg, "order.map(d => d.path)") == [b] and s0[1] == 3 and s1 == s0, [s0, s1])
    key(pg, 'Alt+KeyW', .5); s2 = ev(pg, RS)
    check('D115: Alt+W on the current tab: the radar stays the same', ev(pg, "order.length") == 0 and s2 == s0, [s0, s2])
    end(srv, pg, 'D115 tabs')

    # ---- D115: the code field grows over the labels and shrinks back (a tall file opened, then the tabs closed): the labels come back by themselves ----
    srv, pg = fresh(br, repo(60, [5, 22, 41]), 2000, 1140); loaded(pg, 3)
    NL = "document.querySelectorAll('.rd-lab').length"
    def frames(): pg.mouse.move(5, 5); pg.mouse.move(6, 6); time.sleep(.4)          # a headless page draws frames (and so resize callbacks) only on input
    n0 = ev(pg, NL); ev(pg, "document.querySelector('.ed').style.cssText += ';top:0;bottom:0;left:0;right:0;height:auto;width:auto'"); frames(); n1 = ev(pg, NL)
    ev(pg, "document.querySelector('.ed').style.cssText = ''"); frames(); n2 = ev(pg, NL)
    check('D115: the code field covers the radar, then shrinks: the labels step aside and come back without a manual repaint', [n0, n1, n2] == [3, 0, 3], [n0, n1, n2])
    end(srv, pg, 'D115 resize')

    # ---- a narrow window; reduced motion ----
    srv, pg = fresh(br, repo(10, [1, 2]), w=820, h=800)
    time.sleep(.6)
    check('narrow window (820 px): no radar', ev(pg, "!rd.lay && getComputedStyle($('rdC')).display === 'none'"))
    end(srv, pg, 'narrow')
    srv, pg = fresh(br, repo(10, [1, 2]), motion='reduce')
    loaded(pg, 2); fd = ev(pg, "(f => { const m = (f.a0 + f.a1) / 2; return [bx + Math.cos(m) * f.r, by + Math.sin(m) * f.r]; })(rd.lay.folds[0])"); pg.mouse.move(*fd); time.sleep(.3)
    check('reduced motion: nothing in the radar moves, the chip shows without a spark', ev(pg, "!$('rdChip').hidden && getComputedStyle($('rdChip')).animationName === 'none' && !document.getAnimations().some(a => a.effect && a.effect.target && a.effect.target.closest && a.effect.target.closest('#rd'))"))
    end(srv, pg, 'reduced motion')

    # ---- the eleven themes: three status colours told apart; the screenshots ----
    srv, pg = fresh(br, repo(40, list(range(0, 30, 3)), deleted=[1], extra={'src/fresh.ts': 'x\n'}))
    loaded(pg, 12); n = ev(pg, "THEMES.length"); bad = []
    dist = lambda a, b: sum((int(a[i:i + 2], 16) - int(b[i:i + 2], 16)) ** 2 for i in (1, 3, 5)) ** .5
    for i in range(n):
        ev(pg, f"setTheme({i})"); time.sleep(.25); c = ev(pg, "rd.cols")
        md = 999 if ev(pg, "THEMES[themeI][0]") == 'уголь' else dist(c['M'], c['D'])   # «уголь»: the owner wants the radar red, as the theme, so modified is close to deleted
        dd = min(dist(c['M'], c['A']), md, dist(c['A'], c['D']))
        if dd < 60: bad.append((ev(pg, "THEMES[themeI][0]"), c, round(dd)))
    check('eleven themes: modified, new and deleted are pairwise distinct in each (but modified/deleted in «уголь»)', n == 11 and not bad, bad)
    NAME = "(b => { const c = getComputedStyle(b); return [parseFloat(c.fontSize), c.color]; })(document.querySelector('.rd-lab:not(.D) b'))"
    names = []
    for i in range(n): ev(pg, f"setTheme({i})"); time.sleep(.15); names.append(ev(pg, NAME))
    print('radar: label name size/colour by theme:', sorted({c for _, c in names}))
    check('label names: 15 px, not pure white, light in every theme', all(sz == 15 and c not in ('rgb(255, 255, 255)', '') for sz, c in names), names)
    if SHOTS:
        ev(pg, "setTheme(0)"); time.sleep(.4); pg.screenshot(path=os.path.join(SHOTS, 'radar-default.png'))
        ev(pg, "setTheme(1)"); time.sleep(.4); pg.screenshot(path=os.path.join(SHOTS, 'radar-blue.png'))
    ev(pg, "setTheme(0)")
    end(srv, pg, 'themes')
    # ---- D119: hover does not repaint the radar: a real mouse over 15 lights in ~1 s; no full clear of the base canvas, no layout,
    # the labels stay, nothing else dims (no class, the base pixel on another light unchanged); the hovered one lit on its own layer, cleared after;
    # a first click on a label opens the file; the ring name stays after the click and after the tab closes, the same labels come back ----
    SPY = r"""(() => { const c = window.d119 = { rdHover: 0, rdPaint: 0, rdLayout: 0, clear: 0, labs: 0 };
      for (const n of ['rdHover', 'rdPaint', 'rdLayout']) { const f = window[n]; window[n] = function () { c[n]++; return f.apply(this, arguments); }; }
      const cr = CanvasRenderingContext2D.prototype.clearRect; CanvasRenderingContext2D.prototype.clearRect = function () { if (this === rdG) c.clear++; return cr.apply(this, arguments); };
      new MutationObserver(ms => { for (const m of ms) c.labs += m.addedNodes.length + m.removedNodes.length; }).observe(rdLabs, { childList: true }); return true; })()"""
    POS = "Object.fromEntries([...rd.labs].map(([p, l]) => [p, [l.style.left, l.style.top]]))"
    NAME = "(s => { const r = s.getBoundingClientRect(); return s.style.display !== 'none' && s.style.visibility !== 'hidden' && r.width > 10 && !!s.textContent.trim(); })(document.getElementById('ringName'))"
    PIX = "(p => { const f = rd.lay.files.find(f => f.path === p), d = Math.min(devicePixelRatio || 1, 2); return [...rdG.getImageData(Math.round(f.x * d), Math.round(f.y * d), 1, 1).data]; })(%r)"
    HPIX = "(p => { const f = rd.lay.files.find(f => f.path === p), d = Math.min(devicePixelRatio || 1, 2); return rdHG.getImageData(Math.round(f.x * d), Math.round(f.y * d), 1, 1).data[3]; })(%r)"
    DIM = "document.querySelectorAll('.dm').length + [...document.querySelectorAll('.rd-bc, .rd-lab:not(.on):not(.out)')].filter(e => getComputedStyle(e).opacity !== '1').length"
    for w, h in ((1490, 1180), (1728, 1117)):
        d = repo(70, list(range(0, 60, 4))); srv, pg = fresh(br, d, w, h); loaded(pg, 15)
        wait(pg, "lw === hero.clientWidth && Math.abs(hero.clientHeight - lh) < 120", 'the stage built for this size'); time.sleep(.5)
        L = ev(pg, "rd.lay.list.map(f => [f.path, f.x, f.y])"); other = L[-1][0]; pg.mouse.move(5, 5); ev(pg, SPY); p0 = ev(pg, POS); px0 = ev(pg, PIX % other)
        t0 = time.time()
        for path, x, y in L[:-1]: pg.mouse.move(x, y, steps=5)
        el = time.time() - t0; c = ev(pg, "window.d119")
        hov = ev(pg, "rd.hov && rd.hov.f && rd.hov.f.path"); lit = ev(pg, HPIX % hov); on = ev(pg, "[...document.querySelectorAll('.rd-lab.on')].map(l => l.rdF.path)")
        p1 = ev(pg, POS); px1 = ev(pg, PIX % other); dim = ev(pg, DIM)
        print(f'radar: D119 {w}x{h}: a pass over 14 lights in {el:.1f} s: {c}')
        check(f'D119 {w}: a mouse pass: no full repaint of the base canvas, no layout, no label rebuilt', c['clear'] == 0 and c['rdPaint'] == 0 and c['rdLayout'] == 0 and c['labs'] <= 2 * len(L), c)
        check(f'D119 {w}: during hover every label stays where it was', p1 == p0, (p0, p1))
        check(f'D119 {w}: nothing else dims: no class, same opacity, the base pixel on another light unchanged', dim == 0 and px0 == px1, (dim, px0, px1))
        check(f'D119 {w}: the hovered file is lit on the hover layer, its label marked', hov == L[-2][0] and lit > 0 and on in ([hov], []), (hov, lit, on))
        pg.mouse.move(5, 5); time.sleep(.2)
        check(f'D119 {w}: after the pointer leaves the light is unlit', ev(pg, "rd.hov") is None and ev(pg, HPIX % hov) == 0 and not ev(pg, "document.querySelectorAll('.rd-lab.on, .rd-lab.tmp').length"))
        n0 = ev(pg, NAME); labs0 = sorted(p0)
        lb = ev(pg, "(l => { const r = l.querySelector('b').getBoundingClientRect(); return [l.rdF.path, r.left + r.width / 2, r.top + r.height / 2]; })([...rd.labs.values()].pop())")   # D135: three labels now, the last of them
        pg.mouse.move(lb[1] - 40, lb[2] + 30); pg.mouse.move(lb[1], lb[2], steps=6); pg.mouse.click(lb[1], lb[2])
        check(f'D119 {w}: the first click on a label opens the file', waits(pg, f"cur && cur.path === {lb[0]!r}", 'opened', 3))
        time.sleep(.6); n1 = ev(pg, NAME); key(pg, 'Alt+KeyW', .8); pg.mouse.move(5, 5); time.sleep(.4)
        check(f'D119 {w}: the ring name is there before the click, with the file open and after the tab closes', n0 and n1 and ev(pg, NAME), (n0, n1))
        check(f'D119 {w}: after the tab closes the same labels', sorted(ev(pg, POS)) == labs0, (labs0, sorted(ev(pg, POS))))
        # the data changes under a still pointer: the hovered file stops being changed; its light, threads and label must not stay lit
        gone = ev(pg, "rd.lay.files.find(f => !rd.labs.has(f.path)) || rd.lay.files[0]"); pg.mouse.move(gone['x'], gone['y'], steps=4); time.sleep(.3)
        h0 = ev(pg, "rd.hov && rd.hov.f && rd.hov.f.path"); subprocess.run(['git', '-C', d, 'checkout', '--', gone['path']], check=True, capture_output=True)
        ev(pg, "rdLoad()"); ok = waits(pg, "rd.chg.length === 14", '14 changes', 8); time.sleep(.2)
        stale = ev(pg, "(p => { const d = Math.min(devicePixelRatio || 1, 2); return [rd.hov && (rd.hov.f || rd.hov.fold).path, rdHG.getImageData(Math.round(p[0] * d), Math.round(p[1] * d), 1, 1).data[3], document.querySelectorAll('.rd-lab.on, .rd-lab.tmp').length]; })(%r)" % [gone['x'], gone['y']])
        check(f'D119 {w}: a file that stops being changed under a still pointer leaves no hover of it (a light that moved under the pointer may light up)', h0 == gone['path'] and ok and stale[0] != gone['path'] and (stale[0] or (stale[1] == 0 and stale[2] == 0)), (h0, gone['path'], stale))
        end(srv, pg, f'D119 {w}')
    # ---- D336: a changed file keeps its plate when it is opened: the code field at 70 % of the screen ends at the height of the lights, and the folder
    # name, pushed along the ring by the field, stands right beside the left light; every near place was taken and the plate was dropped ----
    d0 = project({'app/utils/utils.ts': ''.join(f'export const part{i} = (path?: string[]) => path?.join("$") || "{i}";\n' for i in range(120)),
                  'app/components/CanvasGrid/CanvasGrid.tsx': 'export const a = 1;\n' * 9, 'app/plain.ts': 'let x\n'}, git=True)
    U, G = 'app/utils/utils.ts', 'app/components/CanvasGrid/CanvasGrid.tsx'
    for f in (U, G): open(os.path.join(d0, f), 'a').write('// one\n')
    d = os.path.join(tempfile.mkdtemp(dir=TMP), 'frontend'); os.rename(d0, d)       # the length of the folder name matters: it is the owner's
    PLATES = """[...rd.labs].map(([p, e]) => { const r = e.getBoundingClientRect(), b = e.querySelector('b'), q = b.getBoundingClientRect(), s = getComputedStyle(e), f = e.rdF, h = hero.getBoundingClientRect();
      return { p, name: b.textContent, seen: q.width > 20 && q.height > 8 && s.opacity === '1' && s.visibility === 'visible', inside: r.left >= 0 && r.top >= 0 && r.right <= innerWidth && r.bottom <= innerHeight,
        far: Math.round(Math.hypot(Math.max(r.left - h.left - f.x, 0, f.x + h.left - r.right), Math.max(r.top - h.top - f.y, 0, f.y + h.top - r.bottom))) }; })"""
    for w, h in ((1440, 900), (1728, 1000)):
        srv, pg = fresh(br, d, w, h); loaded(pg, 2)
        for th in ('планета', 'маяк'):
            for eh in (0, 1):
                ev(pg, f"setTheme(THEMES.findIndex(t => t[0] === {th!r}))"); ev(pg, f"setEdH({eh})"); bad = []
                def plates(what):
                    pg.mouse.move(5, 5); pg.mouse.move(6, 6); time.sleep(.5); q = ev(pg, PLATES); _, cr = labels_clean(pg)
                    if sorted(x['name'] for x in q) != ['CanvasGrid.tsx', 'utils.ts'] or not all(x['seen'] and x['inside'] and x['far'] <= 130 for x in q) or cr: bad.append((what, q, cr))
                for f in (U, G, 'app/plain.ts', U): ev(pg, f"openFile({f!r})"); wait(pg, f"cur && cur.path === {f!r}", 'opened'); plates('open ' + f)
                key(pg, 'Meta+KeyS', 1); plates('saved'); key(pg, 'Alt+KeyW', .5); plates('closed')
                check(f'D336 {w}, «{th}», code field {(45, 70)[eh]} %: both changed files keep their plates, by their lights, off the code: opened, another opened, saved, closed', not bad, bad[:2])
        end(srv, pg, f'D336 {w}')

    # ---- D136: the owner's layout: 12 changed files deep in long folders, one of them open and saved (its long caption in the beacon's middle),
    # a long code in the editor, 1740x1040; the long folder lines made every label too wide, none was shown: now at least three, shortened if need be ----
    B = 'app/components/table/tableStyled/newRealization/row/cell/utils/getJsxElementData/helpers/renderers/'
    P = [B + p for p in ('row/cell/utils/getJsxElementData.tsx', 'row/cell/utils/formatCellValue.ts', 'row/cell/CellContent.tsx', 'row/cell/CellWrapper.tsx',
         'row/RowWrapper.tsx', 'row/RowActions.tsx', 'header/HeaderCell.tsx', 'header/HeaderRow.tsx', 'body/TableBody.tsx', 'hooks/useColumnWidths.ts',
         'store/slices/tableSlice.ts', 'api/client/requests.ts')]
    code = ''.join(f'export const getJsxElementDataPart{i} = (row: RowData, column: ColumnDefinition, index: number) => renderCell(row[column.key], {{ index, column }});\n' for i in range(400))
    files = {p: (code if not i else f'export const v{i} = {i};\n') for i, p in enumerate(P)}; files.update({f'lib/other/f{i}.ts': 'x\n' for i in range(20)})
    d = project(files, git=True)
    for i, p in enumerate(P):
        fp = os.path.join(d, p); open(fp, 'a').write('// one\n'); t = time.time() - 600 + i * 30; os.utime(fp, (t, t))
    srv, pg = fresh(br, d, 1740, 1040); loaded(pg, 12)
    ev(pg, f"openFile({P[0]!r})"); wait(pg, f"cur && cur.path === {P[0]!r}", 'the long file open'); key(pg, 'Meta+KeyS', 1.5)
    labs, bad = labels_clean(pg)                                                    # no repaint asked for: what the owner sees
    tag = ev(pg, "(r => [r.left, r.top, r.right, r.bottom])($('tag').getBoundingClientRect())")
    own = ev(pg, f"rd.labs.has({P[0]!r})")                                          # the freshest: the file just saved
    print(f'radar: D136 1740x1040, 12 deep files: {len(labs)} labels, the saved file labelled: {own}')
    check('D136: deep files with long folders, a long caption in the middle: three labels, none over the caption, a button, a light or another label',
          len(labs) >= 3 and not bad and not any(cross(a, tag) for a in labs), (labs, bad, tag))
    if os.environ.get('D136_SHOT'): pg.screenshot(path=os.environ['D136_SHOT'])
    end(srv, pg, 'D136')
    # ---- the labels against the folder name, GIT and COMMIT: 24 px clear in the theme with the beacon and in the themes with an object of
    # their own (1, 3, 8 files; one light taken round the circle); a dark plate with a strip in the colour of the state ----
    GAP = """(() => { const R = s => [...document.querySelectorAll(s)].filter(e => !e.closest('[hidden]') && getComputedStyle(e).visibility !== 'hidden').map(e => e.getBoundingClientRect()).filter(r => r.width >= 1 && r.height >= 1);
      const gap = (a, b) => Math.hypot(Math.max(0, a.left - b.right, b.left - a.right), Math.max(0, a.top - b.bottom, b.top - a.bottom)), P = R('#tag, #gitBtn, #cmBtn');
      return R('.rd-lab, .rd-fl').map(a => Math.round(Math.min(...P.map(q => gap(a, q))) * 10) / 10); })()"""
    TURN = """(() => { const f = rd.lay.files[0], out = []; let none = 0; for (let d = 0; d < 360; d += 5) { f.a = d * Math.PI / 180; rd.pos.clear(); rdGeo(); rdPaint(); const g = %s; if (g.length) out.push([d, ...g]); else none++; } return [out, none]; })()""" % GAP
    for n in (1, 3, 8):
        srv, pg = fresh(br, repo(40, list(range(0, n * 4, 4)))); loaded(pg, n)
        for t in ev(pg, "THEMES.map((t, i) => i).filter(i => !i || (SCENES[THEMES[i][5]] || {}).own)"):
            ev(pg, f"setTheme({t})"); time.sleep(.6); ev(pg, "rd.pos.clear(); rdPaint()"); th = ev(pg, "THEMES[themeI][0]"); g = ev(pg, GAP)
            print(f'radar: «{th}», {n} files: {len(g)} labels, px to the name and the buttons: {g}')
            check(f'plate: «{th}», {n} files: labels at least 24 px off the name, GIT and COMMIT', g and min(g) >= 23.5, g)
            if n == 1:
                out, none = ev(pg, TURN); near = [o for o in out if min(o[1:]) < 23.5]
                print(f'radar: «{th}», a light at 72 angles: {len(near)} labels nearer than 24 px, least {min(min(o[1:]) for o in out)}, no label at {none}')
                check(f'plate: «{th}», a light at 72 angles: its label at least 24 px off the name, GIT and COMMIT', not near, near)
        end(srv, pg, f'plate {n}')
    # ---- the outline on hover: the plate of the file and a ring round its light come up together, in the colour of the state, and fade out when
    # the pointer leaves; CSS transitions only: no timer and no frame loop of the radar's own; a deleted file's hint keeps the 24 px ----
    GLOW = """(() => { const o = [...document.querySelectorAll('.rd-hv')], on = o.filter(e => e.classList.contains('on')), l = document.querySelector('.rd-lab.on'), c = l && getComputedStyle(l, '::after'), h = hero.getBoundingClientRect(), r = on[0] && on[0].getBoundingClientRect(), f = rd.hov && rd.hov.f;
      return { rings: o.length, on: on.length, op: o.map(e => +getComputedStyle(e).opacity), lab: l && l.rdF.path, lop: c && c.content !== 'none' ? +c.opacity : 0, bw: c && c.borderTopWidth, col: c && c.borderTopColor.replace(/ /g, ''), rcol: on[0] && getComputedStyle(on[0]).borderTopColor.replace(/ /g, ''),
        want: f && 'rgb(' + rdRGB(rd.cols[f.st]) + ')', off: r && f ? Math.hypot(r.left + r.width / 2 - h.left - f.x, r.top + r.height / 2 - h.top - f.y) : -1 }; })()"""
    LIT = f"(g => g.on === 1 && Math.max(...g.op) === 1 && g.lop === 1)({GLOW})"
    DARK = f"(g => g.rings === 2 && g.on === 0 && Math.max(...g.op) === 0 && !g.lab)({GLOW}) && !document.querySelector('.rd-lab.tmp, .rd-lab.out') && !document.getAnimations().some(a => a.effect.target && a.effect.target.closest('#rdLabs, .rd-hv'))"
    COUNT = """(() => { const c = window.hvN = { raf: 0, timer: 0 }, mine = () => /scene\\/radar\\.js/.test(new Error().stack);
      for (const [n, k] of [['requestAnimationFrame', 'raf'], ['setTimeout', 'timer'], ['setInterval', 'timer']]) { const f = window[n]; window[n] = function () { if (mine()) c[k]++; return f.apply(window, arguments); }; } return true; })()"""
    def glow_ok(g, p): return g['lab'] == p and g['off'] <= 2 and g['bw'] == '1px' and g['col'] == g['rcol'] == g['want']
    srv, pg = fresh(br, repo(20, [1, 3, 5, 7], deleted=[9], extra={'src/fresh.ts': 'x\n'})); loaded(pg, 6); ev(pg, COUNT)
    for t in (0, 9):
        ev(pg, f"setTheme({t})"); time.sleep(.8); th = ev(pg, "THEMES[themeI][0]"); pg.mouse.move(5, 5); ev(pg, "hvN.raf = hvN.timer = 0; true")
        for q in ev(pg, "(h => rd.lay.files.map(f => [f.path, f.st, f.x + h.left, f.y + h.top, rd.labs.has(f.path)]))(hero.getBoundingClientRect())"):
            pg.mouse.move(q[2], q[3]); lit = waits(pg, LIT, 'the outline', 2); g = ev(pg, GLOW)
            check(f'outline: «{th}», hover on a light ({q[1]}, own label {q[4]}): a ring round it and a frame round its plate, in its colour', lit and glow_ok(g, q[0]), g)
        lb = ev(pg, "(l => { const r = l.getBoundingClientRect(); return [l.rdF.path, r.left + r.width / 2, r.top + r.height / 2]; })([...rd.labs.values()].find(l => l.rdF.st !== 'D'))")
        pg.mouse.move(5, 5); check(f'outline: «{th}», the pointer leaves: both gone, the label of the hover too, nothing animated', waits(pg, DARK, 'no outline', 2), ev(pg, GLOW))
        pg.mouse.move(lb[1], lb[2]); lit = waits(pg, LIT, 'the outline', 2); g = ev(pg, GLOW)
        check(f'outline: «{th}», hover on a label: the same outline', lit and glow_ok(g, lb[0]), g)
        time.sleep(2); n = ev(pg, "hvN"); run = ev(pg, "document.getAnimations().filter(a => a.effect.target && a.effect.target.closest('#rdLabs, .rd-hv')).length")
        check(f'outline: «{th}», the passes and a hover held for 2 s: no timer, no frame asked by the radar, nothing animated', n == {'raf': 0, 'timer': 0} and run == 0, (n, run))
        ev(pg, "rdPaint()"); g = ev(pg, GLOW); check(f'outline: «{th}», a repaint under a still pointer keeps the ring', g['on'] == 1 and max(g['op']) == 1, g)
        pg.mouse.click(lb[1], lb[2]); check(f'outline: «{th}», a click on a label opens its file', waits(pg, f"cur && cur.path === {lb[0]!r}", 'opened', 4))
        pg.mouse.move(5, 5); key(pg, 'Alt+KeyW', .8)
    FLASH = """(async () => { const f = rd.lay.files.find(f => !rd.labs.has(f.path)), o = () => +getComputedStyle(el).opacity, tick = () => new Promise(r => requestAnimationFrame(r)); rd.hov = { f }; rdHoverPaint(); const el = rd.tmp, t = performance.now();
      const up = el.getAnimations()[0]; up.pause(); up.currentTime = 60; const at = o(); rd.hov = null; rdHoverPaint(); let top = o(); while (el.isConnected && performance.now() - t < 2000) { top = Math.max(top, o()); await tick(); } return [at, top, el.isConnected]; })()"""
    fl = ev(pg, FLASH)                                                              # its coming up is held at 60 ms, so a slow frame does not matter
    check('outline: the pointer leaves while the label of the hover is still coming up: it fades from where it was, no flash', 0 < fl[0] < .9 and fl[1] <= fl[0] + .02 and not fl[2], fl)
    end(srv, pg, 'outline')
    HINT = """(() => { const f = rd.lay.files[0], out = []; let n = 0; for (let d = 0; d < 360; d += 5) { f.a = d * Math.PI / 180; rd.pos.clear(); rd.hov = null; rdGeo(); rdPaint(); if (!rd.labs.size) continue; n++;
      const l = [...rd.labs.values()][0], a = l.getBoundingClientRect(); rd.hov = { f }; rdHoverPaint(); const b = l.getBoundingClientRect(), g = %s, h = hero.getBoundingClientRect(), x = f.x + h.left;
      if (Math.min(...g) < 23.5 || b.left < h.left || b.right > h.right || (b.left < x && b.right > x) || !l.children[0].textContent.endsWith('Alt+G')) out.push([d, g, a.width, b.width]); }
      rd.hov = null; rdHoverPaint(); return [n, out]; })()""" % GAP
    srv, pg = fresh(br, repo(20, [], deleted=[9], nest=lambda i: f'components/pkg{i % 7}')); loaded(pg, 1)
    for t in (0, 9):
        ev(pg, f"setTheme({t})"); time.sleep(.6); n, bad = ev(pg, HINT); print(f'radar: a deleted file hovered at {n} angles: {len(bad)} plates too near')
        check(f'outline, theme {t}: the plate of a hovered deleted file, «Alt+G» in it, 24 px off the name and the buttons, off its light', n > 30 and not bad, bad[:6])
    end(srv, pg, 'outline deleted')
    LOOK = """(() => { const alpha = c => { const m = c.match(/[\\d.]+/g).map(Number); return m.length > 3 ? m[3] : 1; };
      return ['M', 'A', 'D'].map(st => { const f = rd.lay.files.find(f => f.st === st), l = rdLabEl(f); rdLabs.appendChild(l); const s = getComputedStyle(l), t = [...l.children].map(e => getComputedStyle(e).textTransform);
        const r = { st, a: alpha(s.backgroundColor), bd: s.backdropFilter, w: s.borderLeftWidth, c: s.borderLeftColor.replace(/ /g, ''), want: 'rgb(' + rdRGB(rd.cols[st]) + ')', u: l.children[0].textContent, t }; l.remove(); return r; }); })()"""
    srv, pg = fresh(br, repo(20, [1, 5], deleted=[9], extra={'src/fresh.ts': 'x\n'})); loaded(pg, 4)
    for t in (0, 1, 9):
        ev(pg, f"setTheme({t})"); time.sleep(.3); K = ev(pg, LOOK)
        check(f'plate, theme {t}: a dark plate without a blur, a 2 px strip in the colour of the state, names as they are, counts without a word',
              all(k['a'] >= .6 and k['bd'] == 'none' and k['w'] == '2px' and k['c'] == k['want'] and set(k['t']) == {'none'} for k in K)
              and [k['u'] for k in K] == ['+2', '+1', '−1'], K)
    # «планета» is a light grey-green scene: its plate is in the tone of the scene, not black; the contrast is taken over pure white, the worst that can lie under it
    TONE = """(() => { const cv = document.createElement('canvas').getContext('2d', { willReadFrequently: true }), px = (...cs) => { cv.fillStyle = '#fff'; cv.fillRect(0, 0, 1, 1); for (const c of cs) { cv.fillStyle = c; cv.fillRect(0, 0, 1, 1); } return [...cv.getImageData(0, 0, 1, 1).data].slice(0, 3); };
      const L = p => { const [r, g, b] = p.map(v => (v /= 255) <= .04045 ? v / 12.92 : ((v + .055) / 1.055) ** 2.4); return .2126 * r + .7152 * g + .0722 * b; };
      return ['M', 'A', 'D'].map(st => { const l = rdLabEl(rd.lay.files.find(f => f.st === st)); rdLabs.appendChild(l); const s = getComputedStyle(l), bg = s.backgroundColor, k = q => (L(px(bg, getComputedStyle(l.querySelector(q)).color)) + .05) / (L(px(bg)) + .05);
        const r = { st, bg, name: k('b'), path: k('i'), top: s.borderTopColor, bf: s.backdropFilter, f: s.filter }; l.remove(); return r; }); })()"""
    BLACK = 'rgba(8, 12, 16, 0.93)'
    for t in range(11):
        ev(pg, f"setTheme({t})"); time.sleep(.2); K = ev(pg, TONE); nm = ev(pg, 'THEMES[themeI][0]')
        if nm == 'планета':
            rgb = [[float(x) for x in k['bg'][k['bg'].index('(') + 1:-1].split(',')][:3] for k in K]
            check('plate, «планета»: grey-green in the tone of the scene, not black; the name at least 7:1, the path 4.5:1; no filter',
                  all(min(c) >= 18 and c[1] > c[0] for c in rgb) and all(k['name'] >= 7 and k['path'] >= 4.5 and k['bf'] == k['f'] == 'none' for k in K), K)
        else: check(f'plate, «{nm}»: the dark plate as it was', all(k['bg'] == BLACK and k['top'] == 'rgba(255, 255, 255, 0.09)' for k in K), K)
    end(srv, pg, 'plate look')
    srv, pg = fresh(br, repo(40, list(range(0, 32, 2)))); loaded(pg, 16)
    check('plate: the label of a group lies on the same plate', ev(pg, "(() => { const g = document.querySelector('.rd-fl'), l = document.querySelector('.rd-lab'), c = e => getComputedStyle(e).backgroundColor; return !!g && !!l && c(g) === c(l) && c(g) !== 'rgba(0, 0, 0, 0)'; })()"))
    ev(pg, "setTheme(9)"); time.sleep(.5)
    check('plate, «планета»: the label of a group lies on the same grey-green plate', ev(pg, "(() => { const g = document.querySelector('.rd-fl'), l = document.querySelector('.rd-lab'), c = e => getComputedStyle(e).backgroundColor; return !!g && !!l && c(g) === c(l) && c(g) !== 'rgba(8, 12, 16, 0.93)'; })()"))
    end(srv, pg, 'plate group')
    long = 'app/hoc/WithGridSelection/context/' + 'WithGridSelectionContextProviderValue' * 3 + '.tsx'
    d = project({long: 'x\n'}, git=True); open(os.path.join(d, long), 'a').write('// y\n' * 120)
    srv, pg = fresh(br, d); loaded(pg, 1)
    r = ev(pg, """(() => { const f = rd.lay.files[0], h = hero.getBoundingClientRect(), out = []; for (let a = 0; a < 360; a += 15) { f.a = a * Math.PI / 180; rd.pos.clear(); rdGeo(); rdPaint();
      const l = document.querySelector('.rd-lab'); if (!l) continue; const r = l.getBoundingClientRect(), k = [...l.children].map(e => e.getBoundingClientRect().right); out.push([a, r.left >= h.left && r.right <= h.right && Math.max(...k) <= r.right + .5, l.children[1].textContent]); } return out; })()""")
    check('plate: a very long name stays whole and inside the scene and its plate, at every angle where it has a label', r and all(x[1] and x[2] == long.split('/')[-1] for x in r), r)
    end(srv, pg, 'plate long name')
    # ---- D154: opening the commit window ("git add -A", D144) keeps every changed file on the radar: a moved file becomes one staged
    # rename R in git status, and its old place (deleted) used to vanish once the radar asked git again; ten openings, a reload at each ----
    d = repo(12, [0, 4, 7], [2, 9], {'src/newdir/n1.ts': 'export const n = 1;\n', 'top.ts': 'x\n'})
    for c in (['user.name', 't'], ['user.email', 't@t']): subprocess.run(['git', '-C', d, 'config'] + c, check=True)
    names = sorted(f for f in subprocess.run(['git', '-C', d, 'ls-files'], capture_output=True, text=True).stdout.split())
    os.makedirs(os.path.join(d, 'moved'), exist_ok=True); os.rename(os.path.join(d, names[5]), os.path.join(d, 'moved', 'f2.ts'))
    srv, pg = fresh(br, d); loaded(pg, 9)
    CHG = "rd.chg.map(f => f.path).sort()"; base = ev(pg, CHG); lost = []
    for run in range(10):
        key(pg, 'Alt+k'); ev(pg, "rdLoad()")                                       # a reload while the window stages everything
        wait(pg, "!$('cm').hidden && (cm.phase === 'ready' || cm.phase === 'bad')", 'the commit window', 15)
        ev(pg, "rdLoad()"); time.sleep(.3); a = ev(pg, CHG); key(pg, 'Escape', .3); ev(pg, "rdLoad()"); time.sleep(.3); b = ev(pg, CHG)
        if a != base or b != base: lost.append((run, sorted(set(base) - set(a)), sorted(set(base) - set(b))))
    st = subprocess.run(['git', '-C', d, 'status', '--porcelain'], capture_output=True, text=True).stdout
    check('D154: after the commit window staged a move (R in git status) the radar still has all 9 changed files, the old place deleted, ten openings',
          len(base) == 9 and not lost and 'R  ' in st and ev(pg, f"(rd.chg.find(f => f.path === {names[5]!r}) || {{}}).st") == 'D', (lost, st))
    end(srv, pg, 'D154')
done('radar')
