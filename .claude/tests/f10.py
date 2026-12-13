# F10: merge conflicts (js/tools/conflict.js; the conflict group of the git screen: gitlog.go `markConflicts`, web/git.html).
# A file with two blocks: the counter, tinted lines, the caption; Alt+U (ours), Alt+N (theirs), Alt+B (both), each undone exactly by one
# Cmd+Z; a click on «theirs» in the caption; a diff3 block with a base part; a CRLF file keeps CRLF; blocks at the very start and end of a
# file; an empty side; Alt+J wraps; a file without conflicts shows nothing and `<<` types normally, and Alt+J there is not taken; a repeated
# Alt+U and Alt+U with the palette open do nothing; a block at the very end without a final newline with an empty kept side leaves no extra
# newline; a 20 000-line file without conflicts is scanned at most once per typed character; 20 redraws leave one caption per block and read
# no caption's width; a caption moved over its marker (a long marker name): a click on the marker text, or a Shift+click on an action, only
# puts the caret, a plain click on «theirs» still resolves. The git screen: a real merge conflict is
# its own group «конфликты · 1» above the rest and leaves it once resolved, saved and added. A clean console.
#   python3 .claude/tests/f10.py        (F10_SHOT=<file.png>: the owner's package.json and a .ts file with 10 lines a side, <name>-ts.png)
import subprocess
from beacon_test import *

def blk(o, t, nu='Updated upstream', nt='Stashed changes', base=None, nl='\n'):
    s = f'<<<<<<< {nu}{nl}' + ''.join(x + nl for x in o)
    if base is not None: s += f'||||||| base{nl}' + ''.join(x + nl for x in base)
    return s + f'======={nl}' + ''.join(x + nl for x in t) + f'>>>>>>> {nt}{nl}'
TWO = 'head\n' + blk(['a1', 'a2'], ['b1']) + 'mid\n' + blk(['c1'], ['d1', 'd2'], 'HEAD', 'feature') + 'tail\n'
PKG = '{\n' + blk(['  "version": "10.5.3-37d091220261303",'], ['  "version": "10.5.3-37d091220261421",']) + '  "name": "turbo-frontend",\n  "description": "",\n  "main": "index.jsx",\n  "private": true\n}\n'
TS = 'import { x } from "./x";\n\n' + blk([f'export const up{i} = x + {i};   // ours {i}' for i in range(10)], [f'export const down{i} = x * {i};  // theirs {i}' for i in range(10)], 'HEAD', 'feature/grid') + 'export default x;\n'
files = {'two.txt': TWO, 'd3.txt': 'x\n' + blk(['o'], ['t'], base=['b']) + 'y\n', 'crlf.txt': 'p\r\n' + blk(['o'], ['t'], nl='\r\n') + 'q\r\n',
         'edges.txt': blk(['s1'], ['s2']) + 'middle\n' + blk(['e1'], ['e2']).rstrip('\n'), 'empty.txt': 'x\n' + blk([], ['t1']) + 'y\n',
         'plain.ts': 'const a = 1;\n', 'rep.txt': 'x\n' + blk(['o'], ['t']) + 'y\n', 'two2.txt': TWO,
         'eof.txt': 'x\n' + blk([], ['t']).rstrip('\n'), 'eof2.txt': 'x\n' + blk(['o'], []).rstrip('\n'),
         'big.txt': ''.join(f'line {i}\n' for i in range(20000)), 'long.txt': 'x\n' + blk(['o'], ['t'], nu='n' * 300) + 'y\n', 'package.json': PKG, 'grid.ts': TS, 'm.txt': 'one\ntwo\n'}
d = project(files, git=True)
g = lambda *a: subprocess.run(['git', '-c', 'user.name=t', '-c', 'user.email=t@t', *a], cwd=d, capture_output=True)
g('checkout', '-qb', 'other'); open(os.path.join(d, 'm.txt'), 'w').write('one\nOTHER\n'); g('commit', '-qam', 'other')
g('checkout', '-q', '-'); open(os.path.join(d, 'm.txt'), 'w').write('one\nMAIN\n'); g('commit', '-qam', 'main'); g('merge', 'other')
open(os.path.join(d, 'plain.ts'), 'w').write('const a = 2;\n')                   # an ordinary change next to the conflict
SHOT = os.environ.get('F10_SHOT')
def tag(pg): return ev(pg, "$('tagS').textContent")
def at(pg, n): ev(pg, f"(ta.focus(), ta.setSelectionRange({n}, {n}))"); time.sleep(.1)
def undo(pg): pg.focus('#ta'); key(pg, 'Meta+z', .3)

binary = build()
with browser() as br:
    srv = start(binary, d, cwd=REPO); pg = page(br, srv.url); ready(pg)
    open_file(pg, 'two.txt'); time.sleep(.3)
    check('two blocks: counter 2', tag(pg) == 'конфликтов: 2', tag(pg))
    cls = ev(pg, "[...document.querySelectorAll('#hl .l')].map(l => l.className.split(' ').filter(c => c.startsWith('cf-')).join(''))")
    check('tinted lines: markers, ours, theirs', cls[:8] == ['', 'cf-m', 'cf-u', 'cf-u', 'cf-m', 'cf-t', 'cf-m', ''], cls[:8])
    lab = ev(pg, "[...document.querySelectorAll('#hl .cf-lab')].map(l => l.textContent)")
    check('caption: only the three actions', lab == ['ourstheirsоба'] * 2 and ev(pg, "[...document.querySelectorAll('#hl .cf-lab')].every(l => l.children.length === 3 && [...l.children].every(u => u.tagName === 'U' && u.dataset.k))"), lab)
    at(pg, 0); key(pg, 'Alt+KeyU')
    check('Alt+U keeps ours of the next block below the caret', text(pg) == 'head\na1\na2\nmid\n' + blk(['c1'], ['d1', 'd2'], 'HEAD', 'feature') + 'tail\n', text(pg))
    check('counter 1, caret on the first kept line', tag(pg) == 'конфликтов: 1' and ev(pg, "caret()[0]") == 1, [tag(pg), ev(pg, "caret()")])
    undo(pg); check('one undo restores exactly', text(pg) == TWO and tag(pg) == 'конфликтов: 2', text(pg))
    at(pg, TWO.index('c1')); key(pg, 'Alt+KeyN')
    check('Alt+N keeps theirs of the block under the caret', text(pg) == 'head\n' + blk(['a1', 'a2'], ['b1']) + 'mid\nd1\nd2\ntail\n', text(pg))
    undo(pg); at(pg, TWO.index('b1')); key(pg, 'Alt+KeyB')
    check('Alt+B keeps both, ours first', text(pg).startswith('head\na1\na2\nb1\nmid\n<<<<<<< HEAD'), text(pg))
    undo(pg); check('undo after Alt+B', text(pg) == TWO, text(pg))
    at(pg, len(TWO)); key(pg, 'Alt+KeyJ'); check('Alt+J wraps to the first block', ev(pg, "ta.selectionStart") == 5, ev(pg, "ta.selectionStart"))
    key(pg, 'Alt+KeyJ'); check('Alt+J: the next block', ev(pg, "ta.selectionStart") == TWO.index('<<<<<<< HEAD'), ev(pg, "ta.selectionStart"))
    r = ev(pg, "(() => { const u = [...document.querySelectorAll('#hl .cf-lab')][0].querySelector('u[data-k=n]').getBoundingClientRect(); return [u.left + u.width / 2, u.top + u.height / 2]; })()")
    hit = ev(pg, f"(e => e && (e.id || e.className || e.tagName))(document.elementFromPoint({r[0]}, {r[1]}))")
    pg.mouse.click(*r); time.sleep(.3)
    check('a click on «theirs» resolves that block', text(pg) == 'head\nb1\nmid\n' + blk(['c1'], ['d1', 'd2'], 'HEAD', 'feature') + 'tail\n', [hit, r])
    at(pg, 0); key(pg, 'Alt+KeyU'); check('last one resolved: the note', text(pg) == 'head\nb1\nmid\nc1\ntail\n' and tag(pg) == 'конфликты решены — сохраните и сделайте git add', tag(pg))
    open_file(pg, 'd3.txt'); at(pg, 0); key(pg, 'Alt+KeyB'); check('diff3: the base part goes', text(pg) == 'x\no\nt\ny\n', text(pg))
    open_file(pg, 'crlf.txt'); at(pg, 0); key(pg, 'Alt+KeyN'); save(pg); disk = open(os.path.join(d, 'crlf.txt'), 'rb').read()
    check('CRLF kept on disk', text(pg) == 'p\nt\nq\n' and disk == b'p\r\nt\r\nq\r\n', [text(pg), disk])
    open_file(pg, 'edges.txt'); at(pg, 0); key(pg, 'Alt+KeyU'); key(pg, 'Alt+KeyN')
    check('blocks at the very start and end (no final newline)', text(pg) == 's1\nmiddle\ne2', repr(text(pg)))
    open_file(pg, 'empty.txt'); at(pg, 0); key(pg, 'Alt+KeyU'); check('empty side: the block goes', text(pg) == 'x\ny\n', repr(text(pg)))
    open_file(pg, 'plain.ts'); time.sleep(.2)
    check('no conflicts: nothing shown', ev(pg, "document.querySelectorAll('#hl [class*=cf-]').length") == 0 and 'конфликт' not in tag(pg), tag(pg))
    pg.focus('#ta'); key(pg, 'End'); pg.keyboard.type('<<'); check('typing << works', text(pg).startswith('const a = 2;\n<<') or text(pg).startswith('const a = 2;<<'), repr(text(pg)))
    ev(pg, "(window.__pd = null, document.addEventListener('keydown', e => { if (e.code === 'KeyJ') window.__pd = e.defaultPrevented; }), 0)")
    pg.focus('#ta'); key(pg, 'Alt+KeyJ'); check('no conflicts: Alt+J goes on, not prevented', ev(pg, "window.__pd") is False, ev(pg, "window.__pd"))
    R = files['rep.txt']; open_file(pg, 'rep.txt'); at(pg, 0)
    ev(pg, "(ta.dispatchEvent(new KeyboardEvent('keydown', {code: 'KeyU', key: 'u', altKey: true, repeat: true, bubbles: true, cancelable: true})), 0)"); time.sleep(.2)
    check('a repeated Alt+U does nothing', text(pg) == R, repr(text(pg)))
    key(pg, 'Meta+p', .5); key(pg, 'Alt+KeyU'); key(pg, 'Escape', .3); check('palette open: Alt+U does nothing', text(pg) == R, repr(text(pg)))
    for f, k in (('eof.txt', 'Alt+KeyU'), ('eof2.txt', 'Alt+KeyN')):
        open_file(pg, f); at(pg, 0); key(pg, k); check(f'end of file, no final newline, empty kept side ({f})', text(pg) == 'x\n', repr(text(pg)))
    open_file(pg, 'big.txt'); at(pg, 0)
    ev(pg, "(window.__scan = cfScan, window.__n = 0, cfScan = v => (window.__n++, window.__scan(v)), 0)")
    pg.focus('#ta'); pg.keyboard.type('abcdefghij'); time.sleep(.5)
    n = ev(pg, "window.__n"); ev(pg, "(cfScan = window.__scan, 0)")
    check('20 000 lines, 10 characters typed: at most 10 scans', 0 < n <= 10, n)
    open_file(pg, 'two2.txt'); time.sleep(.3)
    r = ev(pg, """(() => { const d = Object.getOwnPropertyDescriptor(HTMLElement.prototype, 'offsetWidth'); let n = 0;
      Object.defineProperty(HTMLElement.prototype, 'offsetWidth', { configurable: true, get() { if (this.classList.contains('cf-lab')) n++; return d.get.call(this); } });
      for (let i = 0; i < 20; i++) draw();
      Object.defineProperty(HTMLElement.prototype, 'offsetWidth', d);
      return [n, document.querySelectorAll('#hl .cf-lab').length, [...document.querySelectorAll('#hl .l')].filter(l => l.querySelectorAll('.cf-lab').length > 1).length]; })()""")
    check('20 redraws: one caption per block, no width read', r == [0, 2, 0], r)
    L = files['long.txt']; open_file(pg, 'long.txt'); at(pg, 0); time.sleep(.2)
    def box(sel):                                                                # waits for the caption: a click may redraw the lines
        waits(pg, lambda _: ev(pg, f"!!document.querySelector('#hl .cf-lab {sel}')"), 'caption ' + sel, 5)
        return ev(pg, f"(() => {{ const u = document.querySelector('#hl .cf-lab {sel}').getBoundingClientRect(); return [u.left + u.width / 2, u.top + u.height / 2]; }})()")
    def gap():                                                                   # between «ours» and «theirs»: over the marker's text, on no action
        box('u[data-k=n]')
        return ev(pg, "(() => { const a = document.querySelector('#hl .cf-lab u[data-k=u]').getBoundingClientRect(), b = document.querySelector('#hl .cf-lab u[data-k=n]').getBoundingClientRect(); return [(a.right + b.left) / 2, (a.top + a.bottom) / 2]; })()")
    gap(); check('long marker: the caption moved over it, inside the field', ev(pg, "document.querySelector('#hl .cf-lab').getBoundingClientRect().right <= edBody.getBoundingClientRect().right"), ev(pg, "document.querySelector('#hl .cf-lab').style.left"))
    pg.mouse.click(*gap()); time.sleep(.3)
    check('a click on the marker text under the caption only puts the caret', text(pg) == L and ev(pg, "caret()[0]") == 1, [ev(pg, "caret()"), text(pg)[:20]])
    pg.keyboard.down('Shift'); pg.mouse.click(*box('u[data-k=n]')); pg.keyboard.up('Shift'); time.sleep(.3)
    check('Shift+click on «theirs» does not resolve', text(pg) == L, text(pg)[:20])
    pg.mouse.click(*box('u[data-k=n]')); time.sleep(.3)
    check('a plain click on «theirs» of a moved caption resolves', text(pg) == 'x\nt\ny\n', repr(text(pg)[:30]))
    # D108: the owner's block (package.json): two different tints in the default theme and in «лёд»; the caption only the three actions,
    # after the marker's text and apart from each other, at the largest size with two fonts; a click on each still resolves
    open_file(pg, 'package.json'); at(pg, len(PKG)); time.sleep(.3)
    BG = "(s => getComputedStyle(document.querySelector('#hl .l.' + s)).backgroundColor)"
    for th in (0, 1):
        ev(pg, f"setTheme({th})"); time.sleep(.3); u, t = ev(pg, BG + "('cf-u')"), ev(pg, BG + "('cf-t')")
        check(f'theme {th}: ours and theirs tinted differently', u != t and 'rgba(0, 0, 0, 0)' not in (u, t), [u, t])
    GEO = """(() => { const l = document.querySelector('#hl .cf-lab'), r = n => { const b = n.getBoundingClientRect(); return [b.left, b.top, b.right, b.bottom]; };
      const g = document.createRange(); g.selectNodeContents(l.parentNode); g.setEndBefore(l);
      return [l.textContent, [...l.children].map(r), r(g)]; })()"""
    meet = lambda a, b: a[0] < b[2] and b[0] < a[2] and a[1] < b[3] and b[1] < a[3]
    _, rest = PKG.split('>>>>>>> Stashed changes\n'); o, t = '  "version": "10.5.3-37d091220261303",\n', '  "version": "10.5.3-37d091220261421",\n'
    ev(pg, "setSize(SIZES.length - 1)")
    for fn in ('Martian Mono', 'Azeret Mono'):
        ev(pg, f"setFont(FONTS.findIndex(f => f[0] === '{fn}'))"); ev(pg, "document.fonts.ready.then(() => 0)"); time.sleep(.6); box('u')
        txt, w, mk = ev(pg, GEO)
        check(f'{fn}: the caption is the three actions only', txt == 'ourstheirsоба' and len(w) == 3, txt)
        check(f'{fn}: the actions apart from each other and after the marker text', not any(meet(w[i], w[k]) for i in range(3) for k in range(i + 1, 3)) and not any(meet(x, mk) for x in w) and w[0][0] > mk[2], [w, mk])
        for k, kept in (('u', o), ('n', t), ('b', o + t)):
            pg.mouse.click(*box(f'u[data-k={k}]')); time.sleep(.3)
            check(f'{fn}: a click on «{k}» resolves', text(pg) == '{\n' + kept + rest, repr(text(pg)[:60]))
            undo(pg); time.sleep(.2); at(pg, len(PKG))
    if SHOT:
        open_file(pg, 'package.json'); at(pg, 0); time.sleep(.5); pg.screenshot(path=SHOT)
        open_file(pg, 'grid.ts'); at(pg, 0); time.sleep(.5); pg.screenshot(path=SHOT.replace('.png', '-ts.png'))
    # the git screen: the real merge conflict in m.txt
    fr = lambda: next((f for f in pg.frames if '/git' in f.url), None)
    F = lambda js: fr().evaluate(js)
    key(pg, 'Alt+g'); waits(pg, lambda s: fr() and F("document.querySelectorAll('#files .f').length > 1"), 'git screen', 12)
    grp = F("[...document.querySelectorAll('#files > div')].map(e => e.classList.contains('fg') ? '#' + e.textContent : e.firstChild.textContent)")
    check('git screen: the conflict group first', grp[:3] == ['#конфликты · 1', 'm.txt', '#изменения'], grp)
    check('its dot in the deletion colour', waits(pg, lambda _: 'var(--red)' in (F("(e => e ? e.getAttribute('style') : '')(document.querySelector('#files .f.cf'))") or ''), 'dot', 5))   # the list may be drawn anew
    key(pg, 'Escape'); time.sleep(.5)
    open_file(pg, 'm.txt'); check('m.txt from the merge: counter 1', tag(pg) == 'конфликтов: 1', tag(pg))
    at(pg, 0); key(pg, 'Alt+KeyU'); save(pg); g('add', 'm.txt')
    key(pg, 'Alt+g'); waits(pg, lambda s: fr() and F("document.querySelectorAll('#files .fg').length === 0 && document.querySelectorAll('#files .f').length > 0"), 'group gone', 12)
    check('resolved, saved, added: no conflict group', F("document.querySelectorAll('#files .fg, #files .f.cf').length") == 0, F("document.getElementById('files').textContent"))
    check('clean console', not pg.errs, pg.errs)
done('f10')
