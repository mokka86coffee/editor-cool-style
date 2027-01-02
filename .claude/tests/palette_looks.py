# Камин, часть 16, step 1: the window of Cmd+P is drawn through a list of looks (palLooks; PAL_LOOK, the first look, is the window as it was).
#   P1 palLooks and PAL_LOOK are there, PAL_LOOK is the look when no other one is on
#   P2 in every state of the window its markup, the box, the focus and how far the list is scrolled are those of palette_looks.json, taken from the code before the looks were split off
#   P3 a look put into palLooks draws the window: what paint() is given, the order of show, cover, shut and the focus, a switch in the open window
#   P4 palFound: how many files fit the words, before the list is cut to 40
#   P5 a fresh list of files keeps the chosen line by its file, not by its number; a line of words is not looked for
#   P6 a click beside the window leaves the caret in the code
#   Made-up files in a temporary HOME.
#   python3 .claude/tests/palette_looks.py             compare
#   BEACON_RECORD=1 python3 .claude/tests/palette_looks.py   write palette_looks.json anew (only when the look of the window is changed on purpose)
import json
from beacon_test import *

GOLD = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'palette_looks.json'); REC = bool(os.environ.get('BEACON_RECORD'))
H = tempfile.mkdtemp(prefix='home-', dir=TMP)
def put(d, files):
    for f, t in files.items(): p = os.path.join(d, f); os.makedirs(os.path.dirname(p), exist_ok=True); open(p, 'w', encoding='utf-8').write(t)
def git(d, *a): subprocess.run(['git', *a], cwd=d, check=True, env=git_env())
A, E = os.path.join(H, 'demo'), os.path.join(H, 'empty')
put(A, {'app.ts': 'const a = 1;\n', 'zeta.ts': 'const z = 1;\n', '<b>&.ts': 'const b = 1;\n', 'src/core/deep/main.ts': 'const m = 1;\n', 'src/core/notes.md': 'demo\n', 'src/util.ts': 'const u = 1;\n', 'Docs/читай меня.md': 'demo\n'})
put(A, {f'many/item{i:02}.ts': f'const i = {i};\n' for i in range(60)}); put(A, {f'forty/quad{i:02}.go': 'package main\n' for i in range(40)}); put(A, {f'forty/quart{i:02}.css': 'a {}\n' for i in range(41)})
git(A, 'init', '-q', '-b', 'main'); git(A, 'add', '-A'); git(A, 'commit', '-qm', 'first'); put(A, {'src/util.ts': 'const u = 2;\n', 'src/fresh.ts': 'const f = 1;\n'})   # one changed file, one new
os.makedirs(E); put(H, {'other/one/a.ts': '1\n', 'other/two/b.ts': '2\n', 'locked/c.ts': '3\n'})

SNAP = """(() => { const a = document.activeElement, c = $('pal').cloneNode(true); c.querySelector('#palList').innerHTML = '';
  return { hidden: $('pal').hidden, value: $('palIn').value, hint: $('palIn').placeholder, box: c.outerHTML, list: $('palList').innerHTML, top: Math.round($('palList').scrollTop), focus: a.id || a.tagName, sel: palSel, mode: palMode }; })()"""
def norm(s): return s.replace(os.path.realpath(TMP), 'TMP').replace(TMP, 'TMP') if isinstance(s, str) else s
got = {}
def keep(name, s): got[name] = {k: norm(v) for k, v in s.items()}
def snap(pg, name, cond='true'):
    if not waits(pg, cond, name): check('reached: ' + name, False, ev(pg, "$('palList').textContent.slice(0, 150)"))
    time.sleep(.35); keep(name, ev(pg, SNAP))
def put_in(pg, text): pg.focus('#palIn'); pg.fill('#palIn', text)
def keys(pg, *ks):
    for k in ks: key(pg, k, .04)
def folders(pg): key(pg, 'Alt+o', 1.1)                                          # for a second after an Alt key the page drops text that comes without a key (typing.js, altEat), and fill() is such a text
OPEN, SHUT = "!$('pal').hidden", "$('pal').hidden"
has = lambda t: f"$('palList').textContent.includes({json.dumps(t, ensure_ascii=False)})"

with browser() as br:
    srv = start(build(), A, home=H)
    if not check('a temporary HOME, 127.0.0.1, not 4777', srv.home.startswith(TMP) and '127.0.0.1' in srv.url and ':4777' not in srv.url): done('palette_looks')
    pg = page(br, srv.url, init=STILL); ready(pg)
    # the tree
    snap(pg, 'opened by itself, no open file', OPEN); keys(pg, 'ArrowDown', 'ArrowDown'); snap(pg, 'no open file, two down'); keys(pg, 'ArrowUp', 'ArrowUp', 'ArrowUp'); snap(pg, 'up over the top, past the line of words')
    keys(pg, 'ArrowDown', 'ArrowRight'); snap(pg, 'a folder unfolded'); keys(pg, 'ArrowRight'); snap(pg, 'right again: into the folder'); keys(pg, 'ArrowLeft'); snap(pg, 'left on a file'); keys(pg, 'ArrowUp', 'ArrowLeft'); snap(pg, 'a folder folded')
    key(pg, 'Escape'); snap(pg, 'closed, no open file', SHUT)
    open_file(pg, 'src/core/deep/main.ts'); snap(pg, 'closed by opening a file', SHUT); keep('opening, from memory', ev(pg, "(palette('tree'), " + SNAP + ")")); snap(pg, 'the tree down to the open file', OPEN)
    keys(pg, 'ArrowDown', 'ArrowDown', 'ArrowDown'); snap(pg, 'the choice beside the open file'); keys(pg, 'ArrowUp', 'ArrowUp', 'ArrowUp', 'ArrowUp', 'ArrowLeft'); snap(pg, 'left on a folder folds it')
    keys(pg, 'ArrowLeft'); snap(pg, 'left on a folded folder: to its parent'); pg.click('#palList .pi:has-text("many")'); snap(pg, 'a click on a folder'); keys(pg, *['ArrowDown'] * 45); snap(pg, 'far down a long folder'); pg.click('#palList .pi:has-text("many")'); snap(pg, 'the long folder folded')
    # the words
    for q, n in [('util', 'a name'), ('core/', 'a piece of the path'), ('cdmn', 'letters apart'), ('  MAIN ts ', 'spaces and capitals'), ('<b>', 'signs of markup'), ('quad', 'forty fit'), ('quart', 'forty one fit'), ('item', 'sixty fit'), ('zzzqq', 'nothing fits'), ('   ', 'only spaces'), (' ~', 'a space before ~')]: put_in(pg, q); snap(pg, n)
    put_in(pg, 'item'); keys(pg, *['ArrowDown'] * 30); snap(pg, 'far down what was found'); ev(pg, 'void palRender(true)'); snap(pg, 'drawn anew with the same choice'); put_in(pg, ''); snap(pg, 'the words wiped')
    pg.mouse.click(8, 600); wait(pg, SHUT, 'closed by a click beside')                       # the focus after it is P6's
    ev(pg, 'ta.focus()'); key(pg, 'Meta+p'); key(pg, 'Meta+p'); snap(pg, 'closed by Cmd+P again', SHUT)
    # another folder
    folders(pg); snap(pg, 'another folder', has('other')); keys(pg, 'ArrowDown', 'ArrowDown'); snap(pg, 'another folder, two down'); put_in(pg, '~/ot'); snap(pg, 'a piece of a name of a folder', has('other')); key(pg, 'Tab'); snap(pg, 'Tab: into the folder', has('one')); keys(pg, 'ArrowLeft'); snap(pg, 'left: one level up', has('demo'))
    put_in(pg, '~/other/zzz'); snap(pg, 'no such folder inside'); put_in(pg, '~/none/'); snap(pg, 'a folder that is not there', "!" + has('открыть')); put_in(pg, '~/none/x/'); snap(pg, 'a folder that is not there, deeper'); put_in(pg, ''); snap(pg, 'the box of folders wiped', has('other'))
    key(pg, 'Meta+p'); snap(pg, 'back to the files', "palMode === 'tree'"); put_in(pg, '~'); snap(pg, '~ among the files', has('открыть')); put_in(pg, '~/other/'); snap(pg, 'a folder among the files', has('one')); put_in(pg, 'util'); snap(pg, 'words after a folder')
    ev(pg, "void (window.__c0 = call, call = (op, a) => op === 'dirs' ? new Promise(() => {}) : __c0(op, a), dirCache.clear(), palette('dirs'))"); snap(pg, 'the folders are on their way'); keys(pg, 'ArrowDown'); snap(pg, 'the folders are on their way, a key down'); ev(pg, 'void (call = __c0)'); key(pg, 'Escape')
    # refusals
    key(pg, 'Escape'); ev(pg, 'ta.focus()'); type_text(pg, 'unsaved'); folders(pg); put_in(pg, '~/other/'); wait(pg, has('one'), 'the folder'); key(pg, 'Enter'); snap(pg, 'not saved', has('не сохранён')); keys(pg, 'ArrowDown'); snap(pg, 'not saved, one down'); key(pg, 'Escape'); save(pg)
    folders(pg); put_in(pg, '~/locked/'); wait(pg, has('открыть'), 'the folder'); shutil.rmtree(os.path.join(H, 'locked')); key(pg, 'Enter'); snap(pg, 'the server refuses', "!!$('palList').querySelector('.err')"); put_in(pg, '~/other/'); snap(pg, 'the refusal goes with the next letter', has('one'))
    # the connection
    ev(pg, 'dirCache.clear()'); cut_socket(pg); put_in(pg, '~/other/one/'); snap(pg, 'no connection, another folder', "!" + has('открыть')); restore_socket(pg); key(pg, 'Escape'); key(pg, 'Meta+p'); time.sleep(.3); cut_socket(pg); snap(pg, 'the connection lost over the tree'); keys(pg, 'ArrowDown'); snap(pg, 'no connection, one down the tree')
    put_in(pg, 'app'); snap(pg, 'no connection, words'); put_in(pg, ''); snap(pg, 'no connection, the words wiped'); key(pg, 'Escape'); key(pg, 'Meta+p'); snap(pg, 'no connection: does not open', SHUT); restore_socket(pg)
    ev(pg, "void (window.__f = fileList, online = false, fileList = [], tree = null, palette('tree'), $('pal').hidden = false, palMode = 'tree', $('palIn').value = '', palRender())"); snap(pg, 'no files and no connection'); ev(pg, "void (online = true, setFiles(__f), palette(false))")
    ev(pg, "void (away = true)"); key(pg, 'Meta+p'); snap(pg, 'away: no tree', SHUT); folders(pg); snap(pg, 'away: another folder', has('other')); key(pg, 'Escape'); ev(pg, "void (away = false)")
    ev(pg, "void (sshLabel = 'demo-host', paintTag())"); key(pg, 'Meta+p'); snap(pg, 'over SSH'); key(pg, 'Escape'); ev(pg, "void (sshLabel = '', paintTag())")
    # a folder with no files, and there and back
    folders(pg); put_in(pg, '~/empty/'); wait(pg, has('открыть'), 'the folder'); key(pg, 'Enter'); snap(pg, 'a folder with no files', has('в папке нет файлов'))
    put(E, {'first.ts': '1\n'}); ev(pg, 'void treeLoad().then(() => palRender(true))'); wait(pg, has('first.ts'), 'the file'); check('P5d a line of words chosen: the first line stays chosen, not the words at the end', ev(pg, 'palSel') == 0, ev(pg, 'palSel'))
    ev(pg, "void chroot('~/demo')"); snap(pg, 'in the first folder again', "myDir === '~/demo' && " + has('app.ts'))
    if REC: open(GOLD, 'w', encoding='utf-8').write('{\n' + ',\n'.join(json.dumps(k, ensure_ascii=False) + ': ' + json.dumps(v, ensure_ascii=False) for k, v in got.items()) + '}\n'); print('written', len(got), os.path.getsize(GOLD)); done('recorded')
    gold = json.load(open(GOLD, encoding='utf-8')); check('P2 the same states as in the file', list(got) == list(gold), set(got) ^ set(gold))
    for k, v in got.items():
        w = gold.get(k) or {}; check('P2 ' + k, v == w, next(((f, v[f], w.get(f)) for f in v if v[f] != w.get(f)), ''))
    print('states compared:', len(got))

    # P4
    found = []
    for q in ('util', 'quad', 'quart', 'item', 'zzzqq', ''): put_in(pg, q); found.append(ev(pg, "typeof palFound === 'undefined' ? null : palFound"))
    check('P4 palFound: all that fit, not the forty shown', found == [1, 40, 41, 60, 0, 0], found)
    # P5: a fresh list with a file above the chosen one
    at = "(r => r && (r.path || r.name))(palHits[palSel])"; key(pg, 'Escape'); open_file(pg, 'zeta.ts'); put(A, {'aaa.ts': '1\n'}); key(pg, 'Meta+p'); wait(pg, "fileList.includes('aaa.ts') && " + has('aaa.ts'), 'the new file')
    check('P5a opened, and a new file came above: the open file is still the chosen one', ev(pg, at) == 'zeta.ts' and ev(pg, "$('palList').querySelector('.on') === $('palList').querySelector('.now')"), ev(pg, at))
    put_in(pg, 'item'); keys(pg, *['ArrowDown'] * 3); w = ev(pg, at); put(A, {'item.ts': '1\n'}); ev(pg, 'void treeLoad().then(() => palRender(true))'); wait(pg, "palHits.some(r => r.path === 'item.ts')", 'the new file'); check('P5b the same among what was found', ev(pg, at) == w, (w, ev(pg, at)))
    n = ev(pg, 'palSel'); ev(pg, "void (setFiles(fileList.filter(p => p !== palHits[palSel].path)), palRender(true))"); check('P5c the chosen file is gone: the same number', ev(pg, 'palSel') == n, (n, ev(pg, 'palSel')))
    folders(pg); wait(pg, has('other'), 'the folders'); keys(pg, 'ArrowDown', 'ArrowDown', 'ArrowDown'); w = ev(pg, at); os.makedirs(os.path.join(H, 'aaa')); ev(pg, 'void (dirCache.clear(), palRender(true))'); wait(pg, has('aaa'), 'the new folder'); check('P5e the same among the folders', w and ev(pg, at) == w, (w, ev(pg, at))); key(pg, 'Escape')
    # P6
    key(pg, 'Meta+p'); pg.mouse.click(8, 600); time.sleep(.2); check('P6 a click beside: closed, the caret in the code', ev(pg, SHUT + " && document.activeElement === ta"), ev(pg, "document.activeElement.id || document.activeElement.tagName"))

    if check('P1 palLooks is there, PAL_LOOK is the look', ev(pg, "typeof palLooks === 'object' && typeof PAL_LOOK === 'object' && palLook === PAL_LOOK"), 'no palLooks'):
        ev(pg, """(() => { window.__on = true; window.__did = []; const log = (n, x) => { __did.push([n, x, $('pal').hidden, document.activeElement === ta]); };
          palLooks.push({ on: () => __on, show: () => log('show'), shut: () => { log('shut'); $('palList').innerHTML = ''; }, cover: on => log('cover', on), paint: o => { log('paint'); window.__o = { ...o }; $('palList').innerHTML = '<p>' + o.hits.length + '</p>'; } }); })()""")
        did = "(() => { const d = __did.map(x => x[0] + (x[1] === undefined ? '' : ' ' + x[1])); return d.filter((x, i) => x !== d[i - 1]); })()"
        old = ev(pg, "$('palList').innerHTML"); ev(pg, 'void palLookSet()'); check('P3a closed: the look is not touched before the window opens', ev(pg, '__did.length === 0 && palLook === PAL_LOOK') and ev(pg, "$('palList').innerHTML") == old)
        ev(pg, "void (__did.length = 0, palette('tree'))"); time.sleep(.3); c = ev(pg, "({ did: " + did + ", hid: __did[0][2], list: $('palList').innerHTML, n: palHits.length, focus: document.activeElement.id })")
        check('P3b opening: shown, then show, cover, paint; the list is the look\'s own', c['did'] == ['show', 'cover true', 'paint'] and c['hid'] is False and c['list'] == f"<p>{c['n']}</p>" and c['focus'] == 'palIn', c)
        o = lambda: ev(pg, "({ keys: Object.keys(__o).sort().join(' '), same: __o.hits === palHits, sel: __o.sel === palSel, found: __o.found, kind: __o.kind, q: __o.q, hints: __o.hits.filter(r => r.hint).map(r => r.t), notes: __o.hits.filter(r => r.t === 'note' && !r.hint).map(r => r.text) })")
        t = o(); check('P3c paint() over the tree', t == {'keys': 'found hits kind q sel', 'same': True, 'sel': True, 'found': 0, 'kind': 'tree', 'q': '', 'hints': ['note'], 'notes': []}, t)
        put_in(pg, ' IT em'); t = o(); check('P3d paint() of words', t['kind'] == 'find' and t['q'] == 'item' and t['found'] == 61 and t['hints'] == [] and t['same'] and t['sel'], t)
        put_in(pg, 'zzzqq'); t = o(); check('P3e nothing fits: a line of words without hint', t['found'] == 0 and t['notes'] == ['ничего не найдено'] and t['hints'] == [], t)
        put_in(pg, '~/other/'); wait(pg, "palHits.some(r => r.name === 'one')", 'the folder'); t = o(); check('P3f ~ among the files: dirs', t['kind'] == 'dirs' and t['found'] == 0 and t['hints'] == ['note'] and t['notes'] == [], t)
        ev(pg, "void (__did.length = 0, palette('dirs'))"); time.sleep(.3); t = o(); d = ev(pg, did); check('P3g over to another folder in the open window: only paint', t['kind'] == 'dirs' and d == ['paint'], (t, d))
        put_in(pg, '~/other/'); wait(pg, "palHits.some(r => r.name === 'one')", 'the folder'); keys(pg, 'ArrowDown'); ev(pg, "void (__did.length = 0, __on = false, palLookSet())"); c = ev(pg, "({ did: " + did + ", v: $('palIn').value, sel: palSel, on: $('palList').querySelectorAll('.pi.on').length, look: palLook === PAL_LOOK, focus: document.activeElement.id })")
        check('P3h a switch in the open window: the cover off, shut, the old look drawn; the box, the choice and the focus stay', c == {'did': ['cover false', 'shut'], 'v': '~/other/', 'sel': 1, 'on': 1, 'look': True, 'focus': 'palIn'}, c)
        ev(pg, "void (__did.length = 0, __on = true, palLookSet(), palLookSet())"); c = ev(pg, did); check('P3i and back, asked twice', c == ['show', 'cover true', 'paint'] and ev(pg, "__did.length === 3 && palSel === 1 && document.activeElement.id === 'palIn'"), c)
        ev(pg, "void (__did.length = 0, palette(false))"); c = ev(pg, "({ did: __did, ta: document.activeElement === ta, list: $('palList').innerHTML })"); check('P3j closing: hidden, the cover off, shut, and only then the caret', c == {'did': [['cover', False, True, False], ['shut', None, True, False]], 'ta': True, 'list': ''}, c)
        ev(pg, "void (__did.length = 0, $('palIn').blur(), ta.blur(), palette(false))"); check('P3k closing what is closed: nothing of the look, the caret in the code as before', ev(pg, '__did.length === 0 && document.activeElement === ta'))
        ev(pg, "void (__on = false, palette('tree'))"); check('P3l opened with the old look on: the old markup', ev(pg, "palLook === PAL_LOOK && $('palList').querySelectorAll('.pi').length === palHits.length")); key(pg, 'Escape')
    check('no page errors', not pg.errs, pg.errs[:3])
done('palette_looks')
