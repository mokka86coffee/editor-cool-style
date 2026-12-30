# The price of the tree of files (js/tools/octo.js, octo-root.js, octo-sheets.js), in counts, not in time: what is built and drawn for one action of the owner.
# One show per opening, no gitchanges; the same marks or the same list: nothing; at rest no frame at all; closed: nothing; names only for what is seen;
# a letter: one show; an arrow: the list is not built again, two names are written; the wheel: once a frame.
#   python3 .claude/tests/octo_cost.py      (OCTO_SRC=<folder>: another copy of the sources)
from beacon_test import *

def files():
    f = {'README.md': '# r\n', 'src/main.ts': 'x\n', 'src/routes.ts': 'x\n', 'src/theme.ts': 'x\n', 'src/app/a.ts': 'x\n', 'lib/z.ts': 'x\n'}
    for d in range(30):
        for i in range(100): f[f'big/d{d:02d}/f{i:03d}.ts'] = 'x\n'
    return f
def frames(pg, k=4): ev(pg, f"(async () => {{ for (let i = 0; i < {k}; i++) await new Promise(requestAnimationFrame); }})()")   # a headless page may stand for seconds: wait for frames, not for time
def rest(pg): waits(pg, '!oc.raf', 'the end of the motion', 15)
def shows(pg): return ev(pg, 'oc.shows')

BIN = build(os.environ.get('OCTO_SRC') or REPO)
with browser() as br:
    d = project(files(), git=True); open(os.path.join(d, 'src/main.ts'), 'a').write('// changed\n')
    srv = start(BIN, d, home=tempfile.mkdtemp(prefix='home-', dir=TMP))
    pg = page(br, srv.url, init="window.__fr = {}; { const f = window.requestAnimationFrame; window.requestAnimationFrame = c => { __fr[c.name] = (__fr[c.name] || 0) + 1; return f.call(window, c); }; }"); ready(pg)
    if not ev(pg, "$('pal').hidden"): key(pg, 'Escape')
    open_file(pg, 'src/main.ts'); waits(pg, "rd.chg.length === 1", 'radar'); time.sleep(1)
    ev(pg, "(() => { const f = window.call; window.asked = []; window.call = function (op, ...a) { window.asked.push(op); return f.call(this, op, ...a); }; })()")

    s = shows(pg) or 0; key(pg, 'Meta+g', 1.5); rest(pg); a = ev(pg, 'window.asked')
    check('an opening shows the tree once', shows(pg) == s + 1, [s, shows(pg)])
    check('an opening asks the tree and no gitchanges', 'tree' in a and 'gitchanges' not in a, a)
    s = shows(pg); ev(pg, "rd.chg = rd.chg.map(f => ({ ...f }))"); frames(pg); check('the same marks in a new array: nothing', shows(pg) == s, shows(pg) - s)
    ev(pg, "setFiles([...fileList])"); ev(pg, 'ocRenew()'); check('the same list in a new array: the nodes stay, nothing is shown', shows(pg) == s and ev(pg, 'oc.list === fileList'), shows(pg) - s)
    ev(pg, "rd.chg = [...rd.chg, { path: 'src/routes.ts', st: 'M' }]"); frames(pg); check('a new mark: one show, the dot is there', shows(pg) == s + 1 and ev(pg, "document.querySelectorAll('.oc-it:not(.dir) u').length") == 2, shows(pg) - s)
    rest(pg); ev(pg, '__fr = {}'); dr = ev(pg, 'oc.draws'); time.sleep(2); f = ev(pg, '__fr')
    check('open and at rest, 2 s: not one frame of the tree, not one picture; the scene goes on', not f.get('ocFrame') and ev(pg, 'oc.draws') == dr and (f.get('frame') or 0) > 5, [f, ev(pg, 'oc.draws') - dr])
    check('at rest no layer is kept for a motion', ev(pg, "!$('ocLabs').classList.contains('mv') && getComputedStyle(document.querySelector('.oc-it')).willChange === 'auto' && getComputedStyle($('ocC')).willChange === 'auto'"))

    # ---- 3000 rows open ----
    ev(pg, "(() => { for (const n of oc.all) if (n.dir) oc.open.add(n.path); ocSeek(oc.by.get('big/d10/f050.ts')); ocShow(); })()"); m = ev(pg, "document.querySelectorAll('.oc-it').length"); rest(pg)
    check('3000 rows open: names only for what is seen', ev(pg, 'OC_ROOT.rows.length') > 3000 and m <= 80 and ev(pg, "document.querySelectorAll('.oc-it').length") <= 50, [m, ev(pg, "document.querySelectorAll('.oc-it').length")])
    ev(pg, """(() => { window.R0 = OC_ROOT.rows; window.wr = 0; new MutationObserver(l => { for (const m of l) if (m.attributeName === 'class' && m.target.classList.contains('oc-it')) wr++; }).observe($('ocLabs'), { subtree: true, attributes: true, attributeFilter: ['class'] }); })()""")
    s = shows(pg); key(pg, 'ArrowDown', .1); rest(pg); check('an arrow: one show, the list is not built again, two names get another class', shows(pg) == s + 1 and ev(pg, 'OC_ROOT.rows === R0') and ev(pg, 'wr') == 2, [shows(pg) - s, ev(pg, 'wr')])
    s = shows(pg); pg.keyboard.type('f'); check('a letter: one show', shows(pg) == s + 1, shows(pg) - s); key(pg, 'Escape'); rest(pg)
    r = ev(pg, "(async () => { const s = oc.shows, y = oc.scr; for (let i = 0; i < 20; i++) $('oc').dispatchEvent(new WheelEvent('wheel', { deltaY: 10, bubbles: true })); const a = oc.shows - s; for (let i = 0; i < 3; i++) await new Promise(requestAnimationFrame); return [a, oc.shows - s, oc.scr - y]; })()")
    check('20 turns of the wheel in one frame: one show, all of the way', r == [0, 1, 200], r)
    ms = ev(pg, "(() => { const t = []; for (let i = 0; i < 40; i++) { const a = performance.now(); ocPaint(a); t.push(performance.now() - a); } return t.sort((a, b) => a - b)[20]; })()"); print(f'  a picture of the root with 3000 rows open: {ms:.2f} ms (the median)')
    ms = ev(pg, "(() => { const t = []; for (let i = 0; i < 20; i++) { oc.list = []; const a = performance.now(); ocIndex(); t.push(performance.now() - a); } return t.sort((a, b) => a - b)[10]; })()"); print(f'  the index of 3006 files: {ms:.2f} ms (the median)')

    # ---- «листы»: the paper is drawn once ----
    ev(pg, "(() => { window.DRAWN = 0; const f = ocSheet; ocSheet = (...a) => { DRAWN++; return f(...a); }; ocPick('sheets'); ocSeek(oc.by.get('src/app/a.ts')); ocShow(); })()"); rest(pg); time.sleep(.6); n = ev(pg, 'DRAWN')
    key(pg, 'ArrowDown', .1); key(pg, 'Backspace', .1); rest(pg); n = ev(pg, 'DRAWN'); s = shows(pg)
    for k in ('ArrowRight', 'ArrowDown', 'ArrowUp', 'ArrowLeft'): key(pg, k, .05)
    rest(pg); check('«листы»: an arrow is one show and draws no paper', shows(pg) == s + 4 and ev(pg, 'DRAWN') == n, [shows(pg) - s, ev(pg, 'DRAWN') - n])
    ev(pg, "(ocSeek(oc.by.get('src/app')), ocShow())"); rest(pg); n = ev(pg, 'DRAWN'); key(pg, 'Enter', .1); rest(pg); check('«листы»: going in draws one sheet', ev(pg, 'DRAWN') == n + 1, ev(pg, 'DRAWN') - n)
    ev(pg, '__fr = {}'); dr = ev(pg, 'oc.draws'); time.sleep(2); check('«листы» at rest, 2 s: no frame, no picture', not ev(pg, '__fr').get('ocFrame') and ev(pg, 'oc.draws') == dr, ev(pg, '__fr'))
    check('«листы»: no filter, no mask, no layer kept', ev(pg, "[...document.querySelectorAll('.oc-plate, #ocPl')].every(e => { const s = getComputedStyle(e); return s.filter === 'none' && s.maskImage === 'none' && s.willChange === 'auto'; })"))
    print('  the paper of', ev(pg, 'OC_SHEETS.pl.size'), 'sheets,', ev(pg, "([...$('ocPl').children].reduce((a, c) => a + c.width * c.height * 4, 0) / 1048576).toFixed(1)"), 'MB')
    ev(pg, "window.KEPT = [...$('ocPl').children, ocCv]; ocClose(true)"); check('«листы» closed: every canvas is 0×0', ev(pg, "KEPT.length > 2 && KEPT.every(c => !c.width && !c.height) && !$('ocPl').childNodes.length && !OC_SHEETS.pl.size"))
    ev(pg, "(ocOpen(), 0)"); rest(pg); ev(pg, "ocPick('root')"); rest(pg)

    # ---- a new list under the open tree; the letters typed before the answer ----
    ev(pg, 'ocClose(true)'); ev(pg, "(() => { const f = window.call; window.gate = null; window.call = function (op, ...a) { const r = f.call(this, op, ...a); return op === 'tree' ? new Promise(ok => window.gate = ok).then(() => r) : r; }; })()"); GATE = "(() => { const g = window.gate; window.gate = null; if (g) g(); })()"
    os.rename(os.path.join(d, 'lib/z.ts'), os.path.join(d, 'lib/qqw.ts')); ev(pg, 'ocOpen()'); pg.keyboard.type('qqw'); b0 = ev(pg, "$('ocQ').textContent")
    ev(pg, GATE); waits(pg, "fileList.includes('lib/qqw.ts')", 'the new list'); time.sleep(.2)
    check('letters typed before the answer: the new file is found when the list comes', 'ничего не найдено' in b0 and ev(pg, 'oc.sel.path') == 'lib/qqw.ts' and not ev(pg, 'oc.miss'), [b0, ev(pg, 'oc.sel.path')])
    s = ev(pg, "(ocLetters(''), oc.sel.path)"); ev(pg, "setFiles(fileList.filter(p => p !== 'lib/qqw.ts' && p !== 'lib/z.ts')); ocRenew()"); rest(pg)
    check('the chosen file and its folder are gone: the nearest one above is chosen, no name is left', s == 'lib/qqw.ts' and ev(pg, 'oc.sel.path') == '' and not ev(pg, "[...document.querySelectorAll('.oc-it')].some(e => /lib|qqw/i.test(e.textContent))"), ev(pg, 'oc.sel.path'))

    # ---- closed ----
    ev(pg, 'ocClose(true)'); ev(pg, '__fr = {}'); dr = ev(pg, 'oc.draws'); time.sleep(1.5)
    check('closed: no names, the canvas 0×0, no frame, no picture', ev(pg, "!$('ocLabs').childNodes.length && $('ocC').width === 0 && $('ocC').height === 0 && !oc.raf && oc.pos.size === 0") and not ev(pg, '__fr').get('ocFrame') and ev(pg, 'oc.draws') == dr, ev(pg, '__fr'))
    check('no page errors', not pg.errs, pg.errs); pg.context.close(); stop(srv)
done('octo_cost')
