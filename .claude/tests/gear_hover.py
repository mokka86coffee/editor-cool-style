# The folded menu answers the mouse in every kind of scene: the gear unfolds it, the theme can be changed there, a file tab switches the file.
# «пыль» inverts #side with a filter; that made the menu a layer of its own under the radar's canvas, and neither the gear nor the tabs were reached.
#   python3 .claude/tests/gear_hover.py
from beacon_test import *
import beacon_test; beacon_test.SIDE_PIN = False                             # the menu folded, as the owner has it

d = project({'a.ts': 'const a = 1;\n', 'b.ts': 'const b = 1;\n'}, git=True)
SEEN = "try { localStorage.setItem('beacon-sideseen', '1'); } catch (e) {};"
OPEN = "document.documentElement.classList.contains('side-open')"
MID = "(e => { const r = e.getBoundingClientRect(); return [r.left + r.width / 2, r.top + r.height / 2]; })"
HIT = "(e => { const [x, y] = " + MID + "(e), h = document.elementFromPoint(x, y); return e.contains(h) ? 'ok' : h && (h.id || h.className || h.tagName); })"
GEAR = "$('sideStar').querySelector('b')"
TAB = "[...document.querySelectorAll('#tabs .tab')].find(t => !t.classList.contains('on'))"
BOX = "(() => { const r = $('side').getBoundingClientRect(); let k = 0; for (let y = r.top + 2; y < r.bottom; y += 6) for (let x = r.left + 2; x < r.right; x += 6) if (document.elementFromPoint(x, y) === $('side')) k++; return k; })()"

BIN = build()
with browser() as br:
    srv = start(BIN, d); pg = page(br, srv.url, SEEN); ready(pg); open_file(pg, 'a.ts'); open_file(pg, 'b.ts'); ev(pg, 'void (SIDE_HOLD = 200)')
    n = ev(pg, 'THEMES.length'); dust = ev(pg, "THEMES.findIndex(t => t[0] === 'пыль')")
    def rest(): pg.mouse.move(900, 400); waits(pg, '!' + OPEN, 'folded', 5); time.sleep(.4)
    def theme(i): ev(pg, f'setTheme({i})'); rest()
    def gear(): pg.mouse.move(*ev(pg, f'{MID}({GEAR})'), steps=4); return waits(pg, OPEN, 'the menu', 2)
    for i in (0, ev(pg, "THEMES.findIndex(t => t[0] === 'планета')"), dust):
        theme(i); name = ev(pg, f'THEMES[{i}][0]')
        h = ev(pg, f'[{HIT}({GEAR}), {HIT}({TAB})]'); check(f'«{name}»: nothing lies over the gear and the file tab', h == ['ok', 'ok'], h)
        b = ev(pg, BOX); check(f'«{name}»: the empty box of the folded menu takes no mouse from the fold column and the code', b == 0, b)
        was = ev(pg, 'cur.path'); pg.mouse.click(*ev(pg, f'{MID}({TAB})')); check(f'«{name}»: a click on a tab switches the file', waits(pg, f"cur.path !== '{was}'", 'the other file', 2)); rest()
        check(f'«{name}»: the mouse on the gear unfolds the menu', gear()); rest()
        ev(pg, 'setEdH(EDH.length)'); time.sleep(.4); ev(pg, 'setEdH(0)'); rest(); check(f'«{name}»: and after the full window and back', gear()); rest()
    theme(dust)
    if gear():
        time.sleep(.4); pg.mouse.click(*ev(pg, f"{MID}($('themeBtn'))")); time.sleep(.3)
    check('out of «пыль» by the mouse alone: the gear, then the row of the theme', ev(pg, 'themeI') == (dust + 1) % n, ev(pg, 'themeI'))
    check('no errors', not pg.errs, pg.errs[:3]); stop(srv)
done('gear_hover')
