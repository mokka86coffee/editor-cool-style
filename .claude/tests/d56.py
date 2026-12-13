# D56: themes with reduced motion repaint the canvas; a shader that fails to build is built once and reported once.
#   python3 .claude/tests/d56.py        (the draft, web/index.html opened as a file)
import pathlib
from beacon_test import *

# counts of draws, compiles and warnings; BAD names the scene shaders that fail to compile (matter: its own switch)
HOOK = """(() => { window.__d = 0; window.__bare = 0; window.__comp = 0; window.__warn = 0; window.__bad = ''; let cur = null; const src = new WeakMap();
  const P = WebGLRenderingContext.prototype, up = (n, f) => { const o = P[n]; P[n] = function (...a) { return f.call(this, o, a); }; };
  up('useProgram', function (o, a) { cur = a[0]; return o.apply(this, a); });
  up('drawArrays', function (o, a) { __d++; if (!cur) __bare++; return o.apply(this, a); });
  up('shaderSource', function (o, a) { src.set(a[0], a[1]); return o.apply(this, a); });
  up('compileShader', function (o, a) { __comp++; return o.apply(this, a); });
  up('getShaderParameter', function (o, a) { const r = o.apply(this, a), s = src.get(a[0]) || ''; if (a[1] !== this.COMPILE_STATUS) return r;
    const isM = s.includes('OES_standard_derivatives'); return __bad === 'all' && !s.includes('attribute') ? false : __bad === 'scenes' && !isM && !s.includes('attribute') ? false : r; });
  const w = console.warn; console.warn = (...a) => { __warn++; };
})()"""
def open_page(br, bad='', still=False):
    pg = page(br, pathlib.Path(REPO, 'web', 'index.html').as_uri(), HOOK + ";window.__bad=%r" % bad)
    if still: pg.emulate_media(reduced_motion='reduce'); pg.reload()
    waits(pg, "document.body && getComputedStyle(document.body).opacity === '1'", 'the page'); time.sleep(.5); return pg
with browser() as br:
    pg = open_page(br, still=True); n = ev(pg, "__d"); pg.click('#themeBtn'); time.sleep(.4)
    check('reduced motion: a theme change draws the canvas again', ev(pg, "__d") > n, (n, ev(pg, "__d"))); pg.context.close()

    pg = open_page(br, bad='scenes'); pg.evaluate("localStorage.setItem('beacon-theme', 6)"); pg.reload(); time.sleep(.6)
    for _ in range(3): ev(pg, "setTheme(6); setTheme(7); setTheme(8)")
    c0 = ev(pg, "__comp"); ev(pg, "setTheme(6); setTheme(7); setTheme(8)")
    check('a scene shader that does not build is not built again on later changes', ev(pg, "__comp") == c0, (c0, ev(pg, "__comp")))
    check('and its failure is reported once per scene', ev(pg, "__warn") <= 3, ev(pg, "__warn")); pg.context.close()

    pg = open_page(br, bad='all'); time.sleep(.8); b = ev(pg, "__bare"); w = ev(pg, "__warn"); time.sleep(.8)
    check('main shader fails: nothing is drawn without a program', ev(pg, "__bare") == 0, ev(pg, "__bare"))
    check('main shader fails: the error is not written again', ev(pg, "__warn") == w and w <= 3 and not pg.errs, (w, ev(pg, "__warn"), pg.errs)); pg.context.close()
done('d56')
