# D50: the file tree opens by itself only on the first connection of the tab; Alt+G and Esc close it wherever the focus is.
import os, sys; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from beacon_test import *

PAL = "!$('pal').hidden"
binary = build()
with browser() as br:
    srv = start(binary, project({'app.ts': 'const a = 1;\n', 'b.ts': 'const b = 2;\n'}, git=True))
    pg = page(br, srv.url); ready(pg)
    check('the tree opens on the first connection, with the focus in its box', ev(pg, PAL + " && document.activeElement === $('palIn')"))
    key(pg, 'Escape'); check('Esc closes it', ev(pg, '!' + PAL))
    cut_socket(pg); restore_socket(pg); time.sleep(.8)
    check('after a reconnect the tree stays closed and keeps no focus', ev(pg, '!' + PAL + " && document.activeElement !== $('palIn')"))
    key(pg, 'Meta+p'); key(pg, 'Alt+g'); waits(pg, "!$('gitView').hidden", 'git view')
    check('Alt+G over the tree closes the tree', ev(pg, '!' + PAL))
    key(pg, 'Escape'); ev(pg, "gitOpen && gitToggle(false)"); key(pg, 'Meta+p'); ev(pg, "$('palIn').blur()"); key(pg, 'Escape')
    check('Esc closes the tree when the focus is outside its box', ev(pg, '!' + PAL))
    check('nothing in the console', not pg.errs, pg.errs)
    pg.context.close(); stop(srv)
done('d50')
