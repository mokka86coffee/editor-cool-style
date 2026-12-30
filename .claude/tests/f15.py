# F15: after a save, what TypeScript and ESLint say about the file marks its place in the line, red or yellow, no text there (js/editor/diag.js,
# spots.js, op `diag`; Р2); the count and the text on hover: diag_show.py. Nothing before the save, no `diag` while typing; fixed and saved: gone;
# an edited line loses its mark; a .go file with no gopls: nothing; a Live value and a mark share a line; typing 30 keys in 5000 lines with 50 messages within +25 % of typing without them.
# ESLint here is a stub module in node_modules/eslint (the real one is not on this machine).
#   python3 .claude/tests/f15.py        (F15_SHOT=<dir>: f15-a.png «лёд» + Martian Mono + one size up, f15-b.png the lines ×2, f15-c.png default theme)
import json, subprocess
from beacon_test import *

need_ts('f15'); os.environ['BEACON_GOPLS'] = 'off'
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
    check('a .go file: asked once for each source, as .ts is (gopls_page.py has the answers); gopls off here: nothing marked', ops(pg, 'diag') == sent + 2 and notes(pg) == [], [ops(pg, 'diag') - sent, notes(pg)])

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

    # Р2 · no message text in the line, no dot on the edge (D158, D163 cancelled 2026-12-18): the place itself is marked; the count and the text on hover — diag_show.py
    open_file(pg, 'screen.tsx'); to_end_of(pg, 11); pg.keyboard.type(' '); save(pg); lines_with(pg, lambda n: len(n) == 3)
    ev(pg, "(() => { ta.setSelectionRange(0, 0); edBody.scrollLeft = 0; queueDraw(); })()"); frame(pg)
    check('Р2: no message text and no dot in the lines', ev(pg, "!hl.querySelector('.dg, .dg-dot, .dg-u') && ![...cur.dg.by.values()].flat().some(m => hl.textContent.includes(dgText(m).slice(0, 20)))"), ev(pg, "hl.textContent.slice(0, 300)"))
    # Р2 · a message over three lines marks all three (the first from its column, the rest whole); one with no column marks the whole line
    ev(pg, """(() => { const dg = cur.dg; dg.ts = dg.ts.concat([{ line: 2, col: 1, endLine: 4, endCol: 5, sev: 'error', msg: 'spans <b>three</b> lines' },
      { line: 12, col: 0, sev: 'warn', msg: 'no place known' }]); dgIndex(dg); queueDraw(); })()"""); n = notes(pg); by = {x[0]: x for x in n}
    check('Р2: an error over three lines marks all three, red', all(L in by and by[L][1] == 'error' for L in (2, 3, 4)), n)
    check('Р2: ... the lines after the first marked whole', ev(pg, "[3, 4].every(L => hl.children[L - 1 - hlTop].querySelector('.sp-line.error'))"))
    check('Р2: no known place: the whole line, yellow for a warning', ev(pg, "!!hl.children[12 - 1 - hlTop].querySelector('.sp-line.warn')") and '255, 214, 74' in (ev(pg, f"{SH}('.sp-line.warn')") or ''), n)
    ev(pg, "(() => { const dg = cur.dg; dg.ts = dg.ts.filter(m => !/three|no place/.test(m.msg)); dgIndex(dg); queueDraw(); })()"); n0 = len(notes(pg))
    pg.set_viewport_size({'width': 760, 'height': 900}); wait(pg, "innerWidth === 760", 'the window to narrow')
    ev(pg, "(() => { ta.setSelectionRange(0, 0); edBody.scrollLeft = 0; queueDraw(); })()"); frame(pg)
    check('760 px: marked places in view, no text and no dot', ev(pg, "!!hl.querySelector('.sp-u, .sp-line') && !hl.querySelector('.dg, .dg-dot')"))
    pg.set_viewport_size({'width': 1440, 'height': 900}); wait(pg, "innerWidth === 1440", 'the window to widen'); ev(pg, "(() => { edBody.scrollLeft = 0; queueDraw(); })()")
    check('wide again: the same marks', len(notes(pg)) == n0, notes(pg))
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
