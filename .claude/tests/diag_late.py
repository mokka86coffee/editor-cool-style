# D369: the errors of TypeScript come at once, the places to import a missing name from — later, by themselves (op `diag`, src "imports"). A stand-in for
# tsserver, slow in getCodeFixes: the error is marked before the places are known; they grow under the open window, which neither closes nor moves; an
# answer about an earlier save is dropped, one about a file he has left changes nothing on the screen.
#   python3 .claude/tests/diag_late.py
from beacon_test import *

FAKE = r"""const fs = require('fs');
require('readline').createInterface({ input: process.stdin }).on('line', l => {
  const m = JSON.parse(l), a = m.arguments || {}; let body = [];
  if (m.command === 'semanticDiagnosticsSync') fs.readFileSync(a.file, 'utf8').split('\n').forEach((s, i) => { if (/^(import|export const (twice|other) )/.test(s)) return;
    for (const x of s.matchAll(/\b(twice|other)\b/g)) body.push({ start: { line: i + 1, offset: x.index + 1 }, end: { line: i + 1, offset: x.index + 6 }, code: 2304, category: 'error', text: `Cannot find name '${x[1]}'.` }); });
  const b = JSON.stringify({ seq: 0, type: 'response', request_seq: m.seq, success: true, body });
  setTimeout(() => process.stdout.write('Content-Length: ' + (Buffer.byteLength(b) + 1) + '\r\n\r\n' + b + '\n'), m.command === 'getCodeFixes' ? +fs.readFileSync(__dirname + '/delay', 'utf8') : 0);
});
"""
files = {'tsconfig.json': TSCONFIG, 'package.json': '{"name":"p"}', 'node_modules/typescript/package.json': '{"version":"5.9.0"}', 'node_modules/typescript/lib/tsserver.js': FAKE,
         'node_modules/typescript/lib/delay': '0', 'one.ts': 'export const twice = 1;\n', 'two.ts': 'export const twice = 2;\n', 'o1.ts': 'export const other = 1;\n', 'o2.ts': 'export const other = 2;\n',
         'long.ts': ''.join(f'export const v{i} = {i};\n' for i in range(120))}
files.update({f'{n}.ts': '// начало\n' for n in ('warm', 'a', 'b', 'c', 'e', 'free')})
d = project(files)
slow = lambda ms: open(os.path.join(d, 'node_modules/typescript/lib/delay'), 'w').write(str(ms))
ROWS = "[...document.querySelectorAll('#dgPop .im-i')].map(e => e.textContent)"
TWO = ['импорт из ./one', 'импорт из ./two']
ASK = "(FIX_ASK.get(cur.path) || []).map(a => a.name).join()"
ONE = "(() => { const r = document.querySelector('#dgPop .one').getBoundingClientRect(), p = $('dgPop').getBoundingClientRect(), f = edBody.getBoundingClientRect(); return { x: r.left, y: r.top, top: p.top, bottom: p.bottom, lo: Math.min(f.bottom, innerHeight), hi: f.top }; })()"

def typed(pg, line):
    ev(pg, "(() => { ta.focus(); ta.setSelectionRange(ta.value.length, ta.value.length); })()"); pg.keyboard.type(line); save(pg)
def error(pg): wait(pg, "!cur.dirty && cur.dg && cur.dg.by && cur.dg.by.size && cur.dg.ts.length && cur.dg.text === ta.value", 'the error', 10)
def hover(pg):
    pg.mouse.move(5, 5); n = ev(pg, "cur.dg.ts[0].line"); at = f"(hl.children[{n} - 1 - hlTop] || hl).querySelector('.sp-u, .sp-line')"; wait(pg, at, 'the mark')
    x, y = ev(pg, f"(() => {{ const r = {at}.getBoundingClientRect(); return [r.left + r.width / 2, r.top + r.height / 2]; }})()"); pg.mouse.move(x - 2, y); pg.mouse.move(x, y); wait(pg, "$('dgPop')", 'the window'); time.sleep(.25)

with browser() as br:
    srv = start(build(), d, cwd=REPO); pg = page(br, srv.url, OPS); ready(pg); ev(pg, "$('fmtBtn').click()")   # «формат» off: the places come only after the errors
    t0 = time.time()
    while time.time() - t0 < 30 and pg.evaluate("call('diag', { path: 'warm.ts', text: '// начало\\n', src: 'ts' })").get('state') != 'ready': time.sleep(.2)

    # the places wait at the page till let(): the time a hover takes does not matter
    ev(pg, "(() => { const real = call; window.call = (op, a) => { const r = real(op, a); return a && a.src === 'imports' && window.__hold ? new Promise(ok => { window.__let = () => ok(r); }) : r; }; window.__hold = true; })()")
    let = lambda: ev(pg, "window.__let && __let()")
    slow(1000); open_file(pg, 'a.ts'); typed(pg, 'export const m = twice;\n'); error(pg)
    ms = ev(pg, "Math.round(cur.dg.at - cur.dg.t0)"); print(f'      the error {ms} ms after the save, the service looks for imports 1000 ms')
    check('the error does not wait for the places', ms < 600 and ev(pg, ASK) == '', [ms, ev(pg, ASK)])
    hover(pg); one, w = ev(pg, ONE), ev(pg, "(window.__on = dgOn, " + ROWS + ")")
    check('its window without the plate of imports', w == [], w); let()
    got = waits(pg, ROWS + ".length === 2", 'rows', 5); now = ev(pg, ONE); two = ev(pg, "document.querySelector('#dgPop .dg-im') && [document.querySelector('#dgPop .dg-er').getBoundingClientRect().bottom, document.querySelector('#dgPop .dg-im').getBoundingClientRect().top]")
    check('the plate comes into the open window', got and ev(pg, ROWS) == TWO, ev(pg, ROWS))
    check('… under the error, and the error has not moved', two and two[1] > two[0] and abs(now['x'] - one['x']) < 1 and abs(now['y'] - one['y']) < 1 and ev(pg, "dgOn === __on"), [one, now, two])
    if os.environ.get('LATE_SHOT'): pg.screenshot(path=os.environ['LATE_SHOT'] + '1.png')
    pg.locator('#dgPop .im-i').nth(1).click(); check('a click on it puts the import in', waits(pg, "ta.value.includes(\"from './two'\") || ta.value.includes('from \"./two\"')", 'import', 5), text(pg))

    open_file(pg, 'long.ts'); ev(pg, "(() => { ta.focus(); ta.setSelectionRange(starts[60], starts[60]); })()"); pg.keyboard.type('export const m = twice;\n'); save(pg); error(pg)
    WORD = "(() => { const r = hl.children[60 - hlTop].querySelector('.sp-u, .sp-line').getBoundingClientRect(); return { top: r.top, bottom: r.bottom }; })()"
    for name, up in (('over the error, at the lower edge', 1.5), ('under the error, no room for the list', 10)):          # up: how many lines from the lower edge of the code the error stands
        ev(pg, f"(dgOff(), diKeep(cur.path), edBody.scrollTop = 61 * LH - edBody.clientHeight + {up} * LH, 0)"); time.sleep(.3); hover(pg); one, word = ev(pg, ONE), ev(pg, WORD)
        ev(pg, "(diKeep(cur.path, [{ name: 'twice', line: 61, col: 18, sources: ['./one', './two', './three', './four'].map(source => ({ source, label: '' })) }]), dgGrow())"); wait(pg, "$('dgPop').getAnimations().every(a => a.playState === 'finished')", "it has come in"); now = ev(pg, ONE)
        if os.environ.get('LATE_SHOT'): pg.screenshot(path=os.environ['LATE_SHOT'] + f'{up}.png')
        check(f'{name}: whole in the code, never on the word', len(ev(pg, ROWS)) == 4 and (one['top'] < word['top']) == (up < 2) and now['bottom'] <= word['top'] and now['top'] >= now['hi'] and abs(now['x'] - one['x']) < 1 and (up > 2 or abs(now['bottom'] - one['bottom']) < 1), [one, now, word])
    let()
    ev(pg, "(window.__hold = false)"); slow(1100); open_file(pg, 'b.ts'); typed(pg, 'export const m = twice;\n'); error(pg); slow(0); ev(pg, "ta.setSelectionRange(0, ta.value.length)"); pg.keyboard.type('export const m = other;\n'); save(pg); error(pg)
    check('saved again: the places of the new text', waits(pg, ASK + " === 'other'", 'other', 5), ev(pg, ASK)); time.sleep(2)
    check('the late answer about the earlier save is dropped', ev(pg, ASK) == 'other', ev(pg, ASK))

    slow(1000); open_file(pg, 'c.ts'); typed(pg, 'export const m = twice;\n'); error(pg); open_file(pg, 'free.ts'); time.sleep(.2); ev(pg, "(window.__n = 0, new MutationObserver(() => __n++).observe(document.body, { subtree: true, childList: true, attributes: true, attributeFilter: ['id'] }), 0)"); time.sleep(1.8)
    check('he has left the file: no window here, no places under its name', ev(pg, "!$('dgPop') && !dgOn") and ev(pg, ASK) == '', ev(pg, ASK))
    open_file(pg, 'c.ts'); check('back in it: the places are there', ev(pg, ASK) == 'twice', ev(pg, ASK))

    ev(pg, "(window.__hold = true)"); open_file(pg, 'e.ts'); typed(pg, 'export const m = twice;\n'); error(pg); pg.mouse.move(5, 5); ev(pg, "(dgOff(), dgShowAll(), dgEnter(dgOn.items[0]))"); time.sleep(.2); one, w = ev(pg, ONE), ev(pg, ROWS); let(); got = waits(pg, ROWS + ".length === 2", 'rows', 5); now = ev(pg, ONE)
    check('the window of a phrase of the show: the same', w == [] and got and ev(pg, "!!dgOn.items && dgOn.i === 0") and abs(now['x'] - one['x']) < 1 and (abs(now['y'] - one['y']) < 1 or now['bottom'] >= now['lo'] - 6), [w, one, now])
    n = ops(pg, 'diag'); open_file(pg, 'free.ts'); typed(pg, 'export const m = 1;\n'); time.sleep(.6)
    check('no missing names: nothing more is asked', ops(pg, 'diag') == n + 2, ops(pg, 'diag') - n)
    check('a clean console', not pg.errs, pg.errs); stop(srv)
done('diag_late')
