# Pocket from the definition window (def.js, #df): code selected by the mouse in #dfCode and Alt+A make a card of that code, never of the
# editor's line under the window: whole lines as read (a line over 600 characters whole, a blank one empty), the path and the first line of
# the definition's file; nothing selected in the window: no card. The paperclip in the head puts all the shown code in one card and closes the window.
#   python3 .claude/tests/pocket_def.py
import os
from beacon_test import *

LONG = 'const s = "' + ''.join(chr(97 + i % 26) for i in range(886)) + '";'        # 900 characters: the window cuts it at 600 with '…'
FILES = {'a.ts': "import { target } from './lib/b';\ntarget();\ntwin();\n", 'lib/c.ts': 'export function twin() {\n    return 1;\n}\n', 'lib/d.ts': '// d\nexport function twin() {\n    return 2;\n}\n',
         'lib/b.ts': '// lib\nexport function target() {\n    ' + LONG + '\n\n    return s;\n}\n'}
SHOT = '/private/tmp/claude-501/s/908123214627/scratchpad/clip/df.png'
def cards(pg): return ev(pg, "pocket.cards.map(c => [c.code, c.path, c.line])")
def select_lines(pg, a, b):
    return ev(pg, f"""(() => {{ const p = $('dfCode'), q1 = p.querySelector('.q[data-n="{a}"]'), q2 = p.querySelector('.q[data-n="{b}"]'); if (!q1 || !q2) return '';
      const r = document.createRange(); r.setStart(q1, 0); r.setEnd(q2, q2.childNodes.length); const s = getSelection(); s.removeAllRanges(); s.addRange(r); return s.toString(); }})()""")
def open_def(pg, name='target'):
    pg.evaluate("n => { const t = document.getElementById('ta'); t.focus(); const i = t.value.lastIndexOf(n + '();') + 2; t.setSelectionRange(i, i); }", name)
    key(pg, 'F12', .4)
    return waits(pg, "!$('df').hidden && !!$('dfCode').querySelector('.q[data-n=\"2\"]')", 'the definition window')
def put(pg): n = len(cards(pg)); key(pg, 'Alt+a', .4); cs = cards(pg); return cs[-1] if len(cs) == n + 1 else None
BIN = build(REPO)
with browser() as br:
    srv = start(BIN, project(FILES), home=tempfile.mkdtemp(prefix='home-', dir=TMP)); pg = page(br, srv.url)
    up = waits(pg, lambda s: s['ses'] == '' and s['ws'] == 1, 'the page to connect'); time.sleep(.4)
    check('page connects', up, pg.errs)
    open_file(pg, 'a.ts'); waits(pg, "pocket.loaded", 'the pocket to load')
    check('F12 shows the definition from lib/b.ts', open_def(pg), ev(pg, "[$('dfPath').textContent, df.defs.map(b => [b.path, b.from, b.lines.length])]"))
    shown = ev(pg, "[...$('dfCode').querySelectorAll('.q[data-n]')].map(q => +q.dataset.n)")
    n0 = len(cards(pg))
    select_lines(pg, 2, 3); c = put(pg)
    check('two lines selected: a card of them as in the file (the long line whole, no …)', c and c[0] == 'export function target() {\n    ' + LONG and c[1:] == ['lib/b.ts', 2], c and [c[0][:40], len(c[0]), c[1:]])
    check('the window stays open', ev(pg, "!$('df').hidden"), '')
    select_lines(pg, 3, 5); c = put(pg)
    check('lines with a blank one: no stray space, the shared indent cut', c and c[0] == LONG + '\n\nreturn s;' and c[1:] == ['lib/b.ts', 3], c and [c[0][-30:], c[1:]])
    ev(pg, "getSelection().removeAllRanges()"); n1 = len(cards(pg)); key(pg, 'Alt+a', .4)
    check('nothing selected in the window: no card (not the editor line)', len(cards(pg)) == n1, cards(pg)[-1:])
    clip = ev(pg, "(() => { const b = $('dfClip'); return b && [b.hidden, b.tabIndex, b.getAttribute('aria-label'), b.title]; })()")
    check('the paperclip is in the head, out of the Tab order', clip == [False, -1, 'В карман', 'Код в карман'], clip)
    if not clip: done('pocket_def')
    pr = ev(pg, "(() => { const p = $('dfPath').getBoundingClientRect(), r = $('dfClip').getBoundingClientRect(), d = $('df').getBoundingClientRect(); return [p.width, r.left >= $('dfCount').getBoundingClientRect().right, r.right <= d.right + .5]; })()")
    ev(pg, "$('dfClip').hidden = true"); pw = ev(pg, "$('dfPath').getBoundingClientRect().width"); ev(pg, "$('dfClip').hidden = false")
    check('the clip does not change the width of the path; it sits right of the counter, inside the window', abs(pr[0] - pw) < .5 and pr[1] and pr[2], [pr, pw])
    check('the path is still the button that opens the file', ev(pg, "$('dfPath').tagName + '|' + $('dfPath').title") == 'BUTTON|Открыть файл на этом месте · Enter', '')
    ev(pg, "$('pocket').style.visibility = 'hidden'")   # the cards made above lie over the window
    time.sleep(.8); pg.screenshot(path=SHOT.replace('.png', '-right.png'), clip=ev(pg, "(() => { const r = $('df').getBoundingClientRect(); return {x: r.right - 220, y: r.top, width: 220, height: 40}; })()"))
    pg.screenshot(path=SHOT, clip=ev(pg, "(() => { const r = $('df').getBoundingClientRect(); return {x: r.left, y: r.top, width: r.width, height: 60}; })()"))
    ev(pg, "$('pocket').style.visibility = ''")
    n2 = len(cards(pg)); pg.click('#dfClip'); time.sleep(.4); cs = cards(pg)
    want = '\n'.join((FILES['lib/b.ts'].split('\n'))[n - 1] for n in shown).strip('\n')
    check('the clip: one more card with every line of the window', len(cs) == n2 + 1 and cs[-1][1] == 'lib/b.ts' and cs[-1][0].split('\n')[0] in want and cs[-1][0].count('\n') == want.count('\n'), [shown, cs[-1:]])
    check('its line is the first shown line of lib/b.ts', cs[-1][2] == shown[0] + (1 if FILES['lib/b.ts'].split('\n')[shown[0] - 1] == '' else 0), [shown[0], cs[-1][2]])
    check('the window closes, the editor gets the keyboard', ev(pg, "$('df').hidden && document.activeElement === ta"), '')
    ev(pg, "(() => { const t = document.getElementById('ta'); t.focus(); t.setSelectionRange(3, 3); })()"); c = put(pg)
    check('Alt+A in the editor: its own line, as before', c == ["import { target } from './lib/b';", 'a.ts', 1], c)
    # the second of two definitions (df.i = 1): Alt+A and the clip take that one
    check('twin: two definitions', open_def(pg, 'twin') and ev(pg, "df.defs.length") == 2, ev(pg, "df.defs.map(b => b.path)"))
    key(pg, 'Tab', .3); p2, l2 = ev(pg, "[df.defs[df.i].path, df.i]")
    t2 = FILES[p2].split('\n'); n2 = t2.index('export function twin() {') + 1
    select_lines(pg, n2, n2 + 1); c = put(pg)
    check('the second definition: Alt+A takes its lines and its file', l2 == 1 and c == ['export function twin() {\n    return ' + t2[n2].split('return ')[1], p2, n2], [l2, c])
    n3 = len(cards(pg)); pg.click('#dfClip'); time.sleep(.4); cs = cards(pg)
    check('the second definition: the clip takes its code and its file', len(cs) == n3 + 1 and cs[-1][1] == p2 and 'export function twin() {' in cs[-1][0], cs[-1:])
    # a mouse click on the path in the head opens the definition's file on its line and closes the window
    open_def(pg); pg.click('#dfPath'); time.sleep(.6)
    check('a click on the path opens lib/b.ts at line 2, the window closes', ev(pg, "[cur && cur.path, lineAt(ta.selectionStart) + 1, $('df').hidden]") == ['lib/b.ts', 2, True], ev(pg, "[cur && cur.path, lineAt(ta.selectionStart) + 1, $('df').hidden]"))
    # the pocket switched off: Alt+A switches it on, the card is seen and the menu button is lit
    ev(pg, "pocketToggle()"); off = ev(pg, "[pocket.on, pocketEl.hidden, pocketBtn.classList.contains('off')]"); c = put(pg)
    on = ev(pg, "[pocket.on, pocketEl.hidden, pocketBtn.classList.contains('off')]")
    check('pocket off, Alt+A: the pocket shows, the button is lit', off == [0, True, True] and c and on == [1, False, False], [off, c, on])
    check('nothing in the console', not pg.errs, pg.errs)
    pg.context.close(); stop(srv)
done('pocket_def')
