# Go to definition on the page: names in any script, a name imported from a package, an ordinary name.
#   python3 .claude/tests/def_page.py
import json
from beacon_test import *

FILES = {'uni.js': 'const имя = 1;\nconsole.log(имя)\n',
         'pkg.js': "import { x } from 'left-pad';\nconsole.log(x);\n",
         'cls.ts': 'class A {\n  x() {\n    return 0;\n  }\n}\nclass B {\n  use() {\n    this.x(1);\n    this.nope();\n  }\n  x(\n    a: number,\n  ): number { return a; }\n}\n',
         'other.ts': 'export function x() {}\nexport function nope() {}\n',
         'types.d.ts': 'interface ISome {\n  a: string\n}\ninterface IProps {\n  b: string\n}\n',
         'props.ts': 'const mergeProps = ({ state }: { state: ISome }, { dispatch }: IProps) => ({\n  a: state.a,\n  dispatch,\n})\n',
         'local.go': 'package a\n\nfunc f() {\n\tx := get()\n\tuse(x)\n}\n',
         'plain.js': 'function plain() { return 1; }\nplain();\n'}

def f12_at(pg, needle, nth=-1, shift=1):                                         # the caret inside the last (nth) occurrence of needle, then F12
    pg.evaluate("([n, k, s]) => { const t = document.getElementById('ta'); t.focus(); const i = k < 0 ? t.value.lastIndexOf(n) : t.value.indexOf(n); t.setSelectionRange(i + s, i + s); }", [needle, nth, shift])
    key(pg, 'F12', .4)

BIN = build()
with browser() as br:
    srv = start(BIN, project(FILES), home=tempfile.mkdtemp(prefix='home-', dir=TMP))
    pg = page(br, srv.url)
    waits(pg, lambda s: s['ses'] == '' and s['ws'] == 1, 'the page to connect')
    open_file(pg, 'uni.js'); f12_at(pg, 'имя)', -1, 1)
    check('a name with Cyrillic letters: the declaration is shown', waits(pg, "!$('df').hidden && /const имя/.test($('dfCode').textContent)", 'def card'), ev(pg, "$('dfCode').textContent"))
    key(pg, 'Escape')
    open_file(pg, 'pkg.js'); f12_at(pg, 'x);', -1, 0)
    check('a name from a package: the caption says «из пакета left-pad»', waits(pg, "!$('df').hidden && /из пакета left-pad/.test($('dfCode').textContent)", 'package caption'), ev(pg, "$('dfCode').textContent"))
    key(pg, 'Escape')
    open_file(pg, 'plain.js'); f12_at(pg, 'plain();', -1, 2)
    check('an ordinary name still finds its declaration', waits(pg, "!$('df').hidden && /function plain/.test($('dfCode').textContent)", 'def card'), ev(pg, "$('dfCode').textContent"))
    # D122: the window code in the editor's face (editor/view.js measure → --code-*), also after a change of font and size in the menu while it is open
    FACE = "(e => { const s = getComputedStyle(e); return [s.fontFamily, s.fontSize, s.lineHeight]; })"
    for step in ('', 'setFont(fi + 1); setSize(szI === 2 ? 1 : szI + 1)'):
        if step: ev(pg, step); time.sleep(.4)
        m = ev(pg, f"[{FACE}(document.getElementById('hl')), {FACE}($('dfCode').querySelector('.q'))]")
        check('D122: the window code as the editor code' + (' after another font and size' if step else ''), ev(pg, "!$('df').hidden") and m[0] == m[1], m)
    key(pg, 'Escape')
    # D483: Cmd+B on a name is what F12 and Cmd+click do; the tree is on Cmd+G
    pg.evaluate("() => { const t = document.getElementById('ta'); t.focus(); const i = t.value.indexOf('plain();') + 2; t.setSelectionRange(i, i); }"); key(pg, 'Meta+b', .4)
    check('D483: Cmd+B on a name opens the definition window, not the tree', waits(pg, "!$('df').hidden && /function plain/.test($('dfCode').textContent)", 'def card', 4) and ev(pg, '!oc.on'), ev(pg, "[$('df').hidden, oc.on]"))
    key(pg, 'Escape'); key(pg, 'Meta+g', .5)
    check('D483: Cmd+G opens the tree', ev(pg, 'oc.on'))
    key(pg, 'Meta+g', .4); check('D483: Cmd+G closes it, from its own box', ev(pg, '!oc.on'))
    # D504: a selected name (a double click, or the place the search leaves selected) is a name under the caret too, for Cmd+B and Cmd+click
    SEL = "([n, a, b]) => { const t = document.getElementById('ta'), i = t.value.lastIndexOf(n); t.focus(); t.setSelectionRange(i + a, i + b); }"
    CARD = "!$('df').hidden && /function plain/.test($('dfCode').textContent)"
    def sel(a, b): key(pg, 'Escape'); pg.evaluate(SEL, ['plain();', a, b]); time.sleep(.2)
    sel(0, 5); key(pg, 'Meta+b', .4); check('D504: Cmd+B on a selected name opens the definition', waits(pg, CARD, 'def card', 3))
    sel(0, 5); key(pg, 'Meta+f', .4); key(pg, 'Escape', .3); key(pg, 'Meta+b', .4); check('D504: Cmd+B after the search over the code is closed with Esc', waits(pg, CARD, 'def card', 3))
    sel(2, 2); key(pg, 'Meta+f', .4); pg.fill('#pkIn', 'plai'); time.sleep(.3); key(pg, 'ArrowDown'); key(pg, 'Enter', .4)
    was = ev(pg, 'ta.selectionEnd - ta.selectionStart'); key(pg, 'Meta+b', .4)
    check('D504: Cmd+B on a part of a name the search has gone to', was == 4 and ev(pg, "!$('df').hidden || pkOn()"), was)
    if ev(pg, 'pkOn()'): check('D504: on the declaration the whole name is searched', ev(pg, "$('pkIn').value") == 'plain', ev(pg, "$('pkIn').value")); key(pg, 'Escape')
    sel(0, 5); x, y = pg.evaluate("() => { const i = ta.value.lastIndexOf('plain();'), r = ta.getBoundingClientRect(); return [r.left + parseFloat(getComputedStyle(ta).paddingLeft) + 2.5 * CHW, r.top + (rowOf(lineAt(i)) + .5) * LH]; }")
    pg.keyboard.down('Meta'); pg.mouse.click(x, y); pg.keyboard.up('Meta'); check('D504: Cmd+click on a selected name opens the definition', waits(pg, CARD, 'def card', 3))
    key(pg, 'Escape'); pg.evaluate("() => { const t = document.getElementById('ta'), i = t.value.indexOf('plain'); t.focus(); t.setSelectionRange(i, i + 3); }"); key(pg, 'Meta+b', .6)
    check('D504: a part of the declared name selected: the places of the whole name', ev(pg, "pkOn() && $('pkIn').value === 'plain'"), ev(pg, "$('pkIn').value")); key(pg, 'Escape')
    sel(0, 7); key(pg, 'Meta+b', .6); check('D504: a selection wider than a name asks nothing', ev(pg, "$('df').hidden && !pkOn()"))
    # D506: this.name is a member of the class around the caret; no list of the project for it
    open_file(pg, 'cls.ts'); f12_at(pg, 'this.x(1)', -1, 5)
    check('D506: this.x opens one declaration, that of its own class', waits(pg, "!$('df').hidden && /a: number/.test($('dfCode').textContent)", 'def card', 4) and ev(pg, "df.defs.length === 1 && $('dfPath').textContent.endsWith('cls.ts:11') && $('dfCode').querySelectorAll('.at').length === 1 && !pkOn()"), ev(pg, "[$('dfPath').textContent, $('dfCode').textContent, pkOn()]"))
    key(pg, 'Escape'); f12_at(pg, 'this.nope', -1, 6)
    check('D506: a member that is nowhere: «не найдено», the search stays closed', waits(pg, "!$('df').hidden && /«nope» не найдено/.test($('dfCode').textContent)", 'not found card', 4) and ev(pg, '!pkOn()'), ev(pg, "[$('dfCode').textContent, pkOn()]"))
    key(pg, 'Meta+Shift+f', .6); check('D506: Cmd+Shift+F from that window searches the name', ev(pg, "pkOn() && $('pkIn').value === 'nope'"), ev(pg, "$('pkIn').value")); key(pg, 'Escape')
    pg.evaluate("() => { const t = document.getElementById('ta'); t.focus(); const i = t.value.indexOf('x() {'); t.setSelectionRange(i, i); }"); key(pg, 'Meta+b', .6)
    check('D506: on the declaration of a method: where it is used', ev(pg, "pkOn() && $('pkIn').value === 'x' && $('df').hidden"), ev(pg, "[$('pkIn').value, $('df').hidden]")); key(pg, 'Escape')
    # D511: a use leads to the declaration, also a type of another file with no import in the annotation of a parameter; the list is only for the declaration itself
    def cmd_click(n, shift=1):
        x, y = pg.evaluate("([n, s]) => { const i = ta.value.indexOf(n) + s, ln = lineAt(i), r = ta.getBoundingClientRect(); return [r.left + parseFloat(getComputedStyle(ta).paddingLeft) + (i - ta.value.lastIndexOf('\\n', i - 1) - .5) * CHW, r.top + (rowOf(ln) + .5) * LH]; }", [n, shift])
        pg.keyboard.down('Meta'); pg.mouse.click(x, y); pg.keyboard.up('Meta'); time.sleep(.4)
    STATE = "[$('df').hidden, $('dfPath').textContent, $('dfCode').textContent.slice(0, 80), pkOn()]"
    def card(has, where): return waits(pg, "!$('df').hidden && $('dfCode').textContent.includes(%s) && $('dfPath').textContent.endsWith(%s)" % (json.dumps(has), json.dumps(where)), 'def card', 4) and ev(pg, '!pkOn()')
    open_file(pg, 'props.ts')
    cmd_click('ISome }', 2)
    check('D511: Cmd+click on the type of a parameter opens its declaration, not the list', card('interface ISome', 'types.d.ts:1'), ev(pg, STATE)); key(pg, 'Escape')
    for word, where in (('ISome', 'types.d.ts:1'), ('IProps', 'types.d.ts:4')):   # the second is past the right edge of the code, under the map: no click there
        pg.evaluate("n => { const i = ta.value.indexOf(n) + 2; ta.focus(); ta.setSelectionRange(i, i); }", word); key(pg, 'Meta+b', .4)
        check(f'D511: Cmd+B on the type {word} does the same', card('interface ' + word, where), ev(pg, STATE)); key(pg, 'Escape')
    f12_at(pg, 'state.a', -1, 2)
    check('D511: a parameter in the body: its function', card('const mergeProps', 'props.ts:1'), ev(pg, STATE)); key(pg, 'Escape')
    open_file(pg, 'types.d.ts'); cmd_click('ISome', 2)
    check('D511: Cmd+click on the declaration itself: where it is used', waits(pg, "pkOn() && $('pkIn').value === 'ISome' && $('df').hidden", 'the list', 4), ev(pg, STATE)); key(pg, 'Escape')
    # D511b: a local variable of Go: a use opens the card with its declaration
    open_file(pg, 'local.go')
    pg.evaluate("() => { const i = ta.value.indexOf('(x)') + 1; ta.focus(); ta.setSelectionRange(i, i); }"); key(pg, 'Meta+b', .4)
    check('D511b: Cmd+B on a use of a local variable: the card with «x :=»', card('x := get()', 'local.go:4'), ev(pg, STATE)); key(pg, 'Escape')
    check('no page errors', not pg.errs, pg.errs)
    pg.context.close(); stop(srv)
done('def_page')
