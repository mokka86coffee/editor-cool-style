# The changed files of «камин» as a fan (js/kamin/fan.js, css/kamin/fan.css): places and sizes of the mock-up, nine nodes for any number of files, the wheel round without an end, names that never lie on each other,
# the deleted and the new one, the click, the same event as the column of the other themes, what it gives way to, nothing at rest; an old theme keeps its column.
#   python3 .claude/tests/kamin_fan.py
from beacon_test import *
import math
L, D = 'светлая камин', 'тёмная камин'
ON = lambda n: f"setTheme(THEMES.findIndex(t => t[0] === '{n}'))"
COUNT = "window.__raf = 0; { const f = window.requestAnimationFrame; window.requestAnimationFrame = c => { __raf++; return f.call(window, c); }; } window.__tm = 0; for (const k of ['setTimeout', 'setInterval']) { const f = window[k]; window[k] = (...a) => { if (/fan\\.js/.test(new Error().stack)) __tm++; return f.apply(window, a); }; } localStorage.setItem('beacon-sidepin', '0');"
def repo(n):
    """n changed files: f00 … modified by more and more lines, one deleted, one new, one with a long name from 9 on."""
    names = [f'src/f{i:02}.ts' for i in range(n - 1)]
    if n > 8: names[4] = 'src/f04UserProfileSettingsPanelContainer.test.tsx'
    d = project({**{f: 'a\n' * 30 for f in names}, 'note.ts': 'function one(a) {\n  return a;\n}\n' * 30, 'zz.ts': 'z\n'}, git=True)
    for i, f in enumerate(names):
        if i == 1: os.remove(os.path.join(d, f))
        else: open(os.path.join(d, f), 'a').write('b\n' * (1 + i))
    open(os.path.join(d, 'src/f02new.ts'), 'w').write('n\n' * 3); return d
# each node seen: its file, the place of its name's middle left, the length of the petal, the turn of the name, the opacity, the corners of the letters
SEEN = """(() => KN.nodes.map((o, i) => { if (getComputedStyle(o.el).visibility === 'hidden') return null; const m = new DOMMatrix(getComputedStyle(o.el).transform), t = new DOMMatrix(getComputedStyle(o.fv).transform), s = new DOMMatrix(getComputedStyle(o.svg).transform), w = o.fv.offsetWidth, a = m.multiply(t);
  const c = o.el.getBoundingClientRect(), box = [[0, -7], [w, -7], [w, 7], [0, 7]].map(([x, y]) => { const q = a.transformPoint(new DOMPoint(x, y)); return [q.x - 5, q.y + KN.y]; });
  return { i, f: o.f.name, st: o.f.st, a: Math.atan2(m.b, m.a) * 180 / Math.PI, na: Math.atan2(a.b, a.a) * 180 / Math.PI, x0: s.e, L: o.out[0].getBBox().width * s.a, x: t.e, op: +getComputedStyle(o.el).opacity, q: +getComputedStyle(o.el).getPropertyValue('--q'), w, box, cur: o.el.classList.contains('cur') }; }).filter(Boolean).sort((p, q) => p.a - q.a))()"""
def cross(a, b):
    """Two turned boxes lie on each other: no line along a side of either parts them."""
    for P in (a, b):
        for k in range(2):
            n = (P[k + 1][1] - P[k][1], P[k][0] - P[k + 1][0]); u = [p[0] * n[0] + p[1] * n[1] for p in a]; v = [p[0] * n[0] + p[1] * n[1] for p in b]
            if max(u) <= min(v) + 1e-6 or max(v) <= min(u) + 1e-6: return False
    return True
over = lambda R: [(R[i]['f'], R[j]['f']) for i in range(len(R)) for j in range(i) if cross(R[i]['box'], R[j]['box'])]
BIN = build()
with browser() as br:
    def fresh(n):
        d = repo(n); srv = start(BIN, d, home=tempfile.mkdtemp(prefix='home-', dir=TMP)); pg = page(br, srv.url, COUNT); ready(pg)
        if not ev(pg, "$('pal').hidden"): key(pg, 'Escape')
        ev(pg, 'tm.on && termToggle(false)'); ev(pg, 'sideShut()'); open_file(pg, 'note.ts'); waits(pg, f'rd.chg.length === {n}', f'{n} files'); pg.mouse.move(900, 500); return d, srv, pg
    still = lambda pg: (waits(pg, '!KN.raf && !drawQ', 'it stands'), pg.wait_for_timeout(450))
    def wheel1(pg, d=40):                                                     # one by one: a busy machine joins two turns of the wheel into one event, and that is one step
        t = ev(pg, 'KN.to'); pg.mouse.wheel(0, d); waits(pg, f'KN.to !== {t}', 'a step')
    def wheel(pg, k, d=40):
        pg.mouse.move(250, 330)
        for _ in range(k): wheel1(pg, d)
        still(pg)
    # ---- three files: an old theme as it was, then the numbers ----
    d, srv, pg = fresh(3); COL = "[$('rdRows').outerHTML, $('rdList').style.cssText, $('rdList').hidden, getComputedStyle(document.querySelector('.nav')).visibility]"
    was = ev(pg, COL); check('an old theme: the column, no fan', ev(pg, "getComputedStyle($('kmFan')).display === 'none' && !rdList.hidden && rdRows.children.length === 3") and was[3] == 'visible')
    for n in (L, D):
        ev(pg, ON(n)); still(pg); R = ev(pg, SEEN); big = 3
        check(f'«{n}»: three petals about the middle, 20.5° apart, names turned by .6', [round(r['a'], 1) for r in R] == [-20.5, 0, 20.5] and all(abs(r['na'] - .6 * r['a']) < .05 for r in R), R)
        nums = ev(pg, "rd.chg.slice().sort((p, q) => p.path < q.path ? -1 : 1).map(f => Math.max(0, f.add) + Math.max(0, f.del))"); want = [22 + 34 * math.sqrt(v / max(nums)) for v in nums]
        check('  the length by the change, 8 px off the disc, the name 10 px past it', all(abs(r['L'] - w) < .1 and abs(r['x0'] - 58) < .1 and abs(r['x'] - 68 - w) < .1 for r, w in zip(R, want)), [R, want])
        b = ev(pg, "['kmFnD', 'kmFnI'].map(i => (r => [r.x + r.width / 2, r.y + r.height / 2, r.width])($(i).getBoundingClientRect()))"); check('  the disc at (−5, 186), 50 and 30', all(abs(p - q) < .1 for x, y in zip(b, ([-5, 186, 101], [-5, 186, 61])) for p, q in zip(x, y)), b)
        t = ev(pg, "(s => [$('kmFnN').textContent, s.fontSize, s.fontWeight, s.color, getComputedStyle(KN.nodes[0].fv).fontSize, getComputedStyle(KN.nodes[0].fv).color, getComputedStyle($('kmFan')).filter, getComputedStyle($('kmFan')).opacity])(getComputedStyle($('kmFnN')))")
        check('  the number, the letters, the colours', t == (['3', '17px', '300', 'rgb(29, 32, 34)', '13.5px', 'rgb(116, 121, 125)', 'none', '1'] if n == L else ['3', '17px', '300', 'rgb(228, 230, 232)', '13.5px', 'rgb(141, 146, 151)', 'none', '1']), t)
        v = ev(pg, "KN.nodes.filter(o => o.f).map(o => [o.f.st, getComputedStyle(o.head).textDecorationLine, getComputedStyle(o.fv.querySelector('u')).display !== 'none', o.num.textContent, getComputedStyle(o.num).opacity])"); v = {x[0]: x[1:] for x in v}
        check('  the deleted one is struck out, «новый» at the new one, the numbers hidden', v['D'][:2] == ['line-through', False] and v['A'][:3] == ['none', True, '+3'] and v['M'][:3] == ['none', False, '+1'] and all(x[3] == '0' for x in v.values()), v)
        top = ev(pg, 'edBody.scrollTop'); pg.mouse.move(250, 330); pg.mouse.wheel(0, 80); still(pg); check('  three files: no turn, the wheel is the code’s', ev(pg, 'KN.to === 0 && KN.pos === 0') and ev(pg, 'edBody.scrollTop') > top); ev(pg, 'edBody.scrollTop = 0')
    ev(pg, 'setTheme(0)'); pg.wait_for_timeout(300); check('back in the old theme: the same column to a sign', ev(pg, COL) == was); check('no errors', not pg.errs, pg.errs[:3]); pg.context.close(); stop(srv)

    # ---- nine: both ends pale, the long name, the click, the hover, the event, what hides it ----
    d, srv, pg = fresh(9); ev(pg, ON(L)); still(pg); ALL = ev(pg, "KN.list.map(f => f.name)"); R = ev(pg, SEEN)
    check('nine files by the path: six whole, a pale one at each end', [r['f'] for r in R] == [ALL[-1]] + ALL[:7] and [round(r['op'], 2) for r in R] == [.16] + [1] * 6 + [.16] and [round(r['a'], 2) for r in R][1:7] == [-51.25, -30.75, -10.25, 10.25, 30.75, 51.25], R)
    check('  the names do not lie on each other, nor on the rim', not over(R) and all(math.hypot(x - 1440 * 1.114, y - 450) > 1440 * .86 + 12 for r in R for x, y in r['box']), over(R))
    check('  the top is free for them', ev(pg, "getComputedStyle(document.querySelector('.nav')).visibility") == 'hidden')
    mid = lambda f, s='fv': ev(pg, f"(r => [r.x + r.width / 2, r.y + r.height / 2])(KN.nodes.find(o => o.f.name === '{f}' && o.op === 1).{s}.getBoundingClientRect())")
    pg.mouse.move(*mid(ALL[0])); pg.wait_for_timeout(900); v = ev(pg, "(o => [o.el.matches(':hover'), getComputedStyle(o.fv).color, getComputedStyle(o.num).opacity, +getComputedStyle(o.el).getPropertyValue('--q'), rd.hov === o.f, new DOMMatrix(getComputedStyle(o.fl[0]).transform).d])(KN.nodes[0])"); check('the mouse on a name: dark, its numbers, the petal at .36, the caption', v[:5] == [True, 'rgb(29, 32, 34)', '1', .36, True] and abs(v[5] - .64) < .003, v)
    x, y = ev(pg, "(a => [-5 + Math.cos(a) * 72, KN.y + Math.sin(a) * 72])(-10.25 * Math.PI / 180)"); pg.mouse.move(x, y); pg.wait_for_timeout(900); v = ev(pg, "(o => [o.el.matches(':hover'), getComputedStyle(o.fv).color, +getComputedStyle(o.el).getPropertyValue('--q')])(KN.nodes[2])"); check('on a petal: it opens, the name stays grey', v == [True, 'rgb(116, 121, 125)', .36], v)
    ev(pg, "window.__n = [...document.querySelectorAll('#kmFan *')]"); pg.mouse.click(*mid(ALL[3])); pg.mouse.move(900, 500); check('a click opens the file, the fan stands', waits(pg, f"cur.path === 'src/{ALL[3]}'", 'the file') and ev(pg, 'KN.to === 0 && !KN.raf')); still(pg)
    v = ev(pg, "(o => [o.f.name, +getComputedStyle(o.el).getPropertyValue('--q'), getComputedStyle(o.head).fontWeight, getComputedStyle(o.num).opacity])(KN.nodes.find(o => o.el.classList.contains('cur')))"); check('  it is bold, its petal .34, its numbers seen', v == [ALL[3], .34, '600', '1'], v)
    pg.mouse.click(*mid(ALL[1])); pg.mouse.move(900, 500); pg.wait_for_timeout(200); check('a deleted one: the words of the column, no file', ev(pg, f"cur.path === 'src/{ALL[3]}'") and 'удалён' in ev(pg, "$('tagS').textContent"))
    open_file(pg, ALL[7]); still(pg); check('a file past the six: turned to it, no further', ev(pg, 'KN.to') == 2 and [r for r in ev(pg, SEEN) if r['cur'] and r['op'] == 1][0]['f'] == ALL[7]); open_file(pg, ALL[0]); still(pg); check('  and back by the shorter way', ev(pg, 'KN.to') == 0, ev(pg, 'KN.to'))
    pg.keyboard.press('End'); pg.keyboard.type('xy'); wheel(pg, 1); pg.keyboard.type('z'); still(pg); check('turned away by the wheel it stays while one types', ev(pg, 'KN.to') == 1)
    pg.keyboard.press('Meta+s'); waits(pg, f"rd.chg.find(f => f.name === '{ALL[0]}').del === 1", 'the numbers'); still(pg); v = ev(pg, f"KN.nodes.find(o => o.f.name === '{ALL[0]}').num.textContent"); check('a save: the numbers are new, the nodes and the turn the same', '−1' in v and ev(pg, "KN.to === 1 && [...document.querySelectorAll('#kmFan *')].filter(e => !e.closest('.df')).every(e => __n.includes(e))"), v)
    ev(pg, "(window.__got = 0, on('repo:files', () => __got++), 0)"); open(os.path.join(d, 'zz.ts'), 'a').write('zz\n'); ev(pg, "window.dispatchEvent(new Event('focus'))"); check('a change on the disk: the fan by the event of the column', waits(pg, "KN.list.length === 10 && $('kmFnN').textContent === '10'", 'the tenth', 12) and ev(pg, '__got') >= 1); still(pg); check('  the file at the upper end stays', [r for r in ev(pg, SEEN) if r['op'] == 1][0]['f'] == ALL[1])
    for k, is_ in (('files', 'oc.on'), ('set', 'kmSt.on'), ('commit', "!$('cm').hidden"), ('fun', 'RP.shown')):
        k == 'fun' and open_file(pg, 'note.ts'); ev(pg, f"kmGo('{k}')"); waits(pg, is_, k); pg.wait_for_timeout(60); a = ev(pg, "getComputedStyle(KN.nodes[1].fv).opacity"); b = waits(pg, "getComputedStyle($('kmFan')).visibility === 'hidden'", 'away'); ev(pg, f"KMF['{k}'][0]() && kmGo('{k}')"); check(f'«{k}» open: the names go at once, then the fan; shut, it is back', a == '0' and b and waits(pg, "getComputedStyle($('kmFan')).opacity === '1' && getComputedStyle(KN.nodes[1].fv).opacity === '1'", 'back'))
    pg.mouse.move(900, 500); pg.keyboard.press('Meta+f'); waits(pg, "pk.view === 'km'", 'the search'); still(pg); R = ev(pg, SEEN); w = ev(pg, "[...document.querySelectorAll('#pkHow button, #pkIn')].map(e => e.getBoundingClientRect()).map(r => [[r.x, r.y], [r.right, r.y], [r.right, r.bottom], [r.x, r.bottom]])")
    check('the search in the file: the fan stays and keeps off the switches', ev(pg, "getComputedStyle($('kmFan')).visibility") == 'visible' and not [1 for r in R for b in w[1:] if cross(r['box'], b)], R); key(pg, 'Escape')
    ev(pg, "(window.__p = [window.__raf, 0], window.__k = KN.nodes.map(o => o.el.outerHTML).join(''), edBody.scrollTop = 200, draw())"); ev(pg, 'ta.focus()'); pg.keyboard.type('q'); still(pg); check('a scroll and a letter do not touch it', ev(pg, "__k === KN.nodes.map(o => o.el.outerHTML).join('')"))
    for W_, H_ in ((1100, 700), (1920, 1080), (880, 620)):
        pg.set_viewport_size({'width': W_, 'height': H_}); waits(pg, f'W === {W_} && H === {H_}', 'the size'); still(pg); R = ev(pg, SEEN); check(f'{W_}×{H_}: eight names apart', len(R) == 8 and not over(R) and all(math.hypot(x - W_ * 1.114, y - H_ / 2) > W_ * .86 + 8 for r in R for x, y in r['box']), [over(R), [(r['f'], r['box']) for r in R]])
    check('no errors', not pg.errs, pg.errs[:3]); pg.context.close(); stop(srv)

    # ---- twenty-five: nine nodes, round without an end ----
    d, srv, pg = fresh(25); ev(pg, ON(D)); still(pg); ALL = ev(pg, "KN.list.map(f => f.name)"); ev(pg, "window.__n = [...document.querySelectorAll('#kmFan .kf')]"); same = "document.querySelectorAll('#kmFan .kf').length === 9 && __n.every((e, i) => e === document.querySelectorAll('#kmFan .kf')[i])"
    first = lambda: [r['f'] for r in ev(pg, SEEN) if r['op'] == 1]
    check('25 files: the full number, eight seen of nine nodes', ev(pg, "$('kmFnN').textContent") == '25' and len(ev(pg, SEEN)) == 8 and ev(pg, same))
    wheel(pg, 3); check('three steps of the wheel: the names moved by three, the nodes the same', first() == ALL[3:9] and ev(pg, same), first())
    bad = []
    ev(pg, 'KN.acc = 0'); pg.mouse.move(250, 330); pg.mouse.wheel(0, 20); pg.mouse.wheel(0, -30); still(pg); check('20 down and 30 up: no step', ev(pg, 'KN.to') == 3); ev(pg, 'KN.acc = 0')
    for k in range(4):
        for _ in range(7): wheel1(pg)
        for _ in range(3): pg.wait_for_timeout(40); R = ev(pg, SEEN); bad += over(R); len(R) > 9 and bad.append(len(R))
    still(pg); R = ev(pg, SEEN); check('28 more: round past the last one', ev(pg, 'KN.to') == 31 and first() == [ALL[(31 + i) % 25] for i in range(6)], [ev(pg, 'KN.to'), first()]); check('  on the way no name lies on another', not bad, bad[:3])
    wheel(pg, 40, -40); check('back past the first one', ev(pg, 'KN.to') == -9 and first() == [ALL[(-9 + i) % 25] for i in range(6)] and not over(ev(pg, SEEN)), first())
    pg.mouse.move(900, 500); pg.wait_for_timeout(900); a = None
    for _ in range(3):
        a = ev(pg, '[__raf, __tm]'); pg.wait_for_timeout(2000); b = ev(pg, '[__raf, __tm]')
        if a == b: break
    check('at rest: no frame, no timer, no layer kept', a == b and b[1] == 0 and ev(pg, "!$('kmFan').classList.contains('go')"), [a, b])
    check('no errors', not pg.errs, pg.errs[:3]); stop(srv)
done('kamin_fan')
