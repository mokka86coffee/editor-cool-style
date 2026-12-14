# F16: fixing on save (js/tools/format.js, op `fix` in fix.go). With «формат» on, saving a .ts file takes the unused imports out (the real
# TypeScript service) and applies ESLint's fixes (a stub here: var → let), the disk gets that text, one Cmd+Z brings the typed text back, the
# messages after the save are those of the fixed text. «формат» off: saved as typed, no `fix`. An edit while `fix` is on its way: the answer
# is thrown away, the buffer is saved as it is. A .go file: no `fix`.
#   python3 .claude/tests/f16.py
import shutil
from beacon_test import *

TS = os.environ.get('BEACON_TEST_TS') or '/Users/evgenijminko/sandbox/saga-playground/node_modules/typescript'
if not os.path.isfile(os.path.join(TS, 'lib', 'tsserver.js')) or not shutil.which('node'):
    print('f16: 0 passed, 0 failed (skipped: no typescript)'); raise SystemExit(0)

STUB = r"""class ESLint {
  constructor(o) { this.cwd = o.cwd; this.fix = !!o.fix; }
  async lintText(text, o) {
    if (this.fix && text.includes('SLOW')) await new Promise(r => setTimeout(r, 1500));
    const messages = [];
    text.split('\n').forEach((l, i) => { const c = l.indexOf('console.log'); if (c >= 0) messages.push({ line: i + 1, column: c + 1, endLine: i + 1, endColumn: c + 12, severity: 1, message: 'Unexpected console statement.', ruleId: 'no-console' }); });
    if (this.fix) return [{ filePath: o.filePath, messages, output: text.includes('var ') ? text.replace(/var /g, 'let ') : undefined }];
    return [{ filePath: o.filePath, messages }];
  }
}
module.exports = { ESLint };
"""
A = "import { c } from './c';\nimport { useless } from './b';\nimport { b } from './b';\nvar x = b + c;\nconsole.log(x);\nexport { x };\n"
FIXED = "import { c } from './c';\nimport { b } from './b';\nlet x = b + c;\nconsole.log(x);\nexport { x };\n"
d = project({'tsconfig.json': '{"compilerOptions":{"strict":true,"module":"esnext","moduleResolution":"bundler","target":"es2020","noEmit":true}}',
             'package.json': '{"name":"p"}', 'node_modules/eslint/package.json': '{"name":"eslint","main":"index.js"}', 'node_modules/eslint/index.js': STUB,
             'a.ts': A, 'off.ts': A, 'slow.ts': '// SLOW\n' + A, 'b.ts': 'export const b = 1, useless = 2;\n', 'c.ts': 'export const c = 3;\n',
             'app.go': 'package main\n\nfunc main() {\n}\n'})
os.symlink(TS, os.path.join(d, 'node_modules', 'typescript'))
disk = lambda n: open(os.path.join(d, n)).read()

def ops(pg, op): return ev(pg, f"__ops.filter(x => x === '{op}').length")
def at_end(pg, s): ev(pg, "(() => { ta.focus(); ta.setSelectionRange(ta.value.length, ta.value.length); })()"); pg.keyboard.type(s)

binary = build()
with browser() as br:
    srv = start(binary, d, cwd=REPO)
    HOOK = """(() => { window.__ops = []; const s0 = WebSocket.prototype.send;
      WebSocket.prototype.send = function (m) { let op = ''; try { op = JSON.parse(m).op; } catch (e) {} __ops.push(op); return s0.call(this, m); }; })()"""
    pg = page(br, srv.url, HOOK); ready(pg)
    t0 = time.time()                                                     # the services start with the project: wait until both answer
    while time.time() - t0 < 60:
        r = pg.evaluate("call('fix', { path: 'warm.ts', text: \"import { c } from './c';\\nvar q = 1;\\nexport { q };\\n\" })")
        st = {s['step']: s['state'] for s in r.get('steps', [])}
        if st.get('imports') == 'changed' and st.get('eslint') == 'changed': break
        time.sleep(.3)
    check('the services are ready', st.get('imports') == 'changed' and st.get('eslint') == 'changed', st)
    ms = pg.evaluate("(async () => { const t = performance.now(); await call('fix', { path: 'warm.ts', text: " + repr(A) + " }); return performance.now() - t; })()")
    print(f'      one `fix` of a.ts (imports + ESLint, no prettier): {ms:.0f} ms')
    base = ops(pg, 'fix')

    open_file(pg, 'a.ts'); at_end(pg, '\n'); typed = text(pg)
    t0 = time.time(); save(pg); wait(pg, "!cur.dirty && ta.value.indexOf('useless') < 0", 'fixed and saved', 10)
    print(f'      fix + save {time.time() - t0:.2f} s (save waits .7 s in the helper)')
    check('«формат» on: the unused import is out, var → let', text(pg) == FIXED + '\n', repr(text(pg)))
    check('the disk has the fixed text', disk('a.ts') == text(pg), repr(disk('a.ts')))
    check('one `fix`, no `fmt`', ops(pg, 'fix') == base + 1 and ops(pg, 'fmt') == 0, [ops(pg, 'fix') - base, ops(pg, 'fmt')])
    wait(pg, "cur.dg && cur.dg.by && cur.dg.lint.length", 'messages', 20)
    n = ev(pg, "[cur.dg.text === ta.value, [...cur.dg.by.keys()]]")
    check('the messages are those of the fixed text (console.log on line 4, not 5)', n == [True, [4]], n)
    key(pg, 'Meta+z', .3)
    check('one Cmd+Z: the text as typed, before the fix', text(pg) == typed, repr(text(pg)))

    ev(pg, "$('fmtBtn').click()"); base = ops(pg, 'fix')
    open_file(pg, 'off.ts'); at_end(pg, '\n'); typed = text(pg); save(pg); wait(pg, '!cur.dirty', 'saved', 5)
    check('«формат» off: saved as typed, no `fix`', disk('off.ts') == typed and text(pg) == typed and ops(pg, 'fix') == base, [ops(pg, 'fix') - base, repr(disk('off.ts'))])
    ev(pg, "$('fmtBtn').click()")

    open_file(pg, 'slow.ts'); at_end(pg, '\n'); base = ops(pg, 'fix')
    pg.focus('#ta'); key(pg, 'Meta+s', .3); pg.keyboard.type('z'); time.sleep(2.5)
    check('an edit while `fix` is on its way: the answer is thrown away', ops(pg, 'fix') == base + 1 and 'var x' in text(pg) and 'useless' in text(pg)
          and text(pg).endswith('z'), repr(text(pg)))
    check('… and the buffer is saved as it is', disk('slow.ts') == text(pg), repr(disk('slow.ts')))

    open_file(pg, 'app.go'); base = ops(pg, 'fix'); ev(pg, "(() => { ta.focus(); ta.setSelectionRange(ta.value.length, ta.value.length); })()")
    pg.keyboard.type('\n'); save(pg); time.sleep(.5)
    check('a .go file: no `fix`', ops(pg, 'fix') == base and ops(pg, 'fmt') == 1, [ops(pg, 'fix') - base, ops(pg, 'fmt')])
    check('a clean console', not pg.errs, pg.errs)
    stop(srv)
done('f16')
