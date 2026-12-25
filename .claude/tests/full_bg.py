# D346: the ground of the whole-window code (html.edfull, css/editor/code.css) has the tone of the theme (THEMES[i][8], scenes.js; set by setTheme): it differs
# between any two themes, keeps the hue of the theme's own tone, is nowhere lighter than the old ground (so the code reads no worse), and the spot under the tree of functions follows it.
#   python3 .claude/tests/full_bg.py        (FULL_SHOTS=<folder>: a screenshot of each theme)
import colorsys
from beacon_test import *

OLD = [(5, 8, 13), (11, 20, 32), (11, 31, 34)]                                 # the old ground: the colour and the two glows
def lum(c): return sum(w * (v / 12.92 if v <= .04045 else ((v + .055) / 1.055) ** 2.4) for w, v in zip((.2126, .7152, .0722), [x / 255 for x in c]))
def hue(c): return colorsys.rgb_to_hsv(*[x / 255 for x in c])[0] * 360
def far(a, b): return abs((a - b + 180) % 360 - 180)
def rgb(s): return tuple(int(x) for x in re.findall(r'\d+', s)[:3])
def ground(pg):                                                                # the computed colour and the first stop of the two glows
    c, im = ev(pg, "(s => [s.backgroundColor, s.backgroundImage])(getComputedStyle($('ed')))")
    return [rgb(c)] + [rgb(x) for x in re.findall(r'rgb\([^)]*\)(?= 0%)', im)]

d = project({'a.ts': '\n'.join(f'export function f{i}(a: number) {{ return a * {i}; }} // line {i}' for i in range(80)) + '\n'})
BIN = build()
with browser() as br:
    srv = start(BIN, d); pg = page(br, srv.url); ready(pg); open_file(pg, 'a.ts')
    ev(pg, "setEdH(EDH.length)"); wait(pg, "document.documentElement.classList.contains('edfull')", 'the whole window')
    names = ev(pg, 'THEMES.map(t => t[0])'); got = {}
    for i, n in enumerate(names):
        ev(pg, f'setTheme({i})'); got[n] = ground(pg)
        if os.environ.get('FULL_SHOTS'): time.sleep(.4); pg.screenshot(path=os.path.join(os.environ['FULL_SHOTS'], f'full-{i}.png'))
    print({n: g for n, g in got.items()})
    check('every theme: a colour and two glows', all(len(g) == 3 for g in got.values()), got)
    same = [(a, b) for k, a in enumerate(names) for b in names[k + 1:] if max(abs(x - y) for x, y in zip(got[a][1], got[b][1])) < 2]
    check('no two themes have the same ground', not same, same)
    lit = [(n, g) for n, g in got.items() if any(lum(c) > lum(o) * 1.001 for c, o in zip(g, OLD))]
    check('nowhere lighter than the old ground: the contrast of the code is no lower', not lit, lit)
    # the source of the hue: the measured tone of the scene, or the accent (--hot) where the scene is the common matter
    src = ev(pg, "THEMES.map(t => TONES[t[0]] ? t[7][1] : t[1].match(/\\w\\w/g).map(h => parseInt(h, 16)))")
    off = [(n, round(hue(got[n][1])), round(hue(s))) for n, s in zip(names, src) if far(hue(got[n][1]), hue(s)) > 25]
    check("the hue is the theme's own", not off, off)
    ev(pg, "setTheme(1)"); check('the spot under the tree takes the same ground, the same array each time', ev(pg, "themeTone() === THEMES[1][8] && themeTone() === themeTone()") and tuple(ev(pg, "themeTone()[0]")) == ground(pg)[0])
    pg.reload(); ready(pg); check('a reload keeps the ground of the theme', ev(pg, 'edFull') and ground(pg) == got[names[1]], ground(pg))
    stop(srv)
done('full_bg')
