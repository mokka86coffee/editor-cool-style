# The palettes of «камин» (KSYN, setSyn, synPut in js/scene/looks.js; synMark in js/editor/languages.js; css/kamin/syntax.css): the section «синтаксис» has the nine of the mock-up and the nine of before, each with
# its three leaves; a click colours every word to the letter as the mock-up does, in the editor and in the windows with code; the choice has a key of its own; the themes of before keep their palette and their HTML.
#   python3 .claude/tests/kamin_syn.py
import json
from beacon_test import *
L, D = 'светлая камин', 'тёмная камин'
ON = lambda n: f"setTheme(THEMES.findIndex(t => t[0] === '{n}'))"
COUNT = "window.__raf = 0; { const f = window.requestAnimationFrame; window.requestAnimationFrame = c => { __raf++; return f.call(window, c); }; } localStorage.setItem('beacon-sidepin', '0'); localStorage.setItem('beacon-sideseen', '1'); if (localStorage.getItem('beacon-syn') === null) localStorage.setItem('beacon-syn', '3');"
# the table of the mock-up, light and dark: keyword, declared name, call, type, property, string, number, comment, signs, plain text
T = {'огонь': ('b84400 1d2022 1d2022 1d2022 1d2022 73797e 73797e 888d91 1d2022 1d2022', 'ff9147 e4e6e8 e4e6e8 e4e6e8 e4e6e8 969ca1 969ca1 7b8186 e4e6e8 e4e6e8'),
     'тушь': ('676c72 0f1113 25292c 3a3f44 4a5056 686c72 25292c 6c7277 6e7479 3a3f44', '8f969c ffffff dfe3e6 c3c8cc b2b8bd 8b9298 dfe3e6 828990 858b92 c3c8cc'),
     'угли': ('b84100 2b1a10 7c3a12 934a14 5d4638 8a5a34 b14b00 7b6f67 7d6f66 3b2d25', 'ff8a3a fff1e4 f2b27c e39a5c d3bcab c99a70 ffa95e 938980 92867c e5d8ce'),
     'огонь и дым': ('b84400 16222c 2f5874 46627a 3f4d59 566f7b a04a10 687179 69727a 26313a', 'ff9147 f2f6f9 8fb9d6 a3bccf b4c0ca 8ea9b5 f0a46c 808b94 808a93 d3dbe1'),
     'имена': ('64696e b84400 b84400 4b5157 5d6369 666b6f 5d6369 6a7075 6a7075 33383c', '868d93 ff9147 ff9147 c0c6ca a7adb2 8d9499 a7adb2 81888f 848a91 d5d9dc'),
     'акварель': ('a94a1e 1f2326 76456c 5d6628 45525e 2f6c68 95600a 6a7176 6c7277 2b3034', 'f0955f f4f6f7 d3a3c9 b9c17c b3bfc9 84c0b9 e6b55c 828b92 818990 d6dbde'),
     'лёд': ('1d5f9e 0f1c28 0d6c80 4a4f9a 44586a 4c6c84 3a6ba9 68717a 69737c 22303c', '78b4ef f1f7fc 6fd0dc a9aef0 b3c3d1 9cc0d8 8fb8f0 7f8a94 7f8a93 d2dde6'),
     'лес': ('2c6e40 14201a 5f6a1a 17695f 4a5a50 7c6420 3c752e 6b766e 69736c 26332b', '7cc98f f2f8f4 c3cf72 74cfbf b5c5bb d8c07a a2d685 808c83 7f8a84 d4dfd8'),
     'ягоды': ('8e2a62 22141e 5b489c 7c3a86 5a4a56 9a4658 a0356a 776c74 786e76 33262f', 'ee8fc0 fcf3f8 b9a8f2 dca0e6 cbbcc7 f0a3b0 f59ac4 938891 928790 e3d7df')}
OLD = ['гравировка', 'гравировка+', 'янтарь и лёд', 'сирень', 'полярное сияние', 'медь и патина', 'полночь и роза', 'мох', 'раскалённый металл']
S = '''// a note
export const MAX = 3, one: Foo = make("s", other);
type Props = { id: number; kind?: string; Big: X };
function go(a: Props) { return LIMIT > a.size ? go(a) : { key: 'v', type: 1 }; }
const el = <div aria-label="x" className={go(a)} type="button">text</div>;
'''
# [line, word, which of it in the line, the column of the table]; «огонь» has no «type» for a key
WORDS = [(0, '// a note', 0, 7), (1, 'export', 0, 0), (1, 'MAX', 0, 1), (1, '3', 0, 6), (1, 'Foo', 0, 3), (1, 'make', 0, 2), (1, '"s"', 0, 5), (1, 'other', 0, 9), (1, '=', 0, 8), (2, 'Props', 0, 1), (2, 'id', 0, 4), (2, 'kind', 0, 4), (2, 'Big', 0, 3), (2, 'number', 0, 3), (2, '{', 0, 8),
         (3, 'go', 0, 1), (3, 'Props', 0, 3), (3, 'LIMIT', 0, 3), (3, 'size', 0, 4), (3, 'go', 1, 2), (3, 'key', 0, 4), (3, 'type', 0, 4), (4, 'el', 0, 1), (4, 'aria', 0, 4), (4, '-', 0, 4), (4, 'label', 0, 4), (4, 'className', 0, 4), (4, 'type', 0, 4)]
SEEN = """([sel, W]) => { const ls = [...document.querySelectorAll(sel)], hex = c => c.match(/\\d+/g).slice(0, 3).map(x => (+x).toString(16).padStart(2, '0')).join('');
  return W.map(([l, t, n]) => { const e = ls[l] && [...ls[l].querySelectorAll('span')].filter(x => x.textContent === t)[n]; if (!e) return null; const c = getComputedStyle(e); return [hex(c.color), c.fontWeight, c.fontStyle]; }); }"""
LIST = """() => { const hex = c => c.match(/\\d+/g).slice(0, 3).map(x => (+x).toString(16).padStart(2, '0')).join(''), s = [...document.querySelectorAll('#kmSet .sec')][2], b = [...s.querySelectorAll('button')];
  return { o: b.map(e => e.textContent), y: b.filter(e => e.classList.contains('y')).map(e => e.textContent), l: b.map(e => [...e.querySelectorAll('path')].map(p => hex(getComputedStyle(p).fill))) }; }"""
AT = "k => { const l = document.querySelectorAll('#hl .l')[5], w = document.createTreeWalker(l, 4); let n = k, t, m = 1; while ((t = w.nextNode()) && n >= t.length) { n -= t.length; m++; } const r = document.createRange(); r.setStart(t, n); r.setEnd(t, n + 1); return [r.getBoundingClientRect().x - l.getBoundingClientRect().x, k * CHW, m / 64 + .05]; }"
LONG = 'const abc = make(one.two, { key: 3 }); type Foo = Bar; let x = go(a); ' * 4 + '// конец'
def want(n, dark):
    r = T[n][dark].split(); out = []
    for l, w, k, c in WORDS: out.append(r[0] if n == 'огонь' and w == 'type' else r[c])
    return out

with browser() as br:
    srv = start(build(), project({'a.tsx': S + LONG + '\n', 'use.ts': "import { deep } from './deep';\ndeep();\n", 'deep.ts': 'export function deep() {\n  const body = { text: "s" };   // note\n  return body;\n}\n', 'b.css': 'a { color: red; }\n'}), home=tempfile.mkdtemp(prefix='home-', dir=TMP)); pg = page(br, srv.url, COUNT); ready(pg)
    def calm(): key(pg, 'Escape') if not ev(pg, "$('pal').hidden") else None; ev(pg, 'tm.on && termToggle(false)'); open_file(pg, 'a.tsx'); pg.mouse.move(1000, 700)
    calm(); stored = lambda k: ev(pg, f"localStorage.getItem('beacon-{k}')"); seen = lambda sel='#hl .l', W=WORDS: pg.evaluate(SEEN, [sel, [w[:3] for w in W]])
    opened = lambda: (ev(pg, "kmSt.on || kmGo('set')"), waits(pg, "getComputedStyle($('kmSet')).opacity === '1'", 'the list'))
    def press(n): b = pg.locator('#kmSet .sec').nth(2).locator('button').nth((list(T) + OLD).index(n)); b.scroll_into_view_if_needed(); b.click(); time.sleep(.25)
    WAS = "[document.documentElement.dataset.syn, document.documentElement.dataset.ksyn || '', document.documentElement.classList.contains('syn-deep'), $('synBtn').textContent, localStorage.getItem('beacon-syn'), hl.innerHTML, [...hl.querySelectorAll('span')].map(e => getComputedStyle(e).color + getComputedStyle(e).fontWeight + getComputedStyle(e).fontStyle).join()]"
    ev(pg, 'setTheme(0)'); time.sleep(.3); was = ev(pg, WAS); plain = ev(pg, "ta.value.split('\\n').map(l => paint(l, 0, lang))")
    check('a theme of before: its palette, no marks', was[:5] == ['3', '', True, 'синтаксис 4/9 · сирень', '3'] and 'dcl' not in was[5] and 'prp' not in was[5], was[:5])
    ev(pg, ON(L)); time.sleep(.4); check('the first time in «камин»: «огонь», nothing is written', ev(pg, 'document.documentElement.dataset.ksyn') == 'огонь' and stored('ksyn') is None and stored('syn') == '3')
    m = ev(pg, "ta.value.split('\\n').map(l => paint(l, 0, lang))"); check('the marks add a word to the class: no other span, the same text', [re.sub(r' (dcl|prp)(?=")', '', x) for x in m] == plain and m != plain)

    for dark, n in enumerate((L, D)):
        ev(pg, ON(n)); opened(); r = pg.evaluate(LIST); check(f'«{n}»: 18 rows, the nine of the mock-up first', r['o'] == list(T) + OLD and r['y'] == ['огонь'], r)
        check('  the leaves of the mock-up: keyword, call, string', r['l'][:9] == [[t[dark].split()[i] for i in (0, 2, 5)] for t in T.values()], r['l'][:9])
        for name in list(T)[1:] + ['огонь']:
            top = ev(pg, "$('kmSet').scrollTop"); press(name); r = pg.evaluate(LIST); got = seen(); w = want(name, dark); bad = [(a[1], g, b) for a, g, b in zip(WORDS, got, w) if not g or g[0] != b]
            check(f'«{name}»: the mark, the key, every word', r['y'] == [name] and json.loads(stored('ksyn')) == name and stored('syn') == '3' and not bad, [r['y'], stored('ksyn'), bad])
            by = dict(zip([(a[0], a[1], a[2]) for a in WORDS], got)); d = '300' if name == 'огонь' else '600' if name == 'тушь' else '500'; f = '400' if name in ('тушь', 'имена') else '300'; k = 'italic' if name == 'тушь' else 'normal'
            check('  weight and slant', [by[3, 'go', 0][1], by[3, 'go', 1][1], by[1, 'export', 0][1:], by[0, '// a note', 0][2], by[3, 'size', 0][1:]] == [d, f, ['300', k], k, ['300', 'normal']], by)
        press('тушь'); off = []
        for i in range(5):
            ev(pg, f'setFont({i})'); pg.evaluate("async () => { await document.fonts.ready; await new Promise(r => setTimeout(r, 200)); await document.fonts.ready; }"); x = [pg.evaluate(AT, k) for k in (60, 140, 200, 260)]
            if any(abs(a - b) > c for a, b, c in x): off.append((i, x))
        check('  bold and slanted letters stand where the caret is counted, five pairs', not off, off); ev(pg, 'setFont(7)'); time.sleep(.3); check('  a font of before has no such weights: none is asked for', len({g[1] for g in seen()}) == 1, seen()); ev(pg, 'setFont(0)')

        ours = {}
        for i, name in enumerate(OLD):
            press(name); g = seen('#hl .l', [(1, 'export', 0), (1, 'make', 0), (1, '"s"', 0)]); ours[name] = [x[0] for x in g]
            if json.loads(stored('ksyn')) != name or ev(pg, "document.documentElement.dataset.syn || '0'") != str(i) or pg.evaluate(LIST)['y'] != [name]: ours[name] = 'not on'
        r = pg.evaluate(LIST); check('the nine of before: each comes on, its leaves are its words', [ours[n] for n in OLD] == r['l'][9:], [ours, r['l'][9:]])
        if dark:
            press('сирень'); a = ev(pg, "[...hl.querySelectorAll('span')].map(e => getComputedStyle(e).color).join()"); ev(pg, 'setTheme(0)'); time.sleep(.3); b = ev(pg, "[...hl.querySelectorAll('span')].map(e => getComputedStyle(e).color).join()"); check('  the same words are of the same colours as on a dark theme of before', a == b); ev(pg, ON(n)); opened()

        press('акварель'); ev(pg, 'setTheme(0)'); time.sleep(.3); check('a theme of before: its palette, its key, its HTML', ev(pg, WAS) == was, ev(pg, WAS)[:5])
        ev(pg, ON(n)); time.sleep(.3); check('back: the one chosen in «камин»', [g[0] for g in seen()] == want('акварель', dark))
        ev(pg, 'setTheme(0)'); time.sleep(.2); ev(pg, ON(n)); pg.reload(); ready(pg); calm(); check('after a reload: the same', [g[0] for g in seen()] == want('акварель', dark) and stored('syn') == '3'); opened(); check('  and its mark', pg.evaluate(LIST)['y'] == ['акварель'])

        r = T['акварель'][dark].split(); W = [(0, 'function', 0), (0, 'deep', 0), (1, 'body', 0), (1, 'text', 0), (1, '"s"', 0), (1, '// note', 0)]; c = [r[i] for i in (0, 1, 1, 4, 5, 7)]
        ev(pg, "kmSt.on && kmSetShut()"); open_file(pg, 'use.ts'); ev(pg, "(ta.focus(), ta.setSelectionRange(starts[1] + 1, starts[1] + 1))"); key(pg, 'F12'); ok = waits(pg, "document.querySelectorAll('#dfCode .q').length > 3", 'the window'); g = seen('#dfCode .q', W) if ok else []
        check('the window of the declaration', [x and x[0] for x in g] == c and g[1][1] == '500', g); ev(pg, 'dfClose(true)')
        ev(pg, "pocketAdd('export function deep() {\\n  const body = { text: \"s\" };   // note\\n}', 'deep.ts', 1)"); time.sleep(.4)
        q = pg.evaluate("""() => { const p = document.querySelector('#pocket pre'), hex = c => c.match(/\\d+/g).slice(0, 3).map(x => (+x).toString(16).padStart(2, '0')).join(''); return p && ['function', 'deep', 'body', 'text', '"s"', '// note'].map(t => { const e = [...p.querySelectorAll('span')].find(x => x.textContent === t); return e && hex(getComputedStyle(e).color); }); }"""); check('a card of the pocket', q == c, [q, c])
        ev(pg, 'setTheme(0)'); time.sleep(.3); a = ev(pg, "$('pocket').innerHTML"); ev(pg, ON(n)); time.sleep(.3); check('  painted anew with the theme: marks in «камин» alone', ' dcl' not in a and ' dcl' in ev(pg, "$('pocket').innerHTML")); ev(pg, 'pocketSet([])')
        open_file(pg, 'b.css'); check('a sheet of styles: the name before the colon', seen('#hl .l', [(0, 'color', 0)])[0][0] == r[4]); calm()

        opened(); press('лёд'); n0 = ev(pg, "(window.__mu = 0, new MutationObserver(l => __mu += l.length).observe(hl, { childList: true, subtree: true }), 1)"); press('лес'); check('a click is an attribute: no row is made again', ev(pg, '__mu') == 0, ev(pg, '__mu')); press('огонь')
        pg.mouse.move(1000, 700); ev(pg, 'document.activeElement.blur()')
        for _ in range(3):
            time.sleep(1.5); a = ev(pg, '__raf'); time.sleep(2.5); b = ev(pg, '__raf')
            if a == b: break
        check('at rest: no frame', a == b, [a, b])
    check('the choice is one for the machine', ev(pg, "PREFS.includes('beacon-ksyn')")); check('no errors on the page', not pg.errs, pg.errs); stop(srv)
done('kamin_syn')
