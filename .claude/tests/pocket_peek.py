# Pocket from the peek window: code selected by the mouse in the preview of a search (peek.js, #pkPrev) and Alt+A make a card of that code,
# not of the editor's line under the window: whole lines, no line numbers, the shared indent cut, the path and the first line of the file
# shown in the preview; the window stays open, the query gets no extra letter. Nothing selected in the preview: Alt+A adds no card.
# Alt+A in the editor works as before.
#   python3 .claude/tests/pocket_peek.py
import os
from beacon_test import *

FILES = {'a.ts': 'const editorLine = 1;\nconst other = 2;\n',
         'lib/b.ts': 'function outer() {\n    if (ok) {\n        callTarget();\n        more();\n    }\n}\n'}
SHOT = os.environ.get('POCKET_PEEK_SHOT', '/private/tmp/claude-501/s/908123214627/scratchpad/pocket-peek.png')
def cards(pg): return ev(pg, "pocket.cards.map(c => [c.code, c.path, c.line])")
def select_lines(pg, a, b):                                                    # lines a..b of the preview, from the start of a to the end of b
    return ev(pg, f"""(() => {{ const p = $('pkPrev'), q1 = p.querySelector('.q[data-n="{a}"]'), q2 = p.querySelector('.q[data-n="{b}"]'); if (!q1 || !q2) return '';
      const r = document.createRange(); r.setStart(q1, 0); r.setEnd(q2, q2.childNodes.length); const s = getSelection(); s.removeAllRanges(); s.addRange(r); return s.toString(); }})()""")
BIN = build(REPO)
with browser() as br:
    srv = start(BIN, project(FILES), home=tempfile.mkdtemp(prefix='home-', dir=TMP)); pg = page(br, srv.url)
    up = waits(pg, lambda s: s['ses'] == '' and s['ws'] == 1, 'the page to connect'); time.sleep(.4)
    check('page connects', up, pg.errs)
    open_file(pg, 'a.ts'); waits(pg, "pocket.loaded", 'the pocket to load')
    ev(pg, "(() => { const t = document.getElementById('ta'); t.focus(); t.setSelectionRange(3, 3); })()")
    ev(pg, "peekOpen('proj')"); pg.fill('#pkIn', 'callTarget')
    shown = waits(pg, "!!$('pkPrev').querySelector('.q.hit[data-n=\"3\"]') && $('pkPath').textContent.includes('lib/b.ts')", 'the preview of lib/b.ts:3')
    check('the search shows lib/b.ts:3 in the preview', shown, ev(pg, "$('pkPath').textContent"))
    n0 = len(cards(pg)); q0 = ev(pg, "$('pkIn').value")
    picked = select_lines(pg, 2, 4)
    check('three lines are selected in the preview', picked.count('callTarget') == 1, picked)
    key(pg, 'Alt+a', .4)
    cs = cards(pg)
    check('one more card', len(cs) == n0 + 1, cs)
    check('the card holds the selected lines: no numbers, the shared indent cut', cs and cs[-1][0] == 'if (ok) {\n    callTarget();\n    more();', cs[-1:] )
    check('the card names the file and line of the preview (lib/b.ts:2)', cs and cs[-1][1:] == ['lib/b.ts', 2], cs[-1:])
    check('the head shows the path', ev(pg, "pocket.cards[pocket.cards.length - 1].el.querySelector('.pk-path').textContent") == 'lib/b.ts', '')
    check('the peek window stays open', ev(pg, "!$('peek').hidden"), '')
    check('the query got no extra letter', ev(pg, "$('pkIn').value") == q0, ev(pg, "$('pkIn').value"))
    check('the card lies over the peek window', ev(pg, "(() => { const c = pocket.cards[pocket.cards.length - 1].el.getBoundingClientRect(); const e = document.elementFromPoint(c.left + c.width / 2, c.top + 8); return !!(e && e.closest('#pocket')); })()"), '')
    ev(pg, "pocket.cards[pocket.cards.length - 1].el.getAnimations().forEach(a => { if (a.animationName === 'pk-in') a.finish(); })")   # the appear animation does not tick in the test browser
    time.sleep(.3); pg.screenshot(path=SHOT)
    ev(pg, "getSelection().removeAllRanges()"); pg.focus('#pkIn'); key(pg, 'Alt+a', .4)
    check('nothing selected in the preview: no card', len(cards(pg)) == n0 + 1, cards(pg))
    check('and still no extra letter in the query', ev(pg, "$('pkIn').value") == q0, ev(pg, "$('pkIn').value"))
    key(pg, 'Escape', .3)
    check('the peek window closes on Escape', ev(pg, "$('peek').hidden"), '')
    ev(pg, "(() => { const t = document.getElementById('ta'); t.focus(); t.setSelectionRange(3, 3); })()"); key(pg, 'Alt+a', .4)
    cs = cards(pg)
    check('Alt+A in the editor: its own line, as before', len(cs) == n0 + 2 and cs[-1] == ['const editorLine = 1;', 'a.ts', 1], cs)
    # a card dragged by its head past the right and the bottom edge goes partly out of the window; a piece of the head (80×24 px) stays on screen
    BOX = "(() => { const c = pocket.cards[pocket.cards.length - 1]; const e = c.el; return [e.offsetLeft, e.offsetTop, e.offsetWidth, e.offsetHeight, innerWidth, innerHeight, document.scrollingElement.scrollWidth, document.scrollingElement.scrollHeight]; })()"
    time.sleep(.6); hx, hy = ev(pg, "(() => { const r = pocket.cards[pocket.cards.length - 1].el.querySelector('.pk-ttl').getBoundingClientRect(); return [r.left + 10, r.top + r.height / 2]; })()")
    pg.mouse.move(hx, hy); pg.mouse.down()
    for k in range(1, 11): pg.mouse.move(hx + 90 * k, hy + 90 * k); time.sleep(.02)
    pg.mouse.up(); time.sleep(.5)
    x, y, w, h, W, H, sw, sh = ev(pg, BOX)
    check('dragged right: the card goes past the right edge', x > W - w, [x, w, W])
    check('a piece of the head at least 80 px wide stays on screen', W - x >= 80, [x, W])
    check('dragged down: past the bottom edge, 24 px of the head stay', y > H - h and H - y >= 24, [y, h, H])
    check('the page gets no scroll from it', sw <= W and sh <= H, [sw, W, sh, H])
    time.sleep(.6); pg.reload(); waits(pg, "pocket.loaded && pocket.cards.length && pocket.cards.every(c => c.el && c.el.isConnected)", 'the pocket after a reload'); time.sleep(.5)
    x2, y2 = ev(pg, BOX)[:2]
    check('after a reload the card stands where it was dropped', abs(x2 - x) <= 2 and abs(y2 - y) <= 2, [x, y, x2, y2])
    check('nothing in the console', not pg.errs, pg.errs)
    pg.context.close(); stop(srv)
done('pocket_peek')
