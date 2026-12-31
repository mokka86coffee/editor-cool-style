# D134: the caret after a save with «формат» (js/tools/format.js, fmtCaret). The fixed text has other indents and fewer blank lines;
# the caret stays before the same character (counted without whitespace), not on the same line number and column. While the fix is
# on its way the status line says the file is being formatted; a slow fix tells which step took the time.
# D478: a tab whose file is being formatted does not close: the status line says so until the formatter answers, the disk gets the text on the
# screen, and then the tab closes as usual; the same for a second Cmd+S in a clean tab.
# D481: the answer of the formatter does not take the keyboard: what is typed in the palette or the terminal meanwhile stays there, the
# code is formatted all the same, and one Cmd+Z gives the typed text back.
#   python3 .claude/tests/d134.py
from beacon_test import *

STUB = r"""class ESLint {
  constructor(o) { this.fix = !!o.fix; }
  async lintText(text, o) {
    if (this.fix && text.includes('SLOW')) await new Promise(r => setTimeout(r, text.includes('SLOWER') ? 2500 : 1500));
    if (this.fix) return [{ filePath: o.filePath, messages: [], output: text.replace(/\n\n\n/g, '\n').replace(/\n {12}/g, '\n        ') }];
    return [{ filePath: o.filePath, messages: [] }];
  }
}
module.exports = { ESLint };
"""
A = "const f = (rest: object) => {\n\n\n    call({\n            a: 1,\n            ...rest,\n    });\n};\nexport { f };\n"
d = project({'package.json': '{"name":"p"}', 'node_modules/eslint/package.json': '{"name":"eslint","main":"index.js"}', 'node_modules/eslint/index.js': STUB,
             'a.ts': A, 'slow.ts': '// SLOW\n' + A, 'close.ts': '// SLOWER\n' + A, 'pal.ts': '// SLOWER\n' + A, 'term.ts': '// SLOWER\n' + A})
disk = lambda n: open(os.path.join(d, n)).read()
# A loaded machine freezes the page for seconds (no timer runs) and lets the test read late, so the status line is not read at a moment of the
# test's choosing: everything flash() said is kept, with whether the formatter was still on the file, and the answer of the formatter is given
# to the page only after the counter has said what is looked for (or after 8 s without it: then the check fails).
HOOK = r"""window.__f = [], window.__until = until;
if (!window.__o) {
  window.__o = flash; flash = (m, e) => { __f.push([String(m), !!(cur && cur.fmting)]); __o(m, e); };
  const c = call; call = async (op, a) => {
    const r = await c(op, a);
    if (op === 'fix') for (let i = 0; i < 160 && __until && !__f.some(x => x[1] && x[0].includes(__until) && /\d с$/.test(x[0])); i++) await new Promise(f => setTimeout(f, 50));
    return r;
  };
}"""
watch = lambda pg, until: pg.evaluate('until => { ' + HOOK + ' }', until)
said = lambda pg: ev(pg, "__f")
ticks = lambda pg: [m for m, on in said(pg) if on and re.search(r'\d с$', m)]          # the counter of fmtBuf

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
    watch(pg, 'форматирую… '); pg.focus('#ta'); key(pg, 'Meta+s', .6)
    wait(pg, "!cur.dirty && ta.value.indexOf('\\n\\n\\n') < 0", 'slow fixed and saved', 10)
    v = text(pg)
    m = ticks(pg)
    check('while the fix is on its way the status line says so', bool(m) and m[0].startswith('форматирую… '), said(pg))
    check('… then the caret is before «a: 1»', ev(pg, "ta.selectionStart") == v.index('a: 1'), [ev(pg, "ta.selectionStart"), v.index('a: 1')])
    waits(pg, "__f.some(x => x[0].includes('eslint'))", 'the note', 8)
    check('… and a slow fix names the step that took the time', any('eslint' in m for m, on in said(pg)), said(pg))

    # D478
    tabs = lambda: ev(pg, "order.map(x => x.path)")
    open_file(pg, 'close.ts'); ev(pg, "ta.focus(), ta.setSelectionRange(ta.value.length, ta.value.length)"); pg.keyboard.type('// typed')
    watch(pg, 'вкладка не закрыта · '); key(pg, 'Meta+s', .2); key(pg, 'Alt+w', .45)
    check('D478 the tab stays while its file is being formatted', 'close.ts' in tabs() and ev(pg, "!!cur && cur.path === 'close.ts'"), tabs())
    waits(pg, "!cur || !cur.fmting && !cur.dirty", 'saved', 15); time.sleep(.5)
    check('… the status line says why, longer than the tick of the counter', any('вкладка не закрыта · ' in m for m in ticks(pg)), said(pg))
    check('… the disk has the typed text, formatted', '// typed' in disk('close.ts') and '\n\n\n' not in disk('close.ts'), repr(disk('close.ts')))
    if 'close.ts' in tabs():
        watch(pg, 'вкладка не закрыта · '); key(pg, 'Meta+s', .2)
        waits(pg, "__f.some(x => x[1] && /\\d с$/.test(x[0]))", 'the counter', 8)          # the close below must not get ahead of it
        key(pg, 'Alt+w', .2); check('D478 a second Cmd+S in a clean tab: one close does not close it', 'close.ts' in tabs(), tabs())
        time.sleep(6)                                                    # not by the page: a closed tab is gone from it while its save is still coming
        m = ticks(pg)
        check('… the next save counts the seconds as before', bool(m) and m[0].startswith('форматирую… '), said(pg))
        check('… and the disk keeps the text', '// typed' in disk('close.ts'), repr(disk('close.ts')))
        key(pg, 'Alt+w', .3); check('… after the formatter the tab closes at once', 'close.ts' not in tabs(), tabs())

    # D481
    def away(name, opened, box):
        open_file(pg, name); ev(pg, "ta.focus(), ta.setSelectionRange(ta.value.length, ta.value.length)"); pg.keyboard.type('// typed'); was = text(pg)
        i = was.index('a: 1'); ev(pg, f"ta.setSelectionRange({i}, {i})")
        key(pg, 'Meta+s', .2); opened(); pg.keyboard.type('zq')
        early = ev(pg, "cur.fmting"); wait(pg, "!cur.fmting", 'the formatter', 15); pg.keyboard.type('xj'); time.sleep(.4)
        v = text(pg); got = box()
        check(f'D481 {name}: the letters typed before and after the answer are in the other field', early and 'zqxj' in got, [early, got])
        check('… not in the file; the code is formatted and on the disk', 'xj' not in v and '\n\n\n' not in v and '// typed' in v and disk(name) == v, repr(v))
        check('… the caret of the code is before «a: 1»', ev(pg, "ta.selectionStart") == v.index('a: 1'), [ev(pg, "ta.selectionStart"), v.index('a: 1')])
        return was
    def undo(was):
        pg.focus('#ta'); key(pg, 'Meta+z', .3); check('… one Cmd+Z gives the typed text back', text(pg) == was, repr(text(pg)))
    was = away('pal.ts', lambda: (key(pg, 'Meta+p', .1), wait(pg, "!$('pal').hidden", 'the palette')), lambda: ev(pg, "document.activeElement.value || ''"))
    key(pg, 'Escape'); undo(was)
    key(pg, 'Alt+t'); term_ready(pg); key(pg, 'Alt+t', .4)                # the shell is up before the race with the formatter
    was = away('term.ts', lambda: (ev(pg, "$('term').hidden") and key(pg, 'Alt+t', .1), pg.focus('#tmIn')), lambda: ev(pg, "$('tmIn').value + ' ' + $('tmLog').textContent"))
    undo(was)
    stop(srv)
done('d134')
