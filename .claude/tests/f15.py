# F15: after a save, what TypeScript and ESLint say about the file stands at the end of its lines (js/editor/diag.js, op `diag`). Nothing
# before the save, no `diag` while typing; fixed and saved: gone; an edited line loses its message, the lines above dim; a .go file asks
# nothing; a Live value and a message share a line; typing 30 keys in 5000 lines with 50 messages within +25 % of typing without them.
# ESLint here is a stub module in node_modules/eslint (the real one is not on this machine).
#   python3 .claude/tests/f15.py        (F15_SHOT=<dir>: f15-a.png «лёд» + Martian Mono + one size up, f15-b.png the lines ×2, f15-c.png default theme)
import json, shutil, subprocess
from beacon_test import *

TS = os.environ.get('BEACON_TEST_TS') or '/Users/evgenijminko/sandbox/saga-playground/node_modules/typescript'
if not os.path.isfile(os.path.join(TS, 'lib', 'tsserver.js')) or not shutil.which('node'):
    print('f15: 0 passed, 0 failed (skipped: no typescript)'); raise SystemExit(0)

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
BIG = ''.join((f'console.log({i});\n' if 2440 <= i < 2540 and i % 2 == 0 else f'export const v{i} = {i};\n') for i in range(5000))
d = project({'tsconfig.json': '{"compilerOptions":{"strict":true,"module":"esnext","moduleResolution":"bundler","target":"es2020","jsx":"preserve","noEmit":true}}',
             'package.json': '{"name":"p"}', 'node_modules/eslint/package.json': '{"name":"eslint","main":"index.js"}', 'node_modules/eslint/index.js': STUB,
             'app.ts': APP, 'live.js': 'const a = 2;\nconsole.log(a * 3);\n', 'screen.tsx': SCREEN, 'react.ts': REACT, 'big.ts': BIG,
             'app.go': 'package main\n\nfunc main() {\n}\n'})
os.symlink(TS, os.path.join(d, 'node_modules', 'typescript'))
SHOT = os.environ.get('F15_SHOT')

def ops(pg, op): return ev(pg, f"__ops.filter(x => x === '{op}').length")
def frame(pg): pg.evaluate("new Promise(r => requestAnimationFrame(() => requestAnimationFrame(() => r())))")
def notes(pg): frame(pg); return ev(pg, "[...document.querySelectorAll('#hl .dg')].map(e => [[...e.parentNode.parentNode.children].indexOf(e.parentNode) + Math.round(parseFloat(getComputedStyle(hl).transform.split(',')[5]) / LH) + 1, e.className, e.textContent])")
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
    HOOK = """(() => { window.__ops = []; const s0 = WebSocket.prototype.send;
      WebSocket.prototype.send = function (m) { let op = ''; try { op = JSON.parse(m).op; } catch (e) {} __ops.push(op); return s0.call(this, m); }; })()"""
    pg = page(br, srv.url, HOOK); ready(pg)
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
    b = beacons(pg); check('the minimap: a yellow beacon on line 3, a red one on line 4', b == [[3, 'warn'], [4, 'error']], b)
    check('a stroke under each range', ev(pg, "document.querySelectorAll('#hl .dg-u').length") == 2)

    sent = ops(pg, 'diag'); to_end_of(pg, 5); pg.keyboard.type('// more words'); time.sleep(.4)
    check('typing after the save: no `diag`', ops(pg, 'diag') == sent)
    n = notes(pg); check('an edit below the messages: they stay, at half strength', [x[0] for x in n] == [3, 4] and all(' old' in x[1] for x in n), n)
    [key(pg, 'Meta+z', .05) for _ in range(30) if ev(pg, 'cur.dirty')]; n = notes(pg)
    check('undone back to the saved text: full strength again', len(n) == 2 and not any(' old' in x[1] for x in n), [n, text(pg)[-30:]])
    to_end_of(pg, 4); pg.keyboard.type(' '); n = notes(pg)
    check('an edit of the TypeScript line: its message goes, the line above dims', [x[0] for x in n] == [3] and ' old' in n[0][1], n)
    b = beacons(pg); check('the minimap: the beacon of the edited line goes, the one above stays', b == [[3, 'warn']], b)
    ev(pg, "(() => { ta.focus(); ta.select(); })()"); pg.keyboard.insert_text(APP + "const n: number = 1;\n"); save(pg)
    n = lines_with(pg, lambda n: n == [])
    check('fixed and saved: gone', n == [] and ops(pg, 'diag') == sent + 2, [n, ops(pg, 'diag')])
    b = beacons(pg); check('the minimap: no beacons left', b == [], b)

    open_file(pg, 'app.go'); sent = ops(pg, 'diag'); to_end_of(pg, 3); pg.keyboard.type('\n\tprintln(1)'); save(pg); time.sleep(.5)
    check('a .go file: no `diag`', ops(pg, 'diag') == sent, ops(pg, 'diag') - sent)

    open_file(pg, 'live.js'); time.sleep(.2); ev(pg, "$('liveBtn').click()"); time.sleep(.3); to_end_of(pg, 2); pg.keyboard.type(' '); save(pg)
    wait(pg, "document.querySelector('#hl .lv') && document.querySelector('#hl .dg')", 'Live value and message', 15); frame(pg)
    r = ev(pg, """(() => { const g = document.querySelector('#hl .dg'), v = g && g.parentNode.querySelector('.lv'); if (!v) return null;
      const a = v.getBoundingClientRect(), b = g.getBoundingClientRect(); return [v.textContent, g.textContent, a.right, b.left, b.width]; })()""")
    check('Live value and message on one line, the message after the value', r and '6' in r[0] and 'console' in r[1] and r[3] >= r[2] and r[4] > 50, r)
    ev(pg, "$('liveBtn').click()")
    open_file(pg, 'app.ts'); open_file(pg, 'live.js'); frame(pg)
    check('back to the tab: its own messages again', len(notes(pg)) == 1, notes(pg))

    open_file(pg, 'big.ts'); time.sleep(.4); to_end_of(pg, 1); pg.keyboard.type(' '); save(pg)
    wait(pg, "cur.dg && cur.dg.by && cur.dg.by.size === 50", '50 messages', 15)
    TYPE = """async () => { ta.focus(); ta.setSelectionRange(starts[2530], starts[2530]); document.execCommand('insertText', false, '\\n'); ta.setSelectionRange(starts[2530], starts[2530]);
      edBody.scrollTop = 2470 * LH; await new Promise(r => requestAnimationFrame(() => r()));
      let s = 0; const w = 'v' + 'a'.repeat(29); for (let k = 0; k < 30; k++) { const t0 = performance.now(); document.execCommand('insertText', false, w[k]);
        await new Promise(r => requestAnimationFrame(() => r())); s += performance.now() - t0; await new Promise(r => setTimeout(r, 40)); } return [s, document.querySelectorAll('#hl .dg').length]; }"""
    ev(pg, "window.__dg = cur.dg"); on, off, seen = [], [], []
    for want in (0, 1, 1, 0, 0, 1, 1, 0):
        ev(pg, f"cur.dg = {'__dg' if want else 'null'}; if (cur.dg) cur.dg.edit = -1"); time.sleep(.3); r = pg.evaluate(TYPE); (on if want else off).append(r[0]); want and seen.append(r[1]); time.sleep(.3)
    med = lambda x: sorted(x)[len(x) // 2 - 1:len(x) // 2 + 1]; ta_, tb = sum(med(off)) / 2, sum(med(on)) / 2
    print(f'      typing 30 keys in 5000 lines (input to next frame): no messages {ta_:.1f} ms, 50 messages {tb:.1f} ms, in view {seen}')
    check('5000 lines: messages in view while typing', all(x > 5 for x in seen), seen)
    check('5000 lines: typing with 50 messages within +25 % (or +2 ms) of typing without', tb <= max(ta_ * 1.25, ta_ + 2), [off, on])

    # D158 · a narrow window: a message never covers the code; when it has no room after the code, a dot stands on the right edge of the
    # field (it stays there while scrolling sideways), hovering it shows the text; scrolled right far enough, the message itself comes back.
    GEO = """(() => { const br = edBody.getBoundingClientRect(), out = [];
      for (const l of hl.querySelectorAll('.l')) { const u = l.querySelector('.dg-u'); if (!u) continue;
        const r = document.createRange(); r.setStart(l, 0); r.setEndBefore(u); const c = r.getBoundingClientRect(), m = l.querySelector('.dg'), d = l.querySelector('.dg-dot');
        out.push({ line: +(d && d.dataset.line || 0), code: [c.left, c.right], msg: m ? [m.getBoundingClientRect().left, m.getBoundingClientRect().right, m.textContent.length] : null,
          dot: d ? [d.getBoundingClientRect().left, d.getBoundingClientRect().right, d.getBoundingClientRect().top + d.getBoundingClientRect().height / 2] : null }); }
      return { body: [br.left, br.right], lines: out }; })()"""
    def geo(pg): frame(pg); return ev(pg, GEO)
    clear = lambda g: all(not x['msg'] or x['msg'][0] >= x['code'][1] - .5 or x['msg'][1] <= x['code'][0] for x in g['lines'])
    open_file(pg, 'screen.tsx'); to_end_of(pg, 11); pg.keyboard.type(' '); save(pg); lines_with(pg, lambda n: len(n) == 3)
    ev(pg, "(() => { ta.setSelectionRange(0, 0); edBody.scrollLeft = 0; queueDraw(); })()"); g = geo(pg)
    shape = lambda g: sorted(('msg' if x['msg'] else '') + ('dot' if x['dot'] else '') for x in g['lines']); wide = shape(g)
    check('a wide window: no message covers the code; the short lines keep theirs after the code, the long one a dot', clear(g) and wide == ['dot', 'msg', 'msg'], g)
    TIP = "(() => { const t = document.getElementById('dgTip'); return t && !t.hidden ? t.textContent : null; })()"
    FULL = "(L => { const l = cur.dg.by.get(L); return dgText(l[0]) + (l.length > 1 ? '+' + (l.length - 1) : ''); })"
    pg.set_viewport_size({'width': 760, 'height': 900}); wait(pg, "innerWidth === 760", 'the window to narrow')
    ev(pg, "(() => { ta.setSelectionRange(0, 0); edBody.scrollLeft = 0; queueDraw(); })()"); g = geo(pg)
    dots = [x for x in g['lines'] if x['dot']]
    check('760 px: no message covers the code of its line', clear(g), g)
    check('760 px: a dot on the right edge of the field for a message with no room', dots and all(g['body'][1] - 24 <= x['dot'][1] <= g['body'][1] for x in dots), g)
    if dots:
        pg.screenshot(path='/private/tmp/claude-501/s/908123214627/scratchpad/lint-narrow.png') if os.path.isdir('/private/tmp/claude-501/s/908123214627/scratchpad') else None
        x = dots[0]; full = ev(pg, f"{FULL}({x['line']})"); ev(pg, "ta.focus()")
        pg.mouse.move((x['dot'][0] + x['dot'][1]) / 2, x['dot'][2])
        check('hovering the dot shows the whole message', waits(pg, f"{TIP} === {json.dumps(full)}", 'the tip') and ev(pg, TIP) == full, [ev(pg, TIP), full])
        pg.keyboard.press('Shift')
        check('a key pressed with the mouse still: the tip goes', waits(pg, f"{TIP} === null", 'the tip to go'), ev(pg, TIP))
        pg.mouse.move(5, 5)
        check('the mouse gone: no tip', waits(pg, f"{TIP} === null", 'no tip'), ev(pg, TIP))
        ev(pg, f"(() => {{ ta.focus(); ta.setSelectionRange(starts[{x['line'] - 1}] + 2, starts[{x['line'] - 1}] + 2); queueDraw(); }})()")
        check('the caret on the dot\'s line: the whole message by the dot, from the keyboard', waits(pg, f"{TIP} === {json.dumps(full)}", 'the caret tip') and ev(pg, TIP) == full, [ev(pg, TIP), full])
        ev(pg, "(() => { ta.setSelectionRange(0, 0); queueDraw(); })()")
        check('the caret off that line: the tip goes', waits(pg, f"{TIP} === null", 'the caret tip to go'), ev(pg, TIP))
        ev(pg, "edBody.scrollLeft = 40"); g2 = geo(pg); d2 = [y for y in g2['lines'] if y['dot']]
        check('scrolled sideways a little: the dot stays on the edge', d2 and abs(d2[0]['dot'][1] - x['dot'][1]) < 1.5 and clear(g2), [x, g2])
        ev(pg, "edBody.scrollLeft = edBody.scrollWidth"); g3 = geo(pg); back = [y for y in g3['lines'] if y['msg'] and y['msg'][2] > 10]
        check('scrolled right to the room after the code: the messages themselves, clear of the code', len(back) == 3 and clear(g3), g3)
    pg.set_viewport_size({'width': 1440, 'height': 900}); wait(pg, "innerWidth === 1440", 'the window to widen'); ev(pg, "(() => { edBody.scrollLeft = 0; queueDraw(); })()"); g = geo(pg)
    check('wide again: as before', shape(g) == wide and clear(g), g)
    if SHOT:
        ev(pg, "setTheme(THEMES.findIndex(t => t[0] === 'лёд')); setFont(FONTS.findIndex(f => f[0] === 'Martian Mono')); setSize(1)"); time.sleep(.3)
        open_file(pg, 'screen.tsx'); time.sleep(.3); to_end_of(pg, 11); pg.keyboard.type(' '); save(pg)
        lines_with(pg, lambda n: len(n) == 3); time.sleep(.5); ev(pg, "(() => { ta.setSelectionRange(0, 0); edBody.scrollLeft = 0; })()"); time.sleep(.3); pg.mouse.move(5, 5)
        print('      shot notes:', notes(pg))
        pg.screenshot(path=os.path.join(SHOT, 'f15-a.png'))
        r = ev(pg, "(() => { const r = edBody.getBoundingClientRect(), l = [...document.querySelectorAll('#hl .l')]; const a = l[5].getBoundingClientRect(), b = l[10].getBoundingClientRect(); return [r.left, a.top, r.width, b.bottom - a.top]; })()")
        bp = os.path.join(SHOT, 'f15-b.png'); pg.screenshot(path=bp, clip=dict(x=max(0, r[0] - 30), y=max(0, r[1] - 10), width=r[2] + 40, height=r[3] + 70))
        subprocess.run(['sips', '-z', str(int(r[3] + 70) * 2), str(int(r[2] + 40) * 2), bp], capture_output=True)
        ev(pg, "(() => { const i = starts[6] + 10; ta.setSelectionRange(i, i); edBody.scrollLeft = 0; queueDraw(); })()"); time.sleep(6)                                              # the caret on the long ESLint line: the message rolls
        pg.screenshot(path=os.path.join(SHOT, 'f15-a2.png'))
        ev(pg, "setTheme(0); setFont(0); setSize(0)"); time.sleep(.4); ev(pg, "(() => { ta.setSelectionRange(0, 0); edBody.scrollLeft = 0; queueDraw(); })()"); time.sleep(.5)
        pg.screenshot(path=os.path.join(SHOT, 'f15-c.png'))
    check('a clean console', not pg.errs, pg.errs)
    stop(srv)
done('f15')
