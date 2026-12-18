# Esc never reaches the browser's default (Safari leaves full screen on an uncancelled Esc), and every Esc handler still does its work.
import os, sys; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from beacon_test import *

REC = "window.__esc = []; for (const t of ['keydown', 'keyup']) addEventListener(t, e => { if (e.key === 'Escape') __esc.push(e); }, true);"
def esc(pg):   # press Esc; were both its keydown and keyup cancelled (read after the handlers ran)
    ev(pg, "__esc.length = 0"); key(pg, 'Escape', .25)
    return ev(pg, "__esc.length === 2 && __esc.every(e => e.defaultPrevented)")

d = project({'app.ts': 'const alpha = 1;\nconst alps = 2;\n'})
with browser() as br:
    srv = start(build(), d, cwd=REPO)
    pg = page(br, srv.url, REC); ready(pg); open_file(pg, 'app.ts')
    pg.focus('#ta'); check('nothing open, focus in the code: Esc cancelled', esc(pg))
    ev(pg, "document.activeElement.blur()"); check('focus on the page (body): Esc cancelled', ev(pg, "document.activeElement === document.body") and esc(pg))
    pg.focus('#ta'); key(pg, 'Meta+p'); wait(pg, "!$('pal').hidden", 'palette')
    check('palette: Esc cancelled and the palette closes', esc(pg) and ev(pg, "$('pal').hidden"))
    pg.focus('#ta'); key(pg, 'Meta+f'); wait(pg, "!$('peek').hidden", 'search window')
    check('search window: Esc cancelled and it closes', esc(pg) and ev(pg, "$('peek').hidden"))
    pg.focus('#ta'); key(pg, 'Alt+t'); wait(pg, "!$('term').hidden", 'terminal'); pg.focus('#tmIn')
    check('terminal: Esc cancelled and the terminal hears it (focus back to the code)', esc(pg) and ev(pg, "document.activeElement === $('ta')"))
    key(pg, 'Alt+t'); pg.focus('#ta'); key(pg, 'Meta+ArrowDown', .05); key(pg, 'Enter', .05); pg.keyboard.type('al', delay=60)
    shown = waits(pg, 'CMP.open', 'completion box', 4)
    check('completion box: Esc cancelled and the box closes', shown and esc(pg) and ev(pg, '!CMP.open'), str(shown))
    check('no page errors', not pg.errs, str(pg.errs[:3]))
done('esc_default')
