# «пыль», the light theme: every window over the main screen is light with dark letters (js/scene/light.js), the git screen in its frame too, and is as dark as it was
# in the other themes, also after «пыль» was on; the palettes of the code 1–8 have clear tones of their own there (css/editor/syntax.css), the ninth is what it was;
# the code in a window has the colours it has in the editor; no window carries a filter.
#   python3 .claude/tests/dust_windows.py [origami|zakat|shtukaturka|kamin-light]        the same checks for another light theme: its row of LIGHTED        (DUST_SHOTS=<folder>: also the pictures of the windows and of the nine palettes)
import base64, itertools
from beacon_test import *

SHOTS = os.environ.get('DUST_SHOTS')
# a light theme by its scene: its name (the theme is found by it), the paper as seen and before the filter (--lt-full), the terminal's letters, and how much its first palette is let off: the colours of «оригами»'s
# are those of the owner's mock-up (only its comment is a step darker, 4.5 on the paper), as those of «закат» and «штукатурка»; the paper of these two is darker than the others, so the common floors are .88 and .9 of what they are there;
# disc: the usual view has under the code the big disc of «камин», lighter by this much at the most than the paper of the whole window; the pinned headers there are of its colour, and its tabs, white, stand at 71–105;
# red: how red its keyword is (the brick of the mock-up of «штукатурка» is 90 to the dot)
LIGHTED = {'dust': {'name': '«пыль»', 'n': 11, 'page': (223, 227, 226), 'full': (20, 23, 22), 'term': 'rgb(138, 146, 148)', 'sx': [138, 146, 149], 'k': 1, 'first': {}},
           'origami': {'name': '«оригами»', 'n': 13, 'page': (237, 231, 221), 'full': (22, 18, 10), 'term': 'rgb(153, 144, 138)', 'sx': [181, 176, 173], 'k': 1, 'first': {'c': 4.5, 'comment': 4.5, 'word': 4.6, 'near': 30}},
           'zakat': {'name': '«закат»', 'page': (217, 213, 207), 'full': (35, 32, 27), 'term': 'rgb(148, 146, 146)', 'sx': [179, 178, 177], 'k': .88, 'first': {'c': 4.5, 'comment': 4.5, 'word': 4.6, 'near': 22}},
           'shtukaturka': {'name': '«штукатурка»', 'page': (220, 218, 212), 'full': (30, 28, 24), 'term': 'rgb(148, 146, 143)', 'sx': [179, 177, 176], 'k': .9, 'first': {'c': 4.5, 'comment': 4.5, 'word': 4.6, 'near': 21}, 'red': 85},
           'kamin-light': {'name': '«светлая камин»', 'page': (232, 233, 236), 'full': (232, 233, 236), 'term': 'rgb(142, 146, 150)', 'sx': [138, 146, 149], 'k': 1, 'first': {}, 'disc': 9}}
SC_ = sys.argv[1] if len(sys.argv) > 1 else 'dust'; TH = LIGHTED[SC_]; ON = f"setTheme(THEMES.findIndex(t => t[0] === '{TH['name'][1:-1]}'))"
# «камин» has one palette, «огонь», by its own mock-up, and plain letters with no edge: its colours and the letters are checked in kamin.py, what is said here of the nine palettes and of the edge is not for it
if 'disc' in TH:
    check0, unfit = check, re.compile(r'palette \d|palettes 1–8|the first: red|the ninth|#ed: the letters are not thinned|the edge of a letter')
    def check(name, cond, note=''): return True if unfit.search(name) else check0(name, cond, note)
_check = check
def check(name, *a): _check(name.replace('«пыль»', TH['name']).replace('«пыли»', TH['name']), *a)
# window -> the element with its ground, the letters looked at
WIN = {'pal': ('#pal', ['#palIn', '.pi b', '.pi.on b']), 'oc': ('#oc', ['.oc-nm', '.oc-ex', '.oc-it small']), 'cm': ('.cm-box', ['#cmMsg', '#cmFiles label', '.cm-sub', '#cmOut .tl.ok', '#cmOut .tl.cmd']),
       'peek': ('#peek', ['#pkIn', '.pr .w', '#pkPath']), 'df': ('#df', ['#dfPath', '#dfCode', '.pk-foot']), 'rv': ('#rv', ['#rvPath', '#rvCode', '.pk-foot']),
       'pocket': ('.pk-card', ['.pk-path', '.x']), 'ses': ('.ses-box', ['#sesT', '#sesD']), 'wPop': ('#wPop', ['h3', '.st']), 'wPos': ('#wPos', ['h3', '.st']), 'cmp': ('#cmp', ['.cp-i', '.cp-i.on', '.cp-i em']),
       'uiErr': ('.ue-box', ['.ue-text', '.ue-cap']), 'gitView': ('#gitView', [])}
if SC_ == 'kamin-light': WIN['pocket'] = (':is(.pk-card, .kpc)', [':is(.pk-ttl, .kph > b)', '.x'])   # its cards are of another look (js/kamin/pocket.js); the old one is asked too, before
# the ground: the most solid colour of the background, and the letters, as luminances; an element that is not there is put in for the moment of the question
LOOK = """(([id, box, letters]) => { const w = document.getElementById(id); if (!w) return null; if (id === 'oc') { ocOpen(); ocClose(false); } const was = w.hidden; w.hidden = false;
  const cs = s => [...s.matchAll(/rgba?\\(([^)]*)\\)|color\\(srgb ([^)]*)\\)/g)].map(m => { const v = (m[1] || m[2]).split(/[\\s,/]+/).map(Number), k = m[2] ? 255 : 1; return { y: k * (.213 * v[0] + .715 * v[1] + .072 * v[2]), a: v[3] ?? 1 }; });
  const b = !box ? w : w.matches(box) ? w : w.querySelector(box), g = getComputedStyle(b), all = cs(g.backgroundColor + ' ' + g.backgroundImage).sort((a, b) => b.a - a.a), out = { bg: all[0], filter: g.filter + getComputedStyle(w).filter, ink: {} };
  for (const q of letters) { let e = w.querySelector(q), made = null; if (!e) { let at = b; for (const p of q.split(' ')) { const n = document.createElement(/^[a-z]/.test(p) ? p.match(/^[a-z0-9]+/)[0] : 'span'); if (/#/.test(p)) { const h = p.match(/#(\\w+)/)[1]; const have = document.getElementById(h); if (have) { at = have; continue; } n.id = h; } n.className = (p.match(/\\.[\\w-]+/g) || []).map(c => c.slice(1)).join(' '); at.appendChild(n); made = made || n; at = n; } e = at; }
    out.ink[q] = Math.round(cs(getComputedStyle(e).color)[0].y); if (made) made.remove(); }
  w.hidden = was; return out; })"""
CLS = {'x': 'x', 'k': 'k', 'f': 'f2', 't': 't2', 'v': 'v', 's': 's', 'n': 'n', 'c': 'c'}
CODE = """(([id, cls]) => { const b = document.getElementById(id); if (!b) return null; const o = {}; for (const k in cls) { const s = document.createElement('span'); s.className = cls[k]; b.appendChild(s); o[k] = getComputedStyle(s).color.match(/[\\d.]+/g).slice(0, 3).map(Number); s.remove(); } return o; })"""
NINTH = {'x': 'c4bcb5', 'k': 'ff8a50', 'f': 'fff6e6', 't': 'ffc95f', 'v': 'eee0d2', 's': 'a3c8e2', 'n': 'ffb35c', 'c': '8c8076'}   # the comment is a step darker on the paper on a Mac (7d7066 elsewhere); the rest is as in the dark themes
Y = lambda c: .213 * c[0] + .715 * c[1] + .072 * c[2]
def seen(c):                                                                  # the filter of #ed in «пыль»: brightness(1.3) invert(1) hue-rotate(180deg)
    if 'disc' in TH: return list(c)                                            # «камин»: no filter over #ed
    i = [255 - min(255, v * 1.3) for v in c]; y = 2 * Y(i); return [min(255, max(0, y - v)) for v in i]
def lin(c): return sum(k * ((v / 255 / 12.92) if v / 255 <= .04045 else ((v / 255 + .055) / 1.055) ** 2.4) for k, v in zip((.2126, .7152, .0722), c))
contrast = lambda a, b: (max(lin(a), lin(b)) + .05) / (min(lin(a), lin(b)) + .05)
dist = lambda a, b: sum((x - y) ** 2 for x, y in zip(a, b)) ** .5
PAGE = TH['page']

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
LONG = '// a long file: a class with a long method\nexport class Depot {\n  sendAll(list: string[]): number {\n' + ''.join(f'    const n{i} = list.filter(a => a.length > {i}).length + 1;\n' for i in range(80)) + '    return 0;\n  }\n}\n'
files = {'src/long.ts': LONG, 'src/save.ts': SRC, 'src/rows.ts': 'export type Row = { path: string; size: number; body: string };\nexport const readFile = async (p: string, e: string) => p + e;\n', 'lib/list.ts': 'export const saveAll = 1;\n', 'readme.md': '# one\n'}
d = project(files, git=True); open(os.path.join(d, 'readme.md'), 'a').write('two\n'); open(os.path.join(d, 'src/rows.ts'), 'a').write('// changed\n')
def snap(pg, name):
    if SHOTS: time.sleep(.5); pg.screenshot(path=os.path.join(SHOTS, name + '.png'))

BIN = build()
with browser() as br:
    srv = start(BIN, d); pg = page(br, srv.url); ready(pg); open_file(pg, 'save.ts')
    ev(pg, "(pocketAdd('const a = 1;', 'src/save.ts', 3), true)"); ev(pg, "(uiErr('text'), uiErrClose(), true)")
    ev(pg, "(() => { if (!$('cmp')) { const e = document.createElement('div'); e.id = 'cmp'; document.body.appendChild(e); } return true; })()")
    # the search has no background of its own: its ground is the ink, a picture of the colour --rg-ink (js/tools/find-ring.js)
    INK = "(() => { const [r, g, b, a] = getComputedStyle($('peek')).getPropertyValue('--rg-ink').split(',').map(Number); return { y: .213 * r + .715 * g + .072 * b, a: a / 255 }; })()"
    def look(): o = {k: pg.evaluate(LOOK, [k, b, q]) for k, (b, q) in WIN.items()}; o['peek']['bg'] = ev(pg, INK); return o
    ev(pg, 'setTheme(9)'); time.sleep(.3); before = look()
    check('«планета»: no sheet of light windows is made', ev(pg, "!$('lightCss')"))
    dark = {k: v['bg'] for k, v in before.items() if not v or not v['bg'] or v['bg']['y'] > 70}; check('«планета»: every window is dark', not dark, dark)
    ev(pg, ON); time.sleep(.4); light = look()
    ev(pg, 'setTheme(9)'); time.sleep(.3); after = look(); diff = [k for k in before if before[k] != after[k]]; check('«планета» after «пыль»: every window as it was', not diff, diff)
    ev(pg, ON); time.sleep(.3)
    for k, v in light.items():
        check(f'«пыль»: {k} is light', v and v['bg'] and v['bg']['y'] > 205 and v['bg']['a'] > .8, v and v['bg'])
        bad = {q: y for q, y in v['ink'].items() if y > 135}; check(f'«пыль»: {k}: dark letters', not bad, bad)
        check(f'«пыль»: {k}: no filter', set(v['filter'].replace('none', '')) == set(), v['filter'])

    def pals(i, box='hl'): ev(pg, f'setSyn({i})'); return pg.evaluate(CODE, [box, CLS])
    P = [{k: seen(c) for k, c in pals(i).items()} for i in range(9)]
    for i in range(8):
        near = [(a, b, round(dist(P[i][a], P[i][b]))) for a, b in itertools.combinations('ksnfc', 2) if dist(P[i][a], P[i][b]) < (TH['first'].get('near', 40) if not i else 40)]
        check(f'palette {i + 1} in «пыль»: keyword, string, number, call and comment differ', not near, near)
        pale = {k: round(contrast(P[i][k], PAGE), 1) for k in P[i] if contrast(P[i][k], PAGE) < (2.4 if k == 'c' else 3.6)}; check(f'palette {i + 1} in «пыль»: reads on the paper', not pale, pale)
    twins = [(i + 1, j + 1) for i, j in itertools.combinations(range(8), 2) if sum(dist(P[i][k], P[j][k]) > 40 for k in 'ksntv') < 2]
    check('palettes 1–8 in «пыль» differ from each other', not twins, twins)
    check('the first: red keywords and green strings, as in the sample', P[0]['k'][0] - P[0]['k'][1] > TH.get('red', 90) and P[0]['s'][1] - P[0]['s'][0] > (40 if SC_ == 'dust' else 20), P[0])
    nine = pals(8); check('the ninth: its colours are what they were', all(nine[k] == [int(h[i:i + 2], 16) for i in (0, 2, 4)] for k, h in NINTH.items()), nine)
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
            c = {k: round(contrast(v, bg), 1) for k, v in got.items()}; table.append((i + 1, w, c)); low += [(i + 1, w, k, v) for k, v in c.items() if v < (3.5 if 'disc' in TH else 4.5)]   # the grey of «огонь» is the mock-up's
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
        pg.emulate_media(reduced_motion=mode); ev(pg, 'setTheme(9)'); time.sleep(.2); A = ev(pg, ANIM); ev(pg, ON); time.sleep(.2); B = ev(pg, ANIM)
        bad = [(x, y) for x, y in zip(A, B) if x != y]; check(f'the animations of the windows are those of the dark themes ({mode})', len(A) == len(B) and len(A) > 100 and not bad, bad[:4])
    pg.emulate_media(reduced_motion='no-preference')
    still = ev(pg, """(() => { const st = document.createElement('style'), e = document.createElement('div'), out = document.createElement('style'); e.className = 'zz'; $('pal').appendChild(e);
      st.textContent = '@keyframes zz { from { color: #fff; } } .zz { animation: zz 1s infinite; } @media (min-width: 1px) { .zz { animation: none; } }'; document.head.appendChild(st);
      out.textContent = ltTwins([st.sheet], LT_WIN); document.head.appendChild(out); const n = getComputedStyle(e).animationName; e.remove(); st.remove(); out.remove(); return n; })()""")
    check('a rule under a media condition that stops an animation stops its renamed copy too', still == 'none', still)
    check('a sheet that cannot be read is passed over', ev(pg, "(() => { const shut = { get cssRules() { throw new DOMException('no', 'SecurityError'); } }, all = [...document.styleSheets]; try { return ltTwins([shut, ...all], LT_WIN) === ltTwins(all, LT_WIN); } catch (e) { return String(e); } })()") is True)

    # the code itself on the paper of the main screen: its ground is one tone from top to bottom, in the usual view and over the whole window; the letters are not thinned; the neutral colours read
    PXJS = "async ([b, x, ys]) => { const i = new Image(); i.src = 'data:image/png;base64,' + b; await i.decode(); const c = document.createElement('canvas'); c.width = i.width; c.height = i.height; const g = c.getContext('2d'); g.drawImage(i, 0, 0); return ys.map(y => [...g.getImageData(x, y, 1, 1).data].slice(0, 3)); }"
    def column(x, ys): return pg.evaluate(PXJS, [base64.b64encode(pg.screenshot()).decode(), x, ys])
    INKED = "(q => { const e = document.querySelector(q), b = document.createElement('span'); let t = e; if (!e) return null; const g = getComputedStyle(t); return { c: g.color.match(/[\\d.]+/g).map(Number), w: g.fontWeight, sm: g.webkitFontSmoothing, sh: g.textShadow }; })"
    PARTS = {'text': ('#hl .x', 9), 'bracket': ('#hl .o.br', 7), 'sign': ('#hl .o:not(.br)', 7), 'dot': ('#hl .p', 7), 'comment': ('#hl .c', 5.5), 'five': ('#nums :is(.t5, .m5)', 5.5), 'ten': ('#nums :is(.t10, .m10)', 5.5)}
    open_file(pg, 'long.ts'); x = min(round(ev(pg, "$('hl').getBoundingClientRect().left")) + 760, ev(pg, 'innerWidth') - 240)   # left of the cards of the pocket
    ev(pg, 'setTheme(9)'); ev(pg, 'setSyn(8)'); time.sleep(.5); pl = {k: pg.evaluate(INKED, q) for k, (q, _) in PARTS.items()}; hl9 = pg.evaluate(INKED, '#hl')
    check('«планета»: the code is thinned, engraved and coloured as before', hl9['sm'] == 'antialiased' and hl9['sh'].startswith('rgba(0, 0, 0, 0.9) 0px -1px 0px') and pl['text']['c'] == [196, 188, 181] and pl['bracket']['c'] == [150, 138, 130] and pl['comment']['c'] == [125, 112, 102] and pl['five'] and pl['five']['c'][:3] == [150, 190, 210], (hl9, pl))
    ev(pg, 'setEdH(EDH.length)'); time.sleep(.5); g9 = column(x, [300])[0]; check('«планета», the whole window: the ground is dark as before', max(g9) < 20, g9); ev(pg, 'setEdH(0)')
    ev(pg, ON); time.sleep(.6)
    for w in ('#ed', '#term', '#side'): check(f'«пыль»: {w}: the letters are not thinned', ev(pg, f"getComputedStyle(document.querySelector('{w}')).webkitFontSmoothing") == 'auto')
    own = {q: pg.evaluate(INKED, q) for q in ('#hl .k', '#hl .c', '#hl .n')}; check('«пыль»: the edge of a letter has the colour of the letter', all(v['sh'].startswith('rgb({:g}, {:g}, {:g})'.format(*v['c'])) for v in own.values()), own)
    hl11 = pg.evaluate(INKED, '#hl'); check('«пыль»: no white edge over the letters', 'rgba(0, 0, 0' not in hl11['sh'] and hl11['w'] == hl9['w'], hl11)
    for i in range(9):
        ev(pg, f'setSyn({i})'); low = {}
        for k, (q, need) in PARTS.items():
            v = pg.evaluate(INKED, q); a = v['c'][3] if v and len(v['c']) > 3 else 1; r = v and contrast(seen([p * a + u * (1 - a) for p, u in zip(v['c'], TH['full'])]), PAGE)
            if not r or r < (not i and TH['first'].get(k) or need * TH['k']): low[k] = r and round(r, 1)
        check(f'palette {i + 1} on the paper: text 9, signs 7, comments and numbers 5.5 and more', not low, low)
        pale = {k: round(contrast(P[i][k], PAGE), 1) for k in P[i] if contrast(P[i][k], PAGE) < (not i and (TH['first'].get(k) or TH['first'].get('word')) or 5.5 * TH['k'])}; check(f'palette {i + 1} on the paper: every coloured word 5.5 and more', not pale, pale)
    ys = list(range(12, 420, 4)); usual = column(x, ys); mid = lambda P: [sorted(c)[len(c) // 2] for c in zip(*P)]; m = mid(usual); full = None
    white = [(y, p) for y, p in zip(ys, usual) if min(p) > max(m) + 8 and not ('disc' in TH and 70 <= y <= 106)]; check('«пыль», the usual view: nothing white behind the code', not white, white[:4])
    ev(pg, 'setEdH(EDH.length)'); time.sleep(.5); ys = list(range(12, 890, 4)); full = column(x, ys); off = [(y, p) for y, p in zip(ys, full) if max(abs(a - b) for a, b in zip(p, PAGE)) > 3]
    check('«пыль», the whole window: the paper of the theme from top to bottom', len(off) <= 3 and all(max(p) < 230 for _, p in off), off[:5])
    check('and the same tone as in the usual view', max(abs(a - b) for a, b in zip(mid(full), m)) <= TH.get('disc', 3), (mid(full), m))
    if os.environ.get('DUST_TABLE'): print('column, usual', usual[::8], '\ncolumn, whole', full[::16])
    STICK = "[$('stick'), $('stick').querySelector('.sl')].map((e, i) => { const g = i ? getComputedStyle(e) : getComputedStyle(e, '::before'); return { c: g.backgroundColor.match(/[\\d.]+/g).map(Number), f: g.backdropFilter }; })"
    for full in (True, False):
        ev(pg, f"setEdH({'EDH.length' if full else 0})"); time.sleep(.3); ev(pg, "(document.querySelector('.ed-body').scrollTop = 500, true)"); wait(pg, "!$('stick').hidden && $('stick').querySelector('.sl')", 'the pinned headers'); time.sleep(.3)
        st = ev(pg, STICK); c = [seen(v['c']) for v in st]
        check(f"the pinned headers ({'the whole window' if full else 'the usual view'}): solid, no blur, a step darker than the paper", all(len(v['c']) == 3 and v['f'] == 'none' for v in st) and all((-TH['disc'] < PAGE[k] - v[k] < 24) if 'disc' in TH and not full else 6 < PAGE[k] - v[k] < 24 for v in c for k in range(3)), (st, c)); snap(pg, 'pinned' + str(int(full)))
    ev(pg, 'setSyn(0)'); open_file(pg, 'save.ts')

    ev(pg, 'setSyn(0)')
    key(pg, 'Meta+p'); wait(pg, "!$('pal').hidden && $('palList').children.length", 'the files'); snap(pg, 'files'); key(pg, 'Escape')
    ev(pg, "(palette('dirs'), true)"); time.sleep(.3); snap(pg, 'folders'); key(pg, 'Escape')
    key(pg, 'Meta+g', .9); snap(pg, 'tree'); ring = ev(pg, "['gold', 'now', 'js', 'ts', 'file'].map(k => oc.cols[k])")
    check('the tree of files: the knots are ink on the light', ring and all(Y([int(v) for v in c.split(',')]) < 135 for c in ring), ring); key(pg, 'Escape')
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
    ev(pg, ON); time.sleep(.3); pg.reload(); ready(pg); v = pg.evaluate(LOOK, ['pal', *WIN['pal']]); check('after a reload the first screen is light', v['bg']['y'] > 205, v)
    snap(pg, 'reload')
    if SHOTS:
        open_file(pg, 'save.ts'); parts = []
        for i in range(9):
            ev(pg, f'setSyn({i})'); time.sleep(.4); r = ev(pg, "(() => { const r = $('hl').getBoundingClientRect(); return { x: r.left - 60, y: r.top - 6, width: 640, height: 240 }; })()"); parts.append(pg.screenshot(clip=r))
        sheet = br.new_context(viewport={'width': 1440, 'height': 900}).new_page()
        sheet.set_content('<body style="margin:0;display:grid;grid-template-columns:repeat(3,480px)">' + ''.join(f'<div style="font:12px sans-serif">{i + 1}<br><img width=476 src="data:image/png;base64,{base64.b64encode(p).decode()}"></div>' for i, p in enumerate(parts)))
        time.sleep(.5); sheet.screenshot(path=os.path.join(SHOTS, 'palettes.png'))
    # the mark of the Mac goes by the flag of the scene, not by the name or the number of the theme: another scene made light has it, «пыль» with the flag off has not
    mark = "['data-light', 'data-light-mac'].map(a => document.documentElement.hasAttribute(a))"
    ev(pg, '(SCENES.ring.light = LIGHTS["' + SC_ + '"], SCENES["' + SC_ + '"].light = null, setTheme(9), setTheme(10))'); time.sleep(.3); a = ev(pg, mark); ev(pg, ON); time.sleep(.3); b = ev(pg, mark); ev(pg, '(delete SCENES.ring.light, SCENES["' + SC_ + '"].light = LIGHTS["' + SC_ + '"], setTheme(9), ' + ON + ')'); time.sleep(.3); c = ev(pg, mark)
    check('the mark of the Mac follows the light flag of the scene, whatever the theme', (a, b, c) == ([True, True], [False, False], [True, True]), (a, b, c))
    check('no errors', not pg.errs, pg.errs[:3]); pg.close()
    if 'disc' in TH: stop(srv); done('dust_windows')                            # the strokes of the letters are not for it
    # the strokes on a screen of two pixels to one: the second font is the measure, the thin ones come near it. Each stands between the bare edge of D409 (thin to the owner) and that of D412 (a little too dense), about a quarter of the way back from D412
    INK = '''async b => { const i = new Image(); i.src = 'data:image/png;base64,' + b; await i.decode(); const c = document.createElement('canvas'), w = c.width = i.width, h = c.height = i.height, g = c.getContext('2d'); g.drawImage(i, 0, 0);
      const d = g.getImageData(0, 0, w, h).data, y = Array.from({ length: w * h }, (_, k) => .2126 * d[k * 4] + .7152 * d[k * 4 + 1] + .0722 * d[k * 4 + 2]), s = [...y].sort((a, b) => a - b), bg = s[Math.floor(s.length * .9)], top = bg - s[Math.floor(s.length * .003)], runs = [];
      for (let q = 0; q < h; q++) for (let x = 0, sum = 0, n = 0; x <= w; x++) { const v = x < w ? Math.min(1, Math.max(0, bg - y[q * w + x]) / top) : 0; if (v > .12) { sum += v; n++; } else { if (n && n < 7) runs.push(sum); sum = n = 0; } }
      return runs.sort((a, b) => a - b)[runs.length >> 1]; }'''
    cx = br.new_context(viewport={'width': 1440, 'height': 900}, device_scale_factor=2); cx.add_init_script(INIT); give(cx, srv.url); p2 = cx.new_page(); p2.goto(origin(srv.url) + '/'); ready(p2); open_file(p2, 'save.ts'); ev(p2, '(' + ON + ', setSyn(8), setEdH(EDH.length), true)')
    ev(p2, "(() => { const e = document.createElement('span'); e.id = 'zzInk'; e.className = 'x'; e.textContent = 'parcels moved from shelf'; e.style.cssText = 'position:absolute;left:0;top:300px;white-space:pre'; $('hl').appendChild(e); return true; })()")
    ink = lambda: (time.sleep(.35), round(p2.evaluate(INK, base64.b64encode(p2.locator('#zzInk').screenshot()).decode()), 3))[1]
    edge = lambda es, ew: ev(p2, f"(document.documentElement.style.setProperty('--es', '{es}px'), document.documentElement.style.setProperty('--ew', '{ew}px'), true)")
    ev(p2, '(setFont(1), true)'); time.sleep(.6); two = ink(); stem = {}
    for f, dense in {3: (.3, .5), 4: (.15, .3), 5: (.15, .2), 6: (.15, .4), 7: (.15, .4), 8: (.15, .5), 9: (.45, .5)}.items():
        ev(p2, f'(setFont({f}), true)'); time.sleep(.6); now = ink(); edge(.15, 0); lo = ink(); edge(*dense); hi = ink(); stem[f + 1] = (lo, now, hi, round((now - lo) / (hi - lo), 2))
    off = {f: v for f, v in stem.items() if not .6 <= v[3] <= .88}; check('«пыль» on a Mac: the strokes of the thin fonts are a little under those of D412 and well over those of D409', not off, stem)
    off = {f: v for f, v in stem.items() if f != 10 and not .88 <= v[1] / two <= 1.0}; check('and near those of the second font', not off, (two, stem))
    EDGE = "[$('hl'), $('term'), $('side')].map(e => parseFloat(getComputedStyle(e).webkitTextStrokeWidth))"
    ev(p2, 'setFont(1)'); e2 = ev(p2, EDGE); ev(p2, 'setFont(3)'); e4 = ev(p2, EDGE); check('the second font has no stroke of its own, the fourth has, the terminal and the menu too', e2[0] == 0 and 0 < e4[0] <= .5 and e4[1] > 0 and e4[2] > 0, (e2, e4))
    sh = ev(p2, "getComputedStyle($('term')).textShadow"); check('and the letters of the terminal have the edge of their own colour', sh.startswith(TH['term'] + ' 0.3px'), sh)
    ev(p2, 'setTheme(9)'); time.sleep(.3); e = ev(p2, EDGE); check('«планета»: no stroke round the letters', e == [0, 0, 0], e); cx.close()
    # Windows: the letters and the colours of the code are what they were in D403, only the ground is new
    pw = page(br, srv.url, "Object.defineProperty(Navigator.prototype, 'platform', { get: () => 'Win32' })"); ready(pw); open_file(pw, 'long.ts'); ev(pw, ON); ev(pw, 'setSyn(8)'); time.sleep(.4)
    v = {k: pw.evaluate(INKED, q) for k, (q, _) in PARTS.items()}; h = pw.evaluate(INKED, '#hl')
    check('«пыль» on Windows: the letters and their colours are not touched', h['sh'].startswith(('rgba(0, 0, 0, 0.9)' if SC_ in ('dust', 'kamin-light') else 'rgba({}, {}, {}, 0.9)'.format(*TH['full'])) + ' 0px -1px 0px') and [v[k]['c'] for k in ('text', 'bracket', 'comment')] == [[196, 188, 181], [150, 138, 130], [125, 112, 102]] and v['five']['c'][3] < .95 and not ev(pw, "document.documentElement.hasAttribute('data-light-mac')"), (h, v))
    ev(pw, 'setFont(3)'); e = ev(pw, "[$('hl'), $('term'), $('side')].map(e => parseFloat(getComputedStyle(e).webkitTextStrokeWidth))"); check('the same: no stroke round the letters', e == [0, 0, 0], e)
    ev(pw, 'setSyn(0)'); c = pw.evaluate(INKED, '#hl .x')['c']; check('the same, the first palette', c == TH['sx'], c)
    ev(pw, 'setEdH(EDH.length)'); time.sleep(.3); c = ev(pw, "getComputedStyle($('ed')).backgroundColor"); check('and the paper over the whole window', c == 'rgb({}, {}, {})'.format(*TH['full']), c); stop(srv)
done('dust_windows')
