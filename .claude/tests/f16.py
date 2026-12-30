# F16: fixing on save (js/tools/format.js, op `fix` in fix.go). With «формат» on, saving a .ts file takes the unused imports out (the real
# TypeScript service) and applies ESLint's fixes (a stub here: var → let), the disk gets that text, one Cmd+Z brings the typed text back, the
# messages after the save are those of the fixed text. «формат» off: saved as typed, no `fix`. An edit while `fix` is on its way: the answer
# is thrown away, the buffer is saved as it is. A .go file: `fix` too, its imports are in gopls_save.py. A name typed by hand gets its import on the save when it can come
# from one place only; a name with two is left as it is and kept in FIX_ASK, and `importApply` gives the import from the picked place.
#   python3 .claude/tests/f16.py
from beacon_test import *

need_ts('f16')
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
d = project({'tsconfig.json': TSCONFIG,
             'package.json': '{"name":"p"}', 'node_modules/eslint/package.json': '{"name":"eslint","main":"index.js"}', 'node_modules/eslint/index.js': STUB,
             'a.ts': A, 'off.ts': A, 'slow.ts': '// SLOW\n' + A, 'b.ts': 'export const b = 1, useless = 2;\n', 'c.ts': 'export const c = 3;\n',
             'miss.ts': "import { c } from './c';\n", 'one.ts': 'export const twice = 1;\n', 'two.ts': 'export const twice = 2;\n',
             'app.go': 'package main\n\nfunc main() {\n}\n'})
link_ts(d)
disk = lambda n: open(os.path.join(d, n)).read()

def at_end(pg, s): ev(pg, "(() => { ta.focus(); ta.setSelectionRange(ta.value.length, ta.value.length); })()"); pg.keyboard.type(s)

binary = build()
with browser() as br:
    srv = start(binary, d, cwd=REPO)
    pg = page(br, srv.url, OPS); ready(pg)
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

    open_file(pg, 'miss.ts'); at_end(pg, 'export const m = [c, b, twice];\n'); typed = text(pg)
    save(pg); wait(pg, "!cur.dirty && ta.value.indexOf(\"from './b'\") > 0", 'import added', 10)
    want = "import { b } from './b';\nimport { c } from './c';\nexport const m = [c, b, twice];\n"
    check('the missing import with one source is added, the disk has it', text(pg) == want == disk('miss.ts'), repr(text(pg)))
    check('… the caret stays at the end', ev(pg, "ta.selectionStart === ta.value.length"), ev(pg, "ta.selectionStart"))
    a = ev(pg, "FIX_ASK.get(cur.path)")
    check('the name with two sources is kept for the box of the error', a == [{'name': 'twice', 'line': 3, 'col': 25, 'sources': [{'source': './one', 'label': 'one'}, {'source': './two', 'label': 'two'}]}], a)
    r = ev(pg, "call('importApply', { path: cur.path, text: ta.value, name: 'twice', source: './two' })")
    check('`importApply` gives the import from the picked place', r['state'] == 'ready' and len(r['edits']) == 1 and "import { twice } from './two';" in r['edits'][0]['text'], r)
    key(pg, 'Meta+z', .3)
    check('one Cmd+Z takes the added import back', text(pg) == typed, repr(text(pg)))

    open_file(pg, 'app.go'); base = ops(pg, 'fix'); ev(pg, "(() => { ta.focus(); ta.setSelectionRange(ta.value.length, ta.value.length); })()")
    pg.keyboard.type('\n'); save(pg); time.sleep(.5)
    check('a .go file: one `fix` (gopls_save.py), no `fmt`', ops(pg, 'fix') == base + 1 and ops(pg, 'fmt') == 0, [ops(pg, 'fix') - base, ops(pg, 'fmt')])
    check('a clean console', not pg.errs, pg.errs)
    stop(srv)
done('f16')
