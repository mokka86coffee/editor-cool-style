# The breathing of a pocket card (css/tools/pocket.css): the number (pk-num) and the two lit corners (pk-gl). Everything that runs without end on a card
# animates nothing but opacity: the number, its glow layer (::before) and the strong glow of the two corners (.pk-gl::before, ::after), all in the card's
# own time (--pk-t, --pk-d; the second corner half a turn off); the corners themselves stand still. So with a card on the page and nothing happening the
# browser lays nothing out, and where no scene runs (the code over the whole window) the card asks for no style recalculation of its own (D514).
# Under «плита» and over a live scene the styles are recalculated in every frame of theirs: that is not the card's and is not checked.
# The number's glow is the theme's 10px one, under the digits, and takes no place; the dot of a pinned card stays; with «less motion» nothing runs.
#   python3 .claude/tests/pocket_glow.py
from beacon_test import *

def counts(pg, cdp, sec):
    f = lambda: {m['name']: m['value'] for m in cdp.send('Performance.getMetrics')['metrics']}
    a = f(); time.sleep(sec); b = f()
    return [round(b[k] - a[k]) for k in ('LayoutCount', 'RecalcStyleCount')]
ANIMS = """(() => { const n = pocket.cards[0].el;
  return n.getAnimations({ subtree: true }).filter(a => a.playState === 'running').map(a => { const t = a.effect.getTiming(), skip = ['offset', 'computedOffset', 'easing', 'composite'];
    return { on: a.effect.target.classList[0] + (a.effect.pseudoElement || ''), props: [...new Set(a.effect.getKeyframes().flatMap(k => Object.keys(k).filter(p => !skip.includes(p))))], endless: t.iterations === Infinity, time: [t.duration, t.delay] }; }); })()"""
BIN = build(REPO)
with browser() as br:
    srv = start(BIN, project({'a.ts': 'const one = 1;\nconst two = 2;\n'}), home=tempfile.mkdtemp(prefix='home-', dir=TMP)); pg = page(br, srv.url); ready(pg)
    open_file(pg, 'a.ts'); waits(pg, 'pocket.loaded', 'the pocket to load')
    pg.focus('#ta'); key(pg, 'Alt+a', .4)
    check('one card', ev(pg, 'pocket.cards.length') == 1 and pg.locator('.pk-card').is_visible())
    ev(pg, 'ta.blur()'); pg.mouse.move(5, 5)
    # under «плита» the scene stands still and the page lays nothing out by itself: what is counted is the card's
    pg.focus('#ta'); key(pg, 'Alt+e', .5); check('«плита» is open over the page, the card over it', ev(pg, "!$('sb').hidden") and pg.locator('.pk-card').is_visible()); time.sleep(6)
    cdp = pg.context.new_cdp_session(pg); cdp.send('Performance.enable')
    n = counts(pg, cdp, 3); print('  3 s at rest with a card: layouts, style recalculations =', n)
    check('a card at rest for 3 s: no layout', n[0] == 0, n)
    key(pg, 'Escape', .5)
    an = ev(pg, ANIMS)
    check('the number, its glow and the glow of the two corners breathe without end, nothing else runs', sorted(a['on'] for a in an) == ['pk-gl::after', 'pk-gl::before', 'pk-num', 'pk-num::before'] and all(a['endless'] for a in an), an)
    check('only opacity is animated on the whole card (no filter)', an and all(set(a['props']) <= {'opacity'} for a in an), an)
    t = ev(pg, "(() => { const s = getComputedStyle(pocket.cards[0].el); return ['--pk-t', '--pk-d'].map(k => parseFloat(s.getPropertyValue(k))); })()")
    check("all in the card's own time, the second corner half a turn off", an and all(a['time'] == [t[0], t[1] - (2100 if a['on'] == 'pk-gl::after' else 0)] for a in an), [t, an])
    # the code over the whole window: the scene asks for no frames, so what is over the count without a card is the card's
    ev(pg, 'void setEdH(2)'); time.sleep(8)
    def rest(on): ev(pg, f"$('pocket').hidden = {'false' if on else 'true'}"); time.sleep(1); return counts(pg, cdp, 4)[1]
    ns = [(rest(False), rest(True)) for _ in range(3)]; print('  4 s with the code over the whole window: style recalculations without the card, with it =', ns)
    over = sorted(b - a for a, b in ns)[1]
    check('the code over the whole window, 4 s: a card adds no style recalculations of its own (15 to spare)', over <= 15, ns)
    ev(pg, 'void setEdH(0)'); time.sleep(.3)
    for light in (False, True):
        ev(pg, f"setTheme(THEMES.findIndex((t, i) => {{ setTheme(i); return rgLight() === {str(light).lower()}; }}))"); time.sleep(.3)
        g = ev(pg, """(() => { const n = pocket.cards[0].el.querySelector('.pk-num'), s = getComputedStyle(n, '::before'), p = document.createElement('i'); p.style.color = 'var(--hot)'; n.parentNode.append(p);
          const hot = getComputedStyle(p).color; p.remove(); return { hot, text: s.content, wide: parseFloat(s.width), shadow: s.textShadow, pos: s.position, num: n.textContent }; })()""")
        check(f'the glow, {"a light" if light else "a dark"} theme: the same digits, not read out twice, 10px of the theme colour, out of the flow', g['text'] == '"1" / ""' and g['wide'] > 0 and g['shadow'] == g['hot'] + ' 0px 0px 10px' and g['pos'] == 'absolute' and g['num'] == '1', g)
    pg.locator('.pk-card .pk-pin').click(); time.sleep(.5)
    check('a pinned card: the dot stays', ev(pg, "getComputedStyle(pocket.cards[0].el.querySelector('.pk-num'), '::after').content") == '"●"')
    pg.emulate_media(reduced_motion='reduce'); time.sleep(.3)
    check('«less motion»: nothing runs, no glow', ev(pg, ANIMS) == [] and ev(pg, "getComputedStyle(pocket.cards[0].el.querySelector('.pk-num'), '::before').opacity") == '0', ev(pg, ANIMS))
    check('nothing in the console', not pg.errs, pg.errs)
    pg.context.close(); stop(srv)
done('pocket_glow')
