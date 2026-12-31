# F2: formatting on save. Save hands the buffer to the server (op fmt: gofmt for Go, the project's own node_modules/.bin/prettier for
# js/ts/css/json/md…), puts the answer into the buffer as one step of the history (one Cmd/Ctrl+Z gives the typed text back), keeps the
# caret on its token and saves the formatted text. A formatter error, text typed while the formatter works, an older server: the
# buffer is saved as it is. Prettier runs only when the project has a prettier configuration. The switch «формат» in the left menu turns it off and is remembered over a reload.
#   python3 .claude/tests/f2.py       (gofmt must be on the PATH; the prettier here is a fake shell script, no node needed)
from beacon_test import *
os.environ['BEACON_GOPLS'] = 'off'   # formatting only: the imports by gopls are gopls_save.py's

BAD = 'package main\n\nimport  "fmt"\n\nfunc main() {\n\tfmt.Println("hi")\n}\n'
GOOD = BAD.replace('import  "fmt"', 'import "fmt"')
d = project({'bad.go': BAD, 'broken.go': 'package main\n', 'off.go': 'package main\n', 'old.go': 'package main\n', 'cut.go': 'package main\n', 'slow.js': 'let a = 1\n'})
bin_ = os.path.join(d, 'node_modules', '.bin'); os.makedirs(bin_)
open(os.path.join(bin_, 'prettier'), 'w').write("#!/bin/sh\nsleep 1.5\nsed 's/  */ /g'\n"); os.chmod(os.path.join(bin_, 'prettier'), 0o755)
open(os.path.join(d, '.prettierrc'), 'w').write('{}\n')  # prettier formats only a project that has its configuration
disk = lambda f: open(os.path.join(d, f), encoding='utf-8').read()
TAG = "$('tagS').textContent"
def until(f, t=15):                                                         # the save is an answer of the server: waited for, not timed
    end = time.time() + t
    while not f() and time.time() < end: time.sleep(.1)
    return f()
def told(why): return waits(pg, f"{TAG}.includes('без форматирования') && {TAG}.includes({why!r})", why, 15)
def caret_at(pg, needle): pg.evaluate("n => { const t = document.getElementById('ta'); t.focus(); const i = t.value.indexOf(n); t.setSelectionRange(i, i); }", needle)
def at_caret(pg): return pg.evaluate("(() => { const t = document.getElementById('ta'); return t.value.slice(t.selectionStart, t.selectionStart + 7); })()")

BIN = build()
with browser() as br:
    srv = start(BIN, d, home=tempfile.mkdtemp(prefix='home-', dir=TMP))
    pg = page(br, srv.url); ready(pg)

    open_file(pg, 'bad.go'); caret_at(pg, 'Println'); save(pg)
    waits(pg, f"document.getElementById('ta').value === {GOOD!r} && {TAG} === 'записан на диск'", 'formatted and saved', 15)
    check('a badly formatted .go file: the buffer and the file on disk are both formatted, the tab is saved',
          text(pg) == GOOD and disk('bad.go') == GOOD and ev(pg, TAG) == 'записан на диск', [text(pg), ev(pg, TAG)])
    check('the caret stays on the same token', at_caret(pg) == 'Println', at_caret(pg))
    key(pg, 'Meta+z', .3)
    check('one Cmd+Z gives back the text as typed', text(pg) == BAD, text(pg))

    open_file(pg, 'broken.go'); type_text(pg, 'package main\nfunc main( {\n'); save(pg)
    check('a formatter error: the file is saved as typed, the status line shows the error',
          disk('broken.go') == 'package main\nfunc main( {\n' and 'без форматирования' in ev(pg, TAG) and 'expected' in ev(pg, TAG), ev(pg, TAG))

    open_file(pg, 'slow.js'); type_text(pg, 'let  b  =  2\n'); key(pg, 'Meta+s', .3); pg.keyboard.type('zz'); until(lambda: disk('slow.js') == 'let  b  =  2\nzz')
    check('typing while the formatter works: nothing typed is lost, the save still happens',
          text(pg) == 'let  b  =  2\nzz' and disk('slow.js') == text(pg), [text(pg), disk('slow.js')])

    # a .go file is saved through op fix, which falls back to fmt (format.js): the stubs answer for both
    pg.evaluate("window.__call = call; call = (op, a) => op === 'fix' || op === 'fmt' ? Promise.reject(new Error('unknown command')) : __call(op, a); 0")
    open_file(pg, 'old.go'); type_text(pg, 'package  main\n'); save(pg); said = told('сервер без формата')
    check('a server without fix and fmt (unknown command): saved as typed, the status line says unformatted',
          said and disk('old.go') == 'package  main\n' and text(pg) == disk('old.go'), [disk('old.go'), ev(pg, TAG)])
    pg.evaluate("fixGone = false; fmtGone = false; call = (op, a) => op === 'fix' || op === 'fmt' ? Promise.reject(new Error('cancelled')) : __call(op, a); 0")
    open_file(pg, 'cut.go'); type_text(pg, 'package  main\n'); save(pg); said = told('отменён более новым')
    check('the formatting cancelled: saved as typed, the status line says unformatted',
          said and disk('cut.go') == 'package  main\n' and text(pg) == disk('cut.go'), [disk('cut.go'), ev(pg, TAG)])
    pg.evaluate("call = __call; 0")

    os.remove(os.path.join(d, '.prettierrc')); open_file(pg, 'slow.js'); type_text(pg, 'let  c  =  3\n'); save(pg); tag = ev(pg, TAG); time.sleep(2)
    check('prettier in node_modules but no prettier configuration: saved as typed, the status line says plain saved',
          disk('slow.js') == 'let  c  =  3\n' and text(pg) == disk('slow.js') and tag in ('записан на диск', 'сохранён'), [text(pg), disk('slow.js'), tag])

    ev(pg, "$('fmtBtn').click()"); open_file(pg, 'off.go'); type_text(pg, 'package  main\n'); save(pg)
    off1 = disk('off.go') == 'package  main\n' and text(pg) == 'package  main\n'
    pg.reload(); ready(pg)
    check('the switch off: saved as typed; after a reload the switch is still off',
          off1 and ev(pg, "$('fmtBtn').classList.contains('off') && $('fmtBtn').textContent === 'формат'"), [off1, ev(pg, "$('fmtBtn').className")])
    check('no page errors', not pg.errs, pg.errs)
    pg.context.close(); stop(srv)
done('f2')
