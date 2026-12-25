# The function tree without a plate: the soft dark under the names (#railVeil) and the golden rain behind them (#railRain), js/editor/rail-panel.js.
# By counters: a frame of the rain is at most 138 drawImage and one clearRect, no gradients; the rain stands in every state where it is off (the panel
# hidden, git, the whole window, «эффекты: выключено», reduced motion, a narrow window, a .md file) and comes back; the dark is painted again only for
# a new list, a new size or a scroll, at most once a frame; no frames of its own while the scene's loop runs; a key reads no layout for it.
# The mouse goes through both canvases: a click, a hover and the wheel reach the tree.
#   python3 .claude/tests/rail_rain.py
from beacon_test import *
import beacon_test; beacon_test.HL_OFF = False

PROBE = open(os.path.join(os.path.dirname(os.path.abspath(__file__)), 'meter', 'probe.js'), encoding='utf-8').read()
COUNT = """;(() => { const C = window.__c = { grad: 0, rain: {}, reads: [] }, P = CanvasRenderingContext2D.prototype, id = c => c.canvas && c.canvas.id;
  for (const k of ['createLinearGradient', 'createRadialGradient']) { const f = P[k]; P[k] = function () { if (/\\brp[A-Z]/.test(new Error().stack)) C.grad++; return f.apply(this, arguments); }; }
  for (const k of ['drawImage', 'clearRect', 'fill', 'stroke', 'fillRect']) { const f = P[k]; P[k] = function () { if (id(this) === 'railRain') C.rain[k] = (C.rain[k] || 0) + 1; return f.apply(this, arguments); }; }
  const note = k => { const s = new Error().stack; const m = s.match(/\\brp[A-Z]\\w*/g); if (m) C.reads.push(k + ' ' + m.join('<')); };
  for (const [o, k] of [[Element.prototype, 'getBoundingClientRect'], [Range.prototype, 'getBoundingClientRect']]) { const f = o[k]; o[k] = function () { note(k); return f.apply(this, arguments); }; }
  for (const [o, k] of [[HTMLElement.prototype, 'offsetWidth'], [HTMLElement.prototype, 'offsetHeight'], [Element.prototype, 'clientHeight'], [Element.prototype, 'clientWidth']]) { const d = Object.getOwnPropertyDescriptor(o, k);
    Object.defineProperty(o, k, { configurable: true, get() { note(k); return d.get.call(this); } }); }
})();"""
def src(n): return ''.join(f'function g{i}(x) {{\n  return x + {i};\n}}\n' for i in range(n))
FRAMES = """async n => { const d0 = RP.rainDraws, v0 = RP.veils; __c.grad = 0; __c.rain = {}; __m.take(); for (let i = 0; i < n; i++) await new Promise(requestAnimationFrame);
  const own = Object.entries(__m.take().raf).filter(e => e[0].includes('rail-panel')).reduce((s, e) => s + e[1], 0); return { draws: RP.rainDraws - d0, veils: RP.veils - v0, grad: __c.grad, own, ...__c.rain }; }"""
def frames(pg, n=60): return pg.evaluate(FRAMES, n)
def rest(pg): pg.evaluate("async () => { for (let i = 0; i < 6; i++) await new Promise(requestAnimationFrame); }")
def off(pg, what, veil=True, dark='railShade'):                               # dark: the still canvas of this view, #railVeil in the whole window only
    rest(pg); f = frames(pg, 30); check(f'{what}: no rain, nothing painted', f['draws'] == 0 and f.get('drawImage', 0) == 0 and f['veils'] == 0 and f['own'] == 0, f)
    if veil: check(f'{what}: the dark stays, the rain is not seen', ev(pg, "INK($('" + dark + "')) > 100 && getComputedStyle($('" + dark + "')).display !== 'none' && (!$('railRain') || getComputedStyle($('railRain')).display === 'none')"))
def on(pg, what): rest(pg); f = frames(pg, 20); check(f'{what}: the rain goes', f['draws'] >= 18 and ev(pg, "getComputedStyle($('railRain')).display !== 'none'"), f)
INK = ";window.INK = c => { const d = c.getContext('2d').getImageData(0, 0, c.width, c.height).data; let m = 0; for (let i = 3; i < d.length; i += 4) if (d[i] > m) m = d[i]; return m; };"
# the largest alpha on the outer border of a canvas: 0…255
RIM = "(c => { const w = c.width, h = c.height, d = c.getContext('2d').getImageData(0, 0, w, h).data; let m = 0; for (let x = 0; x < w; x++) m = Math.max(m, d[x * 4 + 3], d[((h - 1) * w + x) * 4 + 3]); for (let y = 0; y < h; y++) m = Math.max(m, d[y * w * 4 + 3], d[(y * w + w - 1) * 4 + 3]); return m; })"

# the alpha of the shade (0…255) along the middle of each whole row: the least one under a name, the largest one 100px and more right of its end and of its neighbours', the largest step per css px
SHADE = """(() => { const c = $('railShade'); if (!c) return null; const w = c.width, d = c.getContext('2d').getImageData(0, 0, w, c.height).data, k = w / c.offsetWidth, b = c.getBoundingClientRect(), L = $('railList').getBoundingClientRect(), X = $('railRows').getBoundingClientRect().left;
  let name = 255, free = 0, step = 0; const end = Math.max(...RP.ends);
  for (const r of RP.rows) { const q = r.getBoundingClientRect(); if (q.top < L.top || q.bottom > L.bottom) continue; const y = Math.round((q.top + 9 - b.top) * k), at = x => d[(y * w + Math.round((x - b.left) * k)) * 4 + 3];
    const a = r.firstChild.getBoundingClientRect().left, e = X + end; for (let x = a; x < X + RP.ends[+r.dataset.i]; x += 2) name = Math.min(name, at(x)); for (let x = e + 100; x < b.right - 2; x += 2) free = Math.max(free, at(x)); for (let x = b.left + 2; x < b.right - 4; x += 2) step = Math.max(step, Math.abs(at(x + 2) - at(x)) / 2); }
  return { name, free, step, rim: """ + RIM + """(c) }; })()"""

with browser() as br:
    srv = start(build(), project({'f3.ts': src(3), 'f11.ts': src(11), 'f80.ts': src(80), 'notes.md': '# n\n'}, git=True), cwd=REPO)
    pg = page(br, srv.url, init=PROBE + COUNT + INK); ready(pg); ev(pg, "setEdH(0)")
    for v, name in ((0, 'first view'), (1, 'second view')):
        ev(pg, f"setEdH({v})")
        for n in (3, 11, 80):
            open_file(pg, f'f{n}.ts'); wait(pg, f"RP.rows.length === {n}", 'rows'); rest(pg); f = frames(pg); print(f'   {name}, {n} functions, 60 frames:', f)
            k = max(1, f['draws']); check(f'{name}, {n}: every frame paints the rain', f['draws'] >= 58, f)
            check(f'{name}, {n}: at most 138 drawImage and one clearRect a frame, nothing else, no gradients', 40 * k < f.get('drawImage', 0) <= 138 * k and f.get('clearRect') == k and not (f['grad'] or f.get('fill') or f.get('stroke') or f.get('fillRect')), f)
            check(f'{name}, {n}: the dark stands, no frames of our own', f['veils'] == 0 and f['own'] == 0, f)
            check(f'{name}, {n}: the dark has no edge', ev(pg, RIM + "($('railShade'))") <= 5 and ev(pg, "INK($('railShade'))") > 120, ev(pg, RIM + "($('railShade'))"))
            check(f'{name}, {n}: the rain has no edge', ev(pg, RIM + "($('railRain'))") <= 8, ev(pg, RIM + "($('railRain'))"))
    # the shade: over the rain, under the names; the rain is quiet at the names and the same as before right of them
    ev(pg, "setEdH(0)"); open_file(pg, 'f11.ts'); wait(pg, "RP.rows.length === 11", 'rows'); rest(pg)
    sh = ev(pg, SHADE); check('the shade: about half and more at every name, nothing on the free space on the right, soft between, no edge', sh and sh['name'] >= 120 and sh['free'] <= 8 and sh['step'] <= 12 and sh['rim'] <= 5, sh)
    open_file(pg, 'f80.ts'); wait(pg, "RP.rows.length === 80", 'rows'); rest(pg)
    # the places of the canvases and of the list have one source, the numbers in rail-panel.js: the css has none, the page follows them
    css = re.sub(r'/\*.*?\*/', '', open(os.path.join(REPO, 'web/css/editor/rail-panel.css')).read(), flags=re.S)
    own = [r for r in re.findall(r'(?:#railVeil|#railShade|#railRain)[^{}]*\{[^}]*\}', css) if re.search(r'[{;\s](?:left|top)\s*:', r)]
    check('the css has no places of the canvases of its own', not own, own)
    at = ev(pg, "['railVeil', 'railShade', 'railRain', 'railList'].map(i => i === 'railList' ? [$(i).offsetLeft + parseFloat($(i).style.paddingLeft), $(i).offsetTop] : [parseFloat($(i).style.left), parseFloat($(i).style.top)])")   # by the style: #railVeil is not laid out in this view
    check('the canvases and the list stand where the numbers say', at == ev(pg, "[[-RP_VM, -RP_VM], [-RP_VM, -RP_VM], [-RR.SIDE, RP.TOP - RR.UP], [RP.LEFT, RP.TOP]]") == [[-120, -120], [-120, -120], [-40, -195], [11, 35]], at)
    check('the rain is behind the names and over the dark; the canvases let the mouse through', ev(pg, "[...$('rail').children].map(e => e.id).join() === 'railVeil,railRain,railShade,railList' && ['railVeil', 'railRain', 'railShade'].every(i => getComputedStyle($(i)).pointerEvents === 'none')"))
    # the mouse
    ev(pg, "setEdH(0)"); rest(pg); ev(pg, "$('railList').scrollTop = 0"); rest(pg)
    check('a point of a row is the row', ev(pg, "(r => !!document.elementFromPoint(r.left + 6, r.top + 6).closest('.rp-it'))(RP.rows[2].firstChild.getBoundingClientRect())"))
    pg.click('#railRows .rp-it:nth-child(4) .nm'); check('a click goes to the function', waits(pg, "lineAt(ta.selectionStart) === RAIL.list[3].a", 'goto'))
    box = ev(pg, "(r => [r.left + 6, r.top + 6])(RP.rows[1].firstChild.getBoundingClientRect())"); pg.mouse.move(*box)
    check('a hover lights the name', waits(pg, "getComputedStyle(document.querySelector('.rp-it:hover .nm')).color === 'rgb(255, 255, 255)'", 'hover', 3), ev(pg, "(e => e ? [e.className, e.dataset.i, getComputedStyle(e.firstChild).color] : 'none')(document.querySelector('.rp-it:hover'))"))
    v0, r0 = ev(pg, "RP.veils"), ev(pg, "$('railRain').getBoundingClientRect().top"); n0 = pg.evaluate("() => { window.__n = 0; const f = () => { __n++; window.__r = requestAnimationFrame(f); }; f(); }")
    AIM = "(() => { const l = $('railList').getBoundingClientRect(), r = RP.rows.find(q => q.getBoundingClientRect().top > l.top + 60).firstChild.getBoundingClientRect(); return [r.left + 6, r.top + 6]; })()"
    for _ in range(5): pg.mouse.move(*ev(pg, AIM)); pg.mouse.wheel(0, 60); time.sleep(.05)                  # onto a name each time: the wheel is taken by the names only
    rest(pg); dv, nf = ev(pg, "RP.veils") - v0, pg.evaluate("() => { cancelAnimationFrame(__r); return __n; }")
    check('the wheel scrolls the list: the dark follows, at most once a frame; the rain stays', ev(pg, "$('railList').scrollTop") > 100 and 1 <= dv <= nf and ev(pg, "$('railRain').getBoundingClientRect().top") == r0, [dv, nf])
    # the key: nothing read, the dark not painted; the name of a function: read in a frame only
    ev(pg, "ta.focus(); ta.setSelectionRange(starts[1] + 4, starts[1] + 4); draw()"); time.sleep(.6); ev(pg, "__c.reads.length = 0"); v0, b0 = ev(pg, "RP.veils"), ev(pg, "RP.builds")
    pg.keyboard.type('abcdef', delay=30); pg.keyboard.press('Enter'); time.sleep(.8)
    check('typing in a body: no layout read by the panel, the dark not painted', ev(pg, "__c.reads.length") == 0 and ev(pg, "RP.veils") == v0 and ev(pg, "RP.builds") == b0, ev(pg, "__c.reads.slice(0, 3)"))
    ev(pg, "ta.setSelectionRange(10, 10); draw()"); time.sleep(.6); ev(pg, "__c.reads.length = 0"); v0 = ev(pg, "RP.veils"); b0 = ev(pg, "RP.builds"); pg.keyboard.type('z'); wait(pg, f"RP.builds > {b0}", 'a new name'); rest(pg)
    check('typing in a name: the layout read only in the frame of the dark', ev(pg, "__c.reads.length > 0 && __c.reads.every(s => /rpVeilPaint/.test(s) && !/rpSync|rpBuild|rpMark/.test(s))"), ev(pg, "__c.reads.filter(s => !/rpVeilPaint/.test(s) || /rpSync|rpBuild|rpMark/.test(s)).slice(0, 3)"))
    check('typing in a name: the dark once per new list', ev(pg, "RP.veils") - v0 == ev(pg, "RP.builds") - b0, [ev(pg, "RP.veils") - v0, ev(pg, "RP.builds") - b0])
    # every state without the rain
    pg.keyboard.press('Alt+e'); wait(pg, "$('rail').hidden", 'hidden'); off(pg, 'Alt+E', False); pg.keyboard.press('Alt+e'); on(pg, 'Alt+E again')
    ev(pg, "gitToggle(true)"); off(pg, 'git', False); ev(pg, "gitToggle(false)"); on(pg, 'git closed')
    ev(pg, "setEdH(2)"); off(pg, 'the whole window', dark='railVeil')
    pg.evaluate("__m.take()"); v0 = ev(pg, "RP.veils"); open_file(pg, 'f11.ts'); wait(pg, "RP.rows.length === 11", 'rows'); time.sleep(.4)
    own = sum(n for k, n in pg.evaluate("__m.take()")['raf'].items() if 'rail-panel' in k); check('the whole window, another list: one frame of our own at most, the dark once', own <= 1 and ev(pg, "RP.veils") - v0 == 1, [own, ev(pg, "RP.veils") - v0])
    ev(pg, "setEdH(0)"); on(pg, 'back from the whole window')
    ev(pg, "fxSet(2)"); off(pg, '«эффекты: выключено»')
    v0 = ev(pg, "RP.veils"); open_file(pg, 'f80.ts'); wait(pg, "RP.rows.length === 80", 'rows'); rest(pg); check('«эффекты: выключено», another list: the dark is new', ev(pg, "RP.veils") > v0)
    ev(pg, "fxSet(1)"); on(pg, '«только искры»'); ev(pg, "fxSet(0)")
    pg.set_viewport_size({'width': 850, 'height': 900}); time.sleep(.5); off(pg, 'a window of 850px', False); pg.set_viewport_size({'width': 1440, 'height': 900}); time.sleep(.5); on(pg, 'wide again')
    open_file(pg, 'notes.md'); wait(pg, "$('rail').hidden", 'md'); off(pg, 'a .md file', False); open_file(pg, 'f11.ts'); on(pg, 'a .ts file again')
    pg.emulate_media(reduced_motion='reduce'); pg.reload(); ready(pg); open_file(pg, 'f11.ts'); wait(pg, "RP.rows.length === 11", 'rows'); time.sleep(.5); off(pg, 'reduced motion')
    check('reduced motion: the rain canvas is not even made', ev(pg, "!$('railRain')"))
    pg.evaluate("__m.take()"); v0 = ev(pg, "RP.veils"); open_file(pg, 'f3.ts'); wait(pg, "RP.rows.length === 3", 'rows'); time.sleep(.4)
    own = sum(n for k, n in pg.evaluate("__m.take()")['raf'].items() if 'rail-panel' in k); check('reduced motion, another list: one frame of our own at most, the dark once', own <= 1 and ev(pg, "RP.veils") - v0 == 1, [own, ev(pg, "RP.veils") - v0])
    check('no console errors', not pg.errs, pg.errs)
    pg.context.close()
done('rail_rain')
