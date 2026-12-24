# D02: a tab returns the server to its own folder, also one outside HOME that the server has had open; when the folder cannot be opened
# the tab is away (shows nothing of the server's folder, saves nothing) and comes back by itself when the folder is there again.
import os, sys; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from beacon_test import *

H = os.path.join(TMP, 'home'); os.makedirs(H)
A, B = os.path.join(H, 'projA'), os.path.join(H, 'projB')
for d, f in ((A, 'app.ts'), (B, 'b.ts')):
    os.makedirs(d); open(os.path.join(d, f), 'w').write('const a = 1;\n')
rd = lambda p: open(p).read()
B0 = rd(os.path.join(B, 'b.ts'))

def other_tab(br, url, path):   # a second tab takes the free session, moves the server and goes away
    pb = page(br, url); ready(pb)
    r = pb.evaluate("p => call('chroot', {path: p}).then(r => r.dir, e => 'ERR:' + e.message)", path); pb.close(); time.sleep(.8); return r
def js(pg, expr): return pg.evaluate(expr)
AWAY = lambda s: 'недоступна' in s['tag']

binary = build()
with browser() as br:
    srv = start(binary, A, home=H)
    pg = page(br, srv.url); ready(pg); open_file(pg, 'app.ts')
    # 1: regression D01
    type_text(pg, 'one'); cut_socket(pg); other_tab(br, srv.url, '~/projB'); restore_socket(pg); time.sleep(.6); save(pg)
    check('D01: A вернул сервер в projA, сохранение туда, projB не тронут', rd(os.path.join(A, 'app.ts')) == 'one' and sorted(os.listdir(B)) == ['b.ts'], state(pg)['tag'])
    # 4: projA renamed while A is away
    type_text(pg, 'two'); cut_socket(pg); other_tab(br, srv.url, '~/projB'); os.rename(A, A + '_x'); restore_socket(pg)
    ok = waits(pg, AWAY, 'away')
    key(pg, 'Meta+p')
    check('папка пропала: away с сообщением, Cmd+P не открывает дерево', ok and js(pg, "away && document.getElementById('pal').hidden && !JSON.stringify(fileList).includes('b.ts')"), state(pg)['tag'])
    r = js(pg, "(async () => { const s = await call('search', {text: 'const'}).then(() => 'ok', e => e.message); peekOpen('proj'); await cmOpen(); gitToggle(true);"
               " return [s, document.getElementById('peek').hidden, cmEl.hidden, document.getElementById('gitView').hidden]; })()")
    check('away: поиск, Alt+K, Alt+G не дают данных projB', r == ['folder away', True, True, True], r)
    save(pg); t = state(pg)['tag']
    check('away: первый Cmd+S — верное сообщение, ничего не записано', 'недоступна' in t and 'изменён' not in t and rd(os.path.join(A + '_x', 'app.ts')) == 'one' and rd(os.path.join(B, 'b.ts')) == B0 and sorted(os.listdir(B)) == ['b.ts'], t)
    # 5: the folder is back, focus brings the tab back
    os.rename(A + '_x', A); js(pg, "dispatchEvent(new Event('focus'))")
    ok = waits(pg, "!away && JSON.stringify(fileList).includes('app.ts')", 'back')
    save(pg)
    check('папка вернулась: по фокусу вкладка снова работает, Cmd+S пишет в projA', ok and rd(os.path.join(A, 'app.ts')) == 'two', state(pg)['tag'])
    # 5b: away, the folder is back, the socket drops and returns: the tab works again
    cut_socket(pg); other_tab(br, srv.url, '~/projB'); os.rename(A, A + '_z'); restore_socket(pg); w = waits(pg, AWAY, 'away')
    os.rename(A + '_z', A); cut_socket(pg); restore_socket(pg); ok = waits(pg, "!away && JSON.stringify(fileList).includes('app.ts')", 'back')
    type_text(pg, 'three'); save(pg)
    check('away → папка вернулась → обрыв и возврат сокета: Cmd+S пишет в projA', w and ok and rd(os.path.join(A, 'app.ts')) == 'three', state(pg)['tag'])
    # 6a: away with unsaved text: Alt+O does not lead away, the text stays
    type_text(pg, 'unsaved'); cut_socket(pg); other_tab(br, srv.url, '~/projB'); os.rename(A, A + '_u'); restore_socket(pg); waits(pg, AWAY, 'away')
    key(pg, 'Alt+o'); time.sleep(.3); js(pg, "chroot('~/projB')"); time.sleep(.3)
    r = js(pg, "[away, myDir, document.getElementById('ta').value, document.getElementById('pal').textContent + document.getElementById('tagS').textContent]")
    check('away + несохранённый текст: Alt+O не уводит, просит скопировать, текст цел', r[0] and r[1] == '~/projA' and r[2] == 'unsaved' and 'скопируйте' in r[3], r)
    key(pg, 'Escape'); os.rename(A + '_u', A); js(pg, "dispatchEvent(new Event('focus'))"); waits(pg, '!away', 'back'); save(pg)
    # 6: away without unsaved text: Alt+O picks another folder
    cut_socket(pg); other_tab(br, srv.url, '~/projB'); os.rename(A, A + '_y'); restore_socket(pg); waits(pg, AWAY, 'away')
    key(pg, 'Alt+o'); picker = waits(pg, "!document.getElementById('pal').hidden && palMode === 'dirs'", 'picker')
    js(pg, "chroot('~/projB')")
    check('away без несохранённого: Alt+O открывает выбор, переход в projB работает', picker and waits(pg, "!away && myDir === '~/projB' && JSON.stringify(fileList).includes('b.ts')", 'projB'), state(pg)['tag'])
    errs = list(pg.errs); pg.close(); stop(srv)

    # 2, 3, 7: a server started outside HOME
    O = project(); srv = start(binary, O, home=H)
    pg = page(br, srv.url); ready(pg); open_file(pg, 'app.ts')
    type_text(pg, 'out'); cut_socket(pg); other_tab(br, srv.url, '~/projB'); restore_socket(pg); time.sleep(.6); save(pg)
    check('сервер вне HOME: A вернул его в свою папку и сохранил там', rd(os.path.join(O, 'app.ts')) == 'out' and sorted(os.listdir(B)) == ['b.ts'], state(pg)['tag'])
    N = project()
    check('новая папка вне HOME — отказ', js(pg, f"call('chroot', {{path: {N!r}}}).then(r => r.dir, e => e.message)") == 'outside the home folder')
    L = os.path.join(TMP, 'link'); os.symlink(O, L)
    S = os.path.join(TMP, 'same'); os.makedirs(os.path.join(S, os.path.basename(O)))
    r = js(pg, f"call('chroot', {{path: {L!r}}}).then(r => r.dir, e => 'ERR:' + e.message)")
    check('символьная ссылка на запомненную папку принимается', not r.startswith('ERR') and os.path.realpath(r) == os.path.realpath(O), r)
    check('папка с тем же именем, но другая — отказ', js(pg, f"call('chroot', {{path: {os.path.join(S, os.path.basename(O))!r}}}).then(r => r.dir, e => e.message)") == 'outside the home folder')
    # Р19: one place asks for the file list; of two requests the later one sets it, whatever the order of the answers, and both go on with that list
    web = os.path.join(REPO, 'web', 'js'); asks = [f for r_, _, fs in os.walk(web) for f in fs for _ in re.findall(r"call\('tree'", open(os.path.join(r_, f), encoding='utf-8').read())]
    check("Р19: call('tree') в одном месте страницы", asks == ['palette.js'], asks)
    for name, order_ in (('по порядку', (0, 1)), ('наоборот', (1, 0))):
        r = js(pg, """(async () => { const real = call, res = []; call = (op, a) => op === 'tree' ? new Promise(r => res.push(r)) : real(op, a);
          try { palette('tree'); const b = treeLoad(); for (const i of %s) { res[i]({ files: [['old.ts'], ['new.ts']][i] }); await new Promise(r => setTimeout(r, 20)); }
            const l = await b; return [res.length, l, fileList, palHits.filter(x => x.t === 'file').map(x => x.path)]; }
          finally { call = real; palette(false); } })()""" % list(order_))
        check(f'Р19: два запроса дерева, ответы {name}: в списке и в открытой палитре — поздний', r == [2, ['new.ts'], ['new.ts'], ['new.ts']], r)
    check('нет ошибок в консоли', not errs and not pg.errs, errs + pg.errs)
    pg.close(); stop(srv)
done('session_folder')
