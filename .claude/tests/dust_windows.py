# «пыль», the light theme: every window over the main screen is light with dark letters (js/scene/light.js), the git screen in its frame too, and is as dark as it was
# in the other themes, also after «пыль» was on; the palettes of the code 1–8 have clear tones of their own there (css/editor/syntax.css), the ninth is what it was;
# the code in a window has the colours it has in the editor; no window carries a filter.
#   python3 .claude/tests/dust_windows.py        (DUST_SHOTS=<folder>: also the pictures of the windows and of the nine palettes)
import base64, itertools
from beacon_test import *

SHOTS = os.environ.get('DUST_SHOTS')
# window -> the element with its ground, the letters looked at
WIN = {'pal': ('#pal', ['#palIn', '.pi b', '.pi.on b']), 'oc': ('#oc', ['.oc-nm', '.oc-ex', '#ocMid b']), 'cm': ('.cm-box', ['#cmMsg', '#cmFiles label', '.cm-sub', '#cmOut .tl.ok', '#cmOut .tl.cmd']),
       'peek': ('#peek', ['#pkIn', '.pr .w', '#pkPath', '.pk-foot']), 'df': ('#df', ['#dfPath', '#dfCode', '.pk-foot']), 'rv': ('#rv', ['#rvPath', '#rvCode', '.pk-foot']),
       'pocket': ('.pk-card', ['.pk-path', '.x']), 'ses': ('.ses-box', ['#sesT', '#sesD']), 'wPop': ('#wPop', ['h3', '.st']), 'wPos': ('#wPos', ['h3', '.st']), 'cmp': ('#cmp', ['.cp-i', '.cp-i.on', '.cp-i em']),
       'uiErr': ('.ue-box', ['.ue-text', '.ue-cap']), 'gitView': ('#gitView', [])}
# the ground: the most solid colour of the background, and the letters, as luminances; an element that is not there is put in for the moment of the question
LOOK = """(([id, box, letters]) => { const w = document.getElementById(id); if (!w) return null; const was = w.hidden; w.hidden = false;
  const cs = s => [...s.matchAll(/rgba?\\(([^)]*)\\)|color\\(srgb ([^)]*)\\)/g)].map(m => { const v = (m[1] || m[2]).split(/[\\s,/]+/).map(Number), k = m[2] ? 255 : 1; return { y: k * (.213 * v[0] + .715 * v[1] + .072 * v[2]), a: v[3] ?? 1 }; });
  const b = !box ? w : w.matches(box) ? w : w.querySelector(box), g = getComputedStyle(b), all = cs(g.backgroundColor + ' ' + g.backgroundImage).sort((a, b) => b.a - a.a), out = { bg: all[0], filter: g.filter + getComputedStyle(w).filter, ink: {} };
  for (const q of letters) { let e = w.querySelector(q), made = null; if (!e) { let at = b; for (const p of q.split(' ')) { const n = document.createElement(/^[a-z]/.test(p) ? p.match(/^[a-z0-9]+/)[0] : 'span'); if (/#/.test(p)) { const h = p.match(/#(\\w+)/)[1]; const have = document.getElementById(h); if (have) { at = have; continue; } n.id = h; } n.className = (p.match(/\\.[\\w-]+/g) || []).map(c => c.slice(1)).join(' '); at.appendChild(n); made = made || n; at = n; } e = at; }
    out.ink[q] = Math.round(cs(getComputedStyle(e).color)[0].y); if (made) made.remove(); }
  w.hidden = was; return out; })"""
CLS = {'x': 'x', 'k': 'k', 'f': 'f2', 't': 't2', 'v': 'v', 's': 's', 'n': 'n', 'c': 'c'}
CODE = """(([id, cls]) => { const b = document.getElementById(id); if (!b) return null; const o = {}; for (const k in cls) { const s = document.createElement('span'); s.className = cls[k]; b.appendChild(s); o[k] = getComputedStyle(s).color.match(/[\\d.]+/g).slice(0, 3).map(Number); s.remove(); } return o; })"""
NINTH = {'x': 'c4bcb5', 'k': 'ff8a50', 'f': 'fff6e6', 't': 'ffc95f', 'v': 'eee0d2', 's': 'a3c8e2', 'n': 'ffb35c', 'c': '7d7066'}
Y = lambda c: .213 * c[0] + .715 * c[1] + .072 * c[2]
def seen(c):                                                                  # the filter of #ed in «пыль»: brightness(1.3) invert(1) hue-rotate(180deg)
    i = [255 - min(255, v * 1.3) for v in c]; y = 2 * Y(i); return [min(255, max(0, y - v)) for v in i]
def lin(c): return sum(k * ((v / 255 / 12.92) if v / 255 <= .04045 else ((v / 255 + .055) / 1.055) ** 2.4) for k, v in zip((.2126, .7152, .0722), c))
contrast = lambda a, b: (max(lin(a), lin(b)) + .05) / (min(lin(a), lin(b)) + .05)
dist = lambda a, b: sum((x - y) ** 2 for x, y in zip(a, b)) ** .5
PAGE = (223, 227, 226)

SRC = '''// the queue of saves
import { readFile, type Row } from './rows';
const LIMIT = 40, NAME = 'beacon';
export async function saveAll(rows: Row[], at = 0): Promise<number> {
  for (const row of rows.slice(at, LIMIT)) {
    if (row.size > 1024 || !row.path) throw new Error(`too big: ${row.path}`);
    await readFile(row.path, "utf8").then(t => row.body = t.trim());
  }
  return rows.length;
}
'''
files = {'src/save.ts': SRC, 'src/rows.ts': 'export type Row = { path: string; size: number; body: string };\nexport const readFile = async (p: string, e: string) => p + e;\n', 'lib/list.ts': 'export const saveAll = 1;\n', 'readme.md': '# one\n'}
d = project(files, git=True); open(os.path.join(d, 'readme.md'), 'a').write('two\n'); open(os.path.join(d, 'src/rows.ts'), 'a').write('// changed\n')
def snap(pg, name):
    if SHOTS: time.sleep(.5); pg.screenshot(path=os.path.join(SHOTS, name + '.png'))

BIN = build()
with browser() as br:
    srv = start(BIN, d); pg = page(br, srv.url); ready(pg); open_file(pg, 'save.ts')
    ev(pg, "(pocketAdd('const a = 1;', 'src/save.ts', 3), true)"); ev(pg, "(uiErr('text'), uiErrClose(), true)")
    ev(pg, "(() => { if (!$('cmp')) { const e = document.createElement('div'); e.id = 'cmp'; document.body.appendChild(e); } return true; })()")
    look = lambda: {k: pg.evaluate(LOOK, [k, b, q]) for k, (b, q) in WIN.items()}
    ev(pg, 'setTheme(9)'); time.sleep(.3); before = look()
    check('«планета»: no sheet of light windows is made', ev(pg, "!$('lightCss')"))
    dark = {k: v['bg'] for k, v in before.items() if not v or not v['bg'] or v['bg']['y'] > 70}; check('«планета»: every window is dark', not dark, dark)
    ev(pg, 'setTheme(11)'); time.sleep(.4); light = look()
    ev(pg, 'setTheme(9)'); time.sleep(.3); after = look(); diff = [k for k in before if before[k] != after[k]]; check('«планета» after «пыль»: every window as it was', not diff, diff)
    ev(pg, 'setTheme(11)'); time.sleep(.3)
    for k, v in light.items():
        check(f'«пыль»: {k} is light', v and v['bg'] and v['bg']['y'] > 205 and v['bg']['a'] > .8, v and v['bg'])
        bad = {q: y for q, y in v['ink'].items() if y > 135}; check(f'«пыль»: {k}: dark letters', not bad, bad)
        check(f'«пыль»: {k}: no filter', set(v['filter'].replace('none', '')) == set(), v['filter'])

    def pals(i, box='hl'): ev(pg, f'setSyn({i})'); return pg.evaluate(CODE, [box, CLS])
    P = [{k: seen(c) for k, c in pals(i).items()} for i in range(9)]
    for i in range(8):
        near = [(a, b, round(dist(P[i][a], P[i][b]))) for a, b in itertools.combinations('ksnfc', 2) if dist(P[i][a], P[i][b]) < 40]
        check(f'palette {i + 1} in «пыль»: keyword, string, number, call and comment differ', not near, near)
        pale = {k: round(contrast(P[i][k], PAGE), 1) for k in P[i] if contrast(P[i][k], PAGE) < (2.4 if k == 'c' else 3.6)}; check(f'palette {i + 1} in «пыль»: reads on the paper', not pale, pale)
    twins = [(i + 1, j + 1) for i, j in itertools.combinations(range(8), 2) if sum(dist(P[i][k], P[j][k]) > 40 for k in 'ksntv') < 2]
    check('palettes 1–8 in «пыль» differ from each other', not twins, twins)
    check('the first: red keywords and green strings, as in the sample', P[0]['k'][0] - P[0]['k'][1] > 90 and P[0]['s'][1] - P[0]['s'][0] > 40, P[0])
    nine = pals(8); check('the ninth is what it was', all(nine[k] == [int(h[i:i + 2], 16) for i in (0, 2, 4)] for k, h in NINTH.items()), nine)
    for i in (0, 1, 2, 3, 7, 8):
        ev(pg, f'setSyn({i})'); got = {w: pg.evaluate(CODE, [w, CLS]) for w in ('pkPrev', 'dfCode', 'rvCode', 'pocket')}
        off = [(w, k, c, [round(v) for v in P[i][k]]) for w, m in got.items() for k, c in m.items() if dist(c, P[i][k]) > 3]; check(f'palette {i + 1}: the code in the windows is as in the editor', not off, off[:4])

    # what is really on the screen, not a probe: the words of the search preview and of the declaration window, all nine palettes, against the ground of the window over the page and over the dark planet
    ev(pg, "(peekOpen('proj'), true)"); pg.fill('#pkIn', 'saveAll'); wait(pg, "$('pkPrev').querySelector('.k')", 'the preview')
    ev(pg, "(() => { $('df').hidden = false; $('dfCode').innerHTML = $('pkPrev').innerHTML; return true; })()")
    GROUND = "(id => { const v = getComputedStyle(document.getElementById(id)).backgroundColor.match(/[\\d.]+/g).map(Number); return v; })"
    REAL = "(id => { const o = {}; for (const [k, q] of [['k', '.k'], ['s', '.s'], ['x', '.x'], ['f', '.f2'], ['n', '.n']]) { const b = document.getElementById(id); let e = b.querySelector(q), m = null; if (!e) { e = m = document.createElement('span'); m.className = q.slice(1); b.querySelector('.q').appendChild(m); } o[k] = getComputedStyle(e).color.match(/[\\d.]+/g).slice(0, 3).map(Number); if (m) m.remove(); } return o; })"
    low, off, table = [], [], []
    for i in range(9):
        ev(pg, f'setSyn({i})')
        for w, code in (('peek', 'pkPrev'), ('df', 'dfCode')):
            g = pg.evaluate(GROUND, w); a = g[3] if len(g) > 3 else 1; bg = [v * a + u * (1 - a) for v, u in zip(g, PAGE)]; got = pg.evaluate(REAL, code)
            c = {k: round(contrast(v, bg), 1) for k, v in got.items()}; table.append((i + 1, w, c)); low += [(i + 1, w, k, v) for k, v in c.items() if v < 4.5]
            off += [(i + 1, w, k, v, [round(z) for z in P[i][k]]) for k, v in got.items() if dist(v, P[i][k]) > 3]
    if os.environ.get('DUST_TABLE'): print(*table, sep='\n')
    check('the code in the preview and the declaration window, palettes 1–9: the colours of the editor', not off, off[:4])
    check('the same: contrast to the window 4.5 and more', not low, low)
    ev(pg, "($('df').hidden = true)"); key(pg, 'Escape')

    open_file(pg, 'rows.ts'); wait(pg, 'cur && cur.marks && cur.hunks.length === 1', 'the marks'); ev(pg, "(rvOpen(cur.hunks[0]), true)"); time.sleep(.3)
    tint = ev(pg, "(() => { const mk = c => { const s = document.createElement('span'); s.className = 'q ' + c; $('rvCode').appendChild(s); const v = getComputedStyle(s).backgroundColor; s.remove(); return v; }; return [mk('old'), mk('new')]; })()")
    check('the revert card: the lines that were and the lines that are have grounds of their own', tint[0] != tint[1], tint); snap(pg, 'revert'); key(pg, 'Escape'); open_file(pg, 'save.ts')

    # the animations: a renamed copy (…-lt) runs where the dark one runs and stands still where that one does, also with reduced motion
    ANIM = """(() => { const o = [], was = [...document.querySelectorAll('#cm, #peek, #df, #rv, #pal, #oc, #wPop, #wPos, #ses, #cmp, #uiErr')].map(e => [e, e.hidden]); for (const [e] of was) e.hidden = false; const cm = $('cm'), cls = cm.className;
      for (const st of ['', 'hook', 'rdy', 'save', 'ok', 'bad']) { cm.className = st; for (const [w] of was) for (const e of [w, ...w.querySelectorAll('*')]) for (const p of ['', '::before', '::after']) { const g = getComputedStyle(e, p); o.push([st, e.id || String(e.className.baseVal ?? e.className), p, g.animationName.replace(/-lt\\b/g, ''), g.animationDelay, g.animationPlayState, g.animationIterationCount].join('|')); } }
      cm.className = cls; for (const [e, h] of was) e.hidden = h; return o; })()"""
    for mode in ('no-preference', 'reduce'):
        pg.emulate_media(reduced_motion=mode); ev(pg, 'setTheme(9)'); time.sleep(.2); A = ev(pg, ANIM); ev(pg, 'setTheme(11)'); time.sleep(.2); B = ev(pg, ANIM)
        bad = [(x, y) for x, y in zip(A, B) if x != y]; check(f'the animations of the windows are those of the dark themes ({mode})', len(A) == len(B) and len(A) > 100 and not bad, bad[:4])
    pg.emulate_media(reduced_motion='no-preference')
    still = ev(pg, """(() => { const st = document.createElement('style'), e = document.createElement('div'), out = document.createElement('style'); e.className = 'zz'; $('pal').appendChild(e);
      st.textContent = '@keyframes zz { from { color: #fff; } } .zz { animation: zz 1s infinite; } @media (min-width: 1px) { .zz { animation: none; } }'; document.head.appendChild(st);
      out.textContent = ltTwins([st.sheet], LT_WIN); document.head.appendChild(out); const n = getComputedStyle(e).animationName; e.remove(); st.remove(); out.remove(); return n; })()""")
    check('a rule under a media condition that stops an animation stops its renamed copy too', still == 'none', still)
    check('a sheet that cannot be read is passed over', ev(pg, "(() => { const shut = { get cssRules() { throw new DOMException('no', 'SecurityError'); } }, all = [...document.styleSheets]; try { return ltTwins([shut, ...all], LT_WIN) === ltTwins(all, LT_WIN); } catch (e) { return String(e); } })()") is True)

    ev(pg, 'setSyn(0)')
    key(pg, 'Meta+p'); wait(pg, "!$('pal').hidden && $('palList').children.length", 'the files'); snap(pg, 'files'); key(pg, 'Escape')
    ev(pg, "(palette('dirs'), true)"); time.sleep(.3); snap(pg, 'folders'); key(pg, 'Escape')
    key(pg, 'Meta+b', .9); snap(pg, 'tree'); ring = ev(pg, "[...document.querySelectorAll('#oc .oc-nm')].map(e => getComputedStyle(e.parentElement).getPropertyValue('--hc'))")
    check('the tree of files: the rings are ink on the light', ring and all(Y([int(v) for v in c.split(',')]) < 135 for c in ring), ring); key(pg, 'Escape')
    ev(pg, "(peekOpen('proj'), true)"); pg.fill('#pkIn', 'saveAll'); wait(pg, "$('pkPrev').children.length > 1", 'the found place'); snap(pg, 'search'); key(pg, 'Escape')
    ev(pg, "(peekOpen('file'), true)"); pg.fill('#pkIn', 'row'); time.sleep(.4); snap(pg, 'find'); key(pg, 'Escape')
    pg.click('#cmBtn'); wait(pg, "!$('cm').hidden && $('cmFiles').children.length", 'the commit window'); snap(pg, 'commit'); key(pg, 'Escape')
    ev(pg, "(uiErr('Файл не сохранён: нет места на диске'), true)"); snap(pg, 'error'); key(pg, 'Escape')
    ev(pg, 'gitToggle(true)'); waits(pg, lambda s: any('/git' in f.url for f in pg.frames), 'the frame'); fr = next(f for f in pg.frames if '/git' in f.url)
    GIT = "(() => { const y = s => { const v = s.match(/[\\d.]+/g).map(Number); return .213 * v[0] + .715 * v[1] + .072 * v[2]; }, bg = getComputedStyle(document.body).backgroundColor, st = getComputedStyle(document.getElementById('stage')).backgroundImage.match(/rgba?\\([^)]*\\)/g); return { body: y(bg), stage: Math.round(y(st[0])), ink: [...document.querySelectorAll('.br, .cm, .f, .ch-h, #curB, .dl')].map(e => Math.round(y(getComputedStyle(e).color))), filter: getComputedStyle(document.body).filter }; })()"
    waits(pg, lambda s: fr.evaluate("document.querySelectorAll('.cm').length > 0 && document.querySelectorAll('.dl').length > 0"), 'the git screen'); g = fr.evaluate(GIT); snap(pg, 'git')
    check('the git screen is light, its letters dark', g['body'] > 205 and g['stage'] > 205 and g['ink'] and max(g['ink']) < 140 and g['filter'] == 'none', g)
    ev(pg, '(gitToggle(false), setTheme(9))'); time.sleep(.3); ev(pg, 'gitToggle(true)'); time.sleep(.6); g = fr.evaluate(GIT); ev(pg, 'gitToggle(false)')
    check('opened again under «планета» it is dark', g['body'] < 30 and g['stage'] < 40 and max(g['ink']) > 140, g)
    ev(pg, 'setTheme(11)'); time.sleep(.3); pg.reload(); ready(pg); v = pg.evaluate(LOOK, ['pal', *WIN['pal']]); check('after a reload the first screen is light', v['bg']['y'] > 205, v)
    snap(pg, 'reload')
    if SHOTS:
        open_file(pg, 'save.ts'); parts = []
        for i in range(9):
            ev(pg, f'setSyn({i})'); time.sleep(.4); r = ev(pg, "(() => { const r = $('hl').getBoundingClientRect(); return { x: r.left - 60, y: r.top - 6, width: 640, height: 240 }; })()"); parts.append(pg.screenshot(clip=r))
        sheet = br.new_context(viewport={'width': 1440, 'height': 900}).new_page()
        sheet.set_content('<body style="margin:0;display:grid;grid-template-columns:repeat(3,480px)">' + ''.join(f'<div style="font:12px sans-serif">{i + 1}<br><img width=476 src="data:image/png;base64,{base64.b64encode(p).decode()}"></div>' for i, p in enumerate(parts)))
        time.sleep(.5); sheet.screenshot(path=os.path.join(SHOTS, 'palettes.png'))
    check('no errors', not pg.errs, pg.errs[:3]); stop(srv)
done('dust_windows')
