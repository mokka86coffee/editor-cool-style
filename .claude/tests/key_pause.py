# Р57, Р58: what a key costs after its own draw(). The marks against the commit (history.js, 140 ms) and the blocks (rail.js, 300 ms) ask for a
# frame only when they came out different; the tabs and the captions are written only when what they show has changed.
#   python3 .claude/tests/key_pause.py
import os, subprocess, sys; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import beacon_test; beacon_test.HL_OFF = False                                # the owner's default: «подсветка» is on
from beacon_test import *

SRC = ''.join(f'export function f{i}(a: number, b: string) {{\n  if (a > {i}) {{\n    const s = "x{i}" + b;\n    return s;\n  }}\n  return "";\n}}\n\n' for i in range(30))
SNAP = "hl.innerHTML + '|' + hl.style.transform + '|' + (rlBox.hidden ? '' : rlBox.outerHTML) + '|' + (stick.hidden ? '' : stick.innerHTML) + '|' + posEl.textContent"
WRAP = """() => { const real = draw, rn = ringName; window.__d = []; window.__rn = 0; window.__mut = {};
  draw = function () { const s = () => """ + SNAP + """, now = !!window.event, a = s(), r = real(); __d.push([now, a !== s()]); return r; };
  ringName = function () { __rn++; return rn(); };
  new MutationObserver(rs => { for (const r of rs) { const e = r.target.closest && r.target.closest('#tagS, #tagM, #coords, #rootBtn, #tabs'); if (e && (r.type === 'childList' || e.id === 'tabs')) __mut[e.id] = (__mut[e.id] || 0) + 1; } })
    .observe(document, { subtree: true, childList: true, attributes: true }); }"""

binary = build(); proj = project({'a.ts': SRC, 'b.ts': SRC}, git=True); srv = start(binary, proj, cwd=REPO)
with browser() as br:
    pg = page(br, srv.url); ready(pg); open_file(pg, 'a.ts'); wait(pg, "typeof cur.head === 'string' && cur.marks", 'the commit'); time.sleep(1.8)
    def quiet(): pg.evaluate("() => new Promise(r => setTimeout(() => requestAnimationFrame(() => r()), 350))")   # a timer due after those of the page, then a frame behind the one they asked for: a loaded machine gives frames late
    quiet(); pg.evaluate(WRAP)
    def put(line, col=0): pg.evaluate("([l, c]) => { ta.focus(); const p = c < 0 ? starts[l] - 1 : starts[l - 1] + c; ta.setSelectionRange(p, p); reveal(); draw(); }", [line, col]); quiet(); pg.evaluate("() => { __d.length = 0; }")
    def draws(): d = pg.evaluate("() => __d.splice(0)"); return len([1 for n, c in d if n]), len([1 for n, c in d if not n]), len([1 for n, c in d if not n and c])
    def settled(name):
        """the picture and the frame are those of the page's text: made anew they come out the same"""
        a, b = pg.evaluate("() => { const s = () => " + SNAP + ", a = s(); RAIL.key = ''; hlLang = null; draw(); return [a, s()]; }"); pg.evaluate("() => { __d.length = 0; }"); check('the picture after ' + name, a == b, [x[x.find('<div id="rlBox"'):][:330] for x in (a, b)])
    tag = lambda: ev(pg, "$('tagS').textContent"); dirty = lambda: ev(pg, "document.querySelector('#tabs .tab.on').classList.contains('dirty')")

    # ---- Р57: the later draws ----
    put(60, 4); pg.keyboard.press('x'); quiet(); now, later, new = draws()
    print(f'      the first key in a clean line: at once {now}, later {later} (changed the picture: {new})')
    check('the first key in a clean line: its mark appears', later == new == 1 and ev(pg, "!!hl.querySelector('.l.cur.mm')"), (now, later, new)); settled('the first key')
    for _ in range(10): pg.keyboard.press('x'); quiet()
    now, later, new = draws(); print(f'      10 keys with a pause: draws at once {now}, later {later} (changed the picture: {new})')
    check('10 keys with a pause: a draw each', now == 10, now); check('10 keys with a pause: later draws only where the picture changed', later == new == 0, (later, new)); settled('10 keys')
    pg.keyboard.press('Enter'); quiet(); settled('Enter'); pg.keyboard.press('Backspace'); quiet(); settled('Backspace')
    put(72); pg.evaluate("() => insert('function added() {\\n  return 1;\\n}\\n')"); wait(pg, "RAIL.list.some(o => o.name === 'added')", 'the new function'); quiet(); settled('a new function')
    # the frame reads the text of the lines around the block too: the list stays the same, the frame moves
    left = lambda: ev(pg, "rlBox.style.left"); put(9, 0); l0 = left()
    pg.evaluate("() => insert('        ')"); quiet(); check('the header moved to the right: the frame after it', left() != l0, (l0, left())); settled('an indented header')
    put(9, -1); pg.evaluate("() => insert(' // ' + 'w'.repeat(150))"); quiet(); check('a long header hides the label', ev(pg, "rlN.hidden")); settled('a long header')
    put(20, 4); pg.keyboard.press('y'); pg.evaluate("() => { railToggle(); railToggle(); }"); quiet(); check('switched off before the parse: no frame', ev(pg, "RAIL.on === 0 && rlBox.hidden"))
    while ev(pg, "RAIL.on") != 1: pg.evaluate("() => railToggle()")

    # ---- Р58: the captions and the tabs ----
    open_file(pg, 'b.ts'); wait(pg, "typeof cur.head === 'string' && tagS.textContent === 'сохранён'", 'b.ts'); time.sleep(1); put(60, 4); pg.evaluate("() => { clearTimeout(rnSpinT); __mut = {}; __rn = 0; }")   # the spin's own timer (4-8 s) is not a key
    pg.keyboard.type('abcdefghij' * 3, delay=40); m, rn = pg.evaluate("() => [__mut, __rn]"); print(f'      30 keys: writes {m}, ringName {rn}')
    check('30 keys: a write each of the four captions at most', all(m.get(k, 0) <= 1 for k in ('tagS', 'tagM', 'coords', 'rootBtn')), m)
    check('30 keys: the name on the ring is asked for once', rn <= 1, rn); check('30 keys: the tabs are marked once', m.get('tabs', 0) <= 4, m); check('unsaved: the caption and the tab', tag() == 'не сохранён' and dirty(), tag())
    for _ in range(40):
        if not ev(pg, "cur.dirty"): break
        key(pg, 'Meta+z', .05)
    check('undone back to the saved text: the caption and the tab', tag() == 'сохранён' and not dirty(), (tag(), dirty()))
    pg.keyboard.press('q'); check('the first key after it', tag() == 'не сохранён' and dirty(), tag())
    save(pg); wait(pg, "tagS.textContent === 'сохранён'", 'saved'); check('saved: the tab', not dirty()); pg.keyboard.press('q'); check('the first key after a save', tag() == 'не сохранён' and dirty(), tag())
    pg.evaluate("() => flash('слово')"); pg.keyboard.press('w'); check('a message stays over the caption while typing', tag() == 'слово', tag()); check('and gives the caption back', waits(pg, "tagS.textContent === 'не сохранён'", 'caption', 4), tag())
    put(8); pg.evaluate("() => insert('<<<<<<< a\\n1\\n=======\\n2\\n>>>>>>> b\\n')"); check('a conflict typed into an unsaved file: the caption and the tab', tag() == 'конфликтов: 1' and ev(pg, "document.querySelector('#tabs .tab.on').classList.contains('cf')"), tag())
    pg.evaluate("() => { const p = ta.value.indexOf('<<<<<<<'); ta.setSelectionRange(p, ta.value.indexOf('>>>>>>> b') + 10); insert('1\\n'); }"); check('resolved by hand: the caption and the tab', tag().startswith('конфликты решены') and not ev(pg, "document.querySelector('#tabs .tab.on').classList.contains('cf')"), tag())
    pg.evaluate("() => { cur.conflict = true; }"); pg.keyboard.press('e'); check('changed on disk behind a reconnect (net.js sets it with no repaint): the next key says so', tag() == 'изменён на диске', tag())
    check('nothing in the console', not pg.errs, pg.errs)

    # ---- the folder's name on the ring makes way for the git marks when they grow, not at a key and not by the timer of the spin (none with reduced motion) ----
    pg.context.close(); pg = page(br, srv.url); pg.emulate_media(reduced_motion='reduce'); pg.reload(); ready(pg); open_file(pg, 'a.ts'); wait(pg, "!!$('gitBranch').textContent && ringNameBoxes().length", 'the branch and the name'); time.sleep(1)
    FR = "() => new Promise(r => requestAnimationFrame(() => requestAnimationFrame(() => setTimeout(r, 0))))"
    HIT = "(() => { const q = $('%s').getBoundingClientRect(); return ringNameBoxes().filter((g, i) => !rnCells.some(c => c.i === i && c.t.classList.contains('rn-dim')) && g.left < q.right && q.left < g.right && g.top < q.bottom && q.top < g.bottom).length; })()"
    # HIT: bright letters over the mark. With no free stretch of the ring the name stays where the fewest cross, and those are dimmed (D118)
    FRESH = "(() => { const s = () => JSON.stringify(ringNameBoxes().map(g => [g.left, g.top].map(Math.round))), a = s(); ringName(); return a === s(); })()"
    # a mark is put just left of the letters, its left edge fixed: longer, it reaches them
    BY = "id => { const b = document.getElementById(id), g = ringNameBoxes(), k = g.length >> 1, w = b.getBoundingClientRect().width; Object.assign(b.style, { position: 'fixed', transform: 'none', right: 'auto', left: Math.min(...g.map(x => x.left)) - w - 6 + 'px', top: g[k].top - 8 + 'px' }); ringName(); }"
    check('reduced motion: no timer of the spin', ev(pg, "rnStill() && !rnSpinT"))
    pg.evaluate(BY, 'gitBtn'); pg.evaluate(FR); check('the mark beside the name: apart', ev(pg, HIT % 'gitBtn') == 0)
    w0 = ev(pg, "$('gitBtn').offsetWidth"); subprocess.run(['git', '-C', proj, 'checkout', '-q', '-b', 'feature/long-branch-name-of-many-words'], check=True); pg.evaluate("() => readBranch()"); wait(pg, "$('gitBranch').textContent.startsWith('feature/')", 'the other branch'); pg.evaluate(FR)
    check('another branch: the mark grew', ev(pg, "$('gitBtn').offsetWidth") > w0 + 60, w0); n = ev(pg, HIT % 'gitBtn'); check('another branch: no bright letter over the mark at once', n == 0, n); check('and stands where a fresh layout puts it', ev(pg, FRESH))
    pg.evaluate("() => { $('cmBtn').style.display = 'none'; }"); pg.evaluate(FR); ev(pg, "ringName()")
    pg.evaluate("() => { const b = $('cmBtn'), g = ringNameBoxes(), k = g.length >> 1; Object.assign(b.style, { position: 'fixed', transform: 'none', left: g[k].left + 'px', top: g[k].top + 'px' }); b.style.display = ''; }".replace('$(', 'document.getElementById(')); pg.evaluate(FR)
    n = ev(pg, HIT % 'cmBtn'); check('the commit button appears over the name: no bright letter over it at once', n == 0, n); check('and the name stands where a fresh layout puts it', ev(pg, FRESH))
    pg.evaluate("() => { window.__n = 0; const rn = ringName; ringName = function () { __n++; return rn(); }; }"); time.sleep(5); n = ev(pg, '__n'); check('an idle page: no calls for the name', n <= 1, n)
    check('nothing in the console (the name)', not pg.errs, pg.errs)
stop(srv); done('key_pause')
