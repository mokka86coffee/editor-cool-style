# D369: the errors of TypeScript come at once, the places to import a missing name from — later, by themselves (op `diag`, src "imports"). A stand-in for
# tsserver, slow in getCodeFixes: the error is marked before the places are known; they grow under the open window, which neither closes nor moves; an
# answer about an earlier save is dropped, one about a file he has left changes nothing on the screen. D370: the plate never comes up right under the
# mouse; an old answer does not replace what the formatter of a newer save has found; a name already imported by a click does not come back.
# D440: the file written over from outside — no mark on a line that is another one now.
#   python3 .claude/tests/diag_late.py
import json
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
files.update({f'{n}.ts': '// начало\n' for n in ('warm', 'a', 'b', 'c', 'e', 'f', 'g', 'h', 'k', 'p', 'q', 'free')})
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
    x, y = ev(pg, f"(() => {{ const r = {at}.getBoundingClientRect(); return [r.left + r.width / 2, r.top + r.height / 2]; }})()"); pg.mouse.move(x - 2, y); pg.mouse.move(x, y); wait(pg, "$('dgPop')", 'the window'); time.sleep(.25); wait(pg, "$('dgPop').getAnimations().every(a => a.playState === 'finished')", 'it has come in')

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
    # D370
    IM = "(() => { const e = document.querySelector('#dgPop .dg-im'); if (!e) return null; const r = e.getBoundingClientRect(); return [r.left, r.top, r.right, r.bottom]; })()"
    ev(pg, "(window.__hold = true)"); slow(0); open_file(pg, 'f.ts'); typed(pg, 'export const m = twice;\n'); error(pg); hover(pg); one = ev(pg, ONE); x, y = one['x'] + 30, one['bottom'] + 20
    pg.mouse.move(x, y); time.sleep(.1); let(); wait(pg, ASK + " === 'twice'", 'the places'); time.sleep(.1); w = ev(pg, "[!!dgOn, " + ROWS + "]"); now = ev(pg, ONE) if w[0] else {}; was = text(pg)
    check('the mouse is where the plate would lie: the window stays as it was', w == [True, []] and now == one, [w, one, now])
    pg.mouse.click(x, y); time.sleep(.6); check('… a click there goes to the code, no import is put in', text(pg) == was, text(pg))
    hover(pg); check('… the window opened again has the plate', ev(pg, ROWS) == TWO, ev(pg, ROWS))
    open_file(pg, 'long.ts'); ev(pg, "(dgOff(), diKeep(cur.path), edBody.scrollTop = 61 * LH - edBody.clientHeight + 1.5 * LH, 0)"); time.sleep(.3); hover(pg)
    x, y = ev(pg, "(() => { const r = $('dgPop').getBoundingClientRect(); return [r.left + 30, r.bottom - 6]; })()"); pg.mouse.move(x, y); time.sleep(.3)
    ev(pg, "(diKeep(cur.path, [{ name: 'twice', line: 61, col: 18, sources: [{ source: './one', label: '' }] }]), dgGrow())"); check('the same in a window over its error, the mouse on its text', ev(pg, "!!$('dgPop')") and ev(pg, IM) is None, ev(pg, IM))

    # a stand-in for the formatter that has found «other»; the save itself waits till __save()
    ev(pg, """(() => { const real = call; window.call = (op, a) => {
      if (op === 'fix') return Promise.resolve({ same: true, ask: [{ name: 'other', line: 1, col: 1, sources: [{ source: './o1', label: '' }] }] });
      if (op === 'save' && window.__stop) return new Promise(ok => { window.__save = ok; }).then(() => real(op, a));
      const r = real(op, a); return a && a.src === 'ts' && window.__holdTs ? new Promise(ok => { window.__letTs = () => ok(r); }) : r; }; })()""")
    for name, src, first in (('g.ts', 'imports', 'twice'), ('h.ts', 'ts', '1')):
        ev(pg, f"(window.__stop = false, window.__let = window.__letTs = null, window.__holdTs = {'true' if src == 'ts' else 'false'})"); pg.mouse.move(5, 5); open_file(pg, name); typed(pg, f'export const m = {first};\n')
        go = '__letTs' if src == 'ts' else '__let'; wait(pg, '!!window.' + go, 'the held answer'); ev(pg, "(window.__stop = true, $('fmtBtn').click())"); typed(pg, 'export const n = other;\n'); wait(pg, ASK + " === 'other'", 'the answer of fix')
        ev(pg, f"window.{go}()"); time.sleep(.5); check(f'the old answer «{src}» between the formatter and the save: the fresh places stay', ev(pg, ASK) == 'other', ev(pg, ASK))
        ev(pg, "(window.__holdTs = false, window.__stop = false, window.__save(), $('fmtBtn').click())"); wait(pg, "!cur.dirty && !cur.fmting && cur.dg.text === ta.value", 'the save')

    ev(pg, "(window.__let = null)"); open_file(pg, 'k.ts'); typed(pg, 'export const m = twice;\nexport const n = other;\n'); error(pg); wait(pg, "!!window.__let", 'the held answer')
    ev(pg, "(diKeep(cur.path, [{ name: 'twice', line: 2, col: 18, sources: ['./one', './two'].map(source => ({ source, label: '' })) }]), 0)"); hover(pg); pg.locator('#dgPop .im-i').nth(1).click(); got = waits(pg, "/from ['\"]\\.\\/two/.test(ta.value)", 'import', 5)
    let(); waits(pg, ASK + " !== ''", 'the late places', 3); check('a name imported by a click does not come back, the other one comes', got and ev(pg, ASK) == 'other', [got, ev(pg, ASK)])
    ev(pg, "(window.__hold = false)")
    # D440: the file is written over from outside, he has changed nothing: a mark is not left on a line that is another one now
    MARKS = "[...hl.children].filter(r => r.querySelector('.sp-u, .sp-line')).map(r => (/twice|other/.exec(r.textContent) || ['a foreign line'])[0]).join()"; STATE = '[' + MARKS + ', cur.dg.edit, dgList(cur.dg).length]'
    def outside(name, body):
        p = os.path.join(d, name); open(p, 'w').write(body); n = os.stat(p).st_mtime + 5; os.utime(p, (n, n)); return waits(pg, f"docs.get('{name}').saved === {json.dumps(body)}", 'the text from the disk', 10)
    HEAD, MID, LOW = 'export const m = twice;\n', ''.join(f'export const v{i} = {i};\n' for i in range(5)), 'export const n = other;\n'
    ev(pg, "(FIX_ASK.clear(), 0)")
    for name, where in (('p.ts', 'the open tab'), ('q.ts', 'a tab out of view')):
        open_file(pg, name); typed(pg, HEAD + MID + LOW); wait(pg, "cur.dg.by.size === 2 && !cur.dg.left", 'both errors'); waits(pg, MARKS + " === 'twice,other'", 'both marks', 3); was = text(pg); both = ev(pg, STATE)
        check(f'{where}: both errors are marked after the save', both == ['twice,other', -1, 2], both)
        if name == 'q.ts': open_file(pg, 'free.ts')
        n = ops(pg, 'diag'); new = was.replace('export const v2', '// new\n// lines\nexport const v2'); got = outside(name, new)
        if name == 'q.ts': open_file(pg, name)
        time.sleep(.2); now = ev(pg, STATE); check(f'{where}, lines put in from outside: the error above them stays, the one below is not marked', got and now[0] == 'twice' and now[2] == 1, now)
        check(f'{where}: nothing is asked anew', ops(pg, 'diag') == n, ops(pg, 'diag') - n)
        got = outside(name, '// top\n' + new); time.sleep(.2); now = ev(pg, STATE); check(f'{where}, written over once more, higher: no mark', got and now[0] == '' and now[2] == 0, now)
        got = outside(name, was); time.sleep(.2); now = ev(pg, STATE); check(f'{where}, the saved text is back on the disk: both marks are back', got and now == both, now)
    ev(pg, "(window.__e = [], new MutationObserver(() => __e.push(document.querySelectorAll('#hl .sp-u, #hl .sp-line').length)).observe($('hl'), { subtree: true, childList: true }), ta.focus(), ta.setSelectionRange(ta.value.length, ta.value.length))")
    pg.keyboard.type('// end\n'); save(pg); wait(pg, "!cur.dirty && !cur.dg.left", 'the answers'); time.sleep(.2); w = ev(pg, '__e'); check('an ordinary save: the marks do not blink', w and min(w) == 2, w)
    check('a clean console', not pg.errs, pg.errs); stop(srv)
done('diag_late')
