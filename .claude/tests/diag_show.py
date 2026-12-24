# Errors at rest (js/editor/diag-show.js): the place marked as before (spots.css), a small still ring with the count under the lower left corner of the code,
# and on hover of a place — an oval round the word, a thread to the ring with the count, the full text left of the code. Nothing moves the page,
# nothing asks for frames, nothing takes the mouse from the code. No tsserver: the answers are put into cur.dg by hand.
#   python3 .claude/tests/diag_show.py        (DIAG_SHOT=<dir>: diag-show-rest.png, diag-show-hover.png)
from beacon_test import *
import base64

SRC = """import { useMemo, useRef } from 'react';
import { GridView, AutoSize, Size } from './grid';

type Props = { rows: Row[]; columnCount: number };

// таблица рисует только то, что видно
export function Table({ rows, columnCount }: Props) {
  const grid = useRef<GridView>(null);

  if (rows.length === 0) {
    return <Empty text="пока пусто" />;
  }

  return (
    <AutoSize>
      {({ width }: Size) => (
        <GridView
          ref={grid}
          rows={rows}
          width={width || 0}
          columnCount={columnCounthh}
        />
      )}
    </AutoSize>
  );
}
"""
TS = """[{ line: 15, col: 6, endLine: 15, endCol: 14, sev: 'error', code: '2769', msg: "No overload matches this call.\\nThis JSX tag's 'children' prop expects a single child of type '(size: Size) => ReactNode', but multiple children were provided." },
  { line: 17, col: 10, endLine: 17, endCol: 18, sev: 'error', code: '2740', msg: "Type '{ rows: Row[]; width: number; columnCount: any; }' is missing the following properties from type 'GridViewProps': columnWidth, rowHeight, offset, onScroll, and 2 more." },
  { line: 21, col: 24, endLine: 21, endCol: 37, sev: 'error', code: '2552', msg: "Cannot find name 'columnCounthh'. Did you mean 'columnCount'?" }]"""
LINT = "[{ line: 1, col: 10, endLine: 1, endCol: 17, sev: 'warn', code: 'no-unused-vars', msg: \"'useMemo' is defined but never used.\" }]"
PUT = "([ts, lint]) => { cur.dg = { text: ta.value, mtime: 0, ts, lint, edit: -1, at: 0, by: null }; dgIndex(cur.dg); draw(); }"
WATCH = """() => { const raf = window.requestAnimationFrame; window.__raf = 0; window.__dom = []; window.__cls = 0;
  window.requestAnimationFrame = cb => { if (/diag-[a-z]+\\.js/.test(new Error().stack)) __raf++; return raf.call(window, cb); };
  new MutationObserver(l => { for (const m of l) if (m.target.closest && m.target.closest('#dgShow, #dgDot') || [...m.addedNodes, ...m.removedNodes].some(n => /^dg(Show|Dot)$/.test(n.id))) __dom.push(m.type + ' ' + (m.target.id || m.target.className)); })
    .observe(document.body, { subtree: true, childList: true, attributes: true, characterData: true });
  new MutationObserver(l => { __cls += l.length; }).observe(document.documentElement, { attributes: true, attributeFilter: ['class'] }); }"""
WORD = "n => { const r = hl.children[n - 1 - hlTop].querySelector('.sp-u, .sp-line').getBoundingClientRect(); return [r.left, r.top, r.right, r.bottom]; }"
BOX = "s => { const e = document.querySelector(s); if (!e) return null; const r = e.getBoundingClientRect(); return [r.left, r.top, r.right, r.bottom]; }"
NEAR = "() => ['#ed', '.ed-body', '#hl', '#ta', '#nums', '#side', '#tag', '#rail', '#ring'].concat([...hl.children].map((_, i) => `#hl > :nth-child(${i + 1})`)).map(s => { const e = document.querySelector(s); if (!e) return 0; const r = e.getBoundingClientRect(); return [r.left, r.top, r.width, r.height].map(x => x.toFixed(1)).join(); }).join(' ')"
SEEN = "() => { const s = document.getElementById('dgShow'), f = document.getElementById('dgFull'); return !!(s && f && document.querySelector('.dg-ov') && document.documentElement.classList.contains('dg-peek') && +getComputedStyle(s).opacity > .95 && s.getAnimations({ subtree: true }).every(a => a.playState !== 'running' || a.effect.getTiming().iterations === Infinity)); }"
GONE = "!document.documentElement.classList.contains('dg-peek') && !document.querySelector('.dg-ov') && !document.getElementById('dgFull')"
# the time inside the page, from the mouse event to the frame where the picture stands complete
TIMER = "() => { window.__t = null; window.__in = 0; ta.addEventListener('mousemove', () => { const t0 = performance.now(), go = () => { if (!window.__in && document.getElementById('dgFull')) __in = performance.now() - t0; if ((" + SEEN + ")()) __t = performance.now() - t0; else if (performance.now() - t0 < 3000) setTimeout(go, 4); }; go(); }, { once: true }); }"
CLIP = """() => { const r = dgDot.getBoundingClientRect(), c = getComputedStyle(dgDot); let ok = r.left >= 0 && r.top >= 0 && r.right <= innerWidth && r.bottom <= innerHeight;
  for (let e = dgDot.parentElement; e; e = e.parentElement) { const q = e.getBoundingClientRect(), s = getComputedStyle(e); if (s.overflow !== 'visible' && (r.left < q.left || r.top < q.top || r.right > q.right || r.bottom > q.bottom) || s.clipPath !== 'none') ok = false; }
  return [ok, c.visibility, c.opacity]; }"""
RED = """async b => { const i = new Image(); i.src = 'data:image/png;base64,' + b; await i.decode(); const c = document.createElement('canvas'); c.width = i.width; c.height = i.height; const x = c.getContext('2d'); x.drawImage(i, 0, 0);
  const W = c.width, H = c.height, d = x.getImageData(0, 0, W, H).data, n = [0, 0, 0, 0]; for (let y = 0; y < H; y++) for (let k = 0; k < W; k++) { const o = (y * W + k) * 4; if (d[o] < d[o + 2] + 25) continue; k < W / 2 ? n[0]++ : n[1]++; y < H / 2 ? n[2]++ : n[3]++; } return n; }"""
ANIM = "[...document.getAnimations()].filter(a => a.effect && a.effect.target && a.effect.target.closest('#dgShow, #dgDot')).length"

srv = start(build(), project({'Table.tsx': SRC, 'b.tsx': 'const b = 1;\n', 'many.tsx': 'function f0() {\n' + ''.join(f'  f{i}();\n' for i in range(1, 15)) + '}\n' + ''.join(f'function f{i}() {{\n  return {i};\n}}\n' for i in range(1, 15)), 'long.tsx': ''.join(f'const value_{i} = {i};\n' for i in range(1, 301))}), cwd=REPO)
with browser() as br:
    pg = page(br, srv.url); ready(pg); open_file(pg, 'Table.tsx'); time.sleep(.8); pg.focus('#ta'); pg.mouse.move(700, 850)
    pg.evaluate(WATCH); put = lambda ts, lint: (pg.evaluate(PUT.replace('([ts, lint])', '()').replace('ts, lint,', f'ts: {ts}, lint: {lint},')), time.sleep(.1))
    dot = lambda: ev(pg, "$('dgDot') ? $('dgDot').textContent.trim() : null")
    put('[]', '[]'); check('0 errors: no ring at all', dot() is None and not ev(pg, "!!$('dgShow') && $('dgShow').innerHTML !== ''"), dot())
    put(TS, LINT); check('the ring holds the count of errors', dot() == '4', dot())
    if dot() is None: done('diag_show')

    d, b = pg.evaluate(BOX, '#dgDot'), pg.evaluate(BOX, '.ed-body')
    check('the ring stands under the code, not on it', d[1] >= b[3] and d[2] - d[0] <= 24 and d[3] <= 900, [d, b])
    r = pg.evaluate(CLIP); check('the ring is seen whole: no ancestor cuts it, it is not hidden', r[0] and r[1] == 'visible' and r[2] == '0.5', r)
    png = base64.b64encode(pg.screenshot(clip=dict(x=d[0] - 3, y=d[1] - 3, width=28, height=28))).decode(); n = pg.evaluate(RED, png)
    check('... and its red is on the screen on all four sides', min(n) > 3, n)
    pg.evaluate("() => { __raf = 0; __dom.length = 0; }"); time.sleep(3)
    r = ev(pg, f"[__raf, __dom.length, {ANIM}]"); check('3 s at rest: no frames, no writes, no animations of the errors', r == [0, 0, 0], r)
    check('a place keeps its mark: the fill and the line (owner, 25.12)', ev(pg, "(c => c.backgroundColor === 'rgba(255, 214, 74, 0.2)' && c.boxShadow !== 'none')(getComputedStyle(hl.querySelector('.sp-u')))"))
    shot(pg, 'DIAG_SHOT', 'diag-show-rest.png')

    # the hover
    near = pg.evaluate(NEAR); w = pg.evaluate(WORD, 17); x, y = (w[0] + w[2]) / 2, (w[1] + w[3]) / 2
    ms = []; into = []; long = 0
    for k in range(5):
        pg.mouse.move(700, 850); wait(pg, GONE, 'the picture to go'); pg.evaluate(TIMER)
        pg.evaluate("() => { __raf = 0; __dom.length = 0; __cls = 0; }"); pg.mouse.move(x, y); wait(pg, '__t !== null', 'the picture', 4); ms.append(ev(pg, '__t')); into.append(ev(pg, '__in'))
        pg.evaluate('() => { ta.focus(); }'); long = max(long, *[float(x.strip().rstrip('s')) * 1000 for x in ev(pg, "['#dgShow', '#dgWay', '.dg-ov', '#dgRing'].flatMap(s => { const c = getComputedStyle(document.querySelector(s)); return [c.animationName === 'none' ? '0s' : c.animationDuration, c.transitionDuration, c.animationDelay, c.transitionDelay]; }).join()").split(',')])
    print('      hover, from the mouse event, ms: all in the page', [round(m) for m in into], ' finished', [round(m) for m in ms], '(here a frame of the scene is drawn by the processor, 80 ms and more)')
    check('hover: all of it is in the page at the next frame and comes up in 120 ms with no delay', sorted(into)[2] <= 60 and long <= 120, [into, long])
    time.sleep(.2); r = ev(pg, '[__dom.length, __cls, __raf]'); check('hover: at most 2 writes in the layer, one change of the class', r[0] <= 2 and r[1] == 1 and r[2] == 0, [r, ev(pg, '__dom')])
    full = ev(pg, "$('dgFull').innerText"); flat = ' '.join(full.split())
    check('the full text of this error', 'is missing the following properties from type GridViewProps: columnWidth, rowHeight, offset, onScroll, and 2 more.' in flat, full)
    check('the phrase begins with the word of the place', full.startswith('GridView: не хватает 6 свойств'), full)
    check('the names it lacks stand apart', ev(pg, "[...document.querySelectorAll('#dgFull .nm span')].map(e => e.textContent)") == ['columnWidth', 'rowHeight', 'offset', 'onScroll'], full)
    check('the count in the big ring', ev(pg, "$('dgRing').textContent.trim()") == '4')
    f, o, g = pg.evaluate(BOX, '#dgFull'), pg.evaluate(BOX, '.dg-ov'), pg.evaluate(BOX, '#dgRing')
    check('the text and the ring are left of the code', max(f[2], g[2]) <= pg.evaluate(BOX, '#hl')[0] and f[0] >= 0 and f[3] <= 900, [f, g])
    check('the oval is round the word, centred on it', o[0] < w[0] and o[2] > w[2] and abs((o[0] + o[2]) / 2 - x) < 1 and abs((o[1] + o[3]) / 2 - y) < 1.5, [o, w])
    check('the code does not fade', ev(pg, "getComputedStyle(hl).opacity") == '1')
    check('nothing around moved', pg.evaluate(NEAR) == near)
    shot(pg, 'DIAG_SHOT', 'diag-show-hover.png')
    cdp = pg.context.new_cdp_session(pg); cdp.send('Performance.enable')
    def cost():
        g = lambda: {m['name']: m['value'] for m in cdp.send('Performance.getMetrics')['metrics']}
        a = g(); time.sleep(3); b = g(); return [b[k] - a[k] for k in ('RecalcStyleCount', 'LayoutCount')]
    pg.evaluate("() => { __raf = 0; __dom.length = 0; }"); held = cost(); r = ev(pg, '[__raf, __dom.length]')
    check('3 s of the mouse held there: no frames asked for, no writes', r == [0, 0] and pg.evaluate(SEEN), r)
    pg.mouse.move(700, 850); wait(pg, GONE, 'the picture to go'); rest = cost()
    print(f'      3 s, style recalcs and layouts: held {held}, at rest {rest} (the scene has its own)')
    check('the mouse gone: all of it goes, no animation is left', ev(pg, ANIM) == 0)

    # two errors one after the other, and the word's edges: the column under the mouse is the column of the code
    pg.mouse.move(x, y); wait(pg, 'document.querySelector(".dg-ov")', 'the oval'); v = pg.evaluate(WORD, 21); pg.mouse.move(v[0] + 2, (v[1] + v[3]) / 2)
    check('from one error to another: the text is of the second', waits(pg, "/columnCounthh/.test($('dgFull').innerText) && !/GridViewProps/.test($('dgFull').innerText)", 'the second', 2))
    pg.mouse.move(v[2] - 2, (v[1] + v[3]) / 2); time.sleep(.3); check('at the last letter of the word it still shows', ev(pg, "!!$('dgFull')"))
    pg.mouse.move(v[0] - 4, (v[1] + v[3]) / 2); check('a letter before the word: nothing', waits(pg, GONE, 'gone', 2))

    # the mouse goes through everything to the code
    pg.mouse.move(x, y); wait(pg, 'document.querySelector(".dg-ov")', 'the oval')
    check('the code under the oval gets the click', pg.evaluate("([x, y]) => document.elementFromPoint(x, y) === ta", [x, y]))
    pg.mouse.click(x, y); check('a click in the code puts the caret there and takes the picture away', ev(pg, "document.activeElement === ta && caret()[0] === 16") and waits(pg, GONE, 'gone', 2), ev(pg, 'caret()'))
    pg.mouse.move(700, 850); time.sleep(.1); d = pg.evaluate(BOX, '#dgDot'); mid = (d[1] + d[3]) / 2
    r = pg.evaluate("([x, y, k]) => [[x - k, y], [x + k, y], [x, y - k], [x, y + k]].map(p => { const e = document.elementFromPoint(...p); return !!(e && e.closest('#dgDot')); })", [(d[0] + d[2]) / 2, mid, 13])
    check('the ring takes the mouse only by itself', r == [False] * 4, r)
    pg.mouse.click((d[0] + d[2]) / 2, mid); check('a click on the ring leaves the focus in the code', ev(pg, "document.activeElement === ta"))
    pg.evaluate(f"p => ta.setSelectionRange(p, p)", ev(pg, 'starts[16] + 17')); pg.mouse.move(x, y); wait(pg, 'document.querySelector(".dg-ov")', 'the oval')
    pg.keyboard.type('Xy'); check('typing with the mouse on an error: the text goes in, the picture goes', '<GridViewXy' in text(pg) and waits(pg, GONE, 'gone', 2), text(pg)[380:440])
    check('an edit takes away the errors from its line down, the count follows', dot() == '2', dot())
    [key(pg, 'Meta+z', .05) for _ in range(5) if ev(pg, 'cur.dirty')]; time.sleep(.2); check('undone: the count is back', dot() == '4', dot())

    # what takes it away; markup stays text
    def over(line): pg.mouse.move(700, 850); wait(pg, GONE, 'the picture to go'); q = pg.evaluate(WORD, line); pg.mouse.move((q[0] + q[2]) / 2, (q[1] + q[3]) / 2); wait(pg, 'document.querySelector(".dg-ov")', 'the oval')
    over(17); pg.keyboard.press('Shift'); time.sleep(.3); check('a lone Shift leaves it', ev(pg, "!!$('dgFull')"))
    pg.set_viewport_size({'width': 1300, 'height': 860}); check('a resize takes it away', waits(pg, GONE, 'gone', 2)); pg.set_viewport_size({'width': 1440, 'height': 900}); time.sleep(.6)
    put("[{ line: 17, col: 10, endLine: 17, endCol: 18, sev: 'error', code: '1', msg: '<img src=x onerror=window.__x=1> here' }]", '[]'); over(17)
    r = ev(pg, "[!!document.querySelector('#dgShow img'), $('dgFull').textContent.includes('<img src=x'), !!window.__x]"); check('markup in a message stays text', r == [False, True, False], r)
    put("[{ line: 3, col: 0, endLine: 3, sev: 'error', code: '1', msg: 'the whole line' }, { line: 14, col: 3, endLine: 16, endCol: 4, sev: 'error', code: '2', msg: 'over three lines' }]", '[]')
    check('an error over three lines counts once', dot() == '2', dot()); over(15); check('its second line shows the same text', 'over three lines' in ev(pg, "$('dgFull').textContent"))
    put("[{ line: 1, col: 10, endLine: 1, endCol: 17, sev: 'error', code: '6133', msg: 'same' }]", "[{ line: 1, col: 10, endLine: 1, endCol: 17, sev: 'warn', code: 'x', msg: 'same' }]"); check('the same phrase twice on one line counts once', dot() == '1', dot())
    put("[{ line: 17, col: 10, endLine: 17, endCol: 18, sev: 'error', code: '1', msg: 'same' }, { line: 17, col: 2, endLine: 17, endCol: 5, sev: 'error', code: '1', msg: 'same' }]", '[]'); check('the same phrase at two places of one line counts twice', dot() == '2', dot())
    put("[{ line: 1, col: 10, endLine: 1, endCol: 17, sev: 'error', code: '6133', msg: 'same' }]", '[]')
    over(1); open_file(pg, 'b.tsx'); check('another file: no picture, no ring', waits(pg, GONE, 'gone', 2) and dot() is None, dot())
    open_file(pg, 'long.tsx'); time.sleep(.5); put("[{ line: 5, col: 7, endLine: 5, endCol: 14, sev: 'error', code: '1', msg: 'far' }]", '[]'); over(5)
    pg.evaluate("() => { edBody.scrollTop = 40; }"); check('a scroll takes it away', waits(pg, GONE, 'gone', 2)); pg.mouse.move(700, 850); pg.evaluate("() => { edBody.scrollTop = 0; }"); time.sleep(.3)

    # the tree of functions as tall as it gets: it stands left of the code and never on the ring
    open_file(pg, 'many.tsx'); time.sleep(.5); put("[{ line: 1, col: 10, endLine: 1, endCol: 12, sev: 'error', code: '1', msg: 'here' }]", '[]')
    pg.evaluate("() => { RAIL.on = 1; RAIL.doc = null; RAIL.ln = -1; const p = starts[1]; ta.focus(); ta.setSelectionRange(p, p); draw(); }"); shown = waits(pg, "!document.getElementById('rail').hidden", 'the tree', 5); time.sleep(.6)
    t, d = pg.evaluate(BOX, '#rail'), pg.evaluate(BOX, '#dgDot'); check('the ring is off the tree', shown and d and (d[0] >= t[2] or d[1] >= t[3] or d[2] <= t[0]), [t, d]); shot(pg, 'DIAG_SHOT', 'diag-show-tree.png')
    over(1); check('the tree steps back for the text', waits(pg, "getComputedStyle(document.getElementById('rail')).opacity === '0'", 'the tree to fade', 2)); pg.mouse.move(700, 850)
    check('... and comes back', waits(pg, "getComputedStyle(document.getElementById('rail')).opacity === '1'", 'the tree', 2)); pg.evaluate("() => { RAIL.on = 0; RAIL.doc = null; draw(); }")

    # the whole window, and a narrow one: the ring in the lower field, the column always whole
    open_file(pg, 'Table.tsx'); time.sleep(.4); put(TS, LINT); pg.focus('#ta')
    for name, act in (('the whole window', lambda: ev(pg, "document.documentElement.classList.add('edfull')")), ('820 px', lambda: (ev(pg, "document.documentElement.classList.remove('edfull')"), pg.set_viewport_size({'width': 820, 'height': 700})))):
        act(); time.sleep(.8); ev(pg, 'draw()'); d, b = pg.evaluate(BOX, '#dgDot'), pg.evaluate(BOX, '.ed-body')
        check(name + ': the ring is in the window, under the code', d and d[0] >= 0 and d[1] >= b[3] and d[3] <= (900 if 'whole' in name else 700), [d, b])
        f = None
        for _ in range(4):                                                                   # a late frame of the resize takes the picture away: the mouse comes again
            q = pg.evaluate(WORD, 17); pg.mouse.move(q[2] - 3, (q[1] + q[3]) / 2); ok = waits(pg, "!!$('dgFull')", 'the text', 2); time.sleep(.4); f = pg.evaluate(BOX, '#dgFull')
            if ok and f: break
            pg.mouse.move(700, 690); time.sleep(.4)
        check(name + ': the text is whole in the window', ok and f and f[0] >= 0 and f[2] <= 1440 and f[2] - f[0] > 180, f)
        shot(pg, 'DIAG_SHOT', f"diag-show-{'full' if 'whole' in name else '820'}.png"); pg.mouse.move(700, 690); wait(pg, GONE, 'the picture to go')
    pg.set_viewport_size({'width': 1440, 'height': 900}); time.sleep(.5); pg.emulate_media(reduced_motion='reduce'); over(17); time.sleep(.3)
    check('reduced motion: nothing turns', ev(pg, ANIM) == 0, ev(pg, ANIM))
    over(17); ev(pg, 'show(null)'); check('no file at all: no ring, no picture', waits(pg, GONE, 'gone', 2) and dot() is None, dot())
    check('a clean console', not pg.errs, pg.errs)
done('diag_show')
