# Smoke: the page loads and its main parts answer, in the three ways the page can be opened.
#   python3 .claude/tests/smoke.py [source-folder]     (default: this repository)
# disk     — the server runs from the source folder and reads web/ on every request
# embedded — the same binary runs from another folder and serves the page built into it
# file     — web/index.html opened as a file (the draft, no server)
import pathlib
from beacon_test import *

SRC = os.path.abspath(sys.argv[1]) if len(sys.argv) > 1 else REPO
FILES = {'app.ts': 'export function greet(name: string) {\n    return "hi " + name;\n}\n\nconst who = "beacon";\nconsole.log(greet(who));\n',
         'sub/other.ts': 'import { greet } from "../app";\nexport const again = greet("again");\n',
         'calc.js': 'const sum = 20 + 22;\nconsole.log(sum);\n'}
# every top-level function of the page's scripts, when they are separate files: reading one before its file has run is a wrong load order
names = sorted({m for f in glob.glob(SRC + '/web/js/**/*.js', recursive=True) for m in re.findall(r'^(?:async )?function (\w+)', open(f, encoding='utf-8').read(), re.M)})
TRAP = "window.__early = []; for (const n of %r) Object.defineProperty(window, n, { configurable: true, get() { window.__early.push(n); } });" % names if names else 'window.__early = [];'
SHOWN = "getComputedStyle(document.body).opacity === '1' && !!document.querySelector('#hud').width"

def served(br, mode, cwd):
    srv = start(BIN, project(FILES, git=True), cwd=cwd, home=tempfile.mkdtemp(prefix='home-', dir=TMP))
    pg = page(br, srv.url, TRAP); c = lambda name, cond, note='': check(mode + ': ' + name, cond, note)
    up = waits(pg, lambda s: s['ses'] == '' and s['ws'] == 1 and s['tag'] not in ('нет связи', ''), 'the page to connect'); time.sleep(.4)
    c('page loads and connects, nothing in the console', up and not pg.errs and ev(pg, SHOWN), pg.errs)
    c('no function is read before its file has run', ev(pg, "__early.length === 0"), ev(pg, "__early.join(' ')"))
    if not up: pg.context.close(); stop(srv); return
    key(pg, 'Escape'); key(pg, 'Meta+p'); c('Cmd+P lists the folder', waits(pg, "!$('pal').hidden && document.querySelectorAll('#palList .pi').length >= 2", 'palette'))
    bad = ev(pg, "[...document.querySelectorAll('input, textarea')].filter(e => !/^(checkbox|radio|range|color|file|hidden|button|password)$/.test(e.type) && e.autocomplete !== 'off').map(e => e.id || e.outerHTML.slice(0, 80))")
    c('no text field asks the browser for autofill; the Cmd+P field neither, nor by the word «имя»', bad == [] and ev(pg, "$('palIn').autocomplete === 'off' && !/имя/i.test($('palIn').placeholder + $('palIn').getAttribute('aria-label'))"), bad); key(pg, 'Escape')
    open_file(pg, 'app.ts'); c('a file opens with the text on disk', text(pg) == FILES['app.ts'])
    c('the code is painted', (line_classes(pg, 1) or [0, []])[1] != [])
    type_text(pg, '// edited\n', replace=False); save(pg)
    c('Cmd+S writes the file', open(srv.dir + '/app.ts').read() == FILES['app.ts'] + '// edited\n' or open(srv.dir + '/app.ts').read().startswith('// edited\n'), open(srv.dir + '/app.ts').read())
    key(pg, 'Meta+f'); pg.keyboard.type('greet'); c('search in the file finds lines', waits(pg, "!$('peek').hidden && document.querySelectorAll('#pkList .pr[data-i]').length >= 2", 'peek')); key(pg, 'Escape')
    key(pg, 'Meta+Shift+f'); pg.fill('#pkIn', 'again'); c('search across the project finds the other file', waits(pg, "$('peek').classList.contains('po') && /other\\.ts/.test($('pkList').textContent)", 'project search')); key(pg, 'Escape')
    open_file(pg, 'sub/other.ts')
    box = pg.evaluate("(() => { const s = [...document.querySelectorAll('#hl .l')][1]; const r = document.createRange(); const w = document.createTreeWalker(s, NodeFilter.SHOW_TEXT); let n, at = 0; const i = s.textContent.indexOf('greet(');"
                      " while ((n = w.nextNode())) { if (at + n.length > i + 2) { r.setStart(n, i + 2 - at); r.setEnd(n, i + 3 - at); break; } at += n.length; } const b = r.getBoundingClientRect(); return [b.left + b.width / 2, b.top + b.height / 2]; })()")
    pg.keyboard.down('Meta'); pg.mouse.click(box[0], box[1]); pg.keyboard.up('Meta')
    c('Cmd+click shows the declaration', waits(pg, "!$('df').hidden && /function greet/.test($('dfCode').textContent)", 'def card')); key(pg, 'Escape')
    if ev(pg, "$('term').hidden"): key(pg, 'Alt+t')
    term_run(pg, 'echo smoke-$((40+2))')
    c('the terminal runs a command', waits(pg, "/smoke-42/.test($('tmLog').textContent)", 'terminal output', 15))
    open_file(pg, 'calc.js'); pg.focus('#ta'); key(pg, 'Alt+l')
    c('Live prints next to the line', waits(pg, "/42/.test([...document.querySelectorAll('#hl .lv')].map(e => e.textContent).join(' '))", 'live', 20)); key(pg, 'Alt+l')
    key(pg, 'Alt+g'); fr = lambda: next((f for f in pg.frames if '/git' in f.url), None)
    c('Alt+G opens the git screen', waits(pg, "!$('gitView').hidden", 'git view') and waits(pg, lambda s: fr() and fr().evaluate("document.readyState === 'complete' && /first/.test(document.body.textContent)"), 'git frame', 10))
    if fr(): fr().evaluate("parent.postMessage('beacon-close-git', '*')")
    if not waits(pg, "$('gitView').hidden", 'git closed', 2): key(pg, 'Alt+g')
    pg.bring_to_front(); pg.focus('#ta'); key(pg, 'Alt+k'); opened = waits(pg, "!$('cm').hidden", 'commit window'); key(pg, 'Escape', .5)
    c('Alt+K opens the commit window, Esc closes it', opened and waits(pg, "$('cm').hidden", 'commit closed'))
    before = ev(pg, "[$('themeBtn').textContent, $('synBtn').textContent]"); pg.focus('#ta')
    for b in ('themeBtn', 'themeBtn', 'synBtn', 'fontBtn'): pg.click('#' + b)
    key(pg, 'Meta+e'); pg.click('#sndBtn'); pg.click('#sndBtn'); pg.focus('#ta')
    after = ev(pg, "[$('themeBtn').textContent, $('synBtn').textContent]")
    c('theme, syntax palette, font, height and sound switch', before[0] != after[0] and before[1] != after[1] and not pg.errs, pg.errs)
    cut_socket(pg); restore_socket(pg); c('the page comes back after the socket is cut', state(pg)['ses'] == '')
    pg.reload(); ready(pg); open_file(pg, 'app.ts')
    c('after a reload the page works and the console is clean', 'edited' in text(pg) and not pg.errs and ev(pg, "__early.length === 0"), pg.errs)
    pg.context.close(); stop(srv)

def as_file(br):
    pg = page(br, pathlib.Path(SRC, 'web', 'index.html').as_uri(), TRAP); c = lambda name, cond, note='': check('file: ' + name, cond, note)
    ok = waits(pg, "/Vela Sahar/.test($('ta').value) && " + SHOWN, 'the draft')
    c('the draft opens, nothing in the console', ok and not pg.errs and ev(pg, "__early.length === 0"), pg.errs or ev(pg, "__early.join(' ')"))
    type_text(pg, 'const x = 1;\n'); c('typing paints', text(pg) == 'const x = 1;\n' and (line_classes(pg, 1) or [0, []])[1] != [])
    for b in ('themeBtn', 'synBtn'): pg.click('#' + b)
    c('theme and syntax palette switch', not pg.errs, pg.errs); pg.context.close()

# one name, one function: of two top-level functions with the same name the later script silently wins (a repeated const or let is an error in the console by itself)
decl = {}
for f in sorted(glob.glob(SRC + '/web/js/**/*.js', recursive=True)):
    for m in set(re.findall(r'^(?:(?:async )?function\*?|var|let|const|class) +([\w$]+)', open(f, encoding='utf-8').read(), re.M)): decl.setdefault(m, []).append(os.path.relpath(f, SRC + '/web/js'))
twice = {n: fs for n, fs in decl.items() if len(fs) > 1}
check('no top-level name is declared in two scripts', not twice, twice)

BIN = build(SRC)
with browser() as br:
    served(br, 'disk', SRC)
    served(br, 'embedded', None)
    as_file(br)
done('smoke ' + SRC)
