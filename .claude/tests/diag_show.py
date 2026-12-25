# Errors at rest (js/editor/diag-show.js): the place marked as before (spots.css), a small still ring with the count under the lower left corner of the code,
# and on hover of a place — an oval round the word, a thread to the ring with the count, the full text left of the code. Nothing moves the page,
# nothing asks for frames, nothing takes the mouse from the code. The show of all of them: after a save, on a click on the small ring.
# No tsserver: the answers are put into cur.dg by hand, or given to the page's own requests after a save (ANSWER).
#   python3 .claude/tests/diag_show.py        (DIAG_SHOT=<dir>: diag-show-rest.png, diag-show-hover.png, diag-show-all.png, diag-show-all-phrase.png)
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
TEXT = "n => { const l = dgLine(n - 1); return hl.getBoundingClientRect().left + 16 + colX(l, l.search(/\\S/)) + 4; }"   # x of the first letter of line n: a whole line is marked, its text is the place
BOX = "s => { const e = document.querySelector(s); if (!e) return null; const r = e.getBoundingClientRect(); return [r.left, r.top, r.right, r.bottom]; }"
NEAR = "() => ['#ed', '.ed-body', '#hl', '#ta', '#nums', '#side', '#tag', '#rail', '#ring'].concat([...hl.children].map((_, i) => `#hl > :nth-child(${i + 1})`)).map(s => { const e = document.querySelector(s); if (!e) return 0; const r = e.getBoundingClientRect(); return [r.left, r.top, s === '#tag' ? 0 : r.width, r.height].map(x => x.toFixed(1)).join(); }).join(' ')"   # the caption's width is its text: a save writes there
SEEN = "() => { const s = document.getElementById('dgShow'), f = document.getElementById('dgFull'); return !!(s && f && document.querySelector('.dg-ov') && document.documentElement.classList.contains('dg-peek') && +getComputedStyle(s).opacity > .95 && s.getAnimations({ subtree: true }).every(a => a.playState !== 'running' || a.effect.getTiming().iterations === Infinity)); }"
GONE = "!document.documentElement.classList.contains('dg-peek') && !document.querySelector('.dg-ov') && !document.getElementById('dgFull')"
# the time inside the page, from the mouse event to the frame where the picture stands complete
TIMER = "() => { window.__t = null; window.__in = 0; ta.addEventListener('mousemove', () => { const t0 = performance.now(); window.__fr = 0; const fr = () => { if (!document.getElementById('dgFull') && ++__fr < 600) requestAnimationFrame(fr); }; requestAnimationFrame(fr); const go = () => { if (!window.__in && document.getElementById('dgFull')) __in = performance.now() - t0; if ((" + SEEN + ")()) __t = performance.now() - t0; else if (performance.now() - t0 < 20000) setTimeout(go, 4); }; go(); }, { once: true }); }"
CLIP = """() => { const r = dgDot.getBoundingClientRect(), c = getComputedStyle(dgDot); let ok = r.left >= 0 && r.top >= 0 && r.right <= innerWidth && r.bottom <= innerHeight;
  for (let e = dgDot.parentElement; e; e = e.parentElement) { const q = e.getBoundingClientRect(), s = getComputedStyle(e); if (s.overflow !== 'visible' && (r.left < q.left || r.top < q.top || r.right > q.right || r.bottom > q.bottom) || s.clipPath !== 'none') ok = false; }
  return [ok, c.visibility, c.opacity]; }"""
RED = """async b => { const i = new Image(); i.src = 'data:image/png;base64,' + b; await i.decode(); const c = document.createElement('canvas'); c.width = i.width; c.height = i.height; const x = c.getContext('2d'); x.drawImage(i, 0, 0);
  const W = c.width, H = c.height, d = x.getImageData(0, 0, W, H).data, n = [0, 0, 0, 0]; for (let y = 0; y < H; y++) for (let k = 0; k < W; k++) { const o = (y * W + k) * 4; if (d[o] < d[o + 2] + 25) continue; k < W / 2 ? n[0]++ : n[1]++; y < H / 2 ? n[2]++ : n[3]++; } return n; }"""
# every green flash of the small ring: __ok, and what it animates; __hold: it stops at its brightest, for a picture
GREEN = """() => { window.__ok = []; let was = null; const look = () => { const e = document.getElementById('dgDot'), on = e && e.classList.contains('ok') ? e : null; if (on && on !== was) { const a = on.getAnimations({ subtree: true });
    __ok.push([a.length, a.map(x => x.effect.getTiming().duration).join(), [...new Set(a.flatMap(x => x.effect.getKeyframes().flatMap(k => Object.keys(k))))].filter(k => !/^(offset|computedOffset|easing|composite|transform|opacity)$/.test(k)).join()]); if (window.__hold) a.forEach(x => { x.pause(); x.currentTime = 210; }); } was = on; };
  new MutationObserver(look).observe(document.getElementById('ed'), { subtree: true, childList: true, attributes: true, attributeFilter: ['class'] }); }"""
SHOWN = "() => { const s = document.getElementById('dgShow'); return !!(s && document.documentElement.classList.contains('dg-show') && document.getElementById('dgRing') && +getComputedStyle(s).opacity > .95 && s.getAnimations({ subtree: true }).every(a => a.effect.getTiming().iterations === Infinity)); }"
OFF = "!/dg-(peek|show)/.test(document.documentElement.className) && !(document.getElementById('dgShow') || { innerHTML: '' }).innerHTML"
# the page's own `diag` requests get these answers: ts at once, lint 120 ms later; __last: when the second one came, __up: when the show's class stood
ANSWER = """([ts, lint]) => { const real = window.__call = window.__call || call; window.__last = window.__up = window.__full = 0;
  window.call = (op, a) => op !== 'diag' ? real(op, a) : new Promise(ok => setTimeout(() => { __last = performance.now(); ok({ state: (window.__st || {})[a.src] || 'ok', mtime: a.mtime, items: a.src === 'ts' ? ts : lint }); }, a.src === 'ts' ? 10 : window.__late || 130));
  const go = () => { if (!__up && document.documentElement.classList.contains('dg-show')) __up = performance.now(); if (!__full && (""" + SHOWN + """)()) __full = performance.now(); if (!__full) setTimeout(go, 4); }; go(); }"""
PH = "[...document.querySelectorAll('.dg-ph')].map(e => { const r = e.getBoundingClientRect(); return [r.left, r.top, r.width, r.height].join(); })"
ANIM = "[...document.getAnimations()].filter(a => a.effect && a.effect.target && a.effect.target.closest('#dgShow, #dgDot')).length"

srv = start(build(), project({'Table.tsx': SRC, 'b.tsx': 'const b = 1;\n', 'many.tsx': 'function f0() {\n' + ''.join(f'  f{i}();\n' for i in range(1, 15)) + '}\n' + ''.join(f'function f{i}() {{\n  return {i};\n}}\n' for i in range(1, 15)), 'long.tsx': ''.join(f'const value_{i} = {i};\n' for i in range(1, 301))}), cwd=REPO)
with browser() as br:
    pg = page(br, srv.url); ready(pg); open_file(pg, 'Table.tsx'); time.sleep(.8); pg.focus('#ta'); pg.mouse.move(700, 850)
    pg.evaluate(WATCH); put = lambda ts, lint: (pg.evaluate(PUT.replace('([ts, lint])', '()').replace('ts, lint,', f'ts: {ts}, lint: {lint},')), time.sleep(.1))
    dot = lambda: ev(pg, "$('dgDot') ? $('dgDot').textContent.trim() : null")
    check('how long: the show 6 s, after the mouse has left an error 2 s', ev(pg, "typeof DG_T === 'object' && DG_T.hold === 6000 && DG_T.linger === 2000")); ev(pg, "typeof DG_T === 'object' && (DG_T.linger = 150)")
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
    ms = []; into = []; frames = []; long = 0
    for k in range(5):
        pg.mouse.move(700, 850); wait(pg, GONE, 'the picture to go'); pg.evaluate(TIMER)
        pg.evaluate("() => { __raf = 0; __dom.length = 0; __cls = 0; }"); pg.mouse.move(x, y); wait(pg, '__t !== null', 'the picture', 15); ms.append(ev(pg, '__t')); into.append(ev(pg, '__in')); frames.append(ev(pg, '__fr'))
        pg.evaluate('() => { ta.focus(); }'); long = max(long, *[float(x.strip().rstrip('s')) * 1000 for x in ev(pg, "['#dgShow', '#dgWay', '.dg-ov', '#dgRing'].flatMap(s => { const c = getComputedStyle(document.querySelector(s)); return [c.animationName === 'none' ? '0s' : c.animationDuration, c.transitionDuration, c.animationDelay, c.transitionDelay]; }).join()").split(',')])
    print('      hover, from the mouse event, ms: all in the page', [round(m) for m in into], ' finished', [round(m) for m in ms], '(here a frame of the scene is drawn by the processor, 80 ms and more)')
    check('hover: all of it is in the page at the next frame and comes up in 120 ms with no delay', sorted(frames)[2] <= 1 and long <= 120, [frames, into, long])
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
    now = pg.evaluate(NEAR); check('nothing around moved', now == near, [(i, p, q) for i, (p, q) in enumerate(zip(near.split(' '), now.split(' '))) if p != q][:4] or [len(near.split(' ')), len(now.split(' '))])
    shot(pg, 'DIAG_SHOT', 'diag-show-hover.png')
    cdp = pg.context.new_cdp_session(pg); cdp.send('Performance.enable')
    def cost():
        g = lambda: {m['name']: m['value'] for m in cdp.send('Performance.getMetrics')['metrics']}
        a = g(); time.sleep(3); b = g(); return [b[k] - a[k] for k in ('RecalcStyleCount', 'LayoutCount')]
    pg.evaluate("() => { __raf = 0; __dom.length = 0; }"); held = cost(); r = ev(pg, '[__raf, __dom.length]')
    check('3 s of the mouse held there: no frames asked for, no writes', r == [0, 0] and pg.evaluate(SEEN), r)
    pg.mouse.move(700, 850); wait(pg, GONE, 'the picture to go'); rest = cost()
    print(f'      3 s, style recalcs and layouts: held {held}, at rest {rest} (the scene has its own)')
    check('the mouse gone: after its time all of it goes, no animation is left', ev(pg, ANIM) == 0)
    # the picture waits a while after the mouse has left (owner, 25.12)
    ev(pg, 'DG_T.linger = 5000'); pg.mouse.move(x, y); wait(pg, 'dgIn && document.querySelector(".dg-ov")', 'the oval', 20); stands = "document.documentElement.classList.contains('dg-peek') && !!$('dgFull')"   # by what the page knows of the mouse (dgIn), not by pauses: a loaded machine hears of it late
    def off_it(what): pg.mouse.move(700, 850); wait(pg, 'dgIn === null', 'the page to see the mouse leave', 20); check(what, ev(pg, stands))
    off_it('the mouse has just left the error: the ring and the text still stand')
    f = pg.evaluate(BOX, '#dgFull'); pg.mouse.move(f[0] + 20, f[1] + 12); held = waits(pg, 'dgIn !== null', 'the page to see the mouse on the text', 20); time.sleep(5.5); check('the mouse on the text holds it', held and ev(pg, stands), held)
    off_it('it left the text: the same time once more'); check('... then it is gone', waits(pg, OFF, 'gone', 20))
    pg.mouse.move(x, y); wait(pg, 'dgIn && document.querySelector(".dg-ov")', 'the oval', 20); off_it('it left the error again: the picture stands'); ev(pg, 'dgWait(60000)'); pg.keyboard.press('ArrowRight'); check('a key in that time takes it away at once', waits(pg, OFF, 'away', 10)); ev(pg, 'DG_T.linger = 150')

    # two errors one after the other, and the word's edges: the column under the mouse is the column of the code
    pg.mouse.move(x, y); wait(pg, 'document.querySelector(".dg-ov")', 'the oval'); v = pg.evaluate(WORD, 21); pg.mouse.move(v[0] + 2, (v[1] + v[3]) / 2)
    check('from one error to another: the text is of the second', waits(pg, "/columnCounthh/.test($('dgFull').innerText) && !/GridViewProps/.test($('dgFull').innerText)", 'the second', 15))
    pg.mouse.move(v[2] - 2, (v[1] + v[3]) / 2); time.sleep(.3); check('at the last letter of the word it still shows', ev(pg, "!!$('dgFull')"))
    pg.mouse.move(v[0] - 4, (v[1] + v[3]) / 2); check('a letter before the word: nothing', waits(pg, GONE, 'gone', 15))

    # the mouse goes through everything to the code
    pg.mouse.move(x, y); wait(pg, 'document.querySelector(".dg-ov")', 'the oval')
    check('the code under the oval gets the click', pg.evaluate("([x, y]) => document.elementFromPoint(x, y) === ta", [x, y]))
    pg.mouse.click(x, y); check('a click in the code puts the caret there and takes the picture away', ev(pg, "document.activeElement === ta && caret()[0] === 16") and waits(pg, GONE, 'gone', 15), ev(pg, 'caret()'))
    pg.mouse.move(700, 850); time.sleep(.1); d = pg.evaluate(BOX, '#dgDot'); mid = (d[1] + d[3]) / 2
    r = pg.evaluate("([x, y, k]) => [[x - k, y], [x + k, y], [x, y - k], [x, y + k]].map(p => { const e = document.elementFromPoint(...p); return !!(e && e.closest('#dgDot')); })", [(d[0] + d[2]) / 2, mid, 13])
    check('the ring takes the mouse only by itself', r == [False] * 4, r)
    pg.mouse.click((d[0] + d[2]) / 2, mid); check('a click on the ring leaves the focus in the code', ev(pg, "document.activeElement === ta"))
    check('... and brings the whole show', waits(pg, '(' + SHOWN + ')()', 'the show', 15)); pg.keyboard.press('Escape'); check('Esc: away', waits(pg, OFF, 'away', 15))
    pg.evaluate(f"p => ta.setSelectionRange(p, p)", ev(pg, 'starts[16] + 17')); pg.mouse.move(x, y); wait(pg, 'document.querySelector(".dg-ov")', 'the oval')
    pg.keyboard.type('Xy'); check('typing with the mouse on an error: the text goes in, the picture goes', '<GridViewXy' in text(pg) and waits(pg, GONE, 'gone', 15), text(pg)[380:440])
    check('an edit takes away the errors from its line down, the count follows', dot() == '2', dot())
    [key(pg, 'Meta+z', .05) for _ in range(5) if ev(pg, 'cur.dirty')]; time.sleep(.2); check('undone: the count is back', dot() == '4', dot())

    # what takes it away; markup stays text
    def over(line): pg.mouse.move(700, 850); wait(pg, GONE, 'the picture to go'); q = pg.evaluate(WORD, line); pg.mouse.move(pg.evaluate(TEXT, line) if ev(pg, f'!!hl.children[{line - 1} - hlTop].querySelector(".sp-line")') else (q[0] + q[2]) / 2, (q[1] + q[3]) / 2); wait(pg, 'document.querySelector(".dg-ov")', 'the oval')
    over(17); pg.keyboard.press('Shift'); time.sleep(.3); check('a lone Shift leaves it', ev(pg, "!!$('dgFull')"))
    pg.set_viewport_size({'width': 1300, 'height': 860}); check('a resize takes it away', waits(pg, GONE, 'gone', 15)); pg.set_viewport_size({'width': 1440, 'height': 900}); time.sleep(.6)
    put("[{ line: 17, col: 10, endLine: 17, endCol: 18, sev: 'error', code: '1', msg: '<img src=x onerror=window.__x=1> here' }]", '[]'); over(17)
    r = ev(pg, "[!!document.querySelector('#dgShow img'), $('dgFull').textContent.includes('<img src=x'), !!window.__x]"); check('markup in a message stays text', r == [False, True, False], r)
    put("[{ line: 3, col: 0, endLine: 3, sev: 'error', code: '1', msg: 'the whole line' }, { line: 14, col: 3, endLine: 16, endCol: 4, sev: 'error', code: '2', msg: 'over three lines' }]", '[]')
    check('an error over three lines counts once', dot() == '2', dot()); over(15); check('its second line shows the same text', 'over three lines' in ev(pg, "$('dgFull').textContent"))
    put("[{ line: 1, col: 10, endLine: 1, endCol: 17, sev: 'error', code: '6133', msg: 'same' }]", "[{ line: 1, col: 10, endLine: 1, endCol: 17, sev: 'warn', code: 'x', msg: 'same' }]"); check('the same phrase twice on one line counts once', dot() == '1', dot())
    put("[{ line: 17, col: 10, endLine: 17, endCol: 18, sev: 'error', code: '1', msg: 'same' }, { line: 17, col: 2, endLine: 17, endCol: 5, sev: 'error', code: '1', msg: 'same' }]", '[]'); check('the same phrase at two places of one line counts twice', dot() == '2', dot())
    put("[{ line: 1, col: 10, endLine: 1, endCol: 17, sev: 'error', code: '6133', msg: 'same' }]", '[]')
    over(1); open_file(pg, 'b.tsx'); check('another file: no picture, no ring', waits(pg, GONE, 'gone', 15) and dot() is None, dot())
    open_file(pg, 'long.tsx'); time.sleep(.5); put("[{ line: 5, col: 7, endLine: 5, endCol: 14, sev: 'error', code: '1', msg: 'far' }]", '[]'); over(5)
    pg.evaluate("() => { edBody.scrollTop = 40; }"); check('a scroll takes it away', waits(pg, GONE, 'gone', 15)); pg.mouse.move(700, 850); pg.evaluate("() => { edBody.scrollTop = 0; }"); time.sleep(.3)

    # the tree of functions as tall as it gets: it stands left of the code and never on the ring
    open_file(pg, 'many.tsx'); time.sleep(.5); put("[{ line: 1, col: 10, endLine: 1, endCol: 12, sev: 'error', code: '1', msg: 'here' }]", '[]')
    pg.evaluate("() => { RAIL.on = 1; RAIL.doc = null; RAIL.ln = -1; const p = starts[1]; ta.focus(); ta.setSelectionRange(p, p); draw(); }"); shown = waits(pg, "!document.getElementById('rail').hidden", 'the tree', 15); time.sleep(.6)
    t, d = pg.evaluate(BOX, '#rail'), pg.evaluate(BOX, '#dgDot'); check('the ring is off the tree', shown and d and (d[0] >= t[2] or d[1] >= t[3] or d[2] <= t[0]), [t, d]); shot(pg, 'DIAG_SHOT', 'diag-show-tree.png')
    over(1); check('the tree steps back for the text', waits(pg, "getComputedStyle(document.getElementById('rail')).opacity === '0'", 'the tree to fade', 15)); pg.mouse.move(700, 850)
    check('... and comes back', waits(pg, "getComputedStyle(document.getElementById('rail')).opacity === '1'", 'the tree', 15)); pg.evaluate("() => { RAIL.on = 0; RAIL.doc = null; draw(); }")

    # the whole show: a save with errors, a click on the small ring
    def ring_click(): pg.mouse.move(700, 850); d = pg.evaluate(BOX, '#dgDot'); pg.mouse.click((d[0] + d[2]) / 2, (d[1] + d[3]) / 2); wait(pg, '(' + SHOWN + ')()', 'the show', 10); pg.mouse.move(700, 850)
    def answer(ts, lint): pg.evaluate(ANSWER.replace('([ts, lint])', '()').replace('=> {', f'=> {{ const ts = {ts}, lint = {lint};', 1))
    def restart():
        open_file(pg, 'Table.tsx'); time.sleep(.4); pg.mouse.move(700, 850); pg.focus('#ta'); pg.evaluate("() => { ta.setSelectionRange(0, 0); edBody.scrollTop = 0; draw(); }"); time.sleep(.2)
    pg.evaluate("() => { RAIL.on = 0; draw(); }"); restart(); ev(pg, 'DG_T.hold = 60000'); near = pg.evaluate(NEAR)
    pg.evaluate("() => { __raf = 0; __cls = 0; __dom.length = 0; window.__an = 0; const f = Element.prototype.animate; Element.prototype.animate = function (...a) { if (this.closest('#dgShow')) __an++; return f.apply(this, a); }; }")
    answer(TS, LINT); pg.keyboard.press('Meta+s'); ok = waits(pg, '__full > 0', 'the show after the save', 15); r = ev(pg, '[__up - __last, __full - __last, __cls, __an]')
    print('      a save: from the second answer to the class / to the finished picture, ms', [round(v) for v in r[:2]])
    check('a save with errors: the show comes with the draw of the answers', ok and r[0] <= 800, r)
    c = ev(pg, "Math.max(...['#dgRing', '#dgWay', '.dg-ov[data-i=\"3\"]', '.dg-ph[data-i=\"3\"]'].map(s => { const c = getComputedStyle(document.querySelector(s)); return parseFloat(c.animationDuration) + parseFloat(c.animationDelay); }))"); check('... and is whole in 0.7 s by its own times, the ring in 0.2', c <= .7 and ev(pg, "getComputedStyle(document.getElementById('dgRing')).animationDuration") == '0.2s', c); check('... one change of the class, at most 7 animate', r[2] <= 2 and r[3] <= 7, r)
    check('the count and four phrases, the lines in view first', ev(pg, "[$('dgRing').textContent.trim(), document.querySelectorAll('.dg-ph').length, document.querySelectorAll('.dg-ov').length]") == ['4', 4, 4], ev(pg, "$('dgShow').textContent"))
    check('the phrases are short, the names in them', ev(pg, "document.querySelector('.dg-ph').textContent.includes('useMemo') && document.querySelectorAll('.dg-ph')[2].textContent.startsWith('GridView: не хватает 6 свойств')"), ev(pg, "[...document.querySelectorAll('.dg-ph')].map(e => e.textContent)"))
    check('the code is dim, the menu is gone', waits(pg, "[getComputedStyle(hl).opacity, getComputedStyle($('nums')).opacity, getComputedStyle($('side')).opacity].join() === '0.13,0.13,0'", 'dim', 10))
    now = pg.evaluate(NEAR); check('nothing around moved', now == near, [(i, p, q) for i, (p, q) in enumerate(zip(near.split(' '), now.split(' '))) if p != q][:4] or [len(near.split(' ')), len(now.split(' '))])
    w = pg.evaluate("() => [...document.querySelectorAll('.dg-ov s')].map((e, i) => { const r = document.createRange(); r.selectNodeContents(e); const a = r.getBoundingClientRect(), b = hl.children[[0, 14, 16, 20][i]].querySelector('.sp-u').getBoundingClientRect(); return [e.textContent, a.left - b.left, a.width - b.width, (a.top + a.bottom - b.top - b.bottom) / 2]; })")
    check('the bright word lies on the word of the code', len(w) == 4 and [q[0] for q in w] == ['useMemo', 'AutoSize', 'GridView', 'columnCounthh'] and all(abs(q[1]) < .6 and abs(q[2]) < 1 and abs(q[3]) < 2.5 for q in w), w)
    shot(pg, 'DIAG_SHOT', 'diag-show-all.png')
    pg.evaluate("() => { __raf = 0; __dom.length = 0; window.__draws = 0; drawAfter.push(() => __draws++); }"); time.sleep(3)
    r = ev(pg, '[__raf, __dom.length, __draws]'); check('3 s of the show: no frames asked for, no writes, no draws', r == [0, 0, 0], r)
    r = ev(pg, "[...new Set($('dgShow').getAnimations({ subtree: true }).flatMap(a => a.effect.getKeyframes().flatMap(k => Object.keys(k))))].filter(k => !/^(offset|computedOffset|easing|composite|transform|opacity|rotate)$/.test(k))"); check('only transform, rotate and opacity move', r == [] and ev(pg, ANIM) >= 4, r)
    pg.keyboard.press('Escape'); check('Esc takes the show away, the text is as it was', waits(pg, OFF, 'away', 15) and not ev(pg, 'cur.dirty') and waits(pg, ANIM + ' === 0', 'the fade', 15)); check('the code and the menu are back', waits(pg, "getComputedStyle(hl).opacity === '1' && getComputedStyle($('side')).opacity === '1'", 'back', 15))

    # a phrase under the mouse
    ev(pg, 'DG_T.hold = 20000'); ring_click(); check('a click on the small ring: the same show', ev(pg, "document.querySelectorAll('.dg-ph').length === 4 && $('dgRing').textContent.trim() === '4'")); at = ev(pg, PH); q = pg.evaluate(BOX, '.dg-ph[data-i="2"]')
    pg.mouse.move(q[0] + 30, (q[1] + q[3]) / 2); wait(pg, "$('dgShow').classList.contains('has')", 'the full text'); time.sleep(.4)
    check('the phrase opens in full', 'columnWidth' in ev(pg, "$('dgFull').textContent") and waits(pg, "getComputedStyle($('dgFull')).opacity === '1'", 'the text', 15), ev(pg, "$('dgFull').textContent"))
    f = pg.evaluate(BOX, '#dgFull'); check('... over its own place, on a ground of its own', abs(f[1] - q[1]) < 12 and ev(pg, "getComputedStyle($('dgFull')).position === 'absolute' && getComputedStyle($('dgFull')).backgroundColor !== 'rgba(0, 0, 0, 0)'"), [f, q])
    check('no phrase moved', ev(pg, PH) == at); check('the others are dim', waits(pg, "+getComputedStyle(document.querySelector('.dg-ph[data-i=\"0\"]')).opacity < .6", 'dim', 15))
    shot(pg, 'DIAG_SHOT', 'diag-show-all-phrase.png')
    pg.mouse.move(q[0] + 30, q[1] + 50); check('the next phrase opens though it was under the text', waits(pg, "$('dgFull').textContent.includes('columnCounthh')", 'the next', 15))
    w = pg.evaluate(WORD, 15); pg.mouse.move((w[0] + w[2]) / 2, (w[1] + w[3]) / 2); check('an error in the code opens its phrase', waits(pg, "$('dgFull').textContent.includes('No overload')", 'the text', 15) and ev(pg, PH) == at)
    pg.mouse.move(q[0] + 30, (q[1] + q[3]) / 2); wait(pg, 'dgIn && performance.now() > dgOn.till + 500', 'the time of the show to pass', 40); check('the mouse on a phrase holds the show', ev(pg, "document.documentElement.classList.contains('dg-show')"))
    pg.mouse.move(700, 850); check('it left: the show goes by itself, nothing stays', waits(pg, OFF, 'away', 15) and waits(pg, ANIM + ' === 0', 'the fade', 15))
    ev(pg, 'DG_T.hold = 8000'); ring_click(); check('nobody touches it: after its time it is gone', waits(pg, OFF, 'away', 15)); ev(pg, 'DG_T.hold = 60000')

    # a notice of a scroll or a new size that was there before the show comes late, on a slow first save: the show stays
    ring_click(); pg.evaluate("() => { edBody.dispatchEvent(new Event('scroll')); }"); time.sleep(.3); check('a late notice of a scroll, nothing scrolled: the show stays', ev(pg, "document.documentElement.classList.contains('dg-show')")); pg.keyboard.press('Escape'); wait(pg, OFF, 'away')
    pg.evaluate("() => new Promise(ok => requestAnimationFrame(() => { edBody.style.maxHeight = '300px'; dgShowAll(); setTimeout(ok, 300); }))"); check('a new size just before the show: it stays', ev(pg, "document.documentElement.classList.contains('dg-show')"))
    pg.evaluate("() => { edBody.style.maxHeight = ''; }"); check('... a new size during the show takes it away', waits(pg, OFF, 'away', 15)); time.sleep(.3)

    # what takes it away
    ring_click(); pg.keyboard.type('Q'); check('a letter goes into the text at the first press, the show goes', text(pg).startswith('Q') and waits(pg, OFF, 'away', 15), text(pg)[:20]); pg.keyboard.press('Meta+z'); time.sleep(.2)
    ring_click(); pg.mouse.click(700, 300); check('a click in the code', waits(pg, OFF, 'away', 15)); ring_click(); pg.evaluate("() => { edBody.scrollTop = 30; }"); check('a scroll', waits(pg, OFF, 'away', 15)); pg.evaluate("() => { edBody.scrollTop = 0; }"); time.sleep(.2)
    ring_click(); pg.set_viewport_size({'width': 1400, 'height': 880}); check('a resize', waits(pg, OFF, 'away', 15)); pg.set_viewport_size({'width': 1440, 'height': 900}); time.sleep(.6)
    ring_click(); open_file(pg, 'b.tsx'); check('another file', waits(pg, OFF, 'away', 15)); restart()
    ev(pg, '(window.__was = cur.dg)'); answer('[]', '[]'); pg.keyboard.press('Meta+s'); wait(pg, 'cur.dg !== __was && cur.dg.left === 0', 'the answers', 25)
    check('a save without errors: no show, and after the green flash no ring', waits(pg, "!$('dgDot')", 'the ring to go', 10) and ev(pg, OFF) and ev(pg, '__up') == 0, [dot(), ev(pg, '[__up, cur.dg.all.length, cur.dg.left]')])
    answer(TS, LINT); ev(pg, '(window.__late = 1500, window.__was = cur.dg)'); pg.keyboard.press('Meta+s'); wait(pg, 'cur.dg !== __was', 'the save'); pg.keyboard.type('Q'); wait(pg, 'cur.dg.left === 0', 'the answers'); time.sleep(.6); ev(pg, '(window.__late = 0)'); check('typing goes on after the save: no show', ev(pg, '__up') == 0, ev(pg, '[__up, __last, cur.dirty, cur.dg.edit, ta.value.slice(0, 9), document.activeElement.id]')); pg.keyboard.press('Meta+z'); time.sleep(.2)

    # a source that is busy: its errors of the save before stay in the code, the show after the save is of the fresh ones only
    def save(): ev(pg, '(window.__was = cur.dg)'); pg.keyboard.press('Meta+s'); wait(pg, 'cur.dg !== __was && cur.dg.left === 0', 'the answers', 25)
    restart(); answer(TS, LINT); save(); wait(pg, '(' + SHOWN + ')()', 'the show', 15); pg.keyboard.press('Escape'); wait(pg, OFF, 'away')
    ev(pg, "(window.__st = { ts: 'busy' })"); answer('[]', LINT); save(); ok = waits(pg, '(' + SHOWN + ')()', 'the show', 15); r = ev(pg, "[[...document.querySelectorAll('.dg-ph')].map(e => e.textContent.includes('useMemo')), $('dgRing') && $('dgRing').textContent.trim()]")
    check('one source is busy: the show is of the fresh answer only', ok and r == [[True], '1'], r); check('... the marks and the small ring keep the rest', dot() == '4', dot()); pg.keyboard.press('Escape'); wait(pg, OFF, 'away')
    ev(pg, "(window.__st = { ts: 'busy', lint: 'busy' })"); answer('[]', '[]'); save(); time.sleep(.6); check('both are busy: no show', ev(pg, OFF) and ev(pg, '__up') == 0 and dot() == '4', dot())

    # the answers come 4 s after the save: the show, unless he has gone on (a key, a click, a scroll, another file) since
    def late(act, ts='[]', n='1', show=False):
        restart(); put(TS, LINT); ev(pg, '(window.__st = {}, window.__late = 4000)'); answer(ts, LINT); ev(pg, '(window.__was = cur.dg)'); pg.keyboard.press('Meta+s'); wait(pg, 'cur.dg !== __was', 'the save'); time.sleep(.5); act(); wait(pg, 'cur.dg.left === 0', 'the answers', 25); ok = waits(pg, '__up > 0', 'the show', 10 if show else 1.5); r = [ok, dot(), dot() == n]
        ev(pg, '(window.__late = 0)'); pg.keyboard.press('Escape'); wait(pg, OFF, 'away'); pg.evaluate("() => { edBody.scrollTop = 0; }"); time.sleep(.2); return r
    r = late(lambda: None, show=True); check('answers after 4 s, he waits: the show', r[0] and r[2], r)
    for what, act in (('a key', lambda: pg.keyboard.press('ArrowRight')), ('a click in the code', lambda: pg.mouse.click(700, 300)), ('a scroll', lambda: pg.evaluate("() => { edBody.scrollTop = 30; }")), ('another file and back', lambda: (open_file(pg, 'b.tsx'), open_file(pg, 'Table.tsx')))):
        r = late(act); check(f'answers after 4 s, {what} since the save: no show, the count is new', not r[0] and r[2], r)
    restart(); put(TS, LINT); ev(pg, "(window.__st = { ts: 'busy', lint: 'busy' })"); answer('[]', '[]'); save(); ev(pg, "(window.__st = {})")

    # the last error is gone: one green flash
    pg.evaluate(GREEN); ev(pg, "(window.__st = { ts: 'busy' })"); save(); time.sleep(.5); ev(pg, "(window.__st = {})"); check('one source is busy, nothing from the other: no flash', ev(pg, '__ok.length') == 0 and dot() == '3', dot())
    pg.evaluate("() => { __raf = 0; window.__hold = 1; }"); save(); ok = waits(pg, '__ok.length === 1', 'the flash', 8); time.sleep(.2); r = ev(pg, '__ok[0]')
    check('4 → 0 after a save: the ring flashes green once', ok and r == [1, '600', ''], r)
    if ok:
        d = pg.evaluate(BOX, '#dgDot'); shot(pg, 'DIAG_SHOT', 'diag-show-zero.png', clip=dict(x=0, y=d[1] - 170, width=520, height=230)); check('... no show, no number in it, the mouse goes through', ev(pg, OFF) and dot() == '' and ev(pg, "getComputedStyle($('dgDot')).pointerEvents") == 'none', dot())
        pg.evaluate("() => { window.__hold = 0; dgDot.getAnimations().forEach(a => a.play()); }")
    check('... and is gone, no animation, no frames of its own', waits(pg, "!$('dgDot')", 'gone', 15) and ev(pg, ANIM) == 0 and ev(pg, '__raf') == 0 and ev(pg, '__ok.length') == 1, ev(pg, '__raf'))
    save(); time.sleep(.5); check('0 → 0: no flash', ev(pg, '__ok.length') == 1 and dot() is None)
    put(TS, '[]'); pg.keyboard.type('Q'); time.sleep(.2); gone = dot() is None; save(); check('the edit had taken the errors away already: the flash comes in the place of the ring', gone and waits(pg, '__ok.length === 2', 'the flash', 8), [gone, ev(pg, '__ok.length')])
    check('... and is gone', waits(pg, "!$('dgDot')", 'gone', 15)); pg.keyboard.press('Meta+z'); time.sleep(.2); save(); pg.emulate_media(reduced_motion='reduce'); put(TS, '[]'); save(); time.sleep(.5); check('reduced motion: no flash, nothing stays', ev(pg, '__ok.length') == 2 and dot() is None, dot()); pg.emulate_media(reduced_motion='no-preference')

    # Esc with a window of its own over the show: the window gets it
    put(TS, LINT); ring_click(); pg.evaluate("() => { window.__stay = 0; window.__sessStay = sessStay; window.sessStay = () => { __stay++; sessShow(''); }; sessShow('ask'); ta.focus(); }"); pg.keyboard.press('Escape'); time.sleep(.2)
    check('the session card over the show: Esc is for the card', ev(pg, "__stay === 1 && $('ses').hidden"), ev(pg, '__stay')); pg.keyboard.press('Escape'); check('... the next one for the show', waits(pg, OFF, 'away', 15)); pg.evaluate("() => { sessShow(''); window.sessStay = __sessStay; ta.focus(); }")
    ring_click(); pg.evaluate("() => { uiErr('a message'); ta.focus(); }"); pg.keyboard.press('Escape'); time.sleep(.2); check('an error window over the show: Esc closes it', ev(pg, "uiErrEl.hidden")); pg.keyboard.press('Escape'); wait(pg, OFF, 'away')

    # a place with no text: the empty last line, behind the end of a line (owner, 25.12: an oval in the void)
    restart(); pg.evaluate("() => { ta.setSelectionRange(5, 9); draw(); }"); sel = '[ta.selectionStart, ta.selectionEnd, edBody.scrollTop, document.activeElement === ta]'; was = ev(pg, sel); last = ev(pg, 'nLines')
    put(f"[{{ line: {last}, col: 1, endLine: {last}, endCol: 1, sev: 'error', code: '', msg: 'Parsing error: Unterminated template literal.' }}, {{ line: 3, col: 1, endLine: 3, endCol: 1, sev: 'error', code: '1', msg: 'an empty line' }}, {{ line: 8, col: 90, endLine: 8, endCol: 90, sev: 'error', code: '1', msg: 'behind the end' }}]", '[]')
    for n, dx in ((3, 200), (3, 3), (8, 3), (8, 120)):
        w = pg.evaluate(WORD, n); pg.mouse.move(w[0] + dx, (w[1] + w[3]) / 2); time.sleep(.3); check(f'the mouse where line {n} has no text, +{dx} px: no picture', ev(pg, OFF)); pg.mouse.move(700, 850); wait(pg, OFF, 'away')
    ring_click(); check('... in the show: the phrases, no oval and no thread into the void', ev(pg, "[document.querySelectorAll('.dg-ph').length, document.querySelectorAll('.dg-ov').length]") == [3, 0]); pg.keyboard.press('Escape'); wait(pg, OFF, 'away')
    put(TS, LINT); w = pg.evaluate(WORD, 17); pg.mouse.move((w[0] + w[2]) / 2, (w[1] + w[3]) / 2); wait(pg, "$('dgFull')", 'the text'); f = pg.evaluate(BOX, '#dgFull'); pg.mouse.move(f[0] + 9, f[1] + 9); time.sleep(.2); pg.mouse.move(700, 850); wait(pg, OFF, 'away'); ring_click()
    q = pg.evaluate(BOX, '.dg-ph[data-i="2"]'); pg.mouse.move(q[0] + 20, q[1] + 20); time.sleep(.2); check('neither the mouse nor the show moves the caret, the selection, the focus, the scroll', ev(pg, sel) == was, [was, ev(pg, sel)]); pg.keyboard.press('Escape'); wait(pg, OFF, 'away')

    # an error out of view, more than six of them
    open_file(pg, 'long.tsx'); time.sleep(.5); pg.focus('#ta'); E = lambda n: f"{{ line: {n}, col: 7, endLine: {n}, endCol: 12, sev: 'error', code: '1', msg: 'wrong at {n}' }}"
    put('[' + ','.join(map(E, (3, 200))) + ']', '[]'); ring_click(); r = ev(pg, "[$('dgRing').textContent.trim(), document.querySelectorAll('.dg-ph').length, document.querySelectorAll('.dg-ov').length, document.querySelectorAll('#dgWires g')[1].querySelectorAll('path').length]")
    check('an error out of view: its phrase and the branch to it, no oval, no threads', r == ['2', 2, 1, 1], r); check('... with the number of its line', '200' in ev(pg, "document.querySelector('.dg-ph[data-i=\"1\"] small').textContent"))
    q = pg.evaluate(BOX, '.dg-ph[data-i="1"]'); pg.mouse.click(q[0] + 20, (q[1] + q[3]) / 2); time.sleep(.4); w = pg.evaluate(WORD, 200) if ev(pg, 'hlTop <= 199 && hlTop + hl.children.length > 199') else None; b = pg.evaluate(BOX, '.ed-body')
    check('a click on a phrase: its line is in view, the caret on the error, the show is gone', w and w[1] > b[1] and w[3] < b[3] and ev(pg, 'caret()') == [199, 6] and ev(pg, 'document.activeElement === ta') and ev(pg, OFF), [w, ev(pg, 'caret()')])
    pg.evaluate("() => { edBody.scrollTop = 0; }"); time.sleep(.3); put('[' + ','.join(map(E, range(2, 11))) + ']', '[]'); ring_click()
    r = ev(pg, "[$('dgRing').textContent.trim(), document.querySelectorAll('.dg-ph').length, document.querySelector('.dg-rest').textContent]"); check('nine errors: six phrases, «ещё 3», nine in the ring', r == ['9', 6, 'ещё 3'], r)
    ev(pg, 'gitToggle(true)'); time.sleep(.4); check('the git screen takes it away', ev(pg, OFF)); ev(pg, 'gitToggle(false)'); time.sleep(.3)

    # the wheel over the texts left of the code
    put('[' + ','.join(map(E, (3, 200))) + ']', '[]'); ring_click(); q = pg.evaluate(BOX, '.dg-ph[data-i="0"]'); pg.mouse.move(q[0] + 20, (q[1] + q[3]) / 2); time.sleep(.2); pg.mouse.wheel(0, 120)
    check('the wheel over a phrase scrolls the code, the show goes', waits(pg, 'edBody.scrollTop > 50', 'the scroll', 15) and waits(pg, OFF, 'away', 15), ev(pg, 'edBody.scrollTop')); pg.keyboard.press('Escape'); pg.evaluate("() => { edBody.scrollTop = 0; }"); wait(pg, OFF, 'away'); time.sleep(.3)
    over(3); f = pg.evaluate(BOX, '#dgFull'); pg.mouse.move(f[0] + 20, f[1] + 9); time.sleep(.1); pg.mouse.wheel(0, 120)
    check('... over the full text of one error too', waits(pg, 'edBody.scrollTop > 50', 'the scroll', 15) and waits(pg, OFF, 'away', 15), ev(pg, 'edBody.scrollTop')); pg.mouse.move(700, 850); pg.evaluate("() => { edBody.scrollTop = 0; }"); wait(pg, OFF, 'away')

    # the whole window, and a narrow one: the ring in the lower field, the column always whole
    open_file(pg, 'Table.tsx'); time.sleep(.4); put(TS, LINT); pg.focus('#ta')
    for name, act in (('the whole window', lambda: ev(pg, "document.documentElement.classList.add('edfull')")), ('820 px', lambda: (ev(pg, "document.documentElement.classList.remove('edfull')"), pg.set_viewport_size({'width': 820, 'height': 700})))):
        act(); time.sleep(.8); ev(pg, 'draw()'); d, b = pg.evaluate(BOX, '#dgDot'), pg.evaluate(BOX, '.ed-body')
        check(name + ': the ring is in the window, under the code', d and d[0] >= 0 and d[1] >= b[3] and d[3] <= (900 if 'whole' in name else 700), [d, b])
        f = None
        for _ in range(4):                                                                   # a late frame of the resize takes the picture away: the mouse comes again
            q = pg.evaluate(WORD, 17); pg.mouse.move(q[2] - 3, (q[1] + q[3]) / 2); ok = waits(pg, "!!$('dgFull')", 'the text', 15); time.sleep(.4); f = pg.evaluate(BOX, '#dgFull')
            if ok and f: break
            pg.mouse.move(700, 690); time.sleep(.4)
        check(name + ': the text is whole in the window', ok and f and f[0] >= 0 and f[2] <= 1440 and f[2] - f[0] > 180, f)
        shot(pg, 'DIAG_SHOT', f"diag-show-{'full' if 'whole' in name else '820'}.png"); pg.mouse.move(700, 690); wait(pg, GONE, 'the picture to go')
    pg.set_viewport_size({'width': 1440, 'height': 900}); time.sleep(.5); pg.emulate_media(reduced_motion='reduce'); over(17); time.sleep(.3)
    check('reduced motion: nothing turns', ev(pg, ANIM) == 0, ev(pg, ANIM))
    over(17); ev(pg, 'show(null)'); check('no file at all: no ring, no picture', waits(pg, GONE, 'gone', 15) and dot() is None, dot())
    check('a clean console', not pg.errs, pg.errs)
done('diag_show')
