# D134: the caret after a save with «формат» (js/tools/format.js, fmtCaret). The fixed text has other indents and fewer blank lines;
# the caret stays before the same character (counted without whitespace), not on the same line number and column. While the fix is
# on its way the status line says the file is being formatted; a slow fix tells which step took the time.
#   python3 .claude/tests/d134.py
from beacon_test import *

STUB = r"""class ESLint {
  constructor(o) { this.fix = !!o.fix; }
  async lintText(text, o) {
    if (this.fix && text.includes('SLOW')) await new Promise(r => setTimeout(r, 1500));
    if (this.fix) return [{ filePath: o.filePath, messages: [], output: text.replace(/\n\n\n/g, '\n').replace(/\n {12}/g, '\n        ') }];
    return [{ filePath: o.filePath, messages: [] }];
  }
}
module.exports = { ESLint };
"""
A = "const f = (rest: object) => {\n\n\n    call({\n            a: 1,\n            ...rest,\n    });\n};\nexport { f };\n"
d = project({'package.json': '{"name":"p"}', 'node_modules/eslint/package.json': '{"name":"eslint","main":"index.js"}', 'node_modules/eslint/index.js': STUB,
             'a.ts': A, 'slow.ts': '// SLOW\n' + A})

binary = build()
with browser() as br:
    srv = start(binary, d, cwd=REPO)
    pg = page(br, srv.url); ready(pg)
    t0 = time.time()                                                     # the ESLint host starts with the project
    while time.time() - t0 < 30:
        r = pg.evaluate("call('fix', { path: 'warm.ts', text: 'x\\n\\n\\ny\\n' })")
        if any(s['step'] == 'eslint' and s['state'] == 'changed' for s in r.get('steps', [])): break
        time.sleep(.3)

    open_file(pg, 'a.ts')
    i = A.index('rest,'); ev(pg, f"(() => {{ ta.focus(); ta.setSelectionRange({i}, {i + 4}); }})()")
    save(pg); wait(pg, "!cur.dirty && ta.value.indexOf('\\n\\n\\n') < 0", 'fixed and saved', 10)
    v = text(pg); s = ev(pg, "[ta.selectionStart, ta.selectionEnd]")
    check('the fix took the blank lines and the indent out', '\n        ...rest,' in v and '\n\n\n' not in v, repr(v))
    check('the selection is the same word «rest», not the same line and column', s == [v.index('rest,'), v.index('rest,') + 4], [s, v.index('rest,')])

    open_file(pg, 'slow.ts')
    i = ('// SLOW\n' + A).index('a: 1'); ev(pg, f"(() => {{ ta.focus(); ta.setSelectionRange({i}, {i}); }})()")
    pg.focus('#ta'); key(pg, 'Meta+s', .6)
    m = ev(pg, "flashMsg && flashMsg[0]")
    check('while the fix is on its way the status line says so', bool(m) and 'формат' in m, m)
    wait(pg, "!cur.dirty && ta.value.indexOf('\\n\\n\\n') < 0", 'slow fixed and saved', 10)
    v = text(pg)
    check('… then the caret is before «a: 1»', ev(pg, "ta.selectionStart") == v.index('a: 1'), [ev(pg, "ta.selectionStart"), v.index('a: 1')])
    m = ev(pg, "flashMsg && flashMsg[0]")
    check('… and a slow fix names the step that took the time', bool(m) and 'eslint' in m, m)
    stop(srv)
done('d134')
