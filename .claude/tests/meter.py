# П0: the frame meter (web/js/scene/meter.js) stays off by default; #fps or localStorage['beacon-fps'] = '1' shows its line; a sleeping scene says so.
#   frames on the software GPU of the tests can take ~1 s each while the page settles, so the measured line is waited for up to 20 s
#   python3 .claude/tests/meter.py
import pathlib
from beacon_test import *

URL = pathlib.Path(REPO, 'web', 'index.html').as_uri()
# counts requestAnimationFrame calls made from meter.js
RAF = "(() => { const r = window.requestAnimationFrame.bind(window); window.__mr = 0; window.requestAnimationFrame = f => { if (/meter\\.js/.test(new Error().stack || '')) __mr++; return r(f); }; })()"
STILL = ";(mm => { window.matchMedia = q => /reduced-motion/.test(q) ? { matches: true, media: q, addEventListener() {}, removeEventListener() {}, addListener() {}, removeListener() {} } : mm(q); })(window.matchMedia.bind(window))"
LINE = "(document.getElementById('fpsMeter') || {}).textContent || ''"
with browser() as br:
    pg = page(br, URL, init=RAF)
    waits(pg, "/Vela Sahar/.test($('ta').value)", 'the draft'); time.sleep(1.5)
    check('off by default: no meter line', ev(pg, "!document.getElementById('fpsMeter')"))
    check('off by default: the meter asks for no frames', ev(pg, "__mr") == 0, ev(pg, "__mr"))
    check('off by default: nothing in the console', not pg.errs, pg.errs); pg.context.close()

    pg = page(br, URL + '#fps', init=RAF)
    check('#fps: the line appears', waits(pg, "!!document.getElementById('fpsMeter')", 'meter line'))
    waits(pg, "/\\d+ к\\/с/.test(" + LINE + ")", 'a measured line', 20); s = ev(pg, LINE)
    check('#fps: frames per second and glScale in the line', bool(re.search(r'\d+ к/с', s)) and 'glScale' in s and 'p95' in s, s)
    check('#fps: the line takes no clicks and lays out nothing around it', ev(pg, "(e => !!e && (s => s.pointerEvents === 'none' && s.position === 'fixed' && s.contain.includes('strict'))(getComputedStyle(e)))(document.getElementById('fpsMeter'))"))
    check('#fps: nothing in the console', not pg.errs, pg.errs); pg.context.close()

    pg = page(br, URL, init="localStorage.setItem('beacon-fps', '1')")
    check('localStorage: the line appears', waits(pg, "!!document.getElementById('fpsMeter')", 'meter line'))
    waits(pg, "/\\d+ к\\/с/.test(" + LINE + ")", 'a measured line', 20); s = ev(pg, LINE)
    check('localStorage: frames per second and glScale in the line', bool(re.search(r'\d+ к/с', s)) and 'glScale' in s, s); pg.context.close()

    pg = page(br, URL + '#fps', init=STILL)
    check('reduced motion: the line appears', waits(pg, "!!document.getElementById('fpsMeter')", 'meter line'))
    time.sleep(2.5); s = ev(pg, LINE)
    check('reduced motion: the line says the scene sleeps', 'сцена спит' in s and 'glScale' in s, s)
    check('reduced motion: nothing in the console', not pg.errs, pg.errs); pg.context.close()
done('meter')
