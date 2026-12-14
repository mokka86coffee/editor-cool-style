# F14 (level 1): the completion box asks the project's TypeScript service in .ts/.tsx/.js… files (js/editor/complete.js). The owner's example
# `const {updater, |} = useForceUpdate();` offers the other fields; after `obj.` the fields; a name from another file goes in with its import
# line, one undo takes both back; while the service is on its way the file's words show at once and the service's join them; a .go file sends
# no `complete` at all; a late answer for another place does not repaint the box; a closed box leaves Tab alone.
#   python3 .claude/tests/f14.py        (F14_SHOT=<dir>: f14-a.png «лёд» + Martian Mono + one size up, f14-b.png the box ×2, f14-c.png auto-import)
import shutil, subprocess
from beacon_test import *

TS = os.environ.get('BEACON_TEST_TS') or '/Users/evgenijminko/sandbox/saga-playground/node_modules/typescript'
if not os.path.isfile(os.path.join(TS, 'lib', 'tsserver.js')) or not shutil.which('node'):
    print('f14: 0 passed, 0 failed (skipped: no typescript)'); raise SystemExit(0)

HOOKS = ("export function useForceUpdate() { const updater = 1; const forceUpdate = () => {}; return { updater, forceUpdate }; }\n"
         "export function makeWidget(name: string) { return name; }\n")
VIEW = ("import { useForceUpdate } from './hooks';\n"
        "const {updater,} = useForceUpdate();\n"
        "const obj = { alpha: 1, beta: 'b' };\n"
        "const makeLocal = 1, makeOther = 2;\n")
SCREEN = """import { useForceUpdate } from './hooks';
import { useEffect, useState } from './react';

type Props = { title: string; items: string[]; onSelect: (value: string, index: number) => void; highlighted?: boolean };

export function SignalList({ title, items, onSelect, highlighted = false }: Props) {
  const {updater, /*CARET*/} = useForceUpdate();
  const [filter, setFilter] = useState(''); // what the user has typed into the search field above the list of signals
  useEffect(() => { if (highlighted) updater; }, [highlighted, updater]);
  const visible = items.filter((item) => item.toLowerCase().includes(filter.toLowerCase()) && item.length > 0 && !item.startsWith('#'));
  return visible.map((value, index) => onSelect(value, index));
}
"""
REACT = "export function useState<T>(v: T): [T, (v: T) => void] { return [v, () => {}]; }\nexport function useEffect(f: () => void, deps: unknown[]) {}\n"
d = project({'tsconfig.json': '{"compilerOptions":{"strict":true,"module":"esnext","moduleResolution":"bundler","target":"es2020","jsx":"preserve","noEmit":true}}',
             'hooks.ts': HOOKS, 'view.tsx': VIEW, 'screen.tsx': SCREEN, 'react.ts': REACT, 'app.go': 'package main\n\nfunc main() {\n}\n'})
os.makedirs(os.path.join(d, 'node_modules')); os.symlink(TS, os.path.join(d, 'node_modules', 'typescript'))
SHOT = os.environ.get('F14_SHOT')

def names(pg): pg.evaluate("new Promise(r => requestAnimationFrame(() => r()))"); return ev(pg, "CMP.open ? CMP.items.map(x => x.w) : null")
def caret_to(pg, at): pg.focus('#ta'); ev(pg, f"(() => {{ ta.focus(); const i = {at}; ta.setSelectionRange(i, i); ta.dispatchEvent(new Event('keyup')); }})()"); time.sleep(.05)
def put_line(pg, s): key(pg, 'Escape'); caret_to(pg, 'ta.value.length'); pg.keyboard.insert_text('\n' + s); time.sleep(.02)
def ops(pg, op): return ev(pg, f"__ops.filter(x => x === '{op}').length")
def wait_names(pg, cond, t=20):
    end = time.time() + t
    while time.time() < end:
        n = names(pg)
        if n and cond(n): return n
        time.sleep(.1)
    return names(pg)

binary = build()
with browser() as br:
    srv = start(binary, d, cwd=REPO)
    HOOK = """(() => { window.__ops = []; window.__delay = 0; const s0 = WebSocket.prototype.send;   // every op sent, and `complete` held back __delay ms
      WebSocket.prototype.send = function (m) { let op = ''; try { op = JSON.parse(m).op; } catch (e) {} __ops.push(op);
        if (op === 'complete' && __delay) { setTimeout(() => s0.call(this, m), __delay); return; } return s0.call(this, m); }; })()"""
    pg = page(br, srv.url, HOOK); ready(pg)
    open_file(pg, 'view.tsx')

    # the file's words at once, the service's join them first, the picked row stays
    ev(pg, "__delay = 800"); put_line(pg, 'ma')
    first = ev(pg, "CMP.open ? CMP.items.map(x => x.w) : null"); check('at once: the words of the file, before any answer', first is not None and 'makeLocal' in first and 'makeWidget' not in first, first)
    key(pg, 'ArrowDown', .02); picked = ev(pg, "CMP.items[CMP.i].w"); ev(pg, "__delay = 0")
    n = wait_names(pg, lambda n: 'makeWidget' in n)
    check('then the service joins, no doubles', n is not None and 'makeWidget' in n and len(n) == len(set(n)), n)
    check('the picked row stays picked when the list grows', ev(pg, "CMP.items[CMP.i].w") == picked, [picked, ev(pg, "CMP.items[CMP.i].w")])
    check('the row says where an auto-import comes from', 'hooks' in ev(pg, "$('cmp').textContent"), ev(pg, "$('cmp').textContent"))
    sent = ops(pg, 'complete'); pg.keyboard.type('k'); time.sleep(.4)
    check('one more letter of the same word: filtered here, no new request', ops(pg, 'complete') == sent and 'makeWidget' in (names(pg) or []), [sent, ops(pg, 'complete'), names(pg)])

    # a name from another file: inserted with its import, one undo takes both back
    before = text(pg)
    ev(pg, "CMP.i = CMP.items.findIndex(x => x.w === 'makeWidget')"); key(pg, 'Enter', .1)
    wait(pg, "ta.value.includes('makeWidget }') || ta.value.includes('makeWidget, ')", 'the import line', 4)
    t = text(pg)
    check('the name and the import line', t.endswith('\nmakeWidget') and 'makeWidget' in t.split('\n')[0], repr(t[:90]) + ' … ' + repr(t[-20:]))
    check('the caret stays after the name', ev(pg, "ta.selectionStart") == len(t), [ev(pg, "ta.selectionStart"), len(t)])
    key(pg, 'Meta+z'); check('one undo: the name and the import both gone', text(pg) == before, repr(text(pg)[:80]))
    key(pg, 'Meta+Shift+z'); key(pg, 'Meta+z')

    # the owner's example
    caret_to(pg, "ta.value.indexOf('{updater,') + 9"); pg.keyboard.type(' ')
    n = wait_names(pg, lambda n: 'forceUpdate' in n)
    check('`const {updater, |}`: forceUpdate offered, updater not', n and 'forceUpdate' in n and 'updater' not in n, n)
    key(pg, 'Tab'); check('Tab puts it in', 'const {updater, forceUpdate} = useForceUpdate();' in text(pg), text(pg).split('\n')[1])

    # after a dot: the fields
    put_line(pg, 'obj.'); n = wait_names(pg, lambda n: 'alpha' in n)
    check('after `obj.`: the fields', n and n[:2] == ['alpha', 'beta'], n)

    # a late answer for another place does not repaint the box
    key(pg, 'Escape'); ev(pg, "__delay = 600"); put_line(pg, 'obj.'); time.sleep(.15); put_line(pg, 'make'); time.sleep(1.2)
    n = names(pg); check('a late answer for another place: not shown', n is not None and 'alpha' not in n and 'beta' not in n, n)
    ev(pg, "__delay = 0")

    # a closed box: Tab does what it did, a later answer opens nothing
    put_line(pg, 'zqx'); time.sleep(.5); check('nothing for zqx: no box', names(pg) is None)
    key(pg, 'Tab'); time.sleep(.3); check('closed box: Tab indents as before', text(pg).split('\n')[-1].rstrip(' ') == 'zqx' and len(text(pg).split('\n')[-1]) > 3 and names(pg) is None, [repr(text(pg)[-10:]), names(pg), ev(pg, 'document.activeElement.id')])

    # a .go file: no request at all
    open_file(pg, 'app.go'); sent = ops(pg, 'complete')
    put_line(pg, 'ma'); time.sleep(.2); put_line(pg, 'fmt.'); time.sleep(.2); pg.keyboard.type('Pr'); time.sleep(.4)
    check('a .go file: no `complete` sent', ops(pg, 'complete') == sent, ops(pg, 'complete') - sent)

    if SHOT:
        ev(pg, "setTheme(THEMES.findIndex(t => t[0] === 'лёд')); setFont(FONTS.findIndex(f => f[0] === 'Martian Mono')); setSize(1)"); time.sleep(.3)
        open_file(pg, 'screen.tsx'); time.sleep(.4)
        ev(pg, "(() => { const v = ta.value, i = v.indexOf('/*CARET*/'); ta.focus(); ta.setSelectionRange(i, i + 9); })()"); pg.keyboard.press('Backspace')
        wait_names(pg, lambda n: 'forceUpdate' in n); time.sleep(.3); pg.mouse.move(5, 5)
        print('      shot names:', names(pg))
        pg.screenshot(path=os.path.join(SHOT, 'f14-a.png'))
        r = ev(pg, "(() => { const r = $('cmp').getBoundingClientRect(); return [r.left, r.top, r.width, r.height]; })()")
        bp = os.path.join(SHOT, 'f14-b.png'); pg.screenshot(path=bp, clip=dict(x=max(0, r[0] - 60), y=max(0, r[1] - 40), width=r[2] + 120, height=r[3] + 80))
        subprocess.run(['sips', '-z', str(int(r[3] + 80) * 2), str(int(r[2] + 120) * 2), bp], capture_output=True)
        key(pg, 'Escape'); caret_to(pg, "ta.value.indexOf('\\n  return visible')"); pg.keyboard.insert_text('\n  const w = make'); time.sleep(.05)
        wait_names(pg, lambda n: 'makeWidget' in n); time.sleep(.3); pg.mouse.move(5, 5)
        pg.screenshot(path=os.path.join(SHOT, 'f14-c.png'))
    check('a clean console', not pg.errs, pg.errs)
    stop(srv)
done('f14')
