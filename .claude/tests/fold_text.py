# З13, Ш2: the text under folded blocks (js/editor/fold.js). A block is folded by a call of foldToggle(line from 0): there is no button yet.
#   edits — each edit is made twice, in the file with folds and in the same file without them: the text, the caret, undo and redo must be equal, and the
#           blocks still folded are the expected ones; after each step the box holds exactly the document without the hidden lines (INV);
#   rest  — save to the disk byte by byte, copy, cut and paste through a block, jumps into hidden text, tabs, a change on the disk, a dead key, a drag;
#   run   — one hundred edits in a row at places picked by a fixed seed, against a plain file.
#   python3 .claude/tests/fold_text.py
import os, random, sys; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from beacon_test import *

A = '''const top = 1;
function one(a) {
  const x = [
    1,
    2,
  ];
  if (a) {
    return x;
  } else {
    log({
      a,
    });
  }
}
const mid = 2;
const same = {
  same,
};
const list = items.map((i) => {
  return i;
}, [mid]);
const empty = {
};
const re = '{';
const end = 3;
'''
B = 'const b = {\n  z: 1,\n};\n'
INV = """() => { const v = ta.value, L = v.split('\\n'), nat = Object.getOwnPropertyDescriptor(HTMLTextAreaElement.prototype, 'value').get.call(ta), hid = new Set(), bad = []; let last = -1;
  for (const b of FOLD.list) { if (b.a <= last) bad.push(['order', b]); last = b.a + b.n; for (let i = 1; i <= b.n; i++) hid.add(b.a + i);
    const s = L.slice(0, b.a + 1).join('\\n').length + 1; if (b.s !== s || b.len !== L.slice(b.a + 1, b.a + 1 + b.n).join('\\n').length + 1) bad.push(['place', b, s]); }
  if (FOLD.list !== cur.folds && FOLD.list.length + cur.folds.length) bad.push('not the list of the file');
  if (L.filter((_, i) => !hid.has(i)).join('\\n') !== nat) bad.push(['the box', nat]); return bad; }"""
SET = """([t, folds, a, b]) => { ta.focus(); ta.value = ''; ta.value = t; cur.last = t; cur.hist = []; cur.redo = []; selWas = null; rescan(); for (const i of folds) if (!foldToggle(i)) throw new Error('no block at ' + i); ta.setSelectionRange(a, b); draw(); }"""
NOW = "() => [ta.value, [ta.selectionStart, ta.selectionEnd]]"

d = project({'a.ts': A, 'b.ts': B}); srv = start(build(), d, cwd=REPO); disk = lambda n: open(os.path.join(d, n), newline='').read()
with browser() as br:
    pg = page(br, srv.url); pg.context.grant_permissions(['clipboard-read', 'clipboard-write']); ready(pg); open_file(pg, 'b.ts'); open_file(pg, 'a.ts'); time.sleep(.6); pg.focus('#ta')
    if not check('foldToggle is there', pg.evaluate("() => typeof foldToggle === 'function'")): done('fold_text')
    k = lambda x: pg.keyboard.press(x); folds = lambda: pg.evaluate("() => FOLD.list.map(b => b.a)"); NAME = {1: 'one', 15: 'same', 18: 'list'}
    names = lambda: pg.evaluate("() => FOLD.list.map(b => (/one|same|list/.exec(ta.value.split('\\n')[b.a]) || ['?'])[0])")
    def inv(name): r = pg.evaluate(INV); check(name + ': the box and the list', not r, r) if r else None
    def put(f, a, b=None): pg.evaluate(SET, [A, f, a, a if b is None else b])
    E = lambda line: len('\n'.join(A.split('\n')[:line + 1]))                               # the end of a line from 0
    S = lambda line: E(line - 1) + 1

    # ---- which line closes ----
    r = pg.evaluate("() => Array.from({ length: nLines }, (_, i) => foldEnd(i)).map((e, i) => [i, e]).filter(x => x[1] >= 0)")
    check('the ends of the blocks', r == [[1, 13], [2, 5], [6, 8], [8, 12], [9, 11], [15, 17], [18, 20]], r)
    put([], E(10)); pg.evaluate("() => foldToggle(1)"); check('the caret of the hidden text goes to the end of the header', pg.evaluate(NOW) == [A, [E(1)] * 2], pg.evaluate(NOW)[1]); inv('fold')
    check('a line in the hidden text does not fold', pg.evaluate("() => foldToggle(6)") is False and folds() == [1])
    put([2, 9, 15], 0); check('three blocks', folds() == [2, 9, 15]); pg.evaluate("() => foldToggle(1)"); check('the outer block takes the inner ones', folds() == [1, 15], folds()); inv('nested')
    n = pg.evaluate("() => { const real = draw; let n = 0; draw = () => { n++; real(); }; try { foldToggle(1); } finally { draw = real; } return n; }"); check('opened again: one draw', n == 1 and folds() == [15], [n, folds()]); inv('open')

    # ---- edits ----
    F = [1, 15, 18]                                                                         # rows 1 → 13, 15 → 17, 18 → 20
    left_ok = lambda got, want, loose: got == [want] * 3 or (loose and got[0] == want and set(got[1]) <= set(want))
    def both(name, a, b, act, gone=(), loose=False):                                         # gone: the blocks the edit opens; they stay open after undo. loose: undo may open more, its text stands in several places
        want = [NAME[i] for i in F if i not in gone]
        out = []
        for f in (F, []):
            put(f, a, b); act(); r = [pg.evaluate(NOW)]; left = names()
            if f: inv(name)
            k('Meta+z'); r.append(pg.evaluate(NOW))
            if f: inv(name + ', undo')
            after = names(); k('Meta+Shift+z'); r.append(pg.evaluate(NOW))
            if f: inv(name + ', redo'); got = [left, after, names()]
            out.append(r)
        bad = [w for w, x, y in zip(['edit', 'undo', 'redo'], *out) if x != y]
        check(name, not bad and out[0][1][0] == A and out[0][0][0] != A and left_ok(got, want, loose), [bad, got] + [x for w, x, y in zip(['edit', 'undo', 'redo'], *out) if x != y][:1])
    ty = lambda t: lambda: pg.keyboard.type(t); at = lambda s, o=0: A.index(s) + o; cl = lambda t: (lambda: (pg.evaluate("t => navigator.clipboard.writeText(t)", t), k('Meta+v')))
    both('typing above', at('top'), None, ty('x')); both('Enter above', E(0), None, lambda: k('Enter')); both('a line above deleted', 0, S(1), lambda: k('Backspace'))
    both('typing inside the header', at('one'), None, ty('x')); both('delete inside the header', at('ction one', 1), None, lambda: k('Backspace')); both('typing between the blocks', at('mid ='), None, ty('x'))
    both('typing below', at('end ='), None, ty('x')); both('in the row after, not at its start', at('}, [mid]', 1), None, ty('x')); both('Cmd+Backspace in the row after', at('}, [mid]', 3), None, lambda: k('Meta+Backspace'), F)
    both('a paste of the row like the row after', at('same = {'), None, cl('same = {\n};\nconst '), loose=True)
    both('typing at the end of the header', E(1), None, ty('x'), [1]); both('Enter at the end of the header', E(15), None, lambda: k('Enter'), [15]); both('Delete at the end of the header', E(15), None, lambda: k('Delete'), [15])
    both('Backspace at the start of the row after', S(17), None, lambda: k('Backspace'), [15]); both('typing at the start of the row after', S(17), None, ty('x'), [15]); both('a paste at the end of the header', E(18), None, cl(' // a\n  b'), [18])
    both('Alt+Backspace at the start of the row after', S(17), None, lambda: k('Alt+Backspace'), [15]); both('deleted through a block', at('mid ='), S(18) + 3, lambda: k('Backspace'), [15])
    both('deleted through two blocks', at('top'), at('same ='), lambda: k('Delete'), [1]); both('typed over a block', E(14), E(17), ty('x'), [15])
    both('pasted over a block', E(14), E(17), cl('one\ntwo'), [15]); both('Cmd+D on a line below', at('end ='), None, lambda: k('Meta+d')); both('Cmd+X on a line above', 3, None, lambda: k('Meta+x'))
    both('Alt+ArrowDown on a line above', 3, None, lambda: k('Alt+ArrowDown'), [1]); both('Cmd+/ above', 3, None, lambda: k('Meta+/')); both('all is deleted', 0, len(A), lambda: k('Backspace'), F)
    cd = pg.context.new_cdp_session(pg); word = lambda c: lambda: cd.send('Input.dispatchKeyEvent', {'type': 'rawKeyDown', 'key': 'F13', 'commands': [c]})   # the browser's own command, as Ctrl+Delete on Windows
    both('a word deleted forward at the end of the header', E(15) - 1, None, word('deleteWordForward'), F); both('a word deleted back in the row after', S(17) + 1, None, word('deleteWordBackward'), F)
    # by the event alone: how far these go is up to the browser (Safari joins the lines of the box over a seam), so all is opened before them, wherever the caret is; Alt+Backspace is the page's own (typing.js) and goes by insert()
    for name, a in [('at the end of the header', E(15)), ('at the start of the row after', S(17)), ('far from the seams', at('mid ='))]:
        bad = []
        for t in ['deleteWordBackward', 'deleteWordForward', 'deleteSoftLineBackward', 'deleteSoftLineForward', 'deleteHardLineBackward', 'deleteHardLineForward', 'insertReplacementText', 'compositionstart']:
            put(F, a); pg.evaluate("t => ta.dispatchEvent(t === 'compositionstart' ? new CompositionEvent(t) : new InputEvent('beforeinput', { inputType: t, bubbles: true, cancelable: true }))", t); r = pg.evaluate(NOW)
            if folds() or r != [A, [a, a]] or pg.evaluate(INV): bad.append([t, folds(), r[1]])
        check('all is opened before a large deletion, a replacement, a composition, ' + name, not bad, bad)
    both('insert() by setRangeText', at('mid ='), None, lambda: pg.evaluate("() => { const e = document.execCommand; document.execCommand = () => false; try { insert('!'); } finally { document.execCommand = e; } }"), F)
    m = pg.evaluate("() => FOLD.moves"); put(F, at('mid =')); m = pg.evaluate("() => FOLD.moves"); pg.keyboard.type('abcde'); m = pg.evaluate("() => FOLD.moves") - m; check('one carry a key', m == 5, m)
    # an edit made in the text before it was folded
    put([], E(3)); pg.keyboard.type('77'); pg.evaluate("() => { foldToggle(15); foldToggle(1); }"); k('Meta+z'); r = pg.evaluate(NOW); check('undo of an edit in the text hidden since: the block opens', r[0] == A and folds() == [15], [folds(), r[1]]); inv('undo inside')

    # ---- the clipboard, by keys through the seam ----
    put(F, S(14)); k('Shift+ArrowUp'); k('Shift+ArrowUp'); r = pg.evaluate(NOW)[1]; check('Shift+ArrowUp goes over the block', r == [S(1), S(14)], r)
    clip = lambda: pg.evaluate("() => navigator.clipboard.readText()")                       # read once before the copy: in the headless browser the first copy after writeText is lost, the browser's own too
    clip(); k('Meta+c'); time.sleep(.5); check('copy through a block: the whole text, nothing opened', clip() == A[S(1):S(14)] and folds() == F, clip()[:60])
    k('Meta+x'); time.sleep(.5); r = pg.evaluate(NOW); check('cut through a block', clip() == A[S(1):S(14)] and r[0] == A[:S(1)] + A[S(14):] and folds() == [2, 5], [folds(), clip()[:60]]); inv('cut')
    k('Meta+v'); check('and pasted back', pg.evaluate(NOW)[0] == A and folds() == [15, 18], folds()); inv('paste')

    # ---- jumps ----
    for name, js in [('setSelectionRange', f"ta.setSelectionRange({E(3)}, {E(3)})"), ('selectionStart', f"ta.selectionStart = {E(3)}"), ('gotoLine', 'gotoLine(4)')]:
        put(F, 0); pg.evaluate('() => { ' + js + '; }'); r = pg.evaluate(NOW)[1]; check(name + ' into a hidden line opens its block only', folds() == [15, 18] and S(3) <= r[0] <= E(3), [folds(), r]); inv(name)
    put(F, 0); pg.evaluate(f"() => ta.setSelectionRange({E(0)}, {E(14)}, 'backward')"); check('a selection over a block opens nothing', folds() == F and pg.evaluate("() => ta.selectionDirection") == 'backward' and pg.evaluate(NOW)[1] == [E(0), E(14)])
    put(F, 0); k('Meta+f'); time.sleep(.3); pg.keyboard.type('return x'); time.sleep(.5); k('Enter'); time.sleep(.3); check('the search in the file finds it and opens the block', folds() == [15, 18], folds()); k('Escape'); time.sleep(.2); pg.focus('#ta')

    # ---- the disk, the tabs ----
    put(F, at('mid =')); pg.keyboard.type('x'); save(pg); T = A.replace('mid =', 'xmid ='); check('saved byte by byte', disk('a.ts') == T, disk('a.ts')[:80]); check('and still folded', folds() == F, folds())
    open_file(pg, 'b.ts'); check('another tab has its own list', folds() == [] and pg.evaluate(NOW)[0] == B); pg.evaluate("() => foldToggle(0)"); check('folded there', folds() == [0]); inv('b.ts')
    open_file(pg, 'a.ts'); r = pg.evaluate(NOW); check('back: the blocks, the text, the caret', folds() == F and r == [T, [at('mid =') + 1] * 2], [folds(), r[1]]); inv('a.ts')
    open(os.path.join(d, 'b.ts'), 'w').write('// new\n' + B); time.sleep(1.5); open_file(pg, 'b.ts'); waits(pg, "ta.value.startsWith('// new')", 'the reread'); check('a file changed on the disk out of sight: the block moved', folds() == [1] and pg.evaluate(NOW)[0] == '// new\n' + B, folds()); inv('disk')
    open(os.path.join(d, 'b.ts'), 'w').write('// new\n// 2\n' + B); check('the open file changed on the disk', waits(pg, "ta.value.startsWith('// new\\n// 2')", 'the reread') is not False and pg.evaluate(NOW)[0] == '// new\n// 2\n' + B, pg.evaluate(NOW)); inv('disk, open')
    open_file(pg, 'a.ts')

    # ---- a dead key at a seam, a drag ----
    for name, a in [('at the end of the header', E(1)), ('between the blocks', at('mid ='))]:
        put(F, a); cd.send('Input.imeSetComposition', {'text': '´', 'selectionStart': 1, 'selectionEnd': 1}); cd.send('Input.insertText', {'text': 'é'}); time.sleep(.2)
        check('a dead key ' + name, pg.evaluate(NOW)[0] == A[:a] + 'é' + A[a:] and folds() == [], [folds(), pg.evaluate(NOW)[0][:60]]); inv('a dead key')
    # the word end is taken by the mouse into the word mid; the rows are those of the box
    p = at('end ='); put(F, p, p + 3); time.sleep(.2); x, y, H, C = pg.evaluate("() => { const r = ta.getBoundingClientRect(), s = getComputedStyle(ta); return [r.left + parseFloat(s.paddingLeft), r.top + parseFloat(s.paddingTop), LH, CHW]; }")
    row = lambda l: y + (pg.evaluate("l => rowOf(l)", l) + .5) * H; y1, y2 = row(A[:p].count('\n')), row(14)
    pg.mouse.move(x + C * 7.5, y1); pg.mouse.down(); time.sleep(.4); pg.mouse.move(x + C * 8, y1 - 3, steps=3); pg.mouse.move(x + C * 8, y2, steps=8); time.sleep(.2); opened = folds(); pg.mouse.up(); time.sleep(.3)
    r = pg.evaluate(NOW)[0]; check('a drag opens all and loses nothing', opened == [] and r != A and sorted(r.replace(' ', '')) == sorted(A.replace(' ', '')) and 'const re = \'{\';\nconst' in r, [opened, r[-60:]]); inv('drag')

    # ---- a hundred edits in a row ----
    rnd = random.Random(13); put(F, 0); T = A; bad = None; kept = 0
    for i in range(100):
        L = T.split('\n'); fl = pg.evaluate("() => FOLD.list.map(b => [b.a, b.n])"); vis = [j for j in range(len(L)) if not any(a < j <= a + n for a, n in fl)]
        if len(fl) < 2:
            pg.evaluate("n => { const c = Array.from({ length: nLines }, (_, i) => i).filter(i => foldEnd(i) >= 0 && !FOLD.list.some(b => i >= b.a && i <= b.a + b.n)); if (c.length) foldToggle(c[n % c.length]); }", rnd.randrange(99)); fl = pg.evaluate("() => FOLD.list.map(b => [b.a, b.n])"); vis = [j for j in range(len(L)) if not any(a < j <= a + n for a, n in fl)]
        pos = lambda: (lambda j: len('\n'.join(L[:j])) + (1 if j else 0) + rnd.choice([0, len(L[j]), rnd.randint(0, len(L[j]))]))(rnd.choice(vis))
        a = pos(); b = pos() if rnd.random() < .2 else a; a, b = min(a, b), max(a, b); b = b if b - a < 160 else a; op = rnd.choice(['x', '\n', 'const \n', '{\n};\n', 'bk', 'del'])
        pg.evaluate("([a, b]) => ta.setSelectionRange(a, b)", [a, b])
        if op == 'bk': pg.evaluate("() => { foldTouch(); document.execCommand('delete'); }"); a2 = a - 1 if a == b and a else a; T = T[:a2] + T[b:]
        elif op == 'del': pg.evaluate("() => { foldTouch(); document.execCommand('forwardDelete'); }"); T = T[:a] + T[b + (a == b):]
        else: pg.evaluate("t => insert(t)", op); T = T[:a] + op + T[b:]
        kept += len(folds()); got = pg.evaluate(NOW)[0]; r = pg.evaluate(INV)
        if got != T or r: bad = [i, op, a, b, fl, r, got[max(0, a - 20):a + 20]]; break
    check('a hundred edits in a row', not bad and kept > 30, bad or kept)
    for _ in range(140): pg.evaluate("() => histStep(-1)")
    check('all of them undone', pg.evaluate(NOW)[0] == A); inv('undone'); check('nothing in the console', not pg.errs, pg.errs[:3])
done('fold_text')
