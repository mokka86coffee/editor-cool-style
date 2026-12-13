# D64: the fonts are Beacon's own (web/fonts, /fonts/<name>.woff2). With every outside host shut
# the page and the git screen still get JetBrains Mono, Cyrillic included, and nothing asks another host.
#   python3 .claude/tests/d64.py
from beacon_test import *

JB = '300 13px "JetBrains Mono"'
# Cyrillic measured in JetBrains Mono against two fallbacks of different widths: the same width
# in both means the fallback is never reached, so the glyphs come from the font itself
MEASURE = """() => { const c = document.createElement('canvas').getContext('2d'), s = 'Шрифт вшит: ёжик съел щи';
  const w = f => { c.font = '300 40px "JetBrains Mono", ' + f; return c.measureText(s).width; };
  return [w('serif'), w('monospace'), (c.font = '300 40px serif', c.measureText(s).width)]; }"""
FONTS = f"""async () => {{ await document.fonts.ready; await document.fonts.load('{JB}', 'Шрифт'); return document.fonts.check('{JB}', 'Шрифт'); }}"""

BIN = build()
with browser() as br:
    srv = start(BIN, project({'a.js': 'const a = 1;\n'}, git=True))
    pg = page(br, 'about:blank'); give(pg.context, srv.url)                     # the cookie first, so every request of the page is seen
    asked = []
    # prices and weather go out by design (README, «Что уходит в сеть»); a font or a style sheet never does
    pg.context.on('request', lambda r: not r.url.startswith(('http://127.0.0.1', 'file:', 'data:', 'blob:')) and (
        r.resource_type in ('font', 'stylesheet') or re.search(r'fonts\.(googleapis|gstatic)\.com|\.woff2?\b', r.url)) and asked.append(r.url))
    pg.goto(origin(srv.url) + '/'); ready(pg)
    check('the page loads with the outside network shut and has JetBrains Mono (Cyrillic too)', pg.evaluate(FONTS), pg.errs)

    gp = pg.context.new_page(); gp.goto(origin(srv.url) + '/git')            # the git screen's own document, as the frame gets it
    check('the git screen has JetBrains Mono too', 'beacon-close-git' in gp.content() and gp.evaluate(FONTS), gp.url); gp.close()

    a, b, fallback = pg.evaluate(MEASURE)
    check('a Cyrillic string is measured in JetBrains Mono, not in a fallback', abs(a - b) < .01 and abs(a - fallback) > 1, [a, b, fallback])

    loaded = pg.evaluate("[...document.fonts].filter(f => f.status === 'loaded').map(f => f.family)")
    check('the fonts came from /fonts/ of this server', any('JetBrains' in f for f in loaded) and pg.evaluate(
        "performance.getEntriesByType('resource').filter(e => /\\.woff2$/.test(e.name)).every(e => e.name.startsWith(location.origin + '/fonts/'))"), loaded)

    check('no font or style sheet was asked of an outside host', not asked, asked[:5])
stop(srv); done('d64')
