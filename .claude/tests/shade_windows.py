# «подсветка · тень» dims the code around the block of the caret in the editor only: in every window that shows code or names of files (the search over
# the project and in the file, the declaration, the revert card, the pocket, the files, the folders, the list of the commit, the git screen) each piece of text has
# the look it has with «подсветка» off: colour, opacity and filter of the whole chain up to the page, shadow and stroke. In «планета» and in «пыль».
# And in «пыль» on a Mac the code in the windows is as dense as in the editor, in every font; Windows and the dark themes have no such edge.
#   python3 .claude/tests/shade_windows.py        (SHADE_SHOTS=<folder>: pictures of the windows; SHADE_TABLE=1: what was measured)
import base64
from beacon_test import *

SHOTS = os.environ.get('SHADE_SHOTS')
SAVE = '''import { readFile } from './rows';
const LIMIT = 40;
export function first(a: number) {
  return a + LIMIT;                       // the block of the caret
}
export async function saveAll(rows: string[]) {
  for (const row of rows.slice(0, LIMIT)) {
    if (!row) throw new Error("too big");
    await readFile(row, "utf8");
  }
  return rows.length;
}
'''
d = project({'src/save.ts': SAVE, 'src/rows.ts': '// reads one file\nexport async function readFile(p: string, e: string) {\n  const n = 12;\n  return p + "/" + e + n;\n}\n', 'lib/list.ts': 'export const list = 1;\n'}, git=True)
open(os.path.join(d, 'src/save.ts'), 'a').write('// changed\n')
# every element of the box with a text of its own: [text, colour, opacity of the chain, filters of the chain, shadow, stroke]
LOOK = """(q => { const out = []; for (const b of document.querySelectorAll(q)) for (const e of [b, ...b.querySelectorAll('*')]) {
  const t = [...e.childNodes].filter(n => n.nodeType === 3).map(n => n.data).join('').trim(); if (!t || !e.getClientRects().length) continue;
  let o = 1, f = ''; for (let p = e; p; p = p.parentElement) { const g = getComputedStyle(p); o *= +g.opacity; if (g.filter !== 'none') f += g.filter; }
  const g = getComputedStyle(e); out.push([t.slice(0, 24), g.color, +o.toFixed(3), f, g.textShadow, g.webkitTextStroke]); } return out; })"""
CARET = "(() => { ta.focus(); const p = ta.value.indexOf('%s') + 2; ta.setSelectionRange(p, p); draw(); return true; })()"
BIN = build()
with browser() as br:
    srv = start(BIN, d); pg = page(br, srv.url); ready(pg); open_file(pg, 'save.ts'); wait(pg, 'cur && cur.marks && cur.hunks.length', 'the marks')
    pg.add_style_tag(content='*, *::before, *::after { animation: none !important; transition: none !important; }')   # the breath of the pocket and the ways in of the windows are not what is compared
    ev(pg, "(pocketAdd('const a = \"b\"; // c', 'src/save.ts', 3), true)")
    def close(): key(pg, 'Escape', .3)
    def search(kind, text): ev(pg, f"(peekOpen('{kind}'), true)"); pg.fill('#pkIn', text); wait(pg, "$('pkPrev').querySelector('.k')", 'the preview')
    def definition(): ev(pg, CARET % 'readFile(row'); key(pg, 'F12'); wait(pg, "!$('df').hidden && $('dfCode').querySelector('.k')", 'the declaration')
    def commit(): pg.click('#cmBtn'); wait(pg, "!$('cm').hidden && $('cmFiles').children.length", 'the commit window')
    WINS = [('search in the project', '#peek', lambda: search('proj', 'readFile'), close), ('search in the file', '#peek', lambda: search('file', 'row'), close),
            ('declaration', '#df', definition, close), ('revert card', '#rv', lambda: ev(pg, '(rvOpen(cur.hunks[0]), true)'), close),
            ('pocket', '#pocket', lambda: None, lambda: None), ('files, Cmd+P', '#pal', lambda: key(pg, 'Meta+p'), close),
            ('folders', '#pal', lambda: ev(pg, "(palette('dirs'), true)"), close), ('folders, Cmd+B', '#oc', lambda: key(pg, 'Meta+b', .9), close), ('commit', '#cmFiles', commit, close)]
    def all_windows(tag):
        got = {}
        for name, box, op, cl in WINS:
            ev(pg, CARET % 'return a'); op(); time.sleep(.7); got[name] = pg.evaluate(LOOK, box)
            if SHOTS: pg.screenshot(path=os.path.join(SHOTS, f'{tag}-{name}.png'.replace(' ', '_')))
            cl()
        ev(pg, 'gitToggle(true)'); waits(pg, lambda s: any('/git' in f.url for f in pg.frames), 'the frame'); fr = next(f for f in pg.frames if '/git' in f.url)
        waits(pg, lambda s: fr.evaluate("document.querySelectorAll('.dl').length > 0"), 'the git screen'); time.sleep(.6); got['git screen'] = fr.evaluate(LOOK, '.dl'); ev(pg, 'gitToggle(false)')
        return got
    def mode(m): ev(pg, f"(() => {{ while (RAIL.on !== {m}) railToggle(); return true; }})()"); ev(pg, CARET % 'return a'); time.sleep(.3)
    ed = lambda: ev(pg, "[...$('hl').querySelectorAll('.l')].map(l => { const s = l.querySelector('span'); return s ? +getComputedStyle(s).opacity : null; })")
    for th, tn in ((9, '«планета»'), (11, '«пыль»')):
        ev(pg, f'setTheme({th})'); time.sleep(.4)
        mode(0); plain = ed(); off = all_windows(f'{th}-off'); mode(2); dim = ed(); shade = all_windows(f'{th}-shade')
        check(f'{tn}: off, no line of the editor is dimmed', set(plain) <= {1, None}, plain)
        check(f'{tn}: «тень», the block of the caret is bright, the rest of the editor at .34', dim[2:5] == [1, 1, 1] and dim[0] == dim[1] == dim[6] == .34, dim)
        for name in off:
            a, b = off[name], shade[name]; bad = [(x, y) for x, y in zip(a, b) if x != y]
            if os.environ.get('SHADE_TABLE'): print(tn, name, len(a), len(b), 'differ', len(bad), 'opacity<1:', sorted({x[2] for x in b if x[2] < 1}), 'filter:', {x[3] for x in b}, [x for x in b if 'function' in x[0] or 'return' in x[0]][:1])
            check(f'{tn}: {name}: the text with «тень» is as without it', len(a) > 0 and len(a) == len(b) and not bad, (len(a), len(b), bad[:3]))
    check('no errors on the page', not pg.errs, pg.errs)

    # the density: the ink of one line, per px of its box, in the editor and in the windows, on a screen of two pixels to one
    pg.context.close(); nc = br.new_context; br.new_context = lambda **k: nc(**{**k, 'device_scale_factor': 2}); p2 = page(br, srv.url); br.new_context = nc
    ready(p2); open_file(p2, 'save.ts'); ev(p2, "(setTheme(11), pocketAdd('const n = 12;', 'src/rows.ts', 3), true)"); wait(p2, 'cur && cur.marks && cur.hunks.length', 'the marks')
    p2.add_style_tag(content='*, *::before, *::after { animation: none !important; transition: none !important; }')
    INK = '''async ([b, area]) => { const i = new Image(); i.src = 'data:image/png;base64,' + b; await i.decode(); const c = document.createElement('canvas'); c.width = i.width; c.height = i.height; const g = c.getContext('2d'); g.drawImage(i, 0, 0);
      const a = g.getImageData(0, 0, i.width, i.height).data, y = []; for (let k = 0; k < a.length; k += 4) y.push(.213 * a[k] + .715 * a[k + 1] + .072 * a[k + 2]); const paper = [...y].sort((p, q) => p - q)[y.length >> 1];
      return y.reduce((t, v) => t + Math.max(0, paper - v), 0) / paper / area; }'''                             # as a share of the paper: that of a window is a little lighter than that of the page
    LONG, SHORT = 'export async function readFile(p: string, e: string) {', 'const n = 12;'   # a long line is the steadier measure; the pocket has the short one, which never scrolls in its card
    def ink(q, line):                                                         # an effect of the scene may take the code off the screen for a while: asked again until it is there
        for _ in range(60):
            v = ink1(q, line)
            if v > .015: return v
            time.sleep(.25)
        raise AssertionError('no ink: ' + q)
    def ink1(q, line):
        r = p2.evaluate("(([q, line]) => { const e = [...document.querySelectorAll(q)].find(e => e.textContent.trim() === line), it = document.createTreeWalker(e, NodeFilter.SHOW_TEXT), g = document.createRange(); let n, a = null, z; while ((n = it.nextNode())) if (n.data.trim()) { a = a || n; z = n; } g.setStart(a, a.length - a.data.trimStart().length); g.setEnd(z, z.length); const r = g.getBoundingClientRect(); return { x: r.left, y: r.top, width: r.width, height: r.height }; })", [q, line])
        return p2.evaluate(INK, [base64.b64encode(p2.screenshot(clip=r)).decode(), r['width'] * r['height']])   # by the box of the text, not by the picture: its height is rounded to whole pixels
    open_file(p2, 'rows.ts'); ed_ink = []
    for f in range(10): ev(p2, f'(setFont({f}), true)'); time.sleep(.5); ed_ink.append([ink('#hl .l', LONG), ink('#hl .l', SHORT)])
    open_file(p2, 'save.ts'); got = {}
    for f in range(10):
        ev(p2, f'(setFont({f}), true)'); time.sleep(.5); ev(p2, CARET % 'readFile(row'); key(p2, 'F12'); wait(p2, "!$('df').hidden && $('dfCode').querySelector('.k')", 'the declaration'); time.sleep(.3)
        got[f + 1] = [round(ink('#dfCode .q', LONG) / ed_ink[f][0], 2), round(ink('#pocket pre', SHORT) / ed_ink[f][1], 2)]
        if SHOTS and f == 3: p2.screenshot(path=os.path.join(SHOTS, 'dense.png'), clip={'x': 280, 'y': 0, 'width': 620, 'height': 340})
        key(p2, 'Escape', .2)
    if os.environ.get('SHADE_TABLE'): print('ink to the ink of the editor', got)
    off = {f: v for f, v in got.items() if any(abs(x - 1) > .08 for x in v)}; check('«пыль» on a Mac: the declaration and the pocket are as dense as the editor, all ten fonts', not off, off)
    # the rest by the rules: smoothing, shadow and stroke; the preview and the lines of the search have a small font of their own
    FACE = "(q => { const e = document.querySelector(q); if (!e) return null; const g = getComputedStyle(e); return [g.webkitFontSmoothing, g.textShadow === 'none' ? '' : g.textShadow.startsWith(g.color) ? g.textShadow.slice(g.color.length + 1) : 'other', g.webkitTextStrokeWidth]; })"
    def faces(p):
        ev(p, "(setFont(3), peekOpen('file'), true)"); p.fill('#pkIn', 'const'); wait(p, "$('pkPrev').querySelector('.k') && document.querySelector('#pkList .x')", 'the search'); o = {q: p.evaluate(FACE, q) for q in ('#pkPrev .k', '#pkList .x', '#pkList .x b')}; key(p, 'Escape', .3)
        wait(p, 'cur && cur.marks && cur.hunks.length', 'the marks'); ev(p, "(() => { const s = document.createElement('span'); s.className = 'k'; $('rvCode').appendChild(s); return true; })()"); o['#rvCode .k'] = p.evaluate(FACE, '#rvCode .k'); o['#hl .k'] = p.evaluate(FACE, '#hl .k'); return o
    v = faces(p2); check('the revert card has the edge of the editor', v['#rvCode .k'] == v['#hl .k'] and v['#hl .k'][2] != '0px', v)
    check('the search: letters not thinned, an edge of their own colour, no stroke', all(v[q] == ['auto', '0.15px 0px 0px', '0px'] for q in ('#pkPrev .k', '#pkList .x', '#pkList .x b')), v)
    ev(p2, 'gitToggle(true)'); waits(p2, lambda s: any('/git' in f.url for f in p2.frames), 'the frame'); fr = next(f for f in p2.frames if '/git' in f.url); waits(p2, lambda s: fr.evaluate("document.querySelectorAll('.dl.add').length > 0"), 'the git screen')
    g = fr.evaluate(FACE, '.dl.add'); check('the git screen: the same', g == ['auto', '0.15px 0px 0px', '0px'], g); ev(p2, 'gitToggle(false)')
    ev(p2, 'setTheme(9)'); time.sleep(.3); v = faces(p2); check('«планета»: the windows are thinned and have no edge', all(x[0] == 'antialiased' and x[1] in ('', 'other') and x[2] == '0px' for x in v.values()), v)
    p2.context.close(); pw = page(br, srv.url, "Object.defineProperty(Navigator.prototype, 'platform', { get: () => 'Win32' })"); ready(pw); open_file(pw, 'save.ts'); ev(pw, 'setTheme(11)'); time.sleep(.3); v = faces(pw); del v['#hl .k']
    check('Windows, «пыль»: the windows as they were', all(x == ['antialiased', '', '0px'] for x in v.values()), v)
    check('no errors on these pages', not p2.errs + pw.errs, p2.errs + pw.errs)
done('shade_windows')
