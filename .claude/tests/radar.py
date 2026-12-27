# The project radar (js/scene/radar.js): the changed files of the opened folder, a column of names (D485): on the object of the theme where the name and the
# buttons stand beside it («планета»), to the left of the ring where they stand inside it («маяк»). A row a file, 15 seen at once, the rest by the wheel or by
# the thumb; every row seen is on top at both heights of the code, on the object over the code too (D487), and opens its file; the folder that tells files of one name apart; the hover in the caption
# (#tag) and back; no ground under the rows; nothing at work at rest; the bottom row and the narrow window; the states of git; the commit window (D154).
#   python3 .claude/tests/radar.py
from beacon_test import *
import subprocess

def repo(n_files, changed, deleted=(), extra=None, nest=lambda i: f'pkg{i % 7}/sub{i % 3}'):
    """A git project of n_files files, then `changed` of them modified, `deleted` removed, `extra` added (untracked)."""
    files = {f'{nest(i)}/f{i}.ts': f'export const v{i} = {i};\n' for i in range(n_files)}
    d = project(files, git=True); names = sorted(files)
    for k in changed: open(os.path.join(d, names[k]), 'a').write('// one\n// two\n')
    for k in deleted: os.remove(os.path.join(d, names[k]))
    for f, t in (extra or {}).items():
        p = os.path.join(d, f); os.makedirs(os.path.dirname(p), exist_ok=True); open(p, 'w').write(t)
    return d
def fresh(br, d, w=1440, h=900, motion=None):
    srv = start(BIN, d, home=tempfile.mkdtemp(prefix='home-', dir=TMP)); pg = page(br, srv.url)
    pg.emulate_media(reduced_motion=motion); pg.set_viewport_size({'width': w, 'height': h}); ready(pg)
    if not ev(pg, "$('pal').hidden"): key(pg, 'Escape')
    return srv, pg
def loaded(pg, n): return waits(pg, f"rd.lay && rd.chg.length === {n}", f'{n} changes on the radar', 15)
def end(srv, pg, what):
    check(what + ': no page errors', not pg.errs, pg.errs); pg.context.close(); stop(srv)
def theme(pg, name, eh=0):
    ev(pg, f"setTheme(THEMES.findIndex(t => t[0] === {name!r}))"); ev(pg, f"setEdH({eh})"); time.sleep(.6)
# the rows seen: path, text, folder, the middle of the letters, whether the row itself is on top at its two ends and its middle, the box
ROWS = """[...rdRows.children].filter(g => !g.hidden && !rdList.hidden).map(g => { const b = g.getBoundingClientRect(), y = b.top + b.height / 2;
  const on = [b.left + 3, b.left + b.width / 2, b.right - 3].map(x => { const e = document.elementFromPoint(x, y); return e && e.closest('.rd-row') === g; });
  return { p: g.rdF.path, st: g.rdF.st, t: g.textContent, dir: g.querySelector('.rd-w').textContent, fs: parseFloat(getComputedStyle(g).fontSize), x: b.left + b.width / 2, y, on: on.every(Boolean), box: [b.left, b.top, b.right, b.bottom], cur: g.classList.contains('cur'), r: parseFloat(getComputedStyle(g.querySelector('i'), '::before').width) }; })"""
TAG = "[$('tagS').textContent, $('tagM').textContent, $('coords').textContent]"
THUMB = "(b => b.width ? [b.left + b.width / 2, b.top + b.height / 2, b.height] : null)(rdThumb.getBoundingClientRect())"
def lens(paths, size):
    """The order of the column: by the number of letters, by turns from the top and from the bottom to the middle."""
    q = sorted(sorted(paths), key=lambda p: size[p]); return q[::2] + q[1::2][::-1]
BIN = build()
with browser() as br:
    # ---- opening time; no changes; not a git folder ----
    for n in (20, 5000):
        srv, pg = fresh(br, repo(n, [1, n // 2, n - 1])); ok = loaded(pg, 3); t = ev(pg, "(async () => { const t = performance.now(); await rdLoad(); return performance.now() - t; })()")
        check(f'{n} files: three rows, read and drawn in under 1.5 s', ok and len(ev(pg, ROWS)) == 3 and t < 1500, t); end(srv, pg, f'{n} files')
    srv, pg = fresh(br, repo(5, [])); check('no changes: the quiet line, no rows', waits(pg, "rd.msg === 'изменений нет' && !$('rdPath').hidden", 'quiet line') and not ev(pg, ROWS)); end(srv, pg, 'no changes')
    srv, pg = fresh(br, project({'a.txt': 'x\n'})); check('not a git folder: said so, no rows', waits(pg, "rd.msg === 'папка не под git'", 'quiet line') and not ev(pg, ROWS)); end(srv, pg, 'no git')

    # ---- the short names at the top and the bottom, the long ones in the middle ----
    ab = {f'{"abcdefghijklmno"[i] * (1 + i * 7 % 15)}.ts': 'x\n' for i in range(15)}; d = project(ab, git=True)
    for f in ab: open(os.path.join(d, f), 'a').write('// one\n')
    srv, pg = fresh(br, d); loaded(pg, 15); ln = ev(pg, "[...rdRows.children].filter(g => !g.hidden).map(g => g.rdF.name.length + g.rdF.dir.length)"); m = ln.index(max(ln)) if ln else 0
    check('15 files: the labels grow to the middle row and shrink below it', len(ln) == 15 and 5 <= m <= 9 and ln[:m + 1] == sorted(ln[:m + 1]) and ln[m:] == sorted(ln[m:], reverse=True), ln); end(srv, pg, 'lengths')

    # ---- 1 to 30 files: a row a file, 15 at most, the thumb only past that; the wheel and the thumb ----
    for n in (1, 6, 15, 17, 30):
        srv, pg = fresh(br, repo(70, list(range(n)))); loaded(pg, n)
        for th in ('планета', 'маяк'):
            theme(pg, th); R = ev(pg, ROWS); what = f'{n} files, «{th}»'
            a = lens(ev(pg, "rd.chg.map(f => f.path)"), ev(pg, "Object.fromEntries(rd.chg.map(f => [f.path, f.name.length + f.dir.length]))"))
            check(f'{what}: {min(n, 15)} rows, the shortest at the top and at the bottom, the longest in the middle', [r['p'] for r in R] == a[:15] and len(R) == min(n, 15), len(R))
            check(f'{what}: every row is on top', all(r['on'] for r in R), [r for r in R if not r['on']][:2])
            tb = ev(pg, THUMB); check(f'{what}: the thumb only past 15 files', bool(tb) == (n > 15), tb)
            if n <= 15: continue
            check(f'{what}: the thumb is to the right of the names', tb[0] > max(r['box'][2] for r in R), tb)
            pg.mouse.move(R[7]['x'], R[7]['y']); pg.mouse.wheel(0, 60); time.sleep(.2); a = ev(pg, 'rd.top'); check(f'{what}: the wheel scrolls', a > 0 and [r['p'] for r in ev(pg, ROWS)] == ev(pg, "rd.lay.files.map(f => f.path)")[a:a + 15], a)
            check(f'{what}: the caption tells of the file that came under the still pointer', ev(pg, 'rd.hov.path') == ev(pg, ROWS)[7]['p'] and ev(pg, TAG)[1] == ev(pg, 'base(rd.hov.path)'), ev(pg, TAG))
            pg.mouse.wheel(0, 4000); time.sleep(.2); check(f'{what}: the wheel stops at the last file', ev(pg, 'rd.top') == n - 15 and all(r['on'] for r in ev(pg, ROWS)), ev(pg, 'rd.top'))
            tb = ev(pg, THUMB); pg.mouse.move(tb[0], tb[1]); pg.mouse.down(); pg.mouse.move(tb[0] + 40, tb[1] - 400, steps=5); up = ev(pg, 'rd.top')
            pg.mouse.move(tb[0], tb[1], steps=5); down = ev(pg, 'rd.top'); pg.mouse.move(tb[0], tb[1] - 400); pg.mouse.up(); pg.mouse.move(tb[0], tb[1] + 50); time.sleep(.1)
            check(f'{what}: the thumb is dragged up, back down, and let go', [up, down, ev(pg, 'rd.top')] == [0, n - 15, 0], [up, down, ev(pg, 'rd.top')]); pg.mouse.move(5, 5)
        end(srv, pg, f'{n} files')

    # ---- the place, both heights of the code, two windows: on the object, or to the left of the ring; every row on top and a click on it opens the file ----
    CODE = ''.join(f'export const part{i} = (path?: string[]) => path?.join("$") || "{i}";\n' for i in range(120))
    srv, pg = fresh(br, repo(60, list(range(16)), extra={'long.ts': CODE})); loaded(pg, 17); open_file(pg, 'long.ts')
    for w, h in ((1440, 900), (1728, 1000)):
        resize(pg, w, h); time.sleep(.5)
        for th in ('планета', 'маяк', 'кольцо', 'пыль', 'гроза'):
            for eh in (0, 1):
                theme(pg, th, eh); R = ev(pg, ROWS); g = ev(pg, "(o => ({ bx: bx + o.left, by: by + o.top, RAD, own: 'ownRow' in document.documentElement.dataset, ed: $('ed').getBoundingClientRect().bottom, hold: sceneHold()['.ed'].bottom, git: $('gitBtn').getBoundingClientRect().left }))(hero.getBoundingClientRect())"); what = f'{w}, «{th}», {(52, 70)[eh]} %'
                full = g['own'] or not eh; check(f'{what}: {15 if full else "some"} rows, all on top' + ('' if g['own'] else ', none on the code'), (len(R) == 15 if full else len(R) >= 4) and all(r['on'] and (g['own'] or r['box'][1] >= g['hold']) for r in R), (len(R), [r for r in R if not r['on']][:2]))
                if g['own']:                                                       # D487: the owner's mockup, in the radii of the object
                    tall, fs = (R[-1]['box'][3] - R[0]['box'][1]) / g['RAD'] / 2, [r['fs'] / g['RAD'] / 2 for r in R]
                    check(f'{what}: from the top of the object to its bottom, the middle of the column in the middle of the object', tall >= .8 and abs(R[7]['y'] - g['by']) < 3, tall)
                    check(f'{what}: the letters .04 of the object, smaller toward the ends', .04 <= fs[7] <= .042 and max(fs) == fs[7] and fs[0] < fs[7] * .9 and fs[14] < fs[7] * .9, fs)
                    r = next(r for r in R if r['p'] != 'long.ts'); on_code = r['y'] < g['ed']; pg.mouse.click(r['x'], r['y'])
                    check(f'{what}: a click on the top row{", over the code," if on_code else ""} opens its file', waits(pg, f"cur && cur.path === {r['p']!r}", 'opened', 4) and (on_code or not eh), (r['y'], g['ed'])); open_file(pg, 'long.ts'); pg.mouse.move(5, 5); R = ev(pg, ROWS)
                mid = sum(r['x'] for r in R) / len(R)
                if g['own']: ok = abs(mid - g['bx']) < 14 and max(r['box'][2] for r in R) < g['git'] and max(r['box'][3] for r in R) <= g['by'] + g['RAD'] + 1
                else: ok = max(r['box'][2] for r in R) < g['bx'] - g['RAD'] - 20
                check(f'{what}: the place, {"on the object" if g["own"] else "to the left of the ring"}', ok and g['own'] == (th in ('планета', 'кольцо', 'пыль')), (mid, g))
                r = R[-1]; pg.mouse.click(r['x'], r['y']); check(f'{what}: a click on the last row opens its file', waits(pg, f"cur && cur.path === {r['p']!r}", 'opened', 4))
                check(f'{what}: the mouse still on the row: the caption is of the open file', ev(pg, 'rd.hov') is None and ev(pg, TAG)[0] not in ('изменён', 'новый') and ev(pg, TAG)[1] == ev(pg, 'base(cur.path)'), ev(pg, TAG))
                pg.mouse.move(5, 5); R2 = ev(pg, ROWS); check(f'{what}: opening moves no row; the open file is the brighter one, its dot larger', [q['box'] for q in R2] == [q['box'] for q in R] and [q['p'] for q in R2 if q['cur']] == [r['p']] and R2[-1]['r'] > R2[0]['r'], [q['cur'] for q in R2])
                open_file(pg, 'long.ts')
    check('after the click the open branch of the palette is the folder of the file', ev(pg, f"expanded.has(dirOf({r['p']!r}))"))
    theme(pg, 'маяк'); n0 = len(ev(pg, ROWS)); ev(pg, "(() => { const b = document.createElement('b'); b.id = 'probe'; b.style.cssText = 'position:absolute;left:0;bottom:0;width:600px;height:220px'; $('strip').append(b); $('strip').style.height = '221px'; })()"); time.sleep(.4)
    top = ev(pg, "$('probe').getBoundingClientRect().top"); R = ev(pg, ROWS); check('the bottom row grows: the column stands off it by itself', len(R) < n0 and R[-1]['box'][3] <= top and all(q['on'] for q in R), (n0, len(R)))
    # D486: «маяк», the code 70 % of the window, 1440×900, long names beside the coins: the column takes all the place under the code
    ev(pg, "$('probe').remove(); $('strip').style.height = ''"); resize(pg, 1440, 900); theme(pg, 'маяк', 1); ev(pg, "rd.lay.files.forEach(f => { f.name = 'a-rather-long-component-name.ts'; }); rdPaint()"); time.sleep(.4)
    R = ev(pg, ROWS); low = ev(pg, "(o => [...document.querySelectorAll('#strip > *')].map(e => e.getBoundingClientRect()).filter(r => r.width).map(r => [r.left, r.top, r.right, r.bottom]))(0)")
    hit = [(r['box'], q) for r in R for q in low if r['box'][0] < q[2] and q[0] < r['box'][2] and r['box'][1] < q[3] and q[1] < r['box'][3]]
    free = ev(pg, f"{low}.every(q => !rdList.contains(document.elementFromPoint(q[2] - 3, q[1] + 3)))")
    check('«маяк» at 70 %: 9 rows at least, all on top, none over an item of the bottom row', len(R) >= 9 and all(r['on'] for r in R) and not hit and free, (len(R), hit[:2], free))
    ev(pg, "rdLoad()"); time.sleep(.3); ev(pg, "(() => { const b = document.createElement('b'); b.id = 'probe'; b.style.cssText = 'position:absolute;left:0;bottom:0;width:600px;height:220px'; $('strip').append(b); $('strip').style.height = '221px'; })()"); theme(pg, 'маяк'); ev(pg, "rdPaint()"); time.sleep(.3)

    # less room than one row: one row still, on top, with the thumb, and every file is reached
    ev(pg, "(() => { const b = $('probe'), o = hero.getBoundingClientRect(), hold = o.top + sceneHold()['.ed'].bottom; b.style.height = b.getBoundingClientRect().bottom - hold - 24 + 'px'; rdPaint(); })()"); time.sleep(.3)
    R = ev(pg, ROWS); tb = ev(pg, THUMB); check('no room for a row: one row is left, with the thumb', len(R) == 1 and bool(tb) and tb[2] <= 16, (R, tb))
    if R and tb:
        pg.mouse.move(tb[0], tb[1]); pg.mouse.down(); pg.mouse.move(tb[0], tb[1] + 60, steps=4); pg.mouse.up()
        check('no room for a row: the thumb and the wheel reach the other files', ev(pg, 'rd.top') == ev(pg, 'rd.chg.length - 1'), ev(pg, 'rd.top'))
        R = ev(pg, ROWS); pg.mouse.move(R[0]['x'], R[0]['y']); pg.mouse.wheel(0, -4000); time.sleep(.2); check('no room for a row: the wheel goes back', ev(pg, 'rd.top') == 0, ev(pg, 'rd.top'))
    end(srv, pg, 'places')

    # ---- files of one name: the folder that tells them apart; the hover in the caption; the look; a deleted file; a save ----
    base = {f: 'a\nb\n' for f in ('ui/select/index.ts', 'ui/multiselect/index.ts', 'a/x/types.ts', 'b/x/types.ts', 'gone.ts', 'src/only.ts', 'calm.ts')}
    d = project(base, git=True)
    for f in base: f in ('gone.ts', 'calm.ts') or open(os.path.join(d, f), 'w').write('a\nc\nd\n')
    os.remove(os.path.join(d, 'gone.ts')); open(os.path.join(d, 'src/fresh.ts'), 'w').write('1\n2\n3\n')
    srv, pg = fresh(br, d); loaded(pg, 7); open_file(pg, 'calm.ts')
    dirs = {r['p']: r['dir'] for r in ev(pg, ROWS)}
    check('one name: only the folder that differs; a name of its own: none', dirs == {'ui/select/index.ts': 'select', 'ui/multiselect/index.ts': 'multiselect', 'a/x/types.ts': 'a', 'b/x/types.ts': 'b', 'gone.ts': '', 'src/only.ts': '', 'src/fresh.ts': ''}, dirs)
    for th in ('планета', 'маяк', 'пыль'):
        theme(pg, th); waits(pg, '!flashMsg', 'the flash line to go', 4); was = ev(pg, TAG); R = {r['p']: r for r in ev(pg, ROWS)}; seen = {}; col = {}
        for p in ('src/only.ts', 'src/fresh.ts', 'gone.ts'): pg.mouse.move(R[p]['x'], R[p]['y']); time.sleep(.1); seen[p] = ev(pg, TAG); col[p] = ev(pg, "$('tagS').style.color")
        check(f'«{th}»: the hover: the state, the name, the folder and the counters', seen['src/only.ts'] == ['изменён', 'only.ts', 'src+2−1'] and seen['src/fresh.ts'] == ['новый', 'fresh.ts', 'src+3'] and seen['gone.ts'][:2] == ['удалён', 'gone.ts'] and seen['gone.ts'][2].endswith('−2') and len(set(col.values())) == 3, (seen, col))
        check(f'«{th}»: the hover moves no row, a pointer cursor', {r['p']: r['box'] for r in ev(pg, ROWS)} == {p: r['box'] for p, r in R.items()} and ev(pg, "getComputedStyle(rdRows.children[0]).cursor") != 'auto')
        pg.mouse.move(5, 5); time.sleep(.1); check(f'«{th}»: the pointer leaves: the open file again', ev(pg, TAG) == was and was[1] == 'calm.ts', (was, ev(pg, TAG)))
        look = ev(pg, "[rdList, rdRows, ...rdRows.querySelectorAll('*')].map(e => getComputedStyle(e)).filter(s => s.backgroundColor !== 'rgba(0, 0, 0, 0)' || s.backgroundImage !== 'none' || s.borderTopWidth !== '0px' || s.boxShadow !== 'none').length")
        tx = ev(pg, "(s => [s.color, s.webkitTextStrokeColor, s.paintOrder.split(' ')[0]])(getComputedStyle(rdRows.children[0]))"); check(f'«{th}»: no ground and no frame, light letters with a dark edge', look == 0 and tx[0] == 'rgb(213, 223, 221)' and tx[1].startswith('rgba(9, 14, 16') and tx[2] == 'stroke', (look, tx))
    inv = "getComputedStyle(rdList).filter"; check('a light scene: the column on the object keeps its own colours', ev(pg, inv) == 'none' and ev(pg, "'light' in document.documentElement.dataset"), ev(pg, inv))
    ev(pg, "delete document.documentElement.dataset.ownRow; rdPaint()"); check('a light scene with the buttons inside the ring: the column is on the paper, inverted with the other letters', 'invert(1)' in ev(pg, inv), ev(pg, inv)); theme(pg, 'маяк')
    r = next(r for r in ev(pg, ROWS) if r['st'] == 'D'); pg.mouse.click(r['x'], r['y']); time.sleep(.2); check('a deleted file does not open: «удалён · Alt+G»', ev(pg, 'cur.path') == 'calm.ts' and ev(pg, TAG)[0] == 'удалён · Alt+G', ev(pg, TAG)); pg.mouse.move(5, 5)
    st = ev(pg, "[['R', ' '], ['R', 'M'], ['A', 'D'], ['D', ' '], ['M', 'D'], ['A', 'M'], ['?', '?'], ['M', ' ']].map(([x, y]) => rdSt(x, y))")
    check('status: renamed is modified; D only when the worktree letter is D (or a staged removal)', st == ['M', 'M', 'D', 'D', 'D', 'A', 'A', 'M'], st)
    type_text(pg, 'changed\n'); save(pg); check('a save: git is asked again, the new row is there', loaded(pg, 8) and 'calm.ts' in [r['p'] for r in ev(pg, ROWS)])
    # at rest: no timer, no frame, no animation, no change of the page by the radar
    time.sleep(2); ev(pg, "(() => { window.__m = 0; new MutationObserver(l => { __m += l.length; }).observe(rdBox, { subtree: true, childList: true, attributes: true, characterData: true }); for (const k of ['rdPaint', 'rdFill', 'rdLoad']) { const f = window[k]; window[k] = function () { __m++; return f.apply(this, arguments); }; } })()"); time.sleep(3)
    check('at rest: nothing is drawn and nothing moves', ev(pg, '__m') == 0 and ev(pg, "document.getAnimations().filter(a => a.effect.target.closest('#rd')).length") == 0, ev(pg, '__m'))
    seen = ev(pg, "THEMES.map((t, i) => { setTheme(i); const c = rdColors(); return [t[0], new Set(Object.values(c)).size]; })"); check('the three states have three colours in every theme', len(seen) == 15 and all(n == 3 for _, n in seen), seen)
    end(srv, pg, 'look')

    # ---- one name, where one folder is not enough: the labels differ pairwise ----
    d = project({f: 'a\n' for f in ('a/x/i.ts', 'b/x/i.ts', 'z/a/i.ts', 'q/k.ts', 'k.ts')}, git=True)
    for f in ('a/x/i.ts', 'b/x/i.ts', 'z/a/i.ts', 'q/k.ts', 'k.ts'): open(os.path.join(d, f), 'a').write('b\n')
    srv, pg = fresh(br, d); loaded(pg, 5); dirs = {r['p']: r['dir'] for r in ev(pg, ROWS)}; same = [dirs[p] for p in ('a/x/i.ts', 'b/x/i.ts', 'z/a/i.ts')]
    check('one name, three files: three different labels, short tails of the path', same == ['a/x', 'b/x', 'a'], dirs)
    check('a file at the root and one in a folder of its name: told apart', dirs['q/k.ts'] == 'q' and dirs['k.ts'] not in ('', 'q'), dirs); end(srv, pg, 'same names')

    # ---- a narrow window ----
    srv, pg = fresh(br, repo(10, [1, 2]), w=820, h=800); time.sleep(1); check('narrow window (820 px): no column', ev(pg, "!rd.lay && getComputedStyle(rdBox).display === 'none'"))
    resize(pg, 1440, 900); check('a wide one again: the column', loaded(pg, 2) and waits(pg, "rd.lay && getComputedStyle(rdBox).display !== 'none'", 'the column') and len(ev(pg, ROWS)) == 2); end(srv, pg, 'narrow')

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
