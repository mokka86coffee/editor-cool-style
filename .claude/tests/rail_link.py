# The thread (#rcWay) and the oval (#rcOval) from the current function of the tree to its name in the code (js/editor/rail-link.js): gone from the first event of a scroll, back after it at
# the new place; the oval rides with the code; nothing of it is seen when the declaration is out of view or under the tree (the whole window). They are there only while the tree is seen
# (Alt+E, rail_panel.py); closed, by whatever, it leaves no frame, no timer, no canvas, no thread and no oval. The fan itself: rail_fan.py.
#   python3 .claude/tests/rail_link.py
from beacon_test import *

TABLE = '''import { useCallback, useMemo, useRef } from 'react';

const GAP = 8;

export function Table({ rows, columns }) {
  const grid = useRef(null);
  const saved = useRef(0);

  const widths = () => {
    const list = columns.map(c => c.width || 120);
    return list.map(w => w + GAP);
  };

  const total = () => {
    let sum = 0;
    for (const w of widths()) sum += w;
    return sum;
  };

  const handleScroll = (e) => {
    const settle = () => {
      saved.current = e.top;
      grid.current?.redraw();
    };

    if (e.top === saved.current) {
      return;
    }
    requestIdle(settle);
  };

  const renderCell = (row, col) => {
    const value = rows[row][columns[col].key];
    return String(value) + widths()[col];
  };

  return { grid, total, handleScroll, renderCell };
}

function Cell({ value, width }) {
  const copy = () => {
    clipboard.write(String(value));
  };

  return { width, copy, text: format(value) };
}

function format(value) {
  if (value === null) return '';
  if (typeof value === 'number') {
    return value.toLocaleString('ru');
  }
  return String(value);
}
'''
LONGF = 'function top(x) {\n  return x;\n}\n' + '// a line\n' * 90 + 'function low(x) {\n  return x;\n}\n'
WIDE = 'function near(x) {\n  return x;\n}\n' + ' ' * 44 + 'function right(x) {\n  return x;\n}\n'
FILES = {'table.ts': TABLE, 'long.ts': LONGF, 'wide.ts': WIDE, 'plain.ts': 'export const a = 1;\nexport const b = 2;\n', 'notes.md': '# no functions\n\ntext\n'}
# the layout read with a function of rail-fan.js or rail-link.js on the stack
READS = """;(() => { const C = window.__reads = [], note = k => { const s = new Error().stack; if (/rail-(fan|link)/.test(s)) C.push(k + ' ' + (s.match(/\\brc[A-Z]\\w*/g) || []).join('<')); };
  for (const [o, k] of [[Element.prototype, 'getBoundingClientRect'], [Range.prototype, 'getBoundingClientRect']]) { const f = o[k]; o[k] = function () { note(k); return f.apply(this, arguments); }; }
  for (const [o, k] of [[HTMLElement.prototype, 'offsetWidth'], [HTMLElement.prototype, 'offsetHeight'], [Element.prototype, 'clientHeight'], [Element.prototype, 'clientWidth'], [Element.prototype, 'scrollTop'], [Element.prototype, 'scrollLeft']]) { const d = Object.getOwnPropertyDescriptor(o, k);
    Object.defineProperty(o, k, { ...d, get() { note(k); return d.get.call(this); } }); } })();"""
# the thread and the oval against the word in the painted code: {way, oval: their opacity; end: px from the thread's end to 17 px left of the word, start: from its start to the end of the name in the tree; mid: from the middle of the oval to that of the word}
LINK = """(word => { const txt = e => { const r = document.createRange(); r.selectNodeContents(e); return r.getBoundingClientRect(); };   // the text itself: the box of a name is as tall as its row
  const o = +getComputedStyle($('rcWay')).opacity, v = +getComputedStyle($('rcOval')).opacity, R = $('rail').getBoundingClientRect(), L = RP.list[RL.s], q = { way: o, oval: v, name: L && L.name };
  const row = L && $('hl').children[L.a - hlTop]; if (!row) return q; const w = document.createTreeWalker(row, 4); let n, t = null, r = document.createRange(); while (n = w.nextNode()) { const i = n.data.search(new RegExp('\\\\b' + word + '\\\\b')); if (i >= 0) { r.setStart(n, i); r.setEnd(n, i + word.length); t = r.getBoundingClientRect(); break; } } if (!t || !document.querySelector('#railLink path[d]')) return q;
  const P = [...$('railLink').querySelectorAll('path')].map(p => (p.getAttribute('d') || '').match(/-?[\\d.]+/g).map(Number)), av = k => P.reduce((s, p) => s + p.at(k), 0) / P.length, e = $('rcOval').getBoundingClientRect(), nm = txt(RP.rows[RL.s].firstChild), no = txt(RP.rows[RL.s].lastChild);
  return { ...q, n: P.length, end: [R.left + av(-2) - (t.left - 17), R.top + av(-1) - (t.top + t.bottom) / 2], start: [R.left + av(0) - (no.right + 8), R.top + av(1) - (nm.top + nm.bottom) / 2], mid: [(e.left + e.right - t.left - t.right) / 2, (e.top + e.bottom - t.top - t.bottom) / 2] }; })"""
RAF = "(() => { window.__raf = 0; const r = window.requestAnimationFrame.bind(window); window.requestAnimationFrame = f => { __raf++; return r(f); }; })()"
LINE = lambda s: TABLE.split('\n').index(next(l for l in TABLE.split('\n') if s in l))
def at(pg, line, col=4): ev(pg, f"ta.focus(); ta.setSelectionRange(starts[{line}] + {col}, starts[{line}] + {col}); draw()")
CUR = "RAIL.cur >= 0 ? RAIL.list[RAIL.cur].name : ''"
SHOWN = "RL.way && RL.oval && !RL.tm && !RL.raf && getComputedStyle($('rcWay')).opacity === '1' && getComputedStyle($('rcOval')).opacity === '1'"
GONE = "getComputedStyle($('rcWay')).opacity === '0' && getComputedStyle($('rcOval')).opacity === '0'"
def near(q, start=True): return q.get('n') == 4 and all(abs(v) <= 3 for v in q['end'] + q['mid'] + (q['start'] if start else []))
def linked(pg, word, label): ok = waits(pg, SHOWN + f" && RL.s >= 0 && RP.list[RL.s].name === '{word}'", label, 25); q = ev(pg, LINK + f"('{word}')"); check(label, ok and near(q), q)
def frames(pg, n=6): pg.evaluate("async n => { for (let i = 0; i < n; i++) await new Promise(requestAnimationFrame); }", n)

# the show: opened if it is not, over the file f; it stays till Alt+E
def tree(pg, f=None, n=None):
    if f: open_file(pg, f)
    if not ev(pg, "RAIL.mm === 1"): tree_open(pg)
    wait(pg, TREE_ON + " && RC.builds === RP.builds" + (f" && RP.rows.length === {n}" if n else ''), 'the tree')
AWAY = "!RP.shown && !$('rail')"; SHUT = AWAY + " && RAIL.mm === 0"
IDLE = "[RL.raf, RL.tm, rcFan.width, +rcWay.classList.contains('on'), +rcOval.classList.contains('on'), +getComputedStyle(rcOval).opacity]"
COUNT = "[RC.draws, RL.links]"
def shut(pg): pg.keyboard.press('Alt+e') if ev(pg, "RAIL.mm === 1") else None
def closed(pg, label, how=SHUT):                                                       # the show has gone: nothing is left of it and nothing goes on
    check(label + ': the show is closed, no thread, no oval, no canvas, no timer', waits(pg, how + f" && {IDLE}.every(v => !v)", label, 4), ev(pg, IDLE))
    a = ev(pg, COUNT); time.sleep(1); check(label + ': 1 s of rest, not a frame', ev(pg, COUNT) == a, [a, ev(pg, COUNT)])

BIN = build()
with browser() as br:
    srv = start(BIN, project(FILES), cwd=REPO, home=tempfile.mkdtemp(prefix='home-', dir=TMP))
    pg = page(br, srv.url, init=RAF + READS); ready(pg); ev(pg, "setEdH(0)"); open_file(pg, 'table.ts'); at(pg, LINE('saved.current = e.top')); time.sleep(.5)
    check('not asked for: no picture, no frame, no thread, no oval', ev(pg, SHUT) and ev(pg, COUNT) == [0, 0] and not any(ev(pg, IDLE)[i] for i in (0, 1, 3, 4, 5)), [ev(pg, COUNT), ev(pg, IDLE)])
    at(pg, 1, 0); tree(pg, n=9)
    # opened again, the thread counted before the observers have told the height of the list (a slow frame): it is there all the same
    shut(pg); wait(pg, SHUT + " && RP.h === 0", 'closed'); at(pg, LINE('saved.current = e.top')); q = ev(pg, "(railTreeToggle(), clearTimeout(RL.tm), RL.tm = 0, rcLink(), [RP.h, RL.way, RL.oval])"); check('opened again: the thread does not wait for the size of the list', q == [0, True, True], q)
    at(pg, 1, 0)
    # the thread and the oval; the pages of a loaded machine paint a few frames a second, so the 400 ms are counted from the class, not from the picture
    at(pg, LINE('saved.current = e.top')); check('the tree is open, the caret in a function, its name in the code not under the dark: the thread and the oval come', waits(pg, "RL.s === 4 && RL.way && RL.oval", 'the thread', 25) and near(ev(pg, LINK + "('settle')")), ev(pg, LINK + "('settle')")); at(pg, 1, 0)
    if check('there are a thread and an oval', ev(pg, "typeof RL === 'object' && !!$('rcWay') && !!$('railLink') && $('rcOval').parentNode.className === 'ed-in'")):
        tree(pg, 'long.ts', 2); tree(pg, 'table.ts', 9)
        at(pg, LINE('saved.current = e.top')); linked(pg, 'settle', 'the thread goes from settle in the tree to settle in the code, the oval is round it')
        ev(pg, f"gotoLine({LINE("typeof value === 'number'") + 1})"); check('another function: both go out first', ev(pg, "!$('rcWay').classList.contains('on') && !$('rcOval').classList.contains('on')"))
        linked(pg, 'format', '... and come to it')
        l = ev(pg, "RL.links"); at(pg, LINE("return value.toLocaleString")); frames(pg); check('another line of the same function: the thread is not touched', ev(pg, "RL.links === %d && RL.tm === 0" % l))
        ev(pg, "__reads.length = 0"); at(pg, LINE("saved.current = e.top")); ev(pg, "edBody.scrollTop = 0"); check('the change of the function reads no layout on the way of the key', ev(pg, "__reads.length") == 0, ev(pg, "__reads")); linked(pg, 'settle', 'back to settle')
        pg.keyboard.type('a'); time.sleep(.3); check('a letter: the tree stays', ev(pg, TREE_ON)); check('... the letter is in the code', 'saved.current' in text(pg) and text(pg) != TABLE); pg.keyboard.press('Backspace'); check('... and only it', text(pg) == TABLE); shut(pg); closed(pg, 'Alt+E')
        C1 = COUNT[:-1] + ', RAIL.parses]'; c = ev(pg, C1); pg.keyboard.type('ab'); time.sleep(.6); pg.keyboard.press('Backspace'); pg.keyboard.press('Backspace'); frames(pg); check('typing with the tree closed («подсветка» off): no parse, nothing painted, nothing counted', ev(pg, C1) == c, [c, ev(pg, C1)])
        tree(pg, n=9); linked(pg, 'settle', 'Alt+E again: the thread and the oval are back')
        # its place in the text: a line above, a letter before the name
        a0 = ev(pg, "RP.list[RL.s].a"); at(pg, 1, 0); at(pg, LINE("const GAP"), 0); ev(pg, "document.execCommand('insertText', false, '\\n')"); at(pg, LINE('saved.current = e.top') + 1); linked(pg, 'settle', 'a line above: the thread and the oval at the new line')
        at(pg, a0 + 1, 0); l = ev(pg, "RL.links"); ev(pg, "document.execCommand('insertText', false, ' ')"); check('a letter before the name: they follow', waits(pg, f"RL.links > {l}", 'follow') and near(ev(pg, LINK + "('settle')")), ev(pg, LINK + "('settle')"))
        # a scroll of the code: one write, no reading; the oval rides; after it the thread at the new place
        SCROLL = """async () => { frm = () => new Promise(requestAnimationFrame); let ev = 0; const on = () => ev++, w = [], ob = new MutationObserver(l => w.push(...l.map(m => m.target.id || m.target.className)));
          ob.observe($('rcWay'), { subtree: true, attributes: true, childList: true }); ob.observe($('rcOval'), { subtree: true, attributes: true, childList: true }); edBody.addEventListener('scroll', on); __reads.length = 0; const l0 = RL.links; let off = null;
          for (let i = 0; i < 20; i++) { edBody.scrollTop += i < 12 ? 6 : -2; await frm(); if (i === 1) off = !$('rcWay').classList.contains('on'); }
          const r = { ev, w: [...w, ...ob.takeRecords().map(m => m.target.id)], reads: [...__reads], links: RL.links - l0, off, way: +getComputedStyle($('rcWay')).opacity, oval: +getComputedStyle($('rcOval')).opacity }; edBody.removeEventListener('scroll', on); ob.disconnect(); return r; }""".replace('$(', G + '(').replace('frm =', 'const frm =')
        r = pg.evaluate(SCROLL); print('      a scroll of the code:', r)
        check('a scroll: the thread goes out on the first event, one write for all of it, nothing read, nothing counted', r['ev'] >= 15 and r['off'] and r['w'] == ['rcWay'] and not r['reads'] and r['links'] == 0 and r['way'] == 0, r)
        check('... the oval rides with the code', r['oval'] == 1 and all(abs(v) <= 3 for v in ev(pg, LINK + "('settle')")['mid']))
        l = ev(pg, "RL.links"); linked(pg, 'settle', 'after the scroll the thread is there, at the new place'); check('... by one count', ev(pg, "RL.links") - l <= 1)
        # the errors in the place of the tree; then the tree again
        ev(pg, "(cur.dg = { text: ta.value, mtime: 0, ts: [{ line: 4, col: 11, endLine: 4, endCol: 16, sev: 'error', code: '1', msg: 'here' }], lint: [], edit: -1, at: 0, by: null }, dgIndex(cur.dg), draw(), dgShowAll(), 0)")
        check('the show of the errors: no thread, no oval', waits(pg, f"!!$('dgRing') && {IDLE}.every(v => !v)", 'the errors', 4), ev(pg, IDLE)); ev(pg, "dgOff()"); linked(pg, 'settle', 'the errors are over: the tree, the thread and the oval are back')
        ev(pg, "(cur.dg = null, draw(), 0)"); tree(pg, n=9)
        # rest: no timer, no frame, no running animation; the sparks have run a finite number of times
        wait(pg, "!document.getAnimations().some(a => a.effect.target && a.effect.target.closest('#rcWay, #rcOval'))", 'the sparks to end', 10); l = ev(pg, "RL.links"); time.sleep(.5); check('rest: the sparks are over, no timer, no frame, nothing counted', ev(pg, "[RL.tm, RL.raf, RL.links]") == [0, 0, l], ev(pg, "[RL.tm, RL.raf, RL.links]"))
        ev(pg, "setEdH(EDH.length)"); wait(pg, "document.documentElement.classList.contains('edfull')", 'the whole window'); tree(pg, 'wide.ts', 2)
        at(pg, 4, 2); linked(pg, 'right', 'the whole window: the thread and the oval at a name right of the tree'); at(pg, 1, 2); check('... a name under the tree: neither', waits(pg, "RP.list[RL.s].name === 'near' && !RL.tm && !RL.raf && " + GONE, 'near'))
        ev(pg, "setEdH(0)"); time.sleep(.4); tree(pg, 'table.ts', 9)
        # they go dim by themselves; the mouse on a name calls them to it, bright as long as it is there
        DIM = "[+getComputedStyle($('railLink')).opacity, +getComputedStyle($('rcOval').firstChild).opacity]"; RUN = "document.getAnimations().filter(a => a.effect.target && a.effect.target.closest('#rcWay, #rcOval')).length"
        NM = "(i => { const r = RP.rows[i].firstChild.getBoundingClientRect(); return [r.left + 6, r.top + 6]; })"
        pg.mouse.move(1000, 850); at(pg, 1, 0); waits(pg, "RL.s < 0 || RP.list[RL.s].name !== 'widths'", 'another'); at(pg, LINE('return list.map') + 1); q = pg.evaluate(("async () => { const end = performance.now() + 20000; while (!(RL.way && RL.oval && RL.s >= 0 && RP.list[RL.s].name === 'widths' && RL.dims.length) && performance.now() < end) await new Promise(requestAnimationFrame); for (const a of RL.dims) a.currentTime = 300; return " + DIM + "; }").replace('$(', G + '('))   # at 300 ms of their own time, in the frame they have come: a loaded machine measures too late
        check('fresh: bright', min(q) > .9, q); linked(pg, 'widths', 'widths')
        check('... then dim, by itself, and nothing runs', waits(pg, f"{RUN} === 0", 'the end', 10) and all(abs(v - .16) < .01 for v in ev(pg, DIM)), [ev(pg, DIM), ev(pg, RUN)])
        n = ev(pg, "RC.draws"); pg.mouse.move(*ev(pg, NM + "(2)")); linked(pg, 'total', 'the mouse on another name: they go to it'); check('... the light too, by one painting', ev(pg, "[RC.draws, RC.sel]") == [n + 1, 2], [n, ev(pg, "[RC.draws, RC.sel]")])
        check('... bright while the mouse is there, with nothing running', waits(pg, f"{RUN} === 0", 'the end', 10) and ev(pg, DIM) == [1, 1], [ev(pg, DIM), ev(pg, RUN)]); l = ev(pg, "RL.links"); time.sleep(.5); check('... and nothing counted', ev(pg, "RL.links") == l and ev(pg, CUR) == 'widths')
        ev(pg, "__reads.length = 0"); pg.mouse.move(1000, 850); check('the mouse has left: the event reads nothing', ev(pg, "__reads.every(s => /rcLink</.test(s) || /rcLink$/.test(s))"), ev(pg, "__reads")); linked(pg, 'widths', '... they are back at the current function'); check('... and go dim', waits(pg, f"{RUN} === 0", 'the end', 10) and ev(pg, DIM)[0] < .17, ev(pg, DIM))
        l = ev(pg, "RL.links"); pg.mouse.move(*ev(pg, NM + "(1)")); check('the mouse on the current name: they only become bright', waits(pg, f"{RUN} === 0 && {DIM}.join() === '1,1'", 'bright', 5) and ev(pg, "RL.links") == l, [ev(pg, DIM), ev(pg, "RL.links") - l]); pg.mouse.move(1000, 850); check('... and dim again', waits(pg, f"{RUN} === 0 && {DIM}[0] < .17", 'dim', 5), ev(pg, DIM))
        # out of the window
        tree(pg, 'long.ts', 2); at(pg, 1, 2); linked(pg, 'top', 'long.ts: the first function')
        ev(pg, "edBody.scrollTop = LH * 40"); check('its declaration scrolled out: no thread, no oval', waits(pg, GONE + " && !RL.tm && !RL.raf", 'gone')); time.sleep(.4); check('... and they stay away', ev(pg, GONE))
        ev(pg, "edBody.scrollTop = 0"); linked(pg, 'top', '... scrolled back: they are there')
        ev(pg, "gotoLine(94)"); linked(pg, 'low', 'a jump to a far function: they come there')
        shut(pg); closed(pg, 'Alt+E again'); tree(pg); linked(pg, 'low', 'opened again: they are back')
        c = ev(pg, "(r => [r.right - 120, r.top + 80])(edBody.getBoundingClientRect())"); pg.mouse.click(*c); time.sleep(.3); check('a click in the code: the tree stays', ev(pg, TREE_ON)); shut(pg); closed(pg, 'Alt+E')
        ev(pg, "(edBody.scrollTop = 0, 0)"); time.sleep(.1); check('closed: a scroll sets no timer', ev(pg, "[RL.tm, RL.raf]") == [0, 0]); tree(pg); ev(pg, "gitToggle(true)"); closed(pg, 'the git screen', AWAY); ev(pg, "gitToggle(false)"); tree(pg); open_file(pg, 'notes.md'); closed(pg, 'a file with no functions', AWAY)
    check('no errors in the console', not pg.errs, pg.errs)
    pg.context.close(); p2 = page(br, srv.url, init=STILL); ready(p2); ev(p2, "setEdH(0)"); tree(p2, 'table.ts', 9)
    at(p2, 5); check('reduced motion: the thread is there at once, nothing runs', waits(p2, SHOWN, 'the thread') and ev(p2, "$('rcWay').getAnimations({ subtree: true }).filter(a => !(a instanceof CSSTransition)).length") == 0)
done('rail_link')
