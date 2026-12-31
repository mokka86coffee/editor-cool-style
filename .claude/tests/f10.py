# F10/F11: merge conflicts (js/tools/conflict.js; the operation: `gitOp` in git.go, the field `gitop` of `branch`; the conflict group of the
# git screen: gitlog.go `markConflicts`, web/git.html). Marker lines hidden under a hairline caption (raw text under the caret); captions
# name the sides by the operation; real conflicts made by git: merge, cherry-pick, rebase, stash pop. A choice only by a plain mouse click on
# a side's strip, its caption or the middle line («оставить оба»), each undone by one Cmd+Z and chosen again; a click in the side's text, a
# drag, a double click, Cmd+click and Shift+click choose nothing. One-line, twenty-line and empty sides, two blocks in a row, blocks at the
# very start and end, diff3, broken markers, CRLF. Hover lights a side and strikes the other. No keys: Alt+U/N/B/J change nothing and are not
# taken. Marks on the tab, the minimap and the commit window go with the last conflict. Captions apart from each other and the code at the
# largest size in «лёд» with Azeret Mono. 50 blocks in 5000 lines: 10 typed characters, at most 10 scans. Reduced motion: no ghost, no flash.
# A clean console. D479: a line `=======` inside a side: with a base part it is text of the top side, without one the block is odd and nothing is chosen.
#   python3 .claude/tests/f10.py        (F11_SHOTS=<folder>: f11-a.png, the stash case in package.json; f11-b.png, a merge in a .ts file)
import json, subprocess
from beacon_test import *

def blk(o, t, nu='HEAD', nt='feature', base=None, nl='\n'):
    s = f'<<<<<<< {nu}{nl}' + ''.join(x + nl for x in o)
    if base is not None: s += f'||||||| base{nl}' + ''.join(x + nl for x in base)
    return s + f'======={nl}' + ''.join(x + nl for x in t) + f'>>>>>>> {nt}{nl}'
TWO = 'head\n' + blk(['a1 text here', 'a2'], ['b1 text here']) + 'mid\n' + blk(['c1'], ['d1', 'd2'], 'Updated upstream', 'Stashed changes') + 'tail\n'
PKG = '{\n' + blk(['  "version": "10.5.3-37d091220261303",'], ['  "version": "10.5.3-37d091220261421",'], 'Updated upstream', 'Stashed changes') + '  "name": "turbo-frontend",\n  "description": "",\n  "main": "index.jsx",\n  "private": true\n}\n'
TS = 'import { x } from "./x";\n\n' + blk([f'export const up{i} = x + {i};   // ours {i}' for i in range(10)], [f'export const down{i} = x * {i};  // theirs {i}' for i in range(10)], 'HEAD', 'feature/grid') + 'export default x;\n'
T20 = 'x\n' + blk([f'o{i}' for i in range(20)], [f't{i}' for i in range(20)]) + 'y\n'
FIFTY = ''.join((blk([f'o{i}'], [f't{i}']) if i % 100 == 50 else f'line {i}\n') for i in range(5000))
files = {'two.txt': TWO, 'd3.txt': 'x\n' + blk(['o'], ['t'], base=['b']) + 'y\n', 'crlf.txt': 'p\r\n' + blk(['o'], ['t'], nl='\r\n') + 'q\r\n',
         'edges.txt': blk(['s1'], ['s2']) + 'middle\n' + blk(['e1'], ['e2']).rstrip('\n'), 'empty.txt': 'x\n' + blk([], ['t1']) + 'y\n',
         'row.txt': blk(['a'], ['b']) + blk(['c'], ['d']), 't20.txt': T20, 'broken.txt': 'x\n<<<<<<< a\no\n=======\nt\ny\n<<<<<<< b\n<<<<<<< c\no\n>>>>>>> d\n',
         'odd.txt': 'x\n' + blk(['Title', '=======', 'text'], ['t']) + 'y\n', 'odd3.txt': 'x\n' + blk(['Title', '=======', 'text'], ['t'], base=['b']) + 'y\n',
         'plain.ts': 'const a = 1;\n', 'fifty.txt': FIFTY, 'package.json': PKG, 'grid.ts': TS, 'rm.txt': 'x\n' + blk(['o'], ['t']) + 'y\n',
         'm.txt': 'one\ntwo\n', 'c.txt': 'one\ntwo\n', 'r.txt': 'one\ntwo\n', 's.txt': 'one\ntwo\n'}
d = project(files, git=True)
def g(*a): return subprocess.run(['git', '-c', 'user.name=t', '-c', 'user.email=t@t', '-c', 'core.editor=true', *a], cwd=d, capture_output=True)
def put(f, s): open(os.path.join(d, f), 'w').write(s)
MAIN = g('branch', '--show-current').stdout.decode().strip()
for br, f, s in (('other', 'm.txt', 'one\nOTHER\n'), ('pick', 'c.txt', 'one\nPICK\n'), ('reb', 'r.txt', 'one\nREB\n')):
    g('checkout', '-qb', br); put(f, s); g('commit', '-qam', br); g('checkout', '-q', MAIN)
put('m.txt', 'one\nMAIN\n'); put('c.txt', 'one\nMAINC\n'); put('r.txt', 'one\nMAINR\n'); g('commit', '-qam', 'main')
SHOTS = os.environ.get('F11_SHOTS')
def tag(pg): return ev(pg, "$('tagS').textContent")
def at(pg, n): ev(pg, f"(ta.focus(), ta.setSelectionRange({n}, {n}), draw())"); time.sleep(.1)
def undo(pg): pg.focus('#ta'); key(pg, 'Meta+z', .3)
def caps(pg): return ev(pg, "[...document.querySelectorAll('#cfLayer .cf-cap .who')].map(w => w.textContent)")

binary = build()
with browser() as br:
    srv = start(binary, d, cwd=REPO); pg = page(br, srv.url, init="localStorage.setItem('beacon-gitview','file')"); ready(pg)
    def C(sel, i=0):                                                               # the middle of the i-th element of the layer
        waits(pg, lambda _: ev(pg, f"document.querySelectorAll('#cfLayer {sel}').length > {i}"), sel, 5)
        return ev(pg, f"(r => [r.left + Math.min(r.width / 2, 60), r.top + r.height / 2])(document.querySelectorAll('#cfLayer {sel}')[{i}].getBoundingClientRect())")
    def L(n, dx=3):                                                                # a point dx characters into the text of line n
        return ev(pg, f"(() => {{ const r = hl.children[{n} - Math.max(0, Math.floor(edBody.scrollTop / LH) - 4)].getBoundingClientRect(); return [r.left + {dx} * CHW + 2, r.top + r.height / 2]; }})()")
    def click(p, mods=''):
        for m in mods.split(): pg.keyboard.down(m)
        pg.mouse.click(*p)
        for m in reversed(mods.split()): pg.keyboard.up(m)
        time.sleep(.35)
    def chose(name, f, sel, i, want, again=None):                                 # a click chooses; one undo restores; choose again
        click(C(sel, i)); check(name, text(pg) == want, repr(text(pg)[:80]))
        undo(pg); check(name + ': one Cmd+Z restores the whole conflict', text(pg) == files[f], repr(text(pg)[:80]))
        if again: click(C(again[0], again[1])); check(name + ': chosen again', text(pg) == again[2], repr(text(pg)[:80])); undo(pg)
    # D479: the scan: [first line, base, middle, last line, odd] of each block
    SC = lambda t: ev(pg, f"cfScan({json.dumps(t)}).map(b => [b.a, b.base, b.mid, b.z, !!b.odd])")
    for name, t, want in (('a plain block', blk(['o'], ['t']), [[0, -1, 2, 4, False]]), ('diff3', blk(['o'], ['t'], base=['b']), [[0, 2, 4, 6, False]]),
                          ('======= in ours', blk(['T', '=======', 'o'], ['t']), [[0, -1, 2, 6, True]]), ('======= in theirs', blk(['o'], ['T', '=======', 't']), [[0, -1, 2, 6, True]]),
                          ('diff3, ======= in ours', blk(['T', '=======', 'o'], ['t'], base=['b']), [[0, 4, 6, 8, False]]), ('diff3, ======= twice in ours', blk(['T', '=======', 'o', '======='], ['t'], base=['b']), [[0, 5, 7, 9, False]]),
                          ('diff3, ======= in theirs', blk(['o'], ['T', '======='], base=['b']), [[0, 2, 4, 7, True]]), ('||||||| as text of theirs', blk(['o'], ['||||||| x', 't']), [[0, -1, 2, 5, False]]),
                          ('CRLF, ======= in ours', blk(['T', '=======', 'o'], ['t'], nl='\r\n'), [[0, -1, 2, 6, True]]), ('an odd block and a plain one', blk(['T', '======='], ['t']) + blk(['o'], ['t']), [[0, -1, 2, 5, True], [6, -1, 8, 10, False]])):
        r = SC(t); check('D479: ' + name, r == want, r)
    open_file(pg, 'odd.txt'); time.sleep(.3); at(pg, 0); ev(pg, "(() => { window.__fl = []; const f = flash; flash = (...a) => { __fl.push(a[0]); return f(...a); }; })()")
    for sel in ('.cf-cap.u .who', '.cf-cap.n .who', '.cf-mid .both', '.cf-strip.u'):
        ev(pg, '__fl.length = 0'); click(C(sel)); r = ev(pg, '__fl.slice()'); check(f'D479: an odd block, {sel}: the text whole, the caption says why', text(pg) == files['odd.txt'] and any('лишняя строка =======' in x for x in r), (text(pg)[:80], r))
    check('D479: an odd block is counted as a conflict', ev(pg, 'cfBlocks().length') == 1)
    open_file(pg, 'odd3.txt'); time.sleep(.3); at(pg, 0); chose('D479: diff3 with ======= in ours, ours', 'odd3.txt', '.cf-cap.u .who', 0, 'x\nTitle\n=======\ntext\ny\n', ('.cf-cap.n .who', 0, 'x\nt\ny\n'))
    open_file(pg, 'two.txt'); time.sleep(.3)
    check('two blocks: counter 2', tag(pg) == 'конфликтов: 2', tag(pg))
    nest = ev(pg, "(() => { const p = paintTabs, v = ta.value; let d = 0, m = 0; paintTabs = () => { d++; m = Math.max(m, d); try { p(); } finally { d--; } }; try { ta.value = 'plain\\n'; paintTabs(); draw(); return [m, !!document.querySelector('.tab.on.cf')]; } finally { paintTabs = p; ta.value = v; draw(); } })()")
    check('a new conflict count repaints the tabs once, not nested', nest == [1, False] and ev(pg, "!!document.querySelector('.tab.on.cf')"), nest)
    cls = ev(pg, "[...document.querySelectorAll('#hl .l')].slice(0, 8).map(l => ['cf-m', 'cf-u', 'cf-t', 'cf-raw'].filter(c => l.classList.contains(c)).join(''))")
    check('marker lines hidden, sides tinted', cls == ['', 'cf-m', 'cf-u', 'cf-u', 'cf-m', 'cf-t', 'cf-m', ''], cls)
    at(pg, 0); c = caps(pg)
    check('captions: unknown operation and stash, names paler', c == ['ours · верхняя сторонаHEAD', 'theirs · нижняя сторонаfeature', 'ours · текущий кодUpdated upstream', 'theirs · ваши отложенные измененияStashed changes']
          and ev(pg, "[...document.querySelectorAll('#cfLayer .who em')].length") == 4 and ev(pg, "document.querySelectorAll('#hl .cf-lab').length") == 0, c)
    at(pg, TWO.index('=======')); check('caret on a marker line: its raw text, no hit element there', ev(pg, "document.querySelectorAll('#cfLayer .cf-mid').length") == 1 and 'cf-raw' in ev(pg, "hl.children[4].className"), ev(pg, "hl.children[4].className"))
    at(pg, 0)
    pg.mouse.move(*C('.cf-strip.u')); time.sleep(.4)
    hov = ev(pg, "[hl.children[2].classList.contains('cfh-u'), getComputedStyle(hl.children[5]).textDecorationLine, +getComputedStyle(hl.children[5]).opacity]")
    check('hover on the top strip: theirs dimmed and struck', hov[0] and 'line-through' in hov[1] and hov[2] < .5, hov)
    pg.mouse.move(*C('.cf-mid .both')); time.sleep(.3); waits(pg, lambda _: float(ev(pg, "getComputedStyle(document.querySelector('#cfLayer .cf-mid .both')).opacity")) > .5, 'оставить оба shown', 3)
    check('hover on the middle line: «оставить оба»', ev(pg, "getComputedStyle(document.querySelector('#cfLayer .cf-mid span')).opacity") > '0.5' and ev(pg, "hl.children[2].classList.contains('cfh-b')"), ev(pg, f"[getComputedStyle(document.querySelector('#cfLayer .cf-mid span')).opacity, hl.children[2].className, (e => e.className || e.id)(document.elementFromPoint({C('.cf-mid .both')[0]}, {C('.cf-mid .both')[1]}))]"))
    cur_ = lambda p: ev(pg, f"(e => [e === ta, getComputedStyle(e).cursor])(document.elementFromPoint({p[0]}, {p[1]}))")
    btn, code = ev(pg, "getComputedStyle($('termBtn')).cursor"), ev(pg, "getComputedStyle(ta).cursor")
    hits = [cur_(C(s)) for s in ('.cf-cap.n .who', '.cf-mid .both')]
    check('cursor: a button\'s over strip, caption and middle line, the code\'s over the side text', btn != code and all(h == [False, btn] for h in hits) and cur_(L(2)) == [True, code], [hits, cur_(L(2)), btn[:40], code[:40]])
    pg.mouse.move(*C('.cf-strip.u')); time.sleep(.3); sh = cur_(C('.cf-strip.u')); pg.mouse.move(*L(4, 30)); time.sleep(.3); mh = [cur_(L(4, 30)), ev(pg, "!!document.querySelector('#cfLayer .cf-mid.on')")]
    SM = ev(pg, "(r => [r.left + 4, r.top + r.height / 2])(document.querySelector('#cfLayer .cf-strip.m').getBoundingClientRect())"); pg.mouse.move(*SM); time.sleep(.3); ms = [ev(pg, "!!document.querySelector('#cfLayer .cf-mid.on') && hl.children[2].classList.contains('cfh-b')"), cur_(SM)]
    check('strips pass the pointer to the text box (a button\'s cursor on a side\'s); the middle row lights both only from its strip and caption', sh == [True, btn] and mh == [[True, code], False] and ms[0] and ms[1] == [True, code], [sh, mh, ms])
    pg.mouse.move(5, 5); time.sleep(.2)
    rest = 'mid\n' + blk(['c1'], ['d1', 'd2'], 'Updated upstream', 'Stashed changes') + 'tail\n'
    chose('top strip keeps ours', 'two.txt', '.cf-strip.u', 0, 'head\na1 text here\na2\n' + rest, ('.cf-strip.n', 0, 'head\nb1 text here\n' + rest))
    chose('bottom caption keeps theirs', 'two.txt', '.cf-cap.n .who', 0, 'head\nb1 text here\n' + rest, ('.cf-cap.u .who', 0, 'head\na1 text here\na2\n' + rest))
    chose('middle line keeps both', 'two.txt', '.cf-mid .both', 0, 'head\na1 text here\na2\nb1 text here\n' + rest)
    click(C('.cf-strip.n')); g_ = ev(pg, "[document.querySelectorAll('.cf-ghost').length, document.querySelectorAll('#hl .cf-kept').length]")
    check('a choice: the kept line flashes, no ghost of the losing side over the code', g_ == [0, 1] and text(pg) == 'head\nb1 text here\n' + rest, [g_, repr(text(pg)[:40])]); undo(pg)
    for name, p, mods in (('a click in the side text', L(2), ''), ('Cmd+click on the strip', C('.cf-strip.u'), 'Meta'), ('Shift+click on a caption', C('.cf-cap.n .who'), 'Shift'),
                          ('Alt+click on the middle line', C('.cf-mid .both'), 'Alt')):
        click(p, mods); check(name + ': chooses nothing', text(pg) == TWO, repr(text(pg)[:40]))
    click(L(2)); check('a click in the side text puts the caret there', ev(pg, "caret()[0]") == 2, ev(pg, "caret()"))
    click(ev(pg, "(r => [r.right - 80, r.top + r.height / 2])(document.querySelector('#cfLayer .cf-mid').getBoundingClientRect())"))
    check('a click on the middle row away from «оставить оба» chooses nothing, the caret goes there', text(pg) == TWO and ev(pg, "caret()[0]") == 4, [repr(text(pg)[:40]), ev(pg, "caret()")])
    at(pg, TWO.index('a2')); click(C('.cf-strip.n'), 'Shift')
    check('Shift+click on a strip extends the selection, the text stays', text(pg) == TWO and ev(pg, "[ta.selectionStart, ta.selectionEnd]") == [TWO.index('a2'), TWO.index('b1 text')], ev(pg, "[ta.selectionStart, ta.selectionEnd]"))
    pg.mouse.dblclick(*L(2)); time.sleep(.3); check('a double click on a word chooses nothing', text(pg) == TWO and ev(pg, "ta.selectionEnd - ta.selectionStart") > 0, ev(pg, "[ta.selectionStart, ta.selectionEnd]"))
    pg.mouse.move(*L(2, 1)); pg.mouse.down(); pg.mouse.move(*L(5, 4), steps=6); pg.mouse.up(); time.sleep(.3)
    check('a drag across the block selects and chooses nothing', text(pg) == TWO and ev(pg, "ta.selectionEnd - ta.selectionStart") > 10, ev(pg, "[ta.selectionStart, ta.selectionEnd]"))
    at(pg, 0); pg.mouse.move(*C('.cf-strip.u')); pg.mouse.down(); pg.mouse.move(*L(5, 4), steps=6); pg.mouse.up(); time.sleep(.3)
    check('a drag from a strip selects and chooses nothing', text(pg) == TWO and ev(pg, "ta.selectionEnd - ta.selectionStart") > 10, ev(pg, "[ta.selectionStart, ta.selectionEnd]"))
    at(pg, 0); ev(pg, "(window.__pd = [], document.addEventListener('keydown', e => { if (/^Key[UNBJ]$/.test(e.code) && e.altKey) window.__pd.push(e.defaultPrevented); }), 0)")
    pg.focus('#ta'); v0 = text(pg)
    for k in ('Alt+KeyU', 'Alt+KeyN', 'Alt+KeyB', 'Alt+KeyJ'): key(pg, k)
    check('no conflict keys: Alt+U/N/B/J leave the blocks and are not taken', ev(pg, "window.__pd") == [False] * 4 and tag(pg) == 'конфликтов: 2' and ev(pg, "document.querySelectorAll('#hl .cf-u').length") > 0, [ev(pg, "window.__pd"), repr(text(pg)[:30])])
    if text(pg) != v0: undo(pg)
    open_file(pg, 't20.txt'); chose('twenty lines a side, both', 't20.txt', '.cf-mid .both', 0, 'x\n' + ''.join(f'o{i}\n' for i in range(20)) + ''.join(f't{i}\n' for i in range(20)) + 'y\n')
    open_file(pg, 'empty.txt'); chose('empty side: its caption keeps nothing', 'empty.txt', '.cf-cap.u .who', 0, 'x\ny\n')
    open_file(pg, 'edges.txt'); click(C('.cf-strip.u', 0)); click(C('.cf-cap.n .who', 0))
    check('blocks at the very start and end (no final newline)', text(pg) == 's1\nmiddle\ne2', repr(text(pg)))
    open_file(pg, 'row.txt'); chose('two blocks in a row: the second one', 'row.txt', '.cf-strip.u', 1, blk(['a'], ['b']) + 'c\n')
    open_file(pg, 'd3.txt'); check('diff3: the base captioned, pale, not choosable', 'как было до расхождения' in ''.join(caps(pg)) and ev(pg, "document.querySelectorAll('#cfLayer .cf-cap.b .who[data-k]').length") == 0 and ev(pg, "!!document.querySelector('#hl .l.cf-b')"), caps(pg))
    click(C('.cf-strip.n')); check('diff3: a choice drops the base', text(pg) == 'x\nt\ny\n', repr(text(pg)))
    open_file(pg, 'crlf.txt'); click(C('.cf-strip.n')); save(pg); disk = open(os.path.join(d, 'crlf.txt'), 'rb').read()
    check('CRLF kept on disk', text(pg) == 'p\nt\nq\n' and disk == b'p\r\nt\r\nq\r\n', [text(pg), disk])
    open_file(pg, 'broken.txt'); time.sleep(.2)
    check('broken and nested markers: plain text', ev(pg, "document.querySelectorAll('#hl [class*=cf-], #cfLayer > *').length") == 0 and 'конфликт' not in tag(pg), tag(pg))
    pg.emulate_media(reduced_motion='reduce'); open_file(pg, 'rm.txt'); click(C('.cf-strip.u'))
    check('reduced motion: applied at once, no ghost or flash', text(pg) == 'x\no\ny\n' and ev(pg, "document.querySelectorAll('.cf-ghost, #hl .cf-kept').length") == 0, '')
    pg.emulate_media(reduced_motion='no-preference')
    # a real merge: captions, the commit window, the git screen; the .ts screenshot
    g('merge', 'other'); ev(pg, "readBranch()"); time.sleep(.6)
    open_file(pg, 'm.txt'); at(pg, 0); waits(pg, lambda _: 'ваша' in ''.join(caps(pg)), 'merge captions', 6)
    check('merge: «ваша ветка» / «пришло из other»', caps(pg) == ['ours · ваша веткаHEAD', 'theirs · пришло из otherother'], caps(pg))
    ev(pg, "(paintBranch(null), paintBranch({ branch: 'x' }), 0)"); at(pg, 0); time.sleep(.2)
    check('merge: captions kept when the branch answer is missing or has no operation', caps(pg) == ['ours · ваша веткаHEAD', 'theirs · пришло из otherother'], caps(pg)); ev(pg, "readBranch()"); time.sleep(.5)
    check('tab and minimap marked', ev(pg, "!!document.querySelector('.tab.on.cf') && !!cfLineSet()"), '')
    ev(pg, "cmOpen()"); waits(pg, lambda _: ev(pg, "document.querySelectorAll('#cmFiles label').length > 0"), 'commit window', 8)
    check('commit window: m.txt marked', ev(pg, "[...document.querySelectorAll('#cmFiles label')].filter(l => l.querySelector('i.cf')).map(l => l.querySelector('span').textContent.replace(' *', ''))") == ['m.txt'], ev(pg, "$('cmFiles').textContent"))
    key(pg, 'Escape', .4)
    if SHOTS:
        open_file(pg, 'grid.ts'); at(pg, 0); time.sleep(.4); pg.mouse.move(*C('.cf-mid .both')); time.sleep(.5); pg.screenshot(path=os.path.join(SHOTS, 'f11-b.png')); pg.mouse.move(5, 5)
    fr = lambda: next((f for f in pg.frames if '/git' in f.url), None)
    F = lambda js: fr().evaluate(js)
    key(pg, 'Alt+g'); waits(pg, lambda s: fr() and F("document.querySelectorAll('#files .f').length > 1"), 'git screen', 12)
    grp = F("[...document.querySelectorAll('#files > div')].map(e => e.classList.contains('fg') ? '#' + e.textContent : e.firstChild.textContent)")
    check('git screen: the conflict group first', grp[:2] == ['#конфликты · 1', 'm.txt'], grp)
    key(pg, 'Escape'); time.sleep(.5)
    open_file(pg, 'm.txt'); click(C('.cf-strip.u')); save(pg); g('add', 'm.txt')
    check('the last one resolved: tab and minimap marks gone, the note', ev(pg, "!document.querySelector('.tab.on.cf') && !cfLineSet() && !document.querySelector('#cfLayer > *')") and text(pg) == 'one\nMAIN\n', tag(pg))
    ev(pg, "cmOpen()"); waits(pg, lambda _: ev(pg, "document.querySelectorAll('#cmFiles label').length > 0"), 'commit window', 8)
    check('commit window: no mark after', ev(pg, "document.querySelectorAll('#cmFiles i.cf').length") == 0, ev(pg, "$('cmFiles').textContent"))
    key(pg, 'Escape', .4); g('commit', '-qm', 'merged')
    # cherry-pick and rebase: «ветка, на которую переносите» / «ваш коммит»
    for name, f, prep, after in (('cherry-pick', 'c.txt', lambda: g('cherry-pick', 'pick'), lambda: g('cherry-pick', '--abort')),
                                 ('rebase', 'r.txt', lambda: (g('checkout', '-q', 'reb'), g('rebase', MAIN)), lambda: (g('rebase', '--abort'), g('checkout', '-q', MAIN)))):
        prep(); ev(pg, "readBranch()"); time.sleep(.6); open_file(pg, f); at(pg, 0)
        waits(pg, lambda _: 'переносите' in ''.join(caps(pg)), name + ' captions', 6)
        c = caps(pg); check(f'{name}: «ветка, на которую переносите» / «ваш коммит»', len(c) == 2 and c[0].startswith('ours · ветка, на которую переносите') and c[1].startswith('theirs · ваш коммит'), c)
        after(); ev(pg, "readBranch()"); time.sleep(.4)
    # stash pop
    put('s.txt', 'one\nSTASHED\n'); g('stash'); put('s.txt', 'one\nNOW\n'); g('commit', '-qam', 'now'); g('stash', 'pop'); ev(pg, "readBranch()")
    open_file(pg, 's.txt'); at(pg, 0); c = caps(pg)
    check('stash pop: «текущий код» / «ваши отложенные изменения»', c == ['ours · текущий кодUpdated upstream', 'theirs · ваши отложенные измененияStashed changes'], c)
    click(C('.cf-mid .both')); check('stash: both kept', text(pg) == 'one\nNOW\nSTASHED\n', repr(text(pg)))
    # the owner's package.json at the largest size in «лёд» with Azeret Mono: captions apart from each other and from the code
    open_file(pg, 'package.json'); at(pg, len(PKG)); ev(pg, "setTheme(1)"); ev(pg, "setSize(SIZES.length - 1)")
    ev(pg, "setFont(FONTS.findIndex(f => f[0] === 'Azeret Mono'))"); ev(pg, "document.fonts.ready.then(() => 0)"); time.sleep(.8); C('.cf-cap.n .who')
    geo = ev(pg, """(() => { const r = e => { const b = e.getBoundingClientRect(); return [b.left, b.top, b.right, b.bottom]; };
      const a = Math.max(0, Math.floor(edBody.scrollTop / LH) - 4), w = [...document.querySelectorAll('#cfLayer .cf-cap .who')];
      return [w.map(r), [1, 5].map(i => r(hl.children[i - a])), [2, 4].map(i => r(hl.children[i - a]))]; })()""")
    meet = lambda a, b: a[0] < b[2] and b[0] < a[2] and a[1] < b[3] and b[1] < a[3]
    w, mk, code = geo
    check('лёд, Azeret Mono, largest size: captions inside their marker lines, apart from the code', len(w) == 2 and not meet(w[0], w[1]) and all(mk[i][1] - .5 <= w[i][1] and w[i][3] <= mk[i][3] + .5 for i in range(2)) and not any(meet(x, y) for x in w for y in code), geo)
    u, t = ev(pg, "[2, 4].map(i => getComputedStyle(hl.children[i - Math.max(0, Math.floor(edBody.scrollTop / LH) - 4)]).backgroundImage)")
    check('лёд: the sides tinted differently', u != t and 'gradient' in u, [u, t])
    for sel, kept in (('.cf-strip.u', '  "version": "10.5.3-37d091220261303",\n'), ('.cf-cap.n .who', '  "version": "10.5.3-37d091220261421",\n')):
        chose('лёд, large: ' + sel, 'package.json', sel, 0, '{\n' + kept + PKG.split('>>>>>>> Stashed changes\n')[1])
    if SHOTS:
        at(pg, len(PKG)); time.sleep(.3); pg.mouse.move(*C('.cf-strip.u')); time.sleep(.5); pg.screenshot(path=os.path.join(SHOTS, 'f11-a.png')); pg.mouse.move(5, 5)
    # 50 blocks in 5000 lines: typing stays one scan per character, the layer holds only the visible blocks
    open_file(pg, 'fifty.txt'); at(pg, FIFTY.index('line 3\n') + 4)
    ev(pg, "(window.__scan = cfScan, window.__n = 0, cfScan = v => (window.__n++, window.__scan(v)), 0)")
    pg.focus('#ta'); pg.keyboard.type('abcdefghij'); time.sleep(.5)
    n = ev(pg, "window.__n"); ev(pg, "(cfScan = window.__scan, 0)")
    check('50 blocks, 5000 lines, 10 characters typed: at most 10 scans', 0 < n <= 10 and tag(pg) == 'конфликтов: 50', [n, tag(pg)])
    check('hit elements only for the visible blocks', ev(pg, "document.querySelectorAll('#cfLayer > *').length") <= 20, ev(pg, "document.querySelectorAll('#cfLayer > *').length"))
    # the strip listeners only while the file has a block: 200 moves over the code call cfStripAt only then
    open_file(pg, 'plain.ts'); ev(pg, "(window.__st = cfStripAt, window.__c = 0, cfStripAt = e => (window.__c++, window.__st(e)), 0)")
    def moves():
        ev(pg, "(window.__c = 0)"); b = ev(pg, "(r => [r.left, r.top])(ta.getBoundingClientRect())")
        for i in range(200): pg.mouse.move(b[0] + 30 + i % 40 * 3, b[1] + 20 + i % 7)
        time.sleep(.2); return ev(pg, "window.__c")
    n0 = moves(); ev(pg, "(ta.value = 'const a = 1;\\n<<<<<<< HEAD\\no\\n=======\\nt\\n>>>>>>> x\\n', draw())"); n1 = moves()
    ev(pg, "(ta.value = 'const a = 1;\\n', draw())"); n2 = moves(); ev(pg, "(cfStripAt = window.__st, 0)")
    check('strip listeners only while a block is open: 0 calls without, some with, 0 after the last is resolved', n0 == 0 and n1 > 0 and n2 == 0, [n0, n1, n2])
    check('clean console', not pg.errs, pg.errs)
done('f10')
