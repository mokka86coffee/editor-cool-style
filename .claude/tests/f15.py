# F15: after a save, what TypeScript and ESLint say about the file marks its place in the line, red or yellow, the text only in a bubble
# over the line (js/editor/diag.js, spots.js, op `diag`; Р1, Р2). Nothing before the save, no `diag` while typing; fixed and saved: gone;
# an edited line loses its mark; a .go file asks nothing; a Live value and a mark share a line; typing 30 keys in 5000 lines with 50 messages within +25 % of typing without them.
# ESLint here is a stub module in node_modules/eslint (the real one is not on this machine).
#   python3 .claude/tests/f15.py        (F15_SHOT=<dir>: f15-a.png «лёд» + Martian Mono + one size up, f15-b.png the lines ×2, f15-c.png default theme)
import json, subprocess
from beacon_test import *

need_ts('f15')
STUB = r"""class ESLint {
  constructor(o) { this.cwd = o.cwd; }
  async lintText(text, o) {
    const messages = [];
    text.split('\n').forEach((l, i) => {
      let c = l.indexOf('console.log'); if (c >= 0) messages.push({ line: i + 1, column: c + 1, endLine: i + 1, endColumn: c + 12, severity: 1, message: 'Unexpected console statement.', ruleId: 'no-console' });
      c = l.indexOf('useCallback('); const e = l.lastIndexOf('[');
      if (c >= 0 && e > c) messages.push({ line: i + 1, column: e + 1, endLine: i + 1, endColumn: l.lastIndexOf(']') + 2, severity: 1, ruleId: 'react-hooks/exhaustive-deps',
        message: "React Hook useCallback has a missing dependency: 'onSelect'. Either include it or remove the dependency array. If 'onSelect' changes too often, find the parent component that defines it and wrap that definition in useCallback." });
    });
    return [{ filePath: o.filePath, messages }];
  }
}
module.exports = { ESLint };
"""
APP = "const a = 2;\nexport const b = a * 3;\n"
SCREEN = """import { useCallback, useState } from './react';

type Props = { title: string; items: string[]; onSelect: (value: string, index: number) => void; highlighted?: boolean };

export function SignalList({ title, items, onSelect, highlighted = false }: Props) {
  const [filter, setFilter] = useState(''); // what the user has typed into the search field above the list of signals
  const pick = useCallback((value: string, index: number) => { if (highlighted) onSelect(value, index); }, [highlighted]);
  const count: number = title;
  console.log('render', title, filter);
  const visible = items.filter((item) => item.toLowerCase().includes(filter.toLowerCase()) && item.length > 0 && !item.startsWith('#') && !item.endsWith('~'));
  return visible.map((value, index) => { pick(value, index); setFilter(value); return count; });
}
"""
REACT = ("export function useState<T>(v: T): [T, (v: T) => void] { return [v, () => {}]; }\n"
         "export function useCallback<T>(f: T, deps: unknown[]): T { return f; }\n")
def tsl(n, errs, warns=()):                                                                   # n lines: a TypeScript error on each of errs, an ESLint warning on each of warns
    return ''.join(f"export const error_on_line_{i}: number = 'line {i}';\n" if i in errs else f'console.log({i});\n' if i in warns else f'export const v{i} = {i};\n' for i in range(1, n + 1))
BIG = ''.join((f'console.log({i});\n' if 2440 <= i < 2540 and i % 2 == 0 else f'export const v{i} = {i};\n') for i in range(5000))
d = project({'tsconfig.json': TSCONFIG,
             'package.json': '{"name":"p"}', 'node_modules/eslint/package.json': '{"name":"eslint","main":"index.js"}', 'node_modules/eslint/index.js': STUB,
             'app.ts': APP, 'live.js': 'const a = 2;\nconsole.log(a * 3);\n', 'screen.tsx': SCREEN, 'react.ts': REACT, 'big.ts': BIG, 'pins.ts': tsl(40, {8, 28}, {18}), 'two.ts': tsl(40, {15, 16, 25}), 'five.ts': tsl(40, {24, 25, 26, 27, 28}), 'top.ts': tsl(30, {1, 2}),
             'app.go': 'package main\n\nfunc main() {\n}\n'})
link_ts(d)
SHOT = os.environ.get('F15_SHOT')

def frame(pg): pg.evaluate("new Promise(r => requestAnimationFrame(() => requestAnimationFrame(() => r())))")
NOTES = """(() => { const out = new Map(); for (const u of hl.querySelectorAll('.sp-u, .sp-line')) { const L = [...hl.children].indexOf(u.closest('.l')) + hlTop + 1;
  const sev = u.classList.contains('error') ? 'error' : 'warn', o = out.get(L) || [L, '', cur.dg && cur.dg.by && cur.dg.by.has(L) ? [...new Set(cur.dg.by.get(L).map(dgText))].join(' | ') : ''];
  if (!o[1].includes(sev)) o[1] += (o[1] ? ' ' : '') + sev; out.set(L, o); } return [...out.values()].sort((a, b) => a[0] - b[0]); })()"""
def notes(pg): frame(pg); return ev(pg, NOTES)   # Р2: [line, the marks' severities, its messages] for each marked line in view
def lines_with(pg, want, t=20):
    end = time.time() + t
    while time.time() < end:
        n = notes(pg)
        if want(n): return n
        time.sleep(.15)
    return notes(pg)
def beacons(pg): frame(pg); return ev(pg, "mmap.shown ? [...document.querySelectorAll('#map .mdg')].map(b => [+b.dataset.line, b.classList.contains('error') ? 'error' : 'warn']) : null")   # the minimap's beacons
def to_end_of(pg, line):
    ev(pg, f"(() => {{ ta.focus(); const i = {line} < nLines ? starts[{line}] - 1 : ta.value.length; ta.setSelectionRange(i, i); }})()")

binary = build()
with browser() as br:
    srv = start(binary, d, cwd=REPO)
    pg = page(br, srv.url, OPS); ready(pg)
    open_file(pg, 'app.ts'); time.sleep(.3)
    check('opening a file: no `diag`', ops(pg, 'diag') == 0, ops(pg, 'diag'))

    to_end_of(pg, 3); pg.keyboard.type("console.log(b);\nconst n: number = 'x';\n"); time.sleep(.5)
    check('typing: no `diag`, no messages', ops(pg, 'diag') == 0 and notes(pg) == [], [ops(pg, 'diag'), notes(pg)])
    t0 = time.time(); save(pg)
    n = lines_with(pg, lambda n: len(n) == 2)
    print(f'      both messages {time.time() - t0:.2f} s after the save (TypeScript warm from the project open)')
    check('after the save: ESLint on line 3, TypeScript on line 4', [x[0] for x in n] == [3, 4] and 'warn' in n[0][1] and 'Unexpected console' in n[0][2]
          and 'error' in n[1][1] and "not assignable" in n[1][2], n)
    check('two requests, one per source', ops(pg, 'diag') == 2, ops(pg, 'diag'))
    asked = ev(pg, "__sent.filter(x => x[0] === 'diag')")
    check('Р68: `diag` goes without the text, the server reads the saved file', asked and all(x[2] == 0 and x[3] < 300 for x in asked), asked)
    b = beacons(pg); check('the minimap: a yellow beacon on line 3, a red one on line 4', b == [[3, 'warn'], [4, 'error']], b)
    check('Р2: the place of each range marked, no message text and no dot in the lines', ev(pg, "document.querySelectorAll('#hl .sp-u').length") == 2
          and ev(pg, "!hl.querySelector('.dg, .dg-dot, .dg-u') && !/Unexpected console|not assignable/.test(hl.textContent)"), ev(pg, "hl.innerHTML.slice(0, 600)"))
    SH = "(sel => (e => e && getComputedStyle(e).boxShadow)(hl.querySelector(sel)))"
    check('Р2: the error red, the warning yellow', '255, 110, 92' in (ev(pg, f"{SH}('.sp-u.error')") or '') and '255, 214, 74' in (ev(pg, f"{SH}('.sp-u.warn')") or ''), [ev(pg, f"{SH}('.sp-u.error')"), ev(pg, f"{SH}('.sp-u.warn')")])

    sent = ops(pg, 'diag'); to_end_of(pg, 5); pg.keyboard.type('// more words'); time.sleep(.4)
    check('typing after the save: no `diag`', ops(pg, 'diag') == sent)
    n = notes(pg); check('an edit below the messages: they stay', [x[0] for x in n] == [3, 4], n)
    [key(pg, 'Meta+z', .05) for _ in range(30) if ev(pg, 'cur.dirty')]; n = notes(pg)
    check('undone back to the saved text: both still there', len(n) == 2, [n, text(pg)[-30:]])
    to_end_of(pg, 4); pg.keyboard.type(' '); n = notes(pg)
    check('an edit of the TypeScript line: its mark goes, the line above keeps its own', [x[0] for x in n] == [3], n)
    b = beacons(pg); check('the minimap: the beacon of the edited line goes, the one above stays', b == [[3, 'warn']], b)
    ev(pg, "(() => { ta.focus(); ta.select(); })()"); pg.keyboard.insert_text(APP + "const n: number = 1;\n"); save(pg)
    n = lines_with(pg, lambda n: n == [])
    check('fixed and saved: gone', n == [] and ops(pg, 'diag') == sent + 2, [n, ops(pg, 'diag')])
    b = beacons(pg); check('the minimap: no beacons left', b == [], b)

    # Р68: the file on the disk is not the one that was saved (another program wrote it since): asked again with the page's text, never answered for the other one
    ev(pg, "(() => { __sent.length = 0; const m = cur.mtime; cur.mtime = m - 5; dgSaved(cur, cur.saved + 'const late: number = \\'x\\';\\n'); cur.mtime = m; })()")
    ln = ev(pg, "cur.saved.split('\\n').length"); wait(pg, "cur.dg.by && cur.dg.by.size", 'an answer for the text of the page', 15)
    asked = ev(pg, "__sent.filter(x => x[0] === 'diag').map(x => [x[1], x[2] > 0])")
    check('Р68: another file on the disk: asked by the text, the answer is for it', ev(pg, "[...cur.dg.by.keys()]") == [ln] and asked.count(['ts', True]) == 1 and asked.count(['ts', False]) == 1, [asked, ln, ev(pg, "[...cur.dg.by.keys()]")])

    open_file(pg, 'app.go'); sent = ops(pg, 'diag'); to_end_of(pg, 3); pg.keyboard.type('\n\tprintln(1)'); save(pg); time.sleep(.5)
    check('a .go file: no `diag`', ops(pg, 'diag') == sent, ops(pg, 'diag') - sent)

    open_file(pg, 'live.js'); time.sleep(.2); ev(pg, "$('liveBtn').click()"); time.sleep(.3); to_end_of(pg, 2); pg.keyboard.type(' '); save(pg)
    wait(pg, "document.querySelector('#hl .lv') && document.querySelector('#hl .sp-u, #hl .sp-line')", 'Live value and mark', 15); frame(pg)
    r = ev(pg, """(() => { const g = document.querySelector('#hl .sp-u, #hl .sp-line'), l = g && g.closest('.l'), v = l && l.querySelector('.lv'); if (!v) return null;
      return [v.textContent, l.textContent, !!l.querySelector('.dg, .dg-dot')]; })()""")
    check('Live value and the mark on one line, no message text in it', r and '6' in r[0] and 'Unexpected' not in r[1] and not r[2], r)
    ev(pg, "$('liveBtn').click()")
    open_file(pg, 'app.ts'); open_file(pg, 'live.js'); frame(pg)
    check('back to the tab: its own messages again', len(notes(pg)) == 1, notes(pg))

    open_file(pg, 'big.ts'); time.sleep(.4); to_end_of(pg, 1); pg.keyboard.type(' '); save(pg)
    wait(pg, "cur.dg && cur.dg.by && cur.dg.by.size === 50", '50 messages', 15)
    TYPE = """async () => { ta.focus(); ta.setSelectionRange(starts[2530], starts[2530]); document.execCommand('insertText', false, '\\n'); ta.setSelectionRange(starts[2530], starts[2530]);
      edBody.scrollTop = 2470 * LH; await new Promise(r => requestAnimationFrame(() => r()));
      let s = 0; const w = 'v' + 'a'.repeat(29); for (let k = 0; k < 30; k++) { const t0 = performance.now(); document.execCommand('insertText', false, w[k]);
        await new Promise(r => requestAnimationFrame(() => r())); s += performance.now() - t0; await new Promise(r => setTimeout(r, 40)); } return [s, document.querySelectorAll('#hl .sp-u, #hl .sp-line').length]; }"""
    ev(pg, "window.__dg = cur.dg"); on, off, seen = [], [], []
    for want in (0, 1, 1, 0, 0, 1, 1, 0):
        ev(pg, f"cur.dg = {'__dg' if want else 'null'}; if (cur.dg) cur.dg.edit = -1"); time.sleep(.3); r = pg.evaluate(TYPE); (on if want else off).append(r[0]); want and seen.append(r[1]); time.sleep(.3)
    med = lambda x: sorted(x)[len(x) // 2 - 1:len(x) // 2 + 1]; ta_, tb = sum(med(off)) / 2, sum(med(on)) / 2
    print(f'      typing 30 keys in 5000 lines (input to next frame): no messages {ta_:.1f} ms, 50 messages {tb:.1f} ms, in view {seen}')
    check('5000 lines: messages in view while typing', all(x > 5 for x in seen), seen)
    check('5000 lines: typing with 50 messages within +25 % (or +2 ms) of typing without', tb <= max(ta_ * 1.25, ta_ + 2), [off, on])

    # Р2 · no message text in the line, no dot on the edge (D158, D163 cancelled 2026-12-18): the place itself is marked, the text is in the bubble
    open_file(pg, 'screen.tsx'); to_end_of(pg, 11); pg.keyboard.type(' '); save(pg); lines_with(pg, lambda n: len(n) == 3)
    ev(pg, "(() => { ta.setSelectionRange(0, 0); edBody.scrollLeft = 0; queueDraw(); })()"); frame(pg)
    pg.focus('#ta'); key(pg, 'Escape')                                                          # the bubbles left by the save go: the checks below are of the single #dgTip
    check('Р2: no message text and no dot in the lines', ev(pg, "!hl.querySelector('.dg, .dg-dot, .dg-u') && ![...cur.dg.by.values()].flat().some(m => hl.textContent.includes(dgText(m).slice(0, 20)))"), ev(pg, "hl.textContent.slice(0, 300)"))
    TIP = "(() => { const t = document.getElementById('dgTip'); return t && !t.hidden ? t.textContent : null; })()"
    FULL = "(L => [...new Set(cur.dg.by.get(L).map(dgText))].join(''))"                       # the bubble: all the line's messages
    # Р1 · the mouse over the marked place of a message: the bubble rises over the line with all its messages; the caret on the line: the same
    MARK = '#hl .sp-u, #hl .sp-line'
    PLACES = f"""[...hl.querySelectorAll('{MARK}')].map(u => {{ const r = u.getBoundingClientRect(), l = u.closest('.l'), lr = l.getBoundingClientRect();
      const y = (lr.top + lr.bottom) / 2; let x = null; for (let k = Math.max(r.left, lr.left) + 3; k < r.right - 1 && x === null; k += 3) if (document.elementFromPoint(k, y) === ta) x = k;   // a point the textarea gets (not under a panel)
      return {{ line: [...hl.children].indexOf(l) + hlTop + 1, x, y, top: lr.top, bottom: lr.bottom, cls: u.className, cx: u.classList.contains('sp-u') ? (r.left + r.right) / 2 : null }}; }}).filter(p => p.x !== null)"""
    def places(pg): frame(pg); return ev(pg, PLACES)
    SETTLED = "(t => t && !t.hidden && t.getAnimations().every(a => a.playState === 'finished'))(document.getElementById('dgTip'))"
    def place_tip(pg, p):
        pg.mouse.move(p['x'], p['y']); ok = waits(pg, SETTLED, 'the bubble on the place')
        return ok and ev(pg, "(t => { const r = t.getBoundingClientRect(); return { text: t.textContent, top: r.top, bottom: r.bottom, down: t.classList.contains('down') }; })(document.getElementById('dgTip'))")
    ev(pg, "ta.focus()"); ps = places(pg)
    check('Р1: marked places in view (the long line\'s one is past the field\'s right edge)', len(ps) >= 2, ps)
    for p in ps:
        t = place_tip(pg, p); full = ev(pg, f"{FULL}({p['line']})")
        check(f"Р1: the mouse over the place on line {p['line']}: the bubble with the line's messages", t and t['text'] == full, [t, full])
        check(f"Р1: line {p['line']}: the bubble over the line (under it only with no room above)", t and (t['bottom'] <= p['top'] + .5 or t['down'] and t['top'] >= p['bottom'] - .5), [t, p])
        pg.mouse.move(5, 5); check(f"Р1: line {p['line']}: the mouse off the place: the bubble goes", waits(pg, f"{TIP} === null", 'the bubble to go'), ev(pg, TIP))
    p = ps[-1]; full = ev(pg, f"{FULL}({p['line']})")
    ev(pg, f"(() => {{ ta.focus(); ta.setSelectionRange(starts[{p['line'] - 1}], starts[{p['line'] - 1}]); queueDraw(); }})()")
    check('Р1: the caret on a line with a message: the same bubble', waits(pg, f"{TIP} === {json.dumps(full)}", 'the caret bubble'), [ev(pg, TIP), full])
    pg.keyboard.press('Shift'); frame(pg); check('Р1: a key on that line: the bubble stays with the caret', ev(pg, TIP) == full, ev(pg, TIP))
    ev(pg, "(() => { ta.setSelectionRange(0, 0); queueDraw(); })()")
    check('Р1: the caret off the line: the bubble goes', waits(pg, f"{TIP} === null", 'the caret bubble to go'), ev(pg, TIP))
    # Р2 · a message over three lines marks all three (the first from its column, the rest whole); one with no column marks the whole line
    ev(pg, """(() => { const dg = cur.dg; dg.ts = dg.ts.concat([{ line: 2, col: 1, endLine: 4, endCol: 5, sev: 'error', msg: 'spans <b>three</b> lines' },
      { line: 12, col: 0, sev: 'warn', msg: 'no place known' }]); dgIndex(dg); queueDraw(); })()"""); n = notes(pg); by = {x[0]: x for x in n}
    check('Р2: an error over three lines marks all three, red', all(L in by and by[L][1] == 'error' for L in (2, 3, 4)), n)
    check('Р2: ... the lines after the first marked whole', ev(pg, "[3, 4].every(L => hl.children[L - 1 - hlTop].querySelector('.sp-line.error'))"))
    check('Р2: no known place: the whole line, yellow for a warning', ev(pg, "!!hl.children[12 - 1 - hlTop].querySelector('.sp-line.warn')") and '255, 214, 74' in (ev(pg, f"{SH}('.sp-line.warn')") or ''), n)
    p = [x for x in places(pg) if x['line'] == 3]; t = p and place_tip(pg, p[0])
    h = ev(pg, "(t => ({ tags: [...t.querySelectorAll('*')].filter(e => e.textContent).length, text: t.textContent }))(document.getElementById('dgTip'))")
    check('Р2: the mouse on the second line of the three: its bubble; markup shows as text', t and h['text'] == 'spans <b>three</b> lines' and h['tags'] == 0, [t, h])
    pg.mouse.move(5, 5); ev(pg, "(() => { const dg = cur.dg; dg.ts = dg.ts.filter(m => !/three|no place/.test(m.msg)); dgIndex(dg); queueDraw(); })()"); n0 = len(notes(pg))
    # D164 · the bubble is a comic speech bubble: wraps in a compact box (about 36–44 characters), stays inside the window, a tail toward the place,
    # the border in the colour of its severity; it rises above the line (below only with no room above) and never covers it.
    BUB = """(dx => { const t = document.getElementById('dgTip'); if (!t || t.hidden) return null; const r = t.getBoundingClientRect(), cs = getComputedStyle(t), tl = getComputedStyle(t, '::before');
      const s = document.createElement('span'); s.style.cssText = 'position:fixed;white-space:pre;font:' + cs.font + ';letter-spacing:' + cs.letterSpacing; s.textContent = '0'.repeat(44); document.body.append(s);
      const w44 = s.getBoundingClientRect().width; s.remove(); const lh = parseFloat(cs.lineHeight), tx = r.left + parseFloat(tl.left) + parseFloat(tl.width) / 2;
      return { sev: t.className.split(' ')[0], len: t.textContent.length, w: r.width, h: r.height, lh, w44, box: [r.left, r.top, r.right, r.bottom], win: [innerWidth, innerHeight],
        tail: tl.content !== 'none' && tl.content !== '' ? Math.abs(tx - dx) : null, border: cs.borderTopColor }; })"""
    def bubble(pg, p, where):
        pg.mouse.move(p['x'], p['y']); waits(pg, SETTLED, 'the bubble to settle')
        b = ev(pg, f"{BUB}({p['cx'] or p['x']})")
        check(f'{where}: the bubble wraps a long message (more than one line, no wider than ~88 characters: шаг 3, ×2)', b and (b['len'] < 90 or b['h'] > b['lh'] * 1.6) and b['w'] <= b['w44'] * 2 + 40, b)
        check(f'{where}: the bubble stays inside the window', b and b['box'][0] >= 0 and b['box'][1] >= 0 and b['box'][2] <= b['win'][0] and b['box'][3] <= b['win'][1], b)
        check(f'{where}: the bubble has a tail toward the place', b and b['tail'] is not None and b['tail'] <= (10 if p['cx'] else 60), b)
        above = b and b['box'][3] <= p['top'] + .5; below = b and b['box'][1] >= p['bottom'] - .5 and p['top'] - b['h'] - 14 < ev(pg, 'edBody.getBoundingClientRect().top') + 4
        check(f'{where}: the bubble pops up above the line (below only with no room above), never over it', above or below, [b, p])
        col = {'error': 'rgb(255, 110, 92)', 'warn': 'rgb(255, 214, 74)'}
        check(f'{where}: the border in the colour of the severity', b and b['sev'] in col and b['border'].replace('rgba', 'rgb').startswith(col[b['sev']][:-1]), b)
        pg.mouse.move(5, 5); waits(pg, f"{TIP} === null", 'the bubble to go')
    pg.set_viewport_size({'width': 760, 'height': 900}); wait(pg, "innerWidth === 760", 'the window to narrow')
    ev(pg, "(() => { ta.setSelectionRange(0, 0); edBody.scrollLeft = 0; queueDraw(); })()"); ps = places(pg)
    check('760 px: marked places in view, no text and no dot', ps and ev(pg, "!hl.querySelector('.dg, .dg-dot')"), ps)
    for p in ps: bubble(pg, p, '760 px')
    if ps:
        ev(pg, """(() => { const dg = cur.dg; edBody.scrollTop = 0; dg.ts = dg.ts.concat([{ line: 1, col: 1, endCol: 7, sev: 'error', msg: 'on the first line: no room above it inside the field' }]); dgIndex(dg); queueDraw(); })()""")
        top = [y for y in places(pg) if y['line'] == 1]; d = top and place_tip(pg, top[0]); b = ev(pg, 'edBody.getBoundingClientRect().top')
        check('760 px: no room above the line inside the field: the bubble opens down, under the line, not over the panels above', d and d['down'] and d['top'] >= top[0]['bottom'] - .5, [top, d, b])
        ev(pg, "(() => { const dg = cur.dg; dg.ts = dg.ts.filter(m => m.line !== 1); dgIndex(dg); queueDraw(); })()")
        pg.mouse.move(5, 5); ev(pg, "(() => { edBody.scrollTop = 0; queueDraw(); })()"); frame(pg)
        L = ps[0]['line']; ev(pg, f"(() => {{ const m = new Map(cur.dg.by); m.set({L}, [Object.assign({{}}, cur.dg.by.get({L})[0], {{ sev: 'error', msg: '<img src=x onerror=window.__dgx=1>' }})]); dgTipShow(m, {L}, true); }})()")
        h = ev(pg, "(t => ({ img: !!t.querySelector('img'), text: t.textContent, x: !!window.__dgx }))(document.getElementById('dgTip'))")
        check('a message with markup shows as text in the bubble (no img element)', not h['img'] and '<img' in h['text'] and not h['x'], h)
        ev(pg, "dgTipHide()"); p = places(pg)[0]; place_tip(pg, p)
        pg.keyboard.press('Shift')
        check('a key pressed with the mouse still: the bubble goes', waits(pg, f"{TIP} === null", 'the tip to go'), ev(pg, TIP))
        pg.mouse.move(5, 5)
        check('the mouse gone: no bubble', waits(pg, f"{TIP} === null", 'no tip'), ev(pg, TIP))
        place_tip(pg, p); ev(pg, "edBody.scrollLeft = 40")
        check('scrolled sideways: the bubble goes', waits(pg, f"{TIP} === null", 'the tip to go on scroll'), ev(pg, TIP)); pg.mouse.move(5, 5)
    pg.set_viewport_size({'width': 1440, 'height': 900}); wait(pg, "innerWidth === 1440", 'the window to widen'); ev(pg, "(() => { edBody.scrollLeft = 0; queueDraw(); })()")
    check('wide again: the same marks', len(notes(pg)) == n0, notes(pg))
    for p in places(pg)[:1]: ev(pg, "ta.focus()"); bubble(pg, p, '1440 px')
    # Подсказки после сохранения, правка 1: after a save every place in view gets its own bubble (#dgPins), wherever the caret is; a key takes them away
    PINS = """[...document.querySelectorAll('#dgPins .dg-pin:not([hidden])')].map(e => { const r = e.getBoundingClientRect(), cs = getComputedStyle(e), tl = getComputedStyle(e, '::before');
      return { line: +e.dataset.line, sev: e.classList.contains('warn') ? 'warn' : 'error', text: e.textContent, box: [r.left, r.top, r.right, r.bottom], on: e.classList.contains('on'),
        down: e.classList.contains('down'), stk: e.classList.contains('stk'), border: cs.borderTopColor,
        lead: (l => l && getComputedStyle(l).display !== 'none' ? (b => [b.left, b.top, b.right, b.bottom])(l.getBoundingClientRect()) : null)(e.querySelector('.lead')),
        tx: tl.content !== 'none' && tl.content !== '' && tl.display !== 'none' ? r.left + parseFloat(tl.left) + parseFloat(tl.width) / 2 : null }; }).sort((a, b) => a.line - b.line)"""
    PSET = "[...document.querySelectorAll('#dgPins .dg-pin:not([hidden])')].every(e => e.getAnimations().every(a => a.playState === 'finished'))"
    NPINS = "document.querySelectorAll('#dgPins .dg-pin:not([hidden])').length"
    def pins(pg): frame(pg); waits(pg, PSET, 'the bubbles to settle'); return ev(pg, PINS)
    def pins_n(pg, k): waits(pg, f"{NPINS} === {k}", f'{k} bubbles', 15); return pins(pg)
    def save_at(pg, name):                                                                   # the caret at the end of line 1 (no message there), a space, a save
        open_file(pg, name); time.sleep(.3); ev(pg, "(() => { edBody.scrollTop = 0; edBody.scrollLeft = 0; })()"); to_end_of(pg, 1); pg.keyboard.type(' '); save(pg)
    pg.mouse.move(5, 5); save_at(pg, 'pins.ts'); ps = pins_n(pg, 3); pl = {q['line']: q for q in places(pg)}
    check('после сохранения: пузырёк у каждого места (8, 18, 28), каретка на строке 1 без сообщений', [p['line'] for p in ps] == [8, 18, 28] and ev(pg, TIP) is None, [ps, ev(pg, TIP)])
    for p in ps:
        q = pl.get(p['line']); full = ev(pg, f"{FULL}({p['line']})")
        check(f"... строка {p['line']}: все сообщения строки, хвостик к месту, над строкой (под ней только без места сверху)", q and p['text'] == full and p['tx'] is not None
              and abs(p['tx'] - (q['cx'] or q['x'])) <= 10 and (p['box'][3] <= q['top'] + .5 or p['down'] and p['box'][1] >= q['bottom'] - .5), [p, q, full])
    check('... предупреждение — жёлтый пузырёк, ошибки — красные', [p['sev'] for p in ps] == ['error', 'warn', 'error'] and '255, 214, 74' in ps[1]['border'], ps)
    ev(pg, "ta.blur()"); check('... blur: пузырьки остаются', len(pins(pg)) == 3, pins(pg))
    ev(pg, "(() => { ta.focus(); ta.setSelectionRange(starts[7], starts[7]); queueDraw(); })()"); frame(pg)
    check('... каретка на строке 8 с пузырьком: #dgTip его не повторяет', ev(pg, TIP) is None and len(pins(pg)) == 3, [ev(pg, TIP), pins(pg)])
    pg.mouse.move(pl[8]['x'], pl[8]['y']); time.sleep(.1); pg.mouse.move(pl[8]['x'] + 1, pl[8]['y']); time.sleep(.3); ps = pins(pg)
    check('... мышь на месте строки 8: её пузырёк выделен, второго нет', [p['line'] for p in ps if p['on']] == [8] and ev(pg, TIP) is None, [[p['on'] for p in ps], ev(pg, TIP)])
    pg.mouse.move(5, 5); time.sleep(.1); key(pg, 'ArrowDown')
    check('... клавиша: пузырьки уходят', waits(pg, f"{NPINS} === 0", 'the bubbles to go'), pins(pg))
    save_at(pg, 'pins.ts'); ps = pins_n(pg, 3); check('... новое сохранение: снова у всех мест', [p['line'] for p in ps] == [8, 18, 28], ps)
    ev(pg, "edBody.scrollTop = 3 * LH"); frame(pg); k0 = ev(pg, NPINS); time.sleep(.4); ps = pins(pg)
    check('... прокрутка: уходят сразу и возвращаются после остановки у видимых строк', k0 == 0 and [p['line'] for p in ps] == [8, 18, 28], [k0, ps])
    key(pg, 'Escape'); ev(pg, "(() => { ta.focus(); ta.setSelectionRange(starts[27], starts[27]); queueDraw(); })()"); full = ev(pg, f"{FULL}(28)")
    check('... пузырьки ушли: каретка на строке 28 — прежний пузырёк каретки', ev(pg, NPINS) == 0 and waits(pg, f"{TIP} === {json.dumps(full)}", 'the caret bubble'), [ev(pg, NPINS), ev(pg, TIP)])
    ev(pg, "(() => { ta.setSelectionRange(0, 0); queueDraw(); })()")
    # Подсказки после сохранения, правка 2: bubbles that would overlap stand in a column, in line order, off the group's lines; the lowest keeps the
    # comic tail, the rest a line number and a thin lead to their place; at the top edge the column goes under the group; all inside the field
    def stack(where, ps, lines):
        pl = {q['line']: q for q in places(pg)}; f = ev(pg, "spotPins.field()")
        check(f'{where}: a bubble for each of {lines}', sorted(p['line'] for p in ps) == lines, ps)
        if sorted(p['line'] for p in ps) != lines: return
        cut = lambda a, b: a[0] < b[2] and b[0] < a[2] and a[1] < b[3] and b[1] < a[3]
        check(f'{where}: no two bubbles overlap', not any(cut(a['box'], b['box']) for i, a in enumerate(ps) for b in ps[i + 1:]), [p['box'] for p in ps])
        check(f'{where}: top to bottom in line order', [p['line'] for p in sorted(ps, key=lambda p: p['box'][1])] == lines, [[p['line'], p['box'][1]] for p in ps])
        t0, t1 = min(pl[L]['top'] for L in lines), max(pl[L]['bottom'] for L in lines)
        check(f'{where}: none over the lines of its group', all(p['box'][3] <= t0 + .5 or p['box'][1] >= t1 - .5 for p in ps), [[p['box'], t0, t1] for p in ps])
        check(f'{where}: all inside the field (less the minimap)', all(p['box'][0] >= f['left'] - .5 and p['box'][2] <= f['right'] + .5 and p['box'][1] >= f['top'] - .5 and p['box'][3] <= f['bottom'] + .5 for p in ps), [f, [p['box'] for p in ps]])
        tl = [p for p in ps if p['tx'] is not None]
        check(f'{where}: one keeps the tail, to its own place', len(tl) == 1 and abs(tl[0]['tx'] - (pl[tl[0]['line']]['cx'] or pl[tl[0]['line']]['x'])) <= 10, [[p['line'], p['tx']] for p in ps])
        st = [p for p in ps if p['tx'] is None]
        check(f'{where}: each of the rest: a lead ending at its own place', all(p['stk'] and p['lead'] and p['lead'][1] <= pl[p['line']]['bottom'] + .5 and p['lead'][3] >= pl[p['line']]['top'] - .5
              and min(abs(p['lead'][0] - pl[p['line']]['cx']), abs(p['lead'][2] - pl[p['line']]['cx'])) <= 16 for p in st), [[p['line'], p['lead'], pl[p['line']]['top'], pl[p['line']]['cx']] for p in st])
    pg.mouse.move(5, 5); save_at(pg, 'two.ts'); ps = pins_n(pg, 3)
    stack('две соседние строки (15, 16)', [p for p in ps if p['line'] in (15, 16)], [15, 16])
    check('... отдельная строка 25: свой пузырёк с хвостиком', [p['tx'] is not None and not p['stk'] for p in ps if p['line'] == 25] == [True], ps)
    shot(pg, 'TIPS_SHOT', 'two.png')
    key(pg, 'Escape'); save_at(pg, 'five.ts'); ps = pins_n(pg, 5); stack('пять подряд (24–28)', ps, [24, 25, 26, 27, 28])
    shot(pg, 'TIPS_SHOT', 'five.png')
    pg.set_viewport_size({'width': 760, 'height': 900}); wait(pg, "innerWidth === 760", 'the window to narrow'); time.sleep(.4); ps = pins_n(pg, 5)
    stack('760 px: пять подряд', ps, [24, 25, 26, 27, 28])
    pg.set_viewport_size({'width': 1440, 'height': 900}); wait(pg, "innerWidth === 1440", 'the window to widen')
    key(pg, 'Escape'); save_at(pg, 'top.ts'); ps = pins_n(pg, 2); stack('у верхнего края (строки 1, 2)', ps, [1, 2])
    check('... столбик под группой', all(p['box'][1] >= (places(pg) or [{'bottom': 0}])[-1]['bottom'] - .5 for p in ps), ps)
    key(pg, 'Escape'); ev(pg, "(() => { ta.setSelectionRange(0, 0); queueDraw(); })()")
    # Подсказки, шаг 3 (owner: «раза в два сделай шире подсказки»): the bubble's widest is twice the old 42ch, never past the field; a short one keeps its text's width
    LONG = ("Argument of type '{ id: string; title: string; items: Signal[]; onSelect: (value: string) => void; }' is not assignable to parameter of type 'Props'. "
            "Object literal may only specify known properties, and 'onSelect' does not exist in type 'Props'. Did you mean to write 'onSelectItem'? The expected type comes from property 'props' declared here.")
    W42 = "(t => { const s = document.createElement('span'), cs = getComputedStyle(t); s.style.cssText = 'position:fixed;white-space:pre;font:' + cs.font + ';letter-spacing:' + cs.letterSpacing; s.textContent = '0'.repeat(42); document.body.append(s); const w = s.getBoundingClientRect().width; s.remove(); return w; })"
    def wide(where, sel, k):
        b = ev(pg, f"(t => {{ const r = t.getBoundingClientRect(), f = spotPins.field(); return {{ w: r.width, h: r.height, l: r.left, r: r.right, lh: parseFloat(getComputedStyle(t).lineHeight), w42: {W42}(t), f: [f.left, f.right] }}; }})(document.querySelector('{sel}'))")
        check(f'{where}: a long message: wider than 1.6 × the old 42ch or as wide as the field, at most twice it', b['w'] > min(b['w42'] * 1.6, b['f'][1] - b['f'][0] - 14) and b['w'] <= b['w42'] * 2 + 30, b)
        check(f'{where}: ... about half the lines (≤ {k})', b['h'] <= b['lh'] * k + 20, b)
        check(f'{where}: ... inside the field, left and right', b['l'] >= b['f'][0] - .5 and b['r'] <= b['f'][1] + .5, b)
    ev(pg, f"(() => {{ const dg = cur.dg; edBody.scrollTop = 0; window.__ts = dg.ts; dg.lint = []; dg.ts = [{{ line: 12, col: 0, sev: 'error', msg: {json.dumps(LONG)} }}, {{ line: 20, col: 0, sev: 'warn', msg: 'short one, 20 chars' }}]; dgIndex(dg); queueDraw(); }})()")
    q = [x for x in places(pg) if x['line'] == 12]; q and place_tip(pg, q[0]); wide('#dgTip', '#dgTip', 6)
    pg.mouse.move(5, 5); waits(pg, f"{TIP} === null", 'the tip to go')
    ev(pg, "(() => { cur.dg.pins = true; queueDraw(); })()"); ps = pins(pg)
    check('после сохранения: the long message has its bubble', [p['line'] for p in ps] == [12, 20], ps)
    if [p for p in ps if p['line'] == 12]: wide('после сохранения', '#dgPins .dg-pin[data-line="12"]', 6)
    sh = [p for p in ps if p['line'] == 20]
    check('a short message (20 chars): as narrow as its text', sh and sh[0]['box'][2] - sh[0]['box'][0] < ev(pg, f"{W42}(document.querySelector('#dgPins .dg-pin'))"), sh)
    shot(pg, 'TIPS_SHOT', 'wide.png')
    key(pg, 'Escape'); ev(pg, "(() => { const dg = cur.dg; dg.ts = window.__ts; dgIndex(dg); ta.setSelectionRange(0, 0); queueDraw(); })()")
    # Доработка по ревью 19.12: А — не поверх git-экрана и окон над редактором; Б — не возвращаются с вкладкой, не взводятся у фонового файла;
    # В — идут за полем при смене его высоты и «коде на весь экран»; Г — три группы цепочкой: ни одного пересечения, всё в поле
    CUT = lambda a, b: a[0] < b[2] and b[0] < a[2] and a[1] < b[3] and b[1] < a[3]
    def fake(rows):                                                                          # the answers of the current file replaced, the bubbles on
        ev(pg, f"(() => {{ const dg = cur.dg; edBody.scrollTop = 0; edBody.scrollLeft = 0; dg.__ts = dg.__ts || dg.ts; dg.lint = []; dg.ts = {json.dumps([dict(line=l, col=0, sev=s, msg=m) for l, s, m in rows])}; dgIndex(dg); dg.pins = true; queueDraw(); }})()")
    def unfake(): key(pg, 'Escape'); ev(pg, "(() => { const dg = cur.dg; if (dg.__ts) { dg.ts = dg.__ts; delete dg.__ts; dgIndex(dg); } ta.setSelectionRange(0, 0); queueDraw(); })()")
    def in_field(where, ps):
        f = ev(pg, "spotPins.field()")
        check(f'{where}: ни одного пересечения', ps and not any(CUT(a['box'], b['box']) for i, a in enumerate(ps) for b in ps[i + 1:]), [[p['line'], [round(x) for x in p['box']]] for p in ps])
        check(f'{where}: все в пределах поля', ps and all(p['box'][0] >= f['left'] - .5 and p['box'][2] <= f['right'] + .5 and p['box'][1] >= f['top'] - .5 and p['box'][3] <= f['bottom'] + .5 for p in ps), [f, [p['box'] for p in ps]])
    open_file(pg, 'pins.ts'); time.sleep(.3)
    for w in (1440, 760):
        M = LONG[:140 if w == 1440 else 170]   # the field is narrower beside the ruler: as many lines in a bubble in both
        pg.set_viewport_size({'width': w, 'height': 900}); wait(pg, f"innerWidth === {w}", 'the width'); time.sleep(.4)
        fake([(10, 'error', M), (11, 'error', M + ' 11'), (13, 'warn', M + ' 13'), (15, 'error', M + ' 15'), (16, 'error', M + ' 16')]); time.sleep(.3)
        in_field(f'Г, {w} px: три группы цепочкой (10,11 / 13 / 15,16)', pins(pg))
        fake([(L, 'error', M + f' {L}') for L in (6, 7, 9, 11, 12, 14, 16, 17, 19, 21, 22)]); time.sleep(.3)
        in_field(f'Г, {w} px: семь групп цепочкой (6,7 / 9 / 11,12 / 14 / 16,17 / 19 / 21,22)', pins(pg))
    pg.set_viewport_size({'width': 760, 'height': 420}); wait(pg, "innerHeight === 420", 'the height'); time.sleep(.4)
    fake([(5, 'error', LONG + ' ' + LONG)]); time.sleep(.3); in_field('Г: одному пузырьку нет места ни сверху, ни снизу', pins(pg))
    # «ещё N» (owner, 24.12: «при наведении пусть раскрывается, и все»): the mouse on the note of a full column opens the whole group's messages, away: the note again
    pg.set_viewport_size({'width': 1440, 'height': 760}); wait(pg, "innerWidth === 1440 && innerHeight === 760", 'the low window'); time.sleep(.4)
    MORE = """(m => { const r = m.getBoundingClientRect(), it = [...m.querySelectorAll('.dg-item')]; return { hidden: m.hidden, open: m.classList.contains('open'), text: m.textContent, box: [r.left, r.top, r.right, r.bottom],
      lines: it.map(e => +e.dataset.line), msgs: it.map(e => e.textContent), scroll: m.scrollHeight > m.clientHeight }; })(document.querySelector('#dgPins .dg-more'))"""
    ev(pg, """(() => { const c = window.__more = { rec: 0, swap: 0, draw: 0 }, d0 = draw; window.draw = function () { c.draw++; return d0.apply(this, arguments); };
      const m = document.querySelector('#dgPins .dg-more');
      const put = l => { for (const r of l) { c.rec++; if (r.target === m && r.type === 'childList' || r.type === 'characterData') c.swap++; } };
      const o = new MutationObserver(put); o.observe(document.getElementById('dgPins'), { childList: true, subtree: true, attributes: true, characterData: true });
      c.zero = () => { put(o.takeRecords()); c.rec = c.swap = c.draw = 0; }; c.get = () => { put(o.takeRecords()); return [c.rec, c.swap, c.draw]; };
      c.end = () => { o.disconnect(); window.draw = d0; }; })()""")
    def counted(act, t): ev(pg, "__more.zero()"); act(); time.sleep(t); return ev(pg, "__more.get()")   # [records, content swaps, draws]
    ML = [10, 11, 12, 13, 14]; ev(pg, "ta.focus()"); fake([(L, 'warn' if L == 12 else 'error', LONG + f' {L}') for L in ML]); time.sleep(.4)
    k = len(pins(pg)); m = ev(pg, MORE); note = f'ещё {5 - k}'
    check('ещё N: низкое окно, пять подряд: надпись видна, ровно «ещё N»', 0 < k < 5 and not m['hidden'] and m['text'] == note, [k, m, ev(pg, 'spotPins.field()')])
    shot(pg, 'MORE_SHOT', 'more-a.png')
    if not m['hidden']:
        mid = ((m['box'][0] + m['box'][2]) / 2, (m['box'][1] + m['box'][3]) / 2)
        idle0 = counted(lambda: None, 2); over = counted(lambda: pg.mouse.move(*mid), .3); m = ev(pg, MORE); f = ev(pg, "spotPins.field()")
        check('... мышь на надпись: раскрыта вся группа по порядку строк', m['open'] and m['lines'] == ML and all(t == ev(pg, f"{FULL}({L})") for L, t in zip(ML, m['msgs'])), m)
        check('... список внутри поля, пузырьки на месте, фокус в коде', m['box'][0] >= f['left'] - .5 and m['box'][1] >= f['top'] - .5 and m['box'][2] <= f['right'] + .5 and m['box'][3] <= f['bottom'] + .5
              and ev(pg, NPINS) == k and ev(pg, "document.activeElement === ta"), [m['box'], f, ev(pg, NPINS)])
        shot(pg, 'MORE_SHOT', 'more-b.png')
        pg.mouse.down(); pg.mouse.up(); m = ev(pg, MORE); check('... щелчок по списку: он открыт, фокус в коде', m['open'] and ev(pg, "document.activeElement === ta"), m)
        idle1 = counted(lambda: None, 2); away = counted(lambda: pg.mouse.move(5, 5), .3); m = ev(pg, MORE)
        check('... мышь прочь: снова надпись', not m['open'] and not m['hidden'] and m['text'] == note and not m['lines'], m)
        check('... счётчик [записи, замены, draw]: простой 0, наведение 1 замена, уход ≤ 1, draw 0', idle0 == [0, 0, 0] and idle1 == [0, 0, 0] and over[1:] == [1, 0] and away[1] <= 1 and away[2] == 0, [idle0, over, idle1, away])
        print('      ещё N, счётчик [записи, замены, draw]: простой', idle0, 'наведение', over, 'простой раскрыт', idle1, 'уход', away)
        pg.mouse.move(*mid); time.sleep(.2); o1 = ev(pg, MORE)['open']; key(pg, 'ArrowDown'); waits(pg, f"{NPINS} === 0", 'the bubbles to go'); m = ev(pg, MORE)
        check('... раскрыто и клавиша: ушло всё', o1 and ev(pg, NPINS) == 0 and m['hidden'] and not m['open'], [o1, m]); pg.mouse.move(5, 5)
    ev(pg, "__more.end()")
    pg.set_viewport_size({'width': 1440, 'height': 900}); wait(pg, "innerWidth === 1440 && innerHeight === 900", 'the window back'); time.sleep(.4)
    h0 = ev(pg, "edHi"); unfake()
    for i in (1, 2, 0):
        save_at(pg, 'pins.ts'); waits(pg, f"{NPINS} > 0", 'the bubbles', 15); pins(pg)
        ev(pg, f"setEdH({i})"); time.sleep(.8); ps = pins(pg); pl = {q['line']: q for q in places(pg)}
        check(f'В: высота поля {i}: пузырьки у своих мест', ps and all(p['line'] in pl and p['tx'] is not None and abs(p['tx'] - (pl[p['line']]['cx'] or pl[p['line']]['x'])) <= 10
              and (p['box'][3] <= pl[p['line']]['top'] + .5 or p['down'] and p['box'][1] >= pl[p['line']]['bottom'] - .5) for p in ps), [ps, pl])
    ev(pg, f"setEdH({h0})"); time.sleep(.5); key(pg, 'Escape')
    save_at(pg, 'pins.ts'); pins_n(pg, 3); open_file(pg, 'two.ts'); time.sleep(.3); frame(pg)
    PD = "(n => [...docs.values()].find(d => d.path.endsWith(n)))"
    check('Б: другая вкладка: у ушедшего файла пузырьки сброшены', ev(pg, f"!{PD}('pins.ts').dg.pins") and ev(pg, NPINS) == 0, ev(pg, f"{PD}('pins.ts').dg.pins"))
    open_file(pg, 'pins.ts'); time.sleep(.3); frame(pg); check('Б: ... назад на вкладку: пузырьки не возвращаются', ev(pg, NPINS) == 0, pins(pg))
    check('Б: сохранение не текущего файла не взводит его пузырьки', ev(pg, f"(d => {{ dgSaved(d, d.text); return d.dg.pins; }})({PD}('two.ts'))") is False)
    TOPN = "(() => { const s = document.head.appendChild(document.createElement('style')); s.textContent = '#dgPins .dg-pin { pointer-events: auto !important; }'; const n = [...document.querySelectorAll('#dgPins .dg-pin:not([hidden])')].filter(e => { const r = e.getBoundingClientRect(), t = document.elementFromPoint((r.left + r.right) / 2, (r.top + r.bottom) / 2); return t && t.closest('#dgPins'); }).length; s.remove(); return n; })()"
    save_at(pg, 'pins.ts'); pins_n(pg, 3); check('А: проверка видит пузырьки сверху, когда окон нет', ev(pg, TOPN) == 3, ev(pg, TOPN))
    save_at(pg, 'pins.ts'); pins_n(pg, 3); ev(pg, "palette('tree')"); time.sleep(.4)
    check('А: окно дерева (палитра) над редактором: пузырьки не поверх него', ev(pg, "!$('pal').hidden") and ev(pg, TOPN) == 0, [ev(pg, "!$('pal').hidden"), ev(pg, TOPN)])
    ev(pg, "palette(false)"); time.sleep(.3)
    save_at(pg, 'pins.ts'); pins_n(pg, 3); ev(pg, "gitToggle(true)"); time.sleep(.5)
    check('А: открыт git-экран: пузырьков поверх него нет', ev(pg, TOPN) == 0, ev(pg, TOPN))
    ev(pg, "gitToggle(false)"); time.sleep(.4); frame(pg); check('А: ... git закрыт: пузырьки погашены', ev(pg, NPINS) == 0, pins(pg))
    ev(pg, "(() => { ta.setSelectionRange(0, 0); queueDraw(); })()")
    if os.environ.get('R2_SHOT'):                                                                       # Р2 picture: a red and a yellow mark, the bubble open over the error
        p = [x for x in places(pg) if 'error' in x['cls']]; p and place_tip(pg, p[0]); time.sleep(.3); pg.screenshot(path=os.environ['R2_SHOT']); pg.mouse.move(5, 5)
    if SHOT:
        ev(pg, "setTheme(THEMES.findIndex(t => t[0] === 'лёд')); setFont(FONTS.findIndex(f => f[0] === 'Martian Mono')); setSize(1)"); time.sleep(.3)
        open_file(pg, 'screen.tsx'); time.sleep(.3); to_end_of(pg, 11); pg.keyboard.type(' '); save(pg)
        lines_with(pg, lambda n: len(n) == 3); time.sleep(.5); ev(pg, "(() => { ta.setSelectionRange(0, 0); edBody.scrollLeft = 0; })()"); time.sleep(.3); pg.mouse.move(5, 5)
        print('      shot notes:', notes(pg))
        pg.screenshot(path=os.path.join(SHOT, 'f15-a.png'))
        r = ev(pg, "(() => { const r = edBody.getBoundingClientRect(), l = [...document.querySelectorAll('#hl .l')]; const a = l[5].getBoundingClientRect(), b = l[10].getBoundingClientRect(); return [r.left, a.top, r.width, b.bottom - a.top]; })()")
        bp = os.path.join(SHOT, 'f15-b.png'); pg.screenshot(path=bp, clip=dict(x=max(0, r[0] - 30), y=max(0, r[1] - 10), width=r[2] + 40, height=r[3] + 70))
        subprocess.run(['sips', '-z', str(int(r[3] + 70) * 2), str(int(r[2] + 40) * 2), bp], capture_output=True)
        ev(pg, "(() => { const i = starts[6] + 10; ta.setSelectionRange(i, i); edBody.scrollLeft = 0; queueDraw(); })()"); time.sleep(.6)                                             # the caret on the long ESLint line: its bubble
        pg.screenshot(path=os.path.join(SHOT, 'f15-a2.png'))
        ev(pg, "setTheme(0); setFont(0); setSize(0)"); time.sleep(.4); ev(pg, "(() => { ta.setSelectionRange(0, 0); edBody.scrollLeft = 0; queueDraw(); })()"); time.sleep(.5)
        pg.screenshot(path=os.path.join(SHOT, 'f15-c.png'))
    check('a clean console', not pg.errs, pg.errs)
    stop(srv)
done('f15')
