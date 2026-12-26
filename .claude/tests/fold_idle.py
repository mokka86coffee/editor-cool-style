# З13, Ш1: the frame of code folding (js/editor/fold.js) with nothing folded changes nothing.
#   rows  — rowOf, lineOf, nRows: with an empty list the same number; on a list put in by hand (no draw in between) every line and every row there and back;
#   pass  — the five wrapped members of the text box (value, selectionStart, selectionEnd, setSelectionRange, setRangeText) stand on `ta` itself, the wrapper of
#           value by conflict.js calls the one of fold.js and not the native one, and what they give is what the native ones give;
#   text  — typing, Enter, undo, redo, cut and paste, a change of tab, a reread from the disk, a conflict: the text and the caret are the expected ones.
#   python3 .claude/tests/fold_idle.py
import os, sys; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from beacon_test import *

A = ''.join(f'const a{i} = {i};\n' for i in range(40)); B = 'const b = 1;\n'
C = '// top\n<<<<<<< HEAD\nours\n=======\ntheirs\n>>>>>>> feature\nend\n'
FIVE = ['value', 'selectionStart', 'selectionEnd', 'setSelectionRange', 'setRangeText']
# every definition of a member on #ta is noted, and the first getter and setter of value count their calls
SPY = """(() => { const real = Object.defineProperty, s = window.__spy = { keys: [], get: 0, set: 0 };
  Object.defineProperty = function (o, k, d) { if (o instanceof HTMLTextAreaElement && o.id === 'ta') { if (k === 'value' && !s.keys.includes('value')) { const g = d.get, p = d.set;
      d = { ...d, get() { s.get++; return g.call(this); }, set(x) { s.set++; p.call(this, x); } }; } s.keys.push(k); }
    return real.call(this, o, k, d); }; })()"""
NATIVE = """() => { const P = HTMLTextAreaElement.prototype, g = k => Object.getOwnPropertyDescriptor(P, k).get.call(ta);
  return ['value', 'selectionStart', 'selectionEnd'].filter(k => ta[k] !== g(k)); }"""
# lists of [header, hidden lines] for a file of n lines; the rows are counted here by hand: a hidden line has the row of its header
ROWS = """([lists, n]) => { const bad = [], was = [FOLD.list, nLines]; nLines = n;
  try { for (const l of lists) { FOLD.list = l.map(([a, n]) => ({ a, n })); const hid = new Set(l.flatMap(([a, k]) => Array.from({ length: k }, (_, i) => a + 1 + i))); let r = -1; const back = [];
    for (let i = 0; i < n; i++) { if (!hid.has(i)) back[++r] = i; if (rowOf(i) !== r) bad.push([l, 'rowOf', i, rowOf(i), r]); }
    if (nRows() !== r + 1) bad.push([l, 'nRows', nRows(), r + 1]);
    back.forEach((i, r) => { if (lineOf(r) !== i) bad.push([l, 'lineOf', r, lineOf(r), i]); if (rowOf(lineOf(r)) !== r) bad.push([l, 'there and back', r]); }); } }
  finally { [FOLD.list, nLines] = was; } return bad.slice(0, 4); }"""

d = project({'a.ts': A, 'b.ts': B, 'c.ts': C}, git=True); srv = start(build(), d, cwd=REPO)
with browser() as br:
    pg = page(br, srv.url, SPY); pg.context.grant_permissions(['clipboard-read', 'clipboard-write']); ready(pg); open_file(pg, 'b.ts'); open_file(pg, 'a.ts'); time.sleep(.8); pg.focus('#ta')
    here = pg.evaluate("() => typeof FOLD === 'object' && typeof rowOf === 'function' && typeof lineOf === 'function' && typeof nRows === 'function'"); check('fold.js is there', here)

    # ---- rows ----
    if here:
        check('nothing folded: the list is empty', pg.evaluate("() => FOLD.list.length === 0 && FOLD.moves === 0"))
        bad = pg.evaluate("() => { const b = []; for (let i = 0; i < nLines; i++) if (rowOf(i) !== i || lineOf(i) !== i) b.push(i); return nRows() === nLines && nLines === 41 ? b : ['nRows', nRows(), nLines]; }")
        check('nothing folded: a row is its line', not bad, bad)
        bad = pg.evaluate(ROWS, [[[], [[0, 1]], [[0, 19]], [[3, 4]], [[18, 1]], [[2, 3], [6, 1]], [[2, 3], [5 + 1, 2], [9, 9]], [[0, 2], [3, 2], [6, 2], [9, 2], [12, 7]]], 20])
        check('a list put in by hand: every line and every row there and back', not bad, bad)

    # ---- pass ----
    own = pg.evaluate("k => k.filter(k => !Object.prototype.hasOwnProperty.call(ta, k))", FIVE); check('the five members stand on the text box itself', not own, own)
    r = pg.evaluate("() => { const s = __spy, n = [s.get, s.set]; void ta.value; ta.value = ta.value; return [s.keys.filter(k => k === 'value').length, s.get - n[0], s.set - n[1]]; }")
    check('value: conflict.js calls the wrapper of fold.js', r == [2, 2, 1], r)
    r = pg.evaluate("""() => { const t = document.createElement('textarea'), was = ta.value, bad = []; document.body.appendChild(t);
      const same = n => { const f = e => [e.value, e.selectionStart, e.selectionEnd, e.selectionDirection].join('|'); if (f(t) !== f(ta)) bad.push([n, f(t), f(ta)]); };
      const throws = f => { try { f(); return ''; } catch (e) { return e.name; } };
      for (const [n, f] of [['value', e => { e.value = 'one\\r\\ntwo three'; }], ['two numbers', e => e.setSelectionRange(1, 3)], ['backward', e => e.setSelectionRange(2, 5, 'backward')], ['past the end', e => e.setSelectionRange(4, 999)],
        ['selectionStart', e => { e.selectionStart = 2; }], ['selectionEnd', e => { e.selectionEnd = 6; }], ['setRangeText of one', e => e.setRangeText('X')], ['of three', e => e.setRangeText('YY', 0, 2)],
        ['of four', e => e.setRangeText('ZZZ', 1, 2, 'select')], ['end', e => e.setRangeText('', 1, 2, 'end')], ['null', e => { e.value = null; }]]) { f(t); f(ta); same(n); }
      const no = e => throws(() => e.setRangeText('q', 3, 1)); if (!no(t) || no(t) !== no(ta)) bad.push(['the error', no(t), no(ta)]);
      t.remove(); ta.value = was; return bad; }""")
    check('the calls act as on a plain text box', not r, r[:3])
    check('a write of value marks the conflicts for a new scan', pg.evaluate("() => { cfBlocks(); const a = cf.dirty; ta.value = ta.value; return !a && cf.dirty; }"))

    # ---- text ----
    def at(line, col=0): pg.evaluate("([l, c]) => { ta.focus(); const p = starts[l - 1] + c; ta.setSelectionRange(p, p); reveal(); draw(); }", [line, col])
    def same(name, want, caret=None):
        t, c, bad = pg.evaluate("() => [ta.value, [ta.selectionStart, ta.selectionEnd]]") + [pg.evaluate(NATIVE)]
        check(name, t == want and not bad and (caret is None or c == [caret] * 2), [bad, c, caret] if t == want else next(([i, x, y] for i, (x, y) in enumerate(zip(t.split('\n') + [None], want.split('\n') + [None])) if x != y), 'length'))
    same('the opened file', A)
    p = A.index('const a5'); L = A.index('\n', p); at(6, len('const a5 = 5;')); pg.keyboard.type('xyz'); T1 = A[:L] + 'xyz' + A[L:]; same('typing', T1, L + 3)
    time.sleep(1); key(pg, 'Enter'); T2 = T1[:L + 3] + '\n' + T1[L + 3:]; same('Enter', T2, L + 4)
    key(pg, 'Meta+z'); same('undo of Enter', T1); key(pg, 'Meta+z'); same('undo of the typing', A); key(pg, 'Meta+Shift+z'); same('redo', T1); key(pg, 'Meta+Shift+z'); same('redo again', T2)
    key(pg, 'Meta+z'); key(pg, 'Meta+z'); same('back to the start', A)
    n = len('const a2 = 2;'); q = A.index('const a2'); at(3); key(pg, 'Meta+Shift+ArrowRight'); key(pg, 'Meta+x'); T3 = A[:q] + A[q + n:]; same('cut', T3, q)
    key(pg, 'Meta+v'); same('paste', A, q + n)
    pg.evaluate("() => insert('/*i*/')"); T4 = A[:q + n] + '/*i*/' + A[q + n:]; same('insert()', T4, q + n + 5)
    pg.evaluate("() => { const e = document.execCommand; document.execCommand = () => false; try { insert('!'); } finally { document.execCommand = e; } }"); T5 = T4[:q + n + 5] + '!' + T4[q + n + 5:]; same('insert() by setRangeText', T5, q + n + 6)
    open_file(pg, 'b.ts'); same('another tab', B); open_file(pg, 'a.ts'); same('and back: the text and the caret', T5, q + n + 6)
    open_file(pg, 'b.ts'); N = '// new\n' + B; open(os.path.join(d, 'b.ts'), 'w').write(N); waits(pg, "ta.value.startsWith('// new')", 'the reread'); same('a file changed on the disk', N)
    open_file(pg, 'c.ts'); time.sleep(.5); same('a file with a conflict', C); check('its block is found', pg.evaluate("() => cfBlocks().length") == 1)
    box = pg.evaluate("() => { const e = document.querySelector('#cfLayer .who[data-k=\"u\"]'); if (!e) return null; const r = e.getBoundingClientRect(); return [r.left + r.width / 2, r.top + r.height / 2]; }")
    if check('the caption of «ours» is there', box): pg.mouse.click(*box); time.sleep(.4); same('a click keeps ours', '// top\nours\nend\n'); pg.focus('#ta'); key(pg, 'Meta+z', .3); same('undo brings the conflict back', C)
    check('its block is found again', pg.evaluate("() => cfBlocks().length") == 1)
    if here: check('no text was carried over', pg.evaluate("() => FOLD.moves") == 0)
    check('nothing in the console', not pg.errs, pg.errs[:3])
done('fold_idle')
