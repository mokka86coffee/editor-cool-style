# D34: a quote is typed as a pair, wraps a selection, steps over its own closing quote, and Backspace between the two takes both;
# Cmd+Z after the pair is one step; an escaped quote and a quote that opens a string are not stepped over, "a"|"b" loses one quote on Backspace; a quote after a letter (don't) stays single; brackets pair as before.
# D127: a word stops at a dot — a double click on `b` in `a.b` selects `b` only, Alt+Backspace/Alt+Delete take one word, Alt+Left/Right step one word.
import os, sys; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from beacon_test import *

def put(pg, value, s, e=None):   # the text, then the caret or the selection; the pause keeps the next keys out of the same undo step
    type_text(pg, value); pg.evaluate("([s, e]) => document.getElementById('ta').setSelectionRange(s, e)", [s, s if e is None else e]); time.sleep(1)
def sel(pg): return pg.evaluate("[document.getElementById('ta').selectionStart, document.getElementById('ta').selectionEnd]")
def word_at(pg, w):   # the middle of a word as painted on screen
    return pg.evaluate('''w => { const it = document.createTreeWalker(document.getElementById('hl'), NodeFilter.SHOW_TEXT); let n;
      while ((n = it.nextNode())) { const i = n.data.indexOf(w); if (i >= 0) { const r = document.createRange(); r.setStart(n, i); r.setEnd(n, i + w.length); const b = r.getBoundingClientRect(); return [b.x + b.width / 2, b.y + b.height / 2]; } } }''', w)
def press(pg, ch): pg.keyboard.type(ch); time.sleep(.15)

binary = build()
with browser() as br:
    srv = start(binary, project({'q.ts': 'x\n'}))
    pg = page(br, srv.url); ready(pg); open_file(pg, 'q.ts')

    put(pg, 'x = ', 4); press(pg, '"')
    check('a quote at the end of a line is typed as a pair, caret between', text(pg) == 'x = ""' and sel(pg) == [5, 5], repr((text(pg), sel(pg))))
    press(pg, 'a'); press(pg, 'b'); press(pg, '"')
    check('a quote before its own closing quote steps over it', text(pg) == 'x = "ab"' and sel(pg) == [8, 8], repr((text(pg), sel(pg))))
    put(pg, 'x = ;', 4); press(pg, "'"); paired = text(pg) == "x = '';"; key(pg, 'Meta+z')
    check('Cmd+Z after the pair restores the text in one step', paired and text(pg) == 'x = ;' and sel(pg) == [4, 4], repr((text(pg), sel(pg))))
    put(pg, 'say foo', 4, 7); press(pg, '"')
    check('a quote over a selection wraps it and keeps it selected', text(pg) == 'say "foo"' and sel(pg) == [5, 8], repr((text(pg), sel(pg))))
    put(pg, 'don', 3); press(pg, "'")
    check('a quote right after a letter stays single', text(pg) == "don'", repr(text(pg)))
    put(pg, 'a = ', 4); press(pg, '`'); paired = text(pg) == 'a = ``'; key(pg, 'Backspace')
    check('a backquote pairs too, and Backspace between the two takes both', paired and text(pg) == 'a = ', repr(text(pg)))
    put(pg, 'x = "a\\"', 7); press(pg, '"')
    check('after a backslash a quote is typed, not stepped over', text(pg) == 'x = "a\\""' and sel(pg) == [8, 8], repr((text(pg), sel(pg))))
    put(pg, 'f("x")', 2); press(pg, '"')
    check('a quote before an opening quote (after a bracket) is typed once, not stepped over', text(pg) == 'f(""x")' and sel(pg) == [3, 3], repr((text(pg), sel(pg))))
    put(pg, '"a""b"', 3); key(pg, 'Backspace')
    check('Backspace between the end of one string and the start of the next takes one quote', text(pg) == '"a"b"', repr(text(pg)))
    put(pg, 'f', 1); press(pg, '(')
    check('a bracket still pairs', text(pg) == 'f()' and sel(pg) == [2, 2], repr((text(pg), sel(pg))))
    line = '    ComponentType.MultiSelect,'
    put(pg, line, 4); time.sleep(.5); x, y = word_at(pg, 'MultiSelect'); pg.mouse.dblclick(x, y); time.sleep(.3)
    check('D127: a double click on MultiSelect selects that word only, not ComponentType.MultiSelect', sel(pg) == [18, 29], repr(sel(pg)))
    x, y = word_at(pg, 'ComponentType'); pg.mouse.dblclick(x, y); time.sleep(.3)
    check('D127: a double click on ComponentType selects that word only', sel(pg) == [4, 17], repr(sel(pg)))
    put(pg, line, 29); key(pg, 'Alt+Backspace')
    check('D127: Alt+Backspace after a.b takes b only', text(pg) == '    ComponentType.,' and sel(pg) == [18, 18], repr((text(pg), sel(pg))))
    key(pg, 'Alt+Backspace')
    check('D127/D158: the next Alt+Backspace takes the dot only, a stop of its own', text(pg) == '    ComponentType,', repr(text(pg)))
    put(pg, line, 4); key(pg, 'Alt+Delete')
    check('D127: Alt+Delete before a.b takes a only', text(pg) == '    .MultiSelect,', repr(text(pg)))
    put(pg, line, 29); key(pg, 'Alt+ArrowLeft'); a = sel(pg); key(pg, 'Alt+ArrowLeft')
    key(pg, 'Alt+ArrowLeft')
    check('D127/D158: Alt+Left steps to the start of b, then before the dot, then to the start of a', a == [18, 18] and sel(pg) == [4, 4], repr((a, sel(pg))))
    key(pg, 'Alt+ArrowRight'); a = sel(pg); key(pg, 'Alt+Shift+ArrowRight'); b = sel(pg); key(pg, 'Alt+Shift+ArrowRight')
    check('D127/D158: Alt+Right steps to the end of a; with Shift it selects the dot, then up to the end of b', a == [17, 17] and b == [17, 18] and sel(pg) == [17, 29], repr((a, b, sel(pg))))
    put(pg, 'abc def', 0); key(pg, 'ArrowRight'); a = sel(pg); key(pg, 'Shift+ArrowRight')
    check('D127: plain Right moves one character, Shift+Right selects one', a == [1, 1] and sel(pg) == [1, 2], repr((a, sel(pg))))
    put(pg, 'abc def', 0); key(pg, 'Delete')
    check('D127: plain Delete takes one character', text(pg) == 'bc def', repr(text(pg)))
    put(pg, 'café über', 0); key(pg, 'Alt+Delete')
    check('D127: a word holds letters of any alphabet (café)', text(pg) == ' über', repr(text(pg)))
    put(pg, 'abc def', 0); time.sleep(.5); (x1, y), (x2, _) = word_at(pg, 'abc'), word_at(pg, 'def'); pg.mouse.dblclick(x1 + (x2 - x1) * .45, y); time.sleep(.3)
    check('D127: a double click on the space after a word does not select the word', sel(pg) not in ([0, 3], [4, 7]), repr(sel(pg)))
    # D158: brackets and other punctuation are stops, and so is a line break: Alt+arrows, Shift+Alt+arrows, Alt+Backspace and Alt+Delete
    def steps(pg, k, n):
        out = []
        for _ in range(n): key(pg, k); out.append(sel(pg))
        return out
    two = '        original++;\n    }, 0);'
    put(pg, two, 29); got = steps(pg, 'Alt+Shift+ArrowLeft', 9)
    check('D158: Shift+Alt+Left from before ; in }, 0); stops at ) 0 , } the line start, the end of the line above, ++; original and its line start',
          got == [[28, 29], [27, 29], [25, 29], [24, 29], [20, 29], [19, 29], [16, 29], [8, 29], [0, 29]], repr(got))
    put(pg, two, 0); got = steps(pg, 'Alt+ArrowRight', 5)
    check('D158: Alt+Right from the start stops at the end of original, after ++;, the start of the next line, after } and after ,',
          [a for a, _ in got] == [16, 19, 20, 25, 26], repr(got))
    nest = 'foo((a) => { b[0](); })'
    put(pg, nest, 23); got = [a for a, _ in steps(pg, 'Alt+ArrowLeft', 19)]
    check('D158: Alt+Left through foo((a) => { b[0](); }) stops at every bracket, ; => and each word',
          got == [22, 21, 19, 18, 17, 16, 15, 14, 13, 11, 8, 6, 5, 4, 3, 0, 0, 0, 0], repr(got))
    put(pg, nest, 0); got = [b for _, b in steps(pg, 'Alt+Shift+ArrowRight', 16)]
    check('D158: Shift+Alt+Right through the same line stops at the end of every bracket, ; => and each word',
          got == [3, 4, 5, 6, 7, 10, 12, 14, 15, 16, 17, 18, 19, 20, 22, 23], repr(got))
    put(pg, 'a\n\n\nb', 5); got = [a for a, _ in steps(pg, 'Alt+ArrowLeft', 4)]
    check('D158: each empty line is one Alt+Left step', got == [4, 3, 2, 1], repr(got))
    put(pg, nest, 23); key(pg, 'Alt+Backspace')
    check('D158: Alt+Backspace after }) takes ) only', text(pg) == 'foo((a) => { b[0](); }', repr(text(pg)))
    put(pg, nest, 10); key(pg, 'Alt+Delete')
    check('D158: Alt+Delete before " {" takes the space and the bracket', text(pg) == 'foo((a) => b[0](); })', repr(text(pg)))
    put(pg, two, 20); key(pg, 'Alt+Backspace')
    check('D158: Alt+Backspace at the start of a line takes the line break only', text(pg) == '        original++;    }, 0);' and sel(pg) == [19, 19], repr((text(pg), sel(pg))))
    put(pg, two, 19); key(pg, 'Alt+Delete')
    check('D158: Alt+Delete at the end of a line takes the line break only', text(pg) == '        original++;    }, 0);' and sel(pg) == [19, 19], repr((text(pg), sel(pg))))
    put(pg, two, 24); key(pg, 'Alt+Backspace')
    check('D158: Alt+Backspace after the indent still takes the spaces only', text(pg) == '        original++;\n}, 0);', repr(text(pg)))
    pg.context.close(); stop(srv)
done('D34')
