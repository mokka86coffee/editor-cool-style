# The folded menu answers the mouse in every kind of scene: the gear unfolds it, the theme can be changed there, a file tab switches the file, and so does the plate of a changed file by the beacon.
# «пыль» inverts #side with a filter; that made the menu a layer of its own under the radar's canvas, and neither the gear nor the tabs were reached.
# The same with #rdLabs, the box of the plates. So for the whole window: with the filters and without them every point answers with the same element.
#   python3 .claude/tests/gear_hover.py
from beacon_test import *
import beacon_test; beacon_test.SIDE_PIN = False                             # the menu folded, as the owner has it

d = project({'a.ts': 'const a = 1;\n', 'b.ts': 'const b = 1;\n'}, git=True)
for f in ('a.ts', 'b.ts'): open(os.path.join(d, f), 'a').write('// changed\n')          # both are on the radar
SEEN = "try { localStorage.setItem('beacon-sideseen', '1'); } catch (e) {};"
OPEN = "document.documentElement.classList.contains('side-open')"
MID = "(e => { const r = e.getBoundingClientRect(); return [r.left + r.width / 2, r.top + r.height / 2]; })"
HIT = "(e => { const [x, y] = " + MID + "(e), h = document.elementFromPoint(x, y); return e.contains(h) ? 'ok' : h && (h.id || h.className || h.tagName); })"
GEAR = "$('sideStar').querySelector('b')"
TAB = "[...document.querySelectorAll('#tabs .tab')].find(t => !t.classList.contains('on'))"
BOX = "(() => { const r = $('side').getBoundingClientRect(); let k = 0; for (let y = r.top + 2; y < r.bottom; y += 6) for (let x = r.left + 2; x < r.right; x += 6) if (document.elementFromPoint(x, y) === $('side')) k++; return k; })()"
PLATE = "[...document.querySelectorAll('.rd-lab:not(.out, .tmp)')].find(e => e.rdF && !cur.path.endsWith(e.rdF.path))"
SAME = """(() => { const still = document.createElement('style'), bare = document.createElement('style'), at = () => { const o = []; for (let y = 3; y < innerHeight; y += 6) for (let x = 3; x < innerWidth; x += 6) o.push(document.elementFromPoint(x, y)); return o; };
  still.textContent = '*, *::before, *::after { animation: none !important; transition: none !important; }'; bare.textContent = '* { filter: none !important; }';
  document.head.append(still); const a = at(); document.head.append(bare); const b = at(); bare.remove(); still.remove();
  const n = e => e ? e.id || e.className || e.tagName : '-', m = {}; a.forEach((e, i) => { if (e !== b[i]) { const k = n(e) + ' over ' + n(b[i]); m[k] = (m[k] || 0) + 1; } }); return m; })()"""

BIN = build()
with browser() as br:
    srv = start(BIN, d); pg = page(br, srv.url, SEEN); ready(pg); open_file(pg, 'a.ts'); open_file(pg, 'b.ts'); ev(pg, 'void (SIDE_HOLD = 200)'); wait(pg, 'rd.lay && rd.chg.length === 2', 'the radar', 15)
    n = ev(pg, 'THEMES.length'); dust = ev(pg, "THEMES.findIndex(t => t[0] === 'пыль')")
    def rest(): pg.mouse.move(900, 400); waits(pg, '!' + OPEN, 'folded', 5); time.sleep(.4)
    def theme(i): ev(pg, f'setTheme({i})'); rest()
    def gear(): pg.mouse.move(*ev(pg, f'{MID}({GEAR})'), steps=4); return waits(pg, OPEN, 'the menu', 2)
    for i in (0, ev(pg, "THEMES.findIndex(t => t[0] === 'планета')"), dust):
        theme(i); name = ev(pg, f'THEMES[{i}][0]')
        h = ev(pg, f'[{HIT}({GEAR}), {HIT}({TAB})]'); check(f'«{name}»: nothing lies over the gear and the file tab', h == ['ok', 'ok'], h)
        b = ev(pg, BOX); check(f'«{name}»: the empty box of the folded menu takes no mouse from the fold column and the code', b == 0, b)
        was = ev(pg, 'cur.path'); pg.mouse.click(*ev(pg, f'{MID}({TAB})')); check(f'«{name}»: a click on a tab switches the file', waits(pg, f"cur.path !== '{was}'", 'the other file', 2)); rest()
        ok = waits(pg, f'!!{PLATE}', 'a plate', 3); h = ok and ev(pg, f'{HIT}({PLATE})'); check(f'«{name}»: nothing lies over the plate of a changed file', h == 'ok', h); was = ev(pg, 'cur.path')
        if ok: pg.mouse.click(*ev(pg, f'{MID}({PLATE})'))
        check(f'«{name}»: a click on the plate opens its file', waits(pg, f"cur.path !== '{was}'", 'the file of the plate', 2)); rest()
        check(f'«{name}»: the mouse on the gear unfolds the menu', gear()); rest()
        ev(pg, 'setEdH(EDH.length)'); time.sleep(.4); ev(pg, 'setEdH(0)'); rest(); check(f'«{name}»: and after the full window and back', gear()); rest()
    theme(dust); m = ev(pg, SAME); check('«пыль»: the inversion changes no target of the mouse in the whole window', m == {}, m)
    if gear():
        time.sleep(.4); pg.mouse.click(*ev(pg, f"{MID}($('themeBtn'))")); time.sleep(.3)
    check('out of «пыль» by the mouse alone: the gear, then the row of the theme', ev(pg, 'themeI') == (dust + 1) % n, ev(pg, 'themeI'))
    check('no errors', not pg.errs, pg.errs[:3]); stop(srv)
done('gear_hover')
