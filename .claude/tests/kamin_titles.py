# «камин» without the browser's tooltips (title): the butterfly and its buttons, the tree of files, the list of functions, the disc of the errors, the line of the path of a pocket card; a button without words keeps
# its name for a reader (aria-label). Kept: the card of the pocket, its pin, the fan of the changed files; the old themes keep all of theirs.
#   python3 .claude/tests/kamin_titles.py
from beacon_test import *
L, D = 'светлая камин', 'тёмная камин'
ON = lambda n: f"setTheme(THEMES.findIndex(t => t[0] === '{n}'))"
LONG = 'src/' + 'VeryLongNameOfAFileThatHasNoRoom' * 3 + '.ts'
CODE = ''.join(f'export function part{i}(a: number) {{\n  return value{i};\n}}\n' for i in range(12))
PUT = """(() => { cur.dg = { text: ta.value, mtime: 0, ts: [2, 5].map(line => ({ line, col: 10, endLine: line, endCol: 16, sev: 'error', code: '2304', msg: `Cannot find name 'value${line}'.` })), lint: [], edit: -1, at: 0, by: null }; dgIndex(cur.dg); draw(); })()"""
TIPS = lambda s: f"[...document.querySelectorAll('{s}')].flatMap(e => [e, ...e.querySelectorAll('*')]).filter(e => e.getAttribute('title')).map(e => e.getAttribute('title'))"
NAMES = lambda s: f"[...document.querySelectorAll('{s}')].map(e => e.getAttribute('aria-label') || '')"

with browser() as br:
    d = project({'src/note.ts': CODE, LONG: 'x\n', 'src/b.ts': 'x\n'}, git=True); open(d + '/src/b.ts', 'a').write('y\n')
    srv = start(build(), d, home=tempfile.mkdtemp(prefix='home-', dir=TMP)); pg = page(br, srv.url, "localStorage.setItem('beacon-sidepin', '0');"); ready(pg); pg.set_viewport_size({'width': 1440, 'height': 900})
    if not ev(pg, "$('pal').hidden"): key(pg, 'Escape')
    ev(pg, 'tm.on && termToggle(false)'); open_file(pg, 'note.ts'); waits(pg, 'rd.chg.length === 1 && pocket.loaded', 'the changed file')
    ev(pg, "(ta.focus(), ta.setSelectionRange(0, starts[3] - 1), 0)"); key(pg, 'Alt+a', .8)
    for n in (L, D):
        ev(pg, ON(n)); time.sleep(.8); ev(pg, "paintBranch({ branch: 'main', flags: '!', ahead: 2 })"); time.sleep(.2)
        t, a = ev(pg, TIPS('#kmFly')), ev(pg, NAMES('#kmFly button')); check(f'«{n}»: the butterfly and its buttons: no tooltip, the names are there', t == [] and len(a) == 9 and all(a), [t, a])
        t = ev(pg, TIPS('#pocket .kpw')); check('the pocket: none on the line of the path', ev(pg, "document.querySelectorAll('#pocket .kpw').length") == 1 and t == [], t)
        t = ev(pg, "['.kpt', '.kpt button'].map(s => document.querySelector('#pocket ' + s).title)"); check('  the card and the pin keep theirs', 'Alt+клик' in t[0] and t[1].startswith('Закрепить'), t)
        t = ev(pg, TIPS('#kmFan')); check('the fan keeps the path', 'src/b.ts' in t, t)
        key(pg, 'Meta+g', .2); waits(pg, 'oc.on && !oc.raf', 'the tree'); time.sleep(.2)
        k = ev(pg, "[document.querySelectorAll('#ocLabs q').length, document.querySelectorAll('#ocLabs u').length]"); t, a = ev(pg, TIPS('#ocLabs b, #ocLabs u')), ev(pg, NAMES('#ocLabs u'))
        check('the tree: a name cut short and the marks of the changes are there', k[0] >= 1 and k[1] >= 2, k); check('  no tooltip, the marks have names', t == [] and all(a), [t, a]); key(pg, 'Meta+g', .2); waits(pg, '!oc.on', 'closed')
        ev(pg, 'kmFun()'); waits(pg, "document.querySelectorAll('#kmDialH button').length === 12", 'the functions'); t = ev(pg, TIPS('#kmDial')); check('the functions: 12 rows, no tooltip', ev(pg, "document.querySelectorAll('#kmDialH button').length") == 12 and t == [], t)
        ev(pg, 'kmFun()'); time.sleep(.4); ev(pg, PUT); ev(pg, "document.querySelector('#kmErr [data-v=error]').click()"); waits(pg, "document.querySelectorAll('#kmEdH button').length === 2", 'the disc')
        t = ev(pg, TIPS('#kmErrs')); check('the disc of the errors: two rows, no tooltip; its button has a name', ev(pg, "document.querySelectorAll('#kmEdH button').length") == 2 and t == [] and ev(pg, NAMES('#kmEdD')) == ['закрыть'], [t, ev(pg, NAMES('#kmEdD'))]); ev(pg, 'dgOff()'); time.sleep(.4)
    ev(pg, 'setTheme(0)'); time.sleep(.6); t = ev(pg, "['gitBtn', 'cmBtn', 'rootBtn', 'meetBtn'].map(i => $(i).title)"); check('an old theme: the buttons keep theirs', all(t), t)
    t = ev(pg, TIPS('#pocket')); check('  the pocket too', len(t) > 0, t); check('no errors on the page', not pg.errs, pg.errs); stop(srv)
done('kamin_titles')
