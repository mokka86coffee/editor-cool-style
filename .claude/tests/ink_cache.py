"""web/js/editor/diag-ring.js (dgInkArt): the dark spot of the errors and that of the tree of functions are kept apart:
showing them by turns does not count either of them anew (О8 of the plan of 26.12). The counter: spots counted (createImageData).
D502: the spot of the tree has a rim along its torn edge, light on the dark themes, white before the inversion of the layer (a shade on the screen) on the light ones; inside it
keeps the tone; the rim is a thin faint line, no wide band, and without it the spot has the silhouette of that of the errors to a pixel; it is not cut by the side of the picture; the spot of the errors is the same to a pixel (ERR_SUM: taken before the rim)."""
from beacon_test import *

SRC = ''.join(f'export function f{i}(a: number) {{\n  return a + {i};\n}}\n' for i in range(5))
TURNS = """() => { window.__n = 0; const f = CanvasRenderingContext2D.prototype.createImageData;
  CanvasRenderingContext2D.prototype.createImageData = function (...a) { __n++; return f.apply(this, a); };
  const err = () => dgShade([[-300, 100, 500, 300], [-300, 310, 700, 420]]), url = h => h.slice(h.indexOf('url('));
  const tree = () => { const was = $('rpShade'); if (was) was.remove(); rpPlace(); return $('rpShade').style.backgroundImage; };
  const t = [], e = []; for (let i = 0; i < 3; i++) { t.push(tree()); e.push(url(err())); }
  const n = __n; DG_INK.kept = {};
  return { n, same: new Set(t).size === 1 && new Set(e).size === 1, two: t[0] !== e[0], fresh: url(err()) === e[0] && tree() === t[0] }; }"""

ERR_SUM = 4055933149
# the share of the rim's colour in a point: the picture laid over its own tone is tone + (L - tone) * share
RIM = """async () => { const read = async src => { const i = new Image(); i.src = src; await i.decode(); const c = document.createElement('canvas'); c.width = i.width; c.height = i.height;
    const g = c.getContext('2d', { willReadFrequently: true }); g.drawImage(i, 0, 0); return [i.width, i.height, g.getImageData(0, 0, i.width, i.height).data]; };
  const box = [[-300, 30, 300, 500]], reach = { x: 100, y: 140, up: 40 }, tone = [20, 24, 30], light = document.documentElement.hasAttribute('data-light');
  const L = light ? 255 : 235, [W, H, d] = await read(dgInkArt(box, reach, 1440, 1350, [tone]).src), at = (i, j) => (j * W + i) * 4; let top = 0, low = 0, side = 0;
  for (let k = 0; k < d.length; k += 4) { const a = d[k + 3] / 255, v = (d[k + 2] - tone[2]) * a / (L - tone[2]); if (a > .3) { top = Math.max(top, v); low = Math.min(low, v); } }
  for (let j = 0; j < H; j++) side = Math.max(side, d[at(W - 1, j) + 3]); for (let i = 0; i < W; i++) side = Math.max(side, d[at(i, H - 1) + 3]);
  // the width of the rim on the screen, px: at a point of it the shorter of its runs along and across; a point of the picture is up to 3 px (dgInkArt: 2, dgShade: 1.5 times)
  const v = new Float32Array(W * H).map((_, q) => (d[q * 4 + 2] - tone[2]) * d[q * 4 + 3] / 255 / (L - tone[2])), on = q => v[q] >= .01, wide = [];
  const run = (q, s, n, at) => { let k = 1; for (let p = 1; p <= at && on(q - p * s); p++) k++; for (let p = 1; p < n - at && on(q + p * s); p++) k++; return k; };
  for (let q = 0; q < v.length; q++) if (on(q)) wide.push(3 * Math.min(run(q, 1, W, q % W), run(q, W, H, Math.floor(q / W)))); wide.sort((a, b) => a - b);
  const k = at(60, 100), [, , e] = await read(dgInkArt(box, reach, 1440, 1350).src); let sum = 7; for (const v of e) sum = (sum * 31 + v) >>> 0;
  // the silhouette: with the rim off the density is that of the spot of the errors, whose sum is known
  const R = DG_INK.rim[light ? 'light' : 'dark'], was = R[1]; R[1] = 0; const [, , o] = await read(dgInkArt(box, reach, 1440, 1350, [tone]).src); R[1] = was; let form = 0; for (let k = 3; k < o.length; k += 4) if (o[k] !== e[k]) form++;
  const m = $('rpShade').style.backgroundImage, [, , s] = await read(m.slice(5, -2)), most = Math.max(...RP.tone.map(c => c[2])); let own = 0; for (let k = 0; k < s.length; k += 4) if (s[k + 3] > 77) own = Math.max(own, s[k + 2] - most);
  return { light, inv: getComputedStyle(rpLayer).filter.includes('invert'), top: +top.toFixed(3), low: +low.toFixed(3), side, inner: [...d.slice(k, k + 4)], sum, own, form, mid: wide[wide.length >> 1], most: wide[Math.floor(wide.length * .95)], part: +(wide.length / v.length).toFixed(3) }; }"""

srv = start(build(), project({'a.ts': SRC}), cwd=REPO)
try:
    with browser() as br:
        pg = page(br, srv.url); ready(pg)
        open_file(pg, 'a.ts'); time.sleep(.4)
        key(pg, 'Alt+s', .8)
        check('the tree is open', pg.evaluate("() => !!$('rpShade')"))
        pg.evaluate("() => { DG_INK.kept = {}; }")
        r = pg.evaluate(TURNS)
        check('tree / errors by turns, 3 times each: 2 spots counted', r['n'] == 2, r['n'])
        check('every turn gives the same picture, the two differ', r['same'] and r['two'], r)
        check('the kept pictures are those counted anew', r['fresh'], r)
        for name, lo, hi in (('маяк', .02, .04), ('пыль', .025, .05)):
            pg.evaluate("n => { setTheme(THEMES.findIndex(t => t[0] === n)); draw(); }", name); time.sleep(.3); r = pg.evaluate(RIM)
            check(f'{name}: the rim of the tree has its strength, {"a shade" if r["light"] else "light"} on the screen', lo <= r['top'] <= hi and r['low'] > -.02 and r['own'] > 3 and r['light'] == r['inv'] == (name == 'пыль'), r)
            check(f'{name}: the rim is a thin line, no wide band: 6 px of the screen, nowhere much over 8', 0 < r['mid'] <= 6 and r['most'] <= 9, [r['mid'], r['most'], r['part']])
            check(f'{name}: the silhouette under the rim is that of the spot of the errors to a pixel', r['form'] == 0, r['form'])
            check(f'{name}: inside the tone is as it was', r['inner'] == [20, 24, 30, 245], r['inner'])
            check(f'{name}: the rim is not cut by the side of the picture', r['side'] <= 3, r['side'])
            check(f'{name}: the spot of the errors is the same to a pixel', r['sum'] == ERR_SUM, r['sum'])
        n = pg.evaluate('__n'); time.sleep(2); check('2 s at rest: no spot counted', pg.evaluate('__n') == n)
        pg.evaluate('() => { edBody.scrollTop = 40; }'); time.sleep(.3); check('a scroll: no spot counted', pg.evaluate('__n') == n)
        pg.evaluate("$('themeBtn').click()"); time.sleep(.4); check('another theme: one spot counted', pg.evaluate('__n') == n + 1, pg.evaluate('__n') - n)
        check('no errors on the page', not pg.errs, pg.errs)
finally: stop(srv)
done('ink_cache')
