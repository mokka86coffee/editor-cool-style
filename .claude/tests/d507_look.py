# D507: the completion box (css/editor/complete.css) does not let the code under it through: the last row of a box with "more below" is the same
# on the screen with code under it and without, also where the browser gives no blur. D510: no row but the picked one differs in brightness (no fading
# of the outer rows), no mask.
#   python3 .claude/tests/d507_look.py        (D507_SHOTS=<dir>: every theme, <theme>.png; «маяк» and «пыль» also scrolled, <theme>-mid.png, <theme>-end.png)
import base64
from beacon_test import *

need_ts('d507_look')
CODE = ''.join(f"  const USERS_CONST_{i} = {i};\n" for i in range(14)) + "  call();\n" + ''.join(
    f"  const result{i} = computeSomething(user, {i}, 'text value {i}').filter(row => row.size > {i} && row.kind !== 'WWWWMMMM').map(row => row.key);\n" for i in range(40))
SRC = "export function call(x?: number) { return x; }\nfunction main(user: any, computeSomething: any) {\n" + CODE + "}\n"
NOBLUR = "#cmp { -webkit-backdrop-filter: none !important; backdrop-filter: none !important; }"

def theme(pg, i): ev(pg, f"setTheme({i})"); time.sleep(1.2)
def box(pg):
    if ev(pg, "CMP.open"): key(pg, 'Escape')
    ev(pg, "(() => { ta.focus(); const i = ta.value.indexOf('  call(') + 7; const e = ta.value.indexOf(')', i); ta.setSelectionRange(i, e); })()")
    if ev(pg, "ta.selectionStart !== ta.selectionEnd"): key(pg, 'Backspace')       # Escape keeps the box shut for this word: an empty place opens it anew
    for c in 'USERS': pg.keyboard.type(c); time.sleep(.03)
    wait(pg, "CMP.open && CMP.items.length > 10", 'a box with more rows below', 25); pg.mouse.move(1400, 880); time.sleep(.7)
def row(pg, n): return ev(pg, f"(() => {{ const r = CMP.el.querySelectorAll('.cp-i')[{n}].getBoundingClientRect(), b = CMP.el.getBoundingClientRect(); return {{ x: Math.ceil(b.left) + 1, y: Math.ceil(r.top), width: Math.floor(b.width) - 2, height: Math.floor({'b.bottom' if n == 7 else 'r.bottom'} - r.top) - 1 }}; }})()")
def under(pg, n):                                                             # the largest difference of a channel in a row: code under the box / no code. The scene moves by itself: hidden for the two shots
    c = row(pg, n); ev(pg, "document.querySelectorAll('canvas').forEach(e => e.style.visibility = 'hidden')"); time.sleep(.2); a = pg.screenshot(clip=c)
    ev(pg, "hl.style.visibility = 'hidden'"); time.sleep(.2); b = pg.screenshot(clip=c)
    ev(pg, "(hl.style.visibility = '', document.querySelectorAll('canvas').forEach(e => e.style.visibility = ''))")
    return pg.evaluate("""async s => { const d = []; for (const b of s) { const im = await createImageBitmap(new Blob([Uint8Array.from(atob(b), c => c.charCodeAt(0))])), x = new OffscreenCanvas(im.width, im.height).getContext('2d'); x.drawImage(im, 0, 0); d.push(x.getImageData(0, 0, im.width, im.height).data); }
      let m = 0; for (let i = 0; i < d[0].length; i++) m = Math.max(m, Math.abs(d[0][i] - d[1][i])); return m; }""", [base64.b64encode(x).decode() for x in (a, b)])
def ops_of(pg): return ev(pg, "[...CMP.el.querySelectorAll('.cp-i')].map(e => +getComputedStyle(e).opacity)")
def masked(pg): return ev(pg, "getComputedStyle(CMP.el).maskImage")
def down(pg, n):
    for _ in range(n): key(pg, 'ArrowDown', .03)
    pg.evaluate("new Promise(r => requestAnimationFrame(() => requestAnimationFrame(r)))")

if __name__ == '__main__':
    d = project({'tsconfig.json': TSCONFIG, 'view.ts': SRC}); link_ts(d); SH = os.environ.get('D507_SHOTS')
    srv = start(build(), d)
    with browser() as br:
        pg = page(br, srv.url); ready(pg); pg.set_viewport_size({'width': 1440, 'height': 900})
        if not ev(pg, "$('pal').hidden"): key(pg, 'Escape')
        open_file(pg, 'view.ts'); time.sleep(.5); T = ev(pg, "THEMES.map(t => t[0])")
        if SH:
            os.makedirs(SH, exist_ok=True)
            for i, t in enumerate(T):
                theme(pg, i); box(pg); b = ev(pg, "(() => { const r = CMP.el.getBoundingClientRect(); return [r.left, r.top]; })()")
                c = {'x': max(0, b[0] - 150), 'y': max(0, b[1] - 60), 'width': 700, 'height': 420}; pg.screenshot(path=f'{SH}/{t}.png', clip=c)
                if t in ('маяк', 'пыль'):
                    down(pg, 9); time.sleep(.3); pg.screenshot(path=f'{SH}/{t}-mid.png', clip=c); down(pg, 4); time.sleep(.3); pg.screenshot(path=f'{SH}/{t}-end.png', clip=c)
            stop(srv); sys.exit()
        def look(note):
            for t in ('маяк', 'лёд', 'пыль', 'штукатурка'):
                theme(pg, T.index(t)); box(pg); n = [under(pg, 7), under(pg, 4)]
                top = ev(pg, "edBody.scrollTop"); y = row(pg, 0)['y']; ev(pg, "edBody.scrollTop = (CMP.ln - 1) * LH")
                wait(pg, f"!CMP.raf && Math.abs(CMP.el.querySelector('.cp-i').getBoundingClientRect().top - {y}) > LH", 'the box moved with the code', 8); time.sleep(.4); m = [under(pg, 7), under(pg, 4), under(pg, 1)]     # the word near the top: the code under the whole box is at its brightest
                if not os.environ.get('BEACON_QUIET'): print('      ', t, note, n, m)
                check(f'«{t}», {note}: the code under the last row and the fifth does not show (≤ 6 of 255)', max(n) <= 6, n)
                check(f'«{t}», {note}: nor the brightest code, under any row (≤ 12: the 6 % the ground lets through)', max(m) <= 12 and ev(pg, "CMP.open"), m); ev(pg, f"edBody.scrollTop = {top}"); time.sleep(.2)
        look('as is')
        def even(note):                                                       # D510: every row but the picked one has the same brightness
            o = ops_of(pg); c = ev(pg, "[...new Set([...CMP.el.querySelectorAll('.cp-i:not(.on)')].map(e => getComputedStyle(e).color))]")
            n = len(o); check(f'{note}: {n} rows, every one whole (opacity 1), one colour of letters, no mask', n >= 8 and o == [1] * n and len(c) == 1 and masked(pg) == 'none', [o, c, masked(pg)])
        for t in ('маяк', 'пыль'):
            theme(pg, T.index(t)); box(pg); even(f'«{t}», at the top')
            down(pg, 9); time.sleep(.3); even(f'«{t}», scrolled to the middle')
            down(pg, ev(pg, "CMP.items.length - 1 - CMP.i")); time.sleep(.3); even(f'«{t}», at the end')
            for _ in range(3): key(pg, 'ArrowUp', .06)
            time.sleep(.35); even(f'«{t}», at the end, the picked one not last')
        pg.add_style_tag(content=NOBLUR); look('no blur')
        check('console clean', not pg.errs, pg.errs)
    stop(srv); done('d507_look')
