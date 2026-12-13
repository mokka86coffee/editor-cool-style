# D101: the menu on the left (#side, css/side.css, js/scene/sidenoise.js) reads like the raw-text column under it: each row has a grey glyph run
# in front of the label and a short one behind it, in a colour other than the label's, the labels start at different places and are not all the
# same white; the label text is the button's whole text, the row is clickable at its label, nothing reaches the code area; a row added later by a
# script gets the same; the whole-window size still shows only the tabs.
#   python3 .claude/tests/d101.py        (D101_SHOT=<file.png>: also a screenshot of the menu area)
from beacon_test import *

d = project({'a.ts': 'const a = 1;\n'}, git=True)
ROWS = """[...document.querySelectorAll('#side > button, #side > .srow > button:first-child')].filter(b => b.offsetParent).map(b => {
  const t = [...b.childNodes].find(n => n.nodeType === 3 && n.textContent.trim()), r = document.createRange(); if (t) r.selectNodeContents(t);
  const q = t ? r.getBoundingClientRect() : null, br = b.getBoundingClientRect(), cs = getComputedStyle(b), be = getComputedStyle(b, '::before'), af = getComputedStyle(b, '::after');
  const hit = q && document.elementFromPoint(q.left + Math.min(q.width / 2, 8), q.top + q.height / 2);
  return { id: b.id, text: b.textContent, x: q ? Math.round(q.left) : null, color: cs.color, pre: be.content, preColor: be.color, post: af.content, postColor: af.color,
           hit: !!hit && (hit === b || b.contains(hit)), right: br.right, over: b.scrollWidth > b.clientWidth + 1 };
})"""

BIN = build()
with browser() as br:
    srv = start(BIN, d, cwd=REPO, home=tempfile.mkdtemp(prefix='home-', dir=TMP))
    pg = page(br, srv.url); ready(pg); open_file(pg, 'a.ts'); time.sleep(.4)
    rows = ev(pg, ROWS); edl = ev(pg, "$('ed').getBoundingClientRect().left")
    xs = sorted({r['x'] for r in rows if r['x'] is not None})
    check('at least 6 menu rows, the labels start at ≥ 4 different places', len(rows) >= 6 and len(xs) >= 4, [len(rows), xs])
    bad = [r['id'] for r in rows if not (len(r['pre']) > 2 and r['pre'] != 'none' and len(r['post']) > 2 and r['post'] != 'none' and r['preColor'] != r['color'] and r['postColor'] != r['color'])]
    check('every row has a glyph run in front and behind, in a colour other than its label', not bad, [bad, rows[:2]])
    check('the labels are not all the same white', len({r['color'] for r in rows}) >= 2, sorted({r['color'] for r in rows}))
    tx = {r['id']: r['text'] for r in rows}
    check('the label text is the whole text of the button (term, звук, карта, формат as they were)', tx.get('termBtn') == 'term' and tx.get('sndBtn') == 'звук' and tx.get('mapBtn') == 'карта' and tx.get('fmtBtn') == 'формат', tx)
    check('each row is clickable at its label', all(r['hit'] for r in rows), [r['id'] for r in rows if not r['hit']])
    check('no row reaches the code area or overflows itself', all(r['right'] < edl and not r['over'] for r in rows), [edl, [(r['id'], r['right']) for r in rows if r['right'] >= edl or r['over']]])
    on0 = ev(pg, "$('termBtn').classList.contains('on')"); c0 = ev(pg, "getComputedStyle($('termBtn')).color"); pg.click('#termBtn'); time.sleep(.4)
    c1 = ev(pg, "getComputedStyle($('termBtn')).color"); pg.click('#termBtn'); time.sleep(.4)
    check('a click on «term» toggles it and its on-colour differs from the off one', ev(pg, "$('termBtn').classList.contains('on')") == on0 and c0 != c1, [c0, c1])
    a = ev(pg, "$('mapBtn').dataset.n + '|' + $('mapBtn').dataset.t + '|' + $('mapBtn').style.cssText")
    ev(pg, "(() => { mapPaintBtn(); draw(); })()"); time.sleep(.2)
    check('the noise of a row stays the same after a repaint', ev(pg, "$('mapBtn').dataset.n + '|' + $('mapBtn').dataset.t + '|' + $('mapBtn').style.cssText") == a, a)
    ev(pg, "(() => { const b = document.createElement('button'); b.id = 'zzTestBtn'; b.type = 'button'; b.textContent = 'проба'; $('mapBtn').after(b); })()"); time.sleep(.2)
    z = ev(pg, "[$('zzTestBtn').dataset.n || '', $('zzTestBtn').dataset.t || '', getComputedStyle($('zzTestBtn'), '::before').content]")
    check('a row added later by a script gets its noise too', len(z[0]) >= 2 and len(z[1]) >= 1 and len(z[2]) > 2, z)
    ev(pg, "$('zzTestBtn').remove()")
    if os.environ.get('D101_SHOT'): pg.screenshot(path=os.environ['D101_SHOT'], clip={'x': 0, 'y': 60, 'width': 420, 'height': 420})
    pg.focus('#ta'); key(pg, 'Alt+KeyE', .3); pg.focus('#ta'); key(pg, 'Alt+KeyE', .3); wait(pg, "edFull", 'the whole-window size'); time.sleep(.3)
    check('the whole-window size: no menu row shows, the tabs do', ev(pg, ROWS) == [] and ev(pg, "!!document.querySelector('#tabs .tab') && !!document.querySelector('#tabs .tab').offsetParent"))
    pg.focus('#ta'); key(pg, 'Alt+KeyE', .3); wait(pg, "!edFull", 'size 1')
    check('a clean console', not pg.errs, pg.errs)
    stop(srv)
done('d101')
