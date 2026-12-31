# З13, Ш6: formatting on save leaves the folded blocks folded (foldKeep, foldBack in js/editor/fold.js, called by swapText of js/editor/history.js). Prettier here is
# a small script, as in f2.py: every tab becomes two spaces, runs of spaces after a letter one, `;;` a line break, and `gone(` in a header becomes `other(`.
#   kept   — a change between two blocks; a change in a header's indent, inside a block, above and below; headers with one text; the disk and the buffer are right;
#   opened — a header the formatter wrote anew; Cmd+Z gives the text back.
#   away   — the keyboard is in the palette when the answer comes (D481): the same, and it stays in the palette.
#   python3 .claude/tests/fold_format.py
import json, os, re, sys; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from beacon_test import *

fn = lambda name, pad='  ': f'function {name}(a) {{\n{pad}const x = a;\n{pad}if (x) {{\n{pad}{pad}x();\n{pad}{pad}x();\n{pad}}}\n{pad}return x;\n}}\n'
FMT = "import re, sys\nt = sys.stdin.read().replace('\\t', '  ').replace(';;', ';\\n').replace('gone(', 'other(')\nsys.stdout.write(re.sub(r'(?<=\\S)  +', ' ', t))\n"
fmt = lambda t: re.sub(r'(?<=\S)  +', ' ', t.replace('\t', '  ').replace(';;', ';\n').replace('gone(', 'other('))
MID = 'let  b  =  2;;let c  = 3;\n'
FILES = {
    'mid.css': fn('one') + MID + fn('two') + 'let z = 1;\n',
    'all.css': 'let  a = 1;;\n' + fn('one', '\t') + MID + fn('two', '\t') + 'let  z = 1;;\n',
    'same.css': 'let  a = 1;;\n' + fn('one', '\t') + fn('two', '\t') + fn('three', '\t') + 'let  z = 1;\n',
    'gone.css': 'let  a = 1;\n' + fn('gone') + fn('two') + 'let  z = 1;\n',
    'away.css': fn('one') + MID + fn('two') + 'let z = 1;\n',
    'plain.css': fn('one') + MID + fn('two'),
}
d = project({**FILES, '.prettierrc': '{}\n'}, git=True); b = os.path.join(d, 'node_modules', '.bin'); os.makedirs(b)
open(os.path.join(b, 'fmt.py'), 'w').write(FMT); p = os.path.join(b, 'prettier'); open(p, 'w').write(f"#!/bin/sh\nexec '{sys.executable}' '{b}/fmt.py'\n"); os.chmod(p, 0o755)
disk = lambda f: open(os.path.join(d, f), encoding='utf-8').read()
srv = start(build(), d, cwd=REPO)
with browser() as br:
    pg = page(br, srv.url); ready(pg); js = pg.evaluate
    heads = lambda: js("() => FOLD.list.map(b => ta.value.split('\\n')[b.a].trim())"); hidden = lambda: js("() => FOLD.list.map(b => b.n)")
    # the box is the text without the hidden lines, the rows are those of the box
    LOOK = """() => { const D = ta.value.split('\\n'), hid = new Set(); for (const b of FOLD.list) { for (let i = 1; i <= b.n; i++) hid.add(b.a + i); if (ta.value.slice(b.s, b.s + b.len) !== D.slice(b.a + 1, b.a + 1 + b.n).join('\\n') + '\\n') return 'the place of a block'; }
      const N = D.filter((_, i) => !hid.has(i)); if (Object.getOwnPropertyDescriptor(HTMLTextAreaElement.prototype, 'value').get.call(ta) !== N.join('\\n')) return 'the box';
      return [...hl.children].every((e, k) => e.textContent.trimEnd() === N[hlTop + k].trimEnd()) || 'the rows'; }"""
    def go(name, lines, caret=0):                                                            # opens the file, folds the lines, saves
        open_file(pg, name); js("l => { ta.focus(); for (const i of l) foldToggle(i); }", lines); js("c => { ta.setSelectionRange(c, c); draw(); }", caret); pg.mouse.move(5, 5); had = heads()
        pg.keyboard.press('Meta+s'); want = fmt(FILES[name]); ok = waits(pg, f"ta.value === {json.dumps(want)} && !cur.dirty", 'formatted', 6); js(FRAMES, 3)
        check(name + ': the buffer and the disk are formatted', ok and disk(name) == want, [js("ta.value")[:80], disk(name)[:80]]); r = js(LOOK); check(name + ': the box and the rows are right', r is True, r); return had, want

    had, want = go('mid.css', [0, 9])
    check('a change between two blocks: both are folded', heads() == had and len(had) == 2 and hidden() == [6, 6], [heads(), hidden()])
    key(pg, 'Meta+z', .3); check('one Cmd+Z: the text as it was, in the box too', js("ta.value") == FILES['mid.css'] and js(LOOK) is True, js(LOOK))

    c = FILES['all.css'].index('function two(a) {') + len('function two(a) {'); had, want = go('all.css', [1, 10], c)
    check('all is changed, the insides of the blocks too: both are folded', heads() == had and len(had) == 2 and hidden() == [6, 6], [heads(), hidden()])
    check('the caret stays at the end of its header', js("[ta.selectionStart, ta.selectionEnd]") == [want.index('function two(a) {') + 17] * 2, js("ta.selectionStart"))
    js("() => { foldAll(); draw(); }"); check('opened: the whole formatted text in the box', js("ta.value") == want and js(LOOK) is True)

    had, want = go('same.css', [3, 19]); r = js("() => FOLD.list.map(b => b.a)")            # `if (x) {` three times: the first and the third are folded
    check('headers with one text: the same two are folded', r == [4, 20] and heads() == ['if (x) {'] * 2 and hidden() == [2, 2], [r, heads(), hidden()])

    had, want = go('gone.css', [1, 9]); check('a header the formatter wrote anew: open; the other: folded', heads() == ['function two(a) {'], heads())
    had, want = go('plain.css', []); check('nothing folded: nothing is', heads() == [] and js("FOLD.nat === '' && FOLD.doc === ''"))
    open_file(pg, 'away.css'); js("() => { ta.focus(); foldToggle(0); foldToggle(9); palette('tree'); save(); }"); want = fmt(FILES['away.css'])
    ok = waits(pg, f"ta.value === {json.dumps(want)} && !cur.dirty", 'formatted', 6); js(FRAMES, 3)
    check('away: formatted, both blocks folded, the keyboard still in the palette', ok and disk('away.css') == want and hidden() == [6, 6] and js(LOOK) is True and js("document.activeElement.id") == 'palIn', [ok, hidden(), js(LOOK), js("document.activeElement.id")])
    check('no page errors', not pg.errs, pg.errs[:3])
stop(srv); done('fold_format')
