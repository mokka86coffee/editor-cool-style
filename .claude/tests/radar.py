# The project radar (js/scene/radar.js): the changed files of the opened folder, a column of names (D485) to the left of the
# object in every theme, over the code field (D489). A row a file, 15 seen at once, the rest by the wheel or by
# the thumb; every row seen is on top at both heights of the code and opens its file; the folder that tells files of one name apart; the hover in the caption
# (#tag) and back; no ground under the rows; nothing at work at rest; the bottom row and the narrow window; the states of git; the commit window (D154).
#   python3 .claude/tests/radar.py
from beacon_test import *
import re, subprocess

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
            check(f'{what}: the thumb is close at the right of the names beside it', 0 < tb[0] - max(r['box'][2] for r in R if abs(r['y'] - tb[1]) < tb[2] / 2 + 8) < 16, tb)
            pg.mouse.move(R[7]['x'], R[7]['y']); pg.mouse.wheel(0, 60); time.sleep(.2); a = ev(pg, 'rd.top'); check(f'{what}: the wheel scrolls', a > 0 and [r['p'] for r in ev(pg, ROWS)] == ev(pg, "rd.lay.files.map(f => f.path)")[a:a + 15], a)
            check(f'{what}: the caption tells of the file that came under the still pointer', ev(pg, 'rd.hov.path') == ev(pg, ROWS)[7]['p'] and ev(pg, TAG)[1] == ev(pg, 'base(rd.hov.path)'), ev(pg, TAG))
            pg.mouse.wheel(0, 4000); time.sleep(.2); check(f'{what}: the wheel stops at the last file', ev(pg, 'rd.top') == n - 15 and all(r['on'] for r in ev(pg, ROWS)), ev(pg, 'rd.top'))
            tb = ev(pg, THUMB); pg.mouse.move(tb[0], tb[1]); pg.mouse.down(); pg.mouse.move(tb[0] + 40, tb[1] - 400, steps=5); up = ev(pg, 'rd.top')
            pg.mouse.move(tb[0], tb[1], steps=5); down = ev(pg, 'rd.top'); pg.mouse.move(tb[0], tb[1] - 400); pg.mouse.up(); pg.mouse.move(tb[0], tb[1] + 50); time.sleep(.1)
            check(f'{what}: the thumb is dragged up, back down, and let go', [up, down, ev(pg, 'rd.top')] == [0, n - 15, 0], [up, down, ev(pg, 'rd.top')]); pg.mouse.move(5, 5)
        end(srv, pg, f'{n} files')

    # ---- the place, both heights of the code, two windows: to the left of the object; every row on top and a click on it opens the file ----
    CODE = ''.join(f'export const part{i} = (path?: string[]) => path?.join("$") || "{i}";\n' for i in range(120))
    srv, pg = fresh(br, repo(60, list(range(16)), extra={'long.ts': CODE})); loaded(pg, 17); open_file(pg, 'long.ts')
    for w, h in ((1440, 900), (1728, 1000)):
        resize(pg, w, h); time.sleep(.5)
        for th in ('планета', 'маяк', 'пыль', 'оригами', 'штукатурка'):
            for eh in (0, 1):
                theme(pg, th, eh); R = ev(pg, ROWS); g = ev(pg, "(o => ({ bx: bx + o.left, by: by + o.top, RAD, bare: SC().bare ? bx + o.left + SC().bare[0] * RAD : 0, ed: $('ed').getBoundingClientRect().bottom, hold: sceneHold()['.ed'].bottom, git: $('gitBtn').getBoundingClientRect().left }))(hero.getBoundingClientRect())"); what = f'{w}, «{th}», {(52, 70)[eh]} %'
                step = min((b['y'] - a['y'] for a, b in zip(R, R[1:])), default=0); check(f'{what}: 15 rows, all on top, 20 px apart at least', len(R) == 15 and all(r['on'] for r in R) and step >= 20, (len(R), step, [r for r in R if not r['on']][:2]))
                if eh: check(f'{what}: the height of the code moves no row', [r['box'] for r in R] == low, (low[:1], R[0]['box']))
                low = [r['box'] for r in R]; over = [r for r in R if r['box'][3] < g['ed']]
                if eh: check(f'{what}: some rows lie over the code', len(over) >= 3, len(over))
                if over: r = over[-1]; pg.mouse.click(r['x'], r['y']); check(f'{what}: a click on a row over the code opens its file', waits(pg, f"cur && cur.path === {r['p']!r}", 'opened', 4)); pg.mouse.move(5, 5); open_file(pg, 'long.ts')
                out = [r['box'] for r in R if r['box'][2] >= (g['bare'] if g['bare'] else g['bx'] - max(0, (g['RAD'] + 20) ** 2 - (r['y'] - g['by']) ** 2) ** .5)]
                check(f'{what}: the whole column is to the left of the object', not out, (out, g))
                r = R[-1]; pg.mouse.click(r['x'], r['y']); check(f'{what}: a click on the last row opens its file', waits(pg, f"cur && cur.path === {r['p']!r}", 'opened', 4))
                check(f'{what}: the mouse still on the row: the caption is of the open file', ev(pg, 'rd.hov') is None and ev(pg, TAG)[0] not in ('изменён', 'новый') and ev(pg, TAG)[1] == ev(pg, 'base(cur.path)'), ev(pg, TAG))
                pg.mouse.move(5, 5); R2 = ev(pg, ROWS); check(f'{what}: opening moves no row; the open file is the brighter one, its dot larger', [q['box'] for q in R2] == [q['box'] for q in R] and [q['p'] for q in R2 if q['cur']] == [r['p']] and R2[-1]['r'] > R2[0]['r'], [q['cur'] for q in R2])
                open_file(pg, 'long.ts')
    check('after the click the open branch of the palette is the folder of the file', ev(pg, f"expanded.has(dirOf({r['p']!r}))"))
    theme(pg, 'маяк'); n0 = ev(pg, ROWS)[-1]['box'][3]; ev(pg, "(() => { const b = document.createElement('b'); b.id = 'probe'; b.style.cssText = 'position:absolute;left:0;bottom:0;width:600px;height:220px'; $('strip').append(b); $('strip').style.height = '221px'; })()"); time.sleep(.4)
    top = ev(pg, "$('probe').getBoundingClientRect().top"); R = ev(pg, ROWS); check('the bottom row grows: the column moves up off it by itself, all 15 rows', len(R) == 15 and n0 > top >= R[-1]['box'][3] and all(q['on'] for q in R), (n0, top, len(R)))
    # D486: «маяк», the code 70 % of the window, 1440×900, long names beside the coins
    ev(pg, "$('probe').remove(); $('strip').style.height = ''"); resize(pg, 1440, 900); theme(pg, 'маяк', 1); ev(pg, "rd.lay.files.forEach(f => { f.name = 'a-rather-long-component-name.ts'; }); rdPaint()"); time.sleep(.4)
    R = ev(pg, ROWS); low = ev(pg, "(o => [...document.querySelectorAll('#strip > *')].map(e => e.getBoundingClientRect()).filter(r => r.width).map(r => [r.left, r.top, r.right, r.bottom]))(0)")
    hit = [(r['box'], q) for r in R for q in low if r['box'][0] < q[2] and q[0] < r['box'][2] and r['box'][1] < q[3] and q[1] < r['box'][3]]
    free = ev(pg, f"{low}.every(q => !rdList.contains(document.elementFromPoint(q[2] - 3, q[1] + 3)))")
    check('«маяк» at 70 %: 15 rows, all on top, none over an item of the bottom row', len(R) == 15 and all(r['on'] for r in R) and not hit and free, (len(R), hit[:2], free))
    ev(pg, "rdLoad()"); time.sleep(.3); ev(pg, "(() => { const b = document.createElement('b'); b.id = 'probe'; b.style.cssText = 'position:absolute;left:0;bottom:0;width:600px;height:220px'; $('strip').append(b); $('strip').style.height = '221px'; })()"); theme(pg, 'маяк'); ev(pg, "rdPaint()"); time.sleep(.3)

    # less room than one row: one row still, on top, with the thumb, and every file is reached
    ev(pg, "(() => { const b = $('probe'), o = hero.getBoundingClientRect(), low = $('strip').getBoundingClientRect().bottom; $('strip').style.height = b.style.height = low - o.top - 38 + 'px'; rdPaint(); })()"); time.sleep(.3)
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
    for th in ('планета', 'маяк', 'пыль', 'оригами', 'штукатурка'):
        theme(pg, th); waits(pg, '!flashMsg', 'the flash line to go', 4); was = ev(pg, TAG); R = {r['p']: r for r in ev(pg, ROWS)}; seen = {}; col = {}
        for p in ('src/only.ts', 'src/fresh.ts', 'gone.ts'): pg.mouse.move(R[p]['x'], R[p]['y']); time.sleep(.1); seen[p] = ev(pg, TAG); col[p] = ev(pg, "$('tagS').style.color")
        check(f'«{th}»: the hover: the state, the name, the folder and the counters', seen['src/only.ts'] == ['изменён', 'only.ts', 'src+2−1'] and seen['src/fresh.ts'] == ['новый', 'fresh.ts', 'src+3'] and seen['gone.ts'][:2] == ['удалён', 'gone.ts'] and seen['gone.ts'][2].endswith('−2') and len(set(col.values())) == 3, (seen, col))
        check(f'«{th}»: the hover moves no row, a pointer cursor', {r['p']: r['box'] for r in ev(pg, ROWS)} == {p: r['box'] for p, r in R.items()} and ev(pg, "getComputedStyle(rdRows.children[0]).cursor") != 'auto')
        pg.mouse.move(5, 5); time.sleep(.1); check(f'«{th}»: the pointer leaves: the open file again', ev(pg, TAG) == was and was[1] == 'calm.ts', (was, ev(pg, TAG)))
        look = ev(pg, "[rdList, rdRows, ...rdRows.querySelectorAll('*')].map(e => getComputedStyle(e)).filter(s => s.backgroundColor !== 'rgba(0, 0, 0, 0)' || s.backgroundImage !== 'none' || s.borderTopWidth !== '0px' || s.boxShadow !== 'none').length")
        tx = ev(pg, "(s => [s.color, s.webkitTextStrokeColor, s.paintOrder.split(' ')[0], getComputedStyle(rdList).filter, s.webkitTextStrokeWidth])(getComputedStyle(rdRows.children[0]))"); light = ev(pg, "'light' in document.documentElement.dataset")
        rgb = [int(v) for v in re.findall(r'\d+', tx[0])]; check(f'«{th}»: no ground and no frame, light letters with a dark edge; in a light theme black ones with a light edge, nothing inverted', look == 0 and tx[3] == 'none' and light == (th in ('пыль', 'оригами', 'штукатурка')) and (max(rgb) <= 36 and min(float(v) for v in re.findall(r'[\d.]+', tx[1])[:3]) > .8 and tx[2] == 'stroke' if light else min(rgb) > 200 and tx[1].startswith('rgba(9, 14, 16') and tx[2] == 'stroke'), (look, tx, light))
    theme(pg, 'маяк')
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

    # ---- D489: the folder is not cut while there is room; with nothing to scroll in the column the wheel over a row is the code's ----
    names = [f'{q}/useEventHandlers.ts' for q in ('useEventHandlers', 'MultiReference', 'IEditForView')]; d = project({f: CODE for f in names}, git=True)
    for f in names: open(os.path.join(d, f), 'a').write('b\n')
    srv, pg = fresh(br, d); loaded(pg, 3); open_file(pg, names[0])
    for th in ('планета', 'маяк', 'пыль', 'оригами'):
        theme(pg, th); cut = ev(pg, "[...rdRows.querySelectorAll('span')].filter(e => e.scrollWidth > e.clientWidth).map(e => e.textContent)"); check(f'«{th}»: the name and the folder are whole', len(ev(pg, ROWS)) == 3 and not cut, cut)
    r = ev(pg, ROWS)[1]; pg.mouse.move(r['x'], r['y']); pg.mouse.wheel(0, 300); time.sleep(.3); check('3 files: the wheel over a row scrolls the code', ev(pg, 'edBody.scrollTop') == 300, ev(pg, 'edBody.scrollTop'))
    ev(pg, 'setEdH(1)'); time.sleep(.5); ev(pg, 'edBody.scrollTop = 0'); r = ev(pg, ROWS)[0]; over = r['y'] < ev(pg, "$('ed').getBoundingClientRect().bottom"); pg.mouse.move(r['x'], r['y']); pg.mouse.wheel(0, 300); time.sleep(.3); check('3 files, 70 %: the wheel over a row that lies over the code scrolls it', over and ev(pg, 'edBody.scrollTop') == 300, (over, ev(pg, 'edBody.scrollTop'))); end(srv, pg, 'folders')

    # ---- D493: the folder is never cut: with no room in the row its text goes on to the right, over what is there; the names stand where they stood with the folder cut ----
    def long(n): return [f'{q}/{f}.ts' for f in ('useEventHandlersMemo', 'CanvasGroupMeasureMM', 'MultiReferenceWindow', 'CommandViewModeMenu', 'MomentumWaveNodeMap')[:n // 3] for q in ('MultiSelectCommand', 'CanvasGraphModelMap', 'EditCommentWindowM')]
    names = long(15); d = project({f: CODE for f in names}, git=True)
    for f in names: open(os.path.join(d, f), 'a').write('b\n')
    srv, pg = fresh(br, d); loaded(pg, 15); open_file(pg, names[0])
    AT = "[...rdRows.children].flatMap(g => [g, g.children[1]]).map(e => { const b = e.getBoundingClientRect(); return [b.left, b.top, b.right, b.bottom]; })"
    # the folder: its text, does anything cut it, is the end of the text itself on the page, does it go out of its box
    DIR = """[...rdRows.children].map(g => { const w = g.children[2], r = document.createRange(); r.selectNodeContents(w); const t = r.getBoundingClientRect(), s = getComputedStyle(w), e = document.elementFromPoint(t.right - 3, t.top + t.height / 2);
      return { t: w.textContent, whole: s.textOverflow !== 'ellipsis' && s.overflowX === 'visible' && e === w, hit: e && (e.id || e.className), out: t.right > w.getBoundingClientRect().right + 1 }; })"""
    for th in ('планета', 'маяк', 'пыль', 'оригами', 'штукатурка', 'закат'):
        theme(pg, th, 1); D = ev(pg, DIR); at = ev(pg, AT)
        check(f'«{th}», 15 long names: every folder is whole to its last letter, also out of the row', len(D) == 15 and all(q['whole'] for q in D) and any(q['out'] for q in D), [q for q in D if not q['whole']][:3])
        ev(pg, "(() => { const s = document.createElement('style'); s.id = 'cut'; s.textContent = '.rd-row .rd-w { overflow: hidden; text-overflow: ellipsis; }'; document.head.append(s); })()"); was = ev(pg, AT); ev(pg, "$('cut').remove()")
        check(f'«{th}»: the rows and the names stand as with the folder cut', at == was, [(a, b) for a, b in zip(at, was) if a != b][:2])
    end(srv, pg, 'long names')

    # ---- a theme is chosen: the ring, the dots and the caption are in its colours at once, without a save; the same with no changed files and in a folder
    # not under git (the empty list left the ring as it was); «космос» and «океан» have no radar colour of their own: orange ----
    LOOK = """(() => { const t = THEMES[themeI], s = hero.style, dot = [...rdRows.children].find(g => !g.hidden && g.rdF && g.rdF.st === 'M' && !rdList.hidden);
      const e = document.createElement('i'); e.style.color = s.getPropertyValue('--rdc'); hero.append(e); const col = getComputedStyle(e).color; e.remove();
      return { th: t[0], want: (['космос', 'океан'].includes(t[0]) ? 0 : t[4]) + 'deg', rdh: s.getPropertyValue('--rdh'), rdc: s.getPropertyValue('--rdc'), own: SC().rdCol || RD_OWN[t[0]] || RD_DEF, ring: getComputedStyle($('ring')).filter,
        dot: dot ? getComputedStyle(dot).getPropertyValue('--c').trim() : null, cap: rd.hov ? getComputedStyle($('tagS')).color === col : null }; })()"""
    def coloured(q, name, dot=False, cap=False):
        return q['th'] == name and q['rdh'] == q['want'] and q['rdc'] == q['own'] and q['ring'].startswith(f"hue-rotate({q['want']})") and ('saturate(0.4)' in q['ring']) == (name == 'гроза') and (not dot or q['dot'] == q['own']) and (not cap or q['cap'] is True)
    def pick(pg, name): return ev(pg, f"(async () => {{ setTheme(THEMES.findIndex(t => t[0] === {name!r})); await 0; return {LOOK}; }})()")   # looked at in the same task: nothing is waited for
    WALK = ('маяк', 'лёд', 'кислота', 'уголь', 'янтарь', 'пурпур', 'гроза', 'космос', 'океан', 'пыль', 'лёд', 'планета', 'маяк')
    for what, d, n in (('no changes', repo(12, []), 0), ('not under git', project({'a.txt': 'x\n'}), 0), ('3 changed files', repo(12, [0, 1, 2]), 3)):
        srv, pg = fresh(br, d); loaded(pg, n); waits(pg, 'rd.chg.length || rd.msg', 'the answer of git')
        for th in WALK: q = pick(pg, th); check(f'{what}, → «{th}»: the ring and the dots take its colour at once', coloured(q, th, dot=n > 0), q)
        if n:
            time.sleep(.3); r = ev(pg, ROWS)[1]; pg.mouse.move(r['x'], r['y']); waits(pg, 'rd.hov', 'a row under the pointer')
            for th in ('лёд', 'кислота'): q = pick(pg, th); check(f'→ «{th}» with a row under the pointer: the caption is in its colour', coloured(q, th, dot=True, cap=True), q)
            pg.mouse.move(5, 5)
        pick(pg, 'лёд'); pg.reload(); ready(pg); loaded(pg, n); q = ev(pg, LOOK); check(f'{what}, the page opened in «лёд»: its colour from the start', coloured(q, 'лёд', dot=n > 0), q)
        resize(pg, 820, 800); q = pick(pg, 'пыль'); check(f'{what}, no radar (820 px), → «пыль»: no turn of the theme before is left on the light ring', not ev(pg, '!!rd.lay') and q['rdh'] in ('', '0deg'), q)
        resize(pg, 1440, 900); end(srv, pg, f'theme colours, {what}')
    srv, pg = fresh(br, repo(12, [])); loaded(pg, 0); open_file(pg, 'pkg0/sub0/f0.ts'); was = text(pg); pick(pg, 'лёд')
    type_text(pg, was + '// x\n'); save(pg); ok = loaded(pg, 1); q = pick(pg, 'кислота'); check('a file edited and saved, → «кислота»: its colour', ok and coloured(q, 'кислота', dot=True), q)
    type_text(pg, was); save(pg); ok = loaded(pg, 0); q = pick(pg, 'пурпур'); check('the edit taken back and saved, → «пурпур»: its colour, not the one before', ok and coloured(q, 'пурпур'), q); end(srv, pg, 'edit, save, theme')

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
