# The fonts of «камин» (PAIRS, KFONTS, fontPut in js/scene/looks.js): the section «шрифт» has the pairs of the mock-up and the fonts of before; a pair changes the headings and the code, a font of before the
# code alone; the choice has a key of its own, the themes of before keep theirs; the step of a line, the width of a letter and the scale agree with the code; only the files of the chosen pair are asked for.
#   python3 .claude/tests/kamin_font.py
import json
from beacon_test import *
L, D = 'светлая камин', 'тёмная камин'
ON = lambda n: f"setTheme(THEMES.findIndex(t => t[0] === '{n}'))"
COUNT = "window.__raf = 0; { const f = window.requestAnimationFrame; window.requestAnimationFrame = c => { __raf++; return f.call(window, c); }; } localStorage.setItem('beacon-sidepin', '0'); localStorage.setItem('beacon-sideseen', '1'); if (localStorage.getItem('beacon-font') === null) localStorage.setItem('beacon-font', '2');"
# name: the family of the headings, their weight, their spacing at 21 px, the family of the code, its size at the small step, its files
PAIRS = {'Avenir': ('Avenir Next', '300', '-0.21px', 'Kamin JetBrains', 9, 'kamin-jetbrains-mono'), 'Geist': ('Geist', '200', '-0.63px', 'Geist Mono', 9, 'geist'), 'Raleway': ('Raleway', '200', 'normal', 'Fira Code', 9, 'raleway fira-code'),
         'Cormorant': ('Cormorant', '300', '-0.21px', 'IBM Plex Mono', 9, 'cormorant ibm-plex-mono'), 'Unbounded': ('Unbounded', '200', '-0.63px', 'Kamin Martian', 9.5 / 11 * 9, 'unbounded kamin-martian-mono martian-mono')}
NEW = ('kamin-', 'geist', 'raleway', 'fira-code', 'cormorant', 'unbounded')
FACE = "s => { const e = document.querySelector(s); if (!e) return null; const c = getComputedStyle(e); return [c.fontFamily.split(',')[0].replace(/\"/g, ''), c.fontWeight, c.letterSpacing, c.fontVariantLigatures, parseFloat(c.fontSize)]; }"
LIST = "() => { const s = [...document.querySelectorAll('#kmSet .sec')][1], b = [...s.querySelectorAll('button')]; return { o: b.map(e => e.textContent), y: b.filter(e => e.classList.contains('y')).map(e => e.textContent), br: b.findIndex(e => e.previousElementSibling.tagName === 'BR') }; }"
SETTLED = "async () => { await document.fonts.ready; await new Promise(r => setTimeout(r, 150)); await document.fonts.ready; }"
# where the letter k of the first line is, in the painted code and by the count of the caret; each piece of a colour is rounded up to 1/64 of a pixel by the browser, with any font
AT = "k => { const l = document.querySelector('#hl .l'), w = document.createTreeWalker(l, 4); let n = k, t, m = 1; while ((t = w.nextNode()) && n >= t.length) { n -= t.length; m++; } const r = document.createRange(); r.setStart(t, n); r.setEnd(t, n + 1); return [r.getBoundingClientRect().left - l.getBoundingClientRect().left, k * CHW, m / 64 + .3]; }"
LONG = 'const f = (a) => a !== b && c >= d ? "привет" : fn(x => x <= 1); ' * 4 + '// конец'

with browser() as br:
    srv = start(build(), project({'a.js': LONG + '\n' + ''.join(f'function name{i:03d}(x) {{\n  return x + {i};\n}}\n\n' for i in range(120))}), home=tempfile.mkdtemp(prefix='home-', dir=TMP)); pg = page(br, srv.url, COUNT); asked = []
    pg.on('request', lambda r: '/fonts/' in r.url and asked.append(r.url.split('/')[-1])); pg.reload(); ready(pg)
    def calm(): key(pg, 'Escape') if not ev(pg, "$('pal').hidden") else None; ev(pg, 'tm.on && termToggle(false)'); open_file(pg, 'a.js'); pg.mouse.move(1000, 700)
    calm(); stored = lambda k: ev(pg, f"localStorage.getItem('beacon-{k}')"); face = lambda s: pg.evaluate(FACE, s); news = lambda: sorted({a for a in asked if a.startswith(NEW)})
    opened = lambda: (ev(pg, "kmSt.on || kmGo('set')"), waits(pg, "getComputedStyle($('kmSet')).opacity === '1'", 'the list'))
    def press(n): b = pg.locator('#kmSet .sec').nth(1).get_by_text(n, exact=True); b.scroll_into_view_if_needed(); b.click(); pg.evaluate(SETTLED)
    OLD = "[...['--cf', '--cw', '--cs', '--cl', '--ct', '--lh'].map(p => $('ed').style.getPropertyValue(p)), ...['--cf', '--cs', '--cl'].map(p => $('term').style.getPropertyValue(p)), $('fontBtn').textContent, localStorage.getItem('beacon-font'), document.documentElement.style.getPropertyValue('--kmhf')]"
    ev(pg, 'setTheme(0)'); pg.evaluate(SETTLED); was = ev(pg, OLD); check('a theme of before: its font, no file of the pairs is asked for', was[0].startswith('"Share Tech Mono"') and 'шрифт 3/10' in was[9] and was[10] == '2' and not was[11] and not news(), [was, news()])
    ev(pg, ON(L)); pg.evaluate(SETTLED); f = face('#hl'); check('the first time in «камин»: the pair of the mock-up, JetBrains 300 at 9 px, a line of 17', f == ['Kamin JetBrains', '300', f[2], 'none', 9] and ev(pg, 'LH') == 17, f)
    check('  nothing is written by that', stored('kfont') is None and stored('font') == '2'); check('  only its files are asked for', news() and all(a.startswith('kamin-jetbrains') for a in news()), news())

    for n in (L, D):
        ev(pg, ON(n)); opened(); r = pg.evaluate(LIST); check(f'«{n}»: the pairs, then from a new line the ten of before', r['o'] == list(PAIRS) + ev(pg, 'FONTS.map(f => f[0])') and r['br'] == 5 and r['y'] == ['Avenir'], r)
        ui = [face(s) for s in ('#kmSet .ck', '#kmSet .grp', '#kmHead span', '#kmGa .sm')]
        for name in ['Geist', 'Raleway', 'Cormorant', 'Unbounded', 'Avenir']:
            hf, hw, hl, cf, size, files = PAIRS[name]; asked.clear(); press(name); r = pg.evaluate(LIST); check(f'«{name}»: the mark, the key', r['y'] == [name] and json.loads(stored('kfont')) == name and stored('font') == '2', [r['y'], stored('kfont'), stored('font')])
            check('  the headings: the family, the weight, the spacing', face('#kmSet h1')[:3] == [hf, hw, hl] and face('#kmHead b')[:2] == [hf, hw] and [face(s)[:2] for s in ('#kmGa .big', '#kmMap b')] == [[hf, '300']] * 2, [face(s) for s in ('#kmSet h1', '#kmHead b', '#kmGa .big', '#kmMap b')])
            check('  the captions are as they were', [face(s) for s in ('#kmSet .ck', '#kmSet .grp', '#kmHead span', '#kmGa .sm')] == ui); c = face('#hl')
            check('  the code and its field: the family, 300, no joined signs', c[:2] == [cf, '300'] and c[3] == 'none' and abs(c[4] - size) < .01 and face('#ta') == c and face('#term')[0] == cf and ev(pg, "$('term').style.getPropertyValue('--cl')") == '0px' and face('#term')[3] == 'none', [c, face('#ta'), face('#term')])
            check('  the scale: in the font of the code, by its lines', ev(pg, f"ru.face.startsWith('\"{cf}\"') && ru.seen[3] === LH && kmRuG.font.includes('{cf}')"), ev(pg, '[ru.face, ru.seen[3], LH, kmRuG.font]'))
            check('  of the new files only those of the pair are asked for', all(a.startswith(tuple(files.split())) for a in news()), news()); bad = []
            for z, lh in ((0, 17), (1, 20), (2, 24)):
                ev(pg, f'(setSize({z}), edBody.scrollTop = 0, draw(), 1)'); pg.evaluate(SETTLED); st = ev(pg, "[LH, parseFloat(getComputedStyle(ta).lineHeight), (a => a[3].getBoundingClientRect().top - a[2].getBoundingClientRect().top)([...document.querySelectorAll('#hl .l')])]"); xs = [pg.evaluate(AT, k) for k in (40, 120, 200)]
                if st != [lh] * 3 or any(abs(a - b) > c for a, b, c in xs): bad.append((z, st, xs))
            check('  the lines of 17, 20, 24; the letter 200 stands where the caret is counted', not bad, bad); ev(pg, 'setSize(0)')
        press('Martian Mono'); check('a font of before: the code alone, the headings are Avenir', face('#hl')[0] == 'Martian Code' and ev(pg, "$('ed').style.getPropertyValue('--cl')") == '.06em' and face('#kmSet h1')[:2] == ['Avenir Next', '300'] and stored('font') == '2', [face('#hl'), face('#kmSet h1')])
        ev(pg, '(edBody.scrollTop = codeTo(100 * LH), draw())'); press('Geist'); check('the code stands at its line', abs(ev(pg, 'codeTop() / LH') - 100) < 1, ev(pg, 'codeTop() / LH'))

        ev(pg, 'setTheme(0)'); pg.evaluate(SETTLED); check('a theme of before: all its own again, its key as it was', ev(pg, OLD) == was, ev(pg, OLD))
        ev(pg, ON(n)); pg.evaluate(SETTLED); check('back: the pair', face('#hl')[0] == 'Geist Mono' and face('#kmHead b')[0] == 'Geist')
        pg.reload(); ready(pg); calm(); pg.evaluate(SETTLED); check('after a reload: the pair', face('#hl')[0] == 'Geist Mono' and face('#kmHead b')[:2] == ['Geist', '200'] and ev(pg, 'ru.face').startswith('"Geist Mono"') and stored('font') == '2')
        opened(); check('  and its mark', pg.evaluate(LIST)['y'] == ['Geist']); pg.mouse.move(1000, 700); ev(pg, 'document.activeElement.blur()')
        for _ in range(2):
            time.sleep(1.5); a = ev(pg, '__raf'); time.sleep(2.5); b = ev(pg, '__raf')
            if a == b: break
        check('at rest: no frame', a == b, [a, b]); press('Avenir')
    ev(pg, 'setTheme(0)'); ev(pg, 'setFont(4)'); check('the choice of a theme of before: its own key', stored('font') == '4' and json.loads(stored('kfont')) == 'Avenir'); ev(pg, ON(L)); check('  «камин» does not see it', face('#hl')[0] == 'Kamin JetBrains')
    check('the choice is one for the machine', ev(pg, "PREFS.includes('beacon-kfont')")); check('no errors on the page', not pg.errs, pg.errs); stop(srv)
done('kamin_font')
