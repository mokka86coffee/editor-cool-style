# The project radar (js/scene/radar.js): the changed files of the opened folder drawn around the beacon, in place of its plain ring.
# Projects of 20, 500 and 5000 files; no changes; one change; 15 (tree) / 16 and 30 (flat view); 400 changes (hover repaint time);
# not a git folder; a file 10 levels deep (at most 4 rings, squeezed chains, a light with a count); opening by digit, by a light,
# by a row; a click on a folder opens the palette on it; a deleted file does not open; the scene's captions stay where they were;
# a narrow window; reduced motion; the nine themes.
#   python3 .claude/tests/radar.py        (RADAR_SHOTS=<folder>: also the three screenshots for the owner)
from beacon_test import *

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
BUSY = "rdBusy(true).map(r => [r.left, r.top, r.right, r.bottom])"
def cross(a, b): return a[0] < b[2] and b[0] < a[2] and a[1] < b[3] and b[1] < a[3]
def labels_clean(pg):
    labs, busy = ev(pg, LABS), ev(pg, BUSY) + ([ev(pg, "(r => [r.left, r.top, r.right, r.bottom])($('rdList').getBoundingClientRect())")] if not ev(pg, "$('rdList').hidden") else [])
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
    check('one changed file: one light, one label, one row', loaded(pg, 1) and ev(pg, "[rd.lay.files.length, document.querySelectorAll('.rd-lab').length, document.querySelectorAll('#rdList button').length]") == [1, 1, 1])
    end(srv, pg, 'one change')

    # ---- 15 → tree, 16 → flat ----
    for n, flat in ((15, False), (16, True)):
        srv, pg = fresh(br, repo(70, list(range(0, 4 * n, 4))))
        loaded(pg, n); L = ev(pg, "({flat: rd.lay.flat, rings: [...new Set(rd.lay.folds.map(f => f.d))], folds: rd.lay.folds.length, tops: new Set(rd.chg.map(f => f.path.split('/')[0])).size})")
        if flat: check('16 changes: the flat view, one ring of arcs, one arc per top folder', L['flat'] and L['rings'] == [1] and L['folds'] == L['tops'], L)
        else: check('15 changes: the folder tree', not L['flat'] and len(L['rings']) > 1, L)
        pts = {(round(x), round(y)) for _, x, y, _ in lights(pg)}
        check(f'{n} changes: no two lights in one place', len(pts) == n, len(pts))
        end(srv, pg, f'{n} changes')

    # ---- 30 changes: labels do not overlap each other, the captions, the buttons or the list; nine numbered ----
    srv, pg = fresh(br, repo(90, list(range(0, 90, 3)), deleted=[1]))
    loaded(pg, 31); labs, bad = labels_clean(pg)
    check('30 changes: flat view; some labels, none overlapping another, a caption, a button or the list', ev(pg, "rd.lay.flat") and 3 <= len(labs) <= 10 and not bad, (len(labs), bad[:2]))
    nums = ev(pg, "[...document.querySelectorAll('#rdList button i')].map(i => i.textContent).filter(Boolean)")
    check('30 changes: the list «изменено · 31», exactly nine numbered rows', nums == [str(i) for i in range(1, 10)] and 'изменено · 31' in ev(pg, "$('rdList').textContent"), nums)
    f = ev(pg, "rd.lay.list[12]"); pg.mouse.move(f['x'], f['y']); time.sleep(.3)
    labs, bad = labels_clean(pg)
    check('hover on a light: its label shown, its row lit, still no overlaps', ev(pg, "!!rd.hov && rd.hov.f === rd.lay.list[12] && rd.lay.list[12].row.classList.contains('on')")
          and any(f['path'].split('/')[-1].upper() in t.upper() for t in ev(pg, "[...document.querySelectorAll('.rd-lab.on b')].map(b => b.textContent)")) and not bad, bad[:2])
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

    # ---- a file 10 levels deep: at most 4 rings, squeezed chains, a light with a count ----
    deep = 'd/' + '/'.join(f'l{i}' for i in range(1, 10))
    extra = {f'{deep}/bottom.ts': 'x\n', 'd/l1/one.ts': 'x\n', 'd/l1/l2/two.ts': 'x\n', 'd/l1/l2/l3/three.ts': 'x\n', 'd/l1/l2/l3/l4/four.ts': 'x\n', 'chain/a/b/c/leaf.ts': 'x\n'}
    srv, pg = fresh(br, repo(4, [0], extra=extra))
    loaded(pg, 7); L = ev(pg, "({d: Math.max(...rd.lay.files.map(f => f.d), ...rd.lay.folds.map(f => f.d)), names: rd.lay.folds.map(f => f.name), deep: rd.lay.folds.filter(f => f.deep).map(f => [f.path, f.n])})")
    check('10 levels: at most 4 rings', L['d'] <= 4, L)
    check('10 levels: a chain of single folders is one arc «chain/a/b/c»', 'chain/a/b/c' in L['names'], L['names'])
    check('10 levels: the folder on the 4th ring carries one light with the count of what is deeper', len(L['deep']) == 1 and L['deep'][0][1] == 2, L['deep'])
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
    ix = ev(pg, "rd.lay.list.findIndex((f, i) => i > 0 && f.st !== 'D')"); first = ev(pg, f"rd.lay.list[{ix}].path"); key(pg, 'Alt+r')
    check('Alt+R: the radar takes the focus, the list is shown', ev(pg, "rd.focus && !$('rdList').hidden && $('rd').classList.contains('focus')"))
    key(pg, 'a'); key(pg, 'Escape')
    check('Esc leaves the focus; a letter did nothing', ev(pg, "!rd.focus && $('pal').hidden && !cur"))
    key(pg, 'Alt+r'); key(pg, str(ix + 1), .6)
    check(f'digit {ix + 1}: that file of the list opens, the radar lets go of the focus', waits(pg, f"cur && cur.path === {first!r} && !rd.focus", 'opened by digit'))
    check('the file opened: its folder is the palette\'s current one', ev(pg, f"expanded.has(dirOf({first!r}))"))
    t0 = text(pg); key(pg, 'Alt+r'); key(pg, 'x'); key(pg, 'Escape')
    check('letters typed while the radar has the focus do not reach the code', text(pg) == t0)
    f = ev(pg, "rd.lay.list.find(f => f.st === 'M' && f.path !== cur.path)")
    pg.mouse.click(f['x'], f['y']); check('a click on a light opens the file', waits(pg, f"cur && cur.path === {f['path']!r}", 'opened by click', 4))
    check('after the click the palette\'s current folder is the file\'s folder', ev(pg, f"expanded.has(dirOf({f['path']!r}))"))
    key(pg, 'Alt+r'); row = ev(pg, "rd.lay.list.findIndex(f => f.st === 'A')")
    pg.click(f'#rdList button:nth-of-type({row + 1})'); check('a click on a row of the list opens the file', waits(pg, "cur && cur.path === 'web/new.ts'", 'opened by row', 4))
    dl = ev(pg, "rd.lay.list.find(f => f.st === 'D')"); was = ev(pg, "cur.path")
    pg.mouse.move(dl['x'], dl['y']); time.sleep(.3)
    hint = ev(pg, "[...document.querySelectorAll('.rd-lab.on u')].map(u => u.textContent).join()")
    pg.mouse.click(dl['x'], dl['y']); time.sleep(.3)
    check('a deleted file: red, struck through, «удалён · Alt+G», does not open', dl['st'] == 'D' and 'удалён' in hint and 'Alt+G' in hint and ev(pg, "cur.path") == was
          and 'удалён · Alt+G' in ev(pg, "$('tag').textContent") and ev(pg, "getComputedStyle(document.querySelector('.rd-lab.on b')).textDecorationLine") == 'line-through', (hint, ev(pg, "$('tag').textContent")))
    # a save refreshes the radar
    other = ev(pg, "fileList.find(p => !rd.chg.some(f => f.path === p))"); ev(pg, f"openFile({other!r})"); wait(pg, f"cur && cur.path === {other!r}", 'other file')
    type_text(pg, 'changed\n'); save(pg)
    check('a save: the radar asks git again and shows the new change', loaded(pg, 7))
    end(srv, pg, 'open')

    # ---- the radar's keys: only Esc and plain 1–9; a field with a caret keeps its keys; the status letters ----
    srv, pg = fresh(br, repo(10, [1, 2, 3]))
    loaded(pg, 3)
    ev(pg, "palette('tree')"); wait(pg, "!$('pal').hidden", 'palette open')
    ev(pg, "(i => { i.focus(); i.value = ''; })($('pal').querySelector('input'))")
    key(pg, 'Alt+r'); pg.keyboard.type('12')
    check('Alt+R in the palette input: no radar focus, «12» lands in the input', ev(pg, "!rd.focus && $('pal').querySelector('input').value") == '12',
          ev(pg, "[rd.focus, $('pal').querySelector('input').value]"))
    key(pg, 'Escape'); wait(pg, "$('pal').hidden", 'palette closed')
    was = ev(pg, "fileList.find(p => !rd.chg.some(f => f.path === p))"); ev(pg, f"openFile({was!r})"); wait(pg, f"cur && cur.path === {was!r}", 'an unchanged file')
    key(pg, 'Alt+r')
    PREV = "(k => { const e = new KeyboardEvent('keydown', { key: k, code: k, bubbles: true, cancelable: true }); document.body.dispatchEvent(e); return e.defaultPrevented; })"
    prev = {k: ev(pg, f"{PREV}({k!r})") for k in ('F5', 'Tab')}
    rest = ev(pg, "[['ArrowDown', 'ArrowDown'], [' ', 'Space'], ['a', 'KeyA'], ['F5', 'F5'], ['F12', 'F12']].map(([key, code]) => rdKey(new KeyboardEvent('keydown', { key, code, cancelable: true })))")
    check('radar focus: F5, Tab are not default-prevented; F12 (to the editor), arrows, space, letters go on', ev(pg, "rd.focus") and not any(prev.values()) and rest == [False] * 5, (prev, rest))
    pg.keyboard.press('Shift+Digit1'); time.sleep(.3)
    check('radar focus: Shift+1 opens nothing', ev(pg, "cur ? cur.path : ''") == was, ev(pg, "cur && cur.path"))
    st = ev(pg, "[['R', ' '], ['R', 'M'], ['A', 'D'], ['D', ' '], ['M', 'D'], ['A', 'M'], ['?', '?'], ['M', ' ']].map(([x, y]) => rdSt(x, y))")
    check('status: renamed is modified; D only when the worktree letter is D (or a staged removal)', st == ['M', 'M', 'D', 'D', 'D', 'A', 'A', 'M'], st)
    end(srv, pg, 'keys')

    # ---- a narrow window; reduced motion ----
    srv, pg = fresh(br, repo(10, [1, 2]), w=820, h=800)
    time.sleep(.6); key(pg, 'Alt+r')
    check('narrow window (820 px): no radar, Alt+R does not take the focus', ev(pg, "!rd.lay && !rd.focus && getComputedStyle($('rdC')).display === 'none'"))
    end(srv, pg, 'narrow')
    srv, pg = fresh(br, repo(10, [1, 2]), motion='reduce')
    loaded(pg, 2); key(pg, 'Alt+r')
    check('reduced motion: nothing in the radar moves', ev(pg, "getComputedStyle(document.querySelector('#rdList button')).transitionDuration === '0s' && !document.getAnimations().some(a => a.effect && a.effect.target && a.effect.target.closest && a.effect.target.closest('#rd'))"))
    end(srv, pg, 'reduced motion')

    # ---- the nine themes: three status colours told apart; the screenshots ----
    srv, pg = fresh(br, repo(40, list(range(0, 30, 3)), deleted=[1], extra={'src/fresh.ts': 'x\n'}))
    loaded(pg, 12); n = ev(pg, "THEMES.length"); bad = []
    dist = lambda a, b: sum((int(a[i:i + 2], 16) - int(b[i:i + 2], 16)) ** 2 for i in (1, 3, 5)) ** .5
    for i in range(n):
        ev(pg, f"setTheme({i})"); time.sleep(.25); c = ev(pg, "rd.cols")
        dd = min(dist(c['M'], c['A']), dist(c['M'], c['D']), dist(c['A'], c['D']))
        if dd < 60: bad.append((ev(pg, "THEMES[themeI][0]"), c, round(dd)))
    check('nine themes: modified, new and deleted are pairwise distinct in each', n == 9 and not bad, bad)
    if SHOTS:
        ev(pg, "setTheme(0)"); time.sleep(.4); pg.screenshot(path=os.path.join(SHOTS, 'radar-default.png'))
        ev(pg, "setTheme(1)"); time.sleep(.4); pg.screenshot(path=os.path.join(SHOTS, 'radar-blue.png'))
    ev(pg, "setTheme(0)")
    end(srv, pg, 'themes')
done('radar')
