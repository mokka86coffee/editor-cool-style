# D501: on the light themes the marks of the minimap (git: added, changed, removed; the beacons of errors and warnings) are bright, larger and have
# a dark outline (`html[data-light] #map` in css/scene/minimap.css); the dark themes keep the gutter's colours, the size and the glow. Checked on
# the screen's pixels (after the filter of css/scene/own.css) and on the circles the strip draws; themes change without a reload.
#   python3 .claude/tests/d501.py
from beacon_test import *
import math

BASE = []
for f in range(66):
    BASE += [f'export function step{f}(rows: Row[], limit = {f}) {{', '  const out: Row[] = [];', '  for (const row of rows) {',
             f'    if (row.size > limit && row.kind !== "part{f}") continue;', '    const key = `${row.path}:${row.line}`;', f'    out.push({{ ...row, key, weight: row.size * {f} + limit }});',
             '  }', f'  // keeps the order of the rows as they came from the server, step {f}', '  return out;', '}', '', f'const LIMIT_{f} = {f * 7};']
NEW = list(BASE)
# (what, line, how many): i added, c changed, d removed; the change at 500 also gets the flag of a removal next to it, in `scene`
for k, at, n in sorted([('i', 60, 14), ('i', 250, 2), ('i', 455, 1), ('i', 640, 9), ('c', 120, 8), ('c', 330, 1), ('c', 400, 2), ('c', 700, 12), ('d', 190, 6), ('d', 560, 2), ('c', 500, 1)], key=lambda e: -e[1]):
    if k == 'i': NEW[at:at] = [f'  const added{j} = readRow(rows, {j}); // new line of the change' for j in range(n)]
    elif k == 'd': del NEW[at:at + n]
    else:
        for j in range(at, at + n): NEW[j] = (NEW[j] or '  ') + ' // edited'
LIGHT = ['пыль', 'оригами', 'закат', 'штукатурка']

def scene(br, dpr=2):                                                        # a file of 800 lines with changes of every kind, an error and a warning
    d = project({'long.ts': '\n'.join(BASE) + '\n'}, git=True); open(os.path.join(d, 'long.ts'), 'w').write('\n'.join(NEW) + '\n')
    srv = start(build(), d, cwd=REPO, home=tempfile.mkdtemp(prefix='home-', dir=TMP))
    pg = page(type('B', (), {'new_context': lambda self, **k: br.new_context(**{**k, 'device_scale_factor': dpr})})(), srv.url); ready(pg)
    pg.set_viewport_size({'width': 1440, 'height': 900})
    if not ev(pg, "$('pal').hidden"): key(pg, 'Escape')
    open_file(pg, 'long.ts'); wait(pg, "mmap.shown && cur && cur.marks && cur.marks.some(Boolean)", 'the marks', 15); time.sleep(1)
    pg.evaluate("""() => { const m = cur.marks.slice(); let b = -1;
      for (let i = 0; i < m.length; i++) if (m[i] === 2 && !m[i - 1] && !m[i + 1] && Math.abs(i - 500) < Math.abs(b - 500)) b = i; m[b] |= 4; cur.marks = m; draw(); }""")
    pg.evaluate("""() => { const m = (line, sev) => ({ line, col: 1, endLine: line, endCol: 6, sev, msg: 'test', code: '1' });
      cur.dg = { text: ta.value, edit: -1, at: 0, by: null, ts: [m(520, 'error')], lint: [m(300, 'warn')] }; dgIndex(cur.dg); queueDraw(); }""")
    waits(pg, "!mapDgOld()", 'the beacons', 5); return srv, pg
def theme(pg, name, pause=1.2):
    ev(pg, f"setTheme(THEMES.findIndex(t => t[0] === {name!r}))"); time.sleep(pause); wait(pg, "mmap.col && !mmap.q && !mmap.t", 'the strip painted anew', 20)
def clip(pg, left=0): b = ev(pg, "(() => { const r = mapEl.getBoundingClientRect(); return [r.left, r.top, r.width, r.height]; })()"); return {'x': b[0] - left, 'y': b[1], 'width': b[2] + left, 'height': b[3]}
# the circles of one repaint: [fill or stroke, colour, radius, glow, line width]
ARCS = """() => { const cx = mapCx, out = []; let r = 0; cx.beginPath = function () { r = 0; CanvasRenderingContext2D.prototype.beginPath.call(this); }; cx.arc = function (x, y, R) { r = R; CanvasRenderingContext2D.prototype.arc.apply(this, arguments); };
  for (const k of ['fill', 'stroke']) cx[k] = function () { if (r) out.push([k, this[k + 'Style'], r, this.shadowBlur, this.lineWidth]); CanvasRenderingContext2D.prototype[k].call(this); };
  mapPaint(); delete cx.beginPath; delete cx.arc; delete cx.fill; delete cx.stroke; return { out, col: mmap.col, norm: (cx.fillStyle = mmap.col.add, cx.fillStyle) }; }"""
def arcs(pg): return pg.evaluate(ARCS)
def radius(a, h=None): return sorted({x[2] for x in a['out'] if x[0] == 'fill' and x[1] == (h or a['norm'])})
def png(pg): return pg.evaluate("mapCv.toDataURL()")
# the screen's colour at points of the strip (CSS px from its corner)
def screen(pg, pts):
    import base64
    b = base64.b64encode(pg.screenshot(clip=clip(pg))).decode()
    return pg.evaluate("""async ([b, pts]) => { const im = await createImageBitmap(new Blob([Uint8Array.from(atob(b), c => c.charCodeAt(0))])), c = new OffscreenCanvas(im.width, im.height), x = c.getContext('2d'); x.drawImage(im, 0, 0);
      const k = im.width / mapEl.getBoundingClientRect().width; return pts.map(([X, Y]) => [...x.getImageData(Math.floor(X * k), Math.floor(Y * k), 1, 1).data].slice(0, 3)); }""", [b, pts])
def at(pg, line): return ev(pg, f"[mapX({line}), mapY({line})]")
def core(pg, cls): return ev(pg, f"""(() => {{ const b = document.querySelector('#map .mdg.{cls}'), s = getComputedStyle(b, '::before');
  return {{ w: parseFloat(s.width) + (s.boxSizing === 'border-box' ? 0 : 2 * parseFloat(s.borderTopWidth)), c: s.borderTopColor, a: s.animationName, t: s.animationDuration, sh: s.boxShadow, bg: getComputedStyle(b).backgroundImage }}; }})()""")

if __name__ == '__main__':
    with browser() as br:
        srv, pg = scene(br); theme(pg, 'маяк')
        mk = ev(pg, "[...cur.marks].map((m, i) => [i, m]).filter(x => x[1])"); by = dict(mk)
        only = lambda f: next(i for i, m in mk if m == f and not by.get(i - 1) and not by.get(i + 1))
        add, chg = only(1), only(2); both = [i for i, m in mk if m & 3 and m & 12]
        check('the file has a line both changed and next to a removal', bool(both), mk[:40])
        dark, dpng, dcore = arcs(pg), png(pg), core(pg, 'error')
        check('«маяк»: the gutter\'s colours, radius 1.7, the glow, no outline', dark['col']['add'] == ev(pg, "mapMarkColours().add") and radius(dark) == [1.7] and any(x[3] == 9 for x in dark['out']) and not dark['col'].get('rim'), [dark['col'], radius(dark)])
        check('«маяк»: the beacon is 5 px with a glow, no outline', dcore['w'] == 5 and dcore['sh'] != 'none' and dcore['bg'] == 'none', dcore)
        for t in LIGHT:
            theme(pg, t); a = arcs(pg); xa, ya = at(pg, add); xc, yc = at(pg, chg)
            pa, pc, *edge = screen(pg, [[xa, ya], [xc, yc], *[[xa + R * math.cos(n * math.pi / 8), ya + R * math.sin(n * math.pi / 8)] for n in range(16) for R in (2.5, 2.8, 3.1, 3.4)]])
            rim = [min(sum(e) for e in edge[n * 4:n * 4 + 4]) for n in range(16)]
            check(f'«{t}»: an added line is green on the screen', pa[1] > pa[0] + 50 and pa[1] > pa[2] + 40 and pa[1] > 170, pa)
            check(f'«{t}»: a changed line is orange on the screen', pc[0] > pc[1] + 50 and pc[1] > pc[2] + 40 and pc[0] > 190, pc)
            check(f'«{t}»: a dark outline round the mark', sum(v < 400 for v in rim) >= 14, rim)
            check(f'«{t}»: the mark is larger than on «маяк», without a glow', min(radius(a)) >= 1.7 * 1.35 and all(x[3] == 0 for x in a['out']), [radius(a), max(x[3] for x in a['out'])])
            i = next((n for n, x in enumerate(a['out']) if x[0] == 'stroke'), 0)
            check(f'«{t}»: the ring of a changed line next to a removal has its own dark outline', i and a['out'][i][4] > 2 and a['out'][i + 1][0] == 'stroke' and a['out'][i + 1][4] == 1 and a['out'][i][2] == a['out'][i + 1][2], a['out'][i:i + 2])
            e, w = core(pg, 'error'), core(pg, 'warn')
            check(f'«{t}»: the beacons are 7 px, outlined, of two colours, and blink as before', e['w'] == w['w'] == 7 and e['c'] != w['c'] and 'gradient' in e['bg'] and e['sh'] == 'none' and (e['a'], e['t'], w['t']) == ('mdgBeat', '1.1s', '1.7s'), [e, w])
            n = ev(pg, "mmap.redraws"); time.sleep(2); check(f'«{t}»: 0 repaints in 2 s of rest', ev(pg, "mmap.redraws") == n, ev(pg, "mmap.redraws") - n)
        pg.emulate_media(reduced_motion='reduce'); r = ev(pg, "(() => { const s = getComputedStyle(document.querySelector('#map .mdg'), '::before'); return [s.animationName, s.backgroundColor]; })()")
        check('reduced motion on a light theme: the beacon is still and hollow', r == ['none', 'rgba(0, 0, 0, 0)'], r); pg.emulate_media(reduced_motion='no-preference')
        theme(pg, 'маяк'); check('back on «маяк» without a reload: the strip is the same to the pixel', png(pg) == dpng and arcs(pg)['col'] == dark['col'] and core(pg, 'error') == dcore)
        check('console clean', not pg.errs, pg.errs); stop(srv)
    done('d501')
