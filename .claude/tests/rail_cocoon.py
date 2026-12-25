# The spheres of the tree of functions (js/editor/rail-cocoon.js) on the axis left of the names. #rcDim (axis, leads, dots) is painted once per new tree or
# width, #rcLit (the light of the current function) once per other current function, #rcSpark is one transform; #rcLive, the spheres, by one loop: the current one turns,
# the others are ready pictures, copied: at most .5 ms of script a frame, 2 ms with the CPU 4 times slower on 30 functions. The tree is a show (Alt+E, rail_panel.py): the loop goes only
# while it is seen; closed, by whatever, it leaves no frame, no timer, no canvas, no thread and no oval. It stands too for a hidden tab, effects off, reduced motion.
# The thread (#rcWay) and the oval (#rcOval) from the current function to its name in the code: gone from the first event of a scroll, back after it at the new
# place; the oval rides with the code; nothing of it is seen when the declaration is out of view or under the tree (the whole window).
#   python3 .claude/tests/rail_cocoon.py [shots-folder]
from beacon_test import *

SHOTS = sys.argv[1] if len(sys.argv) > 1 else ''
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
MANY = ''.join(f'function g{i}(x) {{\n  const in{i} = (y) => {{\n    return y + {i};\n  }};\n  return in{i}(x);\n}}\n' for i in range(30))
THIRTY = ''.join(f'function g{i}(x) {{\n  const in{i} = (y) => {{\n    return y + {i};\n  }};\n  return in{i}(x);\n}}\n' for i in range(15))
LONGF = 'function top(x) {\n  return x;\n}\n' + '// a line\n' * 90 + 'function low(x) {\n  return x;\n}\n'
FOUR = ''.join(f'export const {n} = (a) => {{\n' + '  a.x();\n' * k + '};\n\n' for n, k in (('isRefObject', 6), ('getCompositeId', 12), ('getBaseControlName', 14), ('copySelectedText', 10)))
WIDE = 'function near(x) {\n  return x;\n}\n' + ' ' * 44 + 'function right(x) {\n  return x;\n}\n'
FLAT = '''import { memo } from './cache';

const JOIN = '_';
const TAIL = '$';

export function isRef(value: unknown) {
  if (typeof value === 'object') {
    return value !== null && 'current' in value;
  }
  return false;
}

export function joinPath(path?: string[]) {
  if (!path?.length) {
    return '';
  }

  return path
    .map(part => part.trim())
    .filter(part => part)
    .join(JOIN);
}

// once

export function baseName(name?: string) {
  if (!name) return '';
  return name.slice(name.lastIndexOf(TAIL) + 1);
}

export async function copyText(input: Input) {
  const from = input.start || 0;
  const to = input.end || 0;

  if (from === to) {
    await clipboard.write(input.value);
    return;
  }

  const part = input.value.slice(from, to);
  await clipboard.write(part);
}
'''                                                                                    # the owner's sample: four functions with no function inside
SIX = ''.join(f'function {n}(a) {{\n' + '  a.x();\n' * (k - 2) + '}\n\n' for n, k in (('six', 6), ('twenty', 20), ('three', 3), ('huge', 300), ('nine', 9)))
FILES = {'flat.ts': FLAT, 'six.ts': SIX, 'four.ts': 'import a from "a";\n\n' + FOUR, 'thirty.ts': THIRTY, 'table.ts': TABLE, 'many.ts': MANY, 'long.ts': LONGF, 'wide.ts': WIDE, 'plain.ts': 'export const a = 1;\nexport const b = 2;\n', 'notes.md': '# no functions\n\ntext\n'}
# the layout read with a function of rail-cocoon.js on the stack
READS = """;(() => { const C = window.__reads = [], note = k => { const s = new Error().stack; if (/rail-cocoon/.test(s)) C.push(k + ' ' + (s.match(/\\brc[A-Z]\\w*/g) || []).join('<')); };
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
N3 = "[RC.draws, RC.lits]"
# 3 s of the turn of the current sphere, frame by frame through rcThreads itself, whatever the speed of the machine: {top: the brightest frame to the median one, by the bright pixels of
# the live canvas over the sphere; ink: the emptiest to the median one, by all the lit pixels; turned: radians; images: spheres painted anew}
TURN = """(() => { const i = RC.sel, o = RC.T[i], g = rcLive.getContext('2d'), k = rcLive.height / RC.H, y = Math.max(0, Math.floor((o.a0 - RC.y0) * k)), h = Math.min(rcLive.height - y, Math.ceil(o.h * k)), hot = [], ink = [], ball = RC.T.map(t => t.img), p0 = RC.ph[i]; let turned = 0;
  rcThreads(0); for (let f = 0; f < 180; f++) { const p = RC.ph[i]; rcThreads(1 / 60); turned += (RC.ph[i] - p + 2 * Math.PI) % (2 * Math.PI);
    const d = g.getImageData(0, y, rcLive.width, h).data; let a = 0, b = 0; for (let q = 3; q < d.length; q += 4) { if (d[q] > 60) a++; if (d[q] > 170) b++; } ink.push(a); hot.push(b); }
  const mid = A => [...A].sort((a, b) => a - b)[A.length >> 1], r = v => +v.toFixed(2); RC.ph[i] = p0;
  return { name: RP.list[i].name, top: r(Math.max(...hot) / mid(hot)), ink: r(Math.min(...ink) / mid(ink)), turned: r(turned), images: RC.T.filter((t, j) => j !== i && ball[j] && t.img !== ball[j]).length }; })()"""
# the ink of a canvas in the band of css pixels y0..y1 of the list: the sum of the alpha
INK = "((id, y0, y1) => { const c = $(id); if (!c || !c.width || !c.height) return 0; const k = c.height / parseFloat(c.style.height), a = Math.max(0, Math.round(y0 * k)), b = Math.min(c.height, Math.round(y1 * k)); if (b <= a) return 0; const d = c.getContext('2d').getImageData(0, a, c.width, b - a).data; let s = 0; for (let i = 3; i < d.length; i += 4) s += d[i]; return s; })"
CUR = "RAIL.cur >= 0 ? RAIL.list[RAIL.cur].name : ''"
def rows(pg, i, id): return ev(pg, f"{INK}('{id}', RP.y[{i}] + 2, RP.y[{i}] + 32)")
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
IDLE = "[RC.raf, RL.raf, RL.tm, rcDim.width, rcLitCv.width, rcLive.width, +rcWay.classList.contains('on'), +rcOval.classList.contains('on'), +getComputedStyle(rcOval).opacity]"
COUNT = "[RC.frames, RC.draws, RC.lits, RL.links]"
def shut(pg): pg.keyboard.press('Alt+e') if ev(pg, "RAIL.mm === 1") else None
def closed(pg, label, how=SHUT):                                                       # the show has gone: nothing is left of it and nothing goes on
    check(label + ': the show is closed, no thread, no oval, no canvas, no timer', waits(pg, how + f" && {IDLE}.every(v => !v)", label, 4), ev(pg, IDLE))
    a = ev(pg, COUNT); time.sleep(1); check(label + ': 1 s of rest, not a frame', ev(pg, COUNT) == a and ev(pg, "RC.raf === 0"), [a, ev(pg, COUNT)])

BIN = build()
with browser() as br:
    srv = start(BIN, project(FILES), cwd=REPO, home=tempfile.mkdtemp(prefix='home-', dir=TMP))
    pg = page(br, srv.url, init=RAF + READS); ready(pg); ev(pg, "setEdH(0)"); open_file(pg, 'table.ts'); at(pg, LINE('saved.current = e.top')); time.sleep(.5)
    check('not asked for: no picture, no frame, no thread, no oval', ev(pg, SHUT) and ev(pg, COUNT) == [0, 0, 0, 0] and not any(ev(pg, IDLE)[i] for i in (0, 1, 2, 6, 7, 8)), [ev(pg, COUNT), ev(pg, IDLE)])
    at(pg, 1, 0); tree(pg, n=9)
    if not check('the module of the spheres is there', ev(pg, "typeof RC === 'object' && !!$('rcDim') && !!$('rcLit') && !!$('rcLive') && !!$('rcSpark')")): done('rail_cocoon')
    check('the old branches are gone', ev(pg, "!$('railWire')"))
    check('the picture is painted once for the tree', waits(pg, "RC.draws === 1", 'the first picture', 30), ev(pg, N3))
    check('every row has its sphere', all(rows(pg, i, 'rcLive') > 0 and rows(pg, i, 'rcDim') > 0 for i in range(9)), [rows(pg, i, 'rcLive') for i in range(9)])
    # the threads must not fall on each other all at once while the sphere turns: it was a flash every .75 s (D347)
    for line, name in ((1, ''), (LINE('let sum = 0'), 'total')):
        at(pg, line); q = ev(pg, TURN); check('the current sphere turns without a flash: ' + q['name'], q['top'] <= 1.35 and q['ink'] >= .85 and abs(q['turned'] - 1.26) < .02 and q['images'] == 0 and (not name or q['name'] == name), q)
    at(pg, 1, 0)
    GEO = "RC.T.slice(0, 8).map(o => [o.h, o.w])"; g0 = ev(pg, GEO); g = ev(pg, "({ AX: RC.AX, W0: RC.W0, NX: RC.NX })"); check('the names stand right of the axis and of the widest sphere', g['AX'] + g['W0'] < g['NX'] and ev(pg, "Math.abs(RP.rows[0].firstChild.getBoundingClientRect().left - RP.rows[0].getBoundingClientRect().left - RC.NX) < 1"), g)
    # opened again, the thread counted before the observers have told the height of the list (a slow frame): it is there all the same
    shut(pg); wait(pg, SHUT + " && RP.h === 0", 'closed'); at(pg, LINE('saved.current = e.top')); q = ev(pg, "(railTreeToggle(), clearTimeout(RL.tm), RL.tm = 0, rcLink(), [RP.h, RL.way, RL.oval])"); check('opened again: the thread does not wait for the size of the list', q == [0, True, True], q)
    at(pg, 1, 0)
    # the thread and the oval; the pages of a loaded machine paint a few frames a second, so the 400 ms are counted from the class, not from the picture
    at(pg, LINE('saved.current = e.top')); check('the tree is open, the caret in a function, its name in the code not under the dark: the thread and the oval come', waits(pg, "RL.s === 4 && RL.way && RL.oval", 'the thread', 25) and near(ev(pg, LINK + "('settle')")), ev(pg, LINK + "('settle')")); at(pg, 1, 0)
    if check('there are a thread and an oval', ev(pg, "typeof RL === 'object' && !!$('rcWay') && !!$('railLink') && $('rcOval').parentNode.className === 'ed-in'")):
        tree(pg, 'long.ts', 2); tree(pg, 'table.ts', 9)
        at(pg, LINE('saved.current = e.top')); linked(pg, 'settle', 'the thread goes from settle in the tree to settle in the code, the oval is round it')
        n = ev(pg, N3); ev(pg, f"gotoLine({LINE("typeof value === 'number'") + 1})"); check('another function: both go out first', ev(pg, "!$('rcWay').classList.contains('on') && !$('rcOval').classList.contains('on')"))
        linked(pg, 'format', '... and come to it'); check('... the common canvas is not painted for it', ev(pg, "RC.draws") == n[0], [n, ev(pg, N3)])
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
        check('the show of the errors: no thread, no oval, the loop stands', waits(pg, f"!!$('dgRing') && {IDLE}.every(v => !v)", 'the errors', 4), ev(pg, IDLE)); ev(pg, "dgOff()"); linked(pg, 'settle', 'the errors are over: the tree, the thread and the oval are back')
        ev(pg, "(cur.dg = null, draw(), 0)"); tree(pg, n=9)
        # rest: no timer, no frame, no running animation; the sparks have run a finite number of times
        wait(pg, "!document.getAnimations().some(a => a.effect.target && a.effect.target.closest('#rail, #rcOval'))", 'the sparks to end', 10); l = ev(pg, "RL.links"); time.sleep(.5); check('rest: the sparks are over, no timer, no frame, nothing counted', ev(pg, "[RL.tm, RL.raf, RL.links]") == [0, 0, l], ev(pg, "[RL.tm, RL.raf, RL.links]"))
        ev(pg, "setEdH(EDH.length)"); wait(pg, "document.documentElement.classList.contains('edfull')", 'the whole window'); tree(pg, 'wide.ts', 2)
        at(pg, 4, 2); linked(pg, 'right', 'the whole window: the thread and the oval at a name right of the tree'); at(pg, 1, 2); check('... a name under the tree: neither', waits(pg, "RP.list[RL.s].name === 'near' && !RL.tm && !RL.raf && " + GONE, 'near'))
        ev(pg, "setEdH(0)"); time.sleep(.4); tree(pg, 'table.ts', 9)
        # they go dim by themselves; the mouse on a name calls them to it, bright as long as it is there
        DIM = "[+getComputedStyle($('railLink')).opacity, +getComputedStyle($('rcOval').firstChild).opacity]"; RUN = "document.getAnimations().filter(a => a.effect.target && a.effect.target.closest('#rail, #rcOval')).length"
        NM = "(i => { const r = RP.rows[i].firstChild.getBoundingClientRect(); return [r.left + 6, r.top + 6]; })"
        pg.mouse.move(1000, 850); at(pg, 1, 0); waits(pg, "RL.s < 0 || RP.list[RL.s].name !== 'widths'", 'another'); at(pg, LINE('return list.map') + 1); q = pg.evaluate(("async () => { const end = performance.now() + 20000; while (!(RL.way && RL.oval && RL.s >= 0 && RP.list[RL.s].name === 'widths' && RL.dims.length) && performance.now() < end) await new Promise(requestAnimationFrame); for (const a of RL.dims) a.currentTime = 300; return " + DIM + "; }").replace('$(', G + '('))   # at 300 ms of their own time, in the frame they have come: a loaded machine measures too late
        check('fresh: bright', min(q) > .9, q); linked(pg, 'widths', 'widths')
        check('... then dim, by itself, and nothing runs', waits(pg, f"{RUN} === 0", 'the end', 10) and all(abs(v - .16) < .01 for v in ev(pg, DIM)), [ev(pg, DIM), ev(pg, RUN)])
        n = ev(pg, N3); pg.mouse.move(*ev(pg, NM + "(2)")); linked(pg, 'total', 'the mouse on another name: they go to it'); n1 = ev(pg, N3); check('... the light too: the bright layer once, the common canvas not painted', n1 == [n[0], n[1] + 1] and rows(pg, 2, 'rcLit') > 0 and ev(pg, 'RC.sel') == 2, [n, n1])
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
        pg.context.close(); pg = page(br, srv.url, init=RAF); ready(pg); ev(pg, "setEdH(0)"); tree(pg, 'table.ts', 9)
    # the current function
    at(pg, LINE('saved.current = e.top')); check('caret in settle', waits(pg, f"{CUR} === 'settle'", 'settle'))
    check('settle and its ancestors are lit, the function below is not', rows(pg, 4, 'rcLit') > 0 and rows(pg, 0, 'rcLit') > 0 and rows(pg, 7, 'rcLit') == 0, [rows(pg, i, 'rcLit') for i in range(9)])
    frames(pg); n0 = ev(pg, N3); y0 = ev(pg, "$('rcSpark').style.transform")
    at(pg, LINE("typeof value === 'number'")); check('caret in format', waits(pg, f"{CUR} === 'format'", 'format'))
    n1 = ev(pg, N3); check('another function: the bright layer once, the common canvas not painted', n1 == [n0[0], n0[1] + 1], [n0, n1])
    check('the bright layer moved to it', rows(pg, 8, 'rcLit') > 0 and rows(pg, 4, 'rcLit') == 0 and rows(pg, 0, 'rcLit') == 0, [rows(pg, i, 'rcLit') for i in range(9)])
    y1 = ev(pg, "$('rcSpark').style.transform"); check('the spark moved', y0 and y1 and y0 != y1, [y0, y1])
    at(pg, LINE("return value.toLocaleString")); check('another line of the same function: only the spark', ev(pg, N3) == n1 and ev(pg, "$('rcSpark').style.transform") != y1)
    # the caret outside the functions: one sphere is lit all the same: the nearest function of the top level above it, or the first
    ONE = "[RC.sel, RC.up.size, document.querySelectorAll('#railRows .rp-it.cur').length, document.querySelectorAll('#railRows .rp-it.anc').length, RP.rows.findIndex(r => r.classList.contains('cur')), rcSpark.style.opacity]"
    for label, line, i in (('above them all', 1, 0), ('between Table and Cell', LINE('function Cell') - 1, 0), ('below them all', TABLE.count('\n'), 8)):
        at(pg, line, 0); q = ev(pg, ONE); check(f'the caret outside the functions, {label}: one sphere is lit, with its name and the spark', ev(pg, CUR) == '' and q == [i, 0, 1, 0, i, '1'] and rows(pg, i, 'rcLit') > 0, q)
    # the price of a frame: only the threads of the current sphere are drawn, 20 or 10; the others are copied, their pictures made once, and so are the figures in the current one
    PRICE = "(() => { const P = CanvasRenderingContext2D.prototype, n = {}, was = {}; for (const k of ['stroke', 'fill', 'arc', 'createRadialGradient', 'drawImage']) { const f = was[k] = P[k]; n[k] = 0; P[k] = function () { n[k]++; return f.apply(this, arguments); }; } rcThreads(.016); Object.assign(P, was); return [n.stroke, n.fill + n.arc + n.createRadialGradient, n.drawImage, rcLive.offsetWidth]; })()"
    for line, n in ((TABLE.count('\n'), 20), (LINE('saved.current = e.top'), 10)):
        at(pg, line); frames(pg); q = ev(pg, PRICE); check(f'a frame: {n} strokes, no gradient, the others are copied', q[0] == n and q[1] == 0 and 1 <= q[2] <= 9 and q[3] <= 70, q)
    at(pg, TABLE.count('\n'), 0)
    q = ev(pg, "(() => { const w = rcLive.width, d = rcLive.getContext('2d').getImageData(0, 0, w, rcLive.height).data; let n = 0; for (let k = 3; k < d.length; k += 4) { const x = (k >> 2) % w; if ((x === 0 || x === w - 1) && d[k]) n++; } return n; })()"); check('... no sphere is cut by its sides', q == 0, q)
    # the look: the top level is teal, what is inside is blue and lilac
    RGB = "(i => { const c = $('rcLive'), k = c.height / RC.H, o = RC.T[i], d = c.getContext('2d').getImageData(0, (o.a0 - RC.y0) * k, c.width, o.h * k).data, s = [0, 0, 0]; for (let j = 0; j < d.length; j += 4) for (const n of [0, 1, 2]) s[n] += d[j + n] * d[j + 3] / 255; return s.map(Math.round); })"
    q = ev(pg, "(() => { const o = RC.T[8], b = o.bl; o.bl = []; rcThreads(0); const r = " + RGB + "(8); o.bl = b; rcThreads(0); return r; })()"); check('the threads of the top level are teal: green over blue over red', q[1] > q[2] > 1.1 * q[0] > 0, q)
    check('the colours of the levels', ev(pg, "[0, 1, 4].map(i => RC.T[i].sets[1][1]).join(' ')") == 'rgb(120,214,200) rgb(126,170,255) rgb(182,152,242)', ev(pg, "RC.HUE"))
    q = ev(pg, "[0, 1].map(d => [...new Set(RC.T.filter((o, i) => !RP.list[i].d === !d).map(o => o.w))])"); check('one width for the top level, whatever the height and what is inside; one for all that is inside', q == [[33], [14]], q)
    # a new text under the shown tree (undo, a paste by the menu, the file from the disk): the still pictures are painted only for another tree
    at(pg, LINE("saved.current = e.top"), 6); n2 = ev(pg, N3)
    for what, t in (('letters in a body', 'abc'), ('a new line in a body', '\\n')):
        p = ev(pg, "RAIL.parses"); ev(pg, f"document.execCommand('insertText', false, '{t}')"); wait(pg, f"RAIL.parses > {p}", 'the parse'); frames(pg); check(what + ': nothing painted', ev(pg, N3) == n2 and ev(pg, TREE_ON), [n2, ev(pg, N3)])
    ev(pg, "ta.setSelectionRange(ta.value.length, ta.value.length); document.execCommand('insertText', false, 'function added() {\\n  return 1;\\n}\\n')")
    check('a new function: the picture once more', waits(pg, "RP.rows.length === 10 && RC.builds === RP.builds", 'added') and ev(pg, "RC.draws") == n2[0] + 1 and rows(pg, 9, 'rcDim') > 0, [n2, ev(pg, N3)])
    # the current sphere turns, the others stand
    GRAB = "(() => { const c = $('rcLive'), k = c.height / RC.H; return RP.rows.map((r, i) => { const y = RP.y[i] + 2 - RC.y0; return Array.from(c.getContext('2d').getImageData(0, y * k, c.width, 30 * k).data).filter((v, i) => i % 4 === 3).join(); }); })()"
    for name, i in (('settle', 4), ('total', 2)):
        at(pg, LINE('saved.current = e.top' if i == 4 else 'let sum')); wait(pg, f"RC.sel === {i} && RC.lit[{i}] > .9999 && RC.lit.every((v, i) => i === RC.sel || Math.abs(v - (RC.up.has(i) ? .62 : 0)) < 1e-4)", name, 20)
        a = ev(pg, f"[{GRAB}, [...RC.ph]]"); f0 = ev(pg, "RC.frames"); wait(pg, f"RC.frames > {f0} + 20", 'frames'); b = ev(pg, f"[{GRAB}, [...RC.ph]]"); q = [[k for k, (x, y) in enumerate(zip(a[j], b[j])) if x != y] for j in (0, 1)]
        check(f'{name} is the current one: it turns, the others stand', q == [[i], [i]], q)
    check('one that was the current stands as it had turned: its picture is made anew', ev(pg, "(() => { const o = RC.T[2], p = RC.ph[2], was = RC.T[4].img; rcLit(4); const gone = o.img === null; rcThreads(0); const r = gone && !!o.img && RC.ph[2] === p && !!was; rcLit(rcSel()); return r; })()"))
    ev(pg, "ta.setSelectionRange(ta.value.length, ta.value.length); draw()"); frames(pg)
    ev(pg, "window.__mu = 0; new MutationObserver(l => { __mu += l.length; }).observe($('rail'), { subtree: true, attributes: true, childList: true, characterData: true }); 1"); frames(pg)
    def rest(label):
        frames(pg, 10); a = ev(pg, "[RC.draws, RC.lits, __mu, RC.frames]"); time.sleep(2); b = ev(pg, "[RC.draws, RC.lits, __mu, RC.frames]")
        check(label + ': 2 s of rest, only the spheres are painted, no write', a[:3] == b[:3] and b[3] > a[3], [a, b])
    rest('usual view')
    W = "RP.rows.map(r => r.firstChild.getBoundingClientRect().left)"; l1 = ev(pg, W); g0 = ev(pg, GEO); ev(pg, "setEdH(EDH.length)"); wait(pg, "document.documentElement.classList.contains('edfull')", 'the whole window'); time.sleep(.4); tree(pg, n=10)
    check('the whole window: the same spheres at the same place', ev(pg, GEO) == g0 and ev(pg, W) == l1, [g0, ev(pg, GEO)])
    rest('whole window')
    # the loop stands where there is nothing to see, and comes back
    def stands(label, off, on):
        ev(pg, off); check(label + ': the loop stops', waits(pg, "RC.raf === 0", label, 4)); f = ev(pg, "RC.frames"); r0 = ev(pg, "__raf"); time.sleep(.6)
        check(label + ': no frame', ev(pg, "RC.frames") == f and ev(pg, "RC.raf") == 0, [f, ev(pg, "RC.frames")]); ev(pg, on); check(label + ': and back', waits(pg, f"RC.frames > {f} + 2", label, 5)); return r0
    HID = "Object.defineProperty(document, 'hidden', { configurable: true, get: () => %s }); document.dispatchEvent(new Event('visibilitychange')); 1"
    stands('hidden tab', HID % 'true', HID % 'false')
    stands('closed', "railTreeToggle()", "railTreeToggle()")
    stands('effects off', "fxSet(2)", "fxSet(0); draw()")
    # the cost of a frame, of its script: the median of 60, the CPU as it is and 4 times slower
    cdp = pg.context.new_cdp_session(pg)
    COST = "async () => { const o = []; let f = RC.frames; const end = performance.now() + 15000; while (o.length < 60 && performance.now() < end) { await new Promise(requestAnimationFrame); if (RC.frames !== f) { f = RC.frames; o.push(RC.ft); } } o.sort((a, b) => a - b); return [o.length, +o[o.length >> 1].toFixed(2), +o[Math.floor(o.length * .95)].toFixed(2)]; }"
    def cost(label, lim1=.5, lim4=2):
        frames(pg); one = pg.evaluate(COST); cdp.send('Emulation.setCPUThrottlingRate', {'rate': 4}); four = pg.evaluate(COST); cdp.send('Emulation.setCPUThrottlingRate', {'rate': 1})
        print(f'ms of script a frame, {label} [frames, median, 95th]: {one}, CPU x4: {four}'); check(f'{label}: a frame at most {lim1} ms, {lim4} ms with the CPU x4', one[0] >= 30 and one[1] <= lim1 and four[1] <= lim4, [one, four])
    cost('10 functions'); tree(pg, 'thirty.ts', 30); cost('30 functions')
    # a long tree: the cost of one picture; the canvas does not make the list longer
    tree(pg, 'many.ts', 60)
    print('ms of one picture, 60 functions:', ev(pg, "Array.from({ length: 5 }, () => { rcBuild(); return +RC.ms.toFixed(2); })"))
    check('60 functions: the list ends where its rows end', ev(pg, "$('railList').scrollHeight - RP.y[60] - RC.AIR") <= 1, ev(pg, "$('railList').scrollHeight"))
    check('the canvas has a limit', ev(pg, "$('rcDim').width * $('rcDim').height") <= 1.7e6)
    cost('60 functions')
    ev(pg, "$('railList').scrollTop = 99999"); check('scrolled: the live canvas is under the seen rows, its size is not that of the tree', waits(pg, "RC.y0 > 0 && RC.y0 <= $('railList').scrollTop && RC.y0 + RC.H >= $('railList').scrollTop + $('railList').clientHeight - 1 && RC.H < RC.h", 'the window'), ev(pg, "[RC.y0, RC.H, RC.h, $('railList').scrollTop]"))
    # no functions
    for f in ('plain.ts', 'notes.md'): open_file(pg, f); closed(pg, f, AWAY)
    tree(pg, 'table.ts', 10); check('back to the functions: painted again', rows(pg, 0, 'rcDim') > 0)
    ev(pg, "setEdH(0)"); pg.set_viewport_size({'width': 1280, 'height': 800}); time.sleep(.4); tree(pg, n=10); check('1280, a lower window: the same widths, none is taller', waits(pg, "RP.ih === 800 && RC.builds === RP.builds", 'the window') and all(w == w0 and h <= h0 for (h, w), (h0, w0) in zip(ev(pg, GEO), g0)), [g0, ev(pg, GEO)])
    CUT = ev(pg, "RP.rows.filter(r => r.firstChild.scrollWidth > r.firstChild.clientWidth).map(r => r.firstChild.textContent)"); check('1280: no name is cut', not CUT, CUT)
    if SHOTS:
        pg.set_viewport_size({'width': 1440, 'height': 900}); time.sleep(.4); tree(pg); ev(pg, f"gotoLine({LINE('saved.current = e.top') + 1})"); wait(pg, f"{CUR} === 'settle'", 'settle'); wait(pg, SHOWN, 'the thread'); time.sleep(.7); pg.screenshot(path=SHOTS + '/sphere-2.png')
        print('ms of one picture, 10 functions:', ev(pg, "Array.from({ length: 5 }, () => { rcBuild(); return +RC.ms.toFixed(2); })"), 'of the bright layer:', ev(pg, "Array.from({ length: 5 }, () => { const t = performance.now(); rcLit(4); return +(performance.now() - t).toFixed(2); })"))
        ev(pg, "setEdH(EDH.length)"); time.sleep(.6); tree(pg); ev(pg, "gotoLine(1)"); time.sleep(.3); ev(pg, f"gotoLine({LINE('saved.current = e.top') + 1})"); time.sleep(1); pg.screenshot(path=SHOTS + '/sphere-2-full.png')
    # the owner's case: four functions with nothing inside, the page loaded again, no click, no mouse
    pg.set_viewport_size({'width': 1440, 'height': 900}); pg.reload(); ready(pg); ev(pg, "setEdH(0)"); tree(pg, 'four.ts', 4)
    check('after a reload, Alt+E and no click: the net flows', waits(pg, "RP.rows.length === 4 && RC.frames > 2 && RC.raf !== 0", 'the flow'), ev(pg, "[RP.rows.length, RC.frames, RC.raf]"))
    S4 = "(() => { rcThreads(0); const c = $('rcLive'), k = c.height / RC.H, g = c.getContext('2d'); return RC.T.map(o => [0, .3, .5, .7, 1].map(u => { const y = o.a0 + (o.h - 6) * u; if (y + 6 > RC.y0 + RC.H) return -1; return Array.from(g.getImageData(0, (y - RC.y0) * k, c.width, 6 * k).data).filter((v, i) => i % 4 === 3).reduce((a, b) => a + b); })); })()"
    q = ev(pg, S4); check('the net is there from end to end of every sphere', all(v != 0 for r in q for v in r), q)
    WIDTH = "(() => { rcThreads(0); const c = rcLive, k = c.height / RC.H, g = c.getContext('2d'); return RC.T.filter(o => o.a1 < RC.y0 + RC.H).map(o => { const d = g.getImageData(0, (o.a0 - RC.y0) * k, c.width, o.h * k).data; let a = c.width, b = 0; for (let j = 3; j < d.length; j += 4) if (d[j] > 40) { const x = (j >> 2) % c.width; a = Math.min(a, x); b = Math.max(b, x); } return (b - a + 1) / k; }); })()"
    q = ev(pg, WIDTH); check('the width of all the spheres of the top level is the same, ±1 px, the current one too', len(q) == 4 and max(q) - min(q) <= 1 and 64 <= min(q) <= 68, q)
    open_file(pg, 'table.ts'); wait(pg, "RP.rows.length === 10 || RP.rows.length === 9", 'table'); tree(pg); q = ev(pg, WIDTH.replace("RC.T.filter(o =>", "RC.T.filter((o, i) => !RP.list[i].d &&")); check('... and with something inside, tall or low', len(q) >= 2 and max(q) - min(q) <= 1, q); tree(pg, 'four.ts', 4)
    # as tall as the function is long, of one width (D357)
    SIZE = "RP.list.map((o, i) => [o.b - o.a + 1, RC.T[i].h, RC.T[i].w])"
    def tall(q): z = sorted(q); return len({w for _, _, w in q}) == 1 and all(22 <= h <= 240 for _, h, _ in q) and all(y[1] > x[1] or x[1] == 240 for x, y in zip(z, z[1:]) if y[0] > x[0])
    q = ev(pg, SIZE); check('four functions: one width, the longer the taller', tall(q) and max(h for _, h, _ in q) - min(h for _, h, _ in q) >= 20 and min(h for _, h, _ in q) >= 90, q)
    q = ev(pg, "[RP.tall, innerHeight]"); check('... and they fit the window', q[0] <= q[1], q)
    tree(pg, 'six.ts', 5); q = ev(pg, SIZE); d = {n: h for n, h, _ in q}; check('6 and 20 lines differ beside a very long one too, the longest has a limit', tall(q) and d[20] - d[6] >= 40 and 235 <= d[300] <= 240, q)
    tree(pg, 'flat.ts', 4); q = ev(pg, SIZE); check("the owner's sample: one width, the longer the taller", tall(q), q)
    # what is inside a function with no function inside: its conditions, loops, long returns, on their lines
    q = ev(pg, "RP.bl.map((B, i) => B.map(b => [b.k, b.a - RP.list[i].a, b.b - RP.list[i].a]))"); check('its blocks', q == [[['if', 1, 3]], [['if', 1, 3], ['ret', 5, 8]], [['if', 1, 1]], [['if', 4, 7]]], q)
    q = ev(pg, "RC.T.map(o => o.bl.map(b => [(b.a0 - o.a0) / o.h, (b.a1 - o.a0) / o.h, b.w, o.w]))"); check('... each has its figure, in the sphere, in their order', [len(r) for r in q] == [1, 2, 1, 1] and all(0 < u0 < u1 < 1 and w < .6 * W for r in q for u0, u1, w, W in r) and q[1][0][1] <= q[1][1][0], q)
    q = ev(pg, "RC.T.map((o, i) => { const c = rcCore(i), d = c.getContext('2d').getImageData(0, 0, c.width, c.height).data, s = [0, 0, 0]; for (let j = 0; j < d.length; j += 4) for (const n of [0, 1, 2]) s[n] += d[j + n] * d[j + 3] / 255; return s.map(Math.round); })"); check('... blue', all(b > 1.1 * g and b > 1.1 * r > 0 for r, g, b in q), q)
    q = ev(pg, "RC.T.map((o, i) => o.sets[0][1] + '|' + o.sets.map(s => s[0].map(t => t.join())).join(';') + RC.ph[i])"); check('no two spheres have the same threads', len(set(q)) == 4, q)
    at(pg, 5, 0); frames(pg); q = ev(pg, PRICE); check('a frame with the figures: still 20 strokes, one copy more', q[0] == 20 and q[1] == 0 and q[2] <= 4, q)
    q = ev(pg, """(() => { const t = `function f(a) {
  if (a) {
    b();
  } else if (c) {
    for (;;) d();
  } else {
    e();
  }
  for (const x of a) {
    if (x) y();
  }
  // if a comment
  const g = () => {
    while (1) h();
  };
  do {
    i();
  } while (a);
  switch (a) {
    case 1: return 2;
  }
  return a;
}`; return railBlocks(t.split('\\n'), railParse(t, 'ts').list, 0).map(b => [b.k, b.a, b.b]); })()"""); check('the blocks of a body: the outer ones, not those of the function inside, no short return', q == [['if', 1, 2], ['if', 3, 7], ['loop', 8, 10], ['loop', 15, 17], ['if', 18, 20]], q)
    check('at most 12 figures', ev(pg, "(() => { const t = 'function f(a) {\\n' + '  if (a) b();\\n'.repeat(40) + '}'; return railBlocks(t.split('\\n'), railParse(t, 'ts').list, 0).length; })()") == 12)
    pg.set_viewport_size({'width': 1440, 'height': 700}); waits(pg, "RP.ih === 700 && RC.builds === RP.builds", 'the lower window'); q1 = ev(pg, SIZE); check('a lower window: the spheres are lower, one width, the longer the taller', tall(q1) and q1[3][1] < 241, q1); pg.set_viewport_size({'width': 1440, 'height': 900}); waits(pg, "RP.ih === 900 && RC.builds === RP.builds", 'the window again')
    # a body that has grown under the open tree: nothing jumps while it is seen, the new size when it is opened again
    h = ev(pg, "RC.T[0].h"); at(pg, 5, 0); ev(pg, "document.execCommand('insertText', false, '\\n'.repeat(12))") ; time.sleep(.5); at(pg, 7, 0); ev(pg, "document.execCommand('insertText', false, '  x();\\n'.repeat(12))"); time.sleep(.5); same = ev(pg, "RC.T[0].h") == h; shut(pg); wait(pg, AWAY, 'closed'); tree(pg, n=4); check('a body that has grown: its sphere is the taller when the tree is opened again', same and tall(ev(pg, SIZE)), [h, ev(pg, SIZE)])
    tree(pg, 'four.ts', 4)
    q = ev(pg, "[...'0123'].map(i => RP.rows[i].firstChild.getBoundingClientRect().top)"); check('functions of the top level stand apart', all(b - a >= 112 for a, b in zip(q, q[1:])), q)
    first = "starts[RAIL.list[%d].a]"
    for i in (0, 3):
        ev(pg, f"ta.focus(); ta.setSelectionRange({first % i}, {first % i}); draw()"); waits(pg, f"RAIL.cur === {i}", 'the row')
        q = ev(pg, "(() => { const o = RC.T[%d], y = +RC.at.match(/,([\\d.]+)px/)[1]; return [(y - o.a0) / o.h, y - 34, RC.h - y - 34]; })()" % i)
        check(f'row {i}, the caret on the line of the declaration: the spark is in the body of the sphere, its light whole', .14 <= q[0] <= .86 and q[1] >= 4 and q[2] >= 4, q)
    g = ev(pg, "(() => { rcLit(0); const c = rcLitCv, a = c.getContext('2d').getImageData(0, 0, c.width, 2).data; let t = 0; for (let i = 3; i < a.length; i += 4) t = Math.max(t, a[i]); rcLit(3); const b = c.getContext('2d').getImageData(0, c.height - 2, c.width, 2).data; let u = 0; for (let i = 3; i < b.length; i += 4) u = Math.max(u, b[i]); rcLit(RAIL.cur); return [t, u]; })()")
    check('the light of the first and of the last sphere is not cut by the edge of the canvas', max(g) <= 3, g)
    check('the caret outside the functions: the spark is in the first one', ev(pg, "(ta.setSelectionRange(0, 0), draw(), $('rcSpark').style.opacity === '1' && (y => y > RC.T[0].a0 && y < RC.T[0].a1)(+RC.at.match(/,([\\d.]+)px/)[1]))"))
    if SHOTS: ev(pg, f"gotoLine(RAIL.list[0].a + 1)"); time.sleep(1.5); pg.screenshot(path=SHOTS + '/sphere-four.png')
    check('no errors in the console', not pg.errs, pg.errs)
    pg.context.close(); p2 = page(br, srv.url, init=STILL); ready(p2); tree(p2, 'table.ts', 9); check('reduced motion: the spheres are painted and stand', waits(p2, "$('rcLive').width > 0 && RC.lits > 0 || RC.draws > 0", 'still') and ev(p2, "RC.frames === 0 && RC.raf === 0") and ev(p2, INK + "('rcLive', 0, 300)") > 0)
    at(p2, 5); check('reduced motion: the thread is there at once, nothing runs', waits(p2, SHOWN, 'the thread') and ev(p2, "$('rcWay').getAnimations({ subtree: true }).filter(a => !(a instanceof CSSTransition)).length") == 0)
done('rail_cocoon')
