# D34: a quote is typed as a pair, wraps a selection, steps over its own closing quote, and Backspace between the two takes both;
# Cmd+Z after the pair is one step; an escaped quote and a quote that opens a string are not stepped over, "a"|"b" loses one quote on Backspace; a quote after a letter (don't) stays single; brackets pair as before.
import os, sys; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from beacon_test import *

def put(pg, value, s, e=None):   # the text, then the caret or the selection; the pause keeps the next keys out of the same undo step
    type_text(pg, value); pg.evaluate("([s, e]) => document.getElementById('ta').setSelectionRange(s, e)", [s, s if e is None else e]); time.sleep(1)
def sel(pg): return pg.evaluate("[document.getElementById('ta').selectionStart, document.getElementById('ta').selectionEnd]")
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
    pg.context.close(); stop(srv)
done('D34')
