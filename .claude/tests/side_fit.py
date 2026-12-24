# Р78: the fit of the menu on the left (sideFit, js/scene/sidenoise.js) runs once for a click on a row of the menu, not a second time from the
# widths and classes it has just fitted itself; a real change (the window, the code area, a row's own width, a row shown again) still runs it.
#   python3 .claude/tests/side_fit.py
from beacon_test import *

d = project({'n99.ts': 'const a = 1;\n' * 99}, git=True)
CLS = "[...document.querySelectorAll('#side > button, #side > .srow > button:first-child')].map(b => b.id + ':' + ['sn-t', 'sn-o', 'sn-n'].filter(c => b.classList.contains(c)).join(' ')).join('|')"
OVER = """(() => { const lim = $('ed').getBoundingClientRect().left - Math.max(12, GUT);
  return [...document.querySelectorAll('#side > button, #side > .srow')].filter(r => r.offsetParent && r.getBoundingClientRect().right > lim + .5
    && !(r.matches('.srow') ? r.querySelector('button') : r).classList.contains('sn-n')).map(r => r.id || r.firstElementChild.id); })()"""

BIN = build()
with browser() as br:
    srv = start(BIN, d, cwd=REPO, home=tempfile.mkdtemp(prefix='home-', dir=TMP))
    pg = page(br, srv.url); ready(pg); open_file(pg, 'n99.ts'); time.sleep(1)
    # five frames, not a time: on a busy machine a frame may take longer than any pause, and the fit runs on a frame
    def calm(): time.sleep(.1); pg.evaluate("async () => { for (let i = 0; i < 5; i++) await new Promise(requestAnimationFrame); }")
    def did(act):                                      # how many fits an action made, once they are over
        calm(); n = ev(pg, "sideFitRuns"); act(); calm(); return ev(pg, "sideFitRuns") - n
    def settled(what):                                 # a forced fit changes nothing: the rows already stand as a full fit puts them
        a = ev(pg, CLS); ev(pg, "sideFit()"); calm(); b = ev(pg, CLS); over = ev(pg, OVER)
        check(f'{what}: the rows stand as a full fit puts them, none past the edge', a == b and not over, [a, b, over])
    WIDE = "$('synBtn').getBoundingClientRect().width"
    seen = []
    for i in range(ev(pg, "SYN.length")):              # every palette once and back to the first
        w = ev(pg, WIDE); s = ev(pg, "synI"); n = did(lambda: pg.click('#synBtn')); seen.append([n, ev(pg, "synI") != s, ev(pg, WIDE) != w])
    check('a click on «синтаксис» changes the palette and the width of the row', all(s[1] for s in seen) and any(s[2] for s in seen), seen)
    check('… and runs the fit once', all(s[0] == 1 for s in seen), seen)
    settled('after the clicks')
    check('a narrower window runs the fit', did(lambda: resize(pg, 1000, 700)) >= 1); settled('a narrower window')
    check('a window under 860 px hides the rows', did(lambda: resize(pg, 800, 700)) >= 1 and ev(pg, "!$('mapBtn').offsetParent"))
    check('the rows shown again are fitted', did(lambda: resize(pg, 1000, 700)) >= 1); settled('the rows shown again')
    resize(pg, 1440, 900); calm(); settled('the window as it was')
    check('a row that grows by its style alone runs the fit', did(lambda: ev(pg, "void ($('mapBtn').style.letterSpacing = '9px')")) >= 1); settled('a wider row')
    check('… and one that shrinks back', did(lambda: ev(pg, "void ($('mapBtn').style.letterSpacing = '')")) >= 1); settled('the row as it was')
    check('the code area moved by its size runs the fit', did(lambda: ev(pg, "void ($('ed').style.width = ($('ed').offsetWidth - 40) + 'px')")) >= 1); ev(pg, "void ($('ed').style.width = '')"); calm()
    # the look: the text of a row, the font and the strip change together
    ev(pg, "(() => { const long = (l, f) => l.reduce((m, x, i) => String(f(x)).length > String(f(l[m])).length ? i : m, 0); setTheme(long(THEMES, t => t[0])); setSyn(SYN.length - 1); setFont(long(FONTS, f => f.name || f[0] || f)); })()"); calm(); settled('the longest names')
    for what, n in (('setTheme', 'THEMES.length'), ('setFont', 'FONTS.length'), ('setSyn', 'SYN.length'), ('setSize', 'SIZES.length')):
        for i in range(ev(pg, n)): ev(pg, f"{what}({i})"); calm(); settled(f'{what}({i})')
    check('at rest the fit does not run', did(lambda: time.sleep(1)) == 0)
    check('a clean console', not pg.errs, pg.errs)
    stop(srv)
done('side_fit')
